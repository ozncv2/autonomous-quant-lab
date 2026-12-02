import math
import numpy as np
import pandas as pd

TIMEFRAME = '1h'
SYMBOLS = ['BTCUSDT', 'ETHUSDT']
DATASETS = [
    'hb_liquidation@binance_perp_stable',
    'hb_liquidation@bybit_perp_coin',
    'hb_liquidation@okx_perp_coin',
    'hb_open_interest@binance_perp_stable',
    'hb_open_interest@bybit_perp_coin',
    'hb_open_interest@okx_perp_coin',
    'metrics_5m',
]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
RAW_START_MS = 1_700_784_000_000
MEAN_START_MS = 1_701_648_000_000
ACTIVE_START_MS = 1_709_251_200_000
BYBIT_RESET_MS = 1_740_096_000_000

W180 = 540
K_MAX = 27
MIN_W_VENUE = 180
MIN_POS_LIQ = 10
MIN_M_POOL = 150

Q_IN = 0.70
Q_OUT = 0.35
TIE_EPS = 1e-12
DISP_RMS_MULT = 0.25
EXIT_RMS_MULT = 0.15
BASE_ABS_FLOOR = 0.015

VOL_TARGET = 0.07
VOL_FLOOR = 0.15
SYM_CAP = 0.20
TRIM_RATIO = 1.50

CORE3 = ('binance_perp_stable', 'bybit_perp_coin', 'okx_perp_coin')
NOBYB = ('binance_perp_stable', 'okx_perp_coin')
ALL7 = (1, 2, 3, 4, 5, 6, 7)
BIG4 = (4, 5, 6, 7)

