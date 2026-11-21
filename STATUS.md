# Sistem durumu

Son güncelleme: 2026-11-21 14:19 UTC (17:19 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 11 |
| Toplam deneme (ledger satırı) | 78 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 9 |
| Aktif ders | 32 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0011 |
| forward_test | 1 | H-0003 |
| killed | 9 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010 |

## Sıradaki iş

developer → H-0011

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- D-000012 · 2026-11-21 10:21 · H-0006 · kill · H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.

## Son olaylar

- 2026-11-21 14:19 · analyst · agent_end · - · H-0011 v1 (Codex taslağı: BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT'de tersine alma) kaydedildi, durumu `spec_ready`, karar D-000021; ders yazılmadı, `state/summary.md` güncellendi. Sırada geliştiricinin uygulaması ve üç varyantın koşusu var.  Yayındaki katsayıyı
- 2026-11-21 14:19 · orchestrator · cycle_end · - · analyst_new: ok; H-0011 v1 (Codex taslağı: BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT'de tersine alma) kaydedildi, durumu `spec_ready`, karar D-000021; ders yazılmadı, `state/summary.md` güncellendi. Sırada geliştiricinin uygulaması ve üç varyantın koşusu var.  Yayındaki katsayıyı
- 2026-11-21 14:18 · analyst · info · H-0011 · Decision D-000021: H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- 2026-11-21 14:18 · cli · spec_added · H-0011 · Added spec: H-0011-v1
- 2026-11-21 14:18 · cli · registered · H-0011 · Registered hypothesis: BTC opsiyonlarının cuma vadesinden sonra BTCUSDT’de son saat hareketinin geri dönüşü
- 2026-11-21 14:13 · analyst · agent_start · - · analyst_new
- 2026-11-21 14:13 · orchestrator · info · - · Codex draft ready (astra/max, account hesap3)
- 2026-11-21 13:39 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 13:38 · analyst · agent_end · H-0010 · H-0010 v1 öldürüldü (`killed`): örneklem yeterliyken (~32 doğrulama dönemi) ileri aday ve gecikmeli varyant kapıdan kaldı (RC-0036, RC-0037), maliyeti aşan kazanç yalnızca olaydan sonraki ilk 5 dakikalık barda çıktı. Kayıtlar D-000020, L-0031 ve L-0032; `state/summary.md` güncellendi, H-0003'ün iler
- 2026-11-21 13:38 · orchestrator · cycle_end · H-0010 · analyst_review: ok; H-0010 v1 öldürüldü (`killed`): örneklem yeterliyken (~32 doğrulama dönemi) ileri aday ve gecikmeli varyant kapıdan kaldı (RC-0036, RC-0037), maliyeti aşan kazanç yalnızca olaydan sonraki ilk 5 dakikalık barda çıktı. Kayıtlar D-000020, L-0031 ve L-0032; `state/summary.md` güncellendi, H-0003'ün iler
- 2026-11-21 13:37 · analyst · info · H-0010 · Decision D-000020: H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- 2026-11-21 13:37 · analyst · info · - · Lesson L-0032 (active): H-0010: kâr olaydan sonraki ilk barda. p01 doğrulama 1 bar (5 dk) gecikmeyle -%4,3'ten -%14,4'e, araştırma 3 bar gecikmeyle +%5,1'den -%3,1'e indi. İlk bar dönüşü sapmış son işlem fiyatından dolum varsayar; alınabilir sayma. Sapma olayında gecikmeli varyant kârsızsa kenar yok.
- 2026-11-21 13:37 · analyst · info · - · Lesson L-0031 (active): H-0010 (5m ara kapanışta mark altı iz, H-0003 olayı olmayan sembol): dört varyant kaldı, örneklem yeterli (p01 doğrulama ~32, araştırma ~71 dönem). p01 ücret öncesi dönem başına +16/-5 bps (arş./doğ.), ücret ~9. thr 0.008'de oran araştırmada 4,9, doğrulamada -2,3 (9 dönem): tekrar yok.
- 2026-11-21 13:37 · analyst · status_change · H-0010 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: örneklem yeterliyken (p01 doğrulamada ~32, araştırmada ~71 tutma dönemi) (0.005, 0) ve (0.005, 3) varyantları kapıdan kaldı (RC-0036, RC-0037: doğrulama Sharpe -0,57 ve -2,69); doğrulamada ücret öncesi getiri de negatif, kâr yalnız olaydan sonraki ilk 5 dakikalık barda toplanıyor (1 bar gecikmeyle doğrulama -%4,3'ten -%14,4'e) ve sapmış son işlem fiyatından dolum varsayımına bağlı.
- 2026-11-21 13:35 · analyst · agent_start · H-0010 · analyst_review

## Açık sorular

Yok.

## Uyarılar

Yok.
