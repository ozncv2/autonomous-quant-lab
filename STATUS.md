# Sistem durumu

Son güncelleme: 2026-11-21 22:00 UTC (01:00 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 14 |
| Toplam deneme (ledger satırı) | 96 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 11 |
| Aktif ders | 38 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| implemented | 1 | H-0014 |
| forward_test | 2 | H-0003, H-0013 |
| killed | 11 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

harness → H-0014

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000027 · 2026-11-21 21:58 · H-0014 · new_hypothesis · DOGE’de Gate’in 16.00 UTC kaldıraç ayarı sonrası güçlü taker akışının geri dönüşünü sına. İleri aday guclu_16, kontroller aynı saatte zayıf akış ve 08.00’de güçlü akıştır.
- D-000026 · 2026-11-21 21:39 · H-0013 · promote_forward · H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- D-000025 · 2026-11-21 21:34 · H-0013 · new_hypothesis · H-0013 v1 (Codex taslağı): Cardano ödül dağıtımından sonra satış akışı güçlüyse ADA kısa, ETH uzun, 24 saat. İleri aday odul_yuksek; düşük akış ve iki gün kaydırılmış takvim kontrol.
- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.

## Son olaylar

- 2026-11-21 22:00 · developer · agent_end · H-0014 · `research/H-0014/strategy_v1.py` dosyasını ve `impl_v1.json` notunu yazdım; sızıntı kontrolü ihlal bulmadı (`leak checks passed`) ve H-0014 `implemented` durumuna geçti. Soru sormam gerekmedi; tek dikkat çekici varsayım, spec yalnız DOGEUSDT içerdiği için `SYMBOLS = None` kullanmam oldu, bu da aynı
- 2026-11-21 22:00 · orchestrator · cycle_end · H-0014 · developer_implement: ok; `research/H-0014/strategy_v1.py` dosyasını ve `impl_v1.json` notunu yazdım; sızıntı kontrolü ihlal bulmadı (`leak checks passed`) ve H-0014 `implemented` durumuna geçti. Soru sormam gerekmedi; tek dikkat çekici varsayım, spec yalnız DOGEUSDT içerdiği için `SYMBOLS = None` kullanmam oldu, bu da aynı
- 2026-11-21 22:00 · developer · status_change · H-0014 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-21 21:59 · developer · agent_start · H-0014 · developer_implement
- 2026-11-21 21:59 · orchestrator · cycle_start · H-0014 · developer_implement
- 2026-11-21 21:59 · analyst · agent_end · - · H-0014 v1 (Codex taslağı: DOGE'de Gate'in 16:00 UTC kaldıraç ayarından sonra güçlü taker akışını iki saat tersine işleme) kaydedildi ve `spec_ready` durumunda; karar D-000027, `state/summary.md` güncellendi. Kurallar değişmedi, yalnız çıkarılan iki günün tanımı ve 21 değerlik medyan kesinleştirildi,
- 2026-11-21 21:59 · orchestrator · cycle_end · - · analyst_new: ok; H-0014 v1 (Codex taslağı: DOGE'de Gate'in 16:00 UTC kaldıraç ayarından sonra güçlü taker akışını iki saat tersine işleme) kaydedildi ve `spec_ready` durumunda; karar D-000027, `state/summary.md` güncellendi. Kurallar değişmedi, yalnız çıkarılan iki günün tanımı ve 21 değerlik medyan kesinleştirildi,
- 2026-11-21 21:58 · analyst · info · H-0014 · Decision D-000027: DOGE’de Gate’in 16.00 UTC kaldıraç ayarı sonrası güçlü taker akışının geri dönüşünü sına. İleri aday guclu_16, kontroller aynı saatte zayıf akış ve 08.00’de güçlü akıştır.
- 2026-11-21 21:58 · cli · spec_added · H-0014 · Added spec: H-0014-v1
- 2026-11-21 21:58 · cli · registered · H-0014 · Registered hypothesis: Gate’in günlük kaldıraç ayarından sonra güçlü taker akışını DOGE’de tersine işle
- 2026-11-21 21:57 · orchestrator · info · - · Codex draft ready (astra/max, account hesap3)
- 2026-11-21 21:57 · analyst · agent_start · - · analyst_new
- 2026-11-21 21:41 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 21:40 · orchestrator · cycle_end · H-0013 · analyst_promote: ok; H-0013 v1 `forward_test` durumuna alındı; ileri aday RC-0046 (`kurulum=odul_yuksek`), kayıtlar D-000026, L-0037 ve L-0038, `state/summary.md` güncellendi. Kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı), bu yüzden yanlışlama ölçütü karara yazıldı; otomatik ileri koşu başlamıyor, sıradak
- 2026-11-21 21:40 · analyst · agent_end · H-0013 · H-0013 v1 `forward_test` durumuna alındı; ileri aday RC-0046 (`kurulum=odul_yuksek`), kayıtlar D-000026, L-0037 ve L-0038, `state/summary.md` güncellendi. Kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı), bu yüzden yanlışlama ölçütü karara yazıldı; otomatik ileri koşu başlamıyor, sıradak

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
