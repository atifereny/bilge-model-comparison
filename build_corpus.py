"""PDF -> data/corpus.jsonl. Madde bazli; uzun maddeler fikra gruplarina bolunur (madde_id ile geri eslenir)."""
import pymupdf, re, json, pathlib, sys
ROOT = pathlib.Path(__file__).parent
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "corpus.jsonl"
# kisa ad, dosya, (madde araliklari | None = hepsi)
DOCS = [
    ("6502", "6502 sayılı Tüketicinin Korunması Hakkında Kanun", None),
    ("6563", "6563 sayılı Elektronik Ticaretin Düzenlenmesi Hakkında Kanun", None),
    ("6098", "6098 sayılı Türk Borçlar Kanunu", [(112, 126), (207, 281)]),
    ("mesafeli-sozlesmeler-yonetmeligi", "Mesafeli Sözleşmeler Yönetmeliği", None),
    ("garanti-belgesi-yonetmeligi", "Garanti Belgesi Yönetmeliği", None),
    ("satis-sonrasi-hizmetler-yonetmeligi", "Satış Sonrası Hizmetler Yönetmeliği", None),
    ("yenilenmis-urunler-yonetmeligi", "Yenilenmiş Ürünler Hakkında Yönetmelik", None),
    ("ticari-reklam-yonetmeligi", "Ticari Reklam ve Haksız Ticari Uygulamalar Yönetmeliği", None),
]
MAX = 1500
HEAD = re.compile(r"(?m)^[ \t]*((?:GEÇİCİ\s+|EK\s+)?MADDE)\s+(\d+)(?:\s*/\s*([A-ZÇĞİÖŞÜ]))?\s*[-–—−‒]\s*")
AMEND = re.compile(r"\((?:Değişik|Ek|Mülga|İptal|Yeniden düzenleme|Başlığı ile birlikte değişik|Mülga|Ek cümle|Değişik cümle)[^)]*\)\s*")

def pdf_text(path):
    """Govde metni: ust simge (dipnot numarasi) ve govdeden kucuk yazi (sayfa alti dipnot metni) atilir."""
    d = pymupdf.open(path); pages = [p.get_text("dict")["blocks"] for p in d]
    cnt = {}
    for bl in pages:
        for b in bl:
            for l in b.get("lines", []):
                for s in l["spans"]: cnt[round(s["size"], 1)] = cnt.get(round(s["size"], 1), 0) + len(s["text"].strip())
    body = max(cnt, key=cnt.get); out = []
    for pi, bl in enumerate(pages):
        H = d[pi].rect.height; lines = [l for b in bl for l in b.get("lines", [])]
        cut = len(lines)  # sayfa alti dipnot bolgesi: ilk satir basi kucuk rakam isareti (y > %60) -> sayfa sonuna kadar atilir
        for k, l in enumerate(lines):
            sp = [s for s in l["spans"] if s["text"].strip()]
            if sp and l["bbox"][1] > 0.6 * H and sp[0]["size"] <= 8.5 and sp[0]["text"].strip().isdigit() and len(sp) > 1:
                cut = k; break
        for l in lines[:cut]:
            out.append("".join(s["text"] for s in l["spans"] if not (s["flags"] & 1) and s["size"] >= body - 0.4 and s["size"] > 8.5))
        if any(HEAD.match(" ".join(x["text"] for x in l["spans"])) for l in lines[cut:]):
            print("UYARI: dipnot bolgesinde MADDE basligi var, sayfa", pi + 1, file=sys.stderr)
    return "\n".join(out)

OUTLINE = re.compile(r"^\s*(?:[IVXLC]+|[A-ZÇĞİÖŞÜ]|\d+|[a-zçğıöşü])\.\s")

