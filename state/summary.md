# Araştırma özeti

Son güncelleme: 2026-11-21 (analist, D-000015)

## Şu anki yön

**H-0008 v1 kayıtlı (D-000015, Codex taslağı): 24 saatlik fiyat değişimi göstergesinden çıkan eski hareket.** 1h; 48 saatte bir, önceki günün iki yarısından farkı büyük olanda en uç ikişer sembol; fark geçmiş 63 planın üst çeyreğindeyse 24 saat sonra eski kaybedenler long, kazananlar short, 15 saat. İleri aday `ana24`; `genis24` doz-tepki, `plasebo192` zamanlama kontrolü. Ön koşul (3) dar anlamda sağlanmıyor: Sharpe ~1,45 senaryosu yayımlanmış katsayının tam aktarımına dayanıyor, L-0001'deki günlük geri dönüş sepetinin brütü ise negatif. Fikir yalnız etki en uç hareketlerde yoğunlaşıyorsa geçer; merkez beklenti Sharpe ~0. Kapıdan kalırsa revizyon yok, öldür. Terfi için `ana24` dönem başına getiride iki kontrolü de aşmalı.

**H-0007 öldürüldü (D-000014).** Çiftler ailesi günlük ufukta kapandı. Beklenen Sharpe aritmetiğindeki kilit büyüklük yerel bir sonuca (RC, ders) ya da bu evrene yakın bir kaynağa dayanmıyorsa ön koşul (3) sağlanmış sayılmaz. Yayımlanmış katsayıyı kullanmadan önce yerel derslerle tutarlılığını sına (H-0008'de L-0001 ile çelişti).

Yeni fikrin üç ön koşulu: (1) olay sıklığı kuruluşta bilinmeli: eşik sıralamayla ya da geçmiş pencere yüzdeliğiyle tanımlanır (L-0021); doğrulamada en az ~20 bağımsız dönem. (2) Kenar yastığı sıklığı yok eden koşuldan gelmemeli (H-0005). (3) Kuruluştaki aritmetikten beklenen Sharpe kapı eşiğinin (1,0) altındaysa kaydetme (L-0024).

Pozisyon izleriyle (OI, taker payı, hesap payı) zorunlu akış arama çizgisi Hyblock tasfiye verisine kadar kapalı (L-0019). Kenar/maliyet oranı en az ~2 beklenmeli.

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m; perp işlem kapanışı mark kapanışının en az 50 bps altındaysa sembol long, evren short). Araştırma Sharpe 0,97, doğrulama +%8,4 (Sharpe 1,30), en iyi ay hariç +%3,0. İleri Sharpe beklentisi merkez 0,5 (-1,0..1,5).

## Ne işe yaradı

- **Tek kapı geçişi: H-0003 / RC-0016.** Dört varyantın sekiz bölge sonucu da pozitif.
- Ayırt edenler (L-0016): zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı.
## H-0003 için kalan şüpheler (insan için)

