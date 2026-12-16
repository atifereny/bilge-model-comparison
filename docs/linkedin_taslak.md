# LinkedIn taslağı

Not: Bu taslak sizin ağzınızdan (birinci tekil şahıs) yazıldı ve 2026-12-12 tarihli son sonuçlara göre güncellendi (`results/all_models.md`). Depo linki size ait; yeri [köşeli parantez]. Yayından önce rakamları `results/all_models.md` ile bir kez daha karşılaştırın.

## Ana gönderi (2184 karakter)

"Aldığım telefon bozuk çıktı, paramı vermiyorlar" yazınca doğru kanun maddesini getiren bir arama sistemi kurmak istedim. Türkçe tüketici hukukunda hangi yaklaşım daha iyi çalışıyor diye 17 sistemi aynı sette ölçtüm: klasik BM25, çok dilli embedding modelleri, TÜBİTAK BİLGEM'in Bilge-embedding-1B'si ve diğerleri.

Test: 6502 sayılı Kanun, e-ticaret kanunu, TBK'nın ilgili maddeleri ve 5 yönetmelikten 326 madde (441 parça), 158 halk dili sorgu.

Doğru madde ilk sırada mı (Recall@1):
BM25: %27
Bilge-embedding-1B: %39
BGE-M3: %45
En yüksek puan: F2LLM-v2-4B %51

İlk 5'te bulma: BM25 %47, Bilge %63, BGE-M3 %72, Qwen3-Embedding-4B %83.

Beni şaşırtan dört şey:
1. Recall@1'de kesin bir "birinci" yok. Hiçbir model BGE-M3'ü istatistiksel olarak geçemedi; en iyi altı modelin hepsi 158 sorguda BGE-M3'ten ayırt edilemedi. Recall@5'te çoklu karşılaştırma düzeltmesinden sonra yalnız Qwen3-Embedding-4B anlamlı biçimde önde (F2LLM sınırda). "X kazandı" demek burada fazla iddialı olurdu.
2. Embedding modelleri BM25'ten belirgin iyi. Ama BM25'i embedding'le birleştirmek sonucu kötüleştirdi, bir reranker eklemek de Recall@1'i iyileştirmedi.
3. En zor yer cayma hakkının istisnaları ("kutuyu açtığım için iade kabul etmiyorlar"): BM25, BGE-M3, Bilge ve e5-large bu sorgularda doğru maddeyi ilk 5'e koyamadı.
4. Veri hazırlığı işin yarısı. PDF'ten çıkardığım kanun metnini kendi kontrolümle "temiz" sanıyordum; sayfa görselleriyle bir görsel modele karşılaştırttığımda 8 gerçek hata çıktı (silinen son satırlar, metne sızan dipnotlar, başlık sanılıp kaybolan bir liste maddesi).

Sınırlar: sorgular yapay (Claude ve Gemini yazdı), set küçük, "doğru madde" etiketleri avukat onaylı değil, model listesini sonuçları gördükten sonra genişlettim (Holm düzeltmesi uyguladım ama seçim yanlılığı kalır), sorguları yazan model sonuçları etkiliyor. Bu yüzden bunu kesin hüküm değil, tekrar üretilebilir bir ölçüm olarak paylaşıyorum. Kod, veri, sorgular ve sonuçlar açık: [depo linki]

Bu çalışma hukuki tavsiye değildir.

Built with Bilge — https://bilge.gov.tr/license. Bu çalışma TÜBİTAK veya TÜBİTAK BİLGEM tarafından onaylanmış değildir.

#NLP #Türkçe #BilgiErişim #Embedding #RAG #YapayZeka

## Daha kısa alternatif (648 karakter)

Türkçe tüketici hukukunda hangi arama yaklaşımı daha iyi çalışıyor diye 17 sistemi 158 halk dili sorguyla ölçtüm ("aldığım telefon bozuk çıktı, paramı vermiyorlar" → ilgili kanun maddesi): BM25, çok dilli embedding modelleri ve TÜBİTAK BİLGEM'in Bilge-embedding-1B'si.

Recall@1: BM25 %27, Bilge %39, BGE-M3 %45, en yüksek F2LLM-v2-4B %51. Embedding modelleri BM25'ten belirgin iyi; en iyi modeller arasındaki fark ise bu örneklemle kesin değil.

Sorgular yapay ve set küçük; bunu açıkça yazdım. Kod, veri ve sonuçlar açık: [depo linki]

Built with Bilge — https://bilge.gov.tr/license. TÜBİTAK onaylı bir çalışma değildir. Hukuki tavsiye değildir.

## Açılış cümlesi alternatifleri
1. "Aldığım telefon bozuk çıktı, paramı vermiyorlar." Bir arama sistemi bunu doğru kanun maddesine bağlayabilir mi?
2. Türkçe için yeni bir embedding modeli yayımlandı. Gerçekten BM25'ten ve çok dilli rakiplerinden iyi mi? 17 sistemi aynı sette ölçtüm.
3. Kendi veri kontrolümün 8 hatayı kaçırdığını, bir görsel modelin yakaladığını öğrendim. Türkçe mevzuat arama deneyimimden notlar.

## Görsel önerileri
- Recall@1 çubuk grafiği, 17 sistem, BGE-M3'e göre güven aralığı çubuklarıyla (sayılar `results/all_models.md` içinde). Başlık: "En iyi altı model BGE-M3'ten ayırt edilemiyor."
- Bir örnek sorgu ve üç sistemin ilk sırada getirdiği madde (örn. c013 ya da c065; `results/per_query.jsonl`).
- Dikkat: görseller yayınlanmadan önce "Built with Bilge" ifadesi gönderide veya görselde yer almalı.

## Yayın öncesi kontrol listesi
- [ ] Depo linki eklendi
- [x] Kod lisansı: MIT (`LICENSE` eklendi, 2026-12-11)
- [ ] Dataset (corpus + queries) yayınlanacaksa telif/lisans notu kullanıcı tarafından teyit edildi
- [ ] "Built with Bilge" + link gönderide yer alıyor
- [ ] Rakamlar `results/all_models.md` ile eşleşiyor (bu taslakta: BM25 0.272, Bilge 0.392, BGE-M3 0.449, F2LLM-v2-4B 0.506; Recall@5: 0.468 / 0.633 / 0.715 / Qwen3-4B 0.829)
- [ ] Dataset/etiket kanıtı (`queries/audit` vb.) yayınlanıp yayınlanmayacağı kararlaştırıldı; yayınlanmayacaksa "tüm kanıt açık" ifadesi kullanılmıyor
- [ ] Jina modelleri CC-BY-NC-4.0: gönderide ticari ürün önerisi yapılmıyor
- [ ] README'yi baştan sona okudunuz (taramam kalıp tabanlıydı)
