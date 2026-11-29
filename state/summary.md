# Araştırma özeti

Son güncelleme: 2026-11-23 (analist, H-0026 öldürüldü, D-000053); 2026-11-29 geliştirme notları: yeni veri ve araçlar

## Şu anki yön

**Sınavda fikir yok; sıradaki iş yeni kayıt.** İnsan yönergesi sürüyor: yeni kayıt Hyblock verilerinden en az birini kullanır; yanına başka veri eklenebilir, Hyblock tablolarının hepsi gerekmez (veri yalnız BTCUSDT ve ETHUSDT'de, 2023-11-22'den itibaren).

**2026-11-26'da gelenler (henüz hiçbir kayıtta kullanılmadı):** 13 yeni Hyblock seti: hacim ve CVD (`hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta`, spot borsaları dahil), emir defteri (`hb_bid_ask*`, `hb_best_bid_ask`), borsalar arası fonlama (`hb_funding_rate`), konumlanma (`hb_global_accounts`, `hb_top_trader_*`, `hb_whale_retail_delta`). Sonuç tablosunda artık giriş barı, bağımsız dönem, fiyat kazancı ve en iyi ay/sembol payı var. Bar açılışındaki fonlamayı işlemden önceki pozisyon öder; önceki sonuçlar eski kuralla.

Hyblock ile on fikir kapandı (H-0017..H-0026; L-0045..L-0048, L-0050..L-0052, L-0054, L-0055, L-0057): sekizinde ileri aday kontrollerinden ayrışmadı ya da maliyet öncesinde kazanmadı; H-0021'de kollar öngörülen sırada dizildi ama kazanç ~9 bps ile maliyetin altında kaldı; H-0026 örneklem yetersizliğiyle kapandı (kollar 18/20/29 giriş), ölçülen kadarıyla aday en kötü koldu. Seviye ve harita setleri dört kurulumda yön bilgisi vermedi (H-0018, H-0019, H-0022, H-0025).

**H-0003 ve H-0013 ikinci sınavda reddedildi (RC-0016, RC-0046):** revizyona ve yeni öneriye kapalı. İlk sınav bulguları (L-0016, L-0037, L-0038) yalnız tasarım dersi.

Taker akışı: kısa ufukta geri dönmüyor (L-0006, L-0020, L-0039), olaysız ya da küçük olaylı devam maliyeti aşmıyor (L-0014, L-0041), ETH/BTC'de güçlü göreli satış 20 saatte devam etmiyor (L-0043). **Akışı tersine alan kurulum ve bir saatten kısa tutmalı korunmalı akış kurulumu kaydedilmez.** Trend ailesi kapalı (L-0035, L-0036): ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla açılır. Mark altı iz ailesi kapalı (H-0010; H-0003 reddedildi).

Yeni fikrin ön koşulları:

1. Olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da takvim); doğrulamada en az ~20 bağımsız dönem, kapı için 30 giriş. Sıralamanın üstüne mutlak eşikli filtre konmaz (L-0049). Sıfıra kırpılan ya da sıfırda yığılan puanda sıra bandı nominal sıklığı vermez (L-0056); sıfırları havuzdan çıkarmak da yetmez, pozitif pay bilinmiyorsa kol sıklığı bilinmez: kol kırpılmamış tek sıralamayla kurulur (L-0058).
2. Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005).
3. Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024); karara merkez Sharpe ve geçme olasılığı açık yazılır.
4. Kilit büyüklük yerel bir sonuca ya da olay anında ölçülen bir niceliğe dayanmalı; doğrulanmamış dış kaynaklı kayıtta araştırma Sharpe merkezi 0 alınır (L-0028, L-0030, L-0040).
5. Tutma ufku maliyeti küçültmeli: korunmalı çiftte 28 bps, tutma süresindeki çift oynaklığının ~0,15 katını aşmamalı (L-0042); giriş filtresiyle değil, ufuk ve çift seçimiyle (L-0049). Tahminin alt sınırı maliyet kadar negatif kenardan kurulur.
6. Hyblock: `hb_liquidation`, `hb_open_interest` ve `hb_open_interest_delta` kaydedilmiş olaydır; seviye ve harita setleri geçmişe dönük model tahminidir. Sıradaki kayıt kaydedilmiş olaya dayanır ya da seviye setini neden farklı okuduğunu mekanizmada gösterir ve canlı veride yeniden sınanır.
7. Seviye haritasından türeyen ölçü yavaş değişiyorsa günlük karar aynı işlemi tekrarlar (L-0047): sinyal düzey değil değişim ya da olay olmalı, kontrol kolu adaydan farklı işlem yapmalı.
8. Ölçüm gücü kuruluşta hesaplanır: giriş başına standart hata = tutma dönemi oynaklığı / kök(giriş). 24 saatlik tek bacak BTC'de ~100 girişle ~29 bps (L-0048); 8 saatte ~16 bps.
9. Etki aritmetiği: karekök fiyat etkisiyle tek bacakta 28 bps için öngörülebilir zorunlu akış günlük hacmin ~%1'i olmalı; 4 saatlik ufukta 28 bps ~0,23 sigma demektir. Kısa ufuklu olay fikri bu büyüklüğü mekanizmadan göstermeli.

