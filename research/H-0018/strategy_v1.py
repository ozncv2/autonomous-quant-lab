"""H-0018 v1: after a joint BTC-ETH long-liquidation hour, short the leg with the larger lower band.

T = bar open ms // 3_600_000 (UTC hour number). Only bars with T mod 60 == 0 decide.
Map share Q(u) = (L2 - L1) / (L5 + S5) per symbol from ctx.hyblock as-of values at close u,
pair difference D(u) = Q_ETH(u) - Q_BTC(u). Joint liquidation size X(u) = sqrt(H_B * H_E)
with H = hb_long_liq of bar u. p = mid-rank of X(T) among X(T-24j), j = 1..30 (n >= 24 valid).
Current direction from D(T-1), placebo direction from D(T-169). D > 0: ETH short, BTC long;
D < 0: BTC short, ETH long. Targets +-0.25 on rows T+1..T+48, zero at T+49 and elsewhere.
"""

import math

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = ["hb_map_1h", "hb_liq_1m"]
SYMBOLS = None

HOUR_MS = 3_600_000
DECISION_EVERY = 60          # decide on bars with T mod 60 == 0
CURRENT_LAG = 1              # D(T-1)
PLACEBO_LAG = 169            # D(T-169)
HIST_STEP = 24               # X(T-24j)
HIST_COUNT = 30              # j = 1..30
HIST_MIN = 24                # n >= 24
HOLD_ROWS = 48               # target rows T+1..T+48
LEG_WEIGHT = 0.25
ARMS = ("guclu_guncel", "zayif_guncel", "guclu_eski")
BTC = "BTCUSDT"
ETH = "ETHUSDT"


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kol: {arm}")
    symbols = list(ctx.symbols)
    if BTC not in symbols or ETH not in symbols:
        raise ValueError("H-0018 needs BTCUSDT and ETHUSDT")
    out = pd.DataFrame(0.0, index=ctx.index, columns=symbols)
    if len(ctx.index) == 0:
        return out

    index = np.asarray(ctx.index, dtype="int64")
    if np.any(index % HOUR_MS != 0) or np.any(np.diff(index) <= 0):
        raise ValueError("ctx.index is not an increasing grid of whole UTC hours")
    hours = index // HOUR_MS
    h0 = int(hours[0])
    pos = hours - h0
    n = int(pos[len(pos) - 1]) + 1
    cols = [BTC, ETH]  # column 0 = BTC, column 1 = ETH

    def on_grid(frame: pd.DataFrame) -> np.ndarray:
        # Real UTC hour grid: an hour absent from ctx.index stays NaN (value unknown).
        arr = np.full((n, 2), np.nan)
        arr[pos] = frame[cols].to_numpy(dtype="float64")
        return arr

    close = on_grid(ctx.close)
    l1 = on_grid(ctx.hyblock("hb_long_1pct"))
    l2 = on_grid(ctx.hyblock("hb_long_2pct"))
    l5 = on_grid(ctx.hyblock("hb_long_5pct"))
    s5 = on_grid(ctx.hyblock("hb_short_5pct"))
    liq = on_grid(ctx.hyblock("hb_long_liq"))

    with np.errstate(invalid="ignore"):
        prices_ok = np.all(np.isfinite(close) & (close > 0), axis=1)
        finite = np.isfinite(l1) & np.isfinite(l2) & np.isfinite(l5) & np.isfinite(s5)
        row_ok = finite & (l1 >= 0) & (l1 <= l2) & (l2 <= l5) & (s5 >= 0) & ((l5 + s5) > 0)
        liq_ok = np.all(np.isfinite(liq) & (liq >= 0), axis=1)

    def eligible(u: int, c: int) -> bool:
        if u - 2 < 0 or u >= n:
            return False
        if not (row_ok[u, c] and row_ok[u - 1, c] and row_ok[u - 2, c]):
            return False
        stale = True
        for arr in (l1, l2, l5, s5):
            if not (arr[u, c] == arr[u - 1, c] == arr[u - 2, c]):
                stale = False
                break
        return not stale

    def pair_diff(u: int):
        """D(u) = Q_ETH(u) - Q_BTC(u), or None if either symbol is not eligible."""
        if not (eligible(u, 0) and eligible(u, 1)):
            return None
        q = [(float(l2[u, c]) - float(l1[u, c])) / (float(l5[u, c]) + float(s5[u, c])) for c in (0, 1)]
        d = q[1] - q[0]
        if not math.isfinite(d):
            return None
        return d

    def joint(u: int):
        if u < 0 or u >= n or not liq_ok[u]:
            return None
        return math.sqrt(float(liq[u, 0]) * float(liq[u, 1]))

    weights = np.zeros((n, 2))
    grid_hours = h0 + np.arange(n, dtype="int64")
    decisions = np.flatnonzero(grid_hours % DECISION_EVERY == 0)

    for t in decisions:
        t = int(t)
        d_now = pair_diff(t - CURRENT_LAG)
        d_old = pair_diff(t - PLACEBO_LAG)
        if d_now is None or d_old is None or d_now == 0 or d_old == 0:
            continue  # all three arms skip the period
        x_t = joint(t)
        if x_t is None:
            continue
        past = [joint(t - HIST_STEP * j) for j in range(1, HIST_COUNT + 1)]
        past = [x for x in past if x is not None]
        if len(past) < HIST_MIN:
            continue
        less = sum(1 for x in past if x < x_t)
        equal = sum(1 for x in past if x == x_t)
        p = (less + 0.5 * equal) / len(past)

        if arm == "guclu_guncel":
            take, d = p >= 2.0 / 3.0, d_now
        elif arm == "zayif_guncel":
            take, d = p <= 1.0 / 3.0, d_now
        else:  # guclu_eski
            take, d = p >= 2.0 / 3.0, d_old
        if not take:
            continue

        # Closes at T and T+1 must be finite and positive; T+1 must exist.
        if not prices_ok[t] or t + 1 >= n or not prices_ok[t + 1]:
            continue
        if d > 0:
            leg = (LEG_WEIGHT, -LEG_WEIGHT)   # BTC long, ETH short
        else:
            leg = (-LEG_WEIGHT, LEG_WEIGHT)   # BTC short, ETH long
        for k in range(t + 1, min(t + HOLD_ROWS, n - 1) + 1):
            if not prices_ok[k]:
                break  # a leg lost a valid close: both targets zero until the next decision
            weights[k, 0] = leg[0]
            weights[k, 1] = leg[1]

    out.loc[:, BTC] = weights[pos, 0]
    out.loc[:, ETH] = weights[pos, 1]
    return out
