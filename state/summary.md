# Araştırma özeti

Son güncelleme: 2026-11-22 (analist, D-000027)

## Şu anki yön

**H-0013 ileri test adayı (`forward_test`, D-000026).** RC-0046, spec v1, `kurulum=odul_yuksek`: Cardano'nun beş günlük ödül dağıtımından (21:44:51 UTC) sonraki bir saatte ADA'nın net taker satışı, önceki saate ve ETH'ye göre, son 19 ödül gününün medyanını aşarsa bir bar bekleyip ADA kısa / ETH uzun, 24 saat (15m, taraf başına 0,25). Araştırma Sharpe 1,26 (+%9,9), doğrulama 2,09 (+%5,7, düşüş %2,8), en iyi ay hariç +%2,4; 1 bar gecikme kârın %90'ını korudu. Spec'in önceden yazılı üç ölçütü tuttu (L-0037, L-0038). İleri Sharpe beklentisi merkez 0,5 (-1,2..1,8).

**H-0014 ölçüm bekliyor (spec v1, D-000027, Codex taslağı).** Gate'in DOGE kaldıraçlı ürünlerinin günlük ayar saatinden (16:00 UTC) sonraki ilk 15 dakikada net taker akışı önceki 24 saatin mark hareketiyle aynı yöndeyse ve açık pozisyona oranlı puanı aynı yöndeki son 21 uygun günün medyanını aşıyorsa, bir bar bekleyip DOGEUSDT'de iki saat ters pozisyon (tek bacak, ağırlık 0,35). İleri aday `guclu_16`; kontroller aynı saatte zayıf akış (doz-tepki) ve 08:00'de güçlü akış (saat plasebosu). Araştırma Sharpe merkezi 0, geçme olasılığı ~%5: Gate emrinin büyüklüğü ve Binance'e geçen payı bilinmiyor, yerel kayıtlar (L-0006, L-0020, H-0013) akışı tersine almaya karşı eğilimli. Aday kapıyı geçse bile iki kontrolü iki bölgede giriş başına getiride aşmazsa öldürülür; 08:00 kontrolü aynı sonucu verirse açıklama Gate değil, fonlama saatindeki genel davranıştır.

H-0013'ün gösterdiği kalıp: sıklığı takvimden bilinen bir olay + olay anında ölçülen akış büyüklüğü + baştan konan doz-tepki ve plasebo kontrolü + gecikmeli giriş.

Trend ailesi kapalı: ilk harness ölçümü (L-0035, L-0036) öncül düzeyindeki L-0001 ve L-0012 ile aynı sonucu verdi. Yalnız-fiyat yönüne açık pozisyon ya da başka bir eğim eklemek tabanı kurtarmıyor; aile ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla yeniden açılır.

**Ön koşul (3) kayıt yasağı değil, sıralama ölçütü.** Ücretsiz veride (3)'ü merkezde sağlayan aday bulunamadı, görev her döngüde bir kayıt istiyor; karar metnine merkez Sharpe ve geçme olasılığı açık yazılır. H-0006..H-0013 arasındaki sekiz düşük olasılıklı testin yedisi kaldı, biri (H-0013) geçti. Kilit büyüklüğü doğrulanmamış dış kaynaktan gelen üç kayıt (H-0008, H-0009, H-0012) araştırmada bile öngörülen işareti vermedi: böyle bir kayıtta araştırma Sharpe merkezi 0 alınır, yerel dersle çelişen kaynak sayılmaz.

Mark altı iz ailesi Hyblock tasfiye verisine kadar kapalı (H-0010, D-000020).

Yeni fikrin ön koşulları: (1) olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da yerel sonuçtan sayım; L-0021), doğrulamada en az ~20 bağımsız dönem. (2) Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005). (3) Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024); kilit büyüklük yerel bir sonuca ya da bu evrene ait, okunabilir bir kaynağa dayanmıyorsa merkez beklenti buna göre indirilir (L-0028, L-0030).

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m). Araştırma Sharpe 0,97, doğrulama +%8,4 (Sharpe 1,30), en iyi ay hariç +%3,0. H-0010 sonucundan sonra ileri Sharpe beklentisi merkez 0,5'ten 0,3'e indirildi (-1,2..1,3).

## Açık şüpheler

**H-0013 (insan için):**

