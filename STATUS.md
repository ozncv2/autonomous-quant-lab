# Sistem durumu

Son güncelleme: 2026-11-23 11:48 UTC (14:48 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 20 |
| Toplam deneme (ledger satırı) | 131 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 19 |
| Aktif ders | 47 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| gate_failed | 1 | H-0020 |
| rejected | 2 | H-0003, H-0013 |
| killed | 17 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → H-0020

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

- 2026-11-23 11:48 · orchestrator · gate_run · H-0020 · RC-0068: passed=False; failed checks=research_net_return
- 2026-11-23 11:48 · orchestrator · gate_run · H-0020 · RC-0069: passed=False; failed checks=research_net_return
- 2026-11-23 11:48 · orchestrator · gate_run · H-0020 · RC-0070: passed=False; failed checks=research_net_return
- 2026-11-23 11:48 · orchestrator · gate_run · H-0020 · RC-0071: passed=False; failed checks=research_net_return
- 2026-11-23 11:48 · orchestrator · gate_run · H-0020 · RC-0072: passed=False; failed checks=research_net_return
- 2026-11-23 11:48 · orchestrator · cycle_end · H-0020 · harness: ok; Harness completed
- 2026-11-23 11:48 · harness · status_change · H-0020 · implemented -> gate_failed: Best variant p02: failed research_net_return
- 2026-11-23 11:48 · harness · harness_run · H-0020 · Completed 5 variants, 0 errors, 5 screened out
- 2026-11-23 11:48 · harness · gate_run · H-0020 · Best variant p02: failed research_net_return
- 2026-11-23 11:46 · orchestrator · cycle_start · H-0020 · harness
- 2026-11-23 11:46 · harness · harness_run · H-0020 · Starting backtest
- 2026-11-23 11:46 · developer · agent_end · H-0020 · `research/H-0020/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım; sızıntı kontrolü ihlal bulmadı (`H-0020: leak checks passed`), not doğrulandı ve hipotez `implemented` durumuna geçti. Soru sormadım; dakika satırlarını bara atarken `on_bars` kuralını aynen yeniden yazdım, bu ve diğer küçük
- 2026-11-23 11:46 · orchestrator · cycle_end · H-0020 · developer_implement: ok; `research/H-0020/strategy_v1.py` modülünü ve `impl_v1.json` notunu yazdım; sızıntı kontrolü ihlal bulmadı (`H-0020: leak checks passed`), not doğrulandı ve hipotez `implemented` durumuna geçti. Soru sormadım; dakika satırlarını bara atarken `on_bars` kuralını aynen yeniden yazdım, bu ve diğer küçük
- 2026-11-23 11:45 · developer · status_change · H-0020 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-23 11:41 · orchestrator · cycle_start · H-0020 · developer_implement

## Açık sorular

Yok.

## Bilinen eksikler

0 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
