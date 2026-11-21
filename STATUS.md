# Sistem durumu

Son güncelleme: 2026-11-21 14:23 UTC (17:23 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 11 |
| Toplam deneme (ledger satırı) | 84 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 10 |
| Aktif ders | 34 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 1 | H-0003 |
| killed | 10 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.
- D-000014 · 2026-11-21 11:11 · H-0007 · kill · H-0007 öldürüldü: yeterli örneklemle iki varyant da kaldı (RC-0028, RC-0029; doğrulama Sharpe -1,03/-0,46). Kazanç/maliyet oranı lider hareketi büyükken yükselmedi; günlük aktarım yok.
- D-000013 · 2026-11-21 11:03 · H-0007 · new_hypothesis · H-0007 v1: işlem sayısı hızlanan likit liderin arındırılmış hareketini, lidere duyarlılığı farklı sekiz takipçide sına. 48 saatte bir karar, 24 saat tutma; iki varyant (min_below 0/21).

## Son olaylar

- 2026-11-21 14:23 · analyst · agent_end · H-0011 · H-0011 v1 öldürüldü (`killed`): yeterli örneklemle (96/43 işlem) ileri aday `cuma_vade` kapıdan kaldı (RC-0040) ve perşembe plasebosu (RC-0042) doğrulamada ondan iyi çıktı. Kayıtlar D-000022, L-0033 ve L-0034; `state/summary.md` güncellendi (kelime sayısını ölçmedim, 1000 sınırına yakın olabilir), s
- 2026-11-21 14:23 · orchestrator · cycle_end · H-0011 · analyst_review: ok; H-0011 v1 öldürüldü (`killed`): yeterli örneklemle (96/43 işlem) ileri aday `cuma_vade` kapıdan kaldı (RC-0040) ve perşembe plasebosu (RC-0042) doğrulamada ondan iyi çıktı. Kayıtlar D-000022, L-0033 ve L-0034; `state/summary.md` güncellendi (kelime sayısını ölçmedim, 1000 sınırına yakın olabilir), s
- 2026-11-21 14:22 · analyst · info · H-0011 · Decision D-000022: H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- 2026-11-21 14:22 · analyst · info · - · Lesson L-0034 (active): H-0011: aylık vadeye çift ağırlık brütü iki bölgede artırdı (ek nominalde ~+21/+41 bps) ama ~22/10 olay; kapının 30 doğrulama işlemine yetmez, üzerine kurma. Plasebo doğrulama Sharpe 0,63: 43 işlemde gürültü bu boyda. Akış büyüklüğünü ölçen veri (opsiyon OI) yokken takvim vekiliyle kaydetme.
- 2026-11-21 14:22 · analyst · info · - · Lesson L-0033 (active): H-0011 (cuma 08:00 UTC opsiyon vadesi sonrası 07-08 hareketini BTCUSDT'de ters al, 115 dk): cuma_vade net -%0,6/-%0,9 (arş./doğ., 96/43 işlem). İşlem başına maliyet öncesi +10/-1 bps, maliyet 14. Perşembe plasebosu 0/+19 bps: sıra bölgeler arasında döndü. Vadeye özgü geri dönüş yok.
- 2026-11-21 14:21 · analyst · status_change · H-0011 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırma 96, doğrulama 43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040: araştırma net -%0,6, doğrulama net -%0,9, doğrulama Sharpe -0,98); maliyet öncesi kazanç araştırmada işlem başına ~10 bps ile 14 bps maliyetin altında, doğrulamada sıfır, ve net/ücret oranı doğrulamada perşembe plasebosunun altında kaldı (-1,07'ye karşı +0,37; RC-0042): cuma vadesine özgü geri dönüş yok.
- 2026-11-21 14:20 · orchestrator · cycle_start · H-0011 · analyst_review
- 2026-11-21 14:20 · analyst · agent_start · H-0011 · analyst_review
- 2026-11-21 14:20 · orchestrator · cycle_end · H-0011 · harness: ok; Harness completed
- 2026-11-21 14:20 · harness · status_change · H-0011 · implemented -> gate_failed: Best variant p03: failed research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return
- 2026-11-21 14:20 · harness · harness_run · H-0011 · Completed 3 variants; 0 errors
- 2026-11-21 14:20 · harness · gate_run · H-0011 · Best variant p03: failed research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return
- 2026-11-21 14:20 · orchestrator · gate_run · H-0011 · RC-0040: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 14:20 · orchestrator · gate_run · H-0011 · RC-0041: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 14:20 · orchestrator · gate_run · H-0011 · RC-0042: passed=False; failed checks=research_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return

## Açık sorular

Yok.

## Uyarılar

Yok.