H-0006..H-0026 arasındaki yirmi bir düşük olasılıklı testin yirmisi ilk sınavda kaldı; geçen H-0013 ikinci sınavda kaldı.

## Açık şüpheler

**H-0026 (kapandı):** ölçülemedi, çürütülmedi. Sıklığı hangi halkanın düşürdüğü (yönsüz olay, 24 eşleşme, L<=0, L<=U) kartlardan ayrılamıyor; veri eksiği değil (iki borsanın kaydı tam). Aday ücret öncesi ~-67 bps ama 18 girişle (~2 standart hata); `dusuk_doz` araştırmada +24, doğrulamada -105 bps/giriş: gürültü düzeyi bu.

**Açıklanmayan kontrol kolları:** H-0025 `fiyat` araştırmada ücret öncesi ~+37 bps (~2,3 standart hata), doğrulamada ~+7 bps: tutmadı. H-0024 `sahte16` ücret öncesi ~-22 bps (~2 standart hata): 16.00 sonrasında ters alınan hareket sürdü. H-0023'te dört kol araştırmada birlikte kazandı, doğrulamada birlikte kaybetti; ortak bileşen (olası: ETH/BTC oranının birkaç günlük momentumu) ayrıştırılmadı. H-0021'de sıra tuttu ama fark ~1 standart hata, kazanç tek aydan. Hyblock açık pozisyon serilerinin birimi (USD mi coin mi) doğrulanmadı.

**Genel:** ilk sınavı geçen iki aday da (21 ve 29 doğrulama dönemi, deflated Sharpe ~0,3) ikinci sınavda kaldı. Az bağımsız dönemle geçen sonuçta terfi kararına dönem sayısı ve t değeri yazılır (L-0017). İkinci sınav reddi ders kaydı değil; L-0016 ve L-0037 bu yüzden emekli edilmedi.

## Ne işe yaradı

Kilitli veride tutan sonuç yok. İlk sınavı geçenlerin ortak tasarım özellikleri (L-0016, L-0037, L-0038): zorunlu ya da takvimli akışı ayıran yapısal ölçü, dolar-nötr kurulum, 1 bar gecikme, sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü, maliyet öncesi kazanç maliyetin ~3-5 katı.

## Ne işe yaramadı ve neden

