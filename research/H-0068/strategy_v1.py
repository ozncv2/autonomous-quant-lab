import numpy as np
import pandas as pd

SYMBOLS = ['BTCUSDT', 'ETHUSDT']
TIMEFRAME = '1h'
LEVERAGE = 1.0
DATASETS = ['hb_funding_rate', 'hb_open_interest', 'funding', 'metrics_5m']

BAR_MS = 3600000
BLK_MS = 28800000
CHUNK_ROWS = 2000000
CORE3_F = ('binance_perp_stable', 'binance_perp_coin', 'bybit_perp_coin')
COIN_SET = ('binance_perp_coin', 'bybit_perp_coin')
BASE_RAW_MS = 1702627200000
BASE_ACTIVE_MS = 1715760000000
W90 = 270
MIN_W90 = 135
W180 = 540
MIN_W180 = 270
GAMMA_WIN_H = 2880
GAMMA_MIN_H = 720
FLOOR_F = 0.002
FLOOR_OI = 0.001
FLOOR_RMS_F = 0.25
FLOOR_RMS_OI_S = 0.08
FLOOR_RMS_OI_F = 0.15
STAT_BASE = 0.01
EXEC_LONG_CAP = 0.0105


def _profiles():
    base = {'mode': 'prod', 'venues': CORE3_F, 'min_v': 2, 'req_coin': True, 'shift_h': -1, 'h_f': 6, 'h_oi_s': 12, 'delay_b': 0, 'gate': 'stall', 'exit': '3part', 'f_anchor': 'med', 'prior_align': True, 'carry_guard': True, 'oi_snap': True, 'sgn': 1.0, 'orth': False, 'use_settled': False, 'leg': 'both'}
    over = {
        'p01': {},
        'p02': {'h_f': 4, 'h_oi_s': 9},
        'p03': {'h_f': 9, 'h_oi_s': 15},
        'p04': {'delay_b': 1},
        'p11': {'gate': 'no_stall', 'exit': 'no_inval'},
        'p12': {'gate': 'active_comp', 'exit': 'no_inval'},
        'p13': {'gate': 'active_comp', 'exit': 'no_inval', 'sgn': -1.0},
        'p14': {'gate': 'delev_comp', 'exit': 'fund_only'},
        'p15': {'exit': 'fund_only'},
        'p16': {'exit': 'no_inval'},
        'p17': {'oi_snap': False},
        'p18': {'prior_align': False, 'carry_guard': False},
        'p19': {'f_anchor': 'stat001'},
        'p20': {'sgn': -1.0},
        'p21': {'orth': True},
        'p22': {'venues': ('binance_perp_coin', 'bybit_perp_coin'), 'min_v': 1},
        'p23': {'venues': ('binance_perp_stable',), 'min_v': 1, 'req_coin': False},
        'p24': {'venues': ('binance_perp_coin',), 'min_v': 1},
        'p25': {'venues': ('bybit_perp_coin',), 'min_v': 1},
        'p26': {'shift_h': 1, 'use_settled': True},
        'p27': {'shift_h': 0},
        'p28': {'gate': 'fund_only', 'exit': 'fund_only', 'prior_align': False, 'carry_guard': False},
        'p29': {'leg': 'long'},
        'p30': {'leg': 'short'},
    }
    out = {}
    for key in sorted(over.keys()):
        cfg = dict(base)
        cfg.update(over[key])
        out[key] = cfg
    out['p05'] = {'mode': 'native_twin', 'shift_h': 1, 'h_f': 6, 'h_oi_s': 12, 'delay_b': 0, 'gate': 'stall', 'exit': '3part', 'prior_align': True, 'carry_guard': True, 'sgn': 1.0, 'leg': 'both'}
    out['p06'] = {'mode': 'kl_ret', 'shift_h': -1, 'h_f': 6, 'delay_b': 0, 'sgn': 1.0, 'leg': 'both'}
    out['p07'] = {'mode': 'kl_ret', 'shift_h': -1, 'h_f': 6, 'delay_b': 0, 'sgn': -1.0, 'leg': 'both'}
    out['p08'] = {'mode': 'kl_stall', 'shift_h': -1, 'h_f': 6, 'h_oi_s': 12, 'delay_b': 0, 'gate': 'stall', 'exit': '3part', 'prior_align': True, 'carry_guard': False, 'sgn': 1.0, 'leg': 'both'}
    out['p09'] = {'mode': 'kl_rvol', 'shift_h': -1, 'h_f': 6, 'delay_b': 0, 'sgn': 1.0, 'leg': 'both'}
    out['p10'] = {'mode': 'm5_global', 'shift_h': -1, 'h_f': 6, 'delay_b': 0, 'sgn': 1.0, 'leg': 'both'}
    return out


def _ptp(a):
    return float(np.max(a) - np.min(a))


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if np.issubdtype(idx.dtype, np.integer):
        arr = idx.to_numpy(dtype=np.int64, copy=False)
        if np.any(arr <= 0):
            raise ValueError('Non-positive integer timestamp in index')
        return arr
    if idx.isna().any():
        raise ValueError('NaT in index')
    dt = pd.DatetimeIndex(idx)
    if dt.tz is not None:
        dt = dt.tz_convert('UTC').tz_localize(None)
    ns = dt.to_numpy(dtype='datetime64[ns]').astype(np.int64)
    return ns // 1000000


def _build_dense_1h(close_df, bar_start_ms):
    h0 = int(bar_start_ms[0])
    h1 = int(bar_start_ms[-1])
    n_h = (h1 - h0) // BAR_MS + 1
    pos_h = (bar_start_ms - h0) // BAR_MS
    out = {}
    ann = np.sqrt(8760.0)
    idx_arr = np.arange(n_h, dtype=np.int64)
    for sym in SYMBOLS:
        px_h = np.full(n_h, np.nan, dtype=np.float64)
        if sym in close_df.columns:
            raw = pd.to_numeric(close_df[sym], errors='coerce').to_numpy(dtype=np.float64)
            ok = np.isfinite(raw) & (raw > 0.0)
            px_h[pos_h[ok]] = raw[ok]
        r_1h = np.full(n_h, np.nan, dtype=np.float64)
        p0 = px_h[:-1]
        p1 = px_h[1:]
        ok_r = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.zeros(n_h - 1, dtype=np.float64)
        lr[ok_r] = np.log(p1[ok_r] / p0[ok_r])
        ok_r &= np.abs(lr) <= 1.0
        r_1h[1:][ok_r] = lr[ok_r]
        sig2 = np.full(n_h, np.nan, dtype=np.float64)
        sig20 = np.full(n_h, np.nan, dtype=np.float64)
        rv24 = np.full(n_h, np.nan, dtype=np.float64)
        rv24_frz = np.zeros(n_h, dtype=bool)
        fin = np.isfinite(r_1h)
        vals = np.where(fin, r_1h, 0.0)
        c_cnt = np.concatenate(([0], np.cumsum(fin, dtype=np.int64)))
        c_sum = np.concatenate(([0.0], np.cumsum(vals)))
        c_sq = np.concatenate(([0.0], np.cumsum(vals * vals)))
        for win, min_w, target in ((48, 24, sig2), (480, 240, sig20)):
            i0 = np.maximum(0, idx_arr - win + 1)
            cnt = c_cnt[idx_arr + 1] - c_cnt[i0]
            ok_v = cnt >= min_w
            s1 = c_sum[idx_arr[ok_v] + 1] - c_sum[i0[ok_v]]
            s2 = c_sq[idx_arr[ok_v] + 1] - c_sq[i0[ok_v]]
            n_v = cnt[ok_v].astype(np.float64)
            var = np.maximum(0.0, (s2 - (s1 * s1) / n_v) / np.maximum(n_v - 1.0, 1.0))
            target[ok_v] = np.sqrt(var) * ann
        i0_24 = np.maximum(0, idx_arr - 23)
        cnt24 = c_cnt[idx_arr + 1] - c_cnt[i0_24]
        ok24 = cnt24 >= 12
        idx24 = np.flatnonzero(ok24)
        msq = (c_sq[idx24 + 1] - c_sq[i0_24[idx24]]) / cnt24[idx24]
        pos_m = msq > 1e-24
        rv24[idx24[pos_m]] = 0.5 * np.log(msq[pos_m])
        rv24_frz[idx24[~pos_m]] = True
        sig_eff = np.where(np.isfinite(sig2) & np.isfinite(sig20), np.maximum(sig2, sig20), np.nan)
        out[sym] = {'px_h': px_h, 'r_1h': r_1h, 'sig_eff': sig_eff, 'rv24': rv24, 'rv24_frz': rv24_frz}
    return h0, n_h, pos_h, out


def _price_flat_24h(px_h, h_i):
    if h_i < 23:
        return False
    sl = px_h[h_i - 23:h_i + 1]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if fin.size < 2:
        return True
    med = float(np.median(fin))
    return (med <= 1e-30) or (_ptp(fin) <= 1e-12 * med)


def _winsor_scale(arr, floor_v, physical_zero=False):
    fin = arr[np.isfinite(arr)]
    if fin.size < 4:
        return float(floor_v)
    if physical_zero:
        a = np.abs(fin)
        q95 = float(np.quantile(a, 0.95))
        ac = np.minimum(a, q95)
        mad = 1.4826 * float(np.median(a))
        rms_w = float(np.sqrt(np.mean(ac * ac)))
        return max(mad, 0.5 * rms_w, float(floor_v))
    med = float(np.median(fin))
    mad = 1.4826 * float(np.median(np.abs(fin - med)))
    q05, q95 = np.quantile(fin, [0.05, 0.95])
    wc = np.clip(fin, q05, q95)
    sd_w = float(np.std(wc, ddof=1)) if wc.size > 1 else 0.0
    return max(mad, 0.5 * sd_w, float(floor_v))


def _ema_clip_free(x, half_life, min_idx, lag_shift=0):
    n = x.size
    out = np.full(n, np.nan, dtype=np.float64)
    k_main = 3 * half_life + 1
    k_tot = k_main + lag_shift
    w = np.zeros(k_tot, dtype=np.float64)
    w[lag_shift:] = np.power(0.5, np.arange(k_main, dtype=np.float64) / float(half_life))
    w_sum_full = float(np.sum(w))
    fin = np.isfinite(x).astype(np.float64)
    xv = np.where(fin > 0.5, x, 0.0)
    num = np.convolve(xv, w, mode='full')[:n]
    den = np.convolve(fin, w, mode='full')[:n]
    ok = (fin > 0.5) & (den >= 0.50 * w_sum_full)
    if min_idx > 0:
        ok[:min_idx] = False
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(mask_hd, half_life, min_idx, lag_shift=0):
    n = mask_hd.size
    k_main = 3 * half_life + 1
    k_tot = k_main + lag_shift
    w = np.zeros(k_tot, dtype=np.float64)
    w[lag_shift:] = np.power(0.5, np.arange(k_main, dtype=np.float64) / float(half_life))
    w_sum_full = float(np.sum(w))
    mf = mask_hd.astype(np.float64)
    den = np.convolve(mf, w, mode='full')[:n]
    ok = mask_hd & (den >= 0.50 * w_sum_full)
    if min_idx > 0:
        ok[:min_idx] = False
    return ok


