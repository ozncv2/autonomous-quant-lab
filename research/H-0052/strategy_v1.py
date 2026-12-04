import math
import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_open_interest@binance_perp_stable",
    "hb_open_interest@binance_perp_coin",
    "hb_open_interest@bybit_perp_coin",
    "hb_open_interest@okx_perp_coin",
    "metrics_5m",
]

CORE4 = (
    "binance_perp_stable",
    "binance_perp_coin",
    "bybit_perp_coin",
    "okx_perp_coin",
)
COIN_SET = frozenset(("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin"))
BAR_MS = 3_600_000
BLOCK_MS = 43_200_000
WIN_15M_MS = 900_000
W_90 = 180
MIN_V_90 = 90
BASE_RAW_START_MS = 1702512000000
BASE_MEAN_START_MS = 1704067200000
BASE_ACTIVE_START_MS = 1712707200000
BASE_RV_RAW_START_MS = 1701475200000


def _mk(
    h=8,
    d=0,
    sh=6,
    src="hb_oi",
    ven=CORE4,
    mv=2,
    rc=True,
    wm="equal",
    adj="ols_calm75",
    pm="eq_diff",
    mc=True,
    sgn=1.0,
    tout=0.0,
    lm="pair",
):
    return {
        "h_blocks": int(h),
        "delay": int(d),
        "shift_h": int(sh),
        "source": src,
        "venues": tuple(ven),
        "min_v": int(mv),
        "req_coin": bool(rc),
        "weight_mode": wm,
        "adj_mode": adj,
        "pair_mode": pm,
        "use_med_center": bool(mc),
        "sign": float(sgn),
        "theta_out": float(tout),
        "leg_mode": lm,
    }


