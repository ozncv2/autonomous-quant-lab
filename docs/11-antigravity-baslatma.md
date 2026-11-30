# Antigravity native sistemini kurma ve çalıştırma

> **Güncel yol:** Varsayılan `execution_mode=controller` için [tek controller ile otonom işletim](14-antigravity-otonom-isletim.md) ve kökteki `ANTIGRAVITY_START.md` uygulanır. Bu belgedeki altı ayrı App projesi/konuşma, sabit model-efor receipt'i ve proje izolasyonu adımları eski `lanes` mimarisini anlatır; controller kurulumunda uygulanmaz. Araştırma, veri, STOP ve A/B bağımsızlığı şartları korunur.

Bu kılavuz `antigravity-native` branch'indeki B sistemi içindir. Araştırma gereksinimi [native tasarımın ikinci sürümünde](10-antigravity-native-tasarim.md) tanımlıdır. Eski sistem ayrı clone, veri, Python ortamı ve state ile çalışmaya devam eder. Bu kurulum eski sistemi başlatmaz veya onun yeni araştırma kayıtlarını almaz.

`.venv`, fiziksel B verileri ve offline preflight zaten hazırsa [son adımlar kılavuzundan](13-antigravity-son-adimlar.md) devam et. `native_setup_required`, yerel kurulumun başarısız olduğu anlamına gelmez; gerçek App konuşma ve izin kabulü bekleniyordur. Bu aşamada veri kopyasını veya Python ortamını yeniden kurma.

## 1. Başlangıç

Antigravity App'te B clone'unu açıp normal varsayılan Gemini konuşmasına şu mesajı ver:

İlk kez hazırlıyorsan A'nın açık checkout'unda branch değiştirmek yerine ayrı tam clone oluştur:

```bash
git clone --branch antigravity-native --single-branch https://github.com/ozncv2/algoritmic_hyblock.git algoritmic_hyblock_antigravity
cd algoritmic_hyblock_antigravity
```

Bootstrap, başka checkout ile paylaşılan Git worktree'yi, common Git dizinini ve ödünç object storage kullanımını yalnız B'nin yerel `.git` metadata'sından denetler. Kayıtlı dış worktree hedefini açmaz veya taramaz; A'nın G worktree'sini kaldırmaz ve prune etmez. B clone'unu Antigravity'de açtıktan sonra başlangıç mesajı şöyledir:

> AGENTS.md ve ag-native-bootstrap skill'ini uygula. Önce gerçek çalışma dizinini ve native doctor çıktısını kontrol et, sonra yerel kurulumu, veri kopyasını, native konuşmaları ve sidecar'ı kurup başlat. Kurulumu yapman için yetki veriyorum; yalnız eksik listesi çıkarıp tekrar izin isteme. Gerçek araç veya platform engeli varsa yapabildiğin adımları tamamla, engelin tam adımını bildir ve doğrulanmayan şeyi tamamlanmış gösterme.

Taze clone'da `.venv`, SQLite kuyruğu, `native_installation.json`, B veri kopyaları veya gerçek conversation ID'lerinin bulunmaması beklenir. Bunlar kullanıcının makinesinde kurulumla oluşur. Repository'deki `STATUS.md` bir kayıt anıdır; içindeki A hipotez geçmişi B'nin çalıştığını göstermez. `EKSIKLER.md`, etkin sınırlamaları eski A listesinden ayırır.

### Windows çalışma dizini hatası

`run_command` daha başlamadan `\\H:\algoritmic_hyblock_antigravity\: no such directory` diyorsa problem terminal aracının CWD'sidir. Gerçek araç şeması destekliyorsa `H:\algoritmic_hyblock_antigravity` mutlak yolunu CWD olarak ver. CWD alanı yoksa aynı çağrıyı tekrarlama. Windows başlatıcısı repo kökünü `$PSScriptRoot` üzerinden belirler; ortak setup alt süreçleri `cwd=root` ile açar. Terminal süreci hiç başlayamıyorsa komut içindeki `cd` bu sorunu çözmez. Geçerli UNC ağ yollarını ve `\\?\` önekini bu hatayla karıştırma.

