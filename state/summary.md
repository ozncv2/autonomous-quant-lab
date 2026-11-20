# Araştırma özeti

Son güncelleme: 2026-11-20 (analist, D-000009)

## Şu anki yön

**Sırada H-0005 (order_flow, satış emilimi; spec v1, D-000009; taslak Codex'ten, analist gözden geçirdi).** 15m barda yüksek hacimli aşırı taker satışına rağmen düşmeyen sembol, bir bar sonra dayanıklılık sürüyor ve sepete göre en az 120 bps iskonto kalıyorsa 16 bar sepete karşı long (dolar-nötr, brüt 0,5, aynı anda tek olay); `z_sell` 2,0/2,5. Sınadığı soru: acil satıcı çekildiğinde pasif talep sürüyor mu? Beklenti düşük (doğrulama Sharpe merkezi 0,1): koşulsuz göreli geri dönüş ~0-25 bps (L-0006, L-0015), kazanç yalnız emilim koşulunun eklediği bilgiden gelebilir. Sonuçta bakılacaklar: (1) nadirlik, sıklık ölçülmedi; N16<20 ya da işlem sayısı kapı altındaysa önceden yazılı tek revizyon hacim katı 2'den 1,5'e, başka kapı başarısızlığında öldür; (2) maliyet başına getiri `z_sell` 2,5'te 2,0'dan yüksek mi (L-0019 sınaması); (3) 1,5 kat maliyet stresi getiriyi siliyorsa girişte kalan hareket yetmiyor demektir. İleri aday sırası: 2,5, sonra 2,0.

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

- **H-0004** (D-000008, RC-0017..RC-0024): 15m'de sert düşüş + long hesap payı düşüşü + OI düşüşü olayında sembol long, evren short; ayna isteğe bağlı. Sekiz varyantta doğrulama Sharpe -3,4..0,10. Long tarafın maliyet öncesi kazancı 16 barda maliyete eşit, 4 barda yarısı ya da azı; eşiği sıkılaştırmak oranı yükseltmedi, yani hesap payı fiyat şokunun ötesinde bilgi eklemedi (kalan etki L-0015'teki genel geri dönüş büyüklüğünde). Ayna taraf araştırmada ~0, doğrulamada maliyet öncesinde de zararda. Olay sıklığı doğrulamada araştırmanın ~2 katıydı: z-skoru eşiği sıklığı sabitlemiyor.
- **H-0002** (D-000004): geniş tabanlı -3 sigma saat sonrası sepet long. Doğrulama Sharpe -0,73/-1,54; toparlanma boğa örnekleminin ürünüydü.
- **H-0001** (D-000002): `global_account_ls_ratio` seviye z-skoruna göre günlük kesitsel kalabalık-karşıtı sepet. Araştırma Sharpe 1,0-1,8, doğrulama -1,0/-1,9.
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Mekanizma ve maliyet aritmetiğinden elenenler (kayıt yok, ayrıntı D-000007 alternatiflerinde): fonlama ödeme saati etkisi; çeyrek saat etkisi (arXiv 2607.09426); top trader - tüm hesap ayrışması; çok günlük OI boşalması sonrası toparlanma.

## Kurallar (önceki sonuçlardan)

- Piyasa yönüne maruz kalan fikir kaydetme; yalnız-long olayda ayna olayı ve koşulsuz sürüklenmeyi düşün.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; etki en az ~50 bps/işlem.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı bilgiye dayalı hareketten ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini: aralık negatifi içermeli (alt sınır en az -1,2..-1,5); puanlanan varyant en iyi doğrulama Sharpe'lı olan, varyant sayısı kadar seçilim payı ekle. Olay stratejisinde bağımsız dönem sayısını (exposure x bar / hold_bars) düşün.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Analist veri analizi yapmaz; olay sıklığı bilinmiyorsa eşiği göreli (z-skoru) tanımla ve nadirlik için tek revizyonu önceden yaz.
- Zorunlu satış olayında ilk 15 dakikada göreli düşüş sürüyor (H-0003 ve H-0004'te bir bar gecikme long tarafı iyileştirdi, L-0020): yeni bir olay fikrinde giriş gecikmesini baştan tasarla; mevcut bir hipoteze doğrulamadan sonra ekleme.
- Sıkışmayı karşılayan ayna (short) tarafı olay stratejisine ekleme: iki kez boş ya da zararlı çıktı (L-0010, L-0020).
- Olay koşulunun ayırt ettiğini gösteren işaret: eşik sıkılaştıkça kazanç/maliyet oranı artmalı; artmıyorsa koşul bilgi taşımıyor (L-0019).

## Açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) dönem ve sembol bazında döküm: en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- **H-0004 yeniden açılmayacak:** gecikmeli giriş, yalnız-long ya da başka eşikle aynı olay yeni kimlikle kaydedilmez.
- Sonraki fikir adayları (kayıtlı değil, mekanizma ve maliyet aritmetiği yazılmadan kaydedilmez):
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak; H-0003 ve H-0004 vekildi.
  2. **order_flow, emilim olayı:** H-0005 olarak kayıtlı (yukarıda); sonucu gelmeden aynı olayın başka sürümü kaydedilmez.
  3. **Diğer denenmemiş aileler** (carry_funding, seasonality, pairs, volatility): her biri için öncül ya da maliyet engeli yukarıda; yalnız nadir ve büyük kenarlı yapısal bir olay bulunursa değer.
  4. **Fonlama aralığı değişimi / fonlama sınırına dayanma olayları:** yapısal ama bu 20 sembolde çok nadir; daha geniş evrenle anlamlı olur.
- Genel gözlem: bu 20 sembol ve ücretsiz veriyle sürekli işlem yapan sinyaller maliyeti karşılamadı; geçen tek aday nadir, büyük kenarlı olaylara dayanıyor. Bedeli düşük örneklem.
