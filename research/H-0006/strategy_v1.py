"""H-0006 v1: liquidity-risk premium. Every 8 days (32 x 6h bars, calendar fixed to the
UTC Unix epoch) rank contracts by the variability of |return| per 1M USDT volume within
the same UTC hour slot, inside two BTC-beta groups; long the top two and short the bottom
two of each group, beta-matched to the median beta. Hold rows p=0..27, cash p=28..31.

Row t is the decision close; the harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "6h"
DATASETS = []
SYMBOLS = None

CYCLE_MS = 21_600_000   # 6h in ms, period counter unit
CYCLE_LEN = 32          # p = floor(close_ts / 6h) mod 32
HOLD_LAST_P = 27        # p = 0..27 carry the target, p = 28..31 are zero
SIDE_GROSS = 0.30       # notional per side
MIN_ELIGIBLE = 16
PICK = 2                # long/short count per beta group
BETA_REF = "BTCUSDT"
SLOT_HOURS = (0, 6, 12, 18)
HOUR_MS = 3_600_000


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    L = int(params["lookback_bars"])

    sym = list(ctx.symbols)
    idx = ctx.index
    n, m = len(idx), len(sym)
    W = np.zeros((n, m), dtype="float64")
    if n == 0 or m == 0:
        return pd.DataFrame(W, index=idx, columns=sym)

    def frame(df):
        return df.reindex(index=idx, columns=sym).astype("float64").to_numpy()

    C = frame(ctx.close)
    V = frame(ctx.quote_volume)
    M = frame(ctx.mark_close)

    with np.errstate(invalid="ignore", divide="ignore"):
        c_ok = np.isfinite(C) & (C > 0)
        v_ok = np.isfinite(V) & (V > 0)
        m_ok = np.isfinite(M) & (M > 0)
        # Return rows u use u and u-1 only (positive lag).
        C_prev = np.vstack([np.full((1, m), np.nan), C[:-1]])
        M_prev = np.vstack([np.full((1, m), np.nan), M[:-1]])
        A = np.abs(C / C_prev - 1.0) / (V / 1_000_000.0)
        R = M / M_prev - 1.0

    close_ts = ctx.bar_close_ts.reindex(idx).to_numpy(dtype="int64")
    p_all = (close_ts // CYCLE_MS) % CYCLE_LEN
    hours = (idx.to_numpy(dtype="int64") // HOUR_MS) % 24
    names = np.array(sym)
    ref = sym.index(BETA_REF) if BETA_REF in sym else None

    def decide(t):
        """Target vector for decision row t using rows t-L..t only (zeros = cash)."""
        target = np.zeros(m, dtype="float64")
        if ref is None or t < L:
            return target
        lo = t - L + 1                      # first return row u of the window
        # Eligibility: L+1 finite positive C and M (rows t-L..t), L finite positive V.
        ok = (c_ok[t - L:t + 1].all(axis=0) & m_ok[t - L:t + 1].all(axis=0)
              & v_ok[lo:t + 1].all(axis=0))
        x = R[lo:t + 1, ref]
        if not np.isfinite(x).all():
            return target
        xd = x - x.mean()
        den = float((xd * xd).sum())
        if not den != 0.0:
            return target
        h_win = hours[lo:t + 1]
        A_win = A[lo:t + 1]
        R_win = R[lo:t + 1]
        score = np.full(m, np.nan)
        beta = np.full(m, np.nan)
        for s in range(m):
            if not ok[s]:
                continue
            cvs = []
            good = True
            for hh in SLOT_HOURS:
                vals = A_win[h_win == hh, s]
                if len(vals) == 0 or not np.isfinite(vals).all():
                    good = False
                    break
                mu = vals.mean()
                if not mu > 0:
                    good = False
                    break
                cvs.append(vals.std(ddof=0) / mu)
            if not good:
                continue
            ms = R_win[:, s]
            if not np.isfinite(ms).all():
                continue
            b = float(((ms - ms.mean()) * xd).sum() / den)
            if not np.isfinite(b):
                continue
            score[s] = float(np.mean(cvs))
            beta[s] = b
        elig = [s for s in range(m) if np.isfinite(score[s]) and np.isfinite(beta[s])]
        if len(elig) < MIN_ELIGIBLE:
            return target
        order = sorted(elig, key=lambda s: (beta[s], names[s]))
        k = len(order) // 2
        low_g, high_g = order[:k], order[k:]
        low_g = sorted(low_g, key=lambda s: (score[s], names[s]))
        high_g = sorted(high_g, key=lambda s: (score[s], names[s]))
        B = float(np.median(beta[elig]))
        for sign, pick in ((1.0, lambda g: g[-PICK:]), (-1.0, lambda g: g[:PICK])):
            lows, highs = pick(low_g), pick(high_g)
            bL = float(np.mean(beta[lows]))
            bH = float(np.mean(beta[highs]))
            h = 0.5 if bH == bL else (B - bL) / (bH - bL)
            h = min(max(h, 0.0), 1.0)
            for s in highs:
                target[s] = sign * SIDE_GROSS * h / PICK
            for s in lows:
                target[s] = sign * SIDE_GROSS * (1.0 - h) / PICK
        return target

    current = np.zeros(m, dtype="float64")
    for t in range(n):
        p = int(p_all[t])
        if p == 0:
            current = decide(t)
        elif p > HOLD_LAST_P:
            current = np.zeros(m, dtype="float64")
        else:
            held = current != 0.0
            if held.any() and not (c_ok[t, held] & v_ok[t, held]).all():
                current = np.zeros(m, dtype="float64")   # no re-entry until next p=0
        W[t] = current

    return pd.DataFrame(W, index=idx, columns=sym)
