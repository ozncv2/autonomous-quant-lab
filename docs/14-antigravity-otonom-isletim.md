# Antigravity B: tek controller ile otonom işletim

Tarih: 30 Kasım 2026. Branch: `antigravity-native`. Güncel varsayılan: `runtime.execution_mode = "controller"`, `max_active = 1`.

Bu belge B'nin güncel kurulum, araştırma ve bakım sözleşmesidir. `docs/10-antigravity-native-tasarim.md` içindeki araştırma hedefleri korunur. `docs/10`, `docs/11` ve `docs/13` içindeki altı App projesi, altı ayrı konuşma, sabit Carbon/Neon efor receipt'i ve proje bazlı izin kabulü controller modunun başlangıç şartı değildir. A sistemi kendi clone/veri/ortam/state'iyle bağımsız kalır.

## 1. Değişen kurulum yolu

Önceki yol, her lane için ayrı App projesi ve native arayüz doğrulaması istiyordu. Repo kodu, kurulu App'in sunmadığı proje/model/izin API'sini oluşturamaz. Workflow ortamında Conversations API bağlantı değişkenleri bulunmadığında bu yol yerel Python/veri kurulumu bitmiş olsa bile native kabulde bekliyordu.

Yeni yol mevcut tek normal Gemini konuşmasını controller olarak kaydeder. Sabit Dynamic Workflow kendi gerçek `CONVERSATION_ID` değerini sağlar; kayıt için Conversations API, token keşfi veya yeni App projesi gerekmez. Araştırma çocukları kısıtlı custom profillerle çalışır. Broker, kuyruk, veri kopyası, harness, hata hafızası ve yayın katmanı korunur.

Custom profil artık eski kota gerekçesiyle yasak değildir: issue #1890'daki ek tüketim değişikliği için 30 Kasım 2026 tarihli maintainer cevabı geri alındığını bildirir. Bu, bütün kota sınırlarının kalktığı veya sınırsız model çalışması olduğu anlamına gelmez. [Maintainer açıklaması](https://github.com/google-antigravity/antigravity-cli/issues/1890#issuecomment-7270213103)

## 2. Parçalar ve sorumluluklar

| Parça | Görevi |
|---|---|
| Tek normal Gemini controller | Sabit native workflow'u başlatır; B bakım olaylarını çözer. |
| `hyblock-research-worker` | Verilen paket üzerinde analiz, protokol, sentez, kod veya audit üretir; dosya/terminal/MCP araçları yoktur. |
| `hyblock-data-worker` | Yalnız `search_web` ve `read_url_content` ile ücretsiz kaynak araştırır; bildirimli kaynak tanımı döndürür. |
| `hyblock-developer-cli` / `hyblock-auditor-cli` | `[agy_cli]` bayrakları açıkken yalnız `developer-neon` ve `audit-neon` işlerini resmi `agy` CLI üzerinde yalnız `finish` aracıyla yürütür. |
| Sabit native workflow'lar | Gerçek native çağrı, şemalı `finish`, task/attempt kimliği ve teslim akışını yönetir. |
| Broker/harness | Paketi hazırlar, sonucu doğrular, kodu uygular, veriyi ve backtest'i işler. |
| Tek App sidecar/supervisor | Başlangıç kabulünü, araştırma sevkini, heartbeat'i ve bakım olaylarını takip eder. |
| Altı mevcut spool/lane | Görev paketini ve rol ayrımını taşır; ayrı App projesi değildir. |

Altı mantıksal ad korunur: `analysis-carbon`, `analysis-neon`, `developer-neon`, `audit-carbon`, `audit-neon`, `data-neon`. Controller modunda bu adlar ayrı modellerin kullanıldığı kanıtı değildir. İki bağımsız analiz/audit taze çocuk bağlamlarında çalışır; ilk teslimden önce diğerinin çıktısını görmez. Aynı Gemini modelini miras alabilecekleri açık tutulur.

`max_active=1` aynı controller'a çakışan araştırma mesajları ve workflow başlangıçları gelmesini sınırlar. Bu seçim paralel model hızından vazgeçer; iki bağımsız yargıyı veya araştırma sürekliliğini kaldırmaz. Bir işin receipt'i tamamlanınca sıradaki uygun rol yürür.

