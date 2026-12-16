"""Ham PDF maddesi ile korpus chunk'larini kelime sayimiyla karsilastirir; fark olan maddeleri basar."""
import collections, json, re, sys, pymupdf
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import build_corpus as bc
rows = [json.loads(l) for l in open(bc.OUT, encoding="utf-8")]
by = collections.defaultdict(list)
for r in rows: by[r["madde_id"]].append(r["metin"])
W = lambda s: re.findall(r"\w+", s.lower())
bad = 0; checked = 0
for key, name, ranges in bc.DOCS:
    text = bc.pdf_text(bc.RAW / f"{key}.pdf")
    for kind, no, suf, title, body in bc.articles(text):
        if ranges and not (kind == "MADDE" and any(a <= no <= b for a, b in ranges)): continue
        label = ("Geçici madde " if kind.startswith("GEÇ") else "Ek madde " if kind.startswith("EK") else "m.") + str(no) + (f"/{suf}" if suf else "")
        mid = f"{key}-{label.replace(' ', '').replace('.', '')}".lower()
        if mid not in by: continue
        checked += 1
        raw = collections.Counter(W(bc.clean(body))); got = collections.Counter(W(" ".join(by[mid])))
        miss = raw - got; extra = got - raw
        if sum(miss.values()) > 0 or sum(extra.values()) > 0:
            bad += 1; print(mid, "eksik:", dict(miss), "fazla:", dict(extra))
print("kontrol:", checked, "madde, farkli:", bad)
