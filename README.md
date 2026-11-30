# Algoritmic Hyblock

## Bu branch: Antigravity native B sistemi

`antigravity-native`, eski Fable/Astra + Opus araştırmasından bağımsız ikinci sistemdir. Bütün model işleri Antigravity App'in normal varsayılan Gemini konuşmalarında yürür; custom agent, Claude/Codex CLI veya dış model API'si kullanılmaz. Altı lane, sabit native Dynamic Workflow, kalıcı görev kuyruğu ve deterministik Python kontrol katmanı birlikte çalışır.

A'nın çalıştığı checkout'ta branch değiştirme. B için ayrı tam clone oluştur:

```bash
git clone --branch antigravity-native --single-branch https://github.com/ozncv2/algoritmic_hyblock.git algoritmic_hyblock_antigravity
cd algoritmic_hyblock_antigravity
```

Bu clone'u Antigravity App'te açıp normal varsayılan Gemini konuşmasına şu mesajı ver:

> AGENTS.md ve ag-native-bootstrap skill'ini uygula. Önce gerçek çalışma dizinini ve native doctor çıktısını kontrol et, sonra yerel kurulumu, veri kopyasını, native konuşmaları ve sidecar'ı kurup başlat. Kurulumu yapman için yetki veriyorum; yalnız eksik listesi çıkarıp tekrar izin isteme. Gerçek araç veya platform engeli varsa yapabildiğin adımları tamamla, engelin tam adımını bildir ve doğrulanmayan şeyi tamamlanmış gösterme.

Kısa giriş [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md), ayrıntılı kurulum ve gerçek kabul adımları [docs/11-antigravity-baslatma.md](docs/11-antigravity-baslatma.md) içindedir. İlk clone'un henüz kurulu olmaması normaldir; `.venv`, arşiv kopyaları ve oturum kayıtları bu makinede oluşturulur. Windows'ta `py -3 -E -S -B scripts/native_doctor.py`, Linux/macOS'ta `python3 -E -S -B scripts/native_doctor.py` bağımlılıksız ve salt okunur ilk teşhisi verir. Python ortamını Windows'ta `scripts/native_bootstrap.ps1`, Linux/macOS'ta `scripts/native_bootstrap.sh` hazırlar. Runtime bağımlılıkları `requirements-native.txt`, test bağımlılıkları `requirements-native-dev.txt` ile sabitlenir. Mevcut sanal ortamda temel işletim komutları şunlardır:

```bash
python -B -m lab native doctor
python -B -m lab native status
python -m lab native stop
python -m lab native resume
```

`.venv`, B veri kopyaları ve offline preflight hazırsa [son adımlar kılavuzundan](docs/13-antigravity-son-adimlar.md) devam edilir. Kendi venv'inde `python -E -s -B -m lab native finalize`, veri kopyasını tekrarlamadan gerekli lane dosyalarını yeniler ve aynı tek App sidecar'ını `supervise` modunda hazırlar. Supervisor gerçek native kabulü beklerken model çağrısı yapmaz; strict preflight tamamlanınca araştırma broker'ına geçer. Kurulum heartbeat'i ile gerçek araştırma heartbeat'i ayrı raporlanır. `native_setup_required` tamamlanmış yerel kurulumu yeniden yapma talimatı değildir.

İlk kurulum, arşivin fiziksel ve hash doğrulamalı B kopyasını oluşturur. B'nin varsayılan veri yolları `H:/algoritmic_hyblock_agy_data` ve `H:/algoritmic_hyblock_agy_locked` dizinleridir; başka makinede gerçek kaynak/hedef yolları açıkça verilir. Lane workspace'leri üst repo yönergelerini miras almamak için `<clone_adı>_lanes/<lane>` kardeş dizinlerinde hazırlanır. Paylaşılan Git worktree, hardlink veri veya A'nın yeni kayıtlarını sürekli eşitleme kullanılmaz.

Native veri yolları B'nin config ve kurulum kaydından gelir; süreçten miras alınmış `LAB_DATA_DIR`/`LAB_LOCKED_DIR` değerleri teşhiste uyarı olur ve B'yi yönlendirmez. Bu iki veri değişkeninin kalıcı User/Machine kaydı veya tamamlanamayan registry denetimi `host_policy_required` engelidir. Başlatıcılar venv/pip öncesinde `scripts/native_setup.py` denetimini yapar, kalıcı `LAB_*` değişkeni yazmaz ve alt süreç temp/cache alanlarını B içinde tutar. `G:` üzerinde okuma, yazma veya erişim testi yapılmaz; A'nın G worktree'si incelenmez, kaldırılmaz veya prune edilmez. B'nin Git bağımsızlığı yalnız yerel metadata ile kontrol edilir.

