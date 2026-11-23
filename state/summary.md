# Araştırma özeti

Son güncelleme: 2026-11-23 (analist, D-000040)

## Şu anki yön

**Açık hipotez yok; sıradaki iş yeni kayıt.** H-0020 (BTC'de COIN-M ile USD-M arasındaki zıt açık pozisyon kayması yönünde 24 saat) araştırmada kaldı ve öldürüldü (D-000040, L-0048). İnsan yönergesi sürüyor: yeni kayıt Hyblock verilerinden en az birini kullanır.

Hyblock ile kapananlar: gerçekleşmiş tasfiye yoğunluğuyla BTC–ETH toparlanması (H-0017, L-0045), harita payıyla BTC–ETH bacak seçimi (H-0018, L-0046), seviye tutarı farkıyla BTC yönü (H-0019, L-0047), teminat türü kaymasıyla BTC yönü (H-0020, L-0048). Dördünde de ileri aday maliyet öncesinde kazanmadı. Hiç kullanılmayan setler: `hb_open_interest`, `hb_open_interest_delta`'nın Binance COIN-M dışındaki borsaları, `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_heatmap`, `hb_liquidation`'ın Binance dışı borsaları ve büyüklük dilimleri.

**H-0003 ve H-0013 ikinci sınavda reddedildi (RC-0016, RC-0046):** revizyona ve yeni öneriye kapalı. İlk sınav bulguları (L-0016, L-0037, L-0038) yalnız tasarım dersi, kenar kanıtı değil.

Taker akışı: kısa ufukta geri dönmüyor (L-0006, L-0020, L-0039), olaysız ya da küçük olaylı devam maliyeti aşmıyor (L-0014, L-0041), ETH/BTC'de güçlü göreli satış 20 saatte devam etmiyor (L-0043). **Akışı tersine alan kurulum ve bir saatten kısa tutmalı korunmalı akış kurulumu kaydedilmez.** Trend ailesi kapalı (L-0035, L-0036): ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla açılır. Mark altı iz ailesi kapalı (H-0010; H-0003 reddedildi).

Yeni fikrin ön koşulları:

1. Olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da takvim; L-0021); doğrulamada en az ~20 bağımsız dönem. Sıralamanın üstüne mutlak eşikli filtre konmaz (L-0044).
2. Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005).
3. Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024); karara merkez Sharpe ve geçme olasılığı açık yazılır.
4. Kilit büyüklük yerel bir sonuca ya da olay anında ölçülen bir niceliğe dayanmalı; doğrulanmamış dış kaynaklı kayıtlar öngörülen işareti vermedi. Böyle kayıtta araştırma Sharpe merkezi 0 alınır (L-0028, L-0030, L-0040).
5. Tutma ufku maliyeti küçültmeli: korunmalı çiftte 28 bps, tutma süresindeki çift oynaklığının ~0,15 katını aşmamalı (L-0042); giriş filtresiyle değil, ufuk ve çift seçimiyle (L-0044). Tahminin alt sınırı maliyet kadar negatif kenardan kurulur (H-0019: maliyet öncesi ~0 kenar araştırma Sharpe -1,5 verdi).
6. Hyblock: `hb_liquidation`, `hb_open_interest` ve `hb_open_interest_delta` kaydedilmiş olaydır; seviye ve harita setleri (`hb_liq_levels_*`, `hb_liquidation_levels`, `hb_liquidation_heatmap`) geçmişe dönük model tahminidir, onlara dayanan kayıt bunu mekanizmada söyler ve canlı veride yeniden sınanır. Veri yalnız BTCUSDT ve ETHUSDT'de, 2023-11-22'den itibaren.
7. Seviye haritasından türeyen ölçü yavaş değişiyorsa günlük karar aynı işlemi tekrarlar (L-0047): sinyal düzey değil değişim ya da olay olmalı, kontrol kolu adaydan farklı işlem yapacak biçimde kurulmalı.
8. Ölçüm gücü kuruluşta hesaplanır: giriş başına standart hata = tutma dönemi oynaklığı / kök(giriş). 24 saatlik tek bacak BTC'de ~100 girişle ~29 bps (L-0048); 28 bps'lik kenarı ayırmak için birkaç yüz bağımsız giriş ya da korunmayla düşürülmüş oynaklık gerekir.

