# Araştırma özeti

Son güncelleme: 2026-11-22 (analist, D-000032)

## Şu anki yön

**H-0013 ileri test adayı (`forward_test`, D-000026).** RC-0046, spec v1, `kurulum=odul_yuksek`: Cardano'nun beş günlük ödül dağıtımından (21:44:51 UTC) sonraki bir saatte ADA'nın net taker satışı, önceki saate ve ETH'ye göre, son 19 ödül gününün medyanını aşarsa bir bar bekleyip ADA kısa / ETH uzun, 24 saat (15m, taraf başına 0,25). Araştırma Sharpe 1,26, doğrulama 2,09 (+%5,7, düşüş %2,8), en iyi ay hariç +%2,4; 1 bar gecikme kârın %90'ını korudu (L-0037, L-0038). İleri Sharpe beklentisi merkez 0,4 (-1,2..1,7): kalıbın iki yeni uygulaması kaldı.

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m). Araştırma Sharpe 0,97, doğrulama 1,30 (+%8,4), en iyi ay hariç +%3,0. H-0010 sonucundan sonra ileri Sharpe beklentisi merkez 0,3 (-1,2..1,3).

**H-0016 öldürüldü (D-000032).** Lido'nun öğle raporundan sonra ETH'nin BTC'yi aşan taker satışını 20 saat izlemek: doğrulamada üç kolda 8/9/2 giriş (ölçüt 20), araştırmada 58/74/60 girişle aday maliyet öncesi ~-41 bps, zayıf satış kolu +32, iki saat kaydırılmış kol -37 (L-0043, L-0044). Doz-tepki ters, saate özgülük yok. **Günlük, rutin, büyüklüğü Binance verisinde görülmeyen zincir olayları kapandı** (H-0015 ile birlikte: rutin tahsilat ve rutin teslim).

Taker akışı için elde kalan: kısa ufukta geri dönmüyor (L-0006, L-0020, L-0039), olaysız ya da küçük olaylı devam maliyeti aşmıyor (L-0014, L-0041), ETH/BTC'de güçlü göreli satış 20 saatte devam etmiyor (L-0043). **Akışı tersine alan kurulum ve bir saatten kısa tutmalı korunmalı akış kurulumu kaydedilmez.**

H-0013 kalıbı: sıklığı takvimden bilinen, kendi büyüklüğü maliyeti aşabilecek bir olay + olay anında Binance verisinde en az bir saat ölçülen akış + baştan konan doz-tepki ve plasebo + gecikmeli giriş + günlük tutma. Biçim tek başına yetmiyor (H-0014: olay başka borsada; H-0015: olay küçük, ufuk kısa; H-0016: olay günlük ve rutin, satılan miktar bilinmiyor). H-0013'te olay seyrek (beş günde bir), sembole özgü ve arzı doğrudan artıran bir dağıtımdı.

Trend ailesi kapalı (L-0035, L-0036): ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla açılır. Mark altı iz ailesi Hyblock tasfiye verisine kadar kapalı (H-0010, D-000020).

Yeni fikrin ön koşulları:

1. Olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da takvim; L-0021); doğrulamada en az ~20 bağımsız dönem. Sıralamanın üstüne mutlak eşikli filtre konmaz (L-0044): H-0016'da doğrulama sıklığı beklenenin üçte birine indi.
2. Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005).
3. Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024). Kayıt yasağı değil, sıralama ölçütü; karara merkez Sharpe ve geçme olasılığı açık yazılır.
4. Kilit büyüklük yerel bir sonuca ya da olay anında Binance verisinde ölçülen bir niceliğe dayanmalı; doğrulanmamış dış kaynaklı kayıtlar (H-0008, H-0009, H-0012, H-0014) araştırmada bile öngörülen işareti vermedi. Böyle kayıtta araştırma Sharpe merkezi 0 alınır; yerel dersle çelişen kaynak sayılmaz (L-0028, L-0030, L-0040).
5. Tutma ufku maliyeti küçültmeli: korunmalı çiftte 28 bps, tutma süresindeki çift oynaklığının ~0,15 katını aşmamalı (L-0042). Bu koşul giriş filtresiyle değil, ufuk ve çift seçimiyle sağlanır (L-0044). Tahminin alt sınırı kenar sıfır aritmetiğinden değil, maliyet kadar negatif kenardan kurulur (H-0016: araştırma Sharpe -2,0).

H-0006..H-0016 arasındaki on bir düşük olasılıklı testin onu kaldı, biri (H-0013) geçti.

## Açık şüpheler

**H-0013 (insan için):**

