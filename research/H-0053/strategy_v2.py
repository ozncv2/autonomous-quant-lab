import math
import numpy as np
import pandas as pd

SYMBOLS = ['BTCUSDT', 'ETHUSDT']
TIMEFRAME = '1h'
LEVERAGE = 1.0
DATASETS = [
    'hb_liquidation@bybit_perp_coin',
    'hb_liquidation@okx_perp_coin',
    'hb_liquidation@binance_perp_stable',
    'metrics_5m',
]

BAR_MS = 3_600_000
DAY_MS = 86_400_000
BASE_RAW_START_MS = 1_700_784_000_000
BASE_MEAN_START_MS = 1_703_894_400_000
BASE_ACTIVE_START_MS = 1_711_929_600_000
BYBIT_RESET_MS = 1_740_096_000_000

W_90 = 90
W_PRIOR = 21
MIN_VALID_90 = 45
MIN_VALID_BYB_RAMP = 30
MIN_POS_DAYS = 10
MIN_PRIOR_POS = 7
MIN_DIST_MINS = 720
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
W_CAP = 0.175
TRIM_RATIO = 1.50
Z_IN = 1.00
FLOOR_M_BASE = 0.04

CHUNK_ROWS = 2_000_000
MAX_FAST_SLOT_DAYS = 4096
DIRTY_PAIR_BATCH = 128

VENUE_IDX = {'bybit_perp_coin': 0, 'okx_perp_coin': 1, 'binance_perp_stable': 2}
SYM_IDX = {'BTCUSDT': 0, 'ETHUSDT': 1}
COIN2_VENUES = (0, 1)
CORE3_VENUES = (0, 1, 2)


def _make_cfg(
    mode='cnt_tier',
    prior_mode='local_21d',
    venues=COIN2_VENUES,
    min_v=1,
    req_coin=True,
    h_days=3,
    delay_days=0,
    shift_h=4,
    use_med_center=True,
    theta_out=0.00,
    exit_mode='osc',
    n_exit=5,
    sign_mult=1.0,
    leg_filter='both',
):
    return {
        'mode': mode,
        'prior_mode': prior_mode,
        'venues': venues,
        'min_v': min_v,
        'req_coin': req_coin,
        'h_days': h_days,
        'delay_days': delay_days,
        'shift_h': shift_h,
        'use_med_center': use_med_center,
        'theta_out': theta_out,
        'exit_mode': exit_mode,
        'n_exit': n_exit,
        'sign_mult': sign_mult,
        'leg_filter': leg_filter,
    }


