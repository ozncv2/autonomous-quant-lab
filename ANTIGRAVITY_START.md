# Antigravity'de başlat

Yeni proje açarken bu branch'in B için ayrılmış clone'unu gerçek yerel yoluyla aç. Windows örneği `H:\algoritmic_hyblock_antigravity` yoludur; `\\H:\algoritmic_hyblock_antigravity` geçerli yerel drive yolu değildir. Mevcut oturumda CWD bozuk ama açık Cwd destekleyen workflow çalışıyorsa aşağıdaki prompt yerel kurulumu o oturumdan sürdürür; önce yeniden açma şartı koymaz. Normal varsayılan bir Gemini konuşmasında şu mesajı gönder:

> H:\algoritmic_hyblock_antigravity içindeki B clone'unda AGENTS.md ve ag-native-bootstrap skill'ini uygula. antigravity-native branch'ini kontrol et; yerel değişiklikleri koruyarak yalnız fast-forward güncelle. Kurulumu tamamlayıp başlatman için yetki veriyorum; yeniden izin isteme.
>
> Windows User/Machine PATH veya LAB_* ayarlarını değiştirme, G sürücüsüne erişme. İlk Git güncellemesi dahil miras alınan G PATH girdilerini yalnız B süreçlerinde ayıkla; bu süreç kapsamındaki ayıklama yetkilidir. run_command bozuk CWD yüzünden başlamıyorsa bu oturumda çalıştığı doğrulanan run_workflow aracını açık Cwd="H:\algoritmic_hyblock_antigravity" ile kullan. Daha önce doğrulanan C:\Users\Oznc\AppData\Local\Programs\Python\Python313\python.exe yoluyla -E -S -B scripts/native_doctor.py, ardından -E -S -B scripts/native_setup.py çalıştır. .venv, bağımlılıklar, fiziksel B veri kopyaları, lane dizinleri ve offline preflight tamamlanana kadar devam et. Eksik konuşma API ortamı nedeniyle bu yerel işleri yarım bırakma.
>
> Ardından gerçek native API veya arayüzle altı normal Gemini lane'ini, model/efor ve izin kabulünü, smoke testlerini ve sidecar'ı tamamla. Custom agent, dış model CLI/API veya uydurma doğrulama kullanma. Native proje bağlamı halen erişilemiyorsa yerel işi bitirip yalnız doğru H: yoluyla projeyi yeniden açmam gereken adımı belirt; mevcut kopyaları ve kayıtları koru. Son raporda local_ready, native_ready ve running_observed değerlerini gerçek kanıtlarıyla ayrı bildir.

## İlk clone'da beklenen durum

`.venv`, `state/native_installation.json`, B veri kopyaları ve konuşma kimlikleri Git'ten gelmez; bu makinedeki kurulum bunları üretir. Kodun teslim edilmiş olması, bu yerel kurulumun veya gerçek App kabulünün tamamlandığı anlamına gelmez. Eski A araştırma geçmişi yeni B üretimi değildir.

Bağımlılıklar kurulmadan da teşhis alınabilir:

```powershell
py -3 -E -S -B scripts/native_doctor.py
```

Linux/macOS'ta `python3 -E -S -B scripts/native_doctor.py` kullanılır. Doctor yalnız okur; eksik dosyaları oluşturup kurulmuş izlenimi vermez. Yerel hazırlık, native kabul, sidecar kaydı ve canlı servis gözlemini ayrı bildirir. `-E -S -B`, Python'ın `PYTHON*` ortam ayarlarını ve `site` yüklemesini kapatır, bytecode yazmasını önler; doctor ortam kayıtlarını yine salt okunur olarak denetler.

PATH içinde G girdisi varsa ilk interpreter aramasını da önle: bu makinede raporlanan izinli mutlak Python yolunu kullan. CWD destekli workflow içindeki doğrudan kurulum komutu şöyledir:

```powershell
& "C:\Users\Oznc\AppData\Local\Programs\Python\Python313\python.exe" -E -S -B scripts/native_setup.py --root "H:\algoritmic_hyblock_antigravity"
```

