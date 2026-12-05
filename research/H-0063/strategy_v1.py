import itertools
import math

import numpy as np
import pandas as pd

TIMEFRAME = '1h'
SYMBOLS = ['BTCUSDT', 'ETHUSDT']
LEVERAGE = 1.0
DATASETS = [
    'hb_whale_retail_delta@binance_perp_coin',
    'hb_whale_retail_delta@okx_perp_coin',
    'hb_global_accounts@binance_perp_coin',
    'hb_global_accounts@okx_perp_coin',
    'hb_bid_ask_spread@binance_spot',
    'hb_bid_ask_spread@binance_perp_stable',
    'hb_bid_ask_spread@bybit_perp_coin',
    'hb_bid_ask_spread@binance_perp_coin',
    'metrics_5m',
]

BAR_MS = 3600000
DAY_MS = 86400000
CHUNK_ROWS = 2000000

COIN2_VENUES = ('binance_perp_coin', 'okx_perp_coin')
BIN2_SP_VENUES = ('binance_spot', 'binance_perp_stable')
SPREAD4_VENUES = ('binance_spot', 'binance_perp_stable', 'bybit_perp_coin', 'binance_perp_coin')

BASE_KL_RAW_MS = 1698883200000
BASE_KL_MEAN_MS = 1699401600000
BASE_SP_RAW_MS = 1700956800000
BASE_SP_MEAN_MS = 1702252800000
BASE_POS_RAW_MS = 1703289600000
BASE_CALM60_MEAN_MS = 1704067200000
BASE_POS_MEAN_MS = 1704585600000
BASE_ACTIVE_MS = 1716595200000

W_POS = 90
MIN_POS = 45
W_SP = 120
MIN_SP = 60
W_KL = 180
MIN_KL = 90
F_FLOOR_WIN_60 = 60
F_FLOOR_MIN_60 = 30
F_FLOOR_Q_60 = 0.15

FLOOR_WRD = 0.25
FLOOR_RMS_POS = 0.25
FLOOR_SP = 0.02
FLOOR_RMS_SP = 0.20
FLOOR_RV = 0.05
FLOOR_RET = 0.002


def _profile_cfg(prof):
    base = {'pos_src': 'hb_wrd', 'sp_src': 'hb_sp', 'sp_mode': 'w120_log', 'sp_pool': 'eq', 'h_pos': 2, 'h_sp': 2, 'delay_d': 0, 'shift_h': 4, 'alloc': 'leader', 'gate_mode': 'band', 'sp_lo': 0.25, 'sp_hi': 2.0, 'wrd_vs': COIN2_VENUES, 'wrd_min': 1, 'sp_vs': BIN2_SP_VENUES, 'sp_min': 1, 'sp_orth': False, 'ret_orth': False, 'post_mode': 'none'}
    no_sp = {'sp_src': 'none', 'sp_mode': 'none', 'gate_mode': 'ungated', 'sp_lo': -1e9, 'sp_hi': 1e9, 'sp_vs': ()}
    ovr = {
        'p01': {},
        'p02': {'h_pos': 3, 'h_sp': 3},
        'p03': {'h_pos': 5, 'h_sp': 5},
        'p04': {'delay_d': 1},
        'p05': {'pos_src': 'm5_wrd', 'sp_src': 'rvol', 'sp_mode': 'rvol_w120', 'wrd_vs': (), 'sp_vs': ()},
        'p06': {**no_sp, 'pos_src': 'm5_glob', 'wrd_vs': ()},
        'p07': {**no_sp, 'pos_src': 'kl_rvol', 'wrd_vs': ()},
        'p08': {**no_sp, 'pos_src': 'kl_ret', 'wrd_vs': ()},
        'p09': {'gate_mode': 'outside'},
        'p10': {**no_sp},
        'p11': {'sp_src': 'rvol', 'sp_mode': 'rvol_w120', 'sp_vs': ()},
        'p12': {'alloc': 'wrong_asset'},
        'p13': {'alloc': 'equal_both'},
        'p14': {'alloc': 'indep_legs'},
        'p15': {'alloc': 'beta_pair'},
        'p16': {'sp_orth': True},
        'p17': {'gate_mode': 'ge', 'sp_hi': 1e9},
        'p18': {'sp_mode': 'calm_floor_60d'},
        'p19': {'sp_mode': 'px_norm'},
        'p20': {'ret_orth': True},
        'p21': {'pos_src': 'hb_glob'},
        'p22': {'wrd_min': 2},
        'p23': {'sp_min': 2},
        'p24': {'sp_pool': 'balanced_50_50', 'sp_vs': SPREAD4_VENUES, 'sp_min': 2},
        'p25': {'wrd_vs': ('binance_perp_coin',)},
        'p26': {'wrd_vs': ('okx_perp_coin',)},
        'p27': {'shift_h': 0},
        'p28': {'post_mode': 'neg'},
        'p29': {'post_mode': 'long_only'},
        'p30': {'post_mode': 'short_only'},
    }
    if prof not in ovr:
        raise ValueError('Unknown profile: ' + prof)
    cfg = dict(base)
    cfg.update(ovr[prof])
    return cfg


