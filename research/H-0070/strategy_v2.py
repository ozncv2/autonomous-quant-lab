import numpy as np
import pandas as pd

SYMBOLS = ['BTCUSDT', 'ETHUSDT']
TIMEFRAME = '1h'
LEVERAGE = 1.0
DATASETS = [
    'hb_open_interest@binance_perp_stable',
    'hb_open_interest@binance_perp_coin',
    'hb_open_interest@bybit_perp_coin',
    'hb_open_interest@okx_perp_coin',
    'hb_bid_ask@binance_spot',
    'hb_bid_ask@binance_perp_stable',
    'metrics_5m',
]

BAR_MS = 3_600_000
BLK_MS = 43_200_000
DAY_MS = 86_400_000
CHUNK_ROWS = 2_000_000

CORE4_OI = ('binance_perp_stable', 'binance_perp_coin', 'bybit_perp_coin', 'okx_perp_coin')
COIN3_OI = ('binance_perp_coin', 'bybit_perp_coin', 'okx_perp_coin')
BIN2_BK = ('binance_spot', 'binance_perp_stable')

BASE_RV_RAW_MS = 1_698_883_200_000
BASE_RV_MEAN_MS = 1_699_920_000_000
BASE_BK_RAW_MS = 1_700_956_800_000
BASE_BK_MEAN_MS = 1_701_993_600_000
BASE_OI_RAW_MS = 1_702_512_000_000
BASE_OI_MEAN_MS = 1_703_548_800_000
BASE_ACTIVE_MS = 1_716_163_200_000


def _profiles():
    base = {
        'mode': 'event', 'shift_h': 6, 'h_oi': 6, 'h_bk': 6, 'delay_b': 0,
        'oi_src': 'hb_core4', 'bk_src': 'hb_bin2', 'band': 'depth_1',
        'ret_orth': 'linear', 'oi_orth': False, 'oi_sign': 1.0, 'bk_sign': 1.0,
        'th_oi': 0.75, 'th_oi_rearm': 0.25, 'th_oi_entry': 0.50,
        'max_onset_age': 3, 'single_per_wave': True, 'cont_oi_gate': False,
        'exit_mode': 'dual', 'th_bk': 0.50, 'th_flip': -0.50,
        'min_v_bk': 1, 'post_tx': 'none',
    }
    cfgs = {f'p{i:02d}': dict(base) for i in range(1, 31)}
    cfgs['p02'].update({'h_oi': 4, 'h_bk': 4})
    cfgs['p03'].update({'h_oi': 8, 'h_bk': 8})
    cfgs['p04'].update({'delay_b': 1})
    cfgs['p05'].update({'oi_src': 'm5_oi', 'bk_src': 'kl_pos_mu', 'ret_orth': 'none'})
    cfgs['p06'].update({'oi_src': 'm5_oi', 'bk_src': 'kl_neg_mu', 'ret_orth': 'none'})
    cfgs['p07'].update({'oi_src': 'm5_oi', 'bk_src': 'm5_taker', 'ret_orth': 'none'})
    cfgs['p08'].update({'oi_src': 'm5_oi', 'bk_src': 'm5_global', 'ret_orth': 'none'})
    cfgs['p09'].update({'mode': 'kl_w180_rvol', 'oi_src': 'none', 'bk_src': 'none', 'ret_orth': 'none', 'th_bk': 1.00})
    cfgs['p10'].update({'oi_sign': -1.0})
    cfgs['p11'].update({'ret_orth': 'none'})
    cfgs['p12'].update({'mode': 'book_osc', 'oi_src': 'none', 'th_bk': 1.00})
    cfgs['p13'].update({'max_onset_age': 0})
    cfgs['p14'].update({'cont_oi_gate': True, 'single_per_wave': False})
    cfgs['p15'].update({'bk_src': 'kl_pos_mu', 'ret_orth': 'none'})
    cfgs['p16'].update({'ret_orth': 'cubic_gs'})
    cfgs['p17'].update({'ret_orth': 'vol_gs'})
    cfgs['p18'].update({'oi_orth': True})
    cfgs['p19'].update({'exit_mode': 'oi_only'})
    cfgs['p20'].update({'exit_mode': 'bk_only'})
    cfgs['p21'].update({'band': 'depth_quote'})
    cfgs['p22'].update({'band': 'ring_1_5'})
    cfgs['p23'].update({'shift_h': 0})
    cfgs['p24'].update({'bk_src': 'hb_spot_only'})
    cfgs['p25'].update({'bk_src': 'hb_perp_only'})
    cfgs['p26'].update({'oi_src': 'hb_coin3'})
    cfgs['p27'].update({'oi_src': 'hb_usdtm_only'})
    cfgs['p28'].update({'bk_sign': -1.0})
    cfgs['p29'].update({'post_tx': 'long_only'})
    cfgs['p30'].update({'post_tx': 'short_only'})
    return cfgs


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype):
        if pd.isna(idx).any():
            raise ValueError('NaN in integer bar index')
        return idx.to_numpy(dtype=np.int64, copy=True)
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError('NaT in DatetimeIndex')
    epoch = pd.Timestamp('1970-01-01', tz='UTC')
    return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64, copy=True)


