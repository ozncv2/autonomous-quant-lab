# Antigravity native uygulama doğrulaması

Bu kayıt `antigravity-native` branch'inin 30 Kasım 2026 tarihli uygulama teslimlerini kapsar. Güncel mimari tek native Gemini controller kullanır; işletim sözleşmesi [docs/14](14-antigravity-otonom-isletim.md), devam mesajı [ANTIGRAVITY_START.md](../ANTIGRAVITY_START.md) içindedir. Aşağıdaki önceki sürüm bölümleri tarihsel kayıttır; altı App projesi kabulü güncel varsayılanın şartı değildir. Bu belge gerçek piyasa karlılığı veya bu ortamda gözlenmiş canlı Windows/App çalışması sonucu değildir.

## Güncel teslim: tek controller, native başlangıç ve otonom bakım

Kullanıcının `fe29d55` Windows raporunda yerel kurulum ve App supervisor çalışıyor; altı konuşmanın manuel kabulü eksik olduğu için araştırma henüz çalışmıyordu. Yeni varsayılan, mevcut tek normal Gemini konuşmasını sabit `workflows/native_start.py` dosyasının gerçek `CONVERSATION_ID` değeriyle kaydeder. Conversations API ortam değişkenleri, altı App projesi ve insan model/efor receipt'i gerekmez. İki kısıtlı custom profil native şemalı dönüşle kabul edilir; eksik efor veya Windows sandbox kanıtı uydurulmaz.

Broker, kalıcı kuyruk, bağımsız rol paketleri, fiziksel B arşivi, sayısal harness, hata hafızası ve ürün/yayın akışı korunur. Tek controller'a çakışan işler göndermemek için `max_active=1` kullanılır. Ayrı bağlamlı iki analiz ve iki audit korunur; mantıksal Carbon/Neon lane adları ayrı model kullanıldığı kanıtı değildir.

Python **3.13.5**, Linux ortamında tam paket **1.234 test** ile geçti; **649 native test**, sıfır başarısızlık, hata veya atlama. Süre **236,29 saniye**. Önceki 1.065 testlik teslimin üzerine **169 vaka** eklendi. Komut:

~~~bash
.venv/bin/python -E -s -B -m pytest -o addopts='' -q
~~~

| Alan | Doğrulanan davranış |
|---|---|
| Araştırmanın tamamı | Hem eski lanes hem yeni controller modunda sentetik arşiv, gerçek leakcheck/backtest/holdout alt süreçleri, iki ayrı audit attempt'i, tek tarihsel test, `qualified_historical` ürün ve yeni araştırma turu. |
| Gerçek kayıt sözleşmesi | Sabit native workflow'un kendi konuşma kimliği, iki profilin şemalı dönüşü, challenge/profil/workflow hash'i; eksik veya bozuk kabulün yeniden doğrulanması. Native model yanıtları test fixture'ıdır. |
| Çakışma ve STOP | Tek aktif araştırma işi; tüm başlangıç çağrısını kapsayan işletim sistemi kilidi; STOP sırasında yeni probe, görev, recovery ve bakım mesajı gönderilmemesi; durum raporunda STOP önceliği. |
| Bakım sürekliliği | Kalıcı olay ve claim, idempotent gönderim niyeti, kontrollü bekleme, aynı controller'a sınırlı devam hatırlatması, gerçek terminal raporu ve yeni sağlık gözlemi; bilinmeyen attempt'in silinmemesi. |
| Veri ve süreç koruması | Kurulum provenance'ı/checkpoint'lerinin bakım boyunca korunması; mevcut B verisinin yeniden kopyalanmaması; yalnız doğrulanmış boşta eski supervisor'ın App tarafından yeniden başlatılması. |
| Hook ve yeniden bağlanma | Gözlenen native kimlikler, açık araç listeleri, B çalışma alanı sınırı, yalnız gözlenmiş gerçek araç argüman yapısıyla sabit başlangıç script'ine dar geçiş; controller kaydının hook ile ele geçirilmemesi. |

Doğrulanan araştırma kaynak hash'i: `311d1a1973171890aabba908a5d5006be1a5f374b97e757d26a8e6eef8a58052`. Üç güncel skill ve iki custom profilin YAML başlıkları, 28 Python dosyasının parse kontrolü, native workflow'ların Python 3.8 syntax uyumu, TOML ve `git diff --check` temizdir.

Bu ortamda kullanıcının Windows/App hesabı veya gerçek Hyblock arşivi bağlı değildir. Gerçek native `finish`, hook çalışması, `agentapi` teslimi, güncel araştırma heartbeat'i ve ilk gerçek araştırma sonucu Antigravity'nin kullanıcının makinesinde tamamlayacağı kabul aşamasıdır. Kod/test başarısı bunların yerine yazılmaz. [Güncel başlatma ve bakım sözleşmesi](14-antigravity-otonom-isletim.md).

