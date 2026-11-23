# Sistem durumu

Son güncelleme: 2026-11-23 17:47 UTC (20:47 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 5 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 26 |
| Toplam deneme (ledger satırı) | 157 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 25 |
| Aktif ders | 54 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0026 |
| rejected | 2 | H-0003, H-0013 |
| killed | 23 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0026

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000052 · 2026-11-23 17:47 · H-0026 · new_hypothesis · OKX tasfiyesinden sonra Binance’e kalan zorunlu işlem tutarını sına. Tek ileri aday bekleyen. Düşük doz ve Binance’in erken katıldığı olaylar kontrol.
- D-000051 · 2026-11-23 17:19 · H-0025 · kill · H-0025 öldürüldü: ileri aday guclu araştırma net getirisinde kaldı (RC-0089, ücret öncesi ~+0,5 bps) ve fiyat, ters_kume ve orta kollarının gerisinde; başa baş kümesi dönüşü ayırmadı.
- D-000050 · 2026-11-23 17:04 · H-0025 · new_hypothesis · BTC’de başa başa dönen pozisyonların sekiz saatlik çıkış baskısını sına. Tek ileri aday guclu. Aynı fiyat geçişinde zarara giren taraf ve yalnız fiyat kullanan kol plasebodur.
- D-000049 · 2026-11-23 16:40 · H-0024 · kill · H-0024 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0084..0088). İleri aday uzlasma08 ücret öncesi ~+1 bps kazandı (eşik net 14 bps) ve fiyat08 ile tasfiye08 kontrollerinden ayrışmadı.
- D-000048 · 2026-11-23 16:30 · H-0024 · new_hypothesis · Deribit kârının serbest kaldığı 08.00 sonrasında Binance’te kaybedilen BTC korumasının yeniden kurulmasını sına. Tek ileri aday uzlasma08.
- D-000047 · 2026-11-23 15:53 · H-0023 · kill · H-0023 öldürüldü: ileri aday aday araştırma Sharpe'ında üç kontrolün gerisinde (RC-0080..0083), dört kol doğrulamada ücret öncesinde de kaybetti. Açık pozisyon artığı yön bilgisi katmadı.
- D-000046 · 2026-11-23 15:42 · H-0023 · new_hypothesis · Dört borsadaki fiyattan arındırılmış kaldıraç akışının beta-nötr ETH–BTC farkını yönlendirip yönlendirmediğini düşük devirle sına. Tek ileri aday: aday. Kontroller: zayif, gecikmeli, fiyat.
- D-000045 · 2026-11-23 15:05 · H-0022 · kill · H-0022 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0077..0079). İleri aday guclu ücret öncesinde de kaybetti, orta kolundan ayrışmadı ve eşleşmiş plasebonun gerisinde kaldı.
- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.
- D-000043 · 2026-11-23 13:09 · H-0021 · kill · H-0021 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi ama ileri aday korunan ücret öncesi ~9 bps kazandı; maliyet 14 bps, kazanç tek aydan.

## Son olaylar

