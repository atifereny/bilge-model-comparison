"""Ek sistemler: multilingual-e5-large, Qwen3-Embedding-0.6B, bge-reranker-v2-m3 (BGE-M3 ve Bilge adaylarini yeniden siralar).
Ana sonuclari (results.json) degistirmez; results/extra_results.json ve results/per_query_extra.jsonl yazar."""
import json, re, time, statistics, pathlib
import numpy as np, torch
from sentence_transformers import SentenceTransformer, CrossEncoder

ROOT = pathlib.Path(__file__).parent

# Sabit model revizyonlari (Hugging Face commit); Bilge yerel klasorden yuklenir, indirme meta verisindeki commit dogrulanir.
REV = {"bge-m3": "5617a9f61b028005a4858fdac845db406aefb181", "e5-large": "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3", "qwen3-0.6b": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", "reranker": "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e", "bilge": "fe3d333f21dca7dc28d62bffc9d9a8660f2efd16"}
def _check_bilge(root):
    meta = root / "models" / "Bilge-embedding-1B" / ".cache" / "huggingface" / "download" / "config.json.metadata"
    if meta.exists():
        got = meta.read_text(encoding="utf-8").splitlines()[0].strip()
        assert got == REV["bilge"], f"Bilge revizyonu beklenenden farkli: {got}"
OUT = ROOT / "results"
docs = [json.loads(l) for l in open(ROOT / "data" / "corpus.jsonl", encoding="utf-8")]
queries = [json.loads(l) for l in open(ROOT / "queries" / "queries.jsonl", encoding="utf-8")]
madde_of = [d["madde_id"] for d in docs]
texts = [d["gomme_metni"] for d in docs]
print(len(docs), "chunk", len(queries), "sorgu", flush=True)

def to_madde_ranking(scores):
    order = np.argsort(-np.asarray(scores), kind="stable"); seen = set(); out = []
    for i in order:
        m = madde_of[i]
        if m not in seen: seen.add(m); out.append(m)
    return out
def metrics(rankings, key="strict"):
    r1 = r5 = r10 = mrr = 0.0
    for q, rk in zip(queries, rankings):
        g = set(q["gold"]) if key == "strict" else set(q["gold"]) | set(q["disputed"])
        pos = next((i for i, m in enumerate(rk) if m in g), None)
        if pos is not None:
            r1 += pos < 1; r5 += pos < 5; r10 += pos < 10; mrr += 1 / (pos + 1)
    n = len(queries)
    return {"recall@1": r1 / n, "recall@5": r5 / n, "recall@10": r10 / n, "mrr": mrr / n}
def pctl(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]
def lat_stats(ms): return {"p50_ms": statistics.median(ms), "p95_ms": pctl(ms, 95), "mean_ms": statistics.mean(ms)}

results = {}; rankings = {}
def sync(): torch.cuda.synchronize()

def run_dense(name, model, enc_q, enc_d, note):
    enc_d(texts[:32]); sync(); torch.cuda.reset_peak_memory_stats()
    t0 = time.perf_counter(); D = enc_d(texts); sync(); idx_s = time.perf_counter() - t0
    D = torch.nn.functional.normalize(D.float(), dim=1)
    for q in queries[:10]: enc_q([q["query"]])
    rk = []; lat = []; chunk_scores = []
    for q in queries:
        sync(); t0 = time.perf_counter()
        qe = torch.nn.functional.normalize(enc_q([q["query"]]).float(), dim=1)
        sc = (qe @ D.T)[0].cpu().numpy(); r = to_madde_ranking(sc)
        sync(); lat.append((time.perf_counter() - t0) * 1000); rk.append(r); chunk_scores.append(sc)
    rankings[name] = rk
    results[name] = {"strict": metrics(rk), "lenient": metrics(rk, "lenient"), "latency": lat_stats(lat), "index_s": idx_s,
                     "dtype": note, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9, "dim": int(D.shape[1])}
    print(name, results[name]["strict"], flush=True)
    return chunk_scores, lat

# ---- multilingual-e5-large ----
e5 = SentenceTransformer("intfloat/multilingual-e5-large", device="cuda", revision=REV["e5-large"], model_kwargs={"torch_dtype": torch.float16})
run_dense("multilingual-e5-large", e5,
          lambda x: e5.encode(["query: " + t for t in x], convert_to_tensor=True, batch_size=1, show_progress_bar=False),
          lambda x: e5.encode(["passage: " + t for t in x], convert_to_tensor=True, batch_size=16, show_progress_bar=False),
          "fp16, 'query: '/'passage: ' oneki")
del e5; torch.cuda.empty_cache()

# ---- Qwen3-Embedding-0.6B ----
qw = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B", device="cuda", revision=REV["qwen3-0.6b"], model_kwargs={"torch_dtype": torch.float16}, tokenizer_kwargs={"padding_side": "left"})
run_dense("Qwen3-Embedding-0.6B", qw,
          lambda x: qw.encode(x, prompt_name="query", convert_to_tensor=True, batch_size=1, show_progress_bar=False),
          lambda x: qw.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False),
          "fp16, prompt_name=query (resmi)")
