# Araştırma özeti

Son güncelleme: 2026-11-23 (analist, H-0023 öldürüldü D-000047)

## Şu anki yön

**Açık hipotez yok; sıradaki iş yeni kayıt.** H-0023 kapandı (D-000047, L-0052, L-0053). İnsan yönergesi sürüyor: yeni kayıt Hyblock verilerinden en az birini kullanır (veri yalnız BTCUSDT ve ETHUSDT'de, 2023-11-22'den itibaren).

Hyblock ile yedi fikir kapandı (H-0017..H-0023; L-0045..L-0048, L-0050..L-0052): altısında ileri aday kontrollerinden ayrışmadı ya da maliyet öncesinde kazanmadı, birinde (H-0021: Bybit tasfiyesi + açık pozisyon korunması, 4 saat) kollar öngörülen sırada dizildi ama kazanç ~9 bps ile maliyetin altında kaldı. Hiç kullanılmayan setler: `hb_open_interest_delta`'nın Bybit ve Binance COIN-M dışındaki borsaları, `hb_open_interest`'in OKX çeyreklik ve geç başlayan borsaları, `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation`'ın OKX, Deribit ve Hyperliquid kayıtları ile büyüklük dilimleri.

**H-0003 ve H-0013 ikinci sınavda reddedildi (RC-0016, RC-0046):** revizyona ve yeni öneriye kapalı. İlk sınav bulguları (L-0016, L-0037, L-0038) yalnız tasarım dersi, kenar kanıtı değil.

Taker akışı: kısa ufukta geri dönmüyor (L-0006, L-0020, L-0039), olaysız ya da küçük olaylı devam maliyeti aşmıyor (L-0014, L-0041), ETH/BTC'de güçlü göreli satış 20 saatte devam etmiyor (L-0043). **Akışı tersine alan kurulum ve bir saatten kısa tutmalı korunmalı akış kurulumu kaydedilmez.** Trend ailesi kapalı (L-0035, L-0036): ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla açılır. Mark altı iz ailesi kapalı (H-0010; H-0003 reddedildi).

Yeni fikrin ön koşulları:

1. Olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da takvim); doğrulamada en az ~20 bağımsız dönem. Sıralamanın üstüne mutlak eşikli filtre konmaz (L-0049).
2. Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005).
3. Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024); karara merkez Sharpe ve geçme olasılığı açık yazılır.
4. Kilit büyüklük yerel bir sonuca ya da olay anında ölçülen bir niceliğe dayanmalı; doğrulanmamış dış kaynaklı kayıtlar öngörülen işareti vermedi. Böyle kayıtta araştırma Sharpe merkezi 0 alınır (L-0028, L-0030, L-0040).
5. Tutma ufku maliyeti küçültmeli: korunmalı çiftte 28 bps, tutma süresindeki çift oynaklığının ~0,15 katını aşmamalı (L-0042); giriş filtresiyle değil, ufuk ve çift seçimiyle (L-0049). Tahminin alt sınırı maliyet kadar negatif kenardan kurulur (H-0019: maliyet öncesi ~0 kenar araştırma Sharpe -1,5 verdi).
6. Hyblock: `hb_liquidation`, `hb_open_interest` ve `hb_open_interest_delta` kaydedilmiş olaydır; seviye ve harita setleri (`hb_liq_levels_*`, `hb_liquidation_levels`, `hb_liquidation_heatmap`) geçmişe dönük model tahminidir, onlara dayanan kayıt bunu mekanizmada söyler ve canlı veride yeniden sınanır.
7. Seviye haritasından türeyen ölçü yavaş değişiyorsa günlük karar aynı işlemi tekrarlar (L-0047): sinyal düzey değil değişim ya da olay olmalı, kontrol kolu adaydan farklı işlem yapacak biçimde kurulmalı.
8. Ölçüm gücü kuruluşta hesaplanır: giriş başına standart hata = tutma dönemi oynaklığı / kök(giriş). 24 saatlik tek bacak BTC'de ~100 girişle ~29 bps (L-0048); 28 bps'lik kenarı ayırmak için birkaç yüz bağımsız giriş ya da korunmayla düşürülmüş oynaklık gerekir.

H-0006..H-0023 arasındaki on sekiz düşük olasılıklı testin on yedisi ilk sınavda kaldı; geçen H-0013 ikinci sınavda kaldı.

## Açık şüpheler

