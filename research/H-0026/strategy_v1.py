"""H-0026 v1: OKX BTC (coin-margined) liquidation wave versus early Binance participation;
trade the forced-flow direction on Binance BTCUSDT for eight hours.

Timing (15m bars, index = bar open; a = calendar bar opening 00:00 or 12:00 UTC):
- O = okx_perp_coin, B = binance_perp_stable, buckets 1..7, rows on the first bar whose
  close >= available_ts. Net = short_liquidation - long_liquidation (forced buy - sell).
- V = sum of quote_volume a-96..a-1. D = O net a-8..a-1, s = sign(D), x = |D|/V.
- c = B gross in direction s over a-8..a / O gross in direction s over a-8..a-1.
- Y_i = B net i+1..i+32 * s_i / V_i (history only).
- Neighbours: previous 180 calendar decision times, valid, Y complete, s_i = s; 24 nearest
  by |ln(x_i/x)| (ties: newer first); sorted by c_i (ties: older first); L/U = median Y of
  first/last eight; S = 0 if c_(8) == c_(17); else q = max(0, min(L, L-U)),
  r = P(c, {c_i}), S = (1 - 2r) q. p = P(|S|, {|S_i|}) over the previous 180 decision
  times' nonzero same-sign S_i (at least 12).
- Entry at the close of a: rows a..a+31 = 0.50 * s, row a+32 = 0.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["hb_liquidation@okx_perp_coin", "hb_liquidation@binance_perp_stable"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
EXCHANGES = ("okx_perp_coin", "binance_perp_stable")   # 0 = O, 1 = B
VARIANTS = {str(k): k for k in range(1, 8)}
N_BUCKETS = 7
N_MINUTES = 15
FULL = N_BUCKETS * N_MINUTES                          # 105 rows per exchange bar
MINUTE = 60_000
HALF_DAY = 12 * 3_600_000
N_VOL = 96            # V: bars a-96..a-1
N_SRC = 8             # O: bars a-8..a-1; B: bars a-8..a
N_OUT = 32            # Y: bars i+1..i+32; hold rows a..a+31
LOOKBACK = 180        # calendar decision times
N_NEAR = 24
N_GROUP = 8
MIN_POOL = 12
WEIGHT = 0.50
ARMS = ("bekleyen", "dusuk_doz", "erken_binance")


def _str_eq(series: pd.Series, value: str) -> np.ndarray:
    if isinstance(series.dtype, pd.CategoricalDtype):
        hits = np.flatnonzero(np.asarray(series.cat.categories.astype(str)) == value)
        return np.isin(series.cat.codes.to_numpy(), hits)
    return series.astype("string").eq(value).fillna(False).to_numpy(dtype=bool)


def _variant_codes(series: pd.Series) -> np.ndarray:
    """Size bucket 1..7 as float, NaN for any other variant."""
    if isinstance(series.dtype, pd.CategoricalDtype):
        lookup = np.array([VARIANTS.get(str(cat), np.nan) for cat in series.cat.categories] + [np.nan],
                          dtype="float64")
        return lookup[series.cat.codes.to_numpy()]          # code -1 (missing) -> last entry NaN
    mapped = series.astype("string").map(VARIANTS)
    return pd.to_numeric(mapped, errors="coerce").to_numpy(dtype="float64", na_value=np.nan)


def _exchange_bars(ctx: StrategyContext, grid_of_ctx: np.ndarray, ng: int):
    """Per exchange and calendar grid bar: (complete, long sum, short sum), shape (2, ng)."""
    ok = np.zeros((2, ng), dtype=bool)
    longs = np.zeros((2, ng), dtype="float64")
    shorts = np.zeros((2, ng), dtype="float64")
    rows = ctx.hyblock("hb_liquidation")
    if rows.empty:
        return ok, longs, shorts
    ex = np.full(len(rows), -1, dtype="int64")
    for code, name in enumerate(EXCHANGES):
        ex[_str_eq(rows["exchange"], name)] = code
    variant = _variant_codes(rows["variant"])
    keep = _str_eq(rows["symbol"], SYMBOL) & (ex >= 0) & np.isfinite(variant)
    if not keep.any():
        return ok, longs, shorts
    idx = np.flatnonzero(keep)
    ex = ex[idx]
    variant = variant[idx].astype("int64")
    avail = rows["available_ts"].to_numpy(dtype="int64")[idx]
    ts = rows["ts"].to_numpy(dtype="int64")[idx]
    long_ = pd.to_numeric(rows["long_liquidation"].iloc[idx], errors="coerce").to_numpy(
        dtype="float64", na_value=np.nan)
    short = pd.to_numeric(rows["short_liquidation"].iloc[idx], errors="coerce").to_numpy(
        dtype="float64", na_value=np.nan)

    closes = ctx.bar_close_ts.to_numpy(dtype="int64")
    bar = closes.searchsorted(avail, side="left")      # first bar with close >= available_ts
    inside = bar < len(closes)
    bar, ex, variant, ts, long_, short = bar[inside], ex[inside], variant[inside], ts[inside], \
        long_[inside], short[inside]
    g = grid_of_ctx[bar]
    aligned = g >= 0
    g, ex, variant, ts, long_, short = g[aligned], ex[aligned], variant[aligned], ts[aligned], \
        long_[aligned], short[aligned]
    if len(g) == 0:
        return ok, longs, shorts
    gk = g * 2 + ex
    size = 2 * ng
    with np.errstate(invalid="ignore"):
        bad = np.isinf(long_) | np.isinf(short) | (long_ < 0) | (short < 0)
    lv = np.nan_to_num(long_, nan=0.0, posinf=0.0, neginf=0.0)
    sv = np.nan_to_num(short, nan=0.0, posinf=0.0, neginf=0.0)
    count = np.bincount(gk, minlength=size)
    bad_count = np.bincount(gk, weights=bad.astype("float64"), minlength=size)
    lsum = np.bincount(gk, weights=lv, minlength=size)
    ssum = np.bincount(gk, weights=sv, minlength=size)
    minute = ts // MINUTE
    minute = minute - minute.min()
    span = int(minute.max()) + 1
    m_key = gk * span + minute
    p_key = m_key * 8 + variant
    uniq_min = np.bincount(np.unique(m_key) // span, minlength=size)
    uniq_pair = np.bincount(np.unique(p_key) // (span * 8), minlength=size)
    complete = (count == FULL) & (uniq_pair == FULL) & (uniq_min == N_MINUTES) & (bad_count == 0)
    ok[:] = complete.reshape(ng, 2).T
    longs[:] = lsum.reshape(ng, 2).T
    shorts[:] = ssum.reshape(ng, 2).T
    return ok, longs, shorts


def _p2(z: float, values: np.ndarray) -> int:
    """2 * (count below z + 0.5 * count equal to z); P = _p2 / (2 * len)."""
    return int(2 * (values < z).sum() + (values == z).sum())


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kol: {arm}")
    if SYMBOL not in ctx.symbols:
        raise ValueError(f"{SYMBOL} is required in ctx.symbols")
    out = pd.DataFrame(0.0, index=ctx.index, columns=[SYMBOL], dtype="float64")
    n = len(ctx.index)
    if n == 0:
        return out
    period = int(ctx.period_ms)
    times = ctx.index.to_numpy(dtype="int64")

    # Calendar grid of 15m bars from the first to the last bar; missing bars stay invalid.
    g0 = int(times[0])
    ng = int((times[-1] - g0) // period) + 1
    rel = times - g0
    grid_of_ctx = np.where(rel % period == 0, rel // period, -1).astype("int64")
    ctx_of_grid = np.full(ng, -1, dtype="int64")
    on_grid = grid_of_ctx >= 0
    ctx_of_grid[grid_of_ctx[on_grid]] = np.flatnonzero(on_grid)

    qv = np.full(ng, np.nan)
    close = np.full(ng, np.nan)
    qv[grid_of_ctx[on_grid]] = ctx.quote_volume[SYMBOL].to_numpy(dtype="float64")[on_grid]
    close[grid_of_ctx[on_grid]] = ctx.close[SYMBOL].to_numpy(dtype="float64")[on_grid]

    ok, longs, shorts = _exchange_bars(ctx, grid_of_ctx, ng)
    o_ok, b_ok = ok[0], ok[1]
    o_long, o_short = longs[0], shorts[0]
    b_long, b_short = longs[1], shorts[1]

    grid_t = g0 + np.arange(ng, dtype="int64") * period
    dec = np.flatnonzero(grid_t % HALF_DAY == 0)
    nd = len(dec)
    dec_t = grid_t[dec]
    valid = np.zeros(nd, dtype=bool)
    sgn = np.zeros(nd, dtype="int64")
    xs = np.full(nd, np.nan)
    cs = np.full(nd, np.nan)
    y_ok = np.zeros(nd, dtype=bool)
    ys = np.full(nd, np.nan)
    s_comp = np.zeros(nd, dtype=bool)
    s_val = np.zeros(nd, dtype="float64")
    weights = np.zeros(n, dtype="float64")

    for j in range(nd):
        a = int(dec[j])
        # Current decision validity: only bars up to and including a.
        if a - N_VOL < 0:
            continue
        if not (o_ok[a - N_SRC:a].all() and b_ok[a - N_SRC:a + 1].all()):
            continue
        vols = qv[a - N_VOL:a]
        with np.errstate(invalid="ignore"):
            if not (np.isfinite(vols).all() and (vols > 0).all()):
                continue
        v_sum = float(vols.sum())
        c_a = float(close[a])
        if not (np.isfinite(v_sum) and v_sum > 0 and np.isfinite(c_a) and c_a > 0):
            continue
        o_buy = float(o_short[a - N_SRC:a].sum())
        o_sell = float(o_long[a - N_SRC:a].sum())
        d_net = o_buy - o_sell
        if not np.isfinite(d_net) or d_net == 0:
            continue
        s = 1 if d_net > 0 else -1
        x = abs(d_net) / v_sum
        o_gross = o_buy if s > 0 else o_sell
        b_gross = float((b_short if s > 0 else b_long)[a - N_SRC:a + 1].sum())
        c = b_gross / o_gross
        if not (np.isfinite(x) and x > 0 and np.isfinite(c)):
            continue
        valid[j] = True
        sgn[j] = s
        xs[j] = x
        cs[j] = c
        # Outcome Y_j for later decisions (needs bars a+1..a+32; later decisions are >= 48 bars on).
        if a + N_OUT < ng and b_ok[a + 1:a + N_OUT + 1].all():
            b_net = float(b_short[a + 1:a + N_OUT + 1].sum()) - float(b_long[a + 1:a + N_OUT + 1].sum())
            y = b_net * s / v_sum
            if np.isfinite(y):
                y_ok[j] = True
                ys[j] = y

        lo = max(0, j - LOOKBACK)
        hist = np.arange(lo, j)
        hist = hist[dec_t[hist] >= dec_t[j] - LOOKBACK * HALF_DAY]
        cand = hist[valid[hist] & y_ok[hist] & (sgn[hist] == s)]
        if len(cand) < N_NEAR:
            continue
        dist = np.abs(np.log(xs[cand] / x))
        near = cand[np.lexsort((-dec_t[cand], dist))[:N_NEAR]]      # dist asc, newer first
        near = near[np.lexsort((dec_t[near], cs[near]))]              # c asc, older first
        c_near = cs[near]
        y_near = ys[near]
        if c_near[N_GROUP - 1] == c_near[2 * N_GROUP]:
            score = 0.0
        else:
            low = float(np.median(y_near[:N_GROUP]))
            up = float(np.median(y_near[N_NEAR - N_GROUP:]))
            q = max(0.0, min(low, low - up))
            r = _p2(c, c_near) / (2.0 * N_NEAR)
            score = (1.0 - 2.0 * r) * q
        if not np.isfinite(score):
            continue
        s_comp[j] = True
        s_val[j] = score
        if score == 0:
            continue
        pool = s_val[hist[s_comp[hist] & (s_val[hist] != 0) & (np.sign(s_val[hist]) == np.sign(score))]]
        if len(pool) < MIN_POOL:
            continue
        p_high = _p2(abs(score), np.abs(pool)) >= len(pool)          # p >= 0.5
        if arm == "bekleyen":
            hit = score > 0 and p_high
        elif arm == "dusuk_doz":
            hit = score > 0 and not p_high
        else:
            hit = score < 0 and p_high
        if not hit:
            continue
        for g in range(a, min(a + N_OUT, ng)):                       # rows a..a+31
            k = ctx_of_grid[g]
            if k >= 0:
                weights[k] = WEIGHT * s
    out[SYMBOL] = weights
    return out