1. Bağımsız bahis az: 29 doğrulama dönemi, t ~1,9, deflated Sharpe 0,30; 46 denemeden sonraki geçiş şans payı taşır.
2. Ödüle özgülük araştırmada ayrışmadı: 48 saat kaydırılmış plasebo araştırmada giriş başına +10 bps net (aday +15), doğrulamada -5 (aday +19). Doz-tepki (yüksek > düşük akış) iki bölgede tutarlı. Etki ödül satışı değil, ADA'ya özgü akşam satış akışının devamı olabilir.
3. Tek çift: ADA'nın ETH'ye göre dönem boyu seyri sonucu taşıyabilir; `odul_dusuk` aynı pozisyonla iki bölgede kaybetti, bu salt sürüklenmeyi zayıflatır ama dışlamaz.
4. Doğrulama kârının %57'si tek ayda; satılan ödül payı bilinmiyor.

İleri test en az 20 girişle değerlendirilir (~10 günde bir giriş, ~7 ay). Yanlışlama: ilk 20 girişte maliyet sonrası getiri <= 0, ya da `iki_gun_sonra` takviminin giriş başına getirisi adayınkine eşit ya da üstünde.

**H-0003 (insan için):**

0. Tekrar testi kaldı (H-0010, L-0031, L-0032): aynı iz 5m ara kapanışlarda doğrulamada ücret öncesi de zararda; maliyeti aşan kazanç yalnız olaydan sonraki ilk barda ve sapmış fiyattan dolum varsayımına bağlı. H-0003'ün kendi 15 dk gecikme koşusu kârını korumuştu, bu yüzden aday geri çekilmedi; karar insanda.

1. Bağımsız bahis az: doğrulamada 21 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
2. Doğrulama kârının %64'ü tek ayda; sembol dökümü yok.
3. Kardeş varyant (4 bar) zayıf: en iyi ay hariç -%3,0 (L-0018).
4. Dolum: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test dönem sayısıyla değerlendirilir (en az 20 dönem, ~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaradı

- **H-0003 / RC-0016.** Ayırt edenler (L-0016): zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı.
- **H-0013 / RC-0046.** Ayırt edenler (L-0037, L-0038): takvimden bilinen sıklık; olay anında ölçülen, geçmiş olaylara göre sıralanan akış büyüklüğü; dolar-nötr çift; tasarımda 1 bar gecikme; maliyet öncesi kazanç maliyetin ~3-4 katı; sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü.

## Ne işe yaramadı ve neden

Ayrıntı mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- **H-0012**: BTC ve XRP 5 günlük trendi, açık pozisyonun büyüdüğü fiyatlara göre ±0,03 ağırlık aktarımı. Temel trend araştırmada maliyet öncesi ~-%12; eğimin katkısı bölgeler arasında işaret değiştirdi (L-0035, L-0036).
- **H-0011**: cuma opsiyon vadesinden sonra BTCUSDT'de son saat hareketini ters al. Maliyet öncesi işlem başına +10/-1 bps (arş./doğ.), maliyet 14; perşembe plasebosu doğrulamada daha iyi (L-0033, L-0034).
- **H-0010**: mark altı iz, 5m ara kapanışlar, H-0003 olayı olmayan semboller. Doğrulama -%4,3; 1 bar gecikmeyle -%14,4: kâr alınamayan ilk barda, sonrası düşüşün devamı (L-0031, L-0032).
- **H-0009**: BTC'de OI artışı x fonlama değişimi yönünde 1 gün. Brüt en çok maliyete eşit, doz-tepki yok (L-0029, L-0030).
- **H-0008**: 24 saatlik göstergeden çıkan uç hareketi ters al. Plasebo da kaybetti (L-0027, L-0028).
- **H-0007**: işlem sayısı liderinden takipçilere günlük aktarım. Lider hareketiyle ölçeklenmedi (L-0025, L-0026).
- **H-0006**: likidite riski primi sepeti. Araştırma neti ~0 (L-0023, L-0024).
- **H-0005**: satış emilimi. Bölge başına tek olay (L-0021, L-0022).
- **H-0004**: düşüş + hesap payı ve OI düşüşü. Brüt en çok maliyete eşit (L-0019, L-0020).
- **H-0002**: geniş tabanlı düşüş sonrası sepet long. Boğa örneklemi ürünü (L-0008).
- **H-0001**: hesap L/S kalabalık-karşıtı sepet. Doğrulamada işaret döndü (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler (sektör sepetleri dahil).
- Maliyet aritmetiğinden elenenler (D-000007): fonlama ödeme saati etkisi; çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2.
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi. Akışın büyüklüğünü ölçen veri yokken takvim vekili de yetmedi (L-0034).
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0021); z-skoru eşiği sıklığı sabitlemez (H-0004).
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010). Gecikmeli varyant kârsızsa kenar yok say: ilk bar dönüşü dolum varsayımıdır (L-0032).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki varyantını baştan koy (L-0026).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

