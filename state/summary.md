# Araştırma özeti

Son güncelleme: 2026-11-19 (analist, D-000003)

## Şu anki yön

**H-0002** (liquidation, explore) kayıtlı, spec v1 `spec_ready`: piyasa geneli satış dalgası sonrası toparlanma. Sıradaki iş geliştiricide. H-0001 (positioning) öldü.

### H-0002 kısaca

- Kural: 1h bar. r = kapanış getirisi, sigma = önceki 168 barın standart sapması, z = r/sigma. Dalga barı: z'si geçerli en az 16 sembol ve z <= -3 olan en az `breadth_min` {5, 10} sembol. Dalga barından sonra `hold_bars` {12, 24, 48} bar boyunca eşit ağırlıklı evren sepeti long (sembol başına 0,02, brüt 0,4). Yeni dalga yalnızca süreyi uzatır. Stop yok, short yok. 6 varyant.
- Mekanizma: zorunlu satışta (tasfiye, teminat çağrısı) likidite çekilir, fiyat taşar; sonradan envanter taşıyan prim alır. Tasfiye verisi yok, vekil: aşırı saatlik düşüşlerin evrendeki genişliği.
- Öncül (araştırma bölgesi, harness dışı, eşikler önceden sabit): 164 dalga saati (125 gün) sonrasında evren 24 saatte +%1,52 (gün kümeli t 2,9; koşulsuz +%0,26), 48 saatte +%2,05. Dört alt dönemde ve BTC 30 günlük ortalamasının altındayken de pozitif; bir bar gecikme düşürmüyor; etki maliyetin yaklaşık on katı.
- Tahmin: araştırma Sharpe 0,6–1,9 (merkez 1,2); doğrulama Sharpe -0,6–1,9 (merkez 0,6); kapıyı geçme olasılığı yaklaşık %20.
- İleri aday sırası (önceden bildirildi): (5, 24), (5, 48), (5, 12), (10, 24), (10, 48), (10, 12).
- Bilinen zayıflıklar: araştırma bölgesi boğa ağırlıklı (BTC 30 günlük ortalamasının altında en uzun 32 gün); geniş tabanlı yukarı şoklardan sonra da getiri pozitif (+%1,9–2,5/24s), yani etkinin bir kısmı zorunlu satışa özgü olmayabilir; kalın sol kuyruk (24 saatte en kötü -%12,7).
- Şeffaflık: doğrulama bölgesinde (Ekim 2025) büyük bir tasfiye dalgası olduğu genel bilgi olarak biliniyor; sonrasına bakılmadı, kural yalnızca araştırma verisinden geldi, buna dayanarak filtre eklenmedi.

### H-0002 sonucu geldiğinde

- breadth_min=5 için araştırmada dalga barı yaklaşık 164 değilse ya da (5, 24) araştırma Sharpe < 0,4 ise: önce uygulama farkı.
- Altı varyantın hepsinde doğrulama Sharpe < 0,3 ise öldür.
- Doğrulama Sharpe >= 1 olup yalnızca düşüş ya da en iyi ay hariç kontrolü kalırsa: tek yapısal revizyon (daha düşük brüt). Eşik, genişlik, süre ayarlanmaz; doğrulama sayılarına bakarak trend filtresi ya da short bacak eklenmez.

## Ne işe yaradı

- Henüz kapıyı geçen sonuç yok (6 deneme, 0 geçiş).
- Süreç: harness, H-0001'de keşif betiğindeki araştırma sonucunu birebir tekrarladı; uygulama zinciri güvenilir.

## Ne işe yaramadı ve neden

### H-0001 (öldü, D-000002, RC-0001..RC-0006)

- Fikir: `global_account_ls_ratio` log z-skoruna göre kesitsel kalabalık-karşıtı sepet; 1d, dolar-nötr, brüt 0,6.
- Sonuç: araştırma Sharpe 1,00–1,78; doğrulama -1,00 ile -1,90, altı varyantın hepsi maliyet öncesinde de negatif. Sinyalin işareti döndü.
- Okuma: araştırma Sharpe'ı 6 sinyal biçimi ve 30 komşu ayar arasından seçilmişti (IC 0,015, deflated Sharpe 0,086); seçilim ve örneklem gürültüsü.