def _curr_16h(x, min_idx):
    n = x.size
    out = np.full(n, np.nan, dtype=np.float64)
    fin = np.isfinite(x)
    for i in range(max(0, min_idx), n):
        if not fin[i]:
            continue
        if i > 0 and fin[i - 1]:
            out[i] = 0.60 * x[i] + 0.40 * x[i - 1]
        else:
            out[i] = x[i]
    return out


def _curr_16h_reach(mask_hd, min_idx):
    ok = mask_hd.copy()
    if min_idx > 0:
        ok[:min_idx] = False
    return ok


def _dedup_2key_last(b_arr, av_arr, ts_arr):
    n = b_arr.size
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    mono = (
        (b_arr[1:] > b_arr[:-1])
        | ((b_arr[1:] == b_arr[:-1]) & (av_arr[1:] > av_arr[:-1]))
        | ((b_arr[1:] == b_arr[:-1]) & (av_arr[1:] == av_arr[:-1]) & (ts_arr[1:] >= ts_arr[:-1]))
    )
    if np.all(mono):
        ord_i = np.arange(n, dtype=np.int64)
    else:
        ord_i = np.lexsort((ts_arr, av_arr, b_arr))
    bs = b_arr[ord_i]
    avs = av_arr[ord_i]
    keep = np.ones(n, dtype=bool)
    keep[:-1] = (bs[:-1] != bs[1:]) | (avs[:-1] != avs[1:])
    return ord_i[keep]


def _cat_lut(series, allowed_map):
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        lut = np.full(max(len(cats), 1), -1, dtype=np.int16)
        for ci in range(len(cats)):
            s = str(cats[ci]).strip()
            if s in allowed_map:
                lut[ci] = allowed_map[s]
        codes = series.cat.codes.to_numpy(copy=False)
        return codes, lut
    codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(max(len(uniques), 1), -1, dtype=np.int16)
    for ui in range(len(uniques)):
        s = str(uniques[ui]).strip()
        if s in allowed_map:
            lut[ui] = allowed_map[s]
    return np.asarray(codes), lut


def _map_chunk(codes, lut, st, en):
    c = codes[st:en]
    out = np.full(c.size, -1, dtype=np.int16)
    m = c >= 0
    if np.any(m):
        out[m] = lut[c[m]]
    return out


def _col_arr(series):
    dt = series.dtype
    if isinstance(dt, np.dtype) and dt.kind in 'iuf':
        return series.to_numpy(copy=False)
    return None


def _chunk_num(series, arr, st, en):
    if arr is not None:
        return arr[st:en].astype(np.float64)
    sub = pd.to_numeric(series.iloc[st:en], errors='coerce')
    return sub.to_numpy(dtype=np.float64, na_value=np.nan)


