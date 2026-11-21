# Sistem durumu

Son güncelleme: 2026-11-21 22:22 UTC (01:22 İstanbul)
Durum: ÇALIŞIYOR

## Sayaçlar

| Gösterge | Değer |
|---|---|
| Toplam hipotez | 15 |
| Toplam deneme (ledger satırı) | 102 |
| Kapıyı geçen sonuç | 2 |
| Kilitli veri bakışı | 0 |
| Mezarlıktaki fikir | 12 |
| Aktif ders | 40 |

## Hipotezler (duruma göre)

| Durum | Sayı | Kimlikler |
|---|---|---|
| spec_ready | 1 | H-0015 |
| forward_test | 2 | H-0003, H-0013 |
| killed | 12 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

## Sıradaki iş

developer → H-0015

## Kapıyı geçen adaylar

| Sonuç | Hipotez | Doğrulama Sharpe | Doğrulama net getiri | En büyük düşüş | İşlem |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2,09 | %5,7 | %5,2 | 182 |
| RC-0016 | H-0003 | 1,30 | %8,4 | %7,0 | 1162 |

## Son kararlar

- D-000029 · 2026-11-21 22:21 · H-0015 · new_hypothesis · ENA ve TAO’da dört saatlik fonlama tahsilatından sonraki satışı BTC’ye karşı sına. İleri aday yüksek_tahsilat, kontroller düşük tahsilat ve ödemeden iki saat sonraki satıştır.
- D-000028 · 2026-11-21 22:02 · H-0014 · kill · H-0014 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0049..0051). İleri aday guclu_16 maliyet öncesinde de kaybetti, doğrulamada iki kontrolden kötü; saate özgülük yok.
- D-000027 · 2026-11-21 21:58 · H-0014 · new_hypothesis · DOGE’de Gate’in 16.00 UTC kaldıraç ayarı sonrası güçlü taker akışının geri dönüşünü sına. İleri aday guclu_16, kontroller aynı saatte zayıf akış ve 08.00’de güçlü akıştır.
- D-000026 · 2026-11-21 21:39 · H-0013 · promote_forward · H-0013 ileri test adayı: RC-0046, spec v1, kurulum=odul_yuksek. Kapı, denetim ve önceden yazılı üç ölçüt tamam; kanıt zayıf (29 doğrulama dönemi, plasebo araştırmada kârlı).
- D-000025 · 2026-11-21 21:34 · H-0013 · new_hypothesis · H-0013 v1 (Codex taslağı): Cardano ödül dağıtımından sonra satış akışı güçlüyse ADA kısa, ETH uzun, 24 saat. İleri aday odul_yuksek; düşük akış ve iki gün kaydırılmış takvim kontrol.
- D-000024 · 2026-11-21 21:16 · H-0012 · kill · H-0012 öldürüldü: yeterli örneklemle üç varyant kaldı (RC-0043..0045). Temel 5 günlük trend araştırmada maliyet öncesi de zararda; açık pozisyon eğiminin katkısı bölgeler arasında döndü.
- D-000023 · 2026-11-21 21:11 · H-0012 · new_hypothesis · H-0012 v1 (Codex taslağı): BTC ve XRP 5 günlük trendinde açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. İleri aday a=0.03; sabit ağırlık ve ters sıralama kontrol.
- D-000022 · 2026-11-21 14:22 · H-0011 · kill · H-0011 öldürüldü: yeterli örneklemle (96/43 işlem) ileri aday cuma_vade kapıdan kaldı (RC-0040). Maliyet öncesi kazanç maliyetin altında; perşembe plasebosuyla sıra bölgeler arasında döndü.
- D-000021 · 2026-11-21 14:18 · H-0011 · new_hypothesis · H-0011 v1 (Codex taslağı): BTC opsiyonlarının cuma 08:00 UTC vadesinden sonra son saat hareketini BTCUSDT’de tersine işle. İleri aday cuma_vade; perşembe ve sabit katsayı kontrol.
- D-000020 · 2026-11-21 13:37 · H-0010 · kill · H-0010 öldürüldü: örneklem yeterli (~32 doğrulama dönemi), (0.005, 0) ve (0.005, 3) kapıdan kaldı (RC-0036, RC-0037). Kâr yalnız ilk 5 dk barda; H-0003 ileri beklentisi düşürüldü.

## Son olaylar

