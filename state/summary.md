# Araştırma özeti

Son güncelleme: 2026-11-21 (analist, D-000013)

## Şu anki yön

**H-0007 v1 ölçüm bekliyor (D-000013; taslak Codex'ten, analist gözden geçirdi).** Çiftler ailesi, 1h: her 48 saatte bir likit yarıda göreli işlem sayısı en yüksek lider seçilir; liderin piyasadan arındırılmış 24 saatlik hareketi yönünde, lidere duyarlılığı yüksek dört takipçi long, düşük dört takipçi short, 24 saat. İki varyant: her karar saatinde (`min_below=0`) ya da lider hareketi kendi 28 geçmiş günlük bloğunun en az 21'ini aşınca (`min_below=21`). **Neden şimdi:** çiftler ailesi sınanmadı, işlem sayısı lider seçimi için fiyat dışı gözlem, takvim sıklığı kuruluşta belli. **Açık şüphe:** taslağın Sharpe 1,45 aritmetiği 0,25 aktarım payına dayanıyor ve bu pay yerel hiçbir sonuca dayanmıyor; analistin merkezi ~0,5, yani ön koşul (3) yalnız taslağın varsayımıyla sağlanıyor. İşlem artışı ortak haberi değil yalnız liderde parçalanan emirleri yansıtıyor olabilir; takipçiler de aynı gün içinde fiyatlanmış olabilir. **Sonucu okuma:** ana tanı, `min_below=21` varyantının kazanç/maliyet oranının `min_below=0`'dan yüksek olup olmadığı (L-0019); yükselmiyorsa aile bu evrende günlük ufukta kapanır. Maliyet stresi kârı silerse fark uygulanabilir büyüklükte değildir; yalnız 1 bar gecikme silerse aktarım penceresi günden kısadır. İleri aday kuralı spec'te sonuçtan önce sabit. Pencere, yön ya da `min_below` doğrulamaya göre değiştirilmez.

**H-0006 öldürüldü (D-000012).** Sıklığı kuruluşta sabitlemek ölçümü geçerli kıldı (doğrulamada ~38 dönem), ama sürekli taşınan kesitsel prim yine kalmadı. Yeni fikrin üç ön koşulu: (1) olay sıklığı kuruluşta bilinmeli: eşik sıralamayla ya da geçmiş pencere yüzdeliğiyle tanımlanır, mutlak tabanlar üst üste konmaz (L-0021); doğrulamada en az ~20 bağımsız dönem. (2) Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005). (3) Kuruluştaki aritmetikten beklenen Sharpe kapı eşiğinin (1,0) altındaysa kaydetme (L-0024); H-0006 ~0,5 beklentiyle kaydedilmişti.

Pozisyon izleriyle (OI, taker payı, hesap payı) zorunlu akış arama çizgisi Hyblock tasfiye verisine kadar kapalı (L-0019). Yeni fikir başka bir bilgi kaynağından gelmeli; kenar/maliyet oranı en az ~2 beklenmiyorsa kaydetme.

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m; perp işlem kapanışı mark kapanışının en az 50 bps altındaysa sembol long, evren short). Araştırma Sharpe 0,97, doğrulama +%8,4 (Sharpe 1,30), en iyi ay hariç +%3,0. İleri Sharpe beklentisi merkez 0,5 (-1,0..1,5).

## Ne işe yaradı

- **Tek kapı geçişi: H-0003 / RC-0016** (16 deneme). Dört varyantın sekiz bölge sonucu da pozitif.
- Ayırt edenler (L-0016): olay koşulu fiyat hareketi değil, zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı; dolum sonraki açılıştan.
## H-0003 için kalan şüpheler (insan için)

