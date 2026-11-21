# Araştırma özeti

Son güncelleme: 2026-11-21 (analist, D-000011)

## Şu anki yön

**H-0006 v1 sırada (D-000011, taslak Codex'ten).** Likidite riski primi: 6h barda, aynı UTC saat diliminde USDT hacmi başına mutlak getirinin değişim katsayısı (Amihud oranının değişkenliği) en yüksek sözleşmeler long, en düşükler short; iki BTC-beta grubunda 2'şer sembol, beta eşleşmiş, dolar-nötr, brüt 0,60; 8 günlük sabit takvim (7 gün taşı, 1 gün nakit), tek varyant (`lookback_bars=28`). Sıklık kuruluşta sabit: doğrulamada ~38 dönem. Açık şüpheler: (a) yayımlanmış prim 1.347 varlıklı örneklemden, bu 20 likit sözleşmeye taşınan pay varsayım (%40); kaynak makalenin yalnız özeti doğrulandı. (b) Aritmetik tutsa bile beklenen Sharpe ~0,5, kapı eşiği 1,0: geçiş olasılığı düşük. (c) Puan dilim başına 7 gözlemden; sıralama gürültülü olabilir. Kalırsa pencereyi uzatarak ya da sepeti değiştirerek yeniden deneme yok; öğrenilen, bu evrende ölçünün maliyeti aşan prim ayırmadığıdır. Dönemler aynı isimlerin yeniden seçilmesiyle ilişkili olabilir: sonuçta dönem sayısını (1212 x exposure / 28) bağımsız sayma.

**H-0005 öldürüldü (D-000010).** Yeni fikrin iki ön koşulu var: (1) olay sıklığı kuruluşta bilinmeli: eşik, geçmiş pencerenin sıralamasına ya da yüzdeliğine göre tanımlanır (dönem başına en uç k olay), mutlak tabanlar üst üste konmaz (L-0021); doğrulamada en az ~20 bağımsız dönem beklenmiyorsa kaydetme. (2) Kenar yastığı sıklığı yok eden koşuldan gelmemeli: H-0005'te 120 bps kalan iskonto hem maliyet aritmetiğinin dayanağı hem nadirliğin kaynağıydı.

Ücretsiz metrik verisindeki pozisyon izleriyle (OI, taker payı, hesap payı) zorunlu akış arama çizgisi Hyblock tasfiye verisine kadar kapalı (L-0019). Yeni fikir denenmemiş bir aileden ve başka bir bilgi kaynağından gelmeli (adaylar "Açık konular"da); kenar/maliyet oranı en az ~2 beklenmiyorsa kaydetme.

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m; perp işlem kapanışı mark kapanışının en az 50 bps altındaysa sembol long, evren short). Araştırma Sharpe 0,97, doğrulama +%8,4 (Sharpe 1,30), en iyi ay hariç +%3,0; öbür sayılar RC-0016'da. İleri koşu otomatik başlamaz. İleri Sharpe beklentisi merkez 0,5 (-1,0..1,5).

Genel koşul sürüyor: piyasa-nötr ya da yön-simetrik; ödeme piyasa yönü tahminine dayanmamalı.

## Ne işe yaradı

- **Tek kapı geçişi: H-0003 / RC-0016** (16 deneme). Dört varyantın sekiz bölge sonucu da pozitif.
- Ayırt edenler (L-0016): olay koşulu fiyat hareketi değil, zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı; dolum sonraki açılıştan.
- Önceden yazılan aday sırası ve öldürme ölçütleri kararı tartışmasız kıldı.

## H-0003 için kalan şüpheler (insan için)

