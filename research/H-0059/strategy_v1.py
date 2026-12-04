import math
from itertools import combinations

import numpy as np
import pandas as pd

SYMBOLS = ['BTCUSDT', 'ETHUSDT']
TIMEFRAME = '1h'
LEVERAGE = 1.0
DATASETS = [
    'hb_volume_delta@bybit_perp_coin',
    'hb_volume_delta@binance_perp_coin',
    'hb_open_interest@binance_perp_stable',
    'hb_open_interest@binance_perp_coin',
    'hb_open_interest@bybit_perp_coin',
    'hb_open_interest@okx_perp_coin',
    'metrics_5m',
]

BAR_MS = 3600000
SUB_MS = 14400000
BLK_MS = 28800000
CHUNK_ROWS = 2000000
EPOCH_UTC = pd.Timestamp('1970-01-01', tz='UTC')
BASE_RAW_VD_MS = 1703289600000
BASE_RAW_OI_MS = 1702512000000
BASE_MEAN_MS = 1704585600000
BASE_ACTIVE_MS = 1715731200000
SYM_MAP = {'BTCUSDT': 0, 'ETHUSDT': 1}
VD_VENUES = ['bybit_perp_coin', 'binance_perp_coin']
OI_VENUES = ['binance_perp_stable', 'binance_perp_coin', 'bybit_perp_coin', 'okx_perp_coin']
OI_LINEAR = 0
OI_COIN_IDX = [1, 2, 3]
ANN_1H = math.sqrt(8760.0)


def _base_cfg():
    return {
        'flow_src': 'hb_vd', 'vd_mode': 'anchor_4h', 'vd_venues': [0, 1], 'vd_min_v': 1,
        'flow_med': False, 'h_flow': 9, 'flow_sign': 1.0,
        'oi_src': 'hb_oi', 'oi_venues': [0, 1, 2, 3], 'oi_pool': '50_50',
        'oi_med': True, 'h_oi': 6, 'oi_gate_mode': 'open', 'theta_oi': 0.25,
        'theta_f': 0.75, 'port_mode': 'leader', 'delay_b': 0, 'shift_h': 4,
        'ret_orth': False, 'negate_w': False, 'leg_mode': 'both',
    }


def _build_profile_cfg():
    cfgs = {}

    def add(pid, **kw):
        c = _base_cfg()
        c.update(kw)
        cfgs[pid] = c

    add('p01')
    add('p02', h_flow=15, h_oi=9)
    add('p03', h_flow=6, h_oi=4)
    add('p04', delay_b=1)
    add('p05', flow_src='kl_ret', oi_src='m5_oi', oi_med=True)
    add('p06', flow_src='m5_taker', oi_src='m5_oi', oi_med=True)
    add('p07', flow_src='kl_ret', oi_src='none', oi_gate_mode='none')
    add('p08', flow_src='kl_w180_rvol', oi_src='none', oi_gate_mode='none')
    add('p09', flow_src='m5_global', flow_med=True, oi_src='none', oi_gate_mode='none')
    add('p10', oi_gate_mode='close_comp')
    add('p11', oi_src='none', oi_gate_mode='none')
    add('p12', oi_venues=[1, 2, 3], oi_pool='coin_eq')
    add('p13', oi_med=False)
    add('p14', port_mode='wrong_asset')
    add('p15', port_mode='macro_equal')
    add('p16', port_mode='indep_leg')
    add('p17', port_mode='beta_pair')
    add('p18', ret_orth=True)
    add('p19', flow_med=True)
    add('p20', vd_mode='buckets_1_7')
    add('p21', negate_w=True)
    add('p22', flow_sign=-1.0)
    add('p23', vd_mode='vol_norm')
    add('p24', vd_mode='whale_5_7')
    add('p25', shift_h=0)
    add('p26', vd_venues=[0], vd_min_v=1)
    add('p27', vd_venues=[1], vd_min_v=1)
    add('p28', vd_venues=[0, 1], vd_min_v=2)
    add('p29', leg_mode='long_only')
    add('p30', leg_mode='short_only')
    return cfgs


PROFILE_CFG = _build_profile_cfg()


def _idx_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if np.asarray(pd.isna(idx)).any():
        raise ValueError('Index contains NaT/NA timestamps')
    if isinstance(idx, pd.DatetimeIndex) or pd.api.types.is_datetime64_any_dtype(idx.dtype):
        dt = pd.DatetimeIndex(idx)
        dt = dt.tz_convert('UTC') if dt.tz is not None else dt.tz_localize('UTC')
        return ((dt - EPOCH_UTC) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)
    arr = np.asarray(idx)
    if np.issubdtype(arr.dtype, np.integer):
        return arr.astype(np.int64)
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError('Unparseable index timestamps')
    return ((dt - EPOCH_UTC) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)


def _factorize_map(series, mapping):
    n = len(series)
    if n == 0:
        return np.empty(0, dtype=np.int16)
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy(copy=False)
        uniques = series.cat.categories
    else:
        codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(len(uniques), -1, dtype=np.int16)
    for i, u in enumerate(uniques):
        if pd.notna(u):
            lut[i] = mapping.get(str(u).strip(), -1)
    out = np.full(n, -1, dtype=np.int16)
    m = codes >= 0
    if np.any(m):
        out[m] = lut[codes[m]]
    return out


