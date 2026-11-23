"""H-0021 v1: Bybit BTCUSD liquidation imbalance with relatively preserved open interest.

Every six hours (T = 00:00, 06:00, 12:00, 18:00 UTC) measure on bybit_perp_coin BTCUSDT:
S, L = absolute short / long liquidation USD over the last 60 minutes (buckets 1..7),
D = S - L, A = |D|, U = (O1 - O0) / (S + L) from open-interest closes 60 minutes apart.
Rank A against the same-sign history of the prior 224 decision points (same epoch), pick the
size class, rank U inside that class and trade the forced-flow direction on Binance BTCUSDT:
wait one closed bar, hold 16 bars, at most one event per UTC day of T.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["hb_open_interest@bybit_perp_coin", "hb_liquidation@bybit_perp_coin"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
EXCHANGE = "bybit_perp_coin"
MINUTE = 60_000
HOUR = 60 * MINUTE
SIX_H = 6 * HOUR
DAY = 24 * HOUR
LOOKBACK_POINTS = 224            # 56 calendar days of six-hour decision points
WARMUP = 56 * DAY
MIN_H = 48
MIN_B = 12
WEIGHT = 0.50
HOLD = 16
VARIANTS = {str(k): k - 1 for k in range(1, 8)}
SLOTS = 60
FULL = SLOTS * len(VARIANTS)     # 420 rows: one per minute and size bucket
# Epoch starts (UTC ms): 2023-11-23 00:00 and the reset on 2025-02-21 00:00.
EPOCHS = (1_700_697_600_000, 1_740_096_000_000)
ARMS = ("korunan", "orta", "cozulen", "dusuk_akis")


def _ceil(values: np.ndarray, step: int) -> np.ndarray:
    return -(-values // step) * step


def _liquidation_by_k(ctx: StrategyContext) -> pd.DataFrame:
    rows = ctx.hyblock("hb_liquidation")
    av = rows["available_ts"].to_numpy(dtype="int64")
    k = _ceil(av, SIX_H)
    near = (k - av) < HOUR                       # available_ts in (K - 60 min, K]
    rows = rows.loc[near]
    k, av = k[near], av[near]
    keep = ((rows["exchange"].astype(str) == EXCHANGE).to_numpy()
            & (rows["symbol"].astype(str) == SYMBOL).to_numpy())
    variant = rows["variant"].astype(str).map(VARIANTS).to_numpy(dtype="float64")
    keep &= ~np.isnan(variant)
    long_ = rows["long_liquidation"].to_numpy(dtype="float64")[keep]
    short = rows["short_liquidation"].to_numpy(dtype="float64")[keep]
    k, av, variant = k[keep], av[keep], variant[keep].astype("int64")
    slot = (av - (k - HOUR) - 1) // MINUTE       # 0..59
    frame = pd.DataFrame({
        "K": k,
        "key": slot * len(VARIANTS) + variant,
        "bad": np.isinf(long_) | np.isinf(short),
        "S": np.abs(np.nan_to_num(short, nan=0.0, posinf=0.0, neginf=0.0)),
        "L": np.abs(np.nan_to_num(long_, nan=0.0, posinf=0.0, neginf=0.0)),
    })
    grouped = frame.groupby("K", sort=True)
    out = pd.DataFrame({
        "n": grouped.size(),
        "bad": grouped["bad"].any(),
        "S": grouped["S"].sum(),
        "L": grouped["L"].sum(),
    })
    out["uniq"] = frame.drop_duplicates(["K", "key"]).groupby("K").size()
    out["complete"] = (out["n"] == FULL) & (out["uniq"] == FULL) & ~out["bad"]
    return out


def _oi_by_k(rows: pd.DataFrame, offset: int) -> pd.Series:
    """Close of the single row with available_ts in (K - offset - 1 min, K - offset]; NaN if invalid."""
    av = rows["available_ts"].to_numpy(dtype="int64")
    k = _ceil(av + offset, SIX_H)
    near = (k - offset - av) < MINUTE
    frame = pd.DataFrame({"K": k[near],
                          "close": rows["close"].to_numpy(dtype="float64")[near]})
    grouped = frame.groupby("K", sort=True)
    count = grouped.size()
    value = grouped["close"].first()
    ok = (count == 1) & np.isfinite(value) & (value > 0)
    return value.where(ok)


def _score2(values_sorted: np.ndarray, x) -> np.ndarray:
    """2 * (count below x + 0.5 * count equal to x) as integers."""
    left = np.searchsorted(values_sorted, x, side="left")
    right = np.searchsorted(values_sorted, x, side="right")
    return 2 * left + (right - left)


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kol: {arm}")
    index = ctx.index.to_numpy(dtype="int64")
    n_bars = len(index)
    weights = np.zeros(n_bars, dtype="float64")
    if n_bars == 0 or SYMBOL not in ctx.symbols:
        return pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    close = ctx.close[SYMBOL].to_numpy(dtype="float64")
    closes_ts = ctx.bar_close_ts.to_numpy(dtype="int64")
    period = ctx.period_ms

    # Decision bars: nominal end T on a six-hour UTC boundary.
    t_nominal = index + period
    decision = np.flatnonzero(t_nominal % SIX_H == 0)
    T = t_nominal[decision]
    K = closes_ts[decision]

    liq = _liquidation_by_k(ctx)
    oi_rows = ctx.hyblock("hb_open_interest")
    oi_rows = oi_rows.loc[(oi_rows["exchange"].astype(str) == EXCHANGE).to_numpy()
                          & (oi_rows["symbol"].astype(str) == SYMBOL).to_numpy()
                          & (oi_rows["variant"].astype(str) == "none").to_numpy()]
    o0 = _oi_by_k(oi_rows, HOUR).reindex(K).to_numpy(dtype="float64")
    o1 = _oi_by_k(oi_rows, 0).reindex(K).to_numpy(dtype="float64")
    liq = liq.reindex(K)
    complete = liq["complete"].eq(True).to_numpy(dtype=bool)
    S = liq["S"].to_numpy(dtype="float64")
    L = liq["L"].to_numpy(dtype="float64")
    D = S - L

    # Epoch: every source minute [K - 61 min, K) must lie inside one epoch.
    epoch = np.full(len(K), -1, dtype="int64")
    first_minute = K - 61 * MINUTE
    epoch[(first_minute >= EPOCHS[0]) & (K <= EPOCHS[1])] = 0
    epoch[first_minute >= EPOCHS[1]] = 1

    bar_close = close[decision]
    with np.errstate(invalid="ignore", divide="ignore"):
        U = (o1 - o0) / (S + L)
    valid = (complete & (epoch >= 0) & np.isfinite(D) & (D != 0)
             & np.isfinite(o0) & np.isfinite(o1) & np.isfinite(U)
             & np.isfinite(bar_close) & (bar_close > 0))
    A = np.abs(D)
    sign = np.sign(D)
    epoch_start = np.where(epoch >= 0, np.array(EPOCHS)[np.clip(epoch, 0, 1)], 0)

    used_days = set()
    for i in range(len(decision)):
        if not valid[i] or T[i] < epoch_start[i] + WARMUP:
            continue
        day = int(T[i] // DAY)
        if day in used_days:
            continue
        lo = np.searchsorted(T, T[i] - LOOKBACK_POINTS * SIX_H, side="left")
        hist = np.arange(lo, i)
        hist = hist[valid[hist] & (epoch[hist] == epoch[i]) & (sign[hist] == sign[i])
                    & (T[hist] >= T[i] - LOOKBACK_POINTS * SIX_H) & (T[hist] < T[i])]
        h = len(hist)
        if h < MIN_H:
            continue
        a_sorted = np.sort(A[hist])
        p2 = int(_score2(a_sorted, A[i]))
        p2_hist = _score2(a_sorted, A[hist])
        if 2 * p2 >= 3 * h:                               # p >= 0.75
            size_class = "high"
            in_b = 2 * p2_hist >= 3 * h
        elif 2 * p2 >= h and p2 < h:                      # 0.25 <= p < 0.50
            size_class = "low"
            in_b = (2 * p2_hist >= h) & (p2_hist < h)
        else:
            continue
        b_values = np.sort(U[hist[in_b]])
        m = len(b_values)
        if m < MIN_B:
            continue
        q2 = int(_score2(b_values, U[i]))
        q_high = 3 * q2 >= 4 * m                          # q >= 2/3
        q_mid = (3 * q2 >= 2 * m) and not q_high          # 1/3 <= q < 2/3
        q_low = 3 * q2 < 2 * m                            # q < 1/3
        if arm == "korunan":
            hit = size_class == "high" and q_high
        elif arm == "orta":
            hit = size_class == "high" and q_mid
        elif arm == "cozulen":
            hit = size_class == "high" and q_low
        else:
            hit = size_class == "low" and q_high
        if not hit:
            continue
        used_days.add(day)                                # target at t stays zero
        t = int(decision[i])
        target = float(sign[i]) * WEIGHT
        for j in range(1, HOLD + 1):                      # t+1 (wait bar) .. t+16
            b = t + j
            if b >= n_bars or index[b] != index[t] + j * period:
                break
            if not (np.isfinite(close[b]) and close[b] > 0):
                break                                     # zero here and after; no re-entry
            weights[b] = target

    out = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    out[SYMBOL] = weights
    return out