B veri yollarını kendi config/kurulum kaydından alır. Miras alınmış süreç `LAB_DATA_DIR`/`LAB_LOCKED_DIR` değerleri uyarıyla yok sayılır; bu iki değişkenin kalıcı User/Machine kaydı veya okunamayan registry denetimi `host_policy_required` olarak kurulumu durdurur. Başlatıcılar kalıcı `LAB_*` değişkeni yazmaz; venv/pip öncesi ortak kurulum kontrolünü çalıştırır ve alt süreçlerin temp/cache alanını B içinde tutar. `G:` sürücüsünde okuma/yazma veya test yapılmaz; A'nın G worktree'sine dokunulmaz. Bunlar uygulama kontrolleridir; gerçek Windows/App izin kabulü ayrıca gerekir.

Kullanıcı PATH'inde ilgisiz G girdilerinin bulunması kurulum engeli değildir. Başlatıcı bunları hedeflerine erişmeden yalnız B sürecinin etkin PATH'inden çıkarır; ortak Windows PATH'i değiştirilmez. Sidecar her başlangıçta App'ten aldığı güncel PATH'i aynı şekilde ayıklar ve izinli native `agentapi` yolunu korur. Açık G veri/interpreter yolları ise reddedilir.

`run_command` bozuk proje CWD'siyle başlayamıyor, ancak `run_workflow` açık `Cwd` ile çalışıyorsa yerel kurulumu bu araçtan tamamla. Workflow'da `ANTIGRAVITY_*` bağlantı değişkenlerinin olmaması Python, arşiv kopyası ve lane dizinlerinin hazırlanmasına engel değildir. Gerçek konuşma API'si için gerekli proje bağlamı ayrıca kurulur; yerel hazırlık bununla karıştırılmaz.

Kurulum skill'i yerel çalışma alanlarını hazırlar, kurulu Antigravity'nin gerçek konuşma yönetimi yeteneğini kullanır, altı normal lane'i kaydeder ve sabit workflow ile App sidecar'ını bağlar. Worker workspace'leri repo dışındaki `<clone_adı>_lanes` kardeş klasöründe tutulur. Custom agent veya dış model API'si gerekmez. Antigravity ilk script/araç izni, model doğrulaması ya da native oturum erişimi için kullanıcı işlemi istiyorsa bunun somut adımı bildirilir. Bu platform adımlarının her kurulumda tamamen otomatik yapılabildiği henüz doğrulanmış değildir. Sonraki olağan araştırma turları arasında mesaj taşıman gerekmez.

Python ortamı henüz kurulmadıysa Windows'ta `scripts/native_bootstrap.ps1`, Linux/macOS'ta `scripts/native_bootstrap.sh` ayrı sanal ortamı ve bağımlılıkları hazırlar. Varsayılan veri kaynağı Windows'taki eski `H:/algoritmic_hyblock_data` ve `H:/algoritmic_hyblock_locked`, yeni fiziksel kopyalar `H:/algoritmic_hyblock_agy_data` ve `H:/algoritmic_hyblock_agy_locked` dizinleridir. Başka bir makinede dört gerçek yolu açıkça ver; POSIX sistemde `H:` adlı hayali klasör oluşturulmaz. İlk kopya büyük arşiv için zaman alabilir; hash ve checkpoint ile kaldığı yerden sürer.

Kurulum, mevcut üç tarihsel dönemi ve Hyblock arşivini kullanır. Train, validation ve testte ayrı net pozitifliği, %25 azami düşüş ve 1x brüt maruziyet sınırlarıyla arar. Ücretli veri almaz, yeni ileri Hyblock verisi beklemez ve başarısız tek adayda bütün araştırmayı bitirmez. Başarılı adayları tekrar üretilebilir paket olarak verir; gerçek para işlemi açmaz.

## Durum ve durdurma

Repository'nin Python ortamında temel komutlar şunlardır:

```bash
python -m lab native status
python -m lab native stop
python -m lab native resume
```

Eski `lab run` veya `lab cycle` komutlarını bu sistemin başlatıcısı olarak kullanma. `workflows/native_task.py` ve `workflows/native_smoke.py` dosyaları native Dynamic Workflow script'leridir; normal `python` komutuyla çalıştırılmaz.

App veya bilgisayar kapalıyken modeller çalışmaz. Kota/altyapı hatası stratejinin başarısız olduğu anlamına gelmez. Terminal durumu bilinmeyen bir worker yeni iş için serbest bırakılmaz. Kurulum ve toparlanmanın ayrıntıları [başlatma kılavuzunda](docs/11-antigravity-baslatma.md), araştırma kararı [native tasarımda](docs/10-antigravity-native-tasarim.md) bulunur.