def clean(s):
    # numara/bent harfi + yalniz degisiklik isaretleri (icinde Mulga veya iptal gecen) -> madde govdesi yok, etiketle birlikte at
    def _dead(m):
        return "" if re.search(r"Mülga|iptal", m.group(2)) else m.group(0)
    s = re.sub(r"(?<![\wçğıöşüÇĞİÖŞÜ])(\(\d+\)|[a-zçğıöşü]\))\s*((?:\([^)]*\)\s*)+)(?=\(\d+\)|(?<![\wçğıöşü])[a-zçğıöşü]\)|\s*$|\s*\n)", _dead, s)
    s = AMEND.sub("", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\s*\n\s*", " ", s)
    return s.strip()

def prev_line(text, pos):
    """pos'tan hemen onceki satir (bos satir varsa bos doner; baslik yoksa govdeden satir silinmesin)."""
    head = text[:pos].rstrip(" \t")
    if head.endswith("\n"): head = head[:-1]
    return clean(head.rsplit("\n", 1)[-1])

def articles(text):
    ms = list(HEAD.finditer(text))
    for i, m in enumerate(ms):
        end = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        body = text[m.end():end]
        if i + 1 < len(ms):  # sonraki maddenin basligi bu maddenin govdesine tasmasin
            nxt = prev_line(text, ms[i + 1].start())
            tail = body.rstrip().rsplit("\n", 1)
            if len(tail) == 2 and clean(tail[1]) == nxt: body = tail[0]
        if i + 1 == len(ms):  # son madde: degisiklik tablolari / ekler kesilir
            k = re.search(r"yürütür\.", body)
            if k: body = body[:k.end()]
        body = re.sub(r"(?s)\n[ \t]*[A-ZÇĞİÖŞÜ]+(?: [A-ZÇĞİÖŞÜ]+)? (?:KISIM|BÖLÜM|AYIRIM)\b.*$", "", body)  # kisim/bolum basligi tasmasi
        lines = body.rstrip().split("\n")  # sonraki maddenin ust baslik satirlari (A. / 2. / II.) govdeye tasmasin
        while len(lines) > 1 and len(lines[-1].strip()) < 100 and OUTLINE.match(lines[-1]) and not lines[-1].rstrip().endswith((".", ";", ":", ",")): lines.pop()
        body = "\n".join(lines)
        # onceki satir = baslik (madde basliginin ustunde)
        title = prev_line(text, m.start())
        if len(title) > 120 or title.endswith((".", ",", ";", ":")): title = ""
        yield m.group(1), int(m.group(2)), m.group(3), title, body

def split(body):
    parts = re.split(r"(?=(?:^|\n)\s*\(\d+\)\s)", body)
    chunks, cur = [], ""
    for p in (clean(x) for x in parts if x.strip()):
        while len(p) > MAX:  # tek fikra bile uzunsa cumle sinirindan kes
            k = p.rfind(". ", 0, MAX); k = k + 1 if k > 200 else (p.rfind(" ", 0, MAX) or MAX)
            if cur: chunks.append(cur); cur = ""
            chunks.append(p[:k].strip()); p = p[k:].strip()
        if cur and len(cur) + len(p) > MAX:
            chunks.append(cur); cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur: chunks.append(cur)
    return chunks

rows, stats = [], {}
for key, name, ranges in DOCS:
    text = pdf_text(RAW / f"{key}.pdf")
    n = 0
    for kind, no, suf, title, body in articles(text):
        if ranges and not (kind == "MADDE" and any(a <= no <= b for a, b in ranges)): continue
        label = ("Geçici madde " if kind.startswith("GEÇ") else "Ek madde " if kind.startswith("EK") else "m.") + str(no) + (f"/{suf}" if suf else "")
        mid = f"{key}-{label.replace(' ', '').replace('.', '')}".lower()
        full = clean(body)
        if len(full) < 25 or re.fullmatch(r"\(?mülga.*", full.lower()): continue  # mulga / bos
        for j, ch in enumerate(split(body) if len(full) > MAX else [full]):
            rows.append({"id": f"{mid}#{j}" if len(full) > MAX else mid, "madde_id": mid, "kaynak": key, "kanun": name,
                         "madde": label, "baslik": title, "metin": ch,
                         "gomme_metni": f"{name}, {label}" + (f" ({title})" if title else "") + f"\n{ch}"})
        n += 1
    stats[key] = n
OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
print("madde:", stats, "| chunk:", len(rows))
