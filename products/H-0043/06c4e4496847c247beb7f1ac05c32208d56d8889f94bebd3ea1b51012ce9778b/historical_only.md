# H-0043: üç tarihsel dönemde net pozitif aday

Durum: historical_only.

Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.

Aday: 06c4e4496847c247beb7f1ac05c32208d56d8889f94bebd3ea1b51012ce9778b
Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb.
Kaydedilmiş farklı test adayları: 10.

| Bölüm | Net getiri | Azami düşüş |
|---|---:|---:|
| research | 0.021573093 | 0.067198092 |
| validation | 0.091842169 | 0.049775895 |
| test | 0.022200688 | 0.059262263 |
| combined | 0.14015915 | 0.067198092 |

Uyarılar: validation_block_p_value, test_block_p_value

## Tekrar üretim

`python -m lab.native.publish reproduce H-0043`

Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.
