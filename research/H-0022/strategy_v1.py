"""H-0022 v1: BTC 15m mark breakout after the 6-hour boundary, conditioned on forward heatmap band growth.

M = ctx.mark_close (BTCUSDT). f = bar whose right edge (open + 15 min) is 00/06/12/18 UTC, b = f+1.
s = +1 if M[b] > max(M[f-3..f]), s = -1 if M[b] < min(M[f-3..f]), else no event.
w = mean_{j=0..41} |ln(M[f-16j] / M[f-16(j+1)])|.
a = bar_close_ts[f]. X1 = newest snapshot with available_ts in (a-1h, a], X0 = newest in (a-2h, a-1h]
(snapshot = rows with the same ts and available_ts; BTCUSDT, binance_perp_stable, 12h_all_relative).
m = sqrt(starting_price * ending_price); F(X) = size share of rows with 0 < s*ln(m/M[b]) <= 1.5 w.
g = max(0, F(X1) - F(X0)). q = mid-rank of g among the last 64 valid g (both directions), computed
only once 64 exist; every valid g enters the history at b.
guclu: q >= 0.75; orta: 0.50 < q < 0.75; eslesmis_plasebo: q < 0.75 and the previous scored
breakout of the same direction had q >= 0.75 and was at most 72 h earlier.
Selected event: weight 0.50*s on rows e..e+15 (e = b+1, M[e] finite and positive), zero elsewhere.
"""

