# Araştırma özeti

Son güncelleme: 2026-11-20 (analist, D-000006)

## Şu anki yön

**H-0003 ileri test adayı (`forward_test`, D-000006).** Aday: RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m; perp işlem kapanışı mark kapanışının en az 50 bps altındaysa sembol long, eşit ağırlıklı evren short, 16 bar tut; olay ağırlığı 0,25, brüt sınır 1,5). İleri koşu otomatik başlamaz; aday insan için işaretlendi.

- Sonuç: araştırma net +%9,6 (Sharpe 0,97), doğrulama net +%8,4 (Sharpe 1,30, düşüş %7,0), maliyet x1,5 ile +%7,3, bir bar gecikmeyle +%10,2, en iyi ay hariç +%3,0. Kapı 10/10, denetim bulgusuz.
- Beklenti düşük tutuluyor: ileri Sharpe merkezi 0,5 (aralık -1,0..1,5).

**Sıradaki iş:** yeni hipotez. Koşul sürüyor: piyasa-nötr ya da yön-simetrik; ödemesi piyasa yönü tahminine dayanmamalı. Analist veri analizi ve betik çalıştırmaz (insan yönergesi 2026-11-19); fikirler mekanizmadan, literatürden, katalogdan ve kayıtlı sonuçlardan gelir, sınama harness'in işidir.

## Ne işe yaradı

- **İlk kapı geçişi: H-0003 / RC-0016** (16 deneme, 1 geçiş). Dört varyantın sekiz bölge sonucu da pozitif (araştırma Sharpe 0,97–1,20, doğrulama 0,32–1,30); H-0001 ve H-0002'de doğrulama işareti dönmüştü.
- Ayırt eden özellikler (L-0016): olay koşulu fiyat hareketi değil, yalnız-perp zorunlu satışı ayıran yapısal bir ölçü (işlem-mark sapması); dolar-nötr kurulum; kenar maliyetin ~4–5 katı; dolum sapmış fiyattan değil sonraki açılıştan.
- Önceden yazılan aday sırası ve öldürme ölçütleri kararı tartışmasız kıldı; revizyon bütçesi harcanmadı.

## H-0003 için kalan şüpheler (insan için)

1. **Bağımsız bahis az.** Kapı 427 doğrulama işlemi sayıyor ama bunlar sembol bacakları; doğrulamada 21, araştırmada ~38 olay dönemi var (L-0017). Sharpe 1,30'un t değeri ~1,2; deflated Sharpe 0,29.
2. **Yoğunlaşma.** Doğrulama kârının %64'ü tek ayda; en büyük düşüş (%7,0) toplam kâra yakın. Sembol bazında döküm sonuç kartında yok.
3. **Kardeş varyant zayıf.** Aynı olaylarda 4 bar tutma: doğrulama +%2,4, en iyi ay hariç -%3,0 (RC-0015). Geçiş 5–16. barlardaki ek kâra dayanıyor; öncüldeki "etkinin yarısı ilk 15 dakikada" tekrarlanmadı (L-0018).
4. **Dolum gerçekçiliği.** Harness 2 bps kayma varsayar; sapma anında makas geniştir, her dönem ~20 emir.

İleri test notları: ayda ~2 dönem beklenir; takvimle değil dönem sayısıyla değerlendir (en az 20 dönem, ~10 ay). Kilitli holdout'ta ~9 dönem beklenir, tek başına ayırt edici olmaz. Yanlışlama ölçütü: ilk 20 ileri dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps ise aday düşer.

## Ne işe yaramadı ve neden

### Harness'te ölenler

- **H-0002** (D-000004, RC-0007..RC-0012): geniş tabanlı -3 sigma saat sonrası sepet long. Araştırma Sharpe 0,34–0,88, doğrulama -0,73/-1,54, maliyet öncesinde de zarar. Toparlanma boğa örnekleminin ürünüydü.
- **H-0001** (D-000002, RC-0001..RC-0006): `global_account_ls_ratio` z-skoruna göre kesitsel kalabalık-karşıtı sepet. Araştırma Sharpe 1,0–1,8, doğrulama -1,0/-1,9. Seçilim ve örneklem gürültüsü.

### Öncül düzeyinde elenenler (araştırma bölgesi, L-0001..L-0015)

