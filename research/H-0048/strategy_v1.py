import math
import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_liquidation@binance_perp_stable",
    "hb_liquidation@bybit_perp_coin",
    "hb_liquidation@okx_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
BYBIT_RESET_MS = 1_740_096_000_000
BASE_RAW_START_MS = 1_701_475_200_000
BASE_MEAN_START_MS = 1_702_512_000_000
BASE_ACTIVE_START_MS = 1_710_892_800_000

CORE3 = ("binance_perp_stable", "bybit_perp_coin", "okx_perp_coin")
COIN_VENUES = ("bybit_perp_coin", "okx_perp_coin")
VENUE_TO_CODE = {v: i for i, v in enumerate(CORE3)}
SYM_TO_CODE = {"BTCUSDT": 0, "ETHUSDT": 1}
Z_BUCKET = np.array([-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0], dtype=np.float64)

PROFILES = {
    "p01": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p02": dict(sig="count_geom", exit="trail_only", n_exit=21, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p03": dict(sig="count_geom", exit="trail_only", n_exit=9, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p04": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=1, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p05": dict(sig="count_geom", exit="trail_only", n_exit=21, h_init=6, delay=1, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p06": dict(sig="count_geom", exit="trail_only", n_exit=9, h_init=6, delay=1, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p07": dict(sig="r_sp_8h", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="none", rearm=True, sign=1, shift_h=0, leg="both"),
    "p08": dict(sig="r_sp_8h", exit="trail_only", n_exit=21, h_init=6, delay=0, pool="none", rearm=True, sign=1, shift_h=0, leg="both"),
    "p09": dict(sig="r_sp_8h", exit="trail_only", n_exit=9, h_init=6, delay=0, pool="none", rearm=True, sign=1, shift_h=0, leg="both"),
    "p10": dict(sig="metrics_5m_global_ls", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="none", rearm=True, sign=1, shift_h=0, leg="both"),
    "p11": dict(sig="donchian_psp", exit="donchian_30_15", n_exit=15, h_init=6, delay=0, pool="none", rearm=False, sign=1, shift_h=0, leg="both"),
    "p12": dict(sig="count_geom", exit="osc_025", n_exit=15, h_init=6, delay=0, pool="core3", rearm=False, sign=1, shift_h=0, leg="both"),
    "p13": dict(sig="count_geom", exit="osc_000", n_exit=15, h_init=6, delay=0, pool="core3", rearm=False, sign=1, shift_h=0, leg="both"),
    "p14": dict(sig="count_geom", exit="hybrid_opp_flat", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p15": dict(sig="usd_tier", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p16": dict(sig="whale_only_cnt", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p17": dict(sig="retail_only_cnt", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p18": dict(sig="lambda_cnt", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p19": dict(sig="price_adj_cnt", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p20": dict(sig="count_geom_lcnt_orth", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p21": dict(sig="count_geom_r_sp_orth", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="both"),
    "p22": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=-1, shift_h=0, leg="both"),
    "p23": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="coin2_only", rearm=True, sign=1, shift_h=0, leg="both"),
    "p24": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="solo_binance", rearm=True, sign=1, shift_h=0, leg="both"),
    "p25": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="solo_bybit", rearm=True, sign=1, shift_h=0, leg="both"),
    "p26": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="solo_okx", rearm=True, sign=1, shift_h=0, leg="both"),
    "p27": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="no_bybit", rearm=True, sign=1, shift_h=0, leg="both"),
    "p28": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=4, leg="both"),
    "p29": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="eth_only"),
    "p30": dict(sig="count_geom", exit="trail_only", n_exit=15, h_init=6, delay=0, pool="core3", rearm=True, sign=1, shift_h=0, leg="btc_only"),
}


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(idx, pd.DatetimeIndex):
        t = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
        return ((t - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)
    return pd.to_numeric(idx, errors="coerce").to_numpy(dtype=np.int64)


def _decode_unique(series, mapper):
    codes, uniques = pd.factorize(series, sort=False, use_na_sentinel=True)
    umap = np.full(len(uniques), -1, dtype=np.int16)
    for i, v in enumerate(uniques):
        if pd.notna(v):
            umap[i] = mapper(v)
    out = np.full(len(codes), -1, dtype=np.int16)
    ok = codes >= 0
    out[ok] = umap[codes[ok]]
    return out


def _map_variant(v):
    s = str(v).strip()
    if s.endswith(".0"):
        s = s[:-2]
    if s in ("1", "2", "3", "4", "5", "6", "7"):
        return int(s)
    return -1


def _pre_null_parse(series, allow_neg):
    non_null = series.notna().to_numpy(dtype=bool)
    num = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    bad = non_null & (~np.isfinite(num))
    if not allow_neg:
        bad = bad | (non_null & np.isfinite(num) & (num < 0.0))
    val = np.where(np.isfinite(num), np.abs(num) if allow_neg else num, 0.0)
    return val, bad


def _ema_clip_free(arr, h_init):
    k_len = 3 * h_init + 1
    w = np.power(0.5, np.arange(k_len, dtype=np.float64) / float(h_init))
    w_tot = float(np.sum(w))
    fin = np.isfinite(arr)
    v = np.where(fin, arr, 0.0)
    num = np.convolve(v, w, mode="full")[: len(arr)]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[: len(arr)]
    out = np.full(len(arr), np.nan, dtype=np.float64)
    ok = fin & (den >= 0.50 * w_tot)
    out[ok] = num[ok] / den[ok]
    return out


def _rolling_stats_1h(r_b, r_e, win, min_cnt):
    n = len(r_b)
    j_ok = np.isfinite(r_b) & np.isfinite(r_e)
    xb = np.where(j_ok, r_b, 0.0)
    xe = np.where(j_ok, r_e, 0.0)
    cs_n = np.concatenate(([0], np.cumsum(j_ok.astype(np.int64))))
    cs_b = np.concatenate(([0.0], np.cumsum(xb)))
    cs_e = np.concatenate(([0.0], np.cumsum(xe)))
    cs_bb = np.concatenate(([0.0], np.cumsum(xb * xb)))
    cs_ee = np.concatenate(([0.0], np.cumsum(xe * xe)))
    cs_be = np.concatenate(([0.0], np.cumsum(xb * xe)))
    idx = np.arange(n, dtype=np.int64)
    lo = np.maximum(0, idx - win + 1)
    cnt = cs_n[idx + 1] - cs_n[lo]
    sb = cs_b[idx + 1] - cs_b[lo]
    se = cs_e[idx + 1] - cs_e[lo]
    sbb = cs_bb[idx + 1] - cs_bb[lo]
    see = cs_ee[idx + 1] - cs_ee[lo]
    sbe = cs_be[idx + 1] - cs_be[lo]
    ok = cnt >= min_cnt
    var_b = np.full(n, np.nan, dtype=np.float64)
    var_e = np.full(n, np.nan, dtype=np.float64)
    cov_be = np.full(n, np.nan, dtype=np.float64)
    denom = np.where(ok, cnt - 1.0, 1.0)
    var_b[ok] = np.maximum(0.0, (sbb[ok] - sb[ok] * sb[ok] / cnt[ok]) / denom[ok])
    var_e[ok] = np.maximum(0.0, (see[ok] - se[ok] * se[ok] / cnt[ok]) / denom[ok])
    cov_be[ok] = (sbe[ok] - sb[ok] * se[ok] / cnt[ok]) / denom[ok]
    return var_b, var_e, cov_be


def _sigma_eff_at(i, u_eth, u_btc, v5, v20):
    vb5, ve5, c5 = v5
    vb20, ve20, c20 = v20
    if not (
        np.isfinite(vb5[i]) and np.isfinite(ve5[i]) and np.isfinite(c5[i])
        and np.isfinite(vb20[i]) and np.isfinite(ve20[i]) and np.isfinite(c20[i])
    ):
        return np.nan
    s5 = max(0.0, u_eth * u_eth * ve5[i] + u_btc * u_btc * vb5[i] + 2.0 * u_eth * u_btc * c5[i])
    s20 = max(0.0, u_eth * u_eth * ve20[i] + u_btc * u_btc * vb20[i] + 2.0 * u_eth * u_btc * c20[i])
    return math.sqrt(max(s5, s20) * 8760.0)


def _ingest_hb_liq(ctx, bar_close_ms, block_start_ms, block_close_ms, block_has_close, cid0, n_blk, shift_ms, need_usd):
    shape = (2, 3, n_blk)
    s_n = np.full(shape, np.nan, dtype=np.float64)
    l_n = np.full(shape, np.nan, dtype=np.float64)
    s_zn = np.full(shape, np.nan, dtype=np.float64)
    l_zn = np.full(shape, np.nan, dtype=np.float64)
    s_u = np.full(shape, np.nan, dtype=np.float64) if need_usd else None
    l_u = np.full(shape, np.nan, dtype=np.float64) if need_usd else None
    s_zu = np.full(shape, np.nan, dtype=np.float64) if need_usd else None
    l_zu = np.full(shape, np.nan, dtype=np.float64) if need_usd else None
    rows = ctx.hyblock("hb_liquidation")
    if rows is None or len(rows) == 0:
        return s_n, l_n, s_zn, l_zn, s_u, l_u, s_zu, l_zu

    n_rows = len(rows)
    sym_c = _decode_unique(rows["symbol"], lambda x: SYM_TO_CODE.get(str(x), -1))
    ex_c = _decode_unique(rows["exchange"], lambda x: VENUE_TO_CODE.get(str(x), -1))
    var_c = _decode_unique(rows["variant"], _map_variant)
    keep = (sym_c >= 0) & (ex_c >= 0) & (var_c >= 1)
    idx_pos = np.flatnonzero(keep)
    if len(idx_pos) == 0:
        return s_n, l_n, s_zn, l_zn, s_u, l_u, s_zu, l_zu

    key_u = ((sym_c[idx_pos] * 3 + ex_c[idx_pos]) * 8 + var_c[idx_pos]).astype(np.int16)
    del sym_c, ex_c, var_c, keep

    full_keep = len(idx_pos) == n_rows
    av_ser = rows["available_ts"] if full_keep else rows["available_ts"].iloc[idx_pos]
    ts_ser = rows["ts"] if full_keep else rows["ts"].iloc[idx_pos]
    av = pd.to_numeric(av_ser, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    ts = pd.to_numeric(ts_ser, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    max_close_ms = int(bar_close_ms[-1])
    t_ok = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close_ms))
    if not np.any(t_ok):
        return s_n, l_n, s_zn, l_zn, s_u, l_u, s_zu, l_zu

    idx_pos = idx_pos[t_ok]
    key_u = key_u[t_ok]
    av = av[t_ok].astype(np.int64)
    ts = ts[t_ok].astype(np.int64)
    del t_ok

    pos = np.searchsorted(bar_close_ms, av, side="left")
    in_rng = pos < len(bar_close_ms)
    pos_c = np.minimum(pos, len(bar_close_ms) - 1)
    cid_av = (av - shift_ms - 1) // BLOCK_MS + 1
    cid_bar = (bar_close_ms[pos_c] - shift_ms - 1) // BLOCK_MS + 1
    b_idx = cid_av - cid0
    aligned = in_rng & (cid_av == cid_bar) & (b_idx >= 0) & (b_idx < n_blk)
    aligned = aligned & block_has_close[np.clip(b_idx, 0, n_blk - 1)]
    if not np.any(aligned):
        return s_n, l_n, s_zn, l_zn, s_u, l_u, s_zu, l_zu

    idx_pos = idx_pos[aligned]
    key_u = key_u[aligned]
    av = av[aligned]
    ts = ts[aligned]
    b_idx = b_idx[aligned].astype(np.int64)
    del pos, in_rng, pos_c, cid_av, cid_bar, aligned

    full_slice = len(idx_pos) == n_rows
    sc_ser = rows["short_count"] if full_slice else rows["short_count"].iloc[idx_pos]
    lc_ser = rows["long_count"] if full_slice else rows["long_count"].iloc[idx_pos]
    sc_val, sc_bad = _pre_null_parse(sc_ser, allow_neg=False)
    lc_val, lc_bad = _pre_null_parse(lc_ser, allow_neg=False)
    bad_cnt = sc_bad | lc_bad
    if np.any(bad_cnt):
        c_bc = (key_u[bad_cnt].astype(np.int64) >> 3) * n_blk + b_idx[bad_cnt]
        corrupt_cnt = np.bincount(c_bc, minlength=6 * n_blk).reshape(shape)
    else:
        corrupt_cnt = np.zeros(shape, dtype=np.int64)
    del sc_bad, lc_bad, bad_cnt

    corrupt_usd = None
    su_val = None
    lu_val = None
    if need_usd:
        su_ser = rows["short_liquidation"] if full_slice else rows["short_liquidation"].iloc[idx_pos]
        lu_ser = rows["long_liquidation"] if full_slice else rows["long_liquidation"].iloc[idx_pos]
        su_val, su_bad = _pre_null_parse(su_ser, allow_neg=True)
        lu_val, lu_bad = _pre_null_parse(lu_ser, allow_neg=True)
        bad_usd = su_bad | lu_bad
        if np.any(bad_usd):
            c_bu = (key_u[bad_usd].astype(np.int64) >> 3) * n_blk + b_idx[bad_usd]
            corrupt_usd = np.bincount(c_bu, minlength=6 * n_blk).reshape(shape)
        else:
            corrupt_usd = np.zeros(shape, dtype=np.int64)
        del su_bad, lu_bad, bad_usd
    del idx_pos

    if len(av) > 1:
        mono = (
            (key_u[:-1] < key_u[1:])
            | ((key_u[:-1] == key_u[1:]) & (av[:-1] < av[1:]))
            | ((key_u[:-1] == key_u[1:]) & (av[:-1] == av[1:]) & (ts[:-1] <= ts[1:]))
        )
        is_mono = bool(np.all(mono))
        del mono
        if is_mono:
            is_last = np.ones(len(av), dtype=bool)
            is_last[:-1] = (key_u[:-1] != key_u[1:]) | (av[:-1] != av[1:])
            if not np.all(is_last):
                key_u, av, b_idx = key_u[is_last], av[is_last], b_idx[is_last]
                sc_val, lc_val = sc_val[is_last], lc_val[is_last]
                if need_usd:
                    su_val, lu_val = su_val[is_last], lu_val[is_last]
        elif not need_usd:
            av_lt = av[:-1] < av[1:]
            av_eq = av[:-1] == av[1:]
            if np.all(av_lt | (av_eq & (key_u[:-1] < key_u[1:]))):
                pass
            elif np.all(av_lt | (av_eq & (ts[:-1] <= ts[1:]))) and int(av[-1]) < (1 << 56):
                del av_lt, av_eq
                ka = (av << 6) | key_u.astype(np.int64)
                order = np.argsort(ka, kind="stable")
                del ka
                key_u, av, b_idx = key_u[order], av[order], b_idx[order]
                sc_val, lc_val = sc_val[order], lc_val[order]
                del order
                is_last = np.ones(len(av), dtype=bool)
                is_last[:-1] = (av[:-1] != av[1:]) | (key_u[:-1] != key_u[1:])
                if not np.all(is_last):
                    key_u, av, b_idx = key_u[is_last], av[is_last], b_idx[is_last]
                    sc_val, lc_val = sc_val[is_last], lc_val[is_last]
            else:
                del av_lt, av_eq
                order = np.lexsort((ts, av, key_u))
                key_u, av, b_idx = key_u[order], av[order], b_idx[order]
                sc_val, lc_val = sc_val[order], lc_val[order]
                del order
                is_last = np.ones(len(av), dtype=bool)
                is_last[:-1] = (key_u[:-1] != key_u[1:]) | (av[:-1] != av[1:])
                if not np.all(is_last):
                    key_u, av, b_idx = key_u[is_last], av[is_last], b_idx[is_last]
                    sc_val, lc_val = sc_val[is_last], lc_val[is_last]
        else:
            order = np.lexsort((ts, av, key_u))
            key_u, av, b_idx = key_u[order], av[order], b_idx[order]
            sc_val, lc_val = sc_val[order], lc_val[order]
            su_val, lu_val = su_val[order], lu_val[order]
            del order
            is_last = np.ones(len(av), dtype=bool)
            is_last[:-1] = (key_u[:-1] != key_u[1:]) | (av[:-1] != av[1:])
            if not np.all(is_last):
                key_u, av, b_idx = key_u[is_last], av[is_last], b_idx[is_last]
                sc_val, lc_val = sc_val[is_last], lc_val[is_last]
                su_val, lu_val = su_val[is_last], lu_val[is_last]
    del ts

    cell = (key_u.astype(np.int64) >> 3) * n_blk + b_idx
    z_row = Z_BUCKET[(key_u & 7) - 1]
    min_in_blk = np.clip((av - block_start_ms[b_idx] - 1) // 60_000, 0, 1023)
    if n_blk <= 50_000:
        seen = np.zeros((6 * n_blk, 1024), dtype=bool)
        seen[cell, min_in_blk] = True
        min_cnt = seen.sum(axis=1, dtype=np.int64).reshape(shape)
        del seen
    else:
        packed = (cell << 10) | min_in_blk
        uniq_pack = np.unique(packed)
        min_cnt = np.bincount(uniq_pack >> 10, minlength=6 * n_blk).reshape(shape)
        del packed, uniq_pack

    raw_start = BASE_RAW_START_MS + shift_ms
    valid_time = block_close_ms >= raw_start
    byb_straddle = (block_start_ms < BYBIT_RESET_MS) & (BYBIT_RESET_MS < block_close_ms)

    def _agg(w):
        return np.bincount(cell, weights=w, minlength=6 * n_blk).reshape(shape)

    cnt_ok = (min_cnt >= 240) & (corrupt_cnt == 0) & valid_time[None, None, :]
    cnt_ok[:, 1, byb_straddle] = False
    sn_a, ln_a, szn_a, lzn_a = _agg(sc_val), _agg(lc_val), _agg(z_row * sc_val), _agg(z_row * lc_val)
    s_n[cnt_ok], l_n[cnt_ok], s_zn[cnt_ok], l_zn[cnt_ok] = sn_a[cnt_ok], ln_a[cnt_ok], szn_a[cnt_ok], lzn_a[cnt_ok]

    if need_usd:
        usd_ok = (min_cnt >= 240) & (corrupt_usd == 0) & valid_time[None, None, :]
        usd_ok[:, 1, byb_straddle] = False
        su_a, lu_a, szu_a, lzu_a = _agg(su_val), _agg(lu_val), _agg(z_row * su_val), _agg(z_row * lu_val)
        s_u[usd_ok], l_u[usd_ok], s_zu[usd_ok], l_zu[usd_ok] = su_a[usd_ok], lu_a[usd_ok], szu_a[usd_ok], lzu_a[usd_ok]

    return s_n, l_n, s_zn, l_zn, s_u, l_u, s_zu, l_zu


def _ingest_metrics_global_ls(ctx, close_df, h_idx_bar, n_h, cid_bars, block_close_ms, block_has_close, cid0, n_blk, shift_ms):
    out = np.full((2, n_blk), np.nan, dtype=np.float64)
    x_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    raw_start = BASE_RAW_START_MS + shift_ms
    df = ctx.metric("global_account_ls_ratio")
    if df is None or len(df) == 0:
        return out, x_1h
    if df.index.has_duplicates:
        df = df.loc[~df.index.duplicated(keep="last")]
    df_al = df.reindex(close_df.index)
    b_bar = (cid_bars - cid0).astype(np.int64)
    in_blk = (b_bar >= 0) & (b_bar < n_blk)
    in_blk = in_blk & block_has_close[np.clip(b_bar, 0, n_blk - 1)]
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in df_al.columns:
            continue
        ser = df_al[sym]
        non_null = ser.notna().to_numpy(dtype=bool)
        num = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        bad = non_null & ((~np.isfinite(num)) | (num <= 0.0) | (num > 1000.0))
        corrupt_b = np.bincount(b_bar[in_blk & bad], minlength=n_blk)
        good = in_blk & non_null & (~bad)
        if not np.any(good):
            continue
        xg = np.clip(-np.log(num[good]), -6.0, 6.0)
        x_1h[s_i, h_idx_bar[good]] = xg
        bg = b_bar[good]
        sum_b = np.bincount(bg, weights=xg, minlength=n_blk)
        cnt_b = np.bincount(bg, minlength=n_blk)
        ok = (cnt_b >= 2) & (corrupt_b == 0) & (block_close_ms >= raw_start)
        out[s_i, ok] = sum_b[ok] / cnt_b[ok].astype(np.float64)
    return out, x_1h


def _select_homog_quorum(cand_list, m_dict, eval_c, w0, min_v, need_coin, min_req):
    best_q = None
    best_mask = None
    best_cnt = -1
    k_max = len(cand_list)
    for sz in range(k_max, min_v - 1, -1):
        combos = []
        if sz == 3 and k_max == 3:
            combos = [(cand_list[0], cand_list[1], cand_list[2])]
        elif sz == 2:
            for i in range(k_max):
                for j in range(i + 1, k_max):
                    combos.append((cand_list[i], cand_list[j]))
        elif sz == 1:
            for i in range(k_max):
                combos.append((cand_list[i],))
        for q in combos:
            if need_coin and not any(v in COIN_VENUES for v in q):
                continue
            if not all(np.isfinite(m_dict[v][-1]) for v in q):
                continue
            cm = np.ones(eval_c - w0 + 1, dtype=bool)
            for v in q:
                cm = cm & np.isfinite(m_dict[v])
            cnt = int(np.sum(cm))
            if cnt >= min_req and cnt > best_cnt:
                best_cnt = cnt
                best_q = q
                best_mask = cm
        if best_q is not None:
            return best_q, best_mask
    return None, None


def target_weights(ctx, params):
    raw_prof = (params or {}).get("profile")
    prof = "p01" if raw_prof is None else str(raw_prof)
    if prof not in PROFILES:
        raise ValueError(f"Unknown profile: {prof}")
    cfg = PROFILES[prof]

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        idx_empty = close_df.index if close_df is not None else pd.Index([])
        return pd.DataFrame(index=idx_empty, columns=SYMBOLS, dtype=np.float64)
    n_bars = len(close_df)
    w_out = np.zeros((n_bars, 2), dtype=np.float64)

    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    if "BTCUSDT" in close_df.columns:
        px_btc_bar = pd.to_numeric(close_df["BTCUSDT"], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    else:
        px_btc_bar = np.full(n_bars, np.nan, dtype=np.float64)
    if "ETHUSDT" in close_df.columns:
        px_eth_bar = pd.to_numeric(close_df["ETHUSDT"], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    else:
        px_eth_bar = np.full(n_bars, np.nan, dtype=np.float64)
    px_btc_bar = np.where(np.isfinite(px_btc_bar) & (px_btc_bar > 0.0), px_btc_bar, np.nan)
    px_eth_bar = np.where(np.isfinite(px_eth_bar) & (px_eth_bar > 0.0), px_eth_bar, np.nan)

    h0 = int(bar_close_ms[0])
    n_h = int((int(bar_close_ms[-1]) - h0) // BAR_MS) + 1
    h_idx_bar = ((bar_close_ms - h0) // BAR_MS).astype(np.int64)
    px_btc_h = np.full(n_h, np.nan, dtype=np.float64)
    px_eth_h = np.full(n_h, np.nan, dtype=np.float64)
    px_btc_h[h_idx_bar] = px_btc_bar
    px_eth_h[h_idx_bar] = px_eth_bar

    r_btc_1h = np.full(n_h, np.nan, dtype=np.float64)
    r_eth_1h = np.full(n_h, np.nan, dtype=np.float64)
    if n_h > 1:
        rb = np.log(px_btc_h[1:] / px_btc_h[:-1])
        re = np.log(px_eth_h[1:] / px_eth_h[:-1])
        r_btc_1h[1:] = np.where(np.isfinite(rb) & (np.abs(rb) <= 1.0), rb, np.nan)
        r_eth_1h[1:] = np.where(np.isfinite(re) & (np.abs(re) <= 1.0), re, np.nan)

    vb60, ve60, c60 = _rolling_stats_1h(r_btc_1h, r_eth_1h, 1440, 720)
    beta_1h = np.full(n_h, np.nan, dtype=np.float64)
    b_ok = np.isfinite(vb60) & (vb60 > 1e-12) & np.isfinite(c60) & (c60 > 0.0)
    beta_1h[b_ok] = np.clip(c60[b_ok] / vb60[b_ok], 0.50, 2.00)
    v5 = _rolling_stats_1h(r_btc_1h, r_eth_1h, 120, 60)
    v20 = _rolling_stats_1h(r_btc_1h, r_eth_1h, 480, 240)

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    cid_bars = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    cid0 = int(cid_bars[0])
    n_blk = int(cid_bars[-1]) - cid0 + 1
    block_close_ms = (np.arange(n_blk, dtype=np.int64) + cid0) * BLOCK_MS + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    is_blk_close_bar = ((bar_close_ms - shift_ms) % BLOCK_MS) == 0
    block_has_close = np.zeros(n_blk, dtype=bool)
    bar_to_blk = np.full(n_bars, -1, dtype=np.int64)
    for bi_bar in np.flatnonzero(is_blk_close_bar):
        b_i = int(cid_bars[bi_bar] - cid0)
        if 0 <= b_i < n_blk:
            block_has_close[b_i] = True
            bar_to_blk[bi_bar] = b_i

    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    log10_px_blk = np.full((2, n_blk), np.nan, dtype=np.float64)
    r_sp_8h = np.full(n_blk, np.nan, dtype=np.float64)
    p_sp = np.full(n_blk, np.nan, dtype=np.float64)
    prev_p = 0.0
    last_px_b = -1
    last_px_hc = -1
    last_beta = np.nan
    for b in range(n_blk):
        if not block_has_close[b]:
            continue
        hs = int((block_start_ms[b] - h0) // BAR_MS)
        hc = int((block_close_ms[b] - h0) // BAR_MS)
        if not (0 <= hc < n_h):
            continue
        if np.isfinite(px_btc_h[hc]):
            log10_px_blk[0, b] = math.log10(float(px_btc_h[hc]))
        if np.isfinite(px_eth_h[hc]):
            log10_px_blk[1, b] = math.log10(float(px_eth_h[hc]))
        if 0 <= hs < n_h and block_close_ms[b] >= raw_start_ms:
            if (
                np.isfinite(px_btc_h[hs]) and np.isfinite(px_btc_h[hc])
                and np.isfinite(px_eth_h[hs]) and np.isfinite(px_eth_h[hc])
                and np.isfinite(beta_1h[hs])
            ):
                rb8 = math.log(float(px_btc_h[hc] / px_btc_h[hs]))
                re8 = math.log(float(px_eth_h[hc] / px_eth_h[hs]))
                if abs(rb8) <= 1.0 and abs(re8) <= 1.0:
                    bp = float(beta_1h[hs])
                    r_sp_8h[b] = (re8 - bp * rb8) / (1.0 + bp)
        if np.isfinite(px_btc_h[hc]) and np.isfinite(px_eth_h[hc]):
            if last_px_b == -1:
                if np.isfinite(beta_1h[hc]):
                    p_sp[b] = 0.0
                    prev_p = 0.0
                    last_px_b = b
                    last_px_hc = hc
                    last_beta = float(beta_1h[hc])
            else:
                gap = b - last_px_b
                d_btc = math.log(float(px_btc_h[hc] / px_btc_h[last_px_hc]))
                d_eth = math.log(float(px_eth_h[hc] / px_eth_h[last_px_hc]))
                if abs(d_btc) <= 1.0 * gap and abs(d_eth) <= 1.0 * gap:
                    d_sp = (d_eth - last_beta * d_btc) / (1.0 + last_beta)
                    prev_p = prev_p + d_sp
                    p_sp[b] = prev_p
                    last_px_b = b
                    last_px_hc = hc
                    if np.isfinite(beta_1h[hc]):
                        last_beta = float(beta_1h[hc])

    sig_mode = cfg["sig"]
    need_hb = sig_mode in (
        "count_geom", "whale_only_cnt", "retail_only_cnt", "usd_tier",
        "lambda_cnt", "price_adj_cnt", "count_geom_lcnt_orth", "count_geom_r_sp_orth",
    )
    need_usd = sig_mode == "usd_tier"
    need_lcnt = sig_mode == "count_geom_lcnt_orth"
    if need_hb:
        s_n, l_n, s_zn, l_zn, s_u, l_u, s_zu, l_zu = _ingest_hb_liq(
            ctx, bar_close_ms, block_start_ms, block_close_ms, block_has_close, cid0, n_blk, shift_ms, need_usd
        )
    if sig_mode == "metrics_5m_global_ls":
        m5_arr, m5_x1h = _ingest_metrics_global_ls(
            ctx, close_df, h_idx_bar, n_h, cid_bars, block_close_ms, block_has_close, cid0, n_blk, shift_ms
        )

    pool = cfg["pool"]
    if pool == "core3":
        v_list, min_v, need_coin = CORE3, 2, True
    elif pool == "coin2_only":
        v_list, min_v, need_coin = COIN_VENUES, 1, True
    elif pool == "solo_binance":
        v_list, min_v, need_coin = ("binance_perp_stable",), 1, False
    elif pool == "solo_bybit":
        v_list, min_v, need_coin = ("bybit_perp_coin",), 1, True
    elif pool == "solo_okx":
        v_list, min_v, need_coin = ("okx_perp_coin",), 1, True
    elif pool == "no_bybit":
        v_list, min_v, need_coin = ("binance_perp_stable", "okx_perp_coin"), 2, True
    else:
        v_list, min_v, need_coin = (), 0, False

    h_init = int(cfg["h_init"])
    delay_blocks = int(cfg["delay"])
    n_exit = int(cfg["n_exit"])
    min_exit_cnt = int(math.ceil(0.75 * n_exit))
    exit_mode = cfg["exit"]
    use_rearm = bool(cfg["rearm"])
    sign_mult = float(cfg["sign"])
    max_hold_ms = (5 + delay_blocks) * BLOCK_MS
    z_floor = 0.08 / math.sqrt(float(h_init) / 6.0)

    def _eval_signal(eval_c):
        w0 = eval_c - 269
        we0 = w0 - 3 * h_init
        if eval_c < 0 or eval_c >= n_blk or we0 < 0:
            return False, False, np.nan

        if sig_mode == "donchian_psp":
            if eval_c < 30 or not np.isfinite(p_sp[eval_c]):
                return False, False, np.nan
            win_e = p_sp[eval_c - 30 : eval_c]
            fin_e = win_e[np.isfinite(win_e)]
            if len(fin_e) < 23:
                return False, False, np.nan
            hi_e, lo_e = float(np.max(fin_e)), float(np.min(fin_e))
            if hi_e - lo_e <= 1e-12:
                return True, True, 0.0
            if p_sp[eval_c] > hi_e:
                return True, False, 2.0
            if p_sp[eval_c] < lo_e:
                return True, False, -2.0
            return True, False, 0.0

        if sig_mode == "r_sp_8h":
            sl_ext = r_sp_8h[we0 : eval_c + 1]
            sl_90 = r_sp_8h[w0 : eval_c + 1]
            fin_90 = np.isfinite(sl_90)
            if (not np.isfinite(sl_90[-1])) or int(np.sum(fin_90)) < 135:
                return False, False, np.nan
            vals = sl_90[fin_90]
            sd = float(np.std(vals, ddof=1))
            sc = max(1.4826 * float(np.median(np.abs(vals))), 0.5 * sd)
            if sd <= 1e-9 or sc <= 1e-12:
                return True, True, np.nan
            phi = np.tanh(sl_ext / (2.0 * sc))
            m_ext = _ema_clip_free(phi, h_init)
            m_90 = np.where(block_close_ms[w0 : eval_c + 1] >= mean_start_ms, m_ext[3 * h_init :], np.nan)
            mf = m_90[np.isfinite(m_90)]
            if (not np.isfinite(m_90[-1])) or len(mf) < 135:
                return False, False, np.nan
            if float(np.std(mf, ddof=1)) <= 1e-6:
                return True, True, np.nan
            rms = math.sqrt(float(np.mean(mf * mf)))
            return True, False, float(sign_mult * m_90[-1] / max(rms, z_floor))

        if sig_mode == "metrics_5m_global_ls":
            for s_i in (0, 1):
                sl_90 = m5_arr[s_i, w0 : eval_c + 1]
                if (not np.isfinite(sl_90[-1])) or int(np.sum(np.isfinite(sl_90))) < 135:
                    return False, False, np.nan
            phis = []
            hc_ev = int((block_close_ms[eval_c] - h0) // BAR_MS)
            for s_i in (0, 1):
                sl_ext = m5_arr[s_i, we0 : eval_c + 1]
                sl_90 = m5_arr[s_i, w0 : eval_c + 1]
                if 0 <= hc_ev < n_h:
                    seg_32 = m5_x1h[s_i, max(0, hc_ev - 31) : hc_ev + 1]
                    fin_32 = seg_32[np.isfinite(seg_32)]
                    if len(fin_32) >= 4 and len(np.unique(np.round(fin_32, 10))) < 3:
                        return True, True, np.nan
                vals = sl_90[np.isfinite(sl_90)]
                med = float(np.median(vals))
                sd = float(np.std(vals, ddof=1))
                sc = max(1.4826 * float(np.median(np.abs(vals - med))), 0.5 * sd)
                tr4 = vals[-4:]
                if sd <= 1e-9 or sc <= 1e-12 or (len(tr4) >= 2 and float(np.ptp(tr4)) <= 1e-12):
                    return True, True, np.nan
                phis.append(np.tanh((sl_ext - med) / (2.0 * sc)))
            d_ext = 0.5 * (phis[1] - phis[0])
            m_ext = _ema_clip_free(d_ext, h_init)
            m_90 = np.where(block_close_ms[w0 : eval_c + 1] >= mean_start_ms, m_ext[3 * h_init :], np.nan)
            mf = m_90[np.isfinite(m_90)]
            if (not np.isfinite(m_90[-1])) or len(mf) < 135:
                return False, False, np.nan
            if float(np.std(mf, ddof=1)) <= 1e-6:
                return True, True, np.nan
            rms = math.sqrt(float(np.mean(mf * mf)))
            return True, False, float(sign_mult * m_90[-1] / max(rms, z_floor))

        byb_post = bool(block_close_ms[eval_c] > BYBIT_RESET_MS)
        eff_min_req = 90 if (pool == "solo_bybit" and byb_post and block_start_ms[w0] < BYBIT_RESET_MS) else 135
        wd_cand, live_cand = [], []
        wd_m_map, live_m_map, live_lc_map = {}, {}, {}

        for v in v_list:
            vc = VENUE_TO_CODE[v]
            if v == "bybit_perp_coin" and byb_post and pool in ("core3", "coin2_only") and (block_start_ms[we0] < BYBIT_RESET_MS):
                continue
            sym_phis = []
            sym_lc_phis = []
            v_has_data = True
            v_is_live = True
            for s_i in (0, 1):
                if need_usd:
                    sa = s_u[s_i, vc, we0 : eval_c + 1].copy()
                    la = l_u[s_i, vc, we0 : eval_c + 1].copy()
                    sza = s_zu[s_i, vc, we0 : eval_c + 1].copy()
                    lza = l_zu[s_i, vc, we0 : eval_c + 1].copy()
                else:
                    sa = s_n[s_i, vc, we0 : eval_c + 1].copy()
                    la = l_n[s_i, vc, we0 : eval_c + 1].copy()
                    sza = s_zn[s_i, vc, we0 : eval_c + 1].copy()
                    lza = l_zn[s_i, vc, we0 : eval_c + 1].copy()
                if v == "bybit_perp_coin" and byb_post:
                    pre = block_start_ms[we0 : eval_c + 1] < BYBIT_RESET_MS
                    sa[pre] = np.nan
                    la[pre] = np.nan
                    sza[pre] = np.nan
                    lza[pre] = np.nan
                sza_raw = sza.copy()
                lza_raw = lza.copy()
                if sig_mode == "price_adj_cnt":
                    lp = log10_px_blk[s_i, we0 : eval_c + 1]
                    lp_bad = ~np.isfinite(lp)
                    sa[lp_bad] = np.nan
                    la[lp_bad] = np.nan
                    sza[lp_bad] = np.nan
                    lza[lp_bad] = np.nan
                    sza_raw[lp_bad] = np.nan
                    lza_raw[lp_bad] = np.nan
                    sza = np.where(~lp_bad, sza - lp * sa, np.nan)
                    lza = np.where(~lp_bad, lza - lp * la, np.nan)

                ta = sa + la
                fin_ext = np.isfinite(ta)
                fin_90 = fin_ext[3 * h_init :]
                if (not fin_90[-1]) or int(np.sum(fin_90)) < eff_min_req:
                    v_has_data = False
                    break
                ta_90 = ta[3 * h_init :]
                pos_90 = fin_90 & (ta_90 > 0.0)
                if int(np.sum(pos_90)) < 20:
                    v_is_live = False
                    sym_phis.append(np.where(fin_ext, 0.0, np.nan))
                    if need_lcnt:
                        sym_lc_phis.append(np.where(fin_ext, 0.0, np.nan))
                    continue

                t_pos = ta_90[pos_90]
                t_med = float(np.median(t_pos))
                if sig_mode == "lambda_cnt":
                    a_ext = np.where(fin_ext, np.log1p(sa / t_med) - np.log1p(la / t_med), np.nan)
                else:
                    cap_t = 5.0 * t_med
                    sw = np.minimum(1.0, cap_t / t_pos)
                    sza_90 = sza[3 * h_init :][pos_90]
                    lza_90 = lza[3 * h_init :][pos_90]
                    mu0 = float(np.sum((sza_90 + lza_90) * sw) / np.sum(t_pos * sw))
                    p0 = 0.50 * t_med
                    gs = np.where(fin_ext, (sza + p0 * mu0) / (sa + p0), np.nan)
                    gl = np.where(fin_ext, (lza + p0 * mu0) / (la + p0), np.nan)
                    if sig_mode == "whale_only_cnt":
                        a_ext = np.maximum(gs - mu0, 0.0) - np.maximum(gl - mu0, 0.0)
                    elif sig_mode == "retail_only_cnt":
                        a_ext = np.maximum(mu0 - gl, 0.0) - np.maximum(mu0 - gs, 0.0)
                    else:
                        a_ext = gs - gl

                a_90 = a_ext[3 * h_init :]
                vals = a_90[fin_90]
                sd = float(np.std(vals, ddof=1))
                sc = max(1.4826 * float(np.median(np.abs(vals))), 0.5 * sd)
                sa_90 = sa[3 * h_init :]
                la_90 = la[3 * h_init :]
                sza_90_r = sza_raw[3 * h_init :]
                lza_90_r = lza_raw[3 * h_init :]
                idx_f = np.flatnonzero(fin_90)
                stuck_nz = False
                if len(idx_f) >= 6:
                    t6 = idx_f[-6:]
                    min_thr = 1000.0 if need_usd else 5.0
                    if (
                        float(np.min(ta_90[t6])) >= min_thr
                        and float(np.ptp(sa_90[t6])) <= 1e-12
                        and float(np.ptp(la_90[t6])) <= 1e-12
                        and float(np.ptp(sza_90_r[t6])) <= 1e-12
                        and float(np.ptp(lza_90_r[t6])) <= 1e-12
                    ):
                        stuck_nz = True
                if (not stuck_nz) and len(idx_f) >= 9:
                    t9 = idx_f[-9:]
                    if float(np.ptp(a_90[t9])) <= 1e-12 and float(np.max(np.abs(a_90[t9]))) > 1e-12:
                        stuck_nz = True

                if sd <= 1e-9 or sc <= 1e-12 or stuck_nz:
                    v_is_live = False
                    sym_phis.append(np.where(fin_ext, 0.0, np.nan))
                    if need_lcnt:
                        sym_lc_phis.append(np.where(fin_ext, 0.0, np.nan))
                else:
                    sym_phis.append(np.tanh(a_ext / (2.0 * sc)))
                    if need_lcnt:
                        lc_ext = np.where(fin_ext, np.log1p(sa / t_med) - np.log1p(la / t_med), np.nan)
                        vals_lc = lc_ext[3 * h_init :][fin_90]
                        sd_lc = float(np.std(vals_lc, ddof=1))
                        sc_lc = max(1.4826 * float(np.median(np.abs(vals_lc))), 0.5 * sd_lc)
                        if sd_lc <= 1e-9 or sc_lc <= 1e-12:
                            v_is_live = False
                            sym_lc_phis.append(np.where(fin_ext, 0.0, np.nan))
                        else:
                            sym_lc_phis.append(np.tanh(lc_ext / (2.0 * sc_lc)))

            if not v_has_data:
                continue
            d_ext = 0.5 * (sym_phis[1] - sym_phis[0])
            m_ext = _ema_clip_free(d_ext, h_init)
            m_90 = np.where(block_close_ms[w0 : eval_c + 1] >= mean_start_ms, m_ext[3 * h_init :], np.nan)
            wd_cand.append(v)
            wd_m_map[v] = m_90
            if v_is_live:
                live_cand.append(v)
                live_m_map[v] = m_90
                if need_lcnt:
                    dlc_ext = 0.5 * (sym_lc_phis[1] - sym_lc_phis[0])
                    mlc_ext = _ema_clip_free(dlc_ext, h_init)
                    live_lc_map[v] = np.where(block_close_ms[w0 : eval_c + 1] >= mean_start_ms, mlc_ext[3 * h_init :], np.nan)

        wd_q, _ = _select_homog_quorum(wd_cand, wd_m_map, eval_c, w0, min_v, need_coin, eff_min_req)
        if wd_q is None:
            return False, False, np.nan
        lv_q, cm = _select_homog_quorum(live_cand, live_m_map, eval_c, w0, min_v, need_coin, eff_min_req)
        if lv_q is None:
            return True, True, np.nan

        d_raw = sign_mult * (sum(live_m_map[v] for v in lv_q) / float(len(lv_q)))

        if need_lcnt:
            lc_raw = sum(live_lc_map[v] for v in lv_q) / float(len(lv_q))
            jm = cm & np.isfinite(lc_raw)
            if (not np.isfinite(lc_raw[-1])) or int(np.sum(jm)) < eff_min_req:
                return False, False, np.nan
            x_o, y_o = lc_raw[jm], d_raw[jm]
            xm, ym = float(np.mean(x_o)), float(np.mean(y_o))
            vr = float(np.sum((x_o - xm) ** 2))
            if vr <= 1e-12:
                return True, True, np.nan
            b_o = float(np.sum((x_o - xm) * (y_o - ym))) / vr
            d_raw = d_raw - b_o * lc_raw
            cm = jm
        elif sig_mode == "count_geom_r_sp_orth":
            r_ext = r_sp_8h[we0 : eval_c + 1]
            r_90 = r_sp_8h[w0 : eval_c + 1]
            fin_r90 = np.isfinite(r_90)
            if (not np.isfinite(r_90[-1])) or int(np.sum(fin_r90)) < eff_min_req:
                return False, False, np.nan
            vr_vals = r_90[fin_r90]
            sd_r = float(np.std(vr_vals, ddof=1))
            sc_r = max(1.4826 * float(np.median(np.abs(vr_vals))), 0.5 * sd_r)
            if sd_r <= 1e-9 or sc_r <= 1e-12:
                return True, True, np.nan
            mr_ext = _ema_clip_free(np.tanh(r_ext / (2.0 * sc_r)), h_init)
            mr_90 = np.where(block_close_ms[w0 : eval_c + 1] >= mean_start_ms, mr_ext[3 * h_init :], np.nan)
            jm = cm & np.isfinite(mr_90)
            if (not np.isfinite(mr_90[-1])) or int(np.sum(jm)) < eff_min_req:
                return False, False, np.nan
            x_o, y_o = mr_90[jm], d_raw[jm]
            xm, ym = float(np.mean(x_o)), float(np.mean(y_o))
            vr = float(np.sum((x_o - xm) ** 2))
            if vr <= 1e-12:
                return True, True, np.nan
            b_o = float(np.sum((x_o - xm) * (y_o - ym))) / vr
            d_raw = d_raw - b_o * mr_90
            cm = jm

        dfin = d_raw[cm]
        if float(np.std(dfin, ddof=1)) <= 1e-6:
            return True, True, np.nan
        rms = math.sqrt(float(np.mean(dfin * dfin)))
        return True, False, float(d_raw[-1] / max(rms, z_floor))

    dir_state = 0
    locked_g = 0.0
    locked_beta = np.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None
    rearm_long = True
    rearm_short = True
    stop_long_bi = -1
    stop_short_bi = -1

    def _reset_all(reset_ts=True):
        nonlocal dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma
        nonlocal last_valid_dec_ts, rearm_long, rearm_short, stop_long_bi, stop_short_bi
        dir_state = 0
        locked_g = 0.0
        locked_beta = np.nan
        locked_u_eth = 0.0
        locked_u_btc = 0.0
        locked_sigma = np.nan
        if reset_ts:
            last_valid_dec_ts = None
        rearm_long = True
        rearm_short = True
        stop_long_bi = -1
        stop_short_bi = -1

    def _open_pos(new_d, hb, ue, ub, sn):
        nonlocal dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma
        dir_state = new_d
        locked_beta = hb
        locked_u_eth = ue
        locked_u_btc = ub
        eff_e = max(sn, 0.14)
        locked_g = min(0.50, 0.07 / eff_e)
        locked_sigma = eff_e

    is_osc = exit_mode in ("osc_025", "osc_000")

    for bar_i in range(n_bars):
        b_close = int(bar_close_ms[bar_i])
        hi = int(h_idx_bar[bar_i])
        if not (np.isfinite(px_btc_bar[bar_i]) and np.isfinite(px_eth_bar[bar_i])):
            _reset_all(reset_ts=True)
            continue

        flushed_outage = False
        if dir_state != 0:
            if last_valid_dec_ts is None or (b_close - last_valid_dec_ts) > max_hold_ms:
                _reset_all(reset_ts=True)
                flushed_outage = True

        fresh_action = False
        bi = int(bar_to_blk[bar_i])
        if bi >= 0 and b_close >= active_start_ms and (not flushed_outage):
            p_flat = False
            h_lo = max(0, hi - 23)
            for p_arr in (px_btc_h, px_eth_h):
                seg = p_arr[h_lo : hi + 1]
                fin = seg[np.isfinite(seg)]
                if (hi >= 23 and len(fin) < 2) or (
                    len(fin) >= 2 and (float(np.median(fin)) <= 1e-30 or float(np.ptp(fin)) <= 1e-12 * float(np.median(fin)))
                ):
                    p_flat = True
                    break
            if p_flat:
                _reset_all(reset_ts=True)
                fresh_action = True
            else:
                eval_c = bi - delay_blocks
                liq_valid, liq_flat, z_val = _eval_signal(eval_c)

                exit_ch_ok = False
                lo_exit = np.nan
                hi_exit = np.nan
                sp_flat = False
                p_cur = p_sp[eval_c] if 0 <= eval_c < n_blk else np.nan
                if (not is_osc) and eval_c >= n_exit and np.isfinite(p_cur):
                    wx = p_sp[eval_c - n_exit : eval_c]
                    fx = wx[np.isfinite(wx)]
                    if len(fx) >= min_exit_cnt:
                        exit_ch_ok = True
                        lo_exit = float(np.min(fx))
                        hi_exit = float(np.max(fx))
                        sp_flat = (hi_exit - lo_exit) <= 1e-12

                dec_valid = liq_valid if is_osc else (liq_valid and exit_ch_ok and np.isfinite(p_cur))

                hat_beta = float(beta_1h[hi])
                u_eth_new = 1.0 / (1.0 + hat_beta) if np.isfinite(hat_beta) else np.nan
                u_btc_new = -hat_beta / (1.0 + hat_beta) if np.isfinite(hat_beta) else np.nan
                sig_new = _sigma_eff_at(hi, u_eth_new, u_btc_new, v5, v20) if np.isfinite(hat_beta) else np.nan
                size_ok = np.isfinite(hat_beta) and np.isfinite(sig_new)

                if sp_flat or (liq_valid and liq_flat):
                    _reset_all(reset_ts=True)
                    fresh_action = True
                else:
                    if dec_valid:
                        last_valid_dec_ts = b_close

                    if is_osc:
                        z_out = 0.25 if exit_mode == "osc_025" else 0.0
                        if liq_valid:
                            if dir_state == 1:
                                if z_val <= -1.00:
                                    if size_ok:
                                        _open_pos(-1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    else:
                                        _reset_all(reset_ts=False)
                                    fresh_action = True
                                elif z_val <= z_out:
                                    _reset_all(reset_ts=False)
                                    fresh_action = True
                            elif dir_state == -1:
                                if z_val >= 1.00:
                                    if size_ok:
                                        _open_pos(1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    else:
                                        _reset_all(reset_ts=False)
                                    fresh_action = True
                                elif z_val >= -z_out:
                                    _reset_all(reset_ts=False)
                                    fresh_action = True
                            else:
                                if size_ok and z_val >= 1.00:
                                    _open_pos(1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    fresh_action = True
                                elif size_ok and z_val <= -1.00:
                                    _open_pos(-1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    fresh_action = True
                    elif exit_mode == "donchian_30_15":
                        break_up = liq_valid and (z_val >= 1.0)
                        break_dn = liq_valid and (z_val <= -1.0)
                        if dir_state == 1:
                            if break_dn:
                                if size_ok:
                                    _open_pos(-1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                else:
                                    _reset_all(reset_ts=False)
                                fresh_action = True
                            elif exit_ch_ok and (p_cur < lo_exit):
                                _reset_all(reset_ts=False)
                                fresh_action = True
                        elif dir_state == -1:
                            if break_up:
                                if size_ok:
                                    _open_pos(1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                else:
                                    _reset_all(reset_ts=False)
                                fresh_action = True
                            elif exit_ch_ok and (p_cur > hi_exit):
                                _reset_all(reset_ts=False)
                                fresh_action = True
                        else:
                            if dec_valid and size_ok:
                                if break_up and (p_cur >= lo_exit):
                                    _open_pos(1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    fresh_action = True
                                elif break_dn and (p_cur <= hi_exit):
                                    _open_pos(-1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    fresh_action = True
                    else:
                        if dir_state != 0:
                            trail_stop = exit_ch_ok and ((dir_state == 1 and p_cur < lo_exit) or (dir_state == -1 and p_cur > hi_exit))
                            opp_trig = (exit_mode == "hybrid_opp_flat") and liq_valid and (
                                (dir_state == 1 and z_val <= -1.00) or (dir_state == -1 and z_val >= 1.00)
                            )
                            if opp_trig or trail_stop:
                                stopped_d = dir_state
                                dir_state = 0
                                locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0.0, np.nan, 0.0, 0.0, np.nan
                                if use_rearm:
                                    if trail_stop:
                                        if stopped_d == 1 and ((not liq_valid) or (z_val > 0.25)):
                                            rearm_long, stop_long_bi = False, bi
                                        elif stopped_d == -1 and ((not liq_valid) or (z_val < -0.25)):
                                            rearm_short, stop_short_bi = False, bi
                                    if opp_trig:
                                        if stopped_d == 1:
                                            rearm_short, stop_short_bi = False, -1
                                        elif stopped_d == -1:
                                            rearm_long, stop_long_bi = False, -1
                                fresh_action = True
                        else:
                            if use_rearm:
                                if (not rearm_long) and ((liq_valid and (z_val <= 0.25)) or (stop_long_bi >= 0 and (bi - stop_long_bi) >= h_init)):
                                    rearm_long, stop_long_bi = True, -1
                                if (not rearm_short) and ((liq_valid and (z_val >= -0.25)) or (stop_short_bi >= 0 and (bi - stop_short_bi) >= h_init)):
                                    rearm_short, stop_short_bi = True, -1
                            if dec_valid and size_ok:
                                if z_val >= 1.00 and p_cur >= lo_exit and rearm_long:
                                    _open_pos(1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    fresh_action = True
                                elif z_val <= -1.00 and p_cur <= hi_exit and rearm_short:
                                    _open_pos(-1, hat_beta, u_eth_new, u_btc_new, sig_new)
                                    fresh_action = True

                if dir_state != 0 and (not fresh_action) and size_ok and np.isfinite(locked_beta):
                    if abs(hat_beta - locked_beta) / locked_beta >= 0.25:
                        locked_beta, locked_u_eth, locked_u_btc = hat_beta, u_eth_new, u_btc_new
                        eff_n = max(sig_new, 0.14)
                        locked_g = min(locked_g, min(0.50, 0.07 / eff_n))
                        locked_sigma = max(locked_sigma, eff_n)
                        fresh_action = True

        if dir_state != 0:
            if last_valid_dec_ts is None or (b_close - last_valid_dec_ts) >= max_hold_ms:
                _reset_all(reset_ts=True)
                fresh_action = True

        if dir_state != 0 and (not fresh_action):
            s_held = _sigma_eff_at(hi, locked_u_eth, locked_u_btc, v5, v20)
            if np.isfinite(s_held):
                eff_now = max(s_held, 0.14)
                if eff_now >= 1.50 * locked_sigma:
                    locked_g = min(locked_g, min(0.50, 0.07 / eff_now), locked_g * (locked_sigma / eff_now))
                    locked_sigma = eff_now

        if dir_state != 0:
            wb = float(dir_state * locked_g * locked_u_btc)
            we = float(dir_state * locked_g * locked_u_eth)
            gross = abs(wb) + abs(we)
            if gross > 1.0:
                wb /= gross
                we /= gross
            if cfg["leg"] == "eth_only":
                wb = 0.0
            elif cfg["leg"] == "btc_only":
                we = 0.0
            w_out[bar_i, 0] = wb
            w_out[bar_i, 1] = we

    return pd.DataFrame(w_out, index=close_df.index, columns=SYMBOLS)
