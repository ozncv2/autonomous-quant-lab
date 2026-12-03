import math
import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
DATASETS = ["hb_buy_volume@binance_spot", "hb_liquidation", "hb_sell_volume@binance_spot"]
LEVERAGE = 1.0

BAR_MS = 3600000
BLOCK_MS = 28800000
MIN_MS = 60000
RAW_START_MS = 1703030400000
MEAN_START_MS = 1704067200000
ACTIVE_START_MS = 1711929600000
BYBIT_RESET_MS = 1740096000000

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
ANNUAL_FACTOR = math.sqrt(8760.0)

SPOT_BUCKETS = {
    "bucket_1": 0,
    "bucket_2": 1,
    "bucket_3": 2,
    "bucket_4": 3,
    "bucket_5": 4,
    "bucket_6": 5,
    "bucket_7": 6,
}

LIQ_VARIANTS = {
    "1": 0,
    "2": 1,
    "3": 2,
    "4": 3,
    "5": 4,
    "6": 5,
    "7": 6,
}

SPOT_EXCHANGE = {"binance_spot": 1}
CORE3_VENUES = ("binance_perp_stable", "bybit_perp_coin", "okx_perp_coin")
BINANCE_ONLY_VENUES = ("binance_perp_stable",)

SPOT_MODES = frozenset(("full", "confirm_only", "absorb_only", "spot_only", "spot_x_rvol", "unshifted", "sign_flip"))
LIQ_MODES = frozenset(("full", "confirm_only", "absorb_only", "liq_dir_only", "kl_perp_liq", "unshifted", "sign_flip"))
LIQ_DIR_MODES = frozenset(("confirm_only", "absorb_only", "liq_dir_only"))
RV_MODES = frozenset(("kl_ret_rv", "spot_x_rvol"))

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
    if len(avail) == 0 or len(bar_close_arr) == 0:
        return np.zeros(len(avail), dtype=bool), np.zeros(len(avail), dtype=np.int64)
    valid_range = (avail > 0) & (avail <= bar_close_arr[-1])
    safe_avail = np.where(valid_range, avail, 1)
    idx = np.minimum(np.searchsorted(bar_close_arr, safe_avail, side="left"), len(bar_close_arr) - 1)
    cid_row = _block_cid(safe_avail)
    ok = valid_range & (avail <= bar_close_arr[idx]) & (_block_cid(bar_close_arr[idx]) == cid_row)
    return ok, cid_row


def _is_flat(arr):
    valid = arr[np.isfinite(arr)]
    if len(valid) < 2:
        return False
    return float(np.max(valid) - np.min(valid)) <= FLAT_EPS


def _slice_window(arr, eval_c, length):
    start = eval_c - length + 1
    if start >= 0:
        return arr[start : eval_c + 1]
    out = np.full(length, np.nan, dtype=np.float64)
    if eval_c >= 0:
        out[-start:] = arr[0 : eval_c + 1]
    return out


def _slice_ts_window(block_close_ts, eval_c, length):
    start = eval_c - length + 1
    if start >= 0:
        return block_close_ts[start : eval_c + 1]
    eval_ts = int(block_close_ts[eval_c])
    return eval_ts - np.arange(length - 1, -1, -1, dtype=np.int64) * BLOCK_MS


def _map_str_codes(series, mapping):
    n = len(series)
    if n == 0:
        return np.zeros(0, dtype=np.int16)
    if isinstance(series.dtype, pd.CategoricalDtype):
        lut = np.asarray([mapping.get(str(c), -1) for c in series.cat.categories], dtype=np.int16)
        raw_codes = series.cat.codes.to_numpy(copy=False)
        if len(lut) == 0:
            return np.full(n, -1, dtype=np.int16)
        return np.where(raw_codes >= 0, lut[np.maximum(raw_codes, 0)], -1)
    if pd.api.types.is_integer_dtype(series.dtype):
        mapped = series.astype(str).map(mapping)
    else:
        mapped = series.map(mapping)
    return mapped.fillna(-1).to_numpy(dtype=np.int16)


