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

## Bellek sınırı, P4A uyumu ve hızlı büyük-tablo indirgeme

Deterministik worker süreçleri Linux cgroup v2 altında sabit bellek tavanıyla çalışır (varsayılan `12 GiB`, `MemorySwapMax=0`, `OOMPolicy=kill`). `hb_liquidation` ve `hb_bid_ask` gibi çok borsa/çok varyantlı ham Hyblock tabloları 50M–122M satır içerebilir ve harness tarafından salt okunur disk-destekli `mmap`, `pd.Categorical` (`symbol`, `exchange`, `variant`), `int64` (`ts`, `available_ts`), `float64` değer sütunları ve artan sıralı `available_ts` olarak sağlanır.

### Birleşik `verify_backtest` (P4A) kaynak kuralları

- Modül seviyesinde yalnız izinli `import`, `def` ve saf sabit atamaları kullanın. `PROFILES` / `PROFILE_CFG` gibi sözlükleri saf sabit literal/comprehension ile tanımlayın veya `target_weights()` içinde oluşturun; modül seviyesinde `PROFILES = _make_profiles()` gibi fonksiyon çağrıları ve `class`/`for`/`if` blokları P4A uygunluğunu bozar.
- Sırasız `set` üzerinde doğrudan döngü veya comprehension kurmayın (`tuple`/`list`/`sorted` kullanın), `random` import etmeyin ve modül seviyesi koleksiyonları değiştirmeyin.

### Sonuç-eşdeğer hızlı ve düşük-bellekli tarama

- Tüm 50M+ satır üzerinde aynı anda çok sayıda tam uzunlukta `int64`/`float64` NumPy kopyası (`pd.factorize`, art arda `np.where`/`np.flatnonzero`, tam tablo `np.lexsort` vb.) oluşturmayın; hedef tepe anonim RAM kullanımını 2–3 GiB altında tutun.
- Kategori eşleme tablosunu (`lut`) döngü dışında `.cat.categories` üzerinden tek seferde kurun ve eksik kategori kodu `-1` son kategoriye kaymasın diye her zaman önce `codes >= 0` maskesi uygulayın.
- Chunk döngüsünde tam DataFrame `rows.iloc[st:en]`, chunk içi `pd.factorize` ve zaten sayısal sütunlarda gereksiz `pd.to_numeric` yerine sütunların `to_numpy(copy=False)` dizilerini doğrudan 2M–4M satırlık dilimlerle okuyun.
- Spec'teki minimum gözlem, son-15-dk tazelik, medyan/aralık donma kontrolü, bozuk veri maskesi ve ardışık sıfır değişimi gibi durum taşıyan küçük döngüleri sonuçları değiştirmeden koruyun.
- Basit `sum`/`last` indirgemelerinde `on_bars(...)` veya `NaN` filtrelenmiş deterministik vektörel indirgeme kullanın; `[100.0, NaN]` bozulması ve tekrarlı indeks sıra belirsizliği nedeniyle genel `out[idx] = val` atamasını kullanmayın.

```python
import numpy as np
import pandas as pd


def chunked_hyblock_on_bars(ctx, rows, column, how="last", chunk_rows=2_000_000):
    n_bars = len(ctx.index)
    n_sym = len(ctx.symbols)
    out = np.full((n_bars, n_sym), np.nan, dtype=np.float64)
    if rows is None or len(rows) == 0 or n_bars == 0 or n_sym == 0:
        return pd.DataFrame(out, index=ctx.index, columns=ctx.symbols, dtype="float64")
    if how not in ("last", "sum"):
        raise ValueError(f"Unsupported reduction: {how}")
    if how == "last" and not rows["available_ts"].is_monotonic_increasing:
        rows = rows.sort_values("available_ts", kind="stable")
    sym_map = {s: i for i, s in enumerate(ctx.symbols)}
    sym_col = rows["symbol"]
    if isinstance(sym_col.dtype, pd.CategoricalDtype):
        sym_codes = sym_col.cat.codes.to_numpy(copy=False)
        sym_lut = np.array([sym_map.get(str(c), -1) for c in sym_col.cat.categories], dtype=np.int16)
    else:
        raw_codes, uniques = pd.factorize(sym_col, sort=False)
        sym_codes = np.asarray(raw_codes, dtype=np.int32)
        sym_lut = np.array([sym_map.get(str(c), -1) for c in uniques], dtype=np.int16)
    av_arr = rows["available_ts"].to_numpy(copy=False)
    val_arr = rows[column].to_numpy(dtype=np.float64, copy=False, na_value=np.nan)
    closes = ctx.bar_close_ts.to_numpy(copy=False)
    out_flat = out.reshape(-1)
    seen = np.zeros(n_bars * n_sym, dtype=bool)
    n_rows = len(rows)
    for start in range(0, n_rows, chunk_rows):
        stop = min(start + chunk_rows, n_rows)
        sc = sym_codes[start:stop]
        m_sc = sc >= 0
        if not np.any(m_sc):
            continue
        s_idx = np.where(m_sc, sym_lut[np.where(m_sc, sc, 0)], -1)
        m_sym = s_idx >= 0
        if not np.any(m_sym):
            continue
        av_c = av_arr[start:stop][m_sym]
        bars = np.searchsorted(closes, av_c, side="left")
        m_bar = bars < n_bars
        if not np.any(m_bar):
            continue
        b_bar = bars[m_bar]
        s_bar = s_idx[m_sym][m_bar]
        v_c = val_arr[start:stop][m_sym][m_bar]
        if how == "sum":
            flat_all = b_bar * n_sym + s_bar
            first_seen = ~seen[flat_all]
            if np.any(first_seen):
                out_flat[np.unique(flat_all[first_seen])] = 0.0
                seen[flat_all[first_seen]] = True
            m_fin = np.isfinite(v_c)
            if np.any(m_fin):
                np.add.at(out_flat, flat_all[m_fin], v_c[m_fin])
        else:
            m_fin = np.isfinite(v_c)
            if not np.any(m_fin):
                continue
            flat = b_bar[m_fin] * n_sym + s_bar[m_fin]
            v_ok = v_c[m_fin]
            rev_u, rev_pos = np.unique(flat[::-1], return_index=True)
            out_flat[rev_u] = v_ok[len(flat) - 1 - rev_pos]
    return pd.DataFrame(out, index=ctx.index, columns=ctx.symbols, dtype="float64")
```