def _chunk_vals(series, arr, st, en):
    if arr is not None:
        v = arr[st:en].astype(np.float64)
        return ~np.isnan(v), v
    sub = series.iloc[st:en]
    nn = sub.notna().to_numpy(dtype=bool)
    v = pd.to_numeric(sub, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
    return nn, v


def _scan_fund_freeze(raw_arr):
    n = raw_arr.size
    frz = np.zeros(n, dtype=bool)
    for b in range(n):
        if not np.isfinite(raw_arr[b]):
            continue
        sl = raw_arr[max(0, b - 8):b + 1]
        fin = sl[np.isfinite(sl)]
        if fin.size >= 7 and _ptp(fin) <= 1e-12:
            v = float(fin[-1])
            if abs(v - STAT_BASE) > 5e-4 and abs(v) > 5e-4:
                frz[b] = True
    clean = raw_arr.copy()
    clean[frz] = np.nan
    return clean, frz


def _scan_zero_run3(diff_arr, base_frz):
    n = diff_arr.size
    zr = np.zeros(n, dtype=bool)
    for i in range(2, n):
        sl = diff_arr[i - 2:i + 1]
        if np.all(np.isfinite(sl)) and np.all(np.abs(sl) <= 1e-12):
            zr[i] = True
    frz = base_frz | zr
    clean = diff_arr.copy()
    clean[frz] = np.nan
    return clean, frz


def _scan_zero_run3_1h(diff_arr, base_frz):
    n = diff_arr.size
    zr = np.zeros(n, dtype=bool)
    for i in range(2, n):
        sl = diff_arr[i - 2:i + 1]
        if np.all(np.isfinite(sl)) and np.all(np.abs(sl) <= 1e-12):
            zr[i] = True
    frz = base_frz | zr
    clean = diff_arr.copy()
    clean[frz] = np.nan
    if n > 1:
        post_frz = np.zeros(n, dtype=bool)
        post_frz[1:] = frz[:-1]
        clean[post_frz] = np.nan
    return clean, frz, zr


def _ingest_hb_funding(ctx, venues, bar_close_ms, bar_blk, block_close_ms, block_has_close, raw_start_ms, shift_ms, use_settled):
    n_blk = block_close_ms.size
    n_v = len(venues)
    clean_out = np.full((2, n_v, n_blk), np.nan, dtype=np.float64)
    frz_out = np.zeros((2, n_v, n_blk), dtype=bool)
    corrupt = np.zeros((2, n_v, n_blk), dtype=bool)
    col = 'funding_rate' if use_settled else 'indicative_funding_rate'
    df = ctx.hyblock('hb_funding_rate')
    if df is None or len(df) == 0 or col not in df.columns:
        return clean_out, frz_out
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ven_map = {v: i for i, v in enumerate(venues)}
    var_map = {'native': 0}
    sym_codes, sym_lut = _cat_lut(df['symbol'], sym_map)
    ven_codes, ven_lut = _cat_lut(df['exchange'], ven_map)
    var_codes, var_lut = _cat_lut(df['variant'], var_map)
    av_ser = df['available_ts']
    av_arr = _col_arr(av_ser)
    ts_ser = df['ts']
    ts_arr = _col_arr(ts_ser)
    val_ser = df[col]
    val_arr = _col_arr(val_ser)
    max_close = float(bar_close_ms[-1])
    n_bars = bar_close_ms.size
    cid0 = (int(block_close_ms[0]) - shift_ms - 1) // BLK_MS + 1
    buckets = [[[] for _v in range(n_v)] for _s in range(2)]
    n_rows = len(df)
    for st in range(0, n_rows, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_rows)
        sc = _map_chunk(sym_codes, sym_lut, st, en)
        vc = _map_chunk(ven_codes, ven_lut, st, en)
        rc = _map_chunk(var_codes, var_lut, st, en)
        kidx = np.flatnonzero((sc >= 0) & (vc >= 0) & (rc >= 0))
        if kidx.size == 0:
            continue
        av = _chunk_num(av_ser, av_arr, st, en)[kidx]
        ts = _chunk_num(ts_ser, ts_arr, st, en)[kidx]
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= max_close) & (av >= ts)
        if not np.any(ok_t):
            continue
        tidx = kidx[ok_t]
        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        sc_t = sc[tidx]
        vc_t = vc[tidx]
        pos = np.searchsorted(bar_close_ms, av_i, side='left')
        ok_p = pos < n_bars
        pos_c = np.where(ok_p, pos, 0)
        bi = ((av_i - shift_ms - 1) // BLK_MS + 1) - cid0
        ok_b = ok_p & (bi >= 0) & (bi < n_blk)
        bi_c = np.where(ok_b, bi, 0)
        ok_b &= (bar_blk[pos_c] == bi_c) & block_has_close[bi_c] & (block_close_ms[bi_c] >= raw_start_ms)
        win_ok = ok_b & (av_i > block_close_ms[bi_c] - BAR_MS) & (av_i <= block_close_ms[bi_c])
        if not np.any(win_ok):
            continue
        widx = tidx[win_ok]
        nn_all, vf_all = _chunk_vals(val_ser, val_arr, st, en)
        nn = nn_all[widx]
        vf = vf_all[widx]
        del nn_all, vf_all
        bad = nn & ((~np.isfinite(vf)) | (np.abs(vf) > 5.0))
        bi_w = bi_c[win_ok]
        sc_w = sc_t[win_ok]
        vc_w = vc_t[win_ok]
        av_w = av_i[win_ok]
        ts_w = ts_i[win_ok]
        if np.any(bad):
            for s_i in range(2):
                for v_i in range(n_v):
                    bm = bad & (sc_w == s_i) & (vc_w == v_i)
                    if np.any(bm):
                        corrupt[s_i, v_i, bi_w[bm]] = True
        for s_i in range(2):
            for v_i in range(n_v):
                m = (sc_w == s_i) & (vc_w == v_i)
                if np.any(m):
                    buckets[s_i][v_i].append((bi_w[m], av_w[m], ts_w[m], vf[m]))
        del sc, vc, rc, kidx, av, ts, ok_t, tidx, av_i, ts_i, sc_t, vc_t, pos, ok_p, pos_c, bi, ok_b, bi_c, win_ok, widx, nn, vf, bad, bi_w, sc_w, vc_w, av_w, ts_w
    del df, sym_codes, ven_codes, var_codes, av_arr, ts_arr, val_arr
    min_cnt = 1 if use_settled else 5
    for s_i in range(2):
        for v_i in range(n_v):
            parts = buckets[s_i][v_i]
            buckets[s_i][v_i] = []
            if not parts:
                continue
            b_all = np.concatenate([p[0] for p in parts])
            av_all = np.concatenate([p[1] for p in parts])
            ts_all = np.concatenate([p[2] for p in parts])
            v_all = np.concatenate([p[3] for p in parts])
            del parts
            ki = _dedup_2key_last(b_all, av_all, ts_all)
            b_d = b_all[ki]
            v_d = v_all[ki]
            del b_all, av_all, ts_all, v_all, ki
            ok_v = np.isfinite(v_d)
            b_v = b_d[ok_v]
            v_v = v_d[ok_v]
            raw_s = np.full(n_blk, np.nan, dtype=np.float64)
            if b_v.size > 0:
                ub, stu, cnt = np.unique(b_v, return_index=True, return_counts=True)
                for u_i in range(ub.size):
                    b_id = int(ub[u_i])
                    if corrupt[s_i, v_i, b_id] or cnt[u_i] < min_cnt:
                        continue
                    sl = v_v[stu[u_i]:stu[u_i] + cnt[u_i]]
                    raw_s[b_id] = float(sl[-1]) if use_settled else float(np.median(sl))
            clean_s, frz_s = _scan_fund_freeze(raw_s)
            clean_out[s_i, v_i] = clean_s
            frz_out[s_i, v_i] = frz_s
    return clean_out, frz_out


def _ingest_hb_oi(ctx, venues, bar_close_ms, bar_blk, block_start_ms, block_close_ms, block_has_close, h0_ms, n_h, pos_h, raw_start_ms, shift_ms):
    n_blk = block_close_ms.size
    n_v = len(venues)
    do_out = np.full((2, n_v, n_blk), np.nan, dtype=np.float64)
    frz_out = np.zeros((2, n_v, n_blk), dtype=bool)
    oi_1h_out = np.full((2, n_v, n_h), np.nan, dtype=np.float64)
    hr_frz_out = np.zeros((2, n_v, n_h), dtype=bool)
    hr_zr_out = np.zeros((2, n_v, n_h), dtype=bool)
    corrupt_b = np.zeros((2, n_v, n_blk), dtype=bool)
    corrupt_h = np.zeros((2, n_v, n_h), dtype=bool)
    df = ctx.hyblock('hb_open_interest')
    if df is None or len(df) == 0 or 'close' not in df.columns:
        return do_out, frz_out, oi_1h_out, hr_frz_out, hr_zr_out
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ven_map = {v: i for i, v in enumerate(venues)}
    var_map = {'none': 0}
    sym_codes, sym_lut = _cat_lut(df['symbol'], sym_map)
    ven_codes, ven_lut = _cat_lut(df['exchange'], ven_map)
    var_codes, var_lut = _cat_lut(df['variant'], var_map)
    av_ser = df['available_ts']
    av_arr = _col_arr(av_ser)
    ts_ser = df['ts']
    ts_arr = _col_arr(ts_ser)
    val_ser = df['close']
    val_arr = _col_arr(val_ser)
    max_close = float(bar_close_ms[-1])
    n_bars = bar_close_ms.size
    cid0 = (int(block_close_ms[0]) - shift_ms - 1) // BLK_MS + 1
    buckets = [[[] for _v in range(n_v)] for _s in range(2)]
    n_rows = len(df)
    for st in range(0, n_rows, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_rows)
        sc = _map_chunk(sym_codes, sym_lut, st, en)
        vc = _map_chunk(ven_codes, ven_lut, st, en)
        rc = _map_chunk(var_codes, var_lut, st, en)
        kidx = np.flatnonzero((sc >= 0) & (vc >= 0) & (rc >= 0))
        if kidx.size == 0:
            continue
        av = _chunk_num(av_ser, av_arr, st, en)[kidx]
        ts = _chunk_num(ts_ser, ts_arr, st, en)[kidx]
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= max_close) & (av >= ts)
        if not np.any(ok_t):
            continue
        tidx = kidx[ok_t]
        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        sc_t = sc[tidx]
        vc_t = vc[tidx]
        pos = np.searchsorted(bar_close_ms, av_i, side='left')
        ok_p = pos < n_bars
        pos_c = np.where(ok_p, pos, 0)
        bi = ((av_i - shift_ms - 1) // BLK_MS + 1) - cid0
        ok_b = ok_p & (bi >= 0) & (bi < n_blk)
        bi_c = np.where(ok_b, bi, 0)
        ok_b &= (bar_blk[pos_c] == bi_c) & block_has_close[bi_c] & (block_close_ms[bi_c] >= raw_start_ms)
        if not np.any(ok_b):
            continue
        widx = tidx[ok_b]
        nn_all, vf_all = _chunk_vals(val_ser, val_arr, st, en)
        nn = nn_all[widx]
        vf = vf_all[widx]
        del nn_all, vf_all
        bad = nn & ((~np.isfinite(vf)) | (vf <= 0.0))
        bi_w = bi_c[ok_b]
        hi_w = pos_h[pos_c[ok_b]]
        sc_w = sc_t[ok_b]
        vc_w = vc_t[ok_b]
        av_w = av_i[ok_b]
        ts_w = ts_i[ok_b]
        if np.any(bad):
            for s_i in range(2):
                for v_i in range(n_v):
                    bm = bad & (sc_w == s_i) & (vc_w == v_i)
                    if np.any(bm):
                        corrupt_b[s_i, v_i, bi_w[bm]] = True
                        corrupt_h[s_i, v_i, hi_w[bm]] = True
        for s_i in range(2):
            for v_i in range(n_v):
                m = (sc_w == s_i) & (vc_w == v_i)
                if np.any(m):
                    buckets[s_i][v_i].append((bi_w[m], hi_w[m], av_w[m], ts_w[m], vf[m]))
        del sc, vc, rc, kidx, av, ts, ok_t, tidx, av_i, ts_i, sc_t, vc_t, pos, ok_p, pos_c, bi, ok_b, bi_c, widx, nn, vf, bad, bi_w, hi_w, sc_w, vc_w, av_w, ts_w
    del df, sym_codes, ven_codes, var_codes, av_arr, ts_arr, val_arr
    for s_i in range(2):
        for v_i in range(n_v):
            parts = buckets[s_i][v_i]
            buckets[s_i][v_i] = []
            if not parts:
                continue
            b_all = np.concatenate([p[0] for p in parts])
            h_all = np.concatenate([p[1] for p in parts])
            av_all = np.concatenate([p[2] for p in parts])
            ts_all = np.concatenate([p[3] for p in parts])
            v_all = np.concatenate([p[4] for p in parts])
            del parts
            ki = _dedup_2key_last(b_all, av_all, ts_all)
            b_d = b_all[ki]
            h_d = h_all[ki]
            av_d = av_all[ki]
            v_d = v_all[ki]
            del b_all, h_all, av_all, ts_all, v_all, ki
            ok_v = np.isfinite(v_d) & (v_d > 0.0)
            b_v = b_d[ok_v]
            h_v = h_d[ok_v]
            av_v = av_d[ok_v]
            v_v = v_d[ok_v]
            del b_d, h_d, av_d, v_d, ok_v
            raw_do = np.full(n_blk, np.nan, dtype=np.float64)
            raw_frz = np.zeros(n_blk, dtype=bool)
            if b_v.size > 0:
                ub, stu, cnt = np.unique(b_v, return_index=True, return_counts=True)
                for u_i in range(ub.size):
                    b_id = int(ub[u_i])
                    if corrupt_b[s_i, v_i, b_id] or cnt[u_i] < 48:
                        continue
                    s_a = stu[u_i]
                    s_b = s_a + cnt[u_i]
                    sl_v = v_v[s_a:s_b]
                    sl_av = av_v[s_a:s_b]
                    med_all = float(np.median(sl_v))
                    if _ptp(sl_v) <= 1e-12 * max(med_all, 1.0):
                        raw_frz[b_id] = True
                        continue
                    m_blk_start = sl_av <= block_start_ms[b_id] + 900000
                    m_blk_end = sl_av > block_close_ms[b_id] - 900000
                    if np.any(m_blk_start) and np.any(m_blk_end):
                        v_open = sl_v[m_blk_start][:5]
                        v_end = sl_v[m_blk_end][-5:]
                        d_val = float(np.log(np.median(v_end) / np.median(v_open)))
                        if abs(d_val) <= 1.0:
                            raw_do[b_id] = d_val
            clean_do, clean_frz = _scan_zero_run3(raw_do, raw_frz)
            do_out[s_i, v_i] = clean_do
            frz_out[s_i, v_i] = clean_frz
            ord_h = np.lexsort((av_v, h_v))
            hv_s = h_v[ord_h]
            avh_s = av_v[ord_h]
            vv_s = v_v[ord_h]
            del b_v, h_v, av_v, v_v, ord_h
            raw_h = np.full(n_h, np.nan, dtype=np.float64)
            base_h_frz = np.zeros(n_h, dtype=bool)
            if hv_s.size > 0:
                uh, sth, cnth = np.unique(hv_s, return_index=True, return_counts=True)
                for u_i in range(uh.size):
                    h_id = int(uh[u_i])
                    if corrupt_h[s_i, v_i, h_id] or cnth[u_i] < 1:
                        continue
                    sa = sth[u_i]
                    sb = sa + cnth[u_i]
                    sv = vv_s[sa:sb]
                    sav = avh_s[sa:sb]
                    hc_ms = h0_ms + (h_id + 1) * BAR_MS
                    if cnth[u_i] >= 6 and _ptp(sv) <= 1e-12 * max(float(np.median(sv)), 1.0):
                        base_h_frz[h_id] = True
                        continue
                    m15 = sav > hc_ms - 900000
                    if np.any(m15):
                        raw_h[h_id] = float(sv[m15][-1])
            del hv_s, avh_s, vv_s
            do_1h = np.full(n_h, np.nan, dtype=np.float64)
            ok_1h = np.isfinite(raw_h[:-1]) & np.isfinite(raw_h[1:]) & (~base_h_frz[:-1]) & (~base_h_frz[1:])
            if np.any(ok_1h):
                d1 = np.log(raw_h[1:][ok_1h] / raw_h[:-1][ok_1h])
                idx_1h = np.flatnonzero(ok_1h)
                good_d1 = np.isfinite(d1) & (np.abs(d1) <= 1.0)
                do_1h[idx_1h[good_d1] + 1] = d1[good_d1]
            clean_1h, frz_1h, zr_1h = _scan_zero_run3_1h(do_1h, base_h_frz)
            oi_1h_out[s_i, v_i] = clean_1h
            hr_frz_out[s_i, v_i] = frz_1h
            hr_zr_out[s_i, v_i] = zr_1h
    return do_out, frz_out, oi_1h_out, hr_frz_out, hr_zr_out


def _snap_gamma_120d(do_1h, hr_frz, hr_zr, r_1h, h_end):
    h_start = max(0, h_end - GAMMA_WIN_H + 1)
    d_sl = do_1h[h_start:h_end + 1]
    f_sl = hr_frz[h_start:h_end + 1]
    z_sl = hr_zr[h_start:h_end + 1]
    r_sl = r_1h[h_start:h_end + 1]
    r_ok = np.isfinite(r_sl)
    wd_cnt = int(np.sum((np.isfinite(d_sl) | f_sl) & r_ok))
    if wd_cnt < GAMMA_MIN_H:
        return False, False, 0.0
    stuck = z_sl.copy()
    if stuck.size > 1:
        stuck[:-1] |= z_sl[1:]
    if stuck.size > 2:
        stuck[:-2] |= z_sl[2:]
    lv_m = np.isfinite(d_sl) & (~f_sl) & (~stuck) & r_ok
    if int(np.sum(lv_m)) < GAMMA_MIN_H:
        return True, False, 0.0
    x = r_sl[lv_m]
    y = d_sl[lv_m]
    k = int(np.floor(0.75 * x.size))
    idx = np.argsort(np.abs(x), kind='mergesort')[:k]
    xc = x[idx] - np.mean(x[idx])
    yc = y[idx] - np.mean(y[idx])
    vx = float(np.dot(xc, xc))
    if vx <= 1e-10:
        return True, False, 0.0
    beta = float(np.dot(xc, yc)) / vx
    g_hat = float(np.round(np.clip(beta, -1.0, 1.0)))
    return True, True, g_hat


def _native_raw_series(t_k, v_k, b_k, n_blk, bar_close_ms, block_close_ms, block_has_close, close_bar_pos, raw_start_ms):
    raw_s = np.full(n_blk, np.nan, dtype=np.float64)
    for b in range(n_blk):
        if (not block_has_close[b]) or (block_close_ms[b] < raw_start_ms):
            continue
        bc = int(bar_close_ms[int(close_bar_pos[b])])
        k = int(np.searchsorted(t_k, bc, side='left')) - 1
        if k >= 0 and (not b_k[k]) and (bc - int(t_k[k]) <= 2 * BAR_MS) and np.isfinite(v_k[k]) and abs(v_k[k]) <= 5.0:
            raw_s[b] = float(v_k[k])
    return raw_s


def _ingest_native_funding(ctx, bar_close_ms, block_close_ms, block_has_close, close_bar_pos, raw_start_ms):
    n_blk = block_close_ms.size
    clean_out = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz_out = np.zeros((2, n_blk), dtype=bool)
    try:
        fr_df = ctx.funding_rate
    except AttributeError:
        fr_df = None
    try:
        iv_df = ctx.funding_interval_hours
    except AttributeError:
        iv_df = None
    if not (isinstance(fr_df, pd.DataFrame) and len(fr_df) > 0):
        return clean_out, frz_out
    t_ms_all = _index_to_ms(fr_df.index)
    iv_al = iv_df.reindex(fr_df.index) if isinstance(iv_df, pd.DataFrame) else None
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in fr_df.columns:
            continue
        fr_ser = fr_df[sym]
        fr_nn = fr_ser.notna().to_numpy(dtype=bool)
        if not np.any(fr_nn):
            continue
        fr_num = pd.to_numeric(fr_ser, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
        if iv_al is not None and sym in iv_al.columns:
            iv_ser = iv_al[sym]
            iv_nn = iv_ser.notna().to_numpy(dtype=bool)
            iv_num = pd.to_numeric(iv_ser, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
            iv_bad = iv_nn & ((~np.isfinite(iv_num)) | (iv_num <= 0.0))
            iv_eff = np.where(iv_nn, iv_num, 8.0)
        else:
            iv_bad = np.zeros(len(fr_ser), dtype=bool)
            iv_eff = np.full(len(fr_ser), 8.0, dtype=np.float64)
        bad = fr_nn & ((~np.isfinite(fr_num)) | iv_bad)
        iv_safe = np.where(np.isfinite(iv_eff) & (iv_eff > 0.0), iv_eff, 8.0)
        val_pct = np.where(fr_nn & (~bad), fr_num * 100.0 * (8.0 / iv_safe), np.nan)
        t_k = t_ms_all[fr_nn]
        v_k = val_pct[fr_nn]
        b_k = bad[fr_nn]
        ord_t = np.argsort(t_k, kind='mergesort')
        t_k = t_k[ord_t]
        v_k = v_k[ord_t]
        b_k = b_k[ord_t]
        if t_k.size > 1:
            keep_u = np.ones(t_k.size, dtype=bool)
            keep_u[:-1] = t_k[:-1] != t_k[1:]
            t_k = t_k[keep_u]
            v_k = v_k[keep_u]
            b_k = b_k[keep_u]
        raw_s = _native_raw_series(t_k, v_k, b_k, n_blk, bar_close_ms, block_close_ms, block_has_close, close_bar_pos, raw_start_ms)
        c_s, f_s = _scan_fund_freeze(raw_s)
        clean_out[s_i] = c_s
        frz_out[s_i] = f_s
    return clean_out, frz_out


def _ingest_m5_series(ctx, metric_name, close_df, bar_blk, block_close_ms, block_has_close, close_bar_pos, raw_start_ms, is_oi):
    n_blk = block_close_ms.size
    clean_out = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz_out = np.zeros((2, n_blk), dtype=bool)
    m_df = ctx.metric(metric_name)
    if m_df is None or len(m_df) == 0:
        return clean_out, frz_out
    al = m_df.reindex(close_df.index)
    b_ids = np.arange(n_blk, dtype=np.int64)
    b_starts = np.searchsorted(bar_blk, b_ids, side='left')
    b_ends = np.searchsorted(bar_blk, b_ids, side='right')
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in al.columns:
            continue
        ser = al[sym]
        nn = ser.notna().to_numpy(dtype=bool)
        vf = pd.to_numeric(ser, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
        if is_oi:
            bad = nn & ((~np.isfinite(vf)) | (vf < 0.0))
        else:
            bad = nn & ((~np.isfinite(vf)) | (vf < 0.0) | (vf > 1000.0))
        raw_s = np.full(n_blk, np.nan, dtype=np.float64)
        base_f = np.zeros(n_blk, dtype=bool)
        if is_oi:
            oi_cl = np.full(n_blk, np.nan, dtype=np.float64)
            min_ms = raw_start_ms - BLK_MS
            for b in range(n_blk):
                if (not block_has_close[b]) or (block_close_ms[b] < min_ms):
                    continue
                sa = int(b_starts[b])
                sb = int(b_ends[b])
                if sb <= sa or np.any(bad[sa:sb]):
                    continue
                sl = vf[sa:sb]
                sl_nn = nn[sa:sb]
                n_nn = int(np.sum(sl_nn))
                if n_nn == 0:
                    continue
                valid = np.isfinite(sl) & (sl > 0.0)
                if int(np.sum(sl_nn & (~valid))) > 0.10 * n_nn:
                    continue
                vv = sl[valid]
                if vv.size < 4:
                    continue
                if _ptp(vv) <= 1e-12 * max(float(np.median(vv)), 1.0):
                    base_f[b] = True
                    continue
                p_cl = int(close_bar_pos[b])
                if p_cl >= 0 and np.isfinite(vf[p_cl]) and vf[p_cl] > 0.0:
                    oi_cl[b] = float(vf[p_cl])
            for b in range(1, n_blk):
                if (not block_has_close[b]) or (block_close_ms[b] < raw_start_ms) or base_f[b]:
                    continue
                if block_has_close[b - 1] and (not base_f[b - 1]) and np.isfinite(oi_cl[b]) and np.isfinite(oi_cl[b - 1]):
                    d_val = float(np.log(oi_cl[b] / oi_cl[b - 1]))
                    if abs(d_val) <= 1.0:
                        raw_s[b] = d_val
            c_s, f_s = _scan_zero_run3(raw_s, base_f)
            clean_out[s_i] = c_s
            frz_out[s_i] = f_s
        else:
            for b in range(n_blk):
                if (not block_has_close[b]) or (block_close_ms[b] < raw_start_ms):
                    continue
                sa = int(b_starts[b])
                sb = int(b_ends[b])
                if sb <= sa or np.any(bad[sa:sb]):
                    continue
                sl = vf[sa:sb]
                sl_nn = nn[sa:sb]
                n_nn = int(np.sum(sl_nn))
                if n_nn == 0:
                    continue
                valid = np.isfinite(sl) & (sl > 0.0)
                if int(np.sum(sl_nn & (~valid))) > 0.10 * n_nn:
                    continue
                vv = sl[valid]
                if vv.size < 4:
                    continue
                if _ptp(vv) <= 1e-12 * max(float(np.median(vv)), 1.0):
                    base_f[b] = True
                    continue
                raw_s[b] = float(np.median(-100.0 * vv / (1.0 + vv)))
            frz = base_f.copy()
            for b in range(3, n_blk):
                sl = raw_s[b - 3:b + 1]
                if np.all(np.isfinite(sl)) and _ptp(sl) <= 1e-12:
                    frz[b] = True
            cl = raw_s.copy()
            cl[frz] = np.nan
            clean_out[s_i] = cl
            frz_out[s_i] = frz
    return clean_out, frz_out


def _orth_2var_post_ema(y_arr, r_arr, cm_m, demean_y=True):
    if not np.any(cm_m):
        return y_arr
    sc_r = _winsor_scale(r_arr[cm_m], 0.002, physical_zero=True)
    x1 = np.tanh(r_arr / (2.0 * sc_r))
    x2 = np.abs(x1)
    mx1 = float(np.mean(x1[cm_m]))
    mx2 = float(np.mean(x2[cm_m]))
    my = float(np.mean(y_arr[cm_m]))
    xm = np.column_stack((x1[cm_m] - mx1, x2[cm_m] - mx2))
    xtx = xm.T @ xm + 1e-8 * np.eye(2)
    coef = np.clip(np.linalg.solve(xtx, xm.T @ (y_arr[cm_m] - my)), -2.0, 2.0)
    adj = coef[0] * (x1 - mx1) + coef[1] * (x2 - mx2)
    return (y_arr - my - adj) if demean_y else (y_arr - adj)


def _venue_subsets(venues, min_v, req_coin):
    n = len(venues)
    subs = []
    for k in range(n, min_v - 1, -1):
        if k == 3 and n == 3:
            cands = [(0, 1, 2)]
        elif k == 2 and n == 3:
            cands = [(0, 1), (0, 2), (1, 2)]
        elif k == 2 and n == 2:
            cands = [(0, 1)]
        elif k == 1:
            cands = [(i,) for i in range(n)]
        else:
            cands = []
        for sub in cands:
            if req_coin and (not any(venues[i] in COIN_SET for i in sub)):
                continue
            subs.append(sub)
    return subs


def _eval_prod_bar(cfg, s_i, eval_b, mean_idx, f_clean, f_frz, do_clean, do_frz, oi_1h, hr_frz, hr_zr, r_8h, r_1h, close_h_idx):
    h_f = cfg['h_f']
    h_oi_s = cfg['h_oi_s']
    ext_lag = max(3 * h_f, 3 * h_oi_s + 2)
    w0 = eval_b - W90 + 1
    we0 = w0 - ext_lag
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return {'sig_valid': False, 'flat_db': False, 'f_ok': False, 'f_flat': False, 'oi_ok': False, 'oi_flat': False}
    venues = cfg['venues']
    subs = _venue_subsets(venues, cfg['min_v'], cfg['req_coin'])
    sl_ext = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    loc_w0 = w0 - we0
    loc_mean = max(0, mean_idx - we0)
    r_ext = r_8h[s_i, sl_ext]
    r_ok_ext = np.isfinite(r_ext)
    need_oi = cfg['gate'] != 'fund_only'
    need_prior_f = bool(cfg.get('prior_align', True)) and need_oi
    use_orth = bool(cfg.get('orth', False))
    exec_vi = venues.index('binance_perp_stable') if 'binance_perp_stable' in venues else -1

    h_end = int(close_h_idx[eval_b])
    g_wd = [True] * len(venues)
    g_lv = [True] * len(venues)
    g_val = [0.0] * len(venues)
    if need_oi and cfg['oi_snap']:
        for v_i in range(len(venues)):
            g_wd[v_i], g_lv[v_i], g_val[v_i] = _snap_gamma_120d(oi_1h[s_i, v_i], hr_frz[s_i, v_i], hr_zr[s_i, v_i], r_1h[s_i], h_end)

    wd_q = None
    f_wd_any = False
    oi_wd_any = False
    for sub in subs:
        m_f_hd = r_ok_ext.copy() if use_orth else np.ones(n_ext, dtype=bool)
        m_oi_hd = r_ok_ext.copy() if (cfg['oi_snap'] or use_orth) else np.ones(n_ext, dtype=bool)
        ok_g = True
        for v_i in sub:
            m_f_hd &= (np.isfinite(f_clean[s_i, v_i, sl_ext]) | f_frz[s_i, v_i, sl_ext])
            if need_oi:
                m_oi_hd &= (np.isfinite(do_clean[s_i, v_i, sl_ext]) | do_frz[s_i, v_i, sl_ext])
                ok_g = ok_g and g_wd[v_i]
        rf = _ema_reach(m_f_hd, h_f, loc_mean, 0)
        if rf[-1] and int(np.sum(m_f_hd[loc_w0:])) >= MIN_W90 and int(np.sum(rf[loc_w0:])) >= MIN_W90:
            f_wd_any = True
        if need_oi and ok_g:
            ro = _ema_reach(m_oi_hd, h_oi_s, loc_mean, 0) & _ema_reach(m_oi_hd, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_oi_hd, loc_mean)
            if ro[-1] and int(np.sum(m_oi_hd[loc_w0:])) >= MIN_W90 and int(np.sum(ro[loc_w0:])) >= MIN_W90:
                oi_wd_any = True
        cm_hd = (m_f_hd & m_oi_hd) if need_oi else m_f_hd
        if need_oi and (not ok_g):
            continue
        r_f_j = _ema_reach(cm_hd, h_f, loc_mean, 0)
        if need_oi:
            r_all = r_f_j & _ema_reach(cm_hd, h_oi_s, loc_mean, 0) & _ema_reach(cm_hd, h_oi_s, loc_mean, 2) & _curr_16h_reach(cm_hd, loc_mean)
        else:
            r_all = r_f_j
        if r_all[-1] and int(np.sum(cm_hd[loc_w0:])) >= MIN_W90 and int(np.sum(r_all[loc_w0:])) >= MIN_W90:
            wd_q = sub
            break

    def _single_f():
        for sub in subs:
            m_lv = r_ok_ext.copy() if use_orth else np.ones(n_ext, dtype=bool)
            for v_i in sub:
                m_lv &= np.isfinite(f_clean[s_i, v_i, sl_ext]) & (~f_frz[s_i, v_i, sl_ext])
            r_lv = _ema_reach(m_lv, h_f, loc_mean, 0)
            if (not r_lv[-1]) or int(np.sum(m_lv[loc_w0:])) < MIN_W90 or int(np.sum(r_lv[loc_w0:])) < MIN_W90:
                continue
            cm_r = np.zeros(n_ext, dtype=bool)
            cm_r[loc_w0:] = m_lv[loc_w0:]
            u_list = []
            for v_i in sub:
                fv = f_clean[s_i, v_i, sl_ext]
                med_v = STAT_BASE if cfg['f_anchor'] == 'stat001' else float(np.median(fv[cm_r]))
                sc_v = _winsor_scale(fv[cm_r] - med_v, FLOOR_F, physical_zero=(cfg['f_anchor'] == 'stat001'))
                u_list.append(3.0 * np.tanh((fv - med_v) / (3.0 * sc_v)))
            u_bar = np.mean(np.stack(u_list, axis=0), axis=0)
            u_bar[~m_lv] = np.nan
            if float(np.std(u_bar[cm_r], ddof=1)) <= 1e-9:
                continue
            mf = _ema_clip_free(u_bar, h_f, loc_mean, 0)
            cm_m = np.zeros(n_ext, dtype=bool)
            cm_m[loc_w0:] = np.isfinite(mf[loc_w0:])
            if use_orth:
                mr_f = _ema_clip_free(np.where(m_lv, r_ext, np.nan), h_f, loc_mean, 0)
                cm_m &= np.isfinite(mr_f)
                if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
                    continue
                mf = _orth_2var_post_ema(mf, mr_f, cm_m, demean_y=True)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
                continue
            zf = float(mf[-1]) / max(float(np.sqrt(np.mean(mf[cm_m] ** 2))), FLOOR_RMS_F)
            return True, False, zf
        return False, f_wd_any, np.nan

    def _single_oi():
        if not need_oi:
            return True, False, 0.0, 0.0, 0.0
        for sub in subs:
            if not all(g_lv[v_i] for v_i in sub):
                continue
            m_lv = r_ok_ext.copy() if (cfg['oi_snap'] or use_orth) else np.ones(n_ext, dtype=bool)
            for v_i in sub:
                m_lv &= np.isfinite(do_clean[s_i, v_i, sl_ext]) & (~do_frz[s_i, v_i, sl_ext])
            r_all = _ema_reach(m_lv, h_oi_s, loc_mean, 0) & _ema_reach(m_lv, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_lv, loc_mean)
            if (not r_all[-1]) or int(np.sum(m_lv[loc_w0:])) < MIN_W90 or int(np.sum(r_all[loc_w0:])) < MIN_W90:
                continue
            cm_r = np.zeros(n_ext, dtype=bool)
            cm_r[loc_w0:] = m_lv[loc_w0:]
            u_list = []
            bad_v = False
            for v_i in sub:
                dc = do_clean[s_i, v_i, sl_ext] - (g_val[v_i] * r_ext if cfg['oi_snap'] else 0.0)
                if float(np.std(dc[cm_r], ddof=1)) <= 1e-9:
                    bad_v = True
                    break
                sc_v = _winsor_scale(dc[cm_r], FLOOR_OI, physical_zero=True)
                u_list.append(3.0 * np.tanh(dc / (3.0 * sc_v)))
            if bad_v:
                continue
            u_bar = np.mean(np.stack(u_list, axis=0), axis=0)
            u_bar[~m_lv] = np.nan
            mn = _ema_clip_free(u_bar, h_oi_s, loc_mean, 0)
            mc = _curr_16h(u_bar, loc_mean)
            cm_m = np.zeros(n_ext, dtype=bool)
            cm_m[loc_w0:] = np.isfinite(mn[loc_w0:]) & np.isfinite(mc[loc_w0:])
            if use_orth:
                mr_n = _ema_clip_free(np.where(m_lv, r_ext, np.nan), h_oi_s, loc_mean, 0)
                mr_c = _curr_16h(np.where(m_lv, r_ext, np.nan), loc_mean)
                cm_m &= np.isfinite(mr_n) & np.isfinite(mr_c)
                if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
                    continue
                mn = _orth_2var_post_ema(mn, mr_n, cm_m, demean_y=False)
                mc = _orth_2var_post_ema(mc, mr_c, cm_m, demean_y=False)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
                continue
            zn = float(mn[-1]) / max(float(np.sqrt(np.mean(mn[cm_m] ** 2))), FLOOR_RMS_OI_S)
            zc = float(mc[-1]) / max(float(np.sqrt(np.mean(mc[cm_m] ** 2))), FLOOR_RMS_OI_F)
            return True, False, zn, zc, float(mc[-1])
        return False, oi_wd_any, np.nan, np.nan, np.nan

    if wd_q is None:
        f_ok, f_fl, zf_e = _single_f()
        oi_ok, oi_fl, zn_e, zc_e, mc_e = _single_oi()
        return {'sig_valid': False, 'flat_db': False, 'f_ok': f_ok, 'f_flat': f_fl, 'oi_ok': oi_ok, 'oi_flat': oi_fl, 'z_f': zf_e, 'z_oi_now': zn_e, 'z_oi_curr': zc_e, 'm_oi_curr': mc_e}

    for sub in subs:
        if need_oi and (not all(g_lv[v_i] for v_i in sub)):
            continue
        m_lv = r_ok_ext.copy() if ((need_oi and cfg['oi_snap']) or use_orth) else np.ones(n_ext, dtype=bool)
        for v_i in sub:
            m_lv &= np.isfinite(f_clean[s_i, v_i, sl_ext]) & (~f_frz[s_i, v_i, sl_ext])
            if need_oi:
                m_lv &= np.isfinite(do_clean[s_i, v_i, sl_ext]) & (~do_frz[s_i, v_i, sl_ext])
        r_f = _ema_reach(m_lv, h_f, loc_mean, 0)
        if need_oi:
            r_all = r_f & _ema_reach(m_lv, h_oi_s, loc_mean, 0) & _ema_reach(m_lv, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_lv, loc_mean)
        else:
            r_all = r_f
        if (not r_all[-1]) or int(np.sum(m_lv[loc_w0:])) < MIN_W90 or int(np.sum(r_all[loc_w0:])) < MIN_W90:
            continue
        cm_r = np.zeros(n_ext, dtype=bool)
        cm_r[loc_w0:] = m_lv[loc_w0:]
        uf_list = []
        uo_list = []
        bad_v = False
        for v_i in sub:
            fv = f_clean[s_i, v_i, sl_ext]
            med_v = STAT_BASE if cfg['f_anchor'] == 'stat001' else float(np.median(fv[cm_r]))
            sc_f = _winsor_scale(fv[cm_r] - med_v, FLOOR_F, physical_zero=(cfg['f_anchor'] == 'stat001'))
            uf_list.append(3.0 * np.tanh((fv - med_v) / (3.0 * sc_f)))
            if need_oi:
                dc = do_clean[s_i, v_i, sl_ext] - (g_val[v_i] * r_ext if cfg['oi_snap'] else 0.0)
                if float(np.std(dc[cm_r], ddof=1)) <= 1e-9:
                    bad_v = True
                    break
                sc_o = _winsor_scale(dc[cm_r], FLOOR_OI, physical_zero=True)
                uo_list.append(3.0 * np.tanh(dc / (3.0 * sc_o)))
        if bad_v:
            continue
        uf_bar = np.mean(np.stack(uf_list, axis=0), axis=0)
        uf_bar[~m_lv] = np.nan
        if float(np.std(uf_bar[cm_r], ddof=1)) <= 1e-9:
            continue
        mf = _ema_clip_free(uf_bar, h_f, loc_mean, 0)
        mf_p = _ema_clip_free(uf_bar, h_oi_s, loc_mean, 2) if need_prior_f else None
        if need_oi:
            uo_bar = np.mean(np.stack(uo_list, axis=0), axis=0)
            uo_bar[~m_lv] = np.nan
            mn = _ema_clip_free(uo_bar, h_oi_s, loc_mean, 0)
            mp = _ema_clip_free(uo_bar, h_oi_s, loc_mean, 2)
            mc = _curr_16h(uo_bar, loc_mean)
            cm_m = np.zeros(n_ext, dtype=bool)
            cm_m[loc_w0:] = np.isfinite(mf[loc_w0:]) & np.isfinite(mn[loc_w0:]) & np.isfinite(mp[loc_w0:]) & np.isfinite(mc[loc_w0:])
            if need_prior_f:
                cm_m[loc_w0:] &= np.isfinite(mf_p[loc_w0:])
        else:
            mn = np.zeros_like(mf)
            mp = np.zeros_like(mf)
            mc = np.zeros_like(mf)
            cm_m = np.zeros(n_ext, dtype=bool)
            cm_m[loc_w0:] = np.isfinite(mf[loc_w0:])
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
            continue
        if use_orth:
            mr_f = _ema_clip_free(np.where(m_lv, r_ext, np.nan), h_f, loc_mean, 0)
            cm_m &= np.isfinite(mr_f)
            mr_n = None
            mr_p = None
            mr_c = None
            if need_oi:
                mr_n = _ema_clip_free(np.where(m_lv, r_ext, np.nan), h_oi_s, loc_mean, 0)
                mr_p = _ema_clip_free(np.where(m_lv, r_ext, np.nan), h_oi_s, loc_mean, 2)
                mr_c = _curr_16h(np.where(m_lv, r_ext, np.nan), loc_mean)
                cm_m &= np.isfinite(mr_n) & np.isfinite(mr_p) & np.isfinite(mr_c)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
                continue
            mf = _orth_2var_post_ema(mf, mr_f, cm_m, demean_y=True)
            if need_prior_f:
                mf_p = _orth_2var_post_ema(mf_p, mr_p, cm_m, demean_y=True)
            if need_oi:
                mn = _orth_2var_post_ema(mn, mr_n, cm_m, demean_y=False)
                mp = _orth_2var_post_ema(mp, mr_p, cm_m, demean_y=False)
                mc = _orth_2var_post_ema(mc, mr_c, cm_m, demean_y=False)
        if float(np.std(mf[cm_m], ddof=1)) <= 1e-6:
            continue
        z_f = float(mf[-1]) / max(float(np.sqrt(np.mean(mf[cm_m] ** 2))), FLOOR_RMS_F)
        z_f_prior = (float(mf_p[-1]) / max(float(np.sqrt(np.mean(mf_p[cm_m] ** 2))), FLOOR_RMS_F)) if need_prior_f else 0.0
        f_pool_curr = float(np.mean([f_clean[s_i, v_i, eval_b] for v_i in sub]))
        f_exec_curr = float(f_clean[s_i, exec_vi, eval_b]) if (exec_vi >= 0 and exec_vi in sub) else np.nan
        if need_oi:
            z_oi_now = float(mn[-1]) / max(float(np.sqrt(np.mean(mn[cm_m] ** 2))), FLOOR_RMS_OI_S)
            z_oi_prior = float(mp[-1]) / max(float(np.sqrt(np.mean(mp[cm_m] ** 2))), FLOOR_RMS_OI_S)
            z_oi_curr = float(mc[-1]) / max(float(np.sqrt(np.mean(mc[cm_m] ** 2))), FLOOR_RMS_OI_F)
            mp_val = float(mp[-1])
            mc_val = float(mc[-1])
        else:
            z_oi_now = 0.0
            z_oi_prior = 0.0
            z_oi_curr = 0.0
            mp_val = 0.0
            mc_val = 0.0
        return {
            'sig_valid': True, 'flat_db': False, 'f_ok': True, 'f_flat': False, 'oi_ok': True, 'oi_flat': False,
            'z_f': z_f, 'z_f_prior': z_f_prior, 'f_pool_curr': f_pool_curr, 'f_exec_curr': f_exec_curr,
            'z_oi_now': z_oi_now, 'z_oi_prior': z_oi_prior, 'z_oi_curr': z_oi_curr, 'm_oi_prior': mp_val, 'm_oi_curr': mc_val,
        }
    return {'sig_valid': True, 'flat_db': True, 'f_ok': False, 'f_flat': True, 'oi_ok': False, 'oi_flat': True}


def _eval_control_bar(cfg, s_i, eval_b, mean_idx, f_nat, f_nat_frz, oi_m5, oi_m5_frz, g_m5, g_m5_frz, r_8h, rv_blk, rv_frz):
    mode = cfg['mode']
    h_f = cfg['h_f']
    h_oi_s = cfg.get('h_oi_s', 12)
    if mode == 'kl_rvol':
        w0 = eval_b - W180 + 1
        we0 = w0 - 3 * h_f
        if eval_b < 0 or w0 < 0 or we0 < 0:
            return {'sig_valid': False, 'flat_db': False}
        sl = slice(we0, eval_b + 1)
        loc_w0 = w0 - we0
        loc_mean = 0
        r_e = r_8h[s_i, sl]
        rv_e = rv_blk[s_i, sl]
        frz_e = rv_frz[s_i, sl]
        m_hd = np.isfinite(r_e) & (np.isfinite(rv_e) | frz_e)
        if (not _ema_reach(m_hd, h_f, loc_mean, 0)[-1]) or int(np.sum(m_hd[loc_w0:])) < MIN_W180:
            return {'sig_valid': False, 'flat_db': False}
        m_lv = np.isfinite(r_e) & np.isfinite(rv_e) & (~frz_e)
        if (not _ema_reach(m_lv, h_f, loc_mean, 0)[-1]) or int(np.sum(m_lv[loc_w0:])) < MIN_W180:
            return {'sig_valid': True, 'flat_db': True}
        cm = np.zeros(eval_b - we0 + 1, dtype=bool)
        cm[loc_w0:] = m_lv[loc_w0:]
        sc_r = _winsor_scale(r_e[cm], 0.002, physical_zero=True)
        med_v = float(np.median(rv_e[cm]))
        sc_v = _winsor_scale(rv_e[cm] - med_v, 0.02, physical_zero=False)
        z_rv = np.clip((rv_e - med_v) / sc_v, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
        q = np.where(m_lv, np.tanh(r_e / (2.0 * sc_r)) * w_rv, np.nan)
        mq = _ema_clip_free(q, h_f, loc_mean, 0)
        cm_m = np.zeros(eval_b - we0 + 1, dtype=bool)
        cm_m[loc_w0:] = np.isfinite(mq[loc_w0:])
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W180:
            return {'sig_valid': True, 'flat_db': True}
        z = float(mq[-1]) / max(float(np.sqrt(np.mean(mq[cm_m] ** 2))), 0.04)
        return {'sig_valid': True, 'flat_db': False, 'z': z}

    ext_lag = max(3 * h_f, 3 * h_oi_s + 2) if mode in ('native_twin', 'kl_stall') else 3 * h_f
    w0 = eval_b - W90 + 1
    we0 = w0 - ext_lag
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return {'sig_valid': False, 'flat_db': False, 'f_ok': False, 'f_flat': False, 'oi_ok': False, 'oi_flat': False}
    sl = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    loc_w0 = w0 - we0
    loc_mean = 0 if mode in ('kl_ret', 'kl_stall') else max(0, mean_idx - we0)
    if mode in ('kl_ret', 'm5_global'):
        raw = r_8h[s_i, sl] if mode == 'kl_ret' else g_m5[s_i, sl]
        frz = np.zeros(n_ext, dtype=bool) if mode == 'kl_ret' else g_m5_frz[s_i, sl]
        m_hd = np.isfinite(raw) | frz
        if (not _ema_reach(m_hd, h_f, loc_mean, 0)[-1]) or int(np.sum(m_hd[loc_w0:])) < MIN_W90:
            return {'sig_valid': False, 'flat_db': False}
        m_lv = np.isfinite(raw) & (~frz)
        if (not _ema_reach(m_lv, h_f, loc_mean, 0)[-1]) or int(np.sum(m_lv[loc_w0:])) < MIN_W90:
            return {'sig_valid': True, 'flat_db': True}
        cm = np.zeros(n_ext, dtype=bool)
        cm[loc_w0:] = m_lv[loc_w0:]
        if float(np.std(raw[cm], ddof=1)) <= 1e-9:
            return {'sig_valid': True, 'flat_db': True}
        pz = mode == 'kl_ret'
        med = 0.0 if pz else float(np.median(raw[cm]))
        sc = _winsor_scale(raw[cm] - med, 0.002 if pz else 0.25, physical_zero=pz)
        u = np.where(m_lv, 3.0 * np.tanh((raw - med) / (3.0 * sc)), np.nan)
        mu = _ema_clip_free(u, h_f, loc_mean, 0)
        cm_m = np.zeros(n_ext, dtype=bool)
        cm_m[loc_w0:] = np.isfinite(mu[loc_w0:])
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
            return {'sig_valid': True, 'flat_db': True}
        z = float(mu[-1]) / max(float(np.sqrt(np.mean(mu[cm_m] ** 2))), 0.05 if pz else 0.25)
        return {'sig_valid': True, 'flat_db': False, 'z': z}

    if mode == 'native_twin':
        f_s = f_nat[s_i, sl]
        f_fz = f_nat_frz[s_i, sl]
        o_s = oi_m5[s_i, sl]
        o_fz = oi_m5_frz[s_i, sl]
        f_pz = False
        f_flr = FLOOR_F
        f_rms = FLOOR_RMS_F
    else:
        abs_w = np.abs(r_8h[s_i, w0:eval_b + 1])
        if not np.any(np.isfinite(abs_w)):
            return {'sig_valid': False, 'flat_db': False, 'f_ok': False, 'f_flat': False, 'oi_ok': False, 'oi_flat': False}
        f_s = r_8h[s_i, sl]
        f_fz = np.zeros(n_ext, dtype=bool)
        o_s = np.abs(r_8h[s_i, sl]) - float(np.nanmedian(abs_w))
        o_fz = np.zeros(n_ext, dtype=bool)
        f_pz = True
        f_flr = 0.002
        f_rms = 0.05

    m_f_hd = np.isfinite(f_s) | f_fz
    m_o_hd = np.isfinite(o_s) | o_fz
    r_f_hd = _ema_reach(m_f_hd, h_f, loc_mean, 0)
    r_o_hd = _ema_reach(m_o_hd, h_oi_s, loc_mean, 0) & _ema_reach(m_o_hd, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_o_hd, loc_mean)
    f_wd_ok = bool(r_f_hd[-1] and int(np.sum(m_f_hd[loc_w0:])) >= MIN_W90 and int(np.sum(r_f_hd[loc_w0:])) >= MIN_W90)
    o_wd_ok = bool(r_o_hd[-1] and int(np.sum(m_o_hd[loc_w0:])) >= MIN_W90 and int(np.sum(r_o_hd[loc_w0:])) >= MIN_W90)
    m_hd = m_f_hd & m_o_hd
    r_hd = _ema_reach(m_hd, h_f, loc_mean, 0) & _ema_reach(m_hd, h_oi_s, loc_mean, 0) & _ema_reach(m_hd, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_hd, loc_mean)
    if (not r_hd[-1]) or int(np.sum(m_hd[loc_w0:])) < MIN_W90 or int(np.sum(r_hd[loc_w0:])) < MIN_W90:
        f_ok = False
        f_fl = f_wd_ok
        zf_e = np.nan
        m_f_lv = np.isfinite(f_s) & (~f_fz)
        rf_lv = _ema_reach(m_f_lv, h_f, loc_mean, 0)
        if rf_lv[-1] and int(np.sum(m_f_lv[loc_w0:])) >= MIN_W90 and int(np.sum(rf_lv[loc_w0:])) >= MIN_W90:
            cm_f = np.zeros(n_ext, dtype=bool)
            cm_f[loc_w0:] = m_f_lv[loc_w0:]
            if float(np.std(f_s[cm_f], ddof=1)) > 1e-9:
                med_f = 0.0 if f_pz else float(np.median(f_s[cm_f]))
                sc_f = _winsor_scale(f_s[cm_f] - med_f, f_flr, physical_zero=f_pz)
                uf = np.where(m_f_lv, 3.0 * np.tanh((f_s - med_f) / (3.0 * sc_f)), np.nan)
                mf = _ema_clip_free(uf, h_f, loc_mean, 0)
                cm_mf = np.zeros(n_ext, dtype=bool)
                cm_mf[loc_w0:] = np.isfinite(mf[loc_w0:])
                if cm_mf[-1] and int(np.sum(cm_mf)) >= MIN_W90:
                    f_ok = True
                    f_fl = False
                    zf_e = float(mf[-1]) / max(float(np.sqrt(np.mean(mf[cm_mf] ** 2))), f_rms)
        o_ok = False
        o_fl = o_wd_ok
        zn_e = np.nan
        zc_e = np.nan
        mc_e = np.nan
        m_o_lv = np.isfinite(o_s) & (~o_fz)
        ro_lv = _ema_reach(m_o_lv, h_oi_s, loc_mean, 0) & _ema_reach(m_o_lv, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_o_lv, loc_mean)
        if ro_lv[-1] and int(np.sum(m_o_lv[loc_w0:])) >= MIN_W90 and int(np.sum(ro_lv[loc_w0:])) >= MIN_W90:
            cm_o = np.zeros(n_ext, dtype=bool)
            cm_o[loc_w0:] = m_o_lv[loc_w0:]
            if float(np.std(o_s[cm_o], ddof=1)) > 1e-9:
                sc_o = _winsor_scale(o_s[cm_o], FLOOR_OI, physical_zero=True)
                uo = np.where(m_o_lv, 3.0 * np.tanh(o_s / (3.0 * sc_o)), np.nan)
                mn = _ema_clip_free(uo, h_oi_s, loc_mean, 0)
                mc = _curr_16h(uo, loc_mean)
                cm_mo = np.zeros(n_ext, dtype=bool)
                cm_mo[loc_w0:] = np.isfinite(mn[loc_w0:]) & np.isfinite(mc[loc_w0:])
                if cm_mo[-1] and int(np.sum(cm_mo)) >= MIN_W90:
                    o_ok = True
                    o_fl = False
                    zn_e = float(mn[-1]) / max(float(np.sqrt(np.mean(mn[cm_mo] ** 2))), FLOOR_RMS_OI_S)
                    zc_e = float(mc[-1]) / max(float(np.sqrt(np.mean(mc[cm_mo] ** 2))), FLOOR_RMS_OI_F)
                    mc_e = float(mc[-1])
        return {'sig_valid': False, 'flat_db': False, 'f_ok': f_ok, 'f_flat': f_fl, 'oi_ok': o_ok, 'oi_flat': o_fl, 'z_f': zf_e, 'z_oi_now': zn_e, 'z_oi_curr': zc_e, 'm_oi_curr': mc_e}

    m_lv = np.isfinite(f_s) & (~f_fz) & np.isfinite(o_s) & (~o_fz)
    r_lv = _ema_reach(m_lv, h_f, loc_mean, 0) & _ema_reach(m_lv, h_oi_s, loc_mean, 0) & _ema_reach(m_lv, h_oi_s, loc_mean, 2) & _curr_16h_reach(m_lv, loc_mean)
    if (not r_lv[-1]) or int(np.sum(m_lv[loc_w0:])) < MIN_W90 or int(np.sum(r_lv[loc_w0:])) < MIN_W90:
        return {'sig_valid': True, 'flat_db': True, 'f_ok': False, 'f_flat': True, 'oi_ok': False, 'oi_flat': True}
    cm = np.zeros(n_ext, dtype=bool)
    cm[loc_w0:] = m_lv[loc_w0:]
    if float(np.std(f_s[cm], ddof=1)) <= 1e-9 or float(np.std(o_s[cm], ddof=1)) <= 1e-9:
        return {'sig_valid': True, 'flat_db': True, 'f_ok': False, 'f_flat': True, 'oi_ok': False, 'oi_flat': True}
    med_f = 0.0 if f_pz else float(np.median(f_s[cm]))
    sc_f = _winsor_scale(f_s[cm] - med_f, f_flr, physical_zero=f_pz)
    sc_o = _winsor_scale(o_s[cm], FLOOR_OI, physical_zero=True)
    uf = np.where(m_lv, 3.0 * np.tanh((f_s - med_f) / (3.0 * sc_f)), np.nan)
    uo = np.where(m_lv, 3.0 * np.tanh(o_s / (3.0 * sc_o)), np.nan)
    mf = _ema_clip_free(uf, h_f, loc_mean, 0)
    mf_p = _ema_clip_free(uf, h_oi_s, loc_mean, 2)
    mn = _ema_clip_free(uo, h_oi_s, loc_mean, 0)
    mp = _ema_clip_free(uo, h_oi_s, loc_mean, 2)
    mc = _curr_16h(uo, loc_mean)
    cm_m = np.zeros(n_ext, dtype=bool)
    cm_m[loc_w0:] = np.isfinite(mf[loc_w0:]) & np.isfinite(mf_p[loc_w0:]) & np.isfinite(mn[loc_w0:]) & np.isfinite(mp[loc_w0:]) & np.isfinite(mc[loc_w0:])
    if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
        return {'sig_valid': True, 'flat_db': True, 'f_ok': False, 'f_flat': True, 'oi_ok': False, 'oi_flat': True}
    z_f = float(mf[-1]) / max(float(np.sqrt(np.mean(mf[cm_m] ** 2))), f_rms)
    z_fp = float(mf_p[-1]) / max(float(np.sqrt(np.mean(mf_p[cm_m] ** 2))), f_rms)
    z_n = float(mn[-1]) / max(float(np.sqrt(np.mean(mn[cm_m] ** 2))), FLOOR_RMS_OI_S)
    z_p = float(mp[-1]) / max(float(np.sqrt(np.mean(mp[cm_m] ** 2))), FLOOR_RMS_OI_S)
    z_c = float(mc[-1]) / max(float(np.sqrt(np.mean(mc[cm_m] ** 2))), FLOOR_RMS_OI_F)
    f_curr = float(f_s[-1]) if mode == 'native_twin' else 0.0
    return {
        'sig_valid': True, 'flat_db': False, 'f_ok': True, 'f_flat': False, 'oi_ok': True, 'oi_flat': False,
        'z_f': z_f, 'z_f_prior': z_fp, 'f_pool_curr': f_curr, 'f_exec_curr': f_curr if mode == 'native_twin' else np.nan,
        'z_oi_now': z_n, 'z_oi_prior': z_p, 'z_oi_curr': z_c, 'm_oi_prior': float(mp[-1]), 'm_oi_curr': float(mc[-1]),
    }


def target_weights(ctx, params=None):
    close_df = ctx.close
    out_cols = [c for c in SYMBOLS if c in tuple(ctx.symbols)]
    if close_df is None or len(close_df) == 0:
        idx = close_df.index if close_df is not None else pd.Index([], dtype=np.int64)
        return pd.DataFrame(0.0, index=idx, columns=out_cols, dtype=np.float64)
    profiles = _profiles()
    prof = 'p01' if (params is None or params.get('profile') is None) else str(params['profile'])
    if prof not in profiles:
        raise ValueError('Unknown profile: ' + prof)
    cfg = profiles[prof]
    shift_ms = int(cfg['shift_h']) * BAR_MS
    delay_b = int(cfg['delay_b'])
    bar_start_ms = _index_to_ms(close_df.index)
    n_bars = bar_start_ms.size
    if n_bars > 1 and np.any(bar_start_ms[1:] <= bar_start_ms[:-1]):
        raise ValueError('close_df index must be strictly increasing')
    bar_close_ms = bar_start_ms + BAR_MS
    h0_ms, n_h, pos_h, dense = _build_dense_1h(close_df, bar_start_ms)

    cid_bars = (bar_close_ms - shift_ms - 1) // BLK_MS + 1
    cid0 = int(cid_bars[0])
    cid1 = int(cid_bars[-1])
    n_blk = cid1 - cid0 + 1
    bar_blk = (cid_bars - cid0).astype(np.int64)
    block_close_ms = (np.arange(cid0, cid1 + 1, dtype=np.int64) * BLK_MS) + shift_ms
    block_start_ms = block_close_ms - BLK_MS
    block_has_close = np.zeros(n_blk, dtype=bool)
    close_bar_pos = np.full(n_blk, -1, dtype=np.int64)
    close_h_idx = np.full(n_blk, -1, dtype=np.int64)
    is_blk_close = np.zeros(n_bars, dtype=bool)
    for t in range(n_bars):
        b = int(bar_blk[t])
        if int(bar_close_ms[t]) == int(block_close_ms[b]):
            block_has_close[b] = True
            close_bar_pos[b] = t
            close_h_idx[b] = int(pos_h[t])
            is_blk_close[t] = True

    raw_start_ms = BASE_RAW_MS + shift_ms
    mean_start_ms = raw_start_ms + 47 * BLK_MS
    active_start_ms = BASE_ACTIVE_MS + shift_ms
    mean_idx = int(np.searchsorted(block_close_ms, mean_start_ms, side='left'))

    r_8h = np.full((2, n_blk), np.nan, dtype=np.float64)
    r_1h_mat = np.stack([dense[s]['r_1h'] for s in SYMBOLS], axis=0)
    rv_blk = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blk), dtype=bool)
    for s_i, sym in enumerate(SYMBOLS):
        px_h = dense[sym]['px_h']
        rv24 = dense[sym]['rv24']
        rvf = dense[sym]['rv24_frz']
        for b in range(n_blk):
            if not block_has_close[b]:
                continue
            hi = int(close_h_idx[b])
            rv_blk[s_i, b] = rv24[hi]
            rv_frz[s_i, b] = rvf[hi]
            if b > 0 and block_has_close[b - 1]:
                h_prev = int(close_h_idx[b - 1])
                p0 = px_h[h_prev]
                p1 = px_h[hi]
                if np.isfinite(p0) and np.isfinite(p1) and p0 > 0.0 and p1 > 0.0:
                    lr = float(np.log(p1 / p0))
                    if abs(lr) <= 1.0:
                        r_8h[s_i, b] = lr

    f_clean = None
    f_frz = None
    do_clean = None
    do_frz = None
    oi_1h = None
    hr_frz = None
    hr_zr = None
    f_nat = None
    f_nat_frz = None
    oi_m5 = None
    oi_m5_frz = None
    g_m5 = None
    g_m5_frz = None
    if cfg['mode'] == 'prod':
        f_clean, f_frz = _ingest_hb_funding(ctx, cfg['venues'], bar_close_ms, bar_blk, block_close_ms, block_has_close, raw_start_ms, shift_ms, cfg['use_settled'])
        if cfg['gate'] != 'fund_only':
            do_clean, do_frz, oi_1h, hr_frz, hr_zr = _ingest_hb_oi(ctx, cfg['venues'], bar_close_ms, bar_blk, block_start_ms, block_close_ms, block_has_close, h0_ms, n_h, pos_h, raw_start_ms, shift_ms)
    elif cfg['mode'] == 'native_twin':
        f_nat, f_nat_frz = _ingest_native_funding(ctx, bar_close_ms, block_close_ms, block_has_close, close_bar_pos, raw_start_ms)
        oi_m5, oi_m5_frz = _ingest_m5_series(ctx, 'oi', close_df, bar_blk, block_close_ms, block_has_close, close_bar_pos, raw_start_ms, True)
    elif cfg['mode'] == 'm5_global':
        g_m5, g_m5_frz = _ingest_m5_series(ctx, 'global_account_ls_ratio', close_df, bar_blk, block_close_ms, block_has_close, close_bar_pos, raw_start_ms, False)

    out_w = np.zeros((n_bars, 2), dtype=np.float64)
    max_hold_ms = (5 + delay_b) * BLK_MS
    regime_st = [0, 0]
    lock_w = [0.0, 0.0]
    lock_sig = [np.nan, np.nan]
    last_ts = [None, None]
    sgn = float(cfg['sgn'])

    for t in range(n_bars):
        ts_now = int(bar_close_ms[t])
        hi = int(pos_h[t])
        b_cur = int(bar_blk[t])
        for s_i, sym in enumerate(SYMBOLS):
            px_now = dense[sym]['px_h'][hi]
            sig_eff = dense[sym]['sig_eff'][hi]
            if (not np.isfinite(px_now)) or (px_now <= 0.0):
                regime_st[s_i] = 0
                lock_w[s_i] = 0.0
                lock_sig[s_i] = np.nan
                last_ts[s_i] = None
                out_w[t, s_i] = 0.0
                continue
            flushed = False
            if regime_st[s_i] != 0 and (last_ts[s_i] is None or (ts_now - last_ts[s_i]) > max_hold_ms):
                regime_st[s_i] = 0
                lock_w[s_i] = 0.0
                lock_sig[s_i] = np.nan
                last_ts[s_i] = None
                flushed = True
            acted = flushed
            if is_blk_close[t] and ts_now >= active_start_ms and (not flushed):
                if _price_flat_24h(dense[sym]['px_h'], hi):
                    regime_st[s_i] = 0
                    lock_w[s_i] = 0.0
                    lock_sig[s_i] = np.nan
                    last_ts[s_i] = None
                    acted = True
                else:
                    eval_b = b_cur - delay_b
                    if cfg['mode'] == 'prod':
                        ev = _eval_prod_bar(cfg, s_i, eval_b, mean_idx, f_clean, f_frz, do_clean, do_frz, oi_1h, hr_frz, hr_zr, r_8h, r_1h_mat, close_h_idx)
                    else:
                        ev = _eval_control_bar(cfg, s_i, eval_b, mean_idx, f_nat, f_nat_frz, oi_m5, oi_m5_frz, g_m5, g_m5_frz, r_8h, rv_blk, rv_frz)
                    any_flat = ev.get('flat_db', False) or ev.get('f_flat', False) or ev.get('oi_flat', False)
                    if any_flat:
                        regime_st[s_i] = 0
                        lock_w[s_i] = 0.0
                        lock_sig[s_i] = np.nan
                        acted = True
                    elif cfg['mode'] in ('kl_ret', 'kl_rvol', 'm5_global'):
                        if ev['sig_valid']:
                            last_ts[s_i] = ts_now
                            z = ev['z']
                            th = 1.00 if cfg['mode'] == 'kl_rvol' else 0.65
                            pos_t = z >= th
                            neg_t = z <= -th
                            prev_reg = regime_st[s_i]
                            exited_bar = False
                            if prev_reg == 1 and (z <= 0.0 or neg_t):
                                regime_st[s_i] = 0
                                lock_w[s_i] = 0.0
                                lock_sig[s_i] = np.nan
                                acted = True
                                exited_bar = True
                            elif prev_reg == -1 and (z >= 0.0 or pos_t):
                                regime_st[s_i] = 0
                                lock_w[s_i] = 0.0
                                lock_sig[s_i] = np.nan
                                acted = True
                                exited_bar = True
                            if regime_st[s_i] == 0 and (pos_t or neg_t) and np.isfinite(sig_eff):
                                cand_reg = 1 if pos_t else -1
                                if (not exited_bar) or (cand_reg == -prev_reg):
                                    eff = max(float(sig_eff), 0.15)
                                    regime_st[s_i] = cand_reg
                                    lock_w[s_i] = min(0.175, 0.06 / eff)
                                    lock_sig[s_i] = eff
                                    acted = True
                    else:
                        f_ok = ev.get('f_ok', False)
                        oi_ok = ev.get('oi_ok', False)
                        if ev['sig_valid']:
                            last_ts[s_i] = ts_now
                        qa_t = False
                        qb_t = False
                        if ev['sig_valid']:
                            zf = ev['z_f']
                            overhang = (ev['m_oi_prior'] > 0.0) and (ev['z_oi_prior'] >= 0.25) and (ev['z_oi_now'] > -0.25)
                            stall = (ev['m_oi_curr'] < 0.0) and (ev['z_oi_curr'] <= -0.15)
                            g_mode = cfg.get('gate', 'stall')
                            if g_mode == 'stall':
                                gate_ok = overhang and stall
                            elif g_mode == 'no_stall':
                                gate_ok = ev['z_oi_now'] >= 0.25
                            elif g_mode == 'active_comp':
                                gate_ok = overhang and (not stall)
                            elif g_mode == 'delev_comp':
                                gate_ok = not overhang
                            else:
                                gate_ok = True
                            if cfg.get('prior_align', True) and g_mode != 'fund_only':
                                pa_qa = ev['z_f_prior'] >= 0.35
                                pa_qb = ev['z_f_prior'] <= -0.35
                            else:
                                pa_qa = True
                                pa_qb = True
                            if cfg.get('carry_guard', True):
                                fp = ev['f_pool_curr']
                                fe = ev['f_exec_curr']
                                cg_qa = (fp > STAT_BASE) and ((not np.isfinite(fe)) or (fe > 0.0))
                                cg_qb = (fp <= STAT_BASE) and ((not np.isfinite(fe)) or (fe <= EXEC_LONG_CAP))
                            else:
                                cg_qa = True
                                cg_qb = True
                            qa_t = gate_ok and pa_qa and cg_qa and (zf >= 0.65)
                            qb_t = gate_ok and pa_qb and cg_qb and (zf <= -0.65)
                        ex_mode = cfg.get('exit', '3part')
                        prev_reg = regime_st[s_i]
                        exited_bar = False
                        if prev_reg == -1:
                            ex_f = f_ok and (ev['z_f'] <= 0.0)
                            ex_d = (ex_mode != 'fund_only') and oi_ok and (ev['z_oi_now'] <= -0.25)
                            ex_i = (ex_mode == '3part') and oi_ok and (ev['m_oi_curr'] > 0.0) and (ev['z_oi_curr'] >= 0.75)
                            if ex_f or ex_d or ex_i or qb_t:
                                regime_st[s_i] = 0
                                lock_w[s_i] = 0.0
                                lock_sig[s_i] = np.nan
                                acted = True
                                exited_bar = True
                        elif prev_reg == 1:
                            ex_f = f_ok and (ev['z_f'] >= 0.0)
                            ex_d = (ex_mode != 'fund_only') and oi_ok and (ev['z_oi_now'] <= -0.25)
                            ex_i = (ex_mode == '3part') and oi_ok and (ev['m_oi_curr'] > 0.0) and (ev['z_oi_curr'] >= 0.75)
                            if ex_f or ex_d or ex_i or qa_t:
                                regime_st[s_i] = 0
                                lock_w[s_i] = 0.0
                                lock_sig[s_i] = np.nan
                                acted = True
                                exited_bar = True
                        if regime_st[s_i] == 0 and (qa_t or qb_t) and np.isfinite(sig_eff):
                            cand_reg = -1 if qa_t else 1
                            if (not exited_bar) or (cand_reg == -prev_reg):
                                eff = max(float(sig_eff), 0.15)
                                regime_st[s_i] = cand_reg
                                lock_w[s_i] = min(0.175, 0.06 / eff)
                                lock_sig[s_i] = eff
                                acted = True
            if regime_st[s_i] != 0 and (last_ts[s_i] is None or (ts_now - last_ts[s_i]) >= max_hold_ms):
                regime_st[s_i] = 0
                lock_w[s_i] = 0.0
                lock_sig[s_i] = np.nan
                last_ts[s_i] = None
                acted = True
            if regime_st[s_i] != 0 and (not acted) and np.isfinite(sig_eff):
                eff_now = max(float(sig_eff), 0.15)
                if eff_now >= 1.50 * lock_sig[s_i]:
                    lock_w[s_i] = min(lock_w[s_i], min(0.175, 0.06 / eff_now), lock_w[s_i] * (lock_sig[s_i] / eff_now))
                    lock_sig[s_i] = eff_now
            out_w[t, s_i] = sgn * float(regime_st[s_i]) * lock_w[s_i]
        gross = abs(out_w[t, 0]) + abs(out_w[t, 1])
        if gross > 1.0:
            out_w[t, :] /= gross

    if cfg['leg'] == 'long':
        out_w = np.maximum(out_w, 0.0)
    elif cfg['leg'] == 'short':
        out_w = np.minimum(out_w, 0.0)
    res = pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
    return res.loc[:, out_cols]
