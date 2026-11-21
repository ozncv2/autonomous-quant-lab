# Araştırma özeti

Son güncelleme: 2026-11-21 (analist, D-000017)

## Şu anki yön

**H-0009 v1 kayıtlı (D-000017, Codex taslağı):** BTCUSDT'de 24 saatlik OI artışı x günlük fonlama değişimi skoru geçmiş 60 günün %60 eşiğini aşınca fonlama değişimi yönünde 0,30 ağırlıkla ~24 saat taşı (15m, günde tek karar). İleri aday yalnız `ana40`; `yogun20` doz-tepkiyi, `daralma40` (OI azalan günler) yeni pozisyon açılışının katkısını sınar. Evrendeki ilk tek sözleşmeli, yön-simetrik zaman serisi testi. Kuruluş aritmetiği Sharpe 1,23 (işlem başına 45 bps brüt, yılda ~120 işlem); analist merkezi ~0,5.

Sonuç gelince: `ana40` kapıdan kalırsa kapat, başka varyantı öne alma. Kapıyı geçse bile doğrulamada işlem başına getiri sırası `yogun20 > ana40 > daralma40` değilse ileri alma (spec'te yazılı).

Yeni fikrin üç ön koşulu: (1) olay sıklığı kuruluşta bilinmeli: sıralama ya da geçmiş pencere yüzdeliği (L-0021); doğrulamada en az ~20 bağımsız dönem. (2) Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005). (3) Kuruluş aritmetiğinden beklenen Sharpe 1,0'ın altındaysa kaydetme (L-0024); kilit büyüklük yerel bir sonuca ya da bu evrene yakın bir kaynağa dayanmalı, yayımlanmış etki yerel dersle çelişiyorsa kaydetme (L-0028).

Pozisyon izleriyle zorunlu akış arama çizgisi Hyblock tasfiye verisine kadar kapalı (L-0019). Yalnız-fiyat kesitsel fikirler günlük ufukta üç kez kaldı (L-0001, H-0007, H-0008).

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m; perp işlem kapanışı mark kapanışının en az 50 bps altındaysa sembol long, evren short). Araştırma Sharpe 0,97, doğrulama +%8,4 (Sharpe 1,30), en iyi ay hariç +%3,0. İleri Sharpe beklentisi merkez 0,5 (-1,0..1,5).

## Açık şüpheler

**H-0009:**

1. K33 Şekil 14 rakamları (CME OI artan günlerde ertesi gün +65/-54 bps) Codex'in aktarımı; PDF araçlarla okunamadı, doğrulanmadı.
2. 45 bps günlük IC ~0,18 demek; herkese açık veride örneklem dışında küçülmesi beklenir. Yarıya inerse Sharpe ~0,2.
3. Fonlama sabit kaldığı günlerde skor sıfır: sıklık günlerin %40'ının altına inebilir. Doğrulamada 30 işlemin altı ölçüm yetersizliğidir, ekonomik sonuç değil.
4. Fonlama değişiminin işareti dünkü fiyat yönüyle ilişkili; salt günlük momentum açıklamasını yalnız `daralma40` ayırır.

**H-0003 (insan için):**

1. Bağımsız bahis az: doğrulamada 21 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
2. Doğrulama kârının %64'ü tek ayda; sembol dökümü yok.
3. Kardeş varyant (4 bar) zayıf: en iyi ay hariç -%3,0 (L-0018).
4. Dolum: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test dönem sayısıyla değerlendirilir (en az 20 dönem, ~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaradı

- **Tek kapı geçişi: H-0003 / RC-0016.** Ayırt edenler (L-0016): zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı.

## Ne işe yaramadı ve neden

Ayrıntı mezarlıkta ve derslerde; hiçbiri yeniden kaydedilmez.

- **H-0008** (D-000016): 24 saatlik göstergeden çıkan uç hareketi ters al. Üç varyant iki bölgede zararda, plasebo da kaybetti (L-0027, L-0028).
- **H-0007** (D-000014): işlem sayısı liderinden takipçilere günlük aktarım. Kazanç/maliyet lider hareketiyle ölçeklenmedi (L-0025, L-0026).
- **H-0006** (D-000012): likidite riski primi sepeti. Araştırma neti ~0, doğrulama kârı tek ayda (L-0023, L-0024).
- **H-0005** (D-000010): satış emilimi. Bölge başına tek olay: ölçülemedi (L-0021, L-0022).
- **H-0004** (D-000008): düşüş + hesap payı ve OI düşüşü. Maliyet öncesi kazanç en çok maliyete eşit (L-0019, L-0020).
- **H-0002** (D-000004): geniş tabanlı düşüş sonrası sepet long. Boğa örneklemi ürünü (L-0008).
- **H-0001** (D-000002): hesap L/S kalabalık-karşıtı sepet. Doğrulamada işaret döndü (L-0003, L-0004).
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007): fonlama ödeme saati etkisi; çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; kenar/maliyet en az ~2.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini negatifi içermeli (alt sınır en az -1,2..-1,5); puanlanan varyant en iyi doğrulama Sharpe'lı olandır, seçilim payı ekle; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Olay sıklığını kuruluşta sabitle; z-skoru eşiği sabitlemez (H-0004), mutlak koşul yığmak olayı yok eder (L-0021).
- Zorunlu satış olayında ilk 15 dakikada göreli düşüş sürüyor (L-0020): giriş gecikmesini baştan tasarla. Ayna (short) tarafı ekleme (L-0010, L-0020).
- Eşik sıkılaştıkça kazanç/maliyet oranı artmalı (L-0019); mekanizma bir büyüklükle ölçekleniyorsa doz-tepki varyantını baştan koy (L-0026).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).

## Sonraki adaylar ve açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **İnsan için (soru, yanıtsız):** Hyblock gelene kadar düşük olasılıklı tek koşuluk testler sürsün mü, yoksa yeni kayıt veri ya da evren genişleyene kadar beklesin mi? H-0009 bu türden bir testtir.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- Kayıtsız adaylar:
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak.
  2. **Doğrudan gözlenen emilim:** emir defteri ya da tasfiye verisi gelirse; H-0005'in mum vekili yeniden kaydedilmez.
  3. **Diğer aileler** (carry_funding, volatility, gün içi pairs): yalnız büyük kenarlı, sıklığı kuruluşta belli yapısal bir olay bulunursa. D-000015'te elenenler: aşırı negatif fonlamalı sembolü short tutmak, kesitsel taker akışı.
  4. **Fonlama aralığı değişimi / fonlama sınırına dayanma olayları:** yapısal ama bu 20 sembolde çok nadir.
  5. **Evren genişlerse:** likidite riski primi ve gösterge çıkışı etkisi yeni hipotez olarak sınanabilir.
