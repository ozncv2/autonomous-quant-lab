# Sistem durumu

Son güncelleme: 2026-11-21 09:17 UTC (12:17 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 5 |
| Toplam deneme (ledger satırı) | 52 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 3 |
| Aktif ders | 20 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0005 |
| forward_test | 1 | H-0003 |
| killed | 3 | H-0001, H-0002, H-0004 |

## Sıradaki iş

analyst → H-0005

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000009 · 2026-11-20 10:39 · H-0005 · new_hypothesis · H-0005 v1: yüksek hacimli taker satışına rağmen düşmeyen sembolü, bir bar bekleyip sepete göre en az 120 bps iskonto kalıyorsa 16 bar sepete karşı long tut; iki satış eşiği (z 2,0/2,5).
- D-000008 · 2026-11-20 09:50 · H-0004 · kill · H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.
- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-21 09:17 · orchestrator · cycle_end · H-0005 · harness: ok; Harness completed
- 2026-11-21 09:17 · harness · status_change · H-0005 · implemented -> gate_failed: Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · harness · harness_run · H-0005 · Completed 2 variants; 0 errors
- 2026-11-21 09:17 · harness · gate_run · H-0005 · Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · orchestrator · gate_run · H-0005 · RC-0025: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · orchestrator · gate_run · H-0005 · RC-0026: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · orchestrator · cycle_start · H-0005 · harness
- 2026-11-21 09:17 · harness · harness_run · H-0005 · Starting backtest
- 2026-11-21 09:17 · developer · agent_end · H-0005 · Stratejiyi `research/H-0005/strategy_v1.py` dosyasına, uygulama notunu `research/H-0005/impl_v1.json` dosyasına yazdım; `lab leakcheck H-0005` ihlal bulmadı ve hipotez `implemented` durumuna geçti. Soru sormadım; varsayımlar notta duruyor, bunlardan biri e barının satır konumunun en az 672 olması ge
- 2026-11-21 09:17 · orchestrator · cycle_end · H-0005 · developer_implement: ok; Stratejiyi `research/H-0005/strategy_v1.py` dosyasına, uygulama notunu `research/H-0005/impl_v1.json` dosyasına yazdım; `lab leakcheck H-0005` ihlal bulmadı ve hipotez `implemented` durumuna geçti. Soru sormadım; varsayımlar notta duruyor, bunlardan biri e barının satır konumunun en az 672 olması ge
- 2026-11-21 09:16 · developer · status_change · H-0005 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 09:13 · orchestrator · cycle_start · H-0005 · developer_implement
- 2026-11-21 09:13 · developer · agent_start · H-0005 · developer_implement
- 2026-11-20 10:39 · analyst · agent_end · - · H-0005 (satış emilimi, order_flow) spec v1 ile `spec_ready` durumunda; karar D-000009 kaydedildi, `state/summary.md` güncellendi, bu görevde ders yazılmadı. Codex taslağının fikri ve kuralları aynen kaldı (karta kaybeden taraf ve aleyhte kanıt eklendi, `leverage` üst sınırı 1.0 yapıldı, geliştirici
- 2026-11-20 10:39 · orchestrator · cycle_end · - · analyst_new: ok; H-0005 (satış emilimi, order_flow) spec v1 ile `spec_ready` durumunda; karar D-000009 kaydedildi, `state/summary.md` güncellendi, bu görevde ders yazılmadı. Codex taslağının fikri ve kuralları aynen kaldı (karta kaybeden taraf ve aleyhte kanıt eklendi, `leverage` üst sınırı 1.0 yapıldı, geliştirici

## Açık sorular

Yok.

## Uyarılar

Yok.
