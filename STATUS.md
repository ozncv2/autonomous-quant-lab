# Sistem durumu

Son güncelleme: 2026-11-21 14:20 UTC (17:20 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 11 |
| Toplam deneme (ledger satırı) | 84 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 9 |
| Aktif ders | 32 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0011 |
| forward_test | 1 | H-0003 |
| killed | 9 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010 |

## Sıradaki iş

analyst → H-0011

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

- 2026-11-21 14:20 · orchestrator · cycle_end · H-0011 · harness: ok; Harness completed
- 2026-11-21 14:20 · harness · status_change · H-0011 · implemented -> gate_failed: Best variant p03: failed research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return
- 2026-11-21 14:20 · harness · harness_run · H-0011 · Completed 3 variants; 0 errors
- 2026-11-21 14:20 · harness · gate_run · H-0011 · Best variant p03: failed research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return
- 2026-11-21 14:20 · orchestrator · gate_run · H-0011 · RC-0040: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 14:20 · orchestrator · gate_run · H-0011 · RC-0041: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 14:20 · orchestrator · gate_run · H-0011 · RC-0042: passed=False; failed checks=research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return
- 2026-11-21 14:20 · orchestrator · cycle_start · H-0011 · harness
- 2026-11-21 14:20 · harness · harness_run · H-0011 · Starting backtest
- 2026-11-21 14:20 · orchestrator · cycle_end · H-0011 · developer_implement: ok; `research/H-0011/strategy_v1.py` dosyasını ve `impl_v1.json` notunu yazdım; sızıntı kontrolü üç varyantın hepsinde ihlal bulmadı (`leak checks passed`) ve hipotezin durumu `implemented` oldu. Soru sormam gerekmedi; spec'in çözmediği küçük noktaları (eksik satırın nasıl anlaşıldığı, tutma süresince y
- 2026-11-21 14:20 · developer · agent_end · H-0011 · `research/H-0011/strategy_v1.py` dosyasını ve `impl_v1.json` notunu yazdım; sızıntı kontrolü üç varyantın hepsinde ihlal bulmadı (`leak checks passed`) ve hipotezin durumu `implemented` oldu. Soru sormam gerekmedi; spec'in çözmediği küçük noktaları (eksik satırın nasıl anlaşıldığı, tutma süresince y
- 2026-11-21 14:20 · developer · status_change · H-0011 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 14:19 · orchestrator · cycle_start · H-0011 · developer_implement
- 2026-11-21 14:19 · developer · agent_start · H-0011 · developer_implement
- 2026-11-21 14:19 · analyst · agent_end · - · H-0011 v1 (Codex taslağı: BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT'de tersine alma) kaydedildi, durumu `spec_ready`, karar D-000021; ders yazılmadı, `state/summary.md` güncellendi. Sırada geliştiricinin uygulaması ve üç varyantın koşusu var.  Yayındaki katsayıyı

## Açık sorular

Yok.

## Uyarılar

Yok.
