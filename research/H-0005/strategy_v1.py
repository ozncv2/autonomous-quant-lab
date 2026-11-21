"""H-0005 v1: absorption of an unusual taker sell bar -> long the resilient contract vs. the
equal-weight short basket of the other eligible symbols, held 16 bars, one event at a time.

Row t is the decision close, e = t-1 is the sell bar, a = e-16 is the reference close.
The harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = []
SYMBOLS = None

WIN = 672          # rows in the z / median window, bar e excluded
WIN_MIN = 600      # minimum valid (V, B) pairs in the window
REF = 16           # a = e - REF
HOLD = 16          # hold rows d .. d+15, zero at d+16
I_MIN = 0.20       # minimum sell imbalance at bar e
VOL_MULT = 2.0     # V[e] >= VOL_MULT * M
G_MIN = 0.012      # minimum remaining relative gap
W_LEG = 0.25       # long notional; the basket is short the same notional
MIN_U = 16         # minimum eligible symbols


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    z_sell = float(params["z_sell"])

    sym = list(ctx.symbols)
    idx = ctx.index

    def frame(df):
        return df.reindex(index=idx, columns=sym).astype("float64")

    O_df, C_df, V_df, B_df = (frame(ctx.open), frame(ctx.close),
                              frame(ctx.volume), frame(ctx.taker_buy_volume))
    O, C, V, B = (O_df.to_numpy(), C_df.to_numpy(), V_df.to_numpy(), B_df.to_numpy())
    n, m = C.shape

    # Bar validity for U and for open legs: O, C, V finite and positive.
    with np.errstate(invalid="ignore"):
        valid_px = (np.isfinite(O) & (O > 0) & np.isfinite(C) & (C > 0)
                    & np.isfinite(V) & (V > 0))

        # Sell imbalance on valid (V, B) pairs; invalid rows are NaN (not carried).
        pair_ok = np.isfinite(V) & np.isfinite(B) & (V > 0) & (B >= 0) & (B <= V)
        I = np.where(pair_ok, 1.0 - 2.0 * B / np.where(pair_ok, V, 1.0), np.nan)
        Vv = np.where(pair_ok, V, np.nan)

    I_df = pd.DataFrame(I, index=idx, columns=sym)
    Vv_df = pd.DataFrame(Vv, index=idx, columns=sym)
    # Window [e-672, e-1]: rolling over rows ending at e-1, then shift(1) to row e.
    mu = I_df.rolling(WIN, min_periods=WIN_MIN).mean().shift(1).to_numpy()
    sd = I_df.rolling(WIN, min_periods=WIN_MIN).std(ddof=0).shift(1).to_numpy()
    med = Vv_df.rolling(WIN, min_periods=WIN_MIN).median().shift(1).to_numpy()

    # The window needs all 672 rows to exist: row position e >= 672.
    full_win = (np.arange(n) >= WIN)[:, None]
    with np.errstate(invalid="ignore", divide="ignore"):
        z_ok = full_win & np.isfinite(I) & np.isfinite(mu) & np.isfinite(sd) & (sd > 0)
        z = np.where(z_ok, (I - mu) / np.where(z_ok, sd, 1.0), np.nan)
        # Event-bar conditions at row e (NaN comparisons are False).
        event_ok = (z_ok & (I >= I_MIN) & (z >= z_sell)
                    & np.isfinite(med) & (V >= VOL_MULT * med))

    names = np.array(sym)
    W = np.zeros((n, m), dtype="float64")

    is_open = False
    exit_row = -1
    legs = None
    stored = None

    for i in range(n):
        if is_open:
            if i >= exit_row or not valid_px[i, legs].all():
                is_open = False          # zero row; no new candidate on the exit row
                continue
            W[i] = stored
            continue

        e = i - 1
        a = e - REF
        if a < 0:
            continue
        cand_mask = event_ok[e]
        if not cand_mask.any():
            continue
        U = valid_px[a] & valid_px[e] & valid_px[i]
        nU = int(U.sum())
        if nU < MIN_U:
            continue
        cand_mask = cand_mask & U
        if not cand_mask.any():
            continue

        r = C[e] / O[e] - 1.0
        u = C[i] / C[e] - 1.0
        h = C[a] / C[i] - 1.0

        best = None
        best_z = None
        for s in np.flatnonzero(cand_mask):
            H = U.copy()
            H[s] = False
            r_H = r[H].mean()
            u_H = u[H].mean()
            h_H = h[H].mean()
            if not (r[s] >= max(0.0, r_H)):
                continue
            if not (u[s] >= u_H):
                continue
            if not (h[s] - h_H >= G_MIN):
                continue
            zs = z[e, s]
            if (best is None or zs > best_z
                    or (zs == best_z and names[s] < names[best])):
                best, best_z = s, zs

        if best is None:
            continue

        H = U.copy()
        H[best] = False
        row = np.zeros(m, dtype="float64")
        row[H] = -W_LEG / H.sum()
        row[best] = W_LEG
        stored = row
        legs = U.copy()                  # long leg + fixed basket members
        exit_row = i + HOLD
        is_open = True
        W[i] = stored

    weights = pd.DataFrame(W, index=idx, columns=sym)

    assert not weights.isna().any().any()
    assert (weights.abs().sum(axis=1) <= 2 * W_LEG + 1e-9).all()
    assert (weights.sum(axis=1).abs() < 1e-9).all()
    return weights