Miras alınan PATH içindeki ilgisiz G girdileri yalnız B süreçlerinde ayıklanır; ortak User/Machine PATH'in temizlenmesi istenmez. App sidecar'ı güncel native ortamı devralıp kendi PATH'ini ayıklar; izinli `agentapi` yolu korunur. Açık G kaynak/hedef/interpreter kullanımı reddedilmeye devam eder. Hatalı proje CWD'si `run_command` aracını durduruyorsa, açık `Cwd` ile çalıştığı doğrulanan `run_workflow` üzerinden yerel kuruluma devam edilir. Konuşma API'sinin workflow ortamında bulunmaması arşiv ve Python kurulumunu durdurmaz; güncel devam prompt'u [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md) içindedir.

Aktif başarı profili, aynı adayın train, validation ve tarihsel test dönemlerinin **her birinde** maliyet sonrası net pozitifliktir. Başlangıç risk sınırları %25 düşüş ve 1x brüt maruziyettir. Hesap/sızıntı/spec kusurları engeldir; p değeri, Sharpe, düşük örneklem ve stres sonuçları tek başına ret nedeni değildir. Başarısız adaydan sonra başka araştırma açılır; başarılı paket sonrası da kullanıcı durdurana kadar devam edilir. Yeni ücretli Hyblock verisi veya yeni ileri pencere beklenmez. Araştırma gerçek para işlemi açmaz.

Yerel testlerin geçmesi, kullanıcının App'inde altı konuşmanın açıldığı veya gerçek model/efor/izin kabulünün yapıldığı anlamına gelmez. `preflight --strict` bu kanıtları ister. Kurulu native konuşma yönetimi yeteneğinin sağlayamadığı adım açıkça engel olarak raporlanır; sahte conversation ID veya model beyanıyla tamamlanmış gösterilmez. İlk izinler hazır olduktan sonra normal araştırma turları arasında insan mesaj taşımaz. App/host kapalıyken veya terminal durumu doğrulanamayan iş varken kesintisiz çalışma iddiası kurulmaz.

## Ortak çekirdek ve eski sistem referansı

Binance USDT-M vadeli işlemleri için sürekli strateji araştırmasının temel sözleşme katmanı. Phase 0; hipotez ve spesifikasyon kayıtlarını, dosya güvenliğini, benzerlik denetimini, yaşam döngüsünü ve deterministik kabul kapısını sağlar. Phase 1a piyasa verilerini indirme, doğrulama ve yükleme katmanını ekler. Phase 1b sızıntı kontrollerini ve backtest motorunu sağlar. Phase 2 orkestratörü, ajan rollerini, görev metinlerini ve brifingleri ekler.

Aşağıdaki çekirdek açıklamaları ve eski belgeler tarihsel referans olarak korunur. Bu branch'te etkin araştırma akışı [native tasarımın ikinci sürümü](docs/10-antigravity-native-tasarim.md) ve native başlatıcıdır. `config/system.toml` içindeki eski `[models]`, `[agents]` ve `[codex]` sağlayıcı ayarları B'de model başlatmaz; ortak veri, trading ve harness sözleşmeleri için dosya korunur. Native model/lane ayarları `config/native.toml` dosyasındadır.

Projenin amacı, mimarisi, geçmişi, sonuçları, riskleri ve yol haritası için [docs/](docs/README.md) klasörüne bakın.

