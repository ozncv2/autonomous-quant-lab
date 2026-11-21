"""H-0009 v1: BTCUSDT daily continuation in the direction of the funding change when OI rises.

Decision bar t of UTC day d is the 15m bar opening 00:00 UTC (closing 00:15 UTC).
The target set at t is held for bars t..t+94 and is zero at t+95 (23:45 bar), so the
engine exits at the next day's 00:00 open and the 00:00 bar is always flat.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["metrics_5m", "funding"]
SYMBOLS = None

DAY_MS = 86_400_000
WEIGHT = 0.30
WINDOW_DAYS = 60
MIN_VALID = 48
H_EPS = 1e-12

# variant -> (score name, threshold rank numerator over 5): rank = (num * n + 4) // 5 = ceil(num/5 * n)
VARIANTS = {
    "ana40": ("B", 3),      # q = 0.60
    "yogun20": ("B", 4),    # q = 0.80
    "daralma40": ("D", 3),  # q = 0.60
}


def _lag(series: pd.Series, ms: int) -> np.ndarray:
    """Value at timestamp (index - ms); NaN if that bar is not in the index. ms >= 0 only."""
    return series.reindex(series.index - ms).to_numpy(dtype="float64")


def _oi_endpoint_ok(oi: pd.Series, period: int) -> np.ndarray:
    """The four 15m bars ending at each bar: all O finite and > 0 and at least two distinct values."""
    lags = np.column_stack([_lag(oi, j * period) for j in range(4)])
    good = np.all(np.isfinite(lags) & (lags > 0), axis=1)
    distinct = np.zeros(len(oi), dtype=bool)
    distinct[good] = np.nanmax(lags[good], axis=1) != np.nanmin(lags[good], axis=1)
    return good & distinct


def _symbol_weights(ctx: StrategyContext, symbol: str, score_name: str, rank_num: int) -> np.ndarray:
    index = ctx.index
    period = int(ctx.period_ms)
    ts = index.to_numpy(dtype="int64")
    n_bars = len(ts)
    weights = np.zeros(n_bars, dtype="float64")
    if n_bars == 0:
        return weights

    close = ctx.close[symbol].astype("float64")
    oi = ctx.metric("oi")[symbol].astype("float64")
    rate = ctx.funding_rate[symbol].to_numpy(dtype="float64")
    hours = ctx.funding_interval_hours[symbol].to_numpy(dtype="float64")

    # r[k] = 8 * rate / interval_hours; valid only with finite rate and finite positive interval.
    r_valid = np.isfinite(rate) & np.isfinite(hours) & (hours > 0)
    r_values = np.full(n_bars, np.nan)
    r_values[r_valid] = 8.0 * rate[r_valid] / hours[r_valid]
    r = pd.Series(r_values, index=index)

    # F at each bar = mean of r at k, k-32, k-64 (8h apart); NaN if any sample missing.
    f_parts = np.column_stack([_lag(r, j * 8 * 3_600_000) for j in range(3)])
    f_ok = np.all(np.isfinite(f_parts), axis=1)
    f_values = np.full(n_bars, np.nan)
    f_values[f_ok] = f_parts[f_ok].sum(axis=1) / 3.0
    f_series = pd.Series(f_values, index=index)
    f_prev = _lag(f_series, DAY_MS)  # F[d-1] evaluated at bar t-96

    # g = ln(O[t] / O[t-96]) with both endpoints passing the four-bar check.
    oi_ok = pd.Series(_oi_endpoint_ok(oi, period).astype("float64"), index=index)
    ok_now = oi_ok.to_numpy() == 1.0
    ok_prev = _lag(oi_ok, DAY_MS) == 1.0
    oi_now = oi.to_numpy(dtype="float64")
    oi_prev = _lag(oi, DAY_MS)

    close_now = close.to_numpy(dtype="float64")
    close_ok = np.isfinite(close_now) & (close_now > 0)

    decision = (ts % DAY_MS) == 0
    valid = (decision & ok_now & ok_prev & np.isfinite(f_values) & np.isfinite(f_prev) & close_ok)

    g = np.full(n_bars, np.nan)
    h = np.full(n_bars, np.nan)
    g[valid] = np.log(oi_now[valid] / oi_prev[valid])
    h[valid] = f_values[valid] - f_prev[valid]
    h[valid & (np.abs(np.where(valid, h, 0.0)) <= H_EPS)] = 0.0
    if score_name == "B":
        score = np.maximum(g, 0.0) * np.abs(h)
    else:
        score = np.maximum(-g, 0.0) * np.abs(h)
    score[~valid] = np.nan

    # Daily score series on the full UTC calendar between the first and last decision bar.
    dec_pos = np.flatnonzero(decision)
    if len(dec_pos) == 0:
        return weights
    dec_day = ts[dec_pos] // DAY_MS
    first_day = int(dec_day[0])
    n_days = int(dec_day[-1]) - first_day + 1
    daily_score = np.full(n_days, np.nan)
    daily_h = np.full(n_days, np.nan)
    daily_score[dec_day - first_day] = score[dec_pos]
    daily_h[dec_day - first_day] = h[dec_pos]

    # Daily target from the trailing 60 calendar days (today excluded).
    daily_target = np.zeros(n_days, dtype="float64")
    for i in range(WINDOW_DAYS, n_days):
        today = daily_score[i]
        if not np.isfinite(today) or today <= 0.0:
            continue
        window = daily_score[i - WINDOW_DAYS:i]
        values = np.sort(window[np.isfinite(window)])
        n = len(values)
        if n < MIN_VALID:
            continue
        rank = (rank_num * n + 4) // 5
        threshold = values[rank - 1]
        if today > threshold:
            daily_target[i] = WEIGHT * float(np.sign(daily_h[i]))

    # Hold t..t+94, zero at t+95; zero from the first bad close in the carry until the next decision.
    bar_day = ts // DAY_MS
    offset = (ts - bar_day * DAY_MS) // period
    day_idx = bar_day - first_day
    in_range = (day_idx >= 0) & (day_idx < n_days)
    target = np.zeros(n_bars, dtype="float64")
    target[in_range] = daily_target[day_idx[in_range]]
    target[offset > 94] = 0.0
    bad = pd.Series((~close_ok).astype("int64"), index=index)
    bad_so_far = bad.groupby(bar_day).cumsum().to_numpy() > 0
    target[bad_so_far] = 0.0
    weights[:] = target
    return weights


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    variant = params["varyant"]
    if variant not in VARIANTS:
        raise ValueError(f"Unknown varyant: {variant}")
    score_name, rank_num = VARIANTS[variant]
    out = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    for symbol in ctx.symbols:
        out[symbol] = _symbol_weights(ctx, symbol, score_name, rank_num)
    return out
