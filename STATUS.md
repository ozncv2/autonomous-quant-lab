# Sistem durumu

Son güncelleme: 2026-11-20 08:53 UTC (11:53 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 4 |
| Toplam deneme (ledger satırı) | 32 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 2 |
| Aktif ders | 18 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0004 |
| forward_test | 1 | H-0003 |
| killed | 2 | H-0001, H-0002 |

## Sıradaki iş

developer → H-0004

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000007 · 2026-11-20 08:53 · H-0004 · new_hypothesis · H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-20 08:53 · orchestrator · cycle_end · - · analyst_new: ok; H-0004'ü kaydettim ve spec v1'i gönderdim; durum `spec_ready`, karar D-000007, `state/summary.md` güncel.  **Fikir:** 15 dakikalık barlarda sert bir düşüşle birlikte long hesap payı olağan dışı azalıyor ve OI düşüyorsa sembol long, eşit ağırlıklı evren short (dolar-nötr). Ayna olay (sert yükseliş, l
- 2026-11-20 08:53 · analyst · agent_end · - · H-0004'ü kaydettim ve spec v1'i gönderdim; durum `spec_ready`, karar D-000007, `state/summary.md` güncel.  **Fikir:** 15 dakikalık barlarda sert bir düşüşle birlikte long hesap payı olağan dışı azalıyor ve OI düşüyorsa sembol long, eşit ağırlıklı evren short (dolar-nötr). Ayna olay (sert yükseliş, l
- 2026-11-20 08:53 · analyst · info · H-0004 · Decision D-000007: H-0004: 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü (kaybeden hesapların kapanışı) olayında sembol long, evren short; ayna isteğe bağlı. 4/16 bar tut, ağırlık 0,25, brüt sınır 1,5.
- 2026-11-20 08:52 · cli · spec_added · H-0004 · Added spec: H-0004-v1
- 2026-11-20 08:50 · cli · registered · H-0004 · Registered hypothesis: Kaybeden taraftaki hesapların kapanışı (fiyat şoku + hesap payı ve OI düşüşü) sonrası sepete göre geri dönüş
- 2026-11-20 08:41 · analyst · agent_start · - · analyst_new
- 2026-11-20 08:41 · orchestrator · cycle_start · - · analyst_new
- 2026-11-20 08:04 · analyst · agent_end · H-0003 · H-0003'ü ileri teste terfi ettirdim: aday RC-0016, spec v1, `thr=0.005`, `hold_bars=16`. Kayıtlar tamam: durum `forward_test`, karar D-000006, dersler L-0016, L-0017 ve L-0018, `state/summary.md` güncellendi.  **Neden terfi:** Aday kapının on kontrolünü ve denetimi geçti; önceden yazılı aday sırasın
- 2026-11-20 08:04 · orchestrator · cycle_end · H-0003 · analyst_promote: ok; H-0003'ü ileri teste terfi ettirdim: aday RC-0016, spec v1, `thr=0.005`, `hold_bars=16`. Kayıtlar tamam: durum `forward_test`, karar D-000006, dersler L-0016, L-0017 ve L-0018, `state/summary.md` güncellendi.  **Neden terfi:** Aday kapının on kontrolünü ve denetimi geçti; önceden yazılı aday sırasın
- 2026-11-20 08:03 · analyst · info · - · Lesson L-0018 (active): H-0003: aynı olaylarda 4 bar tutma doğrulamada +%2,4 (en iyi ay hariç -%3,0), 16 bar +%8,4 (+%3,0); bir bar gecikme kârı artırdı. Öncüldeki 'etkinin yarısı ilk 15 dakikada' tekrarlanmadı, gecikme kontrolü kalır tahmini yanlıştı. Olay ortalamasının zamanlama ayrıntısına güvenme.
- 2026-11-20 08:03 · analyst · info · - · Lesson L-0016 (active): H-0003 (perp mark altında kapanınca sembol long, evren short): 8 bölge sonucu da pozitif, RC-0016 kapıyı geçti (doğrulama Sharpe 1,30). Fark: olay yalnız-perp zorunlu satışı ayıran yapısal ölçü, dolar-nötr kurulum, kenar maliyetin ~4-5 katı. Kanıt zayıf: 21 doğrulama dönemi.
- 2026-11-20 08:03 · analyst · info · - · Lesson L-0017 (active): Sepet korumalı olay stratejisinde kapının işlem sayısı sembol bacaklarını sayar: H-0003'te 427 doğrulama işlemi = 21 bağımsız olay dönemi (exposure x bar / hold_bars). Sharpe 1,30'un t değeri ~1,2, deflated Sharpe 0,29. Tahmin ve terfide dönem sayısına bak.
- 2026-11-20 08:03 · analyst · status_change · H-0003 · audit_passed -> forward_test: RC-0016 (spec v1, thr=0.005, hold_bars=16) kapının on kontrolünü ve denetimi geçti, dört varyantın sekiz bölge sonucu da pozitif ve kâr maliyetin 1,5 katına ve bir bar gecikmeye dayanıyor; kalan şüphe (doğrulamada yalnız 21 bağımsız olay dönemi, kârın %64'ü tek ayda, deflated Sharpe 0,29, 4 barlık kardeş varyant zayıf) yalnız yeni veriyle çözülebileceği için aday düşük beklentiyle ileri teste gönderiliyor.
- 2026-11-20 08:03 · analyst · info · H-0003 · Decision D-000006: H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- 2026-11-20 08:00 · analyst · agent_start · H-0003 · analyst_promote

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