## Önceki kurulu sistemin native kabul aşamasından devamı — fe29d55

Kullanıcının `394cd65` sonrasındaki Windows raporu `.venv`, 4.443 fiziksel kopya, 24 veri setinin üç dönemde kapsamı, altı dış lane klasörü ve offline preflight için `local_ready=true` sonucunu bildiriyor. Bu, kullanıcının makinesindeki gözlemdir; bu geliştirme ortamında tekrarlanmış Windows testi değildir. Kalan eksik, gerçek App konuşmaları, model/efor, izin/smoke kabulü ve çalışan native transport'tur.

Önceki akışta `install-sidecar` yalnız strict kabulden sonra açılıyordu; tamamlanmış yerel kurulumdan App kabulüne devam için ayrı gözetmen yoktu. `native finalize` artık mevcut venv ve installation'ı doğrular, gerekli lane dosyalarını `refresh-workspaces` ile günceller ve aynı tek sidecar kimliğine `supervise` komutunu yazar. Fiziksel arşivi yeniden kopyalamaz. Değişmez plan, checkpoint, ilk provenance, veri, queue, outbox ve gerçek receipt'ler korunur. Canlı broker/worker veya unresolved attempt yenilemeyi engeller; SQLite'in committed WAL içindeki aktif işleri de görülür.

Supervisor yalnız offline hazırlıktan sonra kurulabilir; araştırma broker'ının mevcut strict kapısı korunmuştur. Kabul eksikken model, numerical worker veya yeni görev başlatmaz. Kendi `.native-runtime/startup/status.json` kaydını yazar. Gerçek kabul ve App `agentapi` taşıması tamamlandığında `broker.run` yoluna geçer; `run` strict kabulü tekrar kontrol eder. STOP korunur ve ikinci broker açılmaz. Kabul planındaki null/false şablonlar gerçek kayıt olarak doğrulanamaz.

Araştırma heartbeat'ine root, PID ve süreç başlangıç kimliği eklendi. `running_observed=true` için heartbeat, broker lock'u ve canlı süreç aynı kimliği taşımalıdır. Yeni lock'un eski süreçten kalan taze heartbeat'i sahiplenmesi engellendi. Kurulum heartbeat'i bu kanıt yerine kullanılamaz.

`scripts/native_context.py` standart kütüphaneyle salt okunur CWD, host politikası ve native değişken var/yok teşhisi yapar; token değerleri yazılmaz. Workflow'da eksik değişkenler App API'sinin genel olarak yokluğunu kanıtlamaz. Sidecar'ın config dizininden başlaması normaldir. Script proje, model, izin veya API bağlantısını onarmaz/doğrulamaz. Belgelenmiş App proje yönetimi bulunmadığında CLI/deep-link/iç config şeması tahmin edilmez. Önce tek lane'de Windows dosya/terminal sınırı ve native smoke doğrulanır; başarısız ayar altı lane'e kopyalanmaz. [Sidecar sözleşmesi](https://antigravity.google/docs/sidecars) · [App projeleri](https://antigravity.google/docs/projects/) · [Windows sandbox sınırı](https://antigravity.google/docs/sandbox/)

Python **3.13.5**, Linux ortamında tam paket **1065 test** ile geçti; **480 native test**, sıfır başarısızlık, hata veya atlama. Süre **222.75 saniye**. Önceki sürüme 65 vaka eklendi. Güncel context probe'unun 26 testi ayrıca geçti. Bekleyen canlı supervisor'a sonradan gerçek biçimli kabul kayıtları geldiğinde, ikinci kurulum komutu olmadan araştırma yoluna geçiş; strict kabul handoff sırasında geri çekilirse broker'ın yeniden engellenmesi; STOP; ikinci süreç reddi; veri/checkpoint koruması ve yanlış heartbeat kimliği sınandı. Testteki kabul kayıtları/native taşıma kontrollü fixture'lardır, gerçek App gözlemi değildir.

Doğrulanan araştırma kaynak kimliği: `75ed03bf23844aadfc528dd148f2d0467b6cdda196a9bde9c418957fd3b14f01`. Değişen on Python dosyasının parse kontrolü ve bootstrap skill doğrulaması temizdir. Gerçek Windows App proje/model/izin kabulü, gerçek agentapi gönderimi ve uzun süreli canlı çalışma bu ortamda yapılmadı. Bu sınırlar kaldırılmadı veya operator_verified ile doldurulmadı.

## Önceki Windows PATH kaynaklı gereksiz engelin düzeltilmesi — 394cd65

