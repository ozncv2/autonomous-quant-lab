"""H-0016 v1: ETH-specific net taker selling in the Lido noon window, ETH short / BTC long.

Per UTC day and arm, A is the measurement start (12:00 for oglen_yuksek / oglen_dusuk,
14:00 for iki_saat_sonra). Over the six 15m bars opening in [A, A+90min):
    U_s = sum(quote_volume - 2 * taker_buy_quote_volume)
O_s is ctx.metric("oi_value") on the bar opening at A-15min (close = A).
D is the ETH quote_volume sum of the 96 bars opening in [A-24h, A).
    S = (U_ETH - max(0, U_BTC) * O_ETH / O_BTC) / D
M is the median of the last 31 valid, strictly positive prior S values of the same arm.
Decision at the close of the sixth measurement bar; one full wait bar (row k, opening
A+90min); targets ETH -0.25 / BTC +0.25 on rows k..k+79; row k+80 is zero.
Sigma: population std of the valid hypothetical pair returns G of the prior 28 calendar
days (e = A+105min, x = e+20h, closes of the bars that close exactly at e and x);
fewer than 20 valid G -> no trade. Entry requires sigma >= 0.0028 / 0.15.
"""

import math

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["metrics_5m"]
SYMBOLS = None

ETH = "ETHUSDT"
BTC = "BTCUSDT"
MINUTE = 60_000
HOUR = 3_600_000
DAY = 86_400_000
BAR = 15 * MINUTE

N_MEASURE = 6            # bars in [A, A+90min)
N_VOLUME = 96            # bars in [A-24h, A)
HISTORY = 31             # prior positive S values for the median
SIGMA_DAYS = 28          # prior calendar days for sigma
SIGMA_MIN_COUNT = 20     # minimum valid G values
SIGMA_MIN = 0.0028 / 0.15
HOLD_BARS = 80           # rows k..k+79 carry the target, k+80 is zero
LEG_WEIGHT = 0.25

# kurulum -> (A offset from UTC midnight in ms, class rule)
VARIANTS = {
    "oglen_yuksek": (12 * HOUR, "high"),
    "oglen_dusuk": (12 * HOUR, "low"),
    "iki_saat_sonra": (14 * HOUR, "high"),
}


