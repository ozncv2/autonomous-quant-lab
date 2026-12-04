---
name: ag-native-develop
description: Dondurulmuş Hyblock strateji spec'ini verilen API ve çıktı şemasına uygun kaynak koduna dönüştür. Native developer-neon uygulama veya aday düzeltme görevlerinde kullan; canonical dosyaları doğrudan değiştirme.
---

# Strateji kodunu üret

Görev paketindeki spec, aday kimliği, StrategyContext/API sözleşmesi, izinli örnekler, hata raporu ve çıktı şemasını oku. Spec'i sessizce yorumlayıp başka stratejiye çevirme. Belirsiz veya eksik zorunlu girdi varsa şemanın izin verdiği biçimde somut engeli bildir.

İstenen kaynak dosyalarını yalnız çıktı şemasının kaynak metni alanlarında döndür. Canonical clone'a, staging dizinine, registry/state/queue'ya, workflow veya receipt'e doğrudan yazma. Geçmiş test dosyalarını, başka lane girdilerini veya A sistemini okuma. Model API çağrısı, CLI wrapper, ağ indirmesi, gizli subprocess veya dinamik kod yürütme ekleme. Verilen strateji API'sinin sınırları içinde kal.

Sinyali yalnız emir anında bilinebilen değerlerle üret. Resample, join, forward-fill, rolling, shift ve öğrenilmiş dönüşümlerin zaman anlamını kontrol et. Negatif shift, tam dönem normalizasyonu, gelecek doldurma veya test üzerinden parametre seçimi yapma. Pozisyon boyutu ve çıkış kuralları spec'le aynı olsun; 1x brüt maruziyet sınırını koru. Ücret, funding ve slippage hesabını harness'ten kaçıran özel sonuç hesabı ekleme.

İstenen düzeltmeyi ilgili kusurla sınırla. Önceki hata için küçük ve anlamlı bir regresyon önerisini şema izin veriyorsa kaynak metni olarak döndür; korunan çekirdeği veya genel testleri değiştirerek kusuru gizleme. Yerel çalıştırma yetkisi verilmemişse testleri çalışmış gibi raporlama. Derleme, harness ve metrikler deterministik kontrol katmanının kanıtına dayanır.

Gerçekte olmayan bir API, sütun veya dataset yerine tahmini isim kullanma. Strateji en az bir Hyblock girdisini kararında kullanmalı. Aynı girdisiz kontrol yalnız teşhistir. Çıktıyı native `finish` ile verilen şemada döndür; başlık, Markdown kod çiti veya şema dışı açıklama ekleme.

Ön doğrulama sözleşmesi: yalnız izinli sayısal/standart importları (`numpy`, `numpy.linalg`, `numpy.fft`, `numpy.random`, `numpy.typing`, `pandas`, `pandas.api.types`, `math`, `statistics`, `typing`, `dataclasses`, `functools`, `itertools`, `collections`, `collections.abc`, `lab.harness.api`) kullan, `DATASETS` içinde spec'teki bir `hb_` girdisini bildir ve `ctx.hyblock()` ile oku. Paket `previous_implementation_failure` içeriyorsa önceki mekanik kaynak hatalarını aynı dondurulmuş spec'e sadık kalarak düzelt. `hb_liquidation` gibi on milyonlarca satırlık Hyblock tablolarında worker cgroup bellek tavanını (12 GiB, swapsız) aşmamak için aynı anda çok sayıda tam-tablo 64-bit dizi kopyası üretme; strateji ekonomisini değiştirmeden sınırlı satır dilimleri (2M–4M chunk), kategorik `.cat.codes` ve ara temizleme kullan.
