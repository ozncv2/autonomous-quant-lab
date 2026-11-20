# Sistem durumu

Son güncelleme: 2026-11-20 07:53 UTC (10:53 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 3 |
| Toplam deneme (ledger satırı) | 24 |
| Kapıyı geçen sonuç | 0 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 2 |
| Aktif ders | 15 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| implemented | 1 | H-0003 |
| killed | 2 | H-0001, H-0002 |

## Sıradaki iş

harness → H-0003

## Kapıyı geçen adaylar

Henüz yok.

## Son kararlar

- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-20 07:53 · developer · agent_end · H-0003 · H-0003 spec v1'i spec'te yazdığı gibi uyguladım. Sızıntı kontrolü ihlal bulmadı ve hipotez `implemented` durumuna geçti. Ancak spec'in istediği olay sayısı kontrolünü çalıştıramadım.  **Ne yapıldı:** `research/H-0003/strategy_v1.py` dosyasında `TIMEFRAME = "15m"`, `DATASETS = []` ve `SYMBOLS = None`
- 2026-11-20 07:53 · orchestrator · cycle_end · H-0003 · developer_implement: ok; H-0003 spec v1'i spec'te yazdığı gibi uyguladım. Sızıntı kontrolü ihlal bulmadı ve hipotez `implemented` durumuna geçti. Ancak spec'in istediği olay sayısı kontrolünü çalıştıramadım.  **Ne yapıldı:** `research/H-0003/strategy_v1.py` dosyasında `TIMEFRAME = "15m"`, `DATASETS = []` ve `SYMBOLS = None`
- 2026-11-20 07:53 · developer · status_change · H-0003 · spec_ready -> implemented: strategy_v1 ready
- 2026-11-20 07:49 · orchestrator · error · - · Interrupted cycle: analyst_new started at 2026-11-19T14:45:31Z ended without a result (the process died or the machine stopped)
- 2026-11-20 07:49 · orchestrator · cycle_end · - · analyst_new: interrupted
- 2026-11-20 07:49 · orchestrator · cycle_start · H-0003 · developer_implement
- 2026-11-20 07:49 · developer · agent_start · H-0003 · developer_implement
- 2026-11-19 15:11 · analyst · info · H-0003 · Decision D-000005: H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- 2026-11-19 15:10 · analyst · info · - · Lesson L-0015 (active): Keşif (araştırma, harness dışı): dalga saatinden sonra beta-nötr kesitsel geri dönüş 24 saatte +25 bps (t 0,9), maliyet 28 bps. Düşük eksi yüksek oynaklık (7'ye 7, haftalık, beta-nötr) -4 bps/hafta (t -0,1); dolar-nötr sürümün piyasa korelasyonu -0,73.
- 2026-11-19 15:10 · analyst · info · - · Lesson L-0013 (active): Keşif (araştırma, harness dışı): hafta sonu hareketi (Cuma 22:00-Pazar 22:00 UTC) hafta içi geri dönmüyor: 95 hafta sonunda BTC eğimi +0,17, evren ve kesitsel sürümde etki ~0 (IC -0,01, t -0,3). Hafta içi ayna pencereler de gürültü.
- 2026-11-19 15:10 · analyst · info · - · Lesson L-0014 (active): Keşif (araştırma, harness dışı): kesitsel taker akışı eksi getiri (72s) sıra IC'si +0,06/+0,09 (t 3-4,7) ama getiri uzayında fark +12/+25 bps/72s (t ~1,2), maliyet ~8,5 bps. Sıra IC'si çarpıklık farkını ölçebilir: kesitsel öncülde getiri farkına ve maliyete bak.
- 2026-11-19 15:10 · analyst · info · - · Lesson L-0012 (active): Keşif (araştırma, harness dışı): 4h barda 20 günlük kırılma yön-simetrik değil. Aşağı kırılmada short 5/10/20 günde -72/-254/-375 bps; yukarı kırılma kazancı boğa sürüklenmesi (göreli +45 bps, t 1,3). OI birikimi koşulunun göreli +47 bps'i 1000PEPE çıkınca +5 bps.
- 2026-11-19 15:10 · analyst · info · - · Lesson L-0011 (active): Keşif (araştırma, harness dışı): aşırı negatif fonlamayı sepet korumalı toplamak zarar: fonlama evren medyanının 5 bps/8s altındayken 24 saatte göreli fiyat -56 bps, toplanan fonlama +17 bps. Olayların %70'i ENA ve BNB; eşiğe göre tekdüze değil. Pozitif aşırılık nadir.
- 2026-11-19 15:10 · analyst · info · - · Lesson L-0010 (active): Keşif (araştırma, harness dışı): 15m kapanışta işlem-mark sapması yön-simetrik işlenemiyor. Göreli dönüş yalnız perp mark'ın altındayken var (60 dk, 30/50 bps eşik: +41/+88 bps, t 1,4-1,5); üstündeyken ~0. Ham long getirisi boğa sürüklenmesi. 15 bps eşikte etki +3 bps.
- 2026-11-19 15:09 · cli · spec_added · H-0003 · Added spec: H-0003-v1

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
