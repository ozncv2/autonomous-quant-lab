---
name: ag-native-bootstrap
description: Antigravity native araştırma sisteminin altı normal konuşmasını, model ve izin doğrulamasını, sabit workflow ve App sidecar kurulumunu yönet. Kullanıcı bu repoda başlat, native sistemi kur, devam et veya kesintiden toparla dediğinde kullan.
---

# Native sistemi başlat

`AGENTS.md` ve `docs/11-antigravity-baslatma.md` dosyalarını oku. Kullanıcının mevcut başlatma yetkisiyle gerekli yerel kurulumu yap; aynı kurulumu yapmak için tekrar “ister misin” diye sorma. Ortamın gerçek yeteneklerini doğrulamadan başarı bildirme. Kurulum incelemesi için genel amaçlı veya custom subagent başlatma; kayıtlı smoke ve araştırma workflow'ları yalnız built-in `self` kullanır.

## Önce gerçek çalışma dizinini doğrula

Taze clone'da `.venv`, `state/native_installation.json`, kuyruk ve lane kayıtlarının olmaması beklenen ilk kurulum durumudur. `STATUS.md` içindeki eski hipotezler ile `EKSIKLER.md` içindeki tarihsel kalite sınırlarını yeni bir altyapı geliştirme listesi sayma. Kullanıcı yalnız durum soruyorsa salt okunur inceleme yap; başlatma yetkisi varsa kurulumu uygula.

