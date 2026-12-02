# H-0034: üç tarihsel dönemde net pozitif aday

Durum: historical_only.

Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.

Aday: 0ee64be094d3c0227c3c947a02dad4c2d4119794cca478d57d945a536131ed53
Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb.
Kaydedilmiş farklı test adayları: 5.

| Bölüm | Net getiri | Azami düşüş |
|---|---:|---:|
| research | 0.016802816 | 0.097117016 |
| validation | 0.12838327 | 0.046595559 |
| test | 0.064421062 | 0.035786403 |
| combined | 0.22125636 | 0.097117016 |

Uyarılar: trades_total, trades_validation, validation_block_p_value, test_block_p_value

## Tekrar üretim

`python -m lab.native.publish reproduce H-0034`

Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.
