# Araştırma özeti

Son güncelleme: 2026-11-16 (analist, D-000001)

## Şu anki yön

İlk hipotez kayıtlı: **H-0001** (aile: positioning, mod: explore), spec v1 geliştiriciyi bekliyor. Henüz harness sonucu yok; aşağıdaki sayılar yalnızca araştırma bölgesindeki keşif betiklerinden gelir ve yukarı yanlıdır.

## H-0001: perakende hesap kalabalığına karşı kesitsel long/short

- Sinyal: `global_account_ls_ratio` logaritmasının kendi son W günlük geçmişine göre z-skoru. En düşük n sembol long, en yüksek n sembol short; 1d bar, dolar-nötr, brüt 0,6.
- Tampon bandı: sembol ilk n+3 içinde kaldıkça tutulur. Parametreler: W {21, 30, 45} x n {3, 5} = 6 varyant.
- Mekanizma: hesap sayısı bakımından long kalabalığı = küçük hesaplar long, büyük hesaplar short. Kaybeden taraf zayıf sermayeli perakende.
- Keşif (brüt 1,0): W=30, n=5, tampon 3 için maliyet sonrası Sharpe 1,55, iki yarı 1,74 / 1,32, en büyük düşüş %17, bir gün gecikmeyle 1,33. Komşu 30 ayarın 29'u pozitif.
- Tahmin: araştırma Sharpe 1,0–1,9; doğrulama Sharpe 0,2–1,6 (merkez 0,8); kapıyı geçme olasılığı yaklaşık %30.

## Ne işe yaramadı (keşif düzeyinde, harness sonucu değil)

- Top trader pozisyon oranı eksi global hesap oranı farkı: maliyet sonrası Sharpe 0,27.
- Oranın ham seviyesi: BTC'ye karşı altcoin bahsine dönüşüyor, ikinci yarıda etkisiz.
- Oranın 24/72 saatlik değişimi: devir çok yüksek, maliyet sonrası negatif ya da sıfır.
- Yalnızca fiyat sepetleri (7 günlük momentum, 1 günlük geri dönüş): maliyet sonrası başarısız.

## Dersler

- Sıralama sepetlerinde tampon bandı devri yaklaşık yarıya indiriyor; maliyeti spec'ten önce hesapla.
- Harness'ta bar içi stop yok; "işlem" aynı işaretli kesintisiz pozisyon dönemidir; ağırlık değişmedikçe maliyet yok.

## Açık konular

- H-0001 harness'ta keşif sonucunu tekrarlıyor mu? Araştırma Sharpe < 0,7 çıkarsa önce uygulama farkını soruştur.
- Yalnızca maliyet stresi/gecikme başarısızsa tek revizyon: daha geniş tampon veya daha seyrek dengeleme. Pencere ve sepet boyutu doğrulamaya göre ayarlanmaz.
- Sonraki fikir adayları (henüz kayıtlı değil, farklı aile): OI değişimi + fiyat hareketiyle tasfiye vekili sonrası geri dönüş (liquidation / open_interest); fonlama dağılımı ile kesitsel taşıma (carry_funding); trade–mark bazı sapması (basis). Zaman serisi pozisyonlanma (tek sembolde kalabalık z-skoru ile yönlü işlem) H-0001'in sonucuna göre değerlendirilecek.
