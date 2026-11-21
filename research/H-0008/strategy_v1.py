"""H-0008 v1: old 12h half-day move leaving the rolling 24h return -> buy old losers, sell old winners.

Every even UTC day boundary D (day number since epoch even) a plan is built at the close of the bar
labelled D-h. Both halves of the previous day (a=D-24h, a=D-12h) are scored on the same eligible set;
the half with the larger spread G is chosen. If G ranks high enough against the previous 63 valid
plans, the two old losers are held long (+0.10 each) and the two old winners short (-0.10 each) for
decision boundaries T <= u < T+15h with T=a+24h (+168h for plasebo192).
Boundary u maps to the bar with open label u-h; the harness executes row k at the open of bar k+1.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "1h"
DATASETS = []
SYMBOLS = None

H_MS = 3_600_000
DAY_MS = 86_400_000
MIN_ELIGIBLE = 16
HISTORY_LEN = 63
HOLD_HOURS = 15
LEG_WEIGHT = 0.10
LEVERAGE = 0.5

VARIANTS = {
    # name: (K threshold, extra delay in hours)
    "ana24": (48, 0),
    "genis24": (32, 0),
    "plasebo192": (48, 168),
}


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    varyant = params["varyant"]
    if varyant not in VARIANTS:
        raise ValueError(f"Unknown varyant: {varyant}")
    k_threshold, delay_hours = VARIANTS[varyant]

    cols = list(ctx.symbols)
    n_sym = len(cols)
    labels = np.asarray(ctx.index, dtype=np.int64)
    pos = {int(t): i for i, t in enumerate(labels)}

    close = ctx.close.reindex(index=ctx.index, columns=cols).astype(float).to_numpy()
    mark = ctx.mark_close.reindex(index=ctx.index, columns=cols).astype(float).to_numpy()
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(close) & np.isfinite(mark) & (close > 0) & (mark > 0)

    out = np.zeros((len(labels), n_sym), dtype=float)

    def row_of_boundary(u: int):
        """Row of the completed bar whose close is the price at boundary u (label u-h)."""
        return pos.get(int(u - H_MS))

    history: list[float] = []
    plans: list[tuple[int, list[int], list[int]]] = []

    for t in labels:
        D = int(t) + H_MS
        if D % DAY_MS != 0 or (D // DAY_MS) % 2 != 0:
            continue

        # Eligible set: both closes finite and positive at all 25 boundaries D-24h .. D.
        rows = [row_of_boundary(D - j * H_MS) for j in range(24, -1, -1)]
        if any(r is None for r in rows):
            continue  # a missing boundary bar leaves no symbol eligible -> invalid plan
        elig = ok[rows].all(axis=0)
        elig_idx = np.flatnonzero(elig)
        if len(elig_idx) < MIN_ELIGIBLE:
            continue  # invalid plan: history unchanged

        best = None
        for a in (D - 24 * H_MS, D - 12 * H_MS):  # early window first: ties keep it
            r0 = row_of_boundary(a)
            r1 = row_of_boundary(a + 12 * H_MS)
            scored = []
            for s in elig_idx:
                c = float(np.log(close[r1, s] / close[r0, s]))
                m = float(np.log(mark[r1, s] / mark[r0, s]))
                if np.sign(c) == np.sign(m) and np.sign(c) != 0:
                    x = float(np.sign(c)) * min(abs(c), abs(m))
                else:
                    x = 0.0
                scored.append((x, cols[s], int(s)))
            scored.sort(key=lambda e: (e[0], e[1]))
            low = scored[:2]
            up = scored[-2:]
            g = (up[0][0] + up[1][0]) / 2.0 - (low[0][0] + low[1][0]) / 2.0
            if best is None or g > best[0]:
                best = (g, a, [e[2] for e in low], [e[2] for e in up])

        g, a, legs_long, legs_short = best
        if len(history) >= HISTORY_LEN:
            past = history[-HISTORY_LEN:]
            k = sum(1 for v in past if v < g)
            if k >= k_threshold:
                T = a + 24 * H_MS + delay_hours * H_MS
                plans.append((T, legs_long, legs_short))
        history.append(g)

    for T, legs_long, legs_short in plans:
        legs = legs_long + legs_short
        # Decision boundaries u = T .. T+14h are active; u = T+15h is the zero (exit) target.
        for j in range(HOLD_HOURS):
            r = row_of_boundary(T + j * H_MS)
            if r is None or not ok[r, legs].all():
                break  # missing/invalid price on a leg: whole basket zero from here, event cancelled
            for s in legs_long:
                out[r, s] += LEG_WEIGHT
            for s in legs_short:
                out[r, s] -= LEG_WEIGHT

    weights = pd.DataFrame(out, index=ctx.index, columns=cols)
    assert not weights.isna().any().any()
    assert (weights.abs().sum(axis=1) <= LEVERAGE + 1e-9).all()
    return weights
