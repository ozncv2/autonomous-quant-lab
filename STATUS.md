# Sistem durumu

Son güncelleme: 2026-11-21 11:12 UTC (14:12 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 7 |
| Toplam deneme (ledger satırı) | 58 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 6 |
| Aktif ders | 26 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 1 | H-0003 |
| killed | 6 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- D-000012 · 2026-11-21 10:21 · H-0006 · kill · H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.
- D-000011 · 2026-11-21 09:41 · H-0006 · new_hypothesis · Likidite riski primini tek varyantla sına. Her sekiz günde bir BTC betası eşleşen dört uzun ve dört kısa sözleşme seç, yedi gün taşı.
- D-000010 · 2026-11-21 09:21 · H-0005 · kill · H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.
- D-000009 · 2026-11-20 10:39 · H-0005 · new_hypothesis · H-0005 v1: yüksek hacimli taker satışına rağmen düşmeyen sembolü, bir bar bekleyip sepete göre en az 120 bps iskonto kalıyorsa 16 bar sepete karşı long tut; iki satış eşiği (z 2,0/2,5).
- D-000008 · 2026-11-20 09:50 · H-0004 · kill · H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.
- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.

## Son olaylar

- 2026-11-21 11:12 · orchestrator · cycle_end · H-0007 · analyst_review: ok; H-0007 (spec v1) `killed` durumuna geçirildi; kayıtlar D-000014, L-0025 ve L-0026, dayanak RC-0028 ve RC-0029, `state/summary.md` güncellendi. İki varyant da yeterli örneklemle kapıdan kaldı ve fark lider hareketiyle ölçeklenmedi; açık hipotez kalmadığı için sıradaki iş yeni fikir kaydı.
- 2026-11-21 11:12 · analyst · agent_end · H-0007 · H-0007 (spec v1) `killed` durumuna geçirildi; kayıtlar D-000014, L-0025 ve L-0026, dayanak RC-0028 ve RC-0029, `state/summary.md` güncellendi. İki varyant da yeterli örneklemle kapıdan kaldı ve fark lider hareketiyle ölçeklenmedi; açık hipotez kalmadığı için sıradaki iş yeni fikir kaydı.
- 2026-11-21 11:11 · analyst · info · H-0007 · Decision D-000014: H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- 2026-11-21 11:10 · analyst · info · - · Lesson L-0026 (active): H-0007: koşulsuz varyantın araştırma kârı (+%7,3) lider hareketi büyükken yok (-%4,1), doğrulamada -%5,7: kazanç mekanizmanın en az öngördüğü dönemlerden geldi. Mekanizma büyüklükle ölçekleniyorsa koşullu varyantı baştan koy; sahte araştırma sonucunu tek koşuda ayırır.
- 2026-11-21 11:10 · analyst · info · - · Lesson L-0025 (active): H-0007 (işlem sayısı liderinden takipçilere 24s aktarım, 4'e 4): brüt kazanç/maliyet min_below=0'da araştırma ~1,4, doğrulama ~0,3; lider hareketi büyükken (min_below=21) ~0,5 ve ~0,4. Fark lider hareketiyle ölçeklenmedi: bu 20 sembolde günlük ufukta liderden takipçiye aktarım yok.
- 2026-11-21 11:10 · analyst · status_change · H-0007 · gate_failed -> killed: Yeterli örneklemle (doğrulamada 152 ve 69 tutma dönemi) iki varyant da kapıdan kaldı (RC-0028, RC-0029: doğrulama Sharpe -1,03 ve -0,46; maliyet öncesi kazanç maliyetin yaklaşık 0,3-0,4 katı) ve lider hareketi büyük olduğunda kazanç/maliyet oranı yükselmedi (araştırmada yaklaşık 1,4'ten 0,5'e düştü): işlem sayısı liderinden takipçilere günlük ufukta fiyat aktarımı bu 20 sembolde yok.
- 2026-11-21 11:09 · orchestrator · cycle_start · H-0007 · analyst_review
- 2026-11-21 11:09 · analyst · agent_start · H-0007 · analyst_review
- 2026-11-21 11:09 · orchestrator · cycle_end · H-0007 · harness: ok; Harness completed
- 2026-11-21 11:09 · harness · harness_run · H-0007 · Completed 2 variants; 0 errors
- 2026-11-21 11:09 · harness · gate_run · H-0007 · Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · orchestrator · gate_run · H-0007 · RC-0028: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · orchestrator · gate_run · H-0007 · RC-0029: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · harness · status_change · H-0007 · implemented -> gate_failed: Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · orchestrator · cycle_start · H-0007 · harness

## Açık sorular

Yok.

## Uyarılar

Yok.