- **H-0013 üzerine kurulmayacaklar:** medyan penceresini, ölçüm saatlerini ya da tutma süresini ayarlamak; korunma bacağını değiştirmek; plaseboyu ya da ödül koşulsuz genel akış kuralını aday yapmak; aynı doğrulama bölgesinde ek kontrol varyantı koşmak. Başka bir zincire ancak ödülün tek ve bilinen bir anda dağıtıldığı okunabilir bir kaynak varsa, yeni hipotez olarak taşınır.
- **İnsan için (H-0013):** getiri dosyasından (`R-000091`, `R-000092`) en iyi 3 giriş hariç kâr ve girişlerin aylara dağılımı terfiyi sağlamlaştırır.
- **H-0010 üzerine kurulmayacaklar:** yalnız ilk barı almak (1m/5m kısa tutma), thr 0.008'i öne almak, dışlama penceresini kaldırmak.
- **İnsan için (H-0003):** H-0010 sonucu ışığında adaylığı gözden geçir; getiri dosyasından (`R-000031`) en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **İnsan için (soru, yanıtsız):** Hyblock gelene kadar düşük olasılıklı tek koşuluk testler sürsün mü, yoksa yeni kayıt veri ya da evren genişleyene kadar beklesin mi? H-0006..H-0013 bu türdendi, yedisi kaldı, H-0013 geçti. Yanıt gelene kadar varsayılan: kayıt sürer.
- **H-0012 üzerine kurulmayacaklar:** eğimin işaretini çevirmek (ters sıralama araştırmada en iyi, doğrulamada en kötü; ikisi aynı bahsin aynası); trend penceresini ya da karar sıklığını değiştirmek (zarar maliyet öncesinde); sembol değiştirmek ya da eklemek; sabit ağırlıklı trendi ileri taşımak. Saatlik OI artışını o saatin ortalama fiyatıyla konumlayan ölçü başka bir kuruluşta da kullanılmaz; gerçek tasfiye seviyesi verisi gelirse sıkışan taraf yeni hipotez olarak, trend tabanı olmadan sınanır.
- **D-000023'te elenen yedek fikirler:** fonlama ödeyen short'ları izlemek (sıklık bilinmiyor); top trader pozisyon oranı (H-0001 ve H-0004'ün vekil sürümü); açık pozisyon konumunun günlük kesitsel sepeti (devir maliyeti yılda ~%40).
- **H-0011 üzerine kurulmayacaklar:** yön, gün, saat ya da katsayı değiştirmek; perşembe kontrolünü ileri taşımak; yalnız aylık vadeleri işlemek (çift ağırlık brütü artırdı ama doğrulamada ~10 olay, kapının 30 işlemine yetmez); ETH eklemek (bağımsız dönem artmaz). Opsiyon açık pozisyonu verisi gelirse yeni hipotez olarak kaydedilir.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- Kayıtsız adaylar:
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak; giriş en az 1 bar gecikmeli tasarlanır (L-0032).
  2. **Doğrudan gözlenen emilim:** emir defteri ya da tasfiye verisi gelirse.
  3. **Diğer aileler** (carry_funding, volatility, gün içi pairs): yalnız büyük kenarlı, sıklığı kuruluşta belli yapısal bir olay bulunursa.
  4. **Fonlama aralığı değişimi / fonlama sınırı olayları:** yapısal ama bu 20 sembolde çok nadir.
  5. **Evren genişlerse:** likidite riski primi, gösterge çıkışı etkisi ve sektör momentumu yeni hipotez olarak sınanabilir.
  6. **Takvimli arz olayı + ölçülen akış (H-0013 kalıbı):** evrendeki başka sembollerde saati önceden bilinen arz olayları (kilit açılımı, dönemsel ödül); akış puanı olay anında ölçülür, doz-tepki ve kaydırılmış plasebo baştan konur. Doğrulamada en az ~20 olay gerekir.
