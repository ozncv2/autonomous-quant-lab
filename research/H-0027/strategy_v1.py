import math
import numpy as np
import pandas as pd

from lab.harness.api import on_bars

TIMEFRAME = "4h"
DATASETS = [
    "hb_bid_ask_ratio@binance_spot",
    "hb_bid_ask_ratio@binance_perp_stable",
]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]

PROFILES = {
    "p01": {"mode": "hb_spot_perp_diff", "band": "depth_1", "L": 6},
    "p02": {"mode": "hb_spot_perp_diff", "band": "depth_1", "L": 12},
    "p03": {"mode": "hb_spot_perp_diff", "band": "depth_2", "L": 6},
    "p04": {"mode": "hb_spot_perp_diff", "band": "depth_2", "L": 12},
    "p05": {"mode": "diag_hb_spot_only", "band": "depth_1", "L": 6},
    "p06": {"mode": "diag_hb_neg_perp_only", "band": "depth_1", "L": 6},
    "p07": {"mode": "diag_no_hb_basis", "band": "none", "L": 6},
    "p08": {"mode": "diag_no_hb_return", "band": "none", "L": 6},
}

MIN_BAR_MINUTES = 120
RANK_WINDOW = 360
MIN_RANK_OBS = 180
VOL_WINDOW = 120
MIN_VOL_OBS = 60
TARGET_VOL = 0.12
VOL_FLOOR = 0.15
MAX_SYM_WEIGHT = 0.35
VOL_TRIM_MULT = 2.0
Q_HIGH = 0.80
Q_LOW = 0.20
Q_EXIT = 0.50
MAX_MISSING_HOLD = 2
ANNUALIZATION_FACTOR = math.sqrt(6.0 * 365.0)


def _extract_band_rows(rows: pd.DataFrame, active_symbols: list[str], band: str) -> pd.DataFrame:
    if rows.empty:
        return rows.iloc[0:0]
    band_mask = (rows["variant"] == band).to_numpy(dtype=bool, na_value=False)
    if not band_mask.any():
        return rows.iloc[0:0]
    sub = rows.loc[band_mask, ["symbol", "available_ts", "exchange", "bid_ask_ratio"]]
    sym_mask = sub["symbol"].isin(active_symbols).to_numpy(dtype=bool, na_value=False)
    if not sym_mask.any():
        return sub.iloc[0:0]
    sub = sub.loc[sym_mask]
    vals = pd.to_numeric(sub["bid_ask_ratio"], errors="coerce").to_numpy(dtype="float64", na_value=np.nan)
    fin_mask = np.isfinite(vals)
    if not fin_mask.any():
        return sub.iloc[0:0]
    filtered = sub.loc[fin_mask].copy()
    filtered["bid_ask_ratio"] = vals[fin_mask]
    return filtered


def _filter_exchange(rows: pd.DataFrame, exchange: str) -> pd.DataFrame:
    if rows.empty:
        return rows
    mask = (rows["exchange"] == exchange).to_numpy(dtype=bool, na_value=False)
    if not mask.any():
        return rows.iloc[0:0]
    return rows.loc[mask]


def _compute_log_returns(close_arr: np.ndarray) -> list[float]:
    n = len(close_arr)
    log_rets = [math.nan] * n
    for j in range(1, n):
        c0 = float(close_arr[j - 1])
        c1 = float(close_arr[j])
        if math.isfinite(c0) and math.isfinite(c1) and c0 > 0.0 and c1 > 0.0:
            log_rets[j] = math.log(c1 / c0)
    return log_rets


def _realized_ann_vol_4h(log_rets: list[float], k: int) -> float:
    start = 1 if k - VOL_WINDOW + 1 < 1 else k - VOL_WINDOW + 1
    rets = [r for r in log_rets[start : k + 1] if math.isfinite(r)]
    m = len(rets)
    if m < MIN_VOL_OBS:
        return math.nan
    mu = sum(rets) / m
    var = sum((r - mu) ** 2 for r in rets) / (m - 1)
    if not math.isfinite(var) or var <= 0.0:
        return math.nan
    return math.sqrt(var) * ANNUALIZATION_FACTOR


