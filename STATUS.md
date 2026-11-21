# Sistem durumu

Son güncelleme: 2026-11-21 09:22 UTC (12:22 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 5 |
| Toplam deneme (ledger satırı) | 52 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 4 |
| Aktif ders | 22 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 1 | H-0003 |
| killed | 4 | H-0001, H-0002, H-0004, H-0005 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000010 · 2026-11-21 09:21 · H-0005 · kill · H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.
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

- 2026-11-21 09:22 · analyst · agent_end · H-0005 · H-0005 spec v1 öldürüldü (`killed`): `z_sell` 2,0'da bölge başına tek olay dönemi, 2,5'te sıfır olay çıktı, yani kenar ölçülemedi. Önceden yazılı hacim revizyonunu (2 kattan 1,5 kata) bilerek kullanmadım; ~20 katlık açığı kapatamayacağı gerekçesi D-000010'da yazılı.  Kayıtlar: karar D-000010, dersle
- 2026-11-21 09:22 · orchestrator · cycle_end · H-0005 · analyst_review: ok; H-0005 spec v1 öldürüldü (`killed`): `z_sell` 2,0'da bölge başına tek olay dönemi, 2,5'te sıfır olay çıktı, yani kenar ölçülemedi. Önceden yazılı hacim revizyonunu (2 kattan 1,5 kata) bilerek kullanmadım; ~20 katlık açığı kapatamayacağı gerekçesi D-000010'da yazılı.  Kayıtlar: karar D-000010, dersle
- 2026-11-21 09:21 · analyst · status_change · H-0005 · gate_failed -> killed: Olay ölçülemeyecek kadar nadir çıktı (z_sell 2,0'da araştırma ve doğrulamada birer olay dönemi, N16=1,0; z_sell 2,5'te sıfır; RC-0025, RC-0026): kenar yastığını kuran koşullar (120 bps kalan iskonto, mutlak satış payı, 2 kat hacim, düşmeyen kapanış) olayı yok ediyor, önceden yazılı hacim revizyonu ~20 katlık açığı kapatamaz ve koşulları gevşetmek beklenen etkiyi maliyetin altındaki koşulsuz geri dönüşe indirir; mekanizma sınanamadı, emir defteri ya da tasfiye verisiyle doğrudan gözlenen emilim yeni hipotez olur.
- 2026-11-21 09:21 · analyst · info · H-0005 · Decision D-000010: H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.
- 2026-11-21 09:20 · analyst · info · - · Lesson L-0022 (active): H-0005: önceden yazılı nadirlik revizyonu (hacim katı 2'den 1,5'e) olayı tahminen birkaç kat artırır, açık 20 kattı; kullanılmadı. Tek olay 20 işlem sayılır: kapının 100 işlemi 5 olayla dolar, bu kanıt olmaz. Nadirlik revizyonunu 20 bağımsız dönemi hedefleyecek ölçekte yaz.
- 2026-11-21 09:20 · analyst · info · - · Lesson L-0021 (active): H-0005 (satış emilimi): z eşiği üstüne dört mutlak koşul (I>=0,20, V>=2M, r>=0, G>=120 bps) bölge başına 1 olay verdi (z 2,0; N16=1,0), z 2,5'te 0: mekanizma ölçülemedi. Sıklık ölçülemiyorsa koşul yığma; olayı sıralamayla tanımla (dönem başına en uç k), sıklık kuruluşta sabit olsun.
- 2026-11-21 09:18 · analyst · agent_start · H-0005 · analyst_review
- 2026-11-21 09:18 · orchestrator · cycle_start · H-0005 · analyst_review
- 2026-11-21 09:17 · orchestrator · cycle_end · H-0005 · harness: ok; Harness completed
- 2026-11-21 09:17 · harness · status_change · H-0005 · implemented -> gate_failed: Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · harness · harness_run · H-0005 · Completed 2 variants; 0 errors
- 2026-11-21 09:17 · harness · gate_run · H-0005 · Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · orchestrator · gate_run · H-0005 · RC-0025: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · orchestrator · gate_run · H-0005 · RC-0026: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 09:17 · orchestrator · cycle_start · H-0005 · harness

## Açık sorular

Yok.

## Uyarılar

Yok.