import math

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["hb_liquidation_heatmap@binance_perp_stable"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
EXCHANGE = "binance_perp_stable"
VARIANT = "12h_all_relative"
BAR_MS = 900_000
HOUR_MS = 3_600_000
DECISION_MS = 6 * HOUR_MS     # right edge at 00:00, 06:00, 12:00, 18:00 UTC
LOOKBACK_BARS = 4             # M[f-3..f]
RET_STEP = 16                 # 4 h in 15m bars
RET_COUNT = 42                # j = 0..41
BAND_MULT = 1.5
HIST_LEN = 64
STRONG_Q = 0.75
MID_Q = 0.50
PLACEBO_WINDOW_MS = 72 * HOUR_MS
HOLD_ROWS = 16                # rows e..e+15
WEIGHT = 0.50
ARMS = ("guclu", "orta", "eslesmis_plasebo")


def _valid_price(x) -> bool:
    return bool(np.isfinite(x) and x > 0)


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kol: {arm}")
    if SYMBOL not in ctx.symbols:
        raise ValueError("H-0022 needs BTCUSDT")
    out = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    n = len(ctx.index)
    if n == 0:
        return out

    opens = np.asarray(ctx.index, dtype="int64")
    if np.any(np.diff(opens) != BAR_MS):
        raise ValueError("ctx.index is not a contiguous 15m UTC grid")
    closes_ts = ctx.bar_close_ts.to_numpy(dtype="int64")
    mark = ctx.mark_close[SYMBOL].to_numpy(dtype="float64")

    # --- heatmap snapshots (raw rows, filtered as the spec requires) ---
    rows = ctx.hyblock("hb_liquidation_heatmap")
    keep = ((rows["symbol"] == SYMBOL) & (rows["exchange"] == EXCHANGE)
            & (rows["variant"] == VARIANT)).to_numpy(dtype=bool)
    avail = rows["available_ts"].to_numpy(dtype="int64")[keep]
    sts = rows["ts"].to_numpy(dtype="int64")[keep]
    sp = rows["starting_price"].to_numpy(dtype="float64")[keep]
    ep = rows["ending_price"].to_numpy(dtype="float64")[keep]
    size = rows["size"].to_numpy(dtype="float64")[keep]
    if len(avail) > 1:
        d_av = np.diff(avail)
        d_ts = np.diff(sts)
        ordered = np.all((d_av > 0) | ((d_av == 0) & (d_ts >= 0)))
        if not ordered:
            order = np.lexsort((sts, avail))
            avail, sts, sp, ep, size = avail[order], sts[order], sp[order], ep[order], size[order]
    if len(avail):
        change = np.flatnonzero((np.diff(avail) != 0) | (np.diff(sts) != 0)) + 1
        snap_start = np.concatenate(([0], change))
        snap_end = np.concatenate((change, [len(avail)]))
        snap_avail = avail[snap_start]
    else:
        snap_start = snap_end = snap_avail = np.zeros(0, dtype="int64")

    snap_cache: dict[int, tuple | None] = {}

    def snapshot(k: int):
        """(mid prices, sizes, total size) of a valid snapshot, or None if invalid."""
        if k in snap_cache:
            return snap_cache[k]
        lo, hi = int(snap_start[k]), int(snap_end[k])
        a_sp, a_ep, a_sz = sp[lo:hi], ep[lo:hi], size[lo:hi]
        with np.errstate(invalid="ignore"):
            ok = (np.all(np.isfinite(a_sp)) and np.all(np.isfinite(a_ep))
                  and np.all((a_sp > 0) & (a_sp < a_ep))
                  and np.all(np.isfinite(a_sz)) and np.all(a_sz >= 0))
        result = None
        if ok:
            total = float(a_sz.sum())
            if math.isfinite(total) and total > 0:
                result = (np.sqrt(a_sp * a_ep), a_sz, total)
        snap_cache[k] = result
        return result

    def newest_in(lo_excl: int, hi_incl: int):
        """Index of the newest snapshot with available_ts in (lo_excl, hi_incl], or None."""
        k = int(np.searchsorted(snap_avail, hi_incl, side="right")) - 1
        if k < 0 or snap_avail[k] <= lo_excl:
            return None
        return k

    def share(snap, s: int, mb: float, w: float) -> float:
        mids, sizes, total = snap
        with np.errstate(divide="ignore", invalid="ignore"):
            x = s * np.log(mids / mb)
        inside = (x > 0) & (x <= BAND_MULT * w)
        if not inside.any():
            return 0.0
        return float(sizes[inside].sum()) / total

    # --- events ---
    weights = np.zeros(n)
    history: list[float] = []
    last_scored: dict[int, tuple[int, float]] = {}   # direction -> (time of b close, q)
    right_edge = opens + BAR_MS
    decision_bars = np.flatnonzero(right_edge % DECISION_MS == 0)
    min_f = RET_STEP * RET_COUNT

    for f in decision_bars:
        f = int(f)
        b = f + 1
        if b >= n or f < min_f:
            continue
        mb = mark[b]
        if not _valid_price(mb):
            continue
        window = mark[f - LOOKBACK_BARS + 1:f + 1]
        if not all(_valid_price(x) for x in window):
            continue
        if mb > window.max():
            s = 1
        elif mb < window.min():
            s = -1
        else:
            continue
        pts = mark[f - RET_STEP * RET_COUNT:f + 1:RET_STEP]   # M[f-672], ..., M[f-16], M[f]
        if len(pts) != RET_COUNT + 1 or not all(_valid_price(x) for x in pts):
            continue
        w = float(np.mean(np.abs(np.log(pts[1:] / pts[:-1]))))
        if not math.isfinite(w) or w == 0:
            continue
        a = int(closes_ts[f])
        k1 = newest_in(a - HOUR_MS, a)
        k0 = newest_in(a - 2 * HOUR_MS, a - HOUR_MS)
        if k1 is None or k0 is None:
            continue
        x1 = snapshot(k1)
        x0 = snapshot(k0)
        if x1 is None or x0 is None:
            continue
        g = max(0.0, share(x1, s, mb, w) - share(x0, s, mb, w))

        q = None
        if len(history) >= HIST_LEN:
            past = history[-HIST_LEN:]
            less = sum(1 for v in past if v < g)
            equal = sum(1 for v in past if v == g)
            q = (less + 0.5 * equal) / HIST_LEN
        history.append(g)
        if q is None:
            continue

        t_b = int(closes_ts[b])
        if arm == "guclu":
            take = q >= STRONG_Q
        elif arm == "orta":
            take = MID_Q < q < STRONG_Q
        else:
            prev = last_scored.get(s)
            take = (q < STRONG_Q and prev is not None
                    and t_b - prev[0] <= PLACEBO_WINDOW_MS and prev[1] >= STRONG_Q)
        last_scored[s] = (t_b, q)
        if not take:
            continue

        e = b + 1
        if e >= n or not _valid_price(mark[e]):
            continue
        stop = min(e + HOLD_ROWS, n)
        weights[e:stop] = WEIGHT * s

    out.loc[:, SYMBOL] = weights
    return out
