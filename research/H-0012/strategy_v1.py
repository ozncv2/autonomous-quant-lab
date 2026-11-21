"""H-0012 v1: BTC/XRP five-day trend; weight tilt by counterparty loss on new OI.

At the close of each 1h bar opening at 23:00 UTC (bar t) every symbol gets
  s = sign(C[t] - mean(C[t], C[t-24], C[t-48], C[t-72], C[t-96]))
and, over the 24 consecutive hourly bars h = t-23..t,
  P[h] = Q[h] / V[h]
  A[h] = max(O[h] - O[h-1], 0), and A[h] = 0 when O[h-1] == O[h-2]
  R    = max(M[t], P[...]) - min(M[t], P[...])
  L[h] = max(0, s * (M[t] - P[h])) / R
  score = sum(A*L)/sum(A) - sum(V*L)/sum(V)
q = sign(score_BTC - score_XRP); w_BTC = s_BTC*(0.24 + a*q), w_XRP = s_XRP*(0.10 - a*q).
An invalid decision or q == 0 sets both targets to 0. The decision target is
written on the decision row and the following 23 hourly rows; the harness
executes row k at the open of row k+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = ["metrics_5m"]
SYMBOLS = None

HOUR_MS = 3_600_000
DAY_MS = 86_400_000
DECISION_OFFSET_MS = 23 * HOUR_MS
BTC = "BTCUSDT"
XRP = "XRPUSDT"
BASE_BTC = 0.24
BASE_XRP = 0.10
TREND_LAGS = (0, 24, 48, 72, 96)
WINDOW = 24          # hourly bars h = t-23..t
OI_SPAN = 26         # O[t-25..t] for A[h] with the O[h-1] == O[h-2] rule


def _finite_positive(values: np.ndarray) -> bool:
    return bool(np.all(np.isfinite(values)) and np.all(values > 0))


def _symbol_signal(ts, i, close, quote, volume, oi, mark):
    """Return (s, score) for the decision bar at position i, or None if invalid."""
    span = TREND_LAGS[-1]
    if i - span < 0:
        return None
    # Index is strictly increasing on hourly opens; a 96 h span over 96 steps
    # means every step is exactly 1 h, so all lags below are exact UTC offsets.
    if ts[i] - ts[i - span] != span * HOUR_MS:
        return None

    closes = np.array([close[i - lag] for lag in TREND_LAGS], dtype="float64")
    if not _finite_positive(closes):
        return None
    s = float(np.sign(closes[0] - closes.mean()))
    if s == 0:
        return None

    q_win = quote[i - WINDOW + 1:i + 1]
    v_win = volume[i - WINDOW + 1:i + 1]
    if not (_finite_positive(q_win) and _finite_positive(v_win)):
        return None
    o_win = oi[i - OI_SPAN + 1:i + 1]          # o_win[k] = O[t-25+k]
    if not _finite_positive(o_win):
        return None
    m = mark[i]
    if not (np.isfinite(m) and m > 0):
        return None

    p = q_win / v_win
    o_now = o_win[2:]       # O[h]
    o_prev = o_win[1:-1]    # O[h-1]
    o_prev2 = o_win[:-2]    # O[h-2]
    a_inc = np.maximum(o_now - o_prev, 0.0)
    a_inc = np.where(o_prev == o_prev2, 0.0, a_inc)

    r = max(m, float(p.max())) - min(m, float(p.min()))
    if not r > 0:
        return None
    sum_a = float(a_inc.sum())
    if not sum_a > 0:
        return None

    loss = np.maximum(0.0, s * (m - p)) / r
    score = float((a_inc * loss).sum()) / sum_a - float((v_win * loss).sum()) / float(v_win.sum())
    if not np.isfinite(score):
        return None
    return s, score


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    a = float(params["agirlik_aktarimi"])
    index = ctx.index
    out = pd.DataFrame(0.0, index=index, columns=list(ctx.symbols))
    if BTC not in ctx.symbols or XRP not in ctx.symbols or len(index) == 0:
        return out

    ts = index.to_numpy(dtype="int64")
    oi_frame = ctx.metric("oi")
    arrays = {}
    for sym in (BTC, XRP):
        arrays[sym] = (
            ctx.close[sym].to_numpy(dtype="float64"),
            ctx.quote_volume[sym].to_numpy(dtype="float64"),
            ctx.volume[sym].to_numpy(dtype="float64"),
            oi_frame[sym].to_numpy(dtype="float64"),
            ctx.mark_close[sym].to_numpy(dtype="float64"),
        )

    decision_pos = np.flatnonzero(ts % DAY_MS == DECISION_OFFSET_MS)
    dec_btc = np.zeros(len(decision_pos))
    dec_xrp = np.zeros(len(decision_pos))
    for n, i in enumerate(decision_pos):
        btc = _symbol_signal(ts, i, *arrays[BTC])
        xrp = _symbol_signal(ts, i, *arrays[XRP])
        if btc is None or xrp is None:
            continue
        s_btc, score_btc = btc
        s_xrp, score_xrp = xrp
        q = float(np.sign(score_btc - score_xrp))
        if q == 0:
            continue
        dec_btc[n] = s_btc * (BASE_BTC + a * q)
        dec_xrp[n] = s_xrp * (BASE_XRP - a * q)

    decisions = pd.DataFrame({BTC: dec_btc, XRP: dec_xrp}, index=ts[decision_pos])
    # Each row k takes the most recent 23:00 UTC decision bar at or before k
    # (k - anchor < 24 h). A missing decision row gives 0, never an extended hold.
    anchor = (ts - DECISION_OFFSET_MS) // DAY_MS * DAY_MS + DECISION_OFFSET_MS
    held = decisions.reindex(anchor).fillna(0.0)
    out[BTC] = held[BTC].to_numpy()
    out[XRP] = held[XRP].to_numpy()
    return out
