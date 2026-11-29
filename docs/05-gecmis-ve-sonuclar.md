# 5. Geçmiş ve sonuçlar

## Kronoloji

| Tarih | Ne yapıldı |
|---|---|
| 2026-11-15 | Otonom algoritmik trade araştırma yöntemleri üzerine derin araştırma raporu (`reports/`). Tasarım kararları. |
| 2026-11-16 | **Faz 0:** sözleşmeler, dosya deposu, kapı ve durum iskeleti. **Faz 1a:** 20 sembolün veri katmanı. **Faz 1b:** backtest harness'i ve sızıntı denetimi. **Faz 2:** orkestratör, ajan rolleri, görev metinleri, brifingler. Veri kalite raporu. İlk hipotez (H-0001). |
| 2026-11-18 | İki bağımsız incelemeden sonra roller sıkılaştırıldı. Fonlama her backtest'e eklendi. Analiste web araması verildi. |
| 2026-11-19 | Bar önbelleği (barlar bir kez kurulup süreçler arasında paylaşılır). Ölen adımlardan anında kurtarma. Analistin yalnızca fikir ve kayıt yazması kuralı. |
| 2026-11-20 – 21 | Yeni hipotez taslağının Codex'e yazdırılması (Claude kotası tasarrufu). Ajan çalıştırmalarının token maliyeti düşürüldü. Analist özeti 2.000 kelimeye çıkarıldı. H-0006 – H-0016 bu günlerde denendi. |
| 2026-11-22 | **Altyapı aşaması 1:** brifing bütçesi, sahipsiz dersler, 60/100/200 tur ölçek testi, elle tur başlatma. **Aşama 2:** ikinci sınav, demoya hazır çıktısı, kilit sertleştirme, uçtan uca prova. **Aşama 3:** araştırma ön elemesi, ön elemede kalan fikre kısa inceleme, aile rotasyonu. |
| 2026-11-23 | Hyblock veri katmanı ve arşivin ilk 7 tablosunun ham içe aktarımı. Sahibin Hyblock yönergesi. Turların gizli konsolda çalışması. Proje, veri ve kilitli verinin H: SSD'ye taşınması. Ders hafızası derlemesi (her 10 turda). H-0018 – H-0026 bu gün denendi. |
| 2026-11-24 | İki bağımsız araştırma raporu (Codex astra, Gemini carbon): fikirler neden başarısız, neler denenmeli. Önerilerin Fable ile önem sıralaması. |
| 2026-11-26 | Fonlama sınırı düzeltmesi ve sonuç kartına bağımsız dönem ve yoğunlaşma ölçüleri. Hyblock yönergesi netleşti. 13 yeni Hyblock veri seti (hacim/CVD, emir defteri, fonlama/konumlanma) içe aktarıldı ve doğrulandı. Gemini ile keşif denemesi. |
| 2026-11-27 | Yönerge 20 Hyblock veri setinin tamamını listeliyor. |
| 2026-11-29 | `docs/` belgeleri yazıldı. Bağımsız denetim öncesi bütün dosyalar eşlendi: JSON şemaları yeniden üretildi, `STATUS.md` durum satırı gerçek çalışma durumunu gösterir oldu, kapsama tablosu tüm veri girdilerini sayar oldu, `EKSIKLER.md` açık maddelerle güncellendi. |

## Sayılarla durum (2026-11-29)

| Gösterge | Değer |
|---|---|
| Hipotez | 26 (24 öldürüldü, 2 ikinci sınavda reddedildi) |
| Deneme (backtest koşusu) | 161 |
| Sonuç kartı (kol) | 95 |
| Doğrulama dönemine giren kol | 64 |
| Doğrulama Sharpe'ından kalan kol | 62 |
| Kapıyı geçen | 2 (H-0003 RC-0016, H-0013 RC-0046) |
| İkinci sınavı geçen (demoya hazır) | 0 |
| Revizyon yapılan hipotez | 0 (her hipotez ilk sürümünde öldü) |
| Aktif ders | 56 |

Doğrulamaya giren 64 kolun 62'si doğrulama Sharpe ölçütünden kaldı; yalnızca bir kol tek bir ölçütten kaldı, o da
doğrulama Sharpe'ıydı. Yani gecikme, en iyi ay ya da işlem sayısı ölçütleri tek başına hiçbir fikri öldürmedi.
Kapıyı gevşetmek ölü fikirleri kurtarmazdı.

## Kapıyı geçen iki aday

| | H-0003 (RC-0016) | H-0013 (RC-0046) |
|---|---|---|
| Fikir | Perp fiyatı mark fiyatının altında kapanınca (zorunlu satış izi) sembolü long, evren sepetini short tut | Cardano ödül dağıtımından sonra satış baskısı güçlenince ADA'yı ETH'ye karşı sat |
| Doğrulama Sharpe | 1,30 | 2,09 |
| Doğrulama net getiri | %8,4 | %5,7 |
| En büyük düşüş | %7,0 | %5,2 |
| Bağımsız dönem (yaklaşık) | 21 | 29 |
| Kârın en iyi aydan gelen payı* | ~%62 | ~%56 |
| Sonuç | İkinci sınavda reddedildi | İkinci sınavda reddedildi |

\* Sonuç kartındaki doğrulama net getirisi ile "en iyi ay hariç" getirisinden bileşik olarak hesaplandı.

