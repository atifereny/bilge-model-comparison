import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import app
app._load()
pq = {json.loads(l)["id"]: json.loads(l) for l in open(app.ROOT/"results"/"per_query.jsonl", encoding="utf-8")}
qs = {json.loads(l)["id"]: json.loads(l) for l in open(app.ROOT/"queries"/"queries.jsonl", encoding="utf-8")}
names = {"BGE-M3 (dense)": "BGE-M3 (önerilen)", "Bilge-embedding-1B": "Bilge-embedding-1B (TÜBİTAK BİLGEM)", "BM25 (Snowball-TR kök)": "BM25 (anahtar kelime, kök bulmalı)"}
ok = tot = 0
for qid in ["c002","c021","c043","c065","c057","c077","n041","n060","c013","n075"]:
    for bench, demo in names.items():
        got = [r[0] for r in app.search(qs[qid]["query"], demo, 3, True)]; exp = pq[qid][bench]["top3"]
        tot += 1; ok += got == exp
        if got != exp: print("FARK", qid, bench, "demo:", got, "bench:", exp)
print("TUTARLILIK top3:", ok, "/", tot)
md = app.render("aldığım telefon bozuk çıktı, paramı vermiyorlar", "BGE-M3 (önerilen)", 3); print(md[:900])
print("bos sorgu:", app.render("   ", "BGE-M3 (önerilen)", 5))
print("uzun sorgu ok:", len(app.search("a "*2000, "BGE-M3 (önerilen)", 3)))
