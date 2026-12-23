# Sonuçlar — tüketici dertleri → mevzuat maddesi (2026-12-11)

Donanım: RTX 5070 Ti 16 GB, 32 GB RAM. torch 2.11.0+cu128, transformers 5.27.0, sentence-transformers 6.3.0.
Korpus: 8 mevzuat metni, 326 madde, 441 chunk (mevzuat.gov.tr, 2026-12-11). Sorgu: 158 LLM üretimi halk dili sorgu (79 Claude, 79 Neon); gold = iki modelin ortak etiketi (151) + 7 elle karar. Gerçek kullanıcı sorusu yoktur.
Değerlendirme madde düzeyinde: chunk sıralaması madde_id'ye indirgenir, gold'dan biri ilk k maddede ise isabet.

## Ana tablo (sıkı gold)

| Sistem | Recall@1 | Recall@5 | Recall@10 | MRR | Sorgu süresi p50 / p95 (ms) | Tepe VRAM (GB) |
|---|---|---|---|---|---|---|
| BM25 (ham) | 0.215 | 0.386 | 0.481 | 0.303 | 0.6 / 2.0 | - |
| BM25 (Snowball-TR kök) | 0.272 | 0.468 | 0.576 | 0.366 | 1.3 / 4.8 | - |
| BGE-M3 (dense) | 0.449 | 0.715 | 0.797 | 0.567 | 18.1 / 23.1 | 1.3 |
| Bilge-embedding-1B | 0.392 | 0.633 | 0.772 | 0.512 | 23.5 / 29.5 | 3.9 |

Ek (hibrit, RRF): BM25(kök)+BGE-M3 R@1 0.354, MRR 0.480; BM25(kök)+Bilge R@1 0.342, MRR 0.474. Hibrit, yoğun modelin tek başına sonucundan düşük: BM25 sıralamayı aşağı çekiyor.

Gevşek gold (gold + tartışmalı) için results/results.json içindeki "lenient" alanına bakın.

## Anlamlılık (eşli bootstrap, 10.000 yeniden örnekleme, %95 GA)
- BGE-M3 − Bilge: R@1 +0.057 [−0.013, +0.127] belirsiz; R@5 +0.082 [+0.013, +0.152] ve MRR +0.055 [+0.003, +0.106] sınırda anlamlı.
- Bilge − BM25(kök): R@1 +0.120 [+0.038, +0.203], R@5 +0.165, MRR +0.146 hepsi anlamlı.
- BGE-M3 − BM25(kök): R@1 +0.177, R@5 +0.247, MRR +0.201 hepsi anlamlı.
- Tek sistem GA (R@1): BM25 0.272 [0.203, 0.342], BGE-M3 0.449 [0.373, 0.525], Bilge 0.392 [0.316, 0.468].
Yani "iki yoğun model BM25'ten belirgin iyi" kesin; "BGE-M3 Bilge'den iyi" bu örneklemle kesin değil.

## Üslup kırılımı (R@1, küçük n: yorumlama dikkatle)
Claude yazımı (n=79): BM25 0.316, BGE-M3 0.506, Bilge 0.494. Neon yazımı: cümle (27) BGE-M3 0.519 / Bilge 0.259; hikâye (20) 0.400 / 0.350; kısa (20) 0.400 / 0.300; argo/yazım hatalı (12) BGE-M3 0.083 / Bilge 0.250 / BM25 0.167.

## Doğrulamalar
- Metrikler per_query.jsonl'den bağımsız yeniden hesaplandı, eşleşti. Tüm ölçüm iki kez koşuldu, aynı sonuç.
- Bilge ablasyonu: resmi sorgu/belge önekleri R@1 0.392; öneksiz 0.354; belge öneksiz sorgu önekli 0.380; her iki yana "sts" öneki 0.190. Doğru önek kullanıldı.
- Gold eksikliği denetimi (Neon): üç sistemin birinci sıraya koyup gold'da olmayan 247 maddesinden 206 HAYIR, 39 KISMEN, 2 EVET. Gold eksikliğinin etkisi ihmal edilebilir (≤ %1.3).
- Tüm sistemlerin ilk 5'te kaçırdığı sorgu: 30/158.

## Sınırlar
- Küçük (158) ve sentetik sorgu seti; üslup ve konu dağılımı bizim seçimimiz. Gerçek kullanıcı yazımıyla sonuçlar değişebilir.
- Gold'un hukuki doğruluğu iki LLM'in ve bizim yorumumuz; yalnız 50 çift tek bir hukukçuyla ön kontrolden geçti (bkz. README).
- Sorgu süresi: batch=1, ısınma sonrası, GPU, uçtan uca (kodlama + benzerlik + sıralama). BM25 CPU'da. Hibrit gecikmesi bileşen toplamıdır.
- Bilge lisansı: herkese açık kullanımda "Built with Bilge" + https://bilge.gov.tr/license atfı gerekir. Sonuçlar TÜBİTAK onayı değildir.
- Ticari Reklam m.13 (4): kaynak PDF'te ₺ glifi "¨" görünüyor (kaynağa sadık).
