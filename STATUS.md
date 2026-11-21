# Sistem durumu

Son güncelleme: 2026-11-21 13:35 UTC (16:35 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 10 |
| Toplam deneme (ledger satırı) | 78 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 8 |
| Aktif ders | 30 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0010 |
| forward_test | 1 | H-0003 |
| killed | 8 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009 |

## Sıradaki iş

analyst → H-0010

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

- 2026-11-21 13:35 · harness · harness_run · H-0010 · Completed 4 variants; 0 errors
- 2026-11-21 13:35 · harness · gate_run · H-0010 · Best variant p01: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 13:35 · orchestrator · gate_run · H-0010 · RC-0036: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 13:35 · orchestrator · gate_run · H-0010 · RC-0037: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 13:35 · orchestrator · gate_run · H-0010 · RC-0038: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 13:35 · orchestrator · gate_run · H-0010 · RC-0039: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 13:35 · orchestrator · cycle_end · H-0010 · harness: ok; Harness completed
- 2026-11-21 13:35 · harness · status_change · H-0010 · implemented -> gate_failed: Best variant p01: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 13:34 · harness · harness_run · H-0010 · Starting backtest
- 2026-11-21 13:34 · orchestrator · cycle_start · H-0010 · harness
- 2026-11-21 13:34 · orchestrator · cycle_end · H-0010 · developer_implement: ok; `research/H-0010/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım. Sızıntı kontrolü ihlal bulmadı ("H-0010: leak checks passed"), not doğrulamadan geçti ve hipotez `implemented` durumuna alındı. Soru sormam gerekmedi; spec'teki bilgi amaçlı olay sayımı bu rolde betik çalıştırmak yasak olduğu
- 2026-11-21 13:34 · developer · agent_end · H-0010 · `research/H-0010/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım. Sızıntı kontrolü ihlal bulmadı ("H-0010: leak checks passed"), not doğrulamadan geçti ve hipotez `implemented` durumuna alındı. Soru sormam gerekmedi; spec'teki bilgi amaçlı olay sayımı bu rolde betik çalıştırmak yasak olduğu
- 2026-11-21 13:34 · developer · status_change · H-0010 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 13:31 · orchestrator · cycle_start · H-0010 · developer_implement
- 2026-11-21 13:31 · developer · agent_start · H-0010 · developer_implement

## Açık sorular

Yok.

## Uyarılar

Yok.
