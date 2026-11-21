# Araştırma özeti

Son güncelleme: 2026-11-21 (analist, D-000019)

## Şu anki yön

**H-0010 v1 (exploit, üst kart H-0003, D-000019):** mark altı kapanış izinin ayrık olaylarda tekrarı. 5m barlarda, çeyrek saate denk gelmeyen kapanışlarda perp işlem kapanışı mark'ın en az 50 bps altındaysa ve sembolde son 240 dakikada H-0003 olayı yoksa sembol long, evren short; 240 dk tut. Dört varyant: `thr` 0.005/0.008 x `entry_delay_bars` 0/3. İleri aday (0.005, 0), sonra (0.005, 3); 0.008 doz-tepki kontrolü. Tahmin: doğrulama Sharpe merkez 0,7 (-1,5..2,2), kapı olasılığı ~%15. Sonuç iki yönde de H-0003'ü etkiler: geçerse az bağımsız bahis şüphesi daralır, yeterli örneklemle kalırsa H-0003 ileri beklentisi düşürülür.

Codex taslağı (sabit sektör sepetlerinde 7 günlük momentum) kaydedilmedi: yalnız-fiyat sinyal, kilit büyüklük 30 sektörlük yayından dört dar sepete aktarılmış (D-000019).

Yeni fikrin üç ön koşulu sürüyor: (1) olay sıklığı kuruluşta bilinmeli (sıralama, geçmiş pencere yüzdeliği ya da yerel sonuçtan sayım; L-0021), doğrulamada en az ~20 bağımsız dönem. (2) Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005). (3) Kuruluş aritmetiğinden beklenen Sharpe 1,0'ın altındaysa kaydetme (L-0024); kilit büyüklük yerel bir sonuca ya da analistin kendisinin okuyabildiği, bu evrene ait bir kaynağa dayanmalı (L-0028, L-0030).

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m). Araştırma Sharpe 0,97, doğrulama +%8,4 (Sharpe 1,30), en iyi ay hariç +%3,0. İleri Sharpe beklentisi merkez 0,5 (-1,0..1,5).

## Açık şüpheler

**H-0010:**

1. Olayların bir kısmı H-0003 olaylarıyla aynı dalgaya düşer; geçiş tam bağımsız kanıt değildir.
2. Olay sayısı yerel sayımdan çıkarım (H-0003'ün 1,2-2 katı); sonuç kartında `exposure x 87264 / 48 < 20` ise ölçülemedi sayılır, eşik gevşetilmez.
3. 5m koşusu yavaş; dolum varsayımı H-0003 ile aynı zayıflığı taşır.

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
- Olay koşulu zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi.
- Doğrulama Sharpe tahmini negatifi içermeli; puanlanan varyant en iyi doğrulama Sharpe'lı olandır; bağımsız dönem sayısına bak (L-0017, L-0022).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Mutlak koşul yığmak olayı yok eder (L-0021); z-skoru eşiği sıklığı sabitlemez (H-0004).
- Zorunlu satış olayında giriş gecikmesini baştan tasarla (L-0020); ayna (short) tarafı ekleme (L-0010).
- Eşik sıkılaştıkça kazanç/maliyet artmalı (L-0019); doz-tepki varyantını baştan koy (L-0026).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Strateji yalnız kendi zaman dilimindeki barları ve `mark_close`'u görür; bar içi 1m ölçü isteyen fikir o zaman diliminde koşmak zorundadır.

## Sonraki adaylar ve açık konular

- **H-0010 sonucu gelince:** kapı, dönem sayısı ve doz-tepki sırasına göre karar; revizyonla eşik, tutma ya da dışlama penceresi ayarlanmaz.
- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **İnsan için (soru, yanıtsız):** Hyblock gelene kadar düşük olasılıklı tek koşuluk testler sürsün mü, yoksa yeni kayıt veri ya da evren genişleyene kadar beklesin mi? H-0006..H-0009 bu türdendi; dördü de kaldı.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- Kayıtsız adaylar:
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak.
  2. **Doğrudan gözlenen emilim:** emir defteri ya da tasfiye verisi gelirse.
  3. **Diğer aileler** (carry_funding, volatility, gün içi pairs): yalnız büyük kenarlı, sıklığı kuruluşta belli yapısal bir olay bulunursa.
  4. **Fonlama aralığı değişimi / fonlama sınırı olayları:** yapısal ama bu 20 sembolde çok nadir.
  5. **Evren genişlerse:** likidite riski primi, gösterge çıkışı etkisi ve sektör momentumu yeni hipotez olarak sınanabilir.