1. Bağımsız bahis az: 29 doğrulama dönemi, t ~1,9, deflated Sharpe 0,30; 46 denemeden sonraki geçiş şans payı taşır.
2. Ödüle özgülük araştırmada ayrışmadı: 48 saat kaydırılmış plasebo araştırmada giriş başına +10 bps net (aday +15), doğrulamada -5 (aday +19). Doz-tepki iki bölgede tutarlı. Etki ödül satışı değil, ADA'ya özgü akşam satış akışının devamı olabilir.
3. Tek çift: ADA'nın ETH'ye göre dönem boyu seyri sonucu taşıyabilir; `odul_dusuk` aynı pozisyonla iki bölgede kaybetti, bu salt sürüklenmeyi zayıflatır ama dışlamaz.
4. Doğrulama kârının %57'si tek ayda; satılan ödül payı bilinmiyor.
5. Kalıbın iki yeni uygulaması (H-0015, H-0016) kaldı; H-0016'da aynı günlük ufukta güçlü göreli satış araştırmada devam etmedi, geri döndü. Olay ve çift farklı olduğu için H-0013'ü çürütmez, ama kalıbın genelliğine kanıt yok.

İleri test en az 20 girişle değerlendirilir (~10 günde bir giriş, ~7 ay). Yanlışlama: ilk 20 girişte maliyet sonrası getiri <= 0, ya da `iki_gun_sonra` takviminin giriş başına getirisi adayınkine eşit ya da üstünde.

**H-0003 (insan için):**

1. Tekrar testi kaldı (H-0010, L-0031, L-0032): aynı iz 5m ara kapanışlarda doğrulamada ücret öncesi de zararda; maliyeti aşan kazanç yalnız olaydan sonraki ilk barda ve sapmış fiyattan dolum varsayımına bağlı. H-0003'ün kendi 15 dk gecikme koşusu kârını korumuştu, bu yüzden aday geri çekilmedi; karar insanda.
2. Bağımsız bahis az: doğrulamada 21 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
3. Doğrulama kârının %64'ü tek ayda; sembol dökümü yok. Kardeş varyant (4 bar) en iyi ay hariç -%3,0 (L-0018).
4. Dolum: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test en az 20 dönemle değerlendirilir (~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaradı

- **H-0003 / RC-0016.** Ayırt edenler (L-0016): zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı.
- **H-0013 / RC-0046.** Ayırt edenler (L-0037, L-0038): takvimden bilinen sıklık; olay anında ölçülen, geçmiş olaylara göre sıralanan akış büyüklüğü; akışın devamı yönünde pozisyon; dolar-nötr çift; tasarımda 1 bar gecikme; maliyet öncesi kazanç maliyetin ~3-4 katı; sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü.

## Ne işe yaramadı ve neden

Ayrıntı mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- **H-0016**: Lido öğle raporu sonrası güçlü ETH satışında ETH kısa / BTC uzun, 20 saat. Araştırmada maliyet öncesi -41 bps, maliyet 28; zayıf satış kolu daha iyi, kaydırılmış kol aynı; doğrulamada 8 giriş (L-0043, L-0044).
- **H-0015**: ENA/TAO fonlama tahsilatı sonrası taker satışının 60 dk devamı. Maliyet öncesi -8/-5 bps (arş./doğ.), maliyet 28; yük sıralaması ters (L-0041, L-0042).
- **H-0014**: Gate DOGE kaldıraç ayarı sonrası güçlü taker akışını 2 saat ters al. Maliyet öncesi -4/-25 bps; 08:00 plasebosu aynı zararda (L-0039, L-0040).
- **H-0012**: BTC ve XRP 5 günlük trendi, açık pozisyon konumuna göre ağırlık. Temel trend maliyet öncesi zararda; eğimin katkısı bölgeler arasında döndü (L-0035, L-0036).
- **H-0011**: cuma opsiyon vadesinden sonra son saat hareketini ters al. Maliyet öncesi +10/-1 bps, maliyet 14; plasebo doğrulamada daha iyi (L-0033, L-0034).
- **H-0010**: mark altı iz, 5m ara kapanışlar. Kâr alınamayan ilk barda (L-0031, L-0032).
- **H-0009**: BTC'de OI artışı x fonlama değişimi yönünde 1 gün. Doz-tepki yok (L-0029, L-0030).
- **H-0008**: 24 saatlik göstergeden çıkan uç hareketi ters al. Plasebo da kaybetti (L-0027, L-0028).
- **H-0007**: işlem sayısı liderinden takipçilere günlük aktarım. Lider hareketiyle ölçeklenmedi (L-0025, L-0026).
- **H-0006**: likidite riski primi sepeti. Araştırma neti ~0 (L-0023, L-0024).
- **H-0005**: satış emilimi. Bölge başına tek olay (L-0021, L-0022).
- **H-0004**: düşüş + hesap payı ve OI düşüşü. Brüt en çok maliyete eşit (L-0019, L-0020).
- **H-0002**: geniş tabanlı düşüş sonrası sepet long. Boğa örneklemi ürünü (L-0008).
- **H-0001**: hesap L/S kalabalık-karşıtı sepet. Doğrulamada işaret döndü (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007, D-000023): çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma; fonlama ödeyen short'ları izlemek; açık pozisyon konumunun günlük kesitsel sepeti.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2; maliyeti tutma ufkunun oynaklığıyla da karşılaştır (L-0042).
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi. Takvim vekili (L-0034), başka borsadaki olayın dolaylı izi (L-0040), birkaç bps'lik rutin tahsilat (L-0041) ve satılan miktarı bilinmeyen günlük rutin teslim (L-0043) de yetmedi.
- Taker akışını tersine alma (L-0039); devam yönü yalnız büyük, seyrek, takvimli bir olayla ve günlük ufukta sınanır (L-0014, L-0037, L-0041, L-0043).
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0021, L-0044); z-skoru eşiği sıklığı sabitlemez (H-0004). Sıklık tahmini varsayım zinciriyse aralığın alt ucunu her halkanın alt ucundan kur.
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010). Gecikmeli varyant kârsızsa kenar yok say (L-0032).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki ve plasebo varyantını baştan koy (L-0026, L-0038): H-0014, H-0015 ve H-0016'da sonucu tek koşuda ayırdılar.
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

