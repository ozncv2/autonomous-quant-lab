"""H-0025 v1: BTC positions returning to their estimated entry cost during the
four-hour move into the 12:00 UTC bar; trade against the move for eight hours.

Timing (15m bars, index = bar open, T[k] = close of bar k):
- a = the bar opening at 12:00 UTC each day. P0 = C[a-16], P1 = C[a].
- Snapshot: newest ts among BTC binance_perp_stable all_leverage_all_positions
  rows with available_ts <= T[a-16]; skipped if T[a-16] - available_ts >= 1h.
- Mark closes used: every bar close in (snapshot ts, T[a]].
- Decision at the close of a; row a target is 0; rows a+1..a+32 carry
  -0.50*d; row a+33 is 0 (harness executes each row at the next open).
"""

import math

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext


TIMEFRAME = "15m"
DATASETS = ["hb_liquidation_levels@binance_perp_stable"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
EXCHANGE = "binance_perp_stable"
VARIANT = "all_leverage_all_positions"
BAR = 900_000
HOUR = 3_600_000
DAY = 86_400_000
WEEK = 7 * DAY
A_OPEN = 12 * HOUR       # open of bar a within the UTC day
LAG_P0 = 16              # P0 = C[a-16]
LAG_H0 = 31              # h uses closes a-31..a-16
N_VOL = 96               # quote-volume bars a-95..a
N_HIST = 60
N_NEAR = 19
HOLD_ROWS = 32
WEIGHT = 0.50
TOP = 15.5
MID = 10.5
ARMS = ("guclu", "orta", "ters_kume", "fiyat")


def _str_eq(series: pd.Series, value: str) -> np.ndarray:
    return series.astype("string").eq(value).fillna(False).to_numpy(dtype=bool)


def _levels(ctx: StrategyContext):
    """BTC rows of the named exchange/variant as numpy arrays, plus lookup helpers."""
    rows = ctx.hyblock("hb_liquidation_levels")
    if rows.empty:
        return None
    keep = (_str_eq(rows["symbol"], SYMBOL) & _str_eq(rows["exchange"], EXCHANGE)
            & _str_eq(rows["variant"], VARIANT))
    if not keep.any():
        return None
    sub = rows.iloc[np.flatnonzero(keep)]
    ts = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    avail = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    ok = np.isfinite(ts) & np.isfinite(avail)
    if not ok.any():
        return None
    idx = np.flatnonzero(ok)
    sub = sub.iloc[idx]
    ts, avail = ts[idx], avail[idx]
    created = pd.to_numeric(sub["creation_ts"], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    price = pd.to_numeric(sub["price"], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    size = pd.to_numeric(sub["size"], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    side = np.zeros(len(sub), dtype="int8")
    side[_str_eq(sub["side"], "long")] = 1
    side[_str_eq(sub["side"], "short")] = -1
    # Arrays ordered by ts (to fetch one snapshot) ...
    by_ts = np.argsort(ts, kind="stable")
    # ... and the running max of ts in available_ts order (newest ts known by a time).
    by_av = np.argsort(avail, kind="stable")
    return {
        "ts": ts[by_ts], "avail": avail[by_ts], "created": created[by_ts],
        "price": price[by_ts], "size": size[by_ts], "side": side[by_ts],
        "av_sorted": avail[by_av], "ts_cummax": np.maximum.accumulate(ts[by_av]),
    }


def _snapshot(lv, t16: float):
    """Rows of the newest snapshot with available_ts <= t16, or None if skipped."""
    if lv is None:
        return None
    k = int(np.searchsorted(lv["av_sorted"], t16, side="right"))
    if k == 0:
        return None
    ts_sel = float(lv["ts_cummax"][k - 1])
    lo = int(np.searchsorted(lv["ts"], ts_sel, side="left"))
    hi = int(np.searchsorted(lv["ts"], ts_sel, side="right"))
    sel = np.arange(lo, hi)
    sel = sel[lv["avail"][sel] <= t16]
    if len(sel) == 0:
        return None
    if t16 - float(lv["avail"][sel].max()) >= HOUR:
        return None
    return ts_sel, sel


def _measure(lv, consumed, times, closes_t, opn, close, mark, qv, p):
    """Return (d, |r|, A, Y, crossing keys) for decision bar p, or None if the day is skipped."""
    if p - (N_VOL - 1) < 0 or p - LAG_H0 < 0:
        return None
    p0, p1 = close[p - LAG_P0], close[p]
    hc = close[p - LAG_H0:p - LAG_P0 + 1]          # C[a-31] .. C[a-16]
    if not (np.isfinite(hc).all() and (hc > 0).all() and math.isfinite(p1) and p1 > 0):
        return None
    vols = qv[p - (N_VOL - 1):p + 1]
    if not (np.isfinite(vols).all() and (vols >= 0).all()):
        return None
    v_sum = float(vols.sum())
    if not (math.isfinite(v_sum) and v_sum > 0):
        return None
    r = math.log(p1 / p0)
    if not math.isfinite(r) or r == 0:
        return None
    d = 1.0 if r > 0 else -1.0
    t16 = float(closes_t[p - LAG_P0])
    t31 = float(closes_t[p - LAG_H0])
    snap = _snapshot(lv, t16)
    if snap is None:
        return None
    ts_sel, sel = snap
    # Mark closes after the snapshot ts up to and including T[a].
    j0 = int(np.searchsorted(closes_t, ts_sel, side="right"))
    if j0 > p:
        return None
    marks = mark[j0:p + 1]
    if not (np.isfinite(marks).all() and (marks > 0).all()):
        return None
    m_min, m_max = float(marks.min()), float(marks.max())
    created = lv["created"][sel]
    price = lv["price"][sel]
    size = lv["size"][sel]
    side = lv["side"][sel]
    with np.errstate(invalid="ignore"):
        ok = (np.isfinite(created) & (created >= t16 - WEEK) & (created <= t31)
              & (side != 0) & np.isfinite(price) & (price > 0) & np.isfinite(size) & (size > 0))
        ok &= ~(((side == 1) & (m_min <= price)) | ((side == -1) & (m_max >= price)))
    keys = []
    b_sum = 0.0
    k_sum = 0.0
    if ok.any():
        created, size, side = created[ok], size[ok], side[ok]
        e_bar = ((np.floor(created / BAR) * BAR - float(times[0])) / BAR).astype("int64")
        if (e_bar < 0).any() or (e_bar > p).any():
            return None
        e_price = opn[e_bar]
        if not (np.isfinite(e_price).all() and (e_price > 0).all()):
            return None
        cross = (d * (e_price - p0) > 0) & (d * (p1 - e_price) >= 0)
        groups = {}
        for c_ts, sz, sd, e in zip(created[cross], size[cross], side[cross], e_price[cross]):
            key = (int(sd), int(c_ts))
            if key in groups:
                if sz > groups[key][0]:
                    groups[key] = (float(sz), float(e))
            else:
                groups[key] = (float(sz), float(e))
        for key, (sz, e) in groups.items():
            keys.append(key)
            if key in consumed:
                continue
            h = float((d * (hc - e) < 0).sum()) / float(len(hc))
            if key[0] == int(d):
                b_sum += sz * h
            else:
                k_sum += sz * h
    a_val = max(b_sum - k_sum, 0.0) / v_sum
    y_val = max(k_sum - b_sum, 0.0) / v_sum
    if not (math.isfinite(a_val) and math.isfinite(y_val)):
        return None
    return d, abs(r), a_val, y_val, keys


def _rank(values: np.ndarray, x: float) -> float:
    return 1.0 + float((values < x).sum()) + 0.5 * float((values == x).sum())


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kol: {arm}")
    if SYMBOL not in ctx.symbols:
        raise ValueError(f"{SYMBOL} is required in ctx.symbols")
    out = pd.DataFrame(0.0, index=ctx.index, columns=[SYMBOL], dtype="float64")
    n = len(ctx.index)
    if n == 0:
        return out
    times = ctx.index.to_numpy(dtype="int64")
    closes_t = ctx.bar_close_ts.to_numpy(dtype="int64")
    opn = ctx.open[SYMBOL].to_numpy(dtype="float64")
    close = ctx.close[SYMBOL].to_numpy(dtype="float64")
    mark = ctx.mark_close[SYMBOL].to_numpy(dtype="float64")
    qv = ctx.quote_volume[SYMBOL].to_numpy(dtype="float64")
    with np.errstate(invalid="ignore"):
        bar_ok = np.isfinite(close) & (close > 0) & np.isfinite(mark) & (mark > 0)
    lv = _levels(ctx)
    weights = np.zeros(n, dtype="float64")

    hist_d, hist_r, hist_a, hist_y = [], [], [], []
    counters = {}
    consumed = set()
    for p in np.flatnonzero(times % DAY == A_OPEN):
        p = int(p)
        measured = _measure(lv, consumed, times, closes_t, opn, close, mark, qv, p)
        if measured is None:
            continue
        d, abs_r, a_val, y_val, keys = measured
        direction = 0.0
        same = [i for i in range(len(hist_d)) if hist_d[i] == d]
        if len(same) >= N_HIST:
            last = np.asarray(same[len(same) - N_HIST:], dtype="int64")
            past_r = np.asarray(hist_r, dtype="float64")[last]
            # Nearest |r|; equal distance -> more recent day first.
            recent_first = last[::-1]
            dist = np.abs(np.asarray(hist_r, dtype="float64")[recent_first] - abs_r)
            near = recent_first[np.argsort(dist, kind="stable")[:N_NEAR]]
            r_a = _rank(np.asarray(hist_a, dtype="float64")[near], a_val)
            r_y = _rank(np.asarray(hist_y, dtype="float64")[near], y_val)
            group = (d, abs_r > float(np.median(past_r)))
            count = counters.get(group, 0)
            if count % 5 == 0:
                hit = arm == "fiyat"
            elif arm == "guclu":
                hit = r_a > TOP
            elif arm == "orta":
                hit = MID < r_a <= TOP
            elif arm == "ters_kume":
                hit = r_y > TOP
            else:
                hit = False
            if hit:
                direction = -d
            counters[group] = count + 1
        hist_d.append(d)
        hist_r.append(abs_r)
        hist_a.append(a_val)
        hist_y.append(y_val)
        consumed.update(keys)
        if direction == 0.0:
            continue
        for j in range(p + 1, min(p + 1 + HOLD_ROWS, n)):
            if not bar_ok[j]:
                break
            weights[j] = WEIGHT * direction
    out[SYMBOL] = weights
    return out