Custom Markdown tanımındaki araç listesi izin verilen araçları belirler; native workflow custom `type_name` ve şemalı `finish` dönüşünü destekler. Kurulu sürümde bu bileşimin gerçekten çalıştığı başlangıçta her profil için bir gerçek native dönüşle gözlenir. [Custom subagents](https://antigravity.google/docs/subagents/) · [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows/)

## 3. Model, bağlam ve erişim sınırı

Controller normal Gemini konuşmasıdır. Tercih hesapta erişilebilir en güçlü Gemini/Neon Extra ayarıdır; seçimi yalnız kurulu native yetenek gerçekten destekliyorsa otomatik yap. Çocuklar `model="inherit"` kullanır. Hook'un verdiği model kimliği gözlem olarak saklanır; ayrı effort alanı yoksa efor `unknown/unreported` kalır. Modelin kendini tanıtması, lane adı veya tercih edilen ayar doğrulama receipt'i değildir. Eksik efor metadata'sı kullanıcıya altı model arayüz turu yaptırmaz.

Araçsız araştırma profili `tools: []`, boş MCP ve skill/plugin bağımlılıkları kullanır. Gerekli rol skill içeriği görev paketindedir. Data profili yalnız resmi web araçlarına sahiptir; veri indirme/doğrulama ve adaptör uygulama deterministik katmandadır. Harici Claude/Codex CLI, üçüncü parti model API'si veya A sistemine dönüş yasağı korunur.

### 3.1 Dar resmi `agy` CLI istisnası (`developer-neon` ve seri `audit-neon`)

Kurulu Antigravity'de Dynamic Workflow alt ajanları yalnızca Gemini model sınıflarını kabul ettiği için, strateji kodlama (`developer-neon`, mekanik hata düzeltmeleri dahil) ve isteğe bağlı çapraz-model ikinci denetim (`audit-neon`) için resmi Antigravity CLI (`agy`) üzerinden dar, izin listeli bir istisna tanımlıdır. Bu özellik `config/native.toml` içindeki `[agy_cli]` tablosuyla yönetilir ve varsayılan olarak kapalıdır (`developer_enabled = false`, `audit_enabled = false`):

- **Rol sınırı:** Yalnız `("developer", "developer-neon")` -> `hyblock-developer-cli` ve `("audit", "audit-neon")` -> `hyblock-auditor-cli` izin listelidir. Diğer bütün roller (`idea`, `critique`, `synthesis`, `review`, `data`, `audit-carbon`) mevcut Gemini controller workflow'unda kalır.
- **Araçsızlık ve kriptografik hook bağlama:** CLI profilleri yalnız `finish` aracını içerir (`commandExecutionPolicy: "off"`, boş MCP/skill/plugin). Broker her CLI denemesi için tek kullanımlık kriptografik nonce (`HYBLOCK_OPUS_NONCE`) ve `cli_sessions/<attempt_id>.json` oturumu yazar. `scripts/native_hook.py` `PreInvocation` adımında yalnız aktif oturum, nonce SHA256, `/antigravity-cli/` transkript yolu, model eşleşmesi ve Linux'ta `systemd-run --user --scope` cgroup birimi doğrulandığında Opus'a geçiş verir; `PreToolUse` adımında `finish` dışındaki tüm araçları reddeder.
- **Seri çapraz-model audit:** `audit_enabled = true` iken iki audit paralel native batch yerine seri yürütülür (`audit-carbon` Gemini native, `audit-neon` Opus CLI). İki denetçinin birbirinin raporunu görmeme ve tam kapsamlı denetim kuralları korunur; geçerli olumsuz Opus denetimi fallback tetiklemez.
- **Ortak kota kapısı, otomatik fallback ve bellek koruması:** Broker, `agy usage --json` çıktısındaki `Claude and GPT models` kovalarını (`3p-5h`, `3p-weekly`) ortak `opus_state.json` cooldown kaydıyla izler. Kota düşükse (proaktif) veya CLI `quota`/`auth`/`binary_missing`/`oom` hatası verirse (reaktif), fallback açıksa iş aynı `task_id`/`payload_hash` ile atomik olarak Gemini controller'a (`preferred_backend = "native"`) devredilir ve `max_task_attempts` deneme bütçesini tüketmez. Cooldown süresi dolduğunda yeni işler otomatik olarak Opus'a döner. Linux'ta CLI alt süreci `systemd-run --user --scope` bellek tavanı (`memory_max_gb = 4`) ve `MemAvailable` eşiği (`min_available_memory_gb = 2`) ile korunur.
- **Anında geri dönüş:** `[agy_cli]` bayrakları `false` yapıldığında kuyruk, sonuçlar veya hafıza bozulmadan sistem anında mevcut Gemini controller + paralel 2-Gemini audit batch düzenine döner.

Workspace hook'ları native konuşma/araç/model gözlemini kaydeder ve controller dışındaki araç kullanımını sınırlar. Controller bakım için B kapsamındaki olağan araç politikasına tabidir; açık platform deny kuralları korunur. Hook ortak payload'ı `conversationId`, `workspacePaths` ve `modelName` sağlar; belgelenmemiş parent ID, agent adı veya effort alanı varsayılmaz. [Hooks](https://antigravity.google/docs/hooks)

Bu sınır altı ayrı Windows sandbox'ı değildir. Worker'a dosya/terminal aracı vermemek ayrı işletim sistemi kullanıcısı/container kurulduğunu kanıtlamaz. Parent geçmişi çocuklara aktarılmaz; ancak otomatik AGENTS/rule dosyaları bağlama girebilir. Bunlara ham holdout verisi, bağımsız cevaplar veya sonuç sızdıran include ekleme. Parent, workflow sonuçlarını ayrıca özetleyip sonraki worker'a taşımaz. [Rules](https://antigravity.google/docs/rules)

## 4. Kurulu Windows makinesinde başlatma

Mevcut `.venv`, B veri kopyaları, `native_installation.json`, kuyruk ve checkpoint'leri koru. `local_ready=true` ise setup/arşiv kopyası tekrarlanmaz. Branch'i kullanıcı değişikliklerini kaybetmeden güncelle; hard reset veya force-push yapma.

Gerçek B kökünde kendi venv interpreter'ıyla çalıştır:

~~~powershell
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" finalize
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" doctor
~~~

`finalize` arşivi yeniden kopyalamadan B dosyalarını, workspace hook'larını ve aynı tek supervisor sidecar'ını hazırlar. Aktif veya terminali belirsiz attempt yenilemeyi engelliyorsa kayıt silerek aşma; bakımda güvenli duruma getir. Workflow/profil/hook hash'leri gerçek dosyalardan alınır. Kaynak değişince eski native kabul geçerliymiş gibi taşınmaz.

`run_command` hatalı `\\H:\...` CWD'siyle başlamıyorsa tekrarlama. Çalıştığı gözlenen native workflow aracının gerçek şemasında açık `Cwd="H:\algoritmic_hyblock_antigravity"` kullan. App klasör kaydını düzeltecek destekli araç varsa kullan; CLI bayrağı, deep-link veya iç JSON şeması uydurma.

Mevcut normal Gemini konuşmasında yerleşik `run-workflow` skill'ini oku; controller zaten kayıtlıysa aynı konuşmadan devam et. Ardından **`workflows/native_start.py` dosyasını değiştirmeden native Dynamic Workflow olarak** çalıştır:

~~~text
Cwd: H:\algoritmic_hyblock_antigravity
args: {"root": "H:\\algoritmic_hyblock_antigravity"}
script: workflows/native_start.py dosyasının aynısı
~~~

Bu blok kavramsal girdileri gösterir; kurulu aracın gerçek alan adlarını kullan. Workflow'u normal `python workflows/native_start.py` olarak çalıştırma. Script gerçek `CONVERSATION_ID` ile controller'ı bağlar, kayıtlı iki profil için native smoke/`finish` dönüşlerini alır ve gerçek kanıtla kabulü tamamlar. Receipt alanlarını elle olumlu doldurma.

`native_start.py` iki native dönüşü beklerken `.native-start.lock` işletim sistemi kilidini tutar. Paralel ikinci başlangıç ve başlangıçla çakışan bakım sahiplenmesi reddedilir. Dosyanın varlığı tek başına etkin iş kanıtı değildir; kilidi silerek veya belirsiz native işi bitmiş sayarak yeniden başlatma.

Farklı bir normal konuşmada hook yalnız belirli başlangıç belgelerinin `view_file` ile okunmasına izin verir. Güncel `native_start.py` dosyasının aynen yürütülmesi için ilk gerçek native çağrının araç argüman yapısının önceden gözlenmiş olması gerekir; bu sınırlı gözlem `<runtime>/control/bootstrap-tool.json` kaydındadır (varsayılan `.native-runtime/control/bootstrap-tool.json`). Araç alanları tahmin edilmez, genel terminal/workflow izni açılmaz. Yeni konuşmaya sorunsuz otomatik geçiş garantisi yoktur; mevcut kayıtlı B konuşması temel işletim yoludur. Gözlem yokluğunu hook'u kaldırarak, sahte kayıt yazarak veya etkin controller'ı zorla değiştirerek aşma.

Bu yol workflow ortamında `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN` veya `ANTIGRAVITY_PROJECT_ID` istemez. Sidecar mevcut kayıtlı controller'a belgelenen `agentapi send-message` ile ulaşır. `new-conversation` için gereken `projectId`, mevcut konuşmaya mesaj taşımada ek şart yapılmaz. [Sidecars](https://antigravity.google/docs/sidecars)

Kabulden sonra aynı venv ile `preflight --strict` ve `status` al. Supervisor'ın araştırma broker'ına geçişini, aynı sürece bağlı güncel araştırma heartbeat'ini ve ilk gerçek task/attempt sonucunu gözle. Yalnız config veya setup heartbeat'i varsa araştırma çalışıyor deme. İlk işin tamamlanması kampanyayı durdurmaz.

## 5. Yeni makinede gerçekten eksik yerel kurulum

Doğrulanmış Python ile `-E -S -B scripts/native_doctor.py` kullan. Paketler yokken sistem Python'ıyla `python -m lab` çalıştırma. Gerekiyorsa platform başlatıcısı veya `scripts/native_setup.py` ile gerçek kaynak/B hedeflerini ver. Windows `H:` yolunu POSIX'te göreli klasör gibi oluşturma.

İlk veri kopyası fiziksel ve hash doğrulamalıdır. Hardlink, symlink veya A ile sürekli eşitleme yapma. Kısmi kopya checkpoint'inden devam et; sıfırlama. Yerel hazırlık bitince `finalize` ve native `native_start.py` yoluna geç.

Windows User/Machine ortamına `LAB_DATA_DIR`, `LAB_LOCKED_DIR` veya başka `LAB_*` yazma. Kalıcı kayıt/registry engelini yok sayma veya global ayarı otomatik silme. Miras PATH'in G girdileri yalnız B alt sürecinde, hedefe erişmeden ayıklanır; ortak PATH değişmez. `G:` üzerinde veri/interpreter/cache/erişim testi kullanma. A'nın G worktree'sini inceleme, taşıma veya prune etme.

## 6. Bakım ve kendi hatasını düzeltme

Kullanıcının yetkisi B kurulumu, sürekli araştırma, B hata düzeltmeleri, gerekli testler ve `antigravity-native` branch'ine commit/push işlemlerini kapsar. Rutin mühendislik kararında yeniden genel izin isteme. Araştırma veya işletim sorunu başka bir ChatGPT konuşmasına bağımlı değildir.

Supervisor bakım olayını aynı controller'a gönderir. `ag-native-maintain` ile B venv'inden gerçek olay kimliğini sahiplen:

~~~text
python -E -s -B -m lab native --root <B-kökü> maintenance status
python -E -s -B -m lab native --root <B-kökü> maintenance claim <incident_id>
~~~

Yalnız `claim_acquired=true` sonucuyla düzeltmeye başla. Bakım yeni araştırma sevkini güvenli bekletir. Etkin attempt'i veya belirsiz worker'ı ölü sayma; geçerli terminal kanıtı/receipt bekle. Kuyruk/lock/geçmiş silerek sorunu gizleme. A, G sürücüsü, `NOTLAR.md`, global ortam, ücretli hizmetler ve gerçek para işlemleri bakım kapsamı dışındadır. Ham test verisini modele verme; deterministik harness kullan.

Bakım konuşması kesilirse claim zaman aşımıyla silinmez. Aynı controller'a, gerçek faaliyet ve kaynak değişiklikleri dikkate alınarak en fazla üç aralıklı devam hatırlatması gönderilir. Hatırlatma yeni claim değildir: mevcut owner/olay kimliğini ve gerçek native görev durumunu doğrula, ikinci bakım başlatmadan aynı claim altında yarım kalan işi tamamla. Belirsiz teslim veya deneme sınırı terminal kanıtı yerine geçmez.

Kök nedeni düzelt, gerekli testi çalıştır; kendi değişikliklerini commit edip yetkili branch'e push et. Kullanıcı değişikliklerini koru. Workflow/profil/hook değiştiğinde güvenli noktada `finalize` ve gerçek `native_start.py` kabulünü yenile. Aynı sidecar korunur; ikinci broker açılmaz. Güncellenen boşta supervisor gerekirse kendi sürecini App'in yeniden başlatmasına bırakır.

Gerçek kanıtları B içindeki JSON dosyasına kaydet ve olayı raporla:

~~~text
python -E -s -B -m lab native --root <B-kökü> maintenance report <incident_id> --outcome resolved --evidence <kanıt.json>
~~~

| Sonuç | Anlamı |
|---|---|
| `resolved` | Sorun giderildi; gerekli test ve native kabul kanıtı var. |
| `retryable` | Geçici altyapı/kota/taşıma sorunu; kayıt korunarak kontrollü yeniden denenir. |
| `blocked` | Gerçek login, açık platform reddi veya B dışı yetki gerekir; tam engel kaydedilir. |

Kanıtta gerçek hata, düzeltme/commit, test sonucu ve ilgili kimlikleri tut; gerçekleşmemiş push veya canlı çalışma için başarılı yazma. Kurulu şemayı `maintenance --help` ve gerçek CLI çıktısından doğrula; olmayan alan üretme. Olağan kod hatasını `blocked` diyerek kullanıcıya devretme. Açık deny kararını aşma veya credential kazıma. Gerçek insan adımı gerekiyorsa yalnız somut engeli belirt; erişilebilir işi tamamla.

## 7. Sürekli araştırma ve doğru durum raporu

Mevcut yaklaşık üç yıllık Hyblock arşivi merkezde kalır. Yeni ücretli Hyblock verisi alınmaz; ücretsiz yardımcı kaynaklar ihtiyaç oldukça bulunur ve ayrı sürümlenir. Her hedef stratejide Hyblock girdisi işlem kararını gerçekten etkiler.

Aynı dondurulmuş adayın train, validation ve test net getirileri ayrı ayrı pozitif olmalıdır. Maliyet/zamanlama/sızıntı doğruluğu, %25 azami düşüş ve 1x brüt maruziyet sınırları korunur. Sonucu gördükten sonra politika değiştirilmez. Teorik anlamlılık ve stres istatistikleri yeni katı veto üretmez; tarihsel yeterlilik canlı karlılık garantisi değildir.

Başarısız aday yenisini doğurur. `NO_CANDIDATE`, `NEEDS_EVIDENCE` veya erişilemeyen ücretsiz kaynak kampanyayı bitirmez. Önceki hata/deneme kimlikleri korunur; aynı fikir yalnız adı değiştirilerek yeniden açılmaz. Başarılı ürün tesliminden sonra da STOP'a kadar araştırma sürer.

Kısa rapor yerel kurulum, native controller kabulü, sidecar kaydı, canlı supervisor, canlı araştırma ve ilk gerçek iş sonucunu ayırır. Model kotası, App/host kapanması veya platform arızası model çalışmasını kesebilir; kayıt/backoff/bakım bunları yönetir. Test başarısını henüz gözlenmemiş Windows/App koşumu gibi anlatma.

`native stop` yeni sevki durdurur; etkin worker'ın terminal olduğunu varsaydırmaz. `native resume` kullanıcının devam yetkisiyle uygulanır. Bakım STOP'u otomatik temizlemez.