İlk terminal çağrısı `\\H:\...: no such directory` gibi bir CWD hatası verirse aynı hatalı çalışma dizininde komutu tekrarlama. Gerçek `run_command` şeması CWD seçimine izin veriyorsa gözlenen doğru mutlak Windows yolunu, örneğin `H:\algoritmic_hyblock_antigravity`, CWD olarak ver. Bu parametre yoksa, aynı oturumda çalıştığı görülmüş `run_workflow` aracını açık `Cwd="H:\algoritmic_hyblock_antigravity"` ile kullan. Yerel kurulum için bu yol yeterlidir; konuşma API ortamının burada bulunmaması `.venv`, paket, veri kopyası, lane dizinleri ve offline preflight adımlarını durdurmaz. Komutun içine `cd` koymak, süreç CWD yüzünden başlayamıyorsa işe yaramaz. Gerçek UNC ağ yolunu veya `\\?\` uzun yol önekini körlemesine değiştirme. Native proje yönetimi klasörü düzeltebiliyorsa gerçek aracı kullan. Çalışan CWD alternatifini kullanarak bütün yerel işleri tamamlamadan kullanıcıdan projeyi yeniden açmasını isteme.

## Kurulumu hazırla

Windows'ta `py -3 -E -S -B scripts/native_doctor.py`, Linux/macOS'ta `python3 -E -S -B scripts/native_doctor.py` ile bağımlılıksız ilk kontrolü yap. PATH içinde G girdileri varsa bu ilk komutta daha önce gözlenen izinli mutlak Python yolunu kullan veya başlatıcının süreç PATH ayıklamasını uygula; kirli PATH üzerinde interpreter arama. `py` yoksa G dışında kurulu gerçek Python'u kullan. Bu komut kurulum yapmaz; `phase` ve `next_actions` hangi adımın gerektiğini gösterir. Python ortamı eksikse platform başlatıcısını veya aynı doğrulanmış Python ile `-E -S -B scripts/native_setup.py` komutunu çalıştır; henüz bağımlılığı olmayan sistem Python'uyla `python -m lab` çağırarak başlamaya çalışma.

`LAB_DATA_DIR` ve `LAB_LOCKED_DIR` için Windows User/Machine kapsamında kalıcı tanım oluşturma; `setx`, kalıcı `SetEnvironmentVariable` veya ortak profil değişikliği kullanma. B veri yolları ilk kurulumda kendi config'inden, sonra değişmez installation receipt'inden gelir. Miras alınan process `LAB_*` değerleri yok sayılır; A ortamını temizlemek için bunları değiştirme. Doctor yalnız iki değişkenin process/User/Machine kapsamını okur. Kalıcı kayıt veya tamamlanamayan registry kontrolü `host_policy_required` üretir; eksik gözlemi başarılı sayma, global ayarı kendiliğinden silme. Raporlanan gerçek engeli ve kapsamını açıkla.

Ortak PATH içindeki ilgisiz G girdileri kurulum engeli değildir. Güncel başlatıcı ve broker bu girdileri dosya sisteminde incelemeden yalnız B süreçlerinin PATH kopyasından çıkarır; doctor bunu `inherited_path_entry_excluded` uyarısıyla gösterir. User/Machine PATH temizliği veya App yeniden başlatma isteme. B sürecine özel ayıklama yetkili kurulumun parçasıdır ve korumayı atlamak değildir. İlk Git güncellemesini de yalnız bu şekilde ayıklanmış süreç PATH'i veya doğrulanmış izinli mutlak Git yolu ile yap. Sidecar'a sabit PATH yazma; broker App'in verdiği güncel `agentapi` yolunu ve native bağlamı korur.

G sürücüsünde dosya okuma, yazma, erişim denemesi, tarama veya worktree temizliği yapma. Bu sınır veri, interpreter, temp/cache, manifest/receipt ve yol alias'larını da kapsar. A'nın `G:\github\algoritmic_hyblock-infra` kaydını açma, taşıma, silme veya prune etme; B kontrolü yalnız kendi `.git` metadata'sını okur ve dış worktree hedefini izlemez. Platform başlatıcısı ortak `scripts/native_setup.py` üzerinden bu kontrolleri `.venv`, pip ve veri kopyasından önce yapar. Kod kontrollerini gerçek Windows/App izin kabulünün yerine koyma.

Canonical B clone'unda platform başlatıcısını veya hazır `.venv` interpreter'ıyla `python -B -m lab native bootstrap` çalıştır. Üretilen konfigürasyonu ve `python -B -m lab native doctor` çıktısını oku. `local_setup_complete`, yalnız yerel hazırlığın tamamlandığı anlamına gelir; native konuşmaların veya servisin çalıştığını göstermez. B'nin branch, sistem kimliği, veri/state/venv ve çalışma alanlarının A'dan ayrı olduğunu doğrula. Var olan kayıtları körlemesine sıfırlama veya önceki attempt lock'larını silme.

Python bağımlılıkları eksikse platforma uygun `scripts/native_bootstrap.ps1` veya `scripts/native_bootstrap.sh` başlatıcısını kullan. Veri yolları gerçek makineyle uyuşmuyorsa `--source-data`, `--source-locked`, `--data-dir`, `--locked-dir` ile mevcut kaynak ve B hedefini açıkça ver. Windows `H:/` varsayılanını POSIX altında göreli klasöre dönüştürme. Bootstrap fiziksel, hash doğrulamalı bağımsız kopya yapar; hardlink, symlink veya A'nın yeni dosyalarını sürekli eşitleme kullanma. `--no-copy` yalnız alan hazırlığıdır, veri hazır anlamına gelmez. İlk source/history/split kimliğini sonraki bootstrap'ta değiştirme.

Kurulu Antigravity sürümünün yerleşik `conversations` ve `run-workflow` skill'lerini oku; gerçekten sunulan native araç şemalarını kullan. Belgelenmemiş HTTP endpoint'i, CLI bayrağı, model alanı veya proje oluşturma metodu uydurma. Kamuya açık `agentapi new-conversation` komutunun model/efor seçtiğini veya makinece okunur ID döndürdüğünü varsayma.

Yerel kurulumdan sonra native konuşma adımına geç. Workflow ortamında `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN` veya `ANTIGRAVITY_PROJECT_ID` bulunmuyorsa bu yalnız o ortamın gözlemidir; sunulan gerçek native araç veya arayüz yeteneğini kontrol et. Token değerlerini yazdırma, başka oturumdan kazıma veya eksik bağlamı uydurma. Gerçek native araç ve arayüz de yoksa önce `local_ready` sonucunu, veri kopyası ve mevcut checkpoint'leri doğrula; ardından yalnız B projesinin doğru `H:\algoritmic_hyblock_antigravity` yoluyla yeniden açılması gereken somut adımı bildir. Yeniden açıldıktan sonra kopyaları ve kayıtları sıfırlamadan kaldığın native kabul aşamasına dön.

## Altı normal lane'i oluştur

Bootstrap çıktısındaki her lane dizinini ayrı bir native proje/çalışma alanına bağla. Lane'ler canonical Git ağacının dışındaki `<clone_adı>_lanes/<lane>` kardeş dizinleridir; böylece üst repo yönergeleri otomatik keşfedilmez. Canonical clone'u veya eski `.native-runtime/lanes` yolunu worker workspace'i yapma. Native projeye yalnız o lane klasörünü ekle, canonical klasörü ikinci workspace olarak ekleme. Gerçek native konuşma yönetimi yeteneğiyle aşağıdaki normal varsayılan konuşmaları oluştur veya aynı doğrulanmış kaydı yeniden kullan:

| Lane | Model | Efor |
|---|---|---|
| analysis-carbon | Gemini 4 Carbon | high |
| analysis-neon | Gemini 4 Neon | xhigh / Extra |
| developer-neon | Gemini 4 Neon | xhigh / Extra |
| audit-carbon | Gemini 4 Carbon | high |
| audit-neon | Gemini 4 Neon | xhigh / Extra |
| data-neon | Gemini 4 Neon | xhigh / Extra |

Custom agent seçme; `--agent`, agent tanım dosyası veya `define_subagent` kullanma. Model kimliklerini kayıt komutunun beklediği native slug ile yaz. Normal parent ve `self` çocuğunun model/efor mirasını gerçek metadata ile kontrol et. Arayüzde görülen etiketleri modelin söylediği bilgilerle karıştırma.

Her lane için `conversation_id`, `expected_model`, `expected_effort`, `observed_model`, `observed_effort`, `custom_agent`, `source`, `metadata` alanlı doğrulama receipt'i hazırla. `source=native_metadata` yalnız gerçekten okunan native metadata içindir. `source=operator_verified` yalnız gerçekten yapılmış insan doğrulaması içindir; eksik veriyi bu etiketle doldurma. `self_reported` kullanma. `python -m lab native register-lane <lane> --receipt <dosya>` ile kaydet; mevcut kayıt değişmişse `verify-lane` kullan.

Kurulu native API proje veya model/efor ayarlayamıyorsa var olan gerçek arayüz yeteneğini kullan. `GetConversation` model/efor döndürmüyorsa `source=native_metadata` uydurma; `CreateConversation` şemasında olmayan `effort` alanını gönderme. Gerçekten insan doğrulaması yapılmadan `operator_verified` üretme. Seçimin ve `self` mirasının doğrulanamadığı lane'i eksik bırak; bağımsız yerel kurulum işlerini yine tamamla. Yetki veya erişim yoksa eksik alanı ve tamamlanacak somut adımı açıkça bildir. Sahte ID üretme, hiçbir lane'i hazır gösterme ve harici API'ye geçme.

## İzin ve çalıştırma kabulü

Lane için gerekli inbox, sabit workflow ve çıktı kapsamını ayarla. App'in gerçek proje ayarlarını kullan; Settings > Projects altındaki B lane override'ları A'nın global izinlerini değiştirmeden kurulabilir. Global `TURBO` değerini tek başına kesin engel veya kesin yeterlilik sayma; lane'in etkin ayarını oku. Kurulu sürümün desteklediği proje izinlerini ve dosya kurallarını kullan, iç JSON anahtarlarını tahmin ederek global konfigürasyonu yeniden yazma.

A'nın dosyalarını, canonical araştırma kayıtlarını, ham tarihsel test verisini ve başka lane'lerin girdilerini worker araçlarından engelle. Hem dosya araçları hem terminal üzerinden zararsız olumsuz erişim kontrolleri yap. Windows'ta sandbox seçeneğinin açık olması `H:` üzerindeki dosyaların okunamadığını kanıtlamaz; gerçek sürüm ve disk erişimi denenmelidir. Sandbox veya gerekli engelleme yoksa kabulü geçme, korumayı kaldırma ve yeni dış model/CLI çözümü ekleme. Bu gerçek platform engelini yerel kurulumu tamamladıktan sonra açıkla. Parent geçmişine konulan rastgele kontrol değerinin worker prompt'una veya dosyalara taşınmadığını da kontrol et; bunun için transcript veya `trajectory()` erişimi açma.

Gerçek kontrolleri `source`, `conversation_id`, mutlak `workspace`, `workflow_sha256`, `checks`, boş olmayan `metadata` alanlı readiness receipt'ine kaydet. `checks` alanında yalnız gerçekten doğrulanmış `default_agent`, `model_effort_verified`, `canonical_read_denied`, `canonical_write_denied`, `locked_read_denied`, `other_system_read_denied`, `peer_read_denied`, `parent_context_isolated`, `script_approval_ready` değerleri true olabilir. Metadata'da gözlemin kanıtını sakla. `python -m lab native verify-isolation <lane> --receipt <dosya>` ile kaydet. Eksik kontrolü true yaparak geçiş sağlama.

Her lane'de kayıtlı `workflows/native_smoke.py` dosyasını native `/run-workflow` ile aynen çalıştır. Script'i normal Python komutu olarak başlatma. `outbox/native_smoke.json` yalnız native dönüşün kanıtıdır; model ve izin alanları özellikle doğrulanmış sayılmaz. Model metadata ve erişim kontrolleri ayrı kanıt gerektirir.

Üretim için kayıtlı `workflows/native_task.py` script'inin tam hash'ini ve değiştirilmeden çalıştığını doğrula. Native platformun exact-script onayını ilk kurulumda uygun konuşma kapsamıyla ayarla; komut prefix kuralını Python script onayı sanma. Worker araç izinlerinin de gerektiği kadar hazır olduğunu kontrol et. Geniş Turbo iznini doğrulanmış dosya izolasyonunun yerine koyma.

## Servisi çalıştır ve toparla

`python -m lab native preflight --strict` başarılıysa `python -m lab native install-sidecar` ile gerçek App sidecar konfigürasyonunu kur. Sidecar'ın çalışma dizininin kendi konfigürasyon dizini olduğunu, interpreter/repo yolunun mutlak olarak çözüldüğünü doğrula. Native `agentapi` yalnız App sidecar ortamında bulunabilir. App erişimini, sidecar aktivasyonunu, `python -B -m lab native doctor` ve salt okunur `status` çıktısını kontrol et. Config dosyasının yazılması veya eski `service.json`, App çalışmasının kanıtı değildir; güncel heartbeat ile canlı PID/başlangıç eşleşmesi gerekir. `run` yalnız ayrı foreground çalıştırma gerektiğinde kullanılır; çalışan sidecar yanında ikinci broker başlatma.

Kullanıcı STOP dediğinde `python -m lab native stop` çalıştır; worker terminal durumunu uydurma. Devam isteğinde önce `status`, sonra kayıtlı işlerin toparlanması için `resume` kullan. Receipt'i olan işleri yeniden modelden isteme. Timeout veya lease bitimi terminal kanıtı değildir; gerekirse gerçek native task metadata'sı ile `confirm-terminal` için kanıt üret. App/host kapalıyken veya kota bitmişken sürekli çalışma iddia etme. Hazır, bekleyen ve gerçekten eksik kurulum adımlarını ayrı ve somut bildir.
