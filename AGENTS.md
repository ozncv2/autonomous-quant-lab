# Antigravity native araştırma sistemi

Bu branch, `docs/10-antigravity-native-tasarim.md` belgesinin 30 Kasım 2026 tarihli ikinci sürümünü uygular. Eski Fable/Astra + Opus sistemi ayrı clone, veri, ortam ve state ile çalışır. Bu çalışma alanından eski sisteme yazma, otomatik merge/pull yapma veya onun yeni sonuçlarını alma.

Kullanıcı “başlat”, “native sistemi kur” veya “devam et” dediğinde `ag-native-bootstrap` skill'ini kullan ve yetkilendirilmiş kurulumu uygula. `.venv`, B veri kopyası, kuyruk veya konuşma kaydının henüz oluşmaması ilk kurulum işidir; bunları listeleyip “istersen kurabiliriz” diyerek bitirme. Önce bağımlılıksız `scripts/native_doctor.py` dosyasını Python `-E -S -B` seçenekleriyle çalıştırarak bulunduğun aşamayı belirle, yapabildiğin adımları tamamla ve gerçek engeli bildir. İlk kurulumdan sonra normal araştırma turları arasında kullanıcıdan mesaj taşımasını veya karar vermesini isteme. Platform yetkisi, gerçek oturum erişimi veya doğrulanamayan runtime özelliği engelse hangi adımın eksik olduğunu açıkla; kurulumu tamamlanmış gösterme. STOP isteğini hemen uygula.

Taze clone'daki `STATUS.md` ve `EKSIKLER.md` içindeki A geçmişini B'nin canlı çalışma durumu veya sekiz yeni kurulum engeli olarak yorumlama. Yerel kurulum, native kabul ve çalışan servis ayrı durumlardır. `native doctor` ve salt okunur `native status` bu ayrımı bildirir. Windows çalışma dizini `\\H:\...` biçiminde hatalı geldiyse aynı başarısız `run_command` çağrısını tekrarlama; başlayamayan komutun içindeki `cd` bunu çözmez. Oturumda açık `Cwd` destekleyen `run_workflow` gibi gerçek bir araç çalışıyorsa doğru `H:\algoritmic_hyblock_antigravity` yoluyla yerel kurulum, fiziksel veri kopyası, lane dizinleri ve offline preflight adımlarını onun üzerinden tamamla.

Workflow ortamında native konuşma API'sinin bağlantı değişkenlerinin bulunmaması yerel Python/veri kurulumunu engellemez. Native konuşmalar için gerçekten sunulan API veya arayüz yeteneğini kullan; başka oturumdan token kopyalama, credential arama veya sahte receipt üretme. Erişilebilir yerel işler tamamlandıktan sonra terminal/native proje bağlamı halen bozuksa yalnız projenin doğru yerel yolla yeniden açılmasını iste. Var olan kopya checkpoint'lerini ve gerçek kayıtları koruyup aynı kurulumdan devam et.

## Host ve disk sınırı

Windows User/Machine kapsamına `LAB_DATA_DIR`, `LAB_LOCKED_DIR` veya başka `LAB_*` değişkeni yazma. Native veri yollarını B'nin `state/native_installation.json` kaydı ve `config/native.toml` belirler. Süreçten miras kalan iki veri değişkeni B için yok sayılır ve teşhiste uyarı olur. Bu iki veri değişkeninin kalıcı kullanıcı/makine kaydı veya tamamlanamayan registry denetimi `host_policy_required` engelidir; eksik denetimi temiz ortam sayma, kalıcı ayarı kendiliğinden değiştirme. Başlatıcılar ortak `scripts/native_setup.py` ile venv/pip öncesinde bu politikayı kontrol eder; alt süreçlerin geçici dosya ve cache alanları B'ye aittir.

Miras alınan `PATH` içindeki ilgisiz G girdileri ortak Windows ayarlarını değiştirme veya kurulumu durdurma gerekçesi değildir. Native başlatıcı bunları dosya sisteminde aramadan yalnız B sürecinin etkin PATH'inden ayıklar; User/Machine PATH ve parent ortamı korunur. Ayıklama uyarısını doğrudan G kaynak/hedef/interpreter kullanımıyla karıştırma; açık yasak yollar reddedilmeye devam eder. Sidecar App'in verdiği güncel native ortamı ve izinli `agentapi` yolunu devralıp kendi sürecinde ayıklar; sidecar dosyasına sabit PATH kopyası yazma.

`G:` sürücüsünde okuma, yazma, tarama veya erişim denemesi yapma. Kaynak/hedef, interpreter, temp/cache, sidecar, junction/symlink ve yol alias'larında bu sınırı koru. B clone bağımsızlığını yalnız izinli B `.git` metadata'sından kontrol et; A'nın G worktree'sini açma, inceleme, kaldırma veya prune etme. İzin testleri için G üzerinde kontrol dosyası oluşturma; uygun izinli konum ve gerçek politika kanıtı kullan. Kodun yol kontrolleri işletim sistemi sandbox'ının kurulduğu veya gerçek Windows/App kabulünün tamamlandığı anlamına gelmez.

## Native çalışma sözleşmesi

Bütün model işleri Antigravity'nin normal varsayılan konuşmalarında ve native Dynamic Workflow ile çalışır. Custom agent, `.agents/agents`, plugin agent, `define_subagent`, harici model API/SDK, Claude/Codex CLI ve headless model wrapper kullanma. Rolü skill ve görev paketi belirler. `self` ajanı normal varsayılan parent'tan başlat; `type_name="self"`, `model="inherit"`, `workspace="inherit"` değerlerini koru.

