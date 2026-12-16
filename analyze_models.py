"""Tum sistemlerin birlesik tablosu -> results/all_models.md
Kaynaklar: results.json (BM25, BGE-M3, Bilge), extra_results.json (e5-large, Qwen3-0.6B, reranker), models/*.json (run_model.py). Referans: BGE-M3.
Istatistik: ortak (sistemden bagimsiz) bootstrap indeks matrisi (tohum 0, 10 000), tam (exact) iki yonlu McNemar p, Holm duzeltmesi (reranker haric 16 sistem x 2 metrik = 32 test)."""
import json, pathlib, math
import numpy as np
ROOT = pathlib.Path(__file__).parent; R = ROOT / "results"
rl = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
base = {q["id"]: q for q in rl(R / "per_query.jsonl")}; extq = {q["id"]: q for q in rl(R / "per_query_extra.jsonl")}
qs = {q["id"]: q for q in rl(ROOT / "queries" / "queries.jsonl")}
ids = list(base); n = len(ids)
main = json.loads((R / "results.json").read_text(encoding="utf-8"))["systems"]; ext = json.loads((R / "extra_results.json").read_text(encoding="utf-8"))
LIC = {"codefuse-ai/F2LLM-v2-4B": "Apache-2.0", "jinaai/jina-embeddings-v3-hf": "CC-BY-NC-4.0", "jinaai/jina-embeddings-v5-text-nano": "CC-BY-NC-4.0", "jinaai/jina-embeddings-v5-text-small": "CC-BY-NC-4.0",
       "Qwen/Qwen3-Embedding-4B": "Apache-2.0", "ytu-ce-cosmos/turkish-e5-large": "MIT", "Snowflake/snowflake-arctic-embed-l-v2.0": "Apache-2.0", "Alibaba-NLP/gte-multilingual-base": "Apache-2.0",
       "google/embeddinggemma-2": "Apache-2.0", "intfloat/multilingual-e5-base": "MIT", "intfloat/multilingual-e5-small": "MIT", "ibm-granite/granite-embedding-278m-multilingual": "Apache-2.0"}
rows = []; rer = []
def mk(name, sys_, lic, vram, rk):
    return dict(name=name, s=sys_["strict"], l=sys_["lenient"], p50=sys_["latency"]["p50_ms"], vram=vram, lic=lic, rk=rk)
rows.append(mk("BM25 (Snowball kök)", main["BM25 (Snowball-TR kök)"], "-", None, {i: base[i]["BM25 (Snowball-TR kök)"]["rank_of_gold"] for i in ids}))
for nm, key, lic in (("BGE-M3 (dense)", "BGE-M3 (dense)", "MIT"), ("Bilge-embedding-1B", "Bilge-embedding-1B", "bilge-community-1.0")):
    rows.append(mk(nm, main[key], lic, main[key]["peak_vram_gb"], {i: base[i][key]["rank_of_gold"] for i in ids}))
for nm, key, lic in (("multilingual-e5-large", "multilingual-e5-large", "MIT"), ("Qwen3-Embedding-0.6B", "Qwen3-Embedding-0.6B", "Apache-2.0")):
    rows.append(mk(nm, ext[key], lic, ext[key]["peak_vram_gb"], {i: extq[i][key]["rank_of_gold"] for i in ids}))
for f in sorted((R / "models").glob("*.json")):
    r = json.loads(f.read_text(encoding="utf-8")); rows.append(mk(r["model"], r, LIC[r["model"]], r["peak_vram_gb"], {x["id"]: x["rank_of_gold"] for x in r["per_query"]}))
for nm, key in (("BGE-M3 + bge-reranker-v2-m3 (ilk 20 parça)", "BGE-M3 + bge-reranker-v2-m3 (ilk 20 parca)"), ("Bilge + bge-reranker-v2-m3 (ilk 20 parça)", "Bilge + bge-reranker-v2-m3 (ilk 20 parca)")):
    rer.append(mk(nm, ext[key], "Apache-2.0 (reranker)", None, {i: extq[i][key]["rank_of_gold"] for i in ids}))
ref = next(x for x in rows if x["name"] == "BGE-M3 (dense)")["rk"]
hit = lambda rk, k: np.array([bool(rk[i]) and rk[i] <= k for i in ids], dtype=float)
rng = np.random.default_rng(0); IDX = rng.integers(0, n, size=(10000, n))
def boot(rk, k):
    d = hit(rk, k) - hit(ref, k); est = d.mean(); xs = np.sort(d[IDX].mean(axis=1)); return est, xs[250], xs[9749]
