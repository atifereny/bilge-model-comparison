import re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = []
for line in open("results/all_models.md", encoding="utf-8"):
    if not line.startswith("| ") or line.startswith("| Sistem") or line.startswith("|---"):
        continue
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) < 10:
        continue
    if "reranker" in c[0]:
        continue
    r1 = float(c[2])
    m = re.match(r"([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", c[9])
    sig = "*" in c[9]
    d, lo, hi = map(float, m.groups()) if m else (0.0, 0.0, 0.0)
    rows.append((c[0], r1, d, lo, hi, sig, c[9].startswith("(referans)")))
assert len(rows) == 17, len(rows)
rows.sort(key=lambda r: r[1])

fig, ax = plt.subplots(figsize=(10, 7.5))
y = range(len(rows))
for i, (n, r1, d, lo, hi, sig, ref) in enumerate(rows):
    col = "#444444" if ref else ("#c0392b" if d < 0 else "#2e7d32")
    ax.barh(i, r1, color=col, alpha=0.85 if not ref else 1.0, height=0.65)
    if not ref:  # GA, BGE-M3 R@1'ine eklenen fark aralığı
        base = rows[[x[6] for x in rows].index(True)][1]
        ax.errorbar(r1, i, xerr=[[r1 - (base + lo)], [(base + hi) - r1]], color="black", capsize=3, lw=1)
    ax.text(0.005, i, f"{r1:.3f}" + (" *" if sig else ""), va="center", color="white", fontsize=9, fontweight="bold")
base = [x for x in rows if x[6]][0][1]
ax.axvline(base, color="#444444", ls="--", lw=1)
ax.set_yticks(list(y)); ax.set_yticklabels([r[0] for r in rows], fontsize=9)
ax.set_xlabel("Recall@1 (158 sorgu)")
ax.set_xlim(0, 0.7)
ax.set_title("Recall@1: 17 sistem, BGE-M3'e göre (çizgi = BGE-M3)\nÇubuk ucundaki bıyık: BGE-M3'e göre farkın %95 GA'sı; * = Holm sonrası anlamlı", fontsize=11)
fig.tight_layout()
fig.savefig("results/recall_at_1.png", dpi=160)
print("ok")
