"""H-0020 v1: matched opposite open-interest changes between Binance COIN-M and
USD-M BTC contracts, scaled by 12h BTCUSDT quote volume; ranked against the
valid daily measurements of the previous 60 calendar days; decisions every 48h.

Timing (1h bars, index = bar open):
- Every row u carries c[u] (COIN-M none-variant minute deltas assigned to u by
  available_ts, same rule as on_bars), O[u], A[u] (metrics as of u's close) and
  V[u] (quote volume of u).
- Measurement row f = the bar opening at 00:00 UTC; S[f], T[f] use rows
  f-11..f (O also f-12, A f-12..f-1), all closed by f's close.
- Decisions only when the Unix hour number of f's open is a multiple of 48.
- First target row is f+j (j=1, or 25 for ertesi_gun); rows f+j..f+j+23 carry
  the weight, row f+j+24 is zero.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = ["hb_open_interest_delta@binance_perp_coin", "metrics_5m"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
EXCHANGE = "binance_perp_coin"
VARIANT = "none"
MINUTE = 60_000
HOUR = 3_600_000
DAY = 86_400_000
MINUTES_PER_BAR = 60
N_WIN = 12            # bars in the S/T window (f-11..f)
N_DAYS = 60           # previous calendar days in the rank window
MIN_HIST = 48         # minimum valid history values
DECISION_HOURS = 48   # decision when Unix hour number % 48 == 0
HOLD_ROWS = 24
WEIGHT = 0.50
LAG = {"guclu": 1, "orta": 1, "yalniz_coin": 1, "fiyat_yonu": 1, "ertesi_gun": 25}


def _coin_change(ctx: StrategyContext) -> np.ndarray:
    """c[u]: sum of the 60 minute deltas assigned to bar u, NaN if the bar is invalid."""
    n = len(ctx.index)
    c = np.full(n, np.nan, dtype="float64")
    rows = ctx.hyblock("hb_open_interest_delta")
    if rows.empty:
        return c
    keep = ((rows["symbol"].to_numpy(dtype=object) == SYMBOL)
            & (rows["exchange"].to_numpy(dtype=object) == EXCHANGE)
            & (rows["variant"].to_numpy(dtype=object) == VARIANT))
    if not keep.any():
        return c
    sub = rows.iloc[np.flatnonzero(keep)]
    avail = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype="float64")
    ts = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype="float64")
    delta = pd.to_numeric(sub["open_interest_delta"], errors="coerce").to_numpy(dtype="float64")
    avail_ok = np.isfinite(avail)
    # Same assignment rule as lab.harness.api.on_bars: first bar whose close >= available_ts.
    closes = ctx.bar_close_ts.to_numpy(dtype="int64")
    bars = np.full(len(avail), n, dtype="int64")
    bars[avail_ok] = closes.searchsorted(avail[avail_ok], side="left")
    present = bars < n
    if not present.any():
        return c
    bars, ts, delta = bars[present], ts[present], delta[present]
    finite = np.isfinite(delta)
    row_count = np.bincount(bars, minlength=n)
    finite_count = np.bincount(bars, weights=finite.astype("float64"), minlength=n)
    total = np.bincount(bars, weights=np.where(finite, delta, 0.0), minlength=n)
    ts_ok = np.isfinite(ts)
    distinct = np.zeros(n, dtype="int64")
    if ts_ok.any():
        minute = np.floor(ts[ts_ok] / MINUTE).astype("int64")
        pairs = np.unique(np.stack([bars[ts_ok], minute]), axis=1)
        distinct = np.bincount(pairs[0], minlength=n)
    valid = ((row_count == MINUTES_PER_BAR) & (distinct == MINUTES_PER_BAR)
             & (finite_count == MINUTES_PER_BAR))
    c[valid] = total[valid]
    return c


def _positive(values: np.ndarray) -> bool:
    return bool(np.isfinite(values).all() and (values > 0).all())


def _measure(p, c, m, oi, oi_value, qv):
    """Return (S, T) for measurement row p, or None if the common sample is invalid."""
    if p - N_WIN < 0:
        return None
    lo = p - N_WIN + 1
    if not _positive(oi[p - N_WIN:p + 1]):          # 13 consecutive O
        return None
    if not _positive(oi_value[p - N_WIN:p]):        # previous 12 A
        return None
    vols = qv[lo:p + 1]                             # last 12 V
    if not _positive(vols):
        return None
    coin = c[lo:p + 1]
    if not np.isfinite(coin).all():
        return None
    matched = m[lo:p + 1]
    if not np.isfinite(matched).all():
        return None
    v_sum = float(vols.sum())
    s_val = float(matched.sum()) / v_sum
    t_val = float(coin.sum()) / v_sum
    if not (np.isfinite(s_val) and np.isfinite(t_val)):
        return None
    return s_val, t_val


def _rank(history: dict, t: int, value: float):
    """Doubled rank count k2 = 2*less + equal and n over the previous 60 calendar days."""
    prev = [history[t - k * DAY] for k in range(1, N_DAYS + 1) if (t - k * DAY) in history]
    n_valid = len(prev)
    if n_valid < MIN_HIST:
        return None
    arr = np.asarray(prev, dtype="float64")
    k2 = 2 * int((arr < value).sum()) + int((arr == value).sum())
    return k2, n_valid


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in LAG:
        raise ValueError(f"Unknown kol: {arm}")
    if SYMBOL not in ctx.symbols:
        raise ValueError(f"{SYMBOL} is required in ctx.symbols")
    out = pd.DataFrame(0.0, index=ctx.index, columns=[SYMBOL], dtype="float64")
    n = len(ctx.index)
    if n == 0:
        return out
    times = ctx.index.to_numpy(dtype="int64")
    oi = ctx.metric("oi")[SYMBOL].to_numpy(dtype="float64")
    oi_value = ctx.metric("oi_value")[SYMBOL].to_numpy(dtype="float64")
    qv = ctx.quote_volume[SYMBOL].to_numpy(dtype="float64")
    close = ctx.close[SYMBOL].to_numpy(dtype="float64")
    with np.errstate(invalid="ignore"):
        close_ok = np.isfinite(close) & (close > 0)
    c = _coin_change(ctx)

    d = np.full(n, np.nan, dtype="float64")
    with np.errstate(invalid="ignore", divide="ignore", over="ignore"):
        d[1:] = (oi[1:] - oi[:n - 1]) * oi_value[:n - 1] / oi[:n - 1]
        opposite = c * d < 0
        m = np.where(opposite, np.sign(c) * np.minimum(np.abs(c), np.abs(d)), 0.0)
    # m is only read inside windows where c, O and A are all valid (checked in _measure).

    weights = np.zeros(n, dtype="float64")
    hist_s = {}
    hist_t = {}
    lag = LAG[arm]
    for p in np.flatnonzero(times % DAY == 0):
        p = int(p)
        t = int(times[p])
        measured = _measure(p, c, m, oi, oi_value, qv)
        if measured is None:
            continue
        s_val, t_val = measured
        rank_s = _rank(hist_s, t, abs(s_val))
        rank_t = _rank(hist_t, t, abs(t_val))
        hist_s[t] = abs(s_val)
        hist_t[t] = abs(t_val)
        if (t // HOUR) % DECISION_HOURS != 0 or not close_ok[p]:
            continue
        direction = 0.0
        if arm == "yalniz_coin":
            if rank_t is not None and t_val != 0:
                k2, n_valid = rank_t
                if 3 * k2 >= 4 * n_valid:
                    direction = float(np.sign(t_val))
        elif rank_s is not None and s_val != 0:
            k2, n_valid = rank_s
            strong = 3 * k2 >= 4 * n_valid
            middle = (3 * k2 >= 2 * n_valid) and not strong
            if arm in ("guclu", "ertesi_gun") and strong:
                direction = float(np.sign(s_val))
            elif arm == "orta" and middle:
                direction = float(np.sign(s_val))
            elif arm == "fiyat_yonu" and strong and p - N_WIN >= 0:
                past = close[p - N_WIN]
                if np.isfinite(past) and past > 0:
                    ret = close[p] / past - 1.0
                    if np.isfinite(ret) and ret != 0:
                        direction = float(np.sign(ret))
        if direction == 0.0:
            continue
        start = p + lag
        for k in range(start, min(start + HOLD_ROWS, n)):
            if not close_ok[k]:
                break
            weights[k] = WEIGHT * direction
    out[SYMBOL] = weights
    return out
