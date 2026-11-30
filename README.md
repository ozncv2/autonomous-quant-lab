# Algoritmic Hyblock

## Bu branch: Antigravity native B sistemi

`antigravity-native`, eski Fable/Astra + Opus araştırmasından bağımsız B sistemidir. Model işleri Antigravity App içindeki **tek normal Gemini controller konuşması** ve iki araçları sınırlandırılmış custom worker profiliyle yürür. Sabit native Dynamic Workflow, kalıcı görev kuyruğu ve deterministik Python kontrol katmanı korunur. Claude/Codex CLI, dış model API'si veya headless model servisi kullanılmaz.

Güncel işletim sözleşmesi [docs/14-antigravity-otonom-isletim.md](docs/14-antigravity-otonom-isletim.md), uygulanacak devam prompt'u [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md) içindedir. **Altı ayrı App projesi, altı model/efor arayüz kabulü ve Conversations API ortam değişkenleri varsayılan controller modunun gereksinimi değildir.** Belgeler 10, 11 ve 13 eski lane işletimini tarihsel referans olarak korur.

A'nın checkout'unda branch değiştirme. B clone'u henüz yoksa ayrı tam clone oluştur:

~~~bash
git clone --branch antigravity-native --single-branch https://github.com/ozncv2/algoritmic_hyblock.git algoritmic_hyblock_antigravity
cd algoritmic_hyblock_antigravity
~~~

