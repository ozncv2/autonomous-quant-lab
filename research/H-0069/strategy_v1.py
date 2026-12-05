import math

import numpy as np
import pandas as pd

SYMBOLS = ['BTCUSDT', 'ETHUSDT']
TIMEFRAME = '1h'
DATASETS = [
    'hb_volume_delta@binance_spot',
    'hb_volume_delta@binance_perp_stable',
    'metrics_5m',
]
LEVERAGE = 1.0

BAR_MS = 3600000
MIN_MS = 60000
DAY_MS = 86400000
CHUNK_ROWS = 2000000
RAW_START_MS = 1703030400000
MEAN_START_DATE_MS = 1704844800000
ACTIVE_DATE_MS = 1715731200000
VOL_TGT = 0.06
VOL_FLR = 0.15
W_CAP = 0.175
TRIM_MULT = 1.5
HOURS_PER_YEAR = 8760.0


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError('Missing timestamp in index')
    if pd.api.types.is_integer_dtype(idx.dtype):
        return idx.to_numpy(dtype=np.int64, copy=False)
    if isinstance(idx, pd.DatetimeIndex):
        base = pd.Timestamp('1970-01-01', tz=idx.tz)
        return ((idx - base) // pd.Timedelta('1ms')).to_numpy(dtype=np.int64)
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError('Unparseable timestamp in index')
    base = pd.Timestamp('1970-01-01', tz='UTC')
    return ((dt - base) // pd.Timedelta('1ms')).to_numpy(dtype=np.int64)


def _utc_dow(ts_ms):
    return int(((int(ts_ms) // DAY_MS) + 3) % 7)


def _add_sched_ms(ts_ms, k_steps, sched_mode):
    if sched_mode == 'weekend':
        return int(ts_ms) + 5 * DAY_MS
    cur = int(ts_ms)
    rem = int(k_steps)
    while rem > 0:
        cur += DAY_MS
        if _utc_dow(cur) < 5:
            rem -= 1
    return cur


def _next_fri_close_ms(ts_ms):
    dow = _utc_dow(ts_ms)
    if dow >= 4:
        return int(ts_ms)
    return int(ts_ms) + (4 - dow) * DAY_MS


def _calc_exit_ms(ts_c, cfg):
    ex_ms = _add_sched_ms(ts_c, cfg['k_hold'], cfg['sched_mode'])
    if cfg['wknd_flat']:
        ex_ms = min(ex_ms, _next_fri_close_ms(ts_c))
    return ex_ms


def _max_true_run(mask_bool):
    if len(mask_bool) == 0 or (not np.any(mask_bool)):
        return 0
    padded = np.concatenate(([False], mask_bool, [False]))
    diff = np.diff(padded.astype(np.int8))
    starts = np.flatnonzero(diff == 1)
    ends = np.flatnonzero(diff == -1)
    return int(np.max(ends - starts)) if len(starts) > 0 else 0


def _ema_weights(h_half):
    if h_half <= 1:
        return np.array([1.0], dtype=np.float64), 1.0
    klen = 3 * int(h_half) + 1
    lags = np.arange(klen, dtype=np.float64)
    w = np.power(0.5, lags / float(h_half))
    return w, float(w.sum())


def _ema_clip_free(arr, h_half, valid_start_idx):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    if h_half <= 1:
        out = np.where(np.isfinite(arr), arr, np.nan)
        if valid_start_idx > 0:
            out[: min(valid_start_idx, n)] = np.nan
        return out
    w, w_tot = _ema_weights(h_half)
    klen = len(w)
    if n < klen:
        return out
    fin = np.isfinite(arr)
    vals0 = np.where(fin, arr, 0.0)
    maskf = fin.astype(np.float64)
    num = np.convolve(vals0, w, mode='valid')
    den = np.convolve(maskf, w, mode='valid')
    cur_fin = fin[klen - 1:]
    ok = cur_fin & (den >= 0.50 * w_tot)
    out[klen - 1:] = np.where(ok, num / np.where(ok, den, 1.0), np.nan)
    if valid_start_idx > 0:
        out[: min(valid_start_idx, n)] = np.nan
    return out


def _ema_reach(hd_mask, h_half, valid_start_idx):
    n = len(hd_mask)
    out = np.zeros(n, dtype=bool)
    if n == 0:
        return out
    if h_half <= 1:
        out = hd_mask.copy()
        if valid_start_idx > 0:
            out[: min(valid_start_idx, n)] = False
        return out
    w, w_tot = _ema_weights(h_half)
    klen = len(w)
    if n < klen:
        return out
    den = np.convolve(hd_mask.astype(np.float64), w, mode='valid')
    out[klen - 1:] = hd_mask[klen - 1:] & (den >= 0.50 * w_tot)
    if valid_start_idx > 0:
        out[: min(valid_start_idx, n)] = False
    return out


def _winsor_mad_scale(x, use_med_center):
    xf = x[np.isfinite(x)]
    if len(xf) < 2:
        return 0.0, 0.0, False
    med = float(np.median(xf)) if use_med_center else 0.0
    dev = xf - med
    mad_s = 1.4826 * float(np.median(np.abs(dev)))
    lo, hi = np.percentile(dev, [5.0, 95.0])
    w_sd = float(np.std(np.clip(dev, lo, hi), ddof=1))
    sc = max(mad_s, 0.5 * w_sd)
    raw_sd = float(np.std(xf, ddof=1))
    med_abs = max(float(np.median(np.abs(xf))), 1e-30)
    ok = (sc > 1e-30) and (raw_sd > 1e-12 * med_abs)
    return med, sc, ok


def _roll_vol(cs_c, cs_1, cs_2, idx_arr, win, min_c, ann):
    lo = np.maximum(0, idx_arr - win)
    cnt = cs_c[idx_arr] - cs_c[lo]
    s1 = cs_1[idx_arr] - cs_1[lo]
    s2 = cs_2[idx_arr] - cs_2[lo]
    ok = cnt >= min_c
    cnt_f = np.where(ok, cnt, 2).astype(np.float64)
    var = np.maximum(0.0, (s2 - (s1 * s1) / cnt_f) / np.maximum(cnt_f - 1.0, 1.0))
    return np.where(ok, np.sqrt(var) * ann, np.nan)


def _build_dense_1h(close_df):
    ann = math.sqrt(HOURS_PER_YEAR)
    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    h0_open = int(bar_open_ms[0] // BAR_MS)
    h1_open = int(bar_open_ms[-1] // BAR_MS)
    n_h = h1_open - h0_open + 1
    bar_h_idx = (bar_open_ms // BAR_MS - h0_open).astype(np.int64)
    has_bar = np.zeros(n_h, dtype=bool)
    has_bar[bar_h_idx] = True
    h_close_ms = (h0_open + np.arange(n_h, dtype=np.int64) + 1) * BAR_MS
    px_dense = {}
    r1h_dense = {}
    sig_eff_dense = {}
    for s in SYMBOLS:
        px = np.full(n_h, np.nan, dtype=np.float64)
        if s in close_df.columns:
            raw_c = pd.to_numeric(close_df[s], errors='coerce').to_numpy(dtype=np.float64)
            raw_c = np.where(np.isfinite(raw_c) & (raw_c > 0.0), raw_c, np.nan)
            px[bar_h_idx] = raw_c
        r1h = np.full(n_h, np.nan, dtype=np.float64)
        if n_h > 1:
            valid_p = np.isfinite(px[1:]) & np.isfinite(px[:-1]) & (px[1:] > 0.0) & (px[:-1] > 0.0)
            lr = np.full(n_h - 1, np.nan, dtype=np.float64)
            lr[valid_p] = np.log(px[1:][valid_p] / px[:-1][valid_p])
            lr = np.where(np.abs(lr) <= 1.0, lr, np.nan)
            r1h[1:] = lr
        fin_r = np.isfinite(r1h)
        r0 = np.where(fin_r, r1h, 0.0)
        cs_c = np.concatenate(([0], np.cumsum(fin_r, dtype=np.int64)))
        cs_1 = np.concatenate(([0.0], np.cumsum(r0)))
        cs_2 = np.concatenate(([0.0], np.cumsum(r0 * r0)))
        idx_arr = np.arange(n_h, dtype=np.int64) + 1
        v2d = _roll_vol(cs_c, cs_1, cs_2, idx_arr, 48, 24, ann)
        v20d = _roll_vol(cs_c, cs_1, cs_2, idx_arr, 480, 240, ann)
        sig_eff = np.full(n_h, np.nan, dtype=np.float64)
        both_v = np.isfinite(v2d) & np.isfinite(v20d)
        sig_eff[both_v] = np.maximum(v2d[both_v], v20d[both_v])
        px_dense[s] = px
        r1h_dense[s] = r1h
        sig_eff_dense[s] = sig_eff
    return {
        'bar_open_ms': bar_open_ms,
        'bar_close_ms': bar_close_ms,
        'bar_h_idx': bar_h_idx,
        'h0_open': h0_open,
        'n_h': n_h,
        'has_bar': has_bar,
        'h_close_ms': h_close_ms,
        'px': px_dense,
        'r1h': r1h_dense,
        'sig_eff': sig_eff_dense,
    }


def _dedup_keep_last_3key(k1, k2, k3):
    n = len(k1)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    mono = (k1[1:] > k1[:-1]) | (
        (k1[1:] == k1[:-1]) & ((k2[1:] > k2[:-1]) | ((k2[1:] == k2[:-1]) & (k3[1:] >= k3[:-1])))
    )
    if np.all(mono):
        ord_idx = np.arange(n, dtype=np.int64)
    else:
        ord_idx = np.lexsort((k3, k2, k1))
    s1 = k1[ord_idx]
    s2 = k2[ord_idx]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (s1[:-1] != s1[1:]) | (s2[:-1] != s2[1:])
    keep[-1] = True
    return ord_idx[keep]


def _cat_encoder(series, target_map):
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        lut = np.full(max(len(cats), 1), -1, dtype=np.int16)
        for i, c in enumerate(cats):
            lut[i] = target_map.get(str(c).strip(), -1)
        codes = series.cat.codes.to_numpy(copy=False)
        return codes, lut
    codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(max(len(uniques), 1), -1, dtype=np.int16)
    for i, u in enumerate(uniques):
        lut[i] = target_map.get(str(u).strip(), -1)
    return np.asarray(codes), lut


def _cat_chunk(codes, lut, st, en):
    c = codes[st:en]
    m = c >= 0
    return np.where(m, lut[np.where(m, c, 0)], -1).astype(np.int16)


def _num_source(series):
    if isinstance(series.dtype, np.dtype) and (series.dtype.kind in 'iuf'):
        return series.to_numpy(copy=False)
    return None


def _num_chunk(series, arr, st, en):
    if arr is not None:
        a = arr[st:en]
        vals = a.astype(np.float64)
        if a.dtype.kind == 'f':
            nn = ~np.isnan(a)
        else:
            nn = np.ones(len(a), dtype=bool)
        return vals, nn
    sub = series.iloc[st:en]
    nn = sub.notna().to_numpy(dtype=bool)
    vals = pd.to_numeric(sub, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
    return vals, nn


def _apply_multi_hour_freeze_scan(raw_hr, imm_frz):
    n_h = len(raw_hr)
    frz_scan = imm_frz.copy()
    for hi in range(n_h):
        if imm_frz[hi] or (not np.isfinite(raw_hr[hi])):
            continue
        w_lo = max(0, hi - 3)
        sub_h = raw_hr[w_lo: hi + 1]
        sub_ok = np.isfinite(sub_h) & (~imm_frz[w_lo: hi + 1])
        sub_fin = sub_h[sub_ok]
        if len(sub_fin) >= 3:
            t3 = sub_fin[-3:]
            ma3 = float(np.median(np.abs(t3)))
            if float(np.ptp(t3)) <= 1e-12 * max(ma3, 1.0):
                frz_scan[hi] = True
    return np.where(frz_scan, np.nan, raw_hr), frz_scan


def _ingest_hb_vd_1h(ctx, grid, active_venues):
    n_h = grid['n_h']
    h0_open = grid['h0_open']
    has_bar = grid['has_bar']
    h_close_ms = grid['h_close_ms']
    max_close_ms = int(grid['bar_close_ms'][-1])
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {v: i for i, v in enumerate(active_venues)}
    var_map = {'bucket_all_anchor_1h': 0}
    n_v = len(active_venues)
    buf_h = [[[] for _ in range(n_v)] for _ in range(2)]
    buf_av = [[[] for _ in range(n_v)] for _ in range(2)]
    buf_ts = [[[] for _ in range(n_v)] for _ in range(2)]
    buf_val = [[[] for _ in range(n_v)] for _ in range(2)]
    corrupt_hr = np.zeros((2, n_v, n_h), dtype=bool)
    vd_df = ctx.hyblock('hb_volume_delta')
    if vd_df is not None and len(vd_df) > 0:
        n_rows = len(vd_df)
        var_codes, var_lut = _cat_encoder(vd_df['variant'], var_map)
        sym_codes, sym_lut = _cat_encoder(vd_df['symbol'], sym_map)
        ex_codes, ex_lut = _cat_encoder(vd_df['exchange'], ex_map)
        ts_ser = vd_df['ts']
        av_ser = vd_df['available_ts']
        val_ser = vd_df['volume_delta']
        ts_src = _num_source(ts_ser)
        av_src = _num_source(av_ser)
        val_src = _num_source(val_ser)
        for start in range(0, n_rows, CHUNK_ROWS):
            stop = min(start + CHUNK_ROWS, n_rows)
            vc = _cat_chunk(var_codes, var_lut, start, stop)
            m0 = vc == 0
            if not np.any(m0):
                continue
            sc = _cat_chunk(sym_codes, sym_lut, start, stop)
            ec = _cat_chunk(ex_codes, ex_lut, start, stop)
            m = m0 & (sc >= 0) & (ec >= 0)
            if not np.any(m):
                continue
            pos = np.flatnonzero(m)
            sc_p = sc[pos]
            ec_p = ec[pos]
            ts_a = _num_chunk(ts_ser, ts_src, start, stop)[0][pos]
            av_a = _num_chunk(av_ser, av_src, start, stop)[0][pos]
            ts_ok = np.isfinite(ts_a) & np.isfinite(av_a) & (av_a > 0.0) & (av_a <= float(max_close_ms)) & (av_a >= ts_a)
            if not np.any(ts_ok):
                continue
            ts_i = ts_a[ts_ok].astype(np.int64)
            av_i = av_a[ts_ok].astype(np.int64)
            sc_p = sc_p[ts_ok]
            ec_p = ec_p[ts_ok]
            val_c, nn_c = _num_chunk(val_ser, val_src, start, stop)
            sel = pos[ts_ok]
            non_null = nn_c[sel]
            val_f = val_c[sel]
            del val_c, nn_c
            h_ts = (ts_i // BAR_MS) - h0_open
            h_av = ((av_i - 1) // BAR_MS) - h0_open
            in_grid = (h_ts == h_av) & (h_ts >= 0) & (h_ts < n_h)
            if not np.any(in_grid):
                continue
            h_i = h_ts[in_grid]
            ok_bar = has_bar[h_i]
            if not np.any(ok_bar):
                continue
            idx_g = np.flatnonzero(in_grid)[ok_bar]
            h_i = h_ts[idx_g]
            sc_p = sc_p[idx_g]
            ec_p = ec_p[idx_g]
            ts_i = ts_i[idx_g]
            av_i = av_i[idx_g]
            nn_p = non_null[idx_g]
            vf_p = val_f[idx_g]
            bad = nn_p & (~np.isfinite(vf_p))
            if np.any(bad):
                corrupt_hr[sc_p[bad], ec_p[bad], h_i[bad]] = True
            for si in range(2):
                ms = sc_p == si
                if not np.any(ms):
                    continue
                for vi in range(n_v):
                    mv = ms & (ec_p == vi)
                    if np.any(mv):
                        buf_h[si][vi].append(h_i[mv].astype(np.int32))
                        buf_av[si][vi].append(av_i[mv])
                        buf_ts[si][vi].append(ts_i[mv])
                        buf_val[si][vi].append(vf_p[mv])
        del var_codes, sym_codes, ex_codes, ts_src, av_src, val_src, ts_ser, av_ser, val_ser
    del vd_df
    d_1h = np.full((2, n_v, n_h), np.nan, dtype=np.float64)
    hr_frz = np.zeros((2, n_v, n_h), dtype=bool)
    raw_ok_h = h_close_ms >= RAW_START_MS
    for si in range(2):
        for vi in range(n_v):
            if not buf_h[si][vi]:
                continue
            h_all = np.concatenate(buf_h[si][vi]).astype(np.int64)
            av_all = np.concatenate(buf_av[si][vi])
            ts_all = np.concatenate(buf_ts[si][vi])
            val_all = np.concatenate(buf_val[si][vi])
            buf_h[si][vi] = []
            buf_av[si][vi] = []
            buf_ts[si][vi] = []
            buf_val[si][vi] = []
            keep = _dedup_keep_last_3key(h_all, av_all, ts_all)
            h_d = h_all[keep]
            av_d = av_all[keep]
            val_d = val_all[keep]
            del h_all, av_all, ts_all, val_all, keep
            h_start_row = (h0_open + h_d) * BAR_MS
            min_in_hr = (av_d - h_start_row - 1) // MIN_MS
            valid_m = (min_in_hr >= 0) & (min_in_hr < 60)
            packed_min = (h_d[valid_m] << 6) | min_in_hr[valid_m]
            u_pm = np.unique(packed_min)
            grid_cnt = np.bincount(u_pm >> 6, minlength=n_h)
            del packed_min, u_pm
            fin = np.isfinite(val_d) & valid_m
            h_f = h_d[fin]
            m_f = min_in_hr[fin]
            v_f = val_d[fin]
            if len(h_f) == 0:
                continue
            fin_cnt = np.bincount(h_f, minlength=n_h)
            chg = np.flatnonzero(np.concatenate(([True], h_f[1:] != h_f[:-1], [True])))
            raw_hr = np.full(n_h, np.nan, dtype=np.float64)
            imm_frz = np.zeros(n_h, dtype=bool)
            for gi in range(len(chg) - 1):
                a = int(chg[gi])
                b = int(chg[gi + 1])
                hi = int(h_f[a])
                if corrupt_hr[si, vi, hi] or (not raw_ok_h[hi]):
                    continue
                if grid_cnt[hi] < 30 or fin_cnt[hi] < 6:
                    continue
                if m_f[b - 1] < 45:
                    continue
                sl = v_f[a:b]
                if float(np.max(np.abs(sl))) <= 1e-12:
                    imm_frz[hi] = True
                    continue
                med_abs = max(float(np.median(np.abs(sl))), 1.0)
                if len(sl) >= 30 and float(np.ptp(sl)) <= 1e-12 * med_abs:
                    imm_frz[hi] = True
                    continue
                if len(sl) >= 20:
                    tol_adj = 1e-12 * np.maximum(np.abs(sl[1:]), 1.0)
                    same_adj = np.abs(sl[1:] - sl[:-1]) <= tol_adj
                    if _max_true_run(same_adj) >= 19:
                        imm_frz[hi] = True
                        continue
                raw_hr[hi] = float(sl[-1])
            d_1h[si, vi], hr_frz[si, vi] = _apply_multi_hour_freeze_scan(raw_hr, imm_frz)
    return d_1h, hr_frz


def _ingest_hb_vd_bkt_sum_1h(ctx, grid, active_venues):
    n_h = grid['n_h']
    h0_open = grid['h0_open']
    has_bar = grid['has_bar']
    h_close_ms = grid['h_close_ms']
    max_close_ms = int(grid['bar_close_ms'][-1])
    grid_t0 = h0_open * BAR_MS
    n_min_tot = n_h * 60
    n_v = len(active_venues)
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {v: i for i, v in enumerate(active_venues)}
    var_map = {'bucket_' + str(k): k - 1 for k in range(1, 8)}
    d_1h = np.full((2, n_v, n_h), np.nan, dtype=np.float64)
    hr_frz = np.zeros((2, n_v, n_h), dtype=bool)
    raw_ok_h = h_close_ms >= RAW_START_MS
    vd_df = ctx.hyblock('hb_volume_delta')
    if vd_df is None or len(vd_df) == 0:
        return d_1h, hr_frz
    n_rows = len(vd_df)
    var_codes, var_lut = _cat_encoder(vd_df['variant'], var_map)
    sym_codes, sym_lut = _cat_encoder(vd_df['symbol'], sym_map)
    ex_codes, ex_lut = _cat_encoder(vd_df['exchange'], ex_map)
    ts_ser = vd_df['ts']
    av_ser = vd_df['available_ts']
    val_ser = vd_df['volume_delta']
    ts_src = _num_source(ts_ser)
    av_src = _num_source(av_ser)
    val_src = _num_source(val_ser)
    for si in range(2):
        val_grid = np.zeros((n_v, 7, n_min_tot), dtype=np.float64)
        av_grid = np.full((n_v, 7, n_min_tot), -1, dtype=np.int64)
        ts_grid = np.full((n_v, 7, n_min_tot), -1, dtype=np.int64)
        seen = np.zeros((n_v, 7, n_min_tot), dtype=bool)
        fin_seen = np.zeros((n_v, 7, n_min_tot), dtype=bool)
        corrupt_hr = np.zeros((n_v, n_h), dtype=bool)
        for start in range(0, n_rows, CHUNK_ROWS):
            stop = min(start + CHUNK_ROWS, n_rows)
            sc = _cat_chunk(sym_codes, sym_lut, start, stop)
            m_sym = sc == si
            if not np.any(m_sym):
                continue
            vc = _cat_chunk(var_codes, var_lut, start, stop)
            ec = _cat_chunk(ex_codes, ex_lut, start, stop)
            m = m_sym & (vc >= 0) & (ec >= 0)
            if not np.any(m):
                continue
            pos = np.flatnonzero(m)
            ec_p = ec[pos]
            vc_p = vc[pos]
            ts_a = _num_chunk(ts_ser, ts_src, start, stop)[0][pos]
            av_a = _num_chunk(av_ser, av_src, start, stop)[0][pos]
            ts_ok = np.isfinite(ts_a) & np.isfinite(av_a) & (av_a > float(grid_t0)) & (av_a <= float(max_close_ms)) & (av_a >= ts_a)
            if not np.any(ts_ok):
                continue
            ts_i = ts_a[ts_ok].astype(np.int64)
            av_i = av_a[ts_ok].astype(np.int64)
            ec_p = ec_p[ts_ok]
            vc_p = vc_p[ts_ok]
            val_c, nn_c = _num_chunk(val_ser, val_src, start, stop)
            sel = pos[ts_ok]
            non_null = nn_c[sel]
            val_f = val_c[sel]
            del val_c, nn_c
            h_ts = (ts_i // BAR_MS) - h0_open
            h_av = ((av_i - 1) // BAR_MS) - h0_open
            in_grid = (h_ts == h_av) & (h_ts >= 0) & (h_ts < n_h)
            if not np.any(in_grid):
                continue
            idx_g = np.flatnonzero(in_grid)
            ok_bar = has_bar[h_ts[idx_g]]
            if not np.any(ok_bar):
                continue
            idx_g = idx_g[ok_bar]
            h_i = h_ts[idx_g]
            ec_p = ec_p[idx_g]
            vc_p = vc_p[idx_g]
            ts_i = ts_i[idx_g]
            av_i = av_i[idx_g]
            nn_p = non_null[idx_g]
            vf_p = val_f[idx_g]
            bad = nn_p & (~np.isfinite(vf_p))
            if np.any(bad):
                corrupt_hr[ec_p[bad], h_i[bad]] = True
            good = ~bad
            if np.any(good):
                ec_g = ec_p[good]
                vc_g = vc_p[good]
                av_g = av_i[good]
                ts_g = ts_i[good]
                vf_g = vf_p[good]
                gm_g = ((av_g - 1 - grid_t0) // MIN_MS).astype(np.int64)
                key_ev = ec_g.astype(np.int64) * 7 + vc_g.astype(np.int64)
                k1 = (key_ev << 24) | gm_g
                keep = _dedup_keep_last_3key(k1, av_g, ts_g)
                ue = ec_g[keep]
                uv = vc_g[keep]
                um = gm_g[keep]
                uav = av_g[keep]
                uts = ts_g[keep]
                uvf = vf_g[keep]
                cur_seen = seen[ue, uv, um]
                cur_av = av_grid[ue, uv, um]
                cur_ts = ts_grid[ue, uv, um]
                upd = (~cur_seen) | (uav > cur_av) | ((uav == cur_av) & (uts >= cur_ts))
                if np.any(upd):
                    ue_u = ue[upd]
                    uv_u = uv[upd]
                    um_u = um[upd]
                    seen[ue_u, uv_u, um_u] = True
                    av_grid[ue_u, uv_u, um_u] = uav[upd]
                    ts_grid[ue_u, uv_u, um_u] = uts[upd]
                    is_fin_u = np.isfinite(uvf[upd])
                    fin_seen[ue_u, uv_u, um_u] = is_fin_u
                    val_grid[ue_u, uv_u, um_u] = np.where(is_fin_u, uvf[upd], 0.0)
        for vi in range(n_v):
            any_min = seen[vi].any(axis=0).reshape(n_h, 60)
            fin_min = fin_seen[vi].any(axis=0).reshape(n_h, 60)
            min_sum = val_grid[vi].sum(axis=0).reshape(n_h, 60)
            grid_cnt = any_min.sum(axis=1)
            fin_cnt = fin_min.sum(axis=1)
            raw_hr = np.full(n_h, np.nan, dtype=np.float64)
            imm_frz = np.zeros(n_h, dtype=bool)
            for hi in range(n_h):
                if corrupt_hr[vi, hi] or (not raw_ok_h[hi]) or grid_cnt[hi] < 30 or fin_cnt[hi] < 6:
                    continue
                ms = min_sum[hi]
                if float(np.max(np.abs(ms))) <= 1e-12:
                    imm_frz[hi] = True
                    continue
                tol_m = 1e-12 * np.maximum(np.abs(ms[1:]), 1.0)
                same_nz = (np.abs(ms[1:]) > 1e-12) & (np.abs(ms[1:] - ms[:-1]) <= tol_m)
                if _max_true_run(same_nz) >= 19:
                    imm_frz[hi] = True
                    continue
                raw_hr[hi] = float(ms.sum())
            d_1h[si, vi], hr_frz[si, vi] = _apply_multi_hour_freeze_scan(raw_hr, imm_frz)
        del val_grid, av_grid, ts_grid, seen, fin_seen, corrupt_hr
    del var_codes, sym_codes, ex_codes, ts_src, av_src, val_src, ts_ser, av_ser, val_ser
    del vd_df
    return d_1h, hr_frz


def _ingest_m5_1h(ctx, close_df, grid, col_name, is_global):
    n_h = grid['n_h']
    bar_h_idx = grid['bar_h_idx']
    h_close_ms = grid['h_close_ms']
    raw_ok_h = h_close_ms >= RAW_START_MS
    out = np.full((2, 1, n_h), np.nan, dtype=np.float64)
    frz = np.zeros((2, 1, n_h), dtype=bool)
    m_df = ctx.metric(col_name)
    if m_df is None or len(m_df) == 0:
        return out, frz
    aligned = m_df.reindex(close_df.index)
    for si, s in enumerate(SYMBOLS):
        if s not in aligned.columns:
            continue
        ser = aligned[s]
        nn = ser.notna().to_numpy(dtype=bool)
        vals = pd.to_numeric(ser, errors='coerce').to_numpy(dtype=np.float64)
        bad = nn & ((~np.isfinite(vals)) | (vals < 0.0))
        valid = np.isfinite(vals) & (vals > 0.0) & (vals <= 1000.0) & (~bad)
        raw_h = np.full(n_h, np.nan, dtype=np.float64)
        trans = np.full(len(vals), np.nan, dtype=np.float64)
        if is_global:
            trans[valid] = -100.0 * vals[valid] / (1.0 + vals[valid])
        else:
            trans[valid] = np.log(vals[valid])
        raw_h[bar_h_idx] = trans
        raw_h[~raw_ok_h] = np.nan
        f_scan = np.zeros(n_h, dtype=bool)
        for hi in range(n_h):
            if not np.isfinite(raw_h[hi]):
                continue
            w = raw_h[max(0, hi - 23): hi + 1]
            wf = w[np.isfinite(w)]
            if len(wf) >= 12 and len(np.unique(np.round(wf, 10))) <= 2:
                f_scan[hi] = True
            elif len(wf) >= 6 and float(np.ptp(wf[-6:])) <= 1e-12 * max(float(np.median(np.abs(wf[-6:]))), 1.0):
                f_scan[hi] = True
        out[si, 0] = np.where(f_scan, np.nan, raw_h)
        frz[si, 0] = f_scan
    return out, frz


def _apply_qvol_norm(ctx, close_df, grid, h_vals, h_frz):
    qv_df = ctx.quote_volume
    n_h = grid['n_h']
    bar_h_idx = grid['bar_h_idx']
    qv_dense = np.full((2, n_h), np.nan, dtype=np.float64)
    qv_zero = np.zeros((2, n_h), dtype=bool)
    if qv_df is not None and len(qv_df) > 0:
        qv_al = qv_df.reindex(close_df.index)
        for si, s in enumerate(SYMBOLS):
            if s not in qv_al.columns:
                continue
            qv_num = pd.to_numeric(qv_al[s], errors='coerce').to_numpy(dtype=np.float64)
            px_b = grid['px'][s][bar_h_idx]
            qv_ok_b = np.isfinite(qv_num) & (qv_num > 0.0)
            qv_z_b = np.isfinite(qv_num) & (qv_num <= 0.0) & np.isfinite(px_b)
            qv_dense[si, bar_h_idx] = np.where(qv_ok_b, qv_num, np.nan)
            qv_zero[si, bar_h_idx] = qv_z_b
    qv_ok = np.isfinite(qv_dense) & (qv_dense > 0.0)
    orig_fin = np.isfinite(h_vals)
    out_vals = np.where(qv_ok[:, None, :], h_vals / np.where(qv_ok[:, None, :], qv_dense[:, None, :], 1.0), np.nan)
    out_frz = h_frz | (qv_zero[:, None, :] & orig_fin)
    return out_vals, out_frz


def _build_schedule(grid, close_h, sched_mode):
    h_close_ms = grid['h_close_ms']
    has_bar = grid['has_bar']
    utc_h = (h_close_ms // BAR_MS) % 24
    dow = ((h_close_ms // DAY_MS) + 3) % 7
    if sched_mode == 'weekend':
        m = (utc_h == 21) & (dow == 6)
    else:
        m = (utc_h == close_h) & (dow < 5)
    sched_hc = np.flatnonzero(m).astype(np.int64)
    sched_close_ms = h_close_ms[sched_hc]
    sched_has_bar = has_bar[sched_hc]
    return sched_hc, sched_close_ms, sched_has_bar


def _per_slot_persistence(h_1d, sched_hc, we0, ext_len, win_off, cm_r, span_start_off, span_len, use_med):
    n_slots = 24 if span_len == 48 else span_len
    slot_idx_vec = np.arange(span_len, dtype=np.int64) % n_slots
    slot_lists = [[] for _ in range(n_slots)]
    all_list = []
    for j in range(win_off, ext_len):
        if not cm_r[j]:
            continue
        hc = int(sched_hc[we0 + j])
        sl = h_1d[hc - span_start_off: hc - span_start_off + span_len]
        fin = np.isfinite(sl)
        if np.any(fin):
            all_list.append(sl[fin])
            for off_i in np.flatnonzero(fin):
                slot_lists[int(slot_idx_vec[off_i])].append(float(sl[off_i]))
    if not all_list:
        return None, False
    med_p, sc_p, ok_p = _winsor_mad_scale(np.concatenate(all_list), use_med)
    if not ok_p:
        return None, False
    med_arr = np.full(n_slots, med_p, dtype=np.float64)
    sc_arr = np.full(n_slots, sc_p, dtype=np.float64)
    for sg in range(n_slots):
        if len(slot_lists[sg]) >= 15:
            m_sg, s_sg, ok_sg = _winsor_mad_scale(np.array(slot_lists[sg], dtype=np.float64), use_med)
            if not ok_sg:
                return None, False
            med_arr[sg] = m_sg
            sc_arr[sg] = s_sg
    med_v = med_arr[slot_idx_vec]
    sc_v = sc_arr[slot_idx_vec]
    p_ext = np.full(ext_len, np.nan, dtype=np.float64)
    for j in range(ext_len):
        if not cm_r[j]:
            continue
        hc = int(sched_hc[we0 + j])
        sl = h_1d[hc - span_start_off: hc - span_start_off + span_len]
        fin = np.isfinite(sl)
        if np.any(fin):
            p_ext[j] = float(np.mean(np.tanh((sl[fin] - med_v[fin]) / (2.0 * sc_v[fin]))))
    return p_ext, True


def _eval_session_signal(si, eval_k, cfg, sched_hc, sched_has_bar, h_vals, h_frz, grid, mean_start_k):
    w_len = cfg['w_len']
    min_v_win = cfg['min_v_win']
    h_ema = cfg['h_ema']
    klen = 1 if h_ema <= 1 else (3 * h_ema + 1)
    w0 = eval_k - (w_len - 1)
    we0 = w0 - (klen - 1)
    if eval_k < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    ext_len = eval_k - we0 + 1
    win_off = w0 - we0
    sess_len = cfg['sess_len']
    min_hrs = cfg['min_hrs']
    n_v = h_vals.shape[1]
    use_med = cfg['use_med_center']
    mode = cfg['mode']
    v_start_rel = max(0, mean_start_k - we0)
    px = grid['px'][SYMBOLS[si]]
    r_us_ext = None
    if mode == 'ret_vol_orth_gs':
        r_us_ext = np.full(ext_len, np.nan, dtype=np.float64)
        for j in range(ext_len):
            k = we0 + j
            hc = int(sched_hc[k])
            if sched_has_bar[k] and hc >= 8 and np.isfinite(px[hc]) and np.isfinite(px[hc - 8]):
                lr = math.log(px[hc] / px[hc - 8])
                if abs(lr) <= 1.0:
                    r_us_ext[j] = lr
    sess_ok = np.zeros((n_v, ext_len), dtype=bool)
    sess_frz = np.zeros((n_v, ext_len), dtype=bool)
    for vi in range(n_v):
        for j in range(ext_len):
            k = we0 + j
            hc = int(sched_hc[k])
            if (not sched_has_bar[k]) or (hc - sess_len + 1 < 0):
                continue
            if mode == 'us_minus_offshore':
                if hc - 23 < 0:
                    continue
                sl_us = h_vals[si, vi, hc - 7: hc + 1]
                fr_us = h_frz[si, vi, hc - 7: hc + 1]
                sl_of = h_vals[si, vi, hc - 23: hc - 7]
                fr_of = h_frz[si, vi, hc - 23: hc - 7]
                n_us = int(np.sum(np.isfinite(sl_us)))
                n_of = int(np.sum(np.isfinite(sl_of)))
                if n_us >= 4 and n_of >= 8:
                    sess_ok[vi, j] = True
                elif (n_us + int(np.sum(fr_us)) >= 4) and (n_of + int(np.sum(fr_of)) >= 8):
                    sess_frz[vi, j] = True
            else:
                sl = h_vals[si, vi, hc - sess_len + 1: hc + 1]
                fr = h_frz[si, vi, hc - sess_len + 1: hc + 1]
                nf = int(np.sum(np.isfinite(sl)))
                if nf >= min_hrs:
                    sess_ok[vi, j] = True
                elif nf + int(np.sum(fr)) >= min_hrs:
                    sess_frz[vi, j] = True
    min_venues = cfg['min_v']
    subsets = []
    if n_v == 2:
        subsets.append((0, 1))
        if min_venues <= 1:
            subsets.append((0,))
            subsets.append((1,))
    else:
        subsets.append((0,))
    wd_q = None
    for sub in subsets:
        hd = np.ones(ext_len, dtype=bool)
        for vi in sub:
            hd &= (sess_ok[vi] | sess_frz[vi])
        if mode == 'ret_vol_orth_gs':
            hd &= np.isfinite(r_us_ext)
        rch = _ema_reach(hd, h_ema, v_start_rel)
        if rch[-1] and int(np.sum(hd[win_off:])) >= min_v_win and int(np.sum(rch[win_off:])) >= min_v_win:
            wd_q = sub
            break
    if wd_q is None:
        return False, False, np.nan
    for sub in subsets:
        cm_r = np.ones(ext_len, dtype=bool)
        for vi in sub:
            cm_r &= sess_ok[vi]
        if mode == 'ret_vol_orth_gs':
            cm_r &= np.isfinite(r_us_ext)
        if (not cm_r[-1]) or int(np.sum(cm_r[win_off:])) < min_v_win:
            continue
        m_list = []
        sub_ok = True
        for vi in sub:
            if mode == 'unbounded_dollar_cvd':
                s_ext = np.full(ext_len, np.nan, dtype=np.float64)
                for j in range(ext_len):
                    if not cm_r[j]:
                        continue
                    hc = int(sched_hc[we0 + j])
                    sl = h_vals[si, vi, hc - sess_len + 1: hc + 1]
                    s_ext[j] = float(sess_len) * float(np.nanmean(sl))
                med_v, sc_v, ok_v = _winsor_mad_scale(s_ext[win_off:], use_med)
                if not ok_v:
                    sub_ok = False
                    break
                p_ext = np.where(np.isfinite(s_ext), np.tanh((s_ext - med_v) / (2.0 * sc_v)), np.nan)
            elif mode == 'eq_hr_sign':
                p_ext = np.full(ext_len, np.nan, dtype=np.float64)
                for j in range(ext_len):
                    if not cm_r[j]:
                        continue
                    hc = int(sched_hc[we0 + j])
                    sl = h_vals[si, vi, hc - sess_len + 1: hc + 1]
                    sf = sl[np.isfinite(sl)]
                    p_ext[j] = float(np.mean(np.sign(sf)))
                pw = p_ext[win_off:][cm_r[win_off:]]
                if float(np.std(pw, ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
            elif mode == 'm5_global':
                s_ext = np.full(ext_len, np.nan, dtype=np.float64)
                for j in range(ext_len):
                    if not cm_r[j]:
                        continue
                    hc = int(sched_hc[we0 + j])
                    sl = h_vals[si, vi, hc - sess_len + 1: hc + 1]
                    s_ext[j] = float(np.nanmedian(sl))
                med_v, sc_v, ok_v = _winsor_mad_scale(s_ext[win_off:], True)
                if not ok_v:
                    sub_ok = False
                    break
                p_ext = np.where(np.isfinite(s_ext), np.tanh((s_ext - med_v) / (2.0 * sc_v)), np.nan)
            elif mode == 'us_minus_offshore':
                p_us, ok_u = _per_slot_persistence(h_vals[si, vi], sched_hc, we0, ext_len, win_off, cm_r, 7, 8, use_med)
                p_of, ok_o = _per_slot_persistence(h_vals[si, vi], sched_hc, we0, ext_len, win_off, cm_r, 23, 16, use_med)
                if (not ok_u) or (not ok_o):
                    sub_ok = False
                    break
                uw = p_us[win_off:][cm_r[win_off:]]
                ow = p_of[win_off:][cm_r[win_off:]]
                if float(np.std(uw, ddof=1)) <= 1e-9 or float(np.std(ow, ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                rms_u = max(math.sqrt(float(np.mean(uw * uw))), 0.05)
                rms_o = max(math.sqrt(float(np.mean(ow * ow))), 0.05)
                p_ext = 0.35 * (p_us / rms_u - p_of / rms_o)
            else:
                p_ext, ok_p = _per_slot_persistence(
                    h_vals[si, vi], sched_hc, we0, ext_len, win_off, cm_r, sess_len - 1, sess_len, use_med
                )
                if not ok_p:
                    sub_ok = False
                    break
            p_win = p_ext[win_off:]
            pf = p_win[np.isfinite(p_win)]
            if len(pf) >= 3:
                t3 = pf[-3:]
                if float(np.median(np.abs(t3))) > 1e-12 and float(np.ptp(t3)) <= 1e-12:
                    sub_ok = False
                    break
            m_v = _ema_clip_free(p_ext, h_ema, v_start_rel)
            m_list.append(m_v)
        if not sub_ok:
            continue
        cm_m = np.ones(ext_len, dtype=bool)
        for m_v in m_list:
            cm_m &= np.isfinite(m_v)
        if (not cm_m[-1]) or int(np.sum(cm_m[win_off:])) < min_v_win:
            continue
        if cfg['pool_mode'] == 'spot_minus_perp':
            if len(m_list) != 2:
                continue
            m_pool = 0.5 * (m_list[0] - m_list[1])
        else:
            m_pool = np.mean(np.vstack(m_list), axis=0)
        m_w = m_pool[win_off:][cm_m[win_off:]]
        if float(np.std(m_w, ddof=1)) <= 1e-9:
            continue
        if mode == 'ret_vol_orth_gs':
            r_w = r_us_ext[win_off:][cm_r[win_off:]]
            _, sc_r, ok_r = _winsor_mad_scale(r_w, False)
            med_a, sc_a, ok_a = _winsor_mad_scale(np.abs(r_w), True)
            if (not ok_r) or (not ok_a):
                continue
            phi_r = np.where(cm_r, np.tanh(r_us_ext / (2.0 * sc_r)), np.nan)
            phi_a = np.where(cm_r, np.tanh((np.abs(r_us_ext) - med_a) / (2.0 * sc_a)), np.nan)
            mr_ext = _ema_clip_free(phi_r, h_ema, v_start_rel)
            ma_ext = _ema_clip_free(phi_a, h_ema, v_start_rel)
            cm_o = cm_m & np.isfinite(mr_ext) & np.isfinite(ma_ext)
            if (not cm_o[-1]) or int(np.sum(cm_o[win_off:])) < min_v_win:
                continue
            y = m_pool[win_off:][cm_o[win_off:]]
            x1 = mr_ext[win_off:][cm_o[win_off:]]
            x2 = ma_ext[win_off:][cm_o[win_off:]]
            x2_c = x2 - float(np.mean(x2))
            v1 = float(np.dot(x1, x1))
            if v1 <= 1e-12:
                continue
            b1 = float(np.clip(float(np.dot(y, x1)) / v1, -3.0, 3.0))
            x2_o = x2_c - (float(np.dot(x2_c, x1)) / v1) * x1
            v2 = float(np.dot(x2_o, x2_o))
            b2 = float(np.clip(float(np.dot(y, x2_o)) / v2, -3.0, 3.0)) if v2 > 1e-12 else 0.0
            e_m = y - b1 * x1 - b2 * x2_o
            if float(np.std(e_m, ddof=1)) <= 1e-9:
                continue
            rms_e = math.sqrt(float(np.mean(e_m * e_m)))
            z_val = cfg['sgn'] * float(e_m[-1]) / max(rms_e, 0.04)
            return True, False, z_val
        rms_m = math.sqrt(float(np.mean(m_w * m_w)))
        flr = cfg['floor_rms'] / math.sqrt(max(float(h_ema), 1.0) / 3.0)
        z_val = cfg['sgn'] * float(m_pool[-1]) / max(rms_m, flr)
        return True, False, z_val
    return True, True, np.nan


def _eval_klines_signal(si, eval_k, cfg, sched_hc, sched_has_bar, grid, mean_start_k):
    w_len = cfg['w_len']
    min_v_win = cfg['min_v_win']
    h_ema = cfg['h_ema']
    klen = 3 * h_ema + 1
    w0 = eval_k - (w_len - 1)
    we0 = w0 - (klen - 1)
    if eval_k < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    ext_len = eval_k - we0 + 1
    win_off = w0 - we0
    v_start_rel = max(0, mean_start_k - we0)
    px = grid['px'][SYMBOLS[si]]
    r1h = grid['r1h'][SYMBOLS[si]]
    mode = cfg['mode']
    if mode == 'kl_eq_hr_ret':
        r_ok = np.zeros(ext_len, dtype=bool)
        for j in range(ext_len):
            hc = int(sched_hc[we0 + j])
            if sched_has_bar[we0 + j] and hc >= 7 and int(np.sum(np.isfinite(r1h[hc - 7: hc + 1]))) >= 4:
                r_ok[j] = True
        rch = _ema_reach(r_ok, h_ema, v_start_rel)
        if (not rch[-1]) or int(np.sum(r_ok[win_off:])) < min_v_win or int(np.sum(rch[win_off:])) < min_v_win:
            return False, False, np.nan
        p_ext, ok_p = _per_slot_persistence(r1h, sched_hc, we0, ext_len, win_off, r_ok, 7, 8, False)
        if not ok_p:
            return True, True, np.nan
        m_ext = _ema_clip_free(p_ext, h_ema, v_start_rel)
        cm = np.isfinite(m_ext)
        if (not cm[-1]) or int(np.sum(cm[win_off:])) < min_v_win:
            return False, False, np.nan
        mw = m_ext[win_off:][cm[win_off:]]
        if float(np.std(mw, ddof=1)) <= 1e-9:
            return True, True, np.nan
        return True, False, float(m_ext[-1]) / max(math.sqrt(float(np.mean(mw * mw))), 0.06)
    r_ext = np.full(ext_len, np.nan, dtype=np.float64)
    for j in range(ext_len):
        k = we0 + j
        hc = int(sched_hc[k])
        if sched_has_bar[k] and hc >= 8 and np.isfinite(px[hc]) and np.isfinite(px[hc - 8]):
            lr = math.log(px[hc] / px[hc - 8])
            if abs(lr) <= 1.0:
                r_ext[j] = lr
    if mode == 'kl_w180_rvol':
        hc_now = int(sched_hc[eval_k])
        rv_180 = []
        rv_180_frz = 0
        rv_frz_now = False
        for d_off in range(180):
            hc_d = hc_now - d_off * 24
            if hc_d < 23:
                continue
            sl = r1h[hc_d - 23: hc_d + 1]
            sf = sl[np.isfinite(sl)]
            if len(sf) >= 12:
                msq = float(np.mean(sf * sf))
                if msq <= 1e-24:
                    rv_180_frz += 1
                    if d_off == 0:
                        rv_frz_now = True
                else:
                    rv_180.append(0.5 * math.log(msq))
        if len(rv_180) + rv_180_frz < 90:
            return False, False, np.nan
        if rv_frz_now or len(rv_180) < 90:
            return True, True, np.nan
        med_rv, sc_rv, ok_rv = _winsor_mad_scale(np.array(rv_180, dtype=np.float64), True)
        if not ok_rv:
            return True, True, np.nan
        w_rv_ext = np.full(ext_len, np.nan, dtype=np.float64)
        rv_frz_ext = np.zeros(ext_len, dtype=bool)
        for j in range(ext_len):
            hc = int(sched_hc[we0 + j])
            if hc < 23:
                continue
            sf = r1h[hc - 23: hc + 1]
            sf = sf[np.isfinite(sf)]
            if len(sf) >= 12:
                msq = float(np.mean(sf * sf))
                if msq <= 1e-24:
                    rv_frz_ext[j] = True
                else:
                    z_rv = float(np.clip((0.5 * math.log(msq) - med_rv) / sc_rv, -3.0, 3.0))
                    w_rv_ext[j] = 1.0 / (1.0 + math.exp(-2.5 * (z_rv - 1.0)))
        hd = np.isfinite(r_ext) & (np.isfinite(w_rv_ext) | rv_frz_ext)
        lv = np.isfinite(r_ext) & np.isfinite(w_rv_ext) & (~rv_frz_ext)
        rch = _ema_reach(hd, h_ema, v_start_rel)
        if (not rch[-1]) or int(np.sum(hd[win_off:])) < min_v_win or int(np.sum(rch[win_off:])) < min_v_win:
            return False, False, np.nan
        if (not lv[-1]) or int(np.sum(lv[win_off:])) < min_v_win:
            return True, True, np.nan
        _, sc_r, ok_r = _winsor_mad_scale(r_ext[win_off:][lv[win_off:]], False)
        if not ok_r:
            return True, True, np.nan
        q_ext = np.where(lv, np.tanh(r_ext / (2.0 * sc_r)) * w_rv_ext, np.nan)
        m_ext = _ema_clip_free(q_ext, h_ema, v_start_rel)
        cm = np.isfinite(m_ext)
        if (not cm[-1]) or int(np.sum(cm[win_off:])) < min_v_win:
            return True, True, np.nan
        mw = m_ext[win_off:][cm[win_off:]]
        if float(np.std(mw, ddof=1)) <= 1e-9:
            return True, True, np.nan
        return True, False, float(m_ext[-1]) / max(math.sqrt(float(np.mean(mw * mw))), 0.04)
    fin_r = np.isfinite(r_ext)
    rch = _ema_reach(fin_r, h_ema, v_start_rel)
    if (not rch[-1]) or int(np.sum(fin_r[win_off:])) < min_v_win or int(np.sum(rch[win_off:])) < min_v_win:
        return False, False, np.nan
    _, sc_r, ok_r = _winsor_mad_scale(r_ext[win_off:], False)
    if not ok_r:
        return True, True, np.nan
    phi_ext = np.where(fin_r, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
    m_ext = _ema_clip_free(phi_ext, h_ema, v_start_rel)
    cm = np.isfinite(m_ext)
    if (not cm[-1]) or int(np.sum(cm[win_off:])) < min_v_win:
        return False, False, np.nan
    mw = m_ext[win_off:][cm[win_off:]]
    if float(np.std(mw, ddof=1)) <= 1e-9:
        return True, True, np.nan
    return True, False, float(m_ext[-1]) / max(math.sqrt(float(np.mean(mw * mw))), 0.06)


def _run_symbol(si, cfg, grid, sched, hc_to_sched, h_vals, h_frz, mean_start_k, active_start_ms):
    sched_hc, sched_close_ms, sched_has_bar = sched
    sym = SYMBOLS[si]
    px = grid['px'][sym]
    sig_eff = grid['sig_eff'][sym]
    bar_h_idx = grid['bar_h_idx']
    bar_close_ms = grid['bar_close_ms']
    n_bars = len(bar_close_ms)
    out = np.zeros(n_bars, dtype=np.float64)
    max_miss_sched = 3 + int(cfg['delay_s'])
    cal_hold = cfg['exit_mode'] == 'cal_hold'
    dir_st = 0
    locked_w = 0.0
    locked_sig = np.nan
    active_exit_ms = -1
    last_valid_k = -1
    for bi in range(n_bars):
        hc = int(bar_h_idx[bi])
        ts_close = int(bar_close_ms[bi])
        c_now = px[hc]
        if (not np.isfinite(c_now)) or (c_now <= 0.0):
            dir_st = 0
            locked_w = 0.0
            locked_sig = np.nan
            active_exit_ms = -1
            last_valid_k = -1
            out[bi] = 0.0
            continue
        cur_k = int(np.searchsorted(sched_close_ms, ts_close, side='right')) - 1
        flushed_outage = False
        mutated_bar = False
        if dir_st != 0:
            expired_pre = cal_hold and (active_exit_ms >= 0) and (ts_close > active_exit_ms)
            outage_pre = (last_valid_k < 0) or (cur_k - last_valid_k > max_miss_sched)
            if expired_pre or outage_pre:
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                active_exit_ms = -1
                last_valid_k = -1
                flushed_outage = True
                mutated_bar = True
        if (not flushed_outage) and (ts_close >= active_start_ms) and (hc in hc_to_sched):
            k_now = hc_to_sched[hc]
            p_win = px[max(0, hc - 23): hc + 1]
            p_fin = p_win[np.isfinite(p_win)]
            px_flat = (hc >= 23 and len(p_fin) < 2) or (
                len(p_fin) >= 2 and (float(np.median(p_fin)) <= 1e-30 or float(np.ptp(p_fin)) <= 1e-12 * float(np.median(p_fin)))
            )
            if px_flat:
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                active_exit_ms = -1
                last_valid_k = -1
                mutated_bar = True
            elif cfg['wknd_flat'] and (_utc_dow(ts_close) == 4):
                if dir_st != 0:
                    mutated_bar = True
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                active_exit_ms = -1
                last_valid_k = k_now
            else:
                eval_k = k_now - int(cfg['delay_s'])
                if cfg['source'] == 'kl':
                    sig_v, flat_db, z_val = _eval_klines_signal(si, eval_k, cfg, sched_hc, sched_has_bar, grid, mean_start_k)
                else:
                    sig_v, flat_db, z_val = _eval_session_signal(
                        si, eval_k, cfg, sched_hc, sched_has_bar, h_vals, h_frz, grid, mean_start_k
                    )
                if sig_v and flat_db:
                    dir_st = 0
                    locked_w = 0.0
                    locked_sig = np.nan
                    active_exit_ms = -1
                    last_valid_k = -1
                    mutated_bar = True
                elif sig_v and np.isfinite(z_val):
                    last_valid_k = k_now
                    se = sig_eff[hc]
                    se_ok = np.isfinite(se)
                    if cfg['exit_mode'] == 'osc_000':
                        if dir_st == 1:
                            if z_val <= -1.00:
                                if se_ok:
                                    eff = max(float(se), VOL_FLR)
                                    dir_st = -1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sig = eff
                                else:
                                    dir_st = 0
                                    locked_w = 0.0
                                    locked_sig = np.nan
                                mutated_bar = True
                            elif z_val <= 0.00:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                mutated_bar = True
                        elif dir_st == -1:
                            if z_val >= 1.00:
                                if se_ok:
                                    eff = max(float(se), VOL_FLR)
                                    dir_st = 1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sig = eff
                                else:
                                    dir_st = 0
                                    locked_w = 0.0
                                    locked_sig = np.nan
                                mutated_bar = True
                            elif z_val >= 0.00:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                mutated_bar = True
                        else:
                            if se_ok and (z_val >= 1.00 or z_val <= -1.00):
                                eff = max(float(se), VOL_FLR)
                                dir_st = 1 if z_val >= 1.00 else -1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sig = eff
                                mutated_bar = True
                    else:
                        if dir_st != 0:
                            if dir_st * z_val >= 1.00:
                                active_exit_ms = _calc_exit_ms(ts_close, cfg)
                            elif dir_st * z_val <= -1.00:
                                if se_ok:
                                    eff = max(float(se), VOL_FLR)
                                    dir_st = -dir_st
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sig = eff
                                    active_exit_ms = _calc_exit_ms(ts_close, cfg)
                                else:
                                    dir_st = 0
                                    locked_w = 0.0
                                    locked_sig = np.nan
                                    active_exit_ms = -1
                                mutated_bar = True
                            elif (cfg['inval_th'] is not None) and (dir_st * z_val <= cfg['inval_th']):
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                active_exit_ms = -1
                                mutated_bar = True
                            elif ts_close >= active_exit_ms:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                active_exit_ms = -1
                                mutated_bar = True
                        else:
                            if se_ok and (z_val >= 1.00 or z_val <= -1.00):
                                eff = max(float(se), VOL_FLR)
                                dir_st = 1 if z_val >= 1.00 else -1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sig = eff
                                active_exit_ms = _calc_exit_ms(ts_close, cfg)
                                mutated_bar = True
        if dir_st != 0:
            expired_post = cal_hold and (active_exit_ms >= 0) and (ts_close >= active_exit_ms)
            outage_post = (last_valid_k < 0) or (cur_k - last_valid_k >= max_miss_sched)
            if expired_post or outage_post:
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                active_exit_ms = -1
                last_valid_k = -1
                mutated_bar = True
        if (dir_st != 0) and (not mutated_bar):
            se = sig_eff[hc]
            if np.isfinite(se):
                eff_now = max(float(se), VOL_FLR)
                if eff_now >= TRIM_MULT * locked_sig:
                    locked_w = min(locked_w, min(W_CAP, VOL_TGT / eff_now), locked_w * (locked_sig / eff_now))
                    locked_sig = eff_now
        out[bi] = float(dir_st) * locked_w
    return out


def target_weights(ctx, params=None):
    def _profiles():
        base = {
            'source': 'hb',
            'venues': ('binance_spot', 'binance_perp_stable'),
            'min_v': 1,
            'pool_mode': 'mean',
            'mode': 'eq_hr_slot',
            'sched_mode': 'wkday',
            'close_h': 21,
            'sess_len': 8,
            'min_hrs': 4,
            'w_len': 60,
            'min_v_win': 30,
            'h_ema': 3,
            'delay_s': 0,
            'use_med_center': False,
            'exit_mode': 'cal_hold',
            'k_hold': 5,
            'inval_th': -0.50,
            'wknd_flat': False,
            'sgn': 1.0,
            'floor_rms': 0.06,
            'leg_proj': 'both',
        }

        def mk(**kw):
            d = dict(base)
            d.update(kw)
            return d

        return {
            'p01': mk(),
            'p02': mk(h_ema=2),
            'p03': mk(h_ema=5),
            'p04': mk(delay_s=1),
            'p05': mk(source='kl', mode='kl_us_ret'),
            'p06': mk(source='kl', mode='kl_eq_hr_ret'),
            'p07': mk(source='kl', mode='kl_w180_rvol'),
            'p08': mk(source='m5_taker', mode='eq_hr_slot'),
            'p09': mk(source='m5_global', mode='m5_global'),
            'p10': mk(close_h=5, sess_len=8, min_hrs=4),
            'p11': mk(close_h=13, sess_len=8, min_hrs=4),
            'p12': mk(close_h=13, sess_len=16, min_hrs=8),
            'p13': mk(sched_mode='weekend', close_h=21, sess_len=48, min_hrs=24, w_len=20, min_v_win=10, h_ema=1, k_hold=5),
            'p14': mk(close_h=21, sess_len=24, min_hrs=12),
            'p15': mk(mode='us_minus_offshore'),
            'p16': mk(mode='unbounded_dollar_cvd'),
            'p17': mk(mode='eq_hr_sign'),
            'p18': mk(mode='qvol_norm'),
            'p19': mk(use_med_center=True),
            'p20': mk(exit_mode='osc_000'),
            'p21': mk(inval_th=None),
            'p22': mk(wknd_flat=True),
            'p23': mk(sgn=-1.0),
            'p24': mk(venues=('binance_spot',), min_v=1),
            'p25': mk(venues=('binance_perp_stable',), min_v=1),
            'p26': mk(min_v=2, pool_mode='spot_minus_perp'),
            'p27': mk(mode='bkt_sum_1h'),
            'p28': mk(mode='ret_vol_orth_gs'),
            'p29': mk(leg_proj='long'),
            'p30': mk(leg_proj='short'),
        }

    prof_map = _profiles()
    p_name = 'p01'
    if params is not None and params.get('profile') is not None:
        p_name = str(params['profile'])
    if p_name not in prof_map:
        raise ValueError('Unknown profile: ' + p_name)
    cfg = prof_map[p_name]
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)
    grid = _build_dense_1h(close_df)
    sched_hc, sched_close_ms, sched_has_bar = _build_schedule(grid, cfg['close_h'], cfg['sched_mode'])
    active_start_ms = ACTIVE_DATE_MS + cfg['close_h'] * BAR_MS
    if cfg['h_ema'] <= 1:
        mean_start_ms = RAW_START_MS
    else:
        mean_start_ms = MEAN_START_DATE_MS + cfg['close_h'] * BAR_MS
    mean_start_k = int(np.searchsorted(sched_close_ms, mean_start_ms, side='left'))
    h_vals = None
    h_frz = None
    src = cfg['source']
    if src == 'hb':
        if cfg['mode'] == 'bkt_sum_1h':
            h_vals, h_frz = _ingest_hb_vd_bkt_sum_1h(ctx, grid, cfg['venues'])
        else:
            h_vals, h_frz = _ingest_hb_vd_1h(ctx, grid, cfg['venues'])
            if cfg['mode'] == 'qvol_norm':
                h_vals, h_frz = _apply_qvol_norm(ctx, close_df, grid, h_vals, h_frz)
    elif src == 'm5_taker':
        h_vals, h_frz = _ingest_m5_1h(ctx, close_df, grid, 'taker_buy_sell_ratio', False)
    elif src == 'm5_global':
        h_vals, h_frz = _ingest_m5_1h(ctx, close_df, grid, 'global_account_ls_ratio', True)
    hc_to_sched = {}
    for k_idx in range(len(sched_hc)):
        hc_to_sched[int(sched_hc[k_idx])] = k_idx
    n_bars = len(grid['bar_open_ms'])
    out_mat = np.zeros((n_bars, 2), dtype=np.float64)
    sched = (sched_hc, sched_close_ms, sched_has_bar)
    for si in range(2):
        out_mat[:, si] = _run_symbol(si, cfg, grid, sched, hc_to_sched, h_vals, h_frz, mean_start_k, active_start_ms)
    gross = np.abs(out_mat[:, 0]) + np.abs(out_mat[:, 1])
    over = gross > 1.0
    if np.any(over):
        out_mat[over] = out_mat[over] / gross[over, None]
    if cfg['leg_proj'] == 'long':
        out_mat = np.maximum(out_mat, 0.0)
    elif cfg['leg_proj'] == 'short':
        out_mat = np.minimum(out_mat, 0.0)
    return pd.DataFrame(out_mat, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
