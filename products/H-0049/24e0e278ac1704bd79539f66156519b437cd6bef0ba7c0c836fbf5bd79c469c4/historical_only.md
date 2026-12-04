# H-0049: üç tarihsel dönemde net pozitif aday

Durum: historical_only.

Bu ürün, tekrar kullanılan tarihsel train/validation/test dönemlerine aittir. Bağımsız ileri sınav, doğrulanmış canlı başarı veya çalışan canlı Hyblock veri beslemesi iddiası taşımaz.

Aday: 24e0e278ac1704bd79539f66156519b437cd6bef0ba7c0c836fbf5bd79c469c4
Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb.
Kaydedilmiş farklı test adayları: 13.

| Bölüm | Net getiri | Azami düşüş |
|---|---:|---:|
| research | 0.040833966 | 0.076739139 |
| validation | 0.084194423 | 0.044651688 |
| test | 0.011712306 | 0.03242631 |
| combined | 0.14168332 | 0.076739139 |

Uyarılar: trades_total, trades_validation, validation_block_p_value, test_observations, test_block_p_value

## Tekrar üretim

`python -m lab.native.publish reproduce H-0049`

Komut aynı checkout ve mühürlü veri sürümünde aday kimliğini doğrular, deterministik hesabı tekrar yapar ve kayıtlı metriklerle karşılaştırır. Yeni bir araştırma denemesi, bağımsız test veya canlı emir oluşturmaz. Veri ve çalışma ortamı pakete kopyalanmaz.
