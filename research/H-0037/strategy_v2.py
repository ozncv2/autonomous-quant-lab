import math
import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
DATASETS = ["hb_buy_volume@binance_spot", "hb_liquidation", "hb_sell_volume@binance_spot"]
LEVERAGE = 1.0

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
RAW_START_MS = 1_703_030_400_000
MEAN_START_MS = 1_704_067_200_000
ACTIVE_START_MS = 1_711_929_600_000
BYBIT_RESET_MS = 1_740_096_000_000

W_90 = 270
MIN_VALID_90 = 135
MIN_VALID_VENUE = 90
MIN_POS_BLOCKS = 10
FLOOR_SPOT = 0.01
FLOOR_TAU = 0.05
FLOOR_L = 0.05
FLOOR_RV = 0.05
FLOOR_RET = 0.002
FLOOR_KL = 0.01
TIE_EPS = 1e-12
FLAT_EPS = 1e-12
V_TGT = 0.06
V_FLR = 0.15
W_CAP = 0.175
SLOTS_PER_BLOCK = 481

SPOT_EXCH_MAP = {"binance_spot": 0}
SPOT_VAR_MAP = {
    "bucket_1": 0,
    "bucket_2": 1,
    "bucket_3": 2,
    "bucket_4": 3,
    "bucket_5": 4,
    "bucket_6": 5,
    "bucket_7": 6,
}
LIQ_VAR_MAP = {
    "1": 0,
    "2": 1,
    "3": 2,
    "4": 3,
    "5": 4,
    "6": 5,
    "7": 6,
    1: 0,
    2: 1,
    3: 2,
    4: 3,
    5: 4,
    6: 5,
    7: 6,
}

PROFILES = {
    "p01": ("full", 6, "cohort_gap", "core3", "med90", 1, 0),
    "p02": ("full", 9, "cohort_gap", "core3", "med90", 1, 0),
    "p03": ("full", 12, "cohort_gap", "core3", "med90", 1, 0),
    "p04": ("confirm_only", 6, "cohort_gap", "core3", "med90", 1, 0),
    "p05": ("confirm_only", 9, "cohort_gap", "core3", "med90", 1, 0),
    "p06": ("confirm_only", 12, "cohort_gap", "core3", "med90", 1, 0),
    "p07": ("absorb_only", 6, "cohort_gap", "core3", "med90", 1, 0),
    "p08": ("absorb_only", 9, "cohort_gap", "core3", "med90", 1, 0),
    "p09": ("absorb_only", 12, "cohort_gap", "core3", "med90", 1, 0),
    "p10": ("spot_only", 6, "cohort_gap", "none", "med90", 1, 0),
    "p11": ("spot_only", 9, "cohort_gap", "none", "med90", 1, 0),
    "p12": ("spot_only", 12, "cohort_gap", "none", "med90", 1, 0),
    "p13": ("liq_dir_only", 6, "none", "core3", "none", 1, 0),
    "p14": ("liq_dir_only", 9, "none", "core3", "none", 1, 0),
    "p15": ("liq_dir_only", 12, "none", "core3", "none", 1, 0),
    "p16": ("full", 6, "cohort_gap", "core3", "med90", 1, 1),
    "p17": ("full", 9, "cohort_gap", "core3", "med90", 1, 1),
    "p18": ("full", 12, "cohort_gap", "core3", "med90", 1, 1),
    "p19": ("kl_ret_rv", 6, "none", "none", "zero", 1, 0),
    "p20": ("kl_ret_rv", 9, "none", "none", "zero", 1, 0),
    "p21": ("kl_ret_rv", 12, "none", "none", "zero", 1, 0),
    "p22": ("spot_x_rvol", 6, "cohort_gap", "none", "med90", 1, 0),
    "p23": ("kl_perp_liq", 6, "none", "core3", "med90", 1, 0),
    "p24": ("full", 6, "cohort_gap", "binance_only", "med90", 1, 0),
    "p25": ("full", 6, "all_1_7", "core3", "med90", 1, 0),
    "p26": ("full", 6, "neg_small", "core3", "med90", 1, 0),
    "p27": ("full", 6, "pos_large", "core3", "med90", 1, 0),
    "p28": ("full", 6, "cohort_gap", "core3", "zero", 1, 0),
    "p29": ("unshifted", 6, "cohort_gap", "core3", "med90", 1, 0),
    "p30": ("sign_flip", 6, "cohort_gap", "core3", "med90", -1, 0),
}


def _block_cid(ts):
    return (ts - 1) // BLOCK_MS + 1


def _causal_same_block_filter(avail, bar_close_arr):
    n_bars = len(bar_close_arr)
    valid_range = (avail > 0) & (avail <= bar_close_arr[-1])
    safe_avail = np.where(valid_range, avail, 0)
    idx = np.minimum(np.searchsorted(bar_close_arr, safe_avail, side="left"), n_bars - 1)
    cid_row = _block_cid(avail)
    ok = valid_range & (avail <= bar_close_arr[idx]) & (_block_cid(bar_close_arr[idx]) == cid_row)
    return ok, cid_row


def _is_flat(arr):
    valid = arr[np.isfinite(arr)]
    if len(valid) < 2:
        return False
    return float(np.max(valid) - np.min(valid)) <= FLAT_EPS


def _map_codes(series, mapping):
    if len(series) == 0:
        return np.empty(0, dtype=np.int16)
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        lut = np.array([mapping.get(c, mapping.get(str(c), -1)) for c in cats], dtype=np.int16)
        codes = series.cat.codes.to_numpy()
        out = np.full(len(codes), -1, dtype=np.int16)
        valid = codes >= 0
        out[valid] = lut[codes[valid]]
        return out
    mapped = series.map(mapping)
    return mapped.fillna(-1).to_numpy(dtype=np.int16)


