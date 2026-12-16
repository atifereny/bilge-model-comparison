import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = []
for line in open("results/all_models.md", encoding="utf-8"):
    if not line.startswith("| ") or line.startswith("| Sistem") or line.startswith("|---"):
        continue
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) < 11 or "reranker" in c[0]:
        continue
    def diff(s):
        if s.startswith("(referans)"): return "referans"
        m = re.match(r"([+-][\d.]+) \[([+-][\d.]+), ([+-][\d.]+)\]", s)
        return f"{m.group(1)}  [{m.group(2)}, {m.group(3)}]" + (" *" if "*" in s else "")
    rows.append([c[0], c[1], c[2], c[3], c[5], c[7], c[8], diff(c[9]), diff(c[10])])
assert len(rows) == 17
hdr = ["Sistem", "Lisans", "R@1", "R@5", "MRR", "p50 ms", "VRAM GB", "R@1 farkı [%95 GA]", "R@5 farkı [%95 GA]"]
fig, ax = plt.subplots(figsize=(17, 8.2)); ax.axis("off")
t = ax.table(cellText=rows, colLabels=hdr, loc="center", cellLoc="center", colWidths=[.25, .125, .045, .045, .045, .055, .07, .155, .155])
t.auto_set_font_size(False); t.set_fontsize(9); t.scale(1, 1.75)
for (r, c_), cell in t.get_celld().items():
    cell.set_edgecolor("#dddddd")
    if r == 0: cell.set_facecolor("#263238"); cell.set_text_props(color="white", weight="bold")
    else:
        name = rows[r - 1][0]
        cell.set_facecolor("#fff3cd" if name.startswith("BGE-M3") else "#e3f2fd" if name.startswith("Bilge") else ("#f7f7f7" if r % 2 else "white"))
        if c_ == 0: cell._loc = "left"; cell.PAD = 0.03; cell.set_text_props(weight="bold" if name.startswith(("BGE-M3", "Bilge")) else "normal")
        if c_ in (7, 8) and rows[r - 1][c_].endswith("*"): cell.set_text_props(weight="bold", color="#b71c1c")
ax.set_title("Türkçe tüketici hukuku madde arama: 17 sistem (158 sorgu, sıkı gold; R@1'e göre sıralı)", fontsize=13, weight="bold", pad=8)
fig.text(0.5, 0.045, "Sarı = BGE-M3 (referans), mavi = Bilge-embedding-1B. Fark sütunları BGE-M3'e göredir; GA: ortak bootstrap (10 000). * = Holm düzeltmesinden sonra da anlamlı (p<0,05; 32 test).\nSorgular sentetiktir; hiçbir model R@1'de BGE-M3'ten anlamlı iyi değildir. Süreler RTX 5070 Ti, tek sorgu; model başına resmi istemler, sabit revizyonlar.", ha="center", fontsize=8.5, color="#444")
fig.savefig("results/model_table.png", dpi=170, bbox_inches="tight", facecolor="white"); print("ok")