def _dedup_av_ts_last(av, ts, val, extra=None):
    n = len(av)
    if n <= 1:
        return (av, ts, val, extra) if extra is not None else (av, ts, val)
    mono = bool(np.all((av[1:] > av[:-1]) | ((av[1:] == av[:-1]) & (ts[1:] >= ts[:-1]))))
    if not mono:
        order = np.lexsort((ts, av))
        av, ts, val = av[order], ts[order], val[order]
        if extra is not None:
            extra = extra[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = av[:-1] != av[1:]
    keep[-1] = True
    if extra is not None:
        return av[keep], ts[keep], val[keep], extra[keep]
    return av[keep], ts[keep], val[keep]


def _winsor_mad_scale(x, use_med_ref, floor_val):
    ref = float(np.median(x)) if use_med_ref else 0.0
    mad_sc = 1.4826 * float(np.median(np.abs(x - ref)))
    q05, q95 = np.quantile(x, [0.05, 0.95])
    xw = np.clip(x, q05, q95)
    sd_w = float(np.std(xw, ddof=1)) if len(xw) >= 2 else 0.0
    return ref, max(mad_sc, 0.5 * sd_w, floor_val)


def _ema_clip_free(x, h_half, blk_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    lags = np.arange(0, 3 * h_half + 1, dtype=np.float64)
    k = np.power(2.0, -lags / float(h_half))
    k_sum = float(np.sum(k))
    fin = np.isfinite(x)
    x0 = np.where(fin, x, 0.0)
    num = np.convolve(x0, k, mode='full')[:n]
    den = np.convolve(fin.astype(np.float64), k, mode='full')[:n]
    ok = fin & (den >= 0.50 * k_sum) & (blk_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(has_data, h_half, blk_close_ms, mean_start_ms):
    n = len(has_data)
    lags = np.arange(0, 3 * h_half + 1, dtype=np.float64)
    k = np.power(2.0, -lags / float(h_half))
    k_sum = float(np.sum(k))
    den = np.convolve(has_data.astype(np.float64), k, mode='full')[:n]
    return has_data & (den >= 0.50 * k_sum) & (blk_close_ms >= mean_start_ms)


def _causal_3_stuck_1d(arr, frz_out, zero_only=False, ignore_zero=False):
    n = len(arr)
    run = 0
    prev = np.nan
    for i in range(n):
        v = arr[i]
        if not np.isfinite(v):
            run = 0
            prev = np.nan
            continue
        if zero_only:
            run = run + 1 if abs(v) <= 1e-12 else 0
            if run >= 3:
                frz_out[i] = True
                arr[i] = np.nan
        else:
            if ignore_zero and abs(v) <= 1e-12:
                run = 0
                prev = np.nan
                continue
            if np.isfinite(prev) and abs(v - prev) <= 1e-12 * max(abs(v), 1.0):
                run += 1
            else:
                run = 1
            prev = v
            if run >= 3:
                frz_out[i] = True
                arr[i] = np.nan


def _ingest_hb_vd_anchor4h(
    ctx, bar_close_ms, sub_cid0, n_subs, sub_start_ms, sub_close_ms, sub_has_close,
    sub_raw_start_ms, n_blks, blk_close_ms, raw_start_vd, active_venues, qv_4h=None,
):
    n_v = len(VD_VENUES)
    sub_pair = np.full((2, n_v, n_blks, 2), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, n_v, n_blks), dtype=bool)
    vd_df = ctx.hyblock('hb_volume_delta')
    if vd_df is None or len(vd_df) == 0:
        return sub_pair, blk_frz
    ex_map = {VD_VENUES[v]: v for v in active_venues}
    var_map = {'bucket_all_anchor_4h': 0}
    max_close = int(bar_close_ms[-1])
    n_bars = len(bar_close_ms)
    corrupt_sub = np.zeros((2, n_v, n_subs), dtype=bool)
    b_sb = [[[] for _ in range(n_v)] for _ in range(2)]
    b_av = [[[] for _ in range(n_v)] for _ in range(2)]
    b_ts = [[[] for _ in range(n_v)] for _ in range(2)]
    b_vl = [[[] for _ in range(n_v)] for _ in range(2)]
    n_tot = len(vd_df)
    for st in range(0, n_tot, CHUNK_ROWS):
        ch = vd_df.iloc[st:min(st + CHUNK_ROWS, n_tot)]
        vc = _factorize_map(ch['variant'], var_map)
        mv = vc == 0
        if not np.any(mv):
            continue
        idx_v = np.flatnonzero(mv)
        sc = _factorize_map(ch['symbol'].iloc[idx_v], SYM_MAP)
        ec = _factorize_map(ch['exchange'].iloc[idx_v], ex_map)
        m = (sc >= 0) & (ec >= 0)
        if not np.any(m):
            continue
        idx = idx_v[m]
        sc, ec = sc[m], ec[m]
        av = pd.to_numeric(ch['available_ts'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
        ts = pd.to_numeric(ch['ts'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close)) & (av >= ts)
        if not np.any(ok_t):
            continue
        idx, sc, ec = idx[ok_t], sc[ok_t], ec[ok_t]
        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        scid = (av_i - 1) // SUB_MS + 1
        sb = scid - sub_cid0
        in_rng = (sb >= 0) & (sb < n_subs)
        if not np.any(in_rng):
            continue
        idx, sc, ec, av_i, ts_i, scid, sb = (
            idx[in_rng], sc[in_rng], ec[in_rng], av_i[in_rng], ts_i[in_rng], scid[in_rng], sb[in_rng],
        )
        ok_sub = (
            sub_has_close[sb]
            & (sub_close_ms[sb] >= sub_raw_start_ms)
            & (ts_i >= sub_start_ms[sb])
            & (ts_i < sub_close_ms[sb])
        )
        if not np.any(ok_sub):
            continue
        idx, sc, ec, av_i, ts_i, scid, sb = (
            idx[ok_sub], sc[ok_sub], ec[ok_sub], av_i[ok_sub], ts_i[ok_sub], scid[ok_sub], sb[ok_sub],
        )
        pos = np.searchsorted(bar_close_ms, av_i, side='left')
        same_b = (pos < n_bars) & (((bar_close_ms[np.minimum(pos, n_bars - 1)] - 1) // SUB_MS + 1) == scid)
        if not np.any(same_b):
            continue
        idx, sc, ec, av_i, ts_i, sb = (
            idx[same_b], sc[same_b], ec[same_b], av_i[same_b], ts_i[same_b], sb[same_b],
        )
        raw_v = ch['volume_delta'].iloc[idx]
        nn = raw_v.notna().to_numpy()
        vals = pd.to_numeric(raw_v, errors='coerce').to_numpy(dtype=np.float64)
        bad = nn & (~np.isfinite(vals))
        if np.any(bad):
            corrupt_sub[sc[bad], ec[bad], sb[bad]] = True
        for s in (0, 1):
            for v in active_venues:
                ms = (sc == s) & (ec == v)
                if np.any(ms):
                    b_sb[s][v].append(sb[ms].astype(np.int32))
                    b_av[s][v].append(av_i[ms])
                    b_ts[s][v].append(ts_i[ms])
                    b_vl[s][v].append(vals[ms])
        del ch
    del vd_df

    sub_val = np.full((2, n_v, n_subs), np.nan, dtype=np.float64)
    sub_frz = np.zeros((2, n_v, n_subs), dtype=bool)
    for s in (0, 1):
        for v in active_venues:
            if not b_av[s][v]:
                continue
            av_a = np.concatenate(b_av[s][v])
            ts_a = np.concatenate(b_ts[s][v])
            vl_a = np.concatenate(b_vl[s][v])
            sb_a = np.concatenate(b_sb[s][v])
            b_av[s][v] = []
            b_ts[s][v] = []
            b_vl[s][v] = []
            b_sb[s][v] = []
            av_a, ts_a, vl_a, sb_a = _dedup_av_ts_last(av_a, ts_a, vl_a, sb_a)
            if len(av_a) == 0:
                continue
            mono_sb = bool(np.all((sb_a[1:] > sb_a[:-1]) | ((sb_a[1:] == sb_a[:-1]) & (av_a[1:] >= av_a[:-1]))))
            if not mono_sb:
                ord_s = np.lexsort((av_a, sb_a))
                av_a, vl_a, sb_a = av_a[ord_s], vl_a[ord_s], sb_a[ord_s]
            uniq_sb, starts, counts = np.unique(sb_a, return_index=True, return_counts=True)
            for u_sb, st_i, grid_cnt in zip(uniq_sb, starts, counts):
                if corrupt_sub[s, v, u_sb] or grid_cnt < 120:
                    continue
                v_raw = vl_a[st_i:st_i + grid_cnt]
                av_raw = av_a[st_i:st_i + grid_cnt]
                fin_m = np.isfinite(v_raw)
                fin_cnt = int(np.sum(fin_m))
                if fin_cnt < 12:
                    continue
                v_sl = v_raw[fin_m]
                av_sl = av_raw[fin_m]
                med_a = float(np.median(np.abs(v_sl)))
                if fin_cnt >= 60 and float(np.ptp(v_sl)) <= 1e-12 * max(med_a, 1.0):
                    sub_frz[s, v, u_sb] = True
                    continue
                m60 = av_sl > (sub_close_ms[u_sb] - 3600000)
                if np.any(m60):
                    val_c = float(v_sl[m60][-1])
                    if qv_4h is not None:
                        den_q = qv_4h[s, u_sb]
                        if np.isfinite(den_q) and den_q > 0.0:
                            sub_val[s, v, u_sb] = val_c / den_q
                    else:
                        sub_val[s, v, u_sb] = val_c
            sum_chk = np.full(n_blks, np.nan, dtype=np.float64)
            for b in range(n_blks):
                sb1, sb2 = 2 * b, 2 * b + 1
                if sub_frz[s, v, sb1] or sub_frz[s, v, sb2]:
                    blk_frz[s, v, b] = True
                elif np.isfinite(sub_val[s, v, sb1]) and np.isfinite(sub_val[s, v, sb2]):
                    sub_pair[s, v, b, 0] = sub_val[s, v, sb1]
                    sub_pair[s, v, b, 1] = sub_val[s, v, sb2]
                    sum_chk[b] = sub_val[s, v, sb1] + sub_val[s, v, sb2]
            _causal_3_stuck_1d(sum_chk, blk_frz[s, v], zero_only=False, ignore_zero=False)
            sub_pair[s, v, blk_frz[s, v], :] = np.nan
    pre = blk_close_ms < raw_start_vd
    sub_pair[:, :, pre, :] = np.nan
    blk_frz[:, :, pre] = False
    return sub_pair, blk_frz


def _ingest_hb_vd_buckets(
    ctx, bar_close_ms, sub_cid0, n_subs, sub_start_ms, sub_close_ms, sub_has_close,
    sub_raw_start_ms, n_blks, blk_close_ms, raw_start_vd, active_venues, vd_mode,
):
    n_v = len(VD_VENUES)
    sub_pair = np.full((2, n_v, n_blks, 2), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, n_v, n_blks), dtype=bool)
    vd_df = ctx.hyblock('hb_volume_delta')
    if vd_df is None or len(vd_df) == 0:
        return sub_pair, blk_frz
    all_vnames = ['bucket_' + str(k) for k in range(1, 8)]
    var_map = {vn: i for i, vn in enumerate(all_vnames)}
    tgt_mask = np.array([i >= 4 for i in range(7)], dtype=bool) if vd_mode == 'whale_5_7' else np.ones(7, dtype=bool)
    ex_map = {VD_VENUES[v]: v for v in active_venues}
    n_var = 7
    n_keys = 2 * n_v * n_var
    seen = np.zeros((n_keys, n_subs, 240), dtype=bool)
    grid_act = np.zeros((2, n_v, n_subs, 240), dtype=bool)
    fin_act = np.zeros((2, n_v, n_subs, 240), dtype=bool)
    corrupt_sub = np.zeros((2, n_v, n_subs), dtype=bool)
    sum_sub = np.zeros((2, n_v, n_subs), dtype=np.float64)
    dup_subs = set()
    max_close = int(bar_close_ms[-1])
    n_bars = len(bar_close_ms)
    n_tot = len(vd_df)

    def _filter_chunk(ch):
        vc = _factorize_map(ch['variant'], var_map)
        mv = vc >= 0
        if not np.any(mv):
            return None
        idx_v = np.flatnonzero(mv)
        sc = _factorize_map(ch['symbol'].iloc[idx_v], SYM_MAP)
        ec = _factorize_map(ch['exchange'].iloc[idx_v], ex_map)
        m = (sc >= 0) & (ec >= 0)
        if not np.any(m):
            return None
        idx = idx_v[m]
        sc, ec, vc = sc[m], ec[m], vc[idx_v[m]]
        av = pd.to_numeric(ch['available_ts'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
        ts = pd.to_numeric(ch['ts'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close)) & (av >= ts)
        if not np.any(ok_t):
            return None
        idx, sc, ec, vc = idx[ok_t], sc[ok_t], ec[ok_t], vc[ok_t]
        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        scid = (av_i - 1) // SUB_MS + 1
        sb = scid - sub_cid0
        in_r = (sb >= 0) & (sb < n_subs)
        if not np.any(in_r):
            return None
        idx, sc, ec, vc, av_i, ts_i, scid, sb = (
            idx[in_r], sc[in_r], ec[in_r], vc[in_r], av_i[in_r], ts_i[in_r], scid[in_r], sb[in_r],
        )
        ok_sub = (
            sub_has_close[sb]
            & (sub_close_ms[sb] >= sub_raw_start_ms)
            & (ts_i >= sub_start_ms[sb])
            & (ts_i < sub_close_ms[sb])
        )
        if not np.any(ok_sub):
            return None
        idx, sc, ec, vc, av_i, ts_i, scid, sb = (
            idx[ok_sub], sc[ok_sub], ec[ok_sub], vc[ok_sub], av_i[ok_sub], ts_i[ok_sub], scid[ok_sub], sb[ok_sub],
        )
        pos = np.searchsorted(bar_close_ms, av_i, side='left')
        same_b = (pos < n_bars) & (((bar_close_ms[np.minimum(pos, n_bars - 1)] - 1) // SUB_MS + 1) == scid)
        if not np.any(same_b):
            return None
        return idx[same_b], sc[same_b], ec[same_b], vc[same_b], av_i[same_b], ts_i[same_b], sb[same_b]

    for st in range(0, n_tot, CHUNK_ROWS):
        ch = vd_df.iloc[st:min(st + CHUNK_ROWS, n_tot)]
        res = _filter_chunk(ch)
        if res is None:
            continue
        idx, sc, ec, vc, av_i, ts_i, sb = res
        raw_v = ch['volume_delta'].iloc[idx]
        nn = raw_v.notna().to_numpy()
        vals = pd.to_numeric(raw_v, errors='coerce').to_numpy(dtype=np.float64)
        bad = nn & (~np.isfinite(vals))
        if np.any(bad):
            corrupt_sub[sc[bad], ec[bad], sb[bad]] = True
        m_idx = np.clip((av_i - sub_start_ms[sb] - 1) // 60000, 0, 239).astype(np.int16)
        k_id = (sc.astype(np.int64) * n_v + ec.astype(np.int64)) * n_var + vc.astype(np.int64)
        ord_c = np.lexsort((ts_i, av_i, k_id))
        k_id, sc, ec, vc, sb, m_idx, av_i, vals = (
            k_id[ord_c], sc[ord_c], ec[ord_c], vc[ord_c], sb[ord_c], m_idx[ord_c], av_i[ord_c], vals[ord_c],
        )
        keep = np.empty(len(k_id), dtype=bool)
        keep[:-1] = (k_id[:-1] != k_id[1:]) | (av_i[:-1] != av_i[1:])
        keep[-1] = True
        k_id, sc, ec, vc, sb, m_idx, vals = (
            k_id[keep], sc[keep], ec[keep], vc[keep], sb[keep], m_idx[keep], vals[keep],
        )
        already = seen[k_id, sb, m_idx]
        fresh = ~already
        if np.any(fresh):
            kf, sf, ef, vcf, sbf, mf, vf = (
                k_id[fresh], sc[fresh], ec[fresh], vc[fresh], sb[fresh], m_idx[fresh], vals[fresh],
            )
            seen[kf, sbf, mf] = True
            grid_act[sf, ef, sbf, mf] = True
            fin_f = np.isfinite(vf)
            if np.any(fin_f):
                fin_act[sf[fin_f], ef[fin_f], sbf[fin_f], mf[fin_f]] = True
                tf = fin_f & tgt_mask[vcf]
                if np.any(tf):
                    np.add.at(sum_sub, (sf[tf], ef[tf], sbf[tf]), vf[tf])
        if np.any(already):
            for j in np.flatnonzero(already):
                dup_subs.add((int(sc[j]), int(ec[j]), int(sb[j])))
        del ch

    if dup_subs:
        for s_d, e_d, sb_d in dup_subs:
            sum_sub[s_d, e_d, sb_d] = 0.0
            grid_act[s_d, e_d, sb_d, :] = False
            fin_act[s_d, e_d, sb_d, :] = False
        re_rows = {ds: [] for ds in dup_subs}
        for st in range(0, n_tot, CHUNK_ROWS):
            ch = vd_df.iloc[st:min(st + CHUNK_ROWS, n_tot)]
            res = _filter_chunk(ch)
            if res is None:
                continue
            idx, sc, ec, vc, av_i, ts_i, sb = res
            vals = pd.to_numeric(ch['volume_delta'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
            for s_d, e_d, sb_d in dup_subs:
                md = (sc == s_d) & (ec == e_d) & (sb == sb_d)
                if np.any(md):
                    re_rows[(s_d, e_d, sb_d)].append((vc[md], av_i[md], ts_i[md], vals[md]))
            del ch
        for (s_d, e_d, sb_d), parts in re_rows.items():
            if not parts:
                continue
            v_all = np.concatenate([p[0] for p in parts])
            av_all = np.concatenate([p[1] for p in parts])
            ts_all = np.concatenate([p[2] for p in parts])
            vl_all = np.concatenate([p[3] for p in parts])
            o2 = np.lexsort((ts_all, av_all, v_all))
            v_all, av_all, vl_all = v_all[o2], av_all[o2], vl_all[o2]
            kp = np.empty(len(v_all), dtype=bool)
            kp[:-1] = (v_all[:-1] != v_all[1:]) | (av_all[:-1] != av_all[1:])
            kp[-1] = True
            v_all, av_all, vl_all = v_all[kp], av_all[kp], vl_all[kp]
            m2 = np.clip((av_all - sub_start_ms[sb_d] - 1) // 60000, 0, 239)
            grid_act[s_d, e_d, sb_d, m2] = True
            fn = np.isfinite(vl_all)
            if np.any(fn):
                fin_act[s_d, e_d, sb_d, m2[fn]] = True
                tf = fn & tgt_mask[v_all]
                if np.any(tf):
                    sum_sub[s_d, e_d, sb_d] = float(np.sum(vl_all[tf]))
    del vd_df

    g_cnt = grid_act.sum(axis=3)
    f_cnt = fin_act.sum(axis=3)
    ig_zero = vd_mode == 'whale_5_7'
    for s in (0, 1):
        for v in active_venues:
            ok_s = (~corrupt_sub[s, v]) & (g_cnt[s, v] >= 120) & (f_cnt[s, v] >= 12)
            sum_chk = np.full(n_blks, np.nan, dtype=np.float64)
            for b in range(n_blks):
                sb1, sb2 = 2 * b, 2 * b + 1
                if ok_s[sb1] and ok_s[sb2]:
                    sub_pair[s, v, b, 0] = sum_sub[s, v, sb1]
                    sub_pair[s, v, b, 1] = sum_sub[s, v, sb2]
                    sum_chk[b] = sum_sub[s, v, sb1] + sum_sub[s, v, sb2]
            _causal_3_stuck_1d(sum_chk, blk_frz[s, v], zero_only=False, ignore_zero=ig_zero)
            sub_pair[s, v, blk_frz[s, v], :] = np.nan
    pre = blk_close_ms < raw_start_vd
    sub_pair[:, :, pre, :] = np.nan
    blk_frz[:, :, pre] = False
    return sub_pair, blk_frz


def _ingest_hb_oi(
    ctx, bar_close_ms, hr_ms0, n_hrs, hr_has_bar, blk_cid0, n_blks,
    blk_start_ms, blk_close_ms, blk_has_close, shift_ms, raw_start_oi, active_venues,
):
    n_v = len(OI_VENUES)
    do_1h = np.full((2, n_v, n_hrs), np.nan, dtype=np.float64)
    hr_frz = np.zeros((2, n_v, n_hrs), dtype=bool)
    do_8h = np.full((2, n_v, n_blks), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, n_v, n_blks), dtype=bool)
    oi_df = ctx.hyblock('hb_open_interest')
    if oi_df is None or len(oi_df) == 0:
        return do_1h, hr_frz, do_8h, blk_frz
    ex_map = {OI_VENUES[v]: v for v in active_venues}
    var_map = {'none': 0}
    max_close = int(bar_close_ms[-1])
    n_tot = len(oi_df)
    corrupt_h = np.zeros((2, n_v, n_hrs), dtype=bool)
    corrupt_b = np.zeros((2, n_v, n_blks), dtype=bool)
    b_av = [[[] for _ in range(n_v)] for _ in range(2)]
    b_ts = [[[] for _ in range(n_v)] for _ in range(2)]
    b_vl = [[[] for _ in range(n_v)] for _ in range(2)]
    for st in range(0, n_tot, CHUNK_ROWS):
        ch = oi_df.iloc[st:min(st + CHUNK_ROWS, n_tot)]
        vc = _factorize_map(ch['variant'], var_map)
        mv = vc == 0
        if not np.any(mv):
            continue
        idx_v = np.flatnonzero(mv)
        sc = _factorize_map(ch['symbol'].iloc[idx_v], SYM_MAP)
        ec = _factorize_map(ch['exchange'].iloc[idx_v], ex_map)
        m = (sc >= 0) & (ec >= 0)
        if not np.any(m):
            continue
        idx = idx_v[m]
        sc, ec = sc[m], ec[m]
        av = pd.to_numeric(ch['available_ts'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
        ts = pd.to_numeric(ch['ts'].iloc[idx], errors='coerce').to_numpy(dtype=np.float64)
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close)) & (av >= ts)
        if not np.any(ok_t):
            continue
        idx, sc, ec = idx[ok_t], sc[ok_t], ec[ok_t]
        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        h_i = ((av_i - 1) // BAR_MS + 1) - (hr_ms0 // BAR_MS)
        b_i = ((av_i - shift_ms - 1) // BLK_MS + 1) - blk_cid0
        in_r = (h_i >= 0) & (h_i < n_hrs)
        if not np.any(in_r):
            continue
        idx, sc, ec, av_i, ts_i, h_i, b_i = (
            idx[in_r], sc[in_r], ec[in_r], av_i[in_r], ts_i[in_r], h_i[in_r], b_i[in_r],
        )
        raw_v = ch['close'].iloc[idx]
        nn = raw_v.notna().to_numpy()
        vals = pd.to_numeric(raw_v, errors='coerce').to_numpy(dtype=np.float64)
        bad = nn & ((~np.isfinite(vals)) | (vals <= 0.0))
        if np.any(bad):
            corrupt_h[sc[bad], ec[bad], h_i[bad]] = True
            mb = bad & (b_i >= 0) & (b_i < n_blks)
            if np.any(mb):
                corrupt_b[sc[mb], ec[mb], b_i[mb]] = True
        for s in (0, 1):
            for v in active_venues:
                ms = (sc == s) & (ec == v)
                if np.any(ms):
                    b_av[s][v].append(av_i[ms])
                    b_ts[s][v].append(ts_i[ms])
                    b_vl[s][v].append(vals[ms])
        del ch
    del oi_df

    for s in (0, 1):
        for v in active_venues:
            if not b_av[s][v]:
                continue
            av_a = np.concatenate(b_av[s][v])
            ts_a = np.concatenate(b_ts[s][v])
            vl_a = np.concatenate(b_vl[s][v])
            b_av[s][v] = []
            b_ts[s][v] = []
            b_vl[s][v] = []
            av_a, ts_a, vl_a = _dedup_av_ts_last(av_a, ts_a, vl_a)
            fin = np.isfinite(vl_a) & (vl_a > 0.0)
            av_a, vl_a = av_a[fin], vl_a[fin]
            if len(vl_a) == 0:
                continue
            h_idx = ((av_a - 1) // BAR_MS + 1) - (hr_ms0 // BAR_MS)
            oi_1h = np.full(n_hrs, np.nan, dtype=np.float64)
            u_h, st_h, cn_h = np.unique(h_idx, return_index=True, return_counts=True)
            for uh, si, cnt in zip(u_h, st_h, cn_h):
                if uh < 0 or uh >= n_hrs or (not hr_has_bar[uh]) or corrupt_h[s, v, uh]:
                    continue
                hc_ms = hr_ms0 + uh * BAR_MS
                if hc_ms < BASE_RAW_OI_MS:
                    continue
                av_sl = av_a[si:si + cnt]
                vl_sl = vl_a[si:si + cnt]
                m15 = av_sl > (hc_ms - 900000)
                if np.any(m15):
                    oi_1h[uh] = float(vl_sl[m15][-1])
            for h in range(1, n_hrs):
                if np.isfinite(oi_1h[h]) and np.isfinite(oi_1h[h - 1]):
                    lr = math.log(oi_1h[h] / oi_1h[h - 1])
                    if abs(lr) <= 1.0:
                        do_1h[s, v, h] = lr
            _causal_3_stuck_1d(do_1h[s, v], hr_frz[s, v], zero_only=True)
            b_idx = ((av_a - shift_ms - 1) // BLK_MS + 1) - blk_cid0
            u_b, st_b, cn_b = np.unique(b_idx, return_index=True, return_counts=True)
            for ub, si, cnt in zip(u_b, st_b, cn_b):
                if ub < 0 or ub >= n_blks or (not blk_has_close[ub]) or corrupt_b[s, v, ub]:
                    continue
                if blk_close_ms[ub] < raw_start_oi or cnt < 48:
                    continue
                av_sl = av_a[si:si + cnt]
                vl_sl = vl_a[si:si + cnt]
                med_v = float(np.median(vl_sl))
                if float(np.ptp(vl_sl)) <= 1e-12 * max(med_v, 1.0):
                    blk_frz[s, v, ub] = True
                    continue
                m_open = av_sl <= (blk_start_ms[ub] + 900000)
                m_close = av_sl > (blk_close_ms[ub] - 900000)
                if np.any(m_open) and np.any(m_close):
                    o0 = float(np.median(vl_sl[m_open][:5]))
                    o1 = float(np.median(vl_sl[m_close][-5:]))
                    if o0 > 0.0 and o1 > 0.0:
                        lr = math.log(o1 / o0)
                        if abs(lr) <= 1.0:
                            do_8h[s, v, ub] = lr
            _causal_3_stuck_1d(do_8h[s, v], blk_frz[s, v], zero_only=True)
    return do_1h, hr_frz, do_8h, blk_frz


def _ingest_m5_series(
    ctx, close_df, bar_close_ms, blk_cid0, n_blks, blk_close_ms,
    blk_has_close, shift_ms, raw_start_ms, col_name, mode,
):
    out = np.full((2, n_blks), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_blks), dtype=bool)
    df = ctx.metric(col_name)
    if df is None or len(df) == 0:
        return out, frz
    df_re = df.reindex(close_df.index)
    b_of_bar = ((bar_close_ms - shift_ms - 1) // BLK_MS + 1) - blk_cid0
    for s, sym in enumerate(SYMBOLS):
        if sym not in df_re.columns:
            continue
        raw = df_re[sym]
        nn = raw.notna().to_numpy()
        vals = pd.to_numeric(raw, errors='coerce').to_numpy(dtype=np.float64)
        if mode == 'oi':
            bad = nn & ((~np.isfinite(vals)) | (vals <= 0.0))
            for b in range(n_blks):
                if (not blk_has_close[b]) or blk_close_ms[b] < raw_start_ms:
                    continue
                mb = b_of_bar == b
                if np.any(bad[mb]):
                    continue
                vf = vals[mb & np.isfinite(vals) & (vals > 0.0)]
                if len(vf) >= 4:
                    if float(np.ptp(vf)) <= 1e-12 * max(float(np.median(vf)), 1.0):
                        frz[s, b] = True
                    else:
                        lr = math.log(float(vf[-1]) / float(vf[0]))
                        if abs(lr) <= 1.0:
                            out[s, b] = lr
            _causal_3_stuck_1d(out[s], frz[s], zero_only=True)
        else:
            bad = nn & ((~np.isfinite(vals)) | (vals < 0.0) | (vals > 1000.0))
            for b in range(n_blks):
                if (not blk_has_close[b]) or blk_close_ms[b] < raw_start_ms:
                    continue
                mb = b_of_bar == b
                if np.any(bad[mb]):
                    continue
                nn_b = int(np.sum(nn[mb]))
                if nn_b == 0:
                    continue
                z_cnt = int(np.sum(nn[mb] & (vals[mb] == 0.0)))
                if (z_cnt / float(nn_b)) > 0.10:
                    continue
                vf = vals[mb & np.isfinite(vals) & (vals > 0.0) & (vals <= 1000.0)]
                if len(vf) >= 4:
                    tr = np.log(vf) if mode == 'taker' else (-100.0 * vf / (1.0 + vf))
                    if float(np.ptp(tr)) <= 1e-12:
                        frz[s, b] = True
                    else:
                        out[s, b] = float(np.mean(tr))
            _causal_3_stuck_1d(out[s], frz[s], zero_only=False)
            for b in range(3, n_blks):
                if not np.isfinite(out[s, b]):
                    continue
                w4 = out[s, b - 3:b + 1]
                f4 = w4[np.isfinite(w4)]
                if len(f4) >= 4 and len(np.unique(np.round(f4, 10))) < 3:
                    frz[s, b] = True
                    out[s, b] = np.nan
    return out, frz


def _snap_gamma_1h(do_1h_v, hr_frz_v, r_1h_s, hr_end):
    h0 = max(0, hr_end - 2879)
    sl_o = do_1h_v[h0:hr_end + 1]
    sl_f = hr_frz_v[h0:hr_end + 1]
    sl_r = r_1h_s[h0:hr_end + 1]
    hd = (np.isfinite(sl_o) | sl_f) & np.isfinite(sl_r)
    if int(np.sum(hd)) < 720:
        return None, False
    ok = np.isfinite(sl_o) & np.isfinite(sl_r)
    if int(np.sum(ok)) < 720:
        return None, True
    o_ok = sl_o[ok]
    r_ok = sl_r[ok]
    n_c = int(math.floor(0.75 * len(r_ok)))
    if n_c < 200:
        return None, True
    ord_c = np.lexsort((np.arange(len(r_ok)), np.abs(r_ok)))[:n_c]
    rc = r_ok[ord_c]
    oc = o_ok[ord_c]
    rc_m = rc - float(np.mean(rc))
    var_r = float(np.dot(rc_m, rc_m))
    if var_r <= 1e-10:
        return None, True
    beta = float(np.dot(rc_m, oc - float(np.mean(oc)))) / var_r
    return int(round(float(np.clip(beta, -1.0, 1.0)))), False


def _eval_flow_axis(
    s, eval_b, cfg, vd_sub, vd_frz, r_4h_pair, r_8h, rv_24h, rv_frz,
    m5_arr, m5_frz, blk_close_ms, mean_start_ms,
):
    h_f = cfg['h_flow']
    w0 = eval_b - 269
    we0 = w0 - 3 * h_f
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    sl_ext = slice(we0, eval_b + 1)
    rel = w0 - we0
    bc_ext = blk_close_ms[sl_ext]
    floor_f = 0.04 / math.sqrt(float(h_f) / 9.0)

    if cfg['flow_src'] == 'kl_w180_rvol':
        w180_0 = eval_b - 539
        we180 = w180_0 - 3 * h_f
        if w180_0 < 0 or we180 < 0:
            return False, False, np.nan
        bc180 = blk_close_ms[we180:eval_b + 1]
        r_ext = r_8h[s, we180:eval_b + 1]
        rv_ext = rv_24h[s, we180:eval_b + 1]
        rvf = rv_frz[s, we180:eval_b + 1]
        off180 = w180_0 - we180
        off90 = w0 - we180
        hd = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rvf)
        rc = _ema_reach(hd, h_f, bc180, mean_start_ms)
        if (not rc[-1]) or int(np.sum(hd[off180:])) < 270 or int(np.sum(rc[off90:])) < 135:
            return False, False, np.nan
        ok_180 = np.isfinite(r_ext[off180:]) & np.isfinite(rv_ext[off180:])
        if rvf[-1] or (not np.isfinite(r_ext[-1])) or (not np.isfinite(rv_ext[-1])) or int(np.sum(ok_180)) < 270:
            return True, True, np.nan
        med_rv, sc_rv = _winsor_mad_scale(rv_ext[off180:][ok_180], True, 0.05)
        _, sc_r = _winsor_mad_scale(r_ext[off180:][ok_180], False, 1e-6)
        if float(np.std(r_ext[off180:][ok_180], ddof=1)) <= 1e-12 * sc_r:
            return True, True, np.nan
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0) - 1.0)))
        phi = np.where(np.isfinite(r_ext) & np.isfinite(rv_ext), np.tanh(r_ext / (2.0 * sc_r)) * w_rv, np.nan)
        m_ext = _ema_clip_free(phi, h_f, bc180, mean_start_ms)
        m90 = m_ext[off90:]
        fin_m = np.isfinite(m90)
        if (not np.isfinite(m90[-1])) or int(np.sum(fin_m)) < 135 or float(np.std(m90[fin_m], ddof=1)) <= 1e-9:
            return True, True, np.nan
        rms = float(np.sqrt(np.mean(m90[fin_m] ** 2)))
        return True, False, float(m90[-1] / max(rms, floor_f))

    if cfg['flow_src'] == 'kl_ret':
        p_ext = r_4h_pair[s, sl_ext]
        fin_ext = np.isfinite(p_ext[:, 0]) & np.isfinite(p_ext[:, 1])
        rc = _ema_reach(fin_ext, h_f, bc_ext, mean_start_ms)
        if (not rc[-1]) or int(np.sum(rc[rel:])) < 135:
            return False, False, np.nan
        fin90 = fin_ext[rel:]
        if (not fin90[-1]) or int(np.sum(fin90)) < 135:
            return False, False, np.nan
        x4 = p_ext[rel:][fin90].ravel()
        med_a = float(np.median(np.abs(x4)))
        if med_a <= 1e-30 or float(np.std(x4, ddof=1)) <= 1e-12 * med_a:
            return True, True, np.nan
        ref, sc = _winsor_mad_scale(x4, cfg['flow_med'], 1e-12)
        phi = 0.5 * (np.tanh((p_ext[:, 0] - ref) / (2.0 * sc)) + np.tanh((p_ext[:, 1] - ref) / (2.0 * sc)))
        m_ext = _ema_clip_free(phi, h_f, bc_ext, mean_start_ms)
        m90 = m_ext[rel:]
        fm = np.isfinite(m90)
        if (not np.isfinite(m90[-1])) or int(np.sum(fm)) < 135 or float(np.std(m90[fm], ddof=1)) <= 1e-9:
            return True, True, np.nan
        rms = float(np.sqrt(np.mean(m90[fm] ** 2)))
        return True, False, float(cfg['flow_sign'] * m90[-1] / max(rms, floor_f))

    if cfg['flow_src'] in ('m5_taker', 'm5_global'):
        x_ext = m5_arr[s, sl_ext]
        f_ext = m5_frz[s, sl_ext]
        hd = np.isfinite(x_ext) | f_ext
        rc = _ema_reach(hd, h_f, bc_ext, mean_start_ms)
        if (not rc[-1]) or int(np.sum(rc[rel:])) < 135:
            return False, False, np.nan
        x90 = x_ext[rel:]
        fin90 = np.isfinite(x90)
        if f_ext[-1] or (not np.isfinite(x90[-1])) or int(np.sum(fin90)) < 135:
            return True, True, np.nan
        if float(np.std(x90[fin90], ddof=1)) <= 1e-12 * max(float(np.median(np.abs(x90[fin90]))), 1e-9):
            return True, True, np.nan
        ref, sc = _winsor_mad_scale(x90[fin90], cfg['flow_med'], 1e-12)
        m_ext = _ema_clip_free(np.tanh((x_ext - ref) / (2.0 * sc)), h_f, bc_ext, mean_start_ms)
        m90 = m_ext[rel:]
        fm = np.isfinite(m90)
        if (not np.isfinite(m90[-1])) or int(np.sum(fm)) < 135 or float(np.std(m90[fm], ddof=1)) <= 1e-9:
            return True, True, np.nan
        rms = float(np.sqrt(np.mean(m90[fm] ** 2)))
        return True, False, float(cfg['flow_sign'] * m90[-1] / max(rms, floor_f))

    v_list = cfg['vd_venues']
    min_v = cfg['vd_min_v']
    r_ext_full = r_8h[s, sl_ext]
    r_fin_ext = np.isfinite(r_ext_full)
    hd_by_v = {}
    for v in v_list:
        sp_e = vd_sub[s, v, sl_ext]
        hd = (np.isfinite(sp_e[:, 0]) & np.isfinite(sp_e[:, 1])) | vd_frz[s, v, sl_ext]
        if cfg['ret_orth']:
            hd = hd & r_fin_ext
        hd_by_v[v] = hd

    all_subs = []
    for k in range(len(v_list), min_v - 1, -1):
        for comb in combinations(v_list, k):
            all_subs.append(list(comb))

    wd_ok = False
    for sub in all_subs:
        cm_hd = np.ones(len(bc_ext), dtype=bool)
        for v in sub:
            cm_hd &= hd_by_v[v]
        rc_j = _ema_reach(cm_hd, h_f, bc_ext, mean_start_ms)
        if rc_j[-1] and int(np.sum(rc_j[rel:])) >= 135:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan

    for sub in all_subs:
        cm_r = np.ones(270, dtype=bool)
        if cfg['ret_orth']:
            cm_r &= r_fin_ext[rel:]
        ok_sub = True
        for v in sub:
            if vd_frz[s, v, eval_b]:
                ok_sub = False
                break
            sp90 = vd_sub[s, v, w0:eval_b + 1]
            cm_r &= np.isfinite(sp90[:, 0]) & np.isfinite(sp90[:, 1])
        if (not ok_sub) or (not cm_r[-1]) or int(np.sum(cm_r)) < 135:
            continue
        m_list = []
        for v in sub:
            sp_e = vd_sub[s, v, sl_ext]
            x4 = sp_e[rel:][cm_r].ravel()
            med_a = float(np.median(np.abs(x4)))
            if med_a <= 1e-30 or float(np.std(x4, ddof=1)) <= 1e-12 * med_a:
                ok_sub = False
                break
            ref, sc = _winsor_mad_scale(x4, cfg['flow_med'], 0.0)
            if sc <= 1e-30:
                ok_sub = False
                break
            phi_v = 0.5 * (
                np.tanh((sp_e[:, 0] - ref) / (2.0 * sc))
                + np.tanh((sp_e[:, 1] - ref) / (2.0 * sc))
            )
            m_v = _ema_clip_free(phi_v, h_f, bc_ext, mean_start_ms)
            m_list.append(m_v[rel:])
        if not ok_sub:
            continue
        m_arr = np.vstack(m_list)
        cm_m = np.all(np.isfinite(m_arr), axis=0)
        mr90 = None
        ma90 = None
        if cfg['ret_orth']:
            r90 = r_ext_full[rel:][cm_r]
            _, sc_r = _winsor_mad_scale(r90, False, 1e-12)
            mr90 = _ema_clip_free(np.tanh(r_ext_full / (2.0 * sc_r)), h_f, bc_ext, mean_start_ms)[rel:]
            ma90 = _ema_clip_free(np.tanh(np.abs(r_ext_full) / (2.0 * sc_r)), h_f, bc_ext, mean_start_ms)[rel:]
            cm_m &= np.isfinite(mr90) & np.isfinite(ma90)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < 135:
            continue
        d_raw = np.mean(m_arr, axis=0)
        if cfg['ret_orth']:
            ma_c = ma90 - float(np.mean(ma90[cm_m]))
            X = np.column_stack([mr90[cm_m], ma_c[cm_m]])
            XtX = X.T @ X
            if float(np.linalg.det(XtX)) <= 1e-12:
                continue
            b_o = np.linalg.solve(XtX, X.T @ d_raw[cm_m])
            d_raw = d_raw - (b_o[0] * mr90 + b_o[1] * ma_c)
        dv = d_raw[cm_m]
        if float(np.std(dv, ddof=1)) <= 1e-9:
            continue
        rms = float(np.sqrt(np.mean(dv ** 2)))
        return True, False, float(cfg['flow_sign'] * d_raw[-1] / max(rms, floor_f))
    return True, True, np.nan


def _eval_oi_axis(
    s, eval_b, hr_end, cfg, do_1h, hr_frz, do_8h, oi_frz, r_1h, r_8h,
    m5_oi, m5_oi_frz, blk_close_ms, mean_start_ms,
):
    if cfg['oi_src'] == 'none':
        return True, False, 1.0
    h_o = cfg['h_oi']
    w0 = eval_b - 269
    we0 = w0 - 3 * h_o
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    sl_ext = slice(we0, eval_b + 1)
    rel = w0 - we0
    bc_ext = blk_close_ms[sl_ext]
    floor_o = 0.025 / math.sqrt(float(h_o) / 6.0)

    if cfg['oi_src'] == 'm5_oi':
        x_ext = m5_oi[s, sl_ext]
        f_ext = m5_oi_frz[s, sl_ext]
        hd = np.isfinite(x_ext) | f_ext
        rc = _ema_reach(hd, h_o, bc_ext, mean_start_ms)
        if (not rc[-1]) or int(np.sum(rc[rel:])) < 135:
            return False, False, np.nan
        x90 = x_ext[rel:]
        fin90 = np.isfinite(x90)
        if f_ext[-1] or (not np.isfinite(x90[-1])) or int(np.sum(fin90)) < 135:
            return True, True, np.nan
        if float(np.std(x90[fin90], ddof=1)) <= 1e-9:
            return True, True, np.nan
        ref, sc = _winsor_mad_scale(x90[fin90], cfg['oi_med'], 0.001)
        m_ext = _ema_clip_free(np.tanh((x_ext - ref) / (2.0 * sc)), h_o, bc_ext, mean_start_ms)
        m90 = m_ext[rel:]
        fm = np.isfinite(m90)
        if (not np.isfinite(m90[-1])) or int(np.sum(fm)) < 135 or float(np.std(m90[fm], ddof=1)) <= 1e-9:
            return True, True, np.nan
        rms = float(np.sqrt(np.mean(m90[fm] ** 2)))
        return True, False, float(m90[-1] / max(rms, floor_o))

    v_list = cfg['oi_venues']
    r_ext = r_8h[s, sl_ext]
    r_fin = np.isfinite(r_ext)
    wd_pool = []
    lv_cands = []
    gammas = {}
    hd_by_v = {}
    for v in v_list:
        g_hat, g_frz = _snap_gamma_1h(do_1h[s, v], hr_frz[s, v], r_1h[s], hr_end)
        if g_hat is None and (not g_frz):
            continue
        hd_8 = (np.isfinite(do_8h[s, v, sl_ext]) | oi_frz[s, v, sl_ext]) & r_fin
        wd_pool.append(v)
        hd_by_v[v] = hd_8
        if (g_hat is not None) and (not g_frz) and (not oi_frz[s, v, eval_b]):
            gammas[v] = g_hat
            lv_cands.append(v)

    def _valid_quorum(vs):
        coin_n = sum(1 for v in vs if v in OI_COIN_IDX)
        if cfg['oi_pool'] == 'coin_eq':
            return coin_n >= 2
        has_lin = OI_LINEAR in vs
        return (has_lin and coin_n >= 1) or ((not has_lin) and coin_n >= 2)

    wd_ok = False
    for k in range(len(wd_pool), 1, -1):
        for comb in combinations(wd_pool, k):
            if not _valid_quorum(comb):
                continue
            cm_hd = np.ones(len(bc_ext), dtype=bool)
            for v in comb:
                cm_hd &= hd_by_v[v]
            rc_j = _ema_reach(cm_hd, h_o, bc_ext, mean_start_ms)
            if rc_j[-1] and int(np.sum(rc_j[rel:])) >= 135:
                wd_ok = True
                break
        if wd_ok:
            break
    if not wd_ok:
        return False, False, np.nan

    cands = []
    for k in range(len(lv_cands), 1, -1):
        for comb in combinations(lv_cands, k):
            if _valid_quorum(comb):
                cands.append(list(comb))

    for sub in cands:
        cm_r = r_fin[rel:].copy()
        for v in sub:
            cm_r &= np.isfinite(do_8h[s, v, w0:eval_b + 1])
        if (not cm_r[-1]) or int(np.sum(cm_r)) < 135:
            continue
        m_map = {}
        ok_sub = True
        for v in sub:
            dc_ext = do_8h[s, v, sl_ext] - float(gammas[v]) * r_ext
            dc90 = dc_ext[rel:][cm_r]
            if float(np.std(dc90, ddof=1)) <= 1e-9:
                ok_sub = False
                break
            ref, sc = _winsor_mad_scale(dc90, cfg['oi_med'], 0.001)
            m_map[v] = _ema_clip_free(np.tanh((dc_ext - ref) / (2.0 * sc)), h_o, bc_ext, mean_start_ms)[rel:]
        if not ok_sub:
            continue
        cm_m = np.ones(270, dtype=bool)
        for v in sub:
            cm_m &= np.isfinite(m_map[v])
        mr = None
        ma = None
        if cfg['ret_orth']:
            r90 = r_ext[rel:][cm_r]
            _, sc_r = _winsor_mad_scale(r90, False, 1e-12)
            mr = _ema_clip_free(np.tanh(r_ext / (2.0 * sc_r)), h_o, bc_ext, mean_start_ms)[rel:]
            ma = _ema_clip_free(np.tanh(np.abs(r_ext) / (2.0 * sc_r)), h_o, bc_ext, mean_start_ms)[rel:]
            cm_m &= np.isfinite(mr) & np.isfinite(ma)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < 135:
            continue
        coin_vs = [v for v in sub if v in OI_COIN_IDX]
        m_coin = np.mean([m_map[v] for v in coin_vs], axis=0)
        if cfg['oi_pool'] == '50_50' and OI_LINEAR in sub:
            d_oi = 0.5 * m_map[OI_LINEAR] + 0.5 * m_coin
        else:
            d_oi = m_coin
        if cfg['ret_orth']:
            mr_c = mr - float(np.mean(mr[cm_m]))
            ma_c = ma - float(np.mean(ma[cm_m]))
            X = np.column_stack([np.ones(int(np.sum(cm_m))), mr_c[cm_m], ma_c[cm_m]])
            coef, _, _, _ = np.linalg.lstsq(X, d_oi[cm_m], rcond=None)
            d_oi = d_oi - (coef[1] * mr_c + coef[2] * ma_c)
        dv = d_oi[cm_m]
        if float(np.std(dv, ddof=1)) <= 1e-9:
            continue
        rms = float(np.sqrt(np.mean(dv ** 2)))
        return True, False, float(d_oi[-1] / max(rms, floor_o))
    return True, True, np.nan


def target_weights(ctx, params=None):
    params = params or {}
    pid = params.get('profile')
    if pid is None:
        pid = 'p01'
    if pid not in PROFILE_CFG:
        raise ValueError('Unknown profile: ' + str(pid))
    cfg = PROFILE_CFG[pid]
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        idx0 = close_df.index if close_df is not None else ctx.index[:0]
        return pd.DataFrame(0.0, index=idx0, columns=SYMBOLS, dtype=np.float64)
    out = pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
    if any(s not in close_df.columns for s in SYMBOLS):
        return out

    bar_open_ms = _idx_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(cfg['shift_h']) * BAR_MS
    raw_start_vd = BASE_RAW_VD_MS + shift_ms
    raw_start_oi = BASE_RAW_OI_MS + shift_ms
    mean_start_ms = BASE_MEAN_MS + shift_ms
    active_start_ms = BASE_ACTIVE_MS + shift_ms

    hr_ms0 = int(bar_close_ms[0])
    hr_ms1 = int(bar_close_ms[-1])
    n_hrs = (hr_ms1 - hr_ms0) // BAR_MS + 1
    px_1h = np.full((2, n_hrs), np.nan, dtype=np.float64)
    hr_has_bar = np.zeros(n_hrs, dtype=bool)
    bar_to_hr = ((bar_close_ms - hr_ms0) // BAR_MS).astype(np.int64)
    hr_has_bar[bar_to_hr] = True
    for s, sym in enumerate(SYMBOLS):
        vals = pd.to_numeric(close_df[sym], errors='coerce').to_numpy(dtype=np.float64)
        vals = np.where(np.isfinite(vals) & (vals > 0.0), vals, np.nan)
        px_1h[s, bar_to_hr] = vals

    r_1h = np.full((2, n_hrs), np.nan, dtype=np.float64)
    sigma_eff_1h = np.full((2, n_hrs), np.nan, dtype=np.float64)
    for s in (0, 1):
        p0, p1 = px_1h[s, :-1], px_1h[s, 1:]
        ok = np.isfinite(p0) & np.isfinite(p1)
        lr = np.where(ok, np.log(np.where(ok, p1 / np.where(ok, p0, 1.0), 1.0)), np.nan)
        r_1h[s, 1:] = np.where(np.abs(lr) <= 1.0, lr, np.nan)
        rs = pd.Series(r_1h[s])
        s2 = rs.rolling(48, min_periods=24).std(ddof=1).to_numpy() * ANN_1H
        s20 = rs.rolling(480, min_periods=240).std(ddof=1).to_numpy() * ANN_1H
        ok_s = np.isfinite(s2) & np.isfinite(s20)
        sigma_eff_1h[s, ok_s] = np.maximum(s2[ok_s], s20[ok_s])

    blk_cid0 = int((bar_close_ms[0] - shift_ms - 1) // BLK_MS + 1)
    blk_cid1 = int((bar_close_ms[-1] - shift_ms - 1) // BLK_MS + 1)
    n_blks = blk_cid1 - blk_cid0 + 1
    blk_close_ms = (np.arange(n_blks, dtype=np.int64) + blk_cid0) * BLK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLK_MS
    n_subs = 2 * n_blks
    sub_start_ms = np.empty(n_subs, dtype=np.int64)
    sub_close_ms = np.empty(n_subs, dtype=np.int64)
    sub_start_ms[0::2] = blk_start_ms
    sub_close_ms[0::2] = blk_start_ms + SUB_MS
    sub_start_ms[1::2] = blk_start_ms + SUB_MS
    sub_close_ms[1::2] = blk_close_ms
    sub_cid0 = int((sub_close_ms[0] - 1) // SUB_MS + 1)
    bar_set = set(bar_close_ms.tolist())
    blk_has_close = np.array([int(t) in bar_set for t in blk_close_ms], dtype=bool)
    sub_has_close = np.array([int(t) in bar_set for t in sub_close_ms], dtype=bool)
    blk_to_hr = ((blk_close_ms - hr_ms0) // BAR_MS).astype(np.int64)
    sub_to_hr = ((sub_close_ms - hr_ms0) // BAR_MS).astype(np.int64)

    r_8h = np.full((2, n_blks), np.nan, dtype=np.float64)
    r_4h_pair = np.full((2, n_blks, 2), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_blks), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blks), dtype=bool)
    for b in range(n_blks):
        hc = int(blk_to_hr[b])
        if hc < 0 or hc >= n_hrs or (not blk_has_close[b]):
            continue
        hs = hc - 8
        hm = hc - 4
        for s in (0, 1):
            if hs >= 0 and np.isfinite(px_1h[s, hs]) and np.isfinite(px_1h[s, hc]):
                lr = math.log(px_1h[s, hc] / px_1h[s, hs])
                if abs(lr) <= 1.0:
                    r_8h[s, b] = lr
            if blk_close_ms[b] >= raw_start_vd and hs >= 0 and np.isfinite(px_1h[s, hs]) and np.isfinite(px_1h[s, hm]) and np.isfinite(px_1h[s, hc]):
                lr0 = math.log(px_1h[s, hm] / px_1h[s, hs])
                lr1 = math.log(px_1h[s, hc] / px_1h[s, hm])
                if abs(lr0) <= 1.0 and abs(lr1) <= 1.0:
                    r_4h_pair[s, b, 0] = lr0
                    r_4h_pair[s, b, 1] = lr1
            if hc >= 23:
                w = r_1h[s, hc - 23:hc + 1]
                wf = w[np.isfinite(w)]
                if len(wf) >= 12:
                    msq = float(np.mean(wf ** 2))
                    if msq <= 1e-24:
                        rv_frz[s, b] = True
                    else:
                        rv_24h[s, b] = 0.5 * math.log(msq)

    qv_4h = None
    if cfg['flow_src'] == 'hb_vd' and cfg['vd_mode'] == 'vol_norm':
        qv_4h = np.full((2, n_subs), np.nan, dtype=np.float64)
        qv_df = ctx.quote_volume
        if qv_df is not None and len(qv_df) > 0:
            qv_re = qv_df.reindex(close_df.index)
            qv_1h = np.full((2, n_hrs), np.nan, dtype=np.float64)
            for s, sym in enumerate(SYMBOLS):
                if sym in qv_re.columns:
                    v_q = pd.to_numeric(qv_re[sym], errors='coerce').to_numpy(dtype=np.float64)
                    qv_1h[s, bar_to_hr] = np.where(np.isfinite(v_q) & (v_q > 0.0), v_q, np.nan)
            for sb in range(n_subs):
                he = int(sub_to_hr[sb])
                if he >= 3 and he < n_hrs:
                    for s in (0, 1):
                        sl_q = qv_1h[s, he - 3:he + 1]
                        fq = sl_q[np.isfinite(sl_q) & (sl_q > 0.0)]
                        if len(fq) >= 3:
                            qv_4h[s, sb] = 4.0 * float(np.mean(fq))

    vd_sub = None
    vd_frz = None
    do_1h = None
    hr_oi_frz = None
    do_8h = None
    oi_frz = None
    if cfg['flow_src'] == 'hb_vd':
        if cfg['vd_mode'] in ('anchor_4h', 'vol_norm'):
            vd_sub, vd_frz = _ingest_hb_vd_anchor4h(
                ctx, bar_close_ms, sub_cid0, n_subs, sub_start_ms, sub_close_ms, sub_has_close,
                raw_start_vd - SUB_MS, n_blks, blk_close_ms, raw_start_vd, cfg['vd_venues'], qv_4h=qv_4h,
            )
        else:
            vd_sub, vd_frz = _ingest_hb_vd_buckets(
                ctx, bar_close_ms, sub_cid0, n_subs, sub_start_ms, sub_close_ms, sub_has_close,
                raw_start_vd - SUB_MS, n_blks, blk_close_ms, raw_start_vd, cfg['vd_venues'], cfg['vd_mode'],
            )
    if cfg['oi_src'] == 'hb_oi':
        do_1h, hr_oi_frz, do_8h, oi_frz = _ingest_hb_oi(
            ctx, bar_close_ms, hr_ms0, n_hrs, hr_has_bar, blk_cid0, n_blks,
            blk_start_ms, blk_close_ms, blk_has_close, shift_ms, raw_start_oi, cfg['oi_venues'],
        )

    m5_flow = None
    m5_flow_frz = None
    m5_oi = None
    m5_oi_frz = None
    if cfg['flow_src'] == 'm5_taker':
        m5_flow, m5_flow_frz = _ingest_m5_series(
            ctx, close_df, bar_close_ms, blk_cid0, n_blks, blk_close_ms,
            blk_has_close, shift_ms, raw_start_vd, 'taker_buy_sell_ratio', 'taker',
        )
    elif cfg['flow_src'] == 'm5_global':
        m5_flow, m5_flow_frz = _ingest_m5_series(
            ctx, close_df, bar_close_ms, blk_cid0, n_blks, blk_close_ms,
            blk_has_close, shift_ms, raw_start_vd, 'global_account_ls_ratio', 'global',
        )
    if cfg['oi_src'] == 'm5_oi':
        m5_oi, m5_oi_frz = _ingest_m5_series(
            ctx, close_df, bar_close_ms, blk_cid0, n_blks, blk_close_ms,
            blk_has_close, shift_ms, raw_start_oi, 'oi', 'oi',
        )

    beta_1h = None
    if cfg['port_mode'] == 'beta_pair':
        beta_1h = np.full(n_hrs, np.nan, dtype=np.float64)
        for h in range(720, n_hrs):
            j0 = max(0, h - 1439)
            rb, re_ = r_1h[0, j0:h + 1], r_1h[1, j0:h + 1]
            ok = np.isfinite(rb) & np.isfinite(re_)
            if int(np.sum(ok)) < 720:
                continue
            rb_c = rb[ok] - float(np.mean(rb[ok]))
            re_c = re_[ok] - float(np.mean(re_[ok]))
            vb = float(np.dot(rb_c, rb_c))
            cv = float(np.dot(rb_c, re_c))
            if vb > 1e-12 and cv > 0.0:
                beta_1h[h] = float(np.clip(cv / vb, 0.50, 2.00))

    max_hold_ms = (5 + int(cfg['delay_b'])) * BLK_MS
    close_to_blk = {int(blk_close_ms[b]): b for b in range(n_blks)}
    w_out = np.zeros((n_bars, 2), dtype=np.float64)

    wave_dir = 0
    wave_age = -1
    last_wave_ts = None
    dir_state = 0
    active_sym = -1
    locked_w = 0.0
    locked_sigma = np.nan
    last_valid_exit_ts = None
    ind_wave_dir = [0, 0]
    ind_wave_age = [-1, -1]
    ind_wave_ts = [None, None]
    ind_dir = [0, 0]
    ind_w = [0.0, 0.0]
    ind_sig = [np.nan, np.nan]
    ind_ts = [None, None]
    p_beta = np.nan
    p_u = [0.0, 0.0]

    def _price_flat_24h(hi):
        if hi < 23:
            return False
        for s in (0, 1):
            w = px_1h[s, hi - 23:hi + 1]
            wf = w[np.isfinite(w)]
            if len(wf) < 2:
                return True
            med = float(np.median(wf))
            if med <= 1e-30 or float(np.ptp(wf)) <= 1e-12 * med:
                return True
        return False

    for i in range(n_bars):
        ts_now = int(bar_close_ms[i])
        hi = int(bar_to_hr[i])
        px_ok = np.isfinite(px_1h[0, hi]) and np.isfinite(px_1h[1, hi])
        if not px_ok:
            wave_dir = 0
            wave_age = -1
            last_wave_ts = None
            dir_state = 0
            active_sym = -1
            locked_w = 0.0
            locked_sigma = np.nan
            last_valid_exit_ts = None
            ind_wave_dir = [0, 0]
            ind_wave_age = [-1, -1]
            ind_wave_ts = [None, None]
            ind_dir = [0, 0]
            ind_w = [0.0, 0.0]
            ind_sig = [np.nan, np.nan]
            ind_ts = [None, None]
            continue

        b = close_to_blk.get(ts_now, -1)
        is_dec = b >= 0

        if cfg['port_mode'] == 'indep_leg':
            for s in (0, 1):
                flushed = False
                if ind_dir[s] != 0 and (ind_ts[s] is None or (ts_now - ind_ts[s]) > max_hold_ms):
                    ind_dir[s] = 0
                    ind_w[s] = 0.0
                    ind_sig[s] = np.nan
                    ind_ts[s] = None
                    flushed = True
                acted = flushed
                if is_dec:
                    eb = b - int(cfg['delay_b'])
                    hr_e = int(blk_to_hr[eb]) if eb >= 0 else -1
                    fv, ff, zf = _eval_flow_axis(
                        s, eb, cfg, vd_sub, vd_frz, r_4h_pair, r_8h, rv_24h, rv_frz,
                        m5_flow, m5_flow_frz, blk_close_ms, mean_start_ms,
                    )
                    ov, of, zo = _eval_oi_axis(
                        s, eb, hr_e, cfg, do_1h, hr_oi_frz, do_8h, oi_frz, r_1h, r_8h,
                        m5_oi, m5_oi_frz, blk_close_ms, mean_start_ms,
                    )
                    pf24 = _price_flat_24h(hi)
                    if ind_wave_ts[s] is not None and (ts_now - ind_wave_ts[s]) > max_hold_ms:
                        ind_wave_dir[s] = 0
                        ind_wave_age[s] = -1
                        ind_wave_ts[s] = None
                    if pf24 or (fv and ff):
                        ind_wave_dir[s] = 0
                        ind_wave_age[s] = -1
                        ind_wave_ts[s] = None
                    elif fv and (not ff):
                        ind_wave_ts[s] = ts_now
                        ru = zf >= cfg['theta_f']
                        rd = zf <= -cfg['theta_f']
                        if ind_wave_dir[s] == 0:
                            if ru:
                                ind_wave_dir[s] = 1
                                ind_wave_age[s] = 0
                            elif rd:
                                ind_wave_dir[s] = -1
                                ind_wave_age[s] = 0
                        elif ind_wave_dir[s] == 1:
                            if rd:
                                ind_wave_dir[s] = -1
                                ind_wave_age[s] = 0
                            elif zf <= 0.0:
                                ind_wave_dir[s] = 0
                                ind_wave_age[s] = -1
                            else:
                                ind_wave_age[s] += 1
                        else:
                            if ru:
                                ind_wave_dir[s] = 1
                                ind_wave_age[s] = 0
                            elif zf >= 0.0:
                                ind_wave_dir[s] = 0
                                ind_wave_age[s] = -1
                            else:
                                ind_wave_age[s] += 1
                    if ts_now >= active_start_ms and (not flushed):
                        if pf24 or (fv and ff) or (ov and of):
                            ind_dir[s] = 0
                            ind_w[s] = 0.0
                            ind_sig[s] = np.nan
                            ind_ts[s] = None
                            acted = True
                        else:
                            if fv and (not ff):
                                ind_ts[s] = ts_now
                            if cfg['oi_gate_mode'] == 'none':
                                oi_ok = True
                            else:
                                oi_ok = ov and (not of) and (zo >= cfg['theta_oi'])
                            ent_u = fv and (not ff) and oi_ok and (ind_wave_dir[s] == 1) and (ind_wave_age[s] == 0)
                            ent_d = fv and (not ff) and oi_ok and (ind_wave_dir[s] == -1) and (ind_wave_age[s] == 0)
                            se = sigma_eff_1h[s, hi]
                            if ind_dir[s] == 1 and ((fv and zf <= 0.0) or ent_d):
                                ind_dir[s] = 0
                                ind_w[s] = 0.0
                                ind_sig[s] = np.nan
                                acted = True
                            elif ind_dir[s] == -1 and ((fv and zf >= 0.0) or ent_u):
                                ind_dir[s] = 0
                                ind_w[s] = 0.0
                                ind_sig[s] = np.nan
                                acted = True
                            if ind_dir[s] == 0 and np.isfinite(se) and (ent_u or ent_d):
                                ef = max(float(se), 0.15)
                                ind_dir[s] = 1 if ent_u else -1
                                ind_w[s] = min(0.175, 0.06 / ef)
                                ind_sig[s] = ef
                                acted = True
                if ind_dir[s] != 0 and (ind_ts[s] is None or (ts_now - ind_ts[s]) >= max_hold_ms):
                    ind_dir[s] = 0
                    ind_w[s] = 0.0
                    ind_sig[s] = np.nan
                    ind_ts[s] = None
                    acted = True
                if ind_dir[s] != 0 and (not acted) and np.isfinite(sigma_eff_1h[s, hi]):
                    en = max(float(sigma_eff_1h[s, hi]), 0.15)
                    if en >= 1.50 * ind_sig[s]:
                        ind_w[s] = min(ind_w[s], min(0.175, 0.06 / en), ind_w[s] * (ind_sig[s] / en))
                        ind_sig[s] = en
                w_out[i, s] = ind_dir[s] * ind_w[s]
        else:
            flushed = False
            if dir_state != 0 and (last_valid_exit_ts is None or (ts_now - last_valid_exit_ts) > max_hold_ms):
                dir_state = 0
                active_sym = -1
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_exit_ts = None
                flushed = True
            acted = flushed
            if is_dec:
                eb = b - int(cfg['delay_b'])
                hr_e = int(blk_to_hr[eb]) if eb >= 0 else -1
                fv0, ff0, zf0 = _eval_flow_axis(
                    0, eb, cfg, vd_sub, vd_frz, r_4h_pair, r_8h, rv_24h, rv_frz,
                    m5_flow, m5_flow_frz, blk_close_ms, mean_start_ms,
                )
                fv1, ff1, zf1 = _eval_flow_axis(
                    1, eb, cfg, vd_sub, vd_frz, r_4h_pair, r_8h, rv_24h, rv_frz,
                    m5_flow, m5_flow_frz, blk_close_ms, mean_start_ms,
                )
                ov0, of0, zo0 = _eval_oi_axis(
                    0, eb, hr_e, cfg, do_1h, hr_oi_frz, do_8h, oi_frz, r_1h, r_8h,
                    m5_oi, m5_oi_frz, blk_close_ms, mean_start_ms,
                )
                ov1, of1, zo1 = _eval_oi_axis(
                    1, eb, hr_e, cfg, do_1h, hr_oi_frz, do_8h, oi_frz, r_1h, r_8h,
                    m5_oi, m5_oi_frz, blk_close_ms, mean_start_ms,
                )
                pf24 = _price_flat_24h(hi)
                flow_any_flat = (fv0 and ff0) or (fv1 and ff1)
                oi_any_flat = (ov0 and of0) or (ov1 and of1)
                exit_valid = fv0 and fv1 and (not flow_any_flat)
                entry_valid = exit_valid and ov0 and ov1 and (not oi_any_flat)
                if exit_valid and cfg['port_mode'] == 'beta_pair':
                    z_main = (zf1 - zf0) / math.sqrt(2.0)
                elif exit_valid:
                    z_main = 0.5 * (zf0 + zf1)
                else:
                    z_main = np.nan
                z_oi_m = 0.5 * (zo0 + zo1) if (ov0 and ov1 and (not oi_any_flat)) else np.nan
                if last_wave_ts is not None and (ts_now - last_wave_ts) > max_hold_ms:
                    wave_dir = 0
                    wave_age = -1
                    last_wave_ts = None
                if pf24 or flow_any_flat:
                    wave_dir = 0
                    wave_age = -1
                    last_wave_ts = None
                elif exit_valid:
                    last_wave_ts = ts_now
                    if cfg['port_mode'] == 'beta_pair':
                        ru = z_main >= cfg['theta_f']
                        rd = z_main <= -cfg['theta_f']
                    else:
                        ru = (z_main >= cfg['theta_f']) and (zf0 > 0.0) and (zf1 > 0.0)
                        rd = (z_main <= -cfg['theta_f']) and (zf0 < 0.0) and (zf1 < 0.0)
                    if wave_dir == 0:
                        if ru:
                            wave_dir = 1
                            wave_age = 0
                        elif rd:
                            wave_dir = -1
                            wave_age = 0
                    elif wave_dir == 1:
                        if rd:
                            wave_dir = -1
                            wave_age = 0
                        elif z_main <= 0.0:
                            wave_dir = 0
                            wave_age = -1
                        else:
                            wave_age += 1
                    else:
                        if ru:
                            wave_dir = 1
                            wave_age = 0
                        elif z_main >= 0.0:
                            wave_dir = 0
                            wave_age = -1
                        else:
                            wave_age += 1

                if ts_now >= active_start_ms and (not flushed):
                    if pf24 or flow_any_flat or oi_any_flat:
                        dir_state = 0
                        active_sym = -1
                        locked_w = 0.0
                        locked_sigma = np.nan
                        last_valid_exit_ts = None
                        acted = True
                    else:
                        is_single_pick = cfg['port_mode'] in ('leader', 'wrong_asset')
                        act_ok = False
                        zf_act = np.nan
                        if is_single_pick and dir_state != 0 and active_sym in (0, 1):
                            act_ok = (fv1 and (not ff1)) if active_sym == 1 else (fv0 and (not ff0))
                            zf_act = zf1 if active_sym == 1 else zf0
                            if act_ok:
                                last_valid_exit_ts = ts_now
                        elif exit_valid:
                            last_valid_exit_ts = ts_now

                        gm = cfg['oi_gate_mode']
                        if gm == 'none':
                            oi_ok = True
                        elif gm == 'open':
                            oi_ok = entry_valid and (z_oi_m >= cfg['theta_oi'])
                        else:
                            oi_ok = entry_valid and (z_oi_m < cfg['theta_oi'])
                        ent_u = entry_valid and oi_ok and (wave_dir == 1) and (wave_age == 0)
                        ent_d = entry_valid and oi_ok and (wave_dir == -1) and (wave_age == 0)

                        own_exit_l = is_single_pick and act_ok and (zf_act <= 0.0)
                        own_exit_s = is_single_pick and act_ok and (zf_act >= 0.0)
                        if dir_state == 1 and ((exit_valid and z_main <= 0.0) or own_exit_l or ent_d):
                            dir_state = 0
                            active_sym = -1
                            locked_w = 0.0
                            locked_sigma = np.nan
                            acted = True
                        elif dir_state == -1 and ((exit_valid and z_main >= 0.0) or own_exit_s or ent_u):
                            dir_state = 0
                            active_sym = -1
                            locked_w = 0.0
                            locked_sigma = np.nan
                            acted = True

                        if dir_state == 0 and (ent_u or ent_d):
                            nd = 1 if ent_u else -1
                            if is_single_pick:
                                is_eth = (zf1 > zf0) if nd == 1 else (zf1 < zf0)
                                if cfg['port_mode'] == 'wrong_asset':
                                    is_eth = not is_eth
                                pick = 1 if is_eth else 0
                                se = sigma_eff_1h[pick, hi]
                                if np.isfinite(se):
                                    ef = max(float(se), 0.15)
                                    dir_state = nd
                                    active_sym = pick
                                    locked_w = min(0.25, 0.08 / ef)
                                    locked_sigma = ef
                                    last_valid_exit_ts = ts_now
                                    acted = True
                            elif cfg['port_mode'] == 'macro_equal':
                                s0, s1 = sigma_eff_1h[0, hi], sigma_eff_1h[1, hi]
                                if np.isfinite(s0) and np.isfinite(s1):
                                    dir_state = nd
                                    active_sym = 2
                                    ind_sig = [max(float(s0), 0.15), max(float(s1), 0.15)]
                                    ind_w = [min(0.125, 0.04 / ind_sig[0]), min(0.125, 0.04 / ind_sig[1])]
                                    last_valid_exit_ts = ts_now
                                    acted = True
                            elif cfg['port_mode'] == 'beta_pair':
                                hb = beta_1h[hi]
                                if np.isfinite(hb):
                                    u1 = 1.0 / (1.0 + hb)
                                    u0 = -hb / (1.0 + hb)
                                    sp = u0 * r_1h[0, max(0, hi - 479):hi + 1] + u1 * r_1h[1, max(0, hi - 479):hi + 1]
                                    sp2 = sp[-120:]
                                    sp2 = sp2[np.isfinite(sp2)]
                                    sp20 = sp[np.isfinite(sp)]
                                    if len(sp2) >= 60 and len(sp20) >= 240:
                                        ef = max(float(np.std(sp2, ddof=1)) * ANN_1H, float(np.std(sp20, ddof=1)) * ANN_1H, 0.14)
                                        dir_state = nd
                                        active_sym = 3
                                        p_beta = hb
                                        p_u = [u0, u1]
                                        locked_w = min(0.50, 0.07 / ef)
                                        locked_sigma = ef
                                        last_valid_exit_ts = ts_now
                                        acted = True
                        elif dir_state != 0 and (not acted) and cfg['port_mode'] == 'beta_pair' and np.isfinite(beta_1h[hi]):
                            hb = beta_1h[hi]
                            if abs(hb - p_beta) / p_beta >= 0.25:
                                u1 = 1.0 / (1.0 + hb)
                                u0 = -hb / (1.0 + hb)
                                sp = u0 * r_1h[0, max(0, hi - 479):hi + 1] + u1 * r_1h[1, max(0, hi - 479):hi + 1]
                                sp2 = sp[-120:]
                                sp2 = sp2[np.isfinite(sp2)]
                                sp20 = sp[np.isfinite(sp)]
                                if len(sp2) >= 60 and len(sp20) >= 240:
                                    ef = max(float(np.std(sp2, ddof=1)) * ANN_1H, float(np.std(sp20, ddof=1)) * ANN_1H, 0.14)
                                    p_beta = hb
                                    p_u = [u0, u1]
                                    locked_w = min(locked_w, min(0.50, 0.07 / ef))
                                    locked_sigma = max(locked_sigma, ef)
                                    acted = True

            if dir_state != 0 and (last_valid_exit_ts is None or (ts_now - last_valid_exit_ts) >= max_hold_ms):
                dir_state = 0
                active_sym = -1
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_exit_ts = None
                acted = True
            if dir_state != 0 and (not acted):
                if active_sym in (0, 1) and np.isfinite(sigma_eff_1h[active_sym, hi]):
                    en = max(float(sigma_eff_1h[active_sym, hi]), 0.15)
                    if en >= 1.50 * locked_sigma:
                        locked_w = min(locked_w, min(0.25, 0.08 / en), locked_w * (locked_sigma / en))
                        locked_sigma = en
                elif active_sym == 2:
                    for s in (0, 1):
                        if np.isfinite(sigma_eff_1h[s, hi]):
                            en = max(float(sigma_eff_1h[s, hi]), 0.15)
                            if en >= 1.50 * ind_sig[s]:
                                ind_w[s] = min(ind_w[s], min(0.125, 0.04 / en), ind_w[s] * (ind_sig[s] / en))
                                ind_sig[s] = en
                elif active_sym == 3:
                    sp = p_u[0] * r_1h[0, max(0, hi - 479):hi + 1] + p_u[1] * r_1h[1, max(0, hi - 479):hi + 1]
                    sp2 = sp[-120:]
                    sp2 = sp2[np.isfinite(sp2)]
                    sp20 = sp[np.isfinite(sp)]
                    if len(sp2) >= 60 and len(sp20) >= 240:
                        en = max(float(np.std(sp2, ddof=1)) * ANN_1H, float(np.std(sp20, ddof=1)) * ANN_1H, 0.14)
                        if en >= 1.50 * locked_sigma:
                            locked_w = min(locked_w, min(0.50, 0.07 / en), locked_w * (locked_sigma / en))
                            locked_sigma = en
            if dir_state != 0:
                if active_sym in (0, 1):
                    w_out[i, active_sym] = dir_state * locked_w
                elif active_sym == 2:
                    w_out[i, 0] = dir_state * ind_w[0]
                    w_out[i, 1] = dir_state * ind_w[1]
                elif active_sym == 3:
                    w_out[i, 0] = dir_state * locked_w * p_u[0]
                    w_out[i, 1] = dir_state * locked_w * p_u[1]

        gross = abs(w_out[i, 0]) + abs(w_out[i, 1])
        if gross > 1.0:
            w_out[i, 0] /= gross
            w_out[i, 1] /= gross
        if cfg['negate_w']:
            w_out[i, 0] = -w_out[i, 0]
            w_out[i, 1] = -w_out[i, 1]
        if cfg['leg_mode'] == 'long_only':
            if w_out[i, 0] < 0.0:
                w_out[i, 0] = 0.0
            if w_out[i, 1] < 0.0:
                w_out[i, 1] = 0.0
        elif cfg['leg_mode'] == 'short_only':
            if w_out[i, 0] > 0.0:
                w_out[i, 0] = 0.0
            if w_out[i, 1] > 0.0:
                w_out[i, 1] = 0.0

    out['BTCUSDT'] = w_out[:, 0]
    out['ETHUSDT'] = w_out[:, 1]
    return out
