# Sistem durumu

Son güncelleme: 2026-11-21 22:59 UTC (01:59 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 16 |
| Toplam deneme (ledger satırı) | 114 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 14 |
| Aktif ders | 44 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 2 | H-0003, H-0013 |
| killed | 14 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000032 · 2026-11-21 22:58 · H-0016 · kill · H-0016 öldürüldü: doğrulamada üç kolda 8/9/2 çift dönemi (yazılı alt sınır 20); araştırmada aday maliyet öncesinde de kaybetti, doz-tepki ters, kaydırılmış kontrol aynı zararda.
- D-000031 · 2026-11-21 22:53 · H-0016 · new_hypothesis · Lido’nun öğle çekim penceresindeki güçlü ETH satışını BTC’ye karşı 20 saat izle. Tek ileri aday oglen_yuksek. Zayıf satış ve iki saat kaydırılmış güçlü satış kontrol.
- D-000030 · 2026-11-21 22:27 · H-0015 · kill · H-0015 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0052..0054). İleri aday yüksek_tahsilat maliyet öncesinde de kaybetti ve iki bölgede iki kontrolden kötü.
- D-000029 · 2026-11-21 22:21 · H-0015 · new_hypothesis · ENA ve TAO’da dört saatlik fonlama tahsilatından sonraki satışı BTC’ye karşı sına. İleri aday yüksek_tahsilat, kontroller düşük tahsilat ve ödemeden iki saat sonraki satıştır.
- D-000028 · 2026-11-21 22:02 · H-0014 · kill · H-0014 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0049..0051). İleri aday guclu_16 maliyet öncesinde de kaybetti, doğrulamada iki kontrolden kötü; saate özgülük yok.
- D-000027 · 2026-11-21 21:58 · H-0014 · new_hypothesis · DOGE’de Gate’in 16.00 UTC kaldıraç ayarı sonrası güçlü taker akışının geri dönüşünü sına. İleri aday guclu_16, kontroller aynı saatte zayıf akış ve 08.00’de güçlü akıştır.
- D-000026 · 2026-11-21 21:39 · H-0013 · promote_forward · H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- D-000025 · 2026-11-21 21:34 · H-0013 · new_hypothesis · H-0013 v1 (Codex taslağı): Cardano ödül dağıtımından sonra satış akışı güçlüyse ADA kısa, ETH uzun, 24 saat. İleri aday odul_yuksek; düşük akış ve iki gün kaydırılmış takvim kontrol.
- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.

## Son olaylar

- 2026-11-21 22:59 · analyst · agent_end · H-0016 · H-0016 (spec v1) öldürüldü (`killed`): doğrulamada üç kolda 8/9/2 giriş ile yazılı örneklem ölçütü (20) tutmadı; örneklemin yeterli olduğu araştırmada ileri aday maliyet öncesinde de kaybetti, zayıf satış kontrolü ondan iyi, kaydırılmış kontrol aynı zararda (RC-0055..RC-0057). Kayıtlar: karar D-0000
- 2026-11-21 22:59 · orchestrator · cycle_end · H-0016 · analyst_review: ok; H-0016 (spec v1) öldürüldü (`killed`): doğrulamada üç kolda 8/9/2 giriş ile yazılı örneklem ölçütü (20) tutmadı; örneklemin yeterli olduğu araştırmada ileri aday maliyet öncesinde de kaybetti, zayıf satış kontrolü ondan iyi, kaydırılmış kontrol aynı zararda (RC-0055..RC-0057). Kayıtlar: karar D-0000
- 2026-11-21 22:58 · analyst · status_change · H-0016 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: doğrulamada üç kolda 8/9/2 çift dönemi (alt sınır 20) ile örneklem yetersiz kaldı ve örneklemin yeterli olduğu araştırmada (58/74/60 dönem) ileri aday oglen_yuksek maliyet öncesinde de kaybetti (RC-0055: net -%10,1, Sharpe -2,0; giriş başına ~-41 bps, maliyet 28), zayıf satış kontrolü ondan iyi, iki saat kaydırılmış kontrol aynı zararda: Lido raporuna bağlı satış devamı yok.
- 2026-11-21 22:58 · analyst · info · H-0016 · Decision D-000032: H-0016 öldürüldü: doğrulamada üç kolda 8/9/2 çift dönemi (yazılı alt sınır 20); araştırmada aday maliyet öncesinde de kaybetti, doz-tepki ters, kaydırılmış kontrol aynı zararda.
- 2026-11-21 22:58 · analyst · info · - · Lesson L-0044 (active): H-0016: giriş arş. 58/74/60, doğ. 8/9/2 (öngörü 27-61): üç kolda aylık sıklık 3 kat ve üstü düştü; ortak koşul mutlak oynaklık tabanı (20s çift sigma >= %1,87), kartlar nedeni ayırmıyor. Maliyet/oynaklık koşulunu giriş filtresi yapma; ufuk ve çift seçimiyle karşıla (L-0021 tekrarı).
- 2026-11-21 22:57 · analyst · info · - · Lesson L-0043 (active): H-0016 (Lido öğle raporu sonrası ETH'nin BTC'yi aşan taker satışı güçlüyse ETH kısa/BTC uzun, 20s): araştırmada giriş başına maliyet öncesi (nominal bps) aday -41, zayıf satış +32, 2s kaydırılmış -37; maliyet 28; 58/74/60 giriş. Doz-tepki ters, saate özgülük yok.
- 2026-11-21 22:56 · analyst · agent_start · H-0016 · analyst_review
- 2026-11-21 22:56 · orchestrator · cycle_start · H-0016 · analyst_review
- 2026-11-21 22:56 · harness · status_change · H-0016 · implemented -> gate_failed: Best variant p01: failed research_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_validation
- 2026-11-21 22:56 · harness · harness_run · H-0016 · Completed 3 variants; 0 errors
- 2026-11-21 22:56 · harness · gate_run · H-0016 · Best variant p01: failed research_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_validation
- 2026-11-21 22:56 · orchestrator · gate_run · H-0016 · RC-0055: passed=False; failed checks=research_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_validation
- 2026-11-21 22:56 · orchestrator · gate_run · H-0016 · RC-0056: passed=False; failed checks=validation_sharpe, trades_validation, cost_stress_net_return, ex_best_month_net_return
- 2026-11-21 22:56 · orchestrator · gate_run · H-0016 · RC-0057: passed=False; failed checks=research_net_return, validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-21 22:56 · orchestrator · cycle_end · H-0016 · harness: ok; Harness completed

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
