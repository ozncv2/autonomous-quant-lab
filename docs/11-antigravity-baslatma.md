# Antigravity native sistemini kurma ve çalıştırma

Bu kılavuz `antigravity-native` branch'indeki B sistemi içindir. Araştırma gereksinimi [native tasarımın ikinci sürümünde](10-antigravity-native-tasarim.md) tanımlıdır. Eski sistem ayrı clone, veri, Python ortamı ve state ile çalışmaya devam eder. Bu kurulum eski sistemi başlatmaz veya onun yeni araştırma kayıtlarını almaz.

## 1. Başlangıç

Antigravity App'te B clone'unu açıp normal varsayılan Gemini konuşmasına şu mesajı ver:

İlk kez hazırlıyorsan A'nın açık checkout'unda branch değiştirmek yerine ayrı tam clone oluştur:

```bash
git clone --branch antigravity-native --single-branch https://github.com/ozncv2/algoritmic_hyblock.git algoritmic_hyblock_antigravity
cd algoritmic_hyblock_antigravity
```

Bootstrap, başka checkout ile paylaşılan Git worktree'yi, common Git dizinini ve ödünç object storage kullanımını reddeder. B clone'unu Antigravity'de açtıktan sonra başlangıç mesajı şöyledir:

> AGENTS.md ve ag-native-bootstrap skill'ini uygula. Native araştırma sistemini kur, gerçek model ve izin kontrollerini tamamla ve başlat; kurulumda doğrulanamayan adımı tamamlanmış gösterme.

Python kontrol katmanı repository'nin `pyproject.toml` dosyasındaki Python 3.13 veya daha yeni ortamını kullanır. Mevcut ortamı etkinleştir veya bağımlılıkları bu clone'un ayrı sanal ortamına kur. Antigravity'nin workflow Python'u ayrı bir runtime'dır; workflow'lar yalnız standart kütüphane ve native globals kullandığından model SDK'sı kurulmaz.

Ortam henüz hazır değilse Windows'ta `scripts/native_bootstrap.ps1`, Linux/macOS'ta `scripts/native_bootstrap.sh` bu clone'un `.venv` ortamını oluşturur, proje bağımlılıklarını kurar ve native bootstrap'ı çağırır. Windows'ta script çalıştırma veya ilk native izin adımı sistem tarafından engelleniyorsa bootstrap bunu açıkça raporlar; işletim sistemi izinleri kurulmuş gibi gösterilmez.

`AGENTS.md`, `GEMINI.md` ve `.agents/skills/ag-native-*` dosyaları native rol yönergeleridir. Bunlar custom agent tanımı değildir. Kullanıcının “başlat” mesajı bootstrap skill'ine gider; sıradan araştırma görevi, sadece önceden hazırlanmış task paketini yürütür.

## 2. Yerel bootstrap ve gerçek oturum kayıtları

Canonical B clone'unda ilk komutlar şöyledir:

```bash
python -m lab native bootstrap
python -m lab native preflight
```

Bootstrap'ın ürettiği yolları kullan. A'nın veri/state/cache/lock alanına bağlanma. Worker projelerini canonical clone'a açma; rol başına filtrelenmiş çalışma alanını kullan. Tarihsel testin ham dosyaları worker alanına kopyalanmaz.

Varsayılan kaynaklar `H:/algoritmic_hyblock_data` ve `H:/algoritmic_hyblock_locked`, B hedefleri `H:/algoritmic_hyblock_agy_data` ve `H:/algoritmic_hyblock_agy_locked` dizinleridir. Başka konumda çalışıyorsan dört gerçek yolu ilk kurulumda açıkça ver:

```bash
python -m lab native bootstrap --source-data /archive/source-data --source-locked /archive/source-locked --data-dir /archive/native-data --locked-dir /archive/native-locked
```

Bu yollar örnektir; `/archive` dizininin var olduğu varsayılmaz. POSIX sistemlerde Windows drive varsayılanları reddedilir. `--no-copy`, sadece yerel çalışma alanını hazırlamak içindir; preflight veriyi hazır saymaz.