def _extract_int64_col(series, idx_keep):
    if isinstance(series.dtype, np.dtype) and series.dtype.kind in ("i", "u"):
        arr = series.to_numpy()[idx_keep].astype(np.int64, copy=False)
        return arr, np.ones(len(arr), dtype=bool)
    sub = series.iloc[idx_keep]
    notna = pd.notna(sub).to_numpy(dtype=bool)
    vals_f = sub.to_numpy(dtype=np.float64, na_value=np.nan)
    ok = notna & np.isfinite(vals_f)
    arr = np.zeros(len(idx_keep), dtype=np.int64)
    arr[ok] = vals_f[ok].astype(np.int64)
    return arr, ok


def _extract_float64_col(series, idx_keep):
    if isinstance(series.dtype, np.dtype) and series.dtype.kind == "f":
        arr = series.to_numpy()[idx_keep].astype(np.float64, copy=False)
        return arr, ~np.isnan(arr)
    sub = series.iloc[idx_keep]
    notna = pd.notna(sub).to_numpy(dtype=bool)
    arr = sub.to_numpy(dtype=np.float64, na_value=np.nan)
    return arr, notna


def _sort_dedup_order(avail_v, ts_v, var_v):
    n = len(avail_v)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    already_sorted = bool(
        np.all(
            (avail_v[:-1] < avail_v[1:])
            | ((avail_v[:-1] == avail_v[1:]) & (ts_v[:-1] <= ts_v[1:]))
        )
    )
    if already_sorted:
        ord_idx = np.arange(n, dtype=np.int64)
        a_s = avail_v
        v_s = var_v
    else:
        o1 = np.argsort(ts_v, kind="mergesort")
        o2 = np.argsort(avail_v[o1], kind="mergesort")
        ord_idx = o1[o2]
        a_s = avail_v[ord_idx]
        v_s = var_v[ord_idx]
    dedup_key = a_s * 8 + v_s.astype(np.int64)
    k_ord = np.argsort(dedup_key, kind="mergesort")
    k_sorted = dedup_key[k_ord]
    is_last = np.empty(n, dtype=bool)
    is_last[:-1] = k_sorted[:-1] != k_sorted[1:]
    is_last[-1] = True
    if bool(np.all(is_last)):
        return ord_idx
    keep = np.zeros(n, dtype=bool)
    keep[k_ord[is_last]] = True
    return ord_idx[keep]


