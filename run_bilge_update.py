"""Bilge: guncel surum kontrolu ve mevzuat komutu deneyi (post-hoc). Cikti: results/bilge_update.json. Ana sonuclari degistirmez."""
import json, pathlib, statistics, time
from math import comb
import numpy as np, torch
from sentence_transformers import SentenceTransformer

ROOT = pathlib.Path(__file__).parent
OLD, NEW = ROOT / "models" / "Bilge-embedding-1B", ROOT / "models" / "Bilge-embedding-1B-6bbb99d"
LAW = "Yönerge: Verilen soruya cevap veren mevzuat maddesini getirin\nSorgu: "  # model kartindaki ornek
docs = [json.loads(l) for l in open(ROOT / "data" / "corpus.jsonl", encoding="utf-8")]
qs = [json.loads(l) for l in open(ROOT / "queries" / "queries.jsonl", encoding="utf-8")]
pq = [json.loads(l) for l in open(ROOT / "results" / "per_query.jsonl", encoding="utf-8")]
assert [q["id"] for q in qs] == [p["id"] for p in pq]
texts = [d["gomme_metni"] for d in docs]; mad = [d["madde_id"] for d in docs]
nrm = lambda x: torch.nn.functional.normalize(x.float(), dim=1)

def ranking(sc):
    seen = {}
    for i in np.argsort(-sc, kind="stable"): seen.setdefault(mad[i], None)
    return list(seen)
def pos(rk, g): return next((i + 1 for i, m in enumerate(rk) if m in g), 10**6)
def summ(p): p = np.array(p); return {"recall@1": float((p <= 1).mean()), "recall@5": float((p <= 5).mean()), "recall@10": float((p <= 10).mean()), "mrr": float((1 / p).mean())}
IDX = np.random.default_rng(0).integers(0, len(qs), (10000, len(qs)))
def compare(a, b, k):
    x, y = (np.array(a) <= k).astype(int), (np.array(b) <= k).astype(int); d = x - y
    n10, n01 = int((d == 1).sum()), int((d == -1).sum()); n = n10 + n01
    p = min(1.0, 2 * sum(comb(n, i) for i in range(min(n10, n01) + 1)) / 2**n) if n else 1.0
    return {"fark": float(d.mean()), "ga95": np.percentile(d[IDX].mean(1), [2.5, 97.5]).tolist(), "duzelen": n10, "bozulan": n01, "mcnemar_p": p}

def run(path, prompts):
    b = SentenceTransformer(str(path), device="cuda", trust_remote_code=True, model_kwargs={"torch_dtype": torch.bfloat16})
    D = nrm(b.encode_document(texts, convert_to_tensor=True, batch_size=8, show_progress_bar=False)); out = {}
    for name, kw in prompts.items():
        enc = lambda t: nrm(b.encode_query([t], convert_to_tensor=True, batch_size=1, show_progress_bar=False, **kw))
        for q in qs[:10]: enc(q["query"])
        rks, lat = [], []
        for q in qs:
            torch.cuda.synchronize(); t = time.perf_counter()
            rks.append(ranking((enc(q["query"]) @ D.T)[0].cpu().numpy())); lat.append((time.perf_counter() - t) * 1000)
        out[name] = (rks, statistics.median(lat))
    del b; torch.cuda.empty_cache()
    return out

runs = {"eski_query": run(OLD, {"q": {}})["q"]}
new = run(NEW, {"q": {}, "law": {"prompt": LAW}}); runs["yeni_query"], runs["yeni_mevzuat"] = new["q"], new["law"]
S = {k: [pos(r, set(q["gold"])) for r, q in zip(v[0], qs)] for k, v in runs.items()}
L = {k: [pos(r, set(q["gold"]) | set(q["disputed"])) for r, q in zip(v[0], qs)] for k, v in runs.items()}
bge = [p["BGE-M3 (dense)"]["rank_of_gold"] or 10**6 for p in pq]
yayin = [p["Bilge-embedding-1B"]["rank_of_gold"] or 10**6 for p in pq]
res = {"revizyon": {"eski": "fe3d333", "yeni": "6bbb99d"}, "mevzuat_komutu": LAW,
  "eski_yayinla_ayni": S["eski_query"] == yayin,
  "eski_yeni_farkli_siralama": sum(a != b for a, b in zip(runs["eski_query"][0], runs["yeni_query"][0])),
  "eski_yeni_farkli_ilk_madde": sum(a[0] != b[0] for a, b in zip(runs["eski_query"][0], runs["yeni_query"][0])),
  "siki": {k: summ(v) for k, v in S.items()}, "esnek": {k: summ(v) for k, v in L.items()}, "p50_ms": {k: v[1] for k, v in runs.items()},
  "yazara_gore_siki": {g: {k: summ([x for x, q in zip(v, qs) if q["generator"] == g]) for k, v in S.items()} for g in ("claude", "neon")},
  "mevzuat_eksi_query": {f"R@{k}": compare(S["yeni_mevzuat"], S["yeni_query"], k) for k in (1, 5)},
  "mevzuat_eksi_bge_m3": {f"R@{k}": compare(S["yeni_mevzuat"], bge, k) for k in (1, 5)}, "bge_m3_siki": summ(bge)}
(ROOT / "results" / "bilge_update.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
