# Sistem durumu

Son güncelleme: 2026-11-21 21:11 UTC (00:11 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 12 |
| Toplam deneme (ledger satırı) | 84 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 10 |
| Aktif ders | 34 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0012 |
| forward_test | 1 | H-0003 |
| killed | 10 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011 |

## Sıradaki iş

developer → H-0012

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.

## Son olaylar

- 2026-11-21 21:11 · analyst · agent_end · - · H-0012 v1 (Codex taslağı: BTC ve XRP'de 5 günlük trend, açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000023, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Sırada geliştiricinin uygulaması ve üç varyantın koşusu var;
- 2026-11-21 21:11 · orchestrator · cycle_end · - · analyst_new: ok; H-0012 v1 (Codex taslağı: BTC ve XRP'de 5 günlük trend, açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı) kaydedildi ve `spec_ready` durumunda; karar D-000023, `state/summary.md` güncellendi, yeni ders ya da sonuç kartı yok. Sırada geliştiricinin uygulaması ve üç varyantın koşusu var;
- 2026-11-21 21:11 · analyst · info · H-0012 · Decision D-000023: H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- 2026-11-21 21:10 · cli · spec_added · H-0012 · Added spec: H-0012-v1
- 2026-11-21 21:09 · cli · registered · H-0012 · Registered hypothesis: BTC ve XRP trendinde, karşı tarafın yeni açtığı pozisyonlar zarardayken ağırlığı artır
- 2026-11-21 20:52 · analyst · agent_start · - · analyst_new
- 2026-11-21 20:52 · orchestrator · error · - · Interrupted cycle: analyst_new started at 2026-11-21T20:34:14Z ended without a result (the process died or the machine stopped)
- 2026-11-21 20:52 · orchestrator · cycle_end · - · analyst_new: interrupted
- 2026-11-21 20:52 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 20:34 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 14:23 · analyst · agent_end · H-0011 · H-0011 v1 öldürüldü (`killed`): yeterli örneklemle (96/43 işlem) ileri aday `cuma_vade` kapıdan kaldı (RC-0040) ve perşembe plasebosu (RC-0042) doğrulamada ondan iyi çıktı. Kayıtlar D-000022, L-0033 ve L-0034; `state/summary.md` güncellendi (kelime sayısını ölçmedim, 1000 sınırına yakın olabilir), s
- 2026-11-21 14:23 · orchestrator · cycle_end · H-0011 · analyst_review: ok; H-0011 v1 öldürüldü (`killed`): yeterli örneklemle (96/43 işlem) ileri aday `cuma_vade` kapıdan kaldı (RC-0040) ve perşembe plasebosu (RC-0042) doğrulamada ondan iyi çıktı. Kayıtlar D-000022, L-0033 ve L-0034; `state/summary.md` güncellendi (kelime sayısını ölçmedim, 1000 sınırına yakın olabilir), s
- 2026-11-21 14:22 · analyst · info · H-0011 · Decision D-000022: H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- 2026-11-21 14:22 · analyst · info · - · Lesson L-0034 (active): H-0011: aylık vadeye çift ağırlık brütü iki bölgede artırdı (ek nominalde ~+21/+41 bps) ama ~22/10 olay; kapının 30 doğrulama işlemine yetmez, üzerine kurma. Plasebo doğrulama Sharpe 0,63: 43 işlemde gürültü bu boyda. Akış büyüklüğünü ölçen veri (opsiyon OI) yokken takvim vekiliyle kaydetme.
- 2026-11-21 14:22 · analyst · info · - · Lesson L-0033 (active): H-0011 (cuma 08:00 UTC opsiyon vadesi sonrası 07-08 hareketini BTCUSDT'de ters al, 115 dk): cuma_vade net -%0,6/-%0,9 (arş./doğ., 96/43 işlem). İşlem başına maliyet öncesi +10/-1 bps, maliyet 14. Perşembe plasebosu 0/+19 bps: sıra bölgeler arasında döndü. Vadeye özgü geri dönüş yok.

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
