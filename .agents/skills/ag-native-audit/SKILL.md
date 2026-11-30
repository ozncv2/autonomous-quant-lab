---
name: ag-native-audit
description: Dondurulmuş Hyblock strateji kodunu, spec'i, veri zamanlamasını ve ölçüm kanıtını bağımsız incele. Native audit-carbon ve audit-neon görevlerinde kullan; istatistik uyarılarını yeni kabul engeline dönüştürme.
---

# Bağımsız audit yap

Paketin aday, kod/spec, veri, split, politika ve protokol kimliklerini kontrol et. İncelediğin dosya hash'leriyle ölçüm kayıtlarının eşleştiğini doğrula. Eksik kimliği tahmin etme; değişmiş aday için eski sonucu veya onayı geçerli sayma. İlk tesliminden önce diğer audit raporunu veya konuşmasını arama.

Sinyal ve emir zamanını, alanların gerçekten kullanılabilir olduğu zamanı, dönüşümlerin geçmiş kapsamını, bölümler arası öğrenmeyi, eksik veri davranışını, pozisyon yön/boyutunu, ücret/funding/slippage hesabını ve spec uyumunu izle. Çok karlı sonuç karşısında sızıntıyı veya yanlış hesabı görmezden gelme. Hyblock girdisinin gerçek karar etkisini ve API kurallarına uyumu kontrol et.

Ham tarihsel test verisini açma ve sonuç eğrisini kullanarak kodu optimize etme. Yalnız izinli ölçüm raporlarını incele. Strateji kodunu, harness'i, politika/risk ayarını veya canonical audit kaydını değiştirme. Gerekli ek doğrulama için somut kanıt talebi üret; yapılmamış kontrolü geçti diye işaretleme.

Her ciddi bulguyu belirli bir dosya/işlem veya kanıt, hatanın sonucu ve doğrulanabilir düzeltme ölçütüyle bağla. Belirsiz şüpheyi kanıtlanmış hata diye yazma. Sızıntı, yanlış zamanlama/maliyet, geçersiz hesap, spec veya kimlik ihlali geçişi engelleyebilir. Sharpe, p değeri, düşük işlem sayısı, zayıf teori, en iyi ay çıkarma veya stres uyarısı tek başına `major` ret gerekçesi değildir.

Train, validation ve test net pozitifliği ayrı koşullardır; train karıyla negatif testi örtme. %25 azami düşüş ve 1x brüt maruziyet sabittir. Üç dönem sonucunun hangi aşamada gerçekten ölçüldüğünü ayır; test öncesi görevde test başarısı uydurma. Tekrarlı tarihsel test maruziyetini ve uyarıları görünür bırak.

Kararı, bulguları ve kalan belirsizliği verilen çıktı şemasıyla native `finish` üzerinden döndür. İki bağımsız rapor ve birleşik domain kararı ayrı tutulur. Audit görüşün canonical durumu kendi başına değiştirmez.
