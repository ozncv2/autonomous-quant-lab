# Araştırma özeti

Son güncelleme: 2026-11-23 (analist, H-0025 kaydedildi, D-000050)

## Şu anki yön

**Sınavda H-0025 v1 (`spec_ready`, D-000050):** BTC'nin 08.15–12.15 hareketi, `hb_liquidation_levels` kümelerinin `creation_ts` anından tahmin edilen giriş maliyetini zarar tarafından geçtiğinde harekete ters 8 saat (15m, tek bacak, ağırlık 0,5). Olay, benzer büyüklükteki son hareketler içinde üst çeyrek sırayla tanımlı. Tek ileri aday `guclu`; kontroller `orta`, `ters_kume` (aynı geçişte zarara giren taraf ağır) ve `fiyat` (ayrılmış günlerde yalın ters işlem). Seviye seti geçmişe dönük model tahmini; araştırma Sharpe merkezi 0, kapıyı geçme olasılığı ~%5. H-0024 araştırmada kapandı (L-0054). İnsan yönergesi sürüyor: yeni kayıt Hyblock verilerinden en az birini kullanır (veri yalnız BTCUSDT ve ETHUSDT'de, 2023-11-22'den itibaren).

Hyblock ile sekiz fikir kapandı (H-0017..H-0024; L-0045..L-0048, L-0050..L-0052, L-0054): yedisinde ileri aday kontrollerinden ayrışmadı ya da maliyet öncesinde kazanmadı, H-0021'de kollar öngörülen sırada dizildi ama kazanç ~9 bps ile maliyetin altında kaldı. Hiç kullanılmayan setler: `hb_open_interest_delta`'nın Bybit ve Binance COIN-M dışındaki borsaları, `hb_open_interest`'in OKX çeyreklik ve geç başlayan borsaları, `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation`'ın OKX, Deribit ve Hyperliquid kayıtları.

**H-0003 ve H-0013 ikinci sınavda reddedildi (RC-0016, RC-0046):** revizyona ve yeni öneriye kapalı. İlk sınav bulguları (L-0016, L-0037, L-0038) yalnız tasarım dersi.

Taker akışı: kısa ufukta geri dönmüyor (L-0006, L-0020, L-0039), olaysız ya da küçük olaylı devam maliyeti aşmıyor (L-0014, L-0041), ETH/BTC'de güçlü göreli satış 20 saatte devam etmiyor (L-0043). **Akışı tersine alan kurulum ve bir saatten kısa tutmalı korunmalı akış kurulumu kaydedilmez.** Trend ailesi kapalı (L-0035, L-0036): ancak fiyat dışı, yönü kendisi veren bir bilgi kaynağıyla açılır. Mark altı iz ailesi kapalı (H-0010; H-0003 reddedildi).

Yeni fikrin ön koşulları:

1. Olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da takvim); doğrulamada en az ~20 bağımsız dönem. Sıralamanın üstüne mutlak eşikli filtre konmaz (L-0049).
2. Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005).
3. Kuruluş aritmetiğinde merkez Sharpe 1,0 hedeftir (L-0024); karara merkez Sharpe ve geçme olasılığı açık yazılır.
4. Kilit büyüklük yerel bir sonuca ya da olay anında ölçülen bir niceliğe dayanmalı; doğrulanmamış dış kaynaklı kayıtlar öngörülen işareti vermedi. Böyle kayıtta araştırma Sharpe merkezi 0 alınır (L-0028, L-0030, L-0040).
5. Tutma ufku maliyeti küçültmeli: korunmalı çiftte 28 bps, tutma süresindeki çift oynaklığının ~0,15 katını aşmamalı (L-0042); giriş filtresiyle değil, ufuk ve çift seçimiyle (L-0049). Tahminin alt sınırı maliyet kadar negatif kenardan kurulur.
6. Hyblock: `hb_liquidation`, `hb_open_interest` ve `hb_open_interest_delta` kaydedilmiş olaydır; seviye ve harita setleri geçmişe dönük model tahminidir, onlara dayanan kayıt bunu mekanizmada söyler ve canlı veride yeniden sınanır.
7. Seviye haritasından türeyen ölçü yavaş değişiyorsa günlük karar aynı işlemi tekrarlar (L-0047): sinyal düzey değil değişim ya da olay olmalı, kontrol kolu adaydan farklı işlem yapmalı.
8. Ölçüm gücü kuruluşta hesaplanır: giriş başına standart hata = tutma dönemi oynaklığı / kök(giriş). 24 saatlik tek bacak BTC'de ~100 girişle ~29 bps (L-0048).
9. Etki aritmetiği: karekök fiyat etkisiyle tek bacakta 28 bps için öngörülebilir zorunlu akış günlük hacmin ~%1'i olmalı; 4 saatlik ufukta 28 bps ~0,23 sigma demektir. Kısa ufuklu olay fikri bu büyüklüğü mekanizmadan göstermeli.

