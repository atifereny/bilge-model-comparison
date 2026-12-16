"""BM25 / BGE-M3 / Bilge-embedding-1B karsilastirmasi. Madde duzeyinde Recall@1/5/10, MRR, sorgu suresi."""
import json, re, time, statistics, pathlib, sys, platform, subprocess
import numpy as np, torch, snowballstemmer
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
import transformers, sentence_transformers

ROOT = pathlib.Path(__file__).parent

# Sabit model revizyonlari (Hugging Face commit); Bilge yerel klasorden yuklenir, indirme meta verisindeki commit dogrulanir.
REV = {"bge-m3": "5617a9f61b028005a4858fdac845db406aefb181", "e5-large": "3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3", "qwen3-0.6b": "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3", "reranker": "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e", "bilge": "fe3d333f21dca7dc28d62bffc9d9a8660f2efd16"}
def _check_bilge(root):
    meta = root / "models" / "Bilge-embedding-1B" / ".cache" / "huggingface" / "download" / "config.json.metadata"
    if meta.exists():
        got = meta.read_text(encoding="utf-8").splitlines()[0].strip()
        assert got == REV["bilge"], f"Bilge revizyonu beklenenden farkli: {got}"
OUT = ROOT / "results"; OUT.mkdir(exist_ok=True)
docs = [json.loads(l) for l in open(ROOT / "data" / "corpus.jsonl", encoding="utf-8")]
queries = [json.loads(l) for l in open(ROOT / "queries" / "queries.jsonl", encoding="utf-8")]
madde_of = [d["madde_id"] for d in docs]
valid = set(madde_of)
for q in queries:
    assert q["gold"] and all(g in valid for g in q["gold"] + q["disputed"]), q["id"]
texts = [d["gomme_metni"] for d in docs]
print(f"{len(docs)} chunk, {len(valid)} madde, {len(queries)} sorgu", flush=True)

def to_madde_ranking(scores):
    order = np.argsort(-np.asarray(scores), kind="stable"); seen = set(); out = []
    for i in order:
        m = madde_of[i]
        if m not in seen: seen.add(m); out.append(m)
    return out

def metrics(rankings, key):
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

results = {}; rankings = {}; latencies = {}

# ---------- BM25 ----------
stem = snowballstemmer.stemmer("turkish")
def tr_lower(s): return s.replace("İ", "i").replace("I", "ı").lower()
def tok_plain(s): return re.findall(r"\w+", tr_lower(s))
def tok_stem(s): return [stem.stemWord(w) for w in tok_plain(s)]
for name, tok in (("BM25 (ham)", tok_plain), ("BM25 (Snowball-TR kök)", tok_stem)):
    t0 = time.perf_counter(); bm = BM25Okapi([tok(t) for t in texts]); idx_s = time.perf_counter() - t0
    rk = []; lat = []
    for q in queries:
        t0 = time.perf_counter(); sc = bm.get_scores(tok(q["query"])); r = to_madde_ranking(sc); lat.append((time.perf_counter() - t0) * 1000); rk.append(r)
    rankings[name] = rk; latencies[name] = lat
    results[name] = {"strict": metrics(rk, "strict"), "lenient": metrics(rk, "lenient"), "latency": lat_stats(lat), "index_s": idx_s, "device": "CPU"}
    print(name, results[name]["strict"], flush=True)

# ---------- yogun modeller ----------
def run_dense(name, model, enc_q, enc_d, dtype_note):
    enc_d(texts[:32]); torch.cuda.synchronize()  # isinma: CUDA/kernel baslatma suresi indeks suresine karismasin
    torch.cuda.reset_peak_memory_stats(); torch.cuda.synchronize()
    t0 = time.perf_counter(); D = enc_d(texts); torch.cuda.synchronize(); idx_s = time.perf_counter() - t0
    D = torch.nn.functional.normalize(D.float(), dim=1)
    for q in queries[:10]: enc_q([q["query"]])  # isinma
    rk = []; lat = []
    for q in queries:
        torch.cuda.synchronize(); t0 = time.perf_counter()
        qe = torch.nn.functional.normalize(enc_q([q["query"]]).float(), dim=1)
        sc = (qe @ D.T)[0]; sc_cpu = sc.cpu().numpy(); r = to_madde_ranking(sc_cpu)
        torch.cuda.synchronize(); lat.append((time.perf_counter() - t0) * 1000); rk.append(r)
    rankings[name] = rk; latencies[name] = lat
    results[name] = {"strict": metrics(rk, "strict"), "lenient": metrics(rk, "lenient"), "latency": lat_stats(lat), "index_s": idx_s,
                     "device": torch.cuda.get_device_name(0), "dtype": dtype_note, "peak_vram_gb": torch.cuda.max_memory_allocated() / 1e9, "dim": int(D.shape[1])}
    print(name, results[name]["strict"], flush=True)
    np.save(OUT / f"emb_{re.sub(r'[^a-z0-9]+','_',name.lower())}.npy", D.cpu().numpy())

