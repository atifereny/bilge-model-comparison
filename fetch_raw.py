"""Mevzuat PDF'lerini mevzuat.gov.tr'den indirir (data/raw/). Mevzuat guncellenir; metin tarihi README'deki cekilme tarihinden farkli olabilir."""
import pathlib, sys, requests
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "Mozilla/5.0"}
B = "https://www.mevzuat.gov.tr"
SRC = {
    "6502": f"{B}/MevzuatMetin/1.5.6502.pdf",
    "6563": f"{B}/MevzuatMetin/1.5.6563.pdf",
    "6098": f"{B}/MevzuatMetin/1.5.6098.pdf",
    "mesafeli-sozlesmeler-yonetmeligi": f"{B}/MevzuatMetin/yonetmelik/7.5.20237.pdf",
    "ticari-reklam-yonetmeligi": f"{B}/MevzuatMetin/yonetmelik/7.5.20435.pdf",
    "yenilenmis-urunler-yonetmeligi": f"{B}/MevzuatMetin/yonetmelik/7.5.46233.pdf",
    # bu ikisinde dogrudan PDF adresi HTML donuyor; GeneratePdf ucu calisiyor
    "garanti-belgesi-yonetmeligi": f"{B}/File/GeneratePdf?mevzuatNo=19782&mevzuatTur=KurumVeKurulusYonetmeligi&mevzuatTertip=5",
    "satis-sonrasi-hizmetler-yonetmeligi": f"{B}/File/GeneratePdf?mevzuatNo=19783&mevzuatTur=KurumVeKurulusYonetmeligi&mevzuatTertip=5",
}
for name, url in SRC.items():
    r = requests.get(url, headers=H, timeout=60)
    if not r.headers.get("content-type", "").startswith("application/pdf"):
        sys.exit(f"{name}: PDF degil ({r.headers.get('content-type')}) {url}")
    (OUT / f"{name}.pdf").write_bytes(r.content); print(name, len(r.content), "bayt")