1. Bağımsız bahis az: doğrulamada 21, araştırmada ~38 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
2. Yoğunlaşma: doğrulama kârının %64'ü tek ayda; sembol dökümü sonuç kartında yok.
3. Kardeş varyant (4 bar) zayıf: +%2,4, en iyi ay hariç -%3,0 (L-0018).
4. Dolum gerçekçiliği: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test: takvimle değil dönem sayısıyla değerlendir (en az 20 dönem, ~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaramadı ve neden

- **H-0005** (D-000010, RC-0025, RC-0026): 15m'de yüksek hacimli aşırı taker satışına rağmen düşmeyen ve sepete göre en az 120 bps iskontolu sembol long, evren short. `z_sell` 2,0'da bölge başına tek olay dönemi, 2,5'te sıfır: kenar ölçülemedi, mekanizma çürütülmedi. Önceden yazılı hacim revizyonu (2'den 1,5 kata) kullanılmadı: açık ~20 kattı, sonuç ya yine işlem sayısından kalır ya da birkaç olaya dayanan anlamsız bir geçiş olurdu (L-0022). Koşulları gevşetmek geriye maliyet altı koşulsuz geri dönüşü bırakır (L-0006, L-0014).
- **H-0004** (D-000008, RC-0017..RC-0024): 15m'de sert düşüş + long hesap payı ve OI düşüşü olayında sembol long, evren short. Sekiz varyantta doğrulama Sharpe -3,4..0,10. Long tarafın maliyet öncesi kazancı en iyi durumda maliyete eşit; eşiği sıkılaştırmak oranı yükseltmedi, yani hesap payı fiyat şokunun ötesinde bilgi eklemedi. Ayna taraf doğrulamada maliyet öncesinde de zararda.
- **H-0002** (D-000004): geniş tabanlı -3 sigma saat sonrası sepet long. Doğrulama Sharpe -0,73/-1,54; toparlanma boğa örnekleminin ürünüydü.
- **H-0001** (D-000002): `global_account_ls_ratio` seviye z-skoruna göre günlük kesitsel kalabalık-karşıtı sepet. Araştırma Sharpe 1,0-1,8, doğrulama -1,0/-1,9.
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Mekanizma ve maliyet aritmetiğinden elenenler (kayıt yok, ayrıntı D-000007 alternatiflerinde): fonlama ödeme saati etkisi; çeyrek saat etkisi (arXiv 2607.09426); top trader - tüm hesap ayrışması; çok günlük OI boşalması sonrası toparlanma.

## Kurallar (önceki sonuçlardan)

- Piyasa yönüne maruz kalan fikir kaydetme; yalnız-long olayda ayna olayı ve koşulsuz sürüklenmeyi düşün.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; etki en az ~50 bps/işlem.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı bilgiye dayalı hareketten ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini: aralık negatifi içermeli (alt sınır en az -1,2..-1,5); puanlanan varyant en iyi doğrulama Sharpe'lı olan (hiç işlem yapmayan varyant 0 ile puanlanabilir, H-0005), varyant sayısı kadar seçilim payı ekle. Olay stratejisinde bağımsız dönem sayısını (exposure x bar / hold_bars) düşün.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Analist veri analizi yapmaz; olay sıklığı bilinmiyorsa onu kuruluşta sabitle (geçmiş pencere yüzdeliği ya da dönem başına en uç k olay). Z-skoru eşiği sıklığı sabitlemez (H-0004), üstüne mutlak koşul yığmak olayı yok eder (H-0005, L-0021). Nadirlik revizyonu önceden yazılacaksa 20 bağımsız dönemi hedefleyecek ölçekte olsun (L-0022). Tek olay taşıyan sepet korumalı kurulumda kapının işlem sınırları 5 olayla dolar: dönem sayısına bak.
- Zorunlu satış olayında ilk 15 dakikada göreli düşüş sürüyor (H-0003 ve H-0004'te bir bar gecikme long tarafı iyileştirdi, L-0020): yeni bir olay fikrinde giriş gecikmesini baştan tasarla; mevcut bir hipoteze doğrulamadan sonra ekleme.
- Sıkışmayı karşılayan ayna (short) tarafı olay stratejisine ekleme: iki kez boş ya da zararlı çıktı (L-0010, L-0020).
- Olay koşulunun ayırt ettiğini gösteren işaret: eşik sıkılaştıkça kazanç/maliyet oranı artmalı; artmıyorsa koşul bilgi taşımıyor (L-0019).

## Açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) dönem ve sembol bazında döküm: en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- **H-0004 yeniden açılmayacak:** gecikmeli giriş, yalnız-long ya da başka eşikle aynı olay yeni kimlikle kaydedilmez.
- Sonraki fikir adayları (kayıtlı değil, mekanizma ve maliyet aritmetiği yazılmadan kaydedilmez):
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak; H-0003 ve H-0004 vekildi.
  2. **Doğrudan gözlenen emilim:** H-0005'in mum verisi vekili ölçülemedi; emir defteri derinliği ya da tasfiye verisi gelirse (alış tarafının yenilenmesi doğrudan görülürse) yeni hipotez olarak kaydedilir. Aynı vekil gevşek eşikle yeniden kaydedilmez.
  3. **Diğer denenmemiş aileler** (carry_funding, seasonality, pairs, volatility): öncül ya da maliyet engeli yukarıda; yalnız büyük kenarlı ve sıklığı kuruluşta belli yapısal bir olay bulunursa değer.
  4. **Fonlama aralığı değişimi / fonlama sınırına dayanma olayları:** yapısal ama bu 20 sembolde çok nadir.
- Genel gözlem: bu 20 sembol ve ücretsiz veriyle sürekli işlem yapan sinyaller maliyeti karşılamadı; geçen tek aday nadir, büyük kenarlı olaylara dayanıyor. Bedeli düşük örneklem.