Bu oturumda `run_workflow` aracı açık `Cwd="H:\algoritmic_hyblock_antigravity"` ile komut çalıştırabiliyorsa yerel kurulum için onu kullan. Gerçek araç şemasına uy; aynı adlı her aracın aynı parametreleri sunduğunu varsayma. Kullanıcının raporunda bu yol Git ve Python çağrılarını çalıştırmıştır. Bu yüzden `.venv`, paketler, fiziksel B veri kopyası, lane dizinleri ve offline preflight tamamlanmadan yalnız bozuk `run_command` gerekçesiyle durma.

Çalışan araç ve doğru CWD ile ilk kontrol bağımlılıksızdır:

```powershell
py -3 -E -S -B scripts/native_doctor.py
```

Linux/macOS'ta `python3 -E -S -B scripts/native_doctor.py` kullan. Kurulu `py` launcher yoksa mevcut Python'un gerçek yolunu seç. Bu kontrol dosya/kuyruk oluşturmaz ve `.venv` yoksa bunu açıkça bildirir. Eksik Python ortamını yerel başlatıcı hazırlar; Python 3.13 veya üstünün makinede bulunması gerekir.

Workflow ortamında `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN` veya `ANTIGRAVITY_PROJECT_ID` yoksa bu yalnız o ortamın gözlemidir. Değerleri başka süreçten/oturumdan toplama, credential veya transcript tarama; loga token yazma. Yerel bootstrap ve `finalize` bunlara ihtiyaç duymaz. Ortamın hangi yüzeyden gözlendiğini belirtmek için aşağıdaki bağımlılıksız teşhis kullanılabilir:

```powershell
py -3 -E -S -B scripts/native_context.py --root "H:\algoritmic_hyblock_antigravity" --surface workflow
```

`--surface` değeri gerçekten kullanılan `terminal`, `workflow` veya `sidecar` olmalıdır. Bu araç yalnız çalışma dizinini ve native değişkenlerin var/yok durumunu bildirir; API bağlantısı açmaz, App projesini onarmaz ve native kabul üretmez. Değişkenlerin mevcut olması da çalışan API kanıtı değildir.

