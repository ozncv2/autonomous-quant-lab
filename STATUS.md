# Sistem durumu

Son güncelleme: 2026-11-23 15:43 UTC (18:43 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 8 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 23 |
| Toplam deneme (ledger satırı) | 138 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 22 |
| Aktif ders | 49 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0023 |
| rejected | 2 | H-0003, H-0013 |
| killed | 20 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0023

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000046 · 2026-11-23 15:42 · H-0023 · new_hypothesis · Dört borsadaki fiyattan arındırılmış kaldıraç akışının beta-nötr ETH–BTC farkını yönlendirip yönlendirmediğini düşük devirle sına. Tek ileri aday: aday. Kontroller: zayif, gecikmeli, fiyat.
- D-000045 · 2026-11-23 15:05 · H-0022 · kill · H-0022 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0077..0079). İleri aday guclu ücret öncesinde de kaybetti, orta kolundan ayrışmadı ve eşleşmiş plasebonun gerisinde kaldı.
- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.
- D-000043 · 2026-11-23 13:09 · H-0021 · kill · H-0021 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi ama ileri aday korunan ücret öncesi ~9 bps kazandı; maliyet 14 bps, kazanç tek aydan.
- D-000042 · 2026-11-23 13:02 · H-0021 · new_hypothesis · Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyonun korunmasının Binance BTCUSDT’de dört saatlik aynı yönlü etki verip vermediğini sına. Tek ileri aday korunan.
- D-000041 · 2026-11-23 12:40 · - · retrospective · Ders derlemesi: 2 ders birleştirildi (L-0049 <- L-0021, L-0044), emekli edilen yok, 45 derse başlık verildi. Aktif ders 48'den 47'ye, özet 1772'den yaklaşık 1555 sözcüğe indi.
- D-000040 · 2026-11-23 11:49 · H-0020 · kill · H-0020 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0068..0072). İleri aday guclu maliyet öncesinde kazanmadı ve dört kontrolün üçünün gerisinde; ölçüm gücü de düşüktü.
- D-000039 · 2026-11-23 11:40 · H-0020 · new_hypothesis · BTC ve USDT teminatlı sözleşmelerde zıt açık pozisyon değişiminin 24 saatlik yön bilgisini sına. Tek ileri aday guclu. Kontroller: orta şiddet, ertesi gün, yalnız COIN-M, fiyat yönü.
- D-000038 · 2026-11-23 10:34 · H-0019 · kill · H-0019 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0064..0067). İleri aday guclu maliyet öncesinde de kazanmadı ve onceki_yon ile esit_boy kontrollerinden ayrışmadı.
- D-000037 · 2026-11-23 10:28 · H-0019 · new_hypothesis · BTC’de tahmini zorunlu alım ve satış tutarı farkını 12 saatlik ufukta sına. Tek ileri aday guclu. Zayıf fark, önceki yön ve eşit seviye büyüklüğü kontrol kollarıdır.

## Son olaylar

- 2026-11-23 15:43 · analyst · agent_end · - · H-0023 v1 kaydedildi ve `spec_ready` durumunda (karar D-000046, yeni ders yok); gpt-6.2-astra'nın taslağını (ortak tasfiye duyarlılığının risk primi) maliyet aritmetiği tutmadığı için reddedip yerine kendi fikrimi yazdım: dört borsadaki fiyattan arındırılmış açık pozisyon akışıyla, yalnız yön değişi
- 2026-11-23 15:43 · orchestrator · cycle_end · - · analyst_new: ok; H-0023 v1 kaydedildi ve `spec_ready` durumunda (karar D-000046, yeni ders yok); gpt-6.2-astra'nın taslağını (ortak tasfiye duyarlılığının risk primi) maliyet aritmetiği tutmadığı için reddedip yerine kendi fikrimi yazdım: dört borsadaki fiyattan arındırılmış açık pozisyon akışıyla, yalnız yön değişi
- 2026-11-23 15:42 · analyst · info · H-0023 · Decision D-000046: Dört borsadaki fiyattan arındırılmış kaldıraç akışının beta-nötr ETH–BTC farkını yönlendirip yönlendirmediğini düşük devirle sına. Tek ileri aday: aday. Kontroller: zayif, gecikmeli, fiyat.
- 2026-11-23 15:42 · cli · spec_added · H-0023 · Added spec: H-0023-v1
- 2026-11-23 15:41 · cli · registered · H-0023 · Registered hypothesis: Borsalar toplamında kaldıraç boşalırken ETH’yi BTC’ye karşı sat, birikirken al: düşük devirli beta-nötr çift
- 2026-11-23 15:24 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap3)
- 2026-11-23 15:24 · analyst · agent_start · - · analyst_new
- 2026-11-23 15:07 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 15:05 · analyst · agent_end · H-0022 · H-0022 v1 öldürüldü (`killed`): üç kol da araştırma net getirisinde kaldı (RC-0077..0079) ve ileri aday `guclu` ücret öncesinde de kaybetti. Karar D-000045 ve ders L-0051 kaydedildi, `state/summary.md` güncellendi; sıradaki iş Hyblock verisi kullanan yeni bir hipotez kaydı.
- 2026-11-23 15:05 · orchestrator · cycle_end · H-0022 · analyst_review: ok; H-0022 v1 öldürüldü (`killed`): üç kol da araştırma net getirisinde kaldı (RC-0077..0079) ve ileri aday `guclu` ücret öncesinde de kaybetti. Karar D-000045 ve ders L-0051 kaydedildi, `state/summary.md` güncellendi; sıradaki iş Hyblock verisi kullanan yeni bir hipotez kaydı.
- 2026-11-23 15:05 · analyst · info · - · Lesson L-0051 (active): BTC 15m kırılmasında ileri banttaki hb_liquidation_heatmap payının saatlik artışı 4 saatlik devamı ayırmadı: giriş başına net guclu -20,5, orta -20,6, eşleşmiş plasebo -12,0 bps (333/309/246 giriş); ücret öncesi -6,5/-6,6/+2. Doz-tepki yok, aday plasebodan kötü.
- 2026-11-23 15:05 · analyst · info · H-0022 · Decision D-000045: H-0022 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0077..0079). İleri aday guclu ücret öncesinde de kaybetti, orta kolundan ayrışmadı ve eşleşmiş plasebonun gerisinde kaldı.
- 2026-11-23 15:05 · analyst · status_change · H-0022 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırmada 333/309/246 giriş) üç kol da araştırma net getirisinde kaldı (RC-0077..0079); ileri aday guclu giriş başına net yaklaşık -20,5 bps (ücret öncesi yaklaşık -6,5 bps) ile orta kolundan ayrışmadı (-20,6 bps) ve eslesmis_plasebo kolunun (-12,0 bps) gerisinde kaldı, yani ileri tasfiye bandındaki pay artışı kırılmanın dört saatlik devamını ayırmadı.
- 2026-11-23 15:04 · orchestrator · cycle_start · H-0022 · analyst_review
- 2026-11-23 15:04 · analyst · agent_start · H-0022 · analyst_review

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