H-0006..H-0024 arasındaki on dokuz düşük olasılıklı testin on sekizi ilk sınavda kaldı; geçen H-0013 ikinci sınavda kaldı.

## Açık şüpheler

**H-0025 (sınavda):** Hyblock'un gösterdiği kümenin gerçekte açık kalıp kalmadığı ve bar açılışının gerçek maliyeti ne kadar temsil ettiği bilinmiyor; çıkışlar ilk temasta bitiyorsa bir bar gecikmeli girişe kazanç kalmaz. Ayırt edici karşılaştırma `guclu` ile `ters_kume`; önceden yazılı fark ~1 standart hata (167×kök(1/n+1/n) bps). Geçen sonuç canlı görüntüyle yeniden sınanır.

**H-0024 (kapandı):** giriş başına standart hata ~10 bps; adayın kontrollerden 2–4 bps iyi olması yarım standart hatanın altında, sıra kanıtı değil. Sonuç ~10 bps'den küçük bir brüt etkiyi dışlamaz, ama o da 14 bps maliyeti karşılamaz. `sahte16` ücret öncesi ~-22 bps (~2 standart hata, beş koldan biri): 16.00 sonrasında ters alınan hareket sürdü; açıklanmadı. Deribit açık pozisyon ağırlığının katkısı ayrıştırılmadı (`fiyat08` ≈ aday).

**H-0021..H-0023 (kapandı):** ölçüm gücü sınırlıydı. H-0023'te dört kol araştırmada birlikte kazandı, doğrulamada birlikte kaybetti; ortak bileşen (olası: ETH/BTC oranının birkaç günlük momentumu) ayrıştırılmadı. H-0022'de adayın plasebodan ~8,5 bps kötü olması ~1,2 standart hata; H-0021'de sıra tuttu ama fark ~1 standart hata, kazanç tek aydan. Hiçbiri ters işaret kanıtı değil. Hyblock açık pozisyon serilerinin birimi (USD mi coin mi) doğrulanmadı.

**Genel:** ilk sınavı geçen iki aday da (21 ve 29 doğrulama dönemi, deflated Sharpe ~0,3) ikinci sınavda kaldı. Az bağımsız dönemle geçen sonuçta terfi kararına dönem sayısı ve t değeri yazılır (L-0017). İkinci sınav reddi ders kaydı değil; L-0016 ve L-0037 bu yüzden emekli edilmedi.

## Ne işe yaradı

Kilitli veride tutan sonuç yok. İlk sınavı geçenlerin ortak tasarım özellikleri (L-0016, L-0037, L-0038): zorunlu ya da takvimli akışı ayıran yapısal ölçü, dolar-nötr kurulum, 1 bar gecikme, sonuçtan önce yazılmış doz-tepki ve plasebo ölçütü, maliyet öncesi kazanç maliyetin ~3-5 katı.

## Ne işe yaramadı ve neden

