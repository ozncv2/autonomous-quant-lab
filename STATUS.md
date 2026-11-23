# Sistem durumu

Son güncelleme: 2026-11-23 16:37 UTC (19:37 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 7 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 24 |
| Toplam deneme (ledger satırı) | 146 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 23 |
| Aktif ders | 51 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| implemented | 1 | H-0024 |
| rejected | 2 | H-0003, H-0013 |
| killed | 21 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

harness → H-0024

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000048 · 2026-11-23 16:30 · H-0024 · new_hypothesis · Deribit kârının serbest kaldığı 08.00 sonrasında Binance’te kaybedilen BTC korumasının yeniden kurulmasını sına. Tek ileri aday uzlasma08.
- D-000047 · 2026-11-23 15:53 · H-0023 · kill · H-0023 öldürüldü: ileri aday aday araştırma Sharpe'ında üç kontrolün gerisinde (RC-0080..0083), dört kol doğrulamada ücret öncesinde de kaybetti. Açık pozisyon artığı yön bilgisi katmadı.
- D-000046 · 2026-11-23 15:42 · H-0023 · new_hypothesis · Dört borsadaki fiyattan arındırılmış kaldıraç akışının beta-nötr ETH–BTC farkını yönlendirip yönlendirmediğini düşük devirle sına. Tek ileri aday: aday. Kontroller: zayif, gecikmeli, fiyat.
- D-000045 · 2026-11-23 15:05 · H-0022 · kill · H-0022 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0077..0079). İleri aday guclu ücret öncesinde de kaybetti, orta kolundan ayrışmadı ve eşleşmiş plasebonun gerisinde kaldı.
- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.
- D-000043 · 2026-11-23 13:09 · H-0021 · kill · H-0021 öldürüldü: dört kol araştırma net getirisinde kaldı (RC-0073..0076). Kollar öngörülen sırada dizildi ama ileri aday korunan ücret öncesi ~9 bps kazandı; maliyet 14 bps, kazanç tek aydan.
- D-000042 · 2026-11-23 13:02 · H-0021 · new_hypothesis · Bybit BTCUSD’de büyük tasfiye sırasında açık pozisyonun korunmasının Binance BTCUSDT’de dört saatlik aynı yönlü etki verip vermediğini sına. Tek ileri aday korunan.
- D-000041 · 2026-11-23 12:40 · - · retrospective · Ders derlemesi: 2 ders birleştirildi (L-0049 <- L-0021, L-0044), emekli edilen yok, 45 derse başlık verildi. Aktif ders 48'den 47'ye, özet 1772'den yaklaşık 1555 sözcüğe indi.
- D-000040 · 2026-11-23 11:49 · H-0020 · kill · H-0020 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0068..0072). İleri aday guclu maliyet öncesinde kazanmadı ve dört kontrolün üçünün gerisinde; ölçüm gücü de düşüktü.
- D-000039 · 2026-11-23 11:40 · H-0020 · new_hypothesis · BTC ve USDT teminatlı sözleşmelerde zıt açık pozisyon değişiminin 24 saatlik yön bilgisini sına. Tek ileri aday guclu. Kontroller: orta şiddet, ertesi gün, yalnız COIN-M, fiyat yönü.

## Son olaylar

- 2026-11-23 16:37 · developer · agent_end · H-0024 · `research/H-0024/strategy_v1.py` dosyasını beş kolla birlikte yazdım ve sızıntı kontrolünden geçti (`H-0024: leak checks passed`); hipotez `implemented` durumuna geçti. Soru sormadım. Varsayımlar ve sıklık kontrolünün çalıştırılmadığı bilgisi `impl_v1.json` içinde; ikisi sonucu değiştirebilir: yinel
- 2026-11-23 16:37 · orchestrator · cycle_end · H-0024 · developer_implement: ok; `research/H-0024/strategy_v1.py` dosyasını beş kolla birlikte yazdım ve sızıntı kontrolünden geçti (`H-0024: leak checks passed`); hipotez `implemented` durumuna geçti. Soru sormadım. Varsayımlar ve sıklık kontrolünün çalıştırılmadığı bilgisi `impl_v1.json` içinde; ikisi sonucu değiştirebilir: yinel
- 2026-11-23 16:36 · developer · status_change · H-0024 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-23 16:32 · orchestrator · cycle_start · H-0024 · developer_implement
- 2026-11-23 16:32 · developer · agent_start · H-0024 · developer_implement
- 2026-11-23 16:31 · analyst · agent_end · - · H-0024 sürüm 1 kaydedildi ve durumu `spec_ready`; karar D-000048 yazıldı, `state/summary.md` yeniden yazıldı (1774 sözcük), yeni ders ya da sonuç kartı yok. Taslağı gpt-6.2-astra yazdı; kurallara dokunmadım, yalnız `sahte16` yönünü açık yazdım, örneklem alt sınırlarını 60/30'a indirdim ve geçme olas
- 2026-11-23 16:31 · orchestrator · cycle_end · - · analyst_new: ok; H-0024 sürüm 1 kaydedildi ve durumu `spec_ready`; karar D-000048 yazıldı, `state/summary.md` yeniden yazıldı (1774 sözcük), yeni ders ya da sonuç kartı yok. Taslağı gpt-6.2-astra yazdı; kurallara dokunmadım, yalnız `sahte16` yönünü açık yazdım, örneklem alt sınırlarını 60/30'a indirdim ve geçme olas
- 2026-11-23 16:30 · analyst · info · H-0024 · Decision D-000048: Deribit kârının serbest kaldığı 08.00 sonrasında Binance’te kaybedilen BTC korumasının yeniden kurulmasını sına. Tek ileri aday uzlasma08.
- 2026-11-23 16:30 · cli · spec_added · H-0024 · Added spec: H-0024-v1
- 2026-11-23 16:30 · cli · registered · H-0024 · Registered hypothesis: Deribit uzlaşmasından sonra Binance’te tasfiye edilen BTC korumasının yeniden kurulması
- 2026-11-23 16:21 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap2)
- 2026-11-23 16:21 · analyst · agent_start · - · analyst_new
- 2026-11-23 16:00 · orchestrator · cycle_start · - · analyst_new
- 2026-11-23 15:54 · analyst · agent_end · H-0023 · H-0023 (spec v1) öldürüldü: ileri aday `aday` araştırma Sharpe'ında üç kontrolün de gerisinde kaldı ve dört kol doğrulamada ücret öncesinde de kaybetti (RC-0080..RC-0083). Kayıtlar: D-000047, L-0052, L-0053 ve güncellenen `state/summary.md`; sırada Hyblock verisi kullanan, olay başına kurulan yeni b
- 2026-11-23 15:54 · orchestrator · cycle_end · H-0023 · analyst_review: ok; H-0023 (spec v1) öldürüldü: ileri aday `aday` araştırma Sharpe'ında üç kontrolün de gerisinde kaldı ve dört kol doğrulamada ücret öncesinde de kaybetti (RC-0080..RC-0083). Kayıtlar: D-000047, L-0052, L-0053 ve güncellenen `state/summary.md`; sırada Hyblock verisi kullanan, olay başına kurulan yeni b

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