def _run_symbol(close_arr: np.ndarray, log_rets: list[float], x: list[float], smooth_len: int) -> list[float]:
    n = len(close_arr)
    min_smooth = (smooth_len + 1) // 2
    z = [math.nan] * n
    w = [0.0] * n
    pos = 0
    locked_mag = 0.0
    entry_vol = math.nan
    nan_streak = 0

    for k in range(n):
        ck = float(close_arr[k])
        if not math.isfinite(ck) or ck <= 0.0:
            pos = 0
            locked_mag = 0.0
            entry_vol = math.nan
            nan_streak = 0
            w[k] = 0.0
            continue

        xk = x[k]
        if not math.isfinite(xk):
            nan_streak += 1
            if pos != 0 and nan_streak > MAX_MISSING_HOLD:
                pos = 0
                locked_mag = 0.0
                entry_vol = math.nan
            elif pos != 0:
                vol_now = _realized_ann_vol_4h(log_rets, k)
                if math.isfinite(vol_now) and math.isfinite(entry_vol) and vol_now >= VOL_TRIM_MULT * entry_vol:
                    trimmed = min(locked_mag, TARGET_VOL / max(vol_now, VOL_FLOOR))
                    if trimmed < locked_mag:
                        locked_mag = trimmed
                        entry_vol = vol_now
            w[k] = pos * locked_mag
            continue

        nan_streak = 0
        s_start = 0 if k - smooth_len + 1 < 0 else k - smooth_len + 1
        smooth_vals = [v for v in x[s_start : k + 1] if math.isfinite(v)]
        if len(smooth_vals) >= min_smooth:
            z[k] = sum(smooth_vals) / len(smooth_vals)

        zk = z[k]
        if not math.isfinite(zk):
            pos = 0
            locked_mag = 0.0
            entry_vol = math.nan
            w[k] = 0.0
            continue

        r_start = 0 if k - RANK_WINDOW + 1 < 0 else k - RANK_WINDOW + 1
        rank_vals = [v for v in z[r_start : k + 1] if math.isfinite(v)]
        n_rank = len(rank_vals)
        if n_rank < MIN_RANK_OBS:
            pos = 0
            locked_mag = 0.0
            entry_vol = math.nan
            w[k] = 0.0
            continue

        less = 0
        equal = 0
        for v in rank_vals:
            if v < zk:
                less += 1
            elif v == zk:
                equal += 1
        u = (less + 0.5 * equal) / n_rank

        new_pos = pos
        if pos == 0:
            if u >= Q_HIGH:
                new_pos = 1
            elif u <= Q_LOW:
                new_pos = -1
        elif pos == 1:
            if u <= Q_LOW:
                new_pos = -1
            elif u < Q_EXIT:
                new_pos = 0
        elif pos == -1:
            if u >= Q_HIGH:
                new_pos = 1
            elif u > Q_EXIT:
                new_pos = 0

        if new_pos != pos:
            if new_pos == 0:
                locked_mag = 0.0
                entry_vol = math.nan
            else:
                vol_now = _realized_ann_vol_4h(log_rets, k)
                if math.isfinite(vol_now) and vol_now > 0.0:
                    locked_mag = min(MAX_SYM_WEIGHT, TARGET_VOL / max(vol_now, VOL_FLOOR))
                    entry_vol = vol_now
                else:
                    new_pos = 0
                    locked_mag = 0.0
                    entry_vol = math.nan
            pos = new_pos
        elif pos != 0:
            vol_now = _realized_ann_vol_4h(log_rets, k)
            if math.isfinite(vol_now) and math.isfinite(entry_vol) and vol_now >= VOL_TRIM_MULT * entry_vol:
                trimmed = min(locked_mag, TARGET_VOL / max(vol_now, VOL_FLOOR))
                if trimmed < locked_mag:
                    locked_mag = trimmed
                    entry_vol = vol_now

        w[k] = pos * locked_mag

    return w


