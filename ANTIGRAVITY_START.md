# Antigravity'de başlat

Antigravity App'te bu branch'in B için ayrılmış clone'unu aç. Normal varsayılan bir Gemini konuşmasında şu mesajı gönder:

> AGENTS.md ve ag-native-bootstrap skill'ini uygula. Native araştırma sistemini kur, gerçek model ve izin kontrollerini tamamla ve başlat; kurulumda doğrulanamayan adımı tamamlanmış gösterme.

Kurulum skill'i yerel çalışma alanlarını hazırlar, kurulu Antigravity'nin gerçek konuşma yönetimi yeteneğini kullanır, altı normal lane'i kaydeder ve sabit workflow ile App sidecar'ını bağlar. Custom agent veya dış model API'si gerekmez. Antigravity ilk script/araç izni ya da native oturum erişimi için kullanıcı işlemi istiyorsa bu ilk kurulumda tamamlanır. Sonraki olağan araştırma turları arasında mesaj taşıman gerekmez.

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
