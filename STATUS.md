# Sistem durumu

Son güncelleme: 2026-11-20 08:04 UTC (11:04 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 3 |
| Toplam deneme (ledger satırı) | 32 |
| Kapıyı geçen sonuç | 1 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 2 |
| Aktif ders | 18 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| forward_test | 1 | H-0003 |
| killed | 2 | H-0001, H-0002 |

## Sıradaki iş

analyst → yeni hipotez

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000006 · 2026-11-20 08:03 · H-0003 · promote_forward · H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- D-000005 · 2026-11-19 15:11 · H-0003 · new_hypothesis · H-0003: 15m kapanışta perp mark'ın 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5.
- D-000004 · 2026-11-19 14:43 · H-0002 · kill · H-0002 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -0,73/-1,54); geniş tabanlı düşüş sonrası toparlanma örneklem dışında yok.
- D-000003 · 2026-11-19 13:21 · H-0002 · new_hypothesis · H-0002: piyasa geneli satış dalgası (aynı 1h barda en az 5/10 sembolde -3 sigma düşüş) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar tut; brüt 0,4, yalnızca long.
- D-000002 · 2026-11-19 13:05 · H-0001 · kill · H-0001 öldürüldü: altı varyantın hepsi doğrulamada maliyet öncesinde de zarar etti (Sharpe -1,0/-1,9); kalabalık-karşıtı kesitsel etki örneklem dışında kalıcı değil.
- D-000001 · 2026-11-16 19:51 · H-0001 · new_hypothesis · H-0001: perakende hesap kalabalığına karşı kesitsel long/short (global hesap L/S oranı z-skoru), günlük, dolar-nötr, brüt 0,6.

## Son olaylar

