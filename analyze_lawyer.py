"""Hukukcu cevaplarini analiz eder. Kullanim: python analyze_lawyer.py [cevap_dosyasi]  (varsayilan validation/cevaplar.txt)
Cevap dosyasi bicimi (cevap_sablonu.txt ile ayni): her satir "N: D|K|Y istege bagli not". D=Dogru, K=Kismen, Y=Yanlis.
Cikti: validation/hukukcu_analiz.txt (toplu oranlar; anahtar _anahtar.json gerekir)."""
import json, re, sys, pathlib, collections
ROOT = pathlib.Path(__file__).parent; V = ROOT / "validation"
key = {k["no"]: k for k in json.loads((V / "_anahtar.json").read_text(encoding="utf-8"))}
path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else V / "cevaplar.txt"
ans = {}
for l in path.read_text(encoding="utf-8").splitlines():
    m = re.match(r"\s*(\d+)\s*[:\-.)]\s*([DKYdky])\b(.*)", l)
    if m: ans[int(m.group(1))] = (m.group(2).upper(), m.group(3).strip())
missing = sorted(set(key) - set(ans)); out = []
P = out.append
P(f"Cevaplanan: {len(ans)}/50" + (f"; eksik: {missing}" if missing else ""))
by = collections.defaultdict(collections.Counter)
for n, (a, _) in ans.items():
    t = key[n]["tur"] + (":" + key[n]["llm_denetim"] if key[n].get("llm_denetim") else ""); by[t][a] += 1
P("\nTur  ->  Dogru / Kismen / Yanlis")
for t in sorted(by):
    c = by[t]; tot = sum(c.values()); P(f"{t:30} n={tot:2}  D={c['D']:2} K={c['K']:2} Y={c['Y']:2}")
g = by["G_altin"]; gt = sum(g.values())
if gt: P(f"\nAltin etiket isabeti (hukukcu 'Dogru' ya da 'Kismen' dedi): {(g['D'] + g['K'])}/{gt} = {(g['D'] + g['K']) / gt:.2f}; yalniz 'Dogru': {g['D']}/{gt} = {g['D'] / gt:.2f}")
d = by["D_tartismali"]; dt = sum(d.values())
if dt: P(f"Tartismali etiket (yalniz biri secmisti), hukukcu D/K: {(d['D'] + d['K'])}/{dt} = {(d['D'] + d['K']) / dt:.2f}")
neg = collections.Counter(); 
for t in ("N_zor_negatif", "N_kolay_negatif"): neg += by[t]
nt = sum(neg.values())
if nt: P(f"Negatif kontroller 'Yanlis' dendi: {neg['Y']}/{nt} = {neg['Y'] / nt:.2f} (dusukse hukukcu olcutu farkli ya da kontrol maddesi aslinda ilgili)")
# S: LLM denetimi vs hukukcu
P("\nSistem birincileri (altin disi): LLM denetimi vs hukukcu")
for lab in ("EVET", "KISMEN", "HAYIR"):
    c = by["S_sistem_birincisi:" + lab]
    if c: P(f"  LLM {lab:6} -> hukukcu D={c['D']} K={c['K']} Y={c['Y']}")
P("\nNotlu maddeler:")
for n in sorted(ans):
    if ans[n][1]: P(f"  {n} ({key[n]['tur']}, {key[n]['m']}): {ans[n][0]} {ans[n][1]}")
(V / "hukukcu_analiz.txt").write_text("\n".join(out), encoding="utf-8"); sys.stdout.buffer.write(("\n".join(out) + "\n").encode("utf-8"))
