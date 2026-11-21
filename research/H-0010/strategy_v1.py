"""H-0010 v1: perp trade close below mark close at non-quarter-hour 5m closes,
excluding symbols with a recent H-0003 (quarter-hour) event -> long symbol,
short equal-weight universe.

Decision at the close of each 5m bar; the harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "5m"
DATASETS = []
SYMBOLS = None

W_EVENT = 0.25
GROSS_CAP = 1.5
MAX_DEV = 0.10
MIN_VALID = 16
HOLD = 48
PARENT_THR = 0.005
BAR_MS = 300000
QUARTER_MS = 900000


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    thr = float(params["thr"])
    d = int(params["entry_delay_bars"])

    cols = list(ctx.symbols)
    close = ctx.close.reindex(index=ctx.index, columns=cols).astype(float)
    mark = ctx.mark_close.reindex(index=ctx.index, columns=cols).astype(float)

    # q[t]: bar closes on :00, :15, :30 or :45 (computed from the bar's own open time only).
    open_ms = np.asarray(ctx.index, dtype="int64")
    q = pd.Series(((open_ms + BAR_MS) % QUARTER_MS) == 0, index=close.index)

    # Same-row dislocation only; NaN when either price is missing or non-positive.
    ok = np.isfinite(close) & np.isfinite(mark) & (close > 0) & (mark > 0)
    dev = (close / mark - 1.0).where(ok)

    def below(x: float) -> pd.DataFrame:
        return ok & (dev <= -x) & (dev > -MAX_DEV)

    # H-0003 event: quarter-hour close with dev <= -PARENT_THR (independent of thr).
    parent = below(PARENT_THR).mul(q, axis=0).astype(bool)
    # Past-looking window: rows t-47 .. t (48 rows, current row included).
    recent_parent = parent.astype(float).rolling(HOLD, min_periods=1).max() > 0

    # Event: non-quarter-hour close, dev <= -thr, no H-0003 event in the last 48 rows.
    event = below(thr).mul(~q, axis=0).astype(bool) & ~recent_parent

    has_px = np.isfinite(close)
    # Rows t-HOLD+1 .. t-d: positive shift (past only) then a (HOLD - d)-row trailing window.
    recent_event = event.astype(float).shift(d).rolling(HOLD - d, min_periods=1).max() > 0
    active = recent_event & has_px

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
