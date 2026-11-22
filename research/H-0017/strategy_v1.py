"""H-0017 v1: relative rebound of the BTC-ETH loser with heavy realized long liquidations.

Every 36 h (bar end T with T mod 129_600_000 == 0) the pair's 6 h relative loser j is found
from single-bar VWAP prices. If its relative loss D exceeds the median D of the last 40 valid
observations with the same j, the 10 nearest-D observations give medians of the liquidation
gap X (current 24-bar window) and Y (same window 672 bars earlier). The arm decides whether
to enter; after one full waiting bar the pair (+0.25 j, -0.25 h) is held for 96 target rows.
"""

import math

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["hb_liq_1m"]
SYMBOLS = None

DECISION_PERIOD_MS = 129_600_000  # 36 hours
WINDOW = 24                        # W(u) = u-23..u
RETURN_LAG = 24                    # r = ln(P(t) / P(t-24))
PLACEBO_LAG = 672                  # seven days of 15m bars
HISTORY = 40
NEAREST = 10
HOLD_ROWS = 96                     # target rows t+1..t+96
LEG_WEIGHT = 0.25
ARMS = ("yuksek_tasfiye", "dusuk_tasfiye", "bir_hafta_once")


def _median(values) -> float:
    return float(np.median(np.asarray(values, dtype="float64")))


def _window_ratio(q: np.ndarray, liq: np.ndarray, end: int, col: int):
    """A_s(end) = sum L / sum Q over end-23..end, or None if the window is invalid."""
    first = end - WINDOW + 1
    if first < 0:
        return None
    qw = q[first:end + 1, col]
    lw = liq[first:end + 1, col]
    if len(qw) != WINDOW or len(lw) != WINDOW:
        return None
    if not (np.all(np.isfinite(qw)) and np.all(np.isfinite(lw))):
        return None
    if np.any(qw < 0) or np.any(lw < 0):
        return None
    total_q = float(qw.sum())
    if not total_q > 0:
        return None
    return float(lw.sum()) / total_q


def _vwap(q: np.ndarray, b: np.ndarray, row: int, col: int):
    if row < 0:
        return None
    qv, bv = q[row, col], b[row, col]
    if not (np.isfinite(qv) and np.isfinite(bv) and qv > 0 and bv > 0):
        return None
    return float(qv) / float(bv)


def _observation(t: int, q: np.ndarray, b: np.ndarray, liq: np.ndarray):
    """Return (j, D, X, Y) for decision bar t, or None if any input is invalid."""
    ratios_now, ratios_past, returns = [], [], []
    for col in (0, 1):
        now = _window_ratio(q, liq, t, col)
        past = _window_ratio(q, liq, t - PLACEBO_LAG, col)
        p_now = _vwap(q, b, t, col)
        p_then = _vwap(q, b, t - RETURN_LAG, col)
        if now is None or past is None or p_now is None or p_then is None:
            return None
        ratios_now.append(now)
        ratios_past.append(past)
        returns.append(math.log(p_now / p_then))
    if not (math.isfinite(returns[0]) and math.isfinite(returns[1])):
        return None
    if returns[0] == returns[1]:
        return None
    j = 0 if returns[0] < returns[1] else 1
    h = 1 - j
    d = 10000.0 * (returns[h] - returns[j])
    if not d > 0:
        return None
    x = max(0.0, ratios_now[j] - ratios_now[h])
    y = max(0.0, ratios_past[j] - ratios_past[h])
    return j, d, x, y


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kurulum"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kurulum: {arm}")
    symbols = list(ctx.symbols)
    if len(symbols) != 2:
        raise ValueError("H-0017 needs exactly two symbols (BTCUSDT, ETHUSDT)")
    out = pd.DataFrame(0.0, index=ctx.index, columns=symbols)
    if len(ctx.index) == 0:
        return out

    period = int(ctx.period_ms)
    index = np.asarray(ctx.index, dtype="int64")
    start = int(index[0])
    offsets = index - start
    if np.any(offsets % period != 0) or np.any(np.diff(index) <= 0):
        raise ValueError("ctx.index is not an increasing grid of whole bars")
    pos = offsets // period
    n = int(pos[len(pos) - 1]) + 1

    def on_grid(frame: pd.DataFrame) -> np.ndarray:
        # Real UTC grid: a bar absent from ctx.index stays NaN (missing bar).
        arr = np.full((n, 2), np.nan)
        arr[pos] = frame[symbols].to_numpy(dtype="float64")
        return arr

    close = on_grid(ctx.close)
    q = on_grid(ctx.quote_volume)
    b = on_grid(ctx.volume)
    liq = on_grid(ctx.hyblock("hb_long_liq"))
    # A bar without any kline row has a NaN close; its zero-filled volumes are not data.
    has_kline = np.isfinite(close)
    q = np.where(has_kline, q, np.nan)
    b = np.where(has_kline, b, np.nan)
    with np.errstate(invalid="ignore"):
        prices_ok = np.all(np.isfinite(close) & (close > 0), axis=1)

    weights = np.zeros((n, 2))
    history = {0: [], 1: []}
    bar_end = start + np.arange(n, dtype="int64") * period + period
    decisions = np.flatnonzero(bar_end % DECISION_PERIOD_MS == 0)

    for t in decisions:
        t = int(t)
        obs = _observation(t, q, b, liq)
        if obs is None:
            continue  # invalid decision: no entry and no history record
        j, d, x, y = obs
        h = 1 - j
        past = history[j]
        if len(past) >= HISTORY:
            recent = past[len(past) - HISTORY:]
            if d > _median([item[0] for item in recent]):
                # Nearest |D_i - D|; on ties the more recent observation first.
                order = sorted(range(HISTORY), key=lambda i: (abs(recent[i][0] - d), -i))
                chosen = [recent[i] for i in order[:NEAREST]]
                m_x = _median([item[1] for item in chosen])
                m_y = _median([item[2] for item in chosen])
                if arm == "yuksek_tasfiye":
                    enter = x > m_x
                elif arm == "dusuk_tasfiye":
                    enter = x <= m_x
                else:
                    enter = y > m_y
                if enter:
                    # Row t stays 0; rows t+1..t+96 carry the pair while both closes are valid.
                    for k in range(t + 1, min(t + 1 + HOLD_ROWS, n)):
                        if not prices_ok[k]:
                            break
                        weights[k, j] = LEG_WEIGHT
                        weights[k, h] = -LEG_WEIGHT
        past.append((d, x, y))

    out.loc[:, :] = weights[pos]
    return out
