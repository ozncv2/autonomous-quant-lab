# Sistem durumu

Son güncelleme: 2026-11-21 12:47 UTC (15:47 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 9 |
| Toplam deneme (ledger satırı) | 64 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 7 |
| Aktif ders | 28 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0009 |
| forward_test | 1 | H-0003 |
| killed | 7 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008 |

## Sıradaki iş

developer → H-0009

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).
- D-000012 · 2026-11-21 10:21 · H-0006 · kill · H-0006 öldürüldü: örneklem yeterli (~38 doğrulama dönemi), tek varyant kapıdan kaldı (RC-0027). Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; kalıcı prim yok.
- D-000011 · 2026-11-21 09:41 · H-0006 · new_hypothesis · Likidite riski primini tek varyantla sına. Her sekiz günde bir BTC betası eşleşen dört uzun ve dört kısa sözleşme seç, yedi gün taşı.
- D-000010 · 2026-11-21 09:21 · H-0005 · kill · H-0005 öldürüldü: olay ölçülemeyecek kadar nadir (z 2,0'da bölge başına 1 olay, N16=1,0; z 2,5'te 0). Önceden yazılı hacim revizyonu 20 katlık açığı kapatamaz.
- D-000009 · 2026-11-20 10:39 · H-0005 · new_hypothesis · H-0005 v1: yüksek hacimli taker satışına rağmen düşmeyen sembolü, bir bar bekleyip sepete göre en az 120 bps iskonto kalıyorsa 16 bar sepete karşı long tut; iki satış eşiği (z 2,0/2,5).
- D-000008 · 2026-11-20 09:50 · H-0004 · kill · H-0004 öldürüldü: sekiz varyantta doğrulama Sharpe < 0,3 (en iyi 0,10, RC-0023); long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, ayna taraf maliyet öncesinde de zararda.

## Son olaylar

- 2026-11-21 12:47 · analyst · agent_end · - · H-0009 v1 kaydedildi ve `spec_ready` durumunda; karar D-000017 yazıldı, `state/summary.md` güncellendi (933 kelime). Sırada geliştiricinin uygulaması ve üç varyantlık koşu var; ileri aday yalnız `ana40`.  - **Taslakta değişenler:** Codex'in işlem kurallarına dokunmadım. Tahmin aralıklarını daralttım
- 2026-11-21 12:47 · orchestrator · cycle_end · - · analyst_new: ok; H-0009 v1 kaydedildi ve `spec_ready` durumunda; karar D-000017 yazıldı, `state/summary.md` güncellendi (933 kelime). Sırada geliştiricinin uygulaması ve üç varyantlık koşu var; ileri aday yalnız `ana40`.  - **Taslakta değişenler:** Codex'in işlem kurallarına dokunmadım. Tahmin aralıklarını daralttım
- 2026-11-21 12:47 · analyst · info · H-0009 · Decision D-000017: BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- 2026-11-21 12:46 · cli · spec_added · H-0009 · Added spec: H-0009-v1
- 2026-11-21 12:46 · cli · registered · H-0009 · Registered hypothesis: BTC’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamı
- 2026-11-21 12:43 · orchestrator · info · - · Codex draft ready (astra/max, account hesap1)
- 2026-11-21 12:43 · analyst · agent_start · - · analyst_new
- 2026-11-21 12:25 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 12:23 · analyst · agent_end · H-0008 · H-0008 (spec v1) öldürüldü (`killed`): üç varyant da iki bölgede zarar etti (RC-0030, RC-0031, RC-0032) ve ileri aday `ana24` dönem başına getiride iki kontrolden de kötüydü; spec'in önceden yazılı ölçütü gereği revizyon yazılmadı. Kayıtlar: D-000016, L-0027, L-0028, `state/summary.md` güncellendi;
- 2026-11-21 12:23 · orchestrator · cycle_end · H-0008 · analyst_review: ok; H-0008 (spec v1) öldürüldü (`killed`): üç varyant da iki bölgede zarar etti (RC-0030, RC-0031, RC-0032) ve ileri aday `ana24` dönem başına getiride iki kontrolden de kötüydü; spec'in önceden yazılı ölçütü gereği revizyon yazılmadı. Kayıtlar: D-000016, L-0027, L-0028, `state/summary.md` güncellendi;
- 2026-11-21 12:22 · analyst · info · H-0008 · Decision D-000016: H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- 2026-11-21 12:22 · analyst · status_change · H-0008 · gate_failed -> killed: Yeterli örneklemle (ana24 doğrulamada 47 tutma dönemi, 188 işlem) üç varyant da iki bölgede zarar etti (RC-0030..RC-0032: ana24 araştırma net -%4,0, doğrulama net -%12,4, Sharpe -2,03, maliyet yalnız 2,6 puan); ana24 dönem başına getiride hem geniş varyanttan hem 7 gün kaydırılmış plasebodan kötü, yani 24 saatlik göstergeden çıkışa hizalı geri dönüş bu 20 sözleşmede yok ve spec'in önceden yazılı tek koşuluk yanlışlama ölçütü revizyonsuz kapatmayı gerektiriyor.
- 2026-11-21 12:22 · analyst · info · - · Lesson L-0028 (active): H-0008: yayımlanmış katsayı Sharpe ~1,4 öngördü, yerel L-0001 tersini; üç varyant iki bölgede de zararda. Yayımlanmış etki yerel dersle çelişiyorsa kaydetme. Plasebo da kaybetti (dönem başına net -17 bps, ana24 -28): zararın çoğu zamanlamaya özgü değil, uç sembollerde farkın sürmesi.
- 2026-11-21 12:22 · analyst · info · - · Lesson L-0027 (active): H-0008 (24s göstergeden çıkan uç hareketi ters al, 2'ye 2, 15s): ana24 doğrulama net -%12,4, maliyet 2,6 puan, 47 dönem; araştırma brütü ~0. 7 gün kaydırılmış plasebo da -%7,9; ana24 dönem başına iki kontrolden kötü, 1 bar gecikme sonucu değiştirmedi. Çıkış saatine bağlı geri dönüş yok.
- 2026-11-21 12:21 · orchestrator · cycle_start · H-0008 · analyst_review

## Açık sorular

Yok.

## Uyarılar

Yok.