H-0006..H-0020 arasındaki on beş düşük olasılıklı testin on dördü ilk sınavda kaldı; geçen H-0013 ikinci sınavda kaldı.

## Açık şüpheler

**H-0020 (kapandı):** giriş başına standart hata ~29 bps nominal (98 giriş): sonuç 28 bps'lik kenarı dışlamaz, yalnız gösteremedi; kapanış yazılı ölçütten. `guclu` (-1 bps) `fiyat_yonu` kolundan (-12) ayrıştı, yani trend tekrarı değil. `hb_open_interest_delta` biriminin USD olduğu ve iki defterdeki zıt değişimin aynı masaya ait olduğu doğrulanmadı.

**H-0019 (kapandı):** standart hata ~8 bps nominal (194 giriş); 28 bps'i açıkça dışlar. `guclu`, `onceki_yon` ve `esit_boy` neredeyse aynı işlemi yaptı: kontroller yalnız işaretin kalıcı olduğunu gösterdi.

**Genel:** ilk sınavı geçen iki aday da (21 ve 29 doğrulama dönemi, deflated Sharpe ~0,3) ikinci sınavda kaldı. Az bağımsız dönemle geçen sonuçta terfi kararına dönem sayısı ve t değeri açık yazılır (L-0017).

## Ne işe yaradı

Kilitli veride tutan sonuç yok. İlk sınavı geçenlerin ortak tasarım özellikleri (L-0016, L-0037, L-0038): zorunlu ya da takvimli akışı ayıran yapısal ölçü, dolar-nötr kurulum, tasarımda 1 bar gecikme, sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü, maliyet öncesi kazanç maliyetin ~3-5 katı.

## Ne işe yaramadı ve neden

