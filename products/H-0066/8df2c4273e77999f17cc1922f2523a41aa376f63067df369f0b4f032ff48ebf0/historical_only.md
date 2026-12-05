# H-0066: üç tarihsel dönemde net pozitif aday

Durum: historical_only.

Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.

Aday: 8df2c4273e77999f17cc1922f2523a41aa376f63067df369f0b4f032ff48ebf0
Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb.
Kaydedilmiş farklı test adayları: 19.

| Bölüm | Net getiri | Azami düşüş |
|---|---:|---:|
| research | 0.050586411 | 0.055943518 |
| validation | 0.13751728 | 0.032671186 |
| test | 0.016811438 | 0.039248871 |
| combined | 0.21515088 | 0.055943518 |

Uyarılar: validation_block_p_value, test_block_p_value

## Tekrar üretim

`python -m lab.native.publish reproduce H-0066`

Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.
