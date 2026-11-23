# Sistem durumu

Son güncelleme: 2026-11-23 13:02 UTC (16:02 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 10 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 21 |
| Toplam deneme (ledger satırı) | 131 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 20 |
| Aktif ders | 47 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0021 |
| rejected | 2 | H-0003, H-0013 |
| killed | 18 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0021

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000042 · 2026-11-23 13:02 · H-0021 · new_hypothesis · Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyonun korunmasının Binance BTCUSDT’de dört saatlik aynı yönlü etki verip vermediğini sına. Tek ileri aday korunan.
- D-000041 · 2026-11-23 12:40 · - · retrospective · Ders derlemesi: 2 ders birleştirildi (L-0049 <- L-0021, L-0044), emekli edilen yok, 45 derse başlık verildi. Aktif ders 48'den 47'ye, özet 1772'den yaklaşık 1555 sözcüğe indi.
- D-000040 · 2026-11-23 11:49 · H-0020 · kill · H-0020 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0068..0072). İleri aday guclu maliyet öncesinde kazanmadı ve dört kontrolün üçünün gerisinde; ölçüm gücü de düşüktü.
- D-000039 · 2026-11-23 11:40 · H-0020 · new_hypothesis · BTC ve USDT teminatlı sözleşmelerde zıt açık pozisyon değişiminin 24 saatlik yön bilgisini sına. Tek ileri aday guclu. Kontroller: orta şiddet, ertesi gün, yalnız COIN-M, fiyat yönü.
- D-000038 · 2026-11-23 10:34 · H-0019 · kill · H-0019 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0064..0067). İleri aday guclu maliyet öncesinde de kazanmadı ve onceki_yon ile esit_boy kontrollerinden ayrışmadı.
- D-000037 · 2026-11-23 10:28 · H-0019 · new_hypothesis · BTC’de tahmini zorunlu alım ve satış tutarı farkını 12 saatlik ufukta sına. Tek ileri aday guclu. Zayıf fark, önceki yön ve eşit seviye büyüklüğü kontrol kollarıdır.
- D-000036 · 2026-11-23 06:45 · H-0018 · kill · H-0018 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0061..0063). İleri aday guclu_guncel maliyet öncesinde de kaybetti ve iki kontrolün altında; harita payı bacağı ayırmadı.
- D-000035 · 2026-11-23 06:40 · H-0018 · new_hypothesis · Ortak zorunlu satıştan sonra olay öncesi alt tasfiye bandı yoğun olan bacağı sat. İleri aday guclu_guncel. Zayıf satış ve aynı saatlerde bir hafta eski harita kontrol.
- D-000034 · 2026-11-22 22:14 · H-0017 · kill · H-0017 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0058..0060). İleri aday yuksek_tasfiye maliyet öncesinde de kaybetti ve iki kontrolden kötü; doz-tepki ters.
- D-000033 · 2026-11-22 22:08 · H-0017 · new_hypothesis · BTC–ETH çiftinde yoğun uzun tasfiyesinden 15 dakika sonraki göreli toparlanmayı sına. Tek ileri aday yuksek_tasfiye. Düşük tasfiye ve bir hafta kaydırılmış ölçüm kontrol kollarıdır.

## Son olaylar