İşlem-mark sapmasının yön-simetrik sürümü (mark üstünde etki yok); aşırı fonlamayı sepet korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma devamı; kesitsel taker akışı eksi getiri; dalga sonrası beta-nötr kesitsel geri dönüş; düşük eksi yüksek oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük kesitsel sepetler.

## Dersler (aktif)

- L-0018: olay ortalamasının zamanlama ayrıntısına güvenme; H-0003'te 16 bar 4 bardan iyi, gecikme zarar vermedi.
- L-0017: sepet korumalı olay stratejisinde işlem sayısı değil bağımsız dönem sayısı (exposure x bar / hold_bars).
- L-0016: H-0003'ü geçiren: yapısal zorunlu satış ölçüsü, dolar-nötr, kenar maliyetin katları.
- L-0015: dalga sonrası kesitsel geri dönüş ve düşük oynaklık primi yok.
- L-0014: kesitsel öncülde sıra IC'sine değil getiri farkına ve maliyete bak.
- L-0013: hafta sonu geri dönüşü yok.
- L-0012: 20 günlük kırılma yön-simetrik değil.
- L-0011: aşırı negatif fonlamayı korumalı toplamak zarar.
- L-0010: işlem-mark sapmasında göreli dönüş yalnız perp mark'ın altındayken.
- L-0009: kümelenen olay saatleri çift sayılır; dönem başına tekilleştir.
- L-0008: dalga sonrası sepet long doğrulamada zarar; nötr kur.
- L-0007: yukarı şoklardan sonra da getiri pozitif (boğa karışıklığı).
- L-0006: sembole özgü 1h şok geri dönüşü yok.
- L-0005: kesitsel fonlama taşıması zayıf.
- L-0004: araştırma içi sağlamlık kontrolleri rejim değişimini öngörmez; 10 aylık Sharpe'ın standart hatası ~1,1.
- L-0003: kalabalık-karşıtı z-skoru sepeti varyantla yeniden denenmez.
- L-0002: tampon bandı devri yarıya indirir.
- L-0001: günlük yalnızca-fiyat kesitsel sepetleri maliyeti karşılamıyor.

## Kurallar (önceki sonuçlardan)

- Piyasa yönüne maruz kalan fikir kaydetme; yalnız-long olayda ayna olayı ve koşulsuz sürüklenmeyi düşün.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; etki en az ~50 bps/işlem olmalı.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı bilgiye dayalı hareketten ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini: merkez araştırma değerinin en çok yarısı; alt sınır en az -1,5. Olay stratejisinde bağımsız dönem sayısını önceden tahmin et.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.

## Açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) dönem ve sembol bazında döküm çıkarılabilir: en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse sonraki terfi kararları daha sağlam olur. Geliştirici spec'teki olay sayımı kontrolünü çalıştıramadı (Bash izni reddedildi); exposure değerleri beklenen aralıkta olduğu için kusur sayılmadı.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak. Bunlar doğrulamaya ayar olur.
- Sonraki fikir adayları (kayıtlı değil):
  1. **Fonlama ödeme saati çevresi** (seasonality): aşırı fonlamada ödeme öncesi/sonrası fiyat baskısı, sepet korumalı. Etki fonlama büyüklüğüyle sınırlı; maliyeti aşması şüpheli.
  2. **Zorunlu akışın başka yapısal izleri** (L-0016 çizgisi, farklı veri): OI'nin sert düştüğü ve taker satış payının yüksek olduğu barda sembol/sepet göreli toparlanması; L-0006 saatlik sürümde etki bulmadı, mark sapmasıyla birleşmeyen sürüm zayıf aday.
  3. **Gerçek tasfiye verisiyle (Hyblock) koşullanan sürüm:** H-0003 vekilin çalıştığına işaret ediyor; veri gelince ilk sınanacak fikir.
  4. **Positioning ailesi:** top trader ile tüm hesap oranı ayrışması, olay bazlı ve nötr kurulumla; kesitsel sıralama sürümü ölü (L-0003).
- Genel gözlem: bu 20 sembol ve ücretsiz veriyle sürekli (her bar) işlem yapan sinyaller maliyeti karşılamadı; geçen tek aday nadir, büyük kenarlı olaylara dayanıyor. Bedeli düşük örneklem: ayda ~2 bağımsız dönem.
