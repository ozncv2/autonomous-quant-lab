# H-0062: üç tarihsel dönemde net pozitif aday

Durum: historical_only.

Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.

Aday: 6e98e61336044b68e1f8b29b5574f58fa466d063ccf5183357c8161b4d3dc0a7
Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb.
Kaydedilmiş farklı test adayları: 18.

| Bölüm | Net getiri | Azami düşüş |
|---|---:|---:|
| research | 0.0065656072 | 0.11588191 |
| validation | 0.1313422 | 0.048424192 |
| test | 0.01705569 | 0.045950344 |
| combined | 0.15819266 | 0.11588191 |

Uyarılar: trades_total, trades_validation, research_observations, validation_observations, validation_block_p_value, test_observations, test_block_p_value

## Tekrar üretim

`python -m lab.native.publish reproduce H-0062`

Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.