Üzerine kurulmayacaklar:

- **H-0016:** oynaklık tabanını kaldırmak ya da yüzdeliğe çevirmek; işareti çevirmek (araştırmada ters yön 41 bps, maliyet 28, oran <2; doğrulamada 8 girişte işaret öbür yönde); zayıf satış kolunu aday yapmak; saati, pencereyi ya da tutma süresini değiştirmek; başka likit staking çekimine ya da günlük zincir rutinine taşımak.
- **H-0015:** tutma süresini uzatmak, işareti çevirmek, yük eşiğini ya da akış penceresini değiştirmek; başka fonlama saatine ya da sembole taşımak.
- **H-0014:** işareti çevirip akışı izlemek; eşik, saat ya da tutma süresi değiştirmek; korunma bacağı eklemek; başka kaldıraçlı ürün sembolüne taşımak.
- **H-0013:** medyan penceresini, ölçüm saatlerini ya da tutma süresini ayarlamak; korunma bacağını değiştirmek; plaseboyu ya da koşulsuz akış kuralını aday yapmak; aynı doğrulama bölgesinde ek kontrol koşmak.
- **H-0012:** eğimin işaretini çevirmek; trend penceresini, karar sıklığını ya da sembolü değiştirmek; OI'yi VWAP ile konumlayan ölçüyü yeniden kullanmak.
- **H-0011:** yön, gün, saat ya da katsayı değiştirmek; yalnız aylık vadeleri işlemek; ETH eklemek.
- **H-0010:** yalnız ilk barı almak, thr 0.008'i öne almak, dışlama penceresini kaldırmak.
- **H-0003:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.

İnsan için:

- **H-0013:** getiri dosyasından (`R-000091`, `R-000092`) en iyi 3 giriş hariç kâr ve girişlerin aylara dağılımı terfiyi sağlamlaştırır.
- **H-0003:** H-0010 sonucu ışığında adaylığı gözden geçir; getiri dosyasından (`R-000031`) en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **Soru (yanıtsız):** Hyblock gelene kadar düşük olasılıklı tek koşuluk testler sürsün mü, yoksa yeni kayıt veri ya da evren genişleyene kadar beklesin mi? On bir testin onu kaldı. Yanıt gelene kadar varsayılan: kayıt sürer.

Kayıtsız adaylar:

1. **Seyrek, sembole özgü takvimli arz olayı + ölçülen akış (H-0013 kalıbı), devam yönünde, günlük tutma:** evrendeki ETH ve BTC dışı sembollerde saati önceden bilinen kilit açılımı, dönemsel ödül, yakım ya da hazine dağıtımı. Arzın boyu günlük hacme göre anlamlı ve okunabilir bir kaynaktan bilinmeli; olay günlük rutin olmamalı (L-0043). Akış puanı olay anında en az bir saat ölçülür, giriş yalnız sıralamayla seçilir (L-0044), doz-tepki ve kaydırılmış plasebo baştan konur. Doğrulamada en az ~20 olay gerekir.
2. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak; giriş en az 1 bar gecikmeli (L-0032). Sıkışan taraf fikri (H-0012) ve mark altı iz burada yeniden ele alınır.
3. **Doğrudan gözlenen emilim:** emir defteri ya da tasfiye verisi gelirse.
4. **Binance'in kendi takvimli olayları:** fonlama aralığı değişimi, fonlama sınırı, kaldıraç/teminat kademesi değişikliği; yapısal ve yerel ama bu 20 sembolde nadir, sıklık önce duyurulardan sayılmalı. Rutin fonlama ödemesi bu sınıfa girmez (H-0015).
5. **Diğer aileler** (volatility, günlük ufuklu pairs): yalnız büyük kenarlı, sıklığı kuruluşta belli yapısal bir olay bulunursa.
6. **Evren genişlerse:** likidite riski primi, gösterge çıkışı etkisi ve sektör momentumu yeni hipotez olarak sınanabilir. Opsiyon açık pozisyonu verisi gelirse vade etkisi de.
