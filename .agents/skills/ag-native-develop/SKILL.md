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

Birleşik `verify_backtest` (P4A) uyumluluğu: yeni strateji kodunu `p4a_eligibility` denetiminden geçecek biçimde yaz. Modül seviyesinde yalnız izinli `import`, `def` ve saf sabit atamaları kullan; `PROFILES` / `PROFILE_CFG` gibi profil sözlüklerini ya saf sabit literal/comprehension ile tanımla ya da `target_weights()` içinde yardımcı fonksiyonla oluştur (modül seviyesinde fonksiyon çağrısı, `class`, `for` veya `if` kullanma). Sırasız `set` üzerinde doğrudan döngü veya comprehension kurma (`tuple`/`list`/`sorted` kullan), `random` modülünü import etme ve modül seviyesi koleksiyonları değiştirme.

Sonuç-eşdeğer hızlı büyük-tablo taraması: `target_weights()` tek çekirdekte yüzlerce kez çağrılır; `ctx.hyblock()` zaten `pd.Categorical` (`symbol`, `exchange`, `variant`), `int64` (`ts`, `available_ts`), `float64` (değerler) ve artan sıralı `available_ts` verir. Kategori eşleme tablosunu (`lut`) döngü dışında `.cat.categories` üzerinden tek seferde kur, eksik kategori kodu `-1` için `lut` indekslemeden önce `codes >= 0` maskesi uygula; chunk içinde `pd.factorize`, tam DataFrame dilimleme (`rows.iloc[st:en]`) ve zaten sayısal sütunlarda gereksiz `pd.to_numeric` yerine sütunların `to_numpy(copy=False)` görünümünü doğrudan dilimle. Minimum gözlem, tazelik, donma, medyan, bozuk veri maskesi ve durum taşıyan küçük döngüleri spec'le birebir koru; basit bar indirgemelerinde `on_bars` veya `NaN` filtrelenmiş deterministik vektörel indirgeme kullan (tekrarlı indekslere genel `out[idx] = val` ataması yapma).
