import sys, json, pathlib, numpy as np, collections
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import app
app._load()
qs = [json.loads(l) for l in open(app.ROOT/"queries"/"queries.jsonl", encoding="utf-8")]
tbk = np.array([m.startswith("6098-") for m in app.MADDE])
def scores(eng, q): return app._bm.get_scores(app._tok(q)) if app.ENGINES[eng] is None else app.ENGINES[eng].scores(q)
def rank(sc, drop_tbk):
    sc = np.where(tbk, -1e9, sc) if drop_tbk else sc
    seen = []; s = set()
    for i in np.argsort(-sc, kind="stable"):
        if app.MADDE[i] not in s: s.add(app.MADDE[i]); seen.append(app.MADDE[i])
    return seen
non_tbk = [q for q in qs if not any(g.startswith("6098-") for g in q["gold"])]
print("sorgu:", len(qs), "| TBK gold'u olmayan:", len(non_tbk))
for eng in app.ENGINES:
    allsc = {q["id"]: scores(eng, q["query"]) for q in qs}
    r = {"tbk_dahil": [0,0,0.0], "tbk_haric": [0,0,0.0]}; wrong_tbk = wrong = 0
    for q in non_tbk:
        for key, drop in (("tbk_dahil", False), ("tbk_haric", True)):
            rk = rank(allsc[q["id"]], drop); g = set(q["gold"]); p = next((i for i,m in enumerate(rk) if m in g), None)
            if p is not None: r[key][0] += p < 1; r[key][1] += p < 5; r[key][2] += 1/(p+1)
        rk = rank(allsc[q["id"]], False)
        if rk[0] not in q["gold"]: wrong += 1; wrong_tbk += rk[0].startswith("6098-")
    n = len(non_tbk)
    print(eng[:22], "| TBK-gold'suz sorgularda R@1/R@5/MRR TBK dahil:", [round(x/n,3) for x in r["tbk_dahil"]], "TBK hariç:", [round(x/n,3) for x in r["tbk_haric"]], "| yanlis ilk sonucun TBK olma orani:", f"{wrong_tbk}/{wrong}")
# TBK gold'lu sorgular TBK haric aranirsa
tq = [q for q in qs if any(g.startswith("6098-") for g in q["gold"])]
print("TBK gold'lu sorgu:", len(tq), [q["id"] for q in tq])
