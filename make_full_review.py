import json, re, sys, shutil, pathlib, pymupdf
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_corpus as bc
ONLY=sys.argv[1] if len(sys.argv)>1 else None
rows=[json.loads(l) for l in open(bc.OUT,encoding="utf-8")]
OUT=pathlib.Path(__file__).parent / ("review_full" if not ONLY else "review_"+ONLY)
if OUT.exists(): shutil.rmtree(OUT)
OUT.mkdir(parents=True)
def mid_of(key, kind, no, suf):
    label=("Geçici madde " if kind.startswith("GEÇ") else "Ek madde " if kind.startswith("EK") else "m.")+str(no)+(f"/{suf}" if suf else "")
    return f"{key}-{label.replace(' ','').replace('.','')}".lower()
span={}   # mid -> (kaynak, p0, p1)
docs={}
for key,_,_ in bc.DOCS:
    d=pymupdf.open(bc.RAW/f"{key}.pdf"); docs[key]=d; starts=[]
    for pi,p in enumerate(d):
        for m in bc.HEAD.finditer(p.get_text()):
            starts.append((pi, mid_of(key,m.group(1),int(m.group(2)),m.group(3))))
    for i,(pi,mid) in enumerate(starts):
        if mid in span: continue
        nxt=starts[i+1][0] if i+1<len(starts) else min(pi+1,len(d)-1)
        span[mid]=(key,pi,max(nxt,pi))
missing=[r["madde_id"] for r in rows if r["madde_id"] not in span]
print("sayfa haritasi yok:", sorted(set(missing))[:10], len(set(missing)))
batches=[]; cur=[]; curpages=set()
for r in (rows if not ONLY else [x for x in rows if x["kaynak"]==ONLY]):
    k,p0,p1=span[r["madde_id"]]; pg={(k,j) for j in range(p0,p1+1)}
    if cur and (len(cur)>=20 or len(curpages|pg)>26 or cur[0]["kaynak"]!=k):
        batches.append((cur,curpages)); cur=[]; curpages=set()
    cur.append(r); curpages|=pg
if cur: batches.append((cur,curpages))
for bi,(rs,pgs) in enumerate(batches,1):
    b=OUT/f"batch_{bi:02d}"; (b/"pages").mkdir(parents=True)
    for k,j in sorted(pgs): docs[k][j].get_pixmap(dpi=110).save(b/"pages"/f"{k}_s{j+1}.png")
    md=["# Inceleme paketi","Her bolum: korpus chunk metni + o maddenin PDF sayfa gorselleri (pages/). Gorsel asildir. Chunk, maddenin yalniz bir parcasi olabilir (#1, #2 ...).\n"]
    for i,r in enumerate(rs,1):
        k,p0,p1=span[r["madde_id"]]; files=", ".join(f"pages/{k}_s{j+1}.png" for j in range(p0,p1+1))
        md.append(f"## {i}. {r['id']} | {r['kanun']} | {r['madde']} | baslik: {r['baslik']!r}\nGorseller: {files}\nKorpus metni:\n> {r['metin']}\n")
    (b/"chunks.md").write_text("\n".join(md),encoding="utf-8")
json.dump([[r["id"] for r in rs] for rs,_ in batches], open(OUT/"batches.json","w"))
print(len(batches),"batch,", sum(len(rs) for rs,_ in batches),"chunk,", sum(len(p) for _,p in batches),"sayfa gorseli")
