# Sistem durumu

Son güncelleme: 2026-11-19 14:35 UTC (17:35 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 2 |
| Toplam deneme (ledger satırı) | 24 |
| Kapıyı geçen sonuç | 0 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 1 |
| Aktif ders | 7 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0002 |
| killed | 1 | H-0001 |

## Sıradaki iş

analyst → H-0002

## Kapıyı geçen adaylar

Henüz yok.

## Son kararlar

- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0007: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0008: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0009: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0010: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0011: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0012: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · cycle_end · H-0002 · harness: ok; Harness completed
- 2026-11-19 14:35 · harness · status_change · H-0002 · implemented -> gate_failed: Best variant p06: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · harness · harness_run · H-0002 · Completed 6 variants; 0 errors
- 2026-11-19 14:35 · harness · gate_run · H-0002 · Best variant p06: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · harness · harness_run · H-0002 · Starting backtest
- 2026-11-19 14:35 · orchestrator · cycle_start · H-0002 · harness
- 2026-11-19 14:34 · developer · agent_end · H-0002 · I implemented spec v1 of H-0002, the leak check passed with no violations, and H-0002 is now marked `implemented`. I did not run the spec's own sanity count of about 164 flush bars, because the system blocked the script I needed for it.  **What `research/H-0002/strategy_v1.py` does:** - **Settings:*
- 2026-11-19 14:34 · orchestrator · cycle_end · H-0002 · developer_implement: ok; I implemented spec v1 of H-0002, the leak check passed with no violations, and H-0002 is now marked `implemented`. I did not run the spec's own sanity count of about 164 flush bars, because the system blocked the script I needed for it.  **What `research/H-0002/strategy_v1.py` does:** - **Settings:*
- 2026-11-19 14:34 · developer · status_change · H-0002 · spec_ready -> implemented: strategy_v1 ready

## Açık sorular

Yok.

## Uyarılar

Yok.
