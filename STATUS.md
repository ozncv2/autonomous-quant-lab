# Sistem durumu

Son güncelleme: 2026-11-21 21:17 UTC (00:17 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 12 |
| Toplam deneme (ledger satırı) | 90 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 11 |
| Aktif ders | 36 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 1 | H-0003 |
| killed | 11 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.
- D-000019 · 2026-11-21 13:30 · H-0010 · new_hypothesis · H-0010 v1: mark altı kapanış izini 5m barlarda, H-0003'ün bakmadığı ara kapanışlarda ve H-0003 olayı olmayan sembollerde sına. İleri aday (thr=0.005, gecikme 0); 0.008 ve 3 bar gecikme kontrol.
- D-000018 · 2026-11-21 12:52 · H-0009 · kill · H-0009 öldürüldü: ileri aday ana40 yeterli örneklemle kapıdan kaldı (RC-0033; araştırma Sharpe -1,26, doğrulama -0,39). Kontrol sırası öngörünün tersi; sinyal yön vermiyor.
- D-000017 · 2026-11-21 12:47 · H-0009 · new_hypothesis · BTCUSDT’de açık pozisyon artarken fonlama değişiminin yönünde ertesi gün devamını sına. İleri aday ana40. Yoğun sinyal ve açık pozisyon daralması iki kontroldür.
- D-000016 · 2026-11-21 12:22 · H-0008 · kill · H-0008 öldürüldü: üç varyant iki bölgede de zararda (RC-0030..0032); ana24 doğrulama Sharpe -2,03 ve dönem başına getiride iki kontrolden de kötü. Göstergeden çıkışa hizalı geri dönüş yok.
- D-000015 · 2026-11-21 12:17 · H-0008 · new_hypothesis · H-0008 v1 (Codex taslağı): 24 saatlik göstergeden çıkan eski hareketi iki uzun, iki kısa bacakla 15 saat sına. İleri aday ana24; kontroller geniş örneklem ve 7 gün kaydırılmış plasebo.

## Son olaylar

- 2026-11-21 21:17 · analyst · agent_end · H-0012 · H-0012 (spec v1) öldürüldü: üç varyant da kapıdan kaldı, temel 5 günlük trend araştırmada maliyet öncesi de zararda ve açık pozisyon eğiminin katkısı bölgeler arasında işaret değiştirdi (RC-0043, RC-0044, RC-0045). Karar D-000024, dersler L-0035 ve L-0036 kaydedildi, `state/summary.md` güncellendi;
- 2026-11-21 21:17 · orchestrator · cycle_end · H-0012 · analyst_review: ok; H-0012 (spec v1) öldürüldü: üç varyant da kapıdan kaldı, temel 5 günlük trend araştırmada maliyet öncesi de zararda ve açık pozisyon eğiminin katkısı bölgeler arasında işaret değiştirdi (RC-0043, RC-0044, RC-0045). Karar D-000024, dersler L-0035 ve L-0036 kaydedildi, `state/summary.md` güncellendi;
- 2026-11-21 21:16 · analyst · info · H-0012 · Decision D-000024: H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- 2026-11-21 21:16 · analyst · status_change · H-0012 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırma 372, doğrulama 162 işlem, 48 doğrulama bloğu) ileri aday a=0.03 kapıdan kaldı (RC-0043: araştırma net -%31,5, Sharpe -1,21, düşüş %33; doğrulama net -%0,5, Sharpe 0,04); sabit ağırlıklı temel trend araştırmada maliyet öncesi de zararda (RC-0044) ve açık pozisyon eğiminin katkısı bölgeler arasında işaret değiştirdi (araştırmada ters sıralama en iyi, doğrulamada en kötü; RC-0045).
- 2026-11-21 21:15 · analyst · info · - · Lesson L-0036 (active): H-0012 OI konum eğimi (±0,03): a=0'a göre maliyet öncesi katkı araştırmada +0.03 için ~-7, -0.03 için ~+8,5 puan; doğrulamada +1,1/-1,1: işaret döndü. Eğim devri %22 artırdı. Saatlik OI artışını VWAP ile konumlamak zarardaki tarafı ayırmıyor; işareti çevirip yeniden deneme.
- 2026-11-21 21:15 · analyst · info · - · Lesson L-0035 (active): H-0012 (BTC+XRP, 5 günlük ortalamaya göre yön, günlük karar): sabit ağırlık a=0 araştırma net -%22,7, maliyet öncesi ~-%12 (Sharpe -0,81; kuruluş merkezi +0,5, kaynak 2018'de biten spot); doğrulama net -%0,8, maliyet öncesi ~+%3. Kısa pencereli fiyat trendi maliyet öncesi de kazanmıyor.
- 2026-11-21 21:14 · analyst · agent_start · H-0012 · analyst_review
- 2026-11-21 21:14 · orchestrator · cycle_start · H-0012 · analyst_review
- 2026-11-21 21:14 · orchestrator · gate_run · H-0012 · RC-0044: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · gate_run · H-0012 · RC-0045: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · cycle_end · H-0012 · harness: ok; Harness completed
- 2026-11-21 21:14 · harness · status_change · H-0012 · implemented -> gate_failed: Best variant p01: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · harness · harness_run · H-0012 · Completed 3 variants; 0 errors
- 2026-11-21 21:14 · harness · gate_run · H-0012 · Best variant p01: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 21:14 · orchestrator · gate_run · H-0012 · RC-0043: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, max_drawdown, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