Ayrıntı mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- **H-0020**: BTC'de COIN-M/USD-M zıt açık pozisyon değişimi üst üçte birdeyse kayma yönünde 24 saat. Araştırmada maliyet öncesi -1 bps, orta +7, ertesi gün +5, yalnız COIN-M +5, fiyat yönü -12; maliyet 14, standart hata ~29 (L-0048).
- **H-0019**: BTC'de kısa eksi uzun tasfiye seviyesi tutarı/hacim üst üçte birdeyse o yönde 12 saat. Araştırmada maliyet öncesi -3 bps, kontroller -5/-3/-3; maliyet 14 (L-0047).
- **H-0018**: BTC–ETH ortak uzun tasfiyesinden sonra haritada alt bant payı yüksek bacağı sat, 48 saat. Maliyet öncesi -13 bps, kontroller +7/+12; maliyet 28 (L-0046).
- **H-0017**: BTC–ETH göreli kaybedeninde uzun tasfiye yoğunsa kaybedeni al, 24 saat. Maliyet öncesi -55 bps, kontroller +3/-21; maliyet 28 (L-0045).
- **H-0016**: Lido öğle raporu sonrası güçlü ETH satışında ETH kısa / BTC uzun, 20 saat. Maliyet öncesi -41 bps; doz-tepki ters; doğrulamada 8 giriş (L-0043, L-0044).
- **H-0015**: ENA/TAO fonlama tahsilatı sonrası taker satışının 60 dk devamı. Maliyet öncesi -8/-5 bps, maliyet 28 (L-0041, L-0042).
- **H-0014**: Gate DOGE kaldıraç ayarı sonrası güçlü taker akışını 2 saat ters al. Plasebo aynı zararda (L-0039, L-0040).
- **H-0013** (reddedildi): Cardano ödül günü ADA kısa / ETH uzun. İlk sınav Sharpe 1,26/2,09; ikinci sınavda kaldı.
- **H-0012**: BTC ve XRP 5 günlük trendi, açık pozisyon konumuna göre ağırlık (L-0035, L-0036).
- **H-0011**: cuma opsiyon vadesinden sonra son saat hareketini ters al (L-0033, L-0034).
- **H-0010**: mark altı iz, 5m ara kapanışlar; kâr alınamayan ilk barda (L-0031, L-0032).
- **H-0009**: BTC'de OI artışı x fonlama değişimi yönünde 1 gün; doz-tepki yok (L-0029, L-0030).
- **H-0008**: 24 saatlik göstergeden çıkan uç hareketi ters al; plasebo da kaybetti (L-0027, L-0028).
- **H-0007**: işlem sayısı liderinden takipçilere günlük aktarım (L-0025, L-0026).
- **H-0006**: likidite riski primi sepeti; araştırma neti ~0 (L-0023, L-0024).
- **H-0005**: satış emilimi; bölge başına tek olay (L-0021, L-0022).
- **H-0004**: düşüş + hesap payı ve OI düşüşü; brüt en çok maliyete eşit (L-0019, L-0020).
- **H-0003** (reddedildi): mark altı kapanışta sembol long, evren short. İlk sınav Sharpe 0,97/1,30; ikinci sınavda kaldı.
- **H-0002**: geniş tabanlı düşüş sonrası sepet long; boğa örneklemi ürünü (L-0008).
- **H-0001**: hesap L/S kalabalık-karşıtı sepet; doğrulamada işaret döndü (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması (L-0005); sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007, D-000023): çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma; fonlama ödeyen short'ları izlemek; açık pozisyon konumunun günlük kesitsel sepeti.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2; maliyeti tutma ufkunun oynaklığıyla da karşılaştır (L-0042). Sıralama sepetinde maliyet = brüt maruziyet x günlük devir x 7 bps; tampon bandı devri düşürür (L-0002).
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi. Takvim vekili (L-0034), başka borsadaki olayın dolaylı izi (L-0040), birkaç bps'lik rutin tahsilat (L-0041) ve satılan miktarı bilinmeyen günlük rutin teslim (L-0043) de yetmedi. Gerçekleşmiş tasfiye tutarı zorunlu akışı doğrudan ölçtüğü halde BTC–ETH'de toparlanmayı ayırmadı (L-0045); haritadaki alt bant payı satılacak bacağı ayırmadı (L-0046); kısa eksi uzun seviye tutarı farkı BTC'nin 12 saatlik yönünü vermedi (L-0047); COIN-M/USD-M zıt açık pozisyon kayması 24 saatlik yönünü vermedi (L-0048).
- Taker akışını tersine alma (L-0039); devam yönü yalnız büyük, seyrek, takvimli bir olayla ve günlük ufukta sınanır (L-0014, L-0037, L-0041, L-0043).
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0021, L-0044); z-skoru eşiği sıklığı sabitlemez (H-0004). Sıklık tahmini varsayım zinciriyse aralığın alt ucunu her halkanın alt ucundan kur.
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010). Gecikmeli varyant kârsızsa kenar yok say (L-0032).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki ve plasebo varyantını baştan koy (L-0026, L-0038).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

Üzerine kurulmayacaklar (her biri için ortak yasak: işareti çevirmek, kontrol kolunu aday yapmak, eşik, pencere, saat ya da tutma süresi ayarlamak; ters yönlerin hepsi maliyetin iki katının altında):

