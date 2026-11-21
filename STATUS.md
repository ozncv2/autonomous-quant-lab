# Sistem durumu

Son güncelleme: 2026-11-21 21:40 UTC (00:40 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 13 |
| Toplam deneme (ledger satırı) | 96 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 11 |
| Aktif ders | 38 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 2 | H-0003, H-0013 |
| killed | 11 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000026 · 2026-11-21 21:39 · H-0013 · promote_forward · H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- D-000025 · 2026-11-21 21:34 · H-0013 · new_hypothesis · H-0013 v1 (Codex taslağı): Cardano ödül dağıtımından sonra satış akışı güçlüyse ADA kısa, ETH uzun, 24 saat. İleri aday odul_yuksek; düşük akış ve iki gün kaydırılmış takvim kontrol.
- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.

## Son olaylar

- 2026-11-21 21:40 · orchestrator · cycle_end · H-0013 · analyst_promote: ok; H-0013 v1 `forward_test` durumuna alındı; ileri aday RC-0046 (`kurulum=odul_yuksek`), kayıtlar D-000026, L-0037 ve L-0038, `state/summary.md` güncellendi. Kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı), bu yüzden yanlışlama ölçütü karara yazıldı; otomatik ileri koşu başlamıyor, sıradak
- 2026-11-21 21:40 · analyst · agent_end · H-0013 · H-0013 v1 `forward_test` durumuna alındı; ileri aday RC-0046 (`kurulum=odul_yuksek`), kayıtlar D-000026, L-0037 ve L-0038, `state/summary.md` güncellendi. Kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı), bu yüzden yanlışlama ölçütü karara yazıldı; otomatik ileri koşu başlamıyor, sıradak
- 2026-11-21 21:40 · analyst · info · - · Lesson L-0038 (active): H-0013 kontrolleri, giriş başına net (arş./doğ., bps): odul_dusuk -5/-7, 48s kaydırılmış plasebo +10/-5, aday +15/+19. Doz-tepki iki bölgede tutarlı, ödüle özgülük yalnız doğrulamada. 29 doğrulama dönemi, deflated 0,30: kanıt zayıf. Baştan yazılı kontroller terfi ölçütünü sabitledi.
- 2026-11-21 21:40 · analyst · info · - · Lesson L-0037 (active): H-0013 (Cardano ödül günü ADA'nın ETH'ye göre net taker satış puanı medyan üstüyse ADA kısa/ETH uzun): RC-0046 kapıyı geçti (Sharpe 1,26/2,09). Giriş başına net +15/+19 bps, maliyet 7. Fark: sıklık takvimden belli, akış büyüklüğü olay anında ölçülü, giriş 1 bar gecikmeli (kârın %90'ı kaldı).
- 2026-11-21 21:39 · analyst · info · H-0013 · Decision D-000026: H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- 2026-11-21 21:39 · analyst · status_change · H-0013 · audit_passed -> forward_test: RC-0046 (spec v1, kurulum=odul_yuksek) kapının tamamını ve denetimi geçti, spec'te önceden yazılı üç ölçüt de sağlandı: örneklem yeterli (62 araştırma, 29 doğrulama çift girişi), giriş başına net getiri iki bölgede de iki kontrolün üstünde, 1 bar gecikme kârın %90'ını ve 1,5 kat maliyet %81'ini korudu; kanıt 29 doğrulama dönemiyle zayıf olduğu için ileri test dönem sayısıyla değerlendirilmeli.
- 2026-11-21 21:38 · analyst · agent_start · H-0013 · analyst_promote
- 2026-11-21 21:38 · orchestrator · cycle_start · H-0013 · analyst_promote
- 2026-11-21 21:38 · auditor · agent_end · H-0013 · Karar `pass` ve gönderim kaydedildi (`H-0013-audit_v1`); bulgu listesi boş. Üç varyantta da takvim, pencereler, D/S/medyan formülleri, `available_ts`'e göre hizalanan OI, giriş ve 96 satırlık taşıma spec'e uyuyor; ileriye bakma ya da kaldıraç ihlali bulmadım.
- 2026-11-21 21:38 · orchestrator · cycle_end · H-0013 · auditor_review: ok; Karar `pass` ve gönderim kaydedildi (`H-0013-audit_v1`); bulgu listesi boş. Üç varyantta da takvim, pencereler, D/S/medyan formülleri, `available_ts`'e göre hizalanan OI, giriş ve 96 satırlık taşıma spec'e uyuyor; ileriye bakma ya da kaldıraç ihlali bulmadım.
- 2026-11-21 21:38 · auditor · status_change · H-0013 · gate_passed -> audit_passed: Three kurulum branches checked against spec v1. There is no questions.jsonl and no earlier audit. Calendar: T_n = anchor + n*432000 s, with +172800 s for iki_gun_sonra; 21:44:51 is a fixed time of day, so the UTC day is right in every branch. Windows: pre [20:30,21:30) and post [21:45,22:45), four bars each, with the 21:30 bar excluded. Formulas: F = v - 2b, D = C*(post - pre)/O and S = D_ADA - max(D_ETH,0) match the spec. C and O come from the 21:15 row. O is ctx.metric('oi_value'), which bars._asof joins with merge_asof on available_ts <= bar_close_ts (exact=True), so there is no look-ahead. Validity rules are all present: finite volumes, 0<=b<=v, positive window volume, and finite positive C and O. A bar counts as present when its close is finite. This is necessary because the harness fills volume with zero. M is sort(history)[9], the 10th of 19. It needs all 19 previous calendar scores finite and never substitutes older ones. Every valid score enters the history whether or not a trade is taken. Entry is S>M for odul_yuksek and iki_gun_sonra and S<M for odul_dusuk; a tie means no entry. The trade is decided on the 22:45 bar if both closes are finite and positive. Rows f..f+95 hold -0.25/+0.25 and row f+96 is zero. The carry stops at the first invalid close. Gross exposure is 0.5, equal to the leverage. TIMEFRAME=15m, SYMBOLS=None (spec symbols) and DATASETS=['metrics_5m'] all match. Traced case: the first in-data event is n=238 at 2023-11-01 21:44:51Z; earlier events have no bars, so their scores are NaN. The first possible entry is n=257 on 2024-02-04. Its score uses ADA and ETH bars 20:30-22:30 of that day, the 21:15-row close and OI (OI available by 21:30), and the scores of the 19 events from 2023-11-01 to 2024-01-30. The weight is first written on the 22:45 row (close 23:00) and filled at the 23:00 open. Nothing after 23:00 is used.
- 2026-11-21 21:37 · orchestrator · cycle_start · H-0013 · auditor_review
- 2026-11-21 21:37 · auditor · agent_start · H-0013 · auditor_review
- 2026-11-21 21:37 · orchestrator · gate_run · H-0013 · RC-0046: passed=True; failed checks=none
- 2026-11-21 21:37 · orchestrator · gate_run · H-0013 · RC-0047: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
