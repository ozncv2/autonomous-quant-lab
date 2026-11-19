# Sistem durumu

Son güncelleme: 2026-11-19 13:06 UTC (16:06 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 1 |
| Toplam deneme (ledger satırı) | 12 |
| Kapıyı geçen sonuç | 0 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 1 |
| Aktif ders | 4 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| killed | 1 | H-0001 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

Henüz yok.

## Son kararlar

- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-19 13:06 · analyst · agent_end · H-0001 · H-0001 is killed: all six variants lost money in validation even before costs, so there is no fixable cause to revise against.  - **Diagnosis:** research Sharpe was 1.00–1.78, matching the exploration, so the implementation is not the problem. Validation Sharpe was -1.00 to -1.90 with net returns of
- 2026-11-19 13:06 · orchestrator · cycle_end · H-0001 · analyst_review: ok; H-0001 is killed: all six variants lost money in validation even before costs, so there is no fixable cause to revise against.  - **Diagnosis:** research Sharpe was 1.00–1.78, matching the exploration, so the implementation is not the problem. Validation Sharpe was -1.00 to -1.90 with net returns of
- 2026-11-19 13:06 · analyst · status_change · H-0001 · gate_failed -> killed: Altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (doğrulama Sharpe -1,0 ile -1,9, araştırma 1,0 ile 1,8): global hesap L/S z-skoruyla kalabalığa karşı kesitsel sepetin etkisi örneklem dışında işaret değiştirdi, maliyet ya da uygulama kaynaklı düzeltilebilir bir neden yok.
- 2026-11-19 13:05 · analyst · info · H-0001 · Decision D-000002: H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- 2026-11-19 13:04 · analyst · info · - · Lesson L-0004 (active): Araştırma bölgesi sağlamlık kontrolleri (iki yarı pozitif, 29/30 komşu pozitif, gecikmeyle Sharpe 1,33) doğrulamadaki işaret dönüşünü öngörmedi; hepsi aynı 22 ayı paylaşır. 10 aylık Sharpe'ın standart hatası ~1,1: tahmin aralığı negatifi içermeli. IC ~0,015 uyarı işaretiydi.
- 2026-11-19 13:04 · analyst · info · - · Lesson L-0003 (active): Günlük kesitsel kalabalık-karşıtı sepet (global_account_ls_ratio z-skoru): 6 varyantta araştırma Sharpe 1,0–1,8, doğrulama -1,0/-1,9; kayıp maliyet öncesinde de var. 1 bar gecikme doğrulamayı 5 varyantta iyileştirdi: zararın çoğu ilk günde. Parametre varyantıyla yeniden deneme.
- 2026-11-19 13:01 · orchestrator · cycle_start · H-0001 · analyst_review
- 2026-11-19 13:01 · analyst · agent_start · H-0001 · analyst_review
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0006: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · cycle_end · H-0001 · harness: ok; Harness completed
- 2026-11-19 13:00 · harness · harness_run · H-0001 · Completed 6 variants; 0 errors
- 2026-11-19 13:00 · harness · gate_run · H-0001 · Best variant p05: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0001: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0002: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 13:00 · orchestrator · gate_run · H-0001 · RC-0003: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

## Açık sorular

Yok.

## Uyarılar

Yok.