def _series_to_ms(s):
    n = len(s)
    out = np.zeros(n, dtype=np.int64)
    if n == 0:
        return out, np.zeros(0, dtype=bool)
    if pd.api.types.is_datetime64_any_dtype(s.dtype) or isinstance(s.dtype, pd.DatetimeTZDtype):
        dt = pd.to_datetime(s, utc=True, errors='coerce')
        ok = dt.notna().to_numpy(dtype=bool, copy=True)
        if np.any(ok):
            epoch = pd.Timestamp('1970-01-01', tz='UTC')
            out[ok] = ((dt.iloc[np.flatnonzero(ok)] - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64, copy=True)
        return out, ok
    if pd.api.types.is_integer_dtype(s.dtype):
        ok = pd.notna(s).to_numpy(dtype=bool, copy=True)
        if np.any(ok):
            out[ok] = s.iloc[np.flatnonzero(ok)].to_numpy(dtype=np.int64, copy=True)
        return out, ok
    num = pd.to_numeric(s, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
    ok = np.isfinite(num)
    if np.any(ok):
        out[ok] = np.rint(num[ok]).astype(np.int64)
    return out, ok


def _int_view_or_none(s):
    dt = s.dtype
    if isinstance(dt, np.dtype) and dt.kind in 'iu':
        return s.to_numpy(copy=False)
    return None


def _float_view_or_none(s):
    dt = s.dtype
    if isinstance(dt, np.dtype) and dt.kind == 'f':
        return s.to_numpy(copy=False)
    return None


def _cat_view_or_none(series, allowed_map):
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        codes = series.cat.codes.to_numpy(copy=False)
        lut = np.full(max(len(cats), 1), -1, dtype=np.int16)
        for ci in range(len(cats)):
            val = cats[ci]
            if pd.notna(val):
                k = str(val).strip()
                if k in allowed_map:
                    lut[ci] = allowed_map[k]
        return codes, lut
    return None, None


def _map_chunk_codes(series, codes, lut, start, stop, allowed_map):
    if codes is not None:
        sl = codes[start:stop]
        out = np.full(len(sl), -1, dtype=np.int16)
        ok = sl >= 0
        if np.any(ok):
            out[ok] = lut[sl[ok]]
        return out
    ch = series.iloc[start:stop]
    c_ch, uniques = pd.factorize(ch, sort=False)
    lut_ch = np.full(max(len(uniques), 1), -1, dtype=np.int16)
    for ui in range(len(uniques)):
        val = uniques[ui]
        if pd.notna(val):
            k = str(val).strip()
            if k in allowed_map:
                lut_ch[ui] = allowed_map[k]
    out = np.full(len(c_ch), -1, dtype=np.int16)
    ok = c_ch >= 0
    if np.any(ok):
        out[ok] = lut_ch[c_ch[ok]]
    return out


def _ema_clip_free(x, valid_mask, half_life, klen=None):
    n = len(x)
    k = (3 * int(half_life) + 1) if klen is None else int(klen)
    out = np.full(n, np.nan, dtype=np.float64)
    if n < k or k <= 0:
        return out
    w = 0.5 ** (np.arange(k, dtype=np.float64) / float(half_life))
    w_sum = float(w.sum())
    vm = valid_mask & np.isfinite(x)
    xf = np.where(vm, x, 0.0)
    vf = vm.astype(np.float64)
    num = np.convolve(xf, w, mode='valid')
    den = np.convolve(vf, w, mode='valid')
    ok = vm[k - 1:] & (den >= 0.50 * w_sum)
    res = np.full(len(num), np.nan, dtype=np.float64)
    res[ok] = num[ok] / den[ok]
    out[k - 1:] = res
    return out


def _ema_reach(has_data_mask, half_life, klen=None):
    n = len(has_data_mask)
    k = (3 * int(half_life) + 1) if klen is None else int(klen)
    out = np.zeros(n, dtype=bool)
    if n < k or k <= 0:
        return out
    w = 0.5 ** (np.arange(k, dtype=np.float64) / float(half_life))
    w_sum = float(w.sum())
    den = np.convolve(has_data_mask.astype(np.float64), w, mode='valid')
    out[k - 1:] = has_data_mask[k - 1:] & (den >= 0.50 * w_sum)
    return out


def _winsor_scale_zero(x, floor):
    ax = np.abs(x)
    q95 = float(np.quantile(ax, 0.95))
    xc = np.clip(x, -q95, q95)
    rms_w = float(np.sqrt(np.mean(xc * xc)))
    mad_z = 1.4826 * float(np.median(ax))
    return max(mad_z, 0.5 * rms_w, float(floor))


def _winsor_scale_med(x, floor):
    med = float(np.median(x))
    lo, hi = np.quantile(x, [0.05, 0.95])
    xc = np.clip(x, lo, hi)
    sd_w = float(np.std(xc, ddof=1)) if len(xc) > 1 else 0.0
    mad = 1.4826 * float(np.median(np.abs(x - med)))
    return med, max(mad, 0.5 * sd_w, float(floor))


def _ols_2var_gs(y, x1, x2, clip_b=2.0):
    yc = y - float(np.mean(y))
    x1c = x1 - float(np.mean(x1))
    x2c = x2 - float(np.mean(x2))
    s1 = float(np.sqrt(np.mean(x1c * x1c)))
    if s1 <= 1e-12:
        return False, None
    u1 = x1c / s1
    d1 = float(np.dot(u1, u1))
    b1 = float(np.clip(float(np.dot(yc, u1)) / d1, -clip_b, clip_b))
    x2o = x2c - (float(np.dot(x2c, u1)) / d1) * u1
    s2 = float(np.sqrt(np.mean(x2o * x2o)))
    if s2 > 1e-12:
        u2 = x2o / s2
        d2 = float(np.dot(u2, u2))
        b2 = float(np.clip(float(np.dot(yc, u2)) / d2, -clip_b, clip_b))
        return True, yc - b1 * u1 - b2 * u2
    return True, yc - b1 * u1


def _ols_2var_odd_gs(y, x1, x2, clip_b=2.0):
    s1 = float(np.sqrt(np.mean(x1 * x1)))
    if s1 <= 1e-12:
        return False, None
    u1 = x1 / s1
    d1 = float(np.dot(u1, u1))
    b1 = float(np.clip(float(np.dot(y, u1)) / d1, -clip_b, clip_b))
    x2c = x2 - float(np.mean(x2))
    x2o = x2c - (float(np.dot(x2c, u1)) / d1) * u1
    s2 = float(np.sqrt(np.mean(x2o * x2o)))
    if s2 > 1e-12:
        u2 = x2o / s2
        d2 = float(np.dot(u2, u2))
        b2 = float(np.clip(float(np.dot(y, u2)) / d2, -clip_b, clip_b))
        return True, y - b1 * u1 - b2 * u2
    return True, y - b1 * u1


def _dedup_key_av_ts(key, av, ts):
    n = len(av)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    mono = np.all(
        (key[1:] > key[:-1])
        | ((key[1:] == key[:-1]) & (av[1:] > av[:-1]))
        | ((key[1:] == key[:-1]) & (av[1:] == av[:-1]) & (ts[1:] >= ts[:-1]))
    )
    order = np.arange(n, dtype=np.int64) if mono else np.lexsort((ts, av, key))
    ks, avs = key[order], av[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (ks[:-1] != ks[1:]) | (avs[:-1] != avs[1:])
    keep[-1] = True
    return order[keep]


def _build_dense_1h(close_df, shift_h):
    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    h0 = int(bar_close_ms[0])
    h1 = int(bar_close_ms[-1])
    n_h = (h1 - h0) // BAR_MS + 1
    h_idx = (bar_close_ms - h0) // BAR_MS

    px_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    r_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    sig_eff = np.full((2, n_h), np.nan, dtype=np.float64)
    px_flat_24h = np.zeros((2, n_h), dtype=bool)
    for si, sym in enumerate(SYMBOLS):
        if sym not in close_df.columns:
            continue
        raw_p = pd.to_numeric(close_df[sym], errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
        raw_p = np.where(np.isfinite(raw_p) & (raw_p > 0.0), raw_p, np.nan)
        px_1h[si, h_idx] = raw_p
        p = px_1h[si]
        ok = np.isfinite(p[1:]) & np.isfinite(p[:-1])
        lr = np.full(n_h, np.nan, dtype=np.float64)
        tmp = np.log(np.where(ok, p[1:], 1.0) / np.where(ok, p[:-1], 1.0))
        tmp = np.where(ok & (np.abs(tmp) <= 1.0), tmp, np.nan)
        lr[1:] = tmp
        r_1h[si] = lr

        fin = np.isfinite(lr).astype(np.int64)
        lv = np.where(np.isfinite(lr), lr, 0.0)
        c_n = np.concatenate(([0], np.cumsum(fin)))
        c_s = np.concatenate(([0.0], np.cumsum(lv)))
        c_q = np.concatenate(([0.0], np.cumsum(lv * lv)))
        idx_arr = np.arange(n_h)
        ann = np.sqrt(8760.0)
        vols = [None, None]
        for win, min_w, slot in ((48, 24, 0), (480, 240, 1)):
            j0 = np.maximum(0, idx_arr - win + 1)
            cnt = c_n[idx_arr + 1] - c_n[j0]
            s1 = c_s[idx_arr + 1] - c_s[j0]
            s2 = c_q[idx_arr + 1] - c_q[j0]
            var = np.where(
                cnt >= min_w,
                np.maximum((s2 - (s1 * s1) / np.maximum(cnt, 1)) / np.maximum(cnt - 1, 1), 0.0),
                np.nan,
            )
            vols[slot] = np.sqrt(var) * ann
        vol_f = vols[0]
        vol_s = vols[1]
        both_v = np.isfinite(vol_f) & np.isfinite(vol_s)
        sig_eff[si, both_v] = np.maximum(vol_f[both_v], vol_s[both_v])
        for hi in range(23, n_h):
            sl = p[hi - 23:hi + 1]
            fsl = sl[np.isfinite(sl)]
            if len(fsl) >= 2:
                mp = float(np.median(fsl))
                if mp <= 1e-30 or float(np.ptp(fsl)) <= 1e-12 * max(mp, 1.0):
                    px_flat_24h[si, hi] = True

    shift_ms = int(shift_h) * BAR_MS
    cid_bars = (bar_close_ms - shift_ms - 1) // BLK_MS + 1
    cid0 = int(cid_bars[0])
    cid1 = int(cid_bars[-1])
    n_blk = cid1 - cid0 + 1
    blk_close_ms = (np.arange(cid0, cid1 + 1, dtype=np.int64)) * BLK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLK_MS

    bar_pos_map = {int(t): i for i, t in enumerate(bar_close_ms)}
    blk_has_close = np.zeros(n_blk, dtype=bool)
    blk_close_bar = np.full(n_blk, -1, dtype=np.int64)
    blk_close_h = np.full(n_blk, -1, dtype=np.int64)
    for b in range(n_blk):
        t = int(blk_close_ms[b])
        if t in bar_pos_map:
            blk_has_close[b] = True
            blk_close_bar[b] = bar_pos_map[t]
            blk_close_h[b] = (t - h0) // BAR_MS

    r_12h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blk), dtype=bool)
    for si in range(2):
        for b in range(n_blk):
            hc = int(blk_close_h[b])
            if hc < 0:
                continue
            hs = hc - 12
            if hs >= 0 and np.isfinite(px_1h[si, hc]) and np.isfinite(px_1h[si, hs]):
                lr12 = float(np.log(px_1h[si, hc] / px_1h[si, hs]))
                if abs(lr12) <= 1.0:
                    r_12h[si, b] = lr12
            if blk_close_ms[b] >= BASE_RV_RAW_MS + shift_ms and hc >= 23:
                slr = r_1h[si, hc - 23:hc + 1]
                fsl = slr[np.isfinite(slr)]
                if len(fsl) >= 12:
                    msq = float(np.mean(fsl * fsl))
                    if msq <= 1e-24:
                        rv_frz[si, b] = True
                    else:
                        rv_24h[si, b] = 0.5 * float(np.log(msq))

    return {
        'bar_close_ms': bar_close_ms, 'h0': h0, 'n_h': n_h, 'h_idx': h_idx,
        'px_1h': px_1h, 'r_1h': r_1h, 'sig_eff': sig_eff, 'px_flat_24h': px_flat_24h,
        'cid0': cid0, 'n_blk': n_blk, 'blk_close_ms': blk_close_ms, 'blk_start_ms': blk_start_ms,
        'blk_has_close': blk_has_close, 'blk_close_bar': blk_close_bar, 'blk_close_h': blk_close_h,
        'r_12h': r_12h, 'rv_24h': rv_24h, 'rv_frz': rv_frz, 'shift_ms': shift_ms,
    }


def _ingest_hb_oi(ctx, g):
    n_blk, n_h, h0 = g['n_blk'], g['n_h'], g['h0']
    bar_close_ms = g['bar_close_ms']
    n_bars = len(bar_close_ms)
    max_close_ms = int(bar_close_ms[-1])
    shift_ms = g['shift_ms']
    cid0 = g['cid0']
    blk_has_close = g['blk_has_close']
    blk_start_ms = g['blk_start_ms']
    blk_close_ms = g['blk_close_ms']
    oi_raw_ms = BASE_OI_RAW_MS + shift_ms

    do_12h = np.full((2, 4, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, 4, n_blk), dtype=bool)
    oi_1h = np.full((2, 4, n_h), np.nan, dtype=np.float64)
    hr_frz = np.zeros((2, 4, n_h), dtype=bool)

    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {e: i for i, e in enumerate(CORE4_OI)}
    var_map = {'none': 0}

    corrupt_blk = np.zeros((2, 4, n_blk), dtype=bool)
    corrupt_hr = np.zeros((2, 4, n_h), dtype=bool)
    buf_b = [[[] for _ in range(4)] for _ in range(2)]
    buf_av = [[[] for _ in range(4)] for _ in range(2)]
    buf_ts = [[[] for _ in range(4)] for _ in range(2)]
    buf_val = [[[] for _ in range(4)] for _ in range(2)]

    oi_df = ctx.hyblock('hb_open_interest')
    if oi_df is None or len(oi_df) == 0:
        return do_12h, blk_frz, oi_1h, hr_frz

    s_col = oi_df['symbol']
    e_col = oi_df['exchange']
    v_col = oi_df['variant']
    ts_col = oi_df['ts']
    av_col = oi_df['available_ts']
    c_col = oi_df['close']
    s_codes, s_lut = _cat_view_or_none(s_col, sym_map)
    e_codes, e_lut = _cat_view_or_none(e_col, ex_map)
    v_codes, v_lut = _cat_view_or_none(v_col, var_map)
    ts_view = _int_view_or_none(ts_col)
    av_view = _int_view_or_none(av_col)
    c_view = _float_view_or_none(c_col)
    n_rows = len(oi_df)
    for start in range(0, n_rows, CHUNK_ROWS):
        stop = min(start + CHUNK_ROWS, n_rows)
        sc = _map_chunk_codes(s_col, s_codes, s_lut, start, stop, sym_map)
        ec = _map_chunk_codes(e_col, e_codes, e_lut, start, stop, ex_map)
        vc = _map_chunk_codes(v_col, v_codes, v_lut, start, stop, var_map)
        idx = np.flatnonzero((sc >= 0) & (ec >= 0) & (vc == 0))
        if idx.size == 0:
            continue
        if ts_view is not None:
            ts_s = np.array(ts_view[start:stop][idx], dtype=np.int64, copy=True)
            ok_ts = np.ones(idx.size, dtype=bool)
        else:
            ts_s, ok_ts = _series_to_ms(ts_col.iloc[start + idx])
        if av_view is not None:
            av_s = np.array(av_view[start:stop][idx], dtype=np.int64, copy=True)
            ok_av = np.ones(idx.size, dtype=bool)
        else:
            av_s, ok_av = _series_to_ms(av_col.iloc[start + idx])
        ok_t = ok_ts & ok_av & (av_s > 0) & (av_s <= max_close_ms) & (av_s >= ts_s)
        if not np.any(ok_t):
            continue
        k_t = idx[ok_t]
        av_t = av_s[ok_t]
        ts_t = ts_s[ok_t]
        pos = np.searchsorted(bar_close_ms, av_t, side='left')
        in_b = pos < n_bars
        if not np.any(in_b):
            continue
        k_b = k_t[in_b]
        av_b = av_t[in_b]
        ts_b = ts_t[in_b]
        tbar = bar_close_ms[pos[in_b]]
        b_av = (av_b - shift_ms - 1) // BLK_MS + 1 - cid0
        b_bar = (tbar - shift_ms - 1) // BLK_MS + 1 - cid0
        same = (b_av == b_bar) & (b_av >= 0) & (b_av < n_blk)
        if not np.any(same):
            continue
        k_f = k_b[same]
        av_f = av_b[same]
        ts_f = ts_b[same]
        b_f = b_av[same]
        sc_f = sc[k_f]
        ec_f = ec[k_f]
        if c_view is not None:
            val_f = np.array(c_view[start:stop][k_f], dtype=np.float64, copy=True)
            non_null = ~np.isnan(val_f)
        else:
            raw_c = c_col.iloc[start + k_f]
            non_null = pd.notna(raw_c).to_numpy(dtype=bool, copy=True)
            val_f = pd.to_numeric(raw_c, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
        h_pos_f = (av_f - 1 - h0) // BAR_MS + 1
        bad = non_null & (~np.isfinite(val_f) | (val_f <= 0.0))
        if np.any(bad):
            corrupt_blk[sc_f[bad], ec_f[bad], b_f[bad]] = True
            h_bad = h_pos_f[bad]
            hb_ok = (h_bad >= 0) & (h_bad < n_h)
            corrupt_hr[sc_f[bad][hb_ok], ec_f[bad][hb_ok], h_bad[hb_ok]] = True
        for si in range(2):
            for ei in range(4):
                sm = (sc_f == si) & (ec_f == ei)
                if np.any(sm):
                    buf_b[si][ei].append(b_f[sm].astype(np.int32))
                    buf_av[si][ei].append(av_f[sm])
                    buf_ts[si][ei].append(ts_f[sm])
                    buf_val[si][ei].append(val_f[sm])
        del sc, ec, vc, idx, ts_s, av_s, ok_ts, ok_av, ok_t, k_t, av_t, ts_t, k_b, av_b, ts_b, k_f, val_f
    del oi_df, s_col, e_col, v_col, ts_col, av_col, c_col, s_codes, e_codes, v_codes, ts_view, av_view, c_view

    for si in range(2):
        for ei in range(4):
            if not buf_av[si][ei]:
                continue
            b_all = np.concatenate(buf_b[si][ei])
            av_all = np.concatenate(buf_av[si][ei])
            ts_all = np.concatenate(buf_ts[si][ei])
            v_all = np.concatenate(buf_val[si][ei])
            buf_b[si][ei].clear()
            buf_av[si][ei].clear()
            buf_ts[si][ei].clear()
            buf_val[si][ei].clear()
            keep = _dedup_key_av_ts(b_all.astype(np.int64), av_all, ts_all)
            b_all, av_all, v_all = b_all[keep], av_all[keep], v_all[keep]
            fin = np.isfinite(v_all) & (v_all > 0.0)
            b_all, av_all, v_all = b_all[fin], av_all[fin], v_all[fin]
            if len(v_all) == 0:
                continue

            h_pos = (av_all - 1 - h0) // BAR_MS + 1
            h_ok = (h_pos >= 0) & (h_pos < n_h)
            hp, ah, vh = h_pos[h_ok], av_all[h_ok], v_all[h_ok]
            ho = np.lexsort((ah, hp))
            hp, ah, vh = hp[ho], ah[ho], vh[ho]
            uh, idx_h = np.unique(hp, return_index=True)
            ends_h = np.append(idx_h[1:], len(hp))
            for ui, h_i in enumerate(uh):
                if corrupt_hr[si, ei, h_i]:
                    continue
                s0, s1 = int(idx_h[ui]), int(ends_h[ui])
                sl_v, sl_a = vh[s0:s1], ah[s0:s1]
                t_hr = h0 + int(h_i) * BAR_MS
                if len(sl_v) >= 12:
                    med_h = float(np.median(sl_v))
                    if med_h <= 1e-30 or float(np.ptp(sl_v)) <= 1e-12 * max(med_h, 1.0):
                        hr_frz[si, ei, h_i] = True
                        continue
                m15 = sl_a > (t_hr - 900_000)
                if np.any(m15):
                    oi_1h[si, ei, h_i] = float(sl_v[m15][-1])
                elif len(sl_v) >= 12:
                    oi_1h[si, ei, h_i] = float(np.median(sl_v))

            ub, idx_b = np.unique(b_all, return_index=True)
            ends_b = np.append(idx_b[1:], len(b_all))
            raw_do = np.full(n_blk, np.nan, dtype=np.float64)
            frz_b = np.zeros(n_blk, dtype=bool)
            for ui, b in enumerate(ub):
                if not blk_has_close[b] or corrupt_blk[si, ei, b] or blk_close_ms[b] < oi_raw_ms:
                    continue
                s0, s1 = int(idx_b[ui]), int(ends_b[ui])
                sl_v, sl_a = v_all[s0:s1], av_all[s0:s1]
                if len(sl_v) < 72:
                    continue
                med_b = float(np.median(sl_v))
                if med_b <= 1e-30 or float(np.ptp(sl_v)) <= 1e-12 * max(med_b, 1.0):
                    frz_b[b] = True
                    continue
                t0_b, t1_b = int(blk_start_ms[b]), int(blk_close_ms[b])
                m_f = sl_a <= (t0_b + 900_000)
                m_l = sl_a > (t1_b - 900_000)
                if np.any(m_f) and np.any(m_l):
                    vf = sl_v[m_f][:5]
                    vl = sl_v[m_l][-5:]
                    d = float(np.log(float(np.median(vl)) / float(np.median(vf))))
                    if abs(d) <= 0.50:
                        raw_do[b] = d
            scan_frz = frz_b.copy()
            for b in range(2, n_blk):
                if np.isfinite(raw_do[b]) and np.isfinite(raw_do[b - 1]) and np.isfinite(raw_do[b - 2]):
                    if abs(raw_do[b]) <= 1e-12 and abs(raw_do[b - 1]) <= 1e-12 and abs(raw_do[b - 2]) <= 1e-12:
                        scan_frz[b] = True
            raw_do[scan_frz] = np.nan
            do_12h[si, ei] = raw_do
            blk_frz[si, ei] = scan_frz

    return do_12h, blk_frz, oi_1h, hr_frz


def _compute_dc_12h_snapped(do_12h, oi_1h, hr_frz, g):
    n_blk, n_h = g['n_blk'], g['n_h']
    r_1h, r_12h, blk_close_h = g['r_1h'], g['r_12h'], g['blk_close_h']
    dc_12h = np.full((2, 4, n_blk), np.nan, dtype=np.float64)
    gamma_out = np.full((2, 4, n_blk), np.nan, dtype=np.float64)
    hr_stall = np.zeros((2, 4, n_blk), dtype=bool)

    for si in range(2):
        rh = r_1h[si]
        for ei in range(4):
            o = oi_1h[si, ei]
            fz = hr_frz[si, ei]
            do1 = np.full(n_h, np.nan, dtype=np.float64)
            ok = np.isfinite(o[1:]) & np.isfinite(o[:-1]) & (~fz[1:]) & (~fz[:-1])
            tmp = np.log(np.where(ok, o[1:], 1.0) / np.where(ok, o[:-1], 1.0))
            tmp = np.where(ok & (np.abs(tmp) <= 0.35), tmp, np.nan)
            do1[1:] = tmp
            z_run = np.zeros(n_h, dtype=bool)
            for hi in range(2, n_h):
                if np.isfinite(do1[hi]) and np.isfinite(do1[hi - 1]) and np.isfinite(do1[hi - 2]):
                    if abs(do1[hi]) <= 1e-12 and abs(do1[hi - 1]) <= 1e-12 and abs(do1[hi - 2]) <= 1e-12:
                        z_run[hi] = True
            do1_clean = np.where(z_run, np.nan, do1)
            pair_ok = np.isfinite(do1_clean) & np.isfinite(rh)
            for b in range(n_blk):
                hc = int(blk_close_h[b])
                if hc < 0:
                    continue
                h0_w = max(0, hc - 2880 + 1)
                h0_rec = max(0, hc - 35)
                if int(np.sum(fz[h0_rec:hc + 1] | z_run[h0_rec:hc + 1])) >= 18 and not np.any(pair_ok[h0_rec:hc + 1]):
                    hr_stall[si, ei, b] = True
                m_w = pair_ok[h0_w:hc + 1]
                n_p = int(np.sum(m_w))
                if n_p < 720:
                    continue
                x = rh[h0_w:hc + 1][m_w]
                y = do1_clean[h0_w:hc + 1][m_w]
                k_calm = int(0.75 * n_p)
                ord_c = np.argsort(np.abs(x), kind='mergesort')[:k_calm]
                xc = x[ord_c] - float(np.mean(x[ord_c]))
                yc = y[ord_c] - float(np.mean(y[ord_c]))
                vx = float(np.dot(xc, xc))
                if vx <= 1e-12:
                    continue
                beta = float(np.dot(xc, yc)) / vx
                gh = float(np.round(np.clip(beta, -1.0, 1.0)))
                gamma_out[si, ei, b] = gh
                if np.isfinite(do_12h[si, ei, b]) and np.isfinite(r_12h[si, b]):
                    dc_12h[si, ei, b] = do_12h[si, ei, b] - gh * r_12h[si, b]
    return dc_12h, gamma_out, hr_stall


def _ingest_hb_bid_ask(ctx, g, band):
    n_blk = g['n_blk']
    bar_close_ms = g['bar_close_ms']
    n_bars = len(bar_close_ms)
    max_close_ms = int(bar_close_ms[-1])
    shift_ms = g['shift_ms']
    cid0 = g['cid0']
    blk_has_close = g['blk_has_close']
    blk_close_ms = g['blk_close_ms']
    bk_raw_ms = BASE_BK_RAW_MS + shift_ms

    raw_r = np.full((2, 2, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, 2, n_blk), dtype=bool)
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {e: i for i, e in enumerate(BIN2_BK)}
    var_map = {'depth_1': 0, 'depth_5': 1} if band == 'ring_1_5' else {band: 0}

    corrupt_blk = np.zeros((2, 2, n_blk), dtype=bool)
    buf_b = [[[] for _ in range(2)] for _ in range(2)]
    buf_vc = [[[] for _ in range(2)] for _ in range(2)]
    buf_av = [[[] for _ in range(2)] for _ in range(2)]
    buf_ts = [[[] for _ in range(2)] for _ in range(2)]
    buf_bid = [[[] for _ in range(2)] for _ in range(2)]
    buf_ask = [[[] for _ in range(2)] for _ in range(2)]
    buf_nb = [[[] for _ in range(2)] for _ in range(2)]

    ba_df = ctx.hyblock('hb_bid_ask')
    if ba_df is None or len(ba_df) == 0:
        return raw_r, blk_frz

    v_col = ba_df['variant']
    s_col = ba_df['symbol']
    e_col = ba_df['exchange']
    ts_col = ba_df['ts']
    av_col = ba_df['available_ts']
    bid_col = ba_df['bid']
    ask_col = ba_df['ask']
    v_codes, v_lut = _cat_view_or_none(v_col, var_map)
    s_codes, s_lut = _cat_view_or_none(s_col, sym_map)
    e_codes, e_lut = _cat_view_or_none(e_col, ex_map)
    ts_view = _int_view_or_none(ts_col)
    av_view = _int_view_or_none(av_col)
    bid_view = _float_view_or_none(bid_col)
    ask_view = _float_view_or_none(ask_col)
    n_rows = len(ba_df)
    for start in range(0, n_rows, CHUNK_ROWS):
        stop = min(start + CHUNK_ROWS, n_rows)
        vc = _map_chunk_codes(v_col, v_codes, v_lut, start, stop, var_map)
        m0 = vc >= 0
        if not np.any(m0):
            continue
        sc = _map_chunk_codes(s_col, s_codes, s_lut, start, stop, sym_map)
        ec = _map_chunk_codes(e_col, e_codes, e_lut, start, stop, ex_map)
        idx = np.flatnonzero(m0 & (sc >= 0) & (ec >= 0))
        if idx.size == 0:
            continue
        if ts_view is not None:
            ts_s = np.array(ts_view[start:stop][idx], dtype=np.int64, copy=True)
            ok_ts = np.ones(idx.size, dtype=bool)
        else:
            ts_s, ok_ts = _series_to_ms(ts_col.iloc[start + idx])
        if av_view is not None:
            av_s = np.array(av_view[start:stop][idx], dtype=np.int64, copy=True)
            ok_av = np.ones(idx.size, dtype=bool)
        else:
            av_s, ok_av = _series_to_ms(av_col.iloc[start + idx])
        ok_t = ok_ts & ok_av & (av_s > 0) & (av_s <= max_close_ms) & (av_s >= ts_s)
        if not np.any(ok_t):
            continue
        k_t = idx[ok_t]
        av_t = av_s[ok_t]
        ts_t = ts_s[ok_t]
        pos = np.searchsorted(bar_close_ms, av_t, side='left')
        in_b = pos < n_bars
        if not np.any(in_b):
            continue
        k_b = k_t[in_b]
        av_b = av_t[in_b]
        ts_b = ts_t[in_b]
        tbar = bar_close_ms[pos[in_b]]
        b_av = (av_b - shift_ms - 1) // BLK_MS + 1 - cid0
        b_bar = (tbar - shift_ms - 1) // BLK_MS + 1 - cid0
        same = (b_av == b_bar) & (b_av >= 0) & (b_av < n_blk)
        if not np.any(same):
            continue
        k_f = k_b[same]
        av_f = av_b[same]
        ts_f = ts_b[same]
        b_f = b_av[same]
        sc_f = sc[k_f]
        ec_f = ec[k_f]
        vc_f = vc[k_f]
        if bid_view is not None:
            bv = np.array(bid_view[start:stop][k_f], dtype=np.float64, copy=True)
            nb_b = ~np.isnan(bv)
        else:
            raw_b = bid_col.iloc[start + k_f]
            nb_b = pd.notna(raw_b).to_numpy(dtype=bool, copy=True)
            bv = pd.to_numeric(raw_b, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
        if ask_view is not None:
            avv = np.array(ask_view[start:stop][k_f], dtype=np.float64, copy=True)
            nb_a = ~np.isnan(avv)
        else:
            raw_a = ask_col.iloc[start + k_f]
            nb_a = pd.notna(raw_a).to_numpy(dtype=bool, copy=True)
            avv = pd.to_numeric(raw_a, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
        bad = (nb_b & (~np.isfinite(bv) | (bv < 0.0))) | (nb_a & (~np.isfinite(avv) | (avv < 0.0)))
        if np.any(bad):
            corrupt_blk[sc_f[bad], ec_f[bad], b_f[bad]] = True
        any_nb = nb_b | nb_a
        for si in range(2):
            for ei in range(2):
                sm = (sc_f == si) & (ec_f == ei)
                if np.any(sm):
                    buf_b[si][ei].append(b_f[sm].astype(np.int32))
                    buf_vc[si][ei].append(vc_f[sm].astype(np.int8))
                    buf_av[si][ei].append(av_f[sm])
                    buf_ts[si][ei].append(ts_f[sm])
                    buf_bid[si][ei].append(bv[sm])
                    buf_ask[si][ei].append(avv[sm])
                    buf_nb[si][ei].append(any_nb[sm])
        del vc, m0, sc, ec, idx, ts_s, av_s, ok_ts, ok_av, ok_t, k_t, av_t, ts_t, k_b, av_b, ts_b, k_f, bv, avv
    del ba_df, v_col, s_col, e_col, ts_col, av_col, bid_col, ask_col, v_codes, s_codes, e_codes, ts_view, av_view, bid_view, ask_view

    for si in range(2):
        for ei in range(2):
            if not buf_av[si][ei]:
                continue
            b_all = np.concatenate(buf_b[si][ei])
            vc_all = np.concatenate(buf_vc[si][ei])
            av_all = np.concatenate(buf_av[si][ei])
            ts_all = np.concatenate(buf_ts[si][ei])
            bv_all = np.concatenate(buf_bid[si][ei])
            avv_all = np.concatenate(buf_ask[si][ei])
            nb_all = np.concatenate(buf_nb[si][ei])
            for lst in (buf_b, buf_vc, buf_av, buf_ts, buf_bid, buf_ask, buf_nb):
                lst[si][ei].clear()

            key_ded = (b_all.astype(np.int64) << 2) | vc_all.astype(np.int64)
            keep = _dedup_key_av_ts(key_ded, av_all, ts_all)
            b_all, vc_all, av_all = b_all[keep], vc_all[keep], av_all[keep]
            bv_all, avv_all, nb_all = bv_all[keep], avv_all[keep], nb_all[keep]

            cur_r = np.full(n_blk, np.nan, dtype=np.float64)
            frz_b = np.zeros(n_blk, dtype=bool)
            if band != 'ring_1_5':
                m_nb = nb_all
                b_nb, bv_nb, av_nb = b_all[m_nb], bv_all[m_nb], avv_all[m_nb]
                ord_b = np.argsort(b_nb, kind='mergesort')
                b_nb, bv_nb, av_nb = b_nb[ord_b], bv_nb[ord_b], av_nb[ord_b]
                ub, idx_b = np.unique(b_nb, return_index=True)
                ends_b = np.append(idx_b[1:], len(b_nb))
                for ui, b in enumerate(ub):
                    if not blk_has_close[b] or corrupt_blk[si, ei, b] or blk_close_ms[b] < bk_raw_ms:
                        continue
                    s0, s1 = int(idx_b[ui]), int(ends_b[ui])
                    bsl, asl = bv_nb[s0:s1], av_nb[s0:s1]
                    n_tot = len(bsl)
                    ok2 = np.isfinite(bsl) & np.isfinite(asl) & (bsl > 0.0) & (asl > 0.0)
                    n_ok = int(np.sum(ok2))
                    if n_ok < 180 or (n_tot - n_ok) > 0.10 * n_tot:
                        continue
                    rm = (bsl[ok2] - asl[ok2]) / (bsl[ok2] + asl[ok2])
                    med_a = float(np.median(np.abs(rm)))
                    if float(np.ptp(rm)) <= 1e-12 * max(med_a, 1.0):
                        frz_b[b] = True
                        continue
                    cur_r[b] = float(np.median(rm))
            else:
                av_base = int(np.min(av_all))
                m1 = (vc_all == 0) & nb_all
                m5 = (vc_all == 1) & nb_all
                k1 = (b_all[m1].astype(np.int64) << 40) | (av_all[m1] - av_base)
                k5 = (b_all[m5].astype(np.int64) << 40) | (av_all[m5] - av_base)
                _, i1, i5 = np.intersect1d(k1, k5, assume_unique=True, return_indices=True)
                bj = b_all[m1][i1]
                b1, a1 = bv_all[m1][i1], avv_all[m1][i1]
                b5, a5 = bv_all[m5][i5], avv_all[m5][i5]
                ub, idx_b = np.unique(bj, return_index=True)
                ends_b = np.append(idx_b[1:], len(bj))
                for ui, b in enumerate(ub):
                    if not blk_has_close[b] or corrupt_blk[si, ei, b] or blk_close_ms[b] < bk_raw_ms:
                        continue
                    s0, s1 = int(idx_b[ui]), int(ends_b[ui])
                    b1s, a1s, b5s, a5s = b1[s0:s1], a1[s0:s1], b5[s0:s1], a5[s0:s1]
                    n_tot = len(b1s)
                    ok2 = (
                        np.isfinite(b1s) & np.isfinite(a1s) & np.isfinite(b5s) & np.isfinite(a5s)
                        & (b1s > 0.0) & (a1s > 0.0) & (b5s >= 0.98 * b1s) & (a5s >= 0.98 * a1s)
                    )
                    rb = np.maximum(b5s - b1s, 0.0)
                    ra = np.maximum(a5s - a1s, 0.0)
                    ok2 = ok2 & (rb > 0.0) & (ra > 0.0)
                    n_ok = int(np.sum(ok2))
                    if n_ok < 180 or (n_tot - n_ok) > 0.10 * n_tot:
                        continue
                    rm = (rb[ok2] - ra[ok2]) / (rb[ok2] + ra[ok2])
                    med_a = float(np.median(np.abs(rm)))
                    if float(np.ptp(rm)) <= 1e-12 * max(med_a, 1.0):
                        frz_b[b] = True
                        continue
                    cur_r[b] = float(np.median(rm))

            scan_frz = frz_b.copy()
            for b in range(2, n_blk):
                sl = cur_r[b - 2:b + 1]
                if np.all(np.isfinite(sl)):
                    ma = float(np.median(np.abs(sl)))
                    if float(np.ptp(sl)) <= 1e-12 * max(ma, 1.0):
                        scan_frz[b] = True
            cur_r[scan_frz] = np.nan
            raw_r[si, ei] = cur_r
            blk_frz[si, ei] = scan_frz

    return raw_r, blk_frz


def _ingest_m5_12h(ctx, close_df, g, kind):
    n_blk = g['n_blk']
    bar_close_ms = g['bar_close_ms']
    blk_close_ms = g['blk_close_ms']
    blk_start_ms = g['blk_start_ms']
    blk_has_close = g['blk_has_close']
    shift_ms = g['shift_ms']
    raw_ms = (BASE_OI_RAW_MS if kind == 'm5_oi' else BASE_BK_RAW_MS) + shift_ms

    out = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_blk), dtype=bool)
    mname = {'m5_oi': 'oi', 'm5_taker': 'taker_buy_sell_ratio', 'm5_global': 'global_account_ls_ratio'}[kind]
    df_m = ctx.metric(mname)
    if df_m is None or len(df_m) == 0:
        return out, frz
    df_m = df_m.reindex(close_df.index)
    for si, sym in enumerate(SYMBOLS):
        if sym not in df_m.columns:
            continue
        s_col = df_m[sym]
        nb = pd.notna(s_col).to_numpy(dtype=bool, copy=True)
        v = pd.to_numeric(s_col, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan, copy=True)
        hi_cap = 1e18 if kind == 'm5_oi' else 1000.0
        bad = nb & (~np.isfinite(v) | (v < 0.0) | (v > hi_cap))
        soft_z = nb & np.isfinite(v) & (v == 0.0)
        good = np.isfinite(v) & (v > 0.0) & (v <= hi_cap)
        if kind == 'm5_oi':
            for b in range(n_blk):
                if not blk_has_close[b] or blk_close_ms[b] < raw_ms:
                    continue
                i0 = int(np.searchsorted(bar_close_ms, blk_start_ms[b], side='right'))
                i1 = int(np.searchsorted(bar_close_ms, blk_close_ms[b], side='right'))
                if i1 <= i0 or np.any(bad[i0:i1]):
                    continue
                j36 = int(np.searchsorted(bar_close_ms, blk_close_ms[b] - 3 * BLK_MS, side='right'))
                gv36 = v[j36:i1][good[j36:i1]]
                if len(gv36) >= 6 and len(np.unique(np.round(gv36, 12))) < 3:
                    frz[si, b] = True
                    continue
                p_end = int(g['blk_close_bar'][b])
                p_prev = int(g['blk_close_bar'][b - 1]) if b > 0 else -1
                if p_end >= 0 and p_prev >= 0 and good[p_end] and good[p_prev]:
                    d = float(np.log(v[p_end] / v[p_prev]))
                    if abs(d) <= 0.50:
                        out[si, b] = d
        else:
            for b in range(n_blk):
                if not blk_has_close[b] or blk_close_ms[b] < raw_ms:
                    continue
                i0 = int(np.searchsorted(bar_close_ms, blk_start_ms[b], side='right'))
                i1 = int(np.searchsorted(bar_close_ms, blk_close_ms[b], side='right'))
                if i1 <= i0 or np.any(bad[i0:i1]):
                    continue
                n_nb = int(np.sum(nb[i0:i1]))
                n_sz = int(np.sum(soft_z[i0:i1]))
                if n_nb == 0 or n_sz > 0.10 * n_nb:
                    continue
                gv = v[i0:i1][good[i0:i1]]
                if len(gv) < 6:
                    continue
                j36 = int(np.searchsorted(bar_close_ms, blk_close_ms[b] - 3 * BLK_MS, side='right'))
                gv36 = v[j36:i1][good[j36:i1]]
                if len(gv36) >= 6 and len(np.unique(np.round(gv36, 12))) < 3:
                    frz[si, b] = True
                    continue
                if kind == 'm5_taker':
                    out[si, b] = float(np.mean(np.log(gv)))
                else:
                    out[si, b] = float(np.mean(-100.0 * gv / (1.0 + gv)))
    return out, frz


def _eval_oi_axis(si, eval_b, cfg, dc_12h, oi_frz, hr_stall, m5_oi, m5_frz, r_12h, blk_close_ms, shift_ms):
    h_oi = int(cfg['h_oi'])
    klen = 3 * h_oi + 1
    w0 = eval_b - 179
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan, np.nan
    oi_mean_ms = BASE_OI_MEAN_MS + shift_ms
    sl_ext = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    off = w0 - we0
    mean_ok = blk_close_ms[sl_ext] >= oi_mean_ms
    rms_floor = 0.08 / np.sqrt(float(h_oi) / 6.0)

    if cfg['oi_src'] == 'm5_oi':
        raw = m5_oi[si, sl_ext]
        frz = m5_frz[si, sl_ext]
        hd = np.isfinite(raw) | frz
        hd_m = _ema_reach(hd, h_oi, klen) & mean_ok
        if not (hd[-1] and hd_m[-1] and int(np.sum(hd[off:])) >= 90 and int(np.sum(hd_m[off:])) >= 90):
            return False, False, np.nan, np.nan
        lv = np.isfinite(raw) & (~frz)
        lv_m = _ema_reach(lv, h_oi, klen) & mean_ok
        if not (lv[-1] and lv_m[-1] and int(np.sum(lv[off:])) >= 90 and int(np.sum(lv_m[off:])) >= 90):
            return True, True, np.nan, np.nan
        sc = _winsor_scale_zero(raw[off:][lv[off:]], 0.001)
        u_ext = np.where(lv, 3.0 * np.tanh(raw / (3.0 * sc)), np.nan)
        m_ext = _ema_clip_free(u_ext, lv, h_oi, klen)
        m_ext[~mean_ok] = np.nan
        cm_m = np.isfinite(m_ext[off:])
        if not cm_m[-1] or int(np.sum(cm_m)) < 90:
            return True, True, np.nan, np.nan
        m90 = m_ext[off:][cm_m]
        if float(np.std(m90, ddof=1)) <= 1e-6:
            return True, True, np.nan, np.nan
        sc_m = max(float(np.sqrt(np.mean(m90 * m90))), rms_floor)
        m_cur = float(m_ext[-1])
        return True, False, float(cfg['oi_sign']) * (m_cur / sc_m), float(cfg['oi_sign']) * m_cur

    if cfg['oi_src'] == 'hb_core4':
        v_ids, min_v, req_coin, mode_w = [0, 1, 2, 3], 2, True, '50_50'
    elif cfg['oi_src'] == 'hb_coin3':
        v_ids, min_v, req_coin, mode_w = [1, 2, 3], 2, True, 'eq'
    else:
        v_ids, min_v, req_coin, mode_w = [0], 1, False, 'eq'

    subs = []
    for mask in range(1, 1 << len(v_ids)):
        sub = [v_ids[i] for i in range(len(v_ids)) if (mask >> i) & 1]
        if len(sub) >= min_v and ((not req_coin) or any(v >= 1 for v in sub)):
            subs.append(sub)
    subs.sort(key=lambda s: (-len(s), s))

    r_ext = r_12h[si, sl_ext]
    wd_ok = False
    for sub in subs:
        hd_j = np.ones(n_ext, dtype=bool)
        for v in sub:
            hd_j &= (np.isfinite(dc_12h[si, v, sl_ext]) | oi_frz[si, v, sl_ext] | hr_stall[si, v, sl_ext])
        if cfg['oi_orth']:
            hd_j &= np.isfinite(r_ext)
        hd_m = _ema_reach(hd_j, h_oi, klen) & mean_ok
        if hd_j[-1] and hd_m[-1] and int(np.sum(hd_j[off:])) >= 90 and int(np.sum(hd_m[off:])) >= 90:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan, np.nan

    for sub in subs:
        lv_j = np.ones(n_ext, dtype=bool)
        for v in sub:
            lv_j &= np.isfinite(dc_12h[si, v, sl_ext]) & (~oi_frz[si, v, sl_ext]) & (~hr_stall[si, v, sl_ext])
        if cfg['oi_orth']:
            lv_j &= np.isfinite(r_ext)
        lv_m = _ema_reach(lv_j, h_oi, klen) & mean_ok
        if not (lv_j[-1] and lv_m[-1] and int(np.sum(lv_j[off:])) >= 90 and int(np.sum(lv_m[off:])) >= 90):
            continue
        cm_r = lv_j[off:]
        if mode_w == '50_50' and (0 in sub) and any(v >= 1 for v in sub):
            coin_sub = [v for v in sub if v >= 1]
            w_v = {0: 0.5}
            for cv in coin_sub:
                w_v[cv] = 0.5 / len(coin_sub)
        else:
            w_v = {v: 1.0 / len(sub) for v in sub}
        u_pool = np.zeros(n_ext, dtype=np.float64)
        bad_v = False
        for v in sub:
            rv = dc_12h[si, v, sl_ext]
            rv90 = rv[off:][cm_r]
            if float(np.std(rv90, ddof=1)) <= 1e-9:
                bad_v = True
                break
            sc_v = _winsor_scale_zero(rv90, 0.001)
            u_pool += w_v[v] * np.where(lv_j, 3.0 * np.tanh(rv / (3.0 * sc_v)), 0.0)
        if bad_v:
            continue
        u_pool[~lv_j] = np.nan
        m_ext = _ema_clip_free(u_pool, lv_j, h_oi, klen)
        m_ext[~mean_ok] = np.nan
        cm_m = np.isfinite(m_ext[off:])
        if not cm_m[-1] or int(np.sum(cm_m)) < 90:
            continue
        m_phys_cur = float(m_ext[-1])
        if cfg['oi_orth']:
            sc_r = _winsor_scale_zero(r_ext[off:][cm_r], 0.002)
            ur_ext = np.where(lv_j, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
            mr_ext = _ema_clip_free(ur_ext, lv_j, h_oi, klen)
            ma_ext = _ema_clip_free(np.abs(ur_ext), lv_j, h_oi, klen)
            cm_m2 = cm_m & np.isfinite(mr_ext[off:]) & np.isfinite(ma_ext[off:])
            if not cm_m2[-1] or int(np.sum(cm_m2)) < 90:
                continue
            ok_gs, res_gs = _ols_2var_odd_gs(m_ext[off:][cm_m2], mr_ext[off:][cm_m2], ma_ext[off:][cm_m2], 2.0)
            if not ok_gs or float(np.std(res_gs, ddof=1)) <= 1e-6:
                continue
            sc_res = max(float(np.sqrt(np.mean(res_gs * res_gs))), rms_floor)
            z_cur = float(res_gs[-1]) / sc_res
            return True, False, float(cfg['oi_sign']) * z_cur, float(cfg['oi_sign']) * m_phys_cur
        m90 = m_ext[off:][cm_m]
        if float(np.std(m90, ddof=1)) <= 1e-6:
            continue
        sc_m = max(float(np.sqrt(np.mean(m90 * m90))), rms_floor)
        return True, False, float(cfg['oi_sign']) * (m_phys_cur / sc_m), float(cfg['oi_sign']) * m_phys_cur

    return True, True, np.nan, np.nan


def _eval_book_axis(si, eval_b, cfg, raw_bk, bk_frz, m5_aux, m5_aux_frz, g):
    h_bk = int(cfg['h_bk'])
    klen = 3 * h_bk + 1
    w0 = eval_b - 179
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    shift_ms = g['shift_ms']
    bk_mean_ms = BASE_BK_MEAN_MS + shift_ms
    sl_ext = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    off = w0 - we0
    mean_ok = g['blk_close_ms'][sl_ext] >= bk_mean_ms
    r_ext = g['r_12h'][si, sl_ext]
    bk_sgn = float(cfg['bk_sign'])

    if cfg['bk_src'] in ('kl_pos_mu', 'kl_neg_mu'):
        lv = np.isfinite(r_ext)
        lv_m = _ema_reach(lv, h_bk, klen) & mean_ok
        if not (lv[-1] and lv_m[-1] and int(np.sum(lv[off:])) >= 90 and int(np.sum(lv_m[off:])) >= 90):
            return False, False, np.nan
        r90 = r_ext[off:][lv[off:]]
        if float(np.std(r90, ddof=1)) <= 1e-12:
            return True, True, np.nan
        sc_r = _winsor_scale_zero(r90, 0.002)
        u_ext = np.where(lv, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
        m_ext = _ema_clip_free(u_ext, lv, h_bk, klen)
        m_ext[~mean_ok] = np.nan
        cm_m = np.isfinite(m_ext[off:])
        if not cm_m[-1] or int(np.sum(cm_m)) < 90:
            return True, True, np.nan
        m90 = m_ext[off:][cm_m]
        sc_m = max(float(np.sqrt(np.mean(m90 * m90))), 0.04)
        sgn = (1.0 if cfg['bk_src'] == 'kl_pos_mu' else -1.0) * bk_sgn
        return True, False, sgn * float(m_ext[-1]) / sc_m

    if cfg['bk_src'] in ('m5_taker', 'm5_global'):
        raw = m5_aux[si, sl_ext]
        frz = m5_aux_frz[si, sl_ext]
        hd = np.isfinite(raw) | frz
        hd_m = _ema_reach(hd, h_bk, klen) & mean_ok
        if not (hd[-1] and hd_m[-1] and int(np.sum(hd[off:])) >= 90 and int(np.sum(hd_m[off:])) >= 90):
            return False, False, np.nan
        lv = np.isfinite(raw) & (~frz)
        lv_m = _ema_reach(lv, h_bk, klen) & mean_ok
        if not (lv[-1] and lv_m[-1] and int(np.sum(lv[off:])) >= 90 and int(np.sum(lv_m[off:])) >= 90):
            return True, True, np.nan
        raw90 = raw[off:][lv[off:]]
        if float(np.std(raw90, ddof=1)) <= 1e-9:
            return True, True, np.nan
        if cfg['bk_src'] == 'm5_taker':
            sc = _winsor_scale_zero(raw90, 0.005)
            u_ext = np.where(lv, 3.0 * np.tanh(raw / (3.0 * sc)), np.nan)
        else:
            med, sc = _winsor_scale_med(raw90, 0.25)
            u_ext = np.where(lv, 3.0 * np.tanh((raw - med) / (3.0 * sc)), np.nan)
        m_ext = _ema_clip_free(u_ext, lv, h_bk, klen)
        m_ext[~mean_ok] = np.nan
        cm_m = np.isfinite(m_ext[off:])
        if not cm_m[-1] or int(np.sum(cm_m)) < 90:
            return True, True, np.nan
        m90 = m_ext[off:][cm_m]
        sc_m = max(float(np.sqrt(np.mean(m90 * m90))), 0.15)
        return True, False, bk_sgn * float(m_ext[-1]) / sc_m

    if cfg['bk_src'] == 'hb_bin2':
        v_ids, min_v = [0, 1], int(cfg['min_v_bk'])
    elif cfg['bk_src'] == 'hb_spot_only':
        v_ids, min_v = [0], 1
    else:
        v_ids, min_v = [1], 1

    subs = []
    for mask in range(1, 1 << len(v_ids)):
        sub = [v_ids[i] for i in range(len(v_ids)) if (mask >> i) & 1]
        if len(sub) >= min_v:
            subs.append(sub)
    subs.sort(key=lambda s: (-len(s), s))

    need_ret = cfg['ret_orth'] != 'none'
    need_rv = cfg['ret_orth'] == 'vol_gs'
    rv_ext = g['rv_24h'][si, sl_ext]
    rv_f = g['rv_frz'][si, sl_ext]

    wd_ok = False
    for sub in subs:
        hd_j = np.ones(n_ext, dtype=bool)
        for v in sub:
            hd_j &= (np.isfinite(raw_bk[si, v, sl_ext]) | bk_frz[si, v, sl_ext])
        if need_ret:
            hd_j &= np.isfinite(r_ext)
        if need_rv:
            hd_j &= (np.isfinite(rv_ext) | rv_f)
        hd_m = _ema_reach(hd_j, h_bk, klen) & mean_ok
        if hd_j[-1] and hd_m[-1] and int(np.sum(hd_j[off:])) >= 90 and int(np.sum(hd_m[off:])) >= 90:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan

    for sub in subs:
        lv_j = np.ones(n_ext, dtype=bool)
        for v in sub:
            lv_j &= np.isfinite(raw_bk[si, v, sl_ext]) & (~bk_frz[si, v, sl_ext])
        if need_ret:
            lv_j &= np.isfinite(r_ext)
        if need_rv:
            lv_j &= np.isfinite(rv_ext) & (~rv_f)
        lv_m = _ema_reach(lv_j, h_bk, klen) & mean_ok
        if not (lv_j[-1] and lv_m[-1] and int(np.sum(lv_j[off:])) >= 90 and int(np.sum(lv_m[off:])) >= 90):
            continue
        cm_r = lv_j[off:]
        mu_ext = None
        mrv_ext = None
        if need_ret:
            sc_r = _winsor_scale_zero(r_ext[off:][cm_r], 0.002)
            ur_ext = np.where(lv_j, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
            mu_ext = _ema_clip_free(ur_ext, lv_j, h_bk, klen)
            mu_ext[~mean_ok] = np.nan
            if need_rv:
                med_rv, sc_rv = _winsor_scale_med(rv_ext[off:][cm_r], 0.05)
                zrv_ext = np.where(lv_j, 3.0 * np.tanh((rv_ext - med_rv) / (3.0 * sc_rv)), np.nan)
                mrv_ext = _ema_clip_free(zrv_ext, lv_j, h_bk, klen)
                mrv_ext[~mean_ok] = np.nan

        z_list = []
        cm_m = np.ones(180, dtype=bool)
        mr_map = {}
        for v in sub:
            mr_v = _ema_clip_free(raw_bk[si, v, sl_ext], lv_j, h_bk, klen)
            mr_v[~mean_ok] = np.nan
            mr_map[v] = mr_v[off:]
            cm_m &= np.isfinite(mr_v[off:])
        if need_ret:
            cm_m &= np.isfinite(mu_ext[off:])
        if need_rv:
            cm_m &= np.isfinite(mrv_ext[off:])
        if not cm_m[-1] or int(np.sum(cm_m)) < 90:
            continue

        ux_d = None
        dx = 0.0
        if need_ret:
            mx90 = mu_ext[off:][cm_m]
            med_x, sc_x = _winsor_scale_med(mx90, 0.005)
            ux = 3.0 * np.tanh((mx90 - med_x) / (3.0 * sc_x))
            ux_d = ux - float(np.mean(ux))
            dx = float(np.dot(ux_d, ux_d))
            if dx <= 1e-12:
                continue

        bad_v = False
        for v in sub:
            my90 = mr_map[v][cm_m]
            if float(np.std(my90, ddof=1)) <= 1e-9:
                bad_v = True
                break
            med_y, sc_y = _winsor_scale_med(my90, 0.005)
            uy = 3.0 * np.tanh((my90 - med_y) / (3.0 * sc_y))
            if cfg['ret_orth'] == 'none':
                e_v = uy - float(np.mean(uy))
            elif cfg['ret_orth'] == 'linear':
                uy_d = uy - float(np.mean(uy))
                b_ols = float(np.clip(float(np.dot(uy_d, ux_d)) / dx, -2.0, 2.0))
                e_v = uy_d - b_ols * ux_d
            elif cfg['ret_orth'] == 'cubic_gs':
                ok_gs, e_v = _ols_2var_gs(uy, ux_d, ux_d * np.abs(ux_d), 2.0)
                if not ok_gs:
                    bad_v = True
                    break
            else:
                zrv90 = mrv_ext[off:][cm_m]
                ok_gs, e_v = _ols_2var_gs(uy, ux_d, ux_d * (zrv90 - float(np.mean(zrv90))), 2.0)
                if not ok_gs:
                    bad_v = True
                    break
            if float(np.std(e_v, ddof=1)) <= 1e-9:
                bad_v = True
                break
            sc_e = _winsor_scale_zero(e_v, 0.25)
            z_list.append(3.0 * np.tanh(e_v / (3.0 * sc_e)))
        if bad_v:
            continue
        mu_z = np.mean(np.vstack(z_list), axis=0)
        if float(np.std(mu_z, ddof=1)) <= 1e-6:
            continue
        sc_z = max(float(np.sqrt(np.mean(mu_z * mu_z))), 0.15)
        return True, False, bk_sgn * (float(mu_z[-1]) / sc_z)

    return True, True, np.nan


def _eval_kl_w180_rvol(si, eval_b, g):
    h = 6
    klen = 3 * h + 1
    w0 = eval_b - 359
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    sl_ext = slice(we0, eval_b + 1)
    off = w0 - we0
    mean_ok = g['blk_close_ms'][sl_ext] >= (BASE_RV_MEAN_MS + g['shift_ms'])
    r_ext = g['r_12h'][si, sl_ext]
    rv_ext = g['rv_24h'][si, sl_ext]
    rv_f = g['rv_frz'][si, sl_ext]
    hd = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rv_f)
    hd_m = _ema_reach(hd, h, klen) & mean_ok
    if not (hd[-1] and hd_m[-1] and int(np.sum(hd[off:])) >= 180 and int(np.sum(hd_m[off:])) >= 180):
        return False, False, np.nan
    lv = np.isfinite(r_ext) & np.isfinite(rv_ext) & (~rv_f)
    lv_m = _ema_reach(lv, h, klen) & mean_ok
    if not (lv[-1] and lv_m[-1] and int(np.sum(lv[off:])) >= 180 and int(np.sum(lv_m[off:])) >= 180):
        return True, True, np.nan
    cm_r = lv[off:]
    sc_r = _winsor_scale_zero(r_ext[off:][cm_r], 0.002)
    med_rv, sc_rv = _winsor_scale_med(rv_ext[off:][cm_r], 0.05)
    z_rv = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
    w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
    q_ext = np.where(lv, np.tanh(r_ext / (2.0 * sc_r)) * w_rv, np.nan)
    m_ext = _ema_clip_free(q_ext, lv, h, klen)
    m_ext[~mean_ok] = np.nan
    cm_m = np.isfinite(m_ext[off:])
    if not cm_m[-1] or int(np.sum(cm_m)) < 180:
        return True, True, np.nan
    m180 = m_ext[off:][cm_m]
    sc_m = max(float(np.sqrt(np.mean(m180 * m180))), 0.04)
    return True, False, float(m_ext[-1]) / sc_m


def _run(ctx, params):
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)

    prof = 'p01'
    if isinstance(params, dict) and params.get('profile') is not None:
        prof = str(params['profile'])
    cfgs = _profiles()
    if prof not in cfgs:
        raise ValueError(f'Unknown profile: {prof}')
    cfg = cfgs[prof]

    g = _build_dense_1h(close_df, cfg['shift_h'])
    n_bars = len(g['bar_close_ms'])
    n_blk = g['n_blk']
    shift_ms = g['shift_ms']
    active_start_ms = BASE_ACTIVE_MS + shift_ms

    dc_12h = None
    oi_frz = None
    hr_stall = None
    m5_oi = None
    m5_oi_frz = None
    if cfg['oi_src'] in ('hb_core4', 'hb_coin3', 'hb_usdtm_only'):
        do_12h, oi_frz, oi_1h, hr_frz = _ingest_hb_oi(ctx, g)
        dc_12h, _, hr_stall = _compute_dc_12h_snapped(do_12h, oi_1h, hr_frz, g)
        del do_12h, oi_1h, hr_frz
    elif cfg['oi_src'] == 'm5_oi':
        m5_oi, m5_oi_frz = _ingest_m5_12h(ctx, close_df, g, 'm5_oi')

    raw_bk = None
    bk_frz = None
    m5_aux = None
    m5_aux_frz = None
    if cfg['bk_src'] in ('hb_bin2', 'hb_spot_only', 'hb_perp_only'):
        raw_bk, bk_frz = _ingest_hb_bid_ask(ctx, g, cfg['band'])
    elif cfg['bk_src'] in ('m5_taker', 'm5_global'):
        m5_aux, m5_aux_frz = _ingest_m5_12h(ctx, close_df, g, cfg['bk_src'])

    close_bar_to_blk = {int(g['blk_close_bar'][b]): b for b in range(n_blk) if g['blk_has_close'][b]}
    max_hold_ms = (4 + int(cfg['delay_b'])) * BLK_MS
    out_w = np.zeros((n_bars, 2), dtype=np.float64)

    for si in range(2):
        dir_st = 0
        locked_w = 0.0
        locked_sig = np.nan
        last_valid_ts = None
        wave_active = False
        wave_start_ts = None
        wave_entered = False
        oi_last_ok_ts = None

        for i in range(n_bars):
            hi = int(g['h_idx'][i])
            ts_now = int(g['bar_close_ms'][i])
            px_now = float(g['px_1h'][si, hi])
            sig_now = float(g['sig_eff'][si, hi])
            fresh_act = False

            if not np.isfinite(px_now) or px_now <= 0.0:
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                wave_active = False
                wave_start_ts = None
                wave_entered = False
                oi_last_ok_ts = None
                out_w[i, si] = 0.0
                continue

            flushed_outage = False
            if dir_st != 0 and (last_valid_ts is None or (ts_now - last_valid_ts) > max_hold_ms):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                flushed_outage = True
                fresh_act = True
            if wave_active and (oi_last_ok_ts is None or (ts_now - oi_last_ok_ts) > max_hold_ms):
                wave_active = False
                wave_start_ts = None
                wave_entered = False
                oi_last_ok_ts = None

            if i in close_bar_to_blk:
                bi = close_bar_to_blk[i]
                eval_b = bi - int(cfg['delay_b'])
                pflat = bool(g['px_flat_24h'][si, hi])
                if pflat:
                    if dir_st != 0:
                        fresh_act = True
                    dir_st = 0
                    locked_w = 0.0
                    locked_sig = np.nan
                    last_valid_ts = None
                    wave_active = False
                    wave_start_ts = None
                    wave_entered = False
                    oi_last_ok_ts = None
                elif cfg['mode'] in ('book_osc', 'kl_w180_rvol'):
                    if ts_now >= active_start_ms:
                        if cfg['mode'] == 'book_osc':
                            ok_s, fl_s, z_s = _eval_book_axis(si, eval_b, cfg, raw_bk, bk_frz, m5_aux, m5_aux_frz, g)
                        else:
                            ok_s, fl_s, z_s = _eval_kl_w180_rvol(si, eval_b, g)
                        if ok_s and fl_s:
                            if dir_st != 0:
                                fresh_act = True
                            dir_st = 0
                            locked_w = 0.0
                            locked_sig = np.nan
                            last_valid_ts = None
                        elif ok_s and np.isfinite(z_s):
                            last_valid_ts = ts_now
                            prev_dir = dir_st
                            th_e = float(cfg['th_bk'])
                            if prev_dir == 1 and z_s <= 0.0:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                fresh_act = True
                            elif prev_dir == -1 and z_s >= 0.0:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                fresh_act = True
                            if prev_dir == 0 and dir_st == 0 and (not flushed_outage) and np.isfinite(sig_now):
                                if z_s >= th_e:
                                    eff = max(sig_now, 0.15)
                                    dir_st = 1
                                    locked_w = min(0.175, 0.06 / eff)
                                    locked_sig = eff
                                    fresh_act = True
                                elif z_s <= -th_e:
                                    eff = max(sig_now, 0.15)
                                    dir_st = -1
                                    locked_w = min(0.175, 0.06 / eff)
                                    locked_sig = eff
                                    fresh_act = True
                else:
                    oi_v, oi_fl, z_oi, m_oi = _eval_oi_axis(
                        si, eval_b, cfg, dc_12h, oi_frz, hr_stall, m5_oi, m5_oi_frz,
                        g['r_12h'], g['blk_close_ms'], shift_ms
                    )
                    oi_ok = oi_v and (not oi_fl) and np.isfinite(z_oi) and np.isfinite(m_oi)
                    if oi_v and oi_fl:
                        wave_active = False
                        wave_start_ts = None
                        wave_entered = False
                        oi_last_ok_ts = None
                    elif oi_ok:
                        oi_last_ok_ts = ts_now
                        if wave_active and (z_oi <= float(cfg['th_oi_rearm']) or m_oi <= 0.0):
                            wave_active = False
                            wave_start_ts = None
                            wave_entered = False
                        if (not wave_active) and (z_oi >= float(cfg['th_oi']) and m_oi > 0.0):
                            wave_active = True
                            wave_start_ts = ts_now
                            wave_entered = False

                    if ts_now >= active_start_ms:
                        bk_v, bk_fl, z_bk = _eval_book_axis(si, eval_b, cfg, raw_bk, bk_frz, m5_aux, m5_aux_frz, g)
                        bk_ok = bk_v and (not bk_fl) and np.isfinite(z_bk)
                        sig_valid = oi_ok and bk_ok
                        if (oi_v and oi_fl) or (bk_v and bk_fl):
                            if dir_st != 0:
                                fresh_act = True
                            dir_st = 0
                            locked_w = 0.0
                            locked_sig = np.nan
                            last_valid_ts = None
                        else:
                            if sig_valid:
                                last_valid_ts = ts_now
                            prev_dir = dir_st
                            if prev_dir != 0:
                                ex_oi = oi_ok and (z_oi <= 0.0 or m_oi <= 0.0)
                                ex_bk = bk_ok and (prev_dir * z_bk <= float(cfg['th_flip']))
                                if cfg['exit_mode'] == 'dual':
                                    do_exit = ex_oi or ex_bk
                                elif cfg['exit_mode'] == 'oi_only':
                                    do_exit = ex_oi
                                else:
                                    do_exit = ex_bk
                                if do_exit:
                                    dir_st = 0
                                    locked_w = 0.0
                                    locked_sig = np.nan
                                    fresh_act = True

                            if cfg['cont_oi_gate']:
                                oi_gate_ok = oi_ok and (z_oi >= float(cfg['th_oi'])) and (m_oi > 0.0)
                            else:
                                if wave_active and wave_start_ts is not None:
                                    cal_age = (ts_now - wave_start_ts) // BLK_MS
                                else:
                                    cal_age = -1
                                oi_gate_ok = (
                                    wave_active and (0 <= cal_age <= int(cfg['max_onset_age']))
                                    and (not wave_entered)
                                    and oi_ok and (z_oi >= float(cfg['th_oi_entry'])) and (m_oi > 0.0)
                                )

                            if (
                                prev_dir == 0 and dir_st == 0 and (not flushed_outage)
                                and sig_valid and np.isfinite(sig_now) and oi_gate_ok
                            ):
                                th_bk = float(cfg['th_bk'])
                                if z_bk >= th_bk:
                                    eff = max(sig_now, 0.15)
                                    dir_st = 1
                                    locked_w = min(0.175, 0.06 / eff)
                                    locked_sig = eff
                                    if cfg['single_per_wave']:
                                        wave_entered = True
                                    fresh_act = True
                                elif z_bk <= -th_bk:
                                    eff = max(sig_now, 0.15)
                                    dir_st = -1
                                    locked_w = min(0.175, 0.06 / eff)
                                    locked_sig = eff
                                    if cfg['single_per_wave']:
                                        wave_entered = True
                                    fresh_act = True

            if dir_st != 0 and (last_valid_ts is None or (ts_now - last_valid_ts) >= max_hold_ms):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                fresh_act = True
            if wave_active and (oi_last_ok_ts is None or (ts_now - oi_last_ok_ts) >= max_hold_ms):
                wave_active = False
                wave_start_ts = None
                wave_entered = False
                oi_last_ok_ts = None

            if dir_st != 0 and (not fresh_act) and np.isfinite(sig_now):
                eff_now = max(sig_now, 0.15)
                if eff_now >= 1.50 * locked_sig:
                    locked_w = min(locked_w, min(0.175, 0.06 / eff_now), locked_w * (locked_sig / eff_now))
                    locked_sig = eff_now

            out_w[i, si] = float(dir_st) * locked_w

    gross = np.abs(out_w[:, 0]) + np.abs(out_w[:, 1])
    over = gross > 1.0
    if np.any(over):
        out_w[over] /= gross[over, None]

    if cfg['post_tx'] == 'long_only':
        out_w = np.where(out_w > 0.0, out_w, 0.0)
    elif cfg['post_tx'] == 'short_only':
        out_w = np.where(out_w < 0.0, out_w, 0.0)

    return pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)


def target_weights(ctx, params=None):
    with np.errstate(invalid='ignore', divide='ignore', over='ignore'):
        return _run(ctx, params)
