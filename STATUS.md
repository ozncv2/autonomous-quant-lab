# Sistem durumu

Son güncelleme: 2026-11-21 11:03 UTC (14:03 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 7 |
| Toplam deneme (ledger satırı) | 54 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 5 |
| Aktif ders | 24 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0007 |
| forward_test | 1 | H-0003 |
| killed | 5 | H-0001, H-0002, H-0004, H-0005, H-0006 |

## Sıradaki iş

developer → H-0007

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

- 2026-11-21 11:03 · analyst · agent_end · - · H-0007 v1 (Codex taslağı, çiftler ailesi: işlem sayısı hızlanan likit liderden takipçilere 24 saatlik fiyat aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000013, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Taslakta özetten doğrulanamayan makale rakamını çıkardım, dosya
- 2026-11-21 11:03 · orchestrator · cycle_end · - · analyst_new: ok; H-0007 v1 (Codex taslağı, çiftler ailesi: işlem sayısı hızlanan likit liderden takipçilere 24 saatlik fiyat aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000013, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Taslakta özetten doğrulanamayan makale rakamını çıkardım, dosya
- 2026-11-21 11:03 · analyst · info · H-0007 · Decision D-000013: H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- 2026-11-21 11:03 · cli · spec_added · H-0007 · Added spec: H-0007-v1
- 2026-11-21 11:02 · cli · registered · H-0007 · Registered hypothesis: Göreli işlem sayısı en yüksek likit sözleşmeden takipçilere ertesi gün fiyat aktarımı
- 2026-11-21 10:58 · orchestrator · info · - · Codex draft ready (astra/max, account hesap2)
- 2026-11-21 10:58 · analyst · agent_start · - · analyst_new
- 2026-11-21 10:37 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 10:23 · analyst · agent_end · H-0006 · H-0006 v1 öldürüldü (`killed`): örneklem yeterliyken tek varyant kapıdan kaldı (RC-0027) ve önceden yazılı öldürme ölçütü uygulandı. Kayıtlar D-000012, L-0023 ve L-0024; `state/summary.md` güncellendi.  Sırada kayıtlı hipotez yok; sonraki adım, sıklığı kuruluşta sabit ve beklenen Sharpe'ı kapı eşiği
- 2026-11-21 10:23 · orchestrator · cycle_end · H-0006 · analyst_review: ok; H-0006 v1 öldürüldü (`killed`): örneklem yeterliyken tek varyant kapıdan kaldı (RC-0027) ve önceden yazılı öldürme ölçütü uygulandı. Kayıtlar D-000012, L-0023 ve L-0024; `state/summary.md` güncellendi.  Sırada kayıtlı hipotez yok; sonraki adım, sıklığı kuruluşta sabit ve beklenen Sharpe'ı kapı eşiği
- 2026-11-21 10:21 · analyst · info · - · Lesson L-0024 (active): H-0006: taraf başına 4 sembollük sepette doğrulama kârının tamamından fazlası tek aydan (+%11,1; en iyi ay hariç -%4,2; araştırmada -%13,9). 10 aylık Sharpe 0,87 sıfırdan ayrılmaz (SE ~1,1). Kuruluşta beklenen Sharpe kapı eşiğinin (1,0) altındaysa kesitsel prim fikrini kaydetme.
- 2026-11-21 10:21 · analyst · info · H-0006 · Decision D-000012: H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.
- 2026-11-21 10:21 · analyst · info · - · Lesson L-0023 (active): H-0006 (Amihud oranı değişkenliği, 8 günlük beta eşleşmiş 4'e 4 sepet): araştırma net -%1,4 (Sharpe 0,02, ~83 dönem), doğrulama +%11,1 (Sharpe 0,87). Maliyet beklendiği gibi ~29 bps/dönem, araştırmada brüt fark ~23 bps. Geniş kesitte yayımlanan prim 20 likit sözleşmeye taşınmadı.
- 2026-11-21 10:21 · analyst · status_change · H-0006 · gate_failed -> killed: Örneklem yeterliyken (doğrulamada ~38 tutma dönemi, 304 işlem) tek varyant kapıdan kaldı (RC-0027): araştırma net -%1,4 (Sharpe 0,02), doğrulama Sharpe 0,87 (eşik 1,0) ve en iyi ay hariç -%4,2. Maliyet varsayıma yakın çıktı, eksik olan primin kendisi: 22 aylık araştırmada brüt fark dönem başına ~23 bps ile ~29 bps maliyetin altında, doğrulama kârının tamamından fazlası tek aydan geliyor; hacim başına fiyat hareketinin değişkenliği bu 20 likit sözleşmede kalıcı bir prim ayırmıyor.
- 2026-11-21 10:20 · analyst · agent_start · H-0006 · analyst_review

## Açık sorular

Yok.

## Uyarılar

Yok.