**H-0023 (kapandı):** ölçüm gücü sınırlı: araştırma Sharpe'ının standart hatası ~0,85, aday ile `fiyat` farkı ~1 standart hata; adayın doğrulama Sharpe'ı kenar 0 beklentisinin ~1,3 standart hata altında, ters işaret kanıtı değil. Dört kol araştırmada birlikte kazandı, doğrulamada birlikte kaybetti: ortak bir bileşen (olası: ETH/BTC oranının birkaç günlük momentumu) ayrıştırılmadı. Hyblock açık pozisyon serilerinin birimi (USD mi coin mi) hâlâ doğrulanmadı (H-0020, H-0021, H-0023).

**H-0022 (kapandı):** standart hata ~5,5 bps (333 giriş; dört saatlik oynaklık ~100 bps varsayımıyla): 28 bps'lik hedefi açıkça dışlar. Adayın plasebodan ~8,5 bps kötü olması ~1,2 standart hata; ters işaret kanıtı değil. Pay artışının yeni yakın seviyeden mi, uzak seviyelerin 12 saatlik pencereden çıkmasından mı geldiği ayrılmadı. Doğrulama hesaplanmadı.

**H-0021 (kapandı):** sıra tuttu ama kanıt değil: korunan ile dusuk_akis farkı (~18 bps) ~1 standart hata, korunan'ın en iyi ay hariç araştırma neti -%6,0. Sonuç 14 bps'lik bir kenarı ne gösterir ne dışlar; 30 bps'lik tasarım hedefi gerçekleşmedi. Hyblock'un Bybit ters sözleşme açık pozisyonunu USD mi BTC mi verdiği doğrulanmadı; BTC ise fiyat hareketi ölçüye mekanik karışır ve sıra kısmen fiyat yönünü yansıtabilir. Doğrulama hesaplanmadı.

**Genel:** ilk sınavı geçen iki aday da (21 ve 29 doğrulama dönemi, deflated Sharpe ~0,3) ikinci sınavda kaldı. Az bağımsız dönemle geçen sonuçta terfi kararına dönem sayısı ve t değeri açık yazılır (L-0017). İkinci sınav reddi ders kaydı değil; L-0016 ve L-0037 bu yüzden emekli edilmedi.

## Ne işe yaradı

Kilitli veride tutan sonuç yok. İlk sınavı geçenlerin ortak tasarım özellikleri (L-0016, L-0037, L-0038): zorunlu ya da takvimli akışı ayıran yapısal ölçü, dolar-nötr kurulum, tasarımda 1 bar gecikme, sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü, maliyet öncesi kazanç maliyetin ~3-5 katı.

## Ne işe yaramadı ve neden

