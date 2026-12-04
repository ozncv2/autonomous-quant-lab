import itertools
import math
import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_float_dtype, is_integer_dtype

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
EXTRA_TIMEFRAMES = []
LEVERAGE = 1.0
DATASETS = [
    "hb_top_trader_accounts",
    "hb_global_accounts",
    "hb_whale_retail_delta",
    "metrics_5m",
]
DEFAULT_PARAMS = {"profile": "p01"}

BAR_MS = 3600000
BLOCK_MS = 28800000
BUCKET_5M_MS = 300000
BASE_RAW_START_MS = 1703289600000
BASE_MEAN_START_MS = 1704585600000
BASE_ACTIVE_START_MS = 1712707200000
W_90 = 270
MIN_VALID_90 = 135
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
SYM_CAP = 0.175
TRIM_MULT = 1.50
CANON_ORDER = [
    "binance_perp_coin",
    "okx_perp_coin",
    "bybit_perp_coin",
    "binance_perp_stable",
]
COIN_SET = {
    "binance_perp_coin",
    "okx_perp_coin",
    "bybit_perp_coin",
}
MIN_PRINTS = {
    "binance_perp_coin": 24,
    "binance_perp_stable": 24,
    "okx_perp_coin": 2,
    "bybit_perp_coin": 2,
}
MIN_COMMON_H = {
    "binance_perp_coin": 4,
    "binance_perp_stable": 4,
    "okx_perp_coin": 2,
}