def mcnemar(rk, k):  # tam iki yonlu binom
    a = hit(rk, k); b = hit(ref, k); x = int(((a == 1) & (b == 0)).sum()); y = int(((a == 0) & (b == 1)).sum()); m = x + y
    if m == 0: return 1.0
    t = min(x, y); return min(1.0, 2 * sum(math.comb(m, j) for j in range(0, t + 1)) / 2 ** m)
def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); out = [0] * len(ps); run = 0; m = len(ps)
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * ps[i])); out[i] = run
    return out
tests = []
for x in rows:
    if x["name"] == "BGE-M3 (dense)": continue
    for k in (1, 5): tests.append((x["name"], k, mcnemar(x["rk"], k)))
adj = dict(zip([(a, b) for a, b, _ in tests], holm([p for _, _, p in tests])))
raw = {(a, b): p for a, b, p in tests}
fm = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"
def cell(x, k):
    if x["name"] == "BGE-M3 (dense)": return "(referans)"
    return f"{fm(boot(x['rk'], k))}; p={raw[(x['name'], k)]:.3f} (Holm {adj[(x['name'], k)]:.3f})" + (" *" if adj[(x['name'], k)] < 0.05 else "")
L = ["| Sistem | Lisans | R@1 | R@5 | R@10 | MRR | R@1 esnek gold | p50 ms | VRAM GB | R@1 farkı (BGE-M3'e göre; %95 GA; McNemar p; Holm) | R@5 farkı |", "|---|---|---|---|---|---|---|---|---|---|---|"]
for x in sorted(rows, key=lambda x: -x["s"]["recall@1"]):
    s = x["s"]; v = "-" if x["vram"] is None else f"{x['vram']:.1f}"
    L.append(f"| {x['name']} | {x['lic']} | {s['recall@1']:.3f} | {s['recall@5']:.3f} | {s['recall@10']:.3f} | {s['mrr']:.3f} | {x['l']['recall@1']:.3f} | {x['p50']:.1f} | {v} | {cell(x, 1)} | {cell(x, 5)} |")
L.append("\n* = Holm düzeltmesinden sonra da p < 0,05 (32 test: 16 sistem × Recall@1 ve Recall@5; BGE-M3 referans). Güven aralıkları ortak bootstrap indeksleriyle (10 000, tohum 0); p-değerleri tam iki yönlü McNemar. Düzeltmesiz bir GA sıfırı dışlasa bile Holm sonrası anlamlılık kaybolabilir.")
L.append("\n### Reranker (BGE-M3 ve Bilge adaylarının ilk 20 parçası, bge-reranker-v2-m3)\n\n| Sistem | R@1 | R@5 | R@10 | MRR | p50 ms | R@1 farkı (BGE-M3'e göre) | R@5 farkı |\n|---|---|---|---|---|---|---|---|")
for x in rer:
    s = x["s"]; L.append(f"| {x['name']} | {s['recall@1']:.3f} | {s['recall@5']:.3f} | {s['recall@10']:.3f} | {s['mrr']:.3f} | {x['p50']:.1f} | {fm(boot(x['rk'], 1))}; p={mcnemar(x['rk'], 1):.3f} | {fm(boot(x['rk'], 5))}; p={mcnemar(x['rk'], 5):.3f} |")
L.append("\n(Reranker satırları Holm ailesine dahil değil, yalnız ham p.)")
gens = {g: [i for i in ids if qs[i]["generator"] == g] for g in ("claude", "neon")}
L.append(f"\n### Sorguyu yazan modele göre Recall@1 (Claude n={len(gens['claude'])}, Gemini/Neon n={len(gens['neon'])})\n\n| Sistem | Claude sorguları | Gemini sorguları | fark |\n|---|---|---|---|")
for x in sorted(rows, key=lambda x: -x["s"]["recall@1"]):
    a = sum(1 for i in gens["claude"] if x["rk"][i] == 1) / len(gens["claude"]); b = sum(1 for i in gens["neon"] if x["rk"][i] == 1) / len(gens["neon"])
    L.append(f"| {x['name']} | {a:.3f} | {b:.3f} | {a - b:+.3f} |")
open(R / "all_models.md", "w", encoding="utf-8").write("\n".join(L)); print("ok", len(rows), "test", len(tests))