Kullanıcının gerçek kurulum raporu, önceki `adf13f9` sürümünün ilgisiz iki G PATH girdisi yüzünden bütün bootstrap'ı durdurduğunu gösterdi. Bu yanlış bir politika uygulamasıydı: PATH içinde bir adresin bulunması, o adrese erişilmesini gerektirmez. Önceki testler bu aşırı ret davranışını doğruladığı için testlerin geçmesi gerçek kurulum sorununu yakalamadı.

Yeni ortak `native_process_environment` yardımcısı, G girdilerini dosya sisteminde aramadan yalnız B süreçlerinin PATH kopyasından çıkarır. Doctor bunu `inherited_path_entry_excluded` uyarısıyla bildirir; User/Machine PATH değişmez. Açık G kaynak/hedef/interpreter yolları ile kalıcı User/Machine LAB kayıtları halen reddedilir. PowerShell başlatıcısı işlem sırasında değiştirdiği PATH'i `finally` ile geri yükler; Bash başlatıcısı yalnız kendi süreç ortamını hazırlar. Doctor, setup, sayısal worker ve yayın alt süreçleri aynı seçimi kullanır. Git ve native agentapi, ayıklanmış arama yolundan bulunan açık executable yoluyla başlatılır.

Sidecar dosyasına kurulum anındaki PATH yazılmaz. Broker her başlangıçta App'in güncel PATH'ini ayıklar; izinli `agentapi` dizini ve native `ANTIGRAVITY_*` bağlantı ortamı korunur. Doğrudan `lab native run` da aynı temiz ortamı kullanır. Gerçek native transport yoksa bu ayrı bir capability durumu olarak raporlanır; yerel veri kurulumunun başarısı diye gösterilmez.

Başlatma skill'i ve devam prompt'u, kullanıcı raporunda çalıştığı gözlenen açık `Cwd` destekli `run_workflow` üzerinden bütün yerel kurulumu tamamlar. Terminalin bozuk `\\H:\...` CWD'si veya workflow'da konuşma API ortamının bulunmaması venv, paket, fiziksel veri kopyası, lane dizinleri ve offline preflight'ı bekletmez. Gerçek native API/arayüz erişimi bundan sonra doğrulanır. Erişim sağlanamazsa mevcut checkpoint'ler korunarak yalnız doğru proje yoluyla yeniden açma adımı bildirilir; kimlik veya izin receipt'i uydurulmaz.

Python **3.13.5**, Linux ortamında tam paket: **1000 test geçti**, **415 native test**, sıfır başarısızlık, hata veya atlama; süre **165.29 saniye**. Önceki sürüme **22 vaka** eklendi. İki gerçek G PATH metniyle fiziksel arşiv kopyasının `local_ready=true` sonucuna ulaştığı, gerçek Bash başlatıcısının interpreter aramasından önce ayıkladığı, gerçek POSIX broker alt sürecinin örnek agentapi ile native bağlamı koruduğu ve kapsamı sınırlı Git yayınının çalıştığı doğrulandı. Parent ortamı korunur; G hedeflerine erişilmez. Native izin/model kabul koşulları azaltılmadı.

Doğrulanan kaynak kimliği: `dbf208c1a73ef839c9533b9f119e1f4ed9e474a7a93ddd5638fd43b369791bf7`. Bootstrap skill doğrulaması, Bash syntax, değişen Python dosyalarının parse kontrolü ve `git diff --check` temizdir. PowerShell script'i veya gerçek Windows/Antigravity App bu ortamda çalıştırılmadı; Windows PATH ayıklama mantığı kontrollü testlerle sınandı. Bu kayıt gerçek konuşma oluşturma, model/efor, App izni veya canlı heartbeat kabulü yerine geçmez.

## Önceki ortam ve disk düzeltmesi — adf13f9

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

## İlk teslimde gerçek kurulum için ayrılan doğrulama alanı (tarihsel)

Bu ortamda kullanıcının gerçek üç yıllık Hyblock arşivi, Antigravity App hesabı ve native conversation araçları bağlı değildi. Model kalitesi, abonelik kotası, gerçek model/efor mirası, native izinler ve App üzerinde kesintisiz çalışma ölçülmedi. Windows PowerShell başlatıcısı Linux ortamında çalıştırılmadı.

`ag-native-bootstrap`, gerçek App'te altı normal konuşmayı ve izin/smoke kanıtlarını tamamlar. İlk teslimde sidecar kurulumu strict kabul istiyordu; güncel `finalize` kurulum supervisor'ını önce hazırlayabilir, fakat `preflight --strict` tamamlanmadan araştırma broker'ı model görevi göndermez. Eksik capability veya doğrulanamayan terminal durumu başarı diye kaydedilmez; dış model sağlayıcısına geçilmez.

Başlangıç: [ANTIGRAVITY_START.md](../ANTIGRAVITY_START.md). Ayrıntılar: [native başlatma kılavuzu](11-antigravity-baslatma.md).
