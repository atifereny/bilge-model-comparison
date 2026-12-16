"""Tek model kosucusu: python run_model.py <anahtar>. Sonucu results/models/<anahtar>.json yazar.
Her model kendi resmi sorgu/belge istemiyle, sabit revizyonla (taranmis kod) koşulur."""
import json, sys, time, statistics, pathlib
import numpy as np, torch
from sentence_transformers import SentenceTransformer

SPECS = {
 "embeddinggemma-2": dict(id="google/embeddinggemma-2", rev="f9972ac22e696a105c482202646979e33e4b5a1e", dtype=torch.bfloat16, remote=False,
     q=lambda m, x: m.encode(x, prompt_name="SearchQuery", convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, prompt_name="Document", convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="bf16, prompt_name SearchQuery/Document (resmi)"),
 "gte-multilingual-base": dict(id="Alibaba-NLP/gte-multilingual-base", rev="6dde5e2ebcac02a5459a3cf310346901fa1dc8ff", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16, onek yok (resmi), transformers yerel destek"),
 "f2llm-v2-4b": dict(id="codefuse-ai/F2LLM-v2-4B", rev="3e5652543fb453386a9bba24d82702da4f3a0427", dtype=torch.bfloat16, remote=False,
     q=lambda m, x: m.encode_query(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode_document(x, convert_to_tensor=True, batch_size=4, show_progress_bar=False), note="bf16, encode_query/encode_document (resmi)"),
 "jina-v5-text-small": dict(id="jinaai/jina-embeddings-v5-text-small", rev="dd76d535f5447ca3897a9c893fb1e612ead98192", dtype=torch.bfloat16, remote=True,
     q=lambda m, x: m.encode(sentences=x, task="retrieval", prompt_name="query", convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(sentences=x, task="retrieval", prompt_name="document", convert_to_tensor=True, batch_size=8, show_progress_bar=False), note="bf16, task=retrieval, prompt_name query/document (resmi), CC-BY-NC-4.0"),
 "jina-v5-text-nano": dict(id="jinaai/jina-embeddings-v5-text-nano", rev="8a7f00aac812071b69403df470f1038ec85f8925", dtype=torch.bfloat16, remote=True,
     q=lambda m, x: m.encode(sentences=x, task="retrieval", prompt_name="query", convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(sentences=x, task="retrieval", prompt_name="document", convert_to_tensor=True, batch_size=8, show_progress_bar=False), note="bf16, task=retrieval, prompt_name query/document (resmi), CC-BY-NC-4.0"),
 "ytu-ce-cosmos-e5-large": dict(id="ytu-ce-cosmos/turkish-e5-large", rev="02e2362d503bbdeafcb17143b2165c0743f9fdb1", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(["Instruct: Given a Turkish search query, retrieve relevant passages written in Turkish that best answer the query\nQuery: " + t for t in x], convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16, sorgu 'Instruct: ...\nQuery: ' (model kartindaki Turkce arama gorevi), belge onekisiz (model karti)"),
 "snowflake-arctic-embed-l-v2": dict(id="Snowflake/snowflake-arctic-embed-l-v2.0", rev="ac6544c8a46e00af67e330e85a9028c66b8cfd9a", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(x, prompt_name="query", convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16, prompt_name=query (resmi), belge onekisiz"),
 "qwen3-embedding-4b": dict(id="Qwen/Qwen3-Embedding-4B", rev="5cf2132abc99cad020ac570b19d031efec650f2b", dtype=torch.bfloat16, remote=False,
     extra=dict(tokenizer_kwargs={"padding_side": "left"}),
     q=lambda m, x: m.encode(x, prompt_name="query", convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=4, show_progress_bar=False), note="bf16, prompt_name=query (resmi, Ingilizce talimat), padding_side=left"),
 "multilingual-e5-base": dict(id="intfloat/multilingual-e5-base", rev="d128750597153bb5987e10b1c3493a34e5a4502a", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(["query: " + t for t in x], convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(["passage: " + t for t in x], convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16, 'query: '/'passage: ' oneki (resmi)"),
 "granite-278m-multilingual": dict(id="ibm-granite/granite-embedding-278m-multilingual", rev="a9cb5338491faf32b73dd17b714a31821c021bbf", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16, onek yok (resmi)"),
 "multilingual-e5-small": dict(id="intfloat/multilingual-e5-small", rev="614241f622f53c4eeff9890bdc4f31cfecc418b3", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(["query: " + t for t in x], convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(["passage: " + t for t in x], convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16, 'query: '/'passage: ' oneki (resmi)"),
 "bge-m3": dict(id="BAAI/bge-m3", rev="5617a9f61b028005a4858fdac845db406aefb181", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16 (yalniz M15 deneyi icin)"),
 "e5-large": dict(id="intfloat/multilingual-e5-large", rev="3d7cfbdacd47fdda877c5cd8a79fbcc4f2a574f3", dtype=torch.float16, remote=False,
     q=lambda m, x: m.encode(["query: " + t for t in x], convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode(["passage: " + t for t in x], convert_to_tensor=True, batch_size=16, show_progress_bar=False), note="fp16 (yalniz M15 deneyi icin)"),
 "bilge": dict(id="models/Bilge-embedding-1B", rev=None, dtype=torch.bfloat16, remote=True,
     q=lambda m, x: m.encode_query(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
     d=lambda m, x: m.encode_document(x, convert_to_tensor=True, batch_size=8, show_progress_bar=False), note="bf16, resmi onek (yalniz M15 deneyi icin)"),
 "jina-v3-hf": dict(id="jinaai/jina-embeddings-v3-hf", rev="d18862d9a48706220815554fac3ebb4dfa46fc28", dtype=torch.bfloat16, remote=False, native_jina=True,
     note="bf16, transformers yerel (jina_embeddings_v3), retrieval_query/retrieval_passage LoRA adaptorleri, ortalama havuzlama (resmi hf portu), CC-BY-NC-4.0"),
}
key = sys.argv[1]; S = SPECS[key]
ROOT = pathlib.Path(__file__).parent; OUT = ROOT / "results" / "models"; OUT.mkdir(parents=True, exist_ok=True)
docs = [json.loads(l) for l in open(ROOT / "data" / "corpus.jsonl", encoding="utf-8")]
queries = [json.loads(l) for l in open(ROOT / "queries" / "queries.jsonl", encoding="utf-8")]
madde_of = [d["madde_id"] for d in docs]; texts = [d["gomme_metni"] for d in docs]

def to_madde_ranking(scores):
    order = np.argsort(-np.asarray(scores), kind="stable"); seen = set(); out = []
    for i in order:
        m = madde_of[i]
        if m not in seen: seen.add(m); out.append(m)
    return out
def metrics(rankings, k):
    r1 = r5 = r10 = mrr = 0.0
    for q, rk in zip(queries, rankings):
        g = set(q["gold"]) if k == "strict" else set(q["gold"]) | set(q["disputed"])
        pos = next((i for i, m in enumerate(rk) if m in g), None)
        if pos is not None: r1 += pos < 1; r5 += pos < 5; r10 += pos < 10; mrr += 1 / (pos + 1)
    n = len(queries); return {"recall@1": r1/n, "recall@5": r5/n, "recall@10": r10/n, "mrr": mrr/n}
def pctl(xs, p): xs = sorted(xs); return xs[min(len(xs)-1, int(round(p/100*(len(xs)-1))))]

if S.get("native_jina"):
    from transformers import AutoModel, AutoTokenizer
    m = AutoModel.from_pretrained(S["id"], revision=S["rev"], dtype=S["dtype"])
    for t in ("retrieval_query", "retrieval_passage"):
        m.load_adapter(S["id"], adapter_name=t, adapter_kwargs={"subfolder": t, "revision": S["rev"]})
    m = m.to("cuda").eval(); tok = AutoTokenizer.from_pretrained(S["id"], revision=S["rev"])
    def _enc(task, x, bs):
        m.set_adapter(task); outs = []
        for i in range(0, len(x), bs):
            e = tok(x[i:i + bs], padding=True, truncation=True, max_length=1024, return_tensors="pt").to("cuda")
            with torch.no_grad(): h = m(**e).last_hidden_state
            a = e["attention_mask"].unsqueeze(-1); outs.append(((h * a).sum(1) / a.sum(1)).float())
        return torch.cat(outs)
    S["q"] = lambda mm, x: _enc("retrieval_query", x, 1)
    S["d"] = lambda mm, x: _enc("retrieval_passage", x, 8)
else:
    m = SentenceTransformer(S["id"], device="cuda", revision=S["rev"], trust_remote_code=S["remote"],
                            **{**S.get("extra", {}), "model_kwargs": {"torch_dtype": S["dtype"], **S.get("extra", {}).get("model_kwargs", {})}})
S["d"](m, texts[:16]); torch.cuda.synchronize(); torch.cuda.reset_peak_memory_stats()
t0 = time.perf_counter(); D = S["d"](m, texts); torch.cuda.synchronize(); idx_s = time.perf_counter() - t0
D = torch.nn.functional.normalize(D.float(), dim=1)
for q in queries[:10]: S["q"](m, [q["query"]])
rk = []; lat = []
for q in queries:
    torch.cuda.synchronize(); t0 = time.perf_counter()
    qe = torch.nn.functional.normalize(S["q"](m, [q["query"]]).float(), dim=1)
    sc = (qe @ D.T)[0].cpu().numpy(); r = to_madde_ranking(sc)
    torch.cuda.synchronize(); lat.append((time.perf_counter() - t0) * 1000); rk.append(r)
res = {"key": key, "model": S["id"], "revision": S["rev"], "note": S["note"], "dim": int(D.shape[1]), "strict": metrics(rk, "strict"), "lenient": metrics(rk, "lenient"),
       "latency": {"p50_ms": statistics.median(lat), "p95_ms": pctl(lat, 95), "mean_ms": statistics.mean(lat)}, "index_s": idx_s,
       "peak_vram_gb": torch.cuda.max_memory_allocated()/1e9, "gpu": torch.cuda.get_device_name(0), "dtype": str(S["dtype"]),
       "per_query": [{"id": q["id"], "rank_of_gold": next((j+1 for j, mm in enumerate(r) if mm in set(q["gold"])), None), "top3": r[:3]} for q, r in zip(queries, rk)]}
import os
if os.environ.get("M15"):
    # Ayri deney (ana korpus ve sonuclar degismez): m.15'in istisna listesi maddelere bolunup yalniz o parca yeniden gomulur.
    import re
    IDX = next(i for i, d_ in enumerate(docs) if d_["madde_id"] == "mesafeli-sozlesmeler-yonetmeligi-m15")
    head, lead = docs[IDX]["gomme_metni"].split("\n", 1)[0], docs[IDX]["metin"]
    parts = re.split(r" (?=[a-zçğ]\) )", lead)
    assert len(parts) == 10 and parts[1].startswith("a) ") and parts[-1].startswith("ğ) "), len(parts)
    new_texts = [head + "\n" + parts[0] + " " + p_ for p_ in parts[1:]]
    NEW = S["d"](m, new_texts)
    D2 = torch.cat([D[:IDX], D[IDX + 1:], torch.nn.functional.normalize(NEW.float(), dim=1)])
    madde2 = madde_of[:IDX] + madde_of[IDX + 1:] + [madde_of[IDX]] * len(new_texts)
    def rank2(sc):
        order = np.argsort(-np.asarray(sc), kind="stable"); seen = set(); out = []
        for i in order:
            if madde2[i] not in seen: seen.add(madde2[i]); out.append(madde2[i])
        return out
    rk2 = []
    for q in queries:
        qe = torch.nn.functional.normalize(S["q"](m, [q["query"]]).float(), dim=1)
        rk2.append(rank2((qe @ D2.T)[0].cpu().numpy()))
    M15Q = [q["id"] for q in queries if "mesafeli-sozlesmeler-yonetmeligi-m15" in q["gold"]]
    gr = lambda q, r: next((j + 1 for j, mm in enumerate(r) if mm in set(q["gold"])), None)
    out15 = {"key": key, "bolunen_parca_sayisi": len(new_texts), "strict_once": metrics(rk, "strict"), "strict_sonra": metrics(rk2, "strict"),
             "m15_sorgulari": {q["id"]: {"once": gr(q, a), "sonra": gr(q, b)} for q, a, b in zip(queries, rk, rk2) if q["id"] in M15Q},
             "diger_sorgu_degisimi": {"bozuldi": sum(1 for q, a, b in zip(queries, rk, rk2) if q["id"] not in M15Q and (gr(q, a) == 1) and gr(q, b) != 1),
                                      "duzeldi": sum(1 for q, a, b in zip(queries, rk, rk2) if q["id"] not in M15Q and (gr(q, a) != 1) and gr(q, b) == 1)}}
    (ROOT / "results" / "m15").mkdir(exist_ok=True)
    (ROOT / "results" / "m15" / f"{key}.json").write_text(json.dumps(out15, ensure_ascii=False, indent=1), encoding="utf-8")
    print("M15", key, json.dumps(out15["m15_sorgulari"]), out15["strict_once"]["recall@1"], "->", out15["strict_sonra"]["recall@1"], out15["diger_sorgu_degisimi"], flush=True)
    raise SystemExit
(OUT / f"{key}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print("SONUC", key, json.dumps(res["strict"]), "p50", round(res["latency"]["p50_ms"], 1), "vram", round(res["peak_vram_gb"], 1), flush=True)
