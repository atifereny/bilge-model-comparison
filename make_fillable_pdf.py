"""hukukcu_sorular.pdf -> tiklanabilir form (her soruda Dogru/Kismen/Yanlis onay kutusu + not kutusu).
Kullanim: python make_fillable_pdf.py   (girdi ../hukukcu_sorular.pdf, cikti ../hukukcu_sorular_doldurulabilir.pdf)
Doldurulmus PDF'ten cevaplari almak icin: python read_pdf_answers.py <doldurulmus.pdf>"""
import re, pathlib, pymupdf
ROOT = pathlib.Path(__file__).parent.parent
src, dst = ROOT / "hukukcu_sorular.pdf", ROOT / "hukukcu_sorular_doldurulabilir.pdf"
doc = pymupdf.open(src); n = 0
nos = [int(x) for page in doc for x in re.findall(r"^Soru (\d+)$", page.get_text(), re.M)]  # bir sorunun secenekleri sonraki sayfaya tasabilir: sira ile eslestir
slots = []  # (sayfa, [3 kutu], not satiri)
for page in doc:
    boxes = sorted(page.search_for("☐"), key=lambda r: (round(r.y0), r.x0))
    notes = sorted(page.search_for("Not / daha uygun madde:"), key=lambda r: r.y0)
    assert len(boxes) == 3 * len(notes), page.number
    slots += [(page, boxes[3 * i:3 * i + 3], nr) for i, nr in enumerate(notes)]
assert len(nos) == len(slots) == 50, (len(nos), len(slots))
for no, (page, bx, nr) in zip(nos, slots):
    for val, r in zip(("D", "K", "Y"), bx):
        page.draw_rect(pymupdf.Rect(r.x0 - 1, r.y0, r.x0 + 11, r.y1 + 1), color=None, fill=(1, 1, 1))  # duz kutuyu ort
        page.draw_rect(pymupdf.Rect(r.x0, r.y0 + 1, r.x0 + 10, r.y0 + 11), color=(0, 0, 0), fill=(1, 1, 1), width=0.8)  # gorunur bos kutu
        w = pymupdf.Widget(); w.field_type = pymupdf.PDF_WIDGET_TYPE_CHECKBOX; w.field_name = f"q{no}_{val}"
        w.rect = pymupdf.Rect(r.x0, r.y0 + 1, r.x0 + 10, r.y0 + 11); w.border_color = (0, 0, 0); w.field_value = False; page.add_widget(w)
    t = pymupdf.Widget(); t.field_type = pymupdf.PDF_WIDGET_TYPE_TEXT; t.field_name = f"not{no}"
    t.rect = pymupdf.Rect(nr.x1 + 4, nr.y0 - 1, page.rect.x1 - 30, nr.y1 + 2); t.border_color = (0.6, 0.6, 0.6); t.text_fontsize = 9
    page.add_widget(t); n += 1
doc.save(dst, garbage=3, deflate=True); print("soru:", n, "->", dst)
