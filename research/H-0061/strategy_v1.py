import math

import numpy as np
import pandas as pd

SYMBOLS = ['BTCUSDT', 'ETHUSDT']
TIMEFRAME = '1h'
LEVERAGE = 1.0
DATASETS = [
    'hb_liquidation@binance_perp_stable',
    'hb_liquidation@bybit_perp_coin',
    'hb_liquidation@okx_perp_coin',
    'hb_funding_rate@binance_perp_stable',
    'hb_funding_rate@binance_perp_coin',
    'hb_funding_rate@bybit_perp_coin',
    'funding',
    'metrics_5m',
]

BAR_MS = 3600000
BLK_MS = 28800000
CHUNK_ROWS = 2000000
BYBIT_RESET_MS = 1740096000000
BASE_RAW_START_MS = 1702598400000
KL_RAW_START_MS = 1698883200000
BASE_ACTIVE_START_MS = 1715731200000
LIQ_VENUES = ('binance_perp_stable', 'bybit_perp_coin', 'okx_perp_coin')
FUND_VENUES = ('binance_perp_stable', 'binance_perp_coin', 'bybit_perp_coin')
LIQ_COIN_SET = (1, 2)
FUND_COIN_SET = (1, 2)
FLOOR_F_CAP = 0.005
FLOOR_FV = 0.005
FLOOR_RMS_F = 0.75
STAT_BASE_PCT = 0.01


def _cfg(**ov):
    c = {
        'mode': 'hb',
        'h_liq': 6,
        'delay_b': 0,
        'shift_h': 0,
        'gate': 'fvel',
        'carry_exit': True,
        'alloc': 'leader',
        'liq_sub': (0, 1, 2),
        'min_vl': 2,
        'req_coin_l': True,
        'liq_wt': '50_50',
        'fund_sub': (0, 1, 2),
        'min_vf': 2,
        'req_coin_f': True,
        'use_cnt_geom': False,
        'euph_cap': False,
        'settled_hb': False,
        'ret_orth': False,
        'post_tf': 'none',
    }
    c.update(ov)
    return c


def _profiles():
    return {
        'p01': _cfg(),
        'p02': _cfg(h_liq=9),
        'p03': _cfg(h_liq=4),
        'p04': _cfg(delay_b=1),
        'p05': _cfg(mode='kl_nat_f', shift_h=1, liq_sub=(), fund_sub=(0,), min_vf=1, req_coin_f=False),
        'p06': _cfg(mode='kl_only', gate='none', carry_exit=False, liq_sub=(), fund_sub=(), min_vf=0, req_coin_f=False),
        'p07': _cfg(mode='kl_rvol', gate='none', carry_exit=False, liq_sub=(), fund_sub=(), min_vf=0, req_coin_f=False),
        'p08': _cfg(mode='m5_tkr_nat_f', shift_h=1, liq_sub=(), fund_sub=(0,), min_vf=1, req_coin_f=False),
        'p09': _cfg(mode='m5_glob', gate='none', carry_exit=False, liq_sub=(), fund_sub=(), min_vf=0, req_coin_f=False),
        'p10': _cfg(gate='comp', carry_exit=False),
        'p11': _cfg(gate='none', carry_exit=False, fund_sub=(), min_vf=0, req_coin_f=False),
        'p12': _cfg(carry_exit=False),
        'p13': _cfg(alloc='wrong'),
        'p14': _cfg(alloc='both_eq'),
        'p15': _cfg(alloc='indep'),
        'p16': _cfg(gate='flvl'),
        'p17': _cfg(mode='hb_fvel_only', gate='none', carry_exit=False, liq_sub=()),
        'p18': _cfg(euph_cap=True),
        'p19': _cfg(shift_h=-1),
        'p20': _cfg(fund_sub=(0,), min_vf=1, req_coin_f=False),
        'p21': _cfg(use_cnt_geom=True),
        'p22': _cfg(shift_h=3),
        'p23': _cfg(ret_orth=True),
        'p24': _cfg(post_tf='negate'),
        'p25': _cfg(settled_hb=True, shift_h=1),
        'p26': _cfg(liq_sub=(0, 1), min_vl=1, req_coin_l=False, liq_wt='eq'),
        'p27': _cfg(liq_sub=(1, 2), min_vl=1, req_coin_l=True, liq_wt='eq'),
        'p28': _cfg(fund_sub=(1, 2), min_vf=1, req_coin_f=True),
        'p29': _cfg(post_tf='long_only'),
        'p30': _cfg(post_tf='short_only'),
    }


