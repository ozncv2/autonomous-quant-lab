# Antigravity native uygulama doğrulaması

Bu kayıt `antigravity-native` branch'inin 30 Kasım 2026 tarihli uygulama teslimine, ilk kurulum ve ortam/disk düzeltmelerine aittir. Gerçek piyasa karlılığı veya canlı Antigravity kabulü sonucu değildir.

## Ortam ve disk sınırının doğrulaması

B, ilk bootstrap öncesinde de `LAB_DATA_DIR` ve `LAB_LOCKED_DIR` süreç değerlerini kullanmaz; veri yolu seçimi kendi config ve değişmez kurulum kaydından yapılır. Eski A/ortak çekirdeğin environment önceliği korunmuştur. Yalnız bu iki değişkenin process ve Windows User/Machine kapsamları salt okunur denetlenir. Kalıcı tanım veya tamamlanamayan registry okuması `host_policy_required` üretir; hiçbir User/Machine değişkeni oluşturulmaz, silinmez veya değiştirilmez.

G yolları native kaynak/hedef, runtime, receipt, manifest, interpreter ve ilgili alt süreç girişlerinde erişimden önce reddedilir. Fiziksel dizin denetimi symlink/junction hedefini takip etmez; POSIX venv'in son interpreter symlink'i hedef denetimiyle desteklenir. B'nin clone kontrolü yalnız kendi `.git` metadata'sını okur; dış worktree kaydına gitmez. Yerel Git config yönlendirmeleri yayın alt süreci başlamadan denetlenir. A'nın bildirilen G worktree'si okunmamış, taşınmamış, silinmemiş veya prune edilmemiştir.

İki platform başlatıcısı ortak `scripts/native_setup.py` kullanır. `-E -S -B` ile çalışan ilk politika kontrolü venv, pip ve veri kopyasından öncedir. Worker ve sidecar `-E -s -B` ile başlar; temp/cache dizinleri B runtime alanında hazırlanır. Alt süreç ortamı ayrı sözlüktür; parent environment değiştirilmez. Başlatma skill'i ve işletim belgeleri bu davranışlarla güncellenmiştir.

Python **3.13.5**, Linux ortamında tam paket yeniden çalıştırıldı: **978 test geçti**, **393 native test**, sıfır başarısızlık, hata veya atlama. Süre **193.90 saniye**. Önceki 839 testlik teslimin üzerine **139 regresyon vakası** eklendi. Windows registry erişim hataları, kalıcı kayıtlar, G alias'ları, junction/symlink, venv yönlendirmesi, dış worktree metadata'sı, CLI girdileri, worker çıktıları ve yayın yönlendirmeleri kontrollü fixture/mock ile sınandı. Ortam ve yol testleri gerçek G sürücüsüne erişmez. Normal araştırma/backtest/holdout ve kapsamı sınırlı Git yayın akışı da tam pakette geçmiştir.

Doğrulanan kaynak kimliği: `3c85e19988b18b661f79b98a5f8b64f98940d299c92437fee4750d5f9a737d06`. Bootstrap skill frontmatter doğrulaması, Bash syntax ve `git diff --check` temizdir. Windows PowerShell script'i veya gerçek Antigravity App bu ortamda çalıştırılmadı. Bu uygulama kontrolleri işletim sistemi genelinde bir sandbox garantisi değildir; gerçek model/efor ve dosya/terminal izin kabulü kullanıcı makinesindeki kurulumda doğrulanmalıdır.

## Önceki ilk kurulum düzeltmesi — 037aed1

Kullanıcının gerçek Antigravity raporu, ilk kurulumun başlamadığını ve terminal aracının `\\H:\...` çalışma diziniyle hata verdiğini gösterdi. `.venv`, veri kopyası ve konuşma kayıtlarının henüz olmaması ilk kurulum durumudur. Bunun yanında teslimde bulunan aşağıdaki gerçek kusurlar düzeltildi:

| Bulgu | Düzeltme |
|---|---|
| Worker workspace'leri canonical Git ağacının altındaydı; Antigravity üst repo yönergelerini de keşfedebilirdi. | Lane'ler `<clone_adı>_lanes/<lane>` kardeş dizinine alındı. Git üst dizini, symlink/junction ve sahipsiz alan reddi eklendi; eski dosyalar silinmedi. |
| `native status` ilk clone'da kuyruk oluşturuyordu. | Salt okunur durum okuma eklendi; eksik runtime veya SQLite dosyası yaratılmıyor. |
| Başarısız offline preflight, bootstrap CLI'sinde başarılı çıkış kodu verebiliyordu. | `blocked_local_setup` ve exit 2; yerel hazırlık ile native çalışma ayrı raporlanıyor. |
| `.venv`/paket yokken ilk tanılama doğrudan `lab` importuna bağımlıydı. | Yalnız standart kütüphaneyle çalışan `scripts/native_doctor.py` eklendi; gerçek venv ve pinli paketler hazırsa uygulama doctor'ına geçiyor. |
| Native backtest sonrası `STATUS.md`, eski A orkestratör raporuyla tekrar yazılıyordu. | Native renderer, B sahiplik kayıtlarını ve gerçek PID/başlangıç/heartbeat gözlemini kullanıyor. A geçmişi B üretimi sayılmıyor. |
| Eski eksik listesi ve başlatma metni, ilk kurulumla kod eksiklerini karıştırıyordu. | Sekiz eski maddenin native karşılığı açıklandı; gerçek araştırma sınırları kapatılmış gösterilmedi. Bootstrap skill'ine CWD toparlama ve yetkilendirilmiş kurulumu sürdürme adımları eklendi. |

Python **3.13.5**, Linux ortamında tam paket yeniden çalıştırıldı: **839 test geçti**, sıfır hata ve sıfır başarısızlık. Bunların **254** tanesi native sistem testidir. Süre **130.94 saniye**. Aynı kaynak için bootstrap skill frontmatter doğrulaması, Bash syntax ve `git diff --check` temizdir.

Bu önceki teslimin kaynak kimliği: `a4c8da4b7fadd719f6d388b5a5b96f4e26aba222bff47203ade304cae3c54713`.

Yeni testler bağımlılıksız tanılamayı gerçekten `-I -S -B` ile, paket eksikliğini gerçek boş venv ile, dış workspace sınırlarını ve native durum ayrımını sınar. Windows junction denetimi testte simüle edilmiştir; Windows PowerShell veya gerçek Antigravity App üzerinde çalıştırılmış sayılmaz. App'in proje izinleri ve model/efor doğrulamasının kullanıcı ortamında tamamlanması halen gerçek kabul adımıdır. `operator_verified` alanıyla eksik metadata gizlenmez.

## İlk teslimin yerel test sonucu — 0f6e598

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