B zaten kuruluysa mevcut clone'u ve yerel değişiklikleri koruyarak güncelle. `local_ready=true` durumunda `.venv`, B verisi, kuyruk ve checkpoint'ler yeniden kurulmaz. Normal Gemini konuşmasında [başlangıç dosyasındaki tek prompt'u](ANTIGRAVITY_START.md) uygula: `native finalize` mevcut arşivi kopyalamadan B dosyalarını, workspace hook'larını ve aynı tek App sidecar'ını hazırlar; ardından sabit `workflows/native_start.py` gerçek native Dynamic Workflow olarak çalıştırılır.

Başlangıç workflow'u gerçek `CONVERSATION_ID` üzerinden controller'ı bağlar ve kayıtlı iki profilin gerçek `finish` dönüşünü alır. Workflow normal Python komutuyla çalıştırılmaz. Hatalı `\\H:\...` CWD'si terminali engelliyorsa açık CWD sunan, gerçekten çalışan native workflow aracını doğru B köküyle kullan. Desteklenmeyen App proje API'si veya credential keşfi gerekmez.

`runtime.execution_mode="controller"` ve `max_active=1` varsayılandır. Altı mevcut fiziksel spool/lane, roller ve bağımsız ilk analiz/audit yargıları korunur; aynı controller görevleri sırayla yürütür. Lane adları farklı modellerin kullanıldığını kanıtlamaz. Çocuklar `model="inherit"` kullanır; hook'un gözlediği model saklanır, gözlenmeyen efor `unreported` kalır. Tercih erişilebilir en güçlü Gemini/Neon Extra ayarıdır; yalnız gerçekten desteklenen native yetenekle seçilir.

`hyblock-research-worker` dosya/terminal/MCP araçları olmadan görev paketinden üretir. `hyblock-data-worker` yalnız `search_web` ve `read_url_content` ile ücretsiz kaynak araştırır. Kod ve kaynak tanımı şemalı sonuç olarak döner; uygulama/veri/backtest işlemini deterministik katman yapar. Bu araç sınırı ayrı Windows sandbox'ı kurulduğu iddiası değildir.

B için kurulum, devam eden hata düzeltme, gerekli test ve `antigravity-native` branch'ine commit/push yetkisi vardır. Supervisor bakım olayını aynı controller'a iletir; `ag-native-maintain` güvenli claim, düzeltme ve kanıtlı report akışını uygular. İkinci broker açılmaz, etkin/belirsiz attempt silinmez ve STOP otomatik kaldırılmaz. Olağan teknik sorunlar yeni kullanıcı prompt'una bağımlı bırakılmaz; gerçek login veya açık platform reddi ayrı ve somut bildirilir.

Mevcut B venv'inde temel durum/işletim komutları:

~~~bash
python -E -s -B -m lab native doctor
python -E -s -B -m lab native status
python -E -s -B -m lab native maintenance status
python -E -s -B -m lab native stop
python -E -s -B -m lab native resume
~~~

`resume` kullanıcının devam yetkisiyle uygulanır. Yalnız sidecar config'i veya setup heartbeat'i araştırmanın çalıştığı anlamına gelmez; strict preflight, güncel araştırma heartbeat'i ve gerçek task/attempt sonucu ayrı gözlenir. Yerel testler, henüz çalıştırılmamış Windows/App native kabulünün yerine geçmez. App/host kapanması, kota veya platform kesintisi model çalışmasını durdurabilir; bunlar bekleme/bakım olarak ele alınır.

Yeni makinede bağımlılıksız ilk teşhis `scripts/native_doctor.py` ile `-E -S -B` kullanır. Gerçek eksiklikte Windows `scripts/native_bootstrap.ps1`, Linux/macOS `scripts/native_bootstrap.sh` kendi ortamını hazırlar; runtime/test bağımlılıkları `requirements-native.txt` ve `requirements-native-dev.txt` dosyalarında sabitlenir. Kaynak/B hedefleri gerçek makineye göre açıkça verilir. İlk B kopyası fiziksel ve hash doğrulamalıdır; Git worktree, hardlink veya A ile sürekli eşitleme kullanılmaz.

B veri yolları kendi config'i ve `state/native_installation.json` kaydından gelir; varsayılan hedefler `H:/algoritmic_hyblock_agy_data` ve `H:/algoritmic_hyblock_agy_locked` dizinleridir. Windows User/Machine ortamına `LAB_*` yazılmaz. Kalıcı `LAB_DATA_DIR`/`LAB_LOCKED_DIR` kaydı veya tamamlanamayan registry denetimi host engelidir; global ayar otomatik silinmez. Miras PATH'in ilgisiz G girdileri hedefe erişmeden yalnız B alt sürecinde ayıklanır. Ortak PATH, A, `NOTLAR.md` ve `G:` sürücüsü korunur; A'nın G worktree'si incelenmez veya prune edilmez.

Araştırma mevcut Hyblock arşivini merkeze alır ve ücretsiz ek kaynak kullanabilir. Aktif başarı profili aynı adayın train, validation ve test dönemlerinin **her birinde** maliyet sonrası net pozitifliktir; başlangıç sınırları %25 düşüş ve 1x brüt maruziyettir. Hesap/sızıntı/spec kusurları engeldir; p değeri, Sharpe, düşük örneklem ve stres sonuçları tek başına ret nedeni değildir. Başarısız adaydan sonra yeni araştırma açılır, başarılı paketten sonra da STOP'a kadar sürer. Ücretli yeni Hyblock verisi veya yeni ileri pencere beklenmez; gerçek para işlemi açılmaz.

## Ortak çekirdek ve eski sistem referansı

Binance USDT-M vadeli işlemleri için sürekli strateji araştırmasının temel sözleşme katmanı. Phase 0; hipotez ve spesifikasyon kayıtlarını, dosya güvenliğini, benzerlik denetimini, yaşam döngüsünü ve deterministik kabul kapısını sağlar. Phase 1a piyasa verilerini indirme, doğrulama ve yükleme katmanını ekler. Phase 1b sızıntı kontrollerini ve backtest motorunu sağlar. Phase 2 orkestratörü, ajan rollerini, görev metinlerini ve brifingleri ekler.

Aşağıdaki çekirdek açıklamaları ve eski belgeler tarihsel referans olarak korunur. Bu branch'te etkin işletim [tek controller sözleşmesi](docs/14-antigravity-otonom-isletim.md) ve native başlatıcıdır; belge 10 araştırma hedeflerinin tarihsel tasarımını korur. `config/system.toml` içindeki eski `[models]`, `[agents]` ve `[codex]` sağlayıcı ayarları B'de model başlatmaz; ortak veri, trading ve harness sözleşmeleri için dosya korunur. Native model/lane ayarları `config/native.toml` dosyasındadır.

Projenin amacı, mimarisi, geçmişi, sonuçları, riskleri ve yol haritası için [docs/](docs/README.md) klasörüne bakın.

| Yol | Amaç |
|---|---|
| `docs/` | Projenin amacı, mimarisi, verisi, sonuçları, riskleri, yol haritası, işletimi ve sözlüğü |
| `config/` | Sistem ayarları, evren, veri ayarları, veri kataloğu ve insanın belirlediği kabul eşikleri |
| `lab/` | Orkestratör, veri katmanı, backtest harness'i, kapı, kayıt işlemleri ve komut satırı |
| `.agents/skills/` | Native bootstrap, task, bakım, analiz, protokol, sentez, geliştirme, audit ve veri yönergeleri |
| `.agents/agents/` | Native workflow'un kayıtlı araştırma ve ücretsiz web worker profilleri |
| `workflows/` | Native üst düzey await içeren sabit start/task script'leri ve eski lane smoke script'i |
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
| `EKSIKLER.md` | Tarihsel/ürün sınırlamaları; canlı B kurulum durumu `native doctor/status` ile okunur |
| `STOP` | Yeni sevki durdurur; yalnız kullanıcının devam yetkisiyle `native resume` kaldırır |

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

`scripts/run_tours.cmd`, `lab run --tours` ve `lab cycle`, eski A orkestratörünün girişleridir. Native modda dış sağlayıcı başlamadan reddedilir. B'yi bunlarla başlatmayın; `lab native` komutlarını ve App sidecar'ını kullanın. `docs/08-isletim.md` eski A işletim referansıdır. B'nin STOP ve toparlanma davranışı [güncel işletim sözleşmesinde](docs/14-antigravity-otonom-isletim.md) açıklanır.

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