- 2026-11-23 17:47 · analyst · agent_end · - · H-0026 v1 kaydedildi ve `spec_ready` durumunda; karar D-000052 yazıldı, `state/summary.md` güncellendi (1957 sözcük), yeni ders ve sonuç kartı yok. gpt-6.2-astra taslağında doğrulama örneklem sınırını 40'tan 30'a indirdim, iki kontrolün kendi arasındaki sırayı ölçütten çıkardım ve p sıralaması ile g
- 2026-11-23 17:47 · orchestrator · cycle_end · - · analyst_new: ok; H-0026 v1 kaydedildi ve `spec_ready` durumunda; karar D-000052 yazıldı, `state/summary.md` güncellendi (1957 sözcük), yeni ders ve sonuç kartı yok. gpt-6.2-astra taslağında doğrulama örneklem sınırını 40'tan 30'a indirdim, iki kontrolün kendi arasındaki sırayı ölçütten çıkardım ve p sıralaması ile g
- 2026-11-23 17:47 · analyst · info · H-0026 · Decision D-000052: OKX tasfiyesinden sonra Binance’e kalan zorunlu işlem tutarını sına. Tek ileri aday bekleyen. Düşük doz ve Binance’in erken katıldığı olaylar kontrol.
- 2026-11-23 17:47 · cli · spec_added · H-0026 · Added spec: H-0026-v1
- 2026-11-23 17:46 · cli · registered · H-0026 · Registered hypothesis: OKX’te başlayan BTC tasfiye dalgasının Binance’te geciken bölümünü izle
- 2026-11-23 17:43 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap2)
- 2026-11-23 17:43 · analyst · agent_start · - · analyst_new
- 2026-11-23 17:21 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 17:20 · analyst · agent_end · H-0025 · H-0025 v1 öldürüldü (`killed`): ileri aday `guclu` araştırmada ücret öncesi yaklaşık +0,5 bps kazandı ve `fiyat`, `ters_kume` ile `orta` kollarının gerisinde kaldı. Kayıtlar D-000051, L-0055 ve L-0056 (kanıt RC-0089..RC-0092); `state/summary.md` güncellendi (1936 sözcük).  Sırada yeni bir Hyblock hi
- 2026-11-23 17:20 · orchestrator · cycle_end · H-0025 · analyst_review: ok; H-0025 v1 öldürüldü (`killed`): ileri aday `guclu` araştırmada ücret öncesi yaklaşık +0,5 bps kazandı ve `fiyat`, `ters_kume` ile `orta` kollarının gerisinde kaldı. Kayıtlar D-000051, L-0055 ve L-0056 (kanıt RC-0089..RC-0092); `state/summary.md` güncellendi (1936 sözcük).  Sırada yeni bir Hyblock hi
- 2026-11-23 17:19 · analyst · info · H-0025 · Decision D-000051: H-0025 öldürüldü: ileri aday guclu araştırma net getirisinde kaldı (RC-0089, ücret öncesi ~+0,5 bps) ve fiyat, ters_kume ve orta kollarının gerisinde; başa baş kümesi dönüşü ayırmadı.
- 2026-11-23 17:19 · analyst · status_change · H-0025 · gate_failed -> killed: İleri aday guclu yeterli örneklemle (104 giriş) araştırma net getirisinde kaldı (RC-0089: -%6,8, ücret öncesi giriş başına ~+0,5 bps), önceden yazılı ölçütün tersine fiyat (RC-0092) ve ters_kume (RC-0091) plasebolarının ve orta kolunun (RC-0090, 34 giriş) gerisinde kaldı; tahmini giriş maliyetine dönen küme 8 saatlik dönüşü ayırmadı.
- 2026-11-23 17:19 · analyst · info · - · Lesson L-0056 (active): H-0025: sıfıra kırpılmış puanda (max(B-K,0)/V) sıra bantları nominal sıklığı vermedi: nominal ~105 giriş beklenen orta bandı araştırmada 34 giriş, guclu 104, ters_kume 114. Doz-tepki kolu 45 giriş alt sınırının altında kaldı. Sıfır yığan puanda kontrol bandını pozitif değerler içinde tanımla.
- 2026-11-23 17:19 · analyst · info · - · Lesson L-0055 (active): H-0025 (BTC 4 saatlik hareket kümelerin creation_ts maliyetini geçince ters 8 saat): guclu araştırma net -%6,8, 104 giriş, ücret öncesi ~+0,5 bps. Giriş başına net bps: guclu -14, ters_kume -8, fiyat +23, orta +28 (34 giriş). Aday iki plasebonun gerisinde; başa baş kümesi dönüşü ayırmadı.
- 2026-11-23 17:17 · orchestrator · cycle_start · H-0025 · analyst_review

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