def _to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError('Index contains NaT/NA')
    if isinstance(idx, pd.DatetimeIndex):
        epoch = pd.Timestamp('1970-01-01', tz='UTC') if idx.tz is not None else pd.Timestamp('1970-01-01')
        return np.asarray((idx - epoch) // pd.Timedelta('1ms'), dtype=np.int64)
    return np.asarray(pd.to_numeric(idx, errors='raise'), dtype=np.int64)


def _codes_lut(series, mapping, strip_dot0):
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy(copy=False)
        cats = series.cat.categories
    else:
        raw, cats = pd.factorize(series, sort=False)
        codes = np.asarray(raw)
    lut = np.full(len(cats), -1, dtype=np.int16)
    for i in range(len(cats)):
        s = str(cats[i]).strip()
        if strip_dot0 and s.endswith('.0'):
            s = s[:-2]
        if s in mapping:
            lut[i] = mapping[s]
    return codes, lut


def _map_codes(codes, lut):
    n = len(codes)
    if len(lut) == 0:
        return np.full(n, -1, dtype=np.int16)
    ok = codes >= 0
    return np.where(ok, lut[np.where(ok, codes, 0)], -1).astype(np.int16, copy=False)


def _num_chunk(a):
    kind = a.dtype.kind
    if kind == 'f':
        v = a.astype(np.float64, copy=False)
        return ~np.isnan(v), v
    if kind in ('i', 'u', 'b'):
        v = a.astype(np.float64)
        return np.ones(len(v), dtype=bool), v
    s = pd.Series(a)
    return s.notna().to_numpy(), pd.to_numeric(s, errors='coerce').to_numpy(dtype=np.float64, na_value=np.nan)


def _winsor_mad_scale(vals, floor_v, zero_anchor):
    v = vals[np.isfinite(vals)]
    if len(v) < 2:
        return np.nan
    ctr = 0.0 if zero_anchor else float(np.median(v))
    mad_s = 1.4826 * float(np.median(np.abs(v - ctr)))
    lo = float(np.percentile(v, 5.0))
    hi = float(np.percentile(v, 95.0))
    w_sd = float(np.std(np.clip(v, lo, hi), ddof=1))
    sc = max(mad_s, 0.5 * w_sd, floor_v)
    return sc if (np.isfinite(sc) and sc > 1e-30) else np.nan


def _ema_clip_free(arr, valid_mask, half_life, klen, allow_mask):
    w = 0.5 ** (np.arange(klen, dtype=np.float64) / float(half_life))
    w_sum = float(w.sum())
    v_ok = valid_mask & np.isfinite(arr)
    vals = np.where(v_ok, arr, 0.0)
    num = np.convolve(vals, w, mode='full')[: len(arr)]
    den = np.convolve(v_ok.astype(np.float64), w, mode='full')[: len(arr)]
    ok = v_ok & (den >= 0.50 * w_sum) & allow_mask
    out = np.full(len(arr), np.nan, dtype=np.float64)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(mask_ext, half_life, klen, allow_ext):
    w = 0.5 ** (np.arange(klen, dtype=np.float64) / float(half_life))
    w_sum = float(w.sum())
    den = np.convolve(mask_ext.astype(np.float64), w, mode='full')[: len(mask_ext)]
    return mask_ext & (den >= 0.50 * w_sum) & allow_ext


def _dedup_3key_last(k1, av, ts):
    n = len(av)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_mono = bool(
        np.all(
            (k1[1:] > k1[:-1])
            | (
                (k1[1:] == k1[:-1])
                & ((av[1:] > av[:-1]) | ((av[1:] == av[:-1]) & (ts[1:] >= ts[:-1])))
            )
        )
    )
    if is_mono:
        order = np.arange(n, dtype=np.int64)
        k1s, avs = k1, av
    else:
        order = np.lexsort((ts, av, k1))
        k1s, avs = k1[order], av[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (k1s[:-1] != k1s[1:]) | (avs[:-1] != avs[1:])
    keep[-1] = True
    return order[keep]


def _valid_subsets(venues, min_v, req_coin, coin_set):
    nv = len(venues)
    subs = []
    for mask in range(1, 1 << nv):
        sub = tuple(venues[i] for i in range(nv) if (mask >> i) & 1)
        if len(sub) < min_v:
            continue
        if req_coin and not any(v in coin_set for v in sub):
            continue
        subs.append(sub)
    subs.sort(key=lambda s: (-len(s), s))
    return subs


def _compute_dense_1h_vol(px_arr, bar_close_ms):
    n_bars = len(bar_close_ms)
    sig_eff = np.full(n_bars, np.nan, dtype=np.float64)
    r_1h_bar = np.full(n_bars, np.nan, dtype=np.float64)
    p_flat_24h = np.zeros(n_bars, dtype=bool)
    if n_bars == 0:
        return sig_eff, r_1h_bar, p_flat_24h
    t0 = int(bar_close_ms[0])
    t1 = int(bar_close_ms[-1])
    n_h = int((t1 - t0) // BAR_MS) + 1
    dense_p = np.full(n_h, np.nan, dtype=np.float64)
    pos_h = ((bar_close_ms - t0) // BAR_MS).astype(np.int64)
    clean_p = np.where(np.isfinite(px_arr) & (px_arr > 0.0), px_arr, np.nan)
    dense_p[pos_h] = clean_p
    r_1h = np.full(n_h, np.nan, dtype=np.float64)
    ok_r = np.isfinite(dense_p[1:]) & np.isfinite(dense_p[:-1])
    if ok_r.any():
        lr = np.log(dense_p[1:][ok_r] / dense_p[:-1][ok_r])
        lr = np.where(np.abs(lr) <= 1.0, lr, np.nan)
        r_1h[1:][ok_r] = lr
    r_1h_bar[:] = r_1h[pos_h]
    ann = math.sqrt(8760.0)
    r_ok = np.isfinite(r_1h)
    r_val = np.where(r_ok, r_1h, 0.0)
    cs_c = np.concatenate(([0], np.cumsum(r_ok.astype(np.int64))))
    cs_s = np.concatenate(([0.0], np.cumsum(r_val)))
    cs_q = np.concatenate(([0.0], np.cumsum(r_val * r_val)))
    s2 = np.full(n_h, np.nan, dtype=np.float64)
    s20 = np.full(n_h, np.nan, dtype=np.float64)
    for win, min_c, out_s in ((48, 24, s2), (480, 240, s20)):
        i_end = np.arange(1, n_h + 1, dtype=np.int64)
        i_beg = np.maximum(0, i_end - win)
        cnt = cs_c[i_end] - cs_c[i_beg]
        valid = cnt >= min_c
        if valid.any():
            mu = (cs_s[i_end[valid]] - cs_s[i_beg[valid]]) / cnt[valid]
            var = ((cs_q[i_end[valid]] - cs_q[i_beg[valid]]) - cnt[valid] * mu * mu) / np.maximum(cnt[valid] - 1, 1)
            out_s[valid] = np.sqrt(np.maximum(var, 0.0)) * ann
    se_h = np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)
    sig_eff[:] = se_h[pos_h]
    for bi in range(n_bars):
        hi = int(pos_h[bi])
        lo = max(0, hi - 23)
        fin = dense_p[lo : hi + 1]
        fin = fin[np.isfinite(fin)]
        if (hi >= 23 and len(fin) < 2) or (
            len(fin) >= 2 and (float(np.median(fin)) <= 1e-30 or float(np.ptp(fin)) <= 1e-12 * float(np.median(fin)))
        ):
            p_flat_24h[bi] = True
    return sig_eff, r_1h_bar, p_flat_24h


def _ingest_hb_liq(liq_df, bar_close_ms, blk_close_ms, blk_start_ms, blk_has_close, cid0, raw_start_ms, shift_ms, use_cnt_geom, active_ex):
    n_blk = len(blk_close_ms)
    s_arr = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
    l_arr = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
    sz_arr = np.full((2, 3, n_blk), np.nan, dtype=np.float64) if use_cnt_geom else None
    lz_arr = np.full((2, 3, n_blk), np.nan, dtype=np.float64) if use_cnt_geom else None
    frz = np.zeros((2, 3, n_blk), dtype=bool)
    if liq_df is None or len(liq_df) == 0 or len(active_ex) == 0:
        return s_arr, l_arr, sz_arr, lz_arr, frz
    sym_map = {SYMBOLS[0]: 0, SYMBOLS[1]: 1}
    ex_map = {LIQ_VENUES[i]: i for i in active_ex}
    bkt_map = {str(k): k for k in range(1, 8)}
    col_s = 'short_count' if use_cnt_geom else 'short_liquidation'
    col_l = 'long_count' if use_cnt_geom else 'long_liquidation'
    max_close_ms = int(bar_close_ms[-1])
    n_tot = len(liq_df)
    n_bars = len(bar_close_ms)
    sym_codes, sym_lut = _codes_lut(liq_df['symbol'], sym_map, False)
    ex_codes, ex_lut = _codes_lut(liq_df['exchange'], ex_map, False)
    var_codes, var_lut = _codes_lut(liq_df['variant'], bkt_map, True)
    av_col = liq_df['available_ts'].to_numpy(copy=False)
    ts_col = liq_df['ts'].to_numpy(copy=False)
    s_col = liq_df[col_s].to_numpy(copy=False)
    l_col = liq_df[col_l].to_numpy(copy=False)
    for s_i in (0, 1):
        corrupt_b = {e_i: np.zeros(n_blk, dtype=bool) for e_i in active_ex}
        buckets = {e_i: [[], [], [], [], [], []] for e_i in active_ex}
        for start in range(0, n_tot, CHUNK_ROWS):
            stop = min(start + CHUNK_ROWS, n_tot)
            sc = _map_codes(sym_codes[start:stop], sym_lut)
            m = sc == s_i
            if not m.any():
                continue
            ec = _map_codes(ex_codes[start:stop], ex_lut)
            vc = _map_codes(var_codes[start:stop], var_lut)
            m = m & (ec >= 0) & (vc >= 1)
            if not m.any():
                continue
            r = np.flatnonzero(m)
            av = _num_chunk(av_col[start:stop][r])[1]
            ts = _num_chunk(ts_col[start:stop][r])[1]
            ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close_ms)) & (av >= ts)
            if not ok_t.any():
                continue
            r = r[ok_t]
            av_i = av[ok_t].astype(np.int64)
            ts_i = ts[ok_t].astype(np.int64)
            ec_i = ec[r]
            vc_i = vc[r].astype(np.int8)
            pos = np.searchsorted(bar_close_ms, av_i, side='left')
            in_b = pos < n_bars
            if not in_b.any():
                continue
            r = r[in_b]
            pos = pos[in_b]
            av_i = av_i[in_b]
            ts_i = ts_i[in_b]
            ec_i = ec_i[in_b]
            vc_i = vc_i[in_b]
            bc_row = bar_close_ms[pos]
            b_idx = ((bc_row - shift_ms - 1) // BLK_MS + 1) - cid0
            b_av = ((av_i - shift_ms - 1) // BLK_MS + 1) - cid0
            ok_b = (b_idx == b_av) & (b_idx >= 0) & (b_idx < n_blk)
            if not ok_b.any():
                continue
            bi_cl = np.clip(b_idx, 0, n_blk - 1)
            ok_b = ok_b & blk_has_close[bi_cl] & (blk_close_ms[bi_cl] >= raw_start_ms)
            if not ok_b.any():
                continue
            r = r[ok_b]
            b_ok = b_idx[ok_b].astype(np.int32)
            av_ok = av_i[ok_b]
            ts_ok = ts_i[ok_b]
            ec_ok = ec_i[ok_b]
            vc_ok = vc_i[ok_b]
            s_nn, sv = _num_chunk(s_col[start:stop][r])
            l_nn, lv = _num_chunk(l_col[start:stop][r])
            bad = (s_nn & ~np.isfinite(sv)) | (l_nn & ~np.isfinite(lv))
            if use_cnt_geom:
                bad = bad | (s_nn & (sv < 0.0)) | (l_nn & (lv < 0.0))
            for e_i in active_ex:
                em = ec_ok == e_i
                if not em.any():
                    continue
                if bad[em].any():
                    corrupt_b[e_i][b_ok[em & bad]] = True
                bk = buckets[e_i]
                bk[0].append(av_ok[em])
                bk[1].append(ts_ok[em])
                bk[2].append(vc_ok[em])
                bk[3].append(b_ok[em])
                bk[4].append(sv[em])
                bk[5].append(lv[em])
            del r, av, ts, sc, ec, vc, m

        for e_i in active_ex:
            bk = buckets.pop(e_i)
            if not bk[0]:
                continue
            av_all = np.concatenate(bk[0])
            ts_all = np.concatenate(bk[1])
            vc_all = np.concatenate(bk[2])
            bi_all = np.concatenate(bk[3]).astype(np.int32)
            sv_all = np.concatenate(bk[4])
            lv_all = np.concatenate(bk[5])
            del bk
            keep = _dedup_3key_last(vc_all.astype(np.int64), av_all, ts_all)
            av_d = av_all[keep]
            vc_d = vc_all[keep]
            bi_d = bi_all[keep]
            sv_d = sv_all[keep]
            lv_d = lv_all[keep]
            del av_all, ts_all, vc_all, bi_all, sv_all, lv_all, keep
            rel_min = np.clip((av_d - blk_start_ms[bi_d] - 1) // 60000, 0, 511)
            uniq_m = np.unique((bi_d.astype(np.int64) << 10) | rel_min.astype(np.int64))
            min_cnt = np.bincount((uniq_m >> 10).astype(np.int64), minlength=n_blk)
            sv_c = np.where(np.isfinite(sv_d), sv_d if use_cnt_geom else np.abs(sv_d), 0.0)
            lv_c = np.where(np.isfinite(lv_d), lv_d if use_cnt_geom else np.abs(lv_d), 0.0)
            s_sum = np.bincount(bi_d, weights=sv_c, minlength=n_blk)
            l_sum = np.bincount(bi_d, weights=lv_c, minlength=n_blk)
            sz_sum = None
            lz_sum = None
            if use_cnt_geom:
                zk = vc_d.astype(np.float64) - 4.0
                sz_sum = np.bincount(bi_d, weights=sv_c * zk, minlength=n_blk)
                lz_sum = np.bincount(bi_d, weights=lv_c * zk, minlength=n_blk)
                del zk
            del av_d, vc_d, bi_d, sv_d, lv_d, sv_c, lv_c, uniq_m, rel_min
            ok_blk = blk_has_close & (blk_close_ms >= raw_start_ms) & (~corrupt_b[e_i]) & (min_cnt >= 240)
            if e_i == 1:
                ok_blk = ok_blk & ~((blk_start_ms < BYBIT_RESET_MS) & (BYBIT_RESET_MS < blk_close_ms))
            s_raw_b = np.where(ok_blk, s_sum, np.nan)
            l_raw_b = np.where(ok_blk, l_sum, np.nan)
            s_out = s_raw_b.copy()
            l_out = l_raw_b.copy()
            sz_raw_b = None
            lz_raw_b = None
            sz_out = None
            lz_out = None
            if use_cnt_geom:
                sz_raw_b = np.where(ok_blk, sz_sum, np.nan)
                lz_raw_b = np.where(ok_blk, lz_sum, np.nan)
                sz_out = sz_raw_b.copy()
                lz_out = lz_raw_b.copy()
            for b in range(n_blk):
                if not np.isfinite(s_raw_b[b]):
                    continue
                lo = max(0, b - 8)
                ws = s_raw_b[lo : b + 1]
                wl = l_raw_b[lo : b + 1]
                fin = np.isfinite(ws) & np.isfinite(wl)
                if int(fin.sum()) >= 6:
                    fs = ws[fin][-6:]
                    fl = wl[fin][-6:]
                    tot_ok = (float(np.min(fs + fl)) >= 5.0) if use_cnt_geom else (float(np.min(fs + fl)) > 0.0)
                    is_flat = tot_ok and float(np.ptp(fs)) <= 1e-12 and float(np.ptp(fl)) <= 1e-12
                    if is_flat and use_cnt_geom:
                        fsz = sz_raw_b[lo : b + 1][fin][-6:]
                        flz = lz_raw_b[lo : b + 1][fin][-6:]
                        is_flat = float(np.ptp(fsz)) <= 1e-12 and float(np.ptp(flz)) <= 1e-12
                    if is_flat:
                        frz[s_i, e_i, b] = True
                        s_out[b] = np.nan
                        l_out[b] = np.nan
                        if use_cnt_geom:
                            sz_out[b] = np.nan
                            lz_out[b] = np.nan
            s_arr[s_i, e_i] = s_out
            l_arr[s_i, e_i] = l_out
            if use_cnt_geom:
                sz_arr[s_i, e_i] = sz_out
                lz_arr[s_i, e_i] = lz_out
        del buckets, corrupt_b
    return s_arr, l_arr, sz_arr, lz_arr, frz


def _ingest_hb_fund(fund_df, bar_close_ms, blk_close_ms, blk_has_close, cid0, raw_start_ms, shift_ms, use_settled, active_ex):
    n_blk = len(blk_close_ms)
    f_arr = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, 3, n_blk), dtype=bool)
    if fund_df is None or len(fund_df) == 0 or len(active_ex) == 0:
        return f_arr, frz
    sym_map = {SYMBOLS[0]: 0, SYMBOLS[1]: 1}
    ex_map = {FUND_VENUES[i]: i for i in active_ex}
    var_map = {'native': 1}
    col = 'funding_rate' if use_settled else 'indicative_funding_rate'
    min_cnt = 1 if use_settled else 5
    max_close_ms = int(bar_close_ms[-1])
    n_tot = len(fund_df)
    n_bars = len(bar_close_ms)
    sym_codes, sym_lut = _codes_lut(fund_df['symbol'], sym_map, False)
    ex_codes, ex_lut = _codes_lut(fund_df['exchange'], ex_map, False)
    var_codes, var_lut = _codes_lut(fund_df['variant'], var_map, False)
    av_col = fund_df['available_ts'].to_numpy(copy=False)
    ts_col = fund_df['ts'].to_numpy(copy=False)
    v_col = fund_df[col].to_numpy(copy=False)
    pairs = [(s_i, e_i) for s_i in (0, 1) for e_i in active_ex]
    corrupt_b = {p: np.zeros(n_blk, dtype=bool) for p in pairs}
    buckets = {p: [[], [], [], []] for p in pairs}
    for start in range(0, n_tot, CHUNK_ROWS):
        stop = min(start + CHUNK_ROWS, n_tot)
        sc = _map_codes(sym_codes[start:stop], sym_lut)
        ec = _map_codes(ex_codes[start:stop], ex_lut)
        vc = _map_codes(var_codes[start:stop], var_lut)
        m = (sc >= 0) & (ec >= 0) & (vc == 1)
        if not m.any():
            continue
        r = np.flatnonzero(m)
        av = _num_chunk(av_col[start:stop][r])[1]
        ts = _num_chunk(ts_col[start:stop][r])[1]
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close_ms)) & (av >= ts)
        if not ok_t.any():
            continue
        r = r[ok_t]
        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        sc_i = sc[r]
        ec_i = ec[r]
        pos = np.searchsorted(bar_close_ms, av_i, side='left')
        in_b = pos < n_bars
        if not in_b.any():
            continue
        r = r[in_b]
        pos = pos[in_b]
        av_i = av_i[in_b]
        ts_i = ts_i[in_b]
        sc_i = sc_i[in_b]
        ec_i = ec_i[in_b]
        bc_row = bar_close_ms[pos]
        b_idx = ((bc_row - shift_ms - 1) // BLK_MS + 1) - cid0
        b_av = ((av_i - shift_ms - 1) // BLK_MS + 1) - cid0
        ok_b = (b_idx == b_av) & (b_idx >= 0) & (b_idx < n_blk)
        if not ok_b.any():
            continue
        bi_cl = np.clip(b_idx, 0, n_blk - 1)
        in_1h = (av_i > blk_close_ms[bi_cl] - BAR_MS) & (av_i <= blk_close_ms[bi_cl])
        ok_b = ok_b & in_1h & blk_has_close[bi_cl] & (blk_close_ms[bi_cl] >= raw_start_ms)
        if not ok_b.any():
            continue
        r = r[ok_b]
        b_ok = b_idx[ok_b].astype(np.int32)
        av_ok = av_i[ok_b]
        ts_ok = ts_i[ok_b]
        sc_ok = sc_i[ok_b]
        ec_ok = ec_i[ok_b]
        nn, vv = _num_chunk(v_col[start:stop][r])
        bad = nn & (~np.isfinite(vv) | (np.abs(vv) > 5.0))
        for p in pairs:
            em = (sc_ok == p[0]) & (ec_ok == p[1])
            if not em.any():
                continue
            if bad[em].any():
                corrupt_b[p][b_ok[em & bad]] = True
            bk = buckets[p]
            bk[0].append(av_ok[em])
            bk[1].append(ts_ok[em])
            bk[2].append(b_ok[em])
            bk[3].append(vv[em])

    for p in pairs:
        s_i, e_i = p
        bk = buckets.pop(p)
        if not bk[0]:
            continue
        av_all = np.concatenate(bk[0])
        ts_all = np.concatenate(bk[1])
        bi_all = np.concatenate(bk[2])
        vl_all = np.concatenate(bk[3])
        del bk
        keep = _dedup_3key_last(bi_all.astype(np.int64), av_all, ts_all)
        bi_d = bi_all[keep]
        vl_d = vl_all[keep]
        fin = np.isfinite(vl_d)
        bi_d = bi_d[fin]
        vl_d = vl_d[fin]
        del av_all, ts_all, bi_all, vl_all, keep
        f_raw_b = np.full(n_blk, np.nan, dtype=np.float64)
        if len(bi_d) > 0:
            ub, idx_s, cnts = np.unique(bi_d, return_index=True, return_counts=True)
            for k in range(len(ub)):
                b = int(ub[k])
                if corrupt_b[p][b] or int(cnts[k]) < min_cnt:
                    continue
                sl = vl_d[idx_s[k] : idx_s[k] + cnts[k]]
                f_raw_b[b] = float(sl[-1]) if use_settled else float(np.median(sl))
        f_out = f_raw_b.copy()
        for b in range(n_blk):
            if not np.isfinite(f_raw_b[b]):
                continue
            wf = f_raw_b[max(0, b - 8) : b + 1]
            fv = wf[np.isfinite(wf)]
            v_cur = float(f_raw_b[b])
            if len(fv) >= 7 and abs(v_cur - STAT_BASE_PCT) > 5e-4 and abs(v_cur) > 5e-4:
                if int(np.sum(np.abs(fv - v_cur) <= 1e-12)) >= 7:
                    frz[s_i, e_i, b] = True
                    f_out[b] = np.nan
        f_arr[s_i, e_i] = f_out
    return f_arr, frz


def _ingest_native_funding(ctx, close_df, close_bar_pos, blk_has_close, blk_close_ms, raw_start_ms):
    n_blk = len(blk_close_ms)
    f_arr = np.full((2, 1, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, 1, n_blk), dtype=bool)
    fr_src = ctx.funding_rate
    if fr_src is None or len(fr_src) == 0:
        return f_arr, frz
    fr_df = fr_src.reindex(close_df.index)
    iv_src = ctx.funding_interval_hours
    iv_df = iv_src.reindex(close_df.index) if iv_src is not None else None
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in fr_df.columns:
            continue
        fr_raw = fr_df[sym]
        fr_nn = fr_raw.notna().to_numpy()
        fr_v = pd.to_numeric(fr_raw, errors='coerce').to_numpy(dtype=np.float64)
        has_iv = iv_df is not None and sym in iv_df.columns
        iv_nn = None
        iv_v = None
        iv_bad = None
        if has_iv:
            iv_raw = iv_df[sym]
            iv_nn = iv_raw.notna().to_numpy()
            iv_v = pd.to_numeric(iv_raw, errors='coerce').to_numpy(dtype=np.float64)
            iv_bad = iv_nn & (~np.isfinite(iv_v) | (iv_v <= 0.0) | (iv_v > 24.0))
        f_raw = np.full(n_blk, np.nan, dtype=np.float64)
        for b in range(n_blk):
            if (not blk_has_close[b]) or blk_close_ms[b] < raw_start_ms:
                continue
            bp = int(close_bar_pos[b])
            if bp < 0 or (not fr_nn[bp]) or (not np.isfinite(fr_v[bp])):
                continue
            if has_iv:
                if iv_bad[bp]:
                    continue
                iv = float(iv_v[bp]) if iv_nn[bp] else 8.0
            else:
                iv = 8.0
            vp = float(fr_v[bp]) * 100.0 * (8.0 / iv)
            if abs(vp) <= 5.0:
                f_raw[b] = vp
        f_out = f_raw.copy()
        for b in range(n_blk):
            if not np.isfinite(f_raw[b]):
                continue
            wf = f_raw[max(0, b - 8) : b + 1]
            fv = wf[np.isfinite(wf)]
            vc = float(f_raw[b])
            if len(fv) >= 7 and abs(vc - STAT_BASE_PCT) > 5e-4 and abs(vc) > 5e-4:
                if int(np.sum(np.abs(fv - vc) <= 1e-12)) >= 7:
                    frz[s_i, 0, b] = True
                    f_out[b] = np.nan
        f_arr[s_i, 0] = f_out
    return f_arr, frz


def _ingest_m5_series(ctx, name, close_df, bar_close_ms, blk_close_ms, blk_has_close, cid0, raw_start_ms, shift_ms, is_global):
    n_blk = len(blk_close_ms)
    out = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_blk), dtype=bool)
    df = ctx.metric(name)
    if df is None or len(df) == 0:
        return out, frz
    df = df.reindex(close_df.index)
    n_bars = len(bar_close_ms)
    b_bar = ((bar_close_ms - shift_ms - 1) // BLK_MS + 1) - cid0
    ub_m, idx_s_m = np.unique(b_bar, return_index=True)
    idx_e_m = np.append(idx_s_m[1:], n_bars)
    blk_slices = {int(ub_m[k]): (int(idx_s_m[k]), int(idx_e_m[k])) for k in range(len(ub_m))}
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in df.columns:
            continue
        raw_s = df[sym]
        nn = raw_s.notna().to_numpy()
        vv = pd.to_numeric(raw_s, errors='coerce').to_numpy(dtype=np.float64)
        hard_bad = nn & (~np.isfinite(vv) | (vv < 0.0) | (vv > 1000.0))
        soft_bad = nn & np.isfinite(vv) & (vv == 0.0)
        ok_v = nn & np.isfinite(vv) & (vv > 0.0) & (vv <= 1000.0)
        tr = np.full(len(vv), np.nan, dtype=np.float64)
        if is_global:
            tr[ok_v] = -100.0 * vv[ok_v] / (1.0 + vv[ok_v])
        else:
            tr[ok_v] = np.clip(np.log(vv[ok_v]), -6.0, 6.0)
        raw_b = np.full(n_blk, np.nan, dtype=np.float64)
        for b in range(n_blk):
            if (not blk_has_close[b]) or blk_close_ms[b] < raw_start_ms:
                continue
            sl_rng = blk_slices.get(b)
            if sl_rng is None:
                continue
            s0, s1 = sl_rng
            if hard_bad[s0:s1].any():
                continue
            n_nn = int(nn[s0:s1].sum())
            if n_nn == 0 or (float(soft_bad[s0:s1].sum()) / float(n_nn)) > 0.10:
                continue
            fv = tr[s0:s1]
            fv = fv[np.isfinite(fv)]
            if len(fv) < 4:
                continue
            raw_b[b] = float(np.median(fv))
        out_s = raw_b.copy()
        for b in range(n_blk):
            if not np.isfinite(raw_b[b]):
                continue
            t_cur = int(blk_close_ms[b])
            i1 = int(np.searchsorted(bar_close_ms, t_cur, side='right'))
            i0 = int(np.searchsorted(bar_close_ms, t_cur - 32 * BAR_MS, side='right'))
            fv32 = tr[i0:i1]
            fv32 = fv32[np.isfinite(fv32)]
            if len(fv32) >= 12 and len(np.unique(np.round(fv32, 12))) < 3:
                frz[s_i, b] = True
                out_s[b] = np.nan
        out[s_i] = out_s
    return out, frz


def _eval_liq_axis(s_arr, l_arr, sz_arr, lz_arr, l_frz, blk_start_ms, blk_close_ms, eval_b, h_liq, mean_start_ms, venues, min_v, req_coin, liq_wt, use_cnt_geom, ret_orth, r_8h_s):
    klen = 3 * h_liq + 1
    w0 = eval_b - 269
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return np.nan, False, False
    n_ext = eval_b - we0 + 1
    rel_w0 = w0 - we0
    allow_ext = blk_close_ms[we0 : eval_b + 1] >= mean_start_ms
    byb_post = bool(blk_close_ms[eval_b] > BYBIT_RESET_MS)
    solo_byb = (len(venues) == 1 and venues[0] == 1)
    min_req = 90 if (solo_byb and byb_post and blk_start_ms[w0] < BYBIT_RESET_MS) else 135
    elig = []
    for v in venues:
        if v == 1 and (not solo_byb) and byb_post and (blk_start_ms[we0] < BYBIT_RESET_MS):
            continue
        elig.append(v)
    if len(elig) < min_v:
        return np.nan, False, False
    hd_map = {}
    for v in elig:
        fin_v = np.isfinite(s_arr[v, we0 : eval_b + 1]) & np.isfinite(l_arr[v, we0 : eval_b + 1])
        if use_cnt_geom:
            fin_v = fin_v & np.isfinite(sz_arr[v, we0 : eval_b + 1]) & np.isfinite(lz_arr[v, we0 : eval_b + 1])
        hd = fin_v | l_frz[v, we0 : eval_b + 1]
        if v == 1 and byb_post:
            hd = hd & (blk_start_ms[we0 : eval_b + 1] >= BYBIT_RESET_MS)
        if ret_orth:
            hd = hd & np.isfinite(r_8h_s[we0 : eval_b + 1])
        rm = _ema_reach(hd, h_liq, klen, allow_ext)
        if hd[-1] and rm[-1] and int(hd[rel_w0:].sum()) >= min_req and int(rm[rel_w0:].sum()) >= min_req:
            hd_map[v] = hd
    subs = _valid_subsets(tuple(hd_map.keys()), min_v, req_coin, LIQ_COIN_SET)
    has_wd = False
    for sub in subs:
        cm_hd = np.ones(n_ext, dtype=bool)
        for v in sub:
            cm_hd &= hd_map[v]
        rm_hd = _ema_reach(cm_hd, h_liq, klen, allow_ext)
        if cm_hd[-1] and rm_hd[-1] and int(cm_hd[rel_w0:].sum()) >= min_req and int(rm_hd[rel_w0:].sum()) >= min_req:
            has_wd = True
            break
    if not has_wd:
        return np.nan, False, False
    floor_rms_l = 0.05 / math.sqrt(float(h_liq) / 6.0)
    for sub in subs:
        cm_r = np.ones(n_ext, dtype=bool)
        for v in sub:
            v_ok = np.isfinite(s_arr[v, we0 : eval_b + 1]) & np.isfinite(l_arr[v, we0 : eval_b + 1])
            if use_cnt_geom:
                v_ok = v_ok & np.isfinite(sz_arr[v, we0 : eval_b + 1]) & np.isfinite(lz_arr[v, we0 : eval_b + 1])
            if v == 1 and byb_post:
                v_ok = v_ok & (blk_start_ms[we0 : eval_b + 1] >= BYBIT_RESET_MS)
            cm_r &= v_ok
        if ret_orth:
            cm_r &= np.isfinite(r_8h_s[we0 : eval_b + 1])
        if (not cm_r[-1]) or int(cm_r[rel_w0:].sum()) < min_req:
            continue
        rm_r = _ema_reach(cm_r, h_liq, klen, allow_ext)
        if (not rm_r[-1]) or int(rm_r[rel_w0:].sum()) < min_req:
            continue
        m_list = []
        sub_ok = True
        for v in sub:
            sv = s_arr[v, we0 : eval_b + 1]
            lv = l_arr[v, we0 : eval_b + 1]
            t_90 = (sv[rel_w0:] + lv[rel_w0:])[cm_r[rel_w0:]]
            pos_m = t_90 > 0.0
            if int(pos_m.sum()) < 20:
                sub_ok = False
                break
            t_pos = t_90[pos_m]
            med_t = float(np.median(t_pos))
            if use_cnt_geom:
                szv = sz_arr[v, we0 : eval_b + 1]
                lzv = lz_arr[v, we0 : eval_b + 1]
                n0 = 0.50 * med_t
                cap_t = 5.0 * med_t
                w_p = np.minimum(t_pos, cap_t)
                z_p = ((szv[rel_w0:] + lzv[rel_w0:])[cm_r[rel_w0:]][pos_m]) / t_pos
                mu0 = float(np.sum(w_p * z_p) / np.sum(w_p))
                s_c = np.where(cm_r, sv, 0.0)
                l_c = np.where(cm_r, lv, 0.0)
                sz_c = np.where(cm_r, szv, 0.0)
                lz_c = np.where(cm_r, lzv, 0.0)
                lam = np.where(cm_r, ((sz_c + n0 * mu0) / (s_c + n0)) - ((lz_c + n0 * mu0) / (l_c + n0)), np.nan)
            else:
                s_c = np.where(cm_r, sv, 0.0)
                l_c = np.where(cm_r, lv, 0.0)
                lam = np.where(cm_r, np.log1p(s_c / med_t) - np.log1p(l_c / med_t), np.nan)
            lam_90 = lam[rel_w0:][cm_r[rel_w0:]]
            if float(np.std(lam_90, ddof=1)) <= 1e-9:
                sub_ok = False
                break
            sc_l = _winsor_mad_scale(lam_90, 0.01, True)
            if not np.isfinite(sc_l):
                sub_ok = False
                break
            phi_ext = np.where(cm_r, np.tanh(lam / (2.0 * sc_l)), np.nan)
            m_v = _ema_clip_free(phi_ext, cm_r, h_liq, klen, allow_ext)
            if not np.isfinite(m_v[-1]):
                sub_ok = False
                break
            m_list.append(m_v)
        if not sub_ok:
            continue
        m_mat = np.vstack(m_list)
        if liq_wt == '50_50':
            lin_j = [j for j, v in enumerate(sub) if v not in LIQ_COIN_SET]
            coin_j = [j for j, v in enumerate(sub) if v in LIQ_COIN_SET]
            if lin_j and coin_j:
                d_raw = 0.5 * np.mean(m_mat[lin_j], axis=0) + 0.5 * np.mean(m_mat[coin_j], axis=0)
            else:
                d_raw = np.mean(m_mat, axis=0)
        else:
            d_raw = np.mean(m_mat, axis=0)
        cm_m = np.isfinite(d_raw)
        cm_m90 = cm_m[rel_w0:]
        if (not cm_m[-1]) or int(cm_m90.sum()) < min_req:
            continue
        d_90 = d_raw[rel_w0:]
        if ret_orth:
            r_ext = r_8h_s[we0 : eval_b + 1]
            sc_r = _winsor_mad_scale(r_ext[rel_w0:][cm_r[rel_w0:]], 1e-4, True)
            if not np.isfinite(sc_r):
                continue
            mr_ext = _ema_clip_free(np.where(cm_r, np.tanh(r_ext / (2.0 * sc_r)), np.nan), cm_r, h_liq, klen, allow_ext)
            mr_90 = mr_ext[rel_w0:]
            jm = cm_m90 & np.isfinite(mr_90)
            if (not np.isfinite(mr_90[-1])) or int(jm.sum()) < min_req:
                continue
            x = mr_90[jm]
            den_x = float(np.dot(x, x))
            if den_x <= 1e-12:
                continue
            d_90 = d_90 - (float(np.dot(x, d_90[jm])) / den_x) * mr_90
            cm_m90 = jm
        d_fin = d_90[cm_m90]
        if float(np.std(d_fin, ddof=1)) <= 1e-6:
            continue
        rms = float(np.sqrt(np.mean(d_fin * d_fin)))
        return float(d_90[-1]) / max(rms, floor_rms_l), True, False
    return np.nan, True, True


def _eval_fund_axis(f_arr, f_frz, blk_close_ms, eval_b, mean_start_ms, venues, min_v, req_coin, mode_f, ret_orth, r_8h_s):
    h_fast, h_slow = 4, 16
    klen = 3 * h_slow + 1
    w0 = eval_b - 269
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return np.nan, np.nan, np.nan, np.nan, False, False
    n_ext = eval_b - we0 + 1
    rel_w0 = w0 - we0
    allow_ext = blk_close_ms[we0 : eval_b + 1] >= mean_start_ms
    min_req = 135
    wd_map = {}
    for v in venues:
        hd = np.isfinite(f_arr[v, we0 : eval_b + 1]) | f_frz[v, we0 : eval_b + 1]
        if ret_orth:
            hd = hd & np.isfinite(r_8h_s[we0 : eval_b + 1])
        rm = _ema_reach(hd, h_fast, klen, allow_ext) & _ema_reach(hd, h_slow, klen, allow_ext)
        if hd[-1] and rm[-1] and int(hd[rel_w0:].sum()) >= min_req and int(rm[rel_w0:].sum()) >= min_req:
            wd_map[v] = hd
    subs = _valid_subsets(tuple(wd_map.keys()), min_v, req_coin, FUND_COIN_SET)
    has_wd = False
    for sub in subs:
        cm_hd = np.ones(n_ext, dtype=bool)
        for v in sub:
            cm_hd &= wd_map[v]
        rm_hd = _ema_reach(cm_hd, h_fast, klen, allow_ext) & _ema_reach(cm_hd, h_slow, klen, allow_ext)
        if cm_hd[-1] and rm_hd[-1] and int(cm_hd[rel_w0:].sum()) >= min_req and int(rm_hd[rel_w0:].sum()) >= min_req:
            has_wd = True
            break
    if not has_wd:
        return np.nan, np.nan, np.nan, np.nan, False, False
    for sub in subs:
        cm_r = np.ones(n_ext, dtype=bool)
        for v in sub:
            cm_r &= np.isfinite(f_arr[v, we0 : eval_b + 1])
        if ret_orth:
            cm_r &= np.isfinite(r_8h_s[we0 : eval_b + 1])
        if (not cm_r[-1]) or int(cm_r[rel_w0:].sum()) < min_req:
            continue
        rm_r = _ema_reach(cm_r, h_fast, klen, allow_ext) & _ema_reach(cm_r, h_slow, klen, allow_ext)
        if (not rm_r[-1]) or int(rm_r[rel_w0:].sum()) < min_req:
            continue
        zv_list, zl_list, u_imm_list, f_ex_list = [], [], [], []
        sub_ok = True
        for v in sub:
            fv = f_arr[v, we0 : eval_b + 1]
            f_90 = fv[rel_w0:][cm_r[rel_w0:]]
            med_f = float(np.median(f_90))
            sc_f = _winsor_mad_scale(f_90, FLOOR_F_CAP, False)
            if not np.isfinite(sc_f):
                sub_ok = False
                break
            fv_cap = med_f + 4.0 * sc_f * np.tanh((fv - med_f) / (4.0 * sc_f))
            ef = _ema_clip_free(fv_cap, cm_r, h_fast, klen, allow_ext)
            es = _ema_clip_free(fv_cap, cm_r, h_slow, klen, allow_ext)
            vel = ef - es
            e_stat = fv - STAT_BASE_PCT
            sc_st = _winsor_mad_scale(e_stat[rel_w0:][cm_r[rel_w0:]], FLOOR_FV, True)
            if not np.isfinite(sc_st):
                sub_ok = False
                break
            u_st = 3.0 * np.tanh(e_stat / (3.0 * sc_st))
            el4 = _ema_clip_free(u_st, cm_r, h_fast, klen, allow_ext)
            el3 = _ema_clip_free(u_st, cm_r, 3, 10, allow_ext)
            cm_m = np.isfinite(vel) & np.isfinite(el4)
            if (not cm_m[-1]) or int(cm_m[rel_w0:].sum()) < min_req:
                sub_ok = False
                break
            sc_v = _winsor_mad_scale(vel[rel_w0:][cm_m[rel_w0:]], FLOOR_FV, True)
            if not np.isfinite(sc_v):
                sub_ok = False
                break
            zv_list.append(3.0 * np.tanh(vel[rel_w0:] / (3.0 * sc_v)))
            zl_list.append(el4[rel_w0:])
            u_imm_v = 0.5 * float(u_st[-1]) + 0.5 * (float(el3[-1]) if np.isfinite(el3[-1]) else float(u_st[-1]))
            u_imm_list.append(u_imm_v)
            f_ex_list.append(float(fv[-1] - STAT_BASE_PCT))
        if not sub_ok:
            continue
        mu_v = np.mean(np.vstack(zv_list), axis=0)
        mu_l = np.mean(np.vstack(zl_list), axis=0)
        cm_m90 = np.isfinite(mu_v) & np.isfinite(mu_l)
        if (not cm_m90[-1]) or int(cm_m90.sum()) < min_req:
            continue
        if ret_orth:
            r_ext = r_8h_s[we0 : eval_b + 1]
            sc_r = _winsor_mad_scale(r_ext[rel_w0:][cm_r[rel_w0:]], 1e-4, True)
            if not np.isfinite(sc_r):
                continue
            ur = np.where(cm_r, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
            ef_r = _ema_clip_free(ur, cm_r, h_fast, klen, allow_ext)[rel_w0:]
            es_r = _ema_clip_free(ur, cm_r, h_slow, klen, allow_ext)[rel_w0:]
            jm = cm_m90 & np.isfinite(ef_r) & np.isfinite(es_r)
            if (not np.isfinite(ef_r[-1])) or (not np.isfinite(es_r[-1])) or int(jm.sum()) < min_req:
                continue
            xm = np.column_stack((ef_r[jm], es_r[jm]))
            xtx = xm.T @ xm
            det = float(xtx[0, 0] * xtx[1, 1] - xtx[0, 1] * xtx[1, 0])
            if float(xtx[0, 0]) <= 1e-12 or float(xtx[1, 1]) <= 1e-12 or det <= 1e-12 * max(float(xtx[0, 0] * xtx[1, 1]), 1e-12):
                continue
            beta = np.linalg.solve(xtx, xm.T @ mu_v[jm])
            mu_v = mu_v - float(beta[0]) * ef_r - float(beta[1]) * es_r
            cm_m90 = jm
        mv_fin = mu_v[cm_m90]
        ml_fin = mu_l[cm_m90]
        z_fvel = float(mu_v[-1]) / max(float(np.sqrt(np.mean(mv_fin * mv_fin))), FLOOR_RMS_F)
        z_flvl = float(mu_l[-1]) / max(float(np.sqrt(np.mean(ml_fin * ml_fin))), FLOOR_RMS_F)
        u_imm = float(np.mean(u_imm_list))
        f_ex_cur = float(np.mean(f_ex_list))
        if mode_f == 'flvl' and float(np.std(ml_fin, ddof=1)) <= 1e-9:
            return 0.0, 0.0, u_imm, f_ex_cur, True, False
        return z_fvel, z_flvl, u_imm, f_ex_cur, True, False
    return np.nan, np.nan, np.nan, np.nan, True, True


def _eval_single_stream(arr_s, frz_s, blk_close_ms, eval_b, h_s, mean_start_ms, use_med, w_len=270, min_req=135):
    klen = 3 * h_s + 1
    w0 = eval_b - (w_len - 1)
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return np.nan, False, False
    rel_w0 = w0 - we0
    allow_ext = blk_close_ms[we0 : eval_b + 1] >= mean_start_ms
    hd = np.isfinite(arr_s[we0 : eval_b + 1]) | frz_s[we0 : eval_b + 1]
    rm_hd = _ema_reach(hd, h_s, klen, allow_ext)
    if (not hd[-1]) or (not rm_hd[-1]) or int(hd[rel_w0:].sum()) < min_req or int(rm_hd[rel_w0:].sum()) < min_req:
        return np.nan, False, False
    cm_r = np.isfinite(arr_s[we0 : eval_b + 1])
    rm_r = _ema_reach(cm_r, h_s, klen, allow_ext)
    if (not cm_r[-1]) or (not rm_r[-1]) or int(cm_r[rel_w0:].sum()) < min_req or int(rm_r[rel_w0:].sum()) < min_req:
        return np.nan, True, True
    raw_ext = arr_s[we0 : eval_b + 1]
    r_90 = raw_ext[rel_w0:][cm_r[rel_w0:]]
    if float(np.std(r_90, ddof=1)) <= 1e-9:
        return np.nan, True, True
    ctr = float(np.median(r_90)) if use_med else 0.0
    sc = _winsor_mad_scale(r_90, 1e-4, not use_med)
    if not np.isfinite(sc):
        return np.nan, True, True
    m_ext = _ema_clip_free(np.where(cm_r, np.tanh((raw_ext - ctr) / (2.0 * sc)), np.nan), cm_r, h_s, klen, allow_ext)
    m_90 = m_ext[rel_w0:]
    cm_m = np.isfinite(m_90)
    if (not cm_m[-1]) or int(cm_m.sum()) < min_req or float(np.std(m_90[cm_m], ddof=1)) <= 1e-6:
        return np.nan, True, True
    rms = float(np.sqrt(np.mean(m_90[cm_m] ** 2)))
    floor_rms = 0.05 / math.sqrt(float(h_s) / 6.0)
    return float(m_90[-1]) / max(rms, floor_rms), True, False


def _eval_kl_rvol(r_8h_s, rv_24h_s, rv_frz_s, blk_close_ms, eval_b, h_s, mean_start_ms):
    klen = 3 * h_s + 1
    w0 = eval_b - 539
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return np.nan, False, False
    rel_w0 = w0 - we0
    allow_ext = blk_close_ms[we0 : eval_b + 1] >= mean_start_ms
    hd = np.isfinite(r_8h_s[we0 : eval_b + 1]) & (np.isfinite(rv_24h_s[we0 : eval_b + 1]) | rv_frz_s[we0 : eval_b + 1])
    rm_hd = _ema_reach(hd, h_s, klen, allow_ext)
    if (not hd[-1]) or (not rm_hd[-1]) or int(hd[rel_w0:].sum()) < 270 or int(rm_hd[rel_w0:].sum()) < 270:
        return np.nan, False, False
    cm_r = np.isfinite(r_8h_s[we0 : eval_b + 1]) & np.isfinite(rv_24h_s[we0 : eval_b + 1])
    rm_r = _ema_reach(cm_r, h_s, klen, allow_ext)
    if (not cm_r[-1]) or (not rm_r[-1]) or int(cm_r[rel_w0:].sum()) < 270 or int(rm_r[rel_w0:].sum()) < 270:
        return np.nan, True, True
    r_ext = r_8h_s[we0 : eval_b + 1]
    rv_ext = rv_24h_s[we0 : eval_b + 1]
    r_180 = r_ext[rel_w0:][cm_r[rel_w0:]]
    rv_180 = rv_ext[rel_w0:][cm_r[rel_w0:]]
    if float(np.std(r_180, ddof=1)) <= 1e-9 or float(np.std(rv_180, ddof=1)) <= 1e-9:
        return np.nan, True, True
    sc_r = _winsor_mad_scale(r_180, 1e-4, True)
    sc_v = _winsor_mad_scale(rv_180, 1e-4, False)
    if (not np.isfinite(sc_r)) or (not np.isfinite(sc_v)):
        return np.nan, True, True
    z_rv = np.clip((rv_ext - float(np.median(rv_180))) / sc_v, -3.0, 3.0)
    w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
    q_ext = np.where(cm_r, np.tanh(r_ext / (2.0 * sc_r)) * w_rv, np.nan)
    m_ext = _ema_clip_free(q_ext, cm_r, h_s, klen, allow_ext)
    m_180 = m_ext[rel_w0:]
    cm_m = np.isfinite(m_180)
    if (not cm_m[-1]) or int(cm_m.sum()) < 270 or float(np.std(m_180[cm_m], ddof=1)) <= 1e-6:
        return np.nan, True, True
    rms = float(np.sqrt(np.mean(m_180[cm_m] ** 2)))
    floor_rv = 0.04 / math.sqrt(float(h_s) / 6.0)
    return float(m_180[-1]) / max(rms, floor_rv), True, False


def target_weights(ctx, params=None):
    profile_cfg = _profiles()
    prof = 'p01' if (not params or params.get('profile') is None) else str(params['profile'])
    if prof not in profile_cfg:
        raise ValueError('Unknown profile: ' + prof)
    cfg = profile_cfg[prof]
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)
    out = pd.DataFrame(0.0, index=close_df.index, columns=list(close_df.columns), dtype=np.float64)
    if not all(s in close_df.columns for s in SYMBOLS):
        return out

    bar_open_ms = _to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(cfg['shift_h']) * BAR_MS
    cid_bar = (bar_close_ms - shift_ms - 1) // BLK_MS + 1
    cid0 = int(cid_bar[0])
    cid1 = int(cid_bar[-1])
    n_blk = cid1 - cid0 + 1
    blk_close_ms = (np.arange(cid0, cid1 + 1, dtype=np.int64)) * BLK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLK_MS
    blk_has_close = np.zeros(n_blk, dtype=bool)
    close_bar_pos = np.full(n_blk, -1, dtype=np.int64)
    is_blk_close = np.zeros(n_bars, dtype=bool)
    b_of_bar = (cid_bar - cid0).astype(np.int64)
    for i in range(n_bars):
        b = int(b_of_bar[i])
        if bar_close_ms[i] == blk_close_ms[b]:
            blk_has_close[b] = True
            close_bar_pos[b] = i
            is_blk_close[i] = True

    mode = cfg['mode']
    raw_start_ms = (KL_RAW_START_MS if mode == 'kl_rvol' else BASE_RAW_START_MS) + shift_ms
    mean_start_ms = raw_start_ms + (18 if mode == 'kl_rvol' else 48) * BLK_MS
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    px = np.vstack([pd.to_numeric(close_df[s], errors='coerce').to_numpy(dtype=np.float64) for s in SYMBOLS])
    sig_eff = np.full((2, n_bars), np.nan, dtype=np.float64)
    r_1h_b = np.full((2, n_bars), np.nan, dtype=np.float64)
    p_flat_24h = np.zeros((2, n_bars), dtype=bool)
    r_8h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blk), dtype=bool)
    for s_i in (0, 1):
        sig_eff[s_i], r_1h_b[s_i], p_flat_24h[s_i] = _compute_dense_1h_vol(px[s_i], bar_close_ms)
        px_b = np.full(n_blk, np.nan, dtype=np.float64)
        for b in range(n_blk):
            bp = int(close_bar_pos[b])
            if bp >= 0 and np.isfinite(px[s_i, bp]) and px[s_i, bp] > 0.0:
                px_b[b] = px[s_i, bp]
        for b in range(1, n_blk):
            if blk_close_ms[b] >= raw_start_ms and np.isfinite(px_b[b]) and np.isfinite(px_b[b - 1]):
                lr = float(math.log(px_b[b] / px_b[b - 1]))
                if abs(lr) <= 1.0:
                    r_8h[s_i, b] = lr
        if mode == 'kl_rvol':
            for b in range(n_blk):
                if (not blk_has_close[b]) or blk_close_ms[b] < raw_start_ms:
                    continue
                t_c = int(blk_close_ms[b])
                i1 = int(np.searchsorted(bar_close_ms, t_c, side='right'))
                i0 = int(np.searchsorted(bar_close_ms, t_c - 24 * BAR_MS, side='right'))
                rr = r_1h_b[s_i, i0:i1]
                rr = rr[np.isfinite(rr)]
                if len(rr) >= 12:
                    msq = float(np.mean(rr * rr))
                    if msq <= 1e-24:
                        rv_frz[s_i, b] = True
                    else:
                        rv_24h[s_i, b] = 0.5 * math.log(msq)

    s_liq = None
    l_liq = None
    sz_liq = None
    lz_liq = None
    l_frz = None
    f_arr = None
    f_frz = None
    m5_arr = None
    m5_frz = None
    if mode == 'hb':
        liq_df = ctx.hyblock('hb_liquidation')
        s_liq, l_liq, sz_liq, lz_liq, l_frz = _ingest_hb_liq(
            liq_df, bar_close_ms, blk_close_ms, blk_start_ms, blk_has_close, cid0,
            raw_start_ms, shift_ms, cfg['use_cnt_geom'], cfg['liq_sub']
        )
        del liq_df
        if len(cfg['fund_sub']) > 0:
            fund_df = ctx.hyblock('hb_funding_rate')
            f_arr, f_frz = _ingest_hb_fund(
                fund_df, bar_close_ms, blk_close_ms, blk_has_close, cid0,
                raw_start_ms, shift_ms, cfg['settled_hb'], cfg['fund_sub']
            )
            del fund_df
    elif mode == 'hb_fvel_only':
        fund_df = ctx.hyblock('hb_funding_rate')
        f_arr, f_frz = _ingest_hb_fund(
            fund_df, bar_close_ms, blk_close_ms, blk_has_close, cid0,
            raw_start_ms, shift_ms, cfg['settled_hb'], cfg['fund_sub']
        )
        del fund_df
    elif mode in ('kl_nat_f', 'm5_tkr_nat_f'):
        f_arr, f_frz = _ingest_native_funding(ctx, close_df, close_bar_pos, blk_has_close, blk_close_ms, raw_start_ms)
        if mode == 'm5_tkr_nat_f':
            m5_arr, m5_frz = _ingest_m5_series(ctx, 'taker_buy_sell_ratio', close_df, bar_close_ms, blk_close_ms, blk_has_close, cid0, raw_start_ms, shift_ms, False)
    elif mode == 'm5_glob':
        m5_arr, m5_frz = _ingest_m5_series(ctx, 'global_account_ls_ratio', close_df, bar_close_ms, blk_close_ms, blk_has_close, cid0, raw_start_ms, shift_ms, True)

    z_pri = np.full((2, n_blk), np.nan, dtype=np.float64)
    pri_v = np.zeros((2, n_blk), dtype=bool)
    pri_fl = np.zeros((2, n_blk), dtype=bool)
    z_fvel = np.full((2, n_blk), np.nan, dtype=np.float64)
    z_flvl = np.full((2, n_blk), np.nan, dtype=np.float64)
    u_imm_a = np.full((2, n_blk), np.nan, dtype=np.float64)
    f_ex_a = np.full((2, n_blk), np.nan, dtype=np.float64)
    fnd_v = np.zeros((2, n_blk), dtype=bool)
    fnd_fl = np.zeros((2, n_blk), dtype=bool)

    delay_b = int(cfg['delay_b'])
    h_liq = int(cfg['h_liq'])
    need_fund = cfg['gate'] != 'none'
    wave_warm_ms = active_start_ms - 45 * 3 * BLK_MS
    zero_frz = np.zeros(n_blk, dtype=bool)

    for b in range(n_blk):
        if (not blk_has_close[b]) or blk_close_ms[b] < wave_warm_ms:
            continue
        eb = b - delay_b
        for s_i in (0, 1):
            if mode == 'hb':
                zv, ok, fl = _eval_liq_axis(
                    s_liq[s_i], l_liq[s_i],
                    sz_liq[s_i] if sz_liq is not None else None,
                    lz_liq[s_i] if lz_liq is not None else None,
                    l_frz[s_i], blk_start_ms, blk_close_ms, eb, h_liq, mean_start_ms,
                    cfg['liq_sub'], cfg['min_vl'], cfg['req_coin_l'], cfg['liq_wt'],
                    cfg['use_cnt_geom'], cfg['ret_orth'], r_8h[s_i]
                )
                z_pri[s_i, b], pri_v[s_i, b], pri_fl[s_i, b] = zv, ok, fl
                if need_fund:
                    zf, zl, ui, fe, fok, ffl = _eval_fund_axis(
                        f_arr[s_i], f_frz[s_i], blk_close_ms, eb, mean_start_ms,
                        cfg['fund_sub'], cfg['min_vf'], cfg['req_coin_f'], cfg['gate'],
                        cfg['ret_orth'], r_8h[s_i]
                    )
                    z_fvel[s_i, b], z_flvl[s_i, b] = zf, zl
                    u_imm_a[s_i, b], f_ex_a[s_i, b] = ui, fe
                    fnd_v[s_i, b], fnd_fl[s_i, b] = fok, ffl
            elif mode == 'hb_fvel_only':
                zf, zl, ui, fe, fok, ffl = _eval_fund_axis(
                    f_arr[s_i], f_frz[s_i], blk_close_ms, eb, mean_start_ms,
                    cfg['fund_sub'], cfg['min_vf'], cfg['req_coin_f'], 'fvel', False, r_8h[s_i]
                )
                z_pri[s_i, b], pri_v[s_i, b], pri_fl[s_i, b] = zf, fok, ffl
            elif mode in ('kl_nat_f', 'kl_only'):
                zv, ok, fl = _eval_single_stream(r_8h[s_i], zero_frz, blk_close_ms, eb, h_liq, mean_start_ms, False)
                z_pri[s_i, b], pri_v[s_i, b], pri_fl[s_i, b] = zv, ok, fl
                if mode == 'kl_nat_f':
                    zf, zl, ui, fe, fok, ffl = _eval_fund_axis(
                        f_arr[s_i], f_frz[s_i], blk_close_ms, eb, mean_start_ms,
                        (0,), 1, False, 'fvel', False, r_8h[s_i]
                    )
                    z_fvel[s_i, b], z_flvl[s_i, b], u_imm_a[s_i, b], f_ex_a[s_i, b], fnd_v[s_i, b], fnd_fl[s_i, b] = zf, zl, ui, fe, fok, ffl
            elif mode == 'kl_rvol':
                zv, ok, fl = _eval_kl_rvol(r_8h[s_i], rv_24h[s_i], rv_frz[s_i], blk_close_ms, eb, h_liq, mean_start_ms)
                z_pri[s_i, b], pri_v[s_i, b], pri_fl[s_i, b] = zv, ok, fl
            elif mode == 'm5_tkr_nat_f':
                zv, ok, fl = _eval_single_stream(m5_arr[s_i], m5_frz[s_i], blk_close_ms, eb, h_liq, mean_start_ms, False)
                z_pri[s_i, b], pri_v[s_i, b], pri_fl[s_i, b] = zv, ok, fl
                zf, zl, ui, fe, fok, ffl = _eval_fund_axis(
                    f_arr[s_i], f_frz[s_i], blk_close_ms, eb, mean_start_ms,
                    (0,), 1, False, 'fvel', False, r_8h[s_i]
                )
                z_fvel[s_i, b], z_flvl[s_i, b], u_imm_a[s_i, b], f_ex_a[s_i, b], fnd_v[s_i, b], fnd_fl[s_i, b] = zf, zl, ui, fe, fok, ffl
            elif mode == 'm5_glob':
                zv, ok, fl = _eval_single_stream(m5_arr[s_i], m5_frz[s_i], blk_close_ms, eb, h_liq, mean_start_ms, True)
                z_pri[s_i, b], pri_v[s_i, b], pri_fl[s_i, b] = zv, ok, fl

    max_hold_ms = (5 + delay_b) * BLK_MS
    weights = np.zeros((n_bars, 2), dtype=np.float64)
    alloc = cfg['alloc']
    gate_mode = cfg['gate']
    carry_exit = bool(cfg['carry_exit'])
    euph_cap = bool(cfg['euph_cap'])

    if alloc == 'indep':
        for s_i in (0, 1):
            d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
            w_dir, w_age, lw_ts = 0, -1, None
            for i in range(n_bars):
                ts_c = int(bar_close_ms[i])
                if (not np.isfinite(px[s_i, i])) or px[s_i, i] <= 0.0:
                    d_st, l_w, l_sig, lv_ts, w_dir, w_age, lw_ts = 0, 0.0, np.nan, None, 0, -1, None
                    continue
                flushed = False
                if d_st != 0 and (lv_ts is None or ts_c - lv_ts > max_hold_ms):
                    d_st, l_w, l_sig, lv_ts, flushed = 0, 0.0, np.nan, None, True
                fresh_act = False
                if is_blk_close[i]:
                    b = int(b_of_bar[i])
                    if p_flat_24h[s_i, i]:
                        d_st, l_w, l_sig, lv_ts, w_dir, w_age, lw_ts = 0, 0.0, np.nan, None, 0, -1, None
                        fresh_act = True
                    else:
                        if lw_ts is not None and ts_c - lw_ts > max_hold_ms:
                            w_dir, w_age = 0, -1
                        p_fl = bool(pri_v[s_i, b] and pri_fl[s_i, b])
                        f_fl = bool(need_fund and fnd_v[s_i, b] and fnd_fl[s_i, b])
                        p_ok = bool(pri_v[s_i, b] and (not pri_fl[s_i, b]))
                        f_ok = (not need_fund) or bool(fnd_v[s_i, b] and (not fnd_fl[s_i, b]))
                        if p_fl:
                            w_dir, w_age, lw_ts = 0, -1, None
                        elif p_ok:
                            lw_ts = ts_c
                            zv = float(z_pri[s_i, b])
                            if zv >= 0.75:
                                w_age = 0 if w_dir != 1 else w_age + 1
                                w_dir = 1
                            elif zv <= -0.75:
                                w_age = 0 if w_dir != -1 else w_age + 1
                                w_dir = -1
                            elif (w_dir == 1 and zv <= 0.15) or (w_dir == -1 and zv >= -0.15):
                                w_dir, w_age = 0, -1
                            elif w_dir != 0:
                                w_age += 1
                        if ts_c >= active_start_ms and not flushed:
                            if p_fl or f_fl:
                                d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
                                fresh_act = True
                            else:
                                if p_ok:
                                    lv_ts = ts_c
                                g_val = float(z_fvel[s_i, b]) if (need_fund and f_ok) else np.nan
                                g_ok = (not need_fund) or (f_ok and w_dir != 0 and (w_dir * g_val >= 0.25))
                                trig = w_dir if (p_ok and w_dir != 0 and w_age == 0 and g_ok) else 0
                                if d_st != 0:
                                    ex_liq = p_ok and (d_st * float(z_pri[s_i, b]) <= 0.15)
                                    ex_fnd = carry_exit and need_fund and f_ok and (d_st * g_val <= -0.25)
                                    if trig == -d_st:
                                        se = float(sig_eff[s_i, i])
                                        if np.isfinite(se):
                                            eff = max(se, 0.15)
                                            d_st, l_w, l_sig, lv_ts, fresh_act = trig, min(0.175, 0.06 / eff), eff, ts_c, True
                                        else:
                                            d_st, l_w, l_sig, lv_ts, fresh_act = 0, 0.0, np.nan, None, True
                                    elif ex_liq or ex_fnd:
                                        d_st, l_w, l_sig, fresh_act = 0, 0.0, np.nan, True
                                if d_st == 0 and (not fresh_act) and trig != 0:
                                    se = float(sig_eff[s_i, i])
                                    if np.isfinite(se):
                                        eff = max(se, 0.15)
                                        d_st, l_w, l_sig, lv_ts, fresh_act = trig, min(0.175, 0.06 / eff), eff, ts_c, True
                if d_st != 0 and (lv_ts is None or ts_c - lv_ts >= max_hold_ms):
                    d_st, l_w, l_sig, lv_ts = 0, 0.0, np.nan, None
                elif d_st != 0 and not fresh_act:
                    se = float(sig_eff[s_i, i])
                    if np.isfinite(se):
                        eff = max(se, 0.15)
                        if eff >= 1.50 * l_sig:
                            l_w = min(l_w, min(0.175, 0.06 / eff), l_w * (l_sig / eff))
                            l_sig = eff
                weights[i, s_i] = float(d_st) * l_w
    else:
        d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts = 0, -1, 0.0, 0.0, np.nan, np.nan, None
        w_dir, w_age, lw_ts = 0, -1, None
        for i in range(n_bars):
            ts_c = int(bar_close_ms[i])
            if (not np.isfinite(px[0, i])) or px[0, i] <= 0.0 or (not np.isfinite(px[1, i])) or px[1, i] <= 0.0:
                d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts = 0, -1, 0.0, 0.0, np.nan, np.nan, None
                w_dir, w_age, lw_ts = 0, -1, None
                continue
            flushed = False
            if d_st != 0 and (lv_ts is None or ts_c - lv_ts > max_hold_ms):
                d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts, flushed = 0, -1, 0.0, 0.0, np.nan, np.nan, None, True
            fresh_act = False
            if is_blk_close[i]:
                b = int(b_of_bar[i])
                if p_flat_24h[0, i] or p_flat_24h[1, i]:
                    d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts = 0, -1, 0.0, 0.0, np.nan, np.nan, None
                    w_dir, w_age, lw_ts, fresh_act = 0, -1, None, True
                else:
                    if lw_ts is not None and ts_c - lw_ts > max_hold_ms:
                        w_dir, w_age = 0, -1
                    pri_any_fl = bool((pri_v[0, b] and pri_fl[0, b]) or (pri_v[1, b] and pri_fl[1, b]))
                    fnd_any_fl = bool(need_fund and ((fnd_v[0, b] and fnd_fl[0, b]) or (fnd_v[1, b] and fnd_fl[1, b])))
                    p0_ok = bool(pri_v[0, b] and (not pri_fl[0, b]))
                    p1_ok = bool(pri_v[1, b] and (not pri_fl[1, b]))
                    p_both = p0_ok and p1_ok
                    f_both = (not need_fund) or bool(fnd_v[0, b] and fnd_v[1, b] and (not fnd_fl[0, b]) and (not fnd_fl[1, b]))
                    z_mkt = 0.5 * (float(z_pri[0, b]) + float(z_pri[1, b])) if p_both else np.nan
                    if pri_any_fl:
                        w_dir, w_age, lw_ts = 0, -1, None
                    elif p_both:
                        lw_ts = ts_c
                        z0, z1 = float(z_pri[0, b]), float(z_pri[1, b])
                        if z_mkt >= 0.75 and z0 > 0.0 and z1 > 0.0:
                            w_age = 0 if w_dir != 1 else w_age + 1
                            w_dir = 1
                        elif z_mkt <= -0.75 and z0 < 0.0 and z1 < 0.0:
                            w_age = 0 if w_dir != -1 else w_age + 1
                            w_dir = -1
                        elif (w_dir == 1 and z_mkt <= 0.15) or (w_dir == -1 and z_mkt >= -0.15):
                            w_dir, w_age = 0, -1
                        elif w_dir != 0:
                            w_age += 1
                    if ts_c >= active_start_ms and not flushed:
                        if pri_any_fl or fnd_any_fl:
                            d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts = 0, -1, 0.0, 0.0, np.nan, np.nan, None
                            fresh_act = True
                        else:
                            if d_st != 0:
                                if alloc == 'both_eq':
                                    if p_both:
                                        lv_ts = ts_c
                                elif (act_s == 0 and p0_ok) or (act_s == 1 and p1_ok):
                                    lv_ts = ts_c
                            zf_mkt = 0.5 * (float(z_fvel[0, b]) + float(z_fvel[1, b])) if (need_fund and f_both) else np.nan
                            zl_mkt = 0.5 * (float(z_flvl[0, b]) + float(z_flvl[1, b])) if (need_fund and f_both) else np.nan
                            ui_mkt = 0.5 * (float(u_imm_a[0, b]) + float(u_imm_a[1, b])) if (need_fund and f_both) else np.nan
                            fe_mkt = 0.5 * (float(f_ex_a[0, b]) + float(f_ex_a[1, b])) if (need_fund and f_both) else np.nan
                            g_ok = False
                            if p_both and w_dir != 0 and w_age == 0:
                                if gate_mode == 'none':
                                    g_ok = True
                                elif f_both:
                                    euph_veto = euph_cap and (w_dir * ui_mkt >= 1.75) and (w_dir * fe_mkt >= 0.03)
                                    if gate_mode == 'fvel':
                                        g_ok = (w_dir * zf_mkt >= 0.25) and (not euph_veto)
                                    elif gate_mode == 'comp':
                                        g_ok = (w_dir * zf_mkt < 0.25)
                                    elif gate_mode == 'flvl':
                                        g_ok = (w_dir * zl_mkt >= 0.25) and (not euph_veto)
                            trig = w_dir if g_ok else 0
                            if d_st != 0:
                                ex_mkt = p_both and (d_st * z_mkt <= 0.15)
                                ex_own = False
                                if alloc != 'both_eq' and act_s in (0, 1):
                                    a_ok = p0_ok if act_s == 0 else p1_ok
                                    ex_own = a_ok and (d_st * float(z_pri[act_s, b]) <= 0.15)
                                ex_fnd = False
                                if need_fund and f_both:
                                    if carry_exit:
                                        ex_fnd = (d_st * zl_mkt <= -0.25) if gate_mode == 'flvl' else (d_st * zf_mkt <= -0.25)
                                    if euph_cap and (d_st * ui_mkt >= 1.75) and (d_st * fe_mkt >= 0.03):
                                        ex_fnd = True
                                if trig == -d_st:
                                    d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts = 0, -1, 0.0, 0.0, np.nan, np.nan, None
                                    fresh_act = True
                                    if alloc == 'both_eq':
                                        s0, s1 = float(sig_eff[0, i]), float(sig_eff[1, i])
                                        if np.isfinite(s0) and np.isfinite(s1):
                                            e0, e1 = max(s0, 0.15), max(s1, 0.15)
                                            d_st, l_w0, l_w1, l_sig0, l_sig1, lv_ts = trig, min(0.125, 0.04 / e0), min(0.125, 0.04 / e1), e0, e1, ts_c
                                    else:
                                        eth_lead = (float(z_pri[1, b]) > float(z_pri[0, b])) if trig == 1 else (float(z_pri[1, b]) < float(z_pri[0, b]))
                                        pick = (0 if eth_lead else 1) if alloc == 'wrong' else (1 if eth_lead else 0)
                                        se = float(sig_eff[pick, i])
                                        if np.isfinite(se):
                                            eff = max(se, 0.15)
                                            d_st, act_s, lv_ts = trig, pick, ts_c
                                            if pick == 0:
                                                l_w0, l_sig0 = min(0.25, 0.08 / eff), eff
                                            else:
                                                l_w1, l_sig1 = min(0.25, 0.08 / eff), eff
                                elif ex_mkt or ex_own or ex_fnd:
                                    d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, fresh_act = 0, -1, 0.0, 0.0, np.nan, np.nan, True
                            if d_st == 0 and (not fresh_act) and trig != 0:
                                if alloc == 'both_eq':
                                    s0, s1 = float(sig_eff[0, i]), float(sig_eff[1, i])
                                    if np.isfinite(s0) and np.isfinite(s1):
                                        e0, e1 = max(s0, 0.15), max(s1, 0.15)
                                        d_st, l_w0, l_w1, l_sig0, l_sig1, lv_ts, fresh_act = trig, min(0.125, 0.04 / e0), min(0.125, 0.04 / e1), e0, e1, ts_c, True
                                else:
                                    eth_lead = (float(z_pri[1, b]) > float(z_pri[0, b])) if trig == 1 else (float(z_pri[1, b]) < float(z_pri[0, b]))
                                    pick = (0 if eth_lead else 1) if alloc == 'wrong' else (1 if eth_lead else 0)
                                    se = float(sig_eff[pick, i])
                                    if np.isfinite(se):
                                        eff = max(se, 0.15)
                                        d_st, act_s, lv_ts, fresh_act = trig, pick, ts_c, True
                                        if pick == 0:
                                            l_w0, l_sig0 = min(0.25, 0.08 / eff), eff
                                        else:
                                            l_w1, l_sig1 = min(0.25, 0.08 / eff), eff
            if d_st != 0 and (lv_ts is None or ts_c - lv_ts >= max_hold_ms):
                d_st, act_s, l_w0, l_w1, l_sig0, l_sig1, lv_ts = 0, -1, 0.0, 0.0, np.nan, np.nan, None
            elif d_st != 0 and not fresh_act:
                if alloc == 'both_eq':
                    for k_s, w_cur, s_cur in ((0, l_w0, l_sig0), (1, l_w1, l_sig1)):
                        se = float(sig_eff[k_s, i])
                        if np.isfinite(se):
                            eff = max(se, 0.15)
                            if eff >= 1.50 * s_cur:
                                nw = min(w_cur, min(0.125, 0.04 / eff), w_cur * (s_cur / eff))
                                if k_s == 0:
                                    l_w0, l_sig0 = nw, eff
                                else:
                                    l_w1, l_sig1 = nw, eff
                elif act_s in (0, 1):
                    se = float(sig_eff[act_s, i])
                    s_cur = l_sig0 if act_s == 0 else l_sig1
                    w_cur = l_w0 if act_s == 0 else l_w1
                    if np.isfinite(se):
                        eff = max(se, 0.15)
                        if eff >= 1.50 * s_cur:
                            nw = min(w_cur, min(0.25, 0.08 / eff), w_cur * (s_cur / eff))
                            if act_s == 0:
                                l_w0, l_sig0 = nw, eff
                            else:
                                l_w1, l_sig1 = nw, eff
            weights[i, 0] = float(d_st) * l_w0
            weights[i, 1] = float(d_st) * l_w1

    gross = np.abs(weights[:, 0]) + np.abs(weights[:, 1])
    over = gross > 1.0
    if over.any():
        weights[over] = weights[over] / gross[over, None]

    ptf = cfg['post_tf']
    if ptf == 'negate':
        weights = -weights
    elif ptf == 'long_only':
        weights = np.maximum(weights, 0.0)
    elif ptf == 'short_only':
        weights = np.minimum(weights, 0.0)

    out[SYMBOLS[0]] = weights[:, 0]
    out[SYMBOLS[1]] = weights[:, 1]
    return out
