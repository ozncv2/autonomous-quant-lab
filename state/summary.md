# Araştırma özeti

Son güncelleme: 2026-11-19 (analist, D-000002)

## Şu anki yön

Kayıtlı aktif hipotez yok. **H-0001** (positioning, kesitsel kalabalık-karşıtı sepet) kapıda kaldı ve öldürüldü. Sıradaki iş: farklı bir aileden yeni hipotez. Öncelik, getirisi yalnızca fiyat tahminine dayanmayan (fonlama taşıması) ya da olay bazlı ve işlem başına etkisi maliyetin (gidiş-dönüş yaklaşık %0,14) belirgin üstünde olan fikirlerde.

## Ne işe yaradı

- Henüz kapıyı geçen sonuç yok (6 deneme, 0 geçiş).
- Süreç olarak: harness, keşif betiğindeki araştırma sonucunu birebir tekrarladı (Sharpe 1,00–1,78); uygulama zinciri güvenilir.

## Ne işe yaramadı ve neden

### H-0001 (öldü, D-000002, RC-0001..RC-0006)

- Fikir: `global_account_ls_ratio` log z-skoruna göre en az kalabalık n sembol long, en kalabalık n sembol short; 1d, dolar-nötr, brüt 0,6, tampon bandı 3; W {21, 30, 45} x n {3, 5}.
- Sonuç: araştırma Sharpe 1,00–1,78 (net +%36 ile +%80); doğrulama Sharpe -1,00 ile -1,90 (net -%12 ile -%28). Altı varyantın hepsi negatif.
- Neden maliyet değil: doğrulamada ücret %3,9–6,2, fonlama %0,2–0,6; maliyet öncesi sonuç da yaklaşık -%7 ile -%21. Sinyalin işareti döndü.
- Bir bar gecikme doğrulamayı 6 varyantın 5'inde 6–12 puan iyileştirdi ama pozitife çevirmedi: zararın çoğu sinyalin ilk gününde.
- En büyük düşüş doğrulamada araştırmanın yaklaşık iki katı: n=3 için %26–34 (kapı sınırı %25), n=5 için %22–25.
- Tahmin: araştırma metrikleri ve işlem sayısı isabet; doğrulama Sharpe (-1,00; aralık 0,2–1,6), net getiri ve düşüş ıska. Yalnızca zayıflama bekledim, işaret dönüşünü aralığa almadım.
- Okuma: araştırmadaki Sharpe 1,5, 6 sinyal biçimi ve 30 komşu ayar arasından seçilmişti (IC yalnızca 0,015, deflated Sharpe 0,086). En yalın açıklama seçilim ve örneklem gürültüsü; kalıcı bir perakende-kalabalık primi görünmüyor.

### Keşif düzeyinde elenenler (araştırma bölgesi, harness dışı)

- Top trader pozisyon oranı eksi global hesap oranı farkı: maliyet sonrası Sharpe 0,27.
- Oranın ham seviyesi: BTC'ye karşı altcoin bahsine dönüşüyor.
- Oranın 24/72 saatlik değişimi: devir çok yüksek.
- Yalnızca fiyat sepetleri (7 günlük momentum, 1 günlük geri dönüş): maliyet sonrası başarısız.

## Dersler (aktif)

- L-0003: kesitsel kalabalık-karşıtı z-skoru sepeti örneklem dışında işaret değiştirdi; parametre varyantıyla yeniden denenmez.
- L-0004: araştırma bölgesindeki yarı-örneklem, komşuluk ve gecikme kontrolleri aynı 22 ayı paylaşır, bağımsız kanıt değildir. 10 aylık Sharpe'ın standart hatası yaklaşık 1,1; tahmin aralığı negatifi içermeli. Çok düşük IC (0,015) uyarı işaretidir.
- L-0002: tampon bandı devri yaklaşık yarıya indirir; maliyeti spec'ten önce hesapla.
- L-0001: 20 sembolde günlük yalnızca-fiyat kesitsel sepetleri maliyeti karşılamıyor.

## Sonraki hipotez için kurallar (bu sonuçtan)

- Keşif yalnızca öncül kontrolüdür: scratch'te tam strateji benzetimi ve parametre taraması yok (H-0001'de 36'dan fazla gizli deneme araştırma Sharpe'ını şişirdi).
- Kayıttan önce sinyal ile sonraki getiri arasındaki ilişki sıralamanın yalnızca uçlarında değil geneline yayılmış ve birkaç alt dönemde aynı işaretli olmalı; yine de bu yeterli kanıt sayılmaz.
- Doğrulama Sharpe tahmininin merkezi araştırma değerinin en çok yarısı, alt sınırı negatif olmalı.
- Eşit ağırlıklı dar sepetlerde (n=3) düşüş riski yüksek: daha geniş sepet ya da daha düşük brüt maruziyet.

## Açık konular

- Sonraki fikir adayları (kayıtlı değil):
  1. **carry_funding**: fonlama oranı dağılımıyla kesitsel taşıma; getiri kısmen nakit akışı (fonlama) olduğundan fiyat tahminine daha az bağlı. Öncül: fonlama farkı fiyat kaymasıyla silinmiyor mu?
  2. **liquidation / open_interest**: sert fiyat hareketi + düşen OI + taker hacim sıçraması ile tasfiye vekili, ardından geri dönüş; 1h–4h, olay bazlı. Gerçek tasfiye verisi yok, vekil kullanılacak.
  3. **basis**: trade–mark fiyat sapması.
- Positioning ailesine dönülürse: önce kalabalık z-skorunun son getirilerden arındırılmış hali için araştırma bölgesinde öncül kontrolü (araştırmada 7 günlük momentumla sıra korelasyonu 0,28 idi; işaret dönüşünün olası ama doğrulanmamış nedeni kısa vadeli momentum/geri dönüş rejimine bağımlılık). İşareti çevirmek doğrulamaya uydurma olur, yapılmayacak.
- İnsan için not: engel ya da harness hatası yok; park edilen iş yok.