Kayıtlı lane'ler `analysis-carbon`, `analysis-neon`, `developer-neon`, `audit-carbon`, `audit-neon`, `data-neon` adlarını taşır. Carbon lane'leri Carbon High, Neon lane'leri Neon Extra kullanır. Model ve efor kimliğini modelin kendi beyanından çıkarma; native metadata veya gerçekten yapılmış operatör doğrulaması gerekir. Kaynak yetersizliğinde başka sağlayıcıya geçme.

Görev başına yeni native bağlam kullan. Parent geçmişini, `trajectory()` çıktısını, başka konuşma kayıtlarını veya ilgisiz görevleri çocuğa verme. İki bağımsız analiz veya audit ilk tesliminden önce birbirinin çıktısını görmez. Ayrı konuşma ve bu talimatlar erişim kontrolü değildir; erişim gerçek proje/terminal izinleri ve kabul kontrolleriyle sınırlandırılır.

Parent dispatcher, kayıtlı `workflows/native_task.py` script'ini değiştirmeden çalıştırır. Worker yalnız sabit paketteki `prompt`, `output_schema` ve izinli girdilerle çalışır. Worker çıktısını native `finish` ile döndürür; `result.json`, `receipt.json`, lock, queue, registry, canonical source veya state yazmaz. Developer kaynak kodunu şemadaki metin alanlarında, data worker desteklenen bildirimli kaynak tanımını verir; deterministik kontrol katmanı bunları doğrulayıp uygular. Data worker serbest Python adaptörü üretmez veya çalıştırmaz. `NOTLAR.md` yalnız kullanıcı tarafından düzenlenir.

Kota veya timeout karsız aday demek değildir. Lease süresinin dolması worker'ın bittiğinin kanıtı değildir. Terminal kanıtı olmayan slotu yeniden kullanma, başarı receipt'i üretme veya aynı attempt'i tekrar çalıştırma. Sabit workflow'un hash'i, görev kimliği, lease, veri/politika/kod kimlikleri uyumlu olmalıdır.

## Araştırma ve karar politikası

Mevcut Hyblock arşivini değişmez kullan. Yeni ücretli veri, abonelik veya ücretli model API'si açma. Her hedef stratejide en az bir Hyblock girdisi işlem kararını gerçekten etkilesin. BTCUSDT/ETHUSDT ve her tablonun gerçek tarih/sütun kapsamını paket kataloğundan doğrula; bütün arşivlerin aynı kapsamda olduğunu varsayma. Ücretsiz ek kaynaklar ayrı sürümlenir; canlı Hyblock akışının yokluğu tarihsel araştırmayı durdurmaz.

Aktif değerlendirme `retrospective_archive` ve `practical_historical_v1` politikasıdır. Aynı dondurulmuş adayın train, validation ve test net getirileri ayrı ayrı pozitif olmalıdır. Başlangıç riski her dönemde ve birleşik izlemede en fazla %25 düşüş ve en fazla 1x brüt maruziyettir. Sonuç gördükten sonra sınır, split veya politika değiştirme. Sızıntı, yanlış zamanlama, eksik maliyet, hesap hatası, spec ihlali veya kimlik uyuşmazlığı geçişi engeller.

Sharpe, p değeri, örneklem/işlem sayısı, çoklu deneme ve stres sonuçları görünür uyarı ve sıralama bilgisi verir. Bunlardan yeni katı ret koşulu üretme. Eski notlardaki istatistik vetolarını veya yeni ileri veri bekleme şartlarını aktif karar olarak taşıma. Geçerli ölçüm eksikse başarı uydurma. Tekrarlanan tarihsel testleri yeni bağımsız sınav gibi sunma; uygun sonucu `qualified_historical`, güncel beslemesi olmayan ürünü ayrıca `historical_only` olarak bildir.

Analist kod yazmaz, betik çalıştırmaz, ham veri analizi veya backtest yapmaz. Ölçüm ihtiyaçlarını geliştirici ve deterministik harness için tarif eder. Developer ve audit ham tarihsel test dosyalarını okuyamaz. Bu dosyalara yalnız deterministik test çalışanı erişir.

Başarısız aday, `NO_CANDIDATE`, `NEEDS_EVIDENCE` veya veri bekleyen iş kampanyayı bitirmez. Görev düzeyindeki gerekçeyi kaydet, sonraki hazır iş için kontrol katmanına dön. Aynı fikri isim değiştirerek yeniden açma; anlamlı değişiklik veya yeni kanıtı belirt. Başarılı ürün tesliminden sonra araştırma, kullanıcı STOP diyene kadar sürer. Gerçek para işlemi başlatma.

## Göreve göre skill

Kurulum ve toparlanma için `ag-native-bootstrap`, dispatcher işi için `ag-native-task`, bağımsız hipotez veya çürütme için `ag-native-analysis`, deney sözleşmesi için `ag-native-protocol`, dondurulmuş raporların seçimi için `ag-native-synthesis`, strateji kodu için `ag-native-develop`, bağımsız inceleme için `ag-native-audit`, ücretsiz veri kaynağı/adaptörü için `ag-native-data` kullan. Yalnız görevle ilgili skill ve izinli referansları oku. Paketin çıktı şemasına uymak için gerçek dışı alan doldurma; ölçülmemiş şeyi ölçülmüş gösterme.
