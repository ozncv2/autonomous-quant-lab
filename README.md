# Algoritmic Hyblock

Binance USDT-M vadeli işlemleri için sürekli strateji araştırmasının temel sözleşme katmanı. Phase 0; hipotez ve spesifikasyon kayıtlarını, dosya güvenliğini, benzerlik denetimini, yaşam döngüsünü ve deterministik kabul kapısını sağlar. Phase 1a piyasa verilerini indirme, doğrulama ve yükleme katmanını ekler. Phase 1b sızıntı kontrollerini ve backtest motorunu sağlar. Phase 2 orkestratörü, ajan rollerini, görev metinlerini ve brifingleri ekler.

Projenin amacı, mimarisi, geçmişi, sonuçları, riskleri ve yol haritası için [docs/](docs/README.md) klasörüne bakın.

| Yol | Amaç |
|---|---|
| `docs/` | Projenin amacı, mimarisi, verisi, sonuçları, riskleri, yol haritası, işletimi ve sözlüğü |
| `config/` | Sistem ayarları, evren, veri ayarları, veri kataloğu ve insanın belirlediği kabul eşikleri |
| `lab/` | Orkestratör, veri katmanı, backtest harness'i, kapı, kayıt işlemleri ve komut satırı |
| `.claude/agents/` | Analist, geliştirici ve denetçi rollerinin tanımları |
| `prompts/` | Her adımın görev metni (yeni hipotez, inceleme, uygulama, denetim, terfi, derleme) |
| `schemas/` | `lab export-schemas` ile üretilen JSON Schema dosyaları |
| `templates/` | Doğrulanabilir örnek kayıtlar ve örnek strateji |
| `research/` | Hipotez kartları, sürümlü spec'ler, strateji kodları, sonuç kartları ve denetimler |
| `state/` | Eklemeli günlükler (olay, karar, ders, mezarlık, karne, defter), analist özeti, veri raporları |
| `scripts/` | Windows'ta turları ve durum raporunu başlatan betikler |
| `reports/`, `research_notes/` | Tasarım aşamasındaki derin araştırma raporları ve notları |
| `scratch/` | Ajanların geçici taslakları ve eski keşif betikleri (bkz. `scratch/README.md`) |
| `tests/` | Test paketi |
| `STATUS.md` | Kayıtlardan yeniden üretilen Türkçe durum raporu |
| `NOTLAR.md` | İnsanın yönergeleri ve onayları |
| `EKSIKLER.md` | Bilinen eksiklerin tek listesi |
| `STOP` | Varsa çalışma bir sonraki adımdan önce durur; yeniden başlatmadan önce silinir |

`config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md` ve `NOTLAR.md` insana aittir;
ajanlar değiştirmez. Piyasa verileri depo dışında `H:/algoritmic_hyblock_data` dizininde tutulur. Kilitli veri yolu `H:/algoritmic_hyblock_locked` olarak ayarlıdır.

Komutları depo kökünde mevcut sanal ortamın Python'u ile çalıştırın; paket kurulumu gerekmez:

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

## Turlar

```powershell
# Araştırma turlarını görünmez bir pencerede başlatır; günlük H:\algoritmic_hyblock_data\logs\run.log.
scripts\run_tours.cmd 5
# Aynı işi ön planda yapar.
.\.venv\Scripts\python -m lab run --tours 5
# Yalnızca sıradaki tek adımı çalıştırır.
.\.venv\Scripts\python -m lab cycle
```

Kökte `STOP` dosyası oluşturmak çalışmayı bir sonraki adımdan önce bitirir. Ayrıntılar `docs/08-isletim.md` içindedir.

Zamanlar UTC ve `Z` son ekiyle saklanır. Durum raporu İstanbul saatini de gösterir. Çıkış kodları: `0` başarı, `1` doğrulama/kullanım hatası, `2` kural nedeniyle ret.

## Veri

Sabit 20 sembol `config/universe.toml`, UTC tarih penceresi ve veri ayarları `config/data.toml` içindedir. Binance arşivleri SHA-256 ile doğrulanır; aylık dosya yoksa mumlar günlük arşivlerden, fonlama REST API'den alınır. Veriler veri seti/sembol/ay başına Parquet olarak `H:/algoritmic_hyblock_data/parquet/` altında tutulur. Manifest, metadata ve tam kalite raporu aynı veri dizinindedir; kısa rapor `state/data_quality.md` dosyasına yazılır.

```powershell
.\.venv\Scripts\python -m lab data download
.\.venv\Scripts\python -m lab data check
.\.venv\Scripts\python -m lab data snapshot
.\.venv\Scripts\python -m lab data summary
```

İndirmeyi sınırlamak için `--datasets klines_1m funding`, `--symbols BTCUSDT ETHUSDT`; mevcut ayları yenilemek için `--force` kullanılır. Testlerde `LAB_DATA_DIR` ve `LAB_LOCKED_DIR` ortam değişkenleri sistemdeki veri yollarını geçersiz kılar.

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
hesaplar; maliyet/gecikme streslerini kapıya uygular ve sonuçları kaydeder.
`backtest` kilitli holdout verisini hiçbir zaman okumaz.
