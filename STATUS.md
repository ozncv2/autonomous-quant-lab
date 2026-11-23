# Sistem durumu

Son güncelleme: 2026-11-23 15:00 UTC (18:00 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 9 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 22 |
| Toplam deneme (ledger satırı) | 135 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 21 |
| Aktif ders | 48 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0022 |
| rejected | 2 | H-0003, H-0013 |
| killed | 19 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0022

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.
- D-000043 · 2026-11-23 13:09 · H-0021 · kill · H-0021 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi ama ileri aday korunan ücret öncesi ~9 bps kazandı; maliyet 14 bps, kazanç tek aydan.
- D-000042 · 2026-11-23 13:02 · H-0021 · new_hypothesis · Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyonun korunmasının Binance BTCUSDT’de dört saatlik aynı yönlü etki verip vermediğini sına. Tek ileri aday korunan.
- D-000041 · 2026-11-23 12:40 · - · retrospective · Ders derlemesi: 2 ders birleştirildi (L-0049 <- L-0021, L-0044), emekli edilen yok, 45 derse başlık verildi. Aktif ders 48'den 47'ye, özet 1772'den yaklaşık 1555 sözcüğe indi.
- D-000040 · 2026-11-23 11:49 · H-0020 · kill · H-0020 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0068..0072). İleri aday guclu maliyet öncesinde kazanmadı ve dört kontrolün üçünün gerisinde; ölçüm gücü de düşüktü.
- D-000039 · 2026-11-23 11:40 · H-0020 · new_hypothesis · BTC ve USDT teminatlı sözleşmelerde zıt açık pozisyon değişiminin 24 saatlik yön bilgisini sına. Tek ileri aday guclu. Kontroller: orta şiddet, ertesi gün, yalnız COIN-M, fiyat yönü.
- D-000038 · 2026-11-23 10:34 · H-0019 · kill · H-0019 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0064..0067). İleri aday guclu maliyet öncesinde de kazanmadı ve onceki_yon ile esit_boy kontrollerinden ayrışmadı.
- D-000037 · 2026-11-23 10:28 · H-0019 · new_hypothesis · BTC’de tahmini zorunlu alım ve satış tutarı farkını 12 saatlik ufukta sına. Tek ileri aday guclu. Zayıf fark, önceki yön ve eşit seviye büyüklüğü kontrol kollarıdır.
- D-000036 · 2026-11-23 06:45 · H-0018 · kill · H-0018 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0061..0063). İleri aday guclu_guncel maliyet öncesinde de kaybetti ve iki kontrolün altında; harita payı bacağı ayırmadı.
- D-000035 · 2026-11-23 06:40 · H-0018 · new_hypothesis · Ortak zorunlu satıştan sonra olay öncesi alt tasfiye bandı yoğun olan bacağı sat. İleri aday guclu_guncel. Zayıf satış ve aynı saatlerde bir hafta eski harita kontrol.

## Son olaylar

- 2026-11-23 15:00 · analyst · agent_end · - · H-0022 v1 (BTC'de kırılma yönündeki tasfiye haritası bandı güçlenince dört saatlik devam; taslak gpt-6.2-astra) kaydedildi ve `spec_ready` durumunda; karar D-000044, yeni ders yok, `state/summary.md` güncellendi. Taslakta kurallar ve tahminler değişmedi: yenilik notuna H-0012 ve H-0021 farkını, spec
- 2026-11-23 15:00 · orchestrator · cycle_end · - · analyst_new: ok; H-0022 v1 (BTC'de kırılma yönündeki tasfiye haritası bandı güçlenince dört saatlik devam; taslak gpt-6.2-astra) kaydedildi ve `spec_ready` durumunda; karar D-000044, yeni ders yok, `state/summary.md` güncellendi. Taslakta kurallar ve tahminler değişmedi: yenilik notuna H-0012 ve H-0021 farkını, spec
- 2026-11-23 14:59 · analyst · info · H-0022 · Decision D-000044: BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.
- 2026-11-23 14:59 · cli · spec_added · H-0022 · Added spec: H-0022-v1
- 2026-11-23 14:59 · cli · registered · H-0022 · Registered hypothesis: BTC’de kırılma yönündeki tasfiye bandı önceden güçlendiğinde dört saatlik fiyat devamı
- 2026-11-23 14:56 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap3)
- 2026-11-23 14:56 · analyst · agent_start · - · analyst_new
- 2026-11-23 14:37 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 13:10 · analyst · agent_end · H-0021 · H-0021 (v1) öldürüldü (`killed`): dört kol da araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi, ama ileri aday `korunan`'ın ücret öncesi kazancı giriş başına yaklaşık 9 bps, 14 bps'lik maliyetin altında ve tek aydan geliyor. Karar D-000043 ve ders L-0050 kaydedildi, `
- 2026-11-23 13:10 · orchestrator · cycle_end · H-0021 · analyst_review: ok; H-0021 (v1) öldürüldü (`killed`): dört kol da araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi, ama ileri aday `korunan`'ın ücret öncesi kazancı giriş başına yaklaşık 9 bps, 14 bps'lik maliyetin altında ve tek aydan geliyor. Karar D-000043 ve ders L-0050 kaydedildi, `
- 2026-11-23 13:09 · analyst · info · - · Lesson L-0050 (active): H-0021 (Bybit BTCUSD üst çeyrek tasfiye, 1 bar sonra BTCUSDT'de o yönde 4s): araştırmada giriş başına ücret öncesi (nominal bps) korunan +9, orta +2, cozulen -4, dusuk_akis -9; maliyet 14, standart hata ~12; 87/73/89/90 giriş. Sıra öngörülen gibi; korunan kazancı tek aydan, maliyetin altında.
- 2026-11-23 13:09 · analyst · info · H-0021 · Decision D-000043: H-0021 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi ama ileri aday korunan ücret öncesi ~9 bps kazandı; maliyet 14 bps, kazanç tek aydan.
- 2026-11-23 13:09 · analyst · status_change · H-0021 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırmada 87/73/89/90 giriş) dört kol da araştırma net getirisinde kaldı (RC-0073..0076); ileri aday korunan net -%2,0 ile kapıdan kaldı, ücret öncesi kazancı giriş başına yaklaşık 9 bps nominal (maliyet 14 bps, standart hata ~12 bps) ve tamamı tek aydan geliyor; kollar öngörülen sırada dizildi ama kenar maliyeti karşılamıyor.
- 2026-11-23 13:08 · orchestrator · cycle_start · H-0021 · analyst_review
- 2026-11-23 13:08 · analyst · agent_start · H-0021 · analyst_review

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
