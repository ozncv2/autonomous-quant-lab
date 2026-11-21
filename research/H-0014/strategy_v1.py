"""H-0014 v1: fade strong taker flow aligned with the daily mark move after a fixed UTC event hour on DOGE.

Event bar e opens at T (UTC). Decision at the close of e, entry target at the close of e+1,
held through the close of e+8, zero at the close of e+9. Only past-looking data is used.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["metrics_5m"]
SYMBOLS = None

SYMBOL = "DOGEUSDT"
WEIGHT = 0.35
WINDOW = 21
HOLD_BARS = 8
DAY_MS = 86_400_000
HOUR_MS = 3_600_000
EXCLUDED_DATES = (
    pd.Timestamp("2025-04-01", tz="UTC").value // 1_000_000,
    pd.Timestamp("2025-07-17", tz="UTC").value // 1_000_000,
)
SETUPS = {
    "guclu_16": (16, "strong"),
    "zayif_16": (16, "weak"),
    "guclu_08": (8, "strong"),
}


def _pos(x: float) -> bool:
    return bool(np.isfinite(x) and x > 0)


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    hour, side = SETUPS[params["kurulum"]]
    weights = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    if SYMBOL not in ctx.symbols:
        return weights

    ts = ctx.index.to_numpy(dtype="int64")
    n = len(ts)
    period = int(ctx.period_ms)
    mark = ctx.mark_close[SYMBOL].to_numpy(dtype="float64")
    close = ctx.close[SYMBOL].to_numpy(dtype="float64")
    vol = ctx.volume[SYMBOL].to_numpy(dtype="float64")
    buy = ctx.taker_buy_volume[SYMBOL].to_numpy(dtype="float64")
    oi_value = ctx.metric("oi_value")[SYMBOL].to_numpy(dtype="float64")
    out = np.zeros(n, dtype="float64")

    def bar_ok(j: int) -> bool:
        return _pos(close[j]) and _pos(vol[j])

    history = {1.0: [], -1.0: []}
    event_positions = np.flatnonzero(ts % DAY_MS == hour * HOUR_MS)

    for e in event_positions:
        e = int(e)
        # Exact grid matches for the bars the signal reads.
        if e - 97 < 0:
            continue
        if ts[e - 1] != ts[e] - period or ts[e - 97] != ts[e] - 97 * period:
            continue
        if (ts[e] // DAY_MS) * DAY_MS in EXCLUDED_DATES:
            continue
        m0, m1, o, v, b = mark[e - 1], mark[e - 97], oi_value[e - 1], vol[e], buy[e]
        if not (_pos(m0) and _pos(m1) and _pos(o) and _pos(v) and _pos(close[e])):
            continue
        if not (np.isfinite(b) and 0.0 <= b <= v):
            continue
        r = m0 / m1 - 1.0
        d = float(np.sign(r))
        flow = m0 * (2.0 * b - v) / o
        if d == 0.0 or not d * flow > 0.0:
            continue
        score = min(1.0, abs(r) / 0.01) * d * flow

        past = history[d]
        signal = False
        if len(past) >= WINDOW:
            median = sorted(past[-WINDOW:])[WINDOW // 2]
            if side == "strong":
                signal = score > median
            else:
                signal = score < median
        past.append(score)

        if not signal:
            continue
        # Waiting bar e+1 must exist on the grid and be valid; otherwise cancel.
        if e + 1 >= n or ts[e + 1] != ts[e] + period or not bar_ok(e + 1):
            continue
        target = -WEIGHT * d
        for k in range(1, HOLD_BARS + 1):
            j = e + k
            if j >= n:
                break
            if ts[j] != ts[e] + k * period or not bar_ok(j):
                break  # invalid bar or grid gap: zero target from this close on
            out[j] = target

    weights[SYMBOL] = out
    return weights
