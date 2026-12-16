"""Ek sistemler ve hata analizi. results/per_query.jsonl + per_query_extra.jsonl okur, results/extra_analysis.txt yazar."""
import json, random, collections, pathlib, re
ROOT = pathlib.Path(__file__).parent; R = ROOT / "results"
rd = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
base = {q["id"]: q for q in rd(R / "per_query.jsonl")}; ext = {q["id"]: q for q in rd(R / "per_query_extra.jsonl")}
qs = {q["id"]: q for q in rd(ROOT / "queries" / "queries.jsonl")}
docs = rd(ROOT / "data" / "corpus.jsonl"); info = {}
for d in docs: info.setdefault(d["madde_id"], (d["kaynak"], d["madde"], d["baslik"]))
ids = list(base)
S = {"BM25": (base, "BM25 (Snowball-TR kök)"), "BGE-M3": (base, "BGE-M3 (dense)"), "Bilge": (base, "Bilge-embedding-1B"),
     "e5-large": (ext, "multilingual-e5-large"), "Qwen3-0.6B": (ext, "Qwen3-Embedding-0.6B"),
     "BGE-M3+rerank20": (ext, "BGE-M3 + bge-reranker-v2-m3 (ilk 20 parca)"), "Bilge+rerank20": (ext, "Bilge + bge-reranker-v2-m3 (ilk 20 parca)")}
rank = {s: {i: src[i][k]["rank_of_gold"] for i in ids} for s, (src, k) in S.items()}
top1 = {s: {i: src[i][k]["top3"][0] for i in ids} for s, (src, k) in S.items()}
n = len(ids); out = []
def P(*a): out.append(" ".join(str(x) for x in a))
def r1(s, i): return rank[s][i] == 1
def r5(s, i): return bool(rank[s][i]) and rank[s][i] <= 5
random.seed(0); B = 10000
def boot(a, b, f):
    d = [f(a, i) - f(b, i) for i in ids]; est = sum(d) / n; xs = []
    for _ in range(B):
        xs.append(sum(d[random.randrange(n)] for _ in range(n)) / n)
    xs.sort(); return est, xs[int(.025 * B)], xs[int(.975 * B)]
P("== Genel (siki altin, n=%d) ==" % n)
for s in S:
    mrr = sum(1 / rank[s][i] for i in ids if rank[s][i]) / n
    P(f"{s:18} R@1 {sum(r1(s,i) for i in ids)/n:.3f}  R@5 {sum(r5(s,i) for i in ids)/n:.3f}  MRR {mrr:.3f}")
P("\n== Eşli bootstrap farkları (BGE-M3 referans, %95 GA) ==")
for s in ("e5-large", "Qwen3-0.6B", "BGE-M3+rerank20", "Bilge", "Bilge+rerank20"):
    for nm, f in (("R@1", r1), ("R@5", r5)):
        e, lo, hi = boot(s, "BGE-M3", f); P(f"{s} - BGE-M3 {nm}: {e:+.3f} [{lo:+.3f}, {hi:+.3f}]", "ANLAMLI" if lo > 0 or hi < 0 else "belirsiz")
P("\n== Reranker etkisi (BGE-M3 adaylari): R@1 ===")
a = sum(1 for i in ids if r1("BGE-M3", i) and not r1("BGE-M3+rerank20", i)); b = sum(1 for i in ids if not r1("BGE-M3", i) and r1("BGE-M3+rerank20", i))
P(f"reranker R@1'i bozdu: {a} sorgu, düzeltti: {b} sorgu")
a = sum(1 for i in ids if r1("Bilge", i) and not r1("Bilge+rerank20", i)); b = sum(1 for i in ids if not r1("Bilge", i) and r1("Bilge+rerank20", i))
P(f"Bilge+reranker: bozdu {a}, düzeltti {b}")
P("\n== Altın kaynağa göre R@1 (hata nerede?) ==")
def gsrc(i): return info[qs[i]["gold"][0]][0]
by = collections.defaultdict(list)
for i in ids: by[gsrc(i)].append(i)
for k, v in sorted(by.items(), key=lambda x: -len(x[1])):
    P(f"{k[:44]:44} n={len(v):3}", {s: round(sum(r1(s, i) for i in v) / len(v), 2) for s in ("BM25", "BGE-M3", "Bilge", "e5-large")})
P("\n== Sorgu uzunluğu (kelime) R@1 ==")
def bucket(i):
    w = len(qs[i]["query"].split()); return "<=8" if w <= 8 else ("9-14" if w <= 14 else ">=15")
by = collections.defaultdict(list)
for i in ids: by[bucket(i)].append(i)
for k in ("<=8", "9-14", ">=15"):
    v = by[k]; P(f"{k:5} n={len(v):3}", {s: round(sum(r1(s, j) for j in v) / len(v), 2) for s in ("BM25", "BGE-M3", "Bilge", "e5-large")})
P("\n== Hata türü: BGE-M3 ve Bilge R@1 kaçıranlar, ilk sıradaki madde nereden? ==")
def kind(s, i):
    t = top1[s][i]; g = qs[i]["gold"]; ts = info[t][0]
    if t in qs[i]["disputed"]: return "tartışmalı-altın (geçerli olabilir)"
    if any(info[x][0] == ts and abs(int(re.sub(r"\D", "", str(info[x][1]) or "0") or 0) - int(re.sub(r"\D", "", str(info[t][1]) or "0") or 0)) <= 1 for x in g): return "komşu madde (aynı kaynak, ±1)"
    if any(info[x][0] == ts for x in g): return "aynı kaynak, uzak madde"
    if ts == "6098" and not any(info[x][0] == "6098" for x in g): return "TBK maddesi (altın TBK değil)"
    return "başka mevzuat"
for s in ("BGE-M3", "Bilge", "e5-large"):
    c = collections.Counter(kind(s, i) for i in ids if not r1(s, i)); P(s, "kaçıran", sum(c.values()), dict(c))
P("\n== Ortak hatalar: hiçbir sistemin ilk 5'te bulamadığı sorgular ==")
allmiss = [i for i in ids if not any(r5(s, i) for s in ("BM25", "BGE-M3", "Bilge", "e5-large"))]
P("sayı:", len(allmiss))
for i in allmiss:
    g = qs[i]["gold"][0]; P(f"- {i} | {qs[i]['query'][:110]} | altın: {info[g][0][:28]} m.{info[g][1]} | BGE-M3 ilk: {info[top1['BGE-M3'][i]][0][:28]} m.{info[top1['BGE-M3'][i]][1]}")
P("\n== En çok yanlış 'çekim' yapan maddeler (BGE-M3 R@1 kaçıran, ilk sıra) ==")
c = collections.Counter(top1["BGE-M3"][i] for i in ids if not r1("BGE-M3", i))
for t, k in c.most_common(8): P(k, info[t][0][:40], "m." + str(info[t][1]), "|", str(info[t][2])[:50])
open(R / "extra_analysis.txt", "w", encoding="utf-8").write("\n".join(out)); print("\n".join(out))
