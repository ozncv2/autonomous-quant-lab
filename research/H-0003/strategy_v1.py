"""H-0003 v1: perp trade close below mark close -> long symbol, short equal-weight universe.

Decision at the close of each 15m bar; the harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = []
SYMBOLS = None

W_EVENT = 0.25
GROSS_CAP = 1.5
MAX_DEV = 0.10
MIN_VALID = 16


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    thr = float(params["thr"])
    hold_bars = int(params["hold_bars"])

    cols = list(ctx.symbols)
    close = ctx.close.reindex(index=ctx.index, columns=cols).astype(float)
    mark = ctx.mark_close.reindex(index=ctx.index, columns=cols).astype(float)

    # Same-row dislocation only; NaN when either price is missing or non-positive.
    ok = np.isfinite(close) & np.isfinite(mark) & (close > 0) & (mark > 0)
    dev = (close / mark - 1.0).where(ok)
    event = ok & (dev <= -thr) & (dev > -MAX_DEV)

    has_px = np.isfinite(close)
    # Past-looking window of hold_bars rows including the current row.
    recent = event.astype(float).rolling(hold_bars, min_periods=1).max() > 0
    active = recent & has_px

    n_valid = has_px.sum(axis=1)
    n_act = active.sum(axis=1)
    frac = (n_act / n_valid.where(n_valid > 0)).fillna(0.0)

    raw = active.astype(float).sub(frac, axis=0).where(has_px, 0.0) * W_EVENT
    raw.loc[(n_valid < MIN_VALID) | (n_act == 0)] = 0.0

    gross = raw.abs().sum(axis=1)
    scale = (GROSS_CAP / gross.where(gross > 0)).clip(upper=1.0).fillna(1.0)
    weights = raw.mul(scale, axis=0).fillna(0.0)

    assert (weights.abs().sum(axis=1) <= GROSS_CAP + 1e-9).all()
    assert (weights.sum(axis=1).abs() < 1e-9).all()
    assert not weights.isna().any().any()
    return weights