- **H-0020:** kararı günlük yapmak ya da ETH eklemek; yalnız COIN-M değişimini kullanmak; aynı zıt değişim ölçüsünü başka borsanın coin ve stable defterleriyle yeniden kurmak.
- **H-0019:** ağırlık yarı ömrünü, 60 günlük sırayı ya da hacim paydasını değiştirmek; yalnız işaret değişim günlerini işlemek; ETH'ye taşımak; aynı kısa eksi uzun farkını `hb_liquidation_heatmap` ya da `hb_liq_levels_size` ile yeniden kurmak.
- **H-0018:** bandı ya da payın paydasını değiştirmek; kısa tasfiye ve üst bantla ayna tarafı eklemek (L-0010); harita payını BTC–ETH bacak seçiminde yeniden kullanmak.
- **H-0017:** kısa tasfiyelerinin ayna yönünü eklemek; aynı tasfiye/hacim ölçüsünü başka pencere ya da eşikle BTC–ETH göreli getirisinde yeniden denemek.
- **H-0016:** oynaklık tabanını kaldırmak ya da yüzdeliğe çevirmek; başka likit staking çekimine ya da günlük zincir rutinine taşımak.
- **H-0015:** başka fonlama saatine ya da sembole taşımak.
- **H-0014:** korunma bacağı eklemek; başka kaldıraçlı ürün sembolüne taşımak.
- **H-0013, H-0003:** reddedildi; hiçbir değişiklikle yeniden önerilmez.
- **H-0012:** sembolü değiştirmek; OI'yi VWAP ile konumlayan ölçüyü yeniden kullanmak.
- **H-0011:** yalnız aylık vadeleri işlemek; ETH eklemek.
- **H-0010:** yalnız ilk barı almak, thr 0.008'i öne almak, dışlama penceresini kaldırmak.

İnsan için:

- Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- İkinci sınav sonuçlarının hangi ölçütte kaldığı analiste gösterilmiyor; yalnız ret bilgisi var.

Kayıtsız adaylar (hepsi Hyblock verisi kullanır; BTCUSDT ve/veya ETHUSDT):

1. **Borsalar arası açık pozisyon (`hb_open_interest`, `hb_open_interest_delta`):** kaydedilmiş veridir, ileriye bakma riski yok. Teminat türü kayması kapandı (L-0048). Kalan: açık pozisyonun Binance dışı bir borsada ötekilere göre ani boşalması ya da birikmesi, sıklık sıralamayla; ölçüm gücü ön koşul 8'e göre kurulur. H-0009 ve H-0012'nin ölçüsü yeniden kullanılmaz; mekanizma kimin zorunlu işlem yaptığını söylemeli.
2. **Gerçekleşmiş tasfiyenin başka kullanımı (`hb_liquidation`):** büyüklük dilimleri (tek tasfiye 1M USD üstü) ve Binance dışı borsalar kullanılmadı. Hedef BTC–ETH göreli toparlanması olamaz (L-0045, L-0046); seyrek büyük olay, gecikmeli giriş, baştan yazılı kontrol.
3. **Seviye ve harita setlerinin düzey dışı kullanımı:** `hb_liq_levels_count`/`hb_liq_levels_size` dakikalık serisindeki sıçrama (bir tarafın seviyelerinin toplu silinmesi) olay olarak; haritayı yön yerine oynaklık bilgisi olarak okumak (harness yalnız yön işler, bu yüzden ancak başka bir sinyalin koşulu olabilir). Düzey farkı kapandı (L-0047); ileriye bakma riski mekanizmada yazılır.
4. **Hyblock dışı adaylar (yönerge kalkana dek kayıt dışı):** seyrek, sembole özgü takvimli arz olayı + ölçülen akış (H-0013'ün reddi önceliği düşürdü; L-0043, L-0044); Binance'in kendi takvimli olayları (fonlama aralığı ya da kaldıraç kademesi değişimi; rutin fonlama ödemesi değil, H-0015).
5. **Evren ya da veri genişlerse:** likidite riski primi, gösterge çıkışı etkisi, sektör momentumu; opsiyon açık pozisyonu gelirse vade etkisi; emir defteri gelirse doğrudan gözlenen emilim.