- 2026-11-23 13:02 · analyst · agent_end · - · H-0021 v1 kaydedildi ve `spec_ready` durumunda; karar D-000042, yeni ders ya da sonuç kartı yok. Taslağı gpt-6.2-astra yazdı; örneklem alt sınırlarını (80/40, kontroller 50/25) ve sıralama geçmişi alt sınırını (48) düşürdüm, açık pozisyon uç değerlerinin `available_ts` aralıklarını açık yazdım, kart
- 2026-11-23 13:02 · orchestrator · cycle_end · - · analyst_new: ok; H-0021 v1 kaydedildi ve `spec_ready` durumunda; karar D-000042, yeni ders ya da sonuç kartı yok. Taslağı gpt-6.2-astra yazdı; örneklem alt sınırlarını (80/40, kontroller 50/25) ve sıralama geçmişi alt sınırını (48) düşürdüm, açık pozisyon uç değerlerinin `available_ts` aralıklarını açık yazdım, kart
- 2026-11-23 13:02 · analyst · info · H-0021 · Decision D-000042: Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyonun korunmasının Binance BTCUSDT’de dört saatlik aynı yönlü etki verip vermediğini sına. Tek ileri aday korunan.
- 2026-11-23 13:02 · cli · spec_added · H-0021 · Added spec: H-0021-v1
- 2026-11-23 13:01 · cli · registered · H-0021 · Registered hypothesis: Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyon görece korununca Binance’te zorunlu işlem yönünü izle
- 2026-11-23 12:59 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap3)
- 2026-11-23 12:59 · analyst · agent_start · - · analyst_new
- 2026-11-23 12:41 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 12:41 · analyst · agent_end · - · Aktif ders sayısı 48'den 47'ye indi: L-0021 ve L-0044, L-0049'da birleşti, emekli edilen ders olmadı, 45 derse başlık verildi ve derleme kararı D-000041 olarak kaydedildi. Özet 1772 sözcükten yaklaşık 1555 sözcüğe indi; bu sayı elle sayıldı, çünkü bu görevde yalnız `lab` komutları çalıştırılabiliyor
- 2026-11-23 12:41 · orchestrator · cycle_end · - · analyst_curate: ok; Aktif ders sayısı 48'den 47'ye indi: L-0021 ve L-0044, L-0049'da birleşti, emekli edilen ders olmadı, 45 derse başlık verildi ve derleme kararı D-000041 olarak kaydedildi. Özet 1772 sözcükten yaklaşık 1555 sözcüğe indi; bu sayı elle sayıldı, çünkü bu görevde yalnız `lab` komutları çalıştırılabiliyor
- 2026-11-23 12:40 · analyst · info · - · Decision D-000041: Ders derlemesi: 2 ders birleştirildi (L-0049 <- L-0021, L-0044), emekli edilen yok, 45 derse başlık verildi. Aktif ders 48'den 47'ye, özet 1772'den yaklaşık 1555 sözcüğe indi.
- 2026-11-23 12:36 · analyst · info · - · Lesson L-0001 (active): Keşif (araştırma bölgesi, harness dışı): 20 sembolde günlük kesitsel yalnızca-fiyat sepetleri maliyeti karşılamıyor; 5'e 5 sepette 7 günlük momentum net Sharpe 0,44 (gecikmeyle -0,72), 1 günlük geri dönüş -2,29. Fiyat dışı bilgi kaynağı olmadan başlama.
- 2026-11-23 12:36 · analyst · info · - · Lesson L-0002 (active): Keşif (araştırma bölgesi, harness dışı): sıralama sepetlerinde tampon bandı (sembolü ilk n+3 içinde kaldıkça tut) günlük devri 0,73'ten 0,42'ye indirdi, net sonucu iki yarıda da pozitif tuttu. Maliyeti önceden hesapla: brüt maruziyet x günlük devir x 7 bps.
- 2026-11-23 12:36 · analyst · info · - · Lesson L-0003 (active): Günlük kesitsel kalabalık-karşıtı sepet (global_account_ls_ratio z-skoru): 6 varyantta araştırma Sharpe 1,0–1,8, doğrulama -1,0/-1,9; kayıp maliyet öncesinde de var. 1 bar gecikme doğrulamayı 5 varyantta iyileştirdi: zararın çoğu ilk günde. Parametre varyantıyla yeniden deneme.
- 2026-11-23 12:36 · analyst · info · - · Lesson L-0004 (active): Araştırma bölgesi sağlamlık kontrolleri (iki yarı pozitif, 29/30 komşu pozitif, gecikmeyle Sharpe 1,33) doğrulamadaki işaret dönüşünü öngörmedi; hepsi aynı 22 ayı paylaşır. 10 aylık Sharpe'ın standart hatası ~1,1: tahmin aralığı negatifi içermeli. IC ~0,015 uyarı işaretiydi.

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