Sayılar mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- H-0026: OKX BTC teminatlı sözleşmede 2 saatlik net tasfiye yönünde BTCUSDT'de 8 saat, Binance'in geç katıldığı olaylar; örneklem yetersiz, üç kolun havuzu ücret öncesi ~-17 bps (L-0057, L-0058).
- H-0025: BTC 4 saatlik hareketi tahmini giriş maliyetine dönen kümeyi geçince ters 8 saat; ücret öncesi ~+0,5 bps (L-0055, L-0056).
- H-0024: Deribit 08.00 uzlaşması + karşı taraftaki büyük Binance tasfiyesi, harekete ters 4 saat; ücret öncesi ~+1 bps (L-0054).
- H-0023: dört borsa açık pozisyon değişiminin fiyat artığıyla beta-nötr ETH–BTC (L-0052, L-0053).
- H-0022: BTC 15m kırılması + ileri harita bandı payının artışı, 4 saat (L-0051).
- H-0021: Bybit tasfiyesi + açık pozisyon korunması, 4 saat; sıra doğru, ücret öncesi ~9 bps (L-0050).
- H-0017..H-0020: tasfiye yoğunluğu, harita payı, seviye tutarı farkı, teminat türü kayması (L-0045..L-0048).
- H-0014..H-0016: Gate kaldıraç ayarı, fonlama tahsilatı ve Lido raporu sonrası taker akışı (L-0039..L-0043, L-0049).
- H-0003, H-0013: ilk sınavı geçti, ikinci sınavda reddedildi (L-0016..L-0018, L-0037, L-0038).
- H-0012: BTC ve XRP 5 günlük trendi + açık pozisyon konumu (L-0035, L-0036). H-0011: cuma opsiyon vadesi sonrası geri dönüş (L-0033, L-0034). H-0010: mark altı iz, 5m ara kapanışlar (L-0031, L-0032).
- H-0009: BTC'de OI artışı x fonlama değişimi (L-0029, L-0030). H-0008: 24 saatlik göstergeden çıkan uç hareketi ters al (L-0027, L-0028). H-0007: işlem sayısı liderinden takipçilere aktarım (L-0025, L-0026). H-0006: likidite riski primi sepeti (L-0023, L-0024).
- H-0005: satış emilimi; bölge başına tek olay (L-0049, L-0022). H-0004: düşüş + hesap payı ve OI düşüşü (L-0019, L-0020). H-0002: geniş tabanlı düşüş sonrası sepet long (L-0007..L-0009). H-0001: hesap L/S kalabalık-karşıtı sepet (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması (L-0005); sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007, D-000023, D-000046): çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma; fonlama ödeyen short'ları izlemek; açık pozisyon konumunun günlük kesitsel sepeti; BTC–ETH'de ortak tasfiye duyarlılığının risk primi.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2; maliyeti tutma ufkunun oynaklığıyla da karşılaştır (L-0042). Sıralama sepetinde maliyet = brüt maruziyet x günlük devir x 7 bps; tampon bandı devri düşürür (L-0002).
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi. Takvim vekili (L-0034), başka borsadaki olayın dolaylı izi (L-0040), birkaç bps'lik rutin tahsilat (L-0041) ve satılan miktarı bilinmeyen günlük rutin teslim (L-0043) de yetmedi. Sınanan Hyblock ölçüleri de yönü ayırmadı (yukarıdaki liste; L-0045, L-0046, L-0047, L-0048, L-0051, L-0054, L-0055; L-0057 zayıf kanıt). Tasfiye sırasında açık pozisyon korunması sırayı verdi ama kazanç maliyetin altında kaldı (L-0050): doğru sıra tek başına kenar değildir.
- Taker akışını tersine alma (L-0039); devam yönü yalnız büyük, seyrek, takvimli bir olayla ve günlük ufukta sınanır (L-0014, L-0037, L-0041, L-0043).
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0049); z-skoru eşiği (H-0004), sıfırda yığılan puanın sıra bandı (L-0056) ve pozitif payı ölçülmemiş kırpılmış puan (L-0058) sıklığı sabitlemez. Sıklık tahmini varsayım zinciriyse alt ucu her halkanın alt ucundan kur; ölçülmemiş halka ikiyi geçiyorsa kolu yeniden tasarla.
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010). Gecikmeli varyant kârsızsa kenar yok say (L-0032).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki ve plasebo varyantını baştan koy (L-0026, L-0038).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