m = SentenceTransformer("BAAI/bge-m3", device="cuda", revision=REV["bge-m3"], model_kwargs={"torch_dtype": torch.float16})
run_dense("BGE-M3 (dense)", m,
          lambda x: m.encode(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
          lambda x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), "fp16")
del m; torch.cuda.empty_cache()

_check_bilge(ROOT)
b = SentenceTransformer(str(ROOT / "models" / "Bilge-embedding-1B"), device="cuda", trust_remote_code=True, model_kwargs={"torch_dtype": torch.bfloat16})
run_dense("Bilge-embedding-1B", b,
          lambda x: b.encode_query(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
          lambda x: b.encode_document(x, convert_to_tensor=True, batch_size=8, show_progress_bar=False), "bf16, encode_query/encode_document (resmi onek)")
del b; torch.cuda.empty_cache()

# ---------- hibrit (RRF), ek ----------
def rrf(rks, k=60):
    out = []
    for per_q in zip(*rks):
        s = {}
        for rk in per_q:
            for i, m_ in enumerate(rk): s[m_] = s.get(m_, 0) + 1 / (k + i + 1)
        out.append(sorted(s, key=lambda x: -s[x]))
    return out
for name, parts in (("BM25(kök)+BGE-M3 (RRF)", ["BM25 (Snowball-TR kök)", "BGE-M3 (dense)"]), ("BM25(kök)+Bilge (RRF)", ["BM25 (Snowball-TR kök)", "Bilge-embedding-1B"])):
    rk = rrf([rankings[p] for p in parts]); rankings[name] = rk
    results[name] = {"strict": metrics(rk, "strict"), "lenient": metrics(rk, "lenient"),
                     "latency": {k: sum(results[p]["latency"][k] for p in parts) for k in ("p50_ms", "p95_ms", "mean_ms")}, "note": "gecikme bilesenlerin toplami (olculen degil)"}
    print(name, results[name]["strict"], flush=True)

# ---------- raporlama ----------
gen = {}
for name, rk in rankings.items():
    for g in ("claude", "neon"):
        idx = [i for i, q in enumerate(queries) if q["generator"] == g]
        sub_q = [queries[i] for i in idx]; saved = queries[:]
        queries[:] = sub_q; gen.setdefault(name, {})[g] = metrics([rk[i] for i in idx], "strict"); queries[:] = saved
results_all = {"env": {"gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "transformers": transformers.__version__,
               "sentence_transformers": sentence_transformers.__version__, "python": platform.python_version(),
               "n_chunks": len(docs), "n_madde": len(valid), "n_queries": len(queries), "driver": subprocess.run(["nvidia-smi","--query-gpu=driver_version","--format=csv,noheader"],capture_output=True,text=True).stdout.strip()},
               "systems": results, "by_generator_strict": gen}
(OUT / "results.json").write_text(json.dumps(results_all, ensure_ascii=False, indent=1), encoding="utf-8")
with open(OUT / "per_query.jsonl", "w", encoding="utf-8") as f:
    for i, q in enumerate(queries):
        row = {"id": q["id"], "query": q["query"], "gold": q["gold"], "generator": q["generator"]}
        for name, rk in rankings.items():
            g = set(q["gold"]); pos = next((j for j, m_ in enumerate(rk[i]) if m_ in g), None)
            row[name] = {"rank_of_gold": None if pos is None else pos + 1, "top3": rk[i][:3]}
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
print("YAZILDI", OUT)