def _extract_float_and_notna(series, mask):
    dt = series.dtype
    if dt == np.float64 or dt == np.float32:
        arr = series.to_numpy(copy=False)[mask].astype(np.float64, copy=False)
        return arr, ~np.isnan(arr)
    if dt in (np.int64, np.int32, np.int16, np.int8, np.uint64, np.uint32, np.uint16, np.uint8):
        arr = series.to_numpy(copy=False)[mask].astype(np.float64)
        return arr, np.ones(len(arr), dtype=bool)
    sub = series.iloc[mask]
    notna = pd.notna(sub).to_numpy(dtype=bool)
    arr = pd.to_numeric(sub, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    return arr, notna


def _extract_int64_and_valid(series, mask):
    dt = series.dtype
    if dt in (np.int64, np.int32, np.int16, np.int8, np.uint64, np.uint32, np.uint16, np.uint8):
        arr = series.to_numpy(copy=False)[mask].astype(np.int64, copy=False)
        return arr, np.ones(len(arr), dtype=bool)
    sub = series.iloc[mask]
    num = pd.to_numeric(sub, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    ok = np.isfinite(num)
    arr = np.where(ok, num, 0.0).astype(np.int64)
    return arr, ok


def _sort_dedup_indices(avail, ts, key):
    n = len(avail)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    a0 = avail[:-1]
    a1 = avail[1:]
    is_sorted = bool(np.all((a1 > a0) | ((a1 == a0) & (ts[1:] >= ts[:-1]))))
    if is_sorted:
        if bool(np.all(key[1:] > key[:-1])):
            return np.arange(n, dtype=np.int64)
        keep = ~pd.Series(key).duplicated(keep="last").to_numpy()
        return np.flatnonzero(keep)
    o1 = np.argsort(ts, kind="mergesort")
    o2 = np.argsort(avail[o1], kind="mergesort")
    order = o1[o2]
    k_sorted = key[order]
    if bool(np.all(k_sorted[1:] > k_sorted[:-1])):
        return order
    keep = ~pd.Series(k_sorted).duplicated(keep="last").to_numpy()
    return order[keep]


def _prep_spot_side(df, sym_code, ex_ok, var_code, sym_idx, val_col, bar_close_arr, cid_min, n_blocks):
    n_slots = n_blocks * 481
    empty_i = np.zeros(0, dtype=np.int64)
    empty_f = np.zeros(0, dtype=np.float64)
    empty_v = np.zeros(0, dtype=np.int16)
    if df is None or len(df) == 0:
        return (
            np.zeros(n_blocks, dtype=np.int64),
            np.zeros(n_slots, dtype=bool),
            np.zeros(n_slots, dtype=bool),
            empty_i,
            empty_i,
            empty_v,
            empty_f,
        )
    mask = ex_ok & (var_code >= 0) & (sym_code == sym_idx)
    if not np.any(mask):
        return (
            np.zeros(n_blocks, dtype=np.int64),
            np.zeros(n_slots, dtype=bool),
            np.zeros(n_slots, dtype=bool),
            empty_i,
            empty_i,
            empty_v,
            empty_f,
        )
    avail, avail_ok = _extract_int64_and_valid(df["available_ts"], mask)
    ts, ts_ok = _extract_int64_and_valid(df["ts"], mask)
    val, val_notna = _extract_float_and_notna(df[val_col], mask)
    vcode = var_code[mask]

    ok_block, cid_row = _causal_same_block_filter(np.where(avail_ok, avail, 0), bar_close_arr)
    ok_all = avail_ok & ok_block
    if not np.any(ok_all):
        return (
            np.zeros(n_blocks, dtype=np.int64),
            np.zeros(n_slots, dtype=bool),
            np.zeros(n_slots, dtype=bool),
            empty_i,
            empty_i,
            empty_v,
            empty_f,
        )
    avail = avail[ok_all]
    ts = np.where(ts_ok[ok_all], ts[ok_all], 0)
    val = val[ok_all]
    val_notna = val_notna[ok_all]
    vcode = vcode[ok_all]
    cid_row = cid_row[ok_all]

    dedup_key = avail * 8 + vcode.astype(np.int64)
    keep_idx = _sort_dedup_indices(avail, ts, dedup_key)
    avail = avail[keep_idx]
    val = val[keep_idx]
    val_notna = val_notna[keep_idx]
    vcode = vcode[keep_idx]
    cid_row = cid_row[keep_idx]

    corrupt_row = val_notna & ((~np.isfinite(val)) | (val < 0.0))
    b_idx = cid_row - cid_min
    corrupt_8h = np.bincount(b_idx[corrupt_row], minlength=n_blocks)

    slot = (avail // MIN_MS) - (cid_row - 1) * 480
    flat_key = b_idx * 481 + slot

    g_live = np.zeros(n_slots, dtype=bool)
    g_live[flat_key] = True

    finite_nonneg = (~corrupt_row) & np.isfinite(val)
    pos_slot = np.zeros(n_slots, dtype=bool)
    pos_mask = finite_nonneg & (val > 0.0)
    if np.any(pos_mask):
        pos_slot[flat_key[pos_mask]] = True

    clean_val = np.where(finite_nonneg, val, 0.0)
    return corrupt_8h, g_live, pos_slot, flat_key, b_idx, vcode, clean_val


def _build_spot_series(
    buy_pack,
    sell_pack,
    sym_idx,
    spot_kind,
    bar_close_arr,
    cid_min,
    n_blocks,
    block_close_ts,
    block_has_close_bar,
):
    buy_df, buy_sym, buy_ex, buy_var = buy_pack
    sell_df, sell_sym, sell_ex, sell_var = sell_pack

    corrupt_b, g_buy, pos_buy_slot, fk_b, bi_b, vc_b, cv_b = _prep_spot_side(
        buy_df, buy_sym, buy_ex, buy_var, sym_idx, "buy_volume", bar_close_arr, cid_min, n_blocks
    )
    corrupt_s, g_sell, pos_sell_slot, fk_s, bi_s, vc_s, cv_s = _prep_spot_side(
        sell_df, sell_sym, sell_ex, sell_var, sym_idx, "sell_volume", bar_close_arr, cid_min, n_blocks
    )

    g_common = g_buy & g_sell
    n_common_min = g_common.reshape(n_blocks, 481).sum(axis=1)
    pos_buy_min = (g_common & pos_buy_slot).reshape(n_blocks, 481).sum(axis=1)
    pos_sell_min = (g_common & pos_sell_slot).reshape(n_blocks, 481).sum(axis=1)

    in_cb = g_common[fk_b] if len(fk_b) > 0 else np.zeros(0, dtype=bool)
    is_lb = vc_b >= 3
    m_bl = in_cb & is_lb
    m_bs = in_cb & (~is_lb)
    b_large = np.bincount(bi_b[m_bl], weights=cv_b[m_bl], minlength=n_blocks)
    b_small = np.bincount(bi_b[m_bs], weights=cv_b[m_bs], minlength=n_blocks)

    in_cs = g_common[fk_s] if len(fk_s) > 0 else np.zeros(0, dtype=bool)
    is_ls = vc_s >= 3
    m_sl = in_cs & is_ls
    m_ss = in_cs & (~is_ls)
    s_large = np.bincount(bi_s[m_sl], weights=cv_s[m_sl], minlength=n_blocks)
    s_small = np.bincount(bi_s[m_ss], weights=cv_s[m_ss], minlength=n_blocks)

    max_pos = np.maximum(pos_buy_min, pos_sell_min)
    healthy = (
        block_has_close_bar
        & (corrupt_b == 0)
        & (corrupt_s == 0)
        & (n_common_min >= 240)
        & (pos_buy_min >= 240)
        & (pos_sell_min >= 240)
        & (np.abs(pos_buy_min - pos_sell_min) <= 0.15 * max_pos)
        & (block_close_ts >= RAW_START_MS)
    )

    x_spot = np.full(n_blocks, np.nan, dtype=np.float64)
    if spot_kind == "cohort_gap":
        dl = b_large + s_large
        ds = b_small + s_small
        ok = healthy & (dl > 0.0) & (ds > 0.0)
        x_spot[ok] = ((b_large[ok] - s_large[ok]) / dl[ok]) - ((b_small[ok] - s_small[ok]) / ds[ok])
    elif spot_kind == "all_1_7":
        ba = b_large + b_small
        sa = s_large + s_small
        da = ba + sa
        ok = healthy & (da > 0.0)
        x_spot[ok] = (ba[ok] - sa[ok]) / da[ok]
    elif spot_kind == "neg_small":
        ds = b_small + s_small
        ok = healthy & (ds > 0.0)
        x_spot[ok] = -((b_small[ok] - s_small[ok]) / ds[ok])
    elif spot_kind == "pos_large":
        dl = b_large + s_large
        ok = healthy & (dl > 0.0)
        x_spot[ok] = (b_large[ok] - s_large[ok]) / dl[ok]
    return x_spot


def _build_liq_venues(
    liq_pack,
    sym_idx,
    venue_list,
    bar_close_arr,
    cid_min,
    n_blocks,
    block_close_ts,
    block_has_close_bar,
):
    liq_df, liq_sym, liq_ex, liq_var = liq_pack
    n_slots = n_blocks * 481
    result = []
    for v_idx, v_name in enumerate(venue_list):
        nan_arr = np.full(n_blocks, np.nan, dtype=np.float64)
        if liq_df is None or len(liq_df) == 0:
            result.append((v_name, nan_arr.copy(), nan_arr.copy(), nan_arr.copy()))
            continue
        mask = (liq_sym == sym_idx) & (liq_ex == v_idx) & (liq_var >= 0)
        if not np.any(mask):
            result.append((v_name, nan_arr.copy(), nan_arr.copy(), nan_arr.copy()))
            continue
        avail, avail_ok = _extract_int64_and_valid(liq_df["available_ts"], mask)
        ts, ts_ok = _extract_int64_and_valid(liq_df["ts"], mask)
        l_val, l_notna = _extract_float_and_notna(liq_df["long_liquidation"], mask)
        s_val, s_notna = _extract_float_and_notna(liq_df["short_liquidation"], mask)
        vcode = liq_var[mask]

        ok_block, cid_row = _causal_same_block_filter(np.where(avail_ok, avail, 0), bar_close_arr)
        ok_all = avail_ok & ok_block
        if not np.any(ok_all):
            result.append((v_name, nan_arr.copy(), nan_arr.copy(), nan_arr.copy()))
            continue
        avail = avail[ok_all]
        ts = np.where(ts_ok[ok_all], ts[ok_all], 0)
        l_val = l_val[ok_all]
        l_notna = l_notna[ok_all]
        s_val = s_val[ok_all]
        s_notna = s_notna[ok_all]
        vcode = vcode[ok_all]
        cid_row = cid_row[ok_all]

        dedup_key = avail * 8 + vcode.astype(np.int64)
        keep_idx = _sort_dedup_indices(avail, ts, dedup_key)
        avail = avail[keep_idx]
        l_val = l_val[keep_idx]
        l_notna = l_notna[keep_idx]
        s_val = s_val[keep_idx]
        s_notna = s_notna[keep_idx]
        cid_row = cid_row[keep_idx]

        corrupt_row = (l_notna & (~np.isfinite(l_val))) | (s_notna & (~np.isfinite(s_val)))
        b_idx = cid_row - cid_min
        corrupt_8h = np.bincount(b_idx[corrupt_row], minlength=n_blocks)

        slot = (avail // MIN_MS) - (cid_row - 1) * 480
        flat_key = b_idx * 481 + slot
        present_slot = np.zeros(n_slots, dtype=bool)
        present_slot[flat_key] = True
        distinct_min = present_slot.reshape(n_blocks, 481).sum(axis=1)

        l_clean = np.where((~corrupt_row) & np.isfinite(l_val), np.abs(l_val), 0.0)
        s_clean = np.where((~corrupt_row) & np.isfinite(s_val), np.abs(s_val), 0.0)
        l_sum = np.bincount(b_idx, weights=l_clean, minlength=n_blocks)
        s_sum = np.bincount(b_idx, weights=s_clean, minlength=n_blocks)

        healthy = (
            block_has_close_bar
            & (corrupt_8h == 0)
            & (distinct_min >= 240)
            & (block_close_ts >= RAW_START_MS)
        )
        l_out = np.where(healthy, l_sum, np.nan)
        s_out = np.where(healthy, s_sum, np.nan)
        t_out = np.where(healthy, s_sum + l_sum, np.nan)
        result.append((v_name, t_out, s_out, l_out))
    return result


def _build_kl_perp_series(ctx, sym, cid_bar, cid_min, n_blocks, block_close_ts, block_has_close_bar):
    all_mask = slice(None)
    v_num, v_notna = _extract_float_and_notna(ctx.volume[sym], all_mask)
    tbv_num, tbv_notna = _extract_float_and_notna(ctx.taker_buy_volume[sym], all_mask)

    v_fin = v_notna & np.isfinite(v_num)
    tbv_fin = tbv_notna & np.isfinite(tbv_num)
    corrupt_bar = (
        (v_notna & ((~np.isfinite(v_num)) | (v_num < 0.0)))
        | (tbv_notna & ((~np.isfinite(tbv_num)) | (tbv_num < 0.0)))
        | (v_fin & tbv_fin & (tbv_num > 1.0001 * v_num))
    )
    valid_bar = v_fin & tbv_fin & (~corrupt_bar)

    b_idx = cid_bar - cid_min
    corrupt_8h = np.bincount(b_idx[corrupt_bar], minlength=n_blocks)
    valid_1h = np.bincount(b_idx[valid_bar], minlength=n_blocks)
    v_8h = np.bincount(b_idx[valid_bar], weights=v_num[valid_bar], minlength=n_blocks)
    tbv_8h = np.bincount(b_idx[valid_bar], weights=tbv_num[valid_bar], minlength=n_blocks)

    ok = (
        block_has_close_bar
        & (corrupt_8h == 0)
        & (valid_1h >= 4)
        & (v_8h > 0.0)
        & (block_close_ts >= RAW_START_MS)
    )
    out = np.full(n_blocks, np.nan, dtype=np.float64)
    out[ok] = np.clip((2.0 * tbv_8h[ok] - v_8h[ok]) / v_8h[ok], -1.0, 1.0)
    return out


def _build_close_and_vol(ctx, sym, bar_ts_arr, bar_close_arr, cid_bar, cid_min, n_blocks, block_close_ts, need_ret, need_rv):
    close_vals, close_notna = _extract_float_and_notna(ctx.close[sym], slice(None))
    close_ok = close_notna & np.isfinite(close_vals) & (close_vals > 0.0)

    t0 = int(np.min(bar_ts_arr))
    t_end = int(np.max(bar_ts_arr))
    n_cal_1h = (t_end - t0) // BAR_MS + 1
    pos_1h = (bar_ts_arr - t0) // BAR_MS
    aligned_1h = ((bar_ts_arr - t0) % BAR_MS) == 0

    cal_close = np.full(n_cal_1h, np.nan, dtype=np.float64)
    put_mask = close_ok & aligned_1h
    cal_close[pos_1h[put_mask]] = close_vals[put_mask]

    cal_r1h = np.full(n_cal_1h, np.nan, dtype=np.float64)
    if n_cal_1h > 1:
        vp = np.isfinite(cal_close[1:]) & np.isfinite(cal_close[:-1])
        r_step = np.full(n_cal_1h - 1, np.nan, dtype=np.float64)
        r_step[vp] = np.log(cal_close[1:][vp] / cal_close[:-1][vp])
        cal_r1h[1:] = r_step

    s_r1h = pd.Series(cal_r1h)
    sig2_cal = s_r1h.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ANNUAL_FACTOR
    sig20_cal = s_r1h.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ANNUAL_FACTOR

    pos_safe = np.clip(pos_1h, 0, n_cal_1h - 1)
    s2 = np.where(aligned_1h, sig2_cal[pos_safe], np.nan)
    s20 = np.where(aligned_1h, sig20_cal[pos_safe], np.nan)
    sigma_eff = np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)

    block_has_close_bar = np.zeros(n_blocks, dtype=bool)
    close_8h = np.full(n_blocks, np.nan, dtype=np.float64)
    is_blk_close = close_ok & ((bar_close_arr % BLOCK_MS) == 0)
    if np.any(is_blk_close):
        blk_idx = cid_bar[is_blk_close] - cid_min
        block_has_close_bar[blk_idx] = True
        close_8h[blk_idx] = close_vals[is_blk_close]

    r_8h = None
    if need_ret:
        r_8h = np.full(n_blocks, np.nan, dtype=np.float64)
        if n_blocks > 1:
            vp8 = block_has_close_bar[1:] & block_has_close_bar[:-1]
            r8_step = np.full(n_blocks - 1, np.nan, dtype=np.float64)
            r8_step[vp8] = np.log(close_8h[1:][vp8] / close_8h[:-1][vp8])
            r_8h[1:] = r8_step
        r_8h[block_close_ts < RAW_START_MS] = np.nan

    rv_8h = None
    if need_rv:
        r_pres = np.where(aligned_1h, cal_r1h[pos_safe], np.nan)
        ok_r = np.isfinite(r_pres)
        b_idx = cid_bar[ok_r] - cid_min
        cnt_r = np.bincount(b_idx, minlength=n_blocks)
        ssq_r = np.bincount(b_idx, weights=r_pres[ok_r] * r_pres[ok_r], minlength=n_blocks)
        rv_8h = np.full(n_blocks, np.nan, dtype=np.float64)
        ok_rv = block_has_close_bar & (cnt_r >= 6) & (block_close_ts >= RAW_START_MS)
        rv_8h[ok_rv] = np.sqrt(ssq_r[ok_rv] * (8.0 / cnt_r[ok_rv]))

    return close_ok, sigma_eff, block_has_close_bar, r_8h, rv_8h


def _evaluate_decision(
    eval_c,
    mode,
    h_val,
    center_mode,
    sign_dir,
    min_venues,
    need_spot,
    need_liq,
    need_liq_dir,
    need_ret,
    need_rv,
    need_klp,
    w_kern,
    w_min,
    tail_len,
    block_close_ts,
    x_spot,
    liq_venues,
    r_8h,
    rv_8h,
    i_kl_perp,
):
    if eval_c < 0:
        return False, 0.0, 0.0, False, 0.0, 0.0

    n_lags = 3 * h_val
    ext_len = W_90 + n_lags
    ts_ext = _slice_ts_window(block_close_ts, eval_c, ext_len)
    ts_cal = ts_ext[n_lags:]
    eval_close_ts = int(block_close_ts[eval_c])

    phi_spot = None
    sp_ext = None
    if need_spot:
        sp_ext = _slice_window(x_spot, eval_c, ext_len)
        sp_cal = sp_ext[n_lags:]
        valid_sp = sp_cal[np.isfinite(sp_cal)]
        if len(valid_sp) < MIN_VALID_90:
            return False, 0.0, 0.0, False, 0.0, 0.0
        if center_mode == "zero":
            rms_sp = float(np.sqrt(np.mean(valid_sp * valid_sp)))
            scale_sp = max(rms_sp, FLOOR_SPOT)
            phi_spot = np.tanh(sp_ext / (2.0 * scale_sp))
        else:
            med_sp = float(np.median(valid_sp))
            sd_sp = float(np.std(valid_sp, ddof=1))
            scale_sp = max(sd_sp, FLOOR_SPOT)
            phi_spot = np.tanh((sp_ext - med_sp) / (2.0 * scale_sp))

    w_liq = None
    phi_l = None
    w_liq_unshifted = None
    active_venue_raw = []
    if need_liq:
        z_sum = np.zeros(ext_len, dtype=np.float64)
        z_cnt = np.zeros(ext_len, dtype=np.int64)
        phi_l_sum = np.zeros(ext_len, dtype=np.float64) if need_liq_dir else None
        m_liq_sum = np.zeros(ext_len, dtype=np.float64) if mode == "unshifted" else None
        reset_bybit = eval_close_ts >= BYBIT_RESET_MS
        mask_pre_reset = (ts_ext < BYBIT_RESET_MS) if reset_bybit else None

        for v_name, t_arr, s_arr, l_arr in liq_venues:
            t_ext = _slice_window(t_arr, eval_c, ext_len)
            s_ext = _slice_window(s_arr, eval_c, ext_len)
            l_ext = _slice_window(l_arr, eval_c, ext_len)
            if reset_bybit and v_name == "bybit_perp_coin":
                t_ext = np.where(mask_pre_reset, np.nan, t_ext)
                s_ext = np.where(mask_pre_reset, np.nan, s_ext)
                l_ext = np.where(mask_pre_reset, np.nan, l_ext)

            t_cal = t_ext[n_lags:]
            vm = np.isfinite(t_cal)
            if int(np.sum(vm)) < MIN_VALID_VENUE:
                continue
            t_valid = t_cal[vm]
            pos_t = t_valid[t_valid > 0.0]
            if len(pos_t) < MIN_POS_BLOCKS:
                continue
            s_v = float(np.median(pos_t))

            fin_ext = np.isfinite(t_ext)
            tau_ext = np.full(ext_len, np.nan, dtype=np.float64)
            tau_ext[fin_ext] = np.log1p(t_ext[fin_ext] / s_v)
            tau_cal_valid = tau_ext[n_lags:][vm]
            sd_tau = float(np.std(tau_cal_valid, ddof=1))
            if not (sd_tau > 1e-6):
                continue

            active_venue_raw.append((t_ext, s_ext, l_ext))
            med_tau = float(np.median(tau_cal_valid))
            z_v = np.clip((tau_ext - med_tau) / max(sd_tau, FLOOR_TAU), -3.0, 3.0)
            z_sum[fin_ext] += z_v[fin_ext]
            z_cnt[fin_ext] += 1

            if need_liq_dir:
                lam_ext = np.full(ext_len, np.nan, dtype=np.float64)
                lam_ext[fin_ext] = np.log1p(s_ext[fin_ext] / s_v) - np.log1p(l_ext[fin_ext] / s_v)
                lam_cal_valid = lam_ext[n_lags:][vm]
                rms_l = float(np.sqrt(np.mean(lam_cal_valid * lam_cal_valid)))
                phi_lv = np.tanh(lam_ext / (2.0 * max(rms_l, FLOOR_L)))
                phi_l_sum[fin_ext] += phi_lv[fin_ext]

            if mode == "unshifted":
                rms_tau = float(np.sqrt(np.mean(tau_cal_valid * tau_cal_valid)))
                m_v = np.tanh(tau_ext / (2.0 * max(rms_tau, FLOOR_TAU)))
                m_liq_sum[fin_ext] += m_v[fin_ext]

        if len(active_venue_raw) < min_venues:
            return False, 0.0, 0.0, False, 0.0, 0.0

        ok_k = z_cnt >= min_venues
        z_tau = np.full(ext_len, np.nan, dtype=np.float64)
        z_tau[ok_k] = z_sum[ok_k] / z_cnt[ok_k]
        w_liq = np.full(ext_len, np.nan, dtype=np.float64)
        w_liq[ok_k] = 1.0 / (1.0 + np.exp(-2.5 * (z_tau[ok_k] - 1.0)))

        if need_liq_dir:
            phi_l = np.full(ext_len, np.nan, dtype=np.float64)
            phi_l[ok_k] = phi_l_sum[ok_k] / z_cnt[ok_k]

        if mode == "unshifted":
            w_liq_unshifted = np.full(ext_len, np.nan, dtype=np.float64)
            w_liq_unshifted[ok_k] = m_liq_sum[ok_k] / z_cnt[ok_k]

    phi_ret = None
    ret_ext = None
    if need_ret:
        ret_ext = _slice_window(r_8h, eval_c, ext_len)
        ret_cal = ret_ext[n_lags:]
        valid_ret = ret_cal[np.isfinite(ret_cal)]
        if len(valid_ret) < MIN_VALID_90:
            return False, 0.0, 0.0, False, 0.0, 0.0
        rms_ret = float(np.sqrt(np.mean(valid_ret * valid_ret)))
        phi_ret = np.tanh(ret_ext / (2.0 * max(rms_ret, FLOOR_RET)))

    w_rvol = None
    rv_ext = None
    if need_rv:
        rv_ext = _slice_window(rv_8h, eval_c, ext_len)
        rv_cal = rv_ext[n_lags:]
        vm_rv = np.isfinite(rv_cal)
        if int(np.sum(vm_rv)) < MIN_VALID_90:
            return False, 0.0, 0.0, False, 0.0, 0.0
        rv_valid = rv_cal[vm_rv]
        pos_rv = rv_valid[rv_valid > 0.0]
        if len(pos_rv) < MIN_POS_BLOCKS:
            return False, 0.0, 0.0, False, 0.0, 0.0
        s_rv = float(np.median(pos_rv))
        fin_rv = np.isfinite(rv_ext)
        u_rv_ext = np.full(ext_len, np.nan, dtype=np.float64)
        u_rv_ext[fin_rv] = np.log1p(rv_ext[fin_rv] / s_rv)
        u_rv_cal = u_rv_ext[n_lags:][vm_rv]
        sd_u_rv = float(np.std(u_rv_cal, ddof=1))
        if not (sd_u_rv > 1e-6):
            return False, 0.0, 0.0, False, 0.0, 0.0
        med_u_rv = float(np.median(u_rv_cal))
        z_rv = np.clip((u_rv_ext - med_u_rv) / max(sd_u_rv, FLOOR_RV), -3.0, 3.0)
        w_rvol = np.full(ext_len, np.nan, dtype=np.float64)
        w_rvol[fin_rv] = 1.0 / (1.0 + np.exp(-2.5 * (z_rv[fin_rv] - 1.0)))

    phi_klp = None
    klp_ext = None
    if need_klp:
        klp_ext = _slice_window(i_kl_perp, eval_c, ext_len)
        klp_cal = klp_ext[n_lags:]
        valid_klp = klp_cal[np.isfinite(klp_cal)]
        if len(valid_klp) < MIN_VALID_90:
            return False, 0.0, 0.0, False, 0.0, 0.0
        med_klp = float(np.median(valid_klp))
        sd_klp = float(np.std(valid_klp, ddof=1))
        phi_klp = np.tanh((klp_ext - med_klp) / (2.0 * max(sd_klp, FLOOR_KL)))

    if mode == "full":
        q_ext = phi_spot * w_liq
    elif mode == "sign_flip":
        q_ext = float(sign_dir) * (phi_spot * w_liq)
    elif mode == "confirm_only":
        both_ok = np.isfinite(phi_spot) & np.isfinite(phi_l) & np.isfinite(w_liq)
        q_ext = np.full(ext_len, np.nan, dtype=np.float64)
        ps = phi_spot[both_ok]
        pl = phi_l[both_ok]
        wl = w_liq[both_ok]
        q_ext[both_ok] = np.where((ps * pl) > 0.0, ps * wl, 0.0)
    elif mode == "absorb_only":
        both_ok = np.isfinite(phi_spot) & np.isfinite(phi_l) & np.isfinite(w_liq)
        q_ext = np.full(ext_len, np.nan, dtype=np.float64)
        ps = phi_spot[both_ok]
        pl = phi_l[both_ok]
        wl = w_liq[both_ok]
        q_ext[both_ok] = np.where((ps * pl) < 0.0, ps * wl, 0.0)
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
    num = np.convolve(q_zero, w_kern, mode="valid")
    w_val = np.convolve(q_fin.astype(np.float64), w_kern, mode="valid")
    ok_m = q_fin[n_lags:] & (w_val >= w_min) & (ts_cal >= MEAN_START_MS)

    m_cal = np.full(W_90, np.nan, dtype=np.float64)
    m_cal[ok_m] = num[ok_m] / w_val[ok_m]

    m_cur = float(m_cal[-1])
    if not np.isfinite(m_cur):
        return False, 0.0, 0.0, False, 0.0, 0.0
    m_valid = m_cal[np.isfinite(m_cal)]
    n_m = len(m_valid)
    if n_m < MIN_VALID_90:
        return False, 0.0, 0.0, False, 0.0, 0.0

    rms_m = float(np.sqrt(np.mean(m_valid * m_valid)))

    spot_flat = _is_flat(sp_ext[-tail_len:]) if need_spot else False
    if need_liq:
        healthy_non_flat = 0
        for t_ext, s_ext, l_ext in active_venue_raw:
            if np.isfinite(t_ext[-1]):
                v_flat = _is_flat(t_ext[-tail_len:])
                if (not v_flat) and need_liq_dir:
                    v_flat = _is_flat(s_ext[-tail_len:] - l_ext[-tail_len:])
                if not v_flat:
                    healthy_non_flat += 1
        liq_flat = healthy_non_flat < min_venues
    else:
        liq_flat = False
    ret_flat = _is_flat(ret_ext[-tail_len:]) if need_ret else False
    rv_flat = _is_flat(rv_ext[-tail_len:]) if need_rv else False
    klp_flat = _is_flat(klp_ext[-tail_len:]) if need_klp else False
    flat_db = spot_flat or liq_flat or ret_flat or rv_flat or klp_flat

    if flat_db:
        return True, m_cur, rms_m, True, 0.0, 0.0

    abs_valid = np.abs(m_valid)
    abs_cur = abs(m_cur)
    n_less = int(np.sum(abs_valid < abs_cur - TIE_EPS))
    n_eq = int(np.sum(np.abs(abs_valid - abs_cur) <= TIE_EPS))
    a_low = n_less / float(n_m)
    a_mid = (n_less + 0.5 * n_eq) / float(n_m)
    return True, m_cur, rms_m, False, a_low, a_mid


def _run_symbol(
    n_bars,
    bar_close_arr,
    cid_bar,
    cid_min,
    close_ok,
    sigma_eff,
    mode,
    h_val,
    center_mode,
    sign_dir,
    delay_blocks,
    min_venues,
    need_spot,
    need_liq,
    need_liq_dir,
    need_ret,
    need_rv,
    need_klp,
    block_close_ts,
    x_spot,
    liq_venues,
    r_8h,
    rv_8h,
    i_kl_perp,
):
    n_taps = 3 * h_val + 1
    w_kern = 2.0 ** (-np.arange(n_taps, dtype=np.float64) / float(h_val))
    w_min = 0.50 * float(np.sum(w_kern))
    tail_len = max(15, 2 * h_val)
    min_abs_floor = 0.025 / math.sqrt(float(h_val) / 6.0)

    out = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_w = 0.0
    locked_sigma = math.nan
    last_valid_dec_ts = None

    for t in range(n_bars):
        if not close_ok[t]:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = math.nan
            last_valid_dec_ts = None
            out[t] = 0.0
            continue

        ts_close = int(bar_close_arr[t])
        fresh = False

        if (ts_close % BLOCK_MS == 0) and (ts_close >= ACTIVE_START_MS):
            eval_c = int(cid_bar[t] - cid_min) - delay_blocks
            sig_valid, m_cur, rms_m, flat_db, a_low, a_mid = _evaluate_decision(
                eval_c,
                mode,
                h_val,
                center_mode,
                sign_dir,
                min_venues,
                need_spot,
                need_liq,
                need_liq_dir,
                need_ret,
                need_rv,
                need_klp,
                w_kern,
                w_min,
                tail_len,
                block_close_ts,
                x_spot,
                liq_venues,
                r_8h,
                rv_8h,
                i_kl_perp,
            )
            if sig_valid:
                last_valid_dec_ts = ts_close
                if flat_db:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = math.nan
                else:
                    abs_cur = abs(m_cur)
                    disp_ok = (rms_m > 1e-6) and (abs_cur >= max(0.50 * rms_m, min_abs_floor))
                    want_long = (m_cur > 0.0) and (a_low >= 0.75) and disp_ok
                    want_short = (m_cur < 0.0) and (a_low >= 0.75) and disp_ok

                    if dir_state == 1 and (not want_short):
                        if (m_cur <= 0.0) or (a_mid <= 0.40) or (abs_cur <= 0.25 * rms_m):
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = math.nan
                    elif dir_state == -1 and (not want_long):
                        if (m_cur >= 0.0) or (a_mid <= 0.40) or (abs_cur <= 0.25 * rms_m):
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = math.nan

                    if (dir_state == 1 and want_short) or (dir_state == -1 and want_long):
                        sig_t = float(sigma_eff[t])
                        if math.isfinite(sig_t):
                            dir_state = -dir_state
                            eff_e = max(sig_t, V_FLR)
                            locked_w = min(W_CAP, V_TGT / eff_e)
                            locked_sigma = eff_e
                            fresh = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = math.nan
                    elif dir_state == 0 and (want_long or want_short):
                        sig_t = float(sigma_eff[t])
                        if math.isfinite(sig_t):
                            dir_state = 1 if want_long else -1
                            eff_e = max(sig_t, V_FLR)
                            locked_w = min(W_CAP, V_TGT / eff_e)
                            locked_sigma = eff_e
                            fresh = True

        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((ts_close - last_valid_dec_ts) // BLOCK_MS >= 4):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = math.nan

        if dir_state != 0 and (not fresh):
            sig_t = float(sigma_eff[t])
            if math.isfinite(sig_t):
                eff_now = max(sig_t, V_FLR)
                if eff_now >= 1.50 * locked_sigma:
                    locked_w = min(
                        locked_w,
                        min(W_CAP, V_TGT / eff_now),
                        locked_w * (locked_sigma / eff_now),
                    )
                    locked_sigma = eff_now

        out[t] = float(dir_state) * locked_w

    return out


def target_weights(ctx, params):
    profile_name = "p01" if (not params) or ("profile" not in params) else params["profile"]
    if profile_name not in PROFILES:
        raise ValueError(f"Unknown profile: {profile_name}")

    mode, h_val, spot_kind, liq_key, center_mode, sign_dir, delay_blocks = PROFILES[profile_name]
    active_symbols = [s for s in SYMBOLS if s in ctx.close.columns]
    n_bars = len(ctx.index)
    if n_bars == 0 or len(active_symbols) == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=active_symbols, dtype=np.float64)

    need_spot = mode in SPOT_MODES
    need_liq = mode in LIQ_MODES
    need_liq_dir = mode in LIQ_DIR_MODES
    need_ret = mode == "kl_ret_rv"
    need_rv = mode in RV_MODES
    need_klp = mode == "kl_perp_liq"

    bar_ts_arr = ctx.index.to_numpy(dtype=np.int64)
    bar_close_arr = bar_ts_arr + BAR_MS
    cid_bar = _block_cid(bar_close_arr)
    cid_min = int(np.min(cid_bar))
    cid_max = int(np.max(cid_bar))
    n_blocks = cid_max - cid_min + 1
    block_close_ts = (np.arange(n_blocks, dtype=np.int64) + cid_min) * BLOCK_MS

    sym_map = {s: i for i, s in enumerate(active_symbols)}

    buy_pack = (None, None, None, None)
    sell_pack = (None, None, None, None)
    if need_spot:
        hb_buy_df = ctx.hyblock("hb_buy_volume")
        hb_sell_df = ctx.hyblock("hb_sell_volume")
        if hb_buy_df is not None and len(hb_buy_df) > 0:
            buy_pack = (
                hb_buy_df,
                _map_str_codes(hb_buy_df["symbol"], sym_map),
                _map_str_codes(hb_buy_df["exchange"], SPOT_EXCHANGE) == 1,
                _map_str_codes(hb_buy_df["variant"], SPOT_BUCKETS),
            )
        if hb_sell_df is not None and len(hb_sell_df) > 0:
            sell_pack = (
                hb_sell_df,
                _map_str_codes(hb_sell_df["symbol"], sym_map),
                _map_str_codes(hb_sell_df["exchange"], SPOT_EXCHANGE) == 1,
                _map_str_codes(hb_sell_df["variant"], SPOT_BUCKETS),
            )

    venue_list = CORE3_VENUES if liq_key == "core3" else BINANCE_ONLY_VENUES
    min_venues = 2 if liq_key == "core3" else 1
    liq_pack = (None, None, None, None)
    if need_liq:
        hb_liq_df = ctx.hyblock("hb_liquidation")
        if hb_liq_df is not None and len(hb_liq_df) > 0:
            venue_map = {v: i for i, v in enumerate(venue_list)}
            liq_pack = (
                hb_liq_df,
                _map_str_codes(hb_liq_df["symbol"], sym_map),
                _map_str_codes(hb_liq_df["exchange"], venue_map),
                _map_str_codes(hb_liq_df["variant"], LIQ_VARIANTS),
            )

    out_cols = []
    for sym_idx, sym in enumerate(active_symbols):
        close_ok, sigma_eff, block_has_close_bar, r_8h, rv_8h = _build_close_and_vol(
            ctx,
            sym,
            bar_ts_arr,
            bar_close_arr,
            cid_bar,
            cid_min,
            n_blocks,
            block_close_ts,
            need_ret,
            need_rv,
        )

        x_spot = None
        if need_spot:
            x_spot = _build_spot_series(
                buy_pack,
                sell_pack,
                sym_idx,
                spot_kind,
                bar_close_arr,
                cid_min,
                n_blocks,
                block_close_ts,
                block_has_close_bar,
            )

        liq_venues = None
        if need_liq:
            liq_venues = _build_liq_venues(
                liq_pack,
                sym_idx,
                venue_list,
                bar_close_arr,
                cid_min,
                n_blocks,
                block_close_ts,
                block_has_close_bar,
            )

        i_kl_perp = None
        if need_klp:
            i_kl_perp = _build_kl_perp_series(
                ctx,
                sym,
                cid_bar,
                cid_min,
                n_blocks,
                block_close_ts,
                block_has_close_bar,
            )

        w_sym = _run_symbol(
            n_bars,
            bar_close_arr,
            cid_bar,
            cid_min,
            close_ok,
            sigma_eff,
            mode,
            h_val,
            center_mode,
            sign_dir,
            delay_blocks,
            min_venues,
            need_spot,
            need_liq,
            need_liq_dir,
            need_ret,
            need_rv,
            need_klp,
            block_close_ts,
            x_spot,
            liq_venues,
            r_8h,
            rv_8h,
            i_kl_perp,
        )
        out_cols.append(w_sym)

    mat = np.column_stack(out_cols)
    gross = np.sum(np.abs(mat), axis=1)
    over = gross > 1.0
    if np.any(over):
        mat[over] = mat[over] / gross[over, None]

    return pd.DataFrame(mat, index=ctx.index, columns=active_symbols, dtype=np.float64)
