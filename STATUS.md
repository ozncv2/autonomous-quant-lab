# Sistem durumu

Son güncelleme: 2026-11-22 22:12 UTC (01:12 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 17 |
| Toplam deneme (ledger satırı) | 116 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 16 |
| Aktif ders | 44 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| implemented | 1 | H-0017 |
| rejected | 2 | H-0003, H-0013 |
| killed | 14 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

harness → H-0017

## Demoya hazır adaylar

Henüz yok.

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000033 · 2026-11-22 22:08 · H-0017 · new_hypothesis · BTC–ETH çiftinde yoğun uzun tasfiyesinden 15 dakika sonraki göreli toparlanmayı sına. Tek ileri aday yuksek_tasfiye. Düşük tasfiye ve bir hafta kaydırılmış ölçüm kontrol kollarıdır.
- D-000032 · 2026-11-21 22:58 · H-0016 · kill · H-0016 öldürüldü: doğrulamada üç kolda 8/9/2 çift dönemi (yazılı alt sınır 20); araştırmada aday maliyet öncesinde de kaybetti, doz-tepki ters, kaydırılmış kontrol aynı zararda.
- D-000031 · 2026-11-21 22:53 · H-0016 · new_hypothesis · Lido’nun öğle çekim penceresindeki güçlü ETH satışını BTC’ye karşı 20 saat izle. Tek ileri aday oglen_yuksek. Zayıf satış ve iki saat kaydırılmış güçlü satış kontrol.
- D-000030 · 2026-11-21 22:27 · H-0015 · kill · H-0015 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0052..0054). İleri aday yüksek_tahsilat maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü.
- D-000029 · 2026-11-21 22:21 · H-0015 · new_hypothesis · ENA ve TAO’da dört saatlik fonlama tahsilatından sonraki satışı BTC’ye karşı sına. İleri aday yüksek_tahsilat, kontroller düşük tahsilat ve ödemeden iki saat sonraki satıştır.
- D-000028 · 2026-11-21 22:02 · H-0014 · kill · H-0014 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0049..0051). İleri aday guclu_16 maliyet öncesinde de kaybetti, doğrulamada iki kontrolden kötü; saate özgülük yok.
- D-000027 · 2026-11-21 21:58 · H-0014 · new_hypothesis · DOGE’de Gate’in 16.00 UTC kaldıraç ayarı sonrası güçlü taker akışının geri dönüşünü sına. İleri aday guclu_16, kontroller aynı saatte zayıf akış ve 08.00’de güçlü akıştır.
- D-000026 · 2026-11-21 21:39 · H-0013 · promote_forward · H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- D-000025 · 2026-11-21 21:34 · H-0013 · new_hypothesis · H-0013 v1 (Codex taslağı): Cardano ödül dağıtımından sonra satış akışı güçlüyse ADA kısa, ETH uzun, 24 saat. İleri aday odul_yuksek; düşük akış ve iki gün kaydırılmış takvim kontrol.
- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.

## Son olaylar

- 2026-11-22 22:12 · developer · agent_end · H-0017 · H-0017 spec v1'i `research/H-0017/strategy_v1.py` dosyasına yazdım, uygulama notunu da `impl_v1.json` dosyasına yazdım ve doğruladım. Sızıntı kontrolü ilk çalıştırmada ihlalsiz geçti, durum `implemented` oldu. Soru sormadım. Sonucu etkileyebilecek tek yorumum şu: kline satırı olmayan bar (kapanışı N
- 2026-11-22 22:12 · orchestrator · cycle_end · H-0017 · developer_implement: ok; H-0017 spec v1'i `research/H-0017/strategy_v1.py` dosyasına yazdım, uygulama notunu da `impl_v1.json` dosyasına yazdım ve doğruladım. Sızıntı kontrolü ilk çalıştırmada ihlalsiz geçti, durum `implemented` oldu. Soru sormadım. Sonucu etkileyebilecek tek yorumum şu: kline satırı olmayan bar (kapanışı N
- 2026-11-22 22:12 · developer · status_change · H-0017 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-22 22:09 · developer · agent_start · H-0017 · developer_implement
- 2026-11-22 22:09 · orchestrator · cycle_start · H-0017 · developer_implement
- 2026-11-22 22:09 · analyst · agent_end · - · H-0017 v1 (BTC–ETH çiftinde gerçekleşmiş uzun tasfiyesi yoğun olan göreli kaybedenin 24 saatlik toparlanması, `hb_liq_1m`) kaydedildi ve `spec_ready` durumunda; karar D-000033, yeni ders yok. `state/summary.md`, H-0003 ile H-0013'ün ikinci sınavda reddedildiğini de içerecek şekilde baştan yazıldı (1
- 2026-11-22 22:09 · orchestrator · cycle_end · - · analyst_new: ok; H-0017 v1 (BTC–ETH çiftinde gerçekleşmiş uzun tasfiyesi yoğun olan göreli kaybedenin 24 saatlik toparlanması, `hb_liq_1m`) kaydedildi ve `spec_ready` durumunda; karar D-000033, yeni ders yok. `state/summary.md`, H-0003 ile H-0013'ün ikinci sınavda reddedildiğini de içerecek şekilde baştan yazıldı (1
- 2026-11-22 22:08 · analyst · info · H-0017 · Decision D-000033: BTC–ETH çiftinde yoğun uzun tasfiyesinden 15 dakika sonraki göreli toparlanmayı sına. Tek ileri aday yuksek_tasfiye. Düşük tasfiye ve bir hafta kaydırılmış ölçüm kontrol kollarıdır.
- 2026-11-22 22:08 · cli · spec_added · H-0017 · Added spec: H-0017-v1
- 2026-11-22 22:07 · cli · registered · H-0017 · Registered hypothesis: BTC–ETH çiftinde uzun pozisyon tasfiyeleri yoğunlaşan sözleşmenin göreli toparlanması
- 2026-11-22 22:05 · analyst · agent_start · - · analyst_new
- 2026-11-22 22:05 · orchestrator · info · - · Codex draft ready (gpt-6.2-astra/max, codex account hesap2)
- 2026-11-22 21:54 · orchestrator · cycle_start · - · analyst_new
- 2026-11-22 21:54 · gate · status_change · H-0013 · holdout_test -> rejected: RC-0046 ikinci sınavı geçemedi.
- 2026-11-22 21:54 · orchestrator · cycle_end · H-0013 · holdout: ok; İkinci sınav tamamlandı (rejected)

## Açık sorular

Yok.

## Bilinen eksikler

1 açık madde · [EKSIKLER.md](EKSIKLER.md)

## Uyarılar

Yok.
