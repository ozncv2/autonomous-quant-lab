# Sistem durumu

Son güncelleme: 2026-11-19 14:44 UTC (17:44 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 2 |
| Toplam deneme (ledger satırı) | 24 |
| Kapıyı geçen sonuç | 0 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 2 |
| Aktif ders | 9 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| killed | 2 | H-0001, H-0002 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

Henüz yok.

## Son kararlar

- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-19 14:44 · analyst · agent_end · H-0002 · H-0002'yi öldürdüm: altı varyantın hepsi doğrulamada zarar etti (Sharpe -0,73 ile -1,54, net -%11,5 ile -%17,5) ve spec v1'de önceden yazdığım öldürme ölçütü (tüm varyantlarda doğrulama Sharpe < 0,3) gerçekleşti.  - **Teşhis:** Kayıp maliyetten gelmiyor; ücret yalnızca %2,0–3,6, maliyet öncesi sonuç
- 2026-11-19 14:44 · orchestrator · cycle_end · H-0002 · analyst_review: ok; H-0002'yi öldürdüm: altı varyantın hepsi doğrulamada zarar etti (Sharpe -0,73 ile -1,54, net -%11,5 ile -%17,5) ve spec v1'de önceden yazdığım öldürme ölçütü (tüm varyantlarda doğrulama Sharpe < 0,3) gerçekleşti.  - **Teşhis:** Kayıp maliyetten gelmiyor; ücret yalnızca %2,0–3,6, maliyet öncesi sonuç
- 2026-11-19 14:43 · analyst · info · H-0002 · Decision D-000004: H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- 2026-11-19 14:42 · analyst · info · - · Lesson L-0008 (active): H-0002 (dalga sonrası sepet long, 6 varyant): araştırma Sharpe 0,34–0,88, doğrulama -0,73/-1,54. Kayıp maliyet öncesinde de -%9/-%14; ortalama maruziyet 0,03–0,15, beta sürüklenmesinden büyük kayıp. Toparlanma boğa örnekleminin ürünü: varyantla yeniden deneme, nötr kur.
- 2026-11-19 14:42 · analyst · info · - · Lesson L-0009 (active): H-0002: olay çalışması ortalaması (dalga saati başına +%1,52/24s, t 2,9) harness'te dönem başına ~+%0,75'e, araştırma Sharpe 0,88'e indi; iki varyantta kâr tek aya bağlı. Kümelenen olay saatleri çift sayılır: öncülde olayları dönem başına tekilleştir, en iyi ay hariç bak.
- 2026-11-19 14:42 · analyst · status_change · H-0002 · gate_failed -> killed: Altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (doğrulama Sharpe -0,73 ile -1,54, net -%11,5 ile -%17,5; araştırma Sharpe 0,34 ile 0,88): geniş tabanlı -3 sigma düşüş saatlerinden sonra beklenen toparlanma örneklem dışında gerçekleşmedi, düşüş devam etti; araştırmadaki pozitif getiri boğa örnekleminin ürünüydü ve spec v1'deki önceden yazılmış öldürme ölçütü (tüm varyantlarda doğrulama Sharpe < 0,3) gerçekleşti.
- 2026-11-19 14:40 · orchestrator · cycle_start · H-0002 · analyst_review
- 2026-11-19 14:40 · analyst · agent_start · H-0002 · analyst_review
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0007: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0008: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0009: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0010: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0011: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · gate_run · H-0002 · RC-0012: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-19 14:35 · orchestrator · cycle_end · H-0002 · harness: ok; Harness completed

## Açık sorular

Yok.

## Uyarılar

Yok.