def _to_utc_ms(idx):
    if idx is None or len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError('NaT/NA timestamp in ctx.close.index')
    if pd.api.types.is_integer_dtype(idx.dtype):
        return np.asarray(idx.to_numpy(), dtype=np.int64)
    dt = pd.DatetimeIndex(idx)
    if dt.tz is None:
        dt = dt.tz_localize('UTC')
    else:
        dt = dt.tz_convert('UTC')
    epoch = pd.Timestamp('1970-01-01', tz='UTC')
    return np.asarray((dt - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)


def _code_source(col, lookup):
    if isinstance(col.dtype, pd.CategoricalDtype):
        codes = col.cat.codes.to_numpy(copy=False)
        cats = list(col.cat.categories)
    else:
        raw_codes, uniq = pd.factorize(col, sort=False)
        codes = np.asarray(raw_codes)
        cats = list(uniq)
    lut = np.full(len(cats) + 1, -1, dtype=np.int16)
    for i, u in enumerate(cats):
        if pd.notna(u):
            k = str(u).strip()
            if k in lookup:
                lut[i] = lookup[k]
    return codes, lut


def _code_take(codes, lut, st, en):
    c = codes[st:en]
    out = np.full(len(c), -1, dtype=np.int16)
    ok = c >= 0
    if ok.any():
        out[ok] = lut[c[ok].astype(np.int64)]
    return out


def _num_source(col):
    dt = col.dtype
    if isinstance(dt, np.dtype) and dt.kind in ('i', 'u', 'f'):
        return (dt.kind, col.to_numpy(copy=False))
    return ('o', col)


def _num_take(src, st, en, idx):
    kind, obj = src
    if kind == 'o':
        s = obj.iloc[st:en].iloc[idx]
        nn = s.notna().to_numpy(dtype=bool)
        v = pd.to_numeric(s, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
        return nn, v
    v = obj[st:en][idx].astype(np.float64)
    if kind == 'f':
        nn = ~np.isnan(v)
    else:
        nn = np.ones(len(v), dtype=bool)
    return nn, v


def _scan_hyblock(df, cols, sym_map, ex_map, var_map, grid, raw_start_ms):
    if df is None or len(df) == 0:
        return
    bar_close_ms = grid['bar_close_ms']
    n_bars = len(bar_close_ms)
    bar_to_day = grid['bar_to_day']
    day_start_ms = grid['day_start_ms']
    day_close_ms = grid['day_close_ms']
    day_has_close = grid['day_has_close']
    max_close = float(bar_close_ms[-1])
    s_codes, s_lut = _code_source(df['symbol'], sym_map)
    e_codes, e_lut = _code_source(df['exchange'], ex_map)
    v_codes, v_lut = _code_source(df['variant'], var_map)
    av_src = _num_source(df['available_ts'])
    ts_src = _num_source(df['ts'])
    val_srcs = [_num_source(df[c]) for c in cols]
    n = len(df)
    for st in range(0, n, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n)
        sc = _code_take(s_codes, s_lut, st, en)
        ec = _code_take(e_codes, e_lut, st, en)
        vc = _code_take(v_codes, v_lut, st, en)
        m0 = (sc >= 0) & (ec >= 0) & (vc == 0)
        if not m0.any():
            continue
        idx = np.flatnonzero(m0)
        _, av = _num_take(av_src, st, en, idx)
        _, ts = _num_take(ts_src, st, en, idx)
        with np.errstate(invalid='ignore'):
            t_ok = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= max_close) & (av >= ts)
        if not t_ok.any():
            continue
        idx = idx[t_ok]
        av_i = av[t_ok].astype(np.int64)
        ts_i = ts[t_ok].astype(np.int64)
        pos = np.searchsorted(bar_close_ms, av_i, side='left')
        in_r = pos < n_bars
        if not in_r.any():
            continue
        idx, av_i, ts_i, pos = idx[in_r], av_i[in_r], ts_i[in_r], pos[in_r]
        d_idx = bar_to_day[pos]
        same_d = day_has_close[d_idx] & (av_i > day_start_ms[d_idx]) & (av_i <= day_close_ms[d_idx]) & (day_close_ms[d_idx] >= raw_start_ms)
        if not same_d.any():
            continue
        idx, av_i, ts_i, pos, d_idx = idx[same_d], av_i[same_d], ts_i[same_d], pos[same_d], d_idx[same_d]
        nn_list = []
        v_list = []
        for src in val_srcs:
            nn, v = _num_take(src, st, en, idx)
            nn_list.append(nn)
            v_list.append(v)
        yield {'sc': sc[idx].astype(np.int64), 'ec': ec[idx].astype(np.int64), 'd': d_idx, 'pos': pos, 'av': av_i, 'ts': ts_i, 'nn': nn_list, 'v': v_list}


def _dedup_keep_last_2key_by_ts(k1, k2, ts):
    n = len(k1)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_mono = bool(
        np.all(
            (k1[:-1] < k1[1:])
            | ((k1[:-1] == k1[1:]) & (k2[:-1] < k2[1:]))
            | ((k1[:-1] == k1[1:]) & (k2[:-1] == k2[1:]) & (ts[:-1] <= ts[1:]))
        )
    )
    order = np.arange(n, dtype=np.int64) if is_mono else np.lexsort((ts, k2, k1))
    s1 = k1[order]
    s2 = k2[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (s1[:-1] != s1[1:]) | (s2[:-1] != s2[1:])
    keep[-1] = True
    return order[keep]


def _dedup_5m_bucket_last(d_arr, ts_arr, av_arr):
    n = len(d_arr)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    b5 = ts_arr // 300000
    ord5 = np.lexsort((ts_arr, av_arr, b5, d_arr))
    sd = d_arr[ord5]
    sb5 = b5[ord5]
    k5 = np.empty(n, dtype=bool)
    k5[:-1] = (sd[:-1] != sd[1:]) | (sb5[:-1] != sb5[1:])
    k5[-1] = True
    return ord5[k5]


def _winsor_mad_scale(vals, floor_val, use_median=True):
    if len(vals) < 2:
        return float(floor_val)
    loc = float(np.median(vals)) if use_median else 0.0
    mad = float(np.median(np.abs(vals - loc)))
    q05, q95 = np.quantile(vals, [0.05, 0.95])
    w_vals = np.clip(vals, q05, q95)
    sd_w = float(np.std(w_vals, ddof=1)) if len(w_vals) >= 2 else 0.0
    return max(1.4826 * mad, 0.5 * sd_w, float(floor_val))


def _ema_weights(half_life):
    klen = 3 * int(half_life) + 1
    j = np.arange(klen, dtype=np.float64)
    w = np.power(2.0, -j / float(half_life))
    return w, float(np.sum(w))


def _ema_clip_free(arr, half_life, day_close_ms, mean_start_ms):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    w, w_tot = _ema_weights(half_life)
    fin = np.isfinite(arr)
    x0 = np.where(fin, arr, 0.0)
    num = np.convolve(x0, w, mode='full')[:n]
    den = np.convolve(fin.astype(np.float64), w, mode='full')[:n]
    ok = fin & (den >= 0.50 * w_tot) & (day_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(mask_ext, half_life, day_close_ext, mean_start_ms):
    n = len(mask_ext)
    if n == 0:
        return np.zeros(0, dtype=bool)
    w, w_tot = _ema_weights(half_life)
    den = np.convolve(mask_ext.astype(np.float64), w, mode='full')[:n]
    return mask_ext & (den >= 0.50 * w_tot) & (day_close_ext >= mean_start_ms)


def _build_grids(close_df, shift_h):
    bar_open_ms = _to_utc_ms(close_df.index)
    n_bars = len(bar_open_ms)
    bar_close_ms = bar_open_ms + BAR_MS
    shift_ms = int(shift_h) * BAR_MS
    t0_h = int(bar_close_ms[0])
    t1_h = int(bar_close_ms[-1])
    n_h = int((t1_h - t0_h) // BAR_MS) + 1
    bar_h_idx = ((bar_close_ms - t0_h) // BAR_MS).astype(np.int64)

    px_raw = np.full((2, n_bars), np.nan, dtype=np.float64)
    px_h = np.full((2, n_h), np.nan, dtype=np.float64)
    for si, sym in enumerate(SYMBOLS):
        arr = pd.to_numeric(close_df[sym], errors='coerce').to_numpy(dtype=np.float64)
        with np.errstate(invalid='ignore'):
            valid = np.isfinite(arr) & (arr > 0.0)
        px_raw[si, valid] = arr[valid]
        px_h[si, bar_h_idx[valid]] = arr[valid]

    r_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    if n_h > 1:
        for si in range(2):
            ok = np.isfinite(px_h[si, 1:]) & np.isfinite(px_h[si, :-1])
            lr = np.full(n_h - 1, np.nan, dtype=np.float64)
            lr[ok] = np.log(px_h[si, 1:][ok] / px_h[si, :-1][ok])
            with np.errstate(invalid='ignore'):
                lr[np.abs(lr) > 1.0] = np.nan
            r_1h[si, 1:] = lr

    ann_fac = math.sqrt(8760.0)
    hi_arr = np.arange(n_h, dtype=np.int64)
    i2 = np.maximum(0, hi_arr - 47)
    i20 = np.maximum(0, hi_arr - 479)
    sigma_eff_h = np.full((2, n_h), np.nan, dtype=np.float64)
    for si in range(2):
        fin = np.isfinite(r_1h[si]).astype(np.int64)
        r0 = np.where(fin > 0, r_1h[si], 0.0)
        cs_n = np.concatenate((np.zeros(1, dtype=np.int64), np.cumsum(fin)))
        cs_1 = np.concatenate((np.zeros(1), np.cumsum(r0)))
        cs_2 = np.concatenate((np.zeros(1), np.cumsum(r0 * r0)))
        n2 = cs_n[hi_arr + 1] - cs_n[i2]
        n20 = cs_n[hi_arr + 1] - cs_n[i20]
        ok = (n2 >= 24) & (n20 >= 240)
        if not ok.any():
            continue
        h_ok = hi_arr[ok]
        a2 = i2[ok]
        a20 = i20[ok]
        f2 = n2[ok].astype(np.float64)
        f20 = n20[ok].astype(np.float64)
        s1_2 = cs_1[h_ok + 1] - cs_1[a2]
        s2_2 = cs_2[h_ok + 1] - cs_2[a2]
        s1_20 = cs_1[h_ok + 1] - cs_1[a20]
        s2_20 = cs_2[h_ok + 1] - cs_2[a20]
        v2 = np.maximum(0.0, (s2_2 - (s1_2 * s1_2) / f2) / (f2 - 1.0))
        v20 = np.maximum(0.0, (s2_20 - (s1_20 * s1_20) / f20) / (f20 - 1.0))
        sigma_eff_h[si, ok] = np.maximum(np.sqrt(v2), np.sqrt(v20)) * ann_fac

    beta_1h = np.full(n_h, np.nan, dtype=np.float64)
    jb = (np.isfinite(r_1h[0]) & np.isfinite(r_1h[1])).astype(np.int64)
    rb = np.where(jb > 0, r_1h[0], 0.0)
    re = np.where(jb > 0, r_1h[1], 0.0)
    cs_jn = np.concatenate((np.zeros(1, dtype=np.int64), np.cumsum(jb)))
    cs_rb = np.concatenate((np.zeros(1), np.cumsum(rb)))
    cs_re = np.concatenate((np.zeros(1), np.cumsum(re)))
    cs_rbb = np.concatenate((np.zeros(1), np.cumsum(rb * rb)))
    cs_rbe = np.concatenate((np.zeros(1), np.cumsum(rb * re)))
    j0 = np.maximum(0, hi_arr - 1439)
    cnt = cs_jn[hi_arr + 1] - cs_jn[j0]
    okb = cnt >= 720
    if okb.any():
        h_ok = hi_arr[okb]
        a0 = j0[okb]
        cf = cnt[okb].astype(np.float64)
        sb = cs_rb[h_ok + 1] - cs_rb[a0]
        se = cs_re[h_ok + 1] - cs_re[a0]
        sbb = cs_rbb[h_ok + 1] - cs_rbb[a0]
        sbe = cs_rbe[h_ok + 1] - cs_rbe[a0]
        var_b = (sbb - (sb * sb) / cf) / (cf - 1.0)
        cov_eb = (sbe - (sb * se) / cf) / (cf - 1.0)
        good = (var_b > 1e-12) & (cov_eb > 0.0)
        if good.any():
            beta_1h[h_ok[good]] = np.minimum(2.0, np.maximum(0.50, cov_eb[good] / var_b[good]))

    cids = (bar_close_ms - shift_ms - 1) // DAY_MS + 1
    c0 = int(cids[0])
    c1 = int(cids[-1])
    n_days = c1 - c0 + 1
    day_cids = np.arange(c0, c1 + 1, dtype=np.int64)
    day_close_ms = day_cids * DAY_MS + shift_ms
    day_start_ms = day_close_ms - DAY_MS
    bar_to_day = (cids - c0).astype(np.int64)

    day_has_close = np.zeros(n_days, dtype=bool)
    day_close_bar = np.full(n_days, -1, dtype=np.int64)
    is_day_close = (bar_close_ms - shift_ms) % DAY_MS == 0
    bis = np.flatnonzero(is_day_close)
    if len(bis) > 0:
        day_has_close[bar_to_day[bis]] = True
        day_close_bar[bar_to_day[bis]] = bis

    px_day = np.full((2, n_days), np.nan, dtype=np.float64)
    has_d = np.flatnonzero(day_close_bar >= 0)
    if len(has_d) > 0:
        px_day[0, has_d] = px_raw[0, day_close_bar[has_d]]
        px_day[1, has_d] = px_raw[1, day_close_bar[has_d]]

    r_1d = np.full((2, n_days), np.nan, dtype=np.float64)
    kl_raw_ms = BASE_KL_RAW_MS + shift_ms
    for si in range(2):
        for d in range(1, n_days):
            if day_close_ms[d] < kl_raw_ms:
                continue
            if np.isfinite(px_day[si, d]) and np.isfinite(px_day[si, d - 1]):
                lr = math.log(px_day[si, d] / px_day[si, d - 1])
                if abs(lr) <= 1.0:
                    r_1d[si, d] = lr

    rv_1d = np.full((2, n_days), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_days), dtype=bool)
    for d in range(n_days):
        if not day_has_close[d] or day_close_ms[d] < kl_raw_ms:
            continue
        hi_end = int((day_close_ms[d] - t0_h) // BAR_MS)
        hi_beg = max(0, hi_end - 23)
        for si in range(2):
            sl = r_1h[si, hi_beg : hi_end + 1]
            fv = sl[np.isfinite(sl)]
            if len(fv) >= 12:
                msq = float(np.mean(fv * fv))
                if msq <= 1e-24:
                    rv_frz[si, d] = True
                else:
                    rv_1d[si, d] = 0.5 * math.log(msq)

    return {
        'bar_open_ms': bar_open_ms,
        'bar_close_ms': bar_close_ms,
        'bar_h_idx': bar_h_idx,
        't0_h': t0_h,
        'n_h': n_h,
        'px_raw': px_raw,
        'px_h': px_h,
        'r_1h': r_1h,
        'sigma_eff_h': sigma_eff_h,
        'beta_1h': beta_1h,
        'n_days': n_days,
        'day_start_ms': day_start_ms,
        'day_close_ms': day_close_ms,
        'bar_to_day': bar_to_day,
        'day_has_close': day_has_close,
        'day_close_bar': day_close_bar,
        'is_day_close': is_day_close,
        'px_day': px_day,
        'r_1d': r_1d,
        'rv_1d': rv_1d,
        'rv_frz': rv_frz,
        'shift_ms': shift_ms,
    }


def _pair_sigma_eff(r_1h, hi, u_eth, u_btc):
    ann_fac = math.sqrt(8760.0)
    i20 = max(0, hi - 480 + 1)
    rb = r_1h[0, i20 : hi + 1]
    re = r_1h[1, i20 : hi + 1]
    ok = np.isfinite(rb) & np.isfinite(re)
    if int(np.sum(ok)) < 240:
        return np.nan
    rp20 = u_eth * re[ok] + u_btc * rb[ok]
    i5 = max(0, hi - 120 + 1)
    rb5 = r_1h[0, i5 : hi + 1]
    re5 = r_1h[1, i5 : hi + 1]
    ok5 = np.isfinite(rb5) & np.isfinite(re5)
    if int(np.sum(ok5)) < 60:
        return np.nan
    rp5 = u_eth * re5[ok5] + u_btc * rb5[ok5]
    return max(float(np.std(rp5, ddof=1)) * ann_fac, float(np.std(rp20, ddof=1)) * ann_fac)


def _price_flat_24h(px_h, hi, sym_idx=None):
    syms = (sym_idx,) if sym_idx is not None else (0, 1)
    lo = max(0, hi - 23)
    for si in syms:
        sl = px_h[si, lo : hi + 1]
        fv = sl[np.isfinite(sl)]
        if hi >= 23 and len(fv) < 2:
            return True
        if len(fv) >= 2:
            med_p = float(np.median(fv))
            if med_p <= 1e-30 or float(np.ptp(fv)) <= 1e-12 * med_p:
                return True
    return False


def _quarantine_pos_freeze(raw_arr, intra_flat):
    s_n, v_n, n_days = raw_arr.shape
    blk_frz = np.zeros((s_n, v_n, n_days), dtype=bool)
    for s in range(s_n):
        for v in range(v_n):
            for d_i in range(n_days):
                if not np.isfinite(raw_arr[s, v, d_i]):
                    continue
                lo = max(0, d_i - 3)
                sl_r = raw_arr[s, v, lo : d_i + 1]
                sl_f = intra_flat[s, v, lo : d_i + 1]
                fin_m = np.isfinite(sl_r)
                fv = sl_r[fin_m]
                ff = sl_f[fin_m]
                c_consec = (len(ff) >= 2) and bool(ff[-1] and ff[-2])
                c_ptp = (len(fv) >= 3) and (float(np.ptp(fv[-3:])) <= 1e-12)
                if c_consec or c_ptp:
                    blk_frz[s, v, d_i] = True
    clean = raw_arr.copy()
    clean[blk_frz] = np.nan
    return clean, blk_frz


def _daily_pos_reduce(d2, av2, ts2, val2, h2, bad_day, mp, mh, n_days, sign):
    raw = np.full(n_days, np.nan, dtype=np.float64)
    flat = np.zeros(n_days, dtype=bool)
    keep5 = _dedup_5m_bucket_last(d2, ts2, av2)
    d3, val3, h3 = d2[keep5], val2[keep5], h2[keep5]
    ord_d = np.argsort(d3, kind='mergesort')
    d3, val3, h3 = d3[ord_d], val3[ord_d], h3[ord_d]
    uniq_d, starts, counts = np.unique(d3, return_index=True, return_counts=True)
    for di, st0, cnt in zip(uniq_d, starts, counts):
        d_i = int(di)
        if bad_day[d_i] or cnt < mp:
            continue
        if len(np.unique(h3[st0 : st0 + cnt])) < mh:
            continue
        vv = val3[st0 : st0 + cnt]
        raw[d_i] = sign * float(np.median(vv))
        if cnt >= 6 and float(np.ptp(vv)) <= 1e-12:
            flat[d_i] = True
    return raw, flat


def _ingest_hb_wrd(ctx, grid):
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {e: i for i, e in enumerate(COIN2_VENUES)}
    var_map = {'native': 0}
    n_days = grid['n_days']
    bar_close_ms = grid['bar_close_ms']
    day_start_ms = grid['day_start_ms']
    raw_start_ms = BASE_POS_RAW_MS + grid['shift_ms']
    corrupt = np.zeros((2, 2, n_days), dtype=bool)
    buckets = {(s, v): [[], [], [], [], []] for s in range(2) for v in range(2)}
    df = ctx.hyblock('hb_whale_retail_delta')
    for ch in _scan_hyblock(df, ('whale_retail_delta',), sym_map, ex_map, var_map, grid, raw_start_ms):
        sc, ec, d_idx, pos, av_i, ts_i = ch['sc'], ch['ec'], ch['d'], ch['pos'], ch['av'], ch['ts']
        non_null = ch['nn'][0]
        val = ch['v'][0]
        with np.errstate(invalid='ignore'):
            bad = non_null & ((~np.isfinite(val)) | (np.abs(val) > 100.001))
        if bad.any():
            corrupt[sc[bad], ec[bad], d_idx[bad]] = True
        h_sub = ((bar_close_ms[pos] - day_start_ms[d_idx]) // BAR_MS - 1).astype(np.int8)
        for s in range(2):
            for v in range(2):
                mv = (sc == s) & (ec == v)
                if mv.any():
                    bkt = buckets[(s, v)]
                    bkt[0].append(d_idx[mv].astype(np.int32))
                    bkt[1].append(av_i[mv])
                    bkt[2].append(ts_i[mv])
                    bkt[3].append(val[mv])
                    bkt[4].append(h_sub[mv])
    df = None

    raw_wrd = np.full((2, 2, n_days), np.nan, dtype=np.float64)
    intra_flat = np.zeros((2, 2, n_days), dtype=bool)
    min_prints_cfg = (72, 6)
    min_hours_cfg = (12, 4)
    for s in range(2):
        for v in range(2):
            bkt = buckets[(s, v)]
            buckets[(s, v)] = None
            if not bkt[0]:
                continue
            d_all = np.concatenate(bkt[0])
            av_all = np.concatenate(bkt[1])
            ts_all = np.concatenate(bkt[2])
            val_all = np.concatenate(bkt[3])
            h_all = np.concatenate(bkt[4])
            bkt = None
            idx1 = _dedup_keep_last_2key_by_ts(d_all, av_all, ts_all)
            d1, av1, ts1, val1, h1 = d_all[idx1], av_all[idx1], ts_all[idx1], val_all[idx1], h_all[idx1]
            d_all = av_all = ts_all = val_all = h_all = idx1 = None
            fin = np.isfinite(val1)
            if not fin.any():
                continue
            d2, av2, ts2, val2, h2 = d1[fin], av1[fin], ts1[fin], val1[fin], h1[fin]
            d1 = av1 = ts1 = val1 = h1 = None
            raw_sv, flat_sv = _daily_pos_reduce(d2, av2, ts2, val2, h2, corrupt[s, v], min_prints_cfg[v], min_hours_cfg[v], n_days, 1.0)
            raw_wrd[s, v] = raw_sv
            intra_flat[s, v] = flat_sv
    return _quarantine_pos_freeze(raw_wrd, intra_flat)


def _ingest_hb_global(ctx, grid):
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {e: i for i, e in enumerate(COIN2_VENUES)}
    var_map = {'native': 0}
    n_days = grid['n_days']
    bar_close_ms = grid['bar_close_ms']
    day_start_ms = grid['day_start_ms']
    raw_start_ms = BASE_POS_RAW_MS + grid['shift_ms']
    corrupt = np.zeros((2, 2, n_days), dtype=bool)
    buckets = {(s, v): [[], [], [], [], [], [], []] for s in range(2) for v in range(2)}
    df = ctx.hyblock('hb_global_accounts')
    for ch in _scan_hyblock(df, ('long_pct', 'short_pct', 'ls_ratio'), sym_map, ex_map, var_map, grid, raw_start_ms):
        sc, ec, d_idx, pos, av_i, ts_i = ch['sc'], ch['ec'], ch['d'], ch['pos'], ch['av'], ch['ts']
        nn_lp, nn_sp, nn_lr = ch['nn'][0], ch['nn'][1], ch['nn'][2]
        v_lp, v_sp, v_lr = ch['v'][0], ch['v'][1], ch['v'][2]
        with np.errstate(invalid='ignore'):
            bad = (
                (nn_lp & ((~np.isfinite(v_lp)) | (v_lp < 0.0) | (v_lp > 100.5)))
                | (nn_sp & ((~np.isfinite(v_sp)) | (v_sp < 0.0) | (v_sp > 100.5)))
                | (nn_lr & ((~np.isfinite(v_lr)) | (v_lr < 0.0)))
            )
        if bad.any():
            corrupt[sc[bad], ec[bad], d_idx[bad]] = True
        h_sub = ((bar_close_ms[pos] - day_start_ms[d_idx]) // BAR_MS - 1).astype(np.int8)
        for s in range(2):
            for v in range(2):
                mv = (sc == s) & (ec == v)
                if mv.any():
                    bkt = buckets[(s, v)]
                    bkt[0].append(d_idx[mv].astype(np.int32))
                    bkt[1].append(av_i[mv])
                    bkt[2].append(ts_i[mv])
                    bkt[3].append(v_lp[mv])
                    bkt[4].append(v_sp[mv])
                    bkt[5].append(v_lr[mv])
                    bkt[6].append(h_sub[mv])
    df = None

    raw_glob = np.full((2, 2, n_days), np.nan, dtype=np.float64)
    intra_flat = np.zeros((2, 2, n_days), dtype=bool)
    min_prints_cfg = (72, 6)
    min_hours_cfg = (12, 4)
    for s in range(2):
        for v in range(2):
            bkt = buckets[(s, v)]
            buckets[(s, v)] = None
            if not bkt[0]:
                continue
            d_all = np.concatenate(bkt[0])
            av_all = np.concatenate(bkt[1])
            ts_all = np.concatenate(bkt[2])
            lp_all = np.concatenate(bkt[3])
            sp_all = np.concatenate(bkt[4])
            lr_all = np.concatenate(bkt[5])
            h_all = np.concatenate(bkt[6])
            bkt = None
            idx1 = _dedup_keep_last_2key_by_ts(d_all, av_all, ts_all)
            d1, av1, ts1 = d_all[idx1], av_all[idx1], ts_all[idx1]
            lp1, sp1, lr1, h1 = lp_all[idx1], sp_all[idx1], lr_all[idx1], h_all[idx1]
            d_all = av_all = ts_all = lp_all = sp_all = lr_all = h_all = idx1 = None
            non_blank = np.isfinite(lp1) | np.isfinite(sp1) | np.isfinite(lr1)
            if not non_blank.any():
                continue
            d2, av2, ts2 = d1[non_blank], av1[non_blank], ts1[non_blank]
            lp2, sp2, lr2, h2 = lp1[non_blank], sp1[non_blank], lr1[non_blank], h1[non_blank]
            d1 = av1 = ts1 = lp1 = sp1 = lr1 = h1 = None
            p_eff = np.full(len(d2), np.nan, dtype=np.float64)
            both_p = np.isfinite(lp2) & np.isfinite(sp2)
            s_p = np.where(both_p, lp2 + sp2, np.nan)
            with np.errstate(invalid='ignore'):
                m100 = both_p & (s_p >= 98.5) & (s_p <= 101.5)
                m1 = both_p & (~m100) & (s_p >= 0.985) & (s_p <= 1.015)
            p_eff[m100] = np.clip(lp2[m100], 0.0, 100.0)
            p_eff[m1] = np.clip(100.0 * lp2[m1], 0.0, 100.0)
            with np.errstate(invalid='ignore'):
                need_fb = (~np.isfinite(p_eff)) & np.isfinite(lr2) & (lr2 > 0.0) & (lr2 <= 1000.0)
            p_eff[need_fb] = 100.0 * lr2[need_fb] / (1.0 + lr2[need_fb])
            soft_bad_day = np.zeros(n_days, dtype=bool)
            nb_cnt = np.bincount(d2, minlength=n_days)
            ok_cnt = np.bincount(d2[np.isfinite(p_eff)], minlength=n_days)
            for d_i in range(n_days):
                if nb_cnt[d_i] > 0 and (nb_cnt[d_i] - ok_cnt[d_i]) > int(0.10 * nb_cnt[d_i]):
                    soft_bad_day[d_i] = True
            fin = np.isfinite(p_eff)
            if not fin.any():
                continue
            d3, av3, ts3, val3, h3 = d2[fin], av2[fin], ts2[fin], p_eff[fin], h2[fin]
            bad_day = corrupt[s, v] | soft_bad_day
            raw_sv, flat_sv = _daily_pos_reduce(d3, av3, ts3, val3, h3, bad_day, min_prints_cfg[v], min_hours_cfg[v], n_days, -1.0)
            raw_glob[s, v] = raw_sv
            intra_flat[s, v] = flat_sv
    return _quarantine_pos_freeze(raw_glob, intra_flat)


def _compute_calm_floor_60d(clean_log_s):
    s_n, v_n, n_days = clean_log_s.shape
    out = np.full((s_n, v_n, n_days), np.nan, dtype=np.float64)
    for s in range(s_n):
        for v in range(v_n):
            arr = clean_log_s[s, v]
            for d in range(1, n_days):
                if not np.isfinite(arr[d]):
                    continue
                prior = arr[max(0, d - F_FLOOR_WIN_60) : d]
                pv = prior[np.isfinite(prior)]
                if len(pv) >= F_FLOOR_MIN_60:
                    out[s, v, d] = arr[d] - float(np.quantile(pv, F_FLOOR_Q_60))
    return out


def _ingest_hb_spread(ctx, grid, active_venues, need_px_norm, need_calm_60):
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {e: i for i, e in enumerate(SPREAD4_VENUES) if e in active_venues}
    var_map = {'quote': 0}
    n_days = grid['n_days']
    px_raw = grid['px_raw']
    raw_start_ms = BASE_SP_RAW_MS + grid['shift_ms']
    nv = len(SPREAD4_VENUES)
    v_list = list(ex_map.values())
    corrupt = np.zeros((2, nv, n_days), dtype=bool)
    buckets = {(s, v): [[], [], [], [], [], []] for s in range(2) for v in v_list}
    df = ctx.hyblock('hb_bid_ask_spread')
    for ch in _scan_hyblock(df, ('avg_spread', 'max_spread'), sym_map, ex_map, var_map, grid, raw_start_ms):
        sc, ec, d_idx, pos, av_i, ts_i = ch['sc'], ch['ec'], ch['d'], ch['pos'], ch['av'], ch['ts']
        nn_avg, nn_max = ch['nn'][0], ch['nn'][1]
        v_avg, v_max = ch['v'][0], ch['v'][1]
        with np.errstate(invalid='ignore'):
            bad = (nn_avg & ((~np.isfinite(v_avg)) | (v_avg < 0.0))) | (nn_max & ((~np.isfinite(v_max)) | (v_max < 0.0)))
        if bad.any():
            corrupt[sc[bad], ec[bad], d_idx[bad]] = True
        for s in range(2):
            for v in v_list:
                mv = (sc == s) & (ec == v)
                if mv.any():
                    bkt = buckets[(s, v)]
                    bkt[0].append(d_idx[mv].astype(np.int32))
                    bkt[1].append(av_i[mv])
                    bkt[2].append(ts_i[mv])
                    bkt[3].append(v_avg[mv])
                    bkt[4].append(v_max[mv])
                    bkt[5].append(pos[mv].astype(np.int32))
    df = None

    raw_log_s = np.full((2, nv, n_days), np.nan, dtype=np.float64)
    raw_log_s_px = np.full((2, nv, n_days), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, nv, n_days), dtype=bool)
    blk_frz_px = np.zeros((2, nv, n_days), dtype=bool)

    for s in range(2):
        for v in v_list:
            bkt = buckets[(s, v)]
            buckets[(s, v)] = None
            if not bkt[0]:
                continue
            d_all = np.concatenate(bkt[0])
            av_all = np.concatenate(bkt[1])
            ts_all = np.concatenate(bkt[2])
            va_all = np.concatenate(bkt[3])
            vm_all = np.concatenate(bkt[4])
            p_all = np.concatenate(bkt[5])
            bkt = None
            idx1 = _dedup_keep_last_2key_by_ts(d_all, av_all, ts_all)
            d1, va1, vm1, p1 = d_all[idx1], va_all[idx1], vm_all[idx1], p_all[idx1]
            d_all = av_all = ts_all = va_all = vm_all = p_all = idx1 = None
            intra_flat_sp = np.zeros(n_days, dtype=bool)
            ord_d = np.argsort(d1, kind='mergesort')
            d1, va1, vm1, p1 = d1[ord_d], va1[ord_d], vm1[ord_d], p1[ord_d]
            uniq_d, starts, counts = np.unique(d1, return_index=True, return_counts=True)
            for di, st0, cnt in zip(uniq_d, starts, counts):
                d_i = int(di)
                if corrupt[s, v, d_i]:
                    continue
                va = va1[st0 : st0 + cnt]
                vm = vm1[st0 : st0 + cnt]
                non_blank = np.isfinite(va) | np.isfinite(vm)
                n_nb = int(np.sum(non_blank))
                if n_nb < 360:
                    continue
                with np.errstate(invalid='ignore'):
                    valid_m = np.isfinite(va) & np.isfinite(vm) & (vm > 0.0) & (va >= 0.0) & (vm >= 0.98 * va)
                n_ok = int(np.sum(valid_m))
                if n_ok < 360 or (n_nb - n_ok) > int(0.10 * n_nb):
                    continue
                s_m = 0.5 * (va[valid_m] + np.maximum(vm[valid_m], va[valid_m]))
                cap = float(np.quantile(s_m, 0.998))
                s_day = float(np.mean(np.minimum(s_m, cap)))
                if s_day > 0.0:
                    raw_log_s[s, v, d_i] = math.log(s_day)
                    if float(np.ptp(s_m)) <= 1e-12:
                        intra_flat_sp[d_i] = True
                if need_px_norm:
                    px_m = px_raw[s, p1[st0 : st0 + cnt][valid_m]]
                    pm_ok = np.isfinite(px_m) & (px_m > 0.0)
                    if int(np.sum(pm_ok)) >= 360:
                        rel_m = s_m[pm_ok] / px_m[pm_ok]
                        cap_r = float(np.quantile(rel_m, 0.998))
                        sr_day = float(np.mean(np.minimum(rel_m, cap_r)))
                        if sr_day > 0.0:
                            raw_log_s_px[s, v, d_i] = math.log(sr_day)
            d1 = va1 = vm1 = p1 = ord_d = None
            for d_i in range(n_days):
                if np.isfinite(raw_log_s[s, v, d_i]):
                    lo5 = max(0, d_i - 4)
                    sl5 = raw_log_s[s, v, lo5 : d_i + 1]
                    fin5 = np.isfinite(sl5)
                    fv5 = sl5[fin5]
                    if5 = intra_flat_sp[lo5 : d_i + 1][fin5]
                    sl90 = raw_log_s[s, v, max(0, d_i - 89) : d_i + 1]
                    fv90 = sl90[np.isfinite(sl90)]
                    if len(fv5) >= 4 and len(fv90) >= 10:
                        q10_90 = float(np.quantile(fv90, 0.10))
                        if float(np.ptp(fv5[-4:])) <= 1e-12 and bool(if5[-1] and if5[-2]) and (fv5[-1] > q10_90 + 0.05):
                            blk_frz[s, v, d_i] = True
                if need_px_norm and np.isfinite(raw_log_s_px[s, v, d_i]):
                    sl5p = raw_log_s_px[s, v, max(0, d_i - 4) : d_i + 1]
                    fv5p = sl5p[np.isfinite(sl5p)]
                    if len(fv5p) >= 4 and float(np.ptp(fv5p[-4:])) <= 1e-12:
                        blk_frz_px[s, v, d_i] = True

    clean_log_s = raw_log_s.copy()
    clean_log_s[blk_frz] = np.nan
    clean_x_60 = _compute_calm_floor_60d(clean_log_s) if need_calm_60 else None
    clean_log_s_px = raw_log_s_px.copy()
    clean_log_s_px[blk_frz_px] = np.nan
    return {
        'clean_log_s': clean_log_s,
        'clean_x_60': clean_x_60,
        'blk_frz': blk_frz,
        'clean_log_s_px': clean_log_s_px,
        'blk_frz_px': blk_frz_px,
    }


def _load_m5_pct(ctx, close_df, col_name):
    df = ctx.metric(col_name)
    n_bars = len(close_df)
    out = np.full((2, n_bars), np.nan, dtype=np.float64)
    bad = np.zeros((2, n_bars), dtype=bool)
    soft = np.zeros((2, n_bars), dtype=bool)
    non_blank = np.zeros((2, n_bars), dtype=bool)
    if df is None or len(df) == 0:
        return out, bad, soft, non_blank
    df_a = df.reindex(close_df.index)
    for si, sym in enumerate(SYMBOLS):
        if sym not in df_a.columns:
            continue
        s_raw = df_a[sym]
        nn = s_raw.notna().to_numpy(dtype=bool)
        non_blank[si] = nn
        arr = pd.to_numeric(s_raw, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
        with np.errstate(invalid='ignore'):
            bad[si] = nn & ((~np.isfinite(arr)) | (arr < 0.0))
            soft[si] = np.isfinite(arr) & ((arr == 0.0) | (arr > 1000.0))
            pos = np.isfinite(arr) & (arr > 0.0) & (arr <= 1000.0)
        out[si, pos] = 100.0 * arr[pos] / (1.0 + arr[pos])
    return out, bad, soft, non_blank


def _ingest_m5_daily(ctx, close_df, grid, mode):
    n_days = grid['n_days']
    bar_close_ms = grid['bar_close_ms']
    bar_to_day = grid['bar_to_day']
    day_close_ms = grid['day_close_ms']
    day_has_close = grid['day_has_close']
    raw_start_ms = BASE_POS_RAW_MS + grid['shift_ms']

    g_pct, g_bad, g_soft, g_nb = _load_m5_pct(ctx, close_df, 'global_account_ls_ratio')
    if mode == 'm5_wrd':
        p_pct, p_bad, p_soft, p_nb = _load_m5_pct(ctx, close_df, 'top_position_ls_ratio')
    else:
        p_pct = p_bad = p_soft = p_nb = None

    day_ids = np.arange(n_days, dtype=np.int64)
    d_lo = np.searchsorted(bar_to_day, day_ids, side='left')
    d_hi = np.searchsorted(bar_to_day, day_ids, side='right')

    raw_d = np.full((2, n_days), np.nan, dtype=np.float64)
    stale_32h = np.zeros((2, n_days), dtype=bool)
    for d in range(n_days):
        if not day_has_close[d] or day_close_ms[d] < raw_start_ms:
            continue
        idxs = np.arange(int(d_lo[d]), int(d_hi[d]), dtype=np.int64)
        if len(idxs) < 12:
            continue
        t_hi = int(day_close_ms[d])
        p0 = int(np.searchsorted(bar_close_ms, t_hi - 32 * BAR_MS, side='right'))
        p1 = int(np.searchsorted(bar_close_ms, t_hi, side='right'))
        for si in range(2):
            if mode == 'm5_wrd':
                if g_bad[si, idxs].any() or p_bad[si, idxs].any():
                    continue
                n_nb_g = int(np.sum(g_nb[si, idxs]))
                n_nb_p = int(np.sum(p_nb[si, idxs]))
                if n_nb_g == 0 or n_nb_p == 0:
                    continue
                if int(np.sum(g_soft[si, idxs])) > int(0.10 * n_nb_g) or int(np.sum(p_soft[si, idxs])) > int(0.10 * n_nb_p):
                    continue
                ok = np.isfinite(g_pct[si, idxs]) & np.isfinite(p_pct[si, idxs])
                if int(np.sum(ok)) >= 12:
                    raw_d[si, d] = float(np.median(p_pct[si, idxs][ok] - g_pct[si, idxs][ok]))
                    wg = g_pct[si, p0:p1]
                    wg = wg[np.isfinite(wg)]
                    wp = p_pct[si, p0:p1]
                    wp = wp[np.isfinite(wp)]
                    if (len(wg) >= 8 and len(np.unique(np.round(wg, 10))) < 3) or (len(wp) >= 8 and len(np.unique(np.round(wp, 10))) < 3):
                        stale_32h[si, d] = True
            else:
                if g_bad[si, idxs].any():
                    continue
                n_nb_g = int(np.sum(g_nb[si, idxs]))
                if n_nb_g == 0 or int(np.sum(g_soft[si, idxs])) > int(0.10 * n_nb_g):
                    continue
                ok = np.isfinite(g_pct[si, idxs])
                if int(np.sum(ok)) >= 12:
                    raw_d[si, d] = float(np.median(-g_pct[si, idxs][ok]))
                    wg = g_pct[si, p0:p1]
                    wg = wg[np.isfinite(wg)]
                    if len(wg) >= 8 and len(np.unique(np.round(wg, 10))) < 3:
                        stale_32h[si, d] = True

    blk_frz = stale_32h.copy()
    for si in range(2):
        for d in range(n_days):
            if not np.isfinite(raw_d[si, d]):
                continue
            sl = raw_d[si, max(0, d - 3) : d + 1]
            fv = sl[np.isfinite(sl)]
            if len(fv) >= 3 and float(np.ptp(fv[-3:])) <= 1e-12:
                blk_frz[si, d] = True
    clean_d = raw_d.copy()
    clean_d[blk_frz] = np.nan
    return clean_d, blk_frz


def _eval_hb_pos_axis(eval_d, si, cfg, clean_pos, blk_pos_frz, grid):
    h_pos = cfg['h_pos']
    w0 = eval_d - W_POS + 1
    we0 = w0 - 3 * h_pos
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    day_ext = grid['day_close_ms'][we0 : eval_d + 1]
    mean_start_ms = BASE_POS_MEAN_MS + grid['shift_ms']
    v_idxs = [COIN2_VENUES.index(v) for v in cfg['wrd_vs']]
    min_v = cfg['wrd_min']
    off = w0 - we0

    has_d = {vi: (np.isfinite(clean_pos[si, vi, we0 : eval_d + 1]) | blk_pos_frz[si, vi, we0 : eval_d + 1]) for vi in v_idxs}
    r_hd = np.isfinite(grid['r_1d'][si, we0 : eval_d + 1]) if cfg['ret_orth'] else np.ones(eval_d - we0 + 1, dtype=bool)

    wd_ok = False
    for sz in range(len(v_idxs), min_v - 1, -1):
        for sub in itertools.combinations(v_idxs, sz):
            cm_hd = r_hd.copy()
            for vi in sub:
                cm_hd &= has_d[vi]
            if not cm_hd[-1]:
                continue
            reach = _ema_reach(cm_hd, h_pos, day_ext, mean_start_ms)
            if reach[-1] and int(np.sum(reach[off:])) >= MIN_POS:
                wd_ok = True
                break
        if wd_ok:
            break
    if not wd_ok:
        return False, False, np.nan

    for sz in range(len(v_idxs), min_v - 1, -1):
        for sub in itertools.combinations(v_idxs, sz):
            cm_ext = r_hd.copy()
            any_frz = False
            for vi in sub:
                if blk_pos_frz[si, vi, eval_d]:
                    any_frz = True
                    break
                cm_ext &= np.isfinite(clean_pos[si, vi, we0 : eval_d + 1])
            if any_frz or not cm_ext[-1]:
                continue
            cm_r = cm_ext[off:]
            if int(np.sum(cm_r)) < MIN_POS:
                continue
            reach = _ema_reach(cm_ext, h_pos, day_ext, mean_start_ms)
            cm_m = reach[off:]
            if not cm_m[-1] or int(np.sum(cm_m)) < MIN_POS:
                continue
            m_list = []
            sub_ok = True
            for vi in sub:
                arr_ext = np.where(cm_ext, clean_pos[si, vi, we0 : eval_d + 1], np.nan)
                v_cm = arr_ext[off:][cm_r]
                if float(np.std(v_cm, ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                med_v = float(np.median(v_cm))
                sc_v = _winsor_mad_scale(v_cm, FLOOR_WRD, use_median=True)
                u_ext = 3.0 * np.tanh((arr_ext - med_v) / (3.0 * sc_v))
                m_list.append(_ema_clip_free(u_ext, h_pos, day_ext, mean_start_ms)[off:])
            if not sub_ok:
                continue
            m_pool = np.mean(np.vstack(m_list), axis=0)
            if cfg['ret_orth']:
                r_ext = np.where(cm_ext, grid['r_1d'][si, we0 : eval_d + 1], np.nan)
                r_cm = r_ext[off:][cm_r]
                sc_r = _winsor_mad_scale(r_cm, FLOOR_RET, use_median=False)
                ur_ext = 3.0 * np.tanh(r_ext / (3.0 * sc_r))
                mr_90 = _ema_clip_free(ur_ext, h_pos, day_ext, mean_start_ms)[off:]
                if not np.isfinite(mr_90[-1]):
                    continue
                x_m = mr_90[cm_m]
                y_m = m_pool[cm_m]
                den_r = float(np.dot(x_m, x_m))
                if den_r <= 1e-10:
                    continue
                b_r = min(3.0, max(-3.0, float(np.dot(x_m, y_m)) / den_r))
                m_pool = m_pool - b_r * mr_90
            mv_cm = m_pool[cm_m]
            if float(np.std(mv_cm, ddof=1)) <= 1e-6:
                continue
            rms_m = math.sqrt(float(np.mean(mv_cm * mv_cm)))
            return True, False, float(m_pool[-1]) / max(rms_m, FLOOR_RMS_POS)
    return True, True, np.nan


def _eval_single_pos_axis(eval_d, si, cfg, m5_clean, m5_frz, grid):
    src = cfg['pos_src']
    h_pos = cfg['h_pos']
    if src == 'kl_rvol':
        w0 = eval_d - W_KL + 1
        we0 = w0 - 3 * h_pos
        if eval_d < 0 or w0 < 0 or we0 < 0:
            return False, False, np.nan
        day_ext = grid['day_close_ms'][we0 : eval_d + 1]
        mean_start_ms = BASE_KL_MEAN_MS + grid['shift_ms']
        off = w0 - we0
        r_ext = grid['r_1d'][si, we0 : eval_d + 1]
        rv_ext = grid['rv_1d'][si, we0 : eval_d + 1]
        rvf_ext = grid['rv_frz'][si, we0 : eval_d + 1]
        hd = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rvf_ext)
        if not hd[-1] or int(np.sum(_ema_reach(hd, h_pos, day_ext, mean_start_ms)[off:])) < MIN_KL:
            return False, False, np.nan
        cm_ext = np.isfinite(r_ext) & np.isfinite(rv_ext)
        if rvf_ext[-1] or not cm_ext[-1]:
            return True, True, np.nan
        cm_r = cm_ext[off:]
        cm_m = _ema_reach(cm_ext, h_pos, day_ext, mean_start_ms)[off:]
        if int(np.sum(cm_r)) < MIN_KL or not cm_m[-1] or int(np.sum(cm_m)) < MIN_KL:
            return True, True, np.nan
        r_cm = r_ext[off:][cm_r]
        rv_cm = rv_ext[off:][cm_r]
        if float(np.std(r_cm, ddof=1)) <= 1e-12 or float(np.std(rv_cm, ddof=1)) <= 1e-9:
            return True, True, np.nan
        sc_r = _winsor_mad_scale(r_cm, FLOOR_RET, use_median=False)
        med_rv = float(np.median(rv_cm))
        sc_rv = _winsor_mad_scale(rv_cm, FLOOR_RV, use_median=True)
        z_rv = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
        q_ext = np.where(cm_ext, np.tanh(r_ext / (2.0 * sc_r)) * w_rv, np.nan)
        m_180 = _ema_clip_free(q_ext, h_pos, day_ext, mean_start_ms)[off:]
        mv = m_180[cm_m]
        if float(np.std(mv, ddof=1)) <= 1e-9:
            return True, True, np.nan
        return True, False, float(m_180[-1]) / max(math.sqrt(float(np.mean(mv * mv))), 0.04)

    if src == 'kl_ret':
        mean_start_ms = BASE_KL_MEAN_MS + grid['shift_ms']
        raw_arr = grid['r_1d'][si]
        frz_arr = np.zeros(grid['n_days'], dtype=bool)
        use_med, flr_s, flr_rms = False, FLOOR_RET, 0.05
    else:
        mean_start_ms = BASE_POS_MEAN_MS + grid['shift_ms']
        raw_arr = m5_clean[si]
        frz_arr = m5_frz[si]
        use_med, flr_s, flr_rms = True, FLOOR_WRD, FLOOR_RMS_POS

    w0 = eval_d - W_POS + 1
    we0 = w0 - 3 * h_pos
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    day_ext = grid['day_close_ms'][we0 : eval_d + 1]
    off = w0 - we0
    hd = np.isfinite(raw_arr[we0 : eval_d + 1]) | frz_arr[we0 : eval_d + 1]
    if not hd[-1] or int(np.sum(_ema_reach(hd, h_pos, day_ext, mean_start_ms)[off:])) < MIN_POS:
        return False, False, np.nan
    if frz_arr[eval_d] or not np.isfinite(raw_arr[eval_d]):
        return True, True, np.nan
    cm_ext = np.isfinite(raw_arr[we0 : eval_d + 1])
    cm_r = cm_ext[off:]
    cm_m = _ema_reach(cm_ext, h_pos, day_ext, mean_start_ms)[off:]
    if int(np.sum(cm_r)) < MIN_POS or not cm_m[-1] or int(np.sum(cm_m)) < MIN_POS:
        return True, True, np.nan
    v_cm = raw_arr[w0 : eval_d + 1][cm_r]
    if float(np.std(v_cm, ddof=1)) <= 1e-9:
        return True, True, np.nan
    med_v = float(np.median(v_cm)) if use_med else 0.0
    sc_v = _winsor_mad_scale(v_cm, flr_s, use_median=use_med)
    u_ext = 3.0 * np.tanh((raw_arr[we0 : eval_d + 1] - med_v) / (3.0 * sc_v))
    m_90 = _ema_clip_free(u_ext, h_pos, day_ext, mean_start_ms)[off:]
    mv = m_90[cm_m]
    if float(np.std(mv, ddof=1)) <= 1e-6:
        return True, True, np.nan
    return True, False, float(m_90[-1]) / max(math.sqrt(float(np.mean(mv * mv))), flr_rms)


def _eval_spread_axis(eval_d, si, cfg, sp_pack, grid):
    if cfg['sp_src'] == 'none':
        return True, False, 0.0
    h_sp = cfg['h_sp']
    w0 = eval_d - W_SP + 1
    we0 = w0 - 3 * h_sp
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    day_ext = grid['day_close_ms'][we0 : eval_d + 1]
    off = w0 - we0

    if cfg['sp_src'] == 'rvol':
        mean_start_ms = BASE_SP_MEAN_MS + grid['shift_ms']
        rv_ext = grid['rv_1d'][si, we0 : eval_d + 1]
        rvf_ext = grid['rv_frz'][si, we0 : eval_d + 1]
        hd = np.isfinite(rv_ext) | rvf_ext
        if not hd[-1] or int(np.sum(_ema_reach(hd, h_sp, day_ext, mean_start_ms)[off:])) < MIN_SP:
            return False, False, np.nan
        if rvf_ext[-1] or not np.isfinite(rv_ext[-1]):
            return True, True, np.nan
        cm_ext = np.isfinite(rv_ext)
        cm_r = cm_ext[off:]
        cm_m = _ema_reach(cm_ext, h_sp, day_ext, mean_start_ms)[off:]
        if int(np.sum(cm_r)) < MIN_SP or not cm_m[-1] or int(np.sum(cm_m)) < MIN_SP:
            return True, True, np.nan
        v_cm = rv_ext[off:][cm_r]
        if float(np.std(v_cm, ddof=1)) <= 1e-9:
            return True, True, np.nan
        med_v = float(np.median(v_cm))
        sc_v = _winsor_mad_scale(v_cm, FLOOR_RV, use_median=True)
        u_ext = 3.0 * np.tanh((rv_ext - med_v) / (3.0 * sc_v))
        m_120 = _ema_clip_free(u_ext, h_sp, day_ext, mean_start_ms)[off:]
        mv = m_120[cm_m]
        if float(np.std(mv, ddof=1)) <= 1e-6:
            return True, True, np.nan
        return True, False, float(m_120[-1]) / max(math.sqrt(float(np.mean(mv * mv))), FLOOR_RMS_SP)

    sp_mode = cfg['sp_mode']
    if sp_mode == 'calm_floor_60d':
        x_all, f_all = sp_pack['clean_x_60'], sp_pack['blk_frz']
        mean_start_ms = BASE_CALM60_MEAN_MS + grid['shift_ms']
    elif sp_mode == 'px_norm':
        x_all, f_all = sp_pack['clean_log_s_px'], sp_pack['blk_frz_px']
        mean_start_ms = BASE_SP_MEAN_MS + grid['shift_ms']
    else:
        x_all, f_all = sp_pack['clean_log_s'], sp_pack['blk_frz']
        mean_start_ms = BASE_SP_MEAN_MS + grid['shift_ms']

    v_idxs = [SPREAD4_VENUES.index(v) for v in cfg['sp_vs']]
    min_v = cfg['sp_min']
    sp_pool = cfg['sp_pool']

    if cfg['sp_orth']:
        rv_hd = np.isfinite(grid['rv_1d'][si, we0 : eval_d + 1]) | grid['rv_frz'][si, we0 : eval_d + 1]
        rv_ok = np.isfinite(grid['rv_1d'][si, we0 : eval_d + 1]) & (~grid['rv_frz'][si, we0 : eval_d + 1])
    else:
        rv_hd = np.ones(eval_d - we0 + 1, dtype=bool)
        rv_ok = rv_hd

    has_d = {vi: (np.isfinite(x_all[si, vi, we0 : eval_d + 1]) | f_all[si, vi, we0 : eval_d + 1]) for vi in v_idxs}
    wd_ok = False
    for sz in range(len(v_idxs), min_v - 1, -1):
        for sub in itertools.combinations(v_idxs, sz):
            if sp_pool == 'balanced_50_50' and not any(vi in (0, 1) for vi in sub):
                continue
            cm_hd = rv_hd.copy()
            for vi in sub:
                cm_hd &= has_d[vi]
            if not cm_hd[-1]:
                continue
            reach = _ema_reach(cm_hd, h_sp, day_ext, mean_start_ms)
            if reach[-1] and int(np.sum(reach[off:])) >= MIN_SP:
                wd_ok = True
                break
        if wd_ok:
            break
    if not wd_ok:
        return False, False, np.nan

    for sz in range(len(v_idxs), min_v - 1, -1):
        for sub in itertools.combinations(v_idxs, sz):
            if sp_pool == 'balanced_50_50' and not any(vi in (0, 1) for vi in sub):
                continue
            if cfg['sp_orth'] and grid['rv_frz'][si, eval_d]:
                continue
            cm_ext = rv_ok.copy()
            any_frz = False
            for vi in sub:
                if f_all[si, vi, eval_d]:
                    any_frz = True
                    break
                cm_ext &= np.isfinite(x_all[si, vi, we0 : eval_d + 1])
            if any_frz or not cm_ext[-1]:
                continue
            cm_r = cm_ext[off:]
            if int(np.sum(cm_r)) < MIN_SP:
                continue
            cm_m = _ema_reach(cm_ext, h_sp, day_ext, mean_start_ms)[off:]
            if not cm_m[-1] or int(np.sum(cm_m)) < MIN_SP:
                continue
            m_by_v = {}
            sub_ok = True
            for vi in sub:
                arr_ext = np.where(cm_ext, x_all[si, vi, we0 : eval_d + 1], np.nan)
                v_cm = arr_ext[off:][cm_r]
                if float(np.std(v_cm, ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                med_v = float(np.median(v_cm))
                sc_v = _winsor_mad_scale(v_cm, FLOOR_SP, use_median=True)
                u_ext = 3.0 * np.tanh((arr_ext - med_v) / (3.0 * sc_v))
                m_by_v[vi] = _ema_clip_free(u_ext, h_sp, day_ext, mean_start_ms)[off:]
            if not sub_ok:
                continue
            if sp_pool == 'balanced_50_50':
                f_ms = [m_by_v[vi] for vi in sub if vi in (0, 1)]
                c_ms = [m_by_v[vi] for vi in sub if vi in (2, 3)]
                u_f = np.mean(np.vstack(f_ms), axis=0)
                u_pool = 0.5 * u_f + 0.5 * np.mean(np.vstack(c_ms), axis=0) if c_ms else u_f
            else:
                u_pool = np.mean(np.vstack([m_by_v[vi] for vi in sub]), axis=0)
            if cfg['sp_orth']:
                rv_e = np.where(cm_ext, grid['rv_1d'][si, we0 : eval_d + 1], np.nan)
                rv_cm = rv_e[off:][cm_r]
                if float(np.std(rv_cm, ddof=1)) <= 1e-9:
                    continue
                med_rv = float(np.median(rv_cm))
                sc_rv = _winsor_mad_scale(rv_cm, FLOOR_RV, use_median=True)
                u_rv_ext = 3.0 * np.tanh((rv_e - med_rv) / (3.0 * sc_rv))
                m_rv = _ema_clip_free(u_rv_ext, h_sp, day_ext, mean_start_ms)[off:]
                if not np.isfinite(m_rv[-1]):
                    continue
                mu_rv = float(np.mean(m_rv[cm_m]))
                x_rv = m_rv[cm_m] - mu_rv
                y_sp = u_pool[cm_m] - float(np.mean(u_pool[cm_m]))
                vr = float(np.dot(x_rv, x_rv))
                if vr <= 1e-10:
                    continue
                b_rv = min(3.0, max(-3.0, float(np.dot(x_rv, y_sp)) / vr))
                u_pool = u_pool - b_rv * (m_rv - mu_rv)
            uv = u_pool[cm_m]
            if float(np.std(uv, ddof=1)) <= 1e-6:
                continue
            return True, False, float(u_pool[-1]) / max(math.sqrt(float(np.mean(uv * uv))), FLOOR_RMS_SP)
    return True, True, np.nan


def _gate_pass(cfg, z_sp_val):
    gm = cfg['gate_mode']
    if gm == 'ungated':
        return True
    if not np.isfinite(z_sp_val):
        return False
    if gm == 'band':
        return (z_sp_val >= cfg['sp_lo']) and (z_sp_val <= cfg['sp_hi'])
    if gm == 'outside':
        return (z_sp_val < cfg['sp_lo']) or (z_sp_val > cfg['sp_hi'])
    if gm == 'ge':
        return z_sp_val >= cfg['sp_lo']
    return False


def _run_indep_legs(cfg, grid, pos_v, pos_fl, z_pos, sp_v, sp_fl, z_sp, active_ms, max_hold_ms, w_out):
    n_bars = len(grid['bar_close_ms'])
    for si in range(2):
        d_state, lk_w, lk_sig, last_ex_ts = 0, 0.0, np.nan, None
        w_dir, w_age, last_w_ts = 0, -1, None
        for bi in range(n_bars):
            ts_now = int(grid['bar_close_ms'][bi])
            hi = int(grid['bar_h_idx'][bi])
            if not np.isfinite(grid['px_raw'][si, bi]):
                d_state, lk_w, lk_sig, last_ex_ts = 0, 0.0, np.nan, None
                w_dir, w_age, last_w_ts = 0, -1, None
                continue
            flushed = False
            if d_state != 0 and (last_ex_ts is None or (ts_now - last_ex_ts) > max_hold_ms):
                d_state, lk_w, lk_sig, last_ex_ts = 0, 0.0, np.nan, None
                flushed = True
            acted = flushed
            if grid['is_day_close'][bi]:
                d = int(grid['bar_to_day'][bi])
                pflat = _price_flat_24h(grid['px_h'], hi, sym_idx=si)
                p_ok = bool(pos_v[si, d] and (not pos_fl[si, d]) and np.isfinite(z_pos[si, d]))
                s_ok = bool(sp_v[si, d] and (not sp_fl[si, d]) and np.isfinite(z_sp[si, d]))
                any_fl = bool((pos_v[si, d] and pos_fl[si, d]) or (sp_v[si, d] and sp_fl[si, d]))
                if pflat or (pos_v[si, d] and pos_fl[si, d]):
                    w_dir, w_age, last_w_ts = 0, -1, None
                else:
                    if last_w_ts is not None and (ts_now - last_w_ts) > max_hold_ms:
                        w_dir, w_age, last_w_ts = 0, -1, None
                    if p_ok:
                        last_w_ts = ts_now
                        zv = float(z_pos[si, d])
                        if zv >= 0.75:
                            w_dir, w_age = (1, 0) if w_dir != 1 else (1, w_age + 1)
                        elif zv <= -0.75:
                            w_dir, w_age = (-1, 0) if w_dir != -1 else (-1, w_age + 1)
                        elif (w_dir == 1 and zv <= 0.0) or (w_dir == -1 and zv >= 0.0):
                            w_dir, w_age = 0, -1
                        elif w_dir != 0:
                            w_age += 1
                if ts_now >= active_ms and not flushed:
                    if pflat or any_fl:
                        d_state, lk_w, lk_sig, last_ex_ts = 0, 0.0, np.nan, None
                        acted = True
                    else:
                        if p_ok:
                            last_ex_ts = ts_now
                        sig_now = float(grid['sigma_eff_h'][si, hi])
                        can_ent = (w_age == 0) and (w_dir != 0) and p_ok and s_ok and _gate_pass(cfg, float(z_sp[si, d])) and np.isfinite(sig_now)
                        if d_state != 0:
                            if can_ent and w_dir == -d_state:
                                eff = max(sig_now, 0.15)
                                d_state, lk_w, lk_sig, last_ex_ts = w_dir, min(0.175, 0.06 / eff), eff, ts_now
                                acted = True
                            elif p_ok and ((d_state == 1 and float(z_pos[si, d]) <= 0.0) or (d_state == -1 and float(z_pos[si, d]) >= 0.0)):
                                d_state, lk_w, lk_sig, last_ex_ts = 0, 0.0, np.nan, None
                                acted = True
                        elif can_ent:
                            eff = max(sig_now, 0.15)
                            d_state, lk_w, lk_sig, last_ex_ts = w_dir, min(0.175, 0.06 / eff), eff, ts_now
                            acted = True
            if d_state != 0 and (last_ex_ts is None or (ts_now - last_ex_ts) >= max_hold_ms):
                d_state, lk_w, lk_sig, last_ex_ts = 0, 0.0, np.nan, None
                acted = True
            if d_state != 0 and not acted:
                sig_now = float(grid['sigma_eff_h'][si, hi])
                if np.isfinite(sig_now):
                    eff = max(sig_now, 0.15)
                    if eff >= 1.50 * lk_sig:
                        lk_w = min(lk_w, min(0.175, 0.06 / eff), lk_w * (lk_sig / eff))
                        lk_sig = eff
            w_out[bi, si] = float(d_state) * lk_w


def _run_beta_pair(cfg, grid, pos_v, pos_fl, z_pos, sp_v, sp_fl, z_sp, active_ms, max_hold_ms, w_out):
    n_bars = len(grid['bar_close_ms'])
    n_days = grid['n_days']
    raw_diff = np.full(n_days, np.nan, dtype=np.float64)
    for d in range(n_days):
        if pos_v[0, d] and (not pos_fl[0, d]) and pos_v[1, d] and (not pos_fl[1, d]) and np.isfinite(z_pos[0, d]) and np.isfinite(z_pos[1, d]):
            raw_diff[d] = float(z_pos[1, d]) - float(z_pos[0, d])
    z_pair_arr = np.full(n_days, np.nan, dtype=np.float64)
    pair_flat = np.zeros(n_days, dtype=bool)
    for d in range(n_days):
        if not np.isfinite(raw_diff[d]):
            continue
        sl = raw_diff[max(0, d - W_POS + 1) : d + 1]
        fv = sl[np.isfinite(sl)]
        if len(fv) >= MIN_POS:
            if float(np.std(fv, ddof=1)) <= 1e-6:
                pair_flat[d] = True
            else:
                rms_p = math.sqrt(float(np.mean(fv * fv)))
                z_pair_arr[d] = raw_diff[d] / max(rms_p, FLOOR_RMS_POS)

    d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
    w_dir, w_age, last_w_ts = 0, -1, None
    for bi in range(n_bars):
        ts_now = int(grid['bar_close_ms'][bi])
        hi = int(grid['bar_h_idx'][bi])
        if not (np.isfinite(grid['px_raw'][0, bi]) and np.isfinite(grid['px_raw'][1, bi])):
            d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
            w_dir, w_age, last_w_ts = 0, -1, None
            continue
        flushed = False
        if d_state != 0 and (last_ex_ts is None or (ts_now - last_ex_ts) > max_hold_ms):
            d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
            flushed = True
        acted = flushed
        if grid['is_day_close'][bi]:
            d = int(grid['bar_to_day'][bi])
            pflat = _price_flat_24h(grid['px_h'], hi)
            p_both = bool(np.isfinite(z_pair_arr[d]) and (not pair_flat[d]))
            s_both = bool(sp_v[0, d] and (not sp_fl[0, d]) and sp_v[1, d] and (not sp_fl[1, d]) and np.isfinite(z_sp[0, d]) and np.isfinite(z_sp[1, d]))
            p_any_fl = bool((pos_v[0, d] and pos_fl[0, d]) or (pos_v[1, d] and pos_fl[1, d]) or pair_flat[d])
            s_any_fl = bool((sp_v[0, d] and sp_fl[0, d]) or (sp_v[1, d] and sp_fl[1, d]))
            z_pair = float(z_pair_arr[d]) if p_both else np.nan
            z_sp_mkt = 0.5 * (float(z_sp[0, d]) + float(z_sp[1, d])) if s_both else np.nan
            if pflat or p_any_fl:
                w_dir, w_age, last_w_ts = 0, -1, None
            else:
                if last_w_ts is not None and (ts_now - last_w_ts) > max_hold_ms:
                    w_dir, w_age, last_w_ts = 0, -1, None
                if p_both:
                    last_w_ts = ts_now
                    if z_pair >= 0.75:
                        w_dir, w_age = (1, 0) if w_dir != 1 else (1, w_age + 1)
                    elif z_pair <= -0.75:
                        w_dir, w_age = (-1, 0) if w_dir != -1 else (-1, w_age + 1)
                    elif (w_dir == 1 and z_pair <= 0.0) or (w_dir == -1 and z_pair >= 0.0):
                        w_dir, w_age = 0, -1
                    elif w_dir != 0:
                        w_age += 1
            if ts_now >= active_ms and not flushed:
                if pflat or p_any_fl or s_any_fl:
                    d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                    acted = True
                else:
                    if p_both:
                        last_ex_ts = ts_now
                    hb = float(grid['beta_1h'][hi])
                    ue_n = 1.0 / (1.0 + hb) if np.isfinite(hb) else np.nan
                    ub_n = -hb / (1.0 + hb) if np.isfinite(hb) else np.nan
                    sig_n = _pair_sigma_eff(grid['r_1h'], hi, ue_n, ub_n) if np.isfinite(hb) else np.nan
                    can_ent = (w_age == 0) and (w_dir != 0) and p_both and s_both and _gate_pass(cfg, z_sp_mkt) and np.isfinite(sig_n)
                    if d_state != 0:
                        if can_ent and w_dir == -d_state:
                            eff = max(sig_n, 0.14)
                            d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = w_dir, min(0.50, 0.07 / eff), hb, ue_n, ub_n, eff, ts_now
                            acted = True
                        elif p_both and ((d_state == 1 and z_pair <= 0.0) or (d_state == -1 and z_pair >= 0.0)):
                            d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                            acted = True
                        elif np.isfinite(hb) and np.isfinite(sig_n) and abs(hb - lk_beta) / lk_beta >= 0.25:
                            eff = max(sig_n, 0.14)
                            lk_beta, lk_ue, lk_ub = hb, ue_n, ub_n
                            lk_g = min(lk_g, min(0.50, 0.07 / eff))
                            lk_sig = max(lk_sig, eff)
                            acted = True
                    elif can_ent:
                        eff = max(sig_n, 0.14)
                        d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = w_dir, min(0.50, 0.07 / eff), hb, ue_n, ub_n, eff, ts_now
                        acted = True
        if d_state != 0 and (last_ex_ts is None or (ts_now - last_ex_ts) >= max_hold_ms):
            d_state, lk_g, lk_beta, lk_ue, lk_ub, lk_sig, last_ex_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
            acted = True
        if d_state != 0 and not acted:
            sig_h = _pair_sigma_eff(grid['r_1h'], hi, lk_ue, lk_ub)
            if np.isfinite(sig_h):
                eff = max(sig_h, 0.14)
                if eff >= 1.50 * lk_sig:
                    lk_g = min(lk_g, min(0.50, 0.07 / eff), lk_g * (lk_sig / eff))
                    lk_sig = eff
        if d_state != 0:
            w_out[bi, 0] = float(d_state) * lk_g * lk_ub
            w_out[bi, 1] = float(d_state) * lk_g * lk_ue


def _run_leader(cfg, grid, pos_v, pos_fl, z_pos, sp_v, sp_fl, z_sp, active_ms, max_hold_ms, w_out):
    n_bars = len(grid['bar_close_ms'])
    alloc = cfg['alloc']
    d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
    lk_w_eq = np.zeros(2, dtype=np.float64)
    lk_sig_eq = np.full(2, np.nan, dtype=np.float64)
    w_dir, w_age, last_w_ts = 0, -1, None
    for bi in range(n_bars):
        ts_now = int(grid['bar_close_ms'][bi])
        hi = int(grid['bar_h_idx'][bi])
        if not (np.isfinite(grid['px_raw'][0, bi]) and np.isfinite(grid['px_raw'][1, bi])):
            d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
            lk_w_eq[:] = 0.0
            lk_sig_eq[:] = np.nan
            w_dir, w_age, last_w_ts = 0, -1, None
            continue
        flushed = False
        if d_state != 0 and (last_ex_ts is None or (ts_now - last_ex_ts) > max_hold_ms):
            d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
            lk_w_eq[:] = 0.0
            lk_sig_eq[:] = np.nan
            flushed = True
        acted = flushed
        if grid['is_day_close'][bi]:
            d = int(grid['bar_to_day'][bi])
            pflat = _price_flat_24h(grid['px_h'], hi)
            p_ok0 = bool(pos_v[0, d] and (not pos_fl[0, d]) and np.isfinite(z_pos[0, d]))
            p_ok1 = bool(pos_v[1, d] and (not pos_fl[1, d]) and np.isfinite(z_pos[1, d]))
            p_both = p_ok0 and p_ok1
            s_both = bool(sp_v[0, d] and (not sp_fl[0, d]) and sp_v[1, d] and (not sp_fl[1, d]) and np.isfinite(z_sp[0, d]) and np.isfinite(z_sp[1, d]))
            p_any_fl = bool((pos_v[0, d] and pos_fl[0, d]) or (pos_v[1, d] and pos_fl[1, d]))
            s_any_fl = bool((sp_v[0, d] and sp_fl[0, d]) or (sp_v[1, d] and sp_fl[1, d]))
            z_mkt = 0.5 * (float(z_pos[0, d]) + float(z_pos[1, d])) if p_both else np.nan
            z_sp_mkt = 0.5 * (float(z_sp[0, d]) + float(z_sp[1, d])) if s_both else np.nan
            if pflat or p_any_fl:
                w_dir, w_age, last_w_ts = 0, -1, None
            else:
                if last_w_ts is not None and (ts_now - last_w_ts) > max_hold_ms:
                    w_dir, w_age, last_w_ts = 0, -1, None
                if p_both:
                    last_w_ts = ts_now
                    bull_z = (z_mkt >= 0.75) and (float(z_pos[0, d]) > 0.0) and (float(z_pos[1, d]) > 0.0)
                    bear_z = (z_mkt <= -0.75) and (float(z_pos[0, d]) < 0.0) and (float(z_pos[1, d]) < 0.0)
                    if bull_z:
                        w_dir, w_age = (1, 0) if w_dir != 1 else (1, w_age + 1)
                    elif bear_z:
                        w_dir, w_age = (-1, 0) if w_dir != -1 else (-1, w_age + 1)
                    elif (w_dir == 1 and z_mkt <= 0.0) or (w_dir == -1 and z_mkt >= 0.0):
                        w_dir, w_age = 0, -1
                    elif w_dir != 0:
                        w_age += 1
            if ts_now >= active_ms and not flushed:
                if pflat or p_any_fl or s_any_fl:
                    d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
                    lk_w_eq[:] = 0.0
                    lk_sig_eq[:] = np.nan
                    acted = True
                else:
                    if d_state != 0:
                        if alloc == 'equal_both':
                            if p_both:
                                last_ex_ts = ts_now
                        else:
                            act_ok = p_ok0 if act_s == 0 else p_ok1
                            if act_ok:
                                last_ex_ts = ts_now
                    onset_ok = (w_age == 0) and (w_dir != 0) and p_both and s_both and _gate_pass(cfg, z_sp_mkt)
                    if onset_ok:
                        if w_dir == 1:
                            sel_s = 1 if float(z_pos[1, d]) > float(z_pos[0, d]) else 0
                        else:
                            sel_s = 1 if float(z_pos[1, d]) < float(z_pos[0, d]) else 0
                        if alloc == 'wrong_asset':
                            sel_s = 1 - sel_s
                    else:
                        sel_s = -1
                    if d_state != 0:
                        flip_trig = onset_ok and (w_dir == -d_state)
                        if flip_trig:
                            if alloc == 'equal_both':
                                s0 = float(grid['sigma_eff_h'][0, hi])
                                s1 = float(grid['sigma_eff_h'][1, hi])
                                if np.isfinite(s0) and np.isfinite(s1):
                                    e0, e1 = max(s0, 0.15), max(s1, 0.15)
                                    d_state, last_ex_ts = w_dir, ts_now
                                    lk_w_eq[0] = 0.5 * min(0.25, 0.08 / e0)
                                    lk_w_eq[1] = 0.5 * min(0.25, 0.08 / e1)
                                    lk_sig_eq[0], lk_sig_eq[1] = e0, e1
                                else:
                                    d_state, last_ex_ts = 0, None
                                    lk_w_eq[:] = 0.0
                                    lk_sig_eq[:] = np.nan
                            else:
                                ss = float(grid['sigma_eff_h'][sel_s, hi])
                                if np.isfinite(ss):
                                    eff = max(ss, 0.15)
                                    d_state, act_s, lk_w, lk_sig, last_ex_ts = w_dir, sel_s, min(0.25, 0.08 / eff), eff, ts_now
                                else:
                                    d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
                            acted = True
                        else:
                            if alloc == 'equal_both':
                                ex_hit = p_both and ((d_state == 1 and z_mkt <= 0.0) or (d_state == -1 and z_mkt >= 0.0))
                            else:
                                act_ok = p_ok0 if act_s == 0 else p_ok1
                                z_act = float(z_pos[act_s, d]) if act_ok else np.nan
                                ex_hit = (p_both and ((d_state == 1 and z_mkt <= 0.0) or (d_state == -1 and z_mkt >= 0.0))) or (act_ok and ((d_state == 1 and z_act <= 0.0) or (d_state == -1 and z_act >= 0.0)))
                            if ex_hit:
                                d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
                                lk_w_eq[:] = 0.0
                                lk_sig_eq[:] = np.nan
                                acted = True
                    elif onset_ok:
                        if alloc == 'equal_both':
                            s0 = float(grid['sigma_eff_h'][0, hi])
                            s1 = float(grid['sigma_eff_h'][1, hi])
                            if np.isfinite(s0) and np.isfinite(s1):
                                e0, e1 = max(s0, 0.15), max(s1, 0.15)
                                d_state, last_ex_ts = w_dir, ts_now
                                lk_w_eq[0] = 0.5 * min(0.25, 0.08 / e0)
                                lk_w_eq[1] = 0.5 * min(0.25, 0.08 / e1)
                                lk_sig_eq[0], lk_sig_eq[1] = e0, e1
                                acted = True
                        else:
                            ss = float(grid['sigma_eff_h'][sel_s, hi])
                            if np.isfinite(ss):
                                eff = max(ss, 0.15)
                                d_state, act_s, lk_w, lk_sig, last_ex_ts = w_dir, sel_s, min(0.25, 0.08 / eff), eff, ts_now
                                acted = True
        if d_state != 0 and (last_ex_ts is None or (ts_now - last_ex_ts) >= max_hold_ms):
            d_state, act_s, lk_w, lk_sig, last_ex_ts = 0, -1, 0.0, np.nan, None
            lk_w_eq[:] = 0.0
            lk_sig_eq[:] = np.nan
            acted = True
        if d_state != 0 and not acted:
            if alloc == 'equal_both':
                for si in range(2):
                    sn = float(grid['sigma_eff_h'][si, hi])
                    if np.isfinite(sn):
                        eff = max(sn, 0.15)
                        if eff >= 1.50 * lk_sig_eq[si]:
                            lk_w_eq[si] = min(lk_w_eq[si], 0.5 * min(0.25, 0.08 / eff), lk_w_eq[si] * (lk_sig_eq[si] / eff))
                            lk_sig_eq[si] = eff
            else:
                sn = float(grid['sigma_eff_h'][act_s, hi])
                if np.isfinite(sn):
                    eff = max(sn, 0.15)
                    if eff >= 1.50 * lk_sig:
                        lk_w = min(lk_w, min(0.25, 0.08 / eff), lk_w * (lk_sig / eff))
                        lk_sig = eff
        if d_state != 0:
            if alloc == 'equal_both':
                w_out[bi, 0] = float(d_state) * lk_w_eq[0]
                w_out[bi, 1] = float(d_state) * lk_w_eq[1]
            else:
                w_out[bi, act_s] = float(d_state) * lk_w


def target_weights(ctx, params):
    prof = 'p01'
    if params is not None and params.get('profile') is not None:
        prof = str(params['profile'])
    cfg = _profile_cfg(prof)
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)
    for sym in SYMBOLS:
        if sym not in close_df.columns:
            raise ValueError('Missing required symbol: ' + sym)

    grid = _build_grids(close_df, cfg['shift_h'])
    n_bars = len(grid['bar_close_ms'])
    n_days = grid['n_days']
    active_ms = BASE_ACTIVE_MS + grid['shift_ms']
    max_hold_ms = (3 + cfg['delay_d']) * DAY_MS

    clean_pos = None
    blk_pos_frz = None
    if cfg['pos_src'] == 'hb_wrd':
        clean_pos, blk_pos_frz = _ingest_hb_wrd(ctx, grid)
    elif cfg['pos_src'] == 'hb_glob':
        clean_pos, blk_pos_frz = _ingest_hb_global(ctx, grid)

    sp_pack = None
    if cfg['sp_src'] == 'hb_sp':
        sp_pack = _ingest_hb_spread(ctx, grid, cfg['sp_vs'], cfg['sp_mode'] == 'px_norm', cfg['sp_mode'] == 'calm_floor_60d')

    m5_clean = None
    m5_frz = None
    if cfg['pos_src'] in ('m5_wrd', 'm5_glob'):
        m5_clean, m5_frz = _ingest_m5_daily(ctx, close_df, grid, cfg['pos_src'])

    pos_v = np.zeros((2, n_days), dtype=bool)
    pos_fl = np.zeros((2, n_days), dtype=bool)
    z_pos = np.full((2, n_days), np.nan, dtype=np.float64)
    sp_v = np.zeros((2, n_days), dtype=bool)
    sp_fl = np.zeros((2, n_days), dtype=bool)
    z_sp = np.full((2, n_days), np.nan, dtype=np.float64)

    for d in range(n_days):
        if not grid['day_has_close'][d]:
            continue
        eval_d = d - cfg['delay_d']
        for si in range(2):
            if cfg['pos_src'] in ('hb_wrd', 'hb_glob'):
                pv, pfl, zp = _eval_hb_pos_axis(eval_d, si, cfg, clean_pos, blk_pos_frz, grid)
            else:
                pv, pfl, zp = _eval_single_pos_axis(eval_d, si, cfg, m5_clean, m5_frz, grid)
            pos_v[si, d], pos_fl[si, d], z_pos[si, d] = pv, pfl, zp
            sv, sfl, zs = _eval_spread_axis(eval_d, si, cfg, sp_pack, grid)
            sp_v[si, d], sp_fl[si, d], z_sp[si, d] = sv, sfl, zs

    w_out = np.zeros((n_bars, 2), dtype=np.float64)
    alloc = cfg['alloc']
    if alloc == 'indep_legs':
        _run_indep_legs(cfg, grid, pos_v, pos_fl, z_pos, sp_v, sp_fl, z_sp, active_ms, max_hold_ms, w_out)
    elif alloc == 'beta_pair':
        _run_beta_pair(cfg, grid, pos_v, pos_fl, z_pos, sp_v, sp_fl, z_sp, active_ms, max_hold_ms, w_out)
    else:
        _run_leader(cfg, grid, pos_v, pos_fl, z_pos, sp_v, sp_fl, z_sp, active_ms, max_hold_ms, w_out)

    gross = np.abs(w_out[:, 0]) + np.abs(w_out[:, 1])
    over = gross > 1.0
    if over.any():
        w_out[over] = w_out[over] / gross[over][:, None]

    pm = cfg['post_mode']
    if pm == 'neg':
        w_out = -w_out
    elif pm == 'long_only':
        w_out = np.maximum(w_out, 0.0)
    elif pm == 'short_only':
        w_out = np.minimum(w_out, 0.0)

    return pd.DataFrame(w_out, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