1. Bağımsız bahis az: doğrulamada 21 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
2. Doğrulama kârının %64'ü tek ayda; sembol dökümü yok.
3. Kardeş varyant (4 bar) zayıf: en iyi ay hariç -%3,0 (L-0018).
4. Dolum: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test dönem sayısıyla değerlendirilir (en az 20 dönem, ~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaramadı ve neden

- **H-0007** (D-000014): 1h, işlem sayısı liderinden takipçilere 24 saatlik aktarım, 4'e 4. Doğrulama Sharpe -1,03 ve -0,46; kazanç/maliyet lider hareketi büyükken yükselmedi (L-0025, L-0026). Yeniden kaydedilmez.
- **H-0006** (D-000012): likidite riski primi, beta eşleşmiş 4'e 4 sepet, 8 günlük takvim. Araştırma net -%1,4, doğrulama Sharpe 0,87, en iyi ay hariç -%4,2; eksik olan prim (L-0023, L-0024). Yeniden kaydedilmez.
- **H-0005** (D-000010): 15m'de yüksek hacimli taker satışına rağmen düşmeyen sembol long, evren short. Bölge başına tek olay dönemi: kenar ölçülemedi (L-0021, L-0022).
- **H-0004** (D-000008): 15m'de sert düşüş + long hesap payı ve OI düşüşünde sembol long, evren short. Sekiz varyantta doğrulama Sharpe -3,4..0,10; maliyet öncesi kazanç en çok maliyete eşit. Yeniden kaydedilmez.
- **H-0002** (D-000004): geniş tabanlı -3 sigma saat sonrası sepet long. Doğrulama Sharpe -0,73/-1,54; boğa örneklemi ürünü.
- **H-0001** (D-000002): hesap L/S z-skoruna göre günlük kalabalık-karşıtı sepet. Araştırma Sharpe 1,0-1,8, doğrulama -1,0/-1,9.
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Maliyet aritmetiğinden elenenler (D-000007): fonlama ödeme saati etkisi; çeyrek saat etkisi; top trader - tüm hesap ayrışması; OI boşalması sonrası toparlanma.

## Kurallar (önceki sonuçlardan)

- Piyasa-nötr ya da yön-simetrik kur.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; etki en az ~50 bps/işlem.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini: aralık negatifi içermeli (alt sınır en az -1,2..-1,5); puanlanan varyant en iyi doğrulama Sharpe'lı olandır, seçilim payı ekle; bağımsız dönem sayısını (exposure x bar / hold_bars) düşün.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Olay sıklığını kuruluşta sabitle (geçmiş pencere yüzdeliği ya da dönem başına en uç k olay); z-skoru eşiği sabitlemez (H-0004), mutlak koşul yığmak olayı yok eder (L-0021). Kapının işlem sınırları 5 olayla dolar: dönem sayısına bak (L-0022).
- Zorunlu satış olayında ilk 15 dakikada göreli düşüş sürüyor (L-0020): giriş gecikmesini baştan tasarla.
- Ayna (short) tarafı olay stratejisine ekleme: iki kez boş ya da zararlı çıktı (L-0010, L-0020).
- Eşik sıkılaştıkça kazanç/maliyet oranı artmalı; artmıyorsa koşul bilgi taşımıyor (L-0019).
- Yayımlanmış primi bu 20 likit sözleşmeye taşıma payı varsayımdır (L-0023).
- Mekanizma bir büyüklükle ölçekleniyorsa koşullu (doz-tepki) varyantı baştan koy (L-0026).

## Açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **İnsan için (soru):** ücretsiz veride üç ön koşulu birlikte sağlayan kayıtsız fikir kalmadı (D-000015). Hyblock gelene kadar H-0008 gibi düşük olasılıklı, kontrollü tek koşuluk testler sürsün mü, yoksa yeni kayıt veri ya da evren genişleyene kadar beklesin mi?
- **H-0008:** makaledeki sayılar doğrulanamadı (PDF okunamadı); yalnız varlığı ve özeti doğrulandı.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak, girişi sonradan geciktirmek.
- Sonraki fikir adayları (kayıtlı değil):
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak.
  2. **Doğrudan gözlenen emilim:** emir defteri ya da tasfiye verisi gelirse; H-0005'in mum vekili yeniden kaydedilmez.
  3. **Diğer aileler** (carry_funding, volatility, gün içi pairs): yalnız büyük kenarlı, sıklığı kuruluşta belli yapısal bir olay bulunursa. D-000015'te elenenler: aşırı negatif fonlamalı sembolü short tutmak (L-0011'in aynası, iki sembole bağlı), kesitsel taker akışı (L-0014, beklenen net Sharpe ~0,5).
  4. **Fonlama aralığı değişimi / fonlama sınırına dayanma olayları:** yapısal ama bu 20 sembolde çok nadir.
  5. **Evren genişlerse:** likidite riski primi geniş kesitte yeni hipotez olarak sınanabilir.