Sayılar mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- H-0024: Deribit 08.00 uzlaşması + karşı taraftaki büyük Binance tasfiyesi, BTC'de harekete ters 4 saat; ücret öncesi ~+1 bps (L-0054).
- H-0023: dört borsa açık pozisyon değişiminin fiyat artığıyla beta-nötr ETH–BTC, sürekli taşıma (L-0052, L-0053).
- H-0022: BTC 15m kırılması + ileri harita bandı payının artışı, 4 saat (L-0051).
- H-0021: Bybit tasfiyesi + açık pozisyon korunması, 4 saat; sıra doğru, ücret öncesi ~9 bps (L-0050).
- H-0017..H-0020: tasfiye yoğunluğu, harita payı, seviye tutarı farkı, teminat türü kayması; dördü de maliyet öncesinde kazanmadı (L-0045..L-0048).
- H-0014, H-0015, H-0016: Gate kaldıraç ayarı, fonlama tahsilatı ve Lido raporu sonrası taker akışı; ne geri dönüş ne devam (L-0039..L-0043, L-0049).
- H-0003, H-0013: ilk sınavı geçti, ikinci sınavda reddedildi (L-0016..L-0018, L-0037, L-0038).
- H-0012: BTC ve XRP 5 günlük trendi + açık pozisyon konumu (L-0035, L-0036).
- H-0011: cuma opsiyon vadesi sonrası geri dönüş (L-0033, L-0034).
- H-0010: mark altı iz, 5m ara kapanışlar (L-0031, L-0032).
- H-0009: BTC'de OI artışı x fonlama değişimi (L-0029, L-0030).
- H-0008: 24 saatlik göstergeden çıkan uç hareketi ters al (L-0027, L-0028).
- H-0007: işlem sayısı liderinden takipçilere aktarım (L-0025, L-0026).
- H-0006: likidite riski primi sepeti (L-0023, L-0024).
- H-0005: satış emilimi; bölge başına tek olay (L-0049, L-0022).
- H-0004: düşüş + hesap payı ve OI düşüşü (L-0019, L-0020).
- H-0002: geniş tabanlı düşüş sonrası sepet long (L-0007, L-0008, L-0009).
- H-0001: hesap L/S kalabalık-karşıtı sepet (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması (L-0005); sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007, D-000023, D-000046): çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma; fonlama ödeyen short'ları izlemek; açık pozisyon konumunun günlük kesitsel sepeti; BTC–ETH'de ortak tasfiye duyarlılığının risk primi.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2; maliyeti tutma ufkunun oynaklığıyla da karşılaştır (L-0042). Sıralama sepetinde maliyet = brüt maruziyet x günlük devir x 7 bps; tampon bandı devri düşürür (L-0002).
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi. Takvim vekili (L-0034), başka borsadaki olayın dolaylı izi (L-0040), birkaç bps'lik rutin tahsilat (L-0041) ve satılan miktarı bilinmeyen günlük rutin teslim (L-0043) de yetmedi. Sınanan beş Hyblock ölçüsü de ayırmadı: gerçekleşmiş tasfiye tutarı BTC–ETH toparlanmasını (L-0045), alt bant payı satılacak bacağı (L-0046), seviye tutarı farkı BTC'nin 12 saatlik (L-0047), COIN-M/USD-M zıt kayma 24 saatlik yönünü (L-0048), ileri harita bandı payının artışı kırılmanın 4 saatlik devamını (L-0051). Uzlaşma saati + büyük tasfiye dilimleri de 24 saatlik hareketin 4 saatlik dönüşünü ayırmadı (L-0054). Tasfiye sırasında açık pozisyon korunması sırayı verdi ama kazanç maliyetin altında kaldı (L-0050): doğru sıra tek başına kenar değildir.
- Taker akışını tersine alma (L-0039); devam yönü yalnız büyük, seyrek, takvimli bir olayla ve günlük ufukta sınanır (L-0014, L-0037, L-0041, L-0043).
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0049); z-skoru eşiği sıklığı sabitlemez (H-0004). Sıklık tahmini varsayım zinciriyse aralığın alt ucunu her halkanın alt ucundan kur.
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010). Gecikmeli varyant kârsızsa kenar yok say (L-0032).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki ve plasebo varyantını baştan koy (L-0026, L-0038).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

Üzerine kurulmayacaklar (ortak yasak: işareti çevirmek, kontrol kolunu aday yapmak, eşik, pencere, saat ya da tutma süresi ayarlamak; ters yönlerin hepsi maliyetin iki katının altında). Yasak aynı fikrin yinelenmesidir; adı geçen veri setleri başka mekanizmayla açıktır:

- **H-0024:** ETH'ye, başka uzlaşma saatine ya da borsaya taşımak; `sahte16`'yı çevirip 16.00 sonrası devamı aday yapmak; aynı hareket × karşı taraf büyük tasfiye puanını yeniden kullanmak.
- **H-0023:** borsa kümesini değiştirmek; `fiyat` kolunu aday yapmak; aynı fiyat artığını tek bacak BTC ya da ETH yönünde kullanmak.
- **H-0022:** ETH'ye ya da Bybit haritasına taşımak; harita bandı payını ya da değişimini kırılmanın devam koşulu olarak yeniden kullanmak.
- **H-0021:** ETH eklemek; aynı tasfiye başına açık pozisyon değişimi ölçüsünü OKX ya da Deribit ile kurmak.
- **H-0020:** kararı günlük yapmak ya da ETH eklemek; yalnız COIN-M değişimini kullanmak; aynı zıt değişimi başka borsanın defterleriyle kurmak.
- **H-0019:** yalnız işaret değişim günlerini işlemek; ETH'ye taşımak; aynı kısa eksi uzun farkını `hb_liquidation_heatmap` ya da `hb_liq_levels_size` ile kurmak.
- **H-0018:** ayna tarafı eklemek (L-0010); harita payını BTC–ETH bacak seçiminde yeniden kullanmak.
- **H-0017:** ayna yönü eklemek; aynı tasfiye/hacim ölçüsünü BTC–ETH göreli getirisinde yeniden denemek.
- **H-0010..H-0016:** başka sembole, saate, vadeye ya da zincir rutinine taşımak; korunma bacağı ya da ayna taraf eklemek; H-0012'nin OI'yi VWAP ile konumlayan ölçüsünü yeniden kullanmak.

İnsan için:

- Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- İkinci sınav sonuçlarının hangi ölçütte kaldığı analiste gösterilmiyor; yalnız ret bilgisi var.

Kayıtsız adaylar (ilk üçü Hyblock verisi kullanır; BTCUSDT ve/veya ETHUSDT):

1. **Borsalar arası açık pozisyon (`hb_open_interest`, `hb_open_interest_delta`):** kalan: açık pozisyonun Binance dışı bir borsada ötekilere göre ani boşalması ya da birikmesi, sıklık sıralamayla, olay başına. H-0009 ve H-0012'nin ölçüsü kullanılmaz; mekanizma kimin zorunlu işlem yaptığını söylemeli. Teminat türü kayması (L-0048) ve borsalar toplamı kaldıraç akışı (L-0052, L-0053) kapandı.
2. **Gerçekleşmiş tasfiyenin başka kullanımı (`hb_liquidation`):** Binance'in 100 bin USD üstü dilimleri geri dönüşü ayırmadı (L-0054); OKX ve Deribit tasfiyeleri kullanılmadı. Hedef BTC–ETH göreli toparlanması olamaz (L-0045, L-0046); 4 saatlik devam ~9 bps (L-0050), 4 saatlik dönüş ~+1 bps. Yeni kayıt ön koşul 9'daki büyüklüğü mekanizmadan gösterir.
3. **Seviye ve harita setlerinin düzey dışı kullanımı:** dakikalık `hb_liq_levels_*` serisindeki sıçrama açık, ama Hyblock belgesi seriyi yalnız "son görüntüye dayalı göreli güç" diye tanımlıyor; mekanizma yazılamadı (D-000046). Düzey farkı (L-0047) ve kırılma koşulu (L-0051) kapandı.
4. **Hyblock dışı adaylar (yönerge kalkana dek kayıt dışı):** kaldıraçlı BTC/ETH borsa yatırım fonlarının ABD kapanışındaki zorunlu yeniden dengelemesi (akış = fon büyüklüğü × kaldıraç × (kaldıraç−1) × günün getirisi; yönü ve büyüklüğü kapanıştan önce bilinir, hacmin ~%1'ine ulaşabilir; fon büyüklüğü verisi gerekir); seyrek, sembole özgü takvimli arz olayı + ölçülen akış (L-0043, L-0049); Binance'in fonlama aralığı ya da kaldıraç kademesi değişimi (rutin fonlama ödemesi değil, H-0015).
5. **Evren ya da veri genişlerse:** likidite riski primi, gösterge çıkışı etkisi, sektör momentumu; opsiyon açık pozisyonu gelirse vade etkisi; emir defteri gelirse doğrudan gözlenen emilim.