| Yol | Amaç |
|---|---|
| `docs/` | Projenin amacı, mimarisi, verisi, sonuçları, riskleri, yol haritası, işletimi ve sözlüğü |
| `config/` | Sistem ayarları, evren, veri ayarları, veri kataloğu ve insanın belirlediği kabul eşikleri |
| `lab/` | Orkestratör, veri katmanı, backtest harness'i, kapı, kayıt işlemleri ve komut satırı |
| `.agents/skills/` | Native bootstrap, task, analiz, protokol, sentez, geliştirme, audit ve veri yönergeleri |
| `workflows/` | Native üst düzey await içeren sabit task ve smoke script'leri |
| `.claude/agents/` | Eski A sistemi rol tanımları; native branch'in başlatıcısı değildir |
| `prompts/` | Her adımın görev metni (yeni hipotez, inceleme, uygulama, denetim, terfi, derleme) |
| `schemas/` | `lab export-schemas` ile üretilen JSON Schema dosyaları |
| `templates/` | Doğrulanabilir örnek kayıtlar ve örnek strateji |
| `research/` | Hipotez kartları, sürümlü spec'ler, strateji kodları, sonuç kartları ve denetimler |
| `state/` | Eklemeli günlükler (olay, karar, ders, mezarlık, karne, defter), analist özeti, veri raporları |
| `scripts/` | Native bootstrap/App sidecar başlatıcıları ve eski A betikleri |
| `reports/`, `research_notes/` | Tasarım aşamasındaki derin araştırma raporları ve notları |
| `scratch/` | Ajanların geçici taslakları ve eski keşif betikleri (bkz. `scratch/README.md`) |
| `tests/` | Test paketi |
| `STATUS.md` | Kayıtlardan yeniden üretilen Türkçe durum raporu |
| `NOTLAR.md` | İnsanın yönergeleri ve onayları |
| `EKSIKLER.md` | Bilinen eksiklerin tek listesi |
| `STOP` | Varsa çalışma bir sonraki adımdan önce durur; yeniden başlatmadan önce silinir |

`config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md` ve `NOTLAR.md` insana aittir;
ajanlar değiştirmez. Eski A veri yolları `H:/algoritmic_hyblock_data` ve `H:/algoritmic_hyblock_locked` dizinleridir. B, `config/native.toml` ve kendi `state/native_installation.json` kaydıyla ayrı veri kopyasını kullanır.

Aşağıdaki komutlar ortak kayıt katmanının insan tarafından kullanılabilen yardımcı araçlarıdır. Native model işçileri canonical kayıtları bu komutlarla değiştirmez; işlemleri broker uygular. Native ortamı kurmak için yukarıdaki başlatıcı ve sabit bağımlılık dosyalarını kullanın:

```powershell
# JSON Schema dosyalarını üretir.
.\.venv\Scripts\python -m lab export-schemas
# JSON dosyasını veya JSONL satırlarını doğrular; --type NAME isteğe bağlıdır.
.\.venv\Scripts\python -m lab validate templates\hypothesis_card.example.json
# Hipotezi kaydeder ve kimliğini yazdırır.
.\.venv\Scripts\python -m lab register templates\hypothesis_card.example.json
# Sıradaki spesifikasyon sürümünü ekler.
.\.venv\Scripts\python -m lab add-spec templates\spec.example.json
# Gerekçeli durum geçişini uygular; --actor varsayılanı cli'dır.
.\.venv\Scripts\python -m lab transition H-0001 parked --reason "İnsan değerlendirmesi bekleniyor"
# Benzer kayıtları ve mezarlık girdilerini gösterir.
.\.venv\Scripts\python -m lab similar templates\hypothesis_card.example.json
# Sıradaki aktörü ve hipotezi gösterir.
.\.venv\Scripts\python -m lab next
# STATUS.md dosyasını yeniler.
.\.venv\Scripts\python -m lab status
# Kimliği ayırmadan sıradaki değeri gösterir (H, D, R, Q, L, RC).
.\.venv\Scripts\python -m lab new-id H
# Testleri çalıştırır.
.\.venv\Scripts\python -m pytest
```

## Eski A turları bu branch'te devre dışıdır

`scripts/run_tours.cmd`, `lab run --tours` ve `lab cycle`, eski A orkestratörünün girişleridir. Native modda dış sağlayıcı başlamadan reddedilir. B'yi bunlarla başlatmayın; `lab native` komutlarını ve App sidecar'ını kullanın. `docs/08-isletim.md` eski A işletim referansıdır. B'nin STOP ve toparlanma davranışı `docs/11-antigravity-baslatma.md` içinde açıklanır.

Zamanlar UTC ve `Z` son ekiyle saklanır. Durum raporu İstanbul saatini de gösterir. Çıkış kodları: `0` başarı, `1` doğrulama/kullanım hatası, `2` kural nedeniyle ret.

## Veri

Bu bölüm ortak veri katmanının tarihsel çalışma biçimini anlatır. Native B ilk arşivi bootstrap ile dondurur; çalışma sırasında ücretli Hyblock yenilemesi yapmaz. `hyblock-fetch` native modda engellenir. Yeni ücretsiz yardımcı kaynaklar `FreeSource` sözleşmesiyle ayrı release olarak alınır; var olan arşiv veya eski veri kimliği üzerine yazılmaz.

