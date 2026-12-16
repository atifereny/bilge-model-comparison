"""Yerel demo: halk diliyle yazilan tuketici derdi -> ilgili mevzuat maddeleri.
Calistirma: python demo/app.py  (http://127.0.0.1:7860). Sorgular kaydedilmez, analitik kapali."""
import os, re, json, pathlib, sys
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"
import numpy as np, torch, snowballstemmer
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
import gradio as gr

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = [json.loads(l) for l in open(ROOT / "data" / "corpus.jsonl", encoding="utf-8")]
TEXTS = [d["gomme_metni"] for d in DOCS]
MADDE = [d["madde_id"] for d in DOCS]
MAX_Q = 500
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
# resmi metin baglantilari: (MevzuatNo, MevzuatTur)
OFFICIAL = {"6502": (6502, 1), "6563": (6563, 1), "6098": (6098, 1), "mesafeli-sozlesmeler-yonetmeligi": (20237, 7),
            "garanti-belgesi-yonetmeligi": (19782, 7), "satis-sonrasi-hizmetler-yonetmeligi": (19783, 7),
            "yenilenmis-urunler-yonetmeligi": (46233, 7), "ticari-reklam-yonetmeligi": (20435, 7)}

# ---- BM25 (Snowball Turkce kok) ----
_stem = snowballstemmer.stemmer("turkish")
def _tok(s): return [_stem.stemWord(w) for w in re.findall(r"\w+", s.replace("İ", "i").replace("I", "ı").lower())]
_bm = BM25Okapi([_tok(t) for t in TEXTS])

# ---- yogun modeller ----
class Dense:
    def __init__(self, name, loader, enc_q, enc_d):
        self.name = name; self.model = loader(); self.enc_q = enc_q
        D = enc_d(self.model, TEXTS); self.D = torch.nn.functional.normalize(D.float(), dim=1)
    def scores(self, q):
        qe = torch.nn.functional.normalize(self.enc_q(self.model, [q]).float(), dim=1)
        return (qe @ self.D.T)[0].cpu().numpy()

ENGINES = {}
def _load():
    dt = torch.float16 if DEVICE == "cuda" else torch.float32
    m3 = lambda: SentenceTransformer("BAAI/bge-m3", device=DEVICE, model_kwargs={"torch_dtype": dt})
    ENGINES["BGE-M3 (önerilen)"] = Dense("bge-m3", m3,
        lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
        lambda m, x: m.encode(x, convert_to_tensor=True, batch_size=16, show_progress_bar=False))
    bp = ROOT / "models" / "Bilge-embedding-1B"
    if bp.exists():
        bdt = torch.bfloat16 if DEVICE == "cuda" else torch.float32
        ENGINES["Bilge-embedding-1B (TÜBİTAK BİLGEM)"] = Dense("bilge", lambda: SentenceTransformer(str(bp), device=DEVICE, trust_remote_code=True, model_kwargs={"torch_dtype": bdt}),
            lambda m, x: m.encode_query(x, convert_to_tensor=True, batch_size=1, show_progress_bar=False),
            lambda m, x: m.encode_document(x, convert_to_tensor=True, batch_size=8, show_progress_bar=False))
    ENGINES["BM25 (anahtar kelime, kök bulmalı)"] = None

def search(query, engine, k=5, include_tbk=True):
    """-> [(madde_id, kanun, madde, baslik, metin, skor|None, kaynak)] en iyi k MADDE (chunk degil)."""
    q = (query or "").strip()
    if not q: return []
    q = q[:MAX_Q]
    eng = ENGINES[engine]
    sc = _bm.get_scores(_tok(q)) if eng is None else eng.scores(q)
    seen, out = set(), []
    for i in np.argsort(-np.asarray(sc), kind="stable"):
        if MADDE[i] in seen or (not include_tbk and MADDE[i].startswith("6098-")): continue
        seen.add(MADDE[i]); d = DOCS[i]
        out.append((MADDE[i], d["kanun"], d["madde"], d["baslik"], d["metin"], None if eng is None else float(sc[i]), d["kaynak"]))
        if len(out) >= k: break
    return out

def _excerpt(t, n=650):
    t = " ".join(t.split())
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0] + " …"

