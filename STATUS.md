# Sistem durumu

Son güncelleme: 2026-11-21 11:09 UTC (14:09 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 7 |
| Toplam deneme (ledger satırı) | 58 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 5 |
| Aktif ders | 24 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0007 |
| forward_test | 1 | H-0003 |
| killed | 5 | H-0001, H-0002, H-0004, H-0005, H-0006 |

## Sıradaki iş

analyst → H-0007

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- D-000012 · 2026-11-21 10:21 · H-0006 · kill · H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.
- D-000011 · 2026-11-21 09:41 · H-0006 · new_hypothesis · Likidite riski primini tek varyantla sına. Her sekiz günde bir BTC betası eşleşen dört uzun ve dört kısa sözleşme seç, yedi gün taşı.
- D-000010 · 2026-11-21 09:21 · H-0005 · kill · H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.
- D-000009 · 2026-11-20 10:39 · H-0005 · new_hypothesis · H-0005 v1: yüksek hacimli taker satışına rağmen düşmeyen sembolü, bir bar bekleyip sepete göre en az 120 bps iskonto kalıyorsa 16 bar sepete karşı long tut; iki satış eşiği (z 2,0/2,5).
- D-000008 · 2026-11-20 09:50 · H-0004 · kill · H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.
- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.

## Son olaylar

- 2026-11-21 11:09 · orchestrator · cycle_end · H-0007 · harness: ok; Harness completed
- 2026-11-21 11:09 · harness · harness_run · H-0007 · Completed 2 variants; 0 errors
- 2026-11-21 11:09 · harness · gate_run · H-0007 · Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · orchestrator · gate_run · H-0007 · RC-0028: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · orchestrator · gate_run · H-0007 · RC-0029: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · harness · status_change · H-0007 · implemented -> gate_failed: Best variant p02: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 11:09 · orchestrator · cycle_start · H-0007 · harness
- 2026-11-21 11:09 · harness · harness_run · H-0007 · Starting backtest
- 2026-11-21 11:08 · orchestrator · cycle_end · H-0007 · developer_implement: ok; `research/H-0007/strategy_v1.py` ile `research/H-0007/impl_v1.json` dosyalarını yazdım; sızıntı kontrolü ihlal bulmadı, not doğrulamadan geçti ve H-0007 `implemented` durumuna alındı. Soru sormam gerekmedi, sonucu değiştirmeyen varsayımlar notta yazılı; sentetik veriyle yapı sınamasına izin verilmed
- 2026-11-21 11:08 · developer · agent_end · H-0007 · `research/H-0007/strategy_v1.py` ile `research/H-0007/impl_v1.json` dosyalarını yazdım; sızıntı kontrolü ihlal bulmadı, not doğrulamadan geçti ve H-0007 `implemented` durumuna alındı. Soru sormam gerekmedi, sonucu değiştirmeyen varsayımlar notta yazılı; sentetik veriyle yapı sınamasına izin verilmed
- 2026-11-21 11:08 · developer · status_change · H-0007 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 11:04 · orchestrator · cycle_start · H-0007 · developer_implement
- 2026-11-21 11:04 · developer · agent_start · H-0007 · developer_implement
- 2026-11-21 11:03 · analyst · agent_end · - · H-0007 v1 (Codex taslağı, çiftler ailesi: işlem sayısı hızlanan likit liderden takipçilere 24 saatlik fiyat aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000013, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Taslakta özetten doğrulanamayan makale rakamını çıkardım, dosya
- 2026-11-21 11:03 · orchestrator · cycle_end · - · analyst_new: ok; H-0007 v1 (Codex taslağı, çiftler ailesi: işlem sayısı hızlanan likit liderden takipçilere 24 saatlik fiyat aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000013, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Taslakta özetten doğrulanamayan makale rakamını çıkardım, dosya

## Açık sorular

Yok.

## Uyarılar

Yok.
