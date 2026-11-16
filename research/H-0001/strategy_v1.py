"""H-0001 v1: cross-sectional long/short on the z-score of log global account L/S ratio.

Decide at the close of each 1d bar; the harness executes row t at the open of bar t+1.
Lowest z (unusual short crowding) -> long basket, highest z (unusual long crowding) -> short
basket, each of n symbols, with a rank hysteresis band of BUFFER ranks. Dollar neutral,
gross exposure GROSS.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1d"
DATASETS = ["metrics_5m"]
SYMBOLS = None

BUFFER = 3
GROSS = 0.6
MIN_VALID = 16


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    window = int(params["z_window_days"])
    n = int(params["basket_size"])

    symbols = list(ctx.symbols)
    ratio = ctx.metric("global_account_ls_ratio").reindex(index=ctx.index, columns=symbols)
    close = ctx.close.reindex(index=ctx.index, columns=symbols)

    # x = ln(ratio) where ratio > 0 and the bar has a close; NaN otherwise.
    x = np.log(ratio.where(ratio > 0)).where(close.notna())
    # Mean and sample std of the previous `window` bars, excluding bar t.
    m = x.rolling(window, min_periods=window).mean().shift(1)
    sd = x.rolling(window, min_periods=window).std(ddof=1).shift(1)
    z = (x - m) / sd.where(sd > 0)

    z_values = z.to_numpy(dtype=float)
    weights = np.zeros((len(ctx.index), len(symbols)), dtype=float)
    col = {s: j for j, s in enumerate(symbols)}
    unit = GROSS / (2 * n)

    longs: set[str] = set()
    shorts: set[str] = set()
    for i in range(len(ctx.index)):
        row = z_values[i]
        valid = [s for s in symbols if np.isfinite(row[col[s]])]
        k = len(valid)
        if k < MIN_VALID:
            longs = set()
            shorts = set()
            continue

        ordered = sorted(valid, key=lambda s: (row[col[s]], s))
        rank = {s: r for r, s in enumerate(ordered)}

        longs = {s for s in longs if s in rank and rank[s] < n + BUFFER}
        for s in ordered:
            if len(longs) >= n:
                break
            if s not in longs:
                longs.add(s)

        shorts = {s for s in shorts if s in rank and rank[s] >= k - n - BUFFER}
        for s in reversed(ordered):
            if len(shorts) >= n:
                break
            if s not in shorts:
                shorts.add(s)

        assert len(longs) == n and len(shorts) == n
        assert not (longs & shorts), "a symbol cannot be in both baskets"

        for s in longs:
            weights[i, col[s]] = unit
        for s in shorts:
            weights[i, col[s]] = -unit

    return pd.DataFrame(weights, index=ctx.index, columns=symbols)