Üzerine kurulmayacaklar (ortak yasak: işareti çevirmek, kontrol kolunu aday yapmak, ETH'ye ya da başka borsaya, saate, vadeye taşımak, ayna taraf ya da korunma eklemek, eşik, pencere ya da tutma süresi ayarlamak; ters yönlerin hepsi maliyetin iki katının altında). Yasak aynı fikrin yinelenmesidir; adı geçen veri setleri başka mekanizmayla açıktır. Fikre özgü ekler:

- **H-0026:** aynı "kaynak borsada başladı, Binance geç katıldı" ayrımını yeni puanla ya da Bybit/Deribit kaynağıyla yeniden kaydetmek.
- **H-0025:** `creation_ts` anından tahmin edilen giriş maliyetini Bybit kümeleriyle ya da başka ufukta yeniden kullanmak.
- **H-0024:** aynı hareket × karşı taraf büyük tasfiye puanı.
- **H-0023:** aynı fiyat artığını tek bacak BTC ya da ETH yönünde kullanmak.
- **H-0022:** harita bandı payını ya da değişimini kırılmanın devam koşulu yapmak.
- **H-0021:** aynı tasfiye başına açık pozisyon değişimi ölçüsünü OKX ya da Deribit ile kurmak.
- **H-0020:** kararı günlük yapmak; yalnız COIN-M değişimini kullanmak.
- **H-0019:** yalnız işaret değişim günlerini işlemek; aynı kısa eksi uzun farkını `hb_liquidation_heatmap` ya da `hb_liq_levels_size` ile kurmak.
- **H-0017, H-0018:** tasfiye/hacim ölçüsünü ya da harita payını BTC–ETH bacak seçiminde kullanmak (L-0010).
- **H-0010..H-0016:** başka zincir rutinine taşımak; H-0012'nin OI'yi VWAP ile konumlayan ölçüsünü yeniden kullanmak.

İnsan için:

- İkinci sınav sonuçlarının hangi ölçütte kaldığı analiste gösterilmiyor; yalnız ret bilgisi var.
- Hyblock ile on fikir art arda ilk sınavda kapandı; BTC/ETH tek bacakta 14 bps maliyeti aşan bir Hyblock ölçüsü henüz bulunmadı. Yönerge sürdükçe kalan adaylar aşağıdaki ilk üç madde ve 2026-11-26'da gelen setlerle sınırlı.

Kayıtsız adaylar (ilk üçü Hyblock verisi kullanır; BTCUSDT ve/veya ETHUSDT):

1. **Borsalar arası açık pozisyon (`hb_open_interest`, `hb_open_interest_delta`):** açık pozisyonun Binance dışı bir borsada ötekilere göre ani boşalması ya da birikmesi, olay başına, sıklık kırpılmamış sıralamayla. Kullanılmayan kayıtlar: `hb_open_interest_delta`'nın Bybit ve Binance COIN-M dışındaki borsaları, `hb_open_interest`'in OKX çeyreklik ve geç başlayan borsaları. H-0009 ve H-0012'nin ölçüsü kullanılmaz; mekanizma kimin zorunlu işlem yaptığını söylemeli. Teminat türü kayması (L-0048) ve borsalar toplamı kaldıraç akışı (L-0052, L-0053) kapandı.
2. **Gerçekleşmiş tasfiyenin başka kullanımı (`hb_liquidation`):** Binance'in 100 bin USD üstü dilimleri geri dönüşü ayırmadı (L-0054), OKX tasfiye yönü 8 saatte sürmedi (L-0057); Deribit ve Hyperliquid kayıtları kullanılmadı. Hedef BTC–ETH göreli toparlanması olamaz (L-0045, L-0046); 4 saatlik devam ~9 bps (L-0050), 4 saatlik dönüş ~+1 bps. Yeni kayıt ön koşul 9'daki büyüklüğü mekanizmadan gösterir ve borsalar arası gecikme varsayımına dayanmaz.
3. **Seviye ve harita setlerinin düzey dışı kullanımı:** dakikalık `hb_liq_levels_count` ve `hb_liq_levels_size` hiç kullanılmadı; serideki sıçrama açık, ama Hyblock belgesi seriyi yalnız "son görüntüye dayalı göreli güç" diye tanımlıyor, mekanizma yazılamadı (D-000046). Düzey farkı (L-0047), kırılma koşulu (L-0051) ve giriş maliyeti geçişi (L-0055) kapandı.
4. **Hyblock dışı adaylar (yönerge kalkana dek kayıt dışı):** kaldıraçlı BTC/ETH borsa yatırım fonlarının ABD kapanışındaki zorunlu yeniden dengelemesi (akış = fon büyüklüğü × kaldıraç × (kaldıraç−1) × günün getirisi; yönü ve büyüklüğü kapanıştan önce bilinir, hacmin ~%1'ine ulaşabilir; fon büyüklüğü verisi gerekir); seyrek, sembole özgü takvimli arz olayı + ölçülen akış (L-0043, L-0049); Binance'in fonlama aralığı ya da kaldıraç kademesi değişimi (rutin fonlama ödemesi değil, H-0015).
5. **Evren ya da veri genişlerse:** likidite riski primi, gösterge çıkışı etkisi, sektör momentumu; opsiyon açık pozisyonu gelirse vade etkisi; emir defteri geldi (2026-11-26, BTC/ETH): doğrudan gözlenen emilim artık sınanabilir.
