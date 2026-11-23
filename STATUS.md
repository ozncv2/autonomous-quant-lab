# Sistem durumu

Son güncelleme: 2026-11-23 17:04 UTC (20:04 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 6 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 25 |
| Toplam deneme (ledger satırı) | 151 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 24 |
| Aktif ders | 52 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0025 |
| rejected | 2 | H-0003, H-0013 |
| killed | 22 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0025

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000050 · 2026-11-23 17:04 · H-0025 · new_hypothesis · BTC’de başa başa dönen pozisyonların sekiz saatlik çıkış baskısını sına. Tek ileri aday guclu. Aynı fiyat geçişinde zarara giren taraf ve yalnız fiyat kullanan kol plasebodur.
- D-000049 · 2026-11-23 16:40 · H-0024 · kill · H-0024 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0084..0088). İleri aday uzlasma08 ücret öncesi ~+1 bps kazandı (eşik net 14 bps) ve fiyat08 ile tasfiye08 kontrollerinden ayrışmadı.
- D-000048 · 2026-11-23 16:30 · H-0024 · new_hypothesis · Deribit kârının serbest kaldığı 08.00 sonrasında Binance’te kaybedilen BTC korumasının yeniden kurulmasını sına. Tek ileri aday uzlasma08.
- D-000047 · 2026-11-23 15:53 · H-0023 · kill · H-0023 öldürüldü: ileri aday aday araştırma Sharpe'ında üç kontrolün gerisinde (RC-0080..0083), dört kol doğrulamada ücret öncesinde de kaybetti. Açık pozisyon artığı yön bilgisi katmadı.
- D-000046 · 2026-11-23 15:42 · H-0023 · new_hypothesis · Dört borsadaki fiyattan arındırılmış kaldıraç akışının beta-nötr ETH–BTC farkını yönlendirip yönlendirmediğini düşük devirle sına. Tek ileri aday: aday. Kontroller: zayif, gecikmeli, fiyat.
- D-000045 · 2026-11-23 15:05 · H-0022 · kill · H-0022 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0077..0079). İleri aday guclu ücret öncesinde de kaybetti, orta kolundan ayrışmadı ve eşleşmiş plasebonun gerisinde kaldı.
- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.
- D-000043 · 2026-11-23 13:09 · H-0021 · kill · H-0021 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi ama ileri aday korunan ücret öncesi ~9 bps kazandı; maliyet 14 bps, kazanç tek aydan.
- D-000042 · 2026-11-23 13:02 · H-0021 · new_hypothesis · Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyonun korunmasının Binance BTCUSDT’de dört saatlik aynı yönlü etki verip vermediğini sına. Tek ileri aday korunan.
- D-000041 · 2026-11-23 12:40 · - · retrospective · Ders derlemesi: 2 ders birleştirildi (L-0049 <- L-0021, L-0044), emekli edilen yok, 45 derse başlık verildi. Aktif ders 48'den 47'ye, özet 1772'den yaklaşık 1555 sözcüğe indi.

## Son olaylar

- 2026-11-23 17:04 · orchestrator · cycle_end · - · analyst_new: ok; H-0025 v1 (BTC'de tahmini giriş maliyetine dönen pozisyonların çıkış baskısı, taslak gpt-6.2-astra) kaydedildi ve `spec_ready` durumunda; karar D-000050, yeni ders ya da sonuç kartı yok, `state/summary.md` güncellendi (1886 sözcük). Sırada geliştiricinin dört kolu (`guclu`, `orta`, `ters_kume`, `fiy
- 2026-11-23 17:04 · analyst · agent_end · - · H-0025 v1 (BTC'de tahmini giriş maliyetine dönen pozisyonların çıkış baskısı, taslak gpt-6.2-astra) kaydedildi ve `spec_ready` durumunda; karar D-000050, yeni ders ya da sonuç kartı yok, `state/summary.md` güncellendi (1886 sözcük). Sırada geliştiricinin dört kolu (`guclu`, `orta`, `ters_kume`, `fiy
- 2026-11-23 17:04 · analyst · info · H-0025 · Decision D-000050: BTC’de başa başa dönen pozisyonların sekiz saatlik çıkış baskısını sına. Tek ileri aday guclu. Aynı fiyat geçişinde zarara giren taraf ve yalnız fiyat kullanan kol plasebodur.
- 2026-11-23 17:04 · cli · spec_added · H-0025 · Added spec: H-0025-v1
- 2026-11-23 17:04 · cli · registered · H-0025 · Registered hypothesis: BTC’de fiyat giriş maliyetine döndüğünde kaldıraçlı pozisyonların çıkış baskısı
- 2026-11-23 17:02 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap1)
- 2026-11-23 17:02 · analyst · agent_start · - · analyst_new
- 2026-11-23 16:41 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 16:40 · analyst · agent_end · H-0024 · H-0024 (spec v1) öldürüldü: beş kol da araştırma net getirisinde kaldı (RC-0084..RC-0088), aday `uzlasma08` ücret öncesi yalnız ~+1 bps kazandı ve kontrollerden ayrışmadı. Karar D-000049 ve ders L-0054 kaydedildi, `state/summary.md` güncellendi; sırada Hyblock verisi kullanan yeni bir hipotezin kayd
- 2026-11-23 16:40 · orchestrator · cycle_end · H-0024 · analyst_review: ok; H-0024 (spec v1) öldürüldü: beş kol da araştırma net getirisinde kaldı (RC-0084..RC-0088), aday `uzlasma08` ücret öncesi yalnız ~+1 bps kazandı ve kontrollerden ayrışmadı. Karar D-000049 ve ders L-0054 kaydedildi, `state/summary.md` güncellendi; sırada Hyblock verisi kullanan yeni bir hipotezin kayd
- 2026-11-23 16:40 · analyst · info · H-0024 · Decision D-000049: H-0024 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0084..0088). İleri aday uzlasma08 ücret öncesi ~+1 bps kazandı (eşik net 14 bps) ve fiyat08 ile tasfiye08 kontrollerinden ayrışmadı.
- 2026-11-23 16:39 · analyst · info · - · Lesson L-0054 (active): H-0024 (Deribit 08.00 uzlaşması sonrası 24s hareket x karşı taraf 100k+ Binance tasfiyesi/hacim üst çeyrek, BTCUSDT'de ters yönde 4s): araştırma net bps/giriş uzlasma08 -12,9, orta08 -16,5, fiyat08 -15,2, tasfiye08 -16,4, sahte16 -35,7; maliyet 14, 120-131 giriş. Aday brüt ~+1, ayrışmadı.
- 2026-11-23 16:39 · analyst · status_change · H-0024 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırmada 124/127/120/121/131 giriş) beş kol da araştırma net getirisinde kaldı (RC-0084..0088); ileri aday uzlasma08 nominal başına net -12,9 bps ile 14 bps eşiğinin altında kaldı, ücret öncesi yalnız ~+1 bps kazandı ve fiyat08 (-15,2) ile tasfiye08 (-16,4) kontrollerinden yarım standart hatadan az ayrıştı; uzlaşma sonrası koruma yenileme akışı ölçülebilir fiyat etkisi vermedi.
- 2026-11-23 16:38 · orchestrator · cycle_start · H-0024 · analyst_review
- 2026-11-23 16:38 · analyst · agent_start · H-0024 · analyst_review

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
