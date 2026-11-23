"""H-0019 v1: daily BTC forced-buy vs forced-sell imbalance at nearby estimated
liquidation levels, scaled by 12h quote volume; ranked against the previous 60
valid daily measurements; entry one full hour after T, hold 12 target rows.

Timing (1h bars, index = bar open):
- T = 00:00 UTC of each day. Measurement uses bars with open T-169h .. T-1h
  (all closed by T) and the single Hyblock snapshot with available_ts <= T and
  T-2h < ts <= T-1h.
- The first target is set on the row with open T (its close is T+1h), so the
  harness executes it at the T+1h open. Rows T .. T+11h carry the weight; row
  T+12h is zero (exit at the T+13h open).
"""

import math

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = ["hb_liquidation_levels@binance_perp_stable"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
EXCHANGE = "binance_perp_stable"
VARIANT = "all_leverage_all_positions"
HOUR = 3_600_000
DAY = 86_400_000
N_RET = 168          # hourly returns in the volatility window (169 mark closes)
N_VOL = 12           # bars in the quote-volume window
N_HIST = 60          # previous valid daily |S| measurements in the rank window
STRONG_R = 40.0
WEAK_R = 20.0
HOLD_ROWS = 12
WEIGHT = 0.30
ARMS = ("guclu", "zayif", "onceki_yon", "esit_boy")


def _snapshots(ctx: StrategyContext) -> dict:
    """Map each daily T (ms) to the valid rows of its single selected snapshot."""
    rows = ctx.hyblock("hb_liquidation_levels")
    if rows.empty:
        return {}
    ts = pd.to_numeric(rows["ts"], errors="coerce").to_numpy(dtype="float64")
    avail = pd.to_numeric(rows["available_ts"], errors="coerce").to_numpy(dtype="float64")
    with np.errstate(invalid="ignore"):
        # The only daily T with T-2h < ts <= T-1h is the first day boundary >= ts+1h,
        # provided it is also < ts+2h.
        t_day = np.ceil((ts + HOUR) / DAY) * DAY
        window = (np.isfinite(ts) & np.isfinite(avail) & (t_day < ts + 2 * HOUR)
                  & (ts <= t_day - HOUR) & (ts > t_day - 2 * HOUR) & (avail <= t_day))
    if not window.any():
        return {}
    sub = rows.iloc[np.flatnonzero(window)]
    t_day = t_day[window]
    ts = ts[window]
    keep = ((sub["symbol"].to_numpy(dtype=object) == SYMBOL)
            & (sub["exchange"].to_numpy(dtype=object) == EXCHANGE)
            & (sub["variant"].to_numpy(dtype=object) == VARIANT))
    if not keep.any():
        return {}
    sub = sub.iloc[np.flatnonzero(keep)]
    t_day = t_day[keep]
    ts = ts[keep]
    # One snapshot per day: the largest ts among the BTC rows in the window.
    latest = pd.Series(ts).groupby(t_day).transform("max").to_numpy(dtype="float64")
    chosen = ts == latest
    sub = sub.iloc[np.flatnonzero(chosen)]
    t_day = t_day[chosen]
    ts = ts[chosen]
    # Valid raw rows of the chosen snapshot; duplicate prices are kept.
    price = pd.to_numeric(sub["price"], errors="coerce").to_numpy(dtype="float64")
    size = pd.to_numeric(sub["size"], errors="coerce").to_numpy(dtype="float64")
    created = pd.to_numeric(sub["creation_ts"], errors="coerce").to_numpy(dtype="float64")
    side = sub["side"].to_numpy(dtype=object)
    is_long = side == "long"
    is_short = side == "short"
    with np.errstate(invalid="ignore"):
        valid = (np.isfinite(price) & (price > 0) & np.isfinite(size) & (size > 0)
                 & (is_long | is_short) & np.isfinite(created) & (created <= ts))
    result = {}
    if not valid.any():
        return result
    t_day = t_day[valid]
    price, size = price[valid], size[valid]
    is_long, is_short = is_long[valid], is_short[valid]
    order = np.argsort(t_day, kind="stable")
    t_sorted = t_day[order]
    starts = np.flatnonzero(np.r_[True, t_sorted[1:] != t_sorted[:len(t_sorted) - 1]])
    ends = np.r_[starts[1:], len(t_sorted)]
    for a, b in zip(starts, ends):
        idx = order[a:b]
        result[int(t_sorted[a])] = (price[idx], size[idx], is_short[idx], is_long[idx])
    return result


def _measure(snap, mark, qv, high, low, p):
    """Return (S, G) for the day whose T is the open of row p, or None if invalid."""
    if snap is None or p - (N_RET + 1) < 0:
        return None
    marks = mark[p - (N_RET + 1):p]          # M_169 .. M_1 (oldest first)
    if not (np.isfinite(marks).all() and (marks > 0).all()):
        return None
    vols = qv[p - N_VOL:p]
    if not (np.isfinite(vols).all() and (vols >= 0).all()):
        return None
    v_sum = float(vols.sum())
    if not v_sum > 0:
        return None
    hi, lo = high[p - 1], low[p - 1]
    if not (np.isfinite(hi) and np.isfinite(lo) and 0 < lo <= hi):
        return None
    log_ret = np.log(marks[1:] / marks[:N_RET])
    h = math.sqrt((HOLD_ROWS / N_RET) * float((log_ret ** 2).sum()))
    if not (math.isfinite(h) and h > 0):
        return None
    m1 = float(marks[N_RET])
    price, size, is_short, is_long = snap
    w = np.power(2.0, -np.abs(np.log(price / m1)) / h)
    up = is_short & (price > max(hi, m1))
    down = is_long & (price < min(lo, m1))
    u_sum = float((size[up] * w[up]).sum())
    d_sum = float((size[down] * w[down]).sum())
    s_val = (u_sum - d_sum) / v_sum
    g_val = float(w[up].sum()) - float(w[down].sum())
    if not (math.isfinite(s_val) and math.isfinite(g_val)):
        return None
    return s_val, g_val


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kurulum"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kurulum: {arm}")
    if SYMBOL not in ctx.symbols:
        raise ValueError(f"{SYMBOL} is required in ctx.symbols")
    out = pd.DataFrame(0.0, index=ctx.index, columns=[SYMBOL], dtype="float64")
    n = len(ctx.index)
    if n == 0:
        return out
    times = ctx.index.to_numpy(dtype="int64")
    mark = ctx.mark_close[SYMBOL].to_numpy(dtype="float64")
    qv = ctx.quote_volume[SYMBOL].to_numpy(dtype="float64")
    high = ctx.high[SYMBOL].to_numpy(dtype="float64")
    low = ctx.low[SYMBOL].to_numpy(dtype="float64")
    close = ctx.close[SYMBOL].to_numpy(dtype="float64")
    close_ok = np.isfinite(close) & (close > 0)
    snaps = _snapshots(ctx)
    weights = np.zeros(n, dtype="float64")

    history = []          # |S| of every valid daily measurement, in order
    stored = None         # direction of the previous strong day
    for p in np.flatnonzero(times % DAY == 0):
        p = int(p)
        measured = _measure(snaps.get(int(times[p])), mark, qv, high, low, p)
        if measured is None:
            continue
        s_val, g_val = measured
        mag = abs(s_val)
        direction = 0.0
        if len(history) >= N_HIST:
            prev = np.asarray(history[len(history) - N_HIST:], dtype="float64")
            r = float((prev < mag).sum()) + 0.5 * float((prev == mag).sum())
            if s_val != 0 and close_ok[p]:
                sign_s = float(np.sign(s_val))
                if r > STRONG_R:
                    if stored is not None:
                        if arm == "guclu":
                            direction = sign_s
                        elif arm == "onceki_yon":
                            direction = stored
                        elif arm == "esit_boy":
                            direction = float(np.sign(g_val)) if g_val != 0 else stored
                    stored = sign_s
                elif r < WEAK_R and arm == "zayif":
                    direction = sign_s
        history.append(mag)
        if direction == 0.0:
            continue
        for j in range(p, min(p + HOLD_ROWS, n)):
            if not close_ok[j]:
                break
            weights[j] = WEIGHT * direction
    out[SYMBOL] = weights
    return out
