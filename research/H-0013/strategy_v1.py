"""H-0013 v1: Cardano reward-day relative selling score -> short ADA / long ETH for 24 h.

Calendar events T_n = 2020-07-29T21:44:51Z + n * 432000 s (iki_gun_sonra: + 172800 s).
On each event's UTC day:
  pre window  = 15m bars opening 20:30, 20:45, 21:00, 21:15
  post window = 15m bars opening 21:45, 22:00, 22:15, 22:30
  F_s(u) = volume - 2 * taker_buy_volume
  C_s, O_s = trade close and visible oi_value at the 21:15 bar (close 21:30)
  D_s = C_s * (sum_post F - sum_pre F) / O_s
  S   = D_ADA - max(D_ETH, 0)
M = median of the S values of the previous 19 consecutive events of the same calendar
(all must be valid). Decision bar f = 22:45 bar of the event day; if the condition holds
and both closes at f are finite and positive, ADA -0.25 / ETH +0.25 on rows f .. f+95.
During the carry, the first row where either close is invalid and all later carry rows
are zero. Bar f+96 is zero.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["metrics_5m"]
SYMBOLS = None

ADA = "ADAUSDT"
ETH = "ETHUSDT"
WEIGHT = 0.25
HISTORY = 19
CARRY_ROWS = 96

MINUTE_MS = 60_000
DAY_MS = 86_400_000
EVENT_STEP_MS = 432_000 * 1000
SHIFT_MS = {"odul_yuksek": 0, "odul_dusuk": 0, "iki_gun_sonra": 172_800 * 1000}
ANCHOR_MS = int(pd.Timestamp("2020-07-29T21:44:51Z").value // 1_000_000)

PRE_OFFSETS = [m * MINUTE_MS for m in (20 * 60 + 30, 20 * 60 + 45, 21 * 60, 21 * 60 + 15)]
POST_OFFSETS = [m * MINUTE_MS for m in (21 * 60 + 45, 22 * 60, 22 * 60 + 15, 22 * 60 + 30)]
REF_OFFSET = (21 * 60 + 15) * MINUTE_MS
DECISION_OFFSET = (22 * 60 + 45) * MINUTE_MS


def _symbol_d(pos_pre, pos_post, pos_ref, close, volume, taker_buy, oi_value):
    """D_s for one symbol from integer row positions, or NaN if any validity rule fails."""
    window_sums = []
    for positions in (pos_pre, pos_post):
        if any(p < 0 for p in positions):
            return np.nan
        c = close[positions]
        v = volume[positions]
        b = taker_buy[positions]
        # A bar is present when it has a finite trade close (volumes are zero-filled by the harness).
        if not np.isfinite(c).all():
            return np.nan
        if not (np.isfinite(v).all() and np.isfinite(b).all()):
            return np.nan
        if (v < 0).any() or (b < 0).any() or (b > v).any():
            return np.nan
        if not v.sum() > 0:
            return np.nan
        window_sums.append(float((v - 2.0 * b).sum()))
    if pos_ref < 0:
        return np.nan
    c_ref = close[pos_ref]
    o_ref = oi_value[pos_ref]
    if not (np.isfinite(c_ref) and c_ref > 0 and np.isfinite(o_ref) and o_ref > 0):
        return np.nan
    return c_ref * (window_sums[1] - window_sums[0]) / o_ref


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    setup = params["kurulum"]
    if setup not in SHIFT_MS:
        raise ValueError(f"Unknown kurulum: {setup}")
    if ADA not in ctx.symbols or ETH not in ctx.symbols:
        raise ValueError("H-0013 requires ADAUSDT and ETHUSDT")

    index = ctx.index
    weights = pd.DataFrame(0.0, index=index, columns=list(ctx.symbols))
    if len(index) == 0:
        return weights

    ts = index.to_numpy(dtype="int64")
    n_rows = len(ts)
    oi_frame = ctx.metric("oi_value")
    arrays = {}
    for sym in (ADA, ETH):
        arrays[sym] = (
            ctx.close[sym].to_numpy(dtype="float64"),
            ctx.volume[sym].to_numpy(dtype="float64"),
            ctx.taker_buy_volume[sym].to_numpy(dtype="float64"),
            oi_frame[sym].to_numpy(dtype="float64"),
        )
    close_ada = arrays[ADA][0]
    close_eth = arrays[ETH][0]

    def positions(stamps):
        return index.get_indexer(pd.Index(np.asarray(stamps, dtype="int64")))

    shift = SHIFT_MS[setup]
    first_ms = ANCHOR_MS + shift
    last_ms = int(ts[-1])
    n_max = (last_ms - first_ms) // EVENT_STEP_MS
    if n_max < 0:
        return weights

    scores = np.full(n_max + 1, np.nan)
    ada_col = weights.columns.get_loc(ADA)
    eth_col = weights.columns.get_loc(ETH)
    values = weights.to_numpy(copy=True)

    for n in range(n_max + 1):
        event_ms = first_ms + n * EVENT_STEP_MS
        day_ms = event_ms // DAY_MS * DAY_MS
        pos_pre = list(positions([day_ms + o for o in PRE_OFFSETS]))
        pos_post = list(positions([day_ms + o for o in POST_OFFSETS]))
        pos_ref = int(positions([day_ms + REF_OFFSET])[0])
        d_ada = _symbol_d(pos_pre, pos_post, pos_ref, *arrays[ADA])
        d_eth = _symbol_d(pos_pre, pos_post, pos_ref, *arrays[ETH])
        if np.isfinite(d_ada) and np.isfinite(d_eth):
            scores[n] = d_ada - max(d_eth, 0.0)
        score = scores[n]

        if n < HISTORY or not np.isfinite(score):
            continue
        history = scores[n - HISTORY:n]
        if not np.isfinite(history).all():
            continue
        median = np.sort(history)[HISTORY // 2]  # 10th of 19 sorted values
        if setup == "odul_dusuk":
            enter = score < median
        else:
            enter = score > median
        if not enter:
            continue

        f = int(positions([day_ms + DECISION_OFFSET])[0])
        if f < 0:
            continue
        if not (np.isfinite(close_ada[f]) and close_ada[f] > 0
                and np.isfinite(close_eth[f]) and close_eth[f] > 0):
            continue
        end = min(f + CARRY_ROWS, n_rows)  # rows f .. f+95; row f+96 stays zero
        for row in range(f, end):
            if row > f and not (np.isfinite(close_ada[row]) and close_ada[row] > 0
                                and np.isfinite(close_eth[row]) and close_eth[row] > 0):
                break  # this row and the rest of the carry stay zero
            values[row, ada_col] = -WEIGHT
            values[row, eth_col] = WEIGHT

    return pd.DataFrame(values, index=index, columns=weights.columns)