def target_weights(ctx, params):
    profile = params["profile"]
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    cfg = PROFILES[profile]
    mode = cfg["mode"]
    band = cfg["band"]
    smooth_len = cfg["L"]

    active_symbols = [sym for sym in SYMBOLS if sym in ctx.symbols]
    n = len(ctx.index)
    if n == 0 or not active_symbols:
        return pd.DataFrame(index=ctx.index, columns=active_symbols, dtype="float64")

    r_spot_df = None
    c_spot_df = None
    r_perp_df = None
    c_perp_df = None

    if mode in {"hb_spot_perp_diff", "diag_hb_spot_only", "diag_hb_neg_perp_only"}:
        hb_rows = ctx.hyblock("hb_bid_ask_ratio")
        band_rows = _extract_band_rows(hb_rows, active_symbols, band)
        if mode in {"hb_spot_perp_diff", "diag_hb_spot_only"}:
            s_rows = _filter_exchange(band_rows, "binance_spot")
            r_spot_df = on_bars(ctx, s_rows, "bid_ask_ratio", "mean")
            c_spot_df = on_bars(ctx, s_rows, "bid_ask_ratio", "count")
        if mode in {"hb_spot_perp_diff", "diag_hb_neg_perp_only"}:
            p_rows = _filter_exchange(band_rows, "binance_perp_stable")
            r_perp_df = on_bars(ctx, p_rows, "bid_ask_ratio", "mean")
            c_perp_df = on_bars(ctx, p_rows, "bid_ask_ratio", "count")

    out = {}
    for sym in active_symbols:
        close_arr = ctx.close[sym].to_numpy(dtype="float64", na_value=np.nan)
        log_rets = _compute_log_returns(close_arr)
        x = [math.nan] * n

        if mode == "hb_spot_perp_diff":
            r_spot = r_spot_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            c_spot = c_spot_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            r_perp = r_perp_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            c_perp = c_perp_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            for k in range(n):
                rs = float(r_spot[k])
                rp = float(r_perp[k])
                cs = float(c_spot[k])
                cp = float(c_perp[k])
                if (
                    math.isfinite(rs)
                    and math.isfinite(rp)
                    and math.isfinite(cs)
                    and math.isfinite(cp)
                    and cs >= MIN_BAR_MINUTES
                    and cp >= MIN_BAR_MINUTES
                ):
                    x[k] = rs - rp
        elif mode == "diag_hb_spot_only":
            r_spot = r_spot_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            c_spot = c_spot_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            for k in range(n):
                rs = float(r_spot[k])
                cs = float(c_spot[k])
                if math.isfinite(rs) and math.isfinite(cs) and cs >= MIN_BAR_MINUTES:
                    x[k] = rs
        elif mode == "diag_hb_neg_perp_only":
            r_perp = r_perp_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            c_perp = c_perp_df[sym].to_numpy(dtype="float64", na_value=np.nan)
            for k in range(n):
                rp = float(r_perp[k])
                cp = float(c_perp[k])
                if math.isfinite(rp) and math.isfinite(cp) and cp >= MIN_BAR_MINUTES:
                    x[k] = -rp
        elif mode == "diag_no_hb_basis":
            mark_arr = ctx.mark_close[sym].to_numpy(dtype="float64", na_value=np.nan)
            for k in range(n):
                ck = float(close_arr[k])
                mk = float(mark_arr[k])
                if math.isfinite(ck) and math.isfinite(mk) and ck > 0.0 and mk > 0.0:
                    x[k] = (mk - ck) / mk
        elif mode == "diag_no_hb_return":
            x = log_rets

        out[sym] = _run_symbol(close_arr, log_rets, x, smooth_len)

    return pd.DataFrame(out, index=ctx.index, columns=active_symbols, dtype="float64")