- 2026-11-21 22:22 · analyst · agent_end · - · H-0015 v1 (Codex taslağı; ENA/TAO dört saatlik fonlama tahsilatı sonrası satışın BTC'ye karşı devamı) kaydedildi ve `spec_ready` durumunda; karar D-000029, `state/summary.md` güncellendi, bu görevde ders kaydı gerekmedi. İşlem kuralları değişmedi, yalnız spec'e üç netleştirme ve karta D-000007 ile f
- 2026-11-21 22:22 · orchestrator · cycle_end · - · analyst_new: ok; H-0015 v1 (Codex taslağı; ENA/TAO dört saatlik fonlama tahsilatı sonrası satışın BTC'ye karşı devamı) kaydedildi ve `spec_ready` durumunda; karar D-000029, `state/summary.md` güncellendi, bu görevde ders kaydı gerekmedi. İşlem kuralları değişmedi, yalnız spec'e üç netleştirme ve karta D-000007 ile f
- 2026-11-21 22:21 · analyst · info · H-0015 · Decision D-000029: ENA ve TAO’da dört saatlik fonlama tahsilatından sonraki satışı BTC’ye karşı sına. İleri aday yüksek_tahsilat, kontroller düşük tahsilat ve ödemeden iki saat sonraki satıştır.
- 2026-11-21 22:21 · cli · spec_added · H-0015 · Added spec: H-0015-v1
- 2026-11-21 22:21 · cli · registered · H-0015 · Registered hypothesis: Dört saatlik fonlama tahsilatından sonra ENA veya TAO’daki satışın BTC’ye karşı devamı
- 2026-11-21 22:19 · orchestrator · info · - · Codex draft ready (astra/max, account hesap2)
- 2026-11-21 22:19 · analyst · agent_start · - · analyst_new
- 2026-11-21 22:03 · orchestrator · cycle_start · - · analyst_new
- 2026-11-21 22:03 · orchestrator · cycle_end · H-0014 · analyst_review: ok; H-0014 (spec v1) öldürüldü (`killed`): üç varyant da yeterli örneklemle iki bölgede zarar etti. İleri aday `guclu_16` maliyet öncesinde de kaybetti ve doğrulamada iki kontrolün altında kaldı (RC-0049, RC-0050, RC-0051).  Kayıtlar: karar D-000028, dersler L-0039 ve L-0040; `state/summary.md` güncelle
- 2026-11-21 22:03 · analyst · agent_end · H-0014 · H-0014 (spec v1) öldürüldü (`killed`): üç varyant da yeterli örneklemle iki bölgede zarar etti. İleri aday `guclu_16` maliyet öncesinde de kaybetti ve doğrulamada iki kontrolün altında kaldı (RC-0049, RC-0050, RC-0051).  Kayıtlar: karar D-000028, dersler L-0039 ve L-0040; `state/summary.md` güncelle
- 2026-11-21 22:02 · analyst · info · H-0014 · Decision D-000028: H-0014 öldürüldü: yeterli örneklemle üç varyant iki bölgede zararda (RC-0049..0051). İleri aday guclu_16 maliyet öncesinde de kaybetti, doğrulamada iki kontrolden kötü; saate özgülük yok.
- 2026-11-21 22:02 · analyst · status_change · H-0014 · gate_failed -> killed: Spec'te önceden yazılı ölçüt gerçekleşti: yeterli örneklemle (araştırma 152, doğrulama 80 giriş) ileri aday guclu_16 kapıdan kaldı (RC-0049: araştırma Sharpe -0,95, doğrulama -3,10) ve zarar maliyet öncesinde de var (giriş başına nominal -4/-25 bps, maliyet 14); doğrulamada iki kontrolden de kötü, 08:00 plasebosu iki bölgede aynı zararı verdi: Gate ayar saatine özgü geri dönüş yok, güçlü akış sürüyor.
- 2026-11-21 22:02 · analyst · info · - · Lesson L-0040 (active): H-0014 kontrolleri, giriş başına net (özkaynak bps, arş./doğ.): guclu_16 -6/-14, zayif_16 -8/-4, guclu_08 -9/-9. Aday doğrulamada en kötü; 08:00 plasebosu iki bölgede aynı zararda: Gate saatine özgülük yok. Büyüklüğü ölçülemeyen başka borsa akışına dayanan olayı kaydetme.
- 2026-11-21 22:02 · analyst · info · - · Lesson L-0039 (active): H-0014 (Gate DOGE kaldıraç ayarı 16:00 sonrası, günlük hareket yönündeki güçlü taker akışını 2 saat ters al): guclu_16 net -%8,9/-%10,3 (152/80 giriş). Giriş başına maliyet öncesi -4/-25 bps nominal, maliyet 14. Akış geri dönmüyor, doğrulamada sürüyor; ters işaret araştırmada maliyeti aşmaz.
- 2026-11-21 22:00 · orchestrator · cycle_start · H-0014 · analyst_review

## Açık sorular

Yok.

## Uyarılar

- Son 24 saatte 1 döngü yarıda kesildi (çökme, kapanma ya da elle durdurma)
