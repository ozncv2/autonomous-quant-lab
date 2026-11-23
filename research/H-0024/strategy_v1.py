"""H-0024 v1: BTC hedge re-establishment on Binance after the Deribit daily settlement.

For every non-Friday UTC day and the arm's decision hour T, a score is frozen with data
known at T (the close of the bar labelled T-15m). If the score ranks in the arm's band of
the previous 60 non-Friday calendar slots (at least 48 valid), the signed target is written
on the rows labelled T .. T+225m (executed T+15m .. T+240m open) and zero otherwise.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext, on_bars


TIMEFRAME = "15m"
DATASETS = ["hb_liquidation@binance_perp_stable", "hb_open_interest@deribit_perp_stable"]
SYMBOLS = None

SYMBOL = "BTCUSDT"
LIQ_EXCHANGE = "binance_perp_stable"
OI_EXCHANGE = "deribit_perp_stable"
BUCKETS = (5.0, 6.0, 7.0)
MINUTE = 60_000
BAR = 15 * MINUTE
HOUR = 3_600_000
DAY = 86_400_000
SIZE = 0.50
HISTORY = 60
MIN_VALID = 48
HOLD_ROWS = 16
SESSION_MINUTES = 1440

# arm -> (decision hour UTC, score name, rank band)
ARMS = {
    "uzlasma08": (8, "x", "upper"),
    "orta08": (8, "x", "middle"),
    "sahte16": (16, "x", "upper"),
    "fiyat08": (8, "price", "upper"),
    "tasfiye08": (8, "liq", "upper"),
}


def _bucket_values(variant: pd.Series) -> pd.Series:
    """Map raw variant labels to numbers; robust to text or numeric storage."""
    mapping = {}
    for value in pd.unique(variant):
        try:
            mapping[value] = float(str(value).strip())
        except (TypeError, ValueError):
            mapping[value] = np.nan
    return variant.map(mapping).astype("float64")


def _eq(series: pd.Series, value: str) -> np.ndarray:
    """Exact label match; missing labels never match."""
    return (series == value).fillna(False).to_numpy(dtype=bool)


def _ceil_session(available: np.ndarray, end_offset: int) -> np.ndarray:
    """Window end e = smallest end_offset + k*DAY with available <= e (windows are (e-24h, e])."""
    return -((end_offset - available) // DAY) * DAY + end_offset


def _liquidation_sessions(ctx: StrategyContext, offset: int) -> pd.DataFrame:
    """Per decision time T: L, S and validity from Binance buckets 5-7 with T-24h < available_ts <= T."""
    rows = ctx.hyblock("hb_liquidation")
    rows = rows[_eq(rows["symbol"], SYMBOL) & _eq(rows["exchange"], LIQ_EXCHANGE)]
    bucket = _bucket_values(rows["variant"])
    keep = bucket.isin(BUCKETS).to_numpy()
    rows = rows[keep]
    bucket = bucket.to_numpy()[keep]
    if rows.empty:
        return pd.DataFrame(columns=["L", "S", "valid"], dtype="float64")
    available = rows["available_ts"].to_numpy(dtype="int64")
    long_raw = rows["long_liquidation"].to_numpy(dtype="float64")
    short_raw = rows["short_liquidation"].to_numpy(dtype="float64")
    frame = pd.DataFrame({
        "T": _ceil_session(available, offset),
        "b": bucket,
        "m": rows["ts"].to_numpy(dtype="int64") // MINUTE,
        "long": np.abs(np.nan_to_num(long_raw, nan=0.0)),
        "short": np.abs(np.nan_to_num(short_raw, nan=0.0)),
        "inf": np.isinf(long_raw) | np.isinf(short_raw),
    })
    per_bucket_rows = frame.groupby(["T", "b"]).size()
    per_bucket_minutes = frame.drop_duplicates(["T", "b", "m"]).groupby(["T", "b"]).size()
    bucket_ok = ((per_bucket_rows == per_bucket_minutes) & (per_bucket_minutes == SESSION_MINUTES))
    buckets_ok = bucket_ok[bucket_ok].groupby(level="T").size() == len(BUCKETS)
    totals = frame.groupby("T").agg(L=("long", "sum"), S=("short", "sum"), inf=("inf", "any"))
    complete = buckets_ok.reindex(totals.index, fill_value=False)
    totals["valid"] = complete & ~totals["inf"]
    return totals[["L", "S", "valid"]]


def _open_interest(ctx: StrategyContext, offset: int):
    """O per bar (last finite positive close known in the bar) and decision times with duplicate minutes."""
    rows = ctx.hyblock("hb_open_interest")
    rows = rows[_eq(rows["symbol"], SYMBOL) & _eq(rows["exchange"], OI_EXCHANGE)]
    rows = rows[_eq(rows["variant"].astype("string").str.strip().str.lower(), "none")]
    # Duplicate minute key inside a session's OI windows (T-24h-15m, T-15m] invalidates the session.
    window_end = _ceil_session(rows["available_ts"].to_numpy(dtype="int64"), offset - BAR)
    keys = pd.DataFrame({"T": window_end + BAR, "m": rows["ts"].to_numpy(dtype="int64") // MINUTE})
    dup_sessions = set(keys.loc[keys.duplicated(["T", "m"], keep=False), "T"].tolist())
    close = rows["close"].to_numpy(dtype="float64")
    good = rows[np.isfinite(close) & (close > 0)]
    order = np.lexsort((good["ts"].to_numpy(), good["available_ts"].to_numpy()))
    good = good.iloc[order]
    if good.empty:
        oi = pd.Series(np.nan, index=ctx.index)
    else:
        oi = on_bars(ctx, good, "close", "last")[SYMBOL]
    return oi.to_numpy(dtype="float64"), dup_sessions


def _rank(history: np.ndarray, current: float) -> float:
    return (np.sum(history < current) + 0.5 * np.sum(history == current)) / len(history)


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    arm = params["kol"]
    if arm not in ARMS:
        raise ValueError(f"Unknown kol: {arm}")
    hour, score_name, band = ARMS[arm]
    offset = hour * HOUR
    weights = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols))
    if SYMBOL not in ctx.symbols or len(ctx.index) == 0:
        return weights

    labels = ctx.index.to_numpy(dtype="int64")
    mark = ctx.mark_close[SYMBOL].to_numpy(dtype="float64")
    volume = ctx.quote_volume[SYMBOL].to_numpy(dtype="float64")
    trade_close = ctx.close[SYMBOL].to_numpy(dtype="float64")
    liq = _liquidation_sessions(ctx, offset)
    oi, oi_dup = _open_interest(ctx, offset)

    # Calendar: every non-Friday UTC day whose decision bar (label T) exists in the index.
    first_day = labels[0] // DAY * DAY
    last_day = labels[-1] // DAY * DAY
    days = np.arange(first_day, last_day + 1, DAY, dtype="int64")
    decisions = days + offset
    weekday = (days // DAY + 3) % 7  # 1970-01-01 was a Thursday (3); Friday is 4
    positions = np.searchsorted(labels, decisions)
    present = (positions < len(labels))
    present[present] = labels[positions[present]] == decisions[present]
    keep = (weekday != 4) & present
    decisions = decisions[keep]
    positions = positions[keep]

    n = len(decisions)
    valid = np.zeros(n, dtype=bool)
    score = np.zeros(n)
    direction = np.zeros(n)
    for i in range(n):
        T = int(decisions[i])
        pos = int(positions[i])
        if pos < 97 or T not in liq.index or not bool(liq.at[T, "valid"]) or T in oi_dup:
            continue
        P = mark[pos - 97:pos]          # bars labelled T-24h-15m .. T-15m -> P[0..96]
        vol = volume[pos - 96:pos]      # bars labelled T-24h .. T-15m
        O = oi[pos - 97:pos - 1]        # bars closing at u[0..95]
        if not (np.isfinite(P).all() and (P > 0).all()):
            continue
        if not (np.isfinite(vol).all() and (vol >= 0).all()):
            continue
        V = vol.sum()
        if not V > 0:
            continue
        if not (np.isfinite(O).all() and (O > 0).all()):
            continue
        L = float(liq.at[T, "L"])
        S = float(liq.at[T, "S"])
        valid[i] = True
        if score_name == "x":
            w = O / O[0]
            A = np.sum(w * (P[1:] - P[:-1])) / P[0]
            B = np.sum(w * (P[1:] / P[:-1] - 1.0))
            g = np.sign(A) * min(abs(A), abs(B)) if A * B > 0 else 0.0
            if g > 0:
                Q, side = S, -1.0
            elif g < 0:
                Q, side = L, 1.0
            else:
                Q, side = 0.0, 0.0
            score[i] = abs(g) * Q / V
            direction[i] = side
        elif score_name == "price":
            r = P[96] / P[0] - 1.0
            score[i] = abs(r)
            direction[i] = -np.sign(r)
        else:
            score[i] = abs(L - S) / V
            direction[i] = np.sign(L - S)

    column = list(ctx.symbols).index(SYMBOL)
    values = weights.to_numpy(copy=True)
    for i in range(HISTORY, n):
        if not valid[i] or score[i] == 0 or direction[i] == 0:
            continue
        past_valid = valid[i - HISTORY:i]
        if past_valid.sum() < MIN_VALID:
            continue
        p = _rank(score[i - HISTORY:i][past_valid], score[i])
        enter = p >= 0.75 if band == "upper" else (0.50 <= p < 0.75)
        if not enter:
            continue
        pos = int(positions[i])
        for k in range(pos, min(pos + HOLD_ROWS, len(labels))):
            c = trade_close[k]
            if not (np.isfinite(c) and c > 0):
                break
            values[k, column] = direction[i] * SIZE
    return pd.DataFrame(values, index=ctx.index, columns=list(ctx.symbols))