PROFILES = {
    "p01": _mk(),
    "p02": _mk(h=12),
    "p03": _mk(h=5),
    "p04": _mk(d=1),
    "p05": _mk(sh=0),
    "p06": _mk(mv=4),
    "p07": _mk(src="m5_oi_value", ven=("native",), mv=1, rc=False),
    "p08": _mk(src="m5_oi_cnt", ven=("native",), mv=1, rc=False, adj="raw_nools"),
    "p09": _mk(src="m5_global_ls", ven=("native",), mv=1, rc=False, adj="none"),
    "p10": _mk(src="m5_taker", ven=("native",), mv=1, rc=False, adj="none"),
    "p11": _mk(
        src="kl_r_sp",
        ven=("native",),
        mv=1,
        rc=False,
        adj="none",
        pm="spread_direct",
        mc=False,
        sgn=1.0,
    ),
    "p12": _mk(
        src="kl_r_sp",
        ven=("native",),
        mv=1,
        rc=False,
        adj="none",
        pm="spread_direct",
        mc=False,
        sgn=-1.0,
    ),
    "p13": _mk(
        src="kl_r_sp_rvol",
        ven=("native",),
        mv=1,
        rc=False,
        adj="rvol_w90_gate",
        pm="spread_direct",
        mc=False,
        sgn=1.0,
    ),
    "p14": _mk(sgn=-1.0),
    "p15": _mk(adj="ols_calm75_ret_orth"),
    "p16": _mk(adj="unit_snap_1h"),
    "p17": _mk(adj="raw_nools"),
    "p18": _mk(mc=False),
    "p19": _mk(tout=0.25),
    "p20": _mk(pm="raw_diff_no_eq"),
    "p21": _mk(pm="global_sum", sgn=-1.0),
    "p22": _mk(wm="50_50"),
    "p23": _mk(
        ven=("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin"),
        mv=2,
        rc=True,
    ),
    "p24": _mk(ven=("bybit_perp_coin", "okx_perp_coin"), mv=1, rc=True),
    "p25": _mk(ven=("binance_perp_stable",), mv=1, rc=False),
    "p26": _mk(ven=("binance_perp_coin",), mv=1, rc=True),
    "p27": _mk(ven=("bybit_perp_coin",), mv=1, rc=True),
    "p28": _mk(ven=("okx_perp_coin",), mv=1, rc=True),
    "p29": _mk(lm="eth_only"),
    "p30": _mk(lm="btc_only"),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(idx, pd.DatetimeIndex) or pd.api.types.is_datetime64_any_dtype(idx):
        dt = pd.DatetimeIndex(idx)
        dt_naive = dt.tz_convert("UTC").tz_localize(None) if dt.tz is not None else dt
        return ((dt_naive - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)
    vals = pd.to_numeric(idx, errors="coerce").to_numpy(dtype=np.float64)
    if not np.all(np.isfinite(vals)):
        raise ValueError("Non-finite timestamp index")
    return vals.astype(np.int64)


def _block_cid(ts_ms, shift_ms):
    return (ts_ms - shift_ms - 1) // BLOCK_MS + 1


def _dedup_keep_last_3key(k1, k2, k3):
    n = len(k1)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_sorted = bool(
        np.all(
            (k1[1:] > k1[:-1])
            | ((k1[1:] == k1[:-1]) & ((k2[1:] > k2[:-1]) | ((k2[1:] == k2[:-1]) & (k3[1:] >= k3[:-1]))))
        )
    )
    if is_sorted:
        keep = np.empty(n, dtype=bool)
        keep[:-1] = (k1[:-1] != k1[1:]) | (k2[:-1] != k2[1:])
        keep[-1] = True
        return np.flatnonzero(keep)
    order = np.lexsort((k3, k2, k1))
    s1 = k1[order]
    s2 = k2[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (s1[:-1] != s1[1:]) | (s2[:-1] != s2[1:])
    keep[-1] = True
    return order[keep]


def _ema_clip_free(x, h_blocks, block_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    max_lag = 3 * h_blocks
    lags = np.arange(max_lag + 1, dtype=np.float64)
    kern = np.power(2.0, -lags / float(h_blocks))
    w_tot = float(np.sum(kern))
    fin = np.isfinite(x)
    x0 = np.where(fin, x, 0.0)
    num = np.convolve(x0, kern, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), kern, mode="full")[:n]
    ok = fin & (den >= 0.50 * w_tot) & (block_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_valid_mask(fin_arr, h_blocks, block_close_ms, mean_start_ms):
    n = len(fin_arr)
    if n == 0:
        return np.zeros(0, dtype=bool)
    max_lag = 3 * h_blocks
    lags = np.arange(max_lag + 1, dtype=np.float64)
    kern = np.power(2.0, -lags / float(h_blocks))
    w_tot = float(np.sum(kern))
    den = np.convolve(fin_arr.astype(np.float64), kern, mode="full")[:n]
    return fin_arr & (den >= 0.50 * w_tot) & (block_close_ms >= mean_start_ms)


def _calm75_ols_slope(r_vals, do_vals, clip_lim=2.0):
    n = len(r_vals)
    if n < 45:
        return np.nan
    idx = np.arange(n, dtype=np.int64)
    order = np.lexsort((idx, np.abs(r_vals)))
    n_calm = int(math.floor(0.75 * n))
    if n_calm < 30:
        return np.nan
    sel = order[:n_calm]
    rc = r_vals[sel]
    dc = do_vals[sel]
    rc_m = rc - float(np.mean(rc))
    var_r = float(np.mean(rc_m * rc_m))
    if not np.isfinite(var_r) or var_r <= 1e-10:
        return np.nan
    dc_m = dc - float(np.mean(dc))
    cov_rd = float(np.mean(rc_m * dc_m))
    slope = cov_rd / var_r
    if not np.isfinite(slope):
        return np.nan
    return float(np.clip(slope, -clip_lim, clip_lim))


def _subsets_desc(items, min_k, req_coin):
    m = len(items)
    res = []
    for k in range(m, min_k - 1, -1):
        def _bt(start, cur):
            if len(cur) == k:
                if (not req_coin) or any(v in COIN_SET for v in cur):
                    res.append(tuple(cur))
                return
            for i in range(start, m - (k - len(cur)) + 1):
                cur.append(items[i])
                _bt(i + 1, cur)
                cur.pop()
        _bt(0, [])
    return res


def _ingest_hb_oi(
    ctx,
    venues,
    bar_close_ms,
    block_start_ms,
    block_close_ms,
    block_has_close,
    cid0,
    n_blk,
    shift_ms,
    raw_start_ms,
    dense_h0_ms,
    n_h,
    need_1h=False,
):
    n_v = len(venues)
    delta_o = np.full((2, n_v, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, n_v, n_blk), dtype=bool)
    oi_1h = np.full((2, n_v, n_h), np.nan, dtype=np.float64) if need_1h else None
    df = ctx.hyblock("hb_open_interest")
    if df is None or len(df) == 0 or len(bar_close_ms) == 0:
        return delta_o, blk_frz, oi_1h

    max_close_ms = int(bar_close_ms[-1])
    n_bars = len(bar_close_ms)
    sym_map_target = {"BTCUSDT": 0, "ETHUSDT": 1}
    ex_map_target = {ex: vi for vi, ex in enumerate(venues)}

    s_codes, s_uniques = pd.factorize(df["symbol"], sort=False)
    s_lut = np.full(len(s_uniques) + 1, -1, dtype=np.int8)
    for i, u in enumerate(s_uniques):
        u_str = str(u).strip()
        if u_str in sym_map_target:
            s_lut[i] = sym_map_target[u_str]
    sym_id = s_lut[np.where(s_codes >= 0, s_codes, len(s_uniques))]

    e_codes, e_uniques = pd.factorize(df["exchange"], sort=False)
    e_lut = np.full(len(e_uniques) + 1, -1, dtype=np.int8)
    for i, u in enumerate(e_uniques):
        u_str = str(u).strip()
        if u_str in ex_map_target:
            e_lut[i] = ex_map_target[u_str]
    ex_id = e_lut[np.where(e_codes >= 0, e_codes, len(e_uniques))]

    v_codes, v_uniques = pd.factorize(df["variant"], sort=False)
    v_ok_lut = np.zeros(len(v_uniques) + 1, dtype=bool)
    for i, u in enumerate(v_uniques):
        if str(u).strip() == "none":
            v_ok_lut[i] = True
    var_ok = v_ok_lut[np.where(v_codes >= 0, v_codes, len(v_uniques))]

    base_m = (sym_id >= 0) & (ex_id >= 0) & var_ok
    if not np.any(base_m):
        return delta_o, blk_frz, oi_1h
    base_idx = np.flatnonzero(base_m)
    av_num = pd.to_numeric(df["available_ts"].iloc[base_idx], errors="coerce").to_numpy(dtype=np.float64)
    ts_num = pd.to_numeric(df["ts"].iloc[base_idx], errors="coerce").to_numpy(dtype=np.float64)
    sym_sub = sym_id[base_idx]
    ex_sub = ex_id[base_idx]
    raw_close_ser = df["close"].iloc[base_idx]

    t_ok = (
        np.isfinite(av_num)
        & np.isfinite(ts_num)
        & (av_num > 0.0)
        & (av_num <= float(max_close_ms))
        & (av_num >= ts_num)
    )
    if not np.any(t_ok):
        return delta_o, blk_frz, oi_1h
    t_idx = np.flatnonzero(t_ok)
    av_i = av_num[t_idx].astype(np.int64)
    ts_i = ts_num[t_idx].astype(np.int64)
    sym_i = sym_sub[t_idx].astype(np.int64)
    ex_i = ex_sub[t_idx].astype(np.int64)
    raw_c_ok = raw_close_ser.iloc[t_idx]

    pos = np.searchsorted(bar_close_ms, av_i, side="left")
    in_rng = pos < n_bars
    pos_c = np.where(in_rng, pos, 0)
    cid_av = _block_cid(av_i, shift_ms)
    cid_bar = _block_cid(bar_close_ms[pos_c], shift_ms)
    b_idx = cid_av - cid0
    aligned = in_rng & (cid_av == cid_bar) & (b_idx >= 0) & (b_idx < n_blk)
    if not np.any(aligned):
        return delta_o, blk_frz, oi_1h
    al_idx = np.flatnonzero(aligned)
    aligned_hc = block_has_close[b_idx[al_idx]]
    idx_a = al_idx[aligned_hc]
    if len(idx_a) == 0:
        return delta_o, blk_frz, oi_1h

    av_a = av_i[idx_a]
    ts_a = ts_i[idx_a]
    sym_a = sym_i[idx_a]
    ex_a = ex_i[idx_a]
    b_a = b_idx[idx_a].astype(np.int64)
    bar_ms_a = bar_close_ms[pos[idx_a]]
    c_ser_a = raw_c_ok.iloc[idx_a]

    non_null = c_ser_a.notna().to_numpy(dtype=bool)
    c_val = pd.to_numeric(c_ser_a, errors="coerce").to_numpy(dtype=np.float64)
    bad = non_null & (~np.isfinite(c_val) | (c_val <= 0.0))
    corrupt_blk = np.zeros((2, n_v, n_blk), dtype=bool)
    if np.any(bad):
        corrupt_blk[sym_a[bad], ex_a[bad], b_a[bad]] = True
    corrupt_1h = np.zeros((2, n_v, n_h), dtype=bool) if need_1h else None
    if need_1h and np.any(bad):
        hi_bad = (bar_ms_a[bad] - dense_h0_ms) // BAR_MS
        ok_hb = (hi_bad >= 0) & (hi_bad < n_h)
        if np.any(ok_hb):
            corrupt_1h[sym_a[bad][ok_hb], ex_a[bad][ok_hb], hi_bad[ok_hb]] = True

    key_u = (sym_a * n_v + ex_a).astype(np.int64)
    keep_idx = _dedup_keep_last_3key(key_u, av_a, ts_a)
    av_d = av_a[keep_idx]
    sym_d = sym_a[keep_idx]
    ex_d = ex_a[keep_idx]
    b_d = b_a[keep_idx]
    bar_ms_d = bar_ms_a[keep_idx]
    val_d = c_val[keep_idx]

    good = np.isfinite(val_d) & (val_d > 0.0)
    if not np.any(good):
        return delta_o, blk_frz, oi_1h
    av_g = av_d[good]
    sym_g = sym_d[good]
    ex_g = ex_d[good]
    b_g = b_d[good]
    bar_ms_g = bar_ms_d[good]
    val_g = val_d[good]

    seb_key = (sym_g * n_v + ex_g) * n_blk + b_g
    n_g = len(seb_key)
    if n_g > 1 and bool(
        np.all(
            (seb_key[1:] > seb_key[:-1])
            | ((seb_key[1:] == seb_key[:-1]) & (av_g[1:] >= av_g[:-1]))
        )
    ):
        seb_s = seb_key
        av_s = av_g
        val_s = val_g
    else:
        ord_seb = np.lexsort((av_g, seb_key))
        seb_s = seb_key[ord_seb]
        av_s = av_g[ord_seb]
        val_s = val_g[ord_seb]
    chg = np.empty(n_g, dtype=bool)
    chg[0] = True
    if n_g > 1:
        chg[1:] = seb_s[1:] != seb_s[:-1]
    starts = np.flatnonzero(chg)
    uniq_seb = seb_s[starts]
    counts = np.diff(np.append(starts, n_g))

    for uk, st, cnt in zip(uniq_seb, starts, counts):
        bi = int(uk % n_blk)
        se_i = int(uk // n_blk)
        si = int(se_i // n_v)
        vi = int(se_i % n_v)
        if corrupt_blk[si, vi, bi] or block_close_ms[bi] < raw_start_ms or cnt < 72:
            continue
        sl_v = val_s[st : st + cnt]
        sl_av = av_s[st : st + cnt]
        med_sl = float(np.median(sl_v))
        if med_sl <= 1e-30 or float(np.max(sl_v) - np.min(sl_v)) <= 1e-12 * med_sl:
            blk_frz[si, vi, bi] = True
            continue
        bs = block_start_ms[bi]
        bc = block_close_ms[bi]
        f_m = (sl_av > bs) & (sl_av <= bs + WIN_15M_MS)
        l_m = (sl_av > bc - WIN_15M_MS) & (sl_av <= bc)
        if not (np.any(f_m) and np.any(l_m)):
            continue
        med_f = float(np.median(sl_v[f_m][:5]))
        med_l = float(np.median(sl_v[l_m][-5:]))
        if med_f <= 0.0 or med_l <= 0.0:
            continue
        do = math.log(med_l / med_f)
        if abs(do) <= 1.0:
            delta_o[si, vi, bi] = do

    if need_1h:
        hi_g = (bar_ms_g - dense_h0_ms) // BAR_MS
        ok_h = (
            (hi_g >= 0)
            & (hi_g < n_h)
            & (bar_ms_g >= raw_start_ms)
            & (av_g > (bar_ms_g - WIN_15M_MS))
            & (av_g <= bar_ms_g)
            & (~corrupt_blk[sym_g, ex_g, b_g])
            & (~blk_frz[sym_g, ex_g, b_g])
        )
        if np.any(ok_h):
            s_h = sym_g[ok_h]
            e_h = ex_g[ok_h]
            h_h = hi_g[ok_h]
            av_h = av_g[ok_h]
            v_h = val_g[ok_h]
            seh_key = (s_h * n_v + e_h) * n_h + h_h
            n_sh = len(seh_key)
            if n_sh > 1 and bool(
                np.all(
                    (seh_key[1:] > seh_key[:-1])
                    | ((seh_key[1:] == seh_key[:-1]) & (av_h[1:] >= av_h[:-1]))
                )
            ):
                sh_s = seh_key
                val_hs = v_h
            else:
                ord_sh = np.lexsort((av_h, seh_key))
                sh_s = seh_key[ord_sh]
                val_hs = v_h[ord_sh]
            last_m = np.empty(n_sh, dtype=bool)
            if n_sh > 1:
                last_m[:-1] = sh_s[:-1] != sh_s[1:]
            last_m[-1] = True
            uk_last = sh_s[last_m]
            vv_last = val_hs[last_m]
            hi_last = uk_last % n_h
            se_last = uk_last // n_h
            si_last = se_last // n_v
            vi_last = se_last % n_v
            ok_c1 = ~corrupt_1h[si_last, vi_last, hi_last]
            oi_1h[si_last[ok_c1], vi_last[ok_c1], hi_last[ok_c1]] = vv_last[ok_c1]

    return delta_o, blk_frz, oi_1h


def _ingest_m5_series(
    ctx,
    close_index,
    metric_name,
    bar_close_ms,
    block_start_ms,
    block_close_ms,
    block_has_close,
    cid0,
    n_blk,
    shift_ms,
    raw_start_ms,
    dense_h0_ms,
    n_h,
    hi_bars,
    mode,
):
    raw_df = ctx.metric(metric_name)
    out = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_blk), dtype=bool)
    if raw_df is None or len(raw_df) == 0:
        return out, frz
    df = raw_df.reindex(close_index)
    cid_bars = _block_cid(bar_close_ms, shift_ms)
    b_bars = cid_bars - cid0

    for si, sym in enumerate(SYMBOLS):
        if sym not in df.columns:
            continue
        ser = df[sym]
        non_null = ser.notna().to_numpy(dtype=bool)
        vals = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64)
        if mode in ("oi_val", "oi_cnt"):
            hard_bad = non_null & (~np.isfinite(vals) | (vals <= 0.0))
            soft_bad = np.zeros(len(vals), dtype=bool)
        else:
            hard_bad = non_null & (~np.isfinite(vals) | (vals < 0.0) | (vals > 1000.0))
            soft_bad = non_null & (~hard_bad) & (vals == 0.0)
        valid_h = non_null & (~hard_bad) & (~soft_bad) & (vals > 0.0)
        m5_dense = np.full(n_h, np.nan, dtype=np.float64)
        m5_dense[hi_bars[valid_h]] = vals[valid_h]

        for bi in range(n_blk):
            if (not block_has_close[bi]) or block_close_ms[bi] < raw_start_ms:
                continue
            m_b = b_bars == bi
            if not np.any(m_b) or np.any(hard_bad[m_b]):
                continue
            nn_cnt = int(np.sum(non_null[m_b]))
            if nn_cnt > 0 and float(np.sum(soft_bad[m_b])) / float(nn_cnt) > 0.10:
                continue
            v_b = vals[m_b & valid_h]
            if len(v_b) < 6:
                continue
            t_hi = int(block_close_ms[bi])
            t_lo = t_hi - 3 * BLOCK_MS
            i0 = int(np.searchsorted(bar_close_ms, t_lo, side="right"))
            i1 = int(np.searchsorted(bar_close_ms, t_hi, side="right"))
            v_36 = vals[i0:i1][valid_h[i0:i1]]
            if len(v_36) >= 12 and len(np.unique(np.round(v_36, 12))) < 3:
                frz[si, bi] = True
                continue
            if mode in ("oi_val", "oi_cnt"):
                hc = int((block_close_ms[bi] - dense_h0_ms) // BAR_MS)
                hs = int((block_start_ms[bi] - dense_h0_ms) // BAR_MS)
                if hs >= 0 and hc >= 0 and hc < n_h:
                    v0 = m5_dense[hs]
                    v1 = m5_dense[hc]
                    if np.isfinite(v0) and np.isfinite(v1) and v0 > 0.0 and v1 > 0.0:
                        do = math.log(float(v1) / float(v0))
                        if abs(do) <= 1.0:
                            out[si, bi] = do
            else:
                lr = np.log(v_b)
                lr = lr[np.abs(lr) <= 6.0]
                if len(lr) >= 6:
                    sgn_m = -1.0 if mode == "global_ls" else 1.0
                    out[si, bi] = sgn_m * float(np.mean(lr))
    return out, frz


def target_weights(ctx, params=None):
    raw_profile = params.get("profile") if isinstance(params, dict) else None
    profile = "p01" if raw_profile is None else str(raw_profile)
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    cfg = PROFILES[profile]

    if ctx.close is None or len(ctx.close) == 0 or (not all(s in ctx.close.columns for s in SYMBOLS)):
        idx_empty = ctx.close.index if ctx.close is not None else pd.Index([], dtype="int64")
        return pd.DataFrame(0.0, index=idx_empty, columns=SYMBOLS, dtype="float64")

    close_df = ctx.close[SYMBOLS].astype(np.float64)
    n_bars = len(close_df)
    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS

    dense_h0_ms = int(bar_close_ms[0])
    n_h = int((int(bar_close_ms[-1]) - dense_h0_ms) // BAR_MS) + 1
    px_dense = np.full((2, n_h), np.nan, dtype=np.float64)
    hi_bars = (bar_close_ms - dense_h0_ms) // BAR_MS
    for si, sym in enumerate(SYMBOLS):
        p = close_df[sym].to_numpy(dtype=np.float64)
        p = np.where(np.isfinite(p) & (p > 0.0), p, np.nan)
        px_dense[si, hi_bars] = p

    r_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    for si in range(2):
        ok_r = np.isfinite(px_dense[si, 1:]) & np.isfinite(px_dense[si, :-1])
        lr = np.full(n_h - 1, np.nan, dtype=np.float64)
        lr[ok_r] = np.log(px_dense[si, 1:][ok_r] / px_dense[si, :-1][ok_r])
        lr = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        r_1h[si, 1:] = lr

    beta_1h = np.full(n_h, np.nan, dtype=np.float64)
    j1h = np.isfinite(r_1h[0]) & np.isfinite(r_1h[1])
    rb0 = np.where(j1h, r_1h[0], 0.0)
    re0 = np.where(j1h, r_1h[1], 0.0)
    c_cnt = np.concatenate(([0.0], np.cumsum(j1h.astype(np.float64))))
    c_b = np.concatenate(([0.0], np.cumsum(rb0)))
    c_e = np.concatenate(([0.0], np.cumsum(re0)))
    c_bb = np.concatenate(([0.0], np.cumsum(rb0 * rb0)))
    c_be = np.concatenate(([0.0], np.cumsum(rb0 * re0)))
    idx_h = np.arange(n_h, dtype=np.int64)
    j0 = np.maximum(0, idx_h - 1439)
    cnt_w = c_cnt[idx_h + 1] - c_cnt[j0]
    sb = c_b[idx_h + 1] - c_b[j0]
    se = c_e[idx_h + 1] - c_e[j0]
    sbb = c_bb[idx_h + 1] - c_bb[j0]
    sbe = c_be[idx_h + 1] - c_be[j0]
    ok_b = cnt_w >= 720.0
    var_b = np.where(ok_b, sbb / np.maximum(cnt_w, 1.0) - (sb / np.maximum(cnt_w, 1.0)) ** 2, np.nan)
    cov_be = np.where(ok_b, sbe / np.maximum(cnt_w, 1.0) - (sb * se) / np.maximum(cnt_w * cnt_w, 1.0), np.nan)
    valid_b = ok_b & np.isfinite(var_b) & (var_b > 1e-12) & np.isfinite(cov_be) & (cov_be > 0.0)
    beta_1h[valid_b] = np.clip(cov_be[valid_b] / var_b[valid_b], 0.50, 2.00)

    def _pair_sigma_eff(hi, u_eth, u_btc):
        def _win_vol(w_len, min_n):
            s0 = max(0, hi - w_len + 1)
            rb = r_1h[0, s0 : hi + 1]
            re = r_1h[1, s0 : hi + 1]
            m = np.isfinite(rb) & np.isfinite(re)
            if int(np.sum(m)) < min_n:
                return np.nan
            rp = u_eth * re[m] + u_btc * rb[m]
            return float(np.std(rp, ddof=1)) * math.sqrt(8760.0)

        s5 = _win_vol(120, 60)
        s20 = _win_vol(480, 240)
        if np.isfinite(s5) and np.isfinite(s20):
            return max(s5, s20)
        return np.nan

    shift_ms = cfg["shift_h"] * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    cid_bars = _block_cid(bar_close_ms, shift_ms)
    cid0 = int(cid_bars[0])
    cid_end = int(cid_bars[-1])
    n_blk = cid_end - cid0 + 1
    block_close_ms = (np.arange(n_blk, dtype=np.int64) + cid0) * BLOCK_MS + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    close_bar_set = set(int(x) for x in bar_close_ms)
    block_has_close = np.array([int(x) in close_bar_set for x in block_close_ms], dtype=bool)

    r_12h = np.full((2, n_blk), np.nan, dtype=np.float64)
    r_sp_12h = np.full(n_blk, np.nan, dtype=np.float64)
    rv_sp_24h = np.full(n_blk, np.nan, dtype=np.float64)
    rv_sp_frz = np.zeros(n_blk, dtype=bool)
    for bi in range(n_blk):
        if not block_has_close[bi]:
            continue
        hc = int((block_close_ms[bi] - dense_h0_ms) // BAR_MS)
        hs = int((block_start_ms[bi] - dense_h0_ms) // BAR_MS)
        if hs < 0 or hc < 0 or hc >= n_h:
            continue
        for si in range(2):
            p0 = px_dense[si, hs]
            p1 = px_dense[si, hc]
            if np.isfinite(p0) and np.isfinite(p1) and p0 > 0.0 and p1 > 0.0:
                rr = math.log(p1 / p0)
                if abs(rr) <= 1.0:
                    r_12h[si, bi] = rr
        bp = beta_1h[hs]
        if np.isfinite(bp) and np.isfinite(r_12h[0, bi]) and np.isfinite(r_12h[1, bi]):
            r_sp_12h[bi] = (r_12h[1, bi] - bp * r_12h[0, bi]) / (1.0 + bp)
        if (
            cfg["source"] == "kl_r_sp_rvol"
            and block_close_ms[bi] >= (BASE_RV_RAW_START_MS + shift_ms)
            and np.isfinite(bp)
        ):
            s24 = max(0, hc - 23)
            rb24 = r_1h[0, s24 : hc + 1]
            re24 = r_1h[1, s24 : hc + 1]
            m24 = np.isfinite(rb24) & np.isfinite(re24)
            if int(np.sum(m24)) >= 12:
                rp24 = (re24[m24] - bp * rb24[m24]) / (1.0 + bp)
                msq = float(np.mean(rp24 * rp24))
                if msq <= 1e-24:
                    rv_sp_frz[bi] = True
                else:
                    rv_sp_24h[bi] = 0.5 * math.log(msq)
    r_12h[:, block_close_ms < raw_start_ms] = np.nan
    r_sp_12h[block_close_ms < raw_start_ms] = np.nan

    src = cfg["source"]
    venues = cfg["venues"]
    need_1h = cfg["adj_mode"] == "unit_snap_1h"
    delta_o = None
    blk_frz = None
    oi_1h = None
    do_1h = None
    if src == "hb_oi":
        delta_o, blk_frz, oi_1h = _ingest_hb_oi(
            ctx,
            venues,
            bar_close_ms,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid0,
            n_blk,
            shift_ms,
            raw_start_ms,
            dense_h0_ms,
            n_h,
            need_1h=need_1h,
        )
        if need_1h:
            do_1h = np.full((2, len(venues), n_h), np.nan, dtype=np.float64)
            for si in range(2):
                for vi in range(len(venues)):
                    ok = np.isfinite(oi_1h[si, vi, 1:]) & np.isfinite(oi_1h[si, vi, :-1])
                    d1 = np.full(n_h - 1, np.nan, dtype=np.float64)
                    d1[ok] = np.log(oi_1h[si, vi, 1:][ok] / oi_1h[si, vi, :-1][ok])
                    do_1h[si, vi, 1:] = np.where(np.isfinite(d1) & (np.abs(d1) <= 1.0), d1, np.nan)
    elif src == "m5_oi_value":
        d_m5, f_m5 = _ingest_m5_series(
            ctx,
            close_df.index,
            "oi_value",
            bar_close_ms,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid0,
            n_blk,
            shift_ms,
            raw_start_ms,
            dense_h0_ms,
            n_h,
            hi_bars,
            "oi_val",
        )
        delta_o = d_m5[:, None, :]
        blk_frz = f_m5[:, None, :]
    elif src == "m5_oi_cnt":
        d_m5, f_m5 = _ingest_m5_series(
            ctx,
            close_df.index,
            "oi",
            bar_close_ms,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid0,
            n_blk,
            shift_ms,
            raw_start_ms,
            dense_h0_ms,
            n_h,
            hi_bars,
            "oi_cnt",
        )
        delta_o = d_m5[:, None, :]
        blk_frz = f_m5[:, None, :]
    elif src == "m5_global_ls":
        d_m5, f_m5 = _ingest_m5_series(
            ctx,
            close_df.index,
            "global_account_ls_ratio",
            bar_close_ms,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid0,
            n_blk,
            shift_ms,
            raw_start_ms,
            dense_h0_ms,
            n_h,
            hi_bars,
            "global_ls",
        )
        delta_o = d_m5[:, None, :]
        blk_frz = f_m5[:, None, :]
    elif src == "m5_taker":
        d_m5, f_m5 = _ingest_m5_series(
            ctx,
            close_df.index,
            "taker_buy_sell_ratio",
            bar_close_ms,
            block_start_ms,
            block_close_ms,
            block_has_close,
            cid0,
            n_blk,
            shift_ms,
            raw_start_ms,
            dense_h0_ms,
            n_h,
            hi_bars,
            "taker",
        )
        delta_o = d_m5[:, None, :]
        blk_frz = f_m5[:, None, :]

    h_blk = cfg["h_blocks"]
    ext_pad = 3 * h_blk
    stage2_floor = 0.015 / math.sqrt(float(h_blk) / 8.0)

    def _eval_signal(bi):
        eval_c = bi - cfg["delay"]
        w0 = eval_c - (W_90 - 1)
        we0 = w0 - ext_pad
        if eval_c < 0 or w0 < 0 or we0 < 0:
            return False, False, np.nan
        bc_ext = block_close_ms[we0 : eval_c + 1]

        if cfg["pair_mode"] == "spread_direct":
            rsp_ext = r_sp_12h[we0 : eval_c + 1]
            rsp_90 = rsp_ext[ext_pad:]
            fin_raw = np.isfinite(rsp_90)
            if (not fin_raw[-1]) or int(np.sum(fin_raw)) < MIN_V_90:
                return False, False, np.nan
            m_mask_ext = _ema_valid_mask(np.isfinite(rsp_ext), h_blk, bc_ext, mean_start_ms)
            m_mask_90 = m_mask_ext[ext_pad:]
            if (not m_mask_90[-1]) or int(np.sum(m_mask_90)) < MIN_V_90:
                return False, False, np.nan
            w_rv_cur = 1.0
            if cfg["adj_mode"] == "rvol_w90_gate":
                rv_w = rv_sp_24h[w0 : eval_c + 1]
                rv_frz_w = rv_sp_frz[w0 : eval_c + 1]
                rv_wd = np.isfinite(rv_w) | rv_frz_w
                if (not rv_wd[-1]) or int(np.sum(rv_wd)) < MIN_V_90:
                    return False, False, np.nan
                if rv_sp_frz[eval_c] or (not np.isfinite(rv_sp_24h[eval_c])):
                    return True, True, np.nan
                rv_f = np.isfinite(rv_w)
                if int(np.sum(rv_f)) < MIN_V_90:
                    return True, True, np.nan
                rv_v = rv_w[rv_f]
                sd_rv = float(np.std(rv_v, ddof=1))
                if sd_rv <= 1e-9:
                    return True, True, np.nan
                med_rv = float(np.median(rv_v))
                sc_rv = max(1.4826 * float(np.median(np.abs(rv_v - med_rv))), 0.5 * sd_rv)
                z_rv_cur = float(np.clip((rv_sp_24h[eval_c] - med_rv) / sc_rv, -3.0, 3.0))
                w_rv_cur = 1.0 / (1.0 + math.exp(-2.5 * (z_rv_cur - 1.0)))
            r_cm = rsp_90[fin_raw]
            med_abs_r = float(np.median(np.abs(r_cm)))
            sd_r = float(np.std(r_cm, ddof=1))
            if med_abs_r <= 1e-30 or sd_r <= 1e-12 * med_abs_r:
                return True, True, np.nan
            tr4 = rsp_90[-4:][np.isfinite(rsp_90[-4:])]
            if len(tr4) >= 3 and float(np.ptp(tr4)) <= 1e-12 * med_abs_r:
                return True, True, np.nan
            sc_r = max(1.4826 * med_abs_r, 0.5 * sd_r)
            phi_ext = np.tanh(rsp_ext / (2.0 * sc_r))
            m_ext = _ema_clip_free(phi_ext, h_blk, bc_ext, mean_start_ms)
            m_90 = cfg["sign"] * m_ext[ext_pad:]
            cm_m = np.isfinite(m_90)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_V_90:
                return False, False, np.nan
            mv = m_90[cm_m]
            if float(np.std(mv, ddof=1)) <= 1e-6:
                return True, True, np.nan
            rms_m = math.sqrt(float(np.mean(mv * mv)))
            z_rsp = float(m_90[-1] / max(rms_m, stage2_floor))
            return True, False, float(z_rsp * w_rv_cur)

        em_r = None
        rsp_ext = None
        rsp_90 = None
        fr_rsp = None
        if cfg["adj_mode"] == "ols_calm75_ret_orth":
            rsp_ext = r_sp_12h[we0 : eval_c + 1]
            rsp_90 = rsp_ext[ext_pad:]
            fr_rsp = np.isfinite(rsp_90)
            em_r = _ema_valid_mask(np.isfinite(rsp_ext), h_blk, bc_ext, mean_start_ms)[ext_pad:]
            if (not fr_rsp[-1]) or int(np.sum(fr_rsp)) < MIN_V_90 or (not em_r[-1]) or int(np.sum(em_r)) < MIN_V_90:
                return False, False, np.nan

        wd_raw_masks = {}
        wd_ema_masks = {}
        lv_raw_masks = {}
        lv_ema_masks = {}
        wd_cands = []
        lv_cands = []
        snap_1h_cache = {}
        r_ext_both = r_12h[:, we0 : eval_c + 1]
        r_90_both = r_ext_both[:, ext_pad:]
        need_r = cfg["adj_mode"] in ("ols_calm75", "ols_calm75_ret_orth", "unit_snap_1h")

        for vi, vname in enumerate(venues):
            do_ext_v = delta_o[:, vi, we0 : eval_c + 1]
            frz_ext_v = blk_frz[:, vi, we0 : eval_c + 1]
            has_ext = (np.isfinite(do_ext_v[0]) | frz_ext_v[0]) & (np.isfinite(do_ext_v[1]) | frz_ext_v[1])
            if need_r:
                has_ext = has_ext & np.isfinite(r_ext_both[0]) & np.isfinite(r_ext_both[1])
            j_90_wd = has_ext[ext_pad:]
            if (not j_90_wd[-1]) or int(np.sum(j_90_wd)) < MIN_V_90:
                continue
            em_90_wd = _ema_valid_mask(has_ext, h_blk, bc_ext, mean_start_ms)[ext_pad:]
            if em_r is not None:
                em_90_wd = em_90_wd & em_r
            if (not em_90_wd[-1]) or int(np.sum(em_90_wd)) < MIN_V_90:
                continue

            n1_0 = 0
            n1_1 = 0
            if cfg["adj_mode"] == "unit_snap_1h":
                hc_eval = int((block_close_ms[eval_c] - dense_h0_ms) // BAR_MS)
                if hc_eval < 0 or hc_eval >= n_h:
                    continue
                h0_90 = max(0, hc_eval - 2159)
                m1_0 = np.isfinite(r_1h[0, h0_90 : hc_eval + 1]) & np.isfinite(do_1h[0, vi, h0_90 : hc_eval + 1])
                m1_1 = np.isfinite(r_1h[1, h0_90 : hc_eval + 1]) & np.isfinite(do_1h[1, vi, h0_90 : hc_eval + 1])
                n1_0 = int(np.sum(m1_0))
                n1_1 = int(np.sum(m1_1))
                n_frz_b = int(np.sum(blk_frz[0, vi, w0 : eval_c + 1] | blk_frz[1, vi, w0 : eval_c + 1]))
                if (n1_0 + 12 * n_frz_b) < 360 or (n1_1 + 12 * n_frz_b) < 360:
                    continue
                snap_1h_cache[vname] = (h0_90, hc_eval, m1_0, m1_1)

            wd_raw_masks[vname] = j_90_wd
            wd_ema_masks[vname] = em_90_wd
            wd_cands.append(vname)

            j_ext_lv = np.isfinite(do_ext_v[0]) & np.isfinite(do_ext_v[1])
            if need_r:
                j_ext_lv = j_ext_lv & np.isfinite(r_ext_both[0]) & np.isfinite(r_ext_both[1])
            j_90_lv = j_ext_lv[ext_pad:]
            em_90_lv = _ema_valid_mask(j_ext_lv, h_blk, bc_ext, mean_start_ms)[ext_pad:]
            if em_r is not None:
                em_90_lv = em_90_lv & em_r

            is_live = bool(
                j_90_lv[-1]
                and int(np.sum(j_90_lv)) >= MIN_V_90
                and em_90_lv[-1]
                and int(np.sum(em_90_lv)) >= MIN_V_90
            )
            if is_live and cfg["adj_mode"] == "unit_snap_1h" and (n1_0 < 360 or n1_1 < 360):
                is_live = False
            if is_live:
                for si in range(2):
                    if blk_frz[si, vi, eval_c]:
                        is_live = False
                        break
                    d90 = delta_o[si, vi, w0 : eval_c + 1]
                    fin_s = d90[np.isfinite(d90)]
                    med_abs_d = float(np.median(np.abs(fin_s))) if len(fin_s) > 0 else 0.0
                    if med_abs_d <= 1e-30:
                        is_live = False
                        break
                    if (
                        cfg["adj_mode"] != "none"
                        and len(fin_s) >= 3
                        and bool(np.all(np.abs(fin_s[-3:]) <= 1e-12))
                    ):
                        is_live = False
                        break
                    tr4 = d90[-4:][np.isfinite(d90[-4:])]
                    if len(tr4) >= 3 and float(np.ptp(tr4)) <= 1e-12 * med_abs_d:
                        is_live = False
                        break
                    if need_r:
                        r90_fin = r_90_both[si, np.isfinite(r_90_both[si])]
                        med_abs_r = float(np.median(np.abs(r90_fin))) if len(r90_fin) > 0 else 0.0
                        if med_abs_r <= 1e-30:
                            is_live = False
                            break
                        tr4_r = r_90_both[si, -4:][np.isfinite(r_90_both[si, -4:])]
                        if len(tr4_r) >= 3 and float(np.ptp(tr4_r)) <= 1e-12 * med_abs_r:
                            is_live = False
                            break
            if is_live:
                lv_raw_masks[vname] = j_90_lv
                lv_ema_masks[vname] = em_90_lv
                lv_cands.append(vname)

        wd_q = None
        for sub in _subsets_desc(wd_cands, cfg["min_v"], cfg["req_coin"]):
            cm_r_wd = np.ones(W_90, dtype=bool)
            cm_m_wd = np.ones(W_90, dtype=bool)
            for vn in sub:
                cm_r_wd &= wd_raw_masks[vn]
                cm_m_wd &= wd_ema_masks[vn]
            if (
                cm_r_wd[-1]
                and int(np.sum(cm_r_wd)) >= MIN_V_90
                and cm_m_wd[-1]
                and int(np.sum(cm_m_wd)) >= MIN_V_90
            ):
                wd_q = sub
                break
        if wd_q is None:
            return False, False, np.nan

        m_rsp_90 = None
        if cfg["adj_mode"] == "ols_calm75_ret_orth":
            r_sp_v = rsp_90[fr_rsp]
            med_abs_sp = float(np.median(np.abs(r_sp_v)))
            sd_rsp = float(np.std(r_sp_v, ddof=1))
            if med_abs_sp <= 1e-30 or sd_rsp <= 1e-12 * med_abs_sp:
                return True, True, np.nan
            tr4_sp = rsp_90[-4:][np.isfinite(rsp_90[-4:])]
            if len(tr4_sp) >= 3 and float(np.ptp(tr4_sp)) <= 1e-12 * med_abs_sp:
                return True, True, np.nan
            sc_rsp = max(1.4826 * med_abs_sp, 0.5 * sd_rsp)
            m_rsp_90 = _ema_clip_free(np.tanh(rsp_ext / (2.0 * sc_rsp)), h_blk, bc_ext, mean_start_ms)[ext_pad:]

        v_to_idx = {v: i for i, v in enumerate(venues)}
        lv_q = None
        sel_m_v = None
        sel_cm_m = None

        for sub in _subsets_desc(lv_cands, cfg["min_v"], cfg["req_coin"]):
            cm_r = np.ones(W_90, dtype=bool)
            cm_m = np.ones(W_90, dtype=bool)
            for vn in sub:
                cm_r &= lv_raw_masks[vn]
                cm_m &= lv_ema_masks[vn]
            if not (cm_r[-1] and int(np.sum(cm_r)) >= MIN_V_90 and cm_m[-1] and int(np.sum(cm_m)) >= MIN_V_90):
                continue

            sub_ok = True
            cur_m_v = {}
            for vn in sub:
                vi = v_to_idx[vn]
                u_ext_pair = np.full((2, W_90 + ext_pad), np.nan, dtype=np.float64)
                for si in range(2):
                    do_e = delta_o[si, vi, we0 : eval_c + 1]
                    if cfg["adj_mode"] in ("ols_calm75", "ols_calm75_ret_orth"):
                        br = _calm75_ols_slope(r_90_both[si, cm_r], do_e[ext_pad:][cm_r], clip_lim=2.0)
                        if not np.isfinite(br):
                            sub_ok = False
                            break
                        ok_e = np.isfinite(do_e) & np.isfinite(r_ext_both[si])
                        u_ext_pair[si, ok_e] = do_e[ok_e] - br * r_ext_both[si, ok_e]
                    elif cfg["adj_mode"] == "unit_snap_1h":
                        h0_90, hc_eval, m1_0, m1_1 = snap_1h_cache[vn]
                        m1 = m1_0 if si == 0 else m1_1
                        r1 = r_1h[si, h0_90 : hc_eval + 1]
                        d1 = do_1h[si, vi, h0_90 : hc_eval + 1]
                        b1 = _calm75_ols_slope(r1[m1], d1[m1], clip_lim=1.5)
                        if not np.isfinite(b1):
                            sub_ok = False
                            break
                        gamma_hat = float(round(float(np.clip(b1, -1.0, 1.0))))
                        ok_e = np.isfinite(do_e) & np.isfinite(r_ext_both[si])
                        u_ext_pair[si, ok_e] = do_e[ok_e] - gamma_hat * r_ext_both[si, ok_e]
                    elif cfg["adj_mode"] == "raw_nools":
                        u_ext_pair[si] = do_e
                    else:
                        u_ext_pair[si] = -do_e
                if not sub_ok:
                    break

                if cfg["pair_mode"] == "raw_diff_no_eq":
                    rd_ext = -(u_ext_pair[1] - u_ext_pair[0])
                    rd_cm = rd_ext[ext_pad:][cm_r]
                    sd_d0 = float(np.std(rd_cm, ddof=1))
                    if sd_d0 <= 1e-9:
                        sub_ok = False
                        break
                    med_d0 = float(np.median(rd_cm)) if cfg["use_med_center"] else 0.0
                    sc_d0 = max(1.4826 * float(np.median(np.abs(rd_cm - med_d0))), 0.5 * sd_d0, 0.002)
                    dv_ext = np.tanh((rd_ext - med_d0) / (2.0 * sc_d0))
                else:
                    phi_pair = np.full((2, W_90 + ext_pad), np.nan, dtype=np.float64)
                    fl_s = 0.002 if cfg["adj_mode"] != "none" else 0.01
                    for si in range(2):
                        u_cm = u_ext_pair[si, ext_pad:][cm_r]
                        sd_u = float(np.std(u_cm, ddof=1))
                        if sd_u <= 1e-9:
                            sub_ok = False
                            break
                        med_u = float(np.median(u_cm)) if cfg["use_med_center"] else 0.0
                        sc_u = max(1.4826 * float(np.median(np.abs(u_cm - med_u))), 0.5 * sd_u, fl_s)
                        phi_pair[si] = np.tanh(-(u_ext_pair[si] - med_u) / (2.0 * sc_u))
                    if not sub_ok:
                        break
                    if cfg["pair_mode"] == "global_sum":
                        dv_ext = 0.5 * (phi_pair[1] + phi_pair[0])
                    else:
                        dv_ext = 0.5 * (phi_pair[1] - phi_pair[0])

                mv_90 = _ema_clip_free(dv_ext, h_blk, bc_ext, mean_start_ms)[ext_pad:]
                if (not np.isfinite(mv_90[-1])) or int(np.sum(np.isfinite(mv_90) & cm_m)) < MIN_V_90:
                    sub_ok = False
                    break
                cur_m_v[vn] = mv_90

            if sub_ok:
                lv_q = sub
                sel_m_v = cur_m_v
                sel_cm_m = cm_m
                break

        if lv_q is None:
            return True, True, np.nan

        if cfg["weight_mode"] == "50_50" and ("binance_perp_stable" in lv_q):
            coin_live = [v for v in lv_q if v != "binance_perp_stable"]
            w_map = {"binance_perp_stable": 0.50}
            for cv in coin_live:
                w_map[cv] = 0.50 / float(len(coin_live))
        else:
            w_eq = 1.0 / float(len(lv_q))
            w_map = {v: w_eq for v in lv_q}

        d_raw = np.zeros(W_90, dtype=np.float64)
        for vn in lv_q:
            d_raw = d_raw + w_map[vn] * sel_m_v[vn]
        d_raw = cfg["sign"] * d_raw

        if cfg["adj_mode"] == "ols_calm75_ret_orth":
            x_r = m_rsp_90[sel_cm_m]
            xr_c = x_r - float(np.mean(x_r))
            vr = float(np.mean(xr_c * xr_c))
            if vr <= 1e-12:
                return True, True, np.nan
            y_d = d_raw[sel_cm_m]
            yd_c = y_d - float(np.mean(y_d))
            b_mr = float(np.mean(xr_c * yd_c)) / vr
            d_eval = y_d - b_mr * x_r
        else:
            d_eval = d_raw[sel_cm_m]

        if float(np.std(d_eval, ddof=1)) <= 1e-6:
            return True, True, np.nan
        tr_k = max(2 * h_blk, 6)
        if len(d_eval) >= tr_k and float(np.ptp(d_eval[-tr_k:])) <= 1e-12:
            return True, True, np.nan
        rms_d = math.sqrt(float(np.mean(d_eval * d_eval)))
        return True, False, float(d_eval[-1] / max(rms_d, stage2_floor))

    out_w = np.zeros((n_bars, 2), dtype=np.float64)
    dir_state = 0
    locked_g = 0.0
    locked_beta = np.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None
    max_hold_ms = (4 + cfg["delay"]) * BLOCK_MS
    theta_out = cfg["theta_out"]

    def _reset_pos(reset_ts=False):
        nonlocal dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma, last_valid_dec_ts
        dir_state = 0
        locked_g = 0.0
        locked_beta = np.nan
        locked_u_eth = 0.0
        locked_u_btc = 0.0
        locked_sigma = np.nan
        if reset_ts:
            last_valid_dec_ts = None

    for i in range(n_bars):
        bc_ms = int(bar_close_ms[i])
        hi = int(hi_bars[i])
        p_btc = px_dense[0, hi]
        p_eth = px_dense[1, hi]

        if not (np.isfinite(p_btc) and p_btc > 0.0 and np.isfinite(p_eth) and p_eth > 0.0):
            _reset_pos(reset_ts=True)
            continue

        flushed_outage = False
        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((bc_ms - last_valid_dec_ts) > max_hold_ms):
                _reset_pos(reset_ts=True)
                flushed_outage = True

        fresh_event = False
        is_dec_close = (((bc_ms - shift_ms) % BLOCK_MS) == 0) and (bc_ms >= active_start_ms)

        if is_dec_close and (not flushed_outage):
            price_flat_24h = False
            s24 = max(0, hi - 23)
            for si in range(2):
                sl_p = px_dense[si, s24 : hi + 1]
                fin_p = sl_p[np.isfinite(sl_p) & (sl_p > 0.0)]
                if hi >= 23 and len(fin_p) < 2:
                    price_flat_24h = True
                    break
                if len(fin_p) >= 2:
                    med_p = float(np.median(fin_p))
                    if med_p <= 1e-30 or float(np.ptp(fin_p)) <= 1e-12 * med_p:
                        price_flat_24h = True
                        break

            if price_flat_24h:
                _reset_pos(reset_ts=True)
                fresh_event = True
            else:
                bi = int(cid_bars[i] - cid0)
                sig_valid, flat_db, z_m = _eval_signal(bi)
                if sig_valid:
                    last_valid_dec_ts = bc_ms
                    if flat_db or (not np.isfinite(z_m)):
                        _reset_pos(reset_ts=False)
                        fresh_event = True
                    else:
                        long_trig = z_m >= 1.00
                        short_trig = z_m <= -1.00
                        hb = beta_1h[hi]
                        if np.isfinite(hb):
                            u_e_new = 1.0 / (1.0 + hb)
                            u_b_new = -hb / (1.0 + hb)
                            sig_new = _pair_sigma_eff(hi, u_e_new, u_b_new)
                        else:
                            u_e_new = np.nan
                            u_b_new = np.nan
                            sig_new = np.nan
                        size_ok = np.isfinite(hb) and np.isfinite(sig_new)

                        if dir_state == 0:
                            if (long_trig or short_trig) and size_ok:
                                dir_state = 1 if long_trig else -1
                                eff_e = max(sig_new, 0.14)
                                locked_g = min(0.50, 0.07 / eff_e)
                                locked_sigma = eff_e
                                locked_beta = hb
                                locked_u_eth = u_e_new
                                locked_u_btc = u_b_new
                                fresh_event = True
                        elif dir_state == 1:
                            if short_trig:
                                if size_ok:
                                    dir_state = -1
                                    eff_e = max(sig_new, 0.14)
                                    locked_g = min(0.50, 0.07 / eff_e)
                                    locked_sigma = eff_e
                                    locked_beta = hb
                                    locked_u_eth = u_e_new
                                    locked_u_btc = u_b_new
                                else:
                                    _reset_pos(reset_ts=False)
                                fresh_event = True
                            elif z_m <= theta_out:
                                _reset_pos(reset_ts=False)
                                fresh_event = True
                        elif dir_state == -1:
                            if long_trig:
                                if size_ok:
                                    dir_state = 1
                                    eff_e = max(sig_new, 0.14)
                                    locked_g = min(0.50, 0.07 / eff_e)
                                    locked_sigma = eff_e
                                    locked_beta = hb
                                    locked_u_eth = u_e_new
                                    locked_u_btc = u_b_new
                                else:
                                    _reset_pos(reset_ts=False)
                                fresh_event = True
                            elif z_m >= -theta_out:
                                _reset_pos(reset_ts=False)
                                fresh_event = True

                        if (dir_state != 0) and (not fresh_event) and size_ok:
                            if abs(hb - locked_beta) / locked_beta >= 0.25:
                                eff_n = max(sig_new, 0.14)
                                locked_g = min(locked_g, min(0.50, 0.07 / eff_n))
                                locked_sigma = max(locked_sigma, eff_n)
                                locked_beta = hb
                                locked_u_eth = u_e_new
                                locked_u_btc = u_b_new
                                fresh_event = True

        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((bc_ms - last_valid_dec_ts) >= max_hold_ms):
                _reset_pos(reset_ts=True)
                fresh_event = True

        if (dir_state != 0) and (not fresh_event):
            sig_held = _pair_sigma_eff(hi, locked_u_eth, locked_u_btc)
            if np.isfinite(sig_held):
                eff_now = max(sig_held, 0.14)
                if eff_now >= 1.50 * locked_sigma:
                    locked_g = min(
                        locked_g,
                        min(0.50, 0.07 / eff_now),
                        locked_g * (locked_sigma / eff_now),
                    )
                    locked_sigma = eff_now

        if dir_state != 0:
            wb = float(dir_state) * locked_g * locked_u_btc
            we = float(dir_state) * locked_g * locked_u_eth
            gross = abs(wb) + abs(we)
            if gross > 1.0:
                sc = 1.0 / gross
                wb *= sc
                we *= sc
            if cfg["leg_mode"] == "eth_only":
                wb = 0.0
            elif cfg["leg_mode"] == "btc_only":
                we = 0.0
            out_w[i, 0] = wb
            out_w[i, 1] = we

    return pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype="float64")