PROFILES = {
    "p01": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p02": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 15, "H_pos": 15, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p03": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 6, "H_pos": 6, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p04": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 1, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p05": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 15, "H_pos": 15, "delay": 1, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p06": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 6, "H_pos": 6, "delay": 1, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p07": {"mode": "native_m5m_pct_gap", "venues": ["native_m5m"], "min_v": 1, "req_coin": False, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p08": {"mode": "native_m5m_pct_gap", "venues": ["native_m5m"], "min_v": 1, "req_coin": False, "H": 15, "H_pos": 15, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p09": {"mode": "native_m5m_pct_gap", "venues": ["native_m5m"], "min_v": 1, "req_coin": False, "H": 6, "H_pos": 6, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p10": {"mode": "price_trend", "venues": ["klines_1m"], "min_v": 1, "req_coin": False, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": False, "leg": "both"},
    "p11": {"mode": "price_trend", "venues": ["klines_1m"], "min_v": 1, "req_coin": False, "H": 15, "H_pos": 15, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": False, "leg": "both"},
    "p12": {"mode": "price_trend", "venues": ["klines_1m"], "min_v": 1, "req_coin": False, "H": 6, "H_pos": 6, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": False, "leg": "both"},
    "p13": {"mode": "top_acct_only", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p14": {"mode": "neg_global_only", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p15": {"mode": "log_odds_acct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p16": {"mode": "disp_eq_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p17": {"mode": "h0034_wrd", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p18": {"mode": "h0034_wrd", "venues": ["binance_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p19": {"mode": "ret_orth_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p20": {"mode": "q_aligned_trend_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 4, "delay": 0, "shift_h": 0, "z_in": 0.20, "z_out": 0.05, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p21": {"mode": "native_m5m_neg_glob", "venues": ["native_m5m"], "min_v": 1, "req_coin": False, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p22": {"mode": "neg_global_only", "venues": ["binance_perp_coin", "okx_perp_coin", "bybit_perp_coin"], "min_v": 2, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p23": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": -1.0, "use_med_center": True, "leg": "both"},
    "p24": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p25": {"mode": "acct_pct_gap", "venues": ["okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p26": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 2, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p27": {"mode": "acct_pct_gap", "venues": ["binance_perp_stable"], "min_v": 1, "req_coin": False, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p28": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 4, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "both"},
    "p29": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "long_only"},
    "p30": {"mode": "acct_pct_gap", "venues": ["binance_perp_coin", "okx_perp_coin"], "min_v": 1, "req_coin": True, "H": 9, "H_pos": 9, "delay": 0, "shift_h": 0, "z_in": 1.00, "z_out": 0.25, "sign": 1.0, "use_med_center": True, "leg": "short_only"},
}


def _index_to_int64_ms(idx):
    if is_integer_dtype(idx.dtype) and not is_bool_dtype(idx.dtype):
        return idx.to_numpy(dtype=np.int64)
    dt = pd.DatetimeIndex(idx)
    if dt.tz is not None:
        dt = dt.tz_convert("UTC").tz_localize(None)
    return dt.to_numpy(dtype="datetime64[ms]").astype(np.int64)


def _map_str_codes(series, allowed_map):
    codes, uniques = pd.factorize(series, sort=False)
    u_arr = np.full(len(uniques), -1, dtype=np.int64)
    for i, val in enumerate(uniques):
        if pd.isna(val):
            continue
        s = str(val).strip()
        if s in allowed_map:
            u_arr[i] = allowed_map[s]
    out = np.full(len(codes), -1, dtype=np.int64)
    valid = codes >= 0
    if bool(np.any(valid)):
        out[valid] = u_arr[codes[valid]]
    return out


def _parse_int64_ts(series):
    if is_integer_dtype(series.dtype) and not is_bool_dtype(series.dtype):
        nn = series.notna().to_numpy(dtype=bool)
        if bool(np.all(nn)):
            return series.to_numpy(dtype=np.int64), nn
        out = np.zeros(len(series), dtype=np.int64)
        vals = series.to_numpy(dtype=np.float64, na_value=np.nan)
        out[nn] = vals[nn].astype(np.int64)
        return out, nn
    num = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64)
    ok = np.isfinite(num)
    out = np.zeros(len(num), dtype=np.int64)
    out[ok] = num[ok].astype(np.int64)
    return out, ok


def _to_float64_with_nn(series):
    nn = series.notna().to_numpy(dtype=bool)
    if (is_float_dtype(series.dtype) or is_integer_dtype(series.dtype)) and not is_bool_dtype(series.dtype):
        arr = series.to_numpy(dtype=np.float64, na_value=np.nan)
    else:
        arr = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64)
    return arr, nn


def _sort_3key_idx(k1, k2, k3):
    n = len(k1)
    if n <= 1:
        return None
    lt1 = k1[:-1] < k1[1:]
    eq1 = k1[:-1] == k1[1:]
    lt2 = k2[:-1] < k2[1:]
    eq2 = k2[:-1] == k2[1:]
    le3 = k3[:-1] <= k3[1:]
    if bool(np.all(lt1 | (eq1 & (lt2 | (eq2 & le3))))):
        return None
    return np.lexsort((k3, k2, k1))


def _make_ema_kernel(h_span):
    l_k = 3 * h_span + 1
    w = np.power(2.0, -np.arange(l_k, dtype=np.float64) / float(h_span))
    w_tot = float(np.sum(w))
    return w, w_tot


def _ema_clip_free_kernel(x, w, w_tot, block_close_ms, mask_before_ms):
    n = len(x)
    if n == 0:
        return np.empty(0, dtype=np.float64)
    fin = np.isfinite(x)
    x_z = np.where(fin, x, 0.0)
    num = np.convolve(x_z, w, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:n]
    valid = fin & (den >= 0.50 * w_tot) & (block_close_ms >= mask_before_ms)
    out = np.full(n, np.nan, dtype=np.float64)
    out[valid] = num[valid] / den[valid]
    return out


def _mad_safe_scale(arr):
    med_raw = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med_raw)))
    sd = float(np.std(arr, ddof=1))
    return max(1.4826 * mad, 0.5 * sd), med_raw, sd


def _compute_comp_frozen(blk_mean, intra_flat, eval_c):
    lo = max(0, eval_c - 3)
    sl_m = blk_mean[lo : eval_c + 1]
    fin_pos = np.flatnonzero(np.isfinite(sl_m))
    if len(fin_pos) >= 3 and float(np.ptp(sl_m[fin_pos])) <= 1e-12:
        return True
    if intra_flat is not None and len(fin_pos) >= 2:
        sl_if = intra_flat[lo : eval_c + 1]
        if bool(sl_if[fin_pos[-1]]) and bool(sl_if[fin_pos[-2]]):
            return True
    return False


def _is_price_flat_24h(px_1h_sym, h_i):
    if h_i < 23:
        return False
    win = px_1h_sym[h_i - 23 : h_i + 1]
    fin = win[np.isfinite(win) & (win > 0.0)]
    if len(fin) < 2:
        return True
    med_p = float(np.median(fin))
    if med_p <= 1e-30:
        return True
    ptp_p = float(np.ptp(fin))
    return ptp_p <= 1e-12 * med_p


def _align_hb_rows(
    df,
    needed_venues,
    bar_close_ms,
    bar_b_idx,
    block_start_ms,
    block_has_close,
    cid_min,
    n_blks,
    shift_ms,
):
    if df is None or len(df) == 0 or len(bar_close_ms) == 0:
        return None
    for c in ("symbol", "exchange", "variant", "ts", "available_ts"):
        if c not in df.columns:
            return None

    ex_map = {ex: i for i, ex in enumerate(needed_venues)}
    ex_c = _map_str_codes(df["exchange"], ex_map)
    idx = np.flatnonzero(ex_c >= 0)
    if len(idx) == 0:
        return None
    ex_c = ex_c[idx]

    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    sym_c = _map_str_codes(df["symbol"].iloc[idx], sym_map)
    var_c = _map_str_codes(df["variant"].iloc[idx], {"native": 0})
    p_sv = np.flatnonzero((sym_c >= 0) & (var_c == 0))
    if len(p_sv) == 0:
        return None
    idx = idx[p_sv]
    sym_c = sym_c[p_sv]
    ex_c = ex_c[p_sv]

    ts_arr, ts_ok = _parse_int64_ts(df["ts"].iloc[idx])
    av_arr, av_ok = _parse_int64_ts(df["available_ts"].iloc[idx])
    max_close_ms = int(bar_close_ms[-1])
    p_t = np.flatnonzero(ts_ok & av_ok & (av_arr > 0) & (av_arr <= max_close_ms))
    if len(p_t) == 0:
        return None
    idx = idx[p_t]
    sym_c = sym_c[p_t]
    ex_c = ex_c[p_t]
    ts_arr = ts_arr[p_t]
    av_arr = av_arr[p_t]

    row_cid = (av_arr - shift_ms - 1) // BLOCK_MS + 1
    b_idx = row_cid - cid_min
    in_blk = (b_idx >= 0) & (b_idx < n_blks)
    b_idx_safe = np.where(in_blk, b_idx, 0)
    pos = np.searchsorted(bar_close_ms, av_arr, side="left")
    n_bars = len(bar_close_ms)
    pos_safe = np.minimum(pos, n_bars - 1)
    same_blk = (
        in_blk
        & (pos < n_bars)
        & block_has_close[b_idx_safe]
        & (bar_b_idx[pos_safe] == b_idx_safe)
    )
    h_val = (bar_close_ms[pos_safe] - block_start_ms[b_idx_safe]) // BAR_MS - 1
    p_a = np.flatnonzero(same_blk & (h_val >= 0) & (h_val < 8))
    if len(p_a) == 0:
        return None
    idx = idx[p_a]
    sym_c = sym_c[p_a]
    ex_c = ex_c[p_a]
    ts_arr = ts_arr[p_a]
    av_arr = av_arr[p_a]
    b_idx = b_idx[p_a].astype(np.int64)
    h_val = h_val[p_a].astype(np.int64)
    key_u = (sym_c * len(needed_venues) + ex_c).astype(np.int64)
    return idx, key_u, b_idx, h_val, ts_arr, av_arr


def _ingest_hb_ratio(
    df,
    needed_venues,
    value_kind,
    bar_close_ms,
    bar_b_idx,
    block_start_ms,
    block_close_ms,
    block_has_close,
    cid_min,
    n_blks,
    shift_ms,
    raw_start_ms,
):
    n_sym = len(SYMBOLS)
    n_ex = len(needed_venues)
    x_blk = np.full((n_sym, n_ex, n_blks), np.nan, dtype=np.float64)
    x_1h = np.full((n_sym, n_ex, n_blks, 8), np.nan, dtype=np.float64)
    intra_flat = np.zeros((n_sym, n_ex, n_blks), dtype=bool)
    if df is None or len(df) == 0:
        return x_blk, x_1h, intra_flat
    for c in ("long_pct", "short_pct", "ls_ratio"):
        if c not in df.columns:
            return x_blk, x_1h, intra_flat
    aligned = _align_hb_rows(
        df,
        needed_venues,
        bar_close_ms,
        bar_b_idx,
        block_start_ms,
        block_has_close,
        cid_min,
        n_blks,
        shift_ms,
    )
    if aligned is None:
        return x_blk, x_1h, intra_flat
    idx, key_u, b_idx, h_val, ts_arr, av_arr = aligned

    lp, nn_lp = _to_float64_with_nn(df["long_pct"].iloc[idx])
    sp, nn_sp = _to_float64_with_nn(df["short_pct"].iloc[idx])
    lsr, nn_lsr = _to_float64_with_nn(df["ls_ratio"].iloc[idx])

    bad_lp = nn_lp & (~np.isfinite(lp) | (lp < 0.0) | (lp > 100.5))
    bad_sp = nn_sp & (~np.isfinite(sp) | (sp < 0.0) | (sp > 100.5))
    bad_lsr = nn_lsr & (~np.isfinite(lsr) | (lsr < 0.0))
    row_corrupt = bad_lp | bad_sp | bad_lsr

    n_kb = n_sym * n_ex * n_blks
    kb_pre = key_u * n_blks + b_idx
    corrupt_8h = np.bincount(kb_pre[row_corrupt], minlength=n_kb)

    order = _sort_3key_idx(key_u, av_arr, ts_arr)
    if order is not None:
        key_u = key_u[order]
        b_idx = b_idx[order]
        h_val = h_val[order]
        ts_arr = ts_arr[order]
        av_arr = av_arr[order]
        lp = lp[order]
        nn_lp = nn_lp[order]
        sp = sp[order]
        nn_sp = nn_sp[order]
        lsr = lsr[order]
        nn_lsr = nn_lsr[order]

    n_rows = len(key_u)
    if n_rows > 1:
        keep_av = np.empty(n_rows, dtype=bool)
        keep_av[:-1] = (key_u[:-1] != key_u[1:]) | (av_arr[:-1] != av_arr[1:])
        keep_av[-1] = True
    else:
        keep_av = np.ones(n_rows, dtype=bool)

    key_u = key_u[keep_av]
    b_idx = b_idx[keep_av]
    h_val = h_val[keep_av]
    ts_arr = ts_arr[keep_av]
    av_arr = av_arr[keep_av]
    lp = lp[keep_av]
    nn_lp = nn_lp[keep_av]
    sp = sp[keep_av]
    nn_sp = nn_sp[keep_av]
    lsr = lsr[keep_av]
    nn_lsr = nn_lsr[keep_av]

    non_blank = nn_lp | nn_sp | nn_lsr
    kb_d = key_u * n_blks + b_idx
    non_blank_cnt = np.bincount(kb_d[non_blank], minlength=n_kb)

    val = np.full(len(key_u), np.nan, dtype=np.float64)
    if value_kind == "pct":
        pair_fin = nn_lp & nn_sp & np.isfinite(lp) & np.isfinite(sp)
        lp_s = np.where(pair_fin, lp, 0.0)
        sp_s = np.where(pair_fin, sp, 0.0)
        sum_ps = lp_s + sp_s
        is_100 = pair_fin & (sum_ps >= 98.5) & (sum_ps <= 101.5)
        is_1 = pair_fin & (sum_ps >= 0.985) & (sum_ps <= 1.015)
        use_prim = is_100 | is_1
        use_fb = (~use_prim) & nn_lsr & np.isfinite(lsr) & (lsr > 0.0) & (lsr <= 1000.0)
        if bool(np.any(is_100)):
            val[is_100] = np.clip(lp[is_100], 0.0, 100.0)
        if bool(np.any(is_1)):
            val[is_1] = np.clip(100.0 * lp[is_1], 0.0, 100.0)
        if bool(np.any(use_fb)):
            lsr_fb = lsr[use_fb]
            val[use_fb] = 100.0 * lsr_fb / (1.0 + lsr_fb)
        row_valid = (use_prim | use_fb) & np.isfinite(val)
    else:
        pair_fin = nn_lp & nn_sp & np.isfinite(lp) & np.isfinite(sp) & (lp > 0.0) & (sp > 0.0)
        lp_s = np.where(pair_fin, lp, 0.0)
        sp_s = np.where(pair_fin, sp, 0.0)
        sum_ps = lp_s + sp_s
        use_prim = pair_fin & (
            ((sum_ps >= 98.5) & (sum_ps <= 101.5))
            | ((sum_ps >= 0.985) & (sum_ps <= 1.015))
        )
        use_fb = (~use_prim) & nn_lsr & np.isfinite(lsr) & (lsr > 0.0) & (lsr <= 1000.0)
        if bool(np.any(use_prim)):
            val[use_prim] = np.log(lp[use_prim] / sp[use_prim])
        if bool(np.any(use_fb)):
            val[use_fb] = np.log(lsr[use_fb])
        row_valid = (use_prim | use_fb) & np.isfinite(val) & (np.abs(val) <= 6.0)

    soft_anom = non_blank & (~row_valid)
    soft_anom_cnt = np.bincount(kb_d[soft_anom], minlength=n_kb)
    blk_hygiene_ok = (corrupt_8h == 0) & (
        soft_anom_cnt.astype(np.float64) <= 0.10 * non_blank_cnt.astype(np.float64)
    )

    if not bool(np.any(row_valid)):
        return x_blk, x_1h, intra_flat

    kb_v = kb_d[row_valid]
    h_v = h_val[row_valid]
    ts_v = ts_arr[row_valid]
    av_v = av_arr[row_valid]
    val_v = val[row_valid]
    b5m = ts_v // BUCKET_5M_MS

    order5 = np.lexsort((ts_v, av_v, b5m, kb_v))
    kb_v = kb_v[order5]
    h_v = h_v[order5]
    b5m = b5m[order5]
    val_v = val_v[order5]

    n_v = len(kb_v)
    if n_v > 1:
        keep_5m = np.empty(n_v, dtype=bool)
        keep_5m[:-1] = (kb_v[:-1] != kb_v[1:]) | (b5m[:-1] != b5m[1:])
        keep_5m[-1] = True
    else:
        keep_5m = np.ones(n_v, dtype=bool)

    kb_v = kb_v[keep_5m]
    h_v = h_v[keep_5m]
    val_v = val_v[keep_5m]

    valid_8h = np.bincount(kb_v, minlength=n_kb)
    min_ex = np.array([MIN_PRINTS[ex] for ex in needed_venues], dtype=np.int64)
    min_req_kb = np.broadcast_to(min_ex[None, :, None], (n_sym, n_ex, n_blks)).ravel()
    blk_valid = blk_hygiene_ok & (valid_8h >= min_req_kb)

    sum_8h = np.bincount(kb_v, weights=val_v, minlength=n_kb)
    mean_8h = np.full(n_kb, np.nan, dtype=np.float64)
    mean_8h[blk_valid] = sum_8h[blk_valid] / valid_8h[blk_valid]

    ptp_8h = np.full(n_kb, np.nan, dtype=np.float64)
    if len(kb_v) > 0:
        u_kb, start_idx = np.unique(kb_v, return_index=True)
        min_u = np.minimum.reduceat(val_v, start_idx)
        max_u = np.maximum.reduceat(val_v, start_idx)
        ptp_8h[u_kb] = max_u - min_u

    intra_flat_kb = blk_valid & (valid_8h >= 6) & np.isfinite(ptp_8h) & (ptp_8h <= 1e-12)

    valid_row_blk = blk_valid[kb_v]
    kb_ok = kb_v[valid_row_blk]
    h_ok = h_v[valid_row_blk]
    val_ok = val_v[valid_row_blk]
    n_kbh = n_kb * 8
    kbh = kb_ok * 8 + h_ok
    cnt_1h = np.bincount(kbh, minlength=n_kbh)
    sum_1h = np.bincount(kbh, weights=val_ok, minlength=n_kbh)
    mean_1h = np.full(n_kbh, np.nan, dtype=np.float64)
    has_1h = cnt_1h > 0
    mean_1h[has_1h] = sum_1h[has_1h] / cnt_1h[has_1h]

    x_blk = mean_8h.reshape(n_sym, n_ex, n_blks)
    x_1h = mean_1h.reshape(n_sym, n_ex, n_blks, 8)
    intra_flat = intra_flat_kb.reshape(n_sym, n_ex, n_blks)

    before_raw = block_close_ms < raw_start_ms
    x_blk[:, :, before_raw] = np.nan
    x_1h[:, :, before_raw, :] = np.nan
    intra_flat[:, :, before_raw] = False
    return x_blk, x_1h, intra_flat


def _ingest_hb_wrd(
    df,
    needed_venues,
    bar_close_ms,
    bar_b_idx,
    block_start_ms,
    block_close_ms,
    block_has_close,
    cid_min,
    n_blks,
    shift_ms,
    raw_start_ms,
):
    n_sym = len(SYMBOLS)
    n_ex = len(needed_venues)
    w_blk = np.full((n_sym, n_ex, n_blks), np.nan, dtype=np.float64)
    intra_flat = np.zeros((n_sym, n_ex, n_blks), dtype=bool)
    if df is None or len(df) == 0 or "whale_retail_delta" not in df.columns:
        return w_blk, intra_flat
    aligned = _align_hb_rows(
        df,
        needed_venues,
        bar_close_ms,
        bar_b_idx,
        block_start_ms,
        block_has_close,
        cid_min,
        n_blks,
        shift_ms,
    )
    if aligned is None:
        return w_blk, intra_flat
    idx, key_u, b_idx, _, ts_arr, av_arr = aligned

    w_val, nn_w = _to_float64_with_nn(df["whale_retail_delta"].iloc[idx])
    row_corrupt = nn_w & (~np.isfinite(w_val) | (np.abs(w_val) > 100.001))

    n_kb = n_sym * n_ex * n_blks
    kb_pre = key_u * n_blks + b_idx
    corrupt_8h = np.bincount(kb_pre[row_corrupt], minlength=n_kb)

    order = _sort_3key_idx(key_u, av_arr, ts_arr)
    if order is not None:
        key_u = key_u[order]
        b_idx = b_idx[order]
        ts_arr = ts_arr[order]
        av_arr = av_arr[order]
        w_val = w_val[order]
        nn_w = nn_w[order]

    n_rows = len(key_u)
    if n_rows > 1:
        keep_av = np.empty(n_rows, dtype=bool)
        keep_av[:-1] = (key_u[:-1] != key_u[1:]) | (av_arr[:-1] != av_arr[1:])
        keep_av[-1] = True
    else:
        keep_av = np.ones(n_rows, dtype=bool)

    key_u = key_u[keep_av]
    b_idx = b_idx[keep_av]
    ts_arr = ts_arr[keep_av]
    av_arr = av_arr[keep_av]
    w_val = w_val[keep_av]
    nn_w = nn_w[keep_av]

    row_valid = nn_w & np.isfinite(w_val) & (np.abs(w_val) <= 100.001)
    if not bool(np.any(row_valid)):
        return w_blk, intra_flat

    kb_v = (key_u * n_blks + b_idx)[row_valid]
    ts_v = ts_arr[row_valid]
    av_v = av_arr[row_valid]
    val_v = w_val[row_valid]
    b5m = ts_v // BUCKET_5M_MS

    order5 = np.lexsort((ts_v, av_v, b5m, kb_v))
    kb_v = kb_v[order5]
    b5m = b5m[order5]
    val_v = val_v[order5]

    n_v = len(kb_v)
    if n_v > 1:
        keep_5m = np.empty(n_v, dtype=bool)
        keep_5m[:-1] = (kb_v[:-1] != kb_v[1:]) | (b5m[:-1] != b5m[1:])
        keep_5m[-1] = True
    else:
        keep_5m = np.ones(n_v, dtype=bool)

    kb_v = kb_v[keep_5m]
    val_v = val_v[keep_5m]

    valid_8h = np.bincount(kb_v, minlength=n_kb)
    min_ex = np.array([MIN_PRINTS[ex] for ex in needed_venues], dtype=np.int64)
    min_req_kb = np.broadcast_to(min_ex[None, :, None], (n_sym, n_ex, n_blks)).ravel()
    blk_valid = (corrupt_8h == 0) & (valid_8h >= min_req_kb)

    sum_8h = np.bincount(kb_v, weights=val_v, minlength=n_kb)
    mean_8h = np.full(n_kb, np.nan, dtype=np.float64)
    mean_8h[blk_valid] = sum_8h[blk_valid] / valid_8h[blk_valid]

    ptp_8h = np.full(n_kb, np.nan, dtype=np.float64)
    if len(kb_v) > 0:
        u_kb, start_idx = np.unique(kb_v, return_index=True)
        min_u = np.minimum.reduceat(val_v, start_idx)
        max_u = np.maximum.reduceat(val_v, start_idx)
        ptp_8h[u_kb] = max_u - min_u

    intra_flat_kb = blk_valid & (valid_8h >= 6) & np.isfinite(ptp_8h) & (ptp_8h <= 1e-12)

    w_blk = mean_8h.reshape(n_sym, n_ex, n_blks)
    intra_flat = intra_flat_kb.reshape(n_sym, n_ex, n_blks)

    before_raw = block_close_ms < raw_start_ms
    w_blk[:, :, before_raw] = np.nan
    intra_flat[:, :, before_raw] = False
    return w_blk, intra_flat


def _ingest_metrics_5m(
    ctx,
    close_df,
    dense_h_idx,
    n_h,
    bar_b_idx,
    is_8h_close,
    block_close_ms,
    block_has_close,
    n_blks,
    raw_start_ms,
    need_top,
):
    n_sym = len(SYMBOLS)
    raw_m5 = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    frozen_m5 = np.zeros((n_sym, n_blks), dtype=bool)
    glob_df = ctx.metric("global_account_ls_ratio").reindex(index=close_df.index, columns=SYMBOLS)
    top_df = None
    if need_top:
        top_df = ctx.metric("top_account_ls_ratio").reindex(index=close_df.index, columns=SYMBOLS)

    close_h_for_blk = np.full(n_blks, -1, dtype=np.int64)
    close_h_for_blk[bar_b_idx[is_8h_close]] = dense_h_idx[is_8h_close]

    for si in range(n_sym):
        g_arr, g_nn = _to_float64_with_nn(glob_df.iloc[:, si])
        g_bad = g_nn & (~np.isfinite(g_arr) | (g_arr <= 0.0) | (g_arr > 1000.0))
        g_good = g_nn & (~g_bad)
        p_glob = np.full(len(g_arr), np.nan, dtype=np.float64)
        if bool(np.any(g_good)):
            gv = g_arr[g_good]
            p_glob[g_good] = 100.0 * gv / (1.0 + gv)

        g_dense = np.full(n_h, np.nan, dtype=np.float64)
        g_dense[dense_h_idx] = p_glob

        if need_top:
            t_arr, t_nn = _to_float64_with_nn(top_df.iloc[:, si])
            t_bad = t_nn & (~np.isfinite(t_arr) | (t_arr <= 0.0) | (t_arr > 1000.0))
            t_good = t_nn & (~t_bad)
            p_top = np.full(len(t_arr), np.nan, dtype=np.float64)
            if bool(np.any(t_good)):
                tv = t_arr[t_good]
                p_top[t_good] = 100.0 * tv / (1.0 + tv)

            t_dense = np.full(n_h, np.nan, dtype=np.float64)
            t_dense[dense_h_idx] = p_top

            corrupt_8h = np.bincount(bar_b_idx[g_bad | t_bad], minlength=n_blks)
            valid_bar = np.isfinite(p_top) & np.isfinite(p_glob)
            cnt_8h = np.bincount(bar_b_idx[valid_bar], minlength=n_blks)
            diff_v = p_top[valid_bar] - p_glob[valid_bar]
            sum_8h = np.bincount(bar_b_idx[valid_bar], weights=diff_v, minlength=n_blks)
            ok_blk = (
                block_has_close
                & (corrupt_8h == 0)
                & (cnt_8h >= 4)
                & (block_close_ms >= raw_start_ms)
            )
            raw_m5[si, ok_blk] = sum_8h[ok_blk] / cnt_8h[ok_blk]

            for b in np.flatnonzero(ok_blk):
                h_end = int(close_h_for_blk[b])
                if h_end < 0:
                    continue
                lo = max(0, h_end - 31)
                gw = g_dense[lo : h_end + 1]
                g_fin = gw[np.isfinite(gw)]
                g_stale = (len(g_fin) >= 6) and (len(np.unique(g_fin)) < 3)
                tw = t_dense[lo : h_end + 1]
                t_fin = tw[np.isfinite(tw)]
                t_stale = (len(t_fin) >= 6) and (len(np.unique(t_fin)) < 3)
                frozen_m5[si, b] = g_stale or t_stale
        else:
            corrupt_8h = np.bincount(bar_b_idx[g_bad], minlength=n_blks)
            valid_bar = np.isfinite(p_glob)
            cnt_8h = np.bincount(bar_b_idx[valid_bar], minlength=n_blks)
            sum_8h = np.bincount(bar_b_idx[valid_bar], weights=p_glob[valid_bar], minlength=n_blks)
            ok_blk = (
                block_has_close
                & (corrupt_8h == 0)
                & (cnt_8h >= 4)
                & (block_close_ms >= raw_start_ms)
            )
            raw_m5[si, ok_blk] = -1.0 * (sum_8h[ok_blk] / cnt_8h[ok_blk])

            for b in np.flatnonzero(ok_blk):
                h_end = int(close_h_for_blk[b])
                if h_end < 0:
                    continue
                lo = max(0, h_end - 31)
                gw = g_dense[lo : h_end + 1]
                g_fin = gw[np.isfinite(gw)]
                frozen_m5[si, b] = (len(g_fin) >= 6) and (len(np.unique(g_fin)) < 3)

    return raw_m5, frozen_m5


def _build_subsets(venues, min_v, req_coin):
    order_map = {v: i for i, v in enumerate(CANON_ORDER)}
    ordered = sorted(venues, key=lambda v: order_map.get(v, len(CANON_ORDER)))
    subs = []
    for k in range(len(ordered), min_v - 1, -1):
        for sub in itertools.combinations(ordered, k):
            if req_coin and not any(v in COIN_SET for v in sub):
                continue
            subs.append(sub)
    return subs


def _select_homog_quorum(
    subsets,
    raw_d,
    m_ok_d,
    aux_m_mask,
    w0,
    eval_c,
    check_var,
    disp_eq,
    top_c_d,
    glob_c_d,
):
    sl = slice(w0, eval_c + 1)
    for sub in subsets:
        common_raw = np.isfinite(raw_d[sub[0]][sl])
        for v in sub[1:]:
            common_raw = common_raw & np.isfinite(raw_d[v][sl])
        if not bool(common_raw[-1]) or int(np.sum(common_raw)) < MIN_VALID_90:
            continue
        common_m = aux_m_mask & m_ok_d[sub[0]][sl]
        for v in sub[1:]:
            common_m = common_m & m_ok_d[v][sl]
        if not bool(common_m[-1]) or int(np.sum(common_m)) < MIN_VALID_90:
            continue
        if not check_var:
            return sub, common_raw, common_m, None
        params_v = {}
        ok_var = True
        for v in sub:
            rw = raw_d[v][sl][common_raw]
            sc_v, med_v, sd_v = _mad_safe_scale(rw)
            if sd_v <= 1e-6:
                ok_var = False
                break
            if disp_eq:
                tw = top_c_d[v][sl][common_raw]
                gw = glob_c_d[v][sl][common_raw]
                if not (bool(np.all(np.isfinite(tw))) and bool(np.all(np.isfinite(gw)))):
                    ok_var = False
                    break
                sc_t, med_t, sd_t = _mad_safe_scale(tw)
                sc_g, med_g, sd_g = _mad_safe_scale(gw)
                if sd_t <= 1e-6 or sd_g <= 1e-6:
                    ok_var = False
                    break
                d_eq_w = (tw - med_t) / sc_t - (gw - med_g) / sc_g
                sc_e, med_e, sd_e = _mad_safe_scale(d_eq_w)
                if sd_e <= 1e-6:
                    ok_var = False
                    break
                params_v[v] = (med_t, sc_t, med_g, sc_g, med_e, sc_e)
            else:
                params_v[v] = (med_v, sc_v)
        if ok_var:
            return sub, common_raw, common_m, params_v
    return None, None, None, None


def _eval_signal(
    bi,
    cfg,
    all_subsets,
    raw_d,
    m_ok_d,
    freeze_d,
    top_c_d,
    glob_c_d,
    m5_frozen_sym,
    r_8h_sym,
    m_ret_sym,
    w_ker,
    w_tot,
    block_close_ms,
    mean_start_ms,
    ones_w90,
):
    h_eff = int(cfg["H_pos"])
    eval_c = bi - int(cfg["delay"])
    w0 = eval_c - W_90 + 1
    we0 = w0 - 3 * h_eff
    if eval_c < 0 or we0 < 0:
        return False, False, float("nan")

    mode = cfg["mode"]
    if mode == "ret_orth_gap":
        aux_m_mask = np.isfinite(m_ret_sym[w0 : eval_c + 1])
    else:
        aux_m_mask = ones_w90

    m_ret_w = None
    fin_r = None
    if mode == "q_aligned_trend_gap":
        m_ret_w = m_ret_sym[w0 : eval_c + 1]
        fin_r = np.isfinite(m_ret_w)
        if not bool(fin_r[-1]) or int(np.sum(fin_r)) < MIN_VALID_90:
            return False, False, float("nan")

    wd_q, _, _, _ = _select_homog_quorum(
        all_subsets,
        raw_d,
        m_ok_d,
        aux_m_mask,
        w0,
        eval_c,
        False,
        False,
        None,
        None,
    )
    if wd_q is None:
        return False, False, float("nan")

    frozen_set = set()
    for v in cfg["venues"]:
        if not np.isfinite(raw_d[v][eval_c]):
            continue
        is_frz = False
        if m5_frozen_sym is not None and bool(m5_frozen_sym[eval_c]):
            is_frz = True
        if not is_frz:
            for arr_m, arr_if in freeze_d[v]:
                if _compute_comp_frozen(arr_m, arr_if, eval_c):
                    is_frz = True
                    break
        if is_frz:
            frozen_set.add(v)

    if frozen_set:
        lv_subsets = [s for s in all_subsets if not any(v in frozen_set for v in s)]
    else:
        lv_subsets = all_subsets

    disp_eq = mode == "disp_eq_pct_gap"
    lv_q, _, common_m, params_v = _select_homog_quorum(
        lv_subsets,
        raw_d,
        m_ok_d,
        aux_m_mask,
        w0,
        eval_c,
        True,
        disp_eq,
        top_c_d,
        glob_c_d,
    )
    if lv_q is None:
        return True, True, float("nan")

    sc_r_q = float("nan")
    if mode == "q_aligned_trend_gap":
        r_vals = m_ret_w[fin_r]
        sc_r_q, _, sd_r_q = _mad_safe_scale(r_vals)
        if sd_r_q <= 1e-6 or _compute_comp_frozen(r_8h_sym, None, eval_c):
            return True, True, float("nan")

    bc_ext = block_close_ms[we0 : eval_c + 1]
    n_cm = int(np.sum(common_m))
    d_sum = np.zeros(n_cm, dtype=np.float64)
    offset = 3 * h_eff
    use_med_center = bool(cfg["use_med_center"])
    for v in lv_q:
        if disp_eq:
            med_t, sc_t, med_g, sc_g, med_e, sc_e = params_v[v]
            d_eq_ext = (
                (top_c_d[v][we0 : eval_c + 1] - med_t) / sc_t
                - (glob_c_d[v][we0 : eval_c + 1] - med_g) / sc_g
            )
            med_use = med_e if use_med_center else 0.0
            phi_ext = np.tanh((d_eq_ext - med_use) / (2.0 * sc_e))
        else:
            med_v, sc_v = params_v[v]
            med_use = med_v if use_med_center else 0.0
            phi_ext = np.tanh((raw_d[v][we0 : eval_c + 1] - med_use) / (2.0 * sc_v))
        m_v = _ema_clip_free_kernel(phi_ext, w_ker, w_tot, bc_ext, mean_start_ms)[offset:]
        d_sum += m_v[common_m]

    d_raw = float(cfg["sign"]) * (d_sum / float(len(lv_q)))
    if not bool(np.all(np.isfinite(d_raw))) or float(np.std(d_raw, ddof=1)) <= 1e-6:
        return True, True, float("nan")

    floor_rms = 0.06 / math.sqrt(float(h_eff) / 9.0)
    if mode == "ret_orth_gap":
        m_ret_cm = m_ret_sym[w0 : eval_c + 1][common_m]
        sc_r, _, sd_r = _mad_safe_scale(m_ret_cm)
        if sd_r <= 1e-6 or _compute_comp_frozen(r_8h_sym, None, eval_c):
            return True, True, float("nan")
        u_r = np.tanh(m_ret_cm / (2.0 * sc_r))
        var_u = float(np.var(u_r, ddof=1))
        if var_u <= 1e-12:
            return True, True, float("nan")
        u_dev = u_r - float(np.mean(u_r))
        denom_u = float(np.sum(u_dev * u_dev))
        if denom_u <= 1e-18:
            return True, True, float("nan")
        beta = float(np.sum(u_dev * (d_raw - float(np.mean(d_raw)))) / denom_u)
        d_orth = d_raw - beta * u_r
        if not bool(np.all(np.isfinite(d_orth))) or float(np.std(d_orth, ddof=1)) <= 1e-6:
            return True, True, float("nan")
        rms_o = float(np.sqrt(np.mean(d_orth * d_orth)))
        s_val = float(d_orth[-1]) / max(rms_o, floor_rms)
    elif mode == "q_aligned_trend_gap":
        rms_d = float(np.sqrt(np.mean(d_raw * d_raw)))
        z_m_pos = float(d_raw[-1]) / max(rms_d, floor_rms)
        phi_c = math.tanh(z_m_pos / 2.0)
        phi_r = math.tanh(float(m_ret_w[-1]) / (2.0 * sc_r_q))
        if phi_r * phi_c > 0.0:
            s_val = math.copysign(min(abs(phi_r), abs(phi_c)), phi_r)
        else:
            s_val = 0.0
    else:
        rms_d = float(np.sqrt(np.mean(d_raw * d_raw)))
        s_val = float(d_raw[-1]) / max(rms_d, floor_rms)

    if not math.isfinite(s_val):
        return True, True, float("nan")
    return True, False, s_val


def target_weights(ctx, params):
    raw_p = (params or {}).get("profile")
    prof_id = "p01" if raw_p is None else str(raw_p)
    if prof_id not in PROFILES:
        raise ValueError(f"Unknown profile: {prof_id}")
    cfg = PROFILES[prof_id]

    close_df = ctx.close.reindex(columns=SYMBOLS).astype("float64")
    n_bars = len(close_df)
    if n_bars == 0:
        return pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype="float64")

    n_sym = len(SYMBOLS)
    ann_1h = math.sqrt(8760.0)
    bar_open_ms = _index_to_int64_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    max_hold_ms = (5 + int(cfg["delay"])) * BLOCK_MS

    h_id = bar_open_ms // BAR_MS
    h_min = int(h_id[0])
    h_max = int(h_id[-1])
    n_h = h_max - h_min + 1
    dense_h_idx = (h_id - h_min).astype(np.int64)

    px_bar = np.full((n_sym, n_bars), np.nan, dtype=np.float64)
    px_1h = np.full((n_sym, n_h), np.nan, dtype=np.float64)
    sigma_eff_bar = np.full((n_sym, n_bars), np.nan, dtype=np.float64)

    for si in range(n_sym):
        p_raw = close_df.iloc[:, si].to_numpy(dtype=np.float64, copy=True)
        p_clean = np.where(np.isfinite(p_raw) & (p_raw > 0.0), p_raw, np.nan)
        px_bar[si] = p_clean
        px_1h[si, dense_h_idx] = p_clean

        r_1h = np.full(n_h, np.nan, dtype=np.float64)
        if n_h > 1:
            prev_p = px_1h[si, :-1]
            curr_p = px_1h[si, 1:]
            both_fin = np.isfinite(prev_p) & np.isfinite(curr_p)
            if bool(np.any(both_fin)):
                lr = np.log(curr_p[both_fin] / prev_p[both_fin])
                ok_lr = np.isfinite(lr) & (np.abs(lr) <= 1.0)
                idx_fin = np.flatnonzero(both_fin)
                r_1h[idx_fin[ok_lr] + 1] = lr[ok_lr]

        r_ser = pd.Series(r_1h)
        s2 = r_ser.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ann_1h
        s20 = r_ser.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann_1h
        both_v = np.isfinite(s2) & np.isfinite(s20)
        sig_1h = np.where(both_v, np.maximum(s2, s20), np.nan)
        sigma_eff_bar[si] = sig_1h[dense_h_idx]

    bar_cid = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    cid_min = int(bar_cid[0])
    cid_max = int(bar_cid[-1])
    n_blks = cid_max - cid_min + 1
    blk_cids = np.arange(cid_min, cid_max + 1, dtype=np.int64)
    block_close_ms = blk_cids * BLOCK_MS + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    bar_b_idx = (bar_cid - cid_min).astype(np.int64)
    is_8h_close = bar_close_ms == block_close_ms[bar_b_idx]
    block_has_close = np.zeros(n_blks, dtype=bool)
    block_has_close[bar_b_idx[is_8h_close]] = True

    mode = cfg["mode"]
    venues = cfg["venues"]
    h_eff = int(cfg["H_pos"])
    h_ret = int(cfg["H"])
    w_ker, w_tot = _make_ema_kernel(h_eff)

    r_8h = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    m_ret = None
    if mode in ("price_trend", "ret_orth_gap", "q_aligned_trend_gap"):
        blk_px = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
        close_b_pos = bar_b_idx[is_8h_close]
        for si in range(n_sym):
            blk_px[si, close_b_pos] = px_bar[si, is_8h_close]
            if n_blks > 1:
                prev_b = blk_px[si, :-1]
                curr_b = blk_px[si, 1:]
                both_b = np.isfinite(prev_b) & np.isfinite(curr_b)
                if bool(np.any(both_b)):
                    lr8 = np.log(curr_b[both_b] / prev_b[both_b])
                    ok_lr8 = np.isfinite(lr8) & (np.abs(lr8) <= 1.0)
                    idx_b = np.flatnonzero(both_b)
                    r_8h[si, idx_b[ok_lr8] + 1] = lr8[ok_lr8]
            r_8h[si, block_close_ms < raw_start_ms] = np.nan
        if mode in ("ret_orth_gap", "q_aligned_trend_gap"):
            w_ker_r, w_tot_r = _make_ema_kernel(h_ret)
            m_ret = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
            for si in range(n_sym):
                m_ret[si] = _ema_clip_free_kernel(
                    r_8h[si], w_ker_r, w_tot_r, block_close_ms, mean_start_ms
                )

    raw_d = [{} for _ in range(n_sym)]
    top_c_d = [{} for _ in range(n_sym)]
    glob_c_d = [{} for _ in range(n_sym)]
    freeze_d = [{} for _ in range(n_sym)]
    m5_frozen = None

    if mode in (
        "acct_pct_gap",
        "log_odds_acct_gap",
        "disp_eq_pct_gap",
        "ret_orth_gap",
        "q_aligned_trend_gap",
    ):
        val_kind = "logit" if mode == "log_odds_acct_gap" else "pct"
        _, t_1h, t_if = _ingest_hb_ratio(
            ctx.hyblock("hb_top_trader_accounts"),
            venues,
            val_kind,
            bar_close_ms,
            bar_b_idx,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid_min,
            n_blks,
            shift_ms,
            raw_start_ms,
        )
        _, g_1h, g_if = _ingest_hb_ratio(
            ctx.hyblock("hb_global_accounts"),
            venues,
            val_kind,
            bar_close_ms,
            bar_b_idx,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid_min,
            n_blks,
            shift_ms,
            raw_start_ms,
        )
        common_h = np.isfinite(t_1h) & np.isfinite(g_1h)
        n_ch = np.sum(common_h, axis=-1)
        min_ch = np.array([MIN_COMMON_H[v] for v in venues], dtype=np.int64)[None, :, None]
        pair_ok = (n_ch >= min_ch) & (block_close_ms[None, None, :] >= raw_start_ms)
        t_zero = np.where(common_h, t_1h, 0.0)
        g_zero = np.where(common_h, g_1h, 0.0)
        d_zero = np.where(common_h, t_zero - g_zero, 0.0)
        n_ex = len(venues)
        top_c = np.full((n_sym, n_ex, n_blks), np.nan, dtype=np.float64)
        glob_c = np.full((n_sym, n_ex, n_blks), np.nan, dtype=np.float64)
        diff_c = np.full((n_sym, n_ex, n_blks), np.nan, dtype=np.float64)
        top_c[pair_ok] = np.sum(t_zero, axis=-1)[pair_ok] / n_ch[pair_ok]
        glob_c[pair_ok] = np.sum(g_zero, axis=-1)[pair_ok] / n_ch[pair_ok]
        diff_c[pair_ok] = np.sum(d_zero, axis=-1)[pair_ok] / n_ch[pair_ok]
        for si in range(n_sym):
            for ex_i, v in enumerate(venues):
                raw_d[si][v] = diff_c[si, ex_i]
                top_c_d[si][v] = top_c[si, ex_i]
                glob_c_d[si][v] = glob_c[si, ex_i]
                freeze_d[si][v] = [
                    (top_c[si, ex_i], t_if[si, ex_i]),
                    (glob_c[si, ex_i], g_if[si, ex_i]),
                    (diff_c[si, ex_i], None),
                ]
    elif mode == "top_acct_only":
        t_blk, _, t_if = _ingest_hb_ratio(
            ctx.hyblock("hb_top_trader_accounts"),
            venues,
            "pct",
            bar_close_ms,
            bar_b_idx,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid_min,
            n_blks,
            shift_ms,
            raw_start_ms,
        )
        for si in range(n_sym):
            for ex_i, v in enumerate(venues):
                raw_d[si][v] = t_blk[si, ex_i]
                freeze_d[si][v] = [(t_blk[si, ex_i], t_if[si, ex_i])]
    elif mode == "neg_global_only":
        g_blk, _, g_if = _ingest_hb_ratio(
            ctx.hyblock("hb_global_accounts"),
            venues,
            "pct",
            bar_close_ms,
            bar_b_idx,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid_min,
            n_blks,
            shift_ms,
            raw_start_ms,
        )
        for si in range(n_sym):
            for ex_i, v in enumerate(venues):
                raw_d[si][v] = -1.0 * g_blk[si, ex_i]
                freeze_d[si][v] = [(g_blk[si, ex_i], g_if[si, ex_i])]
    elif mode == "h0034_wrd":
        w_blk, w_if = _ingest_hb_wrd(
            ctx.hyblock("hb_whale_retail_delta"),
            venues,
            bar_close_ms,
            bar_b_idx,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid_min,
            n_blks,
            shift_ms,
            raw_start_ms,
        )
        for si in range(n_sym):
            for ex_i, v in enumerate(venues):
                raw_d[si][v] = w_blk[si, ex_i]
                freeze_d[si][v] = [(w_blk[si, ex_i], w_if[si, ex_i])]
    elif mode in ("native_m5m_pct_gap", "native_m5m_neg_glob"):
        raw_m5, m5_frozen = _ingest_metrics_5m(
            ctx,
            close_df,
            dense_h_idx,
            n_h,
            bar_b_idx,
            is_8h_close,
            block_close_ms,
            block_has_close,
            n_blks,
            raw_start_ms,
            mode == "native_m5m_pct_gap",
        )
        for si in range(n_sym):
            raw_d[si]["native_m5m"] = raw_m5[si]
            freeze_d[si]["native_m5m"] = [(raw_m5[si], None)]
    elif mode == "price_trend":
        for si in range(n_sym):
            raw_d[si]["klines_1m"] = r_8h[si]
            freeze_d[si]["klines_1m"] = [(r_8h[si], None)]

    m_ok_d = [{} for _ in range(n_sym)]
    for si in range(n_sym):
        for v in venues:
            ind = np.where(np.isfinite(raw_d[si][v]), 1.0, np.nan)
            m_ok_d[si][v] = np.isfinite(
                _ema_clip_free_kernel(ind, w_ker, w_tot, block_close_ms, mean_start_ms)
            )

    all_subsets = _build_subsets(venues, int(cfg["min_v"]), bool(cfg["req_coin"]))
    ones_w90 = np.ones(W_90, dtype=bool)
    z_in = float(cfg["z_in"])
    z_out = float(cfg["z_out"])
    raw_w = np.zeros((n_bars, n_sym), dtype=np.float64)

    for si in range(n_sym):
        dir_state = 0
        locked_w = 0.0
        locked_sigma = float("nan")
        last_valid_dec_ts = None
        m5_frz_sym = None if m5_frozen is None else m5_frozen[si]
        m_ret_sym = None if m_ret is None else m_ret[si]

        for k in range(n_bars):
            px_now = px_bar[si, k]
            if not np.isfinite(px_now) or px_now <= 0.0:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = float("nan")
                last_valid_dec_ts = None
                raw_w[k, si] = 0.0
                continue

            t_close = int(bar_close_ms[k])
            sig_vol = sigma_eff_bar[si, k]

            flushed_outage = False
            if dir_state != 0 and (
                last_valid_dec_ts is None or (t_close - last_valid_dec_ts) > max_hold_ms
            ):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = float("nan")
                last_valid_dec_ts = None
                flushed_outage = True

            fresh_event = False
            if is_8h_close[k] and t_close >= active_start_ms and not flushed_outage:
                if _is_price_flat_24h(px_1h[si], int(dense_h_idx[k])):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = float("nan")
                    last_valid_dec_ts = None
                    fresh_event = True
                else:
                    bi = int(bar_b_idx[k])
                    sig_valid, flat_db, s_val = _eval_signal(
                        bi,
                        cfg,
                        all_subsets,
                        raw_d[si],
                        m_ok_d[si],
                        freeze_d[si],
                        top_c_d[si],
                        glob_c_d[si],
                        m5_frz_sym,
                        r_8h[si],
                        m_ret_sym,
                        w_ker,
                        w_tot,
                        block_close_ms,
                        mean_start_ms,
                        ones_w90,
                    )
                    if sig_valid:
                        last_valid_dec_ts = t_close
                        if flat_db:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = float("nan")
                            fresh_event = True
                        else:
                            long_trig = s_val >= z_in
                            short_trig = s_val <= -z_in
                            if dir_state == 0:
                                if (long_trig or short_trig) and np.isfinite(sig_vol):
                                    dir_state = 1 if long_trig else -1
                                    eff = max(float(sig_vol), VOL_FLOOR)
                                    locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    fresh_event = True
                            elif dir_state == 1:
                                if short_trig:
                                    if np.isfinite(sig_vol):
                                        dir_state = -1
                                        eff = max(float(sig_vol), VOL_FLOOR)
                                        locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = float("nan")
                                    fresh_event = True
                                elif s_val <= z_out:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = float("nan")
                                    fresh_event = True
                            elif dir_state == -1:
                                if long_trig:
                                    if np.isfinite(sig_vol):
                                        dir_state = 1
                                        eff = max(float(sig_vol), VOL_FLOOR)
                                        locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = float("nan")
                                    fresh_event = True
                                elif s_val >= -z_out:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = float("nan")
                                    fresh_event = True

            if dir_state != 0 and (
                last_valid_dec_ts is None or (t_close - last_valid_dec_ts) >= max_hold_ms
            ):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = float("nan")
                last_valid_dec_ts = None
                fresh_event = True

            if dir_state != 0 and not fresh_event and np.isfinite(sig_vol):
                eff_now = max(float(sig_vol), VOL_FLOOR)
                if eff_now >= TRIM_MULT * locked_sigma:
                    locked_w = min(
                        locked_w,
                        min(SYM_CAP, VOL_TARGET / eff_now),
                        locked_w * (locked_sigma / eff_now),
                    )
                    locked_sigma = eff_now

            raw_w[k, si] = float(dir_state) * locked_w

    gross = np.abs(raw_w[:, 0]) + np.abs(raw_w[:, 1])
    over = gross > 1.0
    safe_gross = np.where(over, gross, 1.0)
    scale = np.where(over, 1.0 / safe_gross, 1.0)
    out_w = raw_w * scale[:, None]
    leg = cfg["leg"]
    if leg == "long_only":
        out_w = np.where(out_w > 0.0, out_w, 0.0)
    elif leg == "short_only":
        out_w = np.where(out_w < 0.0, out_w, 0.0)
    return pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype="float64")
