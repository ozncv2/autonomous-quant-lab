import itertools
import math

import numpy as np
import pandas as pd

TIMEFRAME = '1h'
SYMBOLS = ['BTCUSDT', 'ETHUSDT']
LEVERAGE = 1.0
DATASETS = ['hb_liq_levels_size', 'hb_liq_levels_count', 'metrics_5m']

BAR_MS = 3600000
BLK_MS = 43200000
BUF_1H_MS = 3600000
CHUNK_ROWS = 2000000

BYBIT_RESET_MS = 1740096000000
BASE_RAW_MS = 1704499200000
BASE_MEAN_MS = 1706572800000
BASE_WAVE_WARM_MS = 1714435200000
BASE_ACT_MS = 1716595200000
BASE_RV_RAW_MS = 1698969600000
BASE_RV_MEAN_MS = 1699747200000

FLOOR_C = 0.02
FLOOR_RMS_STOCK = 0.25
FLOOR_RMS_RET = 0.04
FLOOR_RMS_PAIR = 0.10

CORE3_LL = ('binance_perp_stable', 'bybit_perp_coin', 'binance_perp_coin')
COIN2_LL = ('bybit_perp_coin', 'binance_perp_coin')
NO_BYB_LL = ('binance_perp_stable', 'binance_perp_coin')
SOLO_LIN = ('binance_perp_stable',)
SOLO_BYB = ('bybit_perp_coin',)
SOLO_BNC = ('binance_perp_coin',)
LINEAR_V = 'binance_perp_stable'


def _hb_cfg(**overrides):
    cfg = {
        'kind': 'hb',
        'feat': 'conc',
        'h': 8,
        'delay': 0,
        'shift_h': 6,
        'venues': CORE3_LL,
        'pool': '50_50',
        'min_v': 2,
        'req_coin': True,
        'use_med_center': True,
        'th_in': 1.0,
        'th_out': 0.0,
        'gate': 'none',
        'exit_mode': 'osc',
        'shell': 'dir',
        'orth': False,
        'sgn': 1.0,
        'leg': 'both',
    }
    cfg.update(overrides)
    return cfg