İki adayın ortak özelliği az sayıda bağımsız dönem ve kârın tek aya yoğunlaşmasıydı. H-0003, dört parametre
kombinasyonunun en iyisiydi (`p04`), yani seçim şansı da payına düştü.

## Denenen fikirler

| Kimlik | Aile | Fikir (kısa) | Sonuç |
|---|---|---|---|
| H-0001 | positioning | Perakende hesap kalabalığına karşı kesitsel long/short | Araştırmada Sharpe 1,0–1,8, doğrulamada −1,0/−1,9: tersine döndü |
| H-0002 | liquidation | Piyasa geneli satış dalgası sonrası toparlanma | Doğrulamada maliyet öncesi de zarar |
| H-0003 | basis | Mark altı kapanışta sembol long, sepet short | Kapıyı geçti, ikinci sınavda reddedildi |
| H-0004 | positioning | Kaybeden taraftaki hesapların kapanışı sonrası | Doğrulama Sharpe en çok 0,10 |
| H-0005 | order_flow | Yoğun satışa rağmen fiyatı koruyan sözleşme | Olay ölçülemeyecek kadar nadir |
| H-0006 | volatility | Likidite riski primi | Örneklem yeterli, araştırmada net −%1,4 |
| H-0007 | pairs | En likit sözleşmeden takipçilere fiyat aktarımı | Doğrulama Sharpe −1,03 / −0,46 |
| H-0008 | seasonality | Dünkü hareketten sonra eski kaybedenleri al | İki dönemde de zarar |
| H-0009 | open_interest | BTC'de OI artarken fonlama değişimi yönünde devam | Kapıdan kaldı |
| H-0010 | basis | Mark altı kapanışın 5 dakikalık tekrarı | Kapıdan kaldı |
| H-0011 | event | BTC opsiyon cuma vadesi sonrası geri dönüş | Kapıdan kaldı |
| H-0012 | trend | BTC ve XRP trendinde karşı taraf zarardayken ağırlık artır | Kapıdan kaldı |
| H-0013 | event | Cardano ödül dağıtımı sonrası ADA/ETH | Kapıyı geçti, ikinci sınavda reddedildi |
| H-0014 | mean_reversion | Kaldıraç ayarı sonrası DOGE taker akışını tersine işle | Kapıdan kaldı |
| H-0015 | order_flow | Fonlama tahsilatı sonrası ENA/TAO satışının devamı | Kapıdan kaldı |
| H-0016 | event | Lido çekim penceresinde ETH/BTC | Örneklem yetersiz |
| H-0017 | liquidation | BTC–ETH'de long tasfiyesi yoğunlaşan tarafın toparlanması | Araştırma ön elemesinde kaldı |
| H-0018 | pairs | Ortak zorunlu satıştan sonra alt tasfiye bandı payı | Ön elemede kaldı |
| H-0019 | positioning | Yakın tasfiye seviyelerindeki alım-satım farkı | Ön elemede kaldı; dört kol aynı işlemleri yaptı |
| H-0020 | open_interest | Binance coin ve USDT teminatlı sözleşmeler arası OI kayması | Ön elemede kaldı |
| H-0021 | liquidation | Bybit'te tasfiyede OI korunursa Binance'te zorunlu akış | Ön elemede kaldı; yön doğru ama kazanç ~9 bps |
| H-0022 | breakout | Kırılma yönündeki tasfiye bandı güçlenince devam | Ön elemede kaldı |
| H-0023 | pairs | Kaldıraç boşalırken ETH'yi BTC'ye karşı sat | Aday kontrol kollarının gerisinde |
| H-0024 | seasonality | Deribit uzlaşmasından sonra korumanın yeniden kurulması | Ön elemede kaldı; kazanç ~+1 bps |
| H-0025 | mean_reversion | Fiyat giriş maliyetine dönünce çıkış baskısı | Ön elemede kaldı; plasebo `fiyat` kolu adaydan iyiydi |
| H-0026 | liquidation | OKX'te başlayan tasfiyenin Binance'te gecikmeli kısmı | Örneklem yetersiz (18/20/29 giriş) |

Ayrıntılı ölüm nedenleri `state/graveyard.jsonl`, dersler `state/lessons.jsonl` içindedir.

H-0017 – H-0026 arası on fikir Hyblock yönergesiyle, yalnızca BTC ve ETH üzerinde kuruldu ve hepsi öldü. Ölçülen
maliyet öncesi kazançları kabaca −67 ile +9 bps arasındaydı; tek bacakta 14, çiftte 28 bps maliyetin altında.

## Kota tüketimi (5 turluk ölçüm, 2026-11-23)

Sahibi yalnızca 5 saatlik ve haftalık kota yüzdeleriyle ilgileniyor. H-0022 – H-0026 turlarında bir turun etkisi:

| Kaynak | 5 saatlik kota | Haftalık kota |
|---|---|---|
| Claude (tüm modeller) | +12 ile +29 puan | +0 ile +2 puan |
| Claude Fable (haftalık) | — | +1 ile +3 puan |
| Codex taslak hesabı | +20 ile +27 puan | +3 ile +4 puan |

Gemini ile yapılan tek bir keşif sayımı (2026-11-26) Gemini kotasının 5 saatlikte %9'unu, haftalıkta %4'ünü kullandı.
