---
name: ag-native-protocol
description: Hyblock strateji fikrini dondurulabilir deney ve uygulama sözleşmesine çevir. Native protokol, spec hazırlama veya ölçüm talebi görevlerinde kullan; yeni istatistiksel kabul kapısı oluşturma.
---

# Deney sözleşmesini belirle

Paketin hipotezini, veri kataloğunu, mevcut şemayı ve `practical_historical_v1` politikasını birlikte oku. Yalnız paketin izin verdiği alanları doldur; mevcut JSON şemasını genişletme. Belirsiz “uygun eşik”, “güçlü sinyal” veya “gerektiğinde çık” ifadelerini geliştiricinin tek anlamda uygulayacağı kurala çevir.

Sinyal girdilerini ve dönüşümleri, gerçek kullanılabilirlik zamanını, emir anını, yön ve pozisyon boyutunu, çıkışı, warm-up geçmişini, ücret/funding/slippage modelini ve eksik veri davranışını tanımla. Etiket veya gelecekte öğrenilmiş parametre kullanma. Train içi seçim, validation ve dondurulmuş tarihsel test sınırlarını paketin sabit `split_id` değeriyle koru; aday tarihinin test döneminden önce olmasını isteme ve yeni ileri pencere bekletme.

Gözlem birimini, bağımlılık/gruplama varsayımını, sınırlı parametre ailesini, aday deneme sırasını, teknik retry ile yeni bilimsel aday farkını ve ölçüm kimliklerini belirt. Spec revizyonu en fazla 10, parametre kombinasyonu en fazla 30 olan mevcut aday sınırlarını büyütme. Toplam kampanya için hipotez veya tur sınırı koyma.

Kabulü her tarihsel dönemde ayrı net pozitif getiri, sabit risk sınırları ve geçerli uygulama/hesap olarak yaz. P değeri, örneklem, Sharpe ve stres sonuçlarını raporlanacak uyarılar olarak tut. Bunları `kill_criteria` veya başka alan üzerinden dolaylı zorunlu kapıya çevirme. Zorunlu ölçüm üretilemiyorsa eksikliği açıkça kaydet.

Hyblock girdisinin hedef stratejide gerçek etkisini ve mümkünse aynı girdisiz teşhis kontrolünü belirt. `hb_liquidation` gibi 50M–122M satırlık ham Hyblock tablolarını kullanan sözleşme/pseudocode tariflerinde 12 GiB swapsız worker bellek sınırını koruyacak dilimli/akışlı (chunked) indirgeme iste; tam tablo üzerinde eşzamanlı çok sayıda 64-bit kopya ve tek parça `lexsort` zorunlu kılma. Teşhis/negatif kontrolü üretim adayı veya promosyon listesi gibi sunma. Sonucu native `finish` ile verilen şemada döndür; spec veya state dosyasına doğrudan yazma.
