"""H-0011 v1: fade the 07:00-08:00 UTC BTCUSDT mark return after the Friday 08:00 option expiry.

All times are bar close times t = ctx.bar_close_ts (bar open + 5 min), UTC.
Decision at the 08:05 close of the trade day (row opened 08:00); the same weight
is held on the rows closing 08:05 ... 09:55 (opens 08:00 ... 09:50); the row
closing 10:00 and everything else is 0. The harness executes at the next open.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "5m"
DATASETS: list[str] = []
SYMBOLS = None

SYMBOL = "BTCUSDT"
MINUTE_MS = 60_000
DAY_MS = 86_400_000
STEP_MS = 5 * MINUTE_MS
DECISION_CLOSE_MS = 8 * 60 * MINUTE_MS + 5 * MINUTE_MS      # 08:05 close, time of day
WINDOW_START_CLOSE_MS = 7 * 60 * MINUTE_MS                  # 07:00 close
MARK_END_CLOSE_MS = 8 * 60 * MINUTE_MS                      # 08:00 close
LAST_HOLD_CLOSE_MS = 9 * 60 * MINUTE_MS + 55 * MINUTE_MS    # 09:55 close

# Python weekday: Monday = 0 ... Thursday = 3, Friday = 4
VARIANTS = {
    "cuma_vade": {"weekday": 4, "friday_offset_days": 0, "monthly_k": True},
    "cuma_tek_katsayi": {"weekday": 4, "friday_offset_days": 0, "monthly_k": False},
    "persembe_kontrol": {"weekday": 3, "friday_offset_days": 1, "monthly_k": True},
}


def _valid(value: float) -> bool:
    return bool(np.isfinite(value) and value > 0.0)


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    takvim = params["takvim"]
    if takvim not in VARIANTS:
        raise ValueError(f"Unknown takvim: {takvim}")
    variant = VARIANTS[takvim]

    weights = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    if SYMBOL not in ctx.symbols or len(ctx.index) == 0:
        return weights

    close_ts = ctx.bar_close_ts.to_numpy(dtype="int64")
    position = {int(ts): i for i, ts in enumerate(close_ts)}
    mark = ctx.mark_close[SYMBOL].to_numpy(dtype="float64")
    trade = ctx.close[SYMBOL].to_numpy(dtype="float64")
    out = np.zeros(len(close_ts), dtype="float64")

    close_dt = pd.to_datetime(close_ts, unit="ms", utc=True)
    time_of_day = close_ts % DAY_MS
    decision_rows = np.flatnonzero((time_of_day == DECISION_CLOSE_MS)
                                   & (close_dt.weekday == variant["weekday"]))

    for i in decision_rows:
        day_start = int(close_ts[i]) - DECISION_CLOSE_MS

        # 14 closes 07:00 ... 08:05 must exist at 5-minute spacing (all at or before this close).
        mark_rows = []
        complete = True
        for t in range(day_start + WINDOW_START_CLOSE_MS, day_start + MARK_END_CLOSE_MS + 1, STEP_MS):
            j = position.get(t)
            if j is None or not _valid(mark[j]):
                complete = False
                break
            mark_rows.append(j)
        if not complete or len(mark_rows) != 13 or not _valid(trade[i]):
            continue

        r = float(np.log(mark[mark_rows[-1]] / mark[mark_rows[0]]))
        if not np.isfinite(r) or r == 0.0:
            continue

        # Reference Friday F; last Friday of the month if F and F+7 days fall in different months.
        friday = pd.Timestamp(day_start, unit="ms", tz="UTC") + pd.Timedelta(days=variant["friday_offset_days"])
        next_friday = friday + pd.Timedelta(days=7)
        last_friday = (friday.year, friday.month) != (next_friday.year, next_friday.month)
        k = 2.0 if (variant["monthly_k"] and last_friday) else 1.0

        w = -np.sign(r) * min(0.60, max(0.10, 0.25 * k * abs(r) / 0.01))

        # Hold on closes 08:05 ... 09:55. A missing expected row or an invalid trade close
        # ends the position for the day (all later rows stay 0, no re-entry).
        for t in range(day_start + DECISION_CLOSE_MS, day_start + LAST_HOLD_CLOSE_MS + 1, STEP_MS):
            j = position.get(t)
            if j is None or not _valid(trade[j]):
                break
            out[j] = w

    weights[SYMBOL] = out
    return weights
