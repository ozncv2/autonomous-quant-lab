# Antigravity native sistem durumu

Bu dosya canlı süreç göstergesi değildir. Aşağıdaki 26 hipotez ve eski sonuçlar, B branch'ine başlangıç hafızası olarak alınan 29 Kasım A snapshot'ıdır; B'de 26 yeni araştırma turu çalıştığını göstermez.

Native yazılımın yerel test kaydı [doğrulama raporunda](docs/12-antigravity-dogrulama.md), bu makinedeki ilk kurulum akışı [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md) dosyasındadır. Gerçek App ve veri kurulumu, yalnız bu Markdown dosyasına veya `.venv` klasörünün varlığına bakılarak tamamlanmış sayılmaz.

Projenin Python ortamında `python -m lab native status` komutu ile yerel kurulum, kuyruk, kayıtlı konuşmalar ve servis kaydını incele; `python -m lab native preflight --strict` ile gerçek kurulum kanıtlarını kontrol et. Servis kaydı da tek başına modelin şu anda çalıştığının kanıtı değildir. B'ye ait adaylar `state/native_ownership.json`, tamamlanan araştırma turları `state/native_rounds.jsonl` ile ayrılır. Bu dosyaların ilk kurulumdan önce bulunmaması beklenir.

Eski açık geliştirme maddelerinin B karşılığı ve devam eden araştırma sınırlamaları [EKSIKLER.md](EKSIKLER.md) içinde ayrı açıklanmıştır. Eski sekiz maddeyi native kurulumu engelleyen sekiz kod eksikliği olarak raporlama.

## Donmuş A sistemi durum kaydı — 2026-11-29

Bu bölüm tarihsel kanıttır. İçindeki durum, sonraki iş, uyarı, istatistik kapıları ve sayaçlar güncel B çalışma durumu değildir.

### Eski sistem durumu

Son güncelleme: 2026-11-29 09:51 UTC (12:51 İstanbul)
Durum: BOŞTA (çalışan tur yok)
Hafıza derlemesi: son 2026-11-23 15:41 İstanbul (ok), sonraki 4 tur sonra

### Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 26 |
| Toplam deneme (ledger satırı) | 161 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 2 |
| İkinci sınavda elenen aday | 2 |
| Mezarlıktaki fikir | 26 |
| Aktif ders | 56 |

### Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| rejected | 2 | H-0003, H-0013 |
| killed | 24 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

### Sıradaki iş

analyst → yeni hipotez

### Demoya hazır adaylar

Henüz yok.

### Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

### Son kararlar

- D-000053 · 2026-11-23 18:10 · H-0026 · kill · H-0026 öldürüldü: üç kol 18/20/29 araştırma girişiyle 60 alt sınırının altında (RC-0093..0095); aday bekleyen net ~-81 bps/giriş ile en kötü kol, havuz ücret öncesi ~-17 bps.
- D-000052 · 2026-11-23 17:47 · H-0026 · new_hypothesis · OKX tasfiyesinden sonra Binance’e kalan zorunlu işlem tutarını sına. Tek ileri aday bekleyen. Düşük doz ve Binance’in erken katıldığı olaylar kontrol.
- D-000051 · 2026-11-23 17:19 · H-0025 · kill · H-0025 öldürüldü: ileri aday guclu araştırma net getirisinde kaldı (RC-0089, ücret öncesi ~+0,5 bps) ve fiyat, ters_kume ve orta kollarının gerisinde; başa baş kümesi dönüşü ayırmadı.
- D-000050 · 2026-11-23 17:04 · H-0025 · new_hypothesis · BTC’de başa başa dönen pozisyonların sekiz saatlik çıkış baskısını sına. Tek ileri aday guclu. Aynı fiyat geçişinde zarara giren taraf ve yalnız fiyat kullanan kol plasebodur.
- D-000049 · 2026-11-23 16:40 · H-0024 · kill · H-0024 öldürüldü: beş kol araştırma net getirisinde kaldı (RC-0084..0088). İleri aday uzlasma08 ücret öncesi ~+1 bps kazandı (eşik net 14 bps) ve fiyat08 ile tasfiye08 kontrollerinden ayrışmadı.
- D-000048 · 2026-11-23 16:30 · H-0024 · new_hypothesis · Deribit kârının serbest kaldığı 08.00 sonrasında Binance’te kaybedilen BTC korumasının yeniden kurulmasını sına. Tek ileri aday uzlasma08.
- D-000047 · 2026-11-23 15:53 · H-0023 · kill · H-0023 öldürüldü: ileri aday aday araştırma Sharpe'ında üç kontrolün gerisinde (RC-0080..0083), dört kol doğrulamada ücret öncesinde de kaybetti. Açık pozisyon artığı yön bilgisi katmadı.
- D-000046 · 2026-11-23 15:42 · H-0023 · new_hypothesis · Dört borsadaki fiyattan arındırılmış kaldıraç akışının beta-nötr ETH–BTC farkını yönlendirip yönlendirmediğini düşük devirle sına. Tek ileri aday: aday. Kontroller: zayif, gecikmeli, fiyat.
- D-000045 · 2026-11-23 15:05 · H-0022 · kill · H-0022 öldürüldü: üç kol araştırma net getirisinde kaldı (RC-0077..0079). İleri aday guclu ücret öncesinde de kaybetti, orta kolundan ayrışmadı ve eşleşmiş plasebonun gerisinde kaldı.
- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · BTC kırılmasının önündeki tahmini tasfiye yoğunluğunun saatlik artışını sına. Tek ileri aday guclu. Daha küçük artış ve yakın tarihteki aynı yönlü kırılma kontrol kollarıdır.

