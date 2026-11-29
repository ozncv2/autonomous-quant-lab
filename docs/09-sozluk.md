# 9. Sözlük

Her kavramın tek bir adı vardır; belgelerde ve raporlarda bu adlar kullanılır. Parantez içindeki İngilizce ad kodda
ve kayıtlarda geçen karşılıktır.

## Süreç

| Kavram | Anlamı | Örnek |
|---|---|---|
| **Tur** | Bir fikrin yazılmasından dinlenmeye kadar geçen adımların tamamı | H-0026'nın yazılıp öldürülmesi bir turdur |
| **Adım** (cycle) | Orkestratörün tek seferde yaptığı tek iş | `python -m lab cycle` bir adım atar |
| **Hipotez** (hypothesis) | Sınanacak fikir; kimliği `H-0001` biçimindedir | H-0021 |
| **Kart** (card) | Hipotezin kimlik dosyası: başlık, aile, mekanizma, durum | `research/H-0021/card.json` |
| **Spec** | Fikrin geliştiricinin tahmin yürütmeden kodlayabileceği tarifi; sürümlüdür ve değişmez | `spec_v1.json` |
| **Kol** (variant) | Spec'teki parametre kombinasyonlarından biri | H-0025'in dört kolu |
| **İleri aday** | Sonuçtan önce seçilen ve fikri temsil eden kol | H-0025'te `guclu` |
| **Kontrol kolu** (plasebo) | Fikrin gerçekten işe yarayıp yaramadığını ayırmak için kurulan karşılaştırma kolu | H-0025'te Hyblock'suz `fiyat` kolu |
| **Revizyon** | Aynı hipotezin yeni spec sürümü; hipotez başına en çok 10 | Henüz hiç kullanılmadı |
| **Mezarlık** (graveyard) | Ölen fikirler ve ölüm nedenleri | `state/graveyard.jsonl` |
| **Ders** (lesson) | Bir sonuçtan çıkarılan ve sonraki fikirlere aktarılan bilgi; kimliği `L-0001` | L-0017 |
| **Karar** (decision) | Analistin kayıtlı kararı; kimliği `D-000001` | D-000053 |
| **Sonuç kartı** (result card) | Bir kolun ölçüm sonucu; kimliği `RC-0001` | RC-0016 |
| **Brifing** | Ajana görev başında verilen, rolüne özel bilgi paketi | `lab/context.py` |
| **Taslak** | Codex'in yazdığı ve analistin incelediği yeni hipotez önerisi | `scratch/codex_*` |
| **Derleme** (curation) | Her 10 turda analistin ders hafızasını birleştirip özetlemesi | `analyst_curate` adımı |

## Sınavlar ve dönemler

| Kavram | Anlamı |
|---|---|
| **Araştırma dönemi** | 2023-11-01 – 2025-08-31; strateji burada kurulur |
| **Doğrulama dönemi** | 2025-09-01 – 2026-06-30; kapı burada ölçer |
| **Kilitli dönem** (holdout) | 2026-07-01 – 2026-11-15; yalnızca ikinci sınav okur |
| **Ön eleme** (research screen) | Araştırma döneminde kârsız kolun doğrulama dönemine hiç bakılmaması |
| **Kapı** (gate) | Doğrulama dönemindeki kabul ölçütleri; ilk sınav (`config/gate.toml`) |
| **Denetim** (audit) | Kapıyı geçen kodun geleceğe bakış ve spec'e uygunluk açısından okunması |
| **Terfi** (promote) | Analistin denetimden çıkan adayı ikinci sınava gönderme kararı |
| **İkinci sınav** | Adayın kilitli dönemde bir kez sınanması |
| **Demoya hazır** (accepted) | Kapıyı, denetimi ve ikinci sınavı geçen aday; `demoya_hazir.md` üretilir |

## Ölçüler

| Kavram | Anlamı |
|---|---|
| **bps** | Baz puan: %0,01. 14 bps = %0,14 |
| **Net getiri** | Ücret, kayma ve fonlama düşüldükten sonraki getiri |
| **Fiyat kazancı** | Ücret ve fonlama öncesi, yalnızca fiyat hareketinden gelen toplamsal kazanç |
| **Sharpe** | Günlük getirilerin ortalamasının oynaklığa oranı, yıllıklandırılmış (√365) |
| **En büyük düşüş** (max drawdown) | Sermayenin zirveden en derin düşüşü |
| **İşlem** (trade) | Bir sembolde pozisyonun açılıp kapanması; sepetin her bacağı ayrı sayılır |
| **Giriş barı** | En az bir işlemin açıldığı farklı bar sayısı; aynı barda açılan sepet bir sayılır |
| **Bağımsız dönem** (episode) | Portföyün kesintisiz pozisyonda kaldığı ayrı dönem sayısı |
| **En iyi ay payı** | Kârın en iyi takvim ayından gelen kısmı |
| **Maliyet stresi** | Ücret ve kaymanın 1,5 katıyla yeniden ölçüm |
| **Gecikme testi** | İşlemin 1 bar geç yapılmasıyla yeniden ölçüm |
| **Deflated Sharpe** | Çoklu denemeyi hesaba katan Sharpe düzeltmesi; yalnızca bilgi içindir |

## Piyasa

| Kavram | Anlamı |
|---|---|
| **Perpetual (perp)** | Vadesi olmayan vadeli sözleşme; fiyatı spot'a fonlama ödemeleriyle bağlanır |
| **Fonlama** (funding) | Long ve short taraflar arasında periyodik ödeme (çoğu sözleşmede 8 saatte bir) |
| **Mark fiyatı** | Borsanın tasfiye ve kâr/zarar için kullandığı adil fiyat |
| **Tasfiye** (liquidation) | Teminatı yetmeyen pozisyonun borsa tarafından zorla kapatılması. Long tasfiyesi zorunlu satıştır |
| **Açık pozisyon** (OI) | Piyasada açık duran toplam sözleşme miktarı |
| **Taker** | Piyasadaki emri hemen alan taraf; ücreti daha yüksektir |
| **Korunmalı çift** | Bir sembolde long, diğerinde short; piyasa yönünü nötrler, maliyeti iki katıdır |
| **Kesitsel** | Aynı anda semboller arası sıralamaya dayanan (ör. en güçlüyü al, en zayıfı sat) |