1. Bağımsız bahis az: doğrulamada 21, araştırmada ~38 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
2. Yoğunlaşma: doğrulama kârının %64'ü tek ayda; sembol dökümü sonuç kartında yok.
3. Kardeş varyant (4 bar) zayıf: +%2,4, en iyi ay hariç -%3,0 (L-0018).
4. Dolum gerçekçiliği: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test: takvimle değil dönem sayısıyla değerlendir (en az 20 dönem, ~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaramadı ve neden

- **H-0006** (D-000012, RC-0027): likidite riski primi; 6h barda hacim başına mutlak getirinin değişim katsayısına göre beta eşleşmiş 4'e 4 sepet, 8 günlük takvim, tek varyant. Araştırma net -%1,4 (Sharpe 0,02), doğrulama +%11,1 (Sharpe 0,87), en iyi ay hariç -%4,2. Maliyet beklendiği gibiydi (~29 bps/dönem); eksik olan prim: araştırmada brüt fark ~23 bps, doğrulama kârının tamamından fazlası tek aydan (L-0023, L-0024). Pencere, sepet genişliği ya da rejim filtresiyle yeniden kaydedilmez.
- **H-0005** (D-000010, RC-0025, RC-0026): 15m'de yüksek hacimli taker satışına rağmen düşmeyen, sepete göre en az 120 bps iskontolu sembol long, evren short. Bölge başına tek olay dönemi (`z_sell` 2,0), 2,5'te sıfır: kenar ölçülemedi, mekanizma çürütülmedi. Önceden yazılı hacim revizyonu ~20 katlık açığı kapatamazdı, kullanılmadı (L-0022).
- **H-0004** (D-000008, RC-0017..RC-0024): 15m'de sert düşüş + long hesap payı ve OI düşüşünde sembol long, evren short. Sekiz varyantta doğrulama Sharpe -3,4..0,10; long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit, eşiği sıkılaştırmak oranı yükseltmedi. Başka eşik ya da gecikmeyle yeniden kaydedilmez.
- **H-0002** (D-000004): geniş tabanlı -3 sigma saat sonrası sepet long. Doğrulama Sharpe -0,73/-1,54; toparlanma boğa örnekleminin ürünüydü.
- **H-0001** (D-000002): `global_account_ls_ratio` seviye z-skoruna göre günlük kesitsel kalabalık-karşıtı sepet. Araştırma Sharpe 1,0-1,8, doğrulama -1,0/-1,9.
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Mekanizma ve maliyet aritmetiğinden elenenler (D-000007 alternatifleri): fonlama ödeme saati etkisi; çeyrek saat etkisi (arXiv 2607.09426); top trader - tüm hesap ayrışması; çok günlük OI boşalması sonrası toparlanma.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur; yalnız-long olayda ayna olayı ve koşulsuz sürüklenmeyi düşün.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; etki en az ~50 bps/işlem.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı bilgiye dayalı hareketten ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini: aralık negatifi içermeli (alt sınır en az -1,2..-1,5); puanlanan varyant en iyi doğrulama Sharpe'lı olandır, varyant sayısı kadar seçilim payı ekle; bağımsız dönem sayısını (exposure x bar / hold_bars) düşün.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Olay sıklığını kuruluşta sabitle (geçmiş pencere yüzdeliği ya da dönem başına en uç k olay). Z-skoru eşiği sıklığı sabitlemez (H-0004), üstüne mutlak koşul yığmak olayı yok eder (L-0021). Nadirlik revizyonu 20 bağımsız dönemi hedeflesin (L-0022). Sepet korumalı kurulumda kapının işlem sınırları 5 olayla dolar: dönem sayısına bak.
- Zorunlu satış olayında ilk 15 dakikada göreli düşüş sürüyor (L-0020): giriş gecikmesini baştan tasarla, doğrulamadan sonra ekleme.
- Sıkışmayı karşılayan ayna (short) tarafı olay stratejisine ekleme: iki kez boş ya da zararlı çıktı (L-0010, L-0020).
- Olay koşulunun ayırt ettiğini gösteren işaret: eşik sıkılaştıkça kazanç/maliyet oranı artmalı; artmıyorsa koşul bilgi taşımıyor (L-0019).
- Geniş kesitte yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır; H-0006'da taşınmadı (L-0023).

## Açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) dönem ve sembol bazında döküm: en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- Sonraki fikir adayları (kayıtlı değil, mekanizma ve maliyet aritmetiği yazılmadan kaydedilmez):
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak; H-0003 ve H-0004 vekildi.
  2. **Doğrudan gözlenen emilim:** emir defteri derinliği ya da tasfiye verisi gelirse yeni hipotez; H-0005'in mum vekili gevşek eşikle yeniden kaydedilmez.
  3. **Diğer denenmemiş aileler** (carry_funding, seasonality; pairs H-0007 ile sınanıyor): öncül ya da maliyet engeli yukarıda; yalnız büyük kenarlı ve sıklığı kuruluşta belli yapısal bir olay bulunursa değer. Volatility ailesinde de yalnız olay tabanlı biçim açık.
  4. **Fonlama aralığı değişimi / fonlama sınırına dayanma olayları:** yapısal ama bu 20 sembolde çok nadir.
  5. **Evren genişlerse:** likidite riski primi geniş kesitte yeni hipotez olarak sınanabilir; bu 20 sembolde kapalı.
- Genel gözlem: bu 20 sembol ve ücretsiz veriyle sürekli taşınan sinyaller kapıyı geçmedi (H-0001, H-0006); geçen tek aday nadir, büyük kenarlı olaylara dayanıyor. Bedeli düşük örneklem.
