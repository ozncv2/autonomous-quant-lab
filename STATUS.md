# Sistem durumu

Son güncelleme: 2026-11-23 15:51 UTC (18:51 İstanbul)
Durum: ÇALIŞIYOR
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 8 tur sonra

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 23 |
| Toplam deneme (ledger satırı) | 146 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 22 |
| Aktif ders | 49 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0023 |
| rejected | 2 | H-0003, H-0013 |
| killed | 20 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → H-0023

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

- 2026-11-23 15:51 · harness · status_change · H-0023 · implemented -> gate_failed: Best variant p04: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 15:51 · harness · harness_run · H-0023 · Completed 4 variants, 0 errors, 0 screened out
- 2026-11-23 15:51 · harness · gate_run · H-0023 · Best variant p04: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 15:51 · orchestrator · gate_run · H-0023 · RC-0080: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 15:51 · orchestrator · gate_run · H-0023 · RC-0081: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 15:51 · orchestrator · gate_run · H-0023 · RC-0082: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 15:51 · orchestrator · gate_run · H-0023 · RC-0083: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 15:51 · orchestrator · cycle_end · H-0023 · harness: ok; Harness completed
- 2026-11-23 15:48 · harness · harness_run · H-0023 · Starting backtest
- 2026-11-23 15:48 · orchestrator · cycle_start · H-0023 · harness
- 2026-11-23 15:48 · developer · agent_end · H-0023 · H-0023 için `research/H-0023/strategy_v1.py` modülünü ve `research/H-0023/impl_v1.json` notunu yazdım. Sızıntı kontrolü ihlal bulmadı, hipotez `implemented` durumuna geçti ve soru sormam gerekmedi. Notta varsayımlarım var; en önemlisi, fiyat verisi geçersiz olan günde (spec'teki adım 1) eksik veri s
- 2026-11-23 15:48 · orchestrator · cycle_end · H-0023 · developer_implement: ok; H-0023 için `research/H-0023/strategy_v1.py` modülünü ve `research/H-0023/impl_v1.json` notunu yazdım. Sızıntı kontrolü ihlal bulmadı, hipotez `implemented` durumuna geçti ve soru sormam gerekmedi. Notta varsayımlarım var; en önemlisi, fiyat verisi geçersiz olan günde (spec'teki adım 1) eksik veri s
- 2026-11-23 15:48 · developer · status_change · H-0023 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-23 15:43 · orchestrator · cycle_start · H-0023 · developer_implement
- 2026-11-23 15:43 · developer · agent_start · H-0023 · developer_implement

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
