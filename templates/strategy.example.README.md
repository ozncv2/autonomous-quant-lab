# Strateji sözleşmesi

Her sürüm `research/<H-id>/strategy_v<N>.py` dosyasında bulunur.
`TIMEFRAME`, `config/system.toml` içindeki harness listesinden seçilir.
`DATASETS` sinyalin kullandığı isteğe bağlı fonlama, metrik ve Hyblock veri setlerini içerir.
`SYMBOLS = None`, önce spec sembollerini, sonra sabit evreni kullanır.
Kline ve mark verileri her zaman yüklenir.
Fonlama her pozisyona harness tarafından her zaman uygulanır; `funding` yalnızca sinyalde kullanılacaksa `DATASETS` içine yazılır.

`target_weights(ctx, params)` bir pandas DataFrame döndürür.
İndeks int64 UTC milisaniye bar açılışlarıdır; `ctx.index` alt kümesidir.
Sütunlar `ctx.symbols` alt kümesidir. Eksik ağırlıklar sıfır sayılır.
Toplam mutlak ağırlık `spec.leverage` değerini aşamaz.
`2.0` ağırlık, özkaynağın iki katı büyüklükte uzun pozisyon demektir.
Örnek parametreler: `threshold=0.0001`, `leverage_per_symbol=0.1`.

Bar k ağırlığı, yalnızca o bar kapanışına kadar bilinen verilerle belirlenir.
Bu ağırlık k+1 barının açılışında uygulanır; aynı barda işlem yapılmaz.
Funding, ödeme zamanı bar kapanışından kesin olarak önceyse görünür.
Metrikler `available_ts <= bar_close_ts` olduğunda görünür.
Fiyatlar ve özellikler `ctx` içindedir; çerçeveleri salt okunur kabul edin.
Funding için `ctx.funding_rate` ve `ctx.funding_interval_hours` kullanılır.
Metrikler `ctx.metric("oi")` gibi çağrılır; ilgili DATASETS girdisi gerekir.
Gelecek kaydırma, geriye doldurma ve tüm seriyle normalizasyon kullanmayın.
Harness statik kontrol ve kesilmiş veriyle sonuç eşitliği kontrolü uygular.
Holdout bu aşamada okunmaz.

Hyblock veri setini `DATASETS` içinde bildirin ve ham satırlarını `ctx.hyblock(dataset)` ile alın.
`DATASETS = ["hb_liquidation"]` bütün borsaları ve varyantları yükler; `dataset@exchange` yalnızca adı verilen borsayı yükler. Çağrıda veri setinin temel adını kullanın.
Ham satırlar `symbol`, `ts`, `available_ts`, `exchange`, `variant` ve uç noktanın değer sütunlarını içerir.
Dakika verileri bir dakika, saatlik görüntüler bir saat sonra kullanılabilir. Hyblock satırları BTCUSDT ve ETHUSDT için bulunur.

`on_bars` her satırı `available_ts` anında veya sonrasında kapanan ilk bara atar. Kullanacağınız satırları önce filtreleyebilirsiniz.
Bu örnek bütün borsalardaki ve bütün büyüklük dilimlerindeki uzun tasfiyeleri bar başına toplar. Hangi satırların kullanılacağını spec belirler.

```python
from lab.harness.api import on_bars

DATASETS = ["hb_liquidation"]

def long_liquidations(ctx):
    rows = ctx.hyblock("hb_liquidation")
    return on_bars(ctx, rows, "long_liquidation")
```

`on_bars` için işlemler `sum`, `last`, `first`, `max`, `min`, `mean` ve `count` değerleridir. Satırı olmayan bar ve semboller `NaN` kalır.

## Bellek sınırı ve büyük Hyblock tabloları

Deterministik worker süreçleri Linux cgroup v2 altında sabit bellek tavanıyla çalışır (varsayılan `12 GiB`, `MemorySwapMax=0`, `OOMPolicy=kill`). `hb_liquidation` gibi çok borsa/çok varyantlı ham Hyblock tabloları 50M–122M satır içerebilir ve harness tarafından salt okunur disk-destekli `mmap` + kategorik sütunlar olarak sağlanır.

- Tüm 50M+ satır üzerinde aynı anda onlarca tam uzunlukta `int64`/`float64` NumPy kopyası (`pd.factorize`, art arda `np.where`/`np.flatnonzero`, tam tablo `np.lexsort` vb.) oluşturmayın; bu desen tek çağrıda 12 GiB sınırını aşarak `StrategyMemoryLimitExceeded` hatasına yol açar.
- Büyük tabloları sınırlı satır dilimleriyle (ör. 2M–4M satırlık chunk döngüsüyle) okuyup bar/gün bazlı toplamlara indirgeyin; kategorik sütunlarda `pd.factorize` yerine doğrudan `.cat.codes` (`int8`/`int16`) + `.cat.categories` eşlemesini kullanın ve ara dizileri serbest bırakın. Hedef tepe anonim RAM kullanımını 2–3 GiB altında tutun.