del qw; torch.cuda.empty_cache()

# ---- aday uretici: BGE-M3 ve Bilge (yeniden siralama icin) ----
m = SentenceTransformer("BAAI/bge-m3", device="cuda", revision=REV["bge-m3"], model_kwargs={"torch_dtype": torch.float16})
bge_cs, bge_lat = run_dense("BGE-M3 (dense, tekrar)", m,
          lambda x: m.encode(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
          lambda x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), "fp16")
del m; torch.cuda.empty_cache()
_check_bilge(ROOT)
b = SentenceTransformer(str(ROOT / "models" / "Bilge-embedding-1B"), device="cuda", trust_remote_code=True, model_kwargs={"torch_dtype": torch.bfloat16})
bil_cs, bil_lat = run_dense("Bilge (dense, tekrar)", b,
          lambda x: b.encode_query(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
          lambda x: b.encode_document(x, convert_to_tensor=True, batch_size=8, show_progress_bar=False), "bf16, resmi onek")
del b; torch.cuda.empty_cache()

# ---- reranker ----
ce = CrossEncoder("BAAI/bge-reranker-v2-m3", device="cuda", revision=REV["reranker"], max_length=1024, model_kwargs={"torch_dtype": torch.float16})
ce.predict([(queries[0]["query"], t) for t in texts[:8]], batch_size=8, show_progress_bar=False)  # isinma
for cname, cs, clat in (("BGE-M3", bge_cs, bge_lat), ("Bilge", bil_cs, bil_lat)):
    for K in (20, 50):
        rk = []; lat = []
        for q, sc, l0 in zip(queries, cs, clat):
            sync(); t0 = time.perf_counter()
            top = np.argsort(-sc, kind="stable")[:K]
            rr = ce.predict([(q["query"], texts[i]) for i in top], batch_size=K, show_progress_bar=False)
            full = np.full(len(texts), -1e9, dtype=np.float64); full[top] = rr
            r = to_madde_ranking(full)
            sync(); lat.append((time.perf_counter() - t0) * 1000 + l0); rk.append(r)
        name = f"{cname} + bge-reranker-v2-m3 (ilk {K} parca)"
        rankings[name] = rk
        results[name] = {"strict": metrics(rk), "lenient": metrics(rk, "lenient"), "latency": lat_stats(lat), "note": "gecikme = aday uretici + reranker, uctan uca olculdu", "K": K}
        print(name, results[name]["strict"], flush=True)

(OUT / "extra_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
with open(OUT / "per_query_extra.jsonl", "w", encoding="utf-8") as f:
    for i, q in enumerate(queries):
        row = {"id": q["id"], "query": q["query"], "gold": q["gold"], "generator": q["generator"]}
        for name, rk in rankings.items():
            g = set(q["gold"]); pos = next((j for j, m_ in enumerate(rk[i]) if m_ in g), None)
            row[name] = {"rank_of_gold": None if pos is None else pos + 1, "top3": rk[i][:3]}
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print("YAZILDI")