### Son olaylar

- 2026-11-23 18:12 · analyst · agent_end · H-0026 · H-0026 (spec v1) `killed` durumuna geçti: üç kol da araştırmada 60 giriş alt sınırının altında kaldı (18/20/29; RC-0093, RC-0094, RC-0095) ve ölçülebilen kadarıyla ileri aday `bekleyen` en kötü koldu. Kayıtlar D-000053, L-0057 ve L-0058; `state/summary.md` güncellendi, sıradaki iş Hyblock verisi kul
- 2026-11-23 18:12 · orchestrator · cycle_end · H-0026 · analyst_review: ok; H-0026 (spec v1) `killed` durumuna geçti: üç kol da araştırmada 60 giriş alt sınırının altında kaldı (18/20/29; RC-0093, RC-0094, RC-0095) ve ölçülebilen kadarıyla ileri aday `bekleyen` en kötü koldu. Kayıtlar D-000053, L-0057 ve L-0058; `state/summary.md` güncellendi, sıradaki iş Hyblock verisi kul
- 2026-11-23 18:10 · analyst · info · H-0026 · Decision D-000053: H-0026 öldürüldü: üç kol 18/20/29 araştırma girişiyle 60 alt sınırının altında (RC-0093..0095); aday bekleyen net ~-81 bps/giriş ile en kötü kol, havuz ücret öncesi ~-17 bps.
- 2026-11-23 18:09 · analyst · info · - · Lesson L-0058 (active): H-0026: q=max(0,min(L,L-U)) puanı iki koşullu medyandan kuruldu; sıklık zincirinin alt ucu doğrulamada 23 giriş derken 10, araştırmada kollar 18/20/29 (sınır 60). Sıfırları sıra havuzundan çıkarmak (L-0056) yetmedi: pozitif pay bilinmiyorsa kol sıklığı bilinmez. Kolu kırpılmamış sıralamayla kur.
- 2026-11-23 18:09 · analyst · info · - · Lesson L-0057 (active): H-0026 (OKX BTC coin-M 2s net tasfiye yönünde BTCUSDT 8s): araştırma net bps/giriş bekleyen -81 (18 giriş), dusuk_doz +24 (20), erken_binance -37 (29); havuz ücret öncesi ~-17, standart hata ~20. dusuk_doz doğrulamada -105 (10). Aday en kötü kol; örneklem 60 sınırının altında, kanıt zayıf.
- 2026-11-23 18:09 · analyst · status_change · H-0026 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: üç kol da araştırmada 60 giriş alt sınırının altında kaldı (18/20/29 giriş; RC-0093, RC-0094, RC-0095), örneklem yetersiz; ölçülebilen kadarıyla ileri aday bekleyen araştırmada giriş başına net ~-81 bps ile iki kontrolün de gerisinde ve üç kolun havuzunda OKX tasfiye yönünü 8 saat izlemek ücret öncesi ~-17 bps verdi, bu yüzden sıklığı onaracak revizyon için kenar işareti yok.
- 2026-11-23 18:07 · analyst · agent_start · H-0026 · analyst_review
- 2026-11-23 18:07 · orchestrator · cycle_start · H-0026 · analyst_review
- 2026-11-23 18:07 · orchestrator · gate_run · H-0026 · RC-0093: passed=False; failed checks=research_net_return
- 2026-11-23 18:07 · orchestrator · gate_run · H-0026 · RC-0094: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 18:07 · orchestrator · gate_run · H-0026 · RC-0095: passed=False; failed checks=research_net_return
- 2026-11-23 18:07 · orchestrator · cycle_end · H-0026 · harness: ok; Harness completed
- 2026-11-23 18:07 · harness · status_change · H-0026 · implemented -> gate_failed: Best variant p02: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 18:07 · harness · harness_run · H-0026 · Completed 3 variants, 0 errors, 2 screened out
- 2026-11-23 18:07 · harness · gate_run · H-0026 · Best variant p02: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

### Açık sorular

Yok.

### Bilinen eksikler

8 açık madde · [EKSIKLER.md](EKSIKLER.md)

### Uyarılar

- Son olay 3 saatten eski
