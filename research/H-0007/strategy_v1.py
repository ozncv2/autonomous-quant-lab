"""H-0007 v1: lead-lag from the liquid contract with the highest relative trade count.

Decision closes are bar_close_ts mod 48h == 0 (every second UTC day, epoch anchored).
At decision row t:
  H = rows [t-695, t-24] (672 bars, 28 chronological 24-bar blocks), D = rows [t-23, t].
  Eligible symbol: M and C finite and > 0 over [t-696, t]; Q and N finite and >= 0 over
  H and D; Q and N block sums > 0 in every H block and in D. Need >= 16 eligible.
  q = median of the 28 H-block Q sums; h = sum_D N / median of the 28 H-block N sums.
  Sort by (-q, symbol); first floor(n/2) = leader pool P, rest = followers F.
  L = argmax h in P (ties: first symbol code).
  r = ln(M[u]/M[u-1]); m[u] = median of r over P minus L.
  OLS on H: r_i = a_i + b_i m + e_i; residuals also on D with the same a, b.
  d = sign(sum_D e_L); g_i = sum_H e_i e_L / sum_H e_L^2.
  S_D = sum_D e_L, S_k = per-H-block sums of e_L, A = #(|S_k| < |S_D|); skip if A < min_below.
  F sorted by (b, symbol) split into floor(|F|/2) and the rest; within each group sorted
  by (g, symbol): lowest two get -0.05 d, highest two +0.05 d. Skip the cycle if the
  smaller g of the high pair does not exceed the larger g of the low pair.
Basket is active on rows f .. f+hold_bars-1; it is cancelled (all eight to zero) at the
first close where any selected symbol has C or M not finite/positive.
Row t is the decision close; the harness executes row t at the open of bar t+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = []
SYMBOLS = None

DECISION_MS = 172_800_000   # 48h, epoch anchored
BLOCK = 24                  # bars per block
N_BLOCKS = 28               # history blocks in H
HIST = BLOCK * N_BLOCKS     # 672 bars in H
MIN_ELIGIBLE = 16
LEG_WEIGHT = 0.05
PICK = 2                    # long/short count per group


def _price_ok(x):
    with np.errstate(invalid="ignore"):
        return np.isfinite(x) & (x > 0)


def _decide(t, M, C, Q, N, names, min_below):
    """Return {column: weight} for decision row t, or None if the cycle is skipped.

    Uses rows t-696 .. t only (all at or before the decision close).
    """
    lo = t - HIST - BLOCK  # t-696, needed for the return at t-695
    if lo < 0:
        return None
    m_win = M[lo:t + 1]          # 697 rows
    c_win = C[lo:t + 1]
    q_win = Q[lo + 1:t + 1]      # 696 rows: H (672) then D (24)
    n_win = N[lo + 1:t + 1]
    S = M.shape[1]

    with np.errstate(invalid="ignore"):
        price_ok = (_price_ok(m_win) & _price_ok(c_win)).all(axis=0)
        vol_ok = (np.isfinite(q_win) & (q_win >= 0) & np.isfinite(n_win) & (n_win >= 0)).all(axis=0)
        qb = q_win.reshape(N_BLOCKS + 1, BLOCK, S).sum(axis=1)  # (29, S); last row is D
        nb = n_win.reshape(N_BLOCKS + 1, BLOCK, S).sum(axis=1)
        blocks_ok = (qb > 0).all(axis=0) & (nb > 0).all(axis=0)
    eligible = np.flatnonzero(price_ok & vol_ok & blocks_ok)
    n = len(eligible)
    if n < MIN_ELIGIBLE:
        return None

    q = {i: float(np.median(qb[:N_BLOCKS, i])) for i in eligible}
    h = {i: float(nb[N_BLOCKS, i] / np.median(nb[:N_BLOCKS, i])) for i in eligible}
    order = sorted(eligible, key=lambda i: (-q[i], names[i]))
    pool = order[: n // 2]
    followers = order[n // 2:]
    leader = min(pool, key=lambda i: (-h[i], names[i]))

    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.log(m_win[1:] / m_win[:-1])        # 696 rows: H then D
    others = [i for i in pool if i != leader]
    mkt = np.median(r[:, others], axis=1)
    mH = mkt[:HIST]
    if not (np.isfinite(mkt).all() and np.isfinite(r[:, [leader, *followers]]).all()):
        return None
    if mH.max() == mH.min():
        return None  # zero market variance in H
    mH_mean = mH.mean()
    mc = mH - mH_mean
    var = float((mc * mc).sum())
    if not (np.isfinite(var) and var > 0):
        return None

    def fit(i):
        rH = r[:HIST, i]
        rH_mean = rH.mean()
        b = float((mc * (rH - rH_mean)).sum() / var)
        a = float(rH_mean - b * mH_mean)
        e = r[:, i] - a - b * mkt
        return a, b, e

    aL, bL, eL = fit(leader)
    eLH = eL[:HIST]
    S_D = float(eL[HIST:].sum())
    den = float((eLH * eLH).sum())
    if not (np.isfinite(aL) and np.isfinite(bL) and np.isfinite(eL).all()
            and np.isfinite(S_D) and np.isfinite(den)):
        return None
    if den == 0:
        return None
    d = float(np.sign(S_D))
    if d == 0:
        return None

    beta, gain = {}, {}
    for i in followers:
        a_i, b_i, e_i = fit(i)
        g_i = float((e_i[:HIST] * eLH).sum() / den)
        if not (np.isfinite(a_i) and np.isfinite(b_i) and np.isfinite(g_i)):
            return None
        beta[i], gain[i] = b_i, g_i

    S_k = eLH.reshape(N_BLOCKS, BLOCK).sum(axis=1)
    A = int((np.abs(S_k) < abs(S_D)).sum())
    if A < min_below:
        return None

    by_beta = sorted(followers, key=lambda i: (beta[i], names[i]))
    k = len(by_beta) // 2
    weights = {}
    for group in (by_beta[:k], by_beta[k:]):
        ranked = sorted(group, key=lambda i: (gain[i], names[i]))
        low, high = ranked[:PICK], ranked[-PICK:]
        if not gain[high[0]] > gain[low[-1]]:
            return None
        for i in low:
            weights[i] = -LEG_WEIGHT * d
        for i in high:
            weights[i] = LEG_WEIGHT * d
    return weights


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    hold_bars = int(params["hold_bars"])
    min_below = int(params["min_below"])

    sym = list(ctx.symbols)
    idx = ctx.index
    T, S = len(idx), len(sym)
    W = np.zeros((T, S), dtype="float64")
    if T == 0 or S == 0:
        return pd.DataFrame(W, index=idx, columns=sym)

    def frame(df):
        return df.reindex(index=idx, columns=sym).astype("float64").to_numpy()

    M = frame(ctx.mark_close)
    C = frame(ctx.close)
    Q = frame(ctx.quote_volume)
    N = frame(ctx.trades)
    valid = _price_ok(M) & _price_ok(C)

    close_ts = ctx.bar_close_ts.reindex(idx).to_numpy(dtype="int64")
    is_decision = (close_ts % DECISION_MS) == 0

    basket = None   # (column indices, weight vector)
    end = -1        # first row after the holding window
    for t in range(T):
        if basket is not None:
            cols, vec = basket
            if t >= end or not valid[t, cols].all():
                basket = None   # expiry or cancellation: zero from this close on
            else:
                W[t, cols] = vec
                continue        # no reselection while holding
        if is_decision[t]:
            res = _decide(t, M, C, Q, N, sym, min_below)
            if res is not None:
                cols = np.array(sorted(res), dtype=int)
                vec = np.array([res[i] for i in cols], dtype="float64")
                basket = (cols, vec)
                end = t + hold_bars
                W[t, cols] = vec

    return pd.DataFrame(W, index=idx, columns=sym)
