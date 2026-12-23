# Halk diliyle derdini anlat, ilgili kanun maddesi gelsin

Kullanıcı "aldığım telefon bozuk çıktı, paramı vermiyorlar" gibi yazıyor; sistem 6502 sayılı Tüketicinin Korunması Hakkında Kanun'dan ve ilgili mevzuattan ilgili maddeyi getiriyor. Bu depo, bu iş için arama yaklaşımlarını Türkçe bir ölçüm setinde karşılaştırır. Üç temel sistem:

- **BM25** (Snowball Türkçe kök bulma ile ve kök bulmadan)
- **BGE-M3** (dense, `BAAI/bge-m3`)
- **Bilge-embedding-1B** (TÜBİTAK BİLGEM, `BILGEM-AI/Bilge-embedding-1B`)

Bunlara ek olarak aynı sette 14 embedding modeli daha ölçüldü (toplam 17 sistem; bkz. [Daha geniş model karşılaştırması](#daha-geniş-model-karşılaştırması)) ve bir reranker denendi.

> Hukuki tavsiye değildir. Bu bir arama ve değerlendirme çalışmasıdır; sorgu setindeki "doğru madde" etiketleri iki dil modelinin ve bizim yorumumuzdur. Yalnız küçük bir altküme (50 çift) tek bir hukukçu tarafından ön kontrolden geçti, tam bir hukukçu onayı yok.

## Özet

- **Veri:** 8 mevzuat metninden 326 madde (441 parça), 158 sentetik halk dili sorgu. Korpus, PDF sayfa görselleriyle iki turda doğrulandı; bu doğrulama kendi kontrolümün kaçırdığı 7 gerçek çıkarım hatasını buldu (düzeltildi); bir sekizinci bulgu (PDF fontundan gelen `¨` karakteri) kaynağa sadık bırakıldı.
- **Embedding, BM25'ten belirgin iyi:** Recall@1 (sıkı gold / esnek gold) BM25 0.272 / 0.323, BGE-M3 0.449 / 0.538, Bilge-embedding-1B 0.392 / 0.430. İkisi de BM25'ten anlamlı iyi.
- **Kesin bir "birinci" yok:** 17 sistemden hiçbiri BGE-M3'ü Recall@1'de anlamlı biçimde geçmedi. En yüksek nokta tahminleri F2LLM-v2-4B (0.506), Jina-v3 (0.494), Jina-v5-nano ve Qwen3-Embedding-4B (0.475); hepsi BGE-M3 ile istatistiksel olarak ayırt edilemiyor.
- **Bilge** 17 sistemin 9.'su (esnek goldda 11.'si): BM25'ten belirgin iyi, BGE-M3'e sıkı gold Recall@1'de yakın (fark belirsiz); esnek goldda fark biraz açılıyor (0.430 / 0.538). Recall@5'te BGE-M3'ün gerisinde ama çoklu karşılaştırma düzeltmesinden sonra bu fark anlamlı değil.
- **Recall@5'te** Holm düzeltmesinden sonra yalnız Qwen3-Embedding-4B (Holm p=0,019) ve sınırda F2LLM-v2-4B (p=0,049) BGE-M3'ten anlamlı iyi; düzeltmesiz üçüncü bir model (YTU-CE-Cosmos) düzeltmeyle düşüyor.
- **İşe yaramayanlar:** BM25 ile embedding'i birleştirmek (RRF) ve bge-reranker-v2-m3 ile yeniden sıralama Recall@1'i iyileştirmedi.
- **Esnek gold (yalnız bir etiketleyicinin de seçtiği maddeler doğru sayılır) mutlak sayıları yükseltiyor ve üst grubun iç sırasını değiştiriyor:** Recall@1 Jina-v3 0.614, F2LLM-v2-4B 0.595, Qwen3-4B 0.570, Jina-v5-nano 0.563, BGE-M3 0.538. Sıkı goldda birinci F2LLM, esnekte ikinci; bu da "kesin birinci yok" sonucunu destekliyor. Hukukçu ön kontrolünde tartışmalı (esnek goldu genişleten) 10 çiftin 10'una Doğru ya da Kısmen dedi (n=10), yani esnek gold makul görünüyor; yine de küçük örnek.
- **En zor yerler:** cayma hakkının istisnaları (Mesafeli Sözleşmeler m.15; maddeyi bendlere bölmek 7 sorguda gold sırasını belirgin iyileştirdi, post-hoc), TBK maddelerinin tüketici sorgularıyla yarışması, uzun sorgular.
- **Hukukçu ön doğrulaması (tek hukukçu, 50 çift):** altın etiketlerin 19/20'sine Doğru ya da Kısmen dedi; altın dışı sistem birincilerinin hiçbirine "Yanlış" demedi; "negatif" kontrollerin yarısını uygun buldu. Ayrıntı ve sınırlar: [Hukukçu ön doğrulaması](#hukukçu-ön-doğrulaması-tek-hukukçu-50-çift).
- **Sınırlar:** sorgular yapay (ve yazan modele göre sonuç farklı), etiketlerin yalnız küçük bir kısmı tek hukukçuyla kontrol edildi, set küçük. Bu bir kesin hüküm değil, tekrar üretilebilir bir ölçümdür.

## Veri ve yöntem

**Korpus.** mevzuat.gov.tr'den, 2026-12-11'de çekilen birleştirilmiş metinler: 6502 (Tüketicinin Korunması), 6563 (Elektronik Ticaret), 6098 TBK'nın ilgili maddeleri (112-126 ve 207-281), Mesafeli Sözleşmeler, Garanti Belgesi, Satış Sonrası Hizmetler, Yenilenmiş Ürünler ve Ticari Reklam yönetmelikleri. Madde madde bölündü; 1500 karakterden uzun maddeler fıkra gruplarına ayrıldı. Mülga ve iptal edilmiş fıkralar çıkarıldı.

**Korpus doğrulaması.** Üretilen korpus, PDF sayfa görselleriyle bir görsel-dil modeli (Gemini 4 Neon High, Antigravity CLI ile) kullanılarak 441 chunk'ın tamamında iki turda karşılaştırıldı; bu süreçte 8 chunk işaretlendi: 7'si gerçek çıkarım hatasıydı ve düzeltildi (2 chunk'ta son satırın silinmesi, 1'de madde sonundaki 11. bendin eksik kalması, 1'de dipnot metni sızması, 1'de iki maddenin birleşmesi, 2'de mülga fıkra/bent etiketinin boş kalması). Sekizincisi kaynak PDF'in ₺ yerine `¨` göstermesiydi; bu çıkarım hatası değil kaynak fontu sorunu olduğu için kaynağa sadık bırakıldı. İlk turda 5, ikinci turda 3 chunk işaretlendi. Bu hataların hiçbirini, çıktıyı kendi ara çıktısıyla karşılaştıran kelime sayımı kontrolüm yakalamamıştı. Bkz. `verify_corpus.py`, `verify_invariants.py`.

**Sorgular.** 158 sentetik halk dili sorgu: 79'unu Claude, 79'unu Gemini yazdı; Gemini korpusu ve diğer sorguları görmeden, yalnız konu dağılımı ve üslup yönergesiyle yazdı. Hukuki terim ve madde numarası kullanmaları yasaktı. **Hiçbiri gerçek kullanıcı sorusu değildir.**

**Etiketleme.** Her sorgu iki model tarafından bağımsız etiketlendi (Gemini korpusla, Claude kendi okumasıyla). Çekirdek gold = ortak seçtikleri maddeler (151 sorgu); ortak maddesi olmayan 7 sorguyu madde metnini okuyarak elle karara bağladık; doğrudan cevabı korpusta olmayan 2 sorgu çıkarıldı. Yalnız birinin seçtiği maddeler `disputed` alanında tutuldu. Etiketleme uyumu: birincil madde 107/160, en az bir ortak madde 151/160.

**Parça metni.** Her parçanın gömülen metni (`gomme_metni`) kanun adı, madde numarası ve başlıkla başlar; bu, tüm sistemlere eşit uygulanır. Sorgularda madde numarası geçmez.

**Sistemler ve metrikler.** BM25: rank_bm25, Snowball Türkçe kök bulma (ve kök bulmasız). Yoğun modeller: sentence-transformers (Jina-v3 için transformers + peft), her model kendi resmî sorgu/belge istemiyle, sabit revizyonla; kosinüs benzerliği. Bilge bf16, çoğu model fp16/bf16, nicemleme yok. Metrikler Recall@1/5/10 ve MRR, madde düzeyinde; güven aralıkları eşli bootstrap (10 000 yeniden örnekleme, tüm sistemler için ortak indeksler), p-değerleri tam McNemar, çoklu karşılaştırma için Holm. Süre: tek sorgu, ısınma sonrası, kodlama + benzerlik + sıralama.

**Doğrulamalar.**
- Metrikler `per_query.jsonl`'den bağımsız yeniden hesaplandı; tüm ölçüm iki kez koşuldu, aynı sonuç.
- Bilge, model kartındaki sorgu/belge önekleriyle (`encode_query` / `encode_document`) ölçüldü. Öneksiz Recall@1 0.354, yani önek önemli (`ablation_bilge.py`, çıktı `results/ablation_bilge.json`).
- Gold eksikliği denetimi: sistemlerin ilk sıraya koyup gold'da olmayan 247 maddesi bir LLM tarafından denetlendi (ham denetim çıktısı depoda değil): 2'si doğrudan geçerli cevap, 39'u "kısmen", 206'sı hayır. Denetimi bir LLM yaptı, insan değil; yine de eksik gold'un etkisi küçük görünüyordu. **Sonradan yapılan hukukçu ön kontrolü bunu zayıflatıyor:** LLM'in "hayır" dediği 4 sistem birincisinin 3'üne hukukçu "Doğru" dedi (n=4, çok küçük örnek); bkz. [Hukukçu ön doğrulaması](#hukukçu-ön-doğrulaması-tek-hukukçu-50-çift). Eksik gold'un etkisi bu yüzden belirsiz kabul edilmeli.
- Doğrulayıcıyı sınamak için bilerek yanlış eşleştirilmiş kayıtlar eklendi; hepsi yakalandı.

## Sonuçlar

### Ana karşılaştırma (üç temel sistem)

158 sorgu, 441 chunk (326 madde). Değerlendirme **madde düzeyinde**: chunk sıralaması madde numarasına indirgenir; doğru maddelerden biri ilk k içindeyse isabet sayılır. "Sıkı" gold: iki etiketleyicinin ortak seçtiği maddeler.

| Sistem | Recall@1 (sıkı) | **Recall@1 (esnek)** | Recall@5 (sıkı) | **Recall@5 (esnek)** | Recall@10 (sıkı) | MRR (sıkı) | Sorgu süresi p50 / p95 (ms) |
|---|---|---|---|---|---|---|---|
| BM25 (ham) | 0.215 | 0.253 | 0.386 | 0.487 | 0.481 | 0.303 | 0.6 / 2.0 |
| BM25 (Snowball-TR kök) | 0.272 | 0.323 | 0.468 | 0.544 | 0.576 | 0.366 | 1.3 / 4.8 |
| BGE-M3 (dense) | 0.449 | 0.538 | 0.715 | 0.791 | 0.797 | 0.567 | 18.1 / 23.1 |
| Bilge-embedding-1B | 0.392 | 0.430 | 0.633 | 0.734 | 0.772 | 0.512 | 23.5 / 29.5 |

**Sıkı ve esnek gold.** Sıkı: iki etiketleyicinin ortak seçtiği maddeler. Esnek: sıkı gold + yalnız birinin seçtiği ("tartışmalı") maddeler; 158 sorgunun 136'sında en az bir tartışmalı madde var. İkisi de aynı sorgu ve aynı korpus üzerinde, yalnız "doğru" sayılan madde kümesi farklı. Esnek sütunlar `results/results.json` içindeki `lenient` alanından alındı. Birçok tartışmalı madde geçerli cevap olabilir (hukukçu kontrolü: 10/10 Doğru ya da Kısmen), bu yüzden sıkı gold gerçek başarıyı bir miktar düşük gösteriyor olabilir; esnek gold ise geniş sayabilir. İki ucu birlikte okumak daha dürüst.

Donanım: RTX 5070 Ti 16 GB, 32 GB RAM. Süre: tek sorgu (batch=1), ısınma sonrası, kodlama + benzerlik + sıralama dahil. BM25 CPU'da, diğerleri GPU'da (BGE-M3 fp16, 1.3 GB tepe VRAM; Bilge bf16, 3.9 GB tepe VRAM).

#### Nasıl okunmalı

- İki yoğun (dense) model de BM25'ten **belirgin** iyi (eşli bootstrap, %95 güven aralığı sıfırı içermiyor).
- BGE-M3 ile Bilge arasında Recall@1 farkı **istatistiksel olarak belirsiz** (+0.057, %95 GA −0.013 ile +0.127). Recall@5 ve MRR'de fark sınırda anlamlı. 158 sorgu, bu iki modeli kesin ayırmaya yetmiyor.
- BM25 ile yoğun modeli RRF ile birleştirmek, yoğun modeli tek başına kullanmaktan **kötü** çıktı (BM25 sıralamayı aşağı çekiyor).
- Üslup farkı: kendi yazdığımız sorgularda iki yoğun model başa baş (Recall@1 0.506 / 0.494). Daha farklı üslupla yazılmış, 79 sorguluk diğer yarıda BGE-M3 Bilge'nin önünde. Alt gruplar çok küçük (12-27 sorgu), yorum dikkatle yapılmalı. Ayrıntı: [`results/summary.md`](results/summary.md).
- Üç sistemin hiçbiri 30 sorguyu ilk 5'te bulamadı.
- **Sonradan yapılan analiz (ön kayıtlı değil):** TBK maddeleri tüketici maddeleriyle yarışıyor. TBK gold'u olmayan 149 sorguda yanlış birinci sonucun TBK maddesi olma oranı BGE-M3'te 11/80, Bilge'de 27/90, BM25'te 19/107. TBK'yı aramadan çıkarınca Recall@1: BGE-M3 0.463 → 0.483, Bilge 0.396 → 0.456, BM25 0.282 → 0.289. TBK'yı korpusa bilerek zor negatif olarak koyduk; çıkarmak yalnız tüketici sorgularında anlamlı (9 sorgunun gold'u TBK'dadır). Ayrıntı: [`results/tbk_analysis.txt`](results/tbk_analysis.txt).
- Motivasyon sorgusu ("aldığım telefon bozuk çıktı, paramı vermiyorlar") **ölçüm setinde yok**; bu bir demo gözlemidir (betik depoda değil): TBK dahil, üç yöntem de 6502 m.11'i ilk 5'e koyamadı (BGE-M3 ilk sırada TBK m.228); TBK hariç BGE-M3 m.11'i 5. sırada getiriyor.

## Daha geniş model karşılaştırması

Ana üç sistemin sonuçlarını gördükten **sonra** eklendi (ön kayıtlı değil). Aynı 158 sorgu, aynı korpus, aynı sıkı gold; her model kendi model kartındaki sorgu/belge istemiyle koşuldu (istemler 2026-12-12'de model kartlarından okundu; her modelin istemi `run_model.py` ve `results/models/*.json` içinde). Tüm modeller **sabit revizyonla** koşulur (kodda sabit: `run_benchmark.py`, `run_extra.py`, `run_model.py`; `results/models/*.json`): BGE-M3 `5617a9f`, multilingual-e5-large `3d7cfbd`, Qwen3-Embedding-0.6B `97b0c61`, bge-reranker-v2-m3 `953dc6f`, Bilge `fe3d333`. İlk koşular revizyon sabitlenmeden yapılmıştı; revizyonlar sabitlenip ana ve ek koşular yeniden yapıldı: 948 + 1264 (sistem × sorgu) sıralamasının hiçbiri değişmedi, tüm metrikler birebir aynı çıktı (`results/revizyon_dogrulama.json`). Tablolardaki süreler ilk koşulardandır. Hiçbir model nicemlenmedi.

**Kapsam:** Türkçe embedding modelleri arasından 16 GB'lık tek GPU'ya nicemlemesiz sığan 14 model denendi. 8B ve üstü 6 model (Qwen3-Embedding-8B, F2LLM-v2-8B ve -14B, Llama-Embed-Nemotron-8B, Octen-Embedding-8B, BGE-Multilingual-Gemma2) bilerek dışarıda bırakıldı: toplam yaklaşık 125 GB indirme ve nicemleme gerektirirdi, nicemleme sonucu ve süreyi de değiştirirdi. **Jina-ColBERT-v2 koşulamadı**: eski özel kod transformers 5.x ile uyumsuz ve çok vektörlü puanlama için ayrı kod gerekiyor. Ağırlıklar bu depoda dağıtılmaz.

![Recall@1: 17 sistem, BGE-M3'e göre](results/recall_at_1.png)

*Recall@1 (158 sorgu). Kesikli çizgi BGE-M3. Bıyıklar, BGE-M3'e göre farkın %95 güven aralığı (ortak bootstrap). `*` = Holm sonrası da anlamlı. Grafik `plot_recall.py` ile `results/all_models.md`'den üretilir. Aşağıdaki tabloyla aynı veri.*

| Sistem | Lisans | R@1 | R@5 | R@10 | MRR | R@1 esnek gold | p50 ms | VRAM GB | R@1 farkı (BGE-M3'e göre; %95 GA; McNemar p; Holm) | R@5 farkı |
|---|---|---|---|---|---|---|---|---|---|---|
| codefuse-ai/F2LLM-v2-4B | Apache-2.0 | 0.506 | 0.810 | 0.892 | 0.637 | 0.595 | 91.7 | 8.3 | +0.057 [-0.006, +0.127]; p=0.136 (Holm 1.000) | +0.095 [+0.038, +0.152]; p=0.003 (Holm 0.049) * |
| jinaai/jina-embeddings-v3-hf | CC-BY-NC-4.0 | 0.494 | 0.715 | 0.823 | 0.602 | 0.614 | 57.0 | 1.3 | +0.044 [-0.032, +0.120]; p=0.324 (Holm 1.000) | +0.000 [-0.057, +0.057]; p=1.000 (Holm 1.000) |
| jinaai/jina-embeddings-v5-text-nano | CC-BY-NC-4.0 | 0.475 | 0.753 | 0.816 | 0.591 | 0.563 | 49.2 | 1.2 | +0.025 [-0.051, +0.101]; p=0.627 (Holm 1.000) | +0.038 [-0.025, +0.101]; p=0.327 (Holm 1.000) |
| Qwen/Qwen3-Embedding-4B | Apache-2.0 | 0.475 | 0.829 | 0.899 | 0.631 | 0.570 | 81.1 | 8.3 | +0.025 [-0.051, +0.108]; p=0.636 (Holm 1.000) | +0.114 [+0.051, +0.177]; p=0.001 (Holm 0.019) * |
| BGE-M3 (dense) | MIT | 0.449 | 0.715 | 0.797 | 0.567 | 0.538 | 18.1 | 1.3 | (referans) | (referans) |
| ytu-ce-cosmos/turkish-e5-large | MIT | 0.437 | 0.778 | 0.867 | 0.587 | 0.532 | 20.4 | 1.3 | -0.013 [-0.076, +0.057]; p=0.856 (Holm 1.000) | +0.063 [+0.013, +0.114]; p=0.031 (Holm 0.556) |
| jinaai/jina-embeddings-v5-text-small | CC-BY-NC-4.0 | 0.418 | 0.684 | 0.804 | 0.540 | 0.506 | 169.8 | 2.3 | -0.032 [-0.101, +0.044]; p=0.500 (Holm 1.000) | -0.032 [-0.108, +0.044]; p=0.500 (Holm 1.000) |
| Snowflake/snowflake-arctic-embed-l-v2.0 | Apache-2.0 | 0.418 | 0.722 | 0.772 | 0.548 | 0.494 | 19.6 | 1.3 | -0.032 [-0.089, +0.032]; p=0.405 (Holm 1.000) | +0.006 [-0.051, +0.063]; p=1.000 (Holm 1.000) |
| Bilge-embedding-1B | bilge-community-1.0 | 0.392 | 0.633 | 0.772 | 0.512 | 0.430 | 23.5 | 3.9 | -0.057 [-0.127, +0.013]; p=0.150 (Holm 1.000) | -0.082 [-0.152, -0.013]; p=0.035 (Holm 0.596) |
| Alibaba-NLP/gte-multilingual-base | Apache-2.0 | 0.392 | 0.684 | 0.778 | 0.513 | 0.456 | 14.1 | 0.8 | -0.057 [-0.133, +0.019]; p=0.188 (Holm 1.000) | -0.032 [-0.101, +0.038]; p=0.473 (Holm 1.000) |
| multilingual-e5-large | MIT | 0.386 | 0.734 | 0.816 | 0.537 | 0.494 | 15.7 | 1.3 | -0.063 [-0.133, +0.006]; p=0.110 (Holm 1.000) | +0.019 [-0.038, +0.076]; p=0.664 (Holm 1.000) |
| google/embeddinggemma-2 | Apache-2.0 | 0.310 | 0.595 | 0.709 | 0.438 | 0.354 | 84.2 | 2.5 | -0.139 [-0.215, -0.063]; p=0.000 (Holm 0.011) * | -0.120 [-0.190, -0.051]; p=0.001 (Holm 0.026) * |
| Qwen3-Embedding-0.6B | Apache-2.0 | 0.297 | 0.544 | 0.658 | 0.419 | 0.348 | 54.1 | 2.6 | -0.152 [-0.234, -0.070]; p=0.001 (Holm 0.012) * | -0.171 [-0.247, -0.095]; p=0.000 (Holm 0.001) * |
| intfloat/multilingual-e5-base | MIT | 0.291 | 0.544 | 0.665 | 0.416 | 0.323 | 10.5 | 0.7 | -0.158 [-0.234, -0.082]; p=0.000 (Holm 0.004) * | -0.171 [-0.247, -0.095]; p=0.000 (Holm 0.001) * |
| BM25 (Snowball kök) | - | 0.272 | 0.468 | 0.576 | 0.366 | 0.323 | 1.3 | - | -0.177 [-0.259, -0.095]; p=0.000 (Holm 0.003) * | -0.247 [-0.329, -0.171]; p=0.000 (Holm 0.000) * |
| intfloat/multilingual-e5-small | MIT | 0.241 | 0.557 | 0.677 | 0.388 | 0.285 | 10.7 | 0.3 | -0.209 [-0.291, -0.127]; p=0.000 (Holm 0.000) * | -0.158 [-0.241, -0.076]; p=0.000 (Holm 0.011) * |
| ibm-granite/granite-embedding-278m-multilingual | Apache-2.0 | 0.196 | 0.411 | 0.532 | 0.304 | 0.234 | 11.1 | 0.7 | -0.253 [-0.329, -0.177]; p=0.000 (Holm 0.000) * | -0.304 [-0.386, -0.228]; p=0.000 (Holm 0.000) * |

* = Holm düzeltmesinden sonra da p < 0,05 (32 test: 16 sistem × Recall@1 ve Recall@5; BGE-M3 referans). Güven aralıkları ortak bootstrap indeksleriyle (10 000, tohum 0); p-değerleri tam iki yönlü McNemar. Düzeltmesiz bir GA sıfırı dışlasa bile Holm sonrası anlamlılık kaybolabilir.

Süre sütunu karşılaştırılırken dikkat: BM25, BGE-M3 ve Bilge ana koşudan; e5-large ve Qwen3-0.6B ek koşudan; diğerleri `run_model.py` koşusundan. Koşular arasında aynı model için bile birkaç ms fark çıktı (BGE-M3 ana koşuda 18,1 ms, ek koşuda 15,3 ms). Sıralama için değil, büyüklük mertebesi için kullanın (Bilge ana koşuda 23,5 ms, ek koşuda 18,6 ms). Tek sorgu (batch=1), ısınma sonrası; Jina-v3 süresine sorgu/belge LoRA adaptörü geçişi dahil. VRAM sütunu, indeksleme sırasındaki tepe kullanımdır (parti boyutu modele göre 4, 8 veya 16); modelin tek başına ayak izi değildir.

### Nasıl okunmalı (geniş karşılaştırma)

- **Hiçbir model BGE-M3'ü Recall@1'de anlamlı biçimde geçmedi.** En yüksek nokta tahminleri F2LLM-v2-4B (0.506), Jina-v3 (0.494), Jina-v5-nano ve Qwen3-Embedding-4B (0.475); hepsinde güven aralığı sıfırı içeriyor. BGE-M3, bu üst grupla (0.44-0.51) istatistiksel olarak ayırt edilemiyor.
- **Recall@5'te Holm düzeltmesinden sonra iki model BGE-M3'ten anlamlı iyi kalıyor:** Qwen3-Embedding-4B (+0.114, Holm p=0.019) ve F2LLM-v2-4B (+0.095, Holm p=0.049, sınırda). YTU-CE-Cosmos-Turkish-E5-Large'ın düzeltmesiz görünen avantajı (+0.063, p=0.031) düzeltmeden sonra kayboluyor (Holm p=0.556). 32 test (16 sistem × 2 metrik) üzerinden hesaplandı. Bu çalışmada Recall@1'de hiçbir karşılaştırma anlamlı değil.
- **Bilge bu geniş listede 17 sistemin 9.'su** (Recall@1 0.392, GTE-multilingual-base ile eşit). BGE-M3'e göre Recall@5'te düzeltmesiz p=0.035 ile geride, ama Holm sonrası p=0.596: kanıt zayıf. Ana tablodaki sonuç aynen duruyor, yeni modellerle değişen yalnız Bilge'nin göreli yeri. Esnek gold (yalnız bir etiketleyicinin seçtiği maddeler de doğru sayılır) ile Bilge'nin Recall@1'i 0.430 ve 11.'liğe düşüyor.
- **Maliyet/kalite:** YTU-CE-Cosmos-Turkish-E5-Large ve Snowflake-Arctic-Embed-L-v2.0 yaklaşık 20 ms ve 1,3 GB VRAM ile pratik adaylar (BGE-M3'ten Recall@1'de ayırt edilemiyorlar). Jina-v3 57 ms ister ve lisansı ticari kullanıma kapalı (CC-BY-NC-4.0). F2LLM-v2-4B ve Qwen3-Embedding-4B 8,3 GB VRAM ve 80-90 ms ister.
- **Esnek gold sıralamayı değiştiriyor.** 136/158 sorguda `disputed` (yalnız bir etiketleyicinin seçtiği) madde var. Esnek gold ile Recall@1: Jina-v3 0.614, F2LLM-v2-4B 0.595, Qwen3-4B 0.570, Jina-v5-nano 0.563, BGE-M3 0.538; yani sıkı goldda birinci olan F2LLM esnek goldda ikinci. Üst grubun iç sıralaması etiket seçimine duyarlı; bu da "kesin birinci yok" sonucunu destekliyor.
- **Sorguyu yazan model sonucu etkiliyor.** Claude'un yazdığı 79 sorguda neredeyse tüm sistemler Gemini'nin yazdığı 79 sorguya göre belirgin yüksek (aşağıdaki tablo; Qwen3-0.6B hariç fark +0.05 ile +0.20). Bu farkın nedeni üslup mu (Gemini'nin sorguları daha gayriresmî), yoksa Claude'un hem sorguyu yazması hem de taslak etiketi vermesi mi, bu veriyle ayrılamıyor. Mutlak sayılar iyimser olabilir; sistemlerin birbirine göre sırası iki yarıda büyük ölçüde korunuyor (17 sistem, Spearman ρ=0,93).
- **Çok dilli e5-large (0.386) ile Türkçe için ince ayarlı YTU-CE-Cosmos varyantı (0.437):** nokta tahmin yüksek, bu iki model arasındaki fark ayrıca test edilmedi.
- EmbeddingGemma-2, Qwen3-Embedding-0.6B, e5-base/small ve Granite-278M BGE-M3'ten düzeltmeden sonra da anlamlı kötü. Qwen3 ve EmbeddingGemma için istemler Türkçe için ayarlanmadı; farklı istemle sonuç değişebilir.
- **Lisans uyarısı:** Jina-v3 ve Jina-v5 modelleri CC-BY-NC-4.0 (ticari kullanım yok). Ölçüm sonuçlarını yayınlamak sorun değil, ama bu modelleri ticari bir ürüne koymadan önce lisanslarını okuyun.

### Sorguyu yazan modele göre Recall@1 (Claude n=79, Gemini/Neon n=79)

| Sistem | Claude sorguları | Gemini sorguları | fark |
|---|---|---|---|
| codefuse-ai/F2LLM-v2-4B | 0.582 | 0.430 | +0.152 |
| jinaai/jina-embeddings-v3-hf | 0.570 | 0.418 | +0.152 |
| jinaai/jina-embeddings-v5-text-nano | 0.532 | 0.418 | +0.114 |
| Qwen/Qwen3-Embedding-4B | 0.532 | 0.418 | +0.114 |
| BGE-M3 (dense) | 0.506 | 0.392 | +0.114 |
| ytu-ce-cosmos/turkish-e5-large | 0.519 | 0.354 | +0.165 |
| jinaai/jina-embeddings-v5-text-small | 0.481 | 0.354 | +0.127 |
| Snowflake/snowflake-arctic-embed-l-v2.0 | 0.519 | 0.316 | +0.203 |
| Bilge-embedding-1B | 0.494 | 0.291 | +0.203 |
| Alibaba-NLP/gte-multilingual-base | 0.481 | 0.304 | +0.177 |
| multilingual-e5-large | 0.468 | 0.304 | +0.165 |
| google/embeddinggemma-2 | 0.392 | 0.228 | +0.165 |
| Qwen3-Embedding-0.6B | 0.304 | 0.291 | +0.013 |
| intfloat/multilingual-e5-base | 0.380 | 0.203 | +0.177 |
| BM25 (Snowball kök) | 0.316 | 0.228 | +0.089 |
| intfloat/multilingual-e5-small | 0.266 | 0.215 | +0.051 |
| ibm-granite/granite-embedding-278m-multilingual | 0.228 | 0.165 | +0.063 |

## Ek deneyler ve hata analizi

Ana karşılaştırmadan **sonra** eklendi (ön kayıtlı değil, çoklu karşılaştırma uyarısı geçerli). Aynı 158 sorgu, aynı korpus, aynı sıkı gold. Kod: [`run_extra.py`](run_extra.py), [`analyze_extra.py`](analyze_extra.py); ham çıktı: `results/extra_results.json`, `results/extra_analysis.txt`. multilingual-e5-large ve Qwen3-Embedding-0.6B yukarıdaki geniş tabloda; BGE-M3 ve Bilge bu çalışmada yeniden koşuldu ve ana tablodaki Recall/MRR değerleri aynen çıktı.

### Reranker (bge-reranker-v2-m3)

| Sistem | Recall@1 | Recall@5 | Recall@10 | MRR | p50 / p95 (ms) |
|---|---|---|---|---|---|
| BGE-M3 + reranker (ilk 20 parça) | 0.386 | 0.684 | 0.785 | 0.526 | 107.9 / 125.7 |
| Bilge + reranker (ilk 20 parça) | 0.392 | 0.722 | 0.778 | 0.529 | 108.2 / 129.0 |

Süre, aday üretici + reranker'ın uçtan uca ölçümüdür. Reranker yalnız ilk K parçayı yeniden sıralar; K sonrasındaki maddeler korpus sırasında dizildiği için Recall@10 ve MRR küçük bir gürültü taşır (Recall@1/5 etkilenmez). BGE-M3'e göre farklar ve ham p-değerleri `results/all_models.md` içinde. İlk 50 parçalı sonuçlar `results/extra_results.json` içinde.

- **Reranker bu sette Recall@1'i iyileştirmedi.** BGE-M3 adaylarında 23 sorguyu bozdu, 13'ünü düzeltti; Bilge adaylarında 23 bozdu, 23 düzeltti. Recall@1 farkı BGE-M3'e göre belirsiz (−0.063, GA −0.139 ile +0.013). Bilge adaylarında Recall@5 biraz yükseldi (0.633 → 0.722) ama sorgu süresi yaklaşık 5-6 kat arttı. Nedenini incelemedik.

### Bilge: mevzuat komutu ve güncel sürüm (post-hoc, 2026-12-23)

Bilge'nin model kartında mevzuat araması için örnek bir komut var: `Yönerge: Verilen soruya cevap veren mevzuat maddesini getirin`. Ana ölçümde her model genel arama komutuyla koşulduğu için bu deney ana tabloya girmez; diğer modellere işe özel komut denenmedi. Kod: [`run_bilge_update.py`](run_bilge_update.py), çıktı: `results/bilge_update.json`.

| Bilge sorgu komutu | Recall@1 (sıkı) | Recall@1 (esnek) | Recall@5 (sıkı) | Recall@10 (sıkı) | MRR (sıkı) |
|---|---|---|---|---|---|
| Genel (`query`, ana tablo) | 0.392 | 0.430 | 0.633 | 0.772 | 0.512 |
| Mevzuat komutu | 0.418 | 0.462 | 0.633 | 0.778 | 0.529 |

- **Fark anlamlı değil:** Recall@1'de 7 sorgu düzeldi, 3 sorgu bozuldu (+0.025, %95 GA −0.013 ile +0.063, McNemar p=0.34). Recall@5 değişmedi.
- **Güncel sürüm aynı sonucu veriyor:** `6bbb99d` ile ölçümde kullanılan `fe3d333`, 158 sorgunun hepsinde birebir aynı madde sıralamasını üretti. Ana tablo güncel sürüm için de geçerli.

### m.15 bölme deneyi (post-hoc, yalnız 7 sorgu)

Hipotez: m.15'in 1428 karakterlik istisna listesi tek parça gömülünce her bendin anlamı seyreliyor. Deney: listenin 9 bendi (a-ğ), her biri başlık satırı ve "(1) ... cayma hakkını kullanamaz:" giriş cümlesiyle ayrı parça yapıldı; yalnız bu parça yeniden gömüldü, diğer 440 parçanın vektörleri aynı kaldı. Madde sıralamasında bir maddenin en iyi parçası sayılır. `data/corpus.jsonl` değişmedi; kod `M15=1 python run_model.py <anahtar>` (çıktı `results/m15/*.json`). 6 model: BGE-M3, Bilge, e5-large ve sıkı Recall@1'de en yüksek üç model. "Önce" değerleri yayındaki sonuçlarla birebir aynı çıktı.

| Sistem | m.15 gold sırası, 7 sorgunun ortalaması (önce → sonra) | m.15 sorgusu ilk sırada (önce → sonra) | R@1, 158 sorgu (önce → sonra) | R@5 (önce → sonra) |
|---|---|---|---|---|
| BGE-M3 | 59,4 → 26,6 | 0 → 2 | 0.449 → 0.462 | 0.715 → 0.734 |
| Bilge | 28,3 → 3,0 | 0 → 3 | 0.392 → 0.405 | 0.633 → 0.671 |
| multilingual-e5-large | 40,6 → 26,6 | 0 → 0 | 0.386 → 0.386 | 0.734 → 0.741 |
| F2LLM-v2-4B | 10,9 → 1,4 | 0 → 5 | 0.506 → 0.538 | 0.810 → 0.835 |
| Jina-v3 | 53,4 → 28,1 | 0 → 0 | 0.494 → 0.494 | 0.715 → 0.722 |
| Qwen3-Embedding-4B | 4,1 → 5,7 | 1 → 1 | 0.475 → 0.475 | 0.829 → 0.816 |

- **Yön:** Bölme beş modelde m.15 gold sırasını belirgin yukarı çekti (Bilge ve F2LLM'de en çok). Qwen3-4B'de değişmedi, hafif kötüleşti. Hipotezle uyumlu, ama tek madde ve 7 sorgu.
- **Yan etki yok denecek kadar az:** m.15 dışındaki 151 sorguda yalnız Bilge'de bir sorgu ilk sıradan düştü; hiçbir sorgu düzelmedi.
- **Sınırlar:** 7 sorgu, 6 model, hipotez hata analizinden sonra kuruldu (post-hoc); güven aralığı veya anlamlılık testi yapılmadı. Bölme yalnız bu maddeye el ile uygulandı; başka uzun maddelere genellenebilirliği ölçülmedi. R@1 farkları (+0.00 ile +0.03) 158 sorguda gürültü aralığında. Ana tablolar ve yukarıdaki sonuçlar bu deneyle değiştirilmedi.

### Hukukçu ön doğrulaması (tek hukukçu, 50 çift)

Avukat Beytullah Avlamaz, 50 (sorgu, madde) çiftini kör olarak işaretledi (Doğru / Kısmen / Yanlış; çiftlerin türü kendisine söylenmedi, sıra karıştırılmıştı). Soru: "bu maddenin bu şikâyetin cevabı olarak gösterilmesi uygun mu?" Çiftler: 20 altın (gold) etiket, 10 tartışmalı (yalnız bir etiketleyicinin seçtiği), 10 sistem birincisi (altın dışı), 5 zor ve 5 kolay negatif kontrol. Kod: `make_lawyer_set.py`, `analyze_lawyer.py`; çiftlerin türünü gösteren anahtar ve ham cevaplar depoya girmez (`validation/`).

| Çift türü | n | Doğru | Kısmen | Yanlış |
|---|---|---|---|---|
| Altın etiket | 20 | 18 | 1 | 1 |
| Tartışmalı etiket | 10 | 9 | 1 | 0 |
| Sistem birincisi (altın dışı) | 10 | 8 | 2 | 0 |
| Negatif kontrol | 10 | 4 | 1 | 5 |

- **Altın etiketler büyük ölçüde doğrulandı:** 19/20 Doğru ya da Kısmen. Tek "Yanlış" (m.15 çifti) için hukukçu 6502 m.8, 11, 13 ve 15'in birlikte gerektiğini yazdı; m.15 bu listede.
- **Altın dışı sistem birincilerinin hiçbiri "Yanlış" değil** (8 Doğru, 2 Kısmen). LLM denetiminin "HAYIR" dediği 4 çiftin 3'ü hukukçuya göre Doğru. Bu, sıkı gold'un bazı geçerli maddeleri dışarıda bıraktığını, yani sıkı Recall'ın bir miktar düşük çıkmış olabileceğini düşündürüyor; bu ölçülmedi.
- **Negatif kontrollerin yarısı "Yanlış" değil** (4 Doğru, 1 Kısmen). Ya hukukçu ölçütü geniş ya da bu maddeler gerçekten ilgili; bu veriyle ayrılamıyor.
- **Geri bildirim:** hukukçu bazı maddelerin tek başına yetmediğini (örn. TBK alıcının seçimlik hakları, 6502 m.48/3 ile Mesafeli Sözleşmeler m.16 birlikte) belirtti; bu, çoklu madde gold'u ya da fıkra düzeyinde etiket gerektirebilir.

**Sınırlar:** tek hukukçu, etiketleyiciler arası uyuşma ölçülemedi; 158 sorgunun yalnız 50 çifti (çoğu altın değil, seçilmiş); hukukçu "uygun mu" sorusunu yanıtladı, "en iyi madde bu mu" sorusunu yanıtlamadı; 39/50 cevap "Doğru" (olumlu eğilim olabilir). Bu cevaplar ana tablolardaki hiçbir sayıyı değiştirmedi ve gold etiketleri bu cevaplara göre güncellenmedi.

### Hata analizi (BGE-M3, Bilge, e5-large, BM25 birlikte)

- **En zor madde: Mesafeli Sözleşmeler Yönetmeliği m.15 (cayma hakkının istisnaları).** Bu maddenin gold olduğu 7 sorguda (ör. "kutuyu açtığım için iade kabul etmiyorlar", "isme özel bastırdığım panoyu iade edebilir miyim") BGE-M3 doğru maddeyi 9. ile 114. sıra arasında buldu; Bilge 6. ile 89., e5-large 13. ile 58. Madde iki parçaya bölünmüş, ilki 1428 karakterlik uzun bir istisna listesi. Listenin uzunluğunun embedding'i sulandırdığı hipotezi yukarıdaki bölme deneyinde ayrıca denendi (yönlü destek, kanıt değil).
- **Altın kaynağa göre Recall@1 (BGE-M3):** 6502 için 0.51 (n=65), Mesafeli Sözleşmeler için 0.30 (n=33), TBK için 0.12 (n=8; sorgular ilk gold maddesinin kaynağına göre gruplandı, TBK'yı gold'lardan biri olarak taşıyan 9 sorgu var). BM25 Mesafeli Sözleşmelerde 0.09. Zorluk modelden çok hangi mevzuata ait olunduğuna bağlı görünüyor.
- **Uzun sorgular daha zor.** 15 ve daha fazla kelimelik sorgularda Recall@1 BGE-M3'te 0.34, 8 kelime ve altında 0.54 (BM25 0.21 ve 0.31). Üç uzunluk grubu da 39-61 sorgu, fark yönlü bir işaret, kesin hüküm değil.
- **BGE-M3'ün Recall@1'de kaçırdığı 87 sorgunun ilk sıradaki maddesi:** 33'ü başka bir mevzuattan, 10'u TBK maddesi, 23'ü aynı mevzuattan uzak bir madde, 7'si komşu madde, 14'ü "tartışmalı" (yani geçerli sayılabilecek) bir madde. Yani bu hataların bir kısmı gerçek hata olmayabilir; ana sonuçlar sıkı gold ile verildi.
- **Ortak körlük:** BM25, BGE-M3, Bilge ve e5-large'ın hiçbiri 27 sorguyu ilk 5'te bulamadı. Bunların yedisi cayma hakkı istisnaları (m.15) sorgusu; geri kalanda kapıdan satış (6502 m.47), ayıplı mal (6502 m.11) ve kredi masrafı (6502 m.4, m.27) sorguları tekrar ediyor. Tam liste: `results/extra_analysis.txt`.
- **Sık yanlış çekilen maddeler (BGE-M3):** Satış Sonrası Hizmetler m.10 (7 kez), 6563 m.12 (5), Mesafeli Sözleşmeler m.16 (4), 6502 m.11 (4), Ticari Reklam Yönetmeliği m.27 (4).

Sınır: hata türü sınıflandırması otomatik ve kaba (madde numarası ve kaynak eşleşmesi); tek tek sorguların elle incelenmesi değildir. Altın etiketlerin yalnız bir altkümesi tek bir hukukçu tarafından kontrol edildi (yukarıdaki ön doğrulama).

## Sınırlar

- Sorgu seti küçük ve sentetik. Gerçek kullanıcı yazımıyla sonuçlar değişebilir.
- "Doğru madde" etiketlerinin yalnız bir kısmı (20 altın çift) tek bir hukukçu tarafından kontrol edildi; tam bir hukukçu onayı yok.
- Mevzuat güncellenir; korpus 2026-12-11 tarihli birleştirilmiş metindir. Gelecekte yürürlüğe girecek hükümler de metinde yer alabilir.
- Ticari Reklam Yönetmeliği m.13 (4)'te kaynak PDF'te ₺ simgesi "¨" görünüyor; kaynağa sadık bırakıldı.
- Süre ölçümleri tek makinede, tek GPU'da yapıldı; farklı koşulardan gelen süreler birbiriyle tam karşılaştırılamaz.
- Model listesi sonuçlar görüldükten sonra genişletildi; Holm düzeltmesi uygulandı ama "en iyi model" seçimi yine de örneklem içi iyimserlik taşır.
- **Sorguyu yazan model etiketi de verdi:** Claude'un yazdığı 79 sorguda hedef madde akılda tutularak yazıldı ve taslak etiket de Claude'dan geldi; bu yarıda tüm sistemler daha yüksek puan alıyor. Mutlak sayılar iyimser olabilir.
- Esnek gold (yalnız bir etiketleyicinin seçtiği maddeler de doğru) üst grubun iç sıralamasını değiştiriyor; ana sonuçlar sıkı gold ile verildi.
- Hiçbir modelin istemi ya da ayarı bu veri için ayrıca ayarlanmadı.
- 8B ve üstü modeller kapsam dışı (16 GB VRAM); Jina-ColBERT-v2 koşulamadı.

## Sonraki adımlar

Yapılmadı, sırayla düşünülen işler:
- **Gerçek sorgular:** 30-50 rızalı, gerçek kullanıcı şikayeti toplayıp ayrı raporlamak (sentetik sorgu sınırını azaltır).
- **Hukukçu doğrulaması:** ön kontrol yapıldı (tek hukukçu, 50 çift); birden fazla hukukçuyla, daha geniş ve çoklu madde gold'lu doğrulama yapılmadı.
- **Kapsam dışı eşiği:** skor eşiğiyle "bu konu kapsamımda değil" diyebilmek.
- **İnce ayar** (fine-tuning): sentetik sorgu ve kullanım koşulu riskleri yüzünden şimdilik ertelendi.
- **8B ve üstü modeller** ve **Jina-ColBERT-v2** (çok vektörlü) ölçülmedi.

## Demo (yerel)

```bash
pip install -r requirements.txt
python demo/app.py        # http://127.0.0.1:7860
```

Sorgunuzu yazın; BGE-M3 (varsayılan), Bilge veya BM25 ile en yakın maddeleri, resmî metin bağlantısıyla birlikte gösterir. Notlar:
- Sorguları kaydetmez, Gradio analitiği kapalıdır, yalnız `127.0.0.1`'de çalışır. Halka açık bir sunucuya koymadan önce bunu yeniden değerlendirin.
- "Türk Borçlar Kanunu'nu da ara" kutusu varsayılan kapalı: tüketici sorgularında TBK sonuçları çoğu zaman gürültü (yukarıdaki analiz). Bireyler arası alışveriş veya borç sorunları için işaretleyin.
- **Kapsam dışı sorulara da** en yakın maddeleri gösterir ("cevap yok" diyemez); kira, iş, aile gibi konularda sonuçlar alakasızdır.
- Bilge modelini indirmediyseniz arayüzde yalnız BGE-M3 ve BM25 görünür.
- `demo/test_demo.py`, demonun sıralamasının benchmark ile aynı olduğunu doğrular (10 sorgu × 3 yöntem, top-3 aynı).

## Tekrar üretme

```bash
python -m venv .venv && .venv/Scripts/activate        # Windows; Linux: source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements.txt
python fetch_raw.py                                   # mevzuat PDF'lerini data/raw/ altina indirir
python build_corpus.py                                # data/corpus.jsonl
python verify_corpus.py && python verify_invariants.py
# Bilge modeli gated: Hugging Face'te lisansi kabul edip `hf auth login` yapin
hf download BILGEM-AI/Bilge-embedding-1B --revision fe3d333f21dca7dc28d62bffc9d9a8660f2efd16 --local-dir models/Bilge-embedding-1B
python run_benchmark.py                               # results/ altina yazar
python analyze.py                                     # guven araliklari, uslup kirilimi
python ablation_bilge.py                              # Bilge onek ablasyonu -> results/ablation_bilge.json
# Istege bagli: guncel Bilge surumu ve mevzuat komutu -> results/bilge_update.json
hf download BILGEM-AI/Bilge-embedding-1B --revision 6bbb99d95649c27e6787f6fb1e54c2d059a3c41c --local-dir models/Bilge-embedding-1B-6bbb99d
python run_bilge_update.py
python run_extra.py && python analyze_extra.py        # e5-large, Qwen3-0.6B, reranker, hata analizi
# Daha genis model karsilastirmasi (modeller Hugging Face'ten iner; HF_HOME ile onbellek yerini secebilirsiniz):
for k in embeddinggemma-2 gte-multilingual-base f2llm-v2-4b jina-v5-text-small jina-v5-text-nano \
         multilingual-e5-base ytu-ce-cosmos-e5-large snowflake-arctic-embed-l-v2 qwen3-embedding-4b \
         jina-v3-hf granite-278m-multilingual multilingual-e5-small; do python run_model.py $k; done
python analyze_models.py                              # results/all_models.md
```

Not: Jina modelleri için `transformers>=5.4` ve `peft`, EmbeddingGemma-2 için `torchvision` (torch ile aynı CUDA build'i) gerekir; bkz. `requirements.txt`. `fetch_raw.py` güncel mevzuatı indirir; metin 2026-12-11'den farklıysa korpus ve sonuçlar da farklı çıkabilir. Bu depodaki `data/corpus.jsonl` ve `queries/queries.jsonl` o tarihteki sürümdür.

## Dizin

- Veri seti Hugging Face'te: https://huggingface.co/datasets/atiferen/bilge-model-comparison
- `data/corpus.jsonl`: madde/chunk korpusu (`id`, `madde_id`, `kanun`, `madde`, `baslik`, `metin`, `gomme_metni`)
- `queries/queries.jsonl`: sorgular (`id`, `query`, `generator`, `uslup`, `gold`, `disputed`, `gold_source`)
- `queries/claude_queries.json`, `queries/claude_labels_for_neon_queries.json`, `queries/neon_labels.json`: etiketleme geçmişi (Claude'un yazdığı sorgular ve taslak etiketleri; Claude'un Neon sorgularına verdiği etiketler; Neon'un 160 sorgu için etiketleri). Gold bunların ortak kesişimidir, bkz. Yöntem
- `results/`: `model_table.png` (17 sistem tablosu görseli, `plot_table.py`), `results.json`, `per_query.jsonl`, `analysis.txt`, `summary.md`, `extra_results.json`, `per_query_extra.jsonl`, `extra_analysis.txt`, `all_models.md`, `ablation_bilge.json`, `bilge_update.json`, `revizyon_dogrulama.json`, `recall_at_1.png`, `m15/*.json`, `models/*.json` (model başına sonuç, revizyon ve istem)
- `build_corpus.py`, `fetch_raw.py`, `verify_*.py`, `run_benchmark.py`, `analyze.py`, `ablation_bilge.py`, `run_bilge_update.py`, `run_extra.py`, `analyze_extra.py`, `run_model.py` (tek model koşucusu; `M15=1` ile m.15 bölme deneyi), `plot_recall.py` (Recall@1 grafiği), `analyze_models.py`, `make_lawyer_set.py` / `analyze_lawyer.py` (hukukçu doğrulama seti ve analizi; çıktılar `validation/` altında, depoya girmez), `plot_table.py` (tablo görseli); hukukçuya form göndermek için `make_fillable_pdf.py`, `read_pdf_answers.py`, `make_mobile_form.py`
- `demo/`: `app.py` (Gradio demosu), `test_demo.py` (benchmark ile tutarlılık), `tbk_analysis.py` (TBK analizi)
- `make_full_review.py`: görsel doğrulama için sayfa görseli + chunk paketi üretir (isteğe bağlı; Gemini çağrısı sizin tarafınızda yapılır)

## Lisans ve atıflar

- **Built with Bilge** — https://bilge.gov.tr/license. Bilge-embedding-1B, TÜBİTAK BİLGEM'in `bilge-community-1.0` lisansı altındadır; bu depoda model ağırlıkları dağıtılmaz, Hugging Face'ten indirilir. Bu çalışma TÜBİTAK veya TÜBİTAK BİLGEM tarafından onaylanmamış, test edilmemiş ve desteklenmemiştir; ölçümler yazarın kendi çalışmasıdır.
- **Hukukçu ön doğrulaması:** Av. Beytullah Avlamaz (50 çift; adı izniyle anılmıştır). Bu katkı, çalışmanın bütününe hukuki onay anlamına gelmez.
- BGE-M3: `BAAI/bge-m3` (MIT).
- **Karşılaştırılan diğer modeller** kendi lisanslarına tabidir, ağırlıkları bu depoda dağıtılmaz: MIT (multilingual-e5-large/-base/-small, YTU-CE-Cosmos-Turkish-E5-Large), Apache-2.0 (Qwen3-Embedding-0.6B/-4B, F2LLM-v2-4B, Snowflake-Arctic-Embed-L-v2.0, GTE-multilingual-base, EmbeddingGemma-2, Granite-278M, bge-reranker-v2-m3), **CC-BY-NC-4.0 (Jina-v3, Jina-v5-text-small/-nano; ticari kullanım yok)**. Lisanslar Hugging Face model sayfalarındaki etiketlere göredir (2026-12-12); kullanmadan önce kendiniz doğrulayın.
- **Mevzuat metinleri:** mevzuat.gov.tr'den alınmıştır. 5846 sayılı FSEK m.31, resmen yayımlanan kanun, yönetmelik, tebliğ ve genelgelerin "çoğaltılması, yayılması, işlenmesi veya herhangi bir suretle bunlardan faydalanmanın" serbest olduğunu söyler (metin resmî PDF'ten okundu, 2026-12-11). mevzuat.gov.tr'nin kendi "Gizlilik, Kullanım ve Telif Hakları bildirimi" okunamadı (siteye bağlantısı yok). Bu depodaki metin, sitenin birleştirilmiş sürümünden dipnotları ayıklanarak üretilmiştir; bağlayıcı metin Resmî Gazete'dir.
- **Sorgular ve etiketler LLM çıktısıdır** (Claude ve Gemini). Yalnız değerlendirme amacıyla paylaşılır. Google Şartları, hizmetten üretilen içeriğin "makine öğrenmesi modeli veya ilgili yapay zekâ teknolojisi geliştirmek için" kullanılmasını yasaklar; bu veriyi model eğitiminde kullanmayın. İçeriğin insan yazısı olmadığı açıkça belirtilmiştir.
- **Kod:** MIT Lisansı ([`LICENSE`](LICENSE)), Copyright (c) 2026 Atıf Eren Yarıkan. MIT yalnız bu deponun kodunu kapsar; Bilge modeli, BGE-M3, mevzuat metinleri ve LLM üretimi sorgular yukarıda yazılı kendi koşullarına tabidir.