def render(query, engine, k, include_tbk=False):
    if not (query or "").strip(): return "Bir sorun yazın, ilgili maddeleri getireyim."
    res = search(query, engine, int(k), bool(include_tbk))
    parts = []
    for r, (mid, kanun, madde, baslik, metin, score, kaynak) in enumerate(res, 1):
        no, tur = OFFICIAL[kaynak]
        link = f"https://www.mevzuat.gov.tr/mevzuat?MevzuatNo={no}&MevzuatTur={tur}&MevzuatTertip=5"
        head = f"**{r}. {kanun} — {madde.replace('m.', 'Madde ')}" + (f" ({baslik})" if baslik else "") + "**"
        sc = f" · benzerlik {score:.2f}" if score is not None else ""
        parts.append(f"{head}{sc}\n\n> {_excerpt(metin)}\n\n[Resmî metin (mevzuat.gov.tr)]({link})")
    return "\n\n---\n\n".join(parts)

HEADER = """# Derdini halk diliyle anlat, ilgili kanun maddesi gelsin
Tüketici sorununu yaz ("aldığım telefon bozuk çıktı, paramı vermiyorlar" gibi); 6502 sayılı Tüketicinin Korunması Hakkında Kanun ve ilgili mevzuattan en yakın maddeleri getirir.

> ⚠️ **Hukuki tavsiye değildir.** Bu bir arama aracıdır; sonuçlar yanlış veya eksik olabilir. Karar vermeden önce resmî metne ve gerekirse bir avukata başvurun. Mevzuat metni 11.12.2026 tarihlidir.
>
> **Kapsam:** tüketici hukuku (6502, 6563), ilgili yönetmelikler ve TBK'nın yalnız temerrüt ile satış maddeleri. Kira, iş, aile, vergi gibi konular **kapsam dışıdır**; bu konularda gelen sonuçlar alakasızdır. Sistem "cevap yok" diyemez, her zaman en yakın maddeleri gösterir."""
FOOTER = """---
**Built with Bilge** — https://bilge.gov.tr/license. Bilge-embedding-1B, TÜBİTAK BİLGEM'in modelidir; bu çalışma TÜBİTAK veya TÜBİTAK BİLGEM tarafından onaylanmış, test edilmiş veya desteklenmemiştir.
Bu uygulama yazdığınız metni saklamaz. Ölçümler ve yöntem: README.md (158 sorgu, BGE-M3 Recall@1 0.449, Bilge 0.392, BM25 0.272)."""

EXAMPLES = ["buzdolabı 8 ay sonra soğutmayı bıraktı, satıcı kullanım hatası diyor ben ne yapmalıyım",
            "internetten aldığım ayakkabı olmadı, 14 gün içinde iade edebilir miyim, kargo parasını kim öder",
            "Spor salonu üyeliğini iptal ettirmek istiyorum ama taahhüt süresi var, ceza istiyorlar",
            "Hiç üye olmadığım halde her gün reklam SMS'i geliyor, durdurmak istiyorum",
            "Mağazada \"yüzde 50 indirim\" yazıyor ama fiyat bir hafta önce de aynıydı",
            "Yenilenmiş telefon aldım, 14 günde vazgeçebilir miyim"]

def build():
    _load()
    names = list(ENGINES)
    with gr.Blocks(title="Tüketici derdi → kanun maddesi") as demo:
        gr.Markdown(HEADER)
        with gr.Row():
            q = gr.Textbox(label="Derdin nedir?", lines=3, max_lines=6, max_length=MAX_Q, placeholder="Örn: aldığım telefon bozuk çıktı, paramı vermiyorlar", scale=4)
            with gr.Column(scale=1):
                eng = gr.Dropdown(names, value=names[0], label="Arama yöntemi")
                k = gr.Slider(3, 8, value=5, step=1, label="Kaç madde?")
                tbk = gr.Checkbox(value=False, label="Türk Borçlar Kanunu'nu da ara", info="Bireyler arası alışveriş veya borç sorunları için işaretleyin")
        btn = gr.Button("Maddeleri getir", variant="primary")
        out = gr.Markdown()
        gr.Examples(EXAMPLES, inputs=q)
        gr.Markdown(FOOTER)
        btn.click(render, [q, eng, k, tbk], out, api_name="ara")
        q.submit(render, [q, eng, k, tbk], out)
    return demo

if __name__ == "__main__":
    build().launch(server_name="127.0.0.1", server_port=7860, share=False, show_error=False)
