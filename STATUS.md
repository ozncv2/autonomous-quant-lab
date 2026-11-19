# Sistem durumu

Son güncelleme: 2026-11-19 13:22 UTC (16:22 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 2 |
| Toplam deneme (ledger satırı) | 12 |
| Kapıyı geçen sonuç | 0 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 1 |
| Aktif ders | 7 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0002 |
| killed | 1 | H-0001 |

## Sıradaki iş

developer → H-0002

## Kapıyı geçen adaylar

Henüz yok.

## Son kararlar

- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-19 13:22 · analyst · agent_end · - · I registered **H-0002** (family `liquidation`, explore) with spec v1, now `spec_ready`; the decision is D-000003, lessons L-0005 to L-0007 are recorded, and `state/summary.md` is updated.  **The idea:** on 1h bars, when at least 5 (or 10) of the 20 symbols fall 3 trailing-7-day sigmas or more in the
- 2026-11-19 13:22 · orchestrator · cycle_end · - · analyst_new: ok; I registered **H-0002** (family `liquidation`, explore) with spec v1, now `spec_ready`; the decision is D-000003, lessons L-0005 to L-0007 are recorded, and `state/summary.md` is updated.  **The idea:** on 1h bars, when at least 5 (or 10) of the 20 symbols fall 3 trailing-7-day sigmas or more in the
- 2026-11-19 13:21 · analyst · info · - · Lesson L-0007 (active): Keşif (araştırma bölgesi, harness dışı): geniş tabanlı -3 sigma saatlerinden sonra 24s evren getirisi +%1,5 (koşulsuz +%0,26), 4 alt dönemde pozitif; ama geniş tabanlı YUKARI şoklardan sonra da +%1,9-2,5. Boğa örneklemi karışıklığı: yalnız-long kuralda doğrulama tahmini temkinli olmalı.
- 2026-11-19 13:21 · analyst · info · - · Lesson L-0006 (active): Keşif (araştırma bölgesi, harness dışı): 1h barda 3 sigma şoktan sonra piyasaya göreli (sembol eksi evren) getiri ~0 (t<1): sembole özgü geri dönüş yok. Şok saatindeki OI değişimi ve taker satış payı toparlanmayı ayırmıyor (Spearman ~0). Etki yalnızca piyasa düzeyinde.
- 2026-11-19 13:21 · analyst · info · - · Lesson L-0005 (active): Keşif (araştırma bölgesi, harness dışı): 20 sembolde kesitsel fonlama taşıması zayıf. 3 günlük fonlamaya göre uç beşlik farkı ~5 bps/gün, long/short sepet oynaklığı ~318 bps/gün (yalnız taşıma Sharpe ~0,3); fiyat bileşeni t~0,1, alt dönemlerde işaret değiştiriyor.
- 2026-11-19 13:21 · analyst · info · H-0002 · Decision D-000003: H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- 2026-11-19 13:20 · cli · spec_added · H-0002 · Added spec: H-0002-v1
- 2026-11-19 13:19 · cli · registered · H-0002 · Registered hypothesis: Piyasa geneli satış dalgası (tasfiye vekili) sonrası toparlanma: geniş tabanlı -3 sigma saatlik düşüşte sepet long
- 2026-11-19 13:07 · orchestrator · cycle_start · - · analyst_new
- 2026-11-19 13:07 · analyst · agent_start · - · analyst_new
- 2026-11-19 13:06 · analyst · agent_end · H-0001 · H-0001 is killed: all six variants lost money in validation even before costs, so there is no fixable cause to revise against.  - **Diagnosis:** research Sharpe was 1.00–1.78, matching the exploration, so the implementation is not the problem. Validation Sharpe was -1.00 to -1.90 with net returns of
- 2026-11-19 13:06 · orchestrator · cycle_end · H-0001 · analyst_review: ok; H-0001 is killed: all six variants lost money in validation even before costs, so there is no fixable cause to revise against.  - **Diagnosis:** research Sharpe was 1.00–1.78, matching the exploration, so the implementation is not the problem. Validation Sharpe was -1.00 to -1.90 with net returns of
- 2026-11-19 13:06 · analyst · status_change · H-0001 · gate_failed -> killed: Altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (doğrulama Sharpe -1,0 ile -1,9, araştırma 1,0 ile 1,8): global hesap L/S z-skoruyla kalabalığa karşı kesitsel sepetin etkisi örneklem dışında işaret değiştirdi, maliyet ya da uygulama kaynaklı düzeltilebilir bir neden yok.
- 2026-11-19 13:05 · analyst · info · H-0001 · Decision D-000002: H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- 2026-11-19 13:04 · analyst · info · - · Lesson L-0004 (active): Araştırma bölgesi sağlamlık kontrolleri (iki yarı pozitif, 29/30 komşu pozitif, gecikmeyle Sharpe 1,33) doğrulamadaki işaret dönüşünü öngörmedi; hepsi aynı 22 ayı paylaşır. 10 aylık Sharpe'ın standart hatası ~1,1: tahmin aralığı negatifi içermeli. IC ~0,015 uyarı işaretiydi.

## Açık sorular

Yok.

## Uyarılar

Yok.