Sayılar mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- H-0023: dört borsa açık pozisyon değişiminin fiyat artığıyla beta-nötr ETH–BTC, 1d sürekli taşıma; aday araştırmada üç kontrolün gerisinde, dört kol doğrulamada ücret öncesinde de zararda (L-0052, L-0053).
- Hyblock (H-0017..H-0020): tasfiye yoğunluğu, harita payı, seviye tutarı farkı ve teminat türü kayması; dördü de maliyet öncesinde kazanmadı (L-0045..L-0048).
- H-0022: BTC 15m kırılması + ileri harita bandı payının saatlik artışı, 4 saat; aday ücret öncesi ~-6,5 bps, doz-tepki yok, plasebodan kötü (L-0051).
- H-0021: Bybit tasfiyesi + aynı sözleşmenin açık pozisyon korunması, 4 saat; sıra doğru, ücret öncesi ~9 bps maliyetin altında (L-0050).
- Olay ve akış (H-0014, H-0015, H-0016): Gate kaldıraç ayarı, fonlama tahsilatı ve Lido raporu sonrası taker akışı; ne geri dönüş ne devam (L-0039..L-0043, L-0049).
- Reddedilenler (H-0003, H-0013): ilk sınavı geçti, ikinci sınavda kaldı (L-0016..L-0018, L-0037, L-0038).
- H-0012: BTC ve XRP 5 günlük trendi + açık pozisyon konumu (L-0035, L-0036).
- H-0011: cuma opsiyon vadesi sonrası geri dönüş (L-0033, L-0034).
- H-0010: mark altı iz, 5m ara kapanışlar; kâr alınamayan ilk barda (L-0031, L-0032).
- H-0009: BTC'de OI artışı x fonlama değişimi; doz-tepki yok (L-0029, L-0030).
- H-0008: 24 saatlik göstergeden çıkan uç hareketi ters al; plasebo da kaybetti (L-0027, L-0028).
- H-0007: işlem sayısı liderinden takipçilere günlük aktarım (L-0025, L-0026).
- H-0006: likidite riski primi sepeti; araştırma neti ~0 (L-0023, L-0024).
- H-0005: satış emilimi; bölge başına tek olay (L-0049, L-0022).
- H-0004: düşüş + hesap payı ve OI düşüşü; brüt en çok maliyete eşit (L-0019, L-0020).
- H-0002: geniş tabanlı düşüş sonrası sepet long; boğa örneklemi ürünü (L-0007, L-0008, L-0009).
- H-0001: hesap L/S kalabalık-karşıtı sepet; doğrulamada işaret döndü (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması (L-0005); sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007, D-000023): çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma; fonlama ödeyen short'ları izlemek; açık pozisyon konumunun günlük kesitsel sepeti; BTC–ETH'de ortak tasfiye duyarlılığının risk primi (D-000046: gerçekçi risk fiyatıyla 42 saatlik prim ~10 bps).

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2; maliyeti tutma ufkunun oynaklığıyla da karşılaştır (L-0042). Sıralama sepetinde maliyet = brüt maruziyet x günlük devir x 7 bps; tampon bandı devri düşürür (L-0002).
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi. Takvim vekili (L-0034), başka borsadaki olayın dolaylı izi (L-0040), birkaç bps'lik rutin tahsilat (L-0041) ve satılan miktarı bilinmeyen günlük rutin teslim (L-0043) de yetmedi. Sınanan beş Hyblock ölçüsü de ayırmadı: gerçekleşmiş tasfiye tutarı BTC–ETH toparlanmasını (L-0045), alt bant payı satılacak bacağı (L-0046), seviye tutarı farkı BTC'nin 12 saatlik (L-0047), COIN-M/USD-M zıt kayma 24 saatlik yönünü (L-0048), ileri harita bandı payının artışı kırılmanın 4 saatlik devamını (L-0051). Tasfiye sırasında açık pozisyon korunması kolları öngörülen sıraya dizdi ama kazanç maliyetin altında kaldı (L-0050): doğru sıra tek başına kenar değildir, ileri adayın ücret öncesi kazancı maliyetin en az ~2 katı olmalı.
- Taker akışını tersine alma (L-0039); devam yönü yalnız büyük, seyrek, takvimli bir olayla ve günlük ufukta sınanır (L-0014, L-0037, L-0041, L-0043).
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0049); z-skoru eşiği sıklığı sabitlemez (H-0004). Sıklık tahmini varsayım zinciriyse aralığın alt ucunu her halkanın alt ucundan kur.
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010). Gecikmeli varyant kârsızsa kenar yok say (L-0032).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki ve plasebo varyantını baştan koy (L-0026, L-0038).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

Üzerine kurulmayacaklar (her biri için ortak yasak: işareti çevirmek, kontrol kolunu aday yapmak, eşik, pencere, saat ya da tutma süresi ayarlamak; ters yönlerin hepsi maliyetin iki katının altında). Yasak aynı fikrin yinelenmesidir; adı geçen veri setleri başka mekanizmayla açıktır:

- **H-0023:** 3 ve 90 günlük pencereleri, üst yarı eşiğini ya da borsa kümesini değiştirmek; `fiyat` kolunu (araştırma Sharpe 1,04, doğrulama -1,38) aday yapmak; aynı fiyat artığını tek bacak BTC ya da ETH yönünde yeniden kullanmak.
- **H-0022:** q eşiğini, bant genişliğini ya da kırılma penceresini değiştirmek; ETH'ye ya da Bybit haritasına taşımak; harita bandı payını ya da değişimini fiyat kırılmasının devam koşulu olarak yeniden kullanmak.
- **H-0021:** p ya da q eşiğini sıkılaştırmak; tutma süresini uzatmak; ETH eklemek; aynı tasfiye başına açık pozisyon değişimi ölçüsünü OKX ya da Deribit ile yeniden kurmak.
- **H-0020:** kararı günlük yapmak ya da ETH eklemek; yalnız COIN-M değişimini kullanmak; aynı zıt değişim ölçüsünü başka borsanın coin ve stable defterleriyle yeniden kurmak.
- **H-0019:** ağırlık yarı ömrünü, 60 günlük sırayı ya da hacim paydasını değiştirmek; yalnız işaret değişim günlerini işlemek; ETH'ye taşımak; aynı kısa eksi uzun farkını `hb_liquidation_heatmap` ya da `hb_liq_levels_size` ile yeniden kurmak.
- **H-0018:** bandı ya da payın paydasını değiştirmek; kısa tasfiye ve üst bantla ayna tarafı eklemek (L-0010); harita payını BTC–ETH bacak seçiminde yeniden kullanmak.
- **H-0017:** kısa tasfiyelerinin ayna yönünü eklemek; aynı tasfiye/hacim ölçüsünü başka pencere ya da eşikle BTC–ETH göreli getirisinde yeniden denemek.
- **H-0010..H-0016:** başka sembole, saate, vadeye ya da zincir rutinine taşımak; korunma bacağı ya da ayna taraf eklemek; H-0016'nın oynaklık tabanını kaldırmak ya da yüzdeliğe çevirmek; H-0012'nin OI'yi VWAP ile konumlayan ölçüsünü yeniden kullanmak; H-0011'de yalnız aylık vadeleri, H-0010'da yalnız ilk barı ya da thr 0.008'i almak.

