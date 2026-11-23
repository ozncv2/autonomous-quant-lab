# Sistem durumu

Son güncelleme: 2026-11-23 11:41 UTC (14:41 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 20 |
| Toplam deneme (ledger satırı) | 126 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 19 |
| Aktif ders | 47 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0020 |
| rejected | 2 | H-0003, H-0013 |
| killed | 17 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0020

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000039 · 2026-11-23 11:40 · H-0020 · new_hypothesis · BTC ve USDT teminatlı sözleşmelerde zıt açık pozisyon değişiminin 24 saatlik yön bilgisini sına. Tek ileri aday guclu. Kontroller: orta şiddet, ertesi gün, yalnız COIN-M, fiyat yönü.
- D-000038 · 2026-11-23 10:34 · H-0019 · kill · H-0019 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0064..0067). İleri aday guclu maliyet öncesinde de kazanmadı ve onceki_yon ile esit_boy kontrollerinden ayrışmadı.
- D-000037 · 2026-11-23 10:28 · H-0019 · new_hypothesis · BTC’de tahmini zorunlu alım ve satış tutarı farkını 12 saatlik ufukta sına. Tek ileri aday guclu. Zayıf fark, önceki yön ve eşit seviye büyüklüğü kontrol kollarıdır.
- D-000036 · 2026-11-23 06:45 · H-0018 · kill · H-0018 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0061..0063). İleri aday guclu_guncel maliyet öncesinde de kaybetti ve iki kontrolün altında; harita payı bacağı ayırmadı.
- D-000035 · 2026-11-23 06:40 · H-0018 · new_hypothesis · Ortak zorunlu satıştan sonra olay öncesi alt tasfiye bandı yoğun olan bacağı sat. İleri aday guclu_guncel. Zayıf satış ve aynı saatlerde bir hafta eski harita kontrol.
- D-000034 · 2026-11-22 22:14 · H-0017 · kill · H-0017 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0058..0060). İleri aday yuksek_tasfiye maliyet öncesinde de kaybetti ve iki kontrolden kötü; doz-tepki ters.
- D-000033 · 2026-11-22 22:08 · H-0017 · new_hypothesis · BTC–ETH çiftinde yoğun uzun tasfiyesinden 15 dakika sonraki göreli toparlanmayı sına. Tek ileri aday yuksek_tasfiye. Düşük tasfiye ve bir hafta kaydırılmış ölçüm kontrol kollarıdır.
- D-000032 · 2026-11-21 22:58 · H-0016 · kill · H-0016 öldürüldü: doğrulamada üç kolda 8/9/2 çift dönemi (yazılı alt sınır 20); araştırmada aday maliyet öncesinde de kaybetti, doz-tepki ters, kaydırılmış kontrol aynı zararda.
- D-000031 · 2026-11-21 22:53 · H-0016 · new_hypothesis · Lido’nun öğle çekim penceresindeki güçlü ETH satışını BTC’ye karşı 20 saat izle. Tek ileri aday oglen_yuksek. Zayıf satış ve iki saat kaydırılmış güçlü satış kontrol.
- D-000030 · 2026-11-21 22:27 · H-0015 · kill · H-0015 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0052..0054). İleri aday yüksek_tahsilat maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü.

## Son olaylar

- 2026-11-23 11:41 · analyst · agent_end · - · H-0020 v1 (Binance COIN-M ile USD-M arasındaki zıt açık pozisyon değişimiyle 24 saatlik BTCUSDT yönü) kaydedildi ve durumu `spec_ready`; karar D-000039, `state/summary.md` güncellendi, sırada geliştiricinin uygulaması var. gpt-6.2-astra taslağının kuralları korundu; beşinci kol olarak `fiyat_yonu` k
- 2026-11-23 11:41 · orchestrator · cycle_end · - · analyst_new: ok; H-0020 v1 (Binance COIN-M ile USD-M arasındaki zıt açık pozisyon değişimiyle 24 saatlik BTCUSDT yönü) kaydedildi ve durumu `spec_ready`; karar D-000039, `state/summary.md` güncellendi, sırada geliştiricinin uygulaması var. gpt-6.2-astra taslağının kuralları korundu; beşinci kol olarak `fiyat_yonu` k
- 2026-11-23 11:40 · analyst · info · H-0020 · Decision D-000039: BTC ve USDT teminatlı sözleşmelerde zıt açık pozisyon değişiminin 24 saatlik yön bilgisini sına. Tek ileri aday guclu. Kontroller: orta şiddet, ertesi gün, yalnız COIN-M, fiyat yönü.
- 2026-11-23 11:40 · cli · spec_added · H-0020 · Added spec: H-0020-v1
- 2026-11-23 11:40 · cli · registered · H-0020 · Registered hypothesis: Binance’te BTC ve USDT teminatlı sözleşmeler arasındaki açık pozisyon kaymasının 24 saatlik fiyat etkisi
- 2026-11-23 11:37 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap1)
- 2026-11-23 11:37 · analyst · agent_start · - · analyst_new
- 2026-11-23 11:21 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 10:35 · analyst · agent_end · H-0019 · H-0019 (spec v1) öldürüldü: dört kol da araştırma net getirisinde kaldı ve ileri aday `guclu` maliyet öncesinde de kazanmadı (RC-0064..0067). Karar D-000038 ve ders L-0047 kaydedildi; `state/summary.md` 2000 kelime sınırına dayandığı için tek seferde yeniden yazıldı. Sırada, insan yönergesi gereği H
- 2026-11-23 10:35 · orchestrator · cycle_end · H-0019 · analyst_review: ok; H-0019 (spec v1) öldürüldü: dört kol da araştırma net getirisinde kaldı ve ileri aday `guclu` maliyet öncesinde de kazanmadı (RC-0064..0067). Karar D-000038 ve ders L-0047 kaydedildi; `state/summary.md` 2000 kelime sınırına dayandığı için tek seferde yeniden yazıldı. Sırada, insan yönergesi gereği H
- 2026-11-23 10:34 · analyst · info · H-0019 · Decision D-000038: H-0019 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0064..0067). İleri aday guclu maliyet öncesinde de kazanmadı ve onceki_yon ile esit_boy kontrollerinden ayrışmadı.
- 2026-11-23 10:34 · analyst · info · - · Lesson L-0047 (active): H-0019 (BTC, hb_liquidation_levels kısa eksi uzun seviye tutarı/12s hacim üst üçte birdeyse o yönde 12s): araştırmada giriş başına maliyet öncesi (nominal bps) guclu -3, zayif -5, onceki_yon -3, esit_boy -3; maliyet 14; 183-194 giriş. Güçlü gün kolları aynı: işaret kalıcı, yön bilgisi yok.
- 2026-11-23 10:34 · analyst · status_change · H-0019 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırmada 194/183/194/194 giriş) dört kol da araştırma net getirisinde kaldı (RC-0064..0067: -%10,0/-%10,5/-%9,8/-%9,8); ileri aday guclu maliyet öncesinde de kazanmadı (giriş başına yaklaşık -3 bps nominal, maliyet 14) ve onceki_yon ile esit_boy kontrollerinin altında kaldı: BTC'de tahmini tasfiye seviyesi tutarı farkı 12 saatlik yön bilgisi taşımadı.
- 2026-11-23 10:32 · orchestrator · cycle_start · H-0019 · analyst_review
- 2026-11-23 10:32 · analyst · agent_start · H-0019 · analyst_review

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
