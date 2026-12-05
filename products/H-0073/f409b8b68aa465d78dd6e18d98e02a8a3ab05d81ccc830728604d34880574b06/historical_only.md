# H-0073: üç tarihsel dönemde net pozitif aday

Durum: historical_only.

Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.

Aday: f409b8b68aa465d78dd6e18d98e02a8a3ab05d81ccc830728604d34880574b06
Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb.
Kaydedilmiş farklı test adayları: 21.

| Bölüm | Net getiri | Azami düşüş |
|---|---:|---:|
| research | 0.11667377 | 0.041265565 |
| validation | 0.065107987 | 0.034173139 |
| test | 0.04469258 | 0.027474592 |
| combined | 0.24253453 | 0.041265565 |

Uyarılar: trades_total, validation_block_p_value, test_block_p_value

## Tekrar üretim

`python -m lab.native.publish reproduce H-0073`

Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.