Sabit 20 sembol `config/universe.toml`, UTC tarih penceresi ve veri ayarları `config/data.toml` içindedir. Binance arşivleri SHA-256 ile doğrulanır; aylık dosya yoksa mumlar günlük arşivlerden, fonlama REST API'den alınır. Veriler veri seti/sembol/ay başına Parquet olarak `H:/algoritmic_hyblock_data/parquet/` altında tutulur. Manifest, metadata ve tam kalite raporu aynı veri dizinindedir; kısa rapor `state/data_quality.md` dosyasına yazılır.

```powershell
.\.venv\Scripts\python -m lab data download
.\.venv\Scripts\python -m lab data check
.\.venv\Scripts\python -m lab data snapshot
.\.venv\Scripts\python -m lab data summary
```

İndirmeyi sınırlamak için `--datasets klines_1m funding`, `--symbols BTCUSDT ETHUSDT`; mevcut ayları yenilemek için `--force` kullanılır. `LAB_DATA_DIR` ve `LAB_LOCKED_DIR` ile yol değiştirme davranışı yalnız eski A/ortak çekirdek modunda korunur. Native B, testlerde de `LAB_DATA_DIR` ve `LAB_LOCKED_DIR` değerlerini veri yolu seçmek için kullanmaz.

`python -m lab data hyblock-fetch` ortak Drive klasörünü günceller ve ZIP dosyalarını SHA-256 ile doğrular. `python -m lab data hyblock-import` tabloları doğrudan ZIP dosyalarından aylık Parquet'e yazar. Her veri seti bir uç noktaya karşılık gelir ve tüm borsa, varyant ve değer sütunlarını içerir. Ayı aşan kaynak parçalarının satırları zaman damgasının UTC ayına yazılır. Tekrarlanan dakikalarda ve görüntülerde sıralamadaki son kaynak dosya geçerlidir. `python -m lab data hyblock-verify` Parquet satır ve boş hücre sayılarını kaynak kataloglarıyla karşılaştırır ve `state/hyblock_verify.md` raporunu yazar.

2026-07-01 ve sonrası kilitli holdout olarak `H:/algoritmic_hyblock_locked/parquet/` dizinine yazılır. Yükleyici bu aralığı okumak için `allow_holdout=True` gerektirir. Hyblock içe aktarımı arşivin tamamını saklar ve yükleyici istenen tarih aralığını uygular. Verideki `ts` UTC milisaniyedir. Stratejiler Hyblock ve `metrics_5m` satırlarını `available_ts` anından itibaren kullanır.

## Backtest

`implemented` durumundaki hipotezin geçerli spec, implementation note ve
`strategy_v<N>.py` dosyalarıyla çalışır. Örnek sözleşme `templates/strategy.example.README.md` içindedir.

Hyblock satırları yalnızca BTCUSDT ve ETHUSDT için bulunur. Veri setini `DATASETS` içinde bildirin ve `ctx.hyblock(dataset)` ile ham satırlarını alın. Ek olmadan bütün borsalar ve varyantlar yüklenir; `@exchange` eki yalnızca adı verilen borsayı yükler. Örnekte `on_bars` bütün borsaların ve bütün büyüklük dilimlerinin uzun tasfiyelerini, bilindikleri ilk bar kapanışına göre toplar.

```python
from lab.harness.api import on_bars

DATASETS = ["hb_liquidation"]

def long_liquidations(ctx):
    return on_bars(ctx, ctx.hyblock("hb_liquidation"), "long_liquidation")
```

```powershell
.\.venv\Scripts\python -m lab leakcheck H-0001
.\.venv\Scripts\python -m lab backtest H-0001
```

`leakcheck` statik ve kesilmiş veri kontrollerini yapar; araştırma kayıtlarını değiştirmez.
`backtest`, araştırma ve doğrulama bölgelerinde ücret, kayma, funding ve likidasyonu
hesaplar ve sonuçları kaydeder. Eski A profili kendi kabul kurallarını kullanır; native pratik profilde maliyet/gecikme stresleri uyarıdır. Native üretim akışı, bu hesapları korunan deterministik worker üzerinden yürütür.
`backtest` kilitli holdout verisini hiçbir zaman okumaz.