def _aggregate_spot_side(df, val_col, sym_map, bar_close_arr, cid_min, n_blocks, n_syms):
    n_slots = n_blocks * SLOTS_PER_BLOCK
    corrupt_8h = [np.zeros(n_blocks, dtype=np.int64) for _ in range(n_syms)]
    in_g = [np.zeros(n_slots, dtype=bool) for _ in range(n_syms)]
    large_slot = [np.zeros(n_slots, dtype=np.float64) for _ in range(n_syms)]
    small_slot = [np.zeros(n_slots, dtype=np.float64) for _ in range(n_syms)]
    if df is None or len(df) == 0:
        return corrupt_8h, in_g, large_slot, small_slot
    sym_codes = _map_codes(df["symbol"], sym_map)
    exch_codes = _map_codes(df["exchange"], SPOT_EXCH_MAP)
    var_codes = _map_codes(df["variant"], SPOT_VAR_MAP)
    base_mask = (sym_codes >= 0) & (exch_codes == 0) & (var_codes >= 0)
    idx_keep = np.flatnonzero(base_mask)
    if len(idx_keep) == 0:
        return corrupt_8h, in_g, large_slot, small_slot
    avail_sub, avail_ok = _extract_int64_col(df["available_ts"], idx_keep)
    if not bool(np.all(avail_ok)):
        idx_keep = idx_keep[avail_ok]
        avail_sub = avail_sub[avail_ok]
        if len(idx_keep) == 0:
            return corrupt_8h, in_g, large_slot, small_slot
    ok, cid_row = _causal_same_block_filter(avail_sub, bar_close_arr)
    if not bool(np.any(ok)):
        return corrupt_8h, in_g, large_slot, small_slot
    idx_ok = idx_keep[ok]
    avail_ok_arr = avail_sub[ok]
    cid_ok_arr = cid_row[ok]
    sym_ok_arr = sym_codes[idx_ok]
    var_ok_arr = var_codes[idx_ok]
    ts_ok_arr, ts_valid = _extract_int64_col(df["ts"], idx_ok)
    if not bool(np.all(ts_valid)):
        ts_ok_arr = np.where(ts_valid, ts_ok_arr, np.iinfo(np.int64).max)
    val_ok_arr, notna_ok_arr = _extract_float64_col(df[val_col], idx_ok)
    for s_idx in range(n_syms):
        s_pos = np.flatnonzero(sym_ok_arr == s_idx)
        if len(s_pos) == 0:
            continue
        a_s = avail_ok_arr[s_pos]
        t_s = ts_ok_arr[s_pos]
        v_s = var_ok_arr[s_pos]
        c_s = cid_ok_arr[s_pos]
        val_s = val_ok_arr[s_pos]
        na_s = notna_ok_arr[s_pos]
        keep_ord = _sort_dedup_order(a_s, t_s, v_s)
        a_s = a_s[keep_ord]
        v_s = v_s[keep_ord]
        c_s = c_s[keep_ord]
        val_s = val_s[keep_ord]
        na_s = na_s[keep_ord]
        c_idx = c_s - cid_min
        corrupt = na_s & ((~np.isfinite(val_s)) | (val_s < 0.0))
        if bool(np.any(corrupt)):
            corrupt_8h[s_idx] = np.bincount(c_idx[corrupt], minlength=n_blocks)
        rem = (a_s // 60000) - ((c_s - 1) * 480)
        slot = c_idx * SLOTS_PER_BLOCK + rem
        in_g[s_idx][slot] = True
        clean = np.where(na_s & (~corrupt), val_s, 0.0)
        is_large = v_s >= 3
        large_slot[s_idx] = np.bincount(slot[is_large], weights=clean[is_large], minlength=n_slots)
        small_slot[s_idx] = np.bincount(slot[~is_large], weights=clean[~is_large], minlength=n_slots)
    return corrupt_8h, in_g, large_slot, small_slot


def _build_spot_series(
    buy_df,
    sell_df,
    spot_kind,
    sym_map,
    bar_close_arr,
    cid_min,
    block_close_ts,
    block_has_close_bar_list,
):
    n_syms = len(sym_map)
    n_blocks = len(block_close_ts)
    cb, gb, bl, bs = _aggregate_spot_side(buy_df, "buy_volume", sym_map, bar_close_arr, cid_min, n_blocks, n_syms)
    cs, gs, sl, ss = _aggregate_spot_side(sell_df, "sell_volume", sym_map, bar_close_arr, cid_min, n_blocks, n_syms)
    out = []
    ts_ok = block_close_ts >= RAW_START_MS
    for s_idx in range(n_syms):
        g_com_2d = (gb[s_idx] & gs[s_idx]).reshape(n_blocks, SLOTS_PER_BLOCK)
        bl_2d = bl[s_idx].reshape(n_blocks, SLOTS_PER_BLOCK)
        bs_2d = bs[s_idx].reshape(n_blocks, SLOTS_PER_BLOCK)
        sl_2d = sl[s_idx].reshape(n_blocks, SLOTS_PER_BLOCK)
        ss_2d = ss[s_idx].reshape(n_blocks, SLOTS_PER_BLOCK)
        n_common = g_com_2d.sum(axis=1)
        pos_buy = (g_com_2d & ((bl_2d + bs_2d) > 0.0)).sum(axis=1)
        pos_sell = (g_com_2d & ((sl_2d + ss_2d) > 0.0)).sum(axis=1)
        b_large = np.where(g_com_2d, bl_2d, 0.0).sum(axis=1)
        b_small = np.where(g_com_2d, bs_2d, 0.0).sum(axis=1)
        s_large = np.where(g_com_2d, sl_2d, 0.0).sum(axis=1)
        s_small = np.where(g_com_2d, ss_2d, 0.0).sum(axis=1)
        healthy = (
            block_has_close_bar_list[s_idx]
            & ts_ok
            & (cb[s_idx] == 0)
            & (cs[s_idx] == 0)
            & (n_common >= 240)
            & (pos_buy >= 240)
            & (pos_sell >= 240)
            & (np.abs(pos_buy - pos_sell) <= 0.15 * np.maximum(pos_buy, pos_sell))
        )
        den_l = b_large + s_large
        den_s = b_small + s_small
        den_a = den_l + den_s
        i_large = np.where(den_l > 0.0, (b_large - s_large) / np.where(den_l > 0.0, den_l, 1.0), np.nan)
        i_small = np.where(den_s > 0.0, (b_small - s_small) / np.where(den_s > 0.0, den_s, 1.0), np.nan)
        i_all = np.where(
            den_a > 0.0,
            ((b_large + b_small) - (s_large + s_small)) / np.where(den_a > 0.0, den_a, 1.0),
            np.nan,
        )
        if spot_kind == "cohort_gap":
            raw_x = i_large - i_small
        elif spot_kind == "all_1_7":
            raw_x = i_all
        elif spot_kind == "neg_small":
            raw_x = -i_small
        elif spot_kind == "pos_large":
            raw_x = i_large
        else:
            raise ValueError(f"Unknown spot_kind: {spot_kind}")
        out.append(np.where(healthy, raw_x, np.nan))
    return out


def _build_liq_series(
    liq_df,
    venue_list,
    sym_map,
    bar_close_arr,
    cid_min,
    block_close_ts,
    block_has_close_bar_list,
):
    n_syms = len(sym_map)
    n_venues = len(venue_list)
    n_blocks = len(block_close_ts)
    n_slots = n_blocks * SLOTS_PER_BLOCK
    l_out = [[np.full(n_blocks, np.nan, dtype=np.float64) for _ in range(n_venues)] for _ in range(n_syms)]
    s_out = [[np.full(n_blocks, np.nan, dtype=np.float64) for _ in range(n_venues)] for _ in range(n_syms)]
    t_out = [[np.full(n_blocks, np.nan, dtype=np.float64) for _ in range(n_venues)] for _ in range(n_syms)]
    if liq_df is None or len(liq_df) == 0:
        return l_out, s_out, t_out
    exch_map = {v: i for i, v in enumerate(venue_list)}
    sym_codes = _map_codes(liq_df["symbol"], sym_map)
    exch_codes = _map_codes(liq_df["exchange"], exch_map)
    var_codes = _map_codes(liq_df["variant"], LIQ_VAR_MAP)
    base_mask = (sym_codes >= 0) & (exch_codes >= 0) & (var_codes >= 0)
    idx_keep = np.flatnonzero(base_mask)
    if len(idx_keep) == 0:
        return l_out, s_out, t_out
    avail_sub, avail_ok = _extract_int64_col(liq_df["available_ts"], idx_keep)
    if not bool(np.all(avail_ok)):
        idx_keep = idx_keep[avail_ok]
        avail_sub = avail_sub[avail_ok]
        if len(idx_keep) == 0:
            return l_out, s_out, t_out
    ok, cid_row = _causal_same_block_filter(avail_sub, bar_close_arr)
    if not bool(np.any(ok)):
        return l_out, s_out, t_out
    idx_ok = idx_keep[ok]
    avail_ok_arr = avail_sub[ok]
    cid_ok_arr = cid_row[ok]
    sym_ok_arr = sym_codes[idx_ok]
    exch_ok_arr = exch_codes[idx_ok]
    var_ok_arr = var_codes[idx_ok]
    ts_ok_arr, ts_valid = _extract_int64_col(liq_df["ts"], idx_ok)
    if not bool(np.all(ts_valid)):
        ts_ok_arr = np.where(ts_valid, ts_ok_arr, np.iinfo(np.int64).max)
    l_ok_arr, l_na_arr = _extract_float64_col(liq_df["long_liquidation"], idx_ok)
    s_ok_arr, s_na_arr = _extract_float64_col(liq_df["short_liquidation"], idx_ok)
    ts_ok = block_close_ts >= RAW_START_MS
    for s_idx in range(n_syms):
        s_mask = sym_ok_arr == s_idx
        if not bool(np.any(s_mask)):
            continue
        for v_idx in range(n_venues):
            sv_pos = np.flatnonzero(s_mask & (exch_ok_arr == v_idx))
            if len(sv_pos) == 0:
                continue
            a_v = avail_ok_arr[sv_pos]
            t_v = ts_ok_arr[sv_pos]
            var_v = var_ok_arr[sv_pos]
            c_v = cid_ok_arr[sv_pos]
            lv = l_ok_arr[sv_pos]
            lna = l_na_arr[sv_pos]
            sv = s_ok_arr[sv_pos]
            sna = s_na_arr[sv_pos]
            keep_ord = _sort_dedup_order(a_v, t_v, var_v)
            a_v = a_v[keep_ord]
            c_v = c_v[keep_ord]
            lv = lv[keep_ord]
            lna = lna[keep_ord]
            sv = sv[keep_ord]
            sna = sna[keep_ord]
            c_idx = c_v - cid_min
            corrupt = (lna & (~np.isfinite(lv))) | (sna & (~np.isfinite(sv)))
            corrupt_8h = np.zeros(n_blocks, dtype=np.int64)
            if bool(np.any(corrupt)):
                corrupt_8h = np.bincount(c_idx[corrupt], minlength=n_blocks)
            rem = (a_v // 60000) - ((c_v - 1) * 480)
            slot = c_idx * SLOTS_PER_BLOCK + rem
            has_min = np.zeros(n_slots, dtype=bool)
            has_min[slot] = True
            distinct_min = has_min.reshape(n_blocks, SLOTS_PER_BLOCK).sum(axis=1)
            l_clean = np.abs(np.where(lna & (~corrupt), lv, 0.0))
            s_clean = np.abs(np.where(sna & (~corrupt), sv, 0.0))
            l_sum = np.bincount(c_idx, weights=l_clean, minlength=n_blocks)
            s_sum = np.bincount(c_idx, weights=s_clean, minlength=n_blocks)
            t_sum = s_sum + l_sum
            healthy = (
                block_has_close_bar_list[s_idx]
                & ts_ok
                & (corrupt_8h == 0)
                & (distinct_min >= 240)
            )
            l_out[s_idx][v_idx] = np.where(healthy, l_sum, np.nan)
            s_out[s_idx][v_idx] = np.where(healthy, s_sum, np.nan)
            t_out[s_idx][v_idx] = np.where(healthy, t_sum, np.nan)
    return l_out, s_out, t_out


def _build_kline_features(
    close_series,
    vol_series,
    tbv_series,
    bar_start_arr,
    bar_close_arr,
    cid_min,
    block_close_ts,
    need_ret,
    need_rv,
    need_klp,
):
    n_bars = len(bar_start_arr)
    n_blocks = len(block_close_ts)
    close_arr = close_series.to_numpy(dtype=np.float64, na_value=np.nan)
    h_min = int(bar_start_arr[0] // BAR_MS)
    h_max = int(bar_start_arr[-1] // BAR_MS)
    n_cal_h = h_max - h_min + 1
    cal_close = np.full(n_cal_h, np.nan, dtype=np.float64)
    aligned = (bar_start_arr % BAR_MS) == 0
    h_pos = (bar_start_arr // BAR_MS) - h_min
    valid_close = aligned & np.isfinite(close_arr) & (close_arr > 0.0)
    cal_close[h_pos[valid_close]] = close_arr[valid_close]

    cal_r1h = np.full(n_cal_h, np.nan, dtype=np.float64)
    if n_cal_h > 1:
        c_prev = cal_close[:-1]
        c_curr = cal_close[1:]
        ok_r = np.isfinite(c_prev) & (c_prev > 0.0) & np.isfinite(c_curr) & (c_curr > 0.0)
        cal_r1h[1:] = np.where(
            ok_r,
            np.log(np.where(ok_r, c_curr, 1.0) / np.where(ok_r, c_prev, 1.0)),
            np.nan,
        )

    r1h_s = pd.Series(cal_r1h, dtype=np.float64)
    sqrt_yr = math.sqrt(8760.0)
    sig_2d_cal = r1h_s.rolling(window=48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * sqrt_yr
    sig_20d_cal = r1h_s.rolling(window=480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * sqrt_yr
    sig_eff_cal = np.where(
        np.isfinite(sig_2d_cal) & np.isfinite(sig_20d_cal),
        np.maximum(sig_2d_cal, sig_20d_cal),
        np.nan,
    )
    sigma_eff = np.full(n_bars, np.nan, dtype=np.float64)
    sigma_eff[aligned] = sig_eff_cal[h_pos[aligned]]

    block_has_close_bar = np.zeros(n_blocks, dtype=bool)
    close_8h = np.full(n_blocks, np.nan, dtype=np.float64)
    is_blk_close = (bar_close_arr % BLOCK_MS == 0) & np.isfinite(close_arr) & (close_arr > 0.0)
    if bool(np.any(is_blk_close)):
        bc_cidx = _block_cid(bar_close_arr[is_blk_close]) - cid_min
        bc_ok = (bc_cidx >= 0) & (bc_cidx < n_blocks)
        if bool(np.any(bc_ok)):
            bc_cidx_ok = bc_cidx[bc_ok]
            block_has_close_bar[bc_cidx_ok] = True
            close_8h[bc_cidx_ok] = close_arr[is_blk_close][bc_ok]

    ts_ok = block_close_ts >= RAW_START_MS

    r_8h = None
    if need_ret:
        r_8h = np.full(n_blocks, np.nan, dtype=np.float64)
        if n_blocks > 1:
            ok_8 = block_has_close_bar[1:] & block_has_close_bar[:-1] & ts_ok[1:]
            r_8h[1:] = np.where(
                ok_8,
                np.log(np.where(ok_8, close_8h[1:], 1.0) / np.where(ok_8, close_8h[:-1], 1.0)),
                np.nan,
            )

    rv_8h = None
    if need_rv:
        rv_8h = np.full(n_blocks, np.nan, dtype=np.float64)
        cal_bar_close = (h_min + np.arange(n_cal_h, dtype=np.int64) + 1) * BAR_MS
        cal_cidx = _block_cid(cal_bar_close) - cid_min
        r_fin = np.isfinite(cal_r1h) & (cal_cidx >= 0) & (cal_cidx < n_blocks)
        if bool(np.any(r_fin)):
            r_vals = cal_r1h[r_fin]
            c_vals = cal_cidx[r_fin]
            sum_r2 = np.bincount(c_vals, weights=r_vals * r_vals, minlength=n_blocks)
            cnt_r = np.bincount(c_vals, minlength=n_blocks)
            ok_rv = block_has_close_bar & ts_ok & (cnt_r >= 6)
            rv_8h = np.where(ok_rv, np.sqrt(sum_r2 * (8.0 / np.where(ok_rv, cnt_r, 1.0))), np.nan)

    i_kl_perp = None
    if need_klp:
        i_kl_perp = np.full(n_blocks, np.nan, dtype=np.float64)
        v_na = pd.notna(vol_series).to_numpy(dtype=bool)
        tbv_na = pd.notna(tbv_series).to_numpy(dtype=bool)
        v_arr = vol_series.to_numpy(dtype=np.float64, na_value=np.nan)
        tbv_arr = tbv_series.to_numpy(dtype=np.float64, na_value=np.nan)
        corrupt_kl = (
            (v_na & ((~np.isfinite(v_arr)) | (v_arr < 0.0)))
            | (tbv_na & ((~np.isfinite(tbv_arr)) | (tbv_arr < 0.0)))
            | (v_na & tbv_na & np.isfinite(v_arr) & np.isfinite(tbv_arr) & (tbv_arr > 1.0001 * v_arr))
        )
        bar_cidx = _block_cid(bar_close_arr) - cid_min
        in_rng = (bar_cidx >= 0) & (bar_cidx < n_blocks)
        corrupt_8h = np.zeros(n_blocks, dtype=np.int64)
        c_mask = in_rng & corrupt_kl
        if bool(np.any(c_mask)):
            corrupt_8h = np.bincount(bar_cidx[c_mask], minlength=n_blocks)
        vp = in_rng & v_na & tbv_na & (~corrupt_kl)
        if bool(np.any(vp)):
            c_vp = bar_cidx[vp]
            valid_1h = np.bincount(c_vp, minlength=n_blocks)
            v_8h = np.bincount(c_vp, weights=v_arr[vp], minlength=n_blocks)
            tbv_8h = np.bincount(c_vp, weights=tbv_arr[vp], minlength=n_blocks)
            ok_kl = block_has_close_bar & ts_ok & (corrupt_8h == 0) & (valid_1h >= 4) & (v_8h > 0.0)
            safe_v = np.where(ok_kl, v_8h, 1.0)
            i_kl_perp = np.where(ok_kl, np.clip((2.0 * tbv_8h - v_8h) / safe_v, -1.0, 1.0), np.nan)

    return close_arr, sigma_eff, block_has_close_bar, r_8h, rv_8h, i_kl_perp


def _evaluate_decision(
    eval_c,
    mode,
    half_life,
    center_mode,
    sign_dir,
    min_venues,
    bybit_idx,
    need_spot,
    need_liq,
    need_liq_dir,
    need_ret,
    need_rv,
    need_klp,
    block_close_ts,
    x_spot,
    l_liq,
    s_liq,
    t_liq,
    r_8h,
    rv_8h,
    i_kl_perp,
    kernel_w,
    w_tot,
    tail_len,
):
    n_blocks = len(block_close_ts)
    if eval_c < 0 or eval_c >= n_blocks:
        return False, False, 0.0, 0.0, 0.0, 0.0

    max_lag = 3 * half_life
    cal_start = max(0, eval_c - W_90 + 1)
    ext_start = max(0, eval_c - W_90 + 1 - max_lag)
    ext_end = eval_c + 1
    ext_len = ext_end - ext_start
    cal_offset = cal_start - ext_start
    eval_close_ts = int(block_close_ts[eval_c])
    ts_ext = block_close_ts[ext_start:ext_end]
    ts_cal = ts_ext[cal_offset:]

    phi_spot = None
    if need_spot:
        x_ext = x_spot[ext_start:ext_end]
        x_cal = x_ext[cal_offset:]
        x_val = x_cal[np.isfinite(x_cal)]
        if len(x_val) < MIN_VALID_90:
            return False, False, 0.0, 0.0, 0.0, 0.0
        if center_mode == "med90":
            med_sp = float(np.median(x_val))
            sd_sp = float(np.std(x_val, ddof=1))
            scale_sp = max(sd_sp, FLOOR_SPOT)
            phi_spot = np.tanh((x_ext - med_sp) / (2.0 * scale_sp))
        else:
            rms_sp = float(np.sqrt(np.mean(x_val * x_val)))
            scale_sp = max(rms_sp, FLOOR_SPOT)
            phi_spot = np.tanh(x_ext / (2.0 * scale_sp))

    w_liq = None
    phi_l = None
    w_liq_unshifted = None
    active_liq_masked = []
    if need_liq:
        bybit_reset = eval_close_ts >= BYBIT_RESET_MS
        z_sum = np.zeros(ext_len, dtype=np.float64)
        z_cnt = np.zeros(ext_len, dtype=np.int64)
        pl_sum = np.zeros(ext_len, dtype=np.float64) if need_liq_dir else None
        un_sum = np.zeros(ext_len, dtype=np.float64) if mode == "unshifted" else None
        n_venues = len(t_liq)
        for v_idx in range(n_venues):
            t_ext = t_liq[v_idx][ext_start:ext_end]
            s_ext = s_liq[v_idx][ext_start:ext_end]
            l_ext = l_liq[v_idx][ext_start:ext_end]
            if v_idx == bybit_idx and bybit_reset:
                keep_post = ts_ext >= BYBIT_RESET_MS
                t_ext = np.where(keep_post, t_ext, np.nan)
                s_ext = np.where(keep_post, s_ext, np.nan)
                l_ext = np.where(keep_post, l_ext, np.nan)
            t_cal = t_ext[cal_offset:]
            val_m = np.isfinite(t_cal)
            if int(np.sum(val_m)) < MIN_VALID_VENUE:
                continue
            t_valid = t_cal[val_m]
            t_pos = t_valid[t_valid > 0.0]
            if len(t_pos) < MIN_POS_BLOCKS:
                continue
            s_v = float(np.median(t_pos))
            tau_cal = np.log1p(t_valid / s_v)
            sd_tau = float(np.std(tau_cal, ddof=1))
            if not (sd_tau > 1e-6):
                continue
            med_tau = float(np.median(tau_cal))
            scale_tau = max(sd_tau, FLOOR_TAU)
            tau_ext = np.log1p(t_ext / s_v)
            z_v = np.clip((tau_ext - med_tau) / scale_tau, -3.0, 3.0)
            fin_v = np.isfinite(z_v)
            z_cnt += fin_v.astype(np.int64)
            z_sum += np.where(fin_v, z_v, 0.0)
            if need_liq_dir:
                s_cal_v = s_ext[cal_offset:][val_m]
                l_cal_v = l_ext[cal_offset:][val_m]
                lam_cal = np.log1p(s_cal_v / s_v) - np.log1p(l_cal_v / s_v)
                rms_l = float(np.sqrt(np.mean(lam_cal * lam_cal)))
                scale_l = max(rms_l, FLOOR_L)
                lam_ext = np.log1p(s_ext / s_v) - np.log1p(l_ext / s_v)
                pl_v = np.tanh(lam_ext / (2.0 * scale_l))
                pl_sum += np.where(fin_v, pl_v, 0.0)
            if mode == "unshifted":
                rms_tau = float(np.sqrt(np.mean(tau_cal * tau_cal)))
                scale_m = max(rms_tau, FLOOR_TAU)
                ml_v = np.tanh(tau_ext / (2.0 * scale_m))
                un_sum += np.where(fin_v, ml_v, 0.0)
            active_liq_masked.append((t_ext, s_ext, l_ext))
        if len(active_liq_masked) < min_venues:
            return False, False, 0.0, 0.0, 0.0, 0.0
        ok_cnt = z_cnt >= min_venues
        safe_cnt = np.where(ok_cnt, z_cnt, 1)
        z_tau = np.where(ok_cnt, z_sum / safe_cnt, np.nan)
        w_liq = np.where(
            ok_cnt,
            1.0 / (1.0 + np.exp(-2.5 * (np.where(ok_cnt, z_tau, 0.0) - 1.0))),
            np.nan,
        )
        if need_liq_dir:
            phi_l = np.where(ok_cnt, pl_sum / safe_cnt, np.nan)
        if mode == "unshifted":
            w_liq_unshifted = np.where(ok_cnt, un_sum / safe_cnt, np.nan)

    phi_ret = None
    if need_ret:
        r_ext = r_8h[ext_start:ext_end]
        r_cal = r_ext[cal_offset:]
        r_val = r_cal[np.isfinite(r_cal)]
        if len(r_val) < MIN_VALID_90:
            return False, False, 0.0, 0.0, 0.0, 0.0
        rms_ret = float(np.sqrt(np.mean(r_val * r_val)))
        scale_ret = max(rms_ret, FLOOR_RET)
        phi_ret = np.tanh(r_ext / (2.0 * scale_ret))

    w_rvol = None
    if need_rv:
        rv_ext = rv_8h[ext_start:ext_end]
        rv_cal = rv_ext[cal_offset:]
        rv_m = np.isfinite(rv_cal)
        if int(np.sum(rv_m)) < MIN_VALID_90:
            return False, False, 0.0, 0.0, 0.0, 0.0
        rv_val = rv_cal[rv_m]
        rv_pos = rv_val[rv_val > 0.0]
        if len(rv_pos) < MIN_POS_BLOCKS:
            return False, False, 0.0, 0.0, 0.0, 0.0
        s_rv = float(np.median(rv_pos))
        u_cal = np.log1p(rv_val / s_rv)
        sd_u = float(np.std(u_cal, ddof=1))
        if not (sd_u > 1e-6):
            return False, False, 0.0, 0.0, 0.0, 0.0
        med_u = float(np.median(u_cal))
        scale_rv = max(sd_u, FLOOR_RV)
        u_ext = np.log1p(rv_ext / s_rv)
        z_rv = np.clip((u_ext - med_u) / scale_rv, -3.0, 3.0)
        rv_fin = np.isfinite(z_rv)
        w_rvol = np.where(
            rv_fin,
            1.0 / (1.0 + np.exp(-2.5 * (np.where(rv_fin, z_rv, 0.0) - 1.0))),
            np.nan,
        )

    phi_klp = None
    if need_klp:
        kl_ext = i_kl_perp[ext_start:ext_end]
        kl_cal = kl_ext[cal_offset:]
        kl_val = kl_cal[np.isfinite(kl_cal)]
        if len(kl_val) < MIN_VALID_90:
            return False, False, 0.0, 0.0, 0.0, 0.0
        med_kl = float(np.median(kl_val))
        sd_kl = float(np.std(kl_val, ddof=1))
        scale_kl = max(sd_kl, FLOOR_KL)
        phi_klp = np.tanh((kl_ext - med_kl) / (2.0 * scale_kl))

    if mode == "full" or mode == "sign_flip":
        q_ext = float(sign_dir) * phi_spot * w_liq
    elif mode == "confirm_only":
        both_fin = np.isfinite(phi_spot) & np.isfinite(w_liq) & np.isfinite(phi_l)
        q_ext = np.where(both_fin, np.where((phi_spot * phi_l) > 0.0, phi_spot * w_liq, 0.0), np.nan)
    elif mode == "absorb_only":
        both_fin = np.isfinite(phi_spot) & np.isfinite(w_liq) & np.isfinite(phi_l)
        q_ext = np.where(both_fin, np.where((phi_spot * phi_l) < 0.0, phi_spot * w_liq, 0.0), np.nan)
    elif mode == "spot_only":
        q_ext = phi_spot
    elif mode == "liq_dir_only":
        q_ext = phi_l
    elif mode == "unshifted":
        q_ext = phi_spot * w_liq_unshifted
    elif mode == "spot_x_rvol":
        q_ext = phi_spot * w_rvol
    elif mode == "kl_ret_rv":
        q_ext = phi_ret * w_rvol
    elif mode == "kl_perp_liq":
        q_ext = phi_klp * w_liq
    else:
        raise ValueError(f"Unknown mode: {mode}")

    q_fin = np.isfinite(q_ext)
    q_zero = np.where(q_fin, q_ext, 0.0)
    num_cal = np.convolve(q_zero, kernel_w, mode="full")[cal_offset:ext_len]
    den_cal = np.convolve(q_fin.astype(np.float64), kernel_w, mode="full")[cal_offset:ext_len]
    m_ok = q_fin[cal_offset:ext_len] & (ts_cal >= MEAN_START_MS) & (den_cal >= 0.50 * w_tot)
    m_cal = np.where(m_ok, num_cal / np.where(m_ok, den_cal, 1.0), np.nan)
    m_cur = float(m_cal[-1])
    if not math.isfinite(m_cur):
        return False, False, 0.0, 0.0, 0.0, 0.0
    m_valid = m_cal[np.isfinite(m_cal)]
    n_m = len(m_valid)
    if n_m < MIN_VALID_90:
        return False, False, 0.0, 0.0, 0.0, 0.0

    tail_start = max(0, eval_c - tail_len + 1)
    tail_slice = slice(tail_start, ext_end)
    tail_rel = slice(tail_start - ext_start, ext_len)

    spot_flat = _is_flat(x_spot[tail_slice]) if need_spot else False
    if need_liq:
        healthy_non_flat = 0
        for t_ext_m, s_ext_m, l_ext_m in active_liq_masked:
            if np.isfinite(t_ext_m[-1]):
                v_flat = _is_flat(t_ext_m[tail_rel])
                if (not v_flat) and need_liq_dir:
                    v_flat = _is_flat(s_ext_m[tail_rel] - l_ext_m[tail_rel])
                if not v_flat:
                    healthy_non_flat += 1
        liq_flat = healthy_non_flat < min_venues
    else:
        liq_flat = False
    ret_flat = _is_flat(r_8h[tail_slice]) if need_ret else False
    rv_flat = _is_flat(rv_8h[tail_slice]) if need_rv else False
    klp_flat = _is_flat(i_kl_perp[tail_slice]) if need_klp else False
    flat_db = spot_flat or liq_flat or ret_flat or rv_flat or klp_flat
    if flat_db:
        return True, True, 0.0, 0.0, 0.0, 0.0

    rms_m = float(np.sqrt(np.mean(m_valid * m_valid)))
    abs_valid = np.abs(m_valid)
    abs_cur = abs(m_cur)
    n_less = int(np.sum(abs_valid < (abs_cur - TIE_EPS)))
    n_eq = int(np.sum(np.abs(abs_valid - abs_cur) <= TIE_EPS))
    a_low = n_less / float(n_m)
    a_mid = (n_less + 0.5 * n_eq) / float(n_m)
    return True, False, m_cur, rms_m, a_low, a_mid


def target_weights(ctx, params):
    profile = params["profile"]
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    mode, half_life, spot_kind, liq_key, center_mode, sign_dir, delay_blocks = PROFILES[profile]
    active_symbols = [sym for sym in SYMBOLS if sym in ctx.symbols]
    if len(ctx.index) == 0 or len(active_symbols) == 0:
        return pd.DataFrame(index=ctx.index, columns=active_symbols, dtype=np.float64)

    need_spot = mode in {
        "full",
        "confirm_only",
        "absorb_only",
        "spot_only",
        "spot_x_rvol",
        "unshifted",
        "sign_flip",
    }
    need_liq = mode in {
        "full",
        "confirm_only",
        "absorb_only",
        "liq_dir_only",
        "kl_perp_liq",
        "unshifted",
        "sign_flip",
    }
    need_liq_dir = mode in {"confirm_only", "absorb_only", "liq_dir_only"}
    need_ret = mode == "kl_ret_rv"
    need_rv = mode in {"kl_ret_rv", "spot_x_rvol"}
    need_klp = mode == "kl_perp_liq"

    bar_start_arr = ctx.index.to_numpy(dtype=np.int64)
    bar_close_arr = bar_start_arr + BAR_MS
    n_bars = len(bar_start_arr)
    cid_min = int(_block_cid(bar_close_arr[0]))
    cid_max = int(_block_cid(bar_close_arr[-1]))
    n_blocks = cid_max - cid_min + 1
    block_close_ts = (np.arange(n_blocks, dtype=np.int64) + cid_min) * BLOCK_MS

    close_list = []
    sigma_eff_list = []
    block_has_close_bar_list = []
    r_8h_list = []
    rv_8h_list = []
    i_kl_perp_list = []
    for sym in active_symbols:
        vol_s = ctx.volume[sym] if need_klp else None
        tbv_s = ctx.taker_buy_volume[sym] if need_klp else None
        c_arr, sig_arr, bhcb, r8, rv8, ikl = _build_kline_features(
            ctx.close[sym],
            vol_s,
            tbv_s,
            bar_start_arr,
            bar_close_arr,
            cid_min,
            block_close_ts,
            need_ret,
            need_rv,
            need_klp,
        )
        close_list.append(c_arr)
        sigma_eff_list.append(sig_arr)
        block_has_close_bar_list.append(bhcb)
        r_8h_list.append(r8)
        rv_8h_list.append(rv8)
        i_kl_perp_list.append(ikl)

    sym_map = {sym: i for i, sym in enumerate(active_symbols)}

    if need_spot:
        hb_buy_df = ctx.hyblock("hb_buy_volume")
        hb_sell_df = ctx.hyblock("hb_sell_volume")
        x_spot_list = _build_spot_series(
            hb_buy_df,
            hb_sell_df,
            spot_kind,
            sym_map,
            bar_close_arr,
            cid_min,
            block_close_ts,
            block_has_close_bar_list,
        )
    else:
        x_spot_list = [None for _ in active_symbols]

    if need_liq:
        if liq_key == "core3":
            venue_list = ["binance_perp_stable", "bybit_perp_coin", "okx_perp_coin"]
            min_venues = 2
            bybit_idx = 1
        elif liq_key == "binance_only":
            venue_list = ["binance_perp_stable"]
            min_venues = 1
            bybit_idx = -1
        else:
            raise ValueError(f"Unknown liq_venues: {liq_key}")
        hb_liq_df = ctx.hyblock("hb_liquidation")
        l_liq_list, s_liq_list, t_liq_list = _build_liq_series(
            hb_liq_df,
            venue_list,
            sym_map,
            bar_close_arr,
            cid_min,
            block_close_ts,
            block_has_close_bar_list,
        )
    else:
        min_venues = 0
        bybit_idx = -1
        l_liq_list = [None for _ in active_symbols]
        s_liq_list = [None for _ in active_symbols]
        t_liq_list = [None for _ in active_symbols]

    max_lag = 3 * half_life
    kernel_w = np.power(2.0, -np.arange(max_lag + 1, dtype=np.float64) / float(half_life))
    w_tot = float(np.sum(kernel_w))
    tail_len = max(15, 2 * half_life)
    disp_floor = 0.025 / math.sqrt(float(half_life) / 6.0)

    weights = {}
    for s_idx, sym in enumerate(active_symbols):
        out = np.zeros(n_bars, dtype=np.float64)
        close_arr = close_list[s_idx]
        sigma_eff = sigma_eff_list[s_idx]
        x_spot = x_spot_list[s_idx]
        l_liq = l_liq_list[s_idx]
        s_liq = s_liq_list[s_idx]
        t_liq = t_liq_list[s_idx]
        r_8h = r_8h_list[s_idx]
        rv_8h = rv_8h_list[s_idx]
        i_kl_perp = i_kl_perp_list[s_idx]

        dir_state = 0
        locked_w = 0.0
        locked_sigma = float("nan")
        last_valid_dec_ts = None

        for t in range(n_bars):
            close_t = float(close_arr[t])
            if (not math.isfinite(close_t)) or (close_t <= 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = float("nan")
                last_valid_dec_ts = None
                out[t] = 0.0
                continue

            bar_close_t = int(bar_close_arr[t])
            sig_t = float(sigma_eff[t])
            fresh = False

            if (bar_close_t % BLOCK_MS == 0) and (bar_close_t >= ACTIVE_START_MS):
                eval_c = int(_block_cid(bar_close_t)) - cid_min - delay_blocks
                sig_valid, flat_db, m_cur, rms_m, a_low, a_mid = _evaluate_decision(
                    eval_c,
                    mode,
                    half_life,
                    center_mode,
                    sign_dir,
                    min_venues,
                    bybit_idx,
                    need_spot,
                    need_liq,
                    need_liq_dir,
                    need_ret,
                    need_rv,
                    need_klp,
                    block_close_ts,
                    x_spot,
                    l_liq,
                    s_liq,
                    t_liq,
                    r_8h,
                    rv_8h,
                    i_kl_perp,
                    kernel_w,
                    w_tot,
                    tail_len,
                )
                if sig_valid:
                    last_valid_dec_ts = bar_close_t
                    if flat_db:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = float("nan")
                    else:
                        abs_cur = abs(m_cur)
                        disp_ok = (rms_m > 1e-6) and (abs_cur >= max(0.50 * rms_m, disp_floor))
                        want_long = (m_cur > 0.0) and (a_low >= 0.75) and disp_ok
                        want_short = (m_cur < 0.0) and (a_low >= 0.75) and disp_ok
                        if dir_state == 1 and (not want_short):
                            if (m_cur <= 0.0) or (a_mid <= 0.40) or (abs_cur <= 0.25 * rms_m):
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = float("nan")
                        elif dir_state == -1 and (not want_long):
                            if (m_cur >= 0.0) or (a_mid <= 0.40) or (abs_cur <= 0.25 * rms_m):
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = float("nan")
                        if (dir_state == 1 and want_short) or (dir_state == -1 and want_long):
                            if math.isfinite(sig_t):
                                dir_state = -dir_state
                                eff_e = max(sig_t, V_FLR)
                                locked_w = min(W_CAP, V_TGT / eff_e)
                                locked_sigma = eff_e
                                fresh = True
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = float("nan")
                        elif dir_state == 0 and (want_long or want_short):
                            if math.isfinite(sig_t):
                                dir_state = 1 if want_long else -1
                                eff_e = max(sig_t, V_FLR)
                                locked_w = min(W_CAP, V_TGT / eff_e)
                                locked_sigma = eff_e
                                fresh = True

            if dir_state != 0:
                if (last_valid_dec_ts is None) or ((bar_close_t - last_valid_dec_ts) // BLOCK_MS >= 4):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = float("nan")

            if (dir_state != 0) and (not fresh) and math.isfinite(sig_t):
                eff_now = max(sig_t, V_FLR)
                if eff_now >= 1.50 * locked_sigma:
                    locked_w = min(
                        locked_w,
                        min(W_CAP, V_TGT / eff_now),
                        locked_w * (locked_sigma / eff_now),
                    )
                    locked_sigma = eff_now

            out[t] = float(dir_state) * locked_w

        weights[sym] = out

    gross = np.zeros(n_bars, dtype=np.float64)
    for sym in active_symbols:
        gross += np.abs(weights[sym])
    over = gross > LEVERAGE
    if bool(np.any(over)):
        scale = np.where(over, LEVERAGE / np.where(over, gross, 1.0), 1.0)
        for sym in active_symbols:
            weights[sym] = weights[sym] * scale

    return pd.DataFrame(weights, index=ctx.index, columns=active_symbols, dtype=np.float64)
