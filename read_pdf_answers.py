"""Doldurulmus PDF'ten cevaplari validation/cevaplar.txt'ye yazar ("N: D|K|Y not"). Kullanim: python read_pdf_answers.py <doldurulmus.pdf>
Bir soruda birden fazla kutu isaretliyse o soru yazilmaz, uyari verilir."""
import sys, re, pathlib, pymupdf
ROOT = pathlib.Path(__file__).parent; ticks = {}; notes = {}
for page in pymupdf.open(sys.argv[1]):
    for w in page.widgets():
        m = re.fullmatch(r"q(\d+)_([DKY])", w.field_name)
        if m and w.field_value not in (False, "Off", None, ""): ticks.setdefault(int(m.group(1)), []).append(m.group(2))
        elif w.field_name.startswith("not") and w.field_value: notes[int(w.field_name[3:])] = w.field_value
ans = {n: v[0] for n, v in ticks.items() if len(v) == 1}
print("isaretlenen:", len(ans), "/ 50; eksik:", sorted(set(range(1, 51)) - set(ans)), "; birden cok isaret:", {n: v for n, v in ticks.items() if len(v) > 1})
out = ROOT / "validation" / ("cevaplar.txt" if len(sys.argv) < 3 else sys.argv[2])
out.write_text("\n".join(f"{n}: {ans[n]} {notes.get(n, '')}".rstrip() for n in sorted(ans)) + "\n", encoding="utf-8"); print("yazildi", out)
