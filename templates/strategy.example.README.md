# Strategy Contract

Each version lives in `research/<H-id>/strategy_v<N>.py`.
`TIMEFRAME` is chosen from the harness list in `config/system.toml`.
`DATASETS` declares the optional funding, metrics, and Hyblock datasets used by the signal.
`SYMBOLS = None` inherits the spec symbols first, then falls back to the fixed universe.
Kline and mark-price data are always loaded.
The harness always applies funding to open positions; list `funding` in `DATASETS` only when the signal reads it directly.

`target_weights(ctx, params)` returns a pandas DataFrame.
The index consists of int64 UTC millisecond bar opens, a subset of `ctx.index`.
Columns are a subset of `ctx.symbols`. Missing weights are treated as zero.
Total absolute weight must never exceed `spec.leverage`.
A weight of `2.0` denotes a long position with notional equal to twice equity.
Example parameters: `threshold=0.0001`, `leverage_per_symbol=0.1`.

The weight for bar `k` must depend solely on information known by bar `k`'s close.
That weight executes at the open of bar `k+1`; no same-bar trading occurs.
Funding is visible only when its settlement timestamp is strictly before bar close.
Metrics are visible once `available_ts <= bar_close_ts`.
Prices and features live on `ctx`; treat all frames as read-only.
Use `ctx.funding_rate` and `ctx.funding_interval_hours` for funding.
Access metrics via `ctx.metric("oi")` (requires the corresponding `DATASETS` entry).
Never use negative shifts, backfills, or whole-series normalization.
The harness enforces static checks and truncated-data equivalence checks.
Holdout data is never readable at this stage.

Declare any Hyblock dataset in `DATASETS` and read raw rows with `ctx.hyblock(dataset)`.
`DATASETS = ["hb_liquidation"]` loads every exchange and variant; `dataset@exchange` loads only the named exchange. Pass the base dataset name to `ctx.hyblock(...)`.
Raw rows include `symbol`, `ts`, `available_ts`, `exchange`, `variant`, and endpoint-specific value columns.
Minute series become available after one minute and hourly snapshots after one hour. Hyblock rows exist for BTCUSDT and ETHUSDT only.

`on_bars` maps each row to the first bar closing at or after `available_ts`. Filter rows before reducing.
The example below sums long liquidations per bar across all exchanges and size buckets. The spec dictates which rows to include.

```python
from lab.harness.api import on_bars

DATASETS = ["hb_liquidation"]

def long_liquidations(ctx):
    rows = ctx.hyblock("hb_liquidation")
    return on_bars(ctx, rows, "long_liquidation")
```

Supported `on_bars` reductions are `sum`, `last`, `first`, `max`, `min`, `mean`, and `count`. Bars and symbols without rows remain `NaN`.

## Memory Ceiling, P4A Eligibility, and Fast Large-Table Reduction

Deterministic worker processes execute under a strict Linux cgroup v2 memory cap (default `12 GiB`, `MemorySwapMax=0`, `OOMPolicy=kill`). Multi-exchange, multi-variant raw Hyblock tables such as `hb_liquidation` and `hb_bid_ask` can contain 50M–122M rows and are provided by the harness as read-only disk-backed `mmap` frames with `pd.Categorical` (`symbol`, `exchange`, `variant`), `int64` (`ts`, `available_ts`), `float64` value columns, and monotonically increasing `available_ts`.

### Unified `verify_backtest` (P4A) Source Rules

- At module scope, use only permitted `import`, `def`, and pure constant assignments. Define profile mappings such as `PROFILES` / `PROFILE_CFG` via pure constant literals/comprehensions or construct them inside `target_weights()`; module-level function calls like `PROFILES = _make_profiles()` and module-level `class`/`for`/`if` blocks break P4A eligibility.
- Never iterate or build comprehensions directly over unordered `set` objects (use `tuple`/`list`/`sorted`), never import `random`, and never mutate module-level collections.

### Result-Equivalent Fast, Low-Memory Scanning

- Avoid allocating multiple simultaneous full-length `int64`/`float64` NumPy copies across 50M+ rows (`pd.factorize`, chained `np.where`/`np.flatnonzero`, full-table `np.lexsort`, etc.); keep peak anonymous RAM below 2–3 GiB.
- Build category lookup tables (`lut`) once outside the loop from `.cat.categories`, and always guard with `codes >= 0` before indexing so missing category code `-1` never wraps to the last category.
- Inside chunk loops, avoid full DataFrame slicing (`rows.iloc[st:en]`), per-chunk `pd.factorize`, and redundant `pd.to_numeric` calls on already-numeric columns; slice `to_numpy(copy=False)` column arrays directly in 2M–4M row chunks.
- Preserve small stateful loops required by the spec—such as minimum observation counts, last-15-minute freshness checks, median/range stall checks, corrupt-data masks, and consecutive-zero transitions—without altering results.
- For simple `sum`/`last` reductions, use `on_bars(...)` or deterministic `NaN`-filtered vectorized reductions; never rely on bare `out[idx] = val` scatter assignment due to `[100.0, NaN]` overwrites and duplicate-index ordering ambiguity.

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