İnsan için:

- Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- İkinci sınav sonuçlarının hangi ölçütte kaldığı analiste gösterilmiyor; yalnız ret bilgisi var.

Kayıtsız adaylar (hepsi Hyblock verisi kullanır; BTCUSDT ve/veya ETHUSDT):

1. **Borsalar arası açık pozisyon (`hb_open_interest`, `hb_open_interest_delta`):** kaydedilmiş veridir, ileriye bakma riski yok. Teminat türü kayması kapandı (L-0048). Kalan: açık pozisyonun Binance dışı bir borsada ötekilere göre ani boşalması ya da birikmesi, sıklık sıralamayla; ölçüm gücü ön koşul 8'e göre kurulur. H-0009 ve H-0012'nin ölçüsü yeniden kullanılmaz; mekanizma kimin zorunlu işlem yaptığını söylemeli. Borsalar toplamı kaldıraç akışı kapandı (L-0052); düşük devirli sürekli taşıma ücreti sınırlar ama yön bilgisi gerektirir (L-0053), yeni kayıt olay başına kurulur.
2. **Gerçekleşmiş tasfiyenin başka kullanımı (`hb_liquidation`):** Bybit tasfiyesi + aynı sözleşmenin açık pozisyonu kapandı (L-0050): tek bacakta 4 saatlik devam ~9 bps, maliyeti karşılamıyor. Büyüklük dilimleri (tek tasfiye 1M USD üstü) ile OKX ve Deribit kullanılmadı. Hedef BTC–ETH göreli toparlanması olamaz (L-0045, L-0046); yeni kayıt devamı aynı ölçüyle yinelemez, kenarın neden maliyetin iki katını aşacağını mekanizmadan gösterir; seyrek büyük olay, gecikmeli giriş, baştan yazılı kontrol.
3. **Seviye ve harita setlerinin düzey dışı kullanımı:** `hb_liq_levels_count`/`hb_liq_levels_size` dakikalık serisindeki sıçrama (bir tarafın seviyelerinin toplu silinmesi) olay olarak; haritayı (`hb_liquidation_heatmap`) yön yerine oynaklık bilgisi olarak okumak (harness yalnız yön işler, bu yüzden ancak başka bir sinyalin koşulu olabilir). Düzey farkı (L-0047) ve haritanın kırılma koşulu olarak kullanımı (L-0051) kapandı; ileriye bakma riski mekanizmada yazılır. Dakikalık seviye serisindeki sıçrama açık ama Hyblock belgesi seriyi yalnız "son görüntüye dayalı göreli güç" diye tanımlıyor; uzun/kısa ayrım kuralı yazılı değil, mekanizma yazılamadı (D-000046).
4. **Hyblock dışı adaylar (yönerge kalkana dek kayıt dışı):** seyrek, sembole özgü takvimli arz olayı + ölçülen akış (H-0013'ün reddi önceliği düşürdü; L-0043, L-0049); Binance'in kendi takvimli olayları (fonlama aralığı ya da kaldıraç kademesi değişimi; rutin fonlama ödemesi değil, H-0015).
5. **Evren ya da veri genişlerse:** likidite riski primi, gösterge çıkışı etkisi, sektör momentumu; opsiyon açık pozisyonu gelirse vade etkisi; emir defteri gelirse doğrudan gözlenen emilim.
