---
name: ag-native-data
description: Hyblock merkezli hipotez için ücretsiz yardımcı veri kaynağını araştır, kapsam ve kullanılabilirlik zamanını doğrula ve desteklenen bildirimli kaynak tanımını üret. Native data-neon veri keşfi veya kaynak eşleme görevlerinde kullan.
---

# Ücretsiz veri ihtiyacını çöz

Paketin somut veri ihtiyacını, mevcut kataloğunu, izinli ağ kapsamını ve çıktı şemasını oku. Yeni veri kendi başına amaç değildir; hangi hipotez veya az denenmiş Hyblock ailesine katkı verdiğini açıkla. Var olan arşivi ve eski veri sürümlerini değiştirme.

Önce kaynağın resmi dokümanını ve gerçekten erişilen örnek veriyi incele. Ücretsiz erişim, kullanım koşulları, sembol/tarih kapsamı, granülerlik, zaman dilimi, rate limit, eksik veri ve revizyon davranışını kanıtıyla kaydet. Erişilemeyen geçmişi veya sütunu var sayma. Ücretli plan, yeni Hyblock aboneliği, ücretli API anahtarı veya otomatik ödeme açma. Kaynak uygun değilse yalnız bu bağımlılığı kapat; kullanılabilir diğer araştırmaları durdurma.

Olay zamanı, yayın/kullanılabilirlik zamanı ve son revizyon zamanını ayır. Nihai revize seri geçmişte biliniyormuş gibi kullanılmasın. Kullanılabilirlik zamanı doğrulanamayan alan için erken erişim uydurma. Join ve eksik veri politikasını açıkça belirt. Yardımcı veri, eksik Hyblock alanının yerine sessizce geçirilmez.

Verilen `FreeSource` şemasının desteklediği bildirimli kaynak tanımını döndür. Serbest Python adaptörü, yeni parser kodu veya shell komutu üretme; desteklenmeyen biçimi uygunmuş gibi gösterme. Dosya yazma, indirme kodunu burada çalıştırma, canonical veri kataloğunu değiştirme veya release üretme. Deterministik katman kayıtlı importer ile kaynak erişimini ve checksum/kapsam/şema kontrollerini tamamlayıp ayrı veri sürümünü oluşturur. Ağ erişimi yalnız inceleme ve doğrulanmış kapsam için kullanılır. Hesap, kimlik doğrulama veya ödeme gerektiren kaynak yerine erişilebilir başka kaynağı değerlendir; hiçbirini bulamazsan açık unavailable sonucu ver.

Kaynak URI'si, alan eşlemesi, zaman anlamı, beklenen kapsam, erişim/kalite engeli ve tekrar üretim bilgisini şemaya uygun ver. Ölçülmemiş kaliteyi geçti diye gösterme. Hedef strateji Hyblock girdisini kullanmaya devam etsin; ücretsiz veriyle tamamen başka bir ürün üretme. Sonucu native `finish` ile döndür.
