import json, random, collections, pathlib
ROOT = pathlib.Path(__file__).parent
pq = [json.loads(l) for l in open(ROOT/"results"/"per_query.jsonl", encoding="utf-8")]
qs = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT/"queries"/"queries.jsonl", encoding="utf-8")}
S = ["BM25 (Snowball-TR kök)", "BGE-M3 (dense)", "Bilge-embedding-1B"]
def m(k): return {"r1": k==1, "r5": bool(k) and k<=5, "mrr": 1/k if k else 0.0}
vals = {s: [m(q[s]["rank_of_gold"]) for q in pq] for s in S}
random.seed(0); n = len(pq); B = 10000
def boot(a, b, key):
    d = [vals[a][i][key] - vals[b][i][key] for i in range(n)]
    est = sum(d)/n; xs = []
    for _ in range(B):
        idx = [random.randrange(n) for _ in range(n)]; xs.append(sum(d[i] for i in idx)/n)
    xs.sort(); return est, xs[int(0.025*B)], xs[int(0.975*B)]
for a, b in (("BGE-M3 (dense)", "Bilge-embedding-1B"), ("Bilge-embedding-1B", "BM25 (Snowball-TR kök)"), ("BGE-M3 (dense)", "BM25 (Snowball-TR kök)")):
    for key in ("r1", "r5", "mrr"):
        e, lo, hi = boot(a, b, key); print(f"FARK {a} - {b} {key}: {e:+.3f} [95% GA {lo:+.3f}, {hi:+.3f}]", "ANLAMLI" if lo > 0 or hi < 0 else "belirsiz")
# her sistem icin tek basina R@1 / MRR guven araligi
for s in S:
    for key in ("r1", "mrr"):
        xs = []
        for _ in range(B):
            idx = [random.randrange(n) for _ in range(n)]; xs.append(sum(vals[s][i][key] for i in idx)/n)
        xs.sort(); print(f"GA {s} {key}: {sum(v[key] for v in vals[s])/n:.3f} [{xs[int(.025*B)]:.3f}, {xs[int(.975*B)]:.3f}]")
# uslup kirilimi (yalniz neon sorgulari uslup etiketli) ve uretici
print("--- uslup (neon) R@1 / n ---")
by = collections.defaultdict(list)
for i, q in enumerate(pq):
    st = qs[q["id"]]["uslup"] or "claude(etiketsiz)"; by[st].append(i)
for st, idx in sorted(by.items()):
    print(st, len(idx), {s: round(sum(vals[s][i]["r1"] for i in idx)/len(idx), 3) for s in S})
# ortak hatalar
print("--- tum sistemlerin ilk 5te kacirdigi sorgu sayisi:", sum(1 for i in range(n) if not any(vals[s][i]["r5"] for s in S)))
print("--- Bilge'nin kacirip BGE-M3'un buldugu (R@5):", sum(1 for i in range(n) if vals[S[1]][i]["r5"] and not vals[S[2]][i]["r5"]), "| tersi:", sum(1 for i in range(n) if vals[S[2]][i]["r5"] and not vals[S[1]][i]["r5"]))
print("--- ornek hatalar (Bilge R@1 yok, BGE-M3 R@1 var) ---")
k=0
for i,q in enumerate(pq):
    if vals[S[1]][i]["r1"] and not vals[S[2]][i]["r1"] and k<5:
        k+=1; print(q["id"], q["query"][:90], "| gold:", q["gold"], "| Bilge top3:", q[S[2]]["top3"])
