# Sistem durumu

Son güncelleme: 2026-11-21 21:14 UTC (00:14 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 12 |
| Toplam deneme (ledger satırı) | 90 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 10 |
| Aktif ders | 34 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0012 |
| forward_test | 1 | H-0003 |
| killed | 10 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011 |

## Sıradaki iş

analyst → H-0012

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.

## Son olaylar

- 2026-11-21 21:14 · orchestrator · gate_run · H-0012 · RC-0044: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · gate_run · H-0012 · RC-0045: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · cycle_end · H-0012 · harness: ok; Harness completed
- 2026-11-21 21:14 · harness · status_change · H-0012 · implemented -> gate_failed: Best variant p01: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · harness · harness_run · H-0012 · Completed 3 variants; 0 errors
- 2026-11-21 21:14 · harness · gate_run · H-0012 · Best variant p01: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · gate_run · H-0012 · RC-0043: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · cycle_start · H-0012 · harness
- 2026-11-21 21:14 · harness · harness_run · H-0012 · Starting backtest
- 2026-11-21 21:14 · developer · agent_end · H-0012 · `research/H-0012/strategy_v1.py` modülünü yazdım; sızıntı kontrolünde ihlal çıkmadı ("leak checks passed") ve H-0012 `implemented` durumuna geçti. Soru sormadım ama bir veri sorununu not ettim: harness eksik mark barını işlem kapanışıyla dolduruyor, bu yüzden BTCUSDT ve XRPUSDT'deki bir günlük mark
- 2026-11-21 21:14 · orchestrator · cycle_end · H-0012 · developer_implement: ok; `research/H-0012/strategy_v1.py` modülünü yazdım; sızıntı kontrolünde ihlal çıkmadı ("leak checks passed") ve H-0012 `implemented` durumuna geçti. Soru sormadım ama bir veri sorununu not ettim: harness eksik mark barını işlem kapanışıyla dolduruyor, bu yüzden BTCUSDT ve XRPUSDT'deki bir günlük mark
- 2026-11-21 21:14 · developer · status_change · H-0012 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 21:11 · orchestrator · cycle_start · H-0012 · developer_implement
- 2026-11-21 21:11 · developer · agent_start · H-0012 · developer_implement
- 2026-11-21 21:11 · analyst · agent_end · - · H-0012 v1 (Codex taslağı: BTC ve XRP'de 5 günlük trend, açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000023, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Sırada geliştiricinin uygulaması ve üç varyantın koşusu var;

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