def _profile_cfg():
    return {
        'p01': _hb_cfg(),
        'p02': _hb_cfg(h=12),
        'p03': _hb_cfg(h=5),
        'p04': _hb_cfg(delay=1),
        'p05': _hb_cfg(delay=2),
        'p06': _hb_cfg(kind='m5_glob', sgn=-1.0),
        'p07': _hb_cfg(kind='m5_top_pa', sgn=1.0),
        'p08': _hb_cfg(kind='kl_ret', use_med_center=False, sgn=1.0),
        'p09': _hb_cfg(kind='kl_rvol_w180', h=6, use_med_center=False, sgn=1.0),
        'p10': _hb_cfg(kind='kl_ret', use_med_center=False, sgn=-1.0),
        'p11': _hb_cfg(feat='l_size', sgn=1.0),
        'p12': _hb_cfg(feat='l_cnt', sgn=-1.0),
        'p13': _hb_cfg(feat='lin_gap', sgn=1.0),
        'p14': _hb_cfg(shell='beta_pair'),
        'p15': _hb_cfg(th_out=0.25),
        'p16': _hb_cfg(gate='ntot_ge_025'),
        'p17': _hb_cfg(gate='coh_ge_050'),
        'p18': _hb_cfg(use_med_center=False),
        'p19': _hb_cfg(feat='conc_vel', h=16, use_med_center=False),
        'p20': _hb_cfg(exit_mode='trail_flip_5d'),
        'p21': _hb_cfg(orth=True),
        'p22': _hb_cfg(sgn=-1.0),
        'p23': _hb_cfg(venues=COIN2_LL, pool='eq', min_v=1, req_coin=True),
        'p24': _hb_cfg(venues=SOLO_LIN, pool='eq', min_v=1, req_coin=False),
        'p25': _hb_cfg(venues=SOLO_BYB, pool='eq', min_v=1, req_coin=True),
        'p26': _hb_cfg(venues=SOLO_BNC, pool='eq', min_v=1, req_coin=True),
        'p27': _hb_cfg(venues=NO_BYB_LL, pool='50_50', min_v=2, req_coin=True),
        'p28': _hb_cfg(shift_h=0),
        'p29': _hb_cfg(leg='long_only'),
        'p30': _hb_cfg(leg='short_only'),
    }


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if bool(np.asarray(pd.isna(idx)).any()):
        raise ValueError('NaT/NA timestamp in close index')
    if pd.api.types.is_integer_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.int64)
    dt = pd.DatetimeIndex(idx)
    if dt.tz is not None:
        dt = dt.tz_convert('UTC').tz_localize(None)
    return np.asarray((dt - pd.Timestamp('1970-01-01')) // pd.Timedelta(milliseconds=1), dtype=np.int64)


def _code_lut(series, allowed):
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy(copy=False)
        cats = series.cat.categories
    else:
        raw, cats = pd.factorize(series, sort=False)
        codes = np.asarray(raw)
    lut = np.full(len(cats) + 1, -1, dtype=np.int64)
    for i, c in enumerate(cats):
        key = str(c).strip()
        if key in allowed:
            lut[i] = allowed[key]
    return codes, lut


def _map_chunk(codes_c, lut):
    n_u = len(lut) - 1
    c64 = codes_c.astype(np.int64)
    m_ok = (c64 >= 0) & (c64 < n_u)
    safe = np.where(m_ok, c64, n_u)
    return lut[safe]


def _col_source(series):
    dt = series.dtype
    if isinstance(dt, np.dtype) and dt.kind in 'iuf':
        return series.to_numpy(copy=False), True
    return series, False


def _col_chunk(src, is_arr, st, en, loc):
    if is_arr:
        v = src[st:en][loc].astype(np.float64)
        return v, np.isinf(v)
    s = src.iloc[st:en].iloc[loc]
    v = pd.to_numeric(s, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
    nn = s.notna().to_numpy(dtype=bool)
    return v, (nn & (~np.isfinite(v))) | np.isinf(v)


def _winsor_upper(arr):
    pos = arr[arr > 0.0]
    n_p = len(pos)
    if n_p >= 10:
        k = max(1, int(0.005 * n_p))
        cap = float(np.partition(pos, n_p - 1 - k)[n_p - 1 - k])
        return np.minimum(arr, cap)
    if n_p >= 2:
        med_p = float(np.median(pos))
        if med_p > 0.0:
            return np.minimum(arr, 100.0 * med_p)
    return arr


def _winsor_mad_scale(arr, floor_val, ref_zero=False):
    x = arr[np.isfinite(arr)]
    if len(x) < 2:
        return np.nan
    if ref_zero:
        mad_s = 1.4826 * float(np.median(np.abs(x)))
    else:
        med = float(np.median(x))
        mad_s = 1.4826 * float(np.median(np.abs(x - med)))
    q05, q95 = np.quantile(x, [0.05, 0.95])
    xw = np.clip(x, q05, q95)
    sd_w = float(np.std(xw, ddof=1)) if len(xw) >= 2 else 0.0
    return max(mad_s, 0.5 * sd_w, float(floor_val))


def _ema_weights(h, klen=None):
    lam = 2.0 ** (-1.0 / float(h))
    ln = (3 * int(h) + 1) if klen is None else int(klen)
    w = lam ** np.arange(ln, dtype=np.float64)
    return w, float(np.sum(w))


def _ema_clip_free(x_ext, h, klen=None):
    w, w_tot = _ema_weights(h, klen=klen)
    fin = np.isfinite(x_ext)
    xv = np.where(fin, x_ext, 0.0)
    fv = fin.astype(np.float64)
    num = np.convolve(xv, w, mode='full')[: len(x_ext)]
    den = np.convolve(fv, w, mode='full')[: len(x_ext)]
    ok = fin & (den >= 0.50 * w_tot)
    out = np.full(len(x_ext), np.nan, dtype=np.float64)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(mask_ext, h, klen=None):
    w, w_tot = _ema_weights(h, klen=klen)
    fv = mask_ext.astype(np.float64)
    den = np.convolve(fv, w, mode='full')[: len(mask_ext)]
    return mask_ext & (den >= 0.50 * w_tot)


def _dedup_2key_last(b_arr, av_arr, ts_arr):
    n = len(b_arr)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    mono = bool(
        np.all(
            (b_arr[1:] > b_arr[:-1])
            | ((b_arr[1:] == b_arr[:-1]) & (av_arr[1:] > av_arr[:-1]))
            | ((b_arr[1:] == b_arr[:-1]) & (av_arr[1:] == av_arr[:-1]) & (ts_arr[1:] >= ts_arr[:-1]))
        )
    )
    order = np.arange(n, dtype=np.int64) if mono else np.lexsort((ts_arr, av_arr, b_arr))
    bs = b_arr[order]
    avs = av_arr[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (bs[:-1] != bs[1:]) | (avs[:-1] != avs[1:])
    keep[-1] = True
    return order[keep]


def _dedup_b_ts_last(b_arr, ts_arr, av_arr):
    n = len(b_arr)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    order = np.lexsort((av_arr, ts_arr, b_arr))
    bs = b_arr[order]
    tss = ts_arr[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (bs[:-1] != bs[1:]) | (tss[:-1] != tss[1:])
    keep[-1] = True
    return order[keep]


def _stream_liq_level_table(df, col_l, col_s, bar_close_ms, block_cids, block_has_close, raw_start_ms, shift_ms, venues):
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {v: i for i, v in enumerate(venues)}
    var_map = {'none': 0}
    n_s, n_v, n_b = len(SYMBOLS), len(venues), len(block_cids)
    corrupt = np.zeros((n_s, n_v, n_b), dtype=bool)
    buckets = [[[] for _ in range(n_v)] for _ in range(n_s)]
    if df is None or len(df) == 0 or n_b == 0 or len(bar_close_ms) == 0:
        return buckets, corrupt
    need = ('symbol', 'exchange', 'variant', 'ts', 'available_ts', col_l, col_s)
    if any(c not in df.columns for c in need):
        return buckets, corrupt
    max_close_ms = int(bar_close_ms[-1])
    min_cid = int(block_cids[0])
    n_close = len(bar_close_ms)
    n_tot = len(df)
    max_ts_bit = 1 << 43
    s_codes, s_lut = _code_lut(df['symbol'], sym_map)
    e_codes, e_lut = _code_lut(df['exchange'], ex_map)
    v_codes, v_lut = _code_lut(df['variant'], var_map)
    ts_src, ts_isarr = _col_source(df['ts'])
    av_src, av_isarr = _col_source(df['available_ts'])
    l_src, l_isarr = _col_source(df[col_l])
    s_src, s_isarr = _col_source(df[col_s])
    for start in range(0, n_tot, CHUNK_ROWS):
        stop = min(start + CHUNK_ROWS, n_tot)
        sc = _map_chunk(s_codes[start:stop], s_lut)
        ec = _map_chunk(e_codes[start:stop], e_lut)
        vc = _map_chunk(v_codes[start:stop], v_lut)
        m = (sc >= 0) & (ec >= 0) & (vc >= 0)
        if not np.any(m):
            continue
        loc = np.flatnonzero(m)
        ts_num, _ = _col_chunk(ts_src, ts_isarr, start, stop, loc)
        av_num, _ = _col_chunk(av_src, av_isarr, start, stop, loc)
        t_ok = np.isfinite(ts_num) & np.isfinite(av_num) & (ts_num > 0.0) & (av_num >= ts_num)
        if not np.any(t_ok):
            continue
        ts_i = ts_num[t_ok].astype(np.int64)
        av_i = av_num[t_ok].astype(np.int64)
        eff_av = np.maximum(av_i, ts_i + BUF_1H_MS)
        in_rng = (eff_av <= max_close_ms) & (ts_i < max_ts_bit)
        if not np.any(in_rng):
            continue
        ts_i = ts_i[in_rng]
        eff_av = eff_av[in_rng]
        loc2 = loc[t_ok][in_rng]
        sc_t = sc[loc2]
        ec_t = ec[loc2]
        pos = np.searchsorted(bar_close_ms, eff_av, side='left')
        pos_c = np.minimum(pos, n_close - 1)
        b_cid_bar = (bar_close_ms[pos_c] - shift_ms - 1) // BLK_MS + 1
        b_cid_row = (eff_av - shift_ms - 1) // BLK_MS + 1
        same_b = (pos < n_close) & (b_cid_bar == b_cid_row) & (bar_close_ms[pos_c] >= eff_av)
        bi = b_cid_row - min_cid
        in_b = same_b & (bi >= 0) & (bi < n_b)
        if not np.any(in_b):
            continue
        bi_in = bi[in_b]
        valid_b = block_has_close[bi_in] & ((block_cids[bi_in] * BLK_MS + shift_ms) >= raw_start_ms)
        if not np.any(valid_b):
            continue
        idx_v = np.flatnonzero(in_b)[valid_b]
        loc3 = loc2[idx_v]
        bi_v = bi_in[valid_b].astype(np.int64)
        sc_v = sc_t[idx_v]
        ec_v = ec_t[idx_v]
        ts_v = ts_i[idx_v]
        av_v = eff_av[idx_v]
        nl, bad_l = _col_chunk(l_src, l_isarr, start, stop, loc3)
        ns, bad_s = _col_chunk(s_src, s_isarr, start, stop, loc3)
        bad = bad_l | bad_s
        if np.any(bad):
            corrupt[sc_v[bad], ec_v[bad], bi_v[bad]] = True
        for si in range(n_s):
            ms = sc_v == si
            if not np.any(ms):
                continue
            for vi in range(n_v):
                mk = ms & (ec_v == vi)
                if np.any(mk):
                    buckets[si][vi].append((bi_v[mk], av_v[mk], ts_v[mk], nl[mk], ns[mk]))
    return buckets, corrupt


def _ingest_liq_levels(ctx, bar_close_ms, block_cids, block_start_ms, block_close_ms, block_has_close, raw_start_ms, shift_ms, venues):
    n_s, n_v, n_b = len(SYMBOLS), len(venues), len(block_cids)
    size_df = ctx.hyblock('hb_liq_levels_size')
    sz_bkt, sz_cor = _stream_liq_level_table(
        size_df, 'long_liq_level_size', 'short_liq_level_size',
        bar_close_ms, block_cids, block_has_close, raw_start_ms, shift_ms, venues
    )
    del size_df
    cnt_df = ctx.hyblock('hb_liq_levels_count')
    ct_bkt, ct_cor = _stream_liq_level_table(
        cnt_df, 'long_liq_level_count', 'short_liq_level_count',
        bar_close_ms, block_cids, block_has_close, raw_start_ms, shift_ms, venues
    )
    del cnt_df
    corrupt = sz_cor | ct_cor
    eps = 0.05
    raw_conc = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    raw_ls = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    raw_ln = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    raw_lin = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    raw_ntot = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    blk_frz = np.zeros((n_s, n_v, n_b), dtype=bool)
    ntot_frz = np.zeros((n_s, n_v, n_b), dtype=bool)
    for si in range(n_s):
        for vi in range(n_v):
            if (not sz_bkt[si][vi]) or (not ct_bkt[si][vi]):
                continue
            sb = np.concatenate([x[0] for x in sz_bkt[si][vi]])
            sav = np.concatenate([x[1] for x in sz_bkt[si][vi]])
            sts = np.concatenate([x[2] for x in sz_bkt[si][vi]])
            sl = np.concatenate([x[3] for x in sz_bkt[si][vi]])
            ss = np.concatenate([x[4] for x in sz_bkt[si][vi]])
            sz_bkt[si][vi] = []
            ks = _dedup_2key_last(sb, sav, sts)
            sb, sav, sts, sl, ss = sb[ks], sav[ks], sts[ks], sl[ks], ss[ks]
            s_nb = ~(np.isnan(sl) & np.isnan(ss))
            sb, sav, sts, sl, ss = sb[s_nb], sav[s_nb], sts[s_nb], sl[s_nb], ss[s_nb]
            sl = np.where(np.isnan(sl), 0.0, np.abs(sl))
            ss = np.where(np.isnan(ss), 0.0, np.abs(ss))
            ks2 = _dedup_b_ts_last(sb, sts, sav)
            sb, sts, sl, ss = sb[ks2], sts[ks2], sl[ks2], ss[ks2]
            cb = np.concatenate([x[0] for x in ct_bkt[si][vi]])
            cav = np.concatenate([x[1] for x in ct_bkt[si][vi]])
            cts = np.concatenate([x[2] for x in ct_bkt[si][vi]])
            cl = np.concatenate([x[3] for x in ct_bkt[si][vi]])
            cs = np.concatenate([x[4] for x in ct_bkt[si][vi]])
            ct_bkt[si][vi] = []
            kc = _dedup_2key_last(cb, cav, cts)
            cb, cav, cts, cl, cs = cb[kc], cav[kc], cts[kc], cl[kc], cs[kc]
            c_nb = ~(np.isnan(cl) & np.isnan(cs))
            cb, cav, cts, cl, cs = cb[c_nb], cav[c_nb], cts[c_nb], cl[c_nb], cs[c_nb]
            cl = np.where(np.isnan(cl), 0.0, np.abs(cl))
            cs = np.where(np.isnan(cs), 0.0, np.abs(cs))
            kc2 = _dedup_b_ts_last(cb, cts, cav)
            cb, cts, cl, cs = cb[kc2], cts[kc2], cl[kc2], cs[kc2]
            if len(sb) == 0 or len(cb) == 0:
                continue
            s_key = (sb.astype(np.int64) << 43) | sts.astype(np.int64)
            c_key = (cb.astype(np.int64) << 43) | cts.astype(np.int64)
            _, i_s, i_c = np.intersect1d(s_key, c_key, assume_unique=True, return_indices=True)
            if len(i_s) == 0:
                continue
            jb = sb[i_s]
            jsl, jss = sl[i_s], ss[i_s]
            jcl, jcs = cl[i_c], cs[i_c]
            s_cnt_b = np.bincount(sb, minlength=n_b)
            c_cnt_b = np.bincount(cb, minlength=n_b)
            m_cnt_b = np.bincount(jb, minlength=n_b)
            u_cnt_b = s_cnt_b + c_cnt_b - m_cnt_b
            intra_flat_s = np.zeros(n_b, dtype=bool)
            intra_flat_n = np.zeros(n_b, dtype=bool)
            intra_flat_nt = np.zeros(n_b, dtype=bool)
            p_s_arr = np.full(n_b, np.nan, dtype=np.float64)
            p_n_arr = np.full(n_b, np.nan, dtype=np.float64)
            is_bybit = venues[vi] == 'bybit_perp_coin'
            ub, start_idx = np.unique(jb, return_index=True)
            end_idx = np.append(start_idx[1:], len(jb))
            for k_idx in range(len(ub)):
                b = int(ub[k_idx])
                if corrupt[si, vi, b]:
                    continue
                if is_bybit and (block_start_ms[b] < BYBIT_RESET_MS < block_close_ms[b]):
                    continue
                i0, i1 = int(start_idx[k_idx]), int(end_idx[k_idx])
                sl_b, ss_b = jsl[i0:i1], jss[i0:i1]
                cl_b, cs_b = jcl[i0:i1], jcs[i0:i1]
                bad_match = ((sl_b > 1e-12) != (cl_b > 0.0)) | ((ss_b > 1e-12) != (cs_b > 0.0))
                n_union = int(u_cnt_b[b])
                unmatched = n_union - int(m_cnt_b[b])
                soft_anom = unmatched + int(np.sum(bad_match))
                if n_union <= 0 or (soft_anom / float(n_union)) > 0.10:
                    continue
                cons_m = ~bad_match
                n_cons = int(np.sum(cons_m))
                act_m = cons_m & ((sl_b + ss_b) > 1e-12) & ((cl_b + cs_b) > 0.0)
                n_act = int(np.sum(act_m))
                if n_cons < 12 or n_act < 6:
                    continue
                sl_w = _winsor_upper(sl_b[act_m])
                ss_w = _winsor_upper(ss_b[act_m])
                cl_w = _winsor_upper(cl_b[act_m])
                cs_w = _winsor_upper(cs_b[act_m])
                msl, mss = float(np.mean(sl_w)), float(np.mean(ss_w))
                mcl, mcs = float(np.mean(cl_w)), float(np.mean(cs_w))
                if (msl + mss) <= 1e-12 or (mcl + mcs) <= 0.0:
                    continue
                ps = msl / (msl + mss)
                pn = mcl / (mcl + mcs)
                ls_v = math.log((ps + eps) / (1.0 - ps + eps))
                ln_v = math.log((pn + eps) / (1.0 - pn + eps))
                raw_ls[si, vi, b] = ls_v
                raw_ln[si, vi, b] = ln_v
                raw_conc[si, vi, b] = ls_v - ln_v
                raw_lin[si, vi, b] = ps - pn
                raw_ntot[si, vi, b] = math.log(mcl + mcs)
                p_s_arr[b] = ps
                p_n_arr[b] = pn
                sl_a, ss_a = sl_b[act_m], ss_b[act_m]
                cl_a, cs_a = cl_b[act_m], cs_b[act_m]
                ps_m = sl_a / (sl_a + ss_a)
                pn_m = cl_a / (cl_a + cs_a)
                nt_m = cl_a + cs_a
                intra_flat_s[b] = float(np.ptp(ps_m)) <= 1e-12
                intra_flat_n[b] = float(np.ptp(pn_m)) <= 1e-12
                intra_flat_nt[b] = float(np.ptp(nt_m)) <= 1e-12
            for b in range(n_b):
                if not np.isfinite(raw_conc[si, vi, b]):
                    continue
                w0 = max(0, b - 3)
                fin_idx = [j for j in range(w0, b + 1) if np.isfinite(raw_conc[si, vi, j])]
                c2_s = len(fin_idx) >= 2 and intra_flat_s[fin_idx[-1]] and intra_flat_s[fin_idx[-2]]
                c2_n = len(fin_idx) >= 2 and intra_flat_n[fin_idx[-1]] and intra_flat_n[fin_idx[-2]]
                c3_s = len(fin_idx) >= 3 and float(np.ptp(p_s_arr[fin_idx[-3:]])) <= 1e-12
                c3_n = len(fin_idx) >= 3 and float(np.ptp(p_n_arr[fin_idx[-3:]])) <= 1e-12
                c3_c = len(fin_idx) >= 3 and float(np.ptp(raw_conc[si, vi, fin_idx[-3:]])) <= 1e-12
                if c2_s or c2_n or c3_s or c3_n or c3_c:
                    blk_frz[si, vi, b] = True
                c2_nt = len(fin_idx) >= 2 and intra_flat_nt[fin_idx[-1]] and intra_flat_nt[fin_idx[-2]]
                c3_nt = len(fin_idx) >= 3 and float(np.ptp(raw_ntot[si, vi, fin_idx[-3:]])) <= 1e-12
                if c2_nt or c3_nt:
                    ntot_frz[si, vi, b] = True
            frz_m = blk_frz[si, vi]
            raw_conc[si, vi, frz_m] = np.nan
            raw_ls[si, vi, frz_m] = np.nan
            raw_ln[si, vi, frz_m] = np.nan
            raw_lin[si, vi, frz_m] = np.nan
            raw_ntot[si, vi, ntot_frz[si, vi]] = np.nan
    return {
        'conc': raw_conc, 'l_size': raw_ls, 'l_cnt': raw_ln,
        'lin_gap': raw_lin, 'ntot': raw_ntot,
        'blk_frz': blk_frz, 'ntot_frz': ntot_frz,
    }


def _ingest_m5_12h(ctx, close_df, bar_close_ms, block_cids, block_has_close, raw_start_ms, shift_ms, col_name):
    raw_df = ctx.metric(col_name)
    n_s, n_b = len(SYMBOLS), len(block_cids)
    out = np.full((n_s, n_b), np.nan, dtype=np.float64)
    frz = np.zeros((n_s, n_b), dtype=bool)
    if raw_df is None or len(raw_df) == 0:
        return out, frz
    al_df = raw_df.reindex(close_df.index)
    min_cid = int(block_cids[0])
    bar_bi = ((bar_close_ms - shift_ms - 1) // BLK_MS + 1) - min_cid
    cal36_start = np.searchsorted(bar_close_ms, bar_close_ms - 36 * BAR_MS, side='right')
    ub, st_i = np.unique(bar_bi, return_index=True)
    en_i = np.append(st_i[1:], len(bar_bi))
    for si, sym in enumerate(SYMBOLS):
        if sym not in al_df.columns:
            continue
        ser = al_df[sym]
        not_na = ser.notna().to_numpy(dtype=bool)
        num = pd.to_numeric(ser, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)
        bad = (not_na & (~np.isfinite(num))) | np.isinf(num) | (np.isfinite(num) & (num < 0.0))
        val_ok = np.isfinite(num) & (num > 0.0) & (num <= 1000.0)
        log_v = np.full(len(num), np.nan, dtype=np.float64)
        log_v[val_ok] = np.log(num[val_ok])
        hr_stale = np.zeros(len(num), dtype=bool)
        for i in range(len(num)):
            if not val_ok[i]:
                continue
            j0 = int(cal36_start[i])
            sl = num[j0 : i + 1]
            sl_ok = sl[val_ok[j0 : i + 1]]
            if len(sl_ok) >= 12 and len(np.unique(np.round(sl_ok, 10))) < 3:
                hr_stale[i] = True
        for k_u in range(len(ub)):
            b = int(ub[k_u])
            if b < 0 or b >= n_b:
                continue
            if (not block_has_close[b]) or (block_cids[b] * BLK_MS + shift_ms) < raw_start_ms:
                continue
            i0, i1 = int(st_i[k_u]), int(en_i[k_u])
            if np.any(bad[i0:i1]):
                continue
            non_blank = int(np.sum(not_na[i0:i1]))
            v_sl = val_ok[i0:i1]
            n_ok = int(np.sum(v_sl))
            if n_ok < 6 or non_blank <= 0 or ((non_blank - n_ok) / float(non_blank)) > 0.10:
                continue
            if np.all(hr_stale[i0:i1][v_sl]):
                frz[si, b] = True
                continue
            out[si, b] = float(np.median(log_v[i0:i1][v_sl]))
        for b in range(n_b):
            if not np.isfinite(out[si, b]):
                continue
            w0 = max(0, b - 3)
            fi = [j for j in range(w0, b + 1) if np.isfinite(out[si, j])]
            if len(fi) >= 3 and float(np.ptp(out[si, fi[-3:]])) <= 1e-12:
                frz[si, b] = True
        out[si, frz[si]] = np.nan
    return out, frz


def _enumerate_subsets(venues, min_v, req_coin):
    n = len(venues)
    subs = []
    for k in range(n, min_v - 1, -1):
        for cur in itertools.combinations(range(n), k):
            if (not req_coin) or any(venues[i] != LINEAR_V for i in cur):
                subs.append(tuple(cur))
    return subs


def _pool_weights(sub_names, pool_mode):
    if pool_mode == '50_50' and (LINEAR_V in sub_names) and len(sub_names) >= 2:
        n_c = sum(1 for v in sub_names if v != LINEAR_V)
        return np.array([0.50 if v == LINEAR_V else (0.50 / float(n_c)) for v in sub_names], dtype=np.float64)
    return np.full(len(sub_names), 1.0 / float(len(sub_names)), dtype=np.float64)


def _eval_hb_block(si, eval_b, cfg, data, block_start_ms, block_close_ms, mean_start_ms, r_12h_raw):
    fail = (False, False, np.nan, np.nan, np.nan, None, None)
    venues = cfg['venues']
    h = int(cfg['h'])
    is_vel = cfg['feat'] == 'conc_vel'
    klen = 49 if is_vel else (3 * h + 1)
    lag_pad = klen - 1
    w0 = eval_b - 179
    we0 = w0 - lag_pad
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return fail
    feat_key = 'conc' if is_vel else cfg['feat']
    raw_all = data[feat_key][si]
    frz_all = data['blk_frz'][si]
    nt_all = data['ntot'][si]
    nt_frz_all = data['ntot_frz'][si]
    v_idx_map = {v: i for i, v in enumerate(CORE3_LL)}
    v_ids = [v_idx_map[v] for v in venues]
    sl_ext = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    ms_mask_w = block_close_ms[w0 : eval_b + 1] >= mean_start_ms
    subs = _enumerate_subsets(venues, int(cfg['min_v']), bool(cfg['req_coin']))
    use_orth = bool(cfg['orth'])
    use_ntot = cfg['gate'] == 'ntot_ge_025'
    r_ext = r_12h_raw[si, sl_ext] if use_orth else None
    byb_post = bool(block_close_ms[eval_b] > BYBIT_RESET_MS)
    pre_byb_mask = (block_start_ms[sl_ext] < BYBIT_RESET_MS) if byb_post else None
    is_solo_byb = len(venues) == 1 and venues[0] == 'bybit_perp_coin'
    eff_min_req = 60 if (is_solo_byb and byb_post and (block_start_ms[w0] < BYBIT_RESET_MS)) else 90

    def _reach_mask(mask_ext):
        if is_vel:
            return _ema_reach(mask_ext, 4, klen=49)[lag_pad:] & _ema_reach(mask_ext, 16, klen=49)[lag_pad:] & ms_mask_w
        return _ema_reach(mask_ext, h, klen=klen)[lag_pad:] & ms_mask_w

    def _sub_allowed(sub):
        if len(venues) >= 2 and byb_post and (block_start_ms[we0] < BYBIT_RESET_MS):
            for j in sub:
                if venues[j] == 'bybit_perp_coin':
                    return False
        return True

    def _get_venue_slices(vi, v_name):
        rv = raw_all[vi, sl_ext]
        fv = frz_all[vi, sl_ext]
        ntv = nt_all[vi, sl_ext]
        ntfv = nt_frz_all[vi, sl_ext]
        if byb_post and v_name == 'bybit_perp_coin':
            rv = np.where(pre_byb_mask, np.nan, rv)
            fv = np.where(pre_byb_mask, False, fv)
            ntv = np.where(pre_byb_mask, np.nan, ntv)
            ntfv = np.where(pre_byb_mask, False, ntfv)
        return rv, fv, ntv, ntfv

    wd_q = None
    for sub in subs:
        if not _sub_allowed(sub):
            continue
        hd_ext = np.ones(n_ext, dtype=bool)
        for j in sub:
            rv, fv, ntv, ntfv = _get_venue_slices(v_ids[j], venues[j])
            hd_ext &= (np.isfinite(rv) | fv)
            if use_ntot:
                hd_ext &= (np.isfinite(ntv) | ntfv)
        if use_orth:
            hd_ext &= np.isfinite(r_ext)
        cm_hd_r = hd_ext[lag_pad:]
        if (not cm_hd_r[-1]) or int(np.sum(cm_hd_r)) < eff_min_req:
            continue
        em_hd = _reach_mask(hd_ext)
        if em_hd[-1] and int(np.sum(em_hd)) >= eff_min_req:
            wd_q = sub
            break
    if wd_q is None:
        return fail

    for sub in subs:
        if not _sub_allowed(sub):
            continue
        ok_ext = np.ones(n_ext, dtype=bool)
        v_raws = []
        v_nts = []
        for j in sub:
            rv, _, ntv, _ = _get_venue_slices(v_ids[j], venues[j])
            v_raws.append(rv)
            v_nts.append(ntv)
            ok_ext &= np.isfinite(rv)
            if use_ntot:
                ok_ext &= np.isfinite(ntv)
        if use_orth:
            ok_ext &= np.isfinite(r_ext)
        cm_r = ok_ext[lag_pad:]
        if (not cm_r[-1]) or int(np.sum(cm_r)) < eff_min_req:
            continue
        em_ok = _reach_mask(ok_ext)
        if (not em_ok[-1]) or int(np.sum(em_ok)) < eff_min_req:
            continue
        m_list = []
        nt_list = []
        valid_sub = True
        for k_j in range(len(sub)):
            rv_ext = np.where(ok_ext, v_raws[k_j], np.nan)
            rv_w = rv_ext[lag_pad:]
            if is_vel:
                ef = _ema_clip_free(rv_ext, 4, klen=49)[lag_pad:]
                es = _ema_clip_free(rv_ext, 16, klen=49)[lag_pad:]
                vel = np.where(em_ok, ef - es, np.nan)
                if float(np.std(vel[em_ok], ddof=1)) <= 1e-9:
                    valid_sub = False
                    break
                sc_v = _winsor_mad_scale(vel[em_ok], FLOOR_C, ref_zero=True)
                mv = 3.0 * np.tanh(vel / (3.0 * sc_v))
                m_list.append(mv)
            else:
                if float(np.std(rv_w[cm_r], ddof=1)) <= 1e-9:
                    valid_sub = False
                    break
                med_v = float(np.median(rv_w[cm_r])) if cfg['use_med_center'] else 0.0
                sc_v = _winsor_mad_scale(rv_w[cm_r], FLOOR_C, ref_zero=(not cfg['use_med_center']))
                phi_ext = 3.0 * np.tanh((rv_ext - med_v) / (3.0 * sc_v))
                mv = _ema_clip_free(phi_ext, h, klen=klen)[lag_pad:]
                mv[~ms_mask_w] = np.nan
                m_list.append(mv)
            if use_ntot:
                nv_ext = np.where(ok_ext, v_nts[k_j], np.nan)
                nv_w = nv_ext[lag_pad:]
                if float(np.std(nv_w[cm_r], ddof=1)) <= 1e-9:
                    valid_sub = False
                    break
                med_n = float(np.median(nv_w[cm_r]))
                sc_n = _winsor_mad_scale(nv_w[cm_r], 0.05, ref_zero=False)
                pn_ext = 3.0 * np.tanh((nv_ext - med_n) / (3.0 * sc_n))
                nmv = _ema_clip_free(pn_ext, h, klen=klen)[lag_pad:]
                nmv[~ms_mask_w] = np.nan
                nt_list.append(nmv)
        if not valid_sub:
            continue
        m_mat = np.vstack(m_list)
        cm_m = np.all(np.isfinite(m_mat), axis=0)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < eff_min_req:
            continue
        sub_names = [venues[j] for j in sub]
        w_pool = _pool_weights(sub_names, cfg['pool'])
        d_pool = (w_pool[:, None] * m_mat).sum(axis=0)
        if use_orth:
            rj_ext = np.where(ok_ext, r_ext, np.nan)
            rj_w = rj_ext[lag_pad:]
            ar_ext = np.abs(rj_ext)
            ar_w = ar_ext[lag_pad:]
            if float(np.std(rj_w[cm_r], ddof=1)) <= 1e-12 or float(np.std(ar_w[cm_r], ddof=1)) <= 1e-12:
                continue
            sc_r = _winsor_mad_scale(rj_w[cm_r], 0.001, ref_zero=True)
            ur_ext = 3.0 * np.tanh(rj_ext / (3.0 * sc_r))
            mr_w = _ema_clip_free(ur_ext, h, klen=klen)[lag_pad:]
            mr_w[~ms_mask_w] = np.nan
            med_a = float(np.median(ar_w[cm_r]))
            sc_a = _winsor_mad_scale(ar_w[cm_r], 0.001, ref_zero=False)
            ua_ext = 3.0 * np.tanh((ar_ext - med_a) / (3.0 * sc_a))
            ma_w = _ema_clip_free(ua_ext, h, klen=klen)[lag_pad:]
            ma_w[~ms_mask_w] = np.nan
            jm = cm_m & np.isfinite(mr_w) & np.isfinite(ma_w)
            if (not jm[-1]) or int(np.sum(jm)) < eff_min_req:
                continue
            y = d_pool[jm]
            x1 = mr_w[jm]
            x2 = ma_w[jm] - float(np.mean(ma_w[jm]))
            xm = np.column_stack([x1, x2])
            xtx = xm.T @ xm
            if np.linalg.cond(xtx) > 1e8 or float(np.linalg.det(xtx)) <= 1e-18:
                continue
            beta_o = np.clip(np.linalg.solve(xtx, xm.T @ y), -5.0, 5.0)
            d_pool_o = np.full(len(d_pool), np.nan, dtype=np.float64)
            d_pool_o[jm] = y - (beta_o[0] * x1 + beta_o[1] * x2)
            d_pool = d_pool_o
            cm_m = jm
        if float(np.std(d_pool[cm_m], ddof=1)) <= 1e-6:
            continue
        rms_d = float(np.sqrt(np.mean(d_pool[cm_m] ** 2)))
        z_val = float(cfg['sgn']) * float(d_pool[-1]) / max(rms_d, FLOOR_RMS_STOCK)
        coh_val = 1.0
        if len(m_list) >= 2:
            z_cur = [float(mv[-1]) / max(float(np.sqrt(np.mean(mv[cm_m] ** 2))), FLOOR_RMS_STOCK) for mv in m_list]
            mu_v = float(np.mean(z_cur))
            pair_d = []
            for a in range(len(z_cur)):
                for b_i in range(a + 1, len(z_cur)):
                    pair_d.append(abs(z_cur[a] - z_cur[b_i]))
            coh_val = abs(mu_v) / (abs(mu_v) + float(np.mean(pair_d)) + 1e-12)
        z_ntot = np.nan
        if use_ntot:
            nt_mat = np.vstack(nt_list)
            nt_p = (w_pool[:, None] * nt_mat).sum(axis=0)
            cm_nt = cm_m & np.isfinite(nt_p)
            if (not cm_nt[-1]) or int(np.sum(cm_nt)) < eff_min_req or float(np.std(nt_p[cm_nt], ddof=1)) <= 1e-6:
                continue
            z_ntot = float(nt_p[-1]) / max(float(np.sqrt(np.mean(nt_p[cm_nt] ** 2))), FLOOR_RMS_STOCK)
        return True, False, z_val, coh_val, z_ntot, d_pool, cm_m
    return True, True, np.nan, np.nan, np.nan, None, None


def _compute_pair_beta_and_vol(r_1h):
    h_n = r_1h.shape[1]
    both = np.isfinite(r_1h[0]) & np.isfinite(r_1h[1])
    xb = np.where(both, r_1h[0], 0.0)
    ye = np.where(both, r_1h[1], 0.0)
    cs_n = np.concatenate([[0.0], np.cumsum(both.astype(np.float64))])
    cs_x = np.concatenate([[0.0], np.cumsum(xb)])
    cs_y = np.concatenate([[0.0], np.cumsum(ye)])
    cs_xx = np.concatenate([[0.0], np.cumsum(xb * xb)])
    cs_xy = np.concatenate([[0.0], np.cumsum(xb * ye)])
    cs_yy = np.concatenate([[0.0], np.cumsum(ye * ye)])
    idx_e = np.arange(1, h_n + 1)
    idx_s = np.maximum(0, idx_e - 1440)
    cnt = cs_n[idx_e] - cs_n[idx_s]
    sx = cs_x[idx_e] - cs_x[idx_s]
    sy = cs_y[idx_e] - cs_y[idx_s]
    sxx = cs_xx[idx_e] - cs_xx[idx_s]
    sxy = cs_xy[idx_e] - cs_xy[idx_s]
    ok_c = cnt >= 720.0
    csafe = np.where(ok_c, cnt, 2.0)
    var_x = (sxx - (sx * sx) / csafe) / np.maximum(csafe - 1.0, 1.0)
    cov_xy = (sxy - (sx * sy) / csafe) / np.maximum(csafe - 1.0, 1.0)
    ok_b = ok_c & (var_x > 1e-12) & (cov_xy > 0.0)
    beta_1h = np.where(ok_b, np.clip(cov_xy / np.where(ok_b, var_x, 1.0), 0.50, 2.00), np.nan)
    ann = math.sqrt(8760.0)

    def _pair_sigma_at(hi, u_eth, u_btc):
        res = []
        for win, mc in ((120, 60.0), (480, 240.0)):
            j0 = max(0, hi + 1 - win)
            n = cs_n[hi + 1] - cs_n[j0]
            if n < mc:
                return np.nan
            mx = (cs_x[hi + 1] - cs_x[j0]) / n
            my = (cs_y[hi + 1] - cs_y[j0]) / n
            vx = max(0.0, (cs_xx[hi + 1] - cs_xx[j0] - n * mx * mx) / (n - 1.0))
            vy = max(0.0, (cs_yy[hi + 1] - cs_yy[j0] - n * my * my) / (n - 1.0))
            cxy = (cs_xy[hi + 1] - cs_xy[j0] - n * mx * my) / (n - 1.0)
            vp = max(0.0, u_eth * u_eth * vy + u_btc * u_btc * vx + 2.0 * u_eth * u_btc * cxy)
            res.append(math.sqrt(vp) * ann)
        return max(res[0], res[1])

    return beta_1h, _pair_sigma_at


def target_weights(ctx, params):
    if params is None or (not isinstance(params, dict)) or params.get('profile') is None:
        prof = 'p01'
    else:
        prof = str(params.get('profile'))
    profiles = _profile_cfg()
    if prof not in profiles:
        raise ValueError(f'Unknown profile: {prof}')
    cfg = profiles[prof]

    close_df = ctx.close
    ctx_syms = tuple(ctx.symbols)
    out_cols = [s for s in SYMBOLS if s in ctx_syms]
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(0.0, index=ctx.index[:0], columns=out_cols, dtype=np.float64)
    if any(s not in close_df.columns for s in SYMBOLS):
        return pd.DataFrame(0.0, index=close_df.index, columns=out_cols, dtype=np.float64)

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(cfg['shift_h']) * BAR_MS
    raw_start_ms = BASE_RAW_MS + shift_ms
    mean_start_ms = BASE_MEAN_MS + shift_ms
    wave_warm_ms = BASE_WAVE_WARM_MS + shift_ms
    active_start_ms = BASE_ACT_MS + shift_ms
    rv_raw_ms = BASE_RV_RAW_MS + shift_ms
    rv_mean_ms = BASE_RV_MEAN_MS + shift_ms

    h0 = int(bar_close_ms[0])
    h_n = int((bar_close_ms[-1] - h0) // BAR_MS) + 1
    px_1h = np.full((2, h_n), np.nan, dtype=np.float64)
    bar_h_idx = ((bar_close_ms - h0) // BAR_MS).astype(np.int64)
    raw_px = np.vstack([
        pd.to_numeric(close_df[s], errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan) for s in SYMBOLS
    ])
    raw_px[(~np.isfinite(raw_px)) | (raw_px <= 0.0)] = np.nan
    for si in range(2):
        px_1h[si, bar_h_idx] = raw_px[si]

    r_1h = np.full((2, h_n), np.nan, dtype=np.float64)
    if h_n >= 2:
        ok_r1 = np.isfinite(px_1h[:, 1:]) & np.isfinite(px_1h[:, :-1])
        lr1 = np.full((2, h_n - 1), np.nan, dtype=np.float64)
        lr1[ok_r1] = np.log(px_1h[:, 1:][ok_r1] / px_1h[:, :-1][ok_r1])
        lr1[np.abs(lr1) > 1.0] = np.nan
        r_1h[:, 1:] = lr1

    ann = math.sqrt(8760.0)
    sigma_eff = np.full((2, h_n), np.nan, dtype=np.float64)
    for si in range(2):
        fin_r = np.isfinite(r_1h[si])
        cs1 = np.concatenate([[0.0], np.cumsum(np.where(fin_r, r_1h[si], 0.0))])
        cs2 = np.concatenate([[0.0], np.cumsum(np.where(fin_r, r_1h[si] ** 2, 0.0))])
        cn = np.concatenate([[0], np.cumsum(fin_r.astype(np.int64))])
        i_idx = np.arange(h_n)
        vols = []
        for w_len, min_c in ((48, 24), (480, 240)):
            j0 = np.maximum(0, i_idx - w_len + 1)
            cnt = cn[i_idx + 1] - cn[j0]
            s1 = cs1[i_idx + 1] - cs1[j0]
            s2 = cs2[i_idx + 1] - cs2[j0]
            var = np.where(cnt >= min_c, np.maximum(0.0, (s2 - (s1 ** 2) / np.maximum(cnt, 1)) / np.maximum(cnt - 1, 1)), np.nan)
            vols.append(np.sqrt(var) * ann)
        vf, vs = vols[0], vols[1]
        sigma_eff[si] = np.where(np.isfinite(vf) & np.isfinite(vs), np.maximum(vf, vs), np.nan)

    c0 = int((bar_close_ms[0] - shift_ms - 1) // BLK_MS + 1)
    c1 = int((bar_close_ms[-1] - shift_ms - 1) // BLK_MS + 1)
    block_cids = np.arange(c0, c1 + 1, dtype=np.int64)
    block_close_ms = block_cids * BLK_MS + shift_ms
    block_start_ms = block_close_ms - BLK_MS
    n_b = len(block_cids)
    close_pos = np.searchsorted(bar_close_ms, block_close_ms)
    block_has_close = (close_pos < n_bars) & (bar_close_ms[np.minimum(close_pos, n_bars - 1)] == block_close_ms)
    blk_h_idx = np.where(block_has_close, (block_close_ms - h0) // BAR_MS, -1)

    px_12h = np.full((2, n_b), np.nan, dtype=np.float64)
    r_12h = np.full((2, n_b), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_b), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_b), dtype=bool)
    for si in range(2):
        for b in range(n_b):
            hi = int(blk_h_idx[b])
            if hi >= 0:
                px_12h[si, b] = px_1h[si, hi]
                if b >= 1 and np.isfinite(px_12h[si, b]) and np.isfinite(px_12h[si, b - 1]):
                    lr = math.log(px_12h[si, b] / px_12h[si, b - 1])
                    if abs(lr) <= 1.0:
                        r_12h[si, b] = lr
                if block_close_ms[b] >= rv_raw_ms and hi >= 23:
                    sl_r = r_1h[si, hi - 23 : hi + 1]
                    fr = sl_r[np.isfinite(sl_r)]
                    if len(fr) >= 12:
                        msq = float(np.mean(fr ** 2))
                        if msq <= 1e-24:
                            rv_frz[si, b] = True
                        else:
                            rv_24h[si, b] = 0.5 * math.log(msq)

    r_12h_raw = np.where(block_close_ms[None, :] >= raw_start_ms, r_12h, np.nan)

    hb_data = None
    m5_arr = None
    m5_frz = None
    if cfg['kind'] == 'hb':
        hb_data = _ingest_liq_levels(
            ctx, bar_close_ms, block_cids, block_start_ms, block_close_ms,
            block_has_close, raw_start_ms, shift_ms, CORE3_LL
        )
    elif cfg['kind'] == 'm5_glob':
        m5_arr, m5_frz = _ingest_m5_12h(
            ctx, close_df, bar_close_ms, block_cids, block_has_close,
            raw_start_ms, shift_ms, 'global_account_ls_ratio'
        )
    elif cfg['kind'] == 'm5_top_pa':
        tp, tpf = _ingest_m5_12h(
            ctx, close_df, bar_close_ms, block_cids, block_has_close,
            raw_start_ms, shift_ms, 'top_position_ls_ratio'
        )
        ta, taf = _ingest_m5_12h(
            ctx, close_df, bar_close_ms, block_cids, block_has_close,
            raw_start_ms, shift_ms, 'top_account_ls_ratio'
        )
        m5_frz = tpf | taf
        m5_arr = np.where((~m5_frz) & np.isfinite(tp) & np.isfinite(ta), tp - ta, np.nan)

    sig_valid = np.zeros((2, n_b), dtype=bool)
    flat_db = np.zeros((2, n_b), dtype=bool)
    z_sig = np.full((2, n_b), np.nan, dtype=np.float64)
    coh_sig = np.full((2, n_b), np.nan, dtype=np.float64)
    ntot_sig = np.full((2, n_b), np.nan, dtype=np.float64)
    pair_sv = np.zeros(n_b, dtype=bool)
    pair_fl = np.zeros(n_b, dtype=bool)
    pair_z = np.full(n_b, np.nan, dtype=np.float64)

    delay_b = int(cfg['delay'])
    gate_mode = cfg['gate']
    eval_start_ms = wave_warm_ms if (gate_mode != 'none') else active_start_ms

    for b in range(n_b):
        if block_close_ms[b] < eval_start_ms or (not block_has_close[b]):
            continue
        eval_b = b - delay_b
        if cfg['kind'] == 'hb':
            if cfg['shell'] == 'beta_pair':
                sv0, fl0, _, _, _, m0, cm0 = _eval_hb_block(
                    0, eval_b, cfg, hb_data, block_start_ms, block_close_ms, mean_start_ms, r_12h_raw
                )
                sv1, fl1, _, _, _, m1, cm1 = _eval_hb_block(
                    1, eval_b, cfg, hb_data, block_start_ms, block_close_ms, mean_start_ms, r_12h_raw
                )
                if (sv0 and fl0) or (sv1 and fl1):
                    pair_sv[b], pair_fl[b] = True, True
                elif (not sv0) or (not sv1):
                    pair_sv[b], pair_fl[b] = False, False
                else:
                    cm_p = cm0 & cm1
                    if (not cm_p[-1]) or int(np.sum(cm_p)) < 90:
                        pair_sv[b], pair_fl[b] = False, False
                    else:
                        dp = 0.5 * (m1 - m0)
                        if float(np.std(dp[cm_p], ddof=1)) <= 1e-6:
                            pair_sv[b], pair_fl[b] = True, True
                        else:
                            rms_p = math.sqrt(float(np.mean(dp[cm_p] ** 2)))
                            pair_sv[b], pair_fl[b] = True, False
                            pair_z[b] = float(cfg['sgn']) * float(dp[-1]) / max(rms_p, FLOOR_RMS_PAIR)
            else:
                for si in range(2):
                    sv, fl, zv, cv, nv, _, _ = _eval_hb_block(
                        si, eval_b, cfg, hb_data, block_start_ms, block_close_ms, mean_start_ms, r_12h_raw
                    )
                    sig_valid[si, b] = sv
                    flat_db[si, b] = fl
                    z_sig[si, b] = zv
                    coh_sig[si, b] = cv
                    ntot_sig[si, b] = nv
        elif cfg['kind'] in ('m5_glob', 'm5_top_pa', 'kl_ret'):
            h_s = int(cfg['h'])
            lag_p = 3 * h_s
            w0 = eval_b - 179
            we0 = w0 - lag_p
            if eval_b < 0 or w0 < 0 or we0 < 0:
                continue
            is_ret = cfg['kind'] == 'kl_ret'
            fl_sc = 0.001 if is_ret else FLOOR_C
            fl_rms = FLOOR_RMS_RET if is_ret else FLOOR_RMS_STOCK
            for si in range(2):
                raw_s = r_12h_raw[si] if is_ret else m5_arr[si]
                frz_s = np.zeros(n_b, dtype=bool) if is_ret else m5_frz[si]
                sl_e = slice(we0, eval_b + 1)
                hd_e = np.isfinite(raw_s[sl_e]) | frz_s[sl_e]
                ms_w = block_close_ms[w0 : eval_b + 1] >= mean_start_ms
                em_hd = _ema_reach(hd_e, h_s)[lag_p:] & ms_w
                if (not hd_e[-1]) or int(np.sum(hd_e[lag_p:])) < 90 or (not em_hd[-1]) or int(np.sum(em_hd)) < 90:
                    continue
                ok_e = np.isfinite(raw_s[sl_e])
                em_ok = _ema_reach(ok_e, h_s)[lag_p:] & ms_w
                cm_r = ok_e[lag_p:]
                if (not cm_r[-1]) or int(np.sum(cm_r)) < 90 or (not em_ok[-1]) or int(np.sum(em_ok)) < 90:
                    sig_valid[si, b], flat_db[si, b] = True, True
                    continue
                rv_w = raw_s[w0 : eval_b + 1]
                if float(np.std(rv_w[cm_r], ddof=1)) <= 1e-12:
                    sig_valid[si, b], flat_db[si, b] = True, True
                    continue
                med_s = float(np.median(rv_w[cm_r])) if cfg['use_med_center'] else 0.0
                sc_s = _winsor_mad_scale(rv_w[cm_r], fl_sc, ref_zero=(not cfg['use_med_center']))
                phi_e = 3.0 * np.tanh((raw_s[sl_e] - med_s) / (3.0 * sc_s))
                mv = _ema_clip_free(phi_e, h_s)[lag_p:]
                mv[~ms_w] = np.nan
                cm_m = np.isfinite(mv)
                if (not cm_m[-1]) or int(np.sum(cm_m)) < 90 or float(np.std(mv[cm_m], ddof=1)) <= 1e-6:
                    sig_valid[si, b], flat_db[si, b] = True, True
                    continue
                sig_valid[si, b] = True
                z_sig[si, b] = float(cfg['sgn']) * float(mv[-1]) / max(float(np.sqrt(np.mean(mv[cm_m] ** 2))), fl_rms)
        elif cfg['kind'] == 'kl_rvol_w180':
            h_s = int(cfg['h'])
            lag_p = 3 * h_s
            w0 = eval_b - 359
            we0 = w0 - lag_p
            if eval_b < 0 or w0 < 0 or we0 < 0:
                continue
            for si in range(2):
                sl_e = slice(we0, eval_b + 1)
                r_e = np.where(block_close_ms[sl_e] >= rv_raw_ms, r_12h[si, sl_e], np.nan)
                rv_e = np.where(block_close_ms[sl_e] >= rv_raw_ms, rv_24h[si, sl_e], np.nan)
                hd_e = np.isfinite(r_e) & (np.isfinite(rv_e) | rv_frz[si, sl_e])
                ms_w = block_close_ms[w0 : eval_b + 1] >= rv_mean_ms
                em_hd = _ema_reach(hd_e, h_s)[lag_p:] & ms_w
                if (not hd_e[-1]) or int(np.sum(hd_e[lag_p:])) < 180 or (not em_hd[-1]) or int(np.sum(em_hd)) < 180:
                    continue
                ok_e = np.isfinite(r_e) & np.isfinite(rv_e)
                em_ok = _ema_reach(ok_e, h_s)[lag_p:] & ms_w
                cm_r = ok_e[lag_p:]
                if (not cm_r[-1]) or int(np.sum(cm_r)) < 180 or (not em_ok[-1]) or int(np.sum(em_ok)) < 180:
                    sig_valid[si, b], flat_db[si, b] = True, True
                    continue
                if float(np.std(rv_e[lag_p:][cm_r], ddof=1)) <= 1e-9 or float(np.std(r_e[lag_p:][cm_r], ddof=1)) <= 1e-12:
                    sig_valid[si, b], flat_db[si, b] = True, True
                    continue
                sc_r = _winsor_mad_scale(r_e[lag_p:][cm_r], 0.001, ref_zero=True)
                med_rv = float(np.median(rv_e[lag_p:][cm_r]))
                sc_rv = _winsor_mad_scale(rv_e[lag_p:][cm_r], 0.02, ref_zero=False)
                z_rv = np.clip((rv_e - med_rv) / sc_rv, -3.0, 3.0)
                w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
                q_e = np.tanh(r_e / (2.0 * sc_r)) * w_rv
                mv = _ema_clip_free(q_e, h_s)[lag_p:]
                mv[~ms_w] = np.nan
                cm_m = np.isfinite(mv)
                if (not cm_m[-1]) or int(np.sum(cm_m)) < 180 or float(np.std(mv[cm_m], ddof=1)) <= 1e-9:
                    sig_valid[si, b], flat_db[si, b] = True, True
                    continue
                sig_valid[si, b] = True
                z_sig[si, b] = float(mv[-1]) / max(float(np.sqrt(np.mean(mv[cm_m] ** 2))), FLOOR_RMS_RET)

    out_w = np.zeros((n_bars, 2), dtype=np.float64)
    max_hold_ms = (4 + delay_b) * BLK_MS
    th_in = float(cfg['th_in'])
    th_out = float(cfg['th_out'])
    exit_mode = cfg['exit_mode']
    close_b_map = {int(block_close_ms[b]): b for b in range(n_b) if block_has_close[b]}

    def _price_flat_24h(si, hi):
        if hi < 23:
            return False
        sl = px_1h[si, hi - 23 : hi + 1]
        fin = sl[np.isfinite(sl)]
        if len(fin) < 2:
            return True
        mp = float(np.median(fin))
        return (mp <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * mp)

    if cfg['shell'] == 'dir':
        for si in range(2):
            d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
            w_dir, w_age, last_w_ts = 0, 0, None
            rearm_l, rearm_s, stop_l_b, stop_s_b = True, True, -1, -1
            for t in range(n_bars):
                ts_now = int(bar_close_ms[t])
                hi = int(bar_h_idx[t])
                px_now = raw_px[si, t]
                if (not np.isfinite(px_now)) or px_now <= 0.0:
                    d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
                    w_dir, w_age, last_w_ts = 0, 0, None
                    rearm_l, rearm_s, stop_l_b, stop_s_b = True, True, -1, -1
                    out_w[t, si] = 0.0
                    continue
                if w_dir != 0 and (last_w_ts is None or (ts_now - last_w_ts) > max_hold_ms):
                    w_dir, w_age, last_w_ts = 0, 0, None
                flushed = False
                if d_st != 0 and (lv_ts is None or (ts_now - lv_ts) > max_hold_ms):
                    d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
                    rearm_l, rearm_s, stop_l_b, stop_s_b = True, True, -1, -1
                    flushed = True
                acted = flushed
                b_cur = close_b_map.get(ts_now, -1)
                if b_cur >= 0 and ts_now >= eval_start_ms:
                    sv = bool(sig_valid[si, b_cur])
                    fl = bool(flat_db[si, b_cur])
                    zv = float(z_sig[si, b_cur])
                    pf = _price_flat_24h(si, hi)
                    if gate_mode != 'none':
                        if pf or (sv and fl):
                            w_dir, w_age, last_w_ts = 0, 0, None
                        elif sv and np.isfinite(zv):
                            last_w_ts = ts_now
                            if zv >= th_in and w_dir != 1:
                                w_dir, w_age = 1, 0
                            elif zv <= -th_in and w_dir != -1:
                                w_dir, w_age = -1, 0
                            elif (w_dir == 1 and zv <= 0.0) or (w_dir == -1 and zv >= 0.0):
                                w_dir, w_age = 0, 0
                            elif w_dir != 0:
                                w_age += 1
                    if ts_now >= active_start_ms and (not flushed):
                        eb = b_cur - delay_b
                        px_ev = float(px_12h[si, eb]) if (0 <= eb < n_b) else np.nan
                        lo_ex, hi_ex, ch_ok, ch_flat = np.nan, np.nan, True, False
                        if exit_mode == 'trail_flip_5d':
                            ch_ok = False
                            if eb >= 10 and np.isfinite(px_ev):
                                ch = px_12h[si, eb - 10 : eb]
                                cf = ch[np.isfinite(ch) & (ch > 0.0)]
                                if len(cf) >= 8:
                                    lo_ex, hi_ex = float(np.min(cf)), float(np.max(cf))
                                    med_c = float(np.median(cf))
                                    ch_ok = True
                                    ch_flat = (med_c <= 1e-30) or ((hi_ex - lo_ex) <= 1e-12 * med_c)
                        if pf or ch_flat:
                            d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
                            rearm_l, rearm_s, stop_l_b, stop_s_b = True, True, -1, -1
                            acted = True
                        elif sv and fl:
                            lv_ts = ts_now
                            d_st, l_w, l_sig = 0, 0.0, np.nan
                            rearm_l, rearm_s, stop_l_b, stop_s_b = True, True, -1, -1
                            acted = True
                        else:
                            if exit_mode == 'trail_flip_5d':
                                dec_ok = sv and ch_ok and bool(np.isfinite(px_ev))
                            else:
                                dec_ok = sv
                            if dec_ok:
                                lv_ts = ts_now
                            se = float(sigma_eff[si, hi])
                            if exit_mode == 'trail_flip_5d':
                                if d_st == 1 and ch_ok and np.isfinite(px_ev) and px_ev < lo_ex:
                                    d_st, l_w, l_sig = 0, 0.0, np.nan
                                    if (not sv) or (not np.isfinite(zv)) or (zv > 0.25):
                                        rearm_l, stop_l_b = False, b_cur
                                    acted = True
                                elif d_st == -1 and ch_ok and np.isfinite(px_ev) and px_ev > hi_ex:
                                    d_st, l_w, l_sig = 0, 0.0, np.nan
                                    if (not sv) or (not np.isfinite(zv)) or (zv < -0.25):
                                        rearm_s, stop_s_b = False, b_cur
                                    acted = True
                                if d_st == 0:
                                    if (not rearm_l) and ((sv and np.isfinite(zv) and zv <= 0.25) or (stop_l_b >= 0 and (b_cur - stop_l_b) >= 16)):
                                        rearm_l, stop_l_b = True, -1
                                    if (not rearm_s) and ((sv and np.isfinite(zv) and zv >= -0.25) or (stop_s_b >= 0 and (b_cur - stop_s_b) >= 16)):
                                        rearm_s, stop_s_b = True, -1
                                if dec_ok and np.isfinite(zv):
                                    long_t = (zv >= th_in) and (px_ev >= lo_ex) and (d_st == -1 or rearm_l)
                                    short_t = (zv <= -th_in) and (px_ev <= hi_ex) and (d_st == 1 or rearm_s)
                                    want = 1 if long_t else (-1 if short_t else 0)
                                    if want != 0 and want != d_st:
                                        if np.isfinite(se):
                                            eff = max(se, 0.15)
                                            d_st, l_w, l_sig = want, min(0.175, 0.06 / eff), eff
                                        else:
                                            d_st, l_w, l_sig = 0, 0.0, np.nan
                                        acted = True
                            else:
                                if sv and np.isfinite(zv):
                                    g_ok = True
                                    if gate_mode == 'ntot_ge_025':
                                        g_ok = (w_age == 0) and np.isfinite(ntot_sig[si, b_cur]) and (ntot_sig[si, b_cur] >= 0.25)
                                    elif gate_mode == 'coh_ge_050':
                                        g_ok = (w_age == 0) and np.isfinite(coh_sig[si, b_cur]) and (coh_sig[si, b_cur] >= 0.50)
                                    long_t = (zv >= th_in) and g_ok
                                    short_t = (zv <= -th_in) and g_ok
                                    if d_st == 1:
                                        if short_t:
                                            if np.isfinite(se):
                                                eff = max(se, 0.15)
                                                d_st, l_w, l_sig = -1, min(0.175, 0.06 / eff), eff
                                            else:
                                                d_st, l_w, l_sig = 0, 0.0, np.nan
                                            acted = True
                                        elif zv <= th_out:
                                            d_st, l_w, l_sig = 0, 0.0, np.nan
                                            acted = True
                                    elif d_st == -1:
                                        if long_t:
                                            if np.isfinite(se):
                                                eff = max(se, 0.15)
                                                d_st, l_w, l_sig = 1, min(0.175, 0.06 / eff), eff
                                            else:
                                                d_st, l_w, l_sig = 0, 0.0, np.nan
                                            acted = True
                                        elif zv >= -th_out:
                                            d_st, l_w, l_sig = 0, 0.0, np.nan
                                            acted = True
                                    else:
                                        if (long_t or short_t) and np.isfinite(se):
                                            eff = max(se, 0.15)
                                            d_st = 1 if long_t else -1
                                            l_w, l_sig = min(0.175, 0.06 / eff), eff
                                            acted = True
                if d_st != 0 and (lv_ts is None or (ts_now - lv_ts) >= max_hold_ms):
                    d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
                    rearm_l, rearm_s, stop_l_b, stop_s_b = True, True, -1, -1
                    acted = True
                if d_st != 0 and (not acted):
                    se = float(sigma_eff[si, hi])
                    if np.isfinite(se):
                        eff_n = max(se, 0.15)
                        if eff_n >= 1.50 * l_sig:
                            l_w = min(l_w, min(0.175, 0.06 / eff_n), l_w * (l_sig / eff_n))
                            l_sig = eff_n
                out_w[t, si] = float(d_st) * l_w
    else:
        beta_1h, pair_sigma_at = _compute_pair_beta_and_vol(r_1h)
        d_st, l_g, l_b, l_ue, l_ub, l_sig, lv_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
        for t in range(n_bars):
            ts_now, hi = int(bar_close_ms[t]), int(bar_h_idx[t])
            if (not np.isfinite(raw_px[0, t])) or (not np.isfinite(raw_px[1, t])):
                d_st, l_g, l_b, l_ue, l_ub, l_sig, lv_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                continue
            flushed = False
            if d_st != 0 and (lv_ts is None or (ts_now - lv_ts) > max_hold_ms):
                d_st, l_g, l_b, l_ue, l_ub, l_sig, lv_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                flushed = True
            acted = flushed
            b_cur = close_b_map.get(ts_now, -1)
            if b_cur >= 0 and ts_now >= active_start_ms and (not flushed):
                if _price_flat_24h(0, hi) or _price_flat_24h(1, hi):
                    d_st, l_g, l_b, l_ue, l_ub, l_sig, lv_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                    acted = True
                elif pair_sv[b_cur] and pair_fl[b_cur]:
                    lv_ts = ts_now
                    d_st, l_g, l_b, l_ue, l_ub, l_sig = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                    acted = True
                elif pair_sv[b_cur]:
                    lv_ts = ts_now
                    zp = float(pair_z[b_cur])
                    hb = float(beta_1h[hi])
                    if d_st == 1 and zp <= 0.0:
                        d_st, l_g, l_b, l_ue, l_ub, l_sig = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                        acted = True
                    elif d_st == -1 and zp >= 0.0:
                        d_st, l_g, l_b, l_ue, l_ub, l_sig = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                        acted = True
                    want = 1 if zp >= th_in else (-1 if zp <= -th_in else 0)
                    if want != 0 and want != d_st:
                        if np.isfinite(hb):
                            ue_n, ub_n = 1.0 / (1.0 + hb), -hb / (1.0 + hb)
                            sp_v = pair_sigma_at(hi, ue_n, ub_n)
                            if np.isfinite(sp_v):
                                eff = max(sp_v, 0.14)
                                d_st, l_b, l_ue, l_ub = want, hb, ue_n, ub_n
                                l_g, l_sig = min(0.50, 0.07 / eff), eff
                            else:
                                d_st, l_g, l_b, l_ue, l_ub, l_sig = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                        else:
                            d_st, l_g, l_b, l_ue, l_ub, l_sig = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                        acted = True
                    elif d_st != 0 and (not acted) and np.isfinite(hb) and abs(hb - l_b) / l_b >= 0.25:
                        ue_n, ub_n = 1.0 / (1.0 + hb), -hb / (1.0 + hb)
                        sp_v = pair_sigma_at(hi, ue_n, ub_n)
                        if np.isfinite(sp_v):
                            eff = max(sp_v, 0.14)
                            l_b, l_ue, l_ub = hb, ue_n, ub_n
                            l_g, l_sig = min(l_g, min(0.50, 0.07 / eff)), max(l_sig, eff)
                            acted = True
            if d_st != 0 and (lv_ts is None or (ts_now - lv_ts) >= max_hold_ms):
                d_st, l_g, l_b, l_ue, l_ub, l_sig, lv_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                acted = True
            if d_st != 0 and (not acted):
                sp_h = pair_sigma_at(hi, l_ue, l_ub)
                if np.isfinite(sp_h):
                    eff_n = max(sp_h, 0.14)
                    if eff_n >= 1.50 * l_sig:
                        l_g = min(l_g, min(0.50, 0.07 / eff_n), l_g * (l_sig / eff_n))
                        l_sig = eff_n
            out_w[t, 0] = float(d_st) * l_g * l_ub
            out_w[t, 1] = float(d_st) * l_g * l_ue

    gross = np.abs(out_w[:, 0]) + np.abs(out_w[:, 1])
    over = gross > 1.0
    if np.any(over):
        out_w[over] = out_w[over] / gross[over, None]

    if cfg['leg'] == 'long_only':
        out_w = np.where(out_w > 0.0, out_w, 0.0)
    elif cfg['leg'] == 'short_only':
        out_w = np.where(out_w < 0.0, out_w, 0.0)

    return pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
