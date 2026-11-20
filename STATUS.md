# Sistem durumu

Son güncelleme: 2026-11-20 09:47 UTC (12:47 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 4 |
| Toplam deneme (ledger satırı) | 48 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 2 |
| Aktif ders | 18 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0004 |
| forward_test | 1 | H-0003 |
| killed | 2 | H-0001, H-0002 |

## Sıradaki iş

analyst → H-0004

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-20 09:47 · orchestrator · cycle_end · H-0004 · harness: ok; Harness completed
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0017: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0018: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0019: passed=False; failed checks=research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0020: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0021: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0022: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0023: passed=False; failed checks=validation_sharpe, cost_stress_net_return, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0024: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · harness · status_change · H-0004 · implemented -> gate_failed: Best variant p07: failed validation_sharpe, cost_stress_net_return, ex_best_month_net_return
- 2026-11-20 09:47 · harness · harness_run · H-0004 · Completed 8 variants; 0 errors
- 2026-11-20 09:47 · harness · gate_run · H-0004 · Best variant p07: failed validation_sharpe, cost_stress_net_return, ex_best_month_net_return
- 2026-11-20 09:44 · orchestrator · cycle_start · H-0004 · harness
- 2026-11-20 09:44 · harness · harness_run · H-0004 · Starting backtest
- 2026-11-20 08:59 · orchestrator · cycle_end · H-0004 · developer_implement: ok; H-0004'ün 1. spec sürümünü uyguladım. Sızıntı kontrolü hiçbir ihlal bulmadı ve hipotez `implemented` durumuna geçti.  **Yazılan dosyalar:** - `research/H-0004/strategy_v1.py`: `TIMEFRAME = "15m"`, `DATASETS = ["metrics_5m"]`, `SYMBOLS = None`. Spec'teki sabitler modül düzeyinde duruyor. Parametreler

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
