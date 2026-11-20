# Sistem durumu

Son güncelleme: 2026-11-20 07:54 UTC (10:54 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 3 |
| Toplam deneme (ledger satırı) | 32 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 2 |
| Aktif ders | 15 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_passed | 1 | H-0003 |
| killed | 2 | H-0001, H-0002 |

## Sıradaki iş

auditor → H-0003

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-20 07:54 · orchestrator · cycle_end · H-0003 · harness: ok; Harness completed
- 2026-11-20 07:54 · harness · status_change · H-0003 · implemented -> gate_passed: Passing results: RC-0016
- 2026-11-20 07:54 · harness · harness_run · H-0003 · Completed 4 variants; 0 errors
- 2026-11-20 07:54 · harness · gate_run · H-0003 · Passing results: RC-0016
- 2026-11-20 07:54 · orchestrator · gate_run · H-0003 · RC-0013: passed=False; failed checks=validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, ex_best_month_net_return
- 2026-11-20 07:54 · orchestrator · gate_run · H-0003 · RC-0014: passed=False; failed checks=validation_sharpe
- 2026-11-20 07:54 · orchestrator · gate_run · H-0003 · RC-0015: passed=False; failed checks=validation_sharpe, sharpe_ratio_val_to_research, ex_best_month_net_return
- 2026-11-20 07:54 · orchestrator · gate_run · H-0003 · RC-0016: passed=True; failed checks=none
- 2026-11-20 07:54 · orchestrator · cycle_start · H-0003 · harness
- 2026-11-20 07:54 · harness · harness_run · H-0003 · Starting backtest
- 2026-11-20 07:53 · developer · agent_end · H-0003 · H-0003 spec v1'i spec'te yazdığı gibi uyguladım. Sızıntı kontrolü ihlal bulmadı ve hipotez `implemented` durumuna geçti. Ancak spec'in istediği olay sayısı kontrolünü çalıştıramadım.  **Ne yapıldı:** `research/H-0003/strategy_v1.py` dosyasında `TIMEFRAME = "15m"`, `DATASETS = []` ve `SYMBOLS = None`
- 2026-11-20 07:53 · orchestrator · cycle_end · H-0003 · developer_implement: ok; H-0003 spec v1'i spec'te yazdığı gibi uyguladım. Sızıntı kontrolü ihlal bulmadı ve hipotez `implemented` durumuna geçti. Ancak spec'in istediği olay sayısı kontrolünü çalıştıramadım.  **Ne yapıldı:** `research/H-0003/strategy_v1.py` dosyasında `TIMEFRAME = "15m"`, `DATASETS = []` ve `SYMBOLS = None`
- 2026-11-20 07:53 · developer · status_change · H-0003 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-20 07:49 · orchestrator · error · - · Interrupted cycle: analyst_new started at 2026-11-19T14:45:31Z ended without a result (the process died or the machine stopped)
- 2026-11-20 07:49 · orchestrator · cycle_end · - · analyst_new: interrupted

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
