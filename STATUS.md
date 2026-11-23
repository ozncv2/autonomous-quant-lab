# Sistem durumu

Son güncelleme: 2026-11-23 13:08 UTC (16:08 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 10 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 21 |
| Toplam deneme (ledger satırı) | 135 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 20 |
| Aktif ders | 47 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0021 |
| rejected | 2 | H-0003, H-0013 |
| killed | 18 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → H-0021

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

- 2026-11-23 13:08 · harness · status_change · H-0021 · implemented -> gate_failed: Best variant p01: failed research_net_return
- 2026-11-23 13:08 · harness · harness_run · H-0021 · Completed 4 variants, 0 errors, 4 screened out
- 2026-11-23 13:08 · harness · gate_run · H-0021 · Best variant p01: failed research_net_return
- 2026-11-23 13:08 · orchestrator · gate_run · H-0021 · RC-0073: passed=False; failed checks=research_net_return
- 2026-11-23 13:08 · orchestrator · gate_run · H-0021 · RC-0074: passed=False; failed checks=research_net_return
- 2026-11-23 13:08 · orchestrator · gate_run · H-0021 · RC-0075: passed=False; failed checks=research_net_return
- 2026-11-23 13:08 · orchestrator · gate_run · H-0021 · RC-0076: passed=False; failed checks=research_net_return
- 2026-11-23 13:08 · orchestrator · cycle_end · H-0021 · harness: ok; Harness completed
- 2026-11-23 13:06 · orchestrator · cycle_start · H-0021 · harness
- 2026-11-23 13:06 · harness · harness_run · H-0021 · Starting backtest
- 2026-11-23 13:06 · developer · agent_end · H-0021 · `research/H-0021/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım. Sızıntı kontrolü (leakcheck) dört kolun hepsinde ihlal bulmadı ve H-0021 `implemented` durumuna geçti. Analiste soru sormadım. Sonucu değiştirebilecek tek varsayım şu: 2025-02-21 00:00 UTC karar noktasını dakikaları sıfırlama
- 2026-11-23 13:06 · orchestrator · cycle_end · H-0021 · developer_implement: ok; `research/H-0021/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım. Sızıntı kontrolü (leakcheck) dört kolun hepsinde ihlal bulmadı ve H-0021 `implemented` durumuna geçti. Analiste soru sormadım. Sonucu değiştirebilecek tek varsayım şu: 2025-02-21 00:00 UTC karar noktasını dakikaları sıfırlama
- 2026-11-23 13:06 · developer · status_change · H-0021 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-23 13:02 · orchestrator · cycle_start · H-0021 · developer_implement
- 2026-11-23 13:02 · developer · agent_start · H-0021 · developer_implement

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
