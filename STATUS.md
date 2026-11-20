# Sistem durumu

Son güncelleme: 2026-11-20 09:51 UTC (12:51 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 4 |
| Toplam deneme (ledger satırı) | 48 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 3 |
| Aktif ders | 20 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 1 | H-0003 |
| killed | 3 | H-0001, H-0002, H-0004 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000008 · 2026-11-20 09:50 · H-0004 · kill · H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.
- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-20 09:51 · analyst · agent_end · H-0004 · H-0004 (spec v1) öldürüldü: sekiz varyantın hepsinde doğrulama Sharpe 0,3'ün altında kaldı (en iyi RC-0023, 0,10), yani spec'te önceden yazılı öldürme ölçütü gerçekleşti. Kayıtlar: karar D-000008, dersler L-0019 ve L-0020, sonuç kartları RC-0017..RC-0024; `state/summary.md` güncellendi.  Sırada hipo
- 2026-11-20 09:51 · orchestrator · cycle_end · H-0004 · analyst_review: ok; H-0004 (spec v1) öldürüldü: sekiz varyantın hepsinde doğrulama Sharpe 0,3'ün altında kaldı (en iyi RC-0023, 0,10), yani spec'te önceden yazılı öldürme ölçütü gerçekleşti. Kayıtlar: karar D-000008, dersler L-0019 ve L-0020, sonuç kartları RC-0017..RC-0024; `state/summary.md` güncellendi.  Sırada hipo
- 2026-11-20 09:50 · analyst · info · H-0004 · Decision D-000008: H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.
- 2026-11-20 09:50 · analyst · status_change · H-0004 · gate_failed -> killed: Sekiz varyantın hepsinde doğrulama Sharpe 0,3'ün altında kaldı (en iyi 0,10; spec'te önceden yazılı öldürme ölçütü): long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf doğrulamada maliyet öncesinde de zararda; hesap payı ve OI değişimi zorunlu satışı işlenebilir biçimde ayırmıyor.
- 2026-11-20 09:50 · analyst · info · - · Lesson L-0020 (active): H-0004: 1 bar gecikme dört mirror=0 varyantında doğrulamayı iyileştirdi (p07 +%0,3 yerine +%5,0), H-0003'te de (L-0018): zorunlu satış olayında ilk 15 dk düşüş sürüyor; gecikmeli girişi baştan tasarla, sonradan ekleme. Ayna (short) tarafı doğrulamada maliyet öncesi de zararda (L-0010).
- 2026-11-20 09:50 · analyst · info · - · Lesson L-0019 (active): H-0004 (düşüş + long hesap payı ve OI düşüşü; sembol long, evren short): 16 barda maliyet öncesi kazanç maliyete eşit (doğrulama p07 +%7,3'e %7,1; p03 +%14,0'a %13,9), 4 barda 0,25-0,57 katı. Eşik 2,5'ten 3,5'e çıkınca oran 1'i aşmadı: hesap payı zorunlu akışı ayırmıyor (L-0006).
- 2026-11-20 09:48 · orchestrator · cycle_start · H-0004 · analyst_review
- 2026-11-20 09:48 · analyst · agent_start · H-0004 · analyst_review
- 2026-11-20 09:47 · orchestrator · cycle_end · H-0004 · harness: ok; Harness completed
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0017: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0018: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0019: passed=False; failed checks=research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0020: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0021: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-20 09:47 · orchestrator · gate_run · H-0004 · RC-0022: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
