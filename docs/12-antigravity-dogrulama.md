# Antigravity native uygulama doğrulaması

Bu kayıt `antigravity-native` branch'inin 30 Kasım 2026 tarihli uygulama teslimine aittir. Gerçek piyasa karlılığı veya canlı Antigravity kabulü sonucu değildir.

## Yerel test sonucu

Python **3.13.5**, Linux ortamında tam test paketi çalıştırıldı: **816 test geçti**, sıfır hata, sıfır başarısızlık. Bunların **231** tanesi native sistem testidir; kalanlar ortak çekirdeğin mevcut regresyon testleridir. Süre 178.06 saniyedir.

```bash
python -m pytest -o addopts='' -q
```

Doğrulanan kaynak kimliği (`lab.native.settings.source_identity`): `8d2b6388ad572471d9ddb42cbfb795e06fe6e7a4c2d2c5095072c541582765be`.

## Doğrulanan davranışlar

| Alan | Kanıt |
|---|---|
| Başarı akışı | Sentetik Hyblock verisinde gerçek Python leakcheck, backtest ve holdout alt süreçleri; iki bağımsız audit teslimi; üç dönemde net pozitif ölçüm; `qualified_historical`; değişmez ürün paketi; sonraki araştırma turu |
| Native workflow sözleşmesi | Kayıtlı script'in üst düzey await ile çalıştırılması; native fonksiyon ve model yanıtlarının kontrollü taklidi; görev, çıktı, hash, yol ve terminal receipt doğrulaması |
| Sürekli araştırma | Karsız aday, aday çıkmaması, bozuk model çıktısı, tekrarlanan syntax/statik hata ve açıklama döngüsünden sonra yeni iş; STOP ile yeni işlerin durması |
| Kesinti ve tekrar | SQLite kuyruk ve apply journal; kısmi ledger/sonuç yazımından toparlanma; ölü Python worker'ın sınırlı tekrarı; aynı tarihsel testte ikinci exposure oluşmaması; belirsiz native worker'ın slotunun tutulması |
| Pratik kabul | Train, validation ve testin ayrı net pozitifliği; birleşik izleme dahil %25 düşüş ve 1x brüt maruziyet sınırı; Sharpe, örneklem, p değeri ve stresin uyarı kalması |
| Hyblock ve veri zamanlaması | Stratejide Hyblock beyanı ve gözlenen sinyal etkisi; gelecek sızıntısı kontrolleri; ücretsiz CSV/JSON kaynağının gerçek `available_ts` ile yüklenmesi ve sürümlenmesi |
| Bağımsız kurulum | Tam ayrı clone kontrolü; fiziksel arşiv kopyası ve hash; kaynak dosyaların korunması; kopya checkpoint'i; ayrı veri/runtime; altı filtrelenmiş lane |
| Yayın | Yalnız bilimsel kayıt ve ürün dosyalarının commit edilmesi; `antigravity-native` dışında yayın reddi; force push olmaması; ağ hatasında araştırmanın sürmesi |
| Uzun kampanya | H-10000 ve R-1000000 sınır geçişleri; tüm geçmişte tekrar/benzerlik araması; boyutu sınırlı kanıt paketi ve ilgili eski derslerin geri çağrılması |

Sekiz skill'in frontmatter kontrolü, Bash syntax kontrolü, Python derleme kontrolü ve `git diff --check` tamamlandı. Runtime bağımlılıkları `requirements-native.txt`, test bağımlılıkları `requirements-native-dev.txt` içinde sabitlendi.

## İlk gerçek kurulumda doğrulanacak alan

Bu ortamda kullanıcının gerçek üç yıllık Hyblock arşivi, Antigravity App hesabı ve native conversation araçları bağlı değildi. Model kalitesi, abonelik kotası, gerçek model/efor mirası, native izinler ve App üzerinde kesintisiz çalışma ölçülmedi. Windows PowerShell başlatıcısı Linux ortamında çalıştırılmadı.

`ag-native-bootstrap`, gerçek App'te altı normal konuşmayı ve izin/smoke kanıtlarını kurar. `preflight --strict` bunlar tamamlanmadan sidecar'ı etkinleştirmez. Eksik capability veya doğrulanamayan terminal durumu başarı diye kaydedilmez; dış model sağlayıcısına geçilmez.

Başlangıç: [ANTIGRAVITY_START.md](../ANTIGRAVITY_START.md). Ayrıntılar: [native başlatma kılavuzu](11-antigravity-baslatma.md).
