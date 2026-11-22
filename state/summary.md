# Araştırma özeti

Son güncelleme: 2026-11-23 (analist, D-000033)

## Şu anki yön

**H-0017 v1 kayıtlı (`spec_ready`, D-000033; taslak gpt-6.2-astra).** İnsan yönergesi (2026-11-23) Hyblock verisi istiyor; bu kayıt yalnız gerçekleşmiş tasfiyeleri (`hb_liq_1m`) kullanır. BTC–ETH çiftinde her 36 saatte bir, son 6 saatin göreli kaybedeni belirlenir (15m). Göreli kayıp aynı kaybedenin son 40 karar gözleminin medyanını, kaybedenin uzun tasfiye/hacim oranının öbür sözleşmeyi aşan kısmı da fiyat kaybı en yakın 10 geçmiş gözlemin medyanını aşarsa bir bar beklenir; kaybeden uzun, öbürü kısa (taraf başına 0,25), 24 saat. İleri aday `yuksek_tasfiye`; kontroller `dusuk_tasfiye` (aynı fiyat koşulu, düşük tasfiye) ve `bir_hafta_once` (tasfiye penceresi yedi gün kaydırılmış). Kuruluş: araştırma Sharpe merkezi 0, en iyi kolun doğrulama Sharpe merkezi 0,4, kapıyı geçme olasılığı ~%10. Öldürme ölçütleri spec'te yazılı: kol başına örneklem alt sınırı, adayın iki bölgede iki kontrolü dönem başına geçmesi, doğrulama Sharpe'ında birincilik.

**H-0003 ve H-0013 ikinci sınavda reddedildi (2026-11-22, kapı; RC-0016 ve RC-0046).** İkisi de `rejected`: revizyona ve yeni öneriye kapalı. İlk sınavı geçen iki sonuç da kilitli veride tutmadı; ilk sınav bulguları (L-0016, L-0037, L-0038) yalnız tasarım dersi olarak kalır, kenar kanıtı sayılmaz. H-0013 kalıbı (takvimli olay + ölçülen akış + doz-tepki ve plasebo + gecikmeli giriş + günlük tutma) deney biçimi olarak geçerli, ama biçim kenar vermiyor (H-0014, H-0015, H-0016 da kaldı).

**H-0016 öldürüldü (D-000032):** günlük, rutin, büyüklüğü Binance verisinde görülmeyen zincir olayları kapandı (L-0043, L-0044).

Taker akışı için elde kalan: kısa ufukta geri dönmüyor (L-0006, L-0020, L-0039), olaysız ya da küçük olaylı devam maliyeti aşmıyor (L-0014, L-0041), ETH/BTC'de güçlü göreli satış 20 saatte devam etmiyor (L-0043). **Akışı tersine alan kurulum ve bir saatten kısa tutmalı korunmalı akış kurulumu kaydedilmez.**

Trend ailesi kapalı (L-0035, L-0036): ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla açılır. Mark altı iz ailesi kapalı (H-0010, D-000020; H-0003 reddedildi).

Yeni fikrin ön koşulları:

1. Olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da takvim; L-0021); doğrulamada en az ~20 bağımsız dönem. Sıralamanın üstüne mutlak eşikli filtre konmaz (L-0044).
2. Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005).
3. Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024). Kayıt yasağı değil, sıralama ölçütü; karara merkez Sharpe ve geçme olasılığı açık yazılır.
4. Kilit büyüklük yerel bir sonuca ya da olay anında ölçülen bir niceliğe dayanmalı; doğrulanmamış dış kaynaklı kayıtlar (H-0008, H-0009, H-0012, H-0014) araştırmada bile öngörülen işareti vermedi. Böyle kayıtta araştırma Sharpe merkezi 0 alınır; yerel dersle çelişen kaynak sayılmaz (L-0028, L-0030, L-0040).
5. Tutma ufku maliyeti küçültmeli: korunmalı çiftte 28 bps, tutma süresindeki çift oynaklığının ~0,15 katını aşmamalı (L-0042). Bu koşul giriş filtresiyle değil, ufuk ve çift seçimiyle sağlanır (L-0044). Tahminin alt sınırı maliyet kadar negatif kenardan kurulur (H-0016: araştırma Sharpe -2,0).
6. Hyblock: `hb_liq_1m` gerçekleşmiş olaydır; `hb_levels_1m` ve `hb_map_1h` geçmişe dönük model tahminidir, onlara dayanan kayıt bunu mekanizmada söyler ve canlı veride yeniden sınanır. Veri yalnız BTCUSDT ve ETHUSDT'de, 2023-11-22'den itibaren.

H-0006..H-0016 arasındaki on bir düşük olasılıklı testin onu ilk sınavda kaldı; geçen H-0013 ikinci sınavda kaldı.

## Açık şüpheler

**H-0017:**

