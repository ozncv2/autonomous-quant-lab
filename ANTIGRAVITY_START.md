# Antigravity'de kaldığın yerden devam et

Son Windows raporunda `.venv`, 4.443 dosyalık bağımsız B veri kopyası, altı lane klasörü ve offline preflight tamamlandı. Bu kurulumda `native_setup_required` yeniden kurulum gerektiren bir hata değildir. Şu prompt normal varsayılan Gemini konuşması içindir:

> H:\algoritmic_hyblock_antigravity içindeki bağımsız B clone'unda antigravity-native branch'ini yerel değişiklikleri koruyarak yalnız fast-forward güncelle. AGENTS.md, ag-native-bootstrap ve docs/13-antigravity-son-adimlar.md üzerinden son native adımları uygula. Kurma ve başlatma yetkin var; yeniden genel izin isteme.
>
> Yerel kurulum tamamlandı: .venv, 4.443 dosyalık B arşivi, native_installation.json ve lane dizinleri var. Bunları, kuyruğu ve checkpoint'leri koru. native_setup.py/bootstrap veya veri kopyasını tekrar başlatma. Windows User/Machine PATH ve LAB_* ayarlarını değiştirme, G sürücüsüne erişme. Miras alınan G PATH girdilerini yalnız B alt süreçlerinde ayıkla.
>
> run_command bozuk CWD ile başlamıyorsa tekrarlama; çalışan native run_workflow aracını açık Cwd="H:\algoritmic_hyblock_antigravity" ile kullan. H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe ile -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" finalize çalıştır. Oluşan .native-runtime/startup/acceptance-plan.json üzerinden yalnız eksik native işleri tamamla ve tek App supervisor'ının durumunu gözle.
>
> Gerçek native araç veya arayüzle B'nin klasör kaydını ve normal konuşmalarını yönet. Önce tek lane'de gerçek model/efor, dosya ve terminal izolasyonu ile native smoke kabulünü doğrula; sonra diğer beşini tamamla. Custom agent, dış model CLI/API, belgelenmemiş proje ayarı veya sahte receipt kullanma. Erişemediğin zorunlu App ayarı varsa bütün kurulumu yeniden yaptırmadan yalnız o somut arayüz işlemini belirt. native_context.py yalnız süreç bağlamı teşhisidir; API doğrulaması değildir.
>
> Strict kabul tamamlanınca supervisor'ın araştırma broker'ına otomatik geçişini gözle; ikinci broker açma, STOP'u kendiliğinden kaldırma. Sonucu kısa ver: local_ready, native_ready, sidecar_configured, supervisor_running_observed ve running_observed. Son değeri yalnız aynı sürece bağlı güncel araştırma heartbeat'i doğruluyorsa true yaz.

App klasörü gerçekten `\\H:\...` olarak kayıtlıysa B projesinin `Folders` ayarında yerel klasör seçicisiyle `H:\algoritmic_hyblock_antigravity` seçilip yeni normal Local konuşma açılmalıdır. Repo kodu App'in mevcut oturumuna enjekte ettiği yolu değiştirmez; çalışan Cwd'li workflow yalnız repo komutlarını yürütür. Bu son native adımların kılavuzu [docs/13-antigravity-son-adimlar.md](docs/13-antigravity-son-adimlar.md) içindedir.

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

İlk yerel kurulumdan sonra `native finalize`, kabul bekleyebilen tek App sidecar'ını hazırlar. Kabul planını gerçek native konuşma/arayüz yeteneğiyle tamamla. Worker workspace'leri repo dışındaki `<clone_adı>_lanes` kardeş klasöründedir. Custom agent veya dış model API'si gerekmez. İlk script/araç izni, model doğrulaması ya da native oturum erişimi kullanıcı işlemi gerektiriyorsa bunun somut adımı bildirilir. Platformun sağlamadığı otomatik proje/model/izin API'si varsayılmaz. Sonraki olağan araştırma turları arasında mesaj taşıman gerekmez.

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