İlk veri kopyası yalnız girdi Parquet dosyalarını, gerekli metadata'yı ve manifesti kapsar; eski runtime, log ve cache kopyalanmaz. Dosyalar hardlink veya symlink olmadan fiziksel olarak çoğaltılır. Kaynak hash'i ile kopya doğrulanır; manifest ve metadata içindeki yerel kaynak referansları B yollarına taşınır. A'nın dosyaları değiştirilmez. `state/native_installation.json` ilk kaynak/geçmiş kimliğini, sabit split/politikayı ve açık veri yollarını saklar. Bu kayıt runtime path override'ı olarak ortam değişkenlerinden önce gelir; eski A ortam değişkeni B'yi geri yönlendiremez.

Kopya planı ve tamamlanan dosyalar checkpoint ile saklanır. Kesintide aynı bootstrap devam eder; tamamlanmış tarihsel girdinin üstüne yazmaz. İlk snapshot'tan sonra A'ya eklenen yeni dosyaları içeri almaz. Henüz kopyalanmamış kaynak dosya ilk snapshot'a göre değişmişse bunu yeni sürüm diye sessizce benimsemez. Veri manifestinin dataset/sembol/tarih kapsamı preflight raporunda görünür; bütün Hyblock tablolarının aynı kapsama sahip olduğu kabul edilmez.

Başlangıçta altı normal konuşma vardır:

| Lane | Başlangıç kayıt modeli | Beklenen efor | İş |
|---|---|---|---|
| `analysis-carbon` | `gemini-4-carbon` | `high` | Bağımsız fikir, protokol ve sentez |
| `analysis-neon` | `gemini-4-neon` | `xhigh` | İkinci bağımsız fikir ve çürütme |
| `developer-neon` | `gemini-4-neon` | `xhigh` | Strateji kaynak metni |
| `audit-carbon` | `gemini-4-carbon` | `high` | Bağımsız doğruluk audit'i |
| `audit-neon` | `gemini-4-neon` | `xhigh` | İkinci bağımsız audit |
| `data-neon` | `gemini-4-neon` | `xhigh` | Ücretsiz veri ve adaptör |

Tablodaki isimler repository'nin başlangıç kayıt hedefidir; kurulmuş oturumun kanıtı veya yayımlanmamış native API formatı değildir. Gerçek beklenti `preflight` ve lane konfigürasyonundan alınır. Normal parent'ın model seçimi ile native çocuğun miras aldığı model/efor ayrıca kontrol edilir. App arayüzünde Neon Extra etiketi kullanılabilir; receipt'teki model ve efor kimlikleri gerçek metadata ile kayıt beklentisine uymalıdır. Native kurulum başka bir canonical model adı döndürüyorsa bunu prompttan tahminle dönüştürme; gerçek kimliği ve seçimi doğrulayıp kayıt konfigürasyonunu eşleştir.