1. L-0006'da OI değişimi ve taker satış payı sembole özgü toparlanmayı ayırmadı; gerçekleşmiş tasfiye tutarı da ayırmayabilir. Güçlü ve zayıf kol ayrışmazsa tasfiye tutarı bu çift ve ufukta fiyat kaybına ek seçim gücü taşımıyor demektir.
2. Kuruluşun kilit sayısı (150 bps kaybın %40'ı gecikmeli dolumdan sonra geri alınır) yerel ölçüm değil, varsayımdır.
3. Eşit nominal ağırlık BTC ve ETH'nin piyasa duyarlılığını tam eşleştirmez; çakışmayan tutma dönemleri aynı rejimde kümelenebilir.
4. Sıklık: iki medyan ayrımı kol başına ~50 doğrulama dönemi öngörür, alt uç ~21. Isınma ~4 ay sürer (aynı kaybeden için 40 gözlem).
5. Bir hafta kaydırılmış kol aynı sonucu verirse olay zamanına özgülük yoktur; ek gecikme kârı silerse alınabilir toparlanma yoktur (L-0032).

**Genel:** ilk sınavı geçen iki aday da (21 ve 29 doğrulama dönemi, deflated Sharpe ~0,3) ikinci sınavda kaldı. Az bağımsız dönemle geçen sonuçta terfi kararına dönem sayısı ve t değeri açık yazılır (L-0017).

## Ne işe yaradı

Kilitli veride tutan sonuç yok. İlk sınavı geçenlerin ortak tasarım özellikleri (L-0016, L-0037, L-0038): zorunlu ya da takvimli akışı ayıran yapısal ölçü, dolar-nötr kurulum, tasarımda 1 bar gecikme, sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü, maliyet öncesi kazanç maliyetin ~3-5 katı.

## Ne işe yaramadı ve neden

Ayrıntı mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- **H-0013** (reddedildi): Cardano ödül günü ADA satış akışı güçlüyse ADA kısa / ETH uzun, 24 saat. İlk sınav Sharpe 1,26/2,09; ikinci sınavı geçemedi.
- **H-0003** (reddedildi): mark altı kapanışta sembol long, evren short. İlk sınav Sharpe 0,97/1,30; tekrar testi H-0010 kalmıştı (L-0031, L-0032); ikinci sınavı geçemedi.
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
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2; maliyeti tutma ufkunun oynaklığıyla da karşılaştır (L-0042). Sıralama sepetinde maliyet = brüt maruziyet x günlük devir x 7 bps; tampon bandı devri düşürür (L-0002).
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

- **H-0017 (sonuç gelince):** doğrulamaya bakarak 36 saatlik takvimi, 6 saatlik pencereyi, 40/10 sayılarını ya da tutma süresini ayarlamak; kontrol kolunu aday yapmak; kısa tasfiyelerinin ayna yönünü eklemek (L-0010).
- **H-0016:** oynaklık tabanını kaldırmak ya da yüzdeliğe çevirmek; işareti çevirmek (araştırmada ters yön 41 bps, maliyet 28, oran <2); zayıf satış kolunu aday yapmak; saati, pencereyi ya da tutma süresini değiştirmek; başka likit staking çekimine ya da günlük zincir rutinine taşımak.
- **H-0015:** tutma süresini uzatmak, işareti çevirmek, yük eşiğini ya da akış penceresini değiştirmek; başka fonlama saatine ya da sembole taşımak.
- **H-0014:** işareti çevirip akışı izlemek; eşik, saat ya da tutma süresi değiştirmek; korunma bacağı eklemek; başka kaldıraçlı ürün sembolüne taşımak.
- **H-0013, H-0003:** reddedildi; hiçbir parametre, korunma ya da zamanlama değişikliğiyle yeniden önerilmez.
- **H-0012:** eğimin işaretini çevirmek; trend penceresini, karar sıklığını ya da sembolü değiştirmek; OI'yi VWAP ile konumlayan ölçüyü yeniden kullanmak.
- **H-0011:** yön, gün, saat ya da katsayı değiştirmek; yalnız aylık vadeleri işlemek; ETH eklemek.
- **H-0010:** yalnız ilk barı almak, thr 0.008'i öne almak, dışlama penceresini kaldırmak.

İnsan için:

- Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- İkinci sınav sonuçlarının hangi ölçütte kaldığı analiste gösterilmiyor; yalnız ret bilgisi var.

Kayıtsız adaylar:

1. **Hyblock tasfiye haritası (`hb_map_1h`) ile sıkışan taraf:** fiyata yakın tahmini tasfiye kümesinin yönü ve uzaklığı, fiyat dışı yön bilgisi olarak (H-0012'nin açık bıraktığı soru). Model tahmini olduğu için ileriye bakma riski mekanizmada yazılır; H-0017 sonucundan sonra ele alınır.
2. **Gerçekleşmiş tasfiyenin başka kullanımı:** yalnız H-0017 tasfiye tutarının seçim gücü taşıdığını gösterirse (aday iki bölgede iki kontrolü geçerse) üzerine kurulur; göstermezse aynı ölçünün başka pencere ya da eşikle yeniden denenmesi kaydedilmez.
3. **Seyrek, sembole özgü takvimli arz olayı + ölçülen akış, devam yönünde, günlük tutma:** kilit açılımı, dönemsel ödül, yakım ya da hazine dağıtımı. Arzın boyu günlük hacme göre anlamlı ve okunabilir kaynaktan bilinmeli; günlük rutin olmamalı (L-0043); giriş yalnız sıralamayla seçilir (L-0044). H-0013'ün reddi bu sınıfın önceliğini düşürdü.
4. **Binance'in kendi takvimli olayları:** fonlama aralığı değişimi, fonlama sınırı, kaldıraç/teminat kademesi değişikliği; bu 20 sembolde nadir, sıklık önce duyurulardan sayılmalı. Rutin fonlama ödemesi bu sınıfa girmez (H-0015).
5. **Diğer aileler** (volatility, günlük ufuklu pairs): yalnız büyük kenarlı, sıklığı kuruluşta belli yapısal bir olay bulunursa.
6. **Evren ya da veri genişlerse:** likidite riski primi, gösterge çıkışı etkisi, sektör momentumu; opsiyon açık pozisyonu gelirse vade etkisi; emir defteri gelirse doğrudan gözlenen emilim.
