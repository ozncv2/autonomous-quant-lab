# Sistem durumu

Son güncelleme: 2026-11-21 12:21 UTC (15:21 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 8 |
| Toplam deneme (ledger satırı) | 58 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 6 |
| Aktif ders | 26 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| implemented | 1 | H-0008 |
| forward_test | 1 | H-0003 |
| killed | 6 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007 |

## Sıradaki iş

harness → H-0008

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- D-000012 · 2026-11-21 10:21 · H-0006 · kill · H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.
- D-000011 · 2026-11-21 09:41 · H-0006 · new_hypothesis · Likidite riski primini tek varyantla sına. Her sekiz günde bir BTC betası eşleşen dört uzun ve dört kısa sözleşme seç, yedi gün taşı.
- D-000010 · 2026-11-21 09:21 · H-0005 · kill · H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.
- D-000009 · 2026-11-20 10:39 · H-0005 · new_hypothesis · H-0005 v1: yüksek hacimli taker satışına rağmen düşmeyen sembolü, bir bar bekleyip sepete göre en az 120 bps iskonto kalıyorsa 16 bar sepete karşı long tut; iki satış eşiği (z 2,0/2,5).
- D-000008 · 2026-11-20 09:50 · H-0004 · kill · H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.
- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.

## Son olaylar

- 2026-11-21 12:21 · developer · agent_end · H-0008 · `research/H-0008/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım; sızıntı kontrolü ihlal bulmadı ve H-0008 `implemented` durumuna geçti. Soru sormadım. Varsayımlarımdan en önemlisi şu: bir bacakta fiyat eksik olduğunda olay yalnızca giriş ve taşıma saatlerinde (T ile T+14h arası) iptal edil
- 2026-11-21 12:21 · orchestrator · cycle_end · H-0008 · developer_implement: ok; `research/H-0008/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım; sızıntı kontrolü ihlal bulmadı ve H-0008 `implemented` durumuna geçti. Soru sormadım. Varsayımlarımdan en önemlisi şu: bir bacakta fiyat eksik olduğunda olay yalnızca giriş ve taşıma saatlerinde (T ile T+14h arası) iptal edil
- 2026-11-21 12:21 · developer · status_change · H-0008 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 12:19 · orchestrator · cycle_start · H-0008 · developer_implement
- 2026-11-21 12:19 · developer · agent_start · H-0008 · developer_implement
- 2026-11-21 12:19 · analyst · agent_end · - · H-0008 v1 kaydedildi ve `spec_ready` durumunda (D-000015; yeni ders ve RC yok), ancak özetteki ön koşul (3) dar anlamda sağlanmıyor: taslağın Sharpe ~1,45 senaryosu L-0001 ile çelişiyor, benim merkez beklentim ~0. Codex taslağının kurallarını değiştirmeden tahminleri indirdim, leverage üst sınırını
- 2026-11-21 12:19 · orchestrator · cycle_end · - · analyst_new: ok; H-0008 v1 kaydedildi ve `spec_ready` durumunda (D-000015; yeni ders ve RC yok), ancak özetteki ön koşul (3) dar anlamda sağlanmıyor: taslağın Sharpe ~1,45 senaryosu L-0001 ile çelişiyor, benim merkez beklentim ~0. Codex taslağının kurallarını değiştirmeden tahminleri indirdim, leverage üst sınırını
- 2026-11-21 12:17 · analyst · info · H-0008 · Decision D-000015: H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- 2026-11-21 12:17 · cli · spec_added · H-0008 · Added spec: H-0008-v1
- 2026-11-21 12:16 · cli · registered · H-0008 · Registered hypothesis: Dünkü fiyat hareketi 24 saatlik getiri göstergesinden çıkarken eski kaybedenleri al, kazananları sat
- 2026-11-21 12:02 · orchestrator · info · - · Codex draft ready (astra/max, account hesap3)
- 2026-11-21 12:02 · analyst · agent_start · - · analyst_new
- 2026-11-21 11:32 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 11:12 · orchestrator · cycle_end · H-0007 · analyst_review: ok; H-0007 (spec v1) `killed` durumuna geçirildi; kayıtlar D-000014, L-0025 ve L-0026, dayanak RC-0028 ve RC-0029, `state/summary.md` güncellendi. İki varyant da yeterli örneklemle kapıdan kaldı ve fark lider hareketiyle ölçeklenmedi; açık hipotez kalmadığı için sıradaki iş yeni fikir kaydı.
- 2026-11-21 11:12 · analyst · agent_end · H-0007 · H-0007 (spec v1) `killed` durumuna geçirildi; kayıtlar D-000014, L-0025 ve L-0026, dayanak RC-0028 ve RC-0029, `state/summary.md` güncellendi. İki varyant da yeterli örneklemle kapıdan kaldı ve fark lider hareketiyle ölçeklenmedi; açık hipotez kalmadığı için sıradaki iş yeni fikir kaydı.

## Açık sorular

Yok.

## Uyarılar

Yok.