### Keşif düzeyinde elenenler (araştırma bölgesi, harness dışı)

- **Kesitsel fonlama taşıması** (L-0005): uç beşlik farkı ~5 bps/gün, long/short sepet oynaklığı ~318 bps/gün (yalnız taşıma Sharpe ~0,3); fiyat bileşeni gürültü. Fonlama çoğunlukla taban oranda (ödemelerin %36'sı tam %0,01); yapısal negatif fonlama yalnızca ENA (-5,7 bps/gün) ve BNB'de.
- **Sembol düzeyinde tasfiye vekili** (L-0006): 3 sigma saatlik şoktan sonra piyasaya göreli getiri ~0; aynı saatteki OI değişimi ve taker satış payı toparlanmayı ayırmıyor. Etki yalnızca piyasa düzeyinde.
- **Dalga sonrası long alt / short BTC**: fark ~+61 bps/24s, iki bacak maliyeti 28 bps, kalan büyük ölçüde beta.
- Positioning: top trader eksi global oran farkı (Sharpe 0,27), oranın ham seviyesi (altcoin bahsi), 24/72 saatlik değişimi (devir yüksek).
- Yalnızca fiyat günlük kesitsel sepetler (7 günlük momentum, 1 günlük geri dönüş): maliyet sonrası başarısız.

## Dersler (aktif)

- L-0007: geniş tabanlı düşüş saatlerinden sonra olduğu gibi yukarı şoklardan sonra da getiri pozitif; boğa örneklemi karışıklığı, yalnız-long kuralda doğrulama tahmini temkinli olmalı.
- L-0006: sembole özgü 1h şok geri dönüşü yok; OI ve taker payı ayırt etmiyor.
- L-0005: kesitsel fonlama taşıması bu evrende zayıf.
- L-0004: araştırma bölgesi sağlamlık kontrolleri aynı 22 ayı paylaşır; 10 aylık Sharpe'ın standart hatası ~1,1, tahmin aralığı negatifi içermeli.
- L-0003: kesitsel kalabalık-karşıtı z-skoru sepeti parametre varyantıyla yeniden denenmez.
- L-0002: tampon bandı devri yarıya indirir; maliyeti spec'ten önce hesapla.
- L-0001: 20 sembolde günlük yalnızca-fiyat kesitsel sepetleri maliyeti karşılamıyor.

## Kurallar (önceki sonuçlardan)

- Keşif yalnızca öncül kontrolüdür: tam strateji benzetimi ve parametre taraması yok; eşikler bakmadan önce sabitlenir.
- İlişki sıralamanın geneline yayılmış ve alt dönemlerde aynı işaretli olmalı; yine de yeterli kanıt değildir.
- Doğrulama Sharpe tahmininin merkezi araştırma değerinin en çok yarısı, alt sınırı negatif.
- Yalnız-long fikirlerde koşulsuz sürüklenmeyi ve ayna durumu (ters yönlü olay) mutlaka karşılaştır.

## Açık konular

- Sonraki fikir adayları (kayıtlı değil):
  1. **Geniş tabanlı yukarı şok sonrası devam** (trend/breakout): en az 5 sembolde +3 sigma saatten sonra 24 saatte +%1,9, 48 saatte +%2,5; gün kümeli t 2,3–2,6. Mekanizması ayrı (habere eksik tepki, short kapama). H-0002 sonucu boğa karışıklığını gösterirse bu fikrin değeri de düşer.
  2. **basis**: trade–mark fiyat sapması; henüz öncül kontrolü yok.
  3. **Zaman serisi fonlama aşırılığı**: kesitsel taşıma elendi; tek sembolde aşırı fonlama (ENA, ZEC, INJ olayları) + piyasa korumalı sürüm bakılmadı.
  4. **seasonality / volatility**: hiç bakılmadı.
- Positioning ailesine dönülürse: kalabalık z-skorunun son getirilerden arındırılmış hali için önce öncül kontrolü. İşareti çevirmek doğrulamaya uydurma olur, yapılmayacak.
- Keşif önbelleği: `scratch/*.parquet.tmp` (araştırma bölgesi saatlik barlar, OI, fonlama; git yok sayar). `scratch/build_hourly.py` yaklaşık 50 saniyede yeniden üretir.
- İnsan için not: engel ya da harness hatası yok; park edilen iş yok.