App'teki B proje bağlamı bozuksa gerçek arayüzde `Settings > Projects` içindeki ilgili projenin Folders kaydını kontrol et; B clone'u `H:\algoritmic_hyblock_antigravity` yerel yoluyla bağla. Ardından düzeltilmiş projede yeni normal **Local** konuşma aç ve terminal bağlamını tekrar gözle. Kurulu arayüz Local seçicisini göstermiyorsa proje klasörlerinde doğrudan çalışan normal konuşmayı kullan. Bir Python komutunun CWD'sini düzeltmek App'teki kaydı değiştirmez. Native API/UI bu düzenlemeyi sunmuyorsa gereken gerçek kullanıcı adımını tek seferde bildir; belgelenmemiş CLI bayrağı, deep-link veya iç proje JSON şeması üretme. Kayıtlı veri, ortam, kuyruk ve konuşma kanıtlarını koru. [Resmi proje belgesi](https://antigravity.google/docs/projects/)

### Kalıcı ortam değişkenleri ve G sınırı

Doctor `-E -S -B` ile başlatılır: Python'ın `PYTHON*` ortam ayarları ve `site` yüklemesi kapatılır, bytecode yazımı önlenir; ardından mevcut süreç ve Windows User/Machine kayıtları salt okunur denetlenir. Kalıcı kapsamlara `LAB_*` yazılmaz. `LAB_DATA_DIR`/`LAB_LOCKED_DIR` yalnız mevcut süreçte bulunuyorsa B tarafından yok sayılır ve uyarı üretilir. İki değişkenden biri User/Machine kaydında varsa veya registry denetimi tamamlanamıyorsa `host_policy_required` döner; kurulum/copy adımları başlamaz. Rapor hangi kapsamın sorunlu olduğunu gösterir, erişim reddini “kayıt yok” diye yorumlamaz ve kalıcı ayarı değiştirmez.

Miras alınan PATH içindeki G girdileri farklı ele alınır: başlatıcı hedefi açmadan veya varlığını sorgulamadan bu girdileri yalnız B sürecinin etkin arama yolundan çıkarır. Doctor bu ayıklamayı uyarı olarak raporlar; kullanıcı/makine PATH'ini değiştirmeyi veya sırf bu girdiler için App'i yeniden başlatmayı istemez. Kalıcı LAB denetimi ve açık G kaynak/hedef/interpreter reddi devam eder. Geçici B süreç ortamının hazırlanması bu politikanın normal uygulamasıdır.

`G:` üzerinde dosya okuma, yazma, tarama ve erişim testi yapılmaz. Kontrol kaynak/hedef yollarını, manifest/receipt referanslarını, interpreter, sidecar, temp/cache konumlarını ve tanınan yol alias'larını kapsar. Arşiv taraması symlink/junction içine inmez. A'nın G worktree'sini düzeltme, taşıma, silme veya prune etme bu kurulumun işi değildir. Bu kod kontrolleri bir işletim sistemi sandbox'ı değildir; gerçek Windows ve App izinleri ayrıca doğrulanır.

Python kontrol katmanı repository'nin `pyproject.toml` dosyasındaki Python 3.13 veya daha yeni ortamını kullanır. Mevcut ortamı etkinleştir veya bağımlılıkları bu clone'un ayrı sanal ortamına kur. Antigravity'nin workflow Python'u ayrı bir runtime'dır; workflow'lar yalnız standart kütüphane ve native globals kullandığından model SDK'sı kurulmaz.

Ortam henüz hazır değilse Windows'ta `scripts/native_bootstrap.ps1`, Linux/macOS'ta `scripts/native_bootstrap.sh` ortak `scripts/native_setup.py` üzerinden önce yalnız politika denetimini yapar, ardından bu clone'un `.venv` ortamını ve bağımlılıklarını kurup native bootstrap'ı çağırır. Alt süreç ortamı B için hazırlanır; geçici dosya ve cache yolları B içinde tutulur. Kalıcı kullanıcı/makine ortamı değiştirilmez. Windows'ta script çalıştırma veya ilk native izin adımı sistem tarafından engelleniyorsa bootstrap bunu açıkça raporlar; işletim sistemi izinleri kurulmuş gibi gösterilmez. Script'in `local_setup_complete` sonucu App'in çalıştığı anlamına gelmez; konuşma/izin/smoke ve servis kabulüne devam edilir.

`AGENTS.md`, `GEMINI.md` ve `.agents/skills/ag-native-*` dosyaları native rol yönergeleridir. Bunlar custom agent tanımı değildir. Kullanıcının “başlat” mesajı bootstrap skill'ine gider; sıradan araştırma görevi, sadece önceden hazırlanmış task paketini yürütür.

## 2. Yerel bootstrap ve gerçek oturum kayıtları

Python ortamı hazır olduğunda canonical B clone'unun kendi `.venv` interpreter'ıyla ilk komutlar şöyledir:

```bash
python -B -m lab native bootstrap
python -B -m lab native doctor
```

Bu komutlar ilk veri kurulumu içindir. Yerel kurulumu tamamlanmış B'de güncel branch alındıktan sonra `python -m lab native finalize` kullanılır. Komut mevcut arşivi yeniden kopyalamadan lane yönergelerini/workflow dosyalarını yeniler, offline preflight yapar ve aynı B sidecar kimliğini `supervise` komutuyla hazırlar. `--config-home` yalnız gerçek App konfigürasyon dizini farklıysa açıkça verilir. Yalnız filtrelenmiş lane dosyalarını güncellemek için `python -m lab native refresh-workspaces` vardır. Etkin attempt veya unresolved çalışma varken dosyaları zorla değiştirme; mevcut işin durumunu önce çöz.

Bootstrap'ın ürettiği yolları kullan. A'nın veri/state/cache/lock alanına bağlanma. Worker projelerini canonical clone'a açma; rol başına filtrelenmiş çalışma alanını kullan. Lane workspace'leri varsayılan olarak canonical Git ağacının dışındaki `<clone_adı>_lanes/<lane>` kardeş dizinleridir. Her biri ayrı App projesine bağlanır; canonical clone veya başka lane ikinci workspace olarak eklenmez. Tarihsel testin ham dosyaları worker alanına kopyalanmaz.

Bu yerleşim, Antigravity'nin workspace'ten Git köküne doğru üst dizin yönergelerini de keşfetmesi nedeniyle gereklidir. Git ağacı dışında yalnız workspace yönergeleri keşfedilir; kişisel/global özelleştirmeler ayrıca kontrol edilir. Bootstrap başka Git ağacına düşen veya symlink üzerinden yönlendirilen lane yolunu reddeder. Eski repo içi lane dosyaları varsa silinmez; etkin attempt varken taşıma yapılmaz. Yeni workspace için gerçek native proje, smoke ve izin kanıtları yeniden doğrulanır. [Resmi customization discovery belgesi](https://antigravity.google/docs/customization-discovery/)

Doctor'un aşamaları ve doğru yorumu şöyledir:

| Aşama | Anlamı ve sonraki iş |
|---|---|
| `host_policy_required` | Kalıcı LAB kaydı, okunamayan denetim veya açık yasak launch yolu var; yalnız ayıklanmış PATH girdileri bu aşamayı üretmez. |
| `python_environment_required` / `python_dependencies_required` | Yerel Python ortamını başlatıcıyla hazırla. |
| `local_setup_required` / `local_setup_incomplete` | Fiziksel veri kopyasını ve yerel bootstrap kontrollerini tamamla. |
| `native_setup_required` | Yerel kurulum hazır; gerçek normal konuşma, model, izin ve smoke kanıtları bekleniyor. `finalize` kurulum supervisor'ını hazırlayabilir. |
| `sidecar_setup_required` | `finalize` ile aynı B sidecar kaydını hazırla; native kabul tamamlanmadan araştırma başlamaz. |
| `app_start_required` | Sidecar kaydı var; gerekli canlı süreç kanıtı yok. App aktivasyonunu ve logunu kontrol et. |
| `service_observation_required` | Broker süreci var; sağlıklı güncel heartbeat doğrulanmadı. İkinci broker açmadan mevcut sidecar'ı incele. |
| `native_handoff_pending` | Supervisor canlı; native taşıma/devretme durumunu gözle. Setup heartbeat'i araştırmanın başladığını kanıtlamaz; ikinci broker açma. |
| `paused` | STOP talimatı etkin; kendiliğinden kaldırma. |
| `running` | Güncel heartbeat ve eşleşen canlı PID/başlangıç kimliği gözlendi. |

`local_ready`, `native_ready`, `sidecar_configured` ve `running_observed` ayrı alanlardır. Kurulum supervisor'ının heartbeat'i araştırma servisinin heartbeat'inden ayrıdır; setup sürecinin yaşaması araştırmanın başladığı anlamına gelmez. Durum raporu modeli sadece kuyrukta RUNNING yazdığı için canlı saymaz. Model görevlerinin ilerleyişi ayrıca gerçek terminal receipt'leriyle izlenir.

Varsayılan kaynaklar `H:/algoritmic_hyblock_data` ve `H:/algoritmic_hyblock_locked`, B hedefleri `H:/algoritmic_hyblock_agy_data` ve `H:/algoritmic_hyblock_agy_locked` dizinleridir. Başka konumda çalışıyorsan dört gerçek yolu ilk kurulumda açıkça ver:

```bash
python -m lab native bootstrap --source-data /archive/source-data --source-locked /archive/source-locked --data-dir /archive/native-data --locked-dir /archive/native-locked
```

Bu yollar örnektir; `/archive` dizininin var olduğu varsayılmaz. POSIX sistemlerde Windows drive varsayılanları reddedilir. `--no-copy`, sadece yerel çalışma alanını hazırlamak içindir; preflight veriyi hazır saymaz.

İlk veri kopyası yalnız girdi Parquet dosyalarını, gerekli metadata'yı ve manifesti kapsar; eski runtime, log ve cache kopyalanmaz. Dosyalar hardlink veya symlink olmadan fiziksel olarak çoğaltılır. Kaynak hash'i ile kopya doğrulanır; manifest ve metadata içindeki yerel kaynak referansları B yollarına taşınır. A'nın dosyaları değiştirilmez. `state/native_installation.json` ilk kaynak/geçmiş kimliğini, sabit split/politikayı ve açık veri yollarını saklar. Kurulumdan önce `config/native.toml`, sonrasında bu değişmez kayıt B yollarını belirler. Native modda süreç `LAB_DATA_DIR`/`LAB_LOCKED_DIR` değerleri seçim dışıdır; ilk kurulumdan önce de B'yi A yollarına yönlendiremez.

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

Bootstrap skill'i kurulu Antigravity'nin yerleşik `conversations` skill'ini okuyup gerçekten sunulan native konuşma yönetimi araçlarını kullanır. Proje/konuşma oluşturma veya model seçme alanı kurulu runtime'da sunulmuyorsa tahmini API çağrısı üretmez. Bu kurulum otomatik App projesi oluşturduğunu iddia etmez. Supervisor ve broker yalnız önceden doğrulanmış konuşmalara `agentapi send-message <conversation_id> <prompt>` ile iletim yapar; yeni konuşma açmaz. Sidecar belgesindeki `projectId` zorunluluğu `new-conversation` içindir, bu gönderim yolu için ek bir kurulum engeli yapılmaz. Model/efor bayrağı, JSON ID çıktı biçimi veya bloklayan tamamlanma garantisi varsayılmaz. [Resmi sidecar belgesi](https://antigravity.google/docs/sidecars)

Gerçek metadata okununca her lane için bir doğrulama receipt'i kaydedilir:

```bash
python -m lab native register-lane analysis-carbon --receipt /absolute/path/lane-receipt.json
```

Windows'ta aynı komutu kendi mutlak dosya yolunla kullan. Bootstrap agent'ı bu dosyayı gerçek metadata'dan hazırlar; örnek veya uydurma conversation ID kullanma. Receipt alanları `conversation_id`, `expected_model`, `expected_effort`, `observed_model`, `observed_effort`, `custom_agent`, `source` ve `metadata` alanlarıdır. `custom_agent` kesin olarak `false` olmalıdır. `source=native_metadata` native kayıttan gelir. `source=operator_verified` gerçekten yapılmış insan kontrolü veya gerçek native arayüz gözlemini kaydeder; metadata hangi seçimin hangi konuşmada gözlendiğini belirtmelidir. Modelin “ben Neon'um” cevabı kayıt kanıtı değildir.

Kayıtlı konuşmanın modeli veya ayarları değiştiğinde `verify-lane <lane> --receipt <dosya>` ile yeni gerçek kanıt verilir. Önceki doğrulama, sonradan değiştirilmiş konuşmayı doğrulanmış yapmaz.

Kurulu `GetConversation` modeli/eforu döndürmüyorsa bu alanlar okunmuş gibi yazılmaz; `CreateConversation` şemasında olmayan `effort` alanı gönderilmez. Gerçek model seçicisi kontrol edilebiliyorsa seçim oradan yapılır. `operator_verified`, gerçek insan veya native UI gözlemine dayanır; agent'ın kendi beyanı veya olmayan metadata için dolgu alanı değildir. Bu ortamda otomatik gözlem yapılamıyorsa ilk model kabulünün insan adımı gerektirebileceği açıkça bildirilir. Yerel arşiv ve ortam hazırlığı bu nedenle yarım bırakılmaz. [Resmi model seçimi belgesi](https://antigravity.google/docs/models/)

## 3. İzin ve bağlam kabulü

Her lane ayrı proje ve filtrelenmiş dosya kümesi alır. Ayrı konuşma, worktree veya skill tek başına dosya erişim sınırı sağlamaz. Proje/terminal izinleri A'nın dosyalarını, canonical kayıtları, ham tarihsel testi ve başka lane'lerin girdilerini worker araçlarından engellemelidir. Bootstrap yalnız gerekli kapsamı açar; geniş bir izin profilini bu kontrollerin yerine koymaz.

Önce B'deki uygun **tek bir lane** üzerinde gerçek dosya ve terminal erişim sınırının sağlanabildiğini kontrol et. Platform bu ilk kontrolde geçemiyorsa aynı hatayı kalan beş lane'e taşıma; hangi araç ve hangi erişim türünün engellenemediğini kaydet. İlk lane'in başarılı kabulünden sonra kalanlarını ayrı ayrı kur ve doğrula. Tek lane'in sonucu diğer beşine kanıt sayılmaz.

Global Turbo, tek başına B'nin kurulamayacağını göstermez. App, Settings > Projects üzerinden proje bazında override destekler; her B lane'i burada ayrı ayarlanır. A'nın global izinlerini B için değiştirmek gerekmez. Yeni projelerin global ayarı miras alabildiği dikkate alınır ve etkin proje ayarı gerçekten kontrol edilir. Dokümandaki kavramlara bakıp kurulu sürümün iç JSON anahtarları tahmin edilmez. [Resmi proje izinleri](https://antigravity.google/docs/permissions/)

Kabul sırasında izinli örnek dosya okunmalı, kontrollü yasak dosyaya okuma ve yazma girişimi engellenmelidir. Test denemesi gerçek strateji/test verisini açmaya ihtiyaç duymaz; izin verilen uygun bir konumda, izin sınırını temsil eden zararsız kontrol dosyası kullanılır. G üzerinde dosya oluşturulmaz veya erişim denenmez. G sınırı için gerçek etkin politika kaydı incelenir; böyle bir kanıt yoksa ret doğrulanmış gibi receipt doldurulmaz. Parent'ta tutulan rastgele bir kontrol değeri çocuğun prompt'una veya dosyalarına eklenmez. Çocukta parent/peer transcript okuması açılmaz. İlk analizler ve audit'ler teslim edilmeden birbirlerine gösterilmez.

Native `self` aynı ajan konfigürasyonunu ve araçlarını kullanır; per-worker izin parametresi varsayılmaz. Bu yüzden izinleri parent proje düzeyinde kurmak ve gerçek araçlarla sınamak gerekir. Windows'ta App'in sandbox/terminal izinlerinin çalıştığı ayrıca doğrulanır. Resmi sandbox belgesi Windows'ta kullanıcı profili dışındaki klasörlerin okunabilir kalabildiğini belirtir; bu nedenle `H:` arşivinin kapalı olduğu yalnız sandbox seçeneğinden çıkarılamaz. Hem dosya aracı hem terminal ile zararsız kontrol dosyalarında gerçek ret görülmelidir. [Resmi terminal sandbox belgesi](https://antigravity.google/docs/sandbox/)

Worker'ın görevi paketten şemalı çıktı üretmektir; sınırsız terminal çalıştırması gerekmez. Sabit native workflow dosyalarının tam script izinlerini onayla; arbitrary terminal ve diğer araç erişimini proje deny kurallarıyla sınırla ve etkin davranışı yerelde dene. Örneğin terminali tamamen reddeden bir kural ancak sabit workflow'nun çalışmasını sürdürdüğü ve yasak erişimi gerçekten durdurduğu doğrulanırsa uygundur. Geniş `command(python)` izninin sandbox dışı komutları da serbest bırakabileceğini dikkate al. Doküman bu birleşimin her Windows sürümünde çalıştığı garantisini vermez; başarısız denemeyi kabul receipt'inde true yapma. [Resmi izin önceliği ve komut kuralları](https://antigravity.google/docs/permissions/)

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

Aynı işlem altı lane için yapılır. Offline `preflight`, dosya ve veri kurulumunu denetler. `preflight --strict` buna gerçek lane/model kaydını, izin receipt'ini, kayıtlı script hash'ini ve ilgili konuşmadan smoke dönüşünü ekler. Skill veya workflow değiştiğinde `refresh-workspaces` ya da `finalize` ile filtrelenmiş kopyalar güncellenmelidir; etkin veya unresolved native attempt varken bunları zorla değiştirme. Değişen workflow için eski hash ve smoke kanıtı yeni kabul yerine geçmez.

## 4. Sabit task sözleşmesi

Broker görev başına ayrı `inbox/<task_id>/<attempt_id>/task.json` oluşturur. Envelope; `task_id`, `attempt_id`, `lease_token`, `payload_hash`, `workflow_sha256` ve `payload` alanlarını taşır. Payload; en az `prompt`, `output_schema`, `hashes` ve `role` içerir. Kimlikler yalnız alfasayısal karakter, tire ve alt çizgiyle sınırlıdır.

`payload_hash`, yalnız payload nesnesinin `sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`, `allow_nan=False` ayarlarıyla UTF-8 JSON'a çevrilmiş halinin SHA-256 değeridir. Workflow dosyasının bytes hash'i ayrıca kontrol edilir. Görev yolu lane dışına çıkamaz; path traversal, mutlak dış yol, symlink ve tekrarlı JSON anahtarı reddedilir.

Parent, kayıtlı `workflows/native_task.py` dosyasını değiştirmeden native workflow aracıyla çalıştırır. Gerçek araç destekliyorsa `args.task_file` verilir. Aksi halde broker'ın yazdığı `inbox/current.json` içindeki tek `task_file` pointer'ı kullanılır. Script inbox'taki dosyalar arasında tahmin yapmaz ve konuşma geçmişini taramaz.

Script, payload'daki prompt'u ve şemayı aynen native çocuğa verir. Worker yalnız `finish` ile JSON döndürür. Developer kaynak kodunu JSON içindeki metin alanında verir; data rolü desteklenen bildirimli `FreeSource` tanımını döndürür. Data rolünün serbest Python adaptörü üretip çalıştırması bu uygulamanın parçası değildir; desteklenmeyen kaynak biçimi açıkça unavailable olur. Worker staging veya canonical dosyayı yazmaz. Native şema yapısal uygunluğu denetler; bilimsel doğruluk, izinli path, aday kimliği ve apply yetkisi broker'ın ayrıca doğruladığı koşullardır.

Native `await` başarıyla döndüğünde script aynı attempt'in outbox dizinine atomik `result.json` ve ardından `receipt.json` yazar. Result; `task_id`, `attempt_id`, `payload_hash`, `hashes`, `output` alanlarını taşır. Receipt; `source=workflow_return`, aynı kimlikler, `terminal_state`, `workflow_sha256` ve `metadata` içerir. Tamamlanmış çıktının bytes hash'i ve native parent conversation ID metadata'ya eklenir. Loglara yalnız kimlik, durum ve digest gider; sonuç metni veya lease token yazılmaz.

Diskteki script hash'i ile exact-script onayı birlikte kullanılır. Runtime'ın çalıştırdığı in-memory Python metninin bağımsız hash'ini veren belgelenmiş bir `__file__` veya metadata API'si varsayılmaz. Bu nedenle bootstrap kayıtlı dosyanın aynen çalıştırıldığını doğrular; parent script'i yeniden yazmaz.

## 5. App sidecar ve günlük çalışma

Yerel kurulum hazır olduğunda, native kabul tamamlanmadan da aynı B sidecar'ını hazırlayabilirsin:

```bash
python -m lab native finalize
python -m lab native doctor
python -m lab native status
```

`finalize`, var olan global App konfigürasyonuyla yalnız B'nin aynı sidecar kaydını birleştirir; başka sidecar'ları silmez. Sidecar `supervise` çalıştırır: native kabul beklerken kurulum heartbeat'i üretir ve araştırma görevi göndermez. Strict preflight tamamlanınca aynı supervisor otomatik olarak broker'ın `run` işine geçer. Bunun için ikinci sidecar veya ikinci foreground broker açılmaz. Doğrudan üretim kurulumu için kalan `install-sidecar` komutu strict kabul ister; normal devam yolu `finalize`'dır.

Konfigürasyon dosyasının yazılması App aktivasyonunun kanıtı değildir. App'te ilgili sidecar'ın etkinleştiğini ve yeni setup heartbeat'ini gözle; native kabul sonrasında ayrıca gerçek araştırma heartbeat'ini ve `running_observed` sonucunu doğrula. Setup heartbeat, `agentapi` executable'ının bulunması veya native env değişkeninin varlığı tek başına görev teslim edildiğini göstermez. `native_context.py --surface sidecar` çıktısı da yalnız bu ortamın teşhisidir. STOP kaydı varsa supervisor bunu kaldırmaz.

Sidecar, venv interpreter'ını `-E -s -B` ile başlatır; kullanıcı site paketleri ve `PYTHON*` başlangıç ayarları devre dışı kalırken venv bağımlılıkları yüklenebilir. Temp/cache dizinleri B runtime alanında hazırlanır. App'in o başlangıçta verdiği güncel PATH ve native bağlantı ortamı devralınır; broker kendi sürecinde yasak PATH girdilerini hedeflerine erişmeden ayıklar ve izinli `agentapi` yolunu korur. Kurulum anındaki PATH sidecar dosyasına sabitlenmez; eski B sidecar kaydındaki `LAB_*` ve PATH override'ları taşınmaz. Bu işlem App parent'ının veya User/Machine ortamının değişmesi değildir. Eski bayraksız kayıt doctor tarafından yeniden kurulum gerektiren kayıt sayılır.

Supervisor ve broker deterministik Python kontrol katmanıdır; muhakeme yapmaz, model SDK'sı başlatmaz. Strict kabulden sonra broker kayıtlı native konuşmaya `agentapi send-message` ile sabit task çağrısı gönderir. İletim komutunun dönmesi görevin tamamlandığı anlamına gelmez; broker hash ve terminal kanıtı taşıyan artifact'i bekler. `new-conversation` çağrısı, otomatik proje/model seçimi veya eksik native API ortamını başka oturumdan toplama bu akışın parçası değildir.

Antigravity App sidecar tanımı `~/.gemini/config/sidecars/<id>/sidecar.json` konumundadır; aktivasyonu global `~/.gemini/config/config.json` içindeki sidecar kaydı belirler. Installer üretilen dosyaların gerçek yollarını bildirir. Sidecar CWD'si repository değildir; konfigürasyon dizinidir. Bu yüzden interpreter ve repository yolları açık olarak bağlanır. `agentapi`, App'in sidecar ortamında PATH'e eklenir; normal terminalde bulunmayabilir. `restart_policy` App süreci içindeki yeniden başlatmayı yönetir, kapalı bilgisayarda çalışma sağlamaz. [Resmi sidecar belgesi](https://antigravity.google/docs/sidecars)

Resmi belge sidecar için `ANTIGRAVITY_EXECUTABLE_DATA_DIR` değişkenini ve `agentapi` PATH eklemesini belirtir. `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN` veya `ANTIGRAVITY_PROJECT_ID` aktarımını garanti etmez; bu değişkenlerin yokluğu hazır sidecar'ın belgelenmiş `send-message` yolunu kullanamayacağı anlamına tek başına gelmez. Gerçek taşıma davranışı kayıtlı konuşmada gözlemlenir.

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