PROFILE_CONFIGS = {
    'p01': _make_cfg(),
    'p02': _make_cfg(h_days=5),
    'p03': _make_cfg(h_days=2),
    'p04': _make_cfg(delay_days=1),
    'p05': _make_cfg(prior_mode='w90_static'),
    'p06': _make_cfg(prior_mode='px_adj_w90'),
    'p07': _make_cfg(mode='kl_ret', h_days=3, use_med_center=False),
    'p08': _make_cfg(mode='kl_rvol_ret', h_days=3, use_med_center=False),
    'p09': _make_cfg(mode='m5_global_ls', h_days=3, use_med_center=True),
    'p10': _make_cfg(mode='m5_taker', h_days=3, use_med_center=False),
    'p11': _make_cfg(theta_out=0.25),
    'p12': _make_cfg(exit_mode='trail_only', n_exit=5),
    'p13': _make_cfg(mode='lambda_cnt', prior_mode='w90_static'),
    'p14': _make_cfg(mode='usd_tier'),
    'p15': _make_cfg(mode='whale_only'),
    'p16': _make_cfg(mode='retail_only'),
    'p17': _make_cfg(mode='short_liq_only'),
    'p18': _make_cfg(mode='long_liq_only'),
    'p19': _make_cfg(use_med_center=False),
    'p20': _make_cfg(mode='lambda_cnt_orth'),
    'p21': _make_cfg(mode='ret_orth'),
    'p22': _make_cfg(sign_mult=-1.0),
    'p23': _make_cfg(venues=CORE3_VENUES, min_v=2, req_coin=True),
    'p24': _make_cfg(venues=(2,), min_v=1, req_coin=False),
    'p25': _make_cfg(venues=(0,), min_v=1, req_coin=True),
    'p26': _make_cfg(venues=(1,), min_v=1, req_coin=True),
    'p27': _make_cfg(venues=COIN2_VENUES, min_v=2, req_coin=True),
    'p28': _make_cfg(shift_h=0),
    'p29': _make_cfg(leg_filter='long_only'),
    'p30': _make_cfg(leg_filter='short_only'),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(idx, pd.DatetimeIndex):
        if idx.isna().any():
            raise ValueError('DatetimeIndex contains NaT')
        dt = idx.tz_convert('UTC').tz_localize(None) if idx.tz is not None else idx
        return dt.to_numpy(dtype='datetime64[ms]').astype(np.int64)
    arr = np.asarray(idx)
    if np.issubdtype(arr.dtype, np.datetime64):
        if pd.isna(arr).any():
            raise ValueError('datetime64 index contains NaT')
        return arr.astype('datetime64[ms]').astype(np.int64)
    vals = pd.to_numeric(pd.Index(idx), errors='coerce').to_numpy(dtype=np.float64)
    if not np.all(np.isfinite(vals)):
        raise ValueError('Non-finite index timestamps')
    return vals.astype(np.int64)


def _compute_dense_1h_features(bar_open_ms, px_raw):
    h0 = int(bar_open_ms[0])
    h_idx = ((bar_open_ms - h0) // BAR_MS).astype(np.int64)
    n_h = int(h_idx[-1]) + 1
    dense_px = np.full(n_h, np.nan, dtype=np.float64)
    clean_px = np.where(np.isfinite(px_raw) & (px_raw > 0.0), px_raw, np.nan)
    dense_px[h_idx] = clean_px

    r_1h = np.full(n_h, np.nan, dtype=np.float64)
    if n_h > 1:
        p0 = dense_px[:-1]
        p1 = dense_px[1:]
        ok = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.full(n_h - 1, np.nan, dtype=np.float64)
        lr[ok] = np.log(p1[ok] / p0[ok])
        lr[np.abs(lr) > 1.0] = np.nan
        r_1h[1:] = lr

    ann = math.sqrt(8760.0)
    sigma_eff = np.full(n_h, np.nan, dtype=np.float64)
    fin = np.isfinite(r_1h).astype(np.int64)
    rz = np.where(np.isfinite(r_1h), r_1h, 0.0)
    c_n = np.concatenate(([0], np.cumsum(fin)))
    c_s = np.concatenate(([0.0], np.cumsum(rz)))
    c_s2 = np.concatenate(([0.0], np.cumsum(rz * rz)))

    def _roll_std(win, min_obs):
        out = np.full(n_h, np.nan, dtype=np.float64)
        idx = np.arange(n_h)
        st = np.maximum(0, idx - win + 1)
        cnt = c_n[idx + 1] - c_n[st]
        s1 = c_s[idx + 1] - c_s[st]
        s2 = c_s2[idx + 1] - c_s2[st]
        ok_w = cnt >= min_obs
        if np.any(ok_w):
            c_ok = cnt[ok_w].astype(np.float64)
            mean_v = s1[ok_w] / c_ok
            var_v = (s2[ok_w] - c_ok * mean_v * mean_v) / np.maximum(c_ok - 1.0, 1.0)
            out[ok_w] = np.sqrt(np.maximum(var_v, 0.0)) * ann
        return out

    s_2d = _roll_std(48, 24)
    s_20d = _roll_std(480, 240)
    both_ok = np.isfinite(s_2d) & np.isfinite(s_20d)
    sigma_eff[both_ok] = np.maximum(s_2d[both_ok], s_20d[both_ok])
    return h0, h_idx, dense_px, r_1h, sigma_eff


def _build_calendar_grid(bar_close_ms, shift_ms):
    cids = (bar_close_ms - shift_ms - 1) // DAY_MS + 1
    cid0 = int(cids[0])
    cid1 = int(cids[-1])
    n_days = cid1 - cid0 + 1
    day_cids = np.arange(cid0, cid1 + 1, dtype=np.int64)
    day_close_ms = day_cids * DAY_MS + shift_ms
    day_start_ms = day_close_ms - DAY_MS
    is_close_bar = ((bar_close_ms - shift_ms) % DAY_MS) == 0
    day_has_close = np.zeros(n_days, dtype=np.bool_)
    close_bar_pos = np.full(n_days, -1, dtype=np.int64)
    for pos in np.flatnonzero(is_close_bar):
        d = int(cids[pos] - cid0)
        if 0 <= d < n_days:
            day_has_close[d] = True
            close_bar_pos[d] = pos
    return {
        'cid0': cid0,
        'n_days': n_days,
        'day_close_ms': day_close_ms,
        'day_start_ms': day_start_ms,
        'day_has_close': day_has_close,
        'close_bar_pos': close_bar_pos,
        'is_close_bar': is_close_bar,
        'bar_cids': cids,
    }


def _build_symbol_daily_price(cal_grid, h0, h_idx, dense_px, r_1h, raw_start_ms):
    n_days = cal_grid['n_days']
    day_close_ms = cal_grid['day_close_ms']
    day_has_close = cal_grid['day_has_close']
    close_bar_pos = cal_grid['close_bar_pos']

    px_day = np.full(n_days, np.nan, dtype=np.float64)
    for d in range(n_days):
        pos = int(close_bar_pos[d])
        if pos >= 0:
            px_day[d] = dense_px[h_idx[pos]]

    r_1d = np.full(n_days, np.nan, dtype=np.float64)
    for d in range(1, n_days):
        if day_has_close[d] and day_has_close[d - 1]:
            p0 = px_day[d - 1]
            p1 = px_day[d]
            if np.isfinite(p0) and np.isfinite(p1) and p0 > 0.0 and p1 > 0.0:
                lr = math.log(p1 / p0)
                if abs(lr) <= 1.0:
                    r_1d[d] = lr
    r_1d[day_close_ms < raw_start_ms] = np.nan

    rv_1d = np.full(n_days, np.nan, dtype=np.float64)
    rv_frz = np.zeros(n_days, dtype=np.bool_)
    n_h = len(r_1h)
    for d in range(n_days):
        if not day_has_close[d]:
            continue
        hi_end = int((day_close_ms[d] - BAR_MS - h0) // BAR_MS)
        hi_st = hi_end - 23
        if hi_st < 0 or hi_end >= n_h:
            continue
        sl = r_1h[hi_st : hi_end + 1]
        fin = sl[np.isfinite(sl)]
        if len(fin) >= 12:
            msq = float(np.mean(fin * fin))
            if msq <= 1e-24:
                rv_frz[d] = True
            else:
                rv_1d[d] = 0.5 * math.log(msq)

    return {'px_day': px_day, 'r_1d': r_1d, 'rv_1d': rv_1d, 'rv_frz': rv_frz}


def _dedup_3key_last(key_u, av, ts):
    n = len(key_u)
    if n <= 1:
        return None
    k_eq = key_u[1:] == key_u[:-1]
    av_eq = av[1:] == av[:-1]
    ts_ge = ts[1:] >= ts[:-1]
    mono_k = bool(
        np.all((key_u[1:] > key_u[:-1]) | (k_eq & ((av[1:] > av[:-1]) | (av_eq & ts_ge))))
    )
    if mono_k:
        mono = True
    else:
        mono = bool(
            np.all((av[1:] > av[:-1]) | (av_eq & ((key_u[1:] > key_u[:-1]) | (k_eq & ts_ge))))
        )
    if mono:
        dup_mask = k_eq & av_eq
        if not np.any(dup_mask):
            return None
        keep = np.empty(n, dtype=np.bool_)
        keep[:-1] = ~dup_mask
        keep[-1] = True
        return np.flatnonzero(keep)
    del k_eq, av_eq, ts_ge
    order = np.lexsort((ts, av, key_u))
    k_s = key_u[order]
    av_s = av[order]
    keep = np.empty(n, dtype=np.bool_)
    keep[:-1] = (k_s[:-1] != k_s[1:]) | (av_s[:-1] != av_s[1:])
    keep[-1] = True
    return order[keep]


def _decode_cat_chunk(col, st, en, map_fn, cache):
    chunk_s = col.iloc[st:en]
    if isinstance(chunk_s.dtype, pd.CategoricalDtype):
        cats = chunk_s.cat.categories
        if cache[0] is not cats:
            lut = np.full(max(len(cats), 1), -1, dtype=np.int8)
            for idx_c, val in enumerate(cats):
                lut[idx_c] = map_fn(val)
            cache[0] = cats
            cache[1] = lut
        else:
            lut = cache[1]
        codes = chunk_s.cat.codes.to_numpy(copy=False)
        out = np.full(len(codes), -1, dtype=np.int8)
        ok = codes >= 0
        if np.any(ok):
            out[ok] = lut[codes[ok]]
        return out
    codes, uniques = pd.factorize(chunk_s, sort=False)
    lut = np.full(max(len(uniques), 1), -1, dtype=np.int8)
    for idx_u, val in enumerate(uniques):
        lut[idx_u] = map_fn(val)
    out = np.full(len(codes), -1, dtype=np.int8)
    ok = codes >= 0
    if np.any(ok):
        out[ok] = lut[codes[ok]]
    return out


def _read_ts_chunk(col, st, en):
    chunk_s = col.iloc[st:en]
    dt = chunk_s.dtype
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.integer):
        arr = chunk_s.to_numpy(dtype=np.int64, copy=False)
        return arr, np.ones(len(arr), dtype=np.bool_)
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.floating):
        arr_f = chunk_s.to_numpy(dtype=np.float64, copy=False)
    else:
        arr_f = pd.to_numeric(chunk_s, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
    fin = np.isfinite(arr_f) & (arr_f >= -9.0e18) & (arr_f <= 9.0e18)
    arr = np.zeros(len(arr_f), dtype=np.int64)
    if np.any(fin):
        arr[fin] = arr_f[fin].astype(np.int64)
    return arr, fin


def _parse_chunk_col(col_series, st, en, sub_local, allow_neg):
    raw_s = col_series.iloc[st:en]
    dt = raw_s.dtype
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.floating):
        arr = raw_s.to_numpy(copy=False)[sub_local].astype(np.float64, copy=False)
        non_null = ~np.isnan(arr)
        bad = np.isinf(arr)
        if not allow_neg:
            bad = bad | (non_null & (~bad) & (arr < 0.0))
        val = np.where(np.isfinite(arr), np.abs(arr) if allow_neg else arr, 0.0)
        return val, bad
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.integer):
        arr = raw_s.to_numpy(copy=False)[sub_local].astype(np.float64, copy=False)
        bad = (arr < 0.0) if (not allow_neg) else np.zeros(len(arr), dtype=np.bool_)
        val = np.abs(arr) if allow_neg else arr
        return val, bad
    sub_s = raw_s.iloc[sub_local]
    non_null = sub_s.notna().to_numpy(dtype=np.bool_)
    num = pd.to_numeric(sub_s, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
    bad = non_null & (~np.isfinite(num))
    if not allow_neg:
        bad = bad | (non_null & np.isfinite(num) & (num < 0.0))
    val = np.where(np.isfinite(num), np.abs(num) if allow_neg else num, 0.0)
    return val, bad


def _ingest_hb_liq(hb_df, bar_close_ms, cal_grid, shift_ms, raw_start_ms, need_usd, active_venues):
    n_days = cal_grid['n_days']
    cid0 = cal_grid['cid0']
    day_start_ms = cal_grid['day_start_ms']
    day_close_ms = cal_grid['day_close_ms']
    day_has_close = cal_grid['day_has_close']
    max_close_ms = int(bar_close_ms[-1])

    shape = (2, 3, n_days)
    s_act = np.full(shape, np.nan, dtype=np.float64)
    l_act = np.full(shape, np.nan, dtype=np.float64)
    s_zact = np.full(shape, np.nan, dtype=np.float64)
    l_zact = np.full(shape, np.nan, dtype=np.float64)

    active_v_list = tuple(sorted(set(int(v) for v in active_venues)))
    if hb_df is None or len(hb_df) == 0 or len(active_v_list) == 0:
        return {'s': s_act, 'l': l_act, 'sz': s_zact, 'lz': l_zact}

    active_v_set = set(active_v_list)
    n_act_v = len(active_v_list)
    v_to_local = np.full(3, -1, dtype=np.int8)
    for loc_i, v_i in enumerate(active_v_list):
        v_to_local[v_i] = loc_i

    def _map_sym(val):
        return SYM_IDX.get(str(val).strip(), -1)

    def _map_ex(val):
        v_i = VENUE_IDX.get(str(val).strip(), -1)
        return v_i if v_i in active_v_set else -1

    def _map_var(val):
        st_v = str(val).strip()
        if st_v.endswith('.0'):
            st_v = st_v[:-2]
        return int(st_v) if st_v in ('1', '2', '3', '4', '5', '6', '7') else -1

    n_rows = len(hb_df)
    col_sym = hb_df['symbol']
    col_ex = hb_df['exchange']
    col_var = hb_df['variant']
    col_av = hb_df['available_ts']
    col_ts = hb_df['ts']
    if need_usd:
        col_l = hb_df['long_liquidation']
        col_s = hb_df['short_liquidation']
        allow_neg = True
    else:
        col_l = hb_df['long_count']
        col_s = hb_df['short_count']
        allow_neg = False

    sym_cache = [None, None]
    ex_cache = [None, None]
    var_cache = [None, None]

    s_sum = np.zeros(shape, dtype=np.float64)
    l_sum = np.zeros(shape, dtype=np.float64)
    sz_sum = np.zeros(shape, dtype=np.float64)
    lz_sum = np.zeros(shape, dtype=np.float64)
    corrupt = np.zeros(shape, dtype=np.bool_)
    dirty_day = np.zeros(shape, dtype=np.bool_)

    use_fast_slots = n_days <= MAX_FAST_SLOT_DAYS
    seen_slot = (
        np.zeros((2 * n_act_v * 7, n_days, 1440), dtype=np.bool_)
        if use_fast_slots
        else None
    )

    for st in range(0, n_rows, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_rows)
        sym_c = _decode_cat_chunk(col_sym, st, en, _map_sym, sym_cache)
        ex_c = _decode_cat_chunk(col_ex, st, en, _map_ex, ex_cache)
        var_c = _decode_cat_chunk(col_var, st, en, _map_var, var_cache)
        av_c, av_fin = _read_ts_chunk(col_av, st, en)
        ts_c, ts_fin = _read_ts_chunk(col_ts, st, en)

        base_ok = (
            (sym_c >= 0) & (ex_c >= 0) & (var_c >= 1)
            & av_fin & ts_fin
            & (av_c > 0) & (av_c <= max_close_ms) & (av_c >= ts_c)
        )
        if not np.any(base_ok):
            del sym_c, ex_c, var_c, av_c, av_fin, ts_c, ts_fin, base_ok
            continue

        idx_ok = np.flatnonzero(base_ok).astype(np.int32)
        del av_fin, ts_fin, base_ok
        av_f = av_c[idx_ok]
        del av_c

        pos_b = np.searchsorted(bar_close_ms, av_f, side='left')
        in_b = pos_b < len(bar_close_ms)
        pos_b_cl = np.minimum(pos_b, len(bar_close_ms) - 1)
        cid_av = (av_f - shift_ms - 1) // DAY_MS + 1
        cid_bar = (bar_close_ms[pos_b_cl] - shift_ms - 1) // DAY_MS + 1
        d_f = cid_av - cid0
        align_ok = in_b & (cid_av == cid_bar) & (d_f >= 0) & (d_f < n_days)
        d_cl = np.clip(d_f, 0, n_days - 1)
        align_ok = align_ok & day_has_close[d_cl]
        del pos_b, in_b, pos_b_cl, cid_av, cid_bar, d_cl
        if not np.any(align_ok):
            del sym_c, ex_c, var_c, ts_c, idx_ok, av_f, d_f, align_ok
            continue

        sub_local = idx_ok[align_ok]
        sym_a = sym_c[sub_local]
        ex_a = ex_c[sub_local]
        var_a = var_c[sub_local]
        av_a = av_f[align_ok]
        ts_a = ts_c[sub_local]
        d_a = d_f[align_ok].astype(np.int32)
        del sym_c, ex_c, var_c, ts_c, idx_ok, av_f, d_f, align_ok

        l_val, l_bad = _parse_chunk_col(col_l, st, en, sub_local, allow_neg)
        s_val, s_bad = _parse_chunk_col(col_s, st, en, sub_local, allow_neg)
        bad_row = l_bad | s_bad
        if np.any(bad_row):
            br = np.flatnonzero(bad_row)
            corrupt[sym_a[br], ex_a[br], d_a[br]] = True
            del br
        del sub_local, l_bad, s_bad, bad_row

        if not use_fast_slots:
            dirty_day[sym_a, ex_a, d_a] = True
            del sym_a, ex_a, var_a, av_a, ts_a, d_a, l_val, s_val
            continue

        key_u = ((sym_a.astype(np.int16) * 3 + ex_a.astype(np.int16)) * 8 + var_a.astype(np.int16)).astype(np.int8)
        keep_i = _dedup_3key_last(key_u, av_a, ts_a)
        del key_u, ts_a
        if keep_i is not None:
            sym_k = sym_a[keep_i]
            ex_k = ex_a[keep_i]
            var_k = var_a[keep_i]
            av_k = av_a[keep_i]
            d_k = d_a[keep_i]
            l_k = l_val[keep_i]
            s_k = s_val[keep_i]
            del sym_a, ex_a, var_a, av_a, d_a, l_val, s_val, keep_i
        else:
            sym_k = sym_a
            ex_k = ex_a
            var_k = var_a
            av_k = av_a
            d_k = d_a
            l_k = l_val
            s_k = s_val
            del sym_a, ex_a, var_a, av_a, d_a, l_val, s_val

        slot_m = np.clip((av_k - day_start_ms[d_k] - 1) // 60_000, 0, 1439).astype(np.int16)
        key_loc = (
            (sym_k.astype(np.int16) * n_act_v + v_to_local[ex_k].astype(np.int16)) * 7
            + (var_k.astype(np.int16) - 1)
        )
        collided = seen_slot[key_loc, d_k, slot_m]
        if np.any(collided):
            dirty_day[sym_k[collided], ex_k[collided], d_k[collided]] = True
        seen_slot[key_loc, d_k, slot_m] = True
        del slot_m, key_loc, collided, av_k

        z_k = var_k.astype(np.float64) - 4.0
        for s_i in (0, 1):
            for e_i in active_v_list:
                m = (sym_k == s_i) & (ex_k == e_i)
                if not np.any(m):
                    continue
                dm = d_k[m]
                sm = s_k[m]
                lm = l_k[m]
                zm = z_k[m]
                s_sum[s_i, e_i] += np.bincount(dm, weights=sm, minlength=n_days)[:n_days]
                l_sum[s_i, e_i] += np.bincount(dm, weights=lm, minlength=n_days)[:n_days]
                sz_sum[s_i, e_i] += np.bincount(dm, weights=zm * sm, minlength=n_days)[:n_days]
                lz_sum[s_i, e_i] += np.bincount(dm, weights=zm * lm, minlength=n_days)[:n_days]
        del sym_k, ex_k, var_k, d_k, l_k, s_k, z_k

    dist_cnt = np.zeros(shape, dtype=np.int32)
    if seen_slot is not None:
        slots_5d = seen_slot.reshape(2, n_act_v, 7, n_days, 1440)
        for s_i in (0, 1):
            for loc_i, e_i in enumerate(active_v_list):
                dist_cnt[s_i, e_i] = slots_5d[s_i, loc_i].any(axis=0).sum(axis=1, dtype=np.int32)
        del slots_5d, seen_slot

    if np.any(dirty_day):
        dirty_triples = np.argwhere(dirty_day)
        n_dirty = len(dirty_triples)
        for b_st in range(0, n_dirty, DIRTY_PAIR_BATCH):
            b_triples = dirty_triples[b_st : b_st + DIRTY_PAIR_BATCH]
            batch_mask = np.zeros(shape, dtype=np.bool_)
            batch_mask[b_triples[:, 0], b_triples[:, 1], b_triples[:, 2]] = True
            for s_i, e_i, d_i in b_triples:
                s_sum[s_i, e_i, d_i] = 0.0
                l_sum[s_i, e_i, d_i] = 0.0
                sz_sum[s_i, e_i, d_i] = 0.0
                lz_sum[s_i, e_i, d_i] = 0.0
                dist_cnt[s_i, e_i, d_i] = 0

            parts_sym, parts_ex, parts_var = [], [], []
            parts_av, parts_ts, parts_d = [], [], []
            parts_l, parts_s = [], []
            for st in range(0, n_rows, CHUNK_ROWS):
                en = min(st + CHUNK_ROWS, n_rows)
                sym_c = _decode_cat_chunk(col_sym, st, en, _map_sym, sym_cache)
                ex_c = _decode_cat_chunk(col_ex, st, en, _map_ex, ex_cache)
                var_c = _decode_cat_chunk(col_var, st, en, _map_var, var_cache)
                av_c, av_fin = _read_ts_chunk(col_av, st, en)
                ts_c, ts_fin = _read_ts_chunk(col_ts, st, en)
                base_ok = (
                    (sym_c >= 0) & (ex_c >= 0) & (var_c >= 1)
                    & av_fin & ts_fin
                    & (av_c > 0) & (av_c <= max_close_ms) & (av_c >= ts_c)
                )
                if not np.any(base_ok):
                    del sym_c, ex_c, var_c, av_c, av_fin, ts_c, ts_fin, base_ok
                    continue
                idx_ok = np.flatnonzero(base_ok).astype(np.int32)
                av_f = av_c[idx_ok]
                del av_c, av_fin, ts_fin, base_ok
                pos_b = np.searchsorted(bar_close_ms, av_f, side='left')
                in_b = pos_b < len(bar_close_ms)
                pos_b_cl = np.minimum(pos_b, len(bar_close_ms) - 1)
                cid_av = (av_f - shift_ms - 1) // DAY_MS + 1
                cid_bar = (bar_close_ms[pos_b_cl] - shift_ms - 1) // DAY_MS + 1
                d_f = cid_av - cid0
                align_ok = in_b & (cid_av == cid_bar) & (d_f >= 0) & (d_f < n_days)
                d_cl = np.clip(d_f, 0, n_days - 1)
                align_ok = align_ok & day_has_close[d_cl]
                del pos_b, in_b, pos_b_cl, cid_av, cid_bar, d_cl
                if not np.any(align_ok):
                    del sym_c, ex_c, var_c, ts_c, idx_ok, av_f, d_f, align_ok
                    continue
                sub_local = idx_ok[align_ok]
                sym_a = sym_c[sub_local]
                ex_a = ex_c[sub_local]
                d_a = d_f[align_ok].astype(np.int32)
                in_batch = batch_mask[sym_a, ex_a, d_a]
                if not np.any(in_batch):
                    del sym_c, ex_c, var_c, ts_c, idx_ok, av_f, d_f, align_ok, sub_local, sym_a, ex_a, d_a, in_batch
                    continue
                sub_b = sub_local[in_batch]
                av_a = av_f[align_ok]
                l_val, _ = _parse_chunk_col(col_l, st, en, sub_b, allow_neg)
                s_val, _ = _parse_chunk_col(col_s, st, en, sub_b, allow_neg)
                parts_sym.append(sym_a[in_batch])
                parts_ex.append(ex_a[in_batch])
                parts_var.append(var_c[sub_b])
                parts_av.append(av_a[in_batch])
                parts_ts.append(ts_c[sub_b])
                parts_d.append(d_a[in_batch])
                parts_l.append(l_val)
                parts_s.append(s_val)
                del sym_c, ex_c, var_c, ts_c, idx_ok, av_f, d_f, align_ok, sub_local, sym_a, ex_a, d_a, in_batch, sub_b, av_a

            if not parts_sym:
                continue
            b_sym = np.concatenate(parts_sym)
            b_ex = np.concatenate(parts_ex)
            b_var = np.concatenate(parts_var)
            b_av = np.concatenate(parts_av)
            b_ts = np.concatenate(parts_ts)
            b_d = np.concatenate(parts_d)
            b_l = np.concatenate(parts_l)
            b_s = np.concatenate(parts_s)
            del parts_sym, parts_ex, parts_var, parts_av, parts_ts, parts_d, parts_l, parts_s

            key_u = ((b_sym.astype(np.int16) * 3 + b_ex.astype(np.int16)) * 8 + b_var.astype(np.int16)).astype(np.int8)
            keep_i = _dedup_3key_last(key_u, b_av, b_ts)
            del key_u, b_ts
            if keep_i is not None:
                b_sym = b_sym[keep_i]
                b_ex = b_ex[keep_i]
                b_var = b_var[keep_i]
                b_av = b_av[keep_i]
                b_d = b_d[keep_i]
                b_l = b_l[keep_i]
                b_s = b_s[keep_i]
                del keep_i
            b_z = b_var.astype(np.float64) - 4.0

            for s_i in (0, 1):
                for e_i in active_v_list:
                    m = (b_sym == s_i) & (b_ex == e_i)
                    if not np.any(m):
                        continue
                    dm = b_d[m]
                    avm = b_av[m]
                    min_idx = np.clip((avm - day_start_ms[dm] - 1) // 60_000, 0, 1439)
                    m_key = (dm.astype(np.int64) << 11) | min_idx.astype(np.int64)
                    uniq_m = np.unique(m_key)
                    dc_b = np.bincount(uniq_m >> 11, minlength=n_days)[:n_days]
                    ss_b = np.bincount(dm, weights=b_s[m], minlength=n_days)[:n_days]
                    ls_b = np.bincount(dm, weights=b_l[m], minlength=n_days)[:n_days]
                    sz_b = np.bincount(dm, weights=b_z[m] * b_s[m], minlength=n_days)[:n_days]
                    lz_b = np.bincount(dm, weights=b_z[m] * b_l[m], minlength=n_days)[:n_days]
                    bm = batch_mask[s_i, e_i]
                    dist_cnt[s_i, e_i, bm] = dc_b[bm].astype(np.int32)
                    s_sum[s_i, e_i, bm] = ss_b[bm]
                    l_sum[s_i, e_i, bm] = ls_b[bm]
                    sz_sum[s_i, e_i, bm] = sz_b[bm]
                    lz_sum[s_i, e_i, bm] = lz_b[bm]
            del b_sym, b_ex, b_var, b_av, b_d, b_l, b_s, b_z

    for s_i in (0, 1):
        for e_i in active_v_list:
            valid_d = (
                day_has_close
                & (dist_cnt[s_i, e_i] >= MIN_DIST_MINS)
                & (day_close_ms >= raw_start_ms)
                & (~corrupt[s_i, e_i])
            )
            if e_i == 0:
                straddle = (day_start_ms < BYBIT_RESET_MS) & (day_close_ms > BYBIT_RESET_MS)
                valid_d = valid_d & (~straddle)
            s_act[s_i, e_i, valid_d] = s_sum[s_i, e_i, valid_d]
            l_act[s_i, e_i, valid_d] = l_sum[s_i, e_i, valid_d]
            s_zact[s_i, e_i, valid_d] = sz_sum[s_i, e_i, valid_d]
            l_zact[s_i, e_i, valid_d] = lz_sum[s_i, e_i, valid_d]

    return {'s': s_act, 'l': l_act, 'sz': s_zact, 'lz': l_zact}


def _ingest_metrics_5m_daily(m_df, close_df, bar_close_ms, cal_grid, raw_start_ms, sym, col_name):
    n_days = cal_grid['n_days']
    cid0 = cal_grid['cid0']
    day_close_ms = cal_grid['day_close_ms']
    day_has_close = cal_grid['day_has_close']
    out = np.full(n_days, np.nan, dtype=np.float64)
    blk_frz = np.zeros(n_days, dtype=np.bool_)
    if m_df is None or sym not in m_df.columns:
        return out, blk_frz

    s_aligned = m_df[sym].reindex(close_df.index)
    non_null = s_aligned.notna().to_numpy(dtype=np.bool_)
    num = pd.to_numeric(s_aligned, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
    hard_bad = non_null & ((~np.isfinite(num)) | (num < 0.0) | (num > 1000.0))
    soft_zero = non_null & np.isfinite(num) & (num == 0.0)
    good = non_null & np.isfinite(num) & (num > 0.0) & (num <= 1000.0)

    good_pos = np.flatnonzero(good)
    good_ts = bar_close_ms[good_pos]
    good_vals = num[good_pos]

    bar_d = cal_grid['bar_cids'] - cid0
    for d in range(n_days):
        if (not day_has_close[d]) or day_close_ms[d] < raw_start_ms:
            continue
        m_d = bar_d == d
        if not np.any(m_d):
            continue
        if np.any(hard_bad[m_d]):
            continue
        nn_cnt = int(np.sum(non_null[m_d]))
        if nn_cnt == 0:
            continue
        if int(np.sum(soft_zero[m_d])) > 0.10 * nn_cnt:
            continue
        g_vals = num[m_d & good]
        if len(g_vals) < 6:
            continue
        hi_i = int(np.searchsorted(good_ts, day_close_ms[d], side='right'))
        lo_i = int(np.searchsorted(good_ts, day_close_ms[d] - 36 * BAR_MS, side='right'))
        win_v = good_vals[lo_i:hi_i]
        if len(win_v) >= 6 and len(np.unique(np.round(win_v, 10))) < 3:
            blk_frz[d] = True
            continue
        if col_name == 'global_account_ls_ratio':
            out[d] = float(np.mean(-100.0 * g_vals / (1.0 + g_vals)))
        else:
            out[d] = float(np.mean(np.clip(np.log(g_vals), -6.0, 6.0)))
    return out, blk_frz


def _ema_clip_free(x, h_days, day_close_ms_sl, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    k_len = 3 * h_days + 1
    lags = np.arange(k_len, dtype=np.float64)
    w = np.power(0.5, lags / float(h_days))
    w_tot = float(np.sum(w))
    fin = np.isfinite(x)
    xz = np.where(fin, x, 0.0)
    num = np.convolve(xz, w, mode='full')[:n]
    den = np.convolve(fin.astype(np.float64), w, mode='full')[:n]
    ok = fin & (den >= 0.50 * w_tot) & (day_close_ms_sl >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _is_venue_frozen(a_90, s_90, l_90, sz_90, lz_90, min_tot_thresh):
    fin_idx = np.flatnonzero(np.isfinite(a_90))
    if len(fin_idx) >= 4:
        tail4 = fin_idx[-4:]
        s4, l4, sz4, lz4 = s_90[tail4], l_90[tail4], sz_90[tail4], lz_90[tail4]
        tot4 = s4 + l4
        if np.all(np.isfinite(tot4)) and np.min(tot4) >= min_tot_thresh:
            tol_s = 1e-12 * max(float(np.median(np.abs(s4))), 1.0)
            tol_l = 1e-12 * max(float(np.median(np.abs(l4))), 1.0)
            tol_sz = 1e-12 * max(float(np.median(np.abs(sz4))), 1.0)
            tol_lz = 1e-12 * max(float(np.median(np.abs(lz4))), 1.0)
            if (
                np.ptp(s4) <= tol_s
                and np.ptp(l4) <= tol_l
                and np.ptp(sz4) <= tol_sz
                and np.ptp(lz4) <= tol_lz
            ):
                return True
    if len(fin_idx) >= 6:
        a6 = a_90[fin_idx[-6:]]
        med_a6 = float(np.median(np.abs(a6)))
        if np.all(np.abs(a6) > 1e-12) and np.ptp(a6) <= 1e-12 * max(med_a6, 1.0):
            return True
    return False


def _compute_venue_a_ext(
    mode, prior_mode, s_v, l_v, s_z, l_z, lp_eff, cm_r, cm_eff, prior_off, lag_off
):
    n_ext = lag_off + W_90
    sl_ext = slice(prior_off, prior_off + n_ext)
    sl_90 = slice(prior_off + lag_off, prior_off + lag_off + W_90)

    if prior_mode == 'px_adj_w90' and mode != 'lambda_cnt':
        s_ze = s_z - lp_eff * s_v
        l_ze = l_z - lp_eff * l_v
    else:
        s_ze = s_z
        l_ze = l_z

    tot_eff = s_v + l_v
    tot_90 = tot_eff[sl_90]
    pos_m = cm_r & np.isfinite(tot_90) & (tot_90 > 0.0)
    if int(np.sum(pos_m)) < MIN_POS_DAYS:
        return None, None, np.nan, True

    tp = tot_90[pos_m]
    med_t = float(np.median(tp))
    if not (np.isfinite(med_t) and med_t > 0.0):
        return None, None, np.nan, True

    s_v_e = s_v[sl_ext]
    l_v_e = l_v[sl_ext]
    lam_ext = np.log1p(np.maximum(s_v_e, 0.0) / med_t) - np.log1p(np.maximum(l_v_e, 0.0) / med_t)
    if mode == 'lambda_cnt':
        return lam_ext, lam_ext, med_t, False

    n0 = 0.50 * med_t
    cap_90 = 5.0 * med_t
    sc_90 = np.minimum(1.0, cap_90 / tp)
    sz90 = s_ze[sl_90][pos_m]
    lz90 = l_ze[sl_90][pos_m]
    den_90 = float(np.sum(sc_90 * tp))
    if not (np.isfinite(den_90) and den_90 > 0.0):
        return None, None, np.nan, True
    mu0_w90 = float(np.sum(sc_90 * (sz90 + lz90)) / den_90)
    if not np.isfinite(mu0_w90):
        return None, None, np.nan, True

    if prior_mode == 'local_21d':
        pos_eff = cm_eff & np.isfinite(tot_eff) & (tot_eff > 0.0) & np.isfinite(s_ze) & np.isfinite(l_ze)
        t_clean = np.where(pos_eff, tot_eff, 0.0)
        t_safe = np.where(pos_eff, tot_eff, 1.0)
        sz_clean = np.where(pos_eff, s_ze, 0.0)
        lz_clean = np.where(pos_eff, l_ze, 0.0)
        sc_pr = np.where(pos_eff, np.minimum(1.0, (2.0 * med_t) / t_safe), 0.0)
        w_den = sc_pr * t_clean
        w_num = sc_pr * (sz_clean + lz_clean)
        c_cnt = np.concatenate(([0], np.cumsum(pos_eff.astype(np.int64))))
        c_den = np.concatenate(([0.0], np.cumsum(w_den)))
        c_num = np.concatenate(([0.0], np.cumsum(w_num)))
        p_idx = np.arange(prior_off, prior_off + n_ext, dtype=np.int64)
        pr_cnt = c_cnt[p_idx] - c_cnt[p_idx - W_PRIOR]
        pr_den = c_den[p_idx] - c_den[p_idx - W_PRIOR]
        pr_num = c_num[p_idx] - c_num[p_idx - W_PRIOR]
        ok_pr = (pr_cnt >= MIN_PRIOR_POS) & (pr_den > 0.0)
        mu0_vec = np.where(ok_pr, pr_num / np.where(ok_pr, pr_den, 1.0), mu0_w90)
    else:
        mu0_vec = np.full(n_ext, mu0_w90, dtype=np.float64)

    s_ze_e = s_ze[sl_ext]
    l_ze_e = l_ze[sl_ext]
    g_s = (s_ze_e + n0 * mu0_vec) / (s_v_e + n0)
    g_l = (l_ze_e + n0 * mu0_vec) / (l_v_e + n0)
    if mode == 'whale_only':
        a_ext = np.maximum(g_s - mu0_vec, 0.0) - np.maximum(g_l - mu0_vec, 0.0)
    elif mode == 'retail_only':
        a_ext = np.minimum(g_s - mu0_vec, 0.0) - np.minimum(g_l - mu0_vec, 0.0)
    elif mode == 'short_liq_only':
        a_ext = g_s - mu0_vec
    elif mode == 'long_liq_only':
        a_ext = -(g_l - mu0_vec)
    else:
        a_ext = g_s - g_l

    return a_ext, lam_ext, med_t, False


def _subsets_desc(v_list, req_min, need_coin):
    out_subs = []
    n_c = len(v_list)
    for sz in range(n_c, req_min - 1, -1):
        if sz <= 0:
            continue
        if sz == n_c:
            cand_s = [tuple(v_list)]
        elif sz == 2 and n_c == 3:
            cand_s = [(v_list[0], v_list[1]), (v_list[0], v_list[2]), (v_list[1], v_list[2])]
        elif sz == 1:
            cand_s = [(x,) for x in v_list]
        else:
            cand_s = []
        for sub in cand_s:
            if need_coin and not any(v in (0, 1) for v in sub):
                continue
            out_subs.append(sub)
    return out_subs


def _eval_liq_signal(cfg, s_i, eval_d, liq, cal_grid, sym_px, mean_start_ms):
    h_days = cfg['h_days']
    lag_off = 3 * h_days
    prior_mode = cfg['prior_mode']
    prior_off = W_PRIOR if prior_mode == 'local_21d' else 0
    w0 = eval_d - W_90 + 1
    we0 = w0 - lag_off
    we0_eff = we0 - prior_off
    if eval_d < 0 or w0 < 0 or we0 < 0 or we0_eff < 0:
        return False, False, np.nan

    day_start_ms = cal_grid['day_start_ms']
    day_close_ms = cal_grid['day_close_ms']
    px_day = sym_px['px_day']
    r_1d = sym_px['r_1d']

    sl_eff = slice(we0_eff, eval_d + 1)
    sl_ext_in_eff = slice(prior_off, prior_off + lag_off + W_90)
    sl_90_in_eff = slice(prior_off + lag_off, prior_off + lag_off + W_90)
    sl_90_in_ext = slice(lag_off, lag_off + W_90)

    dc_ext = day_close_ms[we0 : eval_d + 1]
    ds_eff = day_start_ms[sl_eff]

    byb_post = bool(day_close_ms[eval_d] > BYBIT_RESET_MS)
    venues_cfg = cfg['venues']
    min_v = cfg['min_v']
    req_coin = cfg['req_coin']
    mode = cfg['mode']
    use_med_center = cfg['use_med_center']
    is_usd = mode == 'usd_tier'

    solo_byb_ramp = (len(venues_cfg) == 1) and (venues_cfg[0] == 0) and byb_post and (day_start_ms[w0] < BYBIT_RESET_MS)
    eff_min_req = MIN_VALID_BYB_RAMP if solo_byb_ramp else MIN_VALID_90

    if prior_mode == 'px_adj_w90' and mode != 'lambda_cnt':
        px_eff = px_day[sl_eff]
        px_safe = np.maximum(np.where(np.isfinite(px_eff), px_eff, 1.0), 1e-30)
        lp_eff = np.where(np.isfinite(px_eff) & (px_eff > 0.0), np.log10(px_safe), np.nan)
        px_ok_eff = np.isfinite(lp_eff)
    else:
        lp_eff = None
        px_ok_eff = np.ones(len(ds_eff), dtype=np.bool_)

    m_r_90_mask = np.ones(W_90, dtype=np.bool_)
    m_r_90_vals = None
    ret_is_flat = False
    if mode == 'ret_orth':
        r_ext = r_1d[we0 : eval_d + 1]
        r_90 = r_ext[sl_90_in_ext]
        fin_r_ext = np.isfinite(r_ext)
        ema_r_hd = np.isfinite(_ema_clip_free(np.where(fin_r_ext, 1.0, np.nan), h_days, dc_ext, mean_start_ms))[sl_90_in_ext]
        if (not fin_r_ext[-1]) or int(np.sum(fin_r_ext[sl_90_in_ext])) < eff_min_req or (not ema_r_hd[-1]) or int(np.sum(ema_r_hd)) < eff_min_req:
            return False, False, np.nan
        r_f = r_90[np.isfinite(r_90)]
        sd_r = float(np.std(r_f, ddof=1)) if len(r_f) > 1 else 0.0
        med_abs_r = float(np.median(np.abs(r_f)))
        sc_r = max(1.4826 * med_abs_r, 0.5 * sd_r)
        if (not np.isfinite(sc_r)) or sc_r <= 1e-12 or (len(r_f) >= 4 and float(np.ptp(r_f[-4:])) <= 1e-12 * max(med_abs_r, 1.0)):
            ret_is_flat = True
            m_r_90_mask = ema_r_hd
        else:
            u_r_ext = np.tanh(r_ext / (2.0 * sc_r))
            m_r_ext = _ema_clip_free(u_r_ext, h_days, dc_ext, mean_start_ms)
            m_r_90_vals = m_r_ext[sl_90_in_ext]
            m_r_90_mask = np.isfinite(m_r_90_vals)
            if (not m_r_90_mask[-1]) or int(np.sum(m_r_90_mask)) < eff_min_req:
                return False, False, np.nan

    v_data = {}
    cand_venues = []
    for v in venues_cfg:
        if v == 0 and byb_post and (len(venues_cfg) > 1) and (day_start_ms[we0_eff] < BYBIT_RESET_MS):
            continue
        s_e = liq['s'][s_i, v, sl_eff].copy()
        l_e = liq['l'][s_i, v, sl_eff].copy()
        sz_e = liq['sz'][s_i, v, sl_eff].copy()
        lz_e = liq['lz'][s_i, v, sl_eff].copy()
        if v == 0 and byb_post:
            pre_m = ds_eff < BYBIT_RESET_MS
            s_e[pre_m] = np.nan
            l_e[pre_m] = np.nan
            sz_e[pre_m] = np.nan
            lz_e[pre_m] = np.nan
        raw_ok_eff = np.isfinite(s_e) & np.isfinite(l_e) & np.isfinite(sz_e) & np.isfinite(lz_e) & px_ok_eff
        raw_ok_ext = raw_ok_eff[sl_ext_in_eff]
        ema_ok_ext = np.isfinite(_ema_clip_free(np.where(raw_ok_ext, 1.0, np.nan), h_days, dc_ext, mean_start_ms))
        v_data[v] = (s_e, l_e, sz_e, lz_e, raw_ok_eff, raw_ok_ext, ema_ok_ext)
        cand_venues.append(v)

    subs = _subsets_desc(cand_venues, min_v, req_coin)

    wd_q = None
    for sub in subs:
        cm_r = np.ones(W_90, dtype=np.bool_)
        cm_m = m_r_90_mask.copy()
        for v in sub:
            cm_r &= v_data[v][4][sl_90_in_eff]
            cm_m &= v_data[v][6][sl_90_in_ext]
        if cm_r[-1] and cm_m[-1] and int(np.sum(cm_r)) >= eff_min_req and int(np.sum(cm_m)) >= eff_min_req:
            wd_q = sub
            break
    if wd_q is None:
        return False, False, np.nan
    if ret_is_flat:
        return True, True, np.nan

    floor_m = FLOOR_M_BASE / math.sqrt(float(h_days) / 3.0)
    for sub in subs:
        cm_eff = np.ones(len(ds_eff), dtype=np.bool_)
        cm_r = np.ones(W_90, dtype=np.bool_)
        cm_m = m_r_90_mask.copy()
        for v in sub:
            cm_eff &= v_data[v][4]
            cm_r &= v_data[v][4][sl_90_in_eff]
            cm_m &= v_data[v][6][sl_90_in_ext]
        if not (cm_r[-1] and cm_m[-1] and int(np.sum(cm_r)) >= eff_min_req and int(np.sum(cm_m)) >= eff_min_req):
            continue

        ok_all = True
        m_list = []
        lam_m_list = []
        for v in sub:
            s_e, l_e, sz_e, lz_e, _, raw_ok_ext, _ = v_data[v]
            a_ext, lam_ext, med_t, is_quiet = _compute_venue_a_ext(
                mode, prior_mode, s_e, l_e, sz_e, lz_e, lp_eff, cm_r, cm_eff, prior_off, lag_off
            )
            if is_quiet or a_ext is None:
                ok_all = False
                break
            a_ext = np.where(raw_ok_ext, a_ext, np.nan)
            a_90 = a_ext[sl_90_in_ext]
            min_tot_th = max(0.05 * med_t, 1e-6) if is_usd else 5.0
            if _is_venue_frozen(a_90, s_e[sl_90_in_eff], l_e[sl_90_in_eff], sz_e[sl_90_in_eff], lz_e[sl_90_in_eff], min_tot_th):
                ok_all = False
                break
            a_cm = a_90[cm_r]
            if not np.all(np.isfinite(a_cm)):
                ok_all = False
                break
            sd_a = float(np.std(a_cm, ddof=1)) if len(a_cm) > 1 else 0.0
            if not (np.isfinite(sd_a) and sd_a > 1e-9):
                ok_all = False
                break
            loc_a = float(np.median(a_cm)) if use_med_center else 0.0
            mad_a = float(np.median(np.abs(a_cm - loc_a)))
            sc_a = max(1.4826 * mad_a, 0.5 * sd_a)
            if not (np.isfinite(sc_a) and sc_a > 1e-12):
                ok_all = False
                break
            phi_ext = np.tanh((a_ext - loc_a) / (2.0 * sc_a))
            m_ext = _ema_clip_free(phi_ext, h_days, dc_ext, mean_start_ms)
            m_90 = m_ext[sl_90_in_ext]
            if not np.all(np.isfinite(m_90[cm_m])):
                ok_all = False
                break
            sd_m = float(np.std(m_90[cm_m], ddof=1)) if int(np.sum(cm_m)) > 1 else 0.0
            if not (np.isfinite(sd_m) and sd_m > 1e-9):
                ok_all = False
                break
            m_list.append(m_90)

            if mode == 'lambda_cnt_orth':
                lam_e = np.where(raw_ok_ext, lam_ext, np.nan)
                l_cm = lam_e[sl_90_in_ext][cm_r]
                if not np.all(np.isfinite(l_cm)):
                    ok_all = False
                    break
                sd_l = float(np.std(l_cm, ddof=1)) if len(l_cm) > 1 else 0.0
                if not (np.isfinite(sd_l) and sd_l > 1e-9):
                    ok_all = False
                    break
                loc_l = float(np.median(l_cm)) if use_med_center else 0.0
                sc_l = max(1.4826 * float(np.median(np.abs(l_cm - loc_l))), 0.5 * sd_l)
                if not (np.isfinite(sc_l) and sc_l > 1e-12):
                    ok_all = False
                    break
                phi_l = np.tanh((lam_e - loc_l) / (2.0 * sc_l))
                ml_90 = _ema_clip_free(phi_l, h_days, dc_ext, mean_start_ms)[sl_90_in_ext]
                if not np.all(np.isfinite(ml_90[cm_m])):
                    ok_all = False
                    break
                lam_m_list.append(ml_90)

        if not ok_all:
            continue

        d_raw = cfg['sign_mult'] * np.mean(np.vstack(m_list), axis=0)
        if mode == 'lambda_cnt_orth':
            x_full = np.mean(np.vstack(lam_m_list), axis=0)
            y_cm, x_cm = d_raw[cm_m], x_full[cm_m]
            vx = float(np.var(x_cm, ddof=1))
            if not (np.isfinite(vx) and vx > 1e-10):
                continue
            b_lam = float(np.cov(y_cm, x_cm, ddof=1)[0, 1]) / vx
            d_raw = d_raw - b_lam * x_full
        elif mode == 'ret_orth':
            y_cm, x_cm = d_raw[cm_m], m_r_90_vals[cm_m]
            vx = float(np.var(x_cm, ddof=1))
            if not (np.isfinite(vx) and vx > 1e-10):
                continue
            b_mr = float(np.cov(y_cm, x_cm, ddof=1)[0, 1]) / vx
            d_raw = d_raw - b_mr * m_r_90_vals

        d_cm = d_raw[cm_m]
        sd_d = float(np.std(d_cm, ddof=1)) if len(d_cm) > 1 else 0.0
        if not (np.isfinite(sd_d) and sd_d > 1e-6):
            continue
        rms_d = float(math.sqrt(float(np.mean(d_cm * d_cm))))
        z_m = float(d_raw[-1] / max(rms_d, floor_m))
        if not np.isfinite(z_m):
            continue
        return True, False, z_m

    return True, True, np.nan


def _eval_non_liq_signal(cfg, eval_d, cal_grid, sym_px, m5_arr, m5_frz, mean_start_ms):
    h_days = cfg['h_days']
    lag_off = 3 * h_days
    w0 = eval_d - W_90 + 1
    we0 = w0 - lag_off
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan

    mode = cfg['mode']
    dc_ext = cal_grid['day_close_ms'][we0 : eval_d + 1]
    sl90 = slice(lag_off, lag_off + W_90)
    use_med_center = cfg['use_med_center']
    floor_m = FLOOR_M_BASE / math.sqrt(float(h_days) / 3.0)

    if mode in ('kl_ret', 'kl_rvol_ret'):
        raw_ext = sym_px['r_1d'][we0 : eval_d + 1]
        frz_ext = np.zeros(len(raw_ext), dtype=np.bool_)
    else:
        if m5_arr is None:
            return False, False, np.nan
        raw_ext = m5_arr[we0 : eval_d + 1]
        frz_ext = m5_frz[we0 : eval_d + 1]

    has_data_ext = np.isfinite(raw_ext) | frz_ext
    has_data_90 = has_data_ext[sl90]
    ema_hd_90 = np.isfinite(_ema_clip_free(np.where(has_data_ext, 1.0, np.nan), h_days, dc_ext, mean_start_ms))[sl90]
    if (not has_data_90[-1]) or int(np.sum(has_data_90)) < MIN_VALID_90 or (not ema_hd_90[-1]) or int(np.sum(ema_hd_90)) < MIN_VALID_90:
        return False, False, np.nan

    rv_90 = None
    rvf_90 = None
    if mode == 'kl_rvol_ret':
        rv_90 = sym_px['rv_1d'][w0 : eval_d + 1]
        rvf_90 = sym_px['rv_frz'][w0 : eval_d + 1]
        rv_hd = np.isfinite(rv_90) | rvf_90
        joint_hd = ema_hd_90 & rv_hd
        if (not joint_hd[-1]) or int(np.sum(joint_hd)) < MIN_VALID_90:
            return False, False, np.nan

    if frz_ext[-1]:
        return True, True, np.nan
    fin_90 = np.isfinite(raw_ext[sl90])
    if (not fin_90[-1]) or int(np.sum(fin_90)) < MIN_VALID_90:
        return True, True, np.nan
    vals_90 = raw_ext[sl90][fin_90]
    med_abs = float(np.median(np.abs(vals_90)))
    if len(vals_90) >= 4 and float(np.ptp(vals_90[-4:])) <= 1e-12 * max(med_abs, 1.0):
        return True, True, np.nan
    sd_raw = float(np.std(vals_90, ddof=1)) if len(vals_90) > 1 else 0.0
    if not (np.isfinite(sd_raw) and sd_raw > 1e-12 * max(med_abs, 1.0)):
        return True, True, np.nan
    loc = float(np.median(vals_90)) if use_med_center else 0.0
    sc = max(1.4826 * float(np.median(np.abs(vals_90 - loc))), 0.5 * sd_raw)
    if not (np.isfinite(sc) and sc > 1e-12):
        return True, True, np.nan

    phi_ext = np.tanh((raw_ext - loc) / (2.0 * sc))
    m_90 = _ema_clip_free(phi_ext, h_days, dc_ext, mean_start_ms)[sl90]
    fin_m = np.isfinite(m_90)
    if (not fin_m[-1]) or int(np.sum(fin_m)) < MIN_VALID_90:
        return True, True, np.nan

    if mode == 'kl_rvol_ret':
        if rvf_90[-1] or (not np.isfinite(rv_90[-1])):
            return True, True, np.nan
        joint_ok = fin_m & np.isfinite(rv_90)
        if (not joint_ok[-1]) or int(np.sum(joint_ok)) < MIN_VALID_90:
            return True, True, np.nan
        rv_ok = rv_90[joint_ok]
        sd_rv = float(np.std(rv_ok, ddof=1)) if len(rv_ok) > 1 else 0.0
        if not (np.isfinite(sd_rv) and sd_rv > 1e-9):
            return True, True, np.nan
        med_rv = float(np.median(rv_ok))
        sc_rv = max(1.4826 * float(np.median(np.abs(rv_ok - med_rv))), 0.5 * sd_rv)
        if not (np.isfinite(sc_rv) and sc_rv > 1e-12):
            return True, True, np.nan
        z_rv_90 = np.clip((rv_90 - med_rv) / sc_rv, -3.0, 3.0)
        w_rv_90 = 1.0 / (1.0 + np.exp(-2.0 * z_rv_90))
        q_90 = m_90 * w_rv_90
        q_ok = q_90[joint_ok]
        sd_q = float(np.std(q_ok, ddof=1)) if len(q_ok) > 1 else 0.0
        if not (np.isfinite(sd_q) and sd_q > 1e-6):
            return True, True, np.nan
        rms_q = float(math.sqrt(float(np.mean(q_ok * q_ok))))
        return True, False, float(cfg['sign_mult'] * q_90[-1] / max(rms_q, floor_m))

    m_cm = m_90[fin_m]
    sd_m = float(np.std(m_cm, ddof=1)) if len(m_cm) > 1 else 0.0
    if not (np.isfinite(sd_m) and sd_m > 1e-6):
        return True, True, np.nan
    rms_m = float(math.sqrt(float(np.mean(m_cm * m_cm))))
    return True, False, float(cfg['sign_mult'] * m_90[-1] / max(rms_m, floor_m))


def target_weights(ctx, params=None):
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(0.0, index=ctx.index[:0], columns=SYMBOLS, dtype=np.float64)
    for sym in SYMBOLS:
        if sym not in close_df.columns:
            return pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)

    prof = params.get('profile', 'p01') if params is not None else 'p01'
    if prof is None:
        prof = 'p01'
    if prof not in PROFILE_CONFIGS:
        raise ValueError('Unsupported profile: ' + repr(prof))
    cfg = PROFILE_CONFIGS[prof]

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_open_ms)

    shift_ms = int(cfg['shift_h']) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    delay_days = int(cfg['delay_days'])
    max_hold_ms = (3 + delay_days) * DAY_MS

    mode = cfg['mode']
    need_liq = mode not in ('kl_ret', 'kl_rvol_ret', 'm5_global_ls', 'm5_taker')
    need_usd = mode == 'usd_tier'

    cal_grid = _build_calendar_grid(bar_close_ms, shift_ms)
    dense_info = {}
    sym_px_map = {}
    for sym in SYMBOLS:
        px_raw = close_df[sym].to_numpy(dtype=np.float64)
        h0, h_idx, dense_px, r_1h, sigma_eff = _compute_dense_1h_features(bar_open_ms, px_raw)
        dense_info[sym] = (h0, h_idx, dense_px, sigma_eff)
        sym_px_map[sym] = _build_symbol_daily_price(cal_grid, h0, h_idx, dense_px, r_1h, raw_start_ms)

    liq = None
    if need_liq:
        hb_df = ctx.hyblock('hb_liquidation')
        liq = _ingest_hb_liq(
            hb_df, bar_close_ms, cal_grid, shift_ms, raw_start_ms, need_usd, cfg['venues']
        )
        del hb_df

    m5_daily = {}
    if mode == 'm5_global_ls':
        m_df = ctx.metric('global_account_ls_ratio')
        for sym in SYMBOLS:
            m5_daily[sym] = _ingest_metrics_5m_daily(
                m_df, close_df, bar_close_ms, cal_grid, raw_start_ms, sym, 'global_account_ls_ratio'
            )
    elif mode == 'm5_taker':
        m_df = ctx.metric('taker_buy_sell_ratio')
        for sym in SYMBOLS:
            m5_daily[sym] = _ingest_metrics_5m_daily(
                m_df, close_df, bar_close_ms, cal_grid, raw_start_ms, sym, 'taker_buy_sell_ratio'
            )

    weights = np.zeros((n_bars, 2), dtype=np.float64)
    exit_mode = cfg['exit_mode']
    n_exit = int(cfg['n_exit'])
    min_exit_valid = int(math.ceil(0.75 * n_exit))
    theta_out = float(cfg['theta_out'])
    is_close_bar = cal_grid['is_close_bar']
    bar_cids = cal_grid['bar_cids']
    cid0 = cal_grid['cid0']

    for s_i, sym in enumerate(SYMBOLS):
        _, h_idx, dense_px, sigma_eff_h = dense_info[sym]
        sym_px = sym_px_map[sym]
        px_day = sym_px['px_day']
        px_raw = close_df[sym].to_numpy(dtype=np.float64)
        m5_arr, m5_frz = m5_daily.get(sym, (None, None))

        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        rearm_long = True
        rearm_short = True
        stop_long_d = -1
        stop_short_d = -1

        for i in range(n_bars):
            px_i = px_raw[i]
            b_close = int(bar_close_ms[i])
            hi = int(h_idx[i])

            if not (np.isfinite(px_i) and px_i > 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_d = -1
                stop_short_d = -1
                weights[i, s_i] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0:
                if (last_valid_dec_ts is None) or ((b_close - last_valid_dec_ts) > max_hold_ms):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    rearm_long = True
                    rearm_short = True
                    stop_long_d = -1
                    stop_short_d = -1
                    flushed_outage = True

            fresh_action = flushed_outage
            sig_eff_i = float(sigma_eff_h[hi])

            if is_close_bar[i] and (b_close >= active_start_ms) and (not flushed_outage):
                d = int(bar_cids[i] - cid0)
                eval_d = d - delay_days

                st24 = max(0, hi - 23)
                sl24 = dense_px[st24 : hi + 1]
                fin24 = sl24[np.isfinite(sl24) & (sl24 > 0.0)]
                if hi >= 23 and len(fin24) < 2:
                    price_flat_24h = True
                elif len(fin24) >= 2:
                    med_p = float(np.median(fin24))
                    price_flat_24h = (med_p <= 1e-30) or (float(np.ptp(fin24)) <= 1e-12 * med_p)
                else:
                    price_flat_24h = False

                ch_ok = False
                ch_flat = False
                lo_exit = np.nan
                hi_exit = np.nan
                px_eval = px_day[eval_d] if 0 <= eval_d < len(px_day) else np.nan
                if exit_mode == 'trail_only' and eval_d >= n_exit:
                    ch_sl = px_day[eval_d - n_exit : eval_d]
                    ch_fin = ch_sl[np.isfinite(ch_sl) & (ch_sl > 0.0)]
                    if len(ch_fin) >= min_exit_valid and np.isfinite(px_eval) and px_eval > 0.0:
                        lo_exit = float(np.min(ch_fin))
                        hi_exit = float(np.max(ch_fin))
                        med_ch = float(np.median(ch_fin))
                        ch_ok = True
                        ch_flat = (med_ch <= 1e-30) or ((hi_exit - lo_exit) <= 1e-12 * med_ch)

                if price_flat_24h or ch_flat:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    rearm_long = True
                    rearm_short = True
                    stop_long_d = -1
                    stop_short_d = -1
                    fresh_action = True
                else:
                    if need_liq:
                        sig_valid, flat_db, z_m = _eval_liq_signal(
                            cfg, s_i, eval_d, liq, cal_grid, sym_px, mean_start_ms
                        )
                    else:
                        sig_valid, flat_db, z_m = _eval_non_liq_signal(
                            cfg, eval_d, cal_grid, sym_px, m5_arr, m5_frz, mean_start_ms
                        )
                    dec_valid = sig_valid if exit_mode == 'osc' else (sig_valid and ch_ok)
                    if dec_valid:
                        last_valid_dec_ts = b_close

                    if sig_valid and flat_db:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        rearm_long = True
                        rearm_short = True
                        stop_long_d = -1
                        stop_short_d = -1
                        fresh_action = True
                    elif exit_mode == 'osc':
                        if sig_valid and np.isfinite(z_m):
                            long_trig = z_m >= Z_IN
                            short_trig = z_m <= -Z_IN
                            if dir_state == 0:
                                if (long_trig or short_trig) and np.isfinite(sig_eff_i):
                                    dir_state = 1 if long_trig else -1
                                    eff_e = max(sig_eff_i, VOL_FLOOR)
                                    locked_w = min(W_CAP, VOL_TARGET / eff_e)
                                    locked_sigma = eff_e
                                    fresh_action = True
                            elif dir_state == 1:
                                if short_trig:
                                    if np.isfinite(sig_eff_i):
                                        dir_state = -1
                                        eff_e = max(sig_eff_i, VOL_FLOOR)
                                        locked_w = min(W_CAP, VOL_TARGET / eff_e)
                                        locked_sigma = eff_e
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_action = True
                                elif z_m <= theta_out:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_action = True
                            elif dir_state == -1:
                                if long_trig:
                                    if np.isfinite(sig_eff_i):
                                        dir_state = 1
                                        eff_e = max(sig_eff_i, VOL_FLOOR)
                                        locked_w = min(W_CAP, VOL_TARGET / eff_e)
                                        locked_sigma = eff_e
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_action = True
                                elif z_m >= -theta_out:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_action = True
                    else:
                        if dir_state == 0:
                            if (not rearm_long) and (
                                (sig_valid and (not flat_db) and np.isfinite(z_m) and z_m <= 0.25)
                                or (stop_long_d >= 0 and (d - stop_long_d) >= cfg['h_days'])
                            ):
                                rearm_long = True
                                stop_long_d = -1
                            if (not rearm_short) and (
                                (sig_valid and (not flat_db) and np.isfinite(z_m) and z_m >= -0.25)
                                or (stop_short_d >= 0 and (d - stop_short_d) >= cfg['h_days'])
                            ):
                                rearm_short = True
                                stop_short_d = -1
                            if dec_valid and (not flat_db) and np.isfinite(z_m) and np.isfinite(sig_eff_i):
                                if z_m >= Z_IN and px_eval >= lo_exit and rearm_long:
                                    dir_state = 1
                                    eff_e = max(sig_eff_i, VOL_FLOOR)
                                    locked_w = min(W_CAP, VOL_TARGET / eff_e)
                                    locked_sigma = eff_e
                                    fresh_action = True
                                elif z_m <= -Z_IN and px_eval <= hi_exit and rearm_short:
                                    dir_state = -1
                                    eff_e = max(sig_eff_i, VOL_FLOOR)
                                    locked_w = min(W_CAP, VOL_TARGET / eff_e)
                                    locked_sigma = eff_e
                                    fresh_action = True
                        elif dir_state == 1 and ch_ok and px_eval < lo_exit:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            if (not sig_valid) or (not np.isfinite(z_m)) or (z_m > 0.25):
                                rearm_long = False
                                stop_long_d = d
                            fresh_action = True
                        elif dir_state == -1 and ch_ok and px_eval > hi_exit:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            if (not sig_valid) or (not np.isfinite(z_m)) or (z_m < -0.25):
                                rearm_short = False
                                stop_short_d = d
                            fresh_action = True

            if dir_state != 0:
                if (last_valid_dec_ts is None) or ((b_close - last_valid_dec_ts) >= max_hold_ms):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    rearm_long = True
                    rearm_short = True
                    stop_long_d = -1
                    stop_short_d = -1
                    fresh_action = True

            if (dir_state != 0) and (not fresh_action) and np.isfinite(sig_eff_i):
                eff_now = max(sig_eff_i, VOL_FLOOR)
                if np.isfinite(locked_sigma) and eff_now >= TRIM_RATIO * locked_sigma:
                    w_raw = min(W_CAP, VOL_TARGET / eff_now)
                    locked_w = min(locked_w, w_raw, locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            weights[i, s_i] = float(dir_state) * locked_w if dir_state != 0 else 0.0

    gross = np.abs(weights[:, 0]) + np.abs(weights[:, 1])
    over = gross > 1.0
    if np.any(over):
        weights[over] /= gross[over, None]

    leg_filter = cfg['leg_filter']
    if leg_filter == 'long_only':
        weights = np.where(weights > 0.0, weights, 0.0)
    elif leg_filter == 'short_only':
        weights = np.where(weights < 0.0, weights, 0.0)

    return pd.DataFrame(weights, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
