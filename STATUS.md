# Sistem durumu

Son güncelleme: 2026-11-21 13:31 UTC (16:31 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 10 |
| Toplam deneme (ledger satırı) | 70 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 8 |
| Aktif ders | 30 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0010 |
| forward_test | 1 | H-0003 |
| killed | 8 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009 |

## Sıradaki iş

developer → H-0010

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- D-000012 · 2026-11-21 10:21 · H-0006 · kill · H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.
- D-000011 · 2026-11-21 09:41 · H-0006 · new_hypothesis · Likidite riski primini tek varyantla sına. Her sekiz günde bir BTC betası eşleşen dört uzun ve dört kısa sözleşme seç, yedi gün taşı.
- D-000010 · 2026-11-21 09:21 · H-0005 · kill · H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.

## Son olaylar

- 2026-11-21 13:31 · analyst · agent_end · - · H-0010 v1 kaydedildi ve `spec_ready` durumunda; karar D-000019 yazıldı, `state/summary.md` güncellendi, bu görevde ders (L-) ya da sonuç kartı (RC-) yok.  Codex'in sektör momentumu taslağı birinci adımda kaldı (yalnız-fiyat sinyal, yayından aktarılmış kilit büyüklük), bu yüzden yerine kendi fikrimi
- 2026-11-21 13:31 · orchestrator · cycle_end · - · analyst_new: ok; H-0010 v1 kaydedildi ve `spec_ready` durumunda; karar D-000019 yazıldı, `state/summary.md` güncellendi, bu görevde ders (L-) ya da sonuç kartı (RC-) yok.  Codex'in sektör momentumu taslağı birinci adımda kaldı (yalnız-fiyat sinyal, yayından aktarılmış kilit büyüklük), bu yüzden yerine kendi fikrimi
- 2026-11-21 13:30 · analyst · info · H-0010 · Decision D-000019: H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- 2026-11-21 13:30 · cli · spec_added · H-0010 · Added spec: H-0010-v1
- 2026-11-21 13:29 · cli · registered · H-0010 · Registered hypothesis: Mark altı kapanış izinin 5 dakikalık ara kapanışlarda bağımsız tekrarı: sembol long, evren short
- 2026-11-21 13:23 · analyst · agent_start · - · analyst_new
- 2026-11-21 13:23 · orchestrator · info · - · Codex draft ready (astra/max, account hesap2)
- 2026-11-21 12:53 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 12:52 · analyst · agent_end · H-0009 · H-0009 (spec v1) öldürüldü: önceden seçilen ileri aday `ana40` yeterli örneklemle kapıdan kaldı (RC-0033; RC-0034 ve RC-0035 de kaldı) ve kontrol sırası öngörünün tersi çıktı. Karar D-000018, dersler L-0029 ve L-0030 kaydedildi, `state/summary.md` güncellendi; açık hipotez kalmadı, sıradaki iş yeni
- 2026-11-21 12:52 · orchestrator · cycle_end · H-0009 · analyst_review: ok; H-0009 (spec v1) öldürüldü: önceden seçilen ileri aday `ana40` yeterli örneklemle kapıdan kaldı (RC-0033; RC-0034 ve RC-0035 de kaldı) ve kontrol sırası öngörünün tersi çıktı. Karar D-000018, dersler L-0029 ve L-0030 kaydedildi, `state/summary.md` güncellendi; açık hipotez kalmadı, sıradaki iş yeni
- 2026-11-21 12:52 · analyst · info · H-0009 · Decision D-000018: H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- 2026-11-21 12:51 · analyst · info · - · Lesson L-0030 (active): H-0009 kontrolleri: işlem başına brüt (araştırma/doğrulama, bps) yogun20 -20/+5, ana40 -13/+6, daralma40 +6/+14: OI azalan günler iki bölgede de en iyi, doz-tepki yok. OI artışı devamı güçlendirmedi. Kilit büyüklük doğrulanmamış CME kaynağından alınmıştı (L-0028 tekrarı).
- 2026-11-21 12:51 · analyst · status_change · H-0009 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: ileri aday ana40 yeterli örneklemle (araştırma 226, doğrulama 124 işlem) kapıdan kaldı (RC-0033: araştırma net -%18,9, Sharpe -1,26; doğrulama net -%3,1, Sharpe -0,39); işlem başına brüt getiri araştırmada ~-13 bps, doğrulamada ~+6 bps (kuruluş varsayımı 45, maliyet 14) ve kontrol sıralaması öngörünün tersi çıktı (OI azalan günler iki bölgede de en iyi, yoğun sinyal araştırmada en kötü; RC-0034, RC-0035): BTC'de OI artışı x fonlama değişimi ertesi günün yönünü öngörmüyor.
- 2026-11-21 12:51 · analyst · info · - · Lesson L-0029 (active): H-0009 (BTC, 24s OI artışı x fonlama değişimi yönünde 1 gün): ana40 araştırma net -%18,9, doğrulama -%3,1 (226/124 işlem, sıklık tasarlandığı gibi ~%40). İşlem başına brüt -13/+6 bps, kuruluş varsayımı 45, maliyet 14. Yön bilgisi yok; ters işaret de araştırmada maliyeti aşmaz.
- 2026-11-21 12:50 · analyst · agent_start · H-0009 · analyst_review

## Açık sorular

Yok.

## Uyarılar

Yok.
