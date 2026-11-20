"""H-0004 v1: losing-side account capitulation (price shock + long account share change + OI drop)
-> symbol vs equal-weight universe basket, dollar-neutral.

Decision at the close of each 15m bar; the harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["metrics_5m"]
SYMBOLS = None

N_CHG = 4
SIG_WIN = 2880
SIG_MIN = 1440
RET_K = 2.0
FRESH_WIN = 8
FRESH_MIN = 5
W_EVENT = 0.25
GROSS_CAP = 1.5
MIN_VALID = 16


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    z_thr = float(params["z_thr"])
    hold_bars = int(params["hold_bars"])
    mirror = int(params["mirror"])

    sym = list(ctx.symbols)
    close = ctx.close.reindex(index=ctx.index, columns=sym).astype(float)
    # ctx.metric row t already holds the last value with available_ts <= bar close; no extra shift.
    ratio = ctx.metric("global_account_ls_ratio").reindex(index=ctx.index, columns=sym).astype(float)
    oi = ctx.metric("oi").reindex(index=ctx.index, columns=sym).astype(float)

    # (1) Long account share.
    L = (ratio / (1.0 + ratio)).where(np.isfinite(ratio) & (ratio > 0))

    # (2) Changes over N_CHG bars (positive shifts only).
    cpos = close.where(np.isfinite(close) & (close > 0))
    ret4 = np.log(cpos / cpos.shift(N_CHG))
    dL4 = L - L.shift(N_CHG)
    opos = oi.where(np.isfinite(oi) & (oi > 0))
    doi4 = opos / opos.shift(N_CHG) - 1.0

    # (3) Freshness guard against stale (carried) metric values.
    L_prev = L.shift(1)
    chg1 = (L.notna() & L_prev.notna() & (L != L_prev)).astype(float)
    fresh = chg1.rolling(FRESH_WIN, min_periods=FRESH_WIN).sum() >= FRESH_MIN
    dL4f = dL4.where(fresh)

    # (4) Root mean square scale over the previous SIG_WIN rows, bar t excluded.
    sig_ret = (ret4 ** 2).rolling(SIG_WIN, min_periods=SIG_MIN).mean().shift(1) ** 0.5
    sig_L = (dL4f ** 2).rolling(SIG_WIN, min_periods=SIG_MIN).mean().shift(1) ** 0.5

    # (5) z-scores.
    zr = ret4 / sig_ret.where(sig_ret > 0)
    zl = dL4f / sig_L.where(sig_L > 0)

    # (6) Events; any comparison with NaN is False.
    down = ((zr <= -RET_K) & (zl <= -z_thr) & (doi4 < 0)).astype(bool)
    if mirror == 1:
        up = ((zr >= RET_K) & (zl >= z_thr) & (doi4 < 0)).astype(bool)
    else:
        up = pd.DataFrame(False, index=close.index, columns=close.columns)
    e = down.astype(float) - up.astype(float)

    # (7) Direction of the most recent event within the last hold_bars rows (row t included).
    has_px = np.isfinite(close)
    dir_ = e.where(e != 0).ffill(limit=hold_bars - 1).fillna(0.0).where(has_px, 0.0)

    # (8) Dollar-neutral weights against the equal-weight basket of symbols with a finite close.
    n_valid = has_px.sum(axis=1)
    m = (dir_.sum(axis=1) / n_valid.where(n_valid > 0)).fillna(0.0)
    raw = dir_.sub(m, axis=0).where(has_px, 0.0) * W_EVENT
    raw.loc[(n_valid < MIN_VALID) | ((dir_ != 0).sum(axis=1) == 0)] = 0.0

    gross = raw.abs().sum(axis=1)
    scale = (GROSS_CAP / gross.where(gross > 0)).clip(upper=1.0).fillna(1.0)
    weights = raw.mul(scale, axis=0).fillna(0.0)

    assert (weights.abs().sum(axis=1) <= GROSS_CAP + 1e-9).all()
    assert (weights.sum(axis=1).abs() < 1e-9).all()
    assert not weights.isna().any().any()
    return weights