- 2026-11-20 08:04 · analyst · agent_end · H-0003 · H-0003'ü ileri teste terfi ettirdim: aday RC-0016, spec v1, `thr=0.005`, `hold_bars=16`. Kayıtlar tamam: durum `forward_test`, karar D-000006, dersler L-0016, L-0017 ve L-0018, `state/summary.md` güncellendi.  **Neden terfi:** Aday kapının on kontrolünü ve denetimi geçti; önceden yazılı aday sırasın
- 2026-11-20 08:04 · orchestrator · cycle_end · H-0003 · analyst_promote: ok; H-0003'ü ileri teste terfi ettirdim: aday RC-0016, spec v1, `thr=0.005`, `hold_bars=16`. Kayıtlar tamam: durum `forward_test`, karar D-000006, dersler L-0016, L-0017 ve L-0018, `state/summary.md` güncellendi.  **Neden terfi:** Aday kapının on kontrolünü ve denetimi geçti; önceden yazılı aday sırasın
- 2026-11-20 08:03 · analyst · info · - · Lesson L-0018 (active): H-0003: aynı olaylarda 4 bar tutma doğrulamada +%2,4 (en iyi ay hariç -%3,0), 16 bar +%8,4 (+%3,0); bir bar gecikme kârı artırdı. Öncüldeki 'etkinin yarısı ilk 15 dakikada' tekrarlanmadı, gecikme kontrolü kalır tahmini yanlıştı. Olay ortalamasının zamanlama ayrıntısına güvenme.
- 2026-11-20 08:03 · analyst · info · - · Lesson L-0016 (active): H-0003 (perp mark altında kapanınca sembol long, evren short): 8 bölge sonucu da pozitif, RC-0016 kapıyı geçti (doğrulama Sharpe 1,30). Fark: olay yalnız-perp zorunlu satışı ayıran yapısal ölçü, dolar-nötr kurulum, kenar maliyetin ~4-5 katı. Kanıt zayıf: 21 doğrulama dönemi.
- 2026-11-20 08:03 · analyst · info · - · Lesson L-0017 (active): Sepet korumalı olay stratejisinde kapının işlem sayısı sembol bacaklarını sayar: H-0003'te 427 doğrulama işlemi = 21 bağımsız olay dönemi (exposure x bar / hold_bars). Sharpe 1,30'un t değeri ~1,2, deflated Sharpe 0,29. Tahmin ve terfide dönem sayısına bak.
- 2026-11-20 08:03 · analyst · status_change · H-0003 · audit_passed -> forward_test: RC-0016 (spec v1, thr=0.005, hold_bars=16) kapının on kontrolünü ve denetimi geçti, dört varyantın sekiz bölge sonucu da pozitif ve kâr maliyetin 1,5 katına ve bir bar gecikmeye dayanıyor; kalan şüphe (doğrulamada yalnız 21 bağımsız olay dönemi, kârın %64'ü tek ayda, deflated Sharpe 0,29, 4 barlık kardeş varyant zayıf) yalnız yeni veriyle çözülebileceği için aday düşük beklentiyle ileri teste gönderiliyor.
- 2026-11-20 08:03 · analyst · info · H-0003 · Decision D-000006: H-0003 ileri teste aday: RC-0016, spec v1, thr=0.005, hold_bars=16. Kapı 10/10, denetim temiz; kanıt yalnız 21 bağımsız doğrulama olay dönemine dayanıyor, beklenti düşük tutuluyor.
- 2026-11-20 08:00 · analyst · agent_start · H-0003 · analyst_promote
- 2026-11-20 08:00 · orchestrator · cycle_start · H-0003 · analyst_promote
- 2026-11-20 07:59 · auditor · agent_end · H-0003 · **Karar: pass.** H-0003 `strategy_v1.py` içinde hiçbir bulgu yok; kritik, büyük ya da küçük bulgu çıkmadı. Karar `research/H-0003/audit_v1.json` dosyasına kaydedildi.  Bu hipotez için geliştirici sorusu (`questions.jsonl`) ya da önceki bir denetim dosyası yoktu.  **Ne kontrol ettim:** - **Geleceğe b
- 2026-11-20 07:59 · orchestrator · cycle_end · H-0003 · auditor_review: ok; **Karar: pass.** H-0003 `strategy_v1.py` içinde hiçbir bulgu yok; kritik, büyük ya da küçük bulgu çıkmadı. Karar `research/H-0003/audit_v1.json` dosyasına kaydedildi.  Bu hipotez için geliştirici sorusu (`questions.jsonl`) ya da önceki bir denetim dosyası yoktu.  **Ne kontrol ettim:** - **Geleceğe b
- 2026-11-20 07:59 · auditor · status_change · H-0003 · gate_passed -> audit_passed: Clean audit of H-0003 strategy_v1.py against spec v1 (no questions.jsonl, no earlier audit_v*.json). Verified for all four (thr, hold_bars) branches: dev uses only same-row ctx.close and ctx.mark_close; both are 'last' 1m closes inside the 15m bar per lab/harness/bars.py _resample, and mark gaps are filled with the same-row trade close, so dev=0 and no event, as the spec notes say. No shift, bfill, ffill, centred window or whole-series statistic. active = event.rolling(hold_bars, min_periods=1).max() > 0 & has_px looks back only over rows t-hold_bars+1..t. n_valid, n_act, frac and gross are same-row cross-sectional sums. Raw weight 0.25*(active - n_act/n_valid) on finite-close symbols, rows with n_valid<16 or n_act==0 zeroed, scale=min(1,1.5/gross): this matches the signal, pseudocode, entry/exit and sizing rules exactly. Equality dev==-thr is an event and dev<=-0.10 is excluded. Constants W_EVENT=0.25, GROSS_CAP=1.5, MAX_DEV=0.10, MIN_VALID=16 are module-level; thr and hold_bars come from params. TIMEFRAME='15m', DATASETS=[], SYMBOLS=None match the spec. Gross <= 1.5 = spec leverage, net 0 and no NaN are asserted; inf or non-positive prices are excluded through np.isfinite and >0 masks. Traced case: the first bar that can fire is row 0 (min_periods=1). Its event uses close[s,0] and mark_close[s,0], the last 1m trade and mark closes of minutes 0-14, and the harness executes it at the open of row 1. For hold_bars=4 with no new event the symbol stays active in rows 0-3 and flat from row 4, as the exit rule says. Not a code defect: the implementation note says the spec's event-count sanity check (about 256 and 87 symbol-bars) was not run.
- 2026-11-20 07:58 · orchestrator · cycle_start · H-0003 · auditor_review
- 2026-11-20 07:58 · auditor · agent_start · H-0003 · auditor_review
- 2026-11-20 07:56 · auditor · agent_end · H-0003 · Denetimi bitirdim ama kaydedemedim: hem `Write` hem `Bash` izni reddedildi. Bu yüzden `scratch/audit_H-0003_v1.json` yazılmadı ve `lab audit` komutu çalışmadı; sistemde H-0003 için kayıtlı bir karar yok.  **Vereceğim karar: pass.** Bulgu yok. Dört parametre varyantının hepsi aynı kod yolundan geçiyo

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
