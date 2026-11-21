"""H-0015 v1: sale continuation after a 4h funding collection on ENA or TAO, hedged with BTC.

Events e in {04:00, 12:00, 20:00} UTC. For each candidate symbol s and event hour a
separate history of collection loads D = r1 * O / Q is kept. The class (high/low) is the
comparison of the current D with the median of the last 21 valid prior events of the same
symbol and hour. The day's symbol (even Unix day: ENAUSDT, odd: TAOUSDT) is traded short
against an equal BTCUSDT long after sell confirmation on the flow bar a, one full bar of
waiting, then four bars of target, then zero.
"""

import math

import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["funding", "metrics_5m"]
SYMBOLS = None

ENA = "ENAUSDT"
TAO = "TAOUSDT"
BTC = "BTCUSDT"
CANDIDATES = (ENA, TAO)
EVENT_HOURS = (4, 12, 20)
MINUTE = 60_000
HOUR = 3_600_000
DAY = 86_400_000
HISTORY = 21
LEG_WEIGHT = 0.25
VARIANTS = {
    "yüksek_tahsilat": ("high", 0),
    "düşük_tahsilat": ("low", 0),
    "ara_saat": ("high", 120 * MINUTE),
}


def _finite(x) -> bool:
    return x is not None and math.isfinite(x)


def _pos_finite(x) -> bool:
    return _finite(x) and x > 0


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    kurulum = params["kurulum"]
    if kurulum not in VARIANTS:
        raise ValueError(f"Unknown kurulum: {kurulum}")
    wanted_class, flow_offset = VARIANTS[kurulum]

    symbols = list(ctx.symbols)
    for name in (ENA, TAO, BTC):
        if name not in symbols:
            raise ValueError(f"Required symbol missing from ctx.symbols: {name}")

    index = ctx.index
    n = len(index)
    weights = pd.DataFrame(0.0, index=index, columns=symbols)
    if n == 0:
        return weights
    ts = index.to_numpy(dtype="int64")
    pos_of = {int(t): i for i, t in enumerate(ts)}
    period = int(ctx.period_ms)

    def col(frame, name):
        return frame[name].to_numpy(dtype="float64")

    close = {s: col(ctx.close, s) for s in (ENA, TAO, BTC)}
    volume = {s: col(ctx.volume, s) for s in (ENA, TAO, BTC)}
    qvol = {s: col(ctx.quote_volume, s) for s in (ENA, TAO)}
    tbv = {s: col(ctx.taker_buy_volume, s) for s in (ENA, TAO, BTC)}
    rate = {s: col(ctx.funding_rate, s) for s in (ENA, TAO)}
    interval = {s: col(ctx.funding_interval_hours, s) for s in (ENA, TAO, BTC)}
    oi_value = {s: col(ctx.metric("oi_value"), s) for s in (ENA, TAO)}

    def intervals_ok(s, p):
        return interval[s][p] == 4.0 and interval[BTC][p] == 8.0

    def bar_ok(s, p):
        # close and volume positive and finite for both legs
        return (_pos_finite(close[s][p]) and _pos_finite(volume[s][p])
                and _pos_finite(close[BTC][p]) and _pos_finite(volume[BTC][p]))

    def flow_ok(name, p):
        v = volume[name][p]
        b = tbv[name][p]
        return _pos_finite(v) and _finite(b) and 0.0 <= b <= v

    def sell_share(name, p):
        return 1.0 - 2.0 * tbv[name][p] / volume[name][p]

    history = {(s, h): [] for s in CANDIDATES for h in EVENT_HOURS}
    used_days = set()
    cols = {s: symbols.index(s) for s in symbols}
    values = weights.to_numpy(copy=True)

    first_day = int(ts[0]) // DAY
    last_day = int(ts[-1]) // DAY
    for day in range(first_day, last_day + 1):
        trade_symbol = ENA if day % 2 == 0 else TAO
        for hour in EVENT_HOURS:
            e = day * DAY + hour * HOUR
            pe = pos_of.get(e)
            if pe is None:
                continue  # event bar not (yet) closed in the data
            pm30 = pos_of.get(e - 30 * MINUTE)
            q_positions = [pos_of.get(e - k * MINUTE) for k in (75, 60, 45, 30)]

            # 1) class and history update for both candidates
            classes = {}
            r1_of = {}
            for s in CANDIDATES:
                valid = False
                D = math.nan
                if pm30 is not None and all(p is not None for p in q_positions):
                    r0 = rate[s][pm30]
                    r1 = rate[s][pe]
                    O = oi_value[s][pm30]
                    qs = [qvol[s][p] for p in q_positions]
                    valid = (intervals_ok(s, pm30) and intervals_ok(s, pe)
                             and _finite(r0) and _finite(r1) and r1 > 0 and r1 != r0
                             and _pos_finite(O) and all(_pos_finite(q) for q in qs))
                    if valid:
                        D = r1 * O / sum(qs)
                        valid = _finite(D)
                        r1_of[s] = r1
                hist = history[(s, hour)]
                cls = None
                if valid and len(hist) >= HISTORY:
                    median = sorted(hist[len(hist) - HISTORY:])[HISTORY // 2]
                    cls = "high" if D > median else "low"
                classes[s] = cls
                if valid:
                    hist.append(D)

            # 2) signal for the day's symbol and this variant
            if day in used_days:
                continue
            s = trade_symbol
            if classes[s] != wanted_class:
                continue
            a = e + flow_offset
            pa = pos_of.get(a)
            if pa is None:
                continue
            if not (flow_ok(s, pa) and flow_ok(BTC, pa)):
                continue  # required flow bar missing or invalid: skip opportunity
            s_trade = sell_share(s, pa)
            s_btc = sell_share(BTC, pa)
            if not (s_trade > max(0.0, s_btc)):
                continue
            used_days.add(day)  # class and confirmation co-occurred

            # 3) entry decision at the close of the bar opening a+15
            p0 = pa + 1
            if p0 >= n or ts[p0] != a + period:
                continue
            r1 = r1_of[s]
            cancelled = False
            for p in range(pe, p0 + 1):
                if not (rate[s][p] == r1 and intervals_ok(s, p)):
                    cancelled = True
                    break
            if cancelled or not (bar_ok(s, pa) and bar_ok(s, p0)):
                continue

            # 4) hold targets on rows a+15 .. a+60, row a+75 stays zero
            values[p0, cols[s]] = -LEG_WEIGHT
            values[p0, cols[BTC]] = LEG_WEIGHT
            for k in range(1, 4):
                p = p0 + k
                if p >= n:
                    break
                if not (bar_ok(s, p) and intervals_ok(s, p)):
                    break  # exit at this close; rest of day flat (day already used)
                values[p, cols[s]] = -LEG_WEIGHT
                values[p, cols[BTC]] = LEG_WEIGHT

    return pd.DataFrame(values, index=index, columns=symbols)