def _pos_finite(x) -> bool:
    return x is not None and math.isfinite(x) and x > 0


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    kurulum = params["kurulum"]
    if kurulum not in VARIANTS:
        raise ValueError(f"Unknown kurulum: {kurulum}")
    a_offset, rule = VARIANTS[kurulum]

    symbols = list(ctx.symbols)
    for name in (ETH, BTC):
        if name not in symbols:
            raise ValueError(f"Required symbol missing from ctx.symbols: {name}")

    index = ctx.index
    n = len(index)
    weights = pd.DataFrame(0.0, index=index, columns=symbols)
    if n == 0:
        return weights
    ts = index.to_numpy(dtype="int64")
    pos_of = {int(t): i for i, t in enumerate(ts)}

    def col(frame, name):
        return frame[name].to_numpy(dtype="float64")

    close = {s: col(ctx.close, s) for s in (ETH, BTC)}
    qvol = {s: col(ctx.quote_volume, s) for s in (ETH, BTC)}
    tbq = {s: col(ctx.taker_buy_quote_volume, s) for s in (ETH, BTC)}
    oi_value = {s: col(ctx.metric("oi_value"), s) for s in (ETH, BTC)}

    def present(s, p):
        # A bar exists when the harness built it from 1m candles (close is not NaN).
        return not math.isnan(close[s][p])

    def close_ok(p):
        return _pos_finite(close[ETH][p]) and _pos_finite(close[BTC][p])

    def close_at(s, u):
        """Close of the 15m bar that closes exactly at u (opens at u - 15min), or None."""
        p = pos_of.get(u - BAR)
        if p is None:
            return None
        return close[s][p]

    def score(a):
        """S for measurement start a, or None if invalid."""
        start = pos_of.get(a)
        if start is None or start + N_MEASURE > n:
            return None
        u = {}
        for s in (ETH, BTC):
            total = 0.0
            for p in range(start, start + N_MEASURE):
                if int(ts[p]) != a + (p - start) * BAR or not present(s, p):
                    return None
                q = qvol[s][p]
                b = tbq[s][p]
                if not (math.isfinite(q) and q > 0):
                    return None
                if not (math.isfinite(b) and 0.0 <= b <= q):
                    return None
                total += q - 2.0 * b
            u[s] = total
        p_o = pos_of.get(a - BAR)
        if p_o is None:
            return None
        o_eth = oi_value[ETH][p_o]
        o_btc = oi_value[BTC][p_o]
        if not (_pos_finite(o_eth) and _pos_finite(o_btc)):
            return None
        first = pos_of.get(a - N_VOLUME * BAR)
        if first is None or first + N_VOLUME != start:
            return None
        d = 0.0
        for p in range(first, start):
            if int(ts[p]) != a - (start - p) * BAR or not present(ETH, p):
                return None
            q = qvol[ETH][p]
            if not (math.isfinite(q) and q >= 0):
                return None
            d += q
        if not d > 0:
            return None
        return (u[ETH] - max(0.0, u[BTC]) * o_eth / o_btc) / d

    def pair_return(day_start):
        """G for a hypothetical hold starting on day_start, or None if invalid."""
        e = day_start + a_offset + 105 * MINUTE
        x = e + 20 * HOUR
        values = (close_at(BTC, x), close_at(BTC, e), close_at(ETH, x), close_at(ETH, e))
        if not all(_pos_finite(v) for v in values):
            return None
        c_btc_x, c_btc_e, c_eth_x, c_eth_e = values
        return (c_btc_x / c_btc_e - 1.0) - (c_eth_x / c_eth_e - 1.0)

    first_day = int(ts[0]) // DAY * DAY
    last_day = int(ts[-1]) // DAY * DAY
    history: list[float] = []
    g_cache: dict[int, float | None] = {}
    out_eth = weights[ETH].to_numpy(copy=True)
    out_btc = weights[BTC].to_numpy(copy=True)

    for day in range(first_day, last_day + DAY, DAY):
        a = day + a_offset
        s_val = score(a)

        # Compare with the prior history first, then append today's positive S.
        signal = False
        if s_val is not None and len(history) >= HISTORY:
            m = float(np.median(history[-HISTORY:]))
            if rule == "high":
                signal = s_val > m
            else:
                signal = 0.0 < s_val <= m
        if s_val is not None and s_val > 0:
            history.append(s_val)
        if not signal:
            continue

        # Sigma from the prior 28 calendar days (current day excluded).
        g_values = []
        for back in range(1, SIGMA_DAYS + 1):
            d0 = day - back * DAY
            if d0 not in g_cache:
                g_cache[d0] = pair_return(d0)
            g = g_cache[d0]
            if g is not None:
                g_values.append(g)
        if len(g_values) < SIGMA_MIN_COUNT:
            continue
        sigma = float(np.std(np.asarray(g_values, dtype="float64"), ddof=0))
        if not sigma >= SIGMA_MIN:
            continue

        # Wait bar: the bar opening at A+90min (row k); its close must be valid.
        k = pos_of.get(a + N_MEASURE * BAR)
        if k is None or not close_ok(k):
            continue

        end = min(k + HOLD_BARS, n)  # rows k..k+79; row k+80 stays zero
        stop = end
        for j in range(k + 1, end):
            if int(ts[j]) - int(ts[j - 1]) > BAR or not close_ok(j):
                # Invalid close or gap: zero both targets at the first available close.
                f = j
                while f < end and not close_ok(f):
                    f += 1
                stop = f
                break
        out_eth[k:stop] = -LEG_WEIGHT
        out_btc[k:stop] = LEG_WEIGHT

    weights[ETH] = out_eth
    weights[BTC] = out_btc
    return weights
