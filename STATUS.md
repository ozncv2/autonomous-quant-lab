# Sistem durumu

Son güncelleme: 2026-11-21 22:28 UTC (01:28 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 15 |
| Toplam deneme (ledger satırı) | 108 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 13 |
| Aktif ders | 42 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 2 | H-0003, H-0013 |
| killed | 13 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000030 · 2026-11-21 22:27 · H-0015 · kill · H-0015 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0052..0054). İleri aday yüksek_tahsilat maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü.
- D-000029 · 2026-11-21 22:21 · H-0015 · new_hypothesis · ENA ve TAO’da dört saatlik fonlama tahsilatından sonraki satışı BTC’ye karşı sına. İleri aday yüksek_tahsilat, kontroller düşük tahsilat ve ödemeden iki saat sonraki satıştır.
- D-000028 · 2026-11-21 22:02 · H-0014 · kill · H-0014 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0049..0051). İleri aday guclu_16 maliyet öncesinde de kaybetti, doğrulamada iki kontrolden kötü; saate özgülük yok.
- D-000027 · 2026-11-21 21:58 · H-0014 · new_hypothesis · DOGE’de Gate’in 16.00 UTC kaldıraç ayarı sonrası güçlü taker akışının geri dönüşünü sına. İleri aday guclu_16, kontroller aynı saatte zayıf akış ve 08.00’de güçlü akıştır.
- D-000026 · 2026-11-21 21:39 · H-0013 · promote_forward · H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- D-000025 · 2026-11-21 21:34 · H-0013 · new_hypothesis · H-0013 v1 (Codex taslağı): Cardano ödül dağıtımından sonra satış akışı güçlüyse ADA kısa, ETH uzun, 24 saat. İleri aday odul_yuksek; düşük akış ve iki gün kaydırılmış takvim kontrol.
- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.

## Son olaylar

- 2026-11-21 22:28 · analyst · agent_end · H-0015 · H-0015 (spec v1) öldürüldü (`killed`): aday `yüksek_tahsilat` yeterli örneklemle maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü çıktı (RC-0052, RC-0053, RC-0054). Karar D-000030 ve dersler L-0041, L-0042 kaydedildi, `state/summary.md` güncellendi; sırada yeni bir hipotez kaydı var,
- 2026-11-21 22:28 · orchestrator · cycle_end · H-0015 · analyst_review: ok; H-0015 (spec v1) öldürüldü (`killed`): aday `yüksek_tahsilat` yeterli örneklemle maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü çıktı (RC-0052, RC-0053, RC-0054). Karar D-000030 ve dersler L-0041, L-0042 kaydedildi, `state/summary.md` güncellendi; sırada yeni bir hipotez kaydı var,
- 2026-11-21 22:27 · analyst · info · H-0015 · Decision D-000030: H-0015 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0052..0054). İleri aday yüksek_tahsilat maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü.
- 2026-11-21 22:26 · analyst · info · - · Lesson L-0042 (active): H-0015: 60 dk korunmalı çiftte 28 bps maliyet giriş oynaklığının ~0,4 katı (H-0013, 24 saat: <0,1). Kenar sıfırken Sharpe ~ -(maliyet/oynaklık) x kök(yıllık giriş): -2,2..-4,3 çıktı, tahmin alt sınırı -1,8 ıskaladı. Kısa tutmalı olayda alt sınırı bu aritmetikten kur.
- 2026-11-21 22:26 · analyst · info · - · Lesson L-0041 (active): H-0015 (ENA/TAO 4s fonlama tahsilatı sonrası BTC'ye göre taker satışını 60 dk izle): üç varyant iki bölgede zararda. Giriş başına maliyet öncesi (arş./doğ., nominal bps): yüksek yük -8/-5, düşük ~0/~0, 2s kaydırılmış -5/+10; maliyet 28. Yük sıralaması ters, tahsilata bağlı devam yok.
- 2026-11-21 22:26 · analyst · status_change · H-0015 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırma 102, doğrulama 134 işlem) ileri aday yüksek_tahsilat kapıdan kaldı (RC-0052: araştırma net -%4,6, doğrulama net -%5,6, Sharpe -4,32), giriş başına maliyet öncesinde de iki bölgede zararda ve iki bölgede iki kontrolden (RC-0053, RC-0054) kötü; fonlama tahsilat yükü satışın devamını ayırmıyor.
- 2026-11-21 22:25 · orchestrator · cycle_start · H-0015 · analyst_review
- 2026-11-21 22:25 · analyst · agent_start · H-0015 · analyst_review
- 2026-11-21 22:25 · orchestrator · gate_run · H-0015 · RC-0052: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 22:25 · orchestrator · gate_run · H-0015 · RC-0053: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 22:25 · orchestrator · gate_run · H-0015 · RC-0054: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 22:25 · orchestrator · cycle_end · H-0015 · harness: ok; Harness completed
- 2026-11-21 22:25 · harness · status_change · H-0015 · implemented -> gate_failed: Best variant p03: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 22:25 · harness · harness_run · H-0015 · Completed 3 variants; 0 errors
- 2026-11-21 22:25 · harness · gate_run · H-0015 · Best variant p03: failed research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