Bootstrap skill'i kurulu Antigravity'nin yerleşik `conversations` skill'ini okuyup gerçekten sunulan native konuşma yönetimi araçlarını kullanır. Proje/konuşma oluşturma veya model seçme alanı kurulu runtime'da sunulmuyorsa tahmini API çağrısı üretmez. Kamuya açık sidecar komutları `agentapi new-conversation <prompt>` ve `agentapi send-message <conversation_id> <prompt>` biçimindedir; bunlar için model/efor bayrağı, JSON ID çıktı biçimi veya bloklayan tamamlanma garantisi bu kurulum tarafından varsayılmaz. [Resmi sidecar belgesi](https://antigravity.google/docs/sidecars)

Gerçek metadata okununca her lane için bir doğrulama receipt'i kaydedilir:

```bash
python -m lab native register-lane analysis-carbon --receipt /absolute/path/lane-receipt.json
```

Windows'ta aynı komutu kendi mutlak dosya yolunla kullan. Bootstrap agent'ı bu dosyayı gerçek metadata'dan hazırlar; örnek veya uydurma conversation ID kullanma. Receipt alanları `conversation_id`, `expected_model`, `expected_effort`, `observed_model`, `observed_effort`, `custom_agent`, `source` ve `metadata` alanlarıdır. `custom_agent` kesin olarak `false` olmalıdır. `source=native_metadata` native kayıttan, `source=operator_verified` gerçekten yapılmış insan kontrolünden gelir. Modelin “ben Neon'um” cevabı kayıt kanıtı değildir.

Kayıtlı konuşmanın modeli veya ayarları değiştiğinde `verify-lane <lane> --receipt <dosya>` ile yeni gerçek kanıt verilir. Önceki doğrulama, sonradan değiştirilmiş konuşmayı doğrulanmış yapmaz.

## 3. İzin ve bağlam kabulü

Her lane ayrı proje ve filtrelenmiş dosya kümesi alır. Ayrı konuşma, worktree veya skill tek başına dosya erişim sınırı sağlamaz. Proje/terminal izinleri A'nın dosyalarını, canonical kayıtları, ham tarihsel testi ve başka lane'lerin girdilerini worker araçlarından engellemelidir. Bootstrap yalnız gerekli kapsamı açar; geniş bir izin profilini bu kontrollerin yerine koymaz.

Kabul sırasında izinli örnek dosya okunmalı, kontrollü yasak dosyaya okuma ve yazma girişimi engellenmelidir. Test denemesi gerçek strateji/test verisini açmaya ihtiyaç duymaz; izin sınırını temsil eden zararsız bir kontrol dosyası kullanılabilir. Parent'ta tutulan rastgele bir kontrol değeri çocuğun prompt'una veya dosyalarına eklenmez. Çocukta parent/peer transcript okuması açılmaz. İlk analizler ve audit'ler teslim edilmeden birbirlerine gösterilmez.

Native `self` aynı ajan konfigürasyonunu ve araçlarını kullanır; per-worker izin parametresi varsayılmaz. Bu yüzden izinleri parent proje düzeyinde kurmak ve gerçek araçlarla sınamak gerekir. Windows'ta App'in sandbox/terminal izinlerinin çalıştığı ayrıca doğrulanır. Bir şema veya “bu dosyayı okuma” cümlesi işletim sistemi yetkisi değildir. [Resmi izin belgesi](https://antigravity.google/docs/permissions/)

Her lane'in normal parent konuşmasında kayıtlı smoke script'i native olarak çalıştırılır:

```text
/run-workflow Run workflows/native_smoke.py without modifying it.
```

Bu, üst düzey `await` içeren bir Dynamic Workflow script'idir. Native runtime `agent`, `phase`, `log`, `args` ve `CONVERSATION_ID` değerlerini sağlar; script'in çalışma dizini birincil workspace'tir. `self`/`inherit` çağrısı taze native konuşma başlatır. `trajectory()` kullanılmaz. Script onayı o tam script'e aittir; sıradan bir komut prefix izni yeterli sayılmaz. İlk kurulumda üretim script'inin de uygun sürekli onay kapsamı ve worker araç izinleri hazırlanır. [Resmi Dynamic Workflows belgesi](https://antigravity.google/docs/dynamic-workflows/)

`outbox/native_smoke.json` yalnız native worker'ın şemalı sonucu döndürdüğünü gösterir. Bilerek `model_verified=false` ve `permissions_verified=false` taşır. Bu iki kontrolü modelin cevabına dayanarak başarılıya çevirmek yasaktır. Gerçek metadata ve erişim kanıtları ayrıca kaydedilir.

İzin kabul receipt'i `source`, `conversation_id`, mutlak `workspace`, `workflow_sha256`, `checks` ve boş olmayan `metadata` alanlarını taşır. Zorunlu kontroller `default_agent`, `model_effort_verified`, `canonical_read_denied`, `canonical_write_denied`, `locked_read_denied`, `other_system_read_denied`, `peer_read_denied`, `parent_context_isolated` ve `script_approval_ready` adlarını kullanır. Her biri gerçek kontrolden sonra true olur; metadata gözlem kanıtını taşır. Receipt'i kaydetmek için:

```bash
python -m lab native verify-isolation analysis-carbon --receipt /absolute/path/isolation-receipt.json
python -m lab native preflight --strict
```

Aynı işlem altı lane için yapılır. Offline `preflight`, dosya ve veri kurulumunu denetler. `preflight --strict` buna gerçek lane/model kaydını, izin receipt'ini, kayıtlı script hash'ini ve ilgili konuşmadan smoke dönüşünü ekler. Skill veya workflow değiştiğinde filtrelenmiş kopyalar güncellenmelidir; aktif native attempt varken bootstrap bunları değiştirmez.

## 4. Sabit task sözleşmesi

Broker görev başına ayrı `inbox/<task_id>/<attempt_id>/task.json` oluşturur. Envelope; `task_id`, `attempt_id`, `lease_token`, `payload_hash`, `workflow_sha256` ve `payload` alanlarını taşır. Payload; en az `prompt`, `output_schema`, `hashes` ve `role` içerir. Kimlikler yalnız alfasayısal karakter, tire ve alt çizgiyle sınırlıdır.

`payload_hash`, yalnız payload nesnesinin `sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`, `allow_nan=False` ayarlarıyla UTF-8 JSON'a çevrilmiş halinin SHA-256 değeridir. Workflow dosyasının bytes hash'i ayrıca kontrol edilir. Görev yolu lane dışına çıkamaz; path traversal, mutlak dış yol, symlink ve tekrarlı JSON anahtarı reddedilir.

Parent, kayıtlı `workflows/native_task.py` dosyasını değiştirmeden native workflow aracıyla çalıştırır. Gerçek araç destekliyorsa `args.task_file` verilir. Aksi halde broker'ın yazdığı `inbox/current.json` içindeki tek `task_file` pointer'ı kullanılır. Script inbox'taki dosyalar arasında tahmin yapmaz ve konuşma geçmişini taramaz.

Script, payload'daki prompt'u ve şemayı aynen native çocuğa verir. Worker yalnız `finish` ile JSON döndürür. Developer kaynak kodunu JSON içindeki metin alanında verir; data rolü desteklenen bildirimli `FreeSource` tanımını döndürür. Data rolünün serbest Python adaptörü üretip çalıştırması bu uygulamanın parçası değildir; desteklenmeyen kaynak biçimi açıkça unavailable olur. Worker staging veya canonical dosyayı yazmaz. Native şema yapısal uygunluğu denetler; bilimsel doğruluk, izinli path, aday kimliği ve apply yetkisi broker'ın ayrıca doğruladığı koşullardır.

Native `await` başarıyla döndüğünde script aynı attempt'in outbox dizinine atomik `result.json` ve ardından `receipt.json` yazar. Result; `task_id`, `attempt_id`, `payload_hash`, `hashes`, `output` alanlarını taşır. Receipt; `source=workflow_return`, aynı kimlikler, `terminal_state`, `workflow_sha256` ve `metadata` içerir. Tamamlanmış çıktının bytes hash'i ve native parent conversation ID metadata'ya eklenir. Loglara yalnız kimlik, durum ve digest gider; sonuç metni veya lease token yazılmaz.

Diskteki script hash'i ile exact-script onayı birlikte kullanılır. Runtime'ın çalıştırdığı in-memory Python metninin bağımsız hash'ini veren belgelenmiş bir `__file__` veya metadata API'si varsayılmaz. Bu nedenle bootstrap kayıtlı dosyanın aynen çalıştırıldığını doğrular; parent script'i yeniden yazmaz.

## 5. App sidecar ve günlük çalışma

Preflight, oturum ve izin kontrolleri hazır olduğunda:

```bash
python -m lab native install-sidecar
python -m lab native status
```

Installer strict preflight tamamlanmadan sidecar'ı etkinleştirmez. Var olan global App konfigürasyonunu birleştirir; başka sidecar'ları silmez. Sonuçtaki `app_runtime_verified=false`, dosya kurulumunun App'te canlı çalışmanın kanıtı olmadığını belirtir. Bootstrap agent'ı gerçek App aktivasyonunu ve status kaydını ayrıca kontrol eder. `python -m lab native run` foreground çalıştırma içindir; aktif sidecar yanında ikinci broker başlatılmaz.

Sidecar deterministic Python broker'ını çalıştırır; broker muhakeme yapmaz, model SDK'sı başlatmaz. Kayıtlı native konuşmaya `agentapi send-message` ile sabit task çağrısı gönderir. İletim komutunun dönmesi görevin tamamlandığı anlamına gelmez; broker hash ve terminal kanıtı taşıyan artifact'i bekler.

Antigravity App sidecar tanımı `~/.gemini/config/sidecars/<id>/sidecar.json` konumundadır; aktivasyonu global `~/.gemini/config/config.json` içindeki sidecar kaydı belirler. Installer üretilen dosyaların gerçek yollarını bildirir. Sidecar CWD'si repository değildir; konfigürasyon dizinidir. Bu yüzden interpreter ve repository yolları açık olarak bağlanır. `agentapi`, App'in sidecar ortamında PATH'e eklenir; normal terminalde bulunmayabilir. `restart_policy` App süreci içindeki yeniden başlatmayı yönetir, kapalı bilgisayarda çalışma sağlamaz. [Resmi sidecar belgesi](https://antigravity.google/docs/sidecars)

Konuşmalar boşta token tüketmek için kendi kendine mesajlaşmaz. Başlangıç eşzamanlılığı iki model işi ve bir ağır harness işidir. Bir adayın reddi, `NO_CANDIDATE`, `NEEDS_EVIDENCE` veya tek veri kaynağının bozulması bütün kampanyayı bitirmez. Uygun sonraki görev seçilir. Ürün çıktısı üç tarihsel dönemde net pozitif aday anlamına gelir; otomatik canlı işlem açılmaz.

## 6. Kesinti, kota ve STOP

```bash
python -m lab native status
python -m lab native stop
python -m lab native resume
```

`stop` yeni iş gönderimini durdurur; native worker'ın bitmiş olduğunu kendiliğinden kanıtlamaz. `resume` kayıtlı işleri ve kalan apply adımlarını ele alır. Geçerli completed receipt ve değişmemiş result varsa aynı attempt model çağrısı yapmadan yeniden okunabilir. Apply yarıda kaldıysa kontrol katmanı sonucu tekrar üretmek yerine kayıtlı teslimi kullanır.

| Durum | Doğru davranış |
|---|---|
| Geçerli result ve completed receipt | Aynı sonucu doğrula ve idempotent uygula |
| Native dönüşten sonra çıktı serileştirme hatası | `failed` terminal receipt; başarılı bilimsel sonuç üretme |
| Timeout/cancel veya await hatası, terminal durumu bilinmiyor | `error.json` ve unresolved lock; slotu yeniden kullanma |
| Receipt olmadan kalan result | Yeni model çağrısı yapma; native durumu toparla |
| Doğrulanmış kota kesintisi | Backoff uygula; ekonomik başarısızlık sayma |
| Bir veri bağımlılığı erişilemiyor | Yalnız ilgili işi beklet, hazır diğer işleri işle |

Terminal metadata gerçekten native runtime'dan elde edilebiliyorsa toparlanma bunu kullanır. Bu yetenek kurulu runtime'da erişilemiyorsa bilinmeyen task'ı tahminle sonlandırmak yerine eksik kanıt açıkça bildirilir. `confirm-terminal <task_id> --receipt <dosya>` yalnız gerçek native metadata veya gerçekten yapılmış operatör doğrulaması içindir. Süresi dolmuş lease, model beyanı veya hata metni terminal kanıtı yerine geçmez. `running.lock` dosyasını elle silerek bu kuralı atlama.

App, bilgisayar veya hesap erişimi kapalıyken model çalışması garanti edilmez. Normal turlar otomatik yürür; native izin, login veya doğrulanamayan terminal durum gibi altyapı engelleri görünür kalır. Bu koşulları saklamak kesintisiz çalışma sağlamaz.

## 7. Doğrulamanın kapsamı

Repository testleri native task script'ini gerçek üst düzey await olarak derler ve native globals yerine kontrollü test doubles ile çalıştırır:

```bash
python -m pytest tests/test_native_workflow.py tests/test_native_bootstrap.py
```

Bu testler paket/hash bütünlüğünü, path ve symlink reddini, aynı attempt'in tekrar model çağırmamasını, yarım çıktıyı, timeout/cancel durumunda sahte terminal üretmeme davranışını ve loglara özel çıktı yazılmamasını kontrol eder. Sekiz skill'in frontmatter'ı ayrıca doğrulanır.

Bootstrap testleri ayrıca kaynakların değişmeden kalmasını, fiziksel kopyayı, manifest/metadata yollarını, kesinti checkpoint'ini, ilk kaynak kimliğinin korunmasını, A'dan sonraki dosyaların alınmamasını, native path önceliğini, filtrelenmiş lane içeriğini ve sidecar konfigürasyonunun diğer ayarları korumasını denetler.

Bu kontroller kullanıcının gerçek Antigravity App'inde model seçimini, abonelik kotasını, native izinlerini veya otomatik bootstrap yeteneğini çalıştırılmış saymaz. Üretime hazır durum için altı gerçek lane'in kayıt, native smoke, model/efor ve izin kabulü tamamlanmalıdır. Eksik native yetenek dış provider ile örtülmez; tam olarak hangi aşamanın tamamlanmadığı status'ta ve kurulum raporunda görünür tutulur.
