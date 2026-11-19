# Sistem durumu

Son güncelleme: 2026-11-19 13:00 UTC (16:00 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 1 |
| Toplam deneme (ledger satırı) | 12 |
| Kapıyı geçen sonuç | 0 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 0 |
| Aktif ders | 2 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0001 |

## Sıradaki iş

analyst → H-0001

## Kapıyı geçen adaylar

Henüz yok.

## Son kararlar

- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0006: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · cycle_end · H-0001 · harness: ok; Harness completed
- 2026-11-19 13:00 · harness · harness_run · H-0001 · Completed 6 variants; 0 errors
- 2026-11-19 13:00 · harness · gate_run · H-0001 · Best variant p05: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0001: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0002: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0003: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0004: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0005: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · harness · status_change · H-0001 · implemented -> gate_failed: Best variant p05: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 12:57 · orchestrator · cycle_start · H-0001 · harness
- 2026-11-19 12:57 · harness · harness_run · H-0001 · Starting backtest
- 2026-11-19 08:29 · orchestrator · cycle_start · H-0001 · harness
- 2026-11-19 08:29 · harness · harness_run · H-0001 · Starting backtest
- 2026-11-19 08:24 · orchestrator · cycle_start · H-0001 · harness

## Açık sorular

Yok.

## Uyarılar

Yok.
