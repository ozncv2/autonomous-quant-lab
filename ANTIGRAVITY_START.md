# Antigravity'de başlat

Antigravity App'te bu branch'in B için ayrılmış clone'unu gerçek yerel yoluyla aç. Windows örneği `H:\algoritmic_hyblock_antigravity` yoludur; `\\H:\algoritmic_hyblock_antigravity` geçerli yerel drive yolu değildir. Normal varsayılan bir Gemini konuşmasında şu mesajı gönder:

> AGENTS.md ve ag-native-bootstrap skill'ini uygula. Önce gerçek çalışma dizinini ve native doctor çıktısını kontrol et, sonra yerel kurulumu, veri kopyasını, native konuşmaları ve sidecar'ı kurup başlat. Kurulumu yapman için yetki veriyorum; yalnız eksik listesi çıkarıp tekrar izin isteme. Gerçek araç veya platform engeli varsa yapabildiğin adımları tamamla, engelin tam adımını bildir ve doğrulanmayan şeyi tamamlanmış gösterme.

## İlk clone'da beklenen durum

`.venv`, `state/native_installation.json`, B veri kopyaları ve konuşma kimlikleri Git'ten gelmez; bu makinedeki kurulum bunları üretir. Kodun teslim edilmiş olması, bu yerel kurulumun veya gerçek App kabulünün tamamlandığı anlamına gelmez. Eski A araştırma geçmişi yeni B üretimi değildir.

Bağımlılıklar kurulmadan da teşhis alınabilir:

```powershell
py -3 -E -S -B scripts/native_doctor.py
```

Linux/macOS'ta `python3 -E -S -B scripts/native_doctor.py` kullanılır. Doctor yalnız okur; eksik dosyaları oluşturup kurulmuş izlenimi vermez. Yerel hazırlık, native kabul, sidecar kaydı ve canlı servis gözlemini ayrı bildirir. `-E -S -B`, Python'ın `PYTHON*` ortam ayarlarını ve `site` yüklemesini kapatır, bytecode yazmasını önler; doctor ortam kayıtlarını yine salt okunur olarak denetler.

B veri yollarını kendi config/kurulum kaydından alır. Miras alınmış süreç `LAB_DATA_DIR`/`LAB_LOCKED_DIR` değerleri uyarıyla yok sayılır; kalıcı User/Machine kaydı veya okunamayan registry denetimi `host_policy_required` olarak kurulumu durdurur. Başlatıcılar kalıcı `LAB_*` değişkeni yazmaz; venv/pip öncesi ortak kurulum kontrolünü çalıştırır ve alt süreçlerin temp/cache alanını B içinde tutar. `G:` sürücüsünde okuma/yazma veya test yapılmaz; A'nın G worktree'sine dokunulmaz. Bunlar uygulama kontrolleridir; gerçek Windows/App izin kabulü ayrıca gerekir.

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
