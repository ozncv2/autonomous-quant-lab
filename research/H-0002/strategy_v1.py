"""H-0002 v1: market-wide flush (breadth of -3 sigma hourly drops) -> long equal-weight basket.

Decision at the close of each 1h bar; the harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = []
SYMBOLS = None

Z_THR = 3.0
SIGMA_WINDOW = 168
MIN_VALID = 16
GROSS = 0.4
N_UNIVERSE = 20


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    breadth_min = int(params["breadth_min"])
    hold_bars = int(params["hold_bars"])

    close = ctx.close.reindex(index=ctx.index, columns=list(ctx.symbols)).astype(float)

    # Hourly return; NaN if either close is missing. Non-finite values count as missing.
    r = close / close.shift(1) - 1.0
    r = r.replace([np.inf, -np.inf], np.nan)

    # Sigma over the 168 bars strictly before t (t-168 ... t-1), all must be finite.
    sigma = r.rolling(SIGMA_WINDOW, min_periods=SIGMA_WINDOW).std(ddof=1).shift(1)
    z = r / sigma.where(sigma > 0)
    z = z.replace([np.inf, -np.inf], np.nan)

    finite = z.notna()
    valid = finite.sum(axis=1)
    n_down = (z <= -Z_THR).sum(axis=1)
    flush = (valid >= MIN_VALID) & (n_down >= breadth_min)

    # In position on rows f ... f+hold_bars-1 after each flush bar f (row counts, past-looking).
    in_pos = flush.astype(float).rolling(hold_bars, min_periods=1).max() > 0

    weights = finite.astype(float).mul(in_pos.astype(float), axis=0) * (GROSS / N_UNIVERSE)
    weights = weights.fillna(0.0)

    assert (weights >= 0).all().all()
    assert (weights.abs().sum(axis=1) <= GROSS + 1e-12).all()
    return weights