PROFILES = {
    'p01': (6, 'core_4q', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p02': (3, 'core_4q', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p03': (9, 'core_4q', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p04': (6, 'overhang_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p05': (3, 'overhang_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p06': (9, 'overhang_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p07': (6, 'washout_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p08': (3, 'washout_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p09': (9, 'washout_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p10': (6, 'liq_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p11': (3, 'liq_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p12': (9, 'liq_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p13': (6, 'oi_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p14': (3, 'oi_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p15': (9, 'oi_only', CORE3, 2, ALL7, 'linear_med', 1, 0),
    'p16': (6, 'core_4q', CORE3, 2, ALL7, 'linear_med', 1, 1),
    'p17': (3, 'core_4q', CORE3, 2, ALL7, 'linear_med', 1, 1),
    'p18': (9, 'core_4q', CORE3, 2, ALL7, 'linear_med', 1, 1),
    'p19': (6, 'price_trend', (), 0, (), 'none', 1, 0),
    'p20': (3, 'price_trend', (), 0, (), 'none', 1, 0),
    'p21': (9, 'price_trend', (), 0, (), 'none', 1, 0),
    'p22': (6, 'hyblock_free_proxy', ('nat',), 1, (), 'linear_med', 1, 0),
    'p23': (6, 'core_4q', CORE3, 2, ALL7, 'price_only_1v', 1, 0),
    'p24': (6, 'core_4q', CORE3, 2, ALL7, 'log_tau_2v', 1, 0),
    'p25': (6, 'core_4q', CORE3, 2, BIG4, 'linear_med', 1, 0),
    'p26': (6, 'core_4q', NOBYB, 2, ALL7, 'linear_med', 1, 0),
    'p27': (6, 'core_4q', ('binance_perp_stable',), 1, ALL7, 'linear_med', 1, 0),
    'p28': (6, 'core_4q', CORE3, 2, ALL7, 'linear_med', -1, 0),
    'p29': (6, 'core_4q', ('bybit_perp_coin',), 1, ALL7, 'linear_med', 1, 0),
    'p30': (6, 'core_4q', ('okx_perp_coin',), 1, ALL7, 'linear_med', 1, 0),
}


def block_cid_val(ts_ms):
    return (ts_ms - 1) // BLOCK_MS + 1


def as_float64(series):
    if series.dtype == np.float64:
        return series.to_numpy(dtype=np.float64, copy=False)
    return series.to_numpy(dtype=np.float64, na_value=np.nan)


def as_int64(series):
    if series.dtype == np.int64:
        return series.to_numpy(dtype=np.int64, copy=False)
    return series.fillna(-1).to_numpy(dtype=np.int64)


def lookup_bar_idx(bar_ts, target_ts):
    n_bars = len(bar_ts)
    if n_bars == 0:
        return np.full(len(target_ts), -1, dtype=np.int64)
    pos = np.searchsorted(bar_ts, target_ts, side='left')
    pos_c = np.minimum(pos, n_bars - 1)
    matched = (pos < n_bars) & (bar_ts[pos_c] == target_ts)
    return np.where(matched, pos, -1).astype(np.int64)


def compute_calendar_1h_sigma_eff(bar_ts, close_1h):
    n_bars = len(bar_ts)
    if n_bars == 0:
        return np.empty(0, dtype=np.float64)
    t0 = int(bar_ts[0])
    t_last = int(bar_ts[n_bars - 1])
    n_hours = (t_last - t0) // BAR_MS + 1
    offsets = (bar_ts - t0) // BAR_MS
    cal_close = np.full(n_hours, np.nan, dtype=np.float64)
    valid_px = np.isfinite(close_1h) & (close_1h > 0.0)
    cal_close[offsets[valid_px]] = close_1h[valid_px]
    cal_ret = np.full(n_hours, np.nan, dtype=np.float64)
    if n_hours > 1:
        prev_c = cal_close[:n_hours - 1]
        curr_c = cal_close[1:n_hours]
        both_ok = np.isfinite(prev_c) & np.isfinite(curr_c)
        ret_slice = np.full(n_hours - 1, np.nan, dtype=np.float64)
        ret_slice[both_ok] = np.log(curr_c[both_ok] / prev_c[both_ok])
        cal_ret[1:n_hours] = ret_slice
    ann = math.sqrt(8760.0)
    ret_ser = pd.Series(cal_ret)
    s5 = ret_ser.rolling(120, min_periods=60).std(ddof=1).to_numpy(dtype=np.float64) * ann
    s20 = ret_ser.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann
    both_fin = np.isfinite(s5) & np.isfinite(s20)
    s_eff_cal = np.full(n_hours, np.nan, dtype=np.float64)
    s_eff_cal[both_fin] = np.maximum(s5[both_fin], s20[both_fin])
    return s_eff_cal[offsets]


def compute_block_close_log_return(close_1h, prev_end_bar_t, end_bar_t):
    n_cids = len(end_bar_t)
    r_8h = np.full(n_cids, np.nan, dtype=np.float64)
    both = (prev_end_bar_t >= 0) & (end_bar_t >= 0)
    if not np.any(both):
        return r_8h
    idx = np.flatnonzero(both)
    p_px = close_1h[prev_end_bar_t[idx]]
    e_px = close_1h[end_bar_t[idx]]
    ok = np.isfinite(p_px) & (p_px > 0.0) & np.isfinite(e_px) & (e_px > 0.0)
    if np.any(ok):
        r_8h[idx[ok]] = np.log(e_px[ok] / p_px[ok])
    return r_8h


def compute_stuck_oi(delta_o):
    n_cids = len(delta_o)
    stuck = np.zeros(n_cids, dtype=bool)
    for i in range(n_cids):
        win = delta_o[max(0, i - 5) : i + 1]
        fin = win[np.isfinite(win)]
        if len(fin) >= 3 and float(np.max(np.abs(fin))) <= 1e-12:
            stuck[i] = True
    return stuck


def coerce_liq_variant(var_series):
    if isinstance(var_series.dtype, pd.CategoricalDtype):
        cats = var_series.cat.categories
        cat_map = np.zeros(len(cats), dtype=np.int8)
        for i, val in enumerate(cats):
            if pd.isna(val):
                continue
            s = str(val).strip()
            if s in ('1', '2', '3', '4', '5', '6', '7'):
                cat_map[i] = int(s)
            elif s in ('1.0', '2.0', '3.0', '4.0', '5.0', '6.0', '7.0'):
                cat_map[i] = int(s[0])
        codes = var_series.cat.codes.to_numpy()
        out = np.zeros(len(codes), dtype=np.int8)
        valid = codes >= 0
        out[valid] = cat_map[codes[valid]]
        return out
    if pd.api.types.is_integer_dtype(var_series.dtype):
        vals = var_series.fillna(0).to_numpy(dtype=np.int64)
        ok = (vals >= 1) & (vals <= 7)
        return np.where(ok, vals, 0).astype(np.int8)
    mapping = {
        '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
        '1.0': 1, '2.0': 2, '3.0': 3, '4.0': 4, '5.0': 5, '6.0': 6, '7.0': 7,
        1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7,
    }
    mapped = var_series.map(mapping)
    not_na = var_series.notna()
    if bool((mapped.isna() & not_na).any()):
        stripped = var_series.astype(str).str.strip().map(mapping)
        mapped = stripped.where(not_na)
    return mapped.fillna(0).to_numpy(dtype=np.int8)


def is_variant_none(var_series):
    if isinstance(var_series.dtype, pd.CategoricalDtype):
        cats = var_series.cat.categories
        ok_cats = np.array([(not pd.isna(c)) and (str(c).strip() == 'none') for c in cats], dtype=bool)
        codes = var_series.cat.codes.to_numpy()
        out = np.zeros(len(codes), dtype=bool)
        valid = codes >= 0
        out[valid] = ok_cats[codes[valid]]
        return out
    not_na = var_series.notna().to_numpy(dtype=bool, na_value=False)
    eq = (var_series == 'none').to_numpy(dtype=bool, na_value=False)
    if bool(np.all(eq | (~not_na))):
        return eq
    stripped_eq = var_series.astype(str).str.strip().eq('none').to_numpy(dtype=bool, na_value=False)
    return not_na & stripped_eq


def build_hb_liq_8h(liq_df, row_idx, buckets, bar_closes, cid_min, n_cids, blk_start_ts, block_has_close_bar):
    H_liq = np.zeros(n_cids, dtype=bool)
    L_blk = np.full(n_cids, np.nan, dtype=np.float64)
    S_blk = np.full(n_cids, np.nan, dtype=np.float64)
    n_bars = len(bar_closes)
    if n_bars == 0 or len(row_idx) == 0:
        return H_liq, L_blk, S_blk
    avail_arr = as_int64(liq_df['available_ts'].iloc[row_idx])
    pos = np.searchsorted(bar_closes, avail_arr, side='left')
    pos_c = np.minimum(pos, n_bars - 1)
    row_cids = block_cid_val(avail_arr)
    keep_blk = (pos < n_bars) & (block_cid_val(bar_closes[pos_c]) == row_cids)
    if not np.any(keep_blk):
        return H_liq, L_blk, S_blk
    if not np.all(keep_blk):
        kept_idx = row_idx[keep_blk]
        avail_arr = avail_arr[keep_blk]
        cid_off = (row_cids[keep_blk] - cid_min).astype(np.int64)
    else:
        kept_idx = row_idx
        cid_off = (row_cids - cid_min).astype(np.int64)
    var_int = coerce_liq_variant(liq_df['variant'].iloc[kept_idx])
    valid_var = (var_int >= 1) & (var_int <= 7)
    if not np.any(valid_var):
        return H_liq, L_blk, S_blk
    if not np.all(valid_var):
        kept_idx = kept_idx[valid_var]
        avail_arr = avail_arr[valid_var]
        cid_off = cid_off[valid_var]
        var_int = var_int[valid_var]
    ts_arr = as_int64(liq_df['ts'].iloc[kept_idx])
    long_arr = as_float64(liq_df['long_liquidation'].iloc[kept_idx])
    short_arr = as_float64(liq_df['short_liquidation'].iloc[kept_idx])
    row_corrupt = np.isinf(long_arr) | np.isinf(short_arr)
    corrupt_liq_8h = np.bincount(cid_off[row_corrupt], minlength=n_cids)
    n = len(avail_arr)
    if n > 1:
        dedup_key = (avail_arr << 4) | var_int.astype(np.int64)
        is_strict = bool(np.all(dedup_key[1:] > dedup_key[:n - 1]))
        if not is_strict:
            order = np.lexsort((ts_arr, dedup_key))
            dedup_key = dedup_key[order]
            avail_arr = avail_arr[order]
            cid_off = cid_off[order]
            var_int = var_int[order]
            long_arr = long_arr[order]
            short_arr = short_arr[order]
            keep_last = np.empty(n, dtype=bool)
            keep_last[:n - 1] = (dedup_key[:n - 1] != dedup_key[1:])
            keep_last[n - 1] = True
            avail_arr = avail_arr[keep_last]
            cid_off = cid_off[keep_last]
            var_int = var_int[keep_last]
            long_arr = long_arr[keep_last]
            short_arr = short_arr[keep_last]
    m = len(avail_arr)
    if m == 0:
        return H_liq, L_blk, S_blk
    comp_key = (cid_off << 26) | (avail_arr - blk_start_ts[cid_off])
    is_new = np.empty(m, dtype=bool)
    is_new[0] = True
    if m > 1:
        is_new[1:] = (comp_key[1:] != comp_key[:m - 1])
    active_liq_mins = np.bincount(cid_off[is_new], minlength=n_cids)
    H_liq = block_has_close_bar & (corrupt_liq_8h == 0) & (active_liq_mins >= 240)
    if not np.any(H_liq):
        return H_liq, L_blk, S_blk
    L_blk[H_liq] = 0.0
    S_blk[H_liq] = 0.0
    if buckets == ALL7:
        sel = H_liq[cid_off]
    else:
        sel = H_liq[cid_off] & np.isin(var_int, np.asarray(buckets, dtype=np.int8))
    if np.any(sel):
        c_sel = cid_off[sel]
        lv = long_arr[sel]
        sv = short_arr[sel]
        l_abs = np.where(np.isfinite(lv), np.abs(lv), 0.0)
        s_abs = np.where(np.isfinite(sv), np.abs(sv), 0.0)
        l_sum = np.bincount(c_sel, weights=l_abs, minlength=n_cids)
        s_sum = np.bincount(c_sel, weights=s_abs, minlength=n_cids)
        L_blk[H_liq] = l_sum[H_liq]
        S_blk[H_liq] = s_sum[H_liq]
    return H_liq, L_blk, S_blk


def build_hb_oi_8h(oi_df, row_idx, bar_closes, cid_min, n_cids, blk_start_ts, blk_close_ts, block_has_close_bar):
    delta_o = np.full(n_cids, np.nan, dtype=np.float64)
    stuck_oi = np.zeros(n_cids, dtype=bool)
    n_bars = len(bar_closes)
    if n_bars == 0 or len(row_idx) == 0:
        return delta_o, stuck_oi
    var_ok = is_variant_none(oi_df['variant'].iloc[row_idx])
    if not np.any(var_ok):
        return delta_o, stuck_oi
    if not np.all(var_ok):
        row_idx = row_idx[var_ok]
    avail_arr = as_int64(oi_df['available_ts'].iloc[row_idx])
    pos = np.searchsorted(bar_closes, avail_arr, side='left')
    pos_c = np.minimum(pos, n_bars - 1)
    row_cids = block_cid_val(avail_arr)
    keep_blk = (pos < n_bars) & (block_cid_val(bar_closes[pos_c]) == row_cids)
    if not np.any(keep_blk):
        return delta_o, stuck_oi
    if not np.all(keep_blk):
        kept_idx = row_idx[keep_blk]
        avail_arr = avail_arr[keep_blk]
        cid_off = (row_cids[keep_blk] - cid_min).astype(np.int64)
    else:
        kept_idx = row_idx
        cid_off = (row_cids - cid_min).astype(np.int64)
    ts_arr = as_int64(oi_df['ts'].iloc[kept_idx])
    close_arr = as_float64(oi_df['close'].iloc[kept_idx])
    not_null = ~np.isnan(close_arr)
    row_corrupt = not_null & (np.isinf(close_arr) | (close_arr <= 0.0))
    corrupt_oi_8h = np.bincount(cid_off[row_corrupt], minlength=n_cids)
    n = len(avail_arr)
    if n > 1:
        is_strict = bool(np.all(avail_arr[1:] > avail_arr[:n - 1]))
        if not is_strict:
            order = np.lexsort((ts_arr, avail_arr))
            avail_arr = avail_arr[order]
            cid_off = cid_off[order]
            close_arr = close_arr[order]
            keep_last = np.empty(n, dtype=bool)
            keep_last[:n - 1] = (avail_arr[:n - 1] != avail_arr[1:])
            keep_last[n - 1] = True
            avail_arr = avail_arr[keep_last]
            cid_off = cid_off[keep_last]
            close_arr = close_arr[keep_last]
    valid_row = np.isfinite(close_arr) & (close_arr > 0.0)
    if not np.any(valid_row):
        return delta_o, stuck_oi
    avail_arr = avail_arr[valid_row]
    cid_off = cid_off[valid_row]
    close_arr = close_arr[valid_row]
    valid_oi_mins = np.bincount(cid_off, minlength=n_cids)
    cand = block_has_close_bar & (corrupt_oi_8h == 0) & (valid_oi_mins >= 48)
    ends = np.cumsum(valid_oi_mins)
    starts = ends - valid_oi_mins
    for i in np.flatnonzero(cand):
        s = int(starts[i])
        e = int(ends[i])
        av_b = avail_arr[s:e]
        cl_b = close_arr[s:e]
        first_end = int(np.searchsorted(av_b, blk_start_ts[i] + 900_000, side='right'))
        if first_end < 1:
            continue
        last_start = int(np.searchsorted(av_b, blk_close_ts[i] - 900_000, side='left'))
        if last_start >= len(av_b):
            continue
        first_prints = cl_b[:min(first_end, 5)]
        last_sub = cl_b[last_start:]
        last_prints = last_sub[max(0, len(last_sub) - 5):]
        m_first = float(np.median(first_prints))
        m_last = float(np.median(last_prints))
        if m_first > 0.0 and m_last > 0.0:
            val = math.log(m_last / m_first)
            if math.isfinite(val) and abs(val) <= 1.0:
                delta_o[i] = val
    stuck_oi = compute_stuck_oi(delta_o)
    return delta_o, stuck_oi


def build_native_proxy_8h(bar_ts, close_1h, qv_1h, tbqv_1h, oi_1h, prev_end_bar_t, end_bar_t, blk_start_ts, blk_close_ts, r_8h):
    n_cids = len(end_bar_t)
    H_nat = np.zeros(n_cids, dtype=bool)
    S_nat = np.full(n_cids, np.nan, dtype=np.float64)
    L_nat = np.full(n_cids, np.nan, dtype=np.float64)
    delta_o_nat = np.full(n_cids, np.nan, dtype=np.float64)
    hour_grid = np.arange(8, dtype=np.int64) * BAR_MS
    for i in range(n_cids):
        p_idx = int(prev_end_bar_t[i])
        e_idx = int(end_bar_t[i])
        if p_idx < 0 or e_idx < 0 or (e_idx - p_idx != 8):
            continue
        if not bool(np.all(bar_ts[p_idx + 1 : e_idx + 1] == blk_start_ts[i] + hour_grid)):
            continue
        oi_seg = oi_1h[p_idx : e_idx + 1]
        if bool(np.all(np.isfinite(oi_seg) & (oi_seg > 0.0))):
            d_val = math.log(float(oi_1h[e_idx]) / float(oi_1h[p_idx]))
            if math.isfinite(d_val) and abs(d_val) <= 1.0:
                delta_o_nat[i] = d_val
        cl_seg = close_1h[p_idx : e_idx + 1]
        qv_seg = qv_1h[p_idx + 1 : e_idx + 1]
        tb_seg = tbqv_1h[p_idx + 1 : e_idx + 1]
        if (
            bool(np.all(np.isfinite(cl_seg) & (cl_seg > 0.0)))
            and bool(np.all(np.isfinite(qv_seg) & (qv_seg >= 0.0)))
            and bool(np.all(np.isfinite(tb_seg) & (tb_seg >= 0.0) & (tb_seg <= 1.01 * qv_seg)))
        ):
            qv_sum = float(np.sum(qv_seg))
            if qv_sum > 0.0:
                tb_clip = np.minimum(tb_seg, qv_seg)
                S_nat[i] = float(np.sum(tb_clip))
                L_nat[i] = float(np.sum(qv_seg - tb_clip))
                H_nat[i] = True
    stuck_oi_nat = compute_stuck_oi(delta_o_nat)
    ok_nat = H_nat & np.isfinite(delta_o_nat) & (~stuck_oi_nat) & np.isfinite(r_8h) & (blk_close_ts >= RAW_START_MS)
    return ok_nat, S_nat, L_nat, delta_o_nat


def eval_valid_weight_ema(I_bar, w_kern, w_tot, start_j, win_close_ts, mean_start_ms):
    w_len = len(I_bar)
    out = np.full(w_len, np.nan, dtype=np.float64)
    if w_len <= start_j:
        return out
    valid = np.isfinite(I_bar)
    if not np.any(valid[start_j:]):
        return out
    vals = np.where(valid, I_bar, 0.0)
    v_flt = valid.astype(np.float64)
    num = np.convolve(vals, w_kern, mode='full')[:w_len]
    den = np.convolve(v_flt, w_kern, mode='full')[:w_len]
    mask = np.zeros(w_len, dtype=bool)
    mask[start_j:] = valid[start_j:] & (win_close_ts[start_j:] >= mean_start_ms) & (den[start_j:] >= 0.50 * w_tot)
    out[mask] = num[mask] / den[mask]
    return out


def target_weights(ctx, params):
    profile_key = str(params.get('profile', 'p01')) if params else 'p01'
    if profile_key not in PROFILES:
        raise ValueError('Unknown profile: ' + profile_key)
    H, mode, venues, min_v, buckets, ols_mode, sign_mult, delay_blocks = PROFILES[profile_key]
    out = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols), dtype=np.float64)
    n_bars = len(ctx.index)
    if n_bars == 0:
        return out
    active_symbols = [sym for sym in SYMBOLS if sym in ctx.symbols]
    if not active_symbols:
        return out
    bar_ts = np.asarray(ctx.index, dtype=np.int64)
    bar_closes = bar_ts + BAR_MS
    cid_min = int(block_cid_val(int(bar_closes[0])))
    cid_max = int(block_cid_val(int(bar_closes[n_bars - 1])))
    cal_cids = np.arange(cid_min, cid_max + 1, dtype=np.int64)
    n_cids = len(cal_cids)
    blk_close_ts = cal_cids * BLOCK_MS
    blk_start_ts = blk_close_ts - BLOCK_MS
    prev_end_bar_t = lookup_bar_idx(bar_ts, blk_start_ts - BAR_MS)
    end_bar_t = lookup_bar_idx(bar_ts, blk_close_ts - BAR_MS)
    block_has_close_bar = (end_bar_t >= 0)

    liq_df = None
    oi_df = None
    nat_oi_df = None
    if mode not in ('price_trend', 'hyblock_free_proxy'):
        liq_df = ctx.hyblock('hb_liquidation')
        oi_df = ctx.hyblock('hb_open_interest')
    elif mode == 'hyblock_free_proxy':
        nat_oi_df = ctx.metric('oi')

    K = 3 * H
    w_kern = 0.5 ** (np.arange(K, dtype=np.float64) / float(H))
    w_tot = float(np.sum(w_kern))
    abs_floor = BASE_ABS_FLOOR / math.sqrt(float(H) / 6.0)

    for sym in active_symbols:
        close_1h = as_float64(ctx.close[sym])
        sigma_eff = compute_calendar_1h_sigma_eff(bar_ts, close_1h)
        r_8h = compute_block_close_log_return(close_1h, prev_end_bar_t, end_bar_t)

        venue_ok = {}
        S_blk = {}
        L_blk = {}
        delta_o_blk = {}

        if mode == 'price_trend':
            pass
        elif mode == 'hyblock_free_proxy':
            qv_1h = as_float64(ctx.quote_volume[sym])
            tbqv_1h = as_float64(ctx.taker_buy_quote_volume[sym])
            if nat_oi_df.index.equals(ctx.index):
                oi_1h = as_float64(nat_oi_df[sym])
            else:
                oi_1h = as_float64(nat_oi_df[sym].reindex(ctx.index))
            ok_nat, s_nat, l_nat, do_nat = build_native_proxy_8h(
                bar_ts, close_1h, qv_1h, tbqv_1h, oi_1h,
                prev_end_bar_t, end_bar_t, blk_start_ts, blk_close_ts, r_8h,
            )
            venue_ok['nat'] = ok_nat
            S_blk['nat'] = s_nat
            L_blk['nat'] = l_nat
            delta_o_blk['nat'] = do_nat
        else:
            liq_has_rows = (liq_df is not None) and (len(liq_df) > 0)
            oi_has_rows = (oi_df is not None) and (len(oi_df) > 0)
            liq_sym_mask = (liq_df['symbol'] == sym).to_numpy(dtype=bool, na_value=False) if liq_has_rows else None
            oi_sym_mask = (oi_df['symbol'] == sym).to_numpy(dtype=bool, na_value=False) if oi_has_rows else None
            for v in venues:
                if liq_has_rows:
                    l_idx = np.flatnonzero(
                        liq_sym_mask & (liq_df['exchange'] == v).to_numpy(dtype=bool, na_value=False)
                    )
                else:
                    l_idx = np.empty(0, dtype=np.int64)
                H_liq, l_arr, s_arr = build_hb_liq_8h(
                    liq_df, l_idx, buckets, bar_closes, cid_min, n_cids, blk_start_ts, block_has_close_bar,
                )
                if oi_has_rows:
                    o_idx = np.flatnonzero(
                        oi_sym_mask & (oi_df['exchange'] == v).to_numpy(dtype=bool, na_value=False)
                    )
                else:
                    o_idx = np.empty(0, dtype=np.int64)
                do_arr, stuck_oi = build_hb_oi_8h(
                    oi_df, o_idx, bar_closes, cid_min, n_cids, blk_start_ts, blk_close_ts, block_has_close_bar,
                )
                L_blk[v] = l_arr
                S_blk[v] = s_arr
                delta_o_blk[v] = do_arr
                venue_ok[v] = H_liq & np.isfinite(do_arr) & (~stuck_oi) & np.isfinite(r_8h) & (blk_close_ts >= RAW_START_MS)

        w_sym = np.zeros(n_bars, dtype=np.float64)
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None

        for t in range(n_bars):
            c_ts = int(bar_closes[t])
            px = float(close_1h[t])
            if (not math.isfinite(px)) or (px <= 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                w_sym[t] = 0.0
                continue
            fresh_action = False
            if (c_ts % BLOCK_MS == 0) and (c_ts >= ACTIVE_START_MS):
                eval_idx = (block_cid_val(c_ts) - delay_blocks) - cid_min
                if (eval_idx < 0) or (eval_idx >= n_cids):
                    eval_idx = -1
                if eval_idx >= 0:
                    w_start = max(0, eval_idx - W180 + 1)
                    w_len = eval_idx - w_start + 1
                    eval_close_ts = int(blk_close_ts[eval_idx])
                    win_close_ts = blk_close_ts[w_start : eval_idx + 1]
                    I_bar = np.full(w_len, np.nan, dtype=np.float64)
                    I_full_bar = np.full(w_len, np.nan, dtype=np.float64)
                    if mode == 'price_trend':
                        r_w = r_8h[w_start : eval_idx + 1]
                        ok = np.isfinite(r_w) & (win_close_ts >= RAW_START_MS)
                        if int(np.sum(ok)) >= MIN_W_VENUE:
                            rms_r = float(np.sqrt(np.mean(r_w[ok] ** 2)))
                            if rms_r > 1e-12:
                                I_bar[ok] = np.tanh(r_w[ok] / (2.0 * rms_r))
                    else:
                        q_sum = np.zeros(w_len, dtype=np.float64)
                        q_full_sum = np.zeros(w_len, dtype=np.float64)
                        q_cnt = np.zeros(w_len, dtype=np.int32)
                        for v in venues:
                            v_mask = venue_ok[v][w_start : eval_idx + 1].copy()
                            if (v == 'bybit_perp_coin') and (eval_close_ts > BYBIT_RESET_MS):
                                v_mask &= (win_close_ts > BYBIT_RESET_MS)
                            rel_k = np.flatnonzero(v_mask)
                            if len(rel_k) < MIN_W_VENUE:
                                continue
                            abs_k = w_start + rel_k
                            Sv = S_blk[v][abs_k]
                            Lv = L_blk[v][abs_k]
                            Tv = Sv + Lv
                            yv = delta_o_blk[v][abs_k]
                            rv = r_8h[abs_k]
                            pos = Tv[Tv > 0.0]
                            if len(pos) < MIN_POS_LIQ:
                                continue
                            s_v = float(np.median(pos))
                            if s_v <= 1e-12:
                                continue
                            Lam = np.log1p(Sv / s_v) - np.log1p(Lv / s_v)
                            rms_L = float(np.sqrt(np.mean(Lam ** 2)))
                            if rms_L <= 1e-12:
                                continue
                            phi_L = np.tanh(Lam / (2.0 * rms_L))
                            if ols_mode == 'linear_med':
                                q75_T = float(np.quantile(Tv, 0.75))
                                cm = (Tv <= q75_T)
                                if int(np.sum(cm)) < 30:
                                    cm = np.ones(len(Tv), dtype=bool)
                                rm = float(np.mean(rv[cm]))
                                ym = float(np.mean(yv[cm]))
                                rc = rv[cm] - rm
                                yc = yv[cm] - ym
                                srr = float(np.dot(rc, rc))
                                if srr <= 1e-12:
                                    continue
                                beta_r = float(np.dot(yc, rc) / srr)
                                y1 = (yv - ym) - beta_r * (rv - rm)
                                rho = Tv / s_v
                                q75_p = float(np.quantile(pos, 0.75))
                                hm = (Tv > 0.0) & (Tv >= q75_p)
                                if int(np.sum(hm)) >= MIN_POS_LIQ:
                                    beta_rho = min(0.0, float(np.median(y1[hm] / rho[hm])))
                                else:
                                    beta_rho = 0.0
                                e_v = y1 - np.maximum(beta_rho * rho, -0.70)
                            elif ols_mode == 'price_only_1v':
                                rt = rv - float(np.mean(rv))
                                yt = yv - float(np.mean(yv))
                                srr = float(np.dot(rt, rt))
                                if srr <= 1e-12:
                                    continue
                                e_v = yt - (float(np.dot(yt, rt)) / srr) * rt
                            else:
                                tau = np.log1p(Tv / s_v)
                                rt = rv - float(np.mean(rv))
                                yt = yv - float(np.mean(yv))
                                tt = tau - float(np.mean(tau))
                                srr = float(np.dot(rt, rt))
                                if srr <= 1e-12:
                                    continue
                                y1 = yt - (float(np.dot(yt, rt)) / srr) * rt
                                tp = tt - (float(np.dot(tt, rt)) / srr) * rt
                                stp = float(np.dot(tp, tp))
                                beta_tau = (float(np.dot(y1, tp)) / stp) if (stp > 1e-12) else 0.0
                                e_v = y1 - beta_tau * tp
                            rms_e = float(np.sqrt(np.mean(e_v ** 2)))
                            if rms_e <= 1e-12:
                                continue
                            psi_O = np.tanh(e_v / (2.0 * rms_e))
                            q_full_v = phi_L * psi_O
                            if mode in ('core_4q', 'hyblock_free_proxy'):
                                q_v = q_full_v
                            elif mode == 'overhang_only':
                                q_v = phi_L * np.maximum(psi_O, 0.0)
                            elif mode == 'washout_only':
                                q_v = phi_L * np.minimum(psi_O, 0.0)
                            elif mode == 'liq_only':
                                q_v = phi_L
                            else:
                                q_v = psi_O
                            q_sum[rel_k] += q_v
                            q_full_sum[rel_k] += q_full_v
                            q_cnt[rel_k] += 1
                        ok_v = (q_cnt >= min_v)
                        I_bar[ok_v] = q_sum[ok_v] / q_cnt[ok_v]
                        I_full_bar[ok_v] = q_full_sum[ok_v] / q_cnt[ok_v]

                    M_arr = eval_valid_weight_ema(I_bar, w_kern, w_tot, K_MAX - 1, win_close_ts, MEAN_START_MS)
                    M_cur = float(sign_mult * M_arr[w_len - 1])
                    if mode in ('overhang_only', 'washout_only'):
                        M_full_arr = eval_valid_weight_ema(
                            I_full_bar, w_kern, w_tot, K_MAX - 1, win_close_ts, MEAN_START_MS,
                        )
                        M_pool = M_full_arr[np.isfinite(M_full_arr)]
                    else:
                        M_pool = M_arr[np.isfinite(M_arr)]
                    sig_valid = math.isfinite(M_cur) and (len(M_pool) >= MIN_M_POOL)
                else:
                    sig_valid = False

                if sig_valid:
                    last_valid_dec_ts = c_ts
                    rms_m = float(np.sqrt(np.mean(M_pool ** 2)))
                    std_m = float(np.std(M_pool, ddof=1))
                    I_rec = I_bar[max(0, w_len - K) : w_len]
                    I_rec = I_rec[np.isfinite(I_rec)]
                    ptp_rec = float(np.max(I_rec) - np.min(I_rec)) if len(I_rec) >= 2 else 1.0
                    flat_db = (rms_m <= 1e-9) or (std_m <= 1e-9) or ((len(I_rec) >= 2) and (ptp_rec <= 1e-12))
                    if flat_db:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                    else:
                        abs_cur = abs(M_cur)
                        abs_pool = np.abs(M_pool)
                        n_pool = float(len(M_pool))
                        n_less = float(np.sum(abs_pool < abs_cur - TIE_EPS))
                        n_eq = float(np.sum(np.abs(abs_pool - abs_cur) <= TIE_EPS))
                        a_low = n_less / n_pool
                        a_mid = (n_less + 0.5 * n_eq) / n_pool
                        disp_ok = (abs_cur >= max(DISP_RMS_MULT * rms_m, abs_floor))
                        enter_long = (M_cur > 0.0) and (a_low >= Q_IN) and disp_ok
                        enter_short = (M_cur < 0.0) and (a_low >= Q_IN) and disp_ok
                        calm_exit = (a_mid <= Q_OUT) or (abs_cur <= EXIT_RMS_MULT * rms_m)
                        sig_val = float(sigma_eff[t])
                        sig_fin = math.isfinite(sig_val)
                        if dir_state == 0:
                            if enter_long and sig_fin:
                                dir_state = 1
                                eff = max(sig_val, VOL_FLOOR)
                                locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_action = True
                            elif enter_short and sig_fin:
                                dir_state = -1
                                eff = max(sig_val, VOL_FLOOR)
                                locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_action = True
                        elif dir_state == 1:
                            if enter_short:
                                if sig_fin:
                                    dir_state = -1
                                    eff = max(sig_val, VOL_FLOOR)
                                    locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    fresh_action = True
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                            elif (M_cur <= 0.0) or calm_exit:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                        else:
                            if enter_long:
                                if sig_fin:
                                    dir_state = 1
                                    eff = max(sig_val, VOL_FLOOR)
                                    locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    fresh_action = True
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                            elif (M_cur >= 0.0) or calm_exit:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                else:
                    if dir_state != 0:
                        elapsed = 999 if (last_valid_dec_ts is None) else (c_ts - last_valid_dec_ts) // BLOCK_MS
                        if elapsed >= 4:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
            if (dir_state != 0) and (not fresh_action):
                sig_val = float(sigma_eff[t])
                if math.isfinite(sig_val):
                    eff_now = max(sig_val, VOL_FLOOR)
                    if eff_now >= TRIM_RATIO * locked_sigma:
                        w_raw = min(SYM_CAP, VOL_TARGET / eff_now)
                        locked_w = min(locked_w, w_raw, locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now
            w_sym[t] = 0.0 if dir_state == 0 else float(dir_state) * locked_w

        out[sym] = w_sym

    gross = np.zeros(n_bars, dtype=np.float64)
    for sym in active_symbols:
        gross += np.abs(out[sym].to_numpy(dtype=np.float64, copy=False))
    over = gross > 1.0
    if np.any(over):
        scale = np.ones(n_bars, dtype=np.float64)
        scale[over] = 1.0 / gross[over]
        for sym in active_symbols:
            out[sym] = out[sym].to_numpy(dtype=np.float64, copy=False) * scale
    return out
