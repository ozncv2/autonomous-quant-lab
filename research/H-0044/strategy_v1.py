import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
DATASETS = [
    "hb_liquidation@binance_perp_stable",
    "hb_liquidation@bybit_perp_coin",
    "hb_liquidation@okx_perp_coin",
    "hb_open_interest@binance_perp_stable",
    "hb_open_interest@bybit_perp_coin",
    "hb_open_interest@okx_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
BASE_RAW_START_MS = 1_701_475_200_000
BASE_MEAN_START_MS = 1_702_512_000_000
BASE_ACTIVE_START_MS = 1_710_892_800_000
BYBIT_RESET_MS = 1_740_096_000_000

CORE3 = ("binance_perp_stable", "bybit_perp_coin", "okx_perp_coin")
NO_BYBIT = ("binance_perp_stable", "okx_perp_coin")
COIN2 = ("bybit_perp_coin", "okx_perp_coin")

W90 = 270
MIN_V90 = 135
MIN_V90_BYBIT_POST = 90
VOL_TGT = 0.07
VOL_FLR = 0.14
G_CAP = 0.50

PROFILES = {
    "p01": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p02": dict(mode="usd_tier", H=9, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p03": dict(mode="usd_tier", H=12, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p04": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=1, shift_h=0, sign=1, s2="zero", leg="both"),
    "p05": dict(mode="price_spread", H=6, venues=(), vmode="none", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p06": dict(mode="price_spread", H=9, venues=(), vmode="none", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p07": dict(mode="price_spread", H=12, venues=(), vmode="none", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p08": dict(mode="price_spread", H=6, venues=(), vmode="none", delay=0, shift_h=0, sign=-1, s2="zero", leg="both"),
    "p09": dict(mode="metrics_taker", H=6, venues=(), vmode="none", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p10": dict(mode="metrics_global", H=6, venues=(), vmode="none", delay=0, shift_h=0, sign=-1, s2="zero", leg="both"),
    "p11": dict(mode="exact_ticket", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p12": dict(mode="count_geom", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p13": dict(mode="usd_flow", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p14": dict(mode="cnt_flow", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p15": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=-1, s2="zero", leg="both"),
    "p16": dict(mode="usd_tier_orth", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p17": dict(mode="usd_tier_lam_orth", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p18": dict(mode="whale_only", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p19": dict(mode="retail_only", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p20": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="median", leg="both"),
    "p21": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=4, sign=1, s2="zero", leg="both"),
    "p22": dict(mode="usd_tier_oi_overhang", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p23": dict(mode="usd_tier_oi_delev", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p24": dict(mode="usd_tier", H=6, venues=("binance_perp_stable",), vmode="solo", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p25": dict(mode="usd_tier", H=6, venues=("bybit_perp_coin",), vmode="solo", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p26": dict(mode="usd_tier", H=6, venues=("okx_perp_coin",), vmode="solo", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p27": dict(mode="usd_tier", H=6, venues=NO_BYBIT, vmode="no_bybit_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p28": dict(mode="usd_tier", H=6, venues=COIN2, vmode="coin2_only", delay=0, shift_h=0, sign=1, s2="zero", leg="both"),
    "p29": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="eth_only"),
    "p30": dict(mode="usd_tier", H=6, venues=CORE3, vmode="core3_50_50", delay=0, shift_h=0, sign=1, s2="zero", leg="btc_only"),
}


def _index_to_ms(idx):
    if isinstance(idx, pd.DatetimeIndex):
        dt = idx.tz_convert("UTC") if idx.tz is not None else idx
        ai = dt.asi8
        if ai.size == 0:
            return np.empty(0, dtype=np.int64)
        med = int(np.median(np.abs(ai)))
        if med > 10_000_000_000_000_000:
            return (ai // 1_000_000).astype(np.int64)
        if med > 100_000_000_000_000:
            return (ai // 1_000).astype(np.int64)
        if 0 < med < 100_000_000_000:
            return (ai * 1_000).astype(np.int64)
        return ai.astype(np.int64)
    pidx = pd.Index(idx)
    if pidx.size == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(pidx.dtype, np.dtype) and np.issubdtype(pidx.dtype, np.integer):
        ai = pidx.to_numpy(dtype=np.int64)
        med = int(np.median(np.abs(ai)))
        if med > 10_000_000_000_000_000:
            return (ai // 1_000_000).astype(np.int64)
        if med > 100_000_000_000_000:
            return (ai // 1_000).astype(np.int64)
        if 0 < med < 100_000_000_000:
            return (ai * 1_000).astype(np.int64)
        return ai.astype(np.int64)
    arr = pd.to_numeric(pidx, errors="coerce").to_numpy(dtype=np.float64)
    fin = arr[np.isfinite(arr)]
    med = float(np.median(np.abs(fin))) if fin.size else 0.0
    if med > 1e16:
        return np.rint(arr / 1_000_000.0).astype(np.int64)
    if med > 1e14:
        return np.rint(arr / 1_000.0).astype(np.int64)
    if 0.0 < med < 1e11:
        return np.rint(arr * 1_000.0).astype(np.int64)
    return np.rint(arr).astype(np.int64)


def _block_cid(ts_ms, shift_ms):
    return (ts_ms - shift_ms - 1) // BLOCK_MS + 1


def _exp_smooth_w90(arr_ext, w_kern, w_tot, span, mean_ok_w90):
    fin = np.isfinite(arr_ext).astype(np.float64)
    vals = np.where(fin > 0.0, arr_ext, 0.0)
    num = np.convolve(vals, w_kern, mode="valid")
    den = np.convolve(fin, w_kern, mode="valid")
    cur_ok = mean_ok_w90 & (fin[span:] > 0.0) & (den >= 0.50 * w_tot)
    return np.where(cur_ok, num / np.where(cur_ok, den, 1.0), np.nan)


def _is_stuck_nonzero(arr, tail_len, sc_ref):
    fin = arr[np.isfinite(arr)]
    tr = fin[max(0, fin.size - tail_len):]
    if tr.size < 2:
        return False
    m = float(np.mean(tr))
    if abs(m) <= 1e-9:
        return False
    return float(np.ptp(tr)) <= 1e-12 * max(abs(m), sc_ref)


def _is_stuck_any(arr, tail_len, sc_ref):
    fin = arr[np.isfinite(arr)]
    tr = fin[max(0, fin.size - tail_len):]
    if tr.size < 2:
        return False
    m = float(np.mean(tr))
    return float(np.ptp(tr)) <= 1e-12 * max(abs(m), sc_ref, 1e-30)


def _mad_safe_scale(vals):
    if vals.size == 0:
        return np.nan, np.nan
    med_abs = float(np.median(np.abs(vals)))
    sd = float(np.std(vals, ddof=1)) if vals.size >= 2 else 0.0
    return max(1.4826 * med_abs, 0.5 * sd), sd


def _quorum_ok(vlist, vmode):
    if vmode == "core3_50_50":
        return len(vlist) >= 2
    if vmode == "no_bybit_50_50":
        return len(vlist) >= 2
    if vmode in ("solo", "coin2_only"):
        return len(vlist) >= 1
    return False


def _pool_weights(vlist, vmode):
    if vmode in ("core3_50_50", "no_bybit_50_50"):
        coins = [v for v in vlist if v != "binance_perp_stable"]
        if ("binance_perp_stable" in vlist) and (len(coins) >= 1):
            w = {"binance_perp_stable": 0.5}
            for c in coins:
                w[c] = 0.5 / float(len(coins))
            return w
        if len(coins) >= 2:
            return {c: 1.0 / float(len(coins)) for c in coins}
        return {}
    if vmode in ("solo", "coin2_only") and len(vlist) >= 1:
        return {v: 1.0 / float(len(vlist)) for v in vlist}
    return {}


def _select_homogeneous_pool(live_dict, vmode, min_req_hom):
    cand = list(live_dict.keys())
    if _quorum_ok(cand, vmode):
        hom = np.all(np.vstack([np.isfinite(live_dict[v]) for v in cand]), axis=0)
        if hom[-1] and int(np.sum(hom)) >= min_req_hom:
            return cand, hom
    if vmode == "core3_50_50" and len(cand) == 3:
        best_pair, best_hom, best_cnt = None, None, -1
        for pair in (
            ("binance_perp_stable", "okx_perp_coin"),
            ("binance_perp_stable", "bybit_perp_coin"),
            ("bybit_perp_coin", "okx_perp_coin"),
        ):
            hom_p = np.isfinite(live_dict[pair[0]]) & np.isfinite(live_dict[pair[1]])
            cnt_p = int(np.sum(hom_p))
            if hom_p[-1] and cnt_p >= min_req_hom and cnt_p > best_cnt:
                best_pair, best_hom, best_cnt = list(pair), hom_p, cnt_p
        if best_pair is not None:
            return best_pair, best_hom
    if vmode == "coin2_only" and len(cand) == 2:
        best_v, best_hom, best_cnt = None, None, -1
        for v in ("okx_perp_coin", "bybit_perp_coin"):
            if v in live_dict:
                hom_v = np.isfinite(live_dict[v])
                cnt_v = int(np.sum(hom_v))
                if hom_v[-1] and cnt_v >= min_req_hom and cnt_v > best_cnt:
                    best_v, best_hom, best_cnt = [v], hom_v, cnt_v
        if best_v is not None:
            return best_v, best_hom
    return None, None


def _compute_dense_1h_risk(bar_ts_ms, close_btc, close_eth):
    t0, t1 = int(bar_ts_ms[0]), int(bar_ts_ms[-1])
    n_h = (t1 - t0) // BAR_MS + 1
    d_btc = np.full(n_h, np.nan, dtype=np.float64)
    d_eth = np.full(n_h, np.nan, dtype=np.float64)
    h_idx = ((bar_ts_ms - t0) // BAR_MS).astype(np.int64)
    d_btc[h_idx] = np.where(np.isfinite(close_btc) & (close_btc > 0.0), close_btc, np.nan)
    d_eth[h_idx] = np.where(np.isfinite(close_eth) & (close_eth > 0.0), close_eth, np.nan)
    r_btc = np.full(n_h, np.nan, dtype=np.float64)
    r_eth = np.full(n_h, np.nan, dtype=np.float64)
    ok_b = np.isfinite(d_btc[1:]) & np.isfinite(d_btc[:-1]) & (d_btc[1:] > 0.0) & (d_btc[:-1] > 0.0)
    ok_e = np.isfinite(d_eth[1:]) & np.isfinite(d_eth[:-1]) & (d_eth[1:] > 0.0) & (d_eth[:-1] > 0.0)
    rb = np.where(ok_b, np.log(np.where(ok_b, d_btc[1:] / np.where(ok_b, d_btc[:-1], 1.0), 1.0)), np.nan)
    re = np.where(ok_e, np.log(np.where(ok_e, d_eth[1:] / np.where(ok_e, d_eth[:-1], 1.0), 1.0)), np.nan)
    rb = np.where(np.abs(rb) <= 1.0, rb, np.nan)
    re = np.where(np.abs(re) <= 1.0, re, np.nan)
    r_btc[1:], r_eth[1:] = rb, re
    j_ok = np.isfinite(r_btc) & np.isfinite(r_eth)
    jb = np.where(j_ok, r_btc, 0.0)
    je = np.where(j_ok, r_eth, 0.0)
    cs_n = np.concatenate(([0.0], np.cumsum(j_ok.astype(np.float64))))
    cs_b = np.concatenate(([0.0], np.cumsum(jb)))
    cs_e = np.concatenate(([0.0], np.cumsum(je)))
    cs_bb = np.concatenate(([0.0], np.cumsum(jb * jb)))
    cs_be = np.concatenate(([0.0], np.cumsum(jb * je)))
    cs_ee = np.concatenate(([0.0], np.cumsum(je * je)))
    idx_e = np.arange(1, n_h + 1, dtype=np.int64)
    idx_s = np.maximum(0, idx_e - 1440)
    cnt = cs_n[idx_e] - cs_n[idx_s]
    sb = cs_b[idx_e] - cs_b[idx_s]
    se = cs_e[idx_e] - cs_e[idx_s]
    sbb = cs_bb[idx_e] - cs_bb[idx_s]
    sbe = cs_be[idx_e] - cs_be[idx_s]
    ok = cnt >= 720.0
    cnt_safe = np.where(ok, cnt, 2.0)
    var_b = np.where(ok, (sbb - (sb * sb) / cnt_safe) / (cnt_safe - 1.0), np.nan)
    cov_eb = np.where(ok, (sbe - (sb * se) / cnt_safe) / (cnt_safe - 1.0), np.nan)
    valid_b = ok & np.isfinite(var_b) & np.isfinite(cov_eb) & (var_b > 1e-12) & (cov_eb > 0.0)
    beta_1h = np.where(valid_b, np.clip(cov_eb / np.where(valid_b, var_b, 1.0), 0.50, 2.00), np.nan)
    return t0, n_h, h_idx, d_btc, d_eth, r_btc, r_eth, beta_1h, (cs_n, cs_b, cs_e, cs_bb, cs_be, cs_ee)


def _spread_sigma_eff(hi, u_eth, u_btc, cs_tuple):
    cs_n, cs_b, cs_e, cs_bb, cs_be, cs_ee = cs_tuple
    sigs = []
    for win, min_c in ((120, 60.0), (480, 240.0)):
        if hi + 1 < win:
            return np.nan
        i1, i0 = hi + 1, hi + 1 - win
        cnt = cs_n[i1] - cs_n[i0]
        if cnt < min_c:
            return np.nan
        sb = cs_b[i1] - cs_b[i0]
        se = cs_e[i1] - cs_e[i0]
        sbb = cs_bb[i1] - cs_bb[i0]
        sbe = cs_be[i1] - cs_be[i0]
        see = cs_ee[i1] - cs_ee[i0]
        s1 = u_eth * se + u_btc * sb
        s2 = (u_eth * u_eth) * see + 2.0 * u_eth * u_btc * sbe + (u_btc * u_btc) * sbb
        var = max(0.0, (s2 - (s1 * s1) / cnt) / (cnt - 1.0))
        sigs.append(float(np.sqrt(var * 8760.0)))
    return max(sigs[0], sigs[1])


def _price_flat_24h(hi, d_btc, d_eth):
    if hi + 1 < 24:
        return False
    for arr in (d_btc, d_eth):
        sl = arr[hi + 1 - 24 : hi + 1]
        fin = sl[np.isfinite(sl) & (sl > 0.0)]
        if fin.size < 2:
            return True
        med_p = float(np.median(fin))
        if (med_p <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * med_p):
            return True
    return False


def _map_cat_or_obj(series, mapper):
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        lut = np.full(len(cats) + 1, -1, dtype=np.int8)
        for idx_u, x in enumerate(cats):
            val = mapper(x)
            if val is not None:
                lut[idx_u + 1] = val
        codes = series.cat.codes.to_numpy(dtype=np.int64)
        return lut[codes + 1]
    codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(len(uniques) + 1, -1, dtype=np.int8)
    for idx_u, x in enumerate(uniques):
        val = mapper(x)
        if val is not None:
            lut[idx_u + 1] = val
    return lut[codes + 1]


def _parse_float_and_bad(series):
    dt = series.dtype
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.floating):
        arr = series.to_numpy(dtype=np.float64)
        return arr, np.isinf(arr)
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.integer):
        arr = series.to_numpy(dtype=np.float64)
        return arr, np.zeros(arr.size, dtype=bool)
    arr = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64)
    bad = (series.notna().to_numpy(dtype=bool) & np.isnan(arr)) | np.isinf(arr)
    return arr, bad


def _parse_ts_valid_range(av_s, ts_s, max_close_ms):
    av_dt, ts_dt = av_s.dtype, ts_s.dtype
    if (
        isinstance(av_dt, np.dtype)
        and np.issubdtype(av_dt, np.integer)
        and isinstance(ts_dt, np.dtype)
        and np.issubdtype(ts_dt, np.integer)
    ):
        av = av_s.to_numpy(dtype=np.int64)
        ts = ts_s.to_numpy(dtype=np.int64)
        m_ts = (av > 0) & (av <= max_close_ms)
        return av[m_ts], ts[m_ts], m_ts
    av_n = pd.to_numeric(av_s, errors="coerce").to_numpy(dtype=np.float64)
    ts_n = pd.to_numeric(ts_s, errors="coerce").to_numpy(dtype=np.float64)
    m_ts = np.isfinite(av_n) & np.isfinite(ts_n) & (av_n > 0.0) & (av_n <= float(max_close_ms))
    return av_n[m_ts].astype(np.int64), ts_n[m_ts].astype(np.int64), m_ts


def _ingest_hb_liquidation(raw_df, venues, need_counts, bar_close_ms, cid0, n_blocks, block_has_close, block_start_ms, block_close_ms, shift_ms, raw_start_ms):
    out = {}
    keys = ("S_U", "L_U", "S_ZU", "L_ZU", "S_N", "L_N", "S_ZN", "L_ZN") if need_counts else ("S_U", "L_U", "S_ZU", "L_ZU")
    for v in venues:
        for sym in SYMBOLS:
            out[(sym, v)] = {k: np.full(n_blocks, np.nan, dtype=np.float64) for k in keys}
    if raw_df is None or len(raw_df) == 0 or len(venues) == 0:
        return out
    if need_counts and (("long_count" not in raw_df.columns) or ("short_count" not in raw_df.columns)):
        return out

    sym_lookup = {"BTCUSDT": 0, "ETHUSDT": 1}
    ven_lookup = {v: idx_v for idx_v, v in enumerate(venues)}

    def _map_sym(x):
        if pd.isna(x):
            return None
        return sym_lookup.get(str(x).strip())

    def _map_ex(x):
        if pd.isna(x):
            return None
        return ven_lookup.get(str(x).strip())

    def _map_var(x):
        if pd.isna(x):
            return None
        s = str(x).strip()
        if s.endswith(".0"):
            s = s[:-2]
        if s in ("1", "2", "3", "4", "5", "6", "7"):
            return int(s)
        return None

    sym_all = _map_cat_or_obj(raw_df["symbol"], _map_sym)
    ex_all = _map_cat_or_obj(raw_df["exchange"], _map_ex)
    var_all = _map_cat_or_obj(raw_df["variant"], _map_var)
    m_keep = (sym_all >= 0) & (ex_all >= 0) & (var_all >= 1)
    if not np.any(m_keep):
        return out
    all_kept = bool(np.all(m_keep))
    if all_kept:
        keep_idx = None
        av_s, ts_s = raw_df["available_ts"], raw_df["ts"]
    else:
        keep_idx = np.flatnonzero(m_keep)
        av_s, ts_s = raw_df["available_ts"].iloc[keep_idx], raw_df["ts"].iloc[keep_idx]

    av, ts, m_ts = _parse_ts_valid_range(av_s, ts_s, int(bar_close_ms[-1]))
    if av.size == 0:
        return out
    pos_raw = np.searchsorted(bar_close_ms, av, side="left")
    in_b = pos_raw < bar_close_ms.size
    pos = np.minimum(pos_raw, bar_close_ms.size - 1)
    cid_av = _block_cid(av, shift_ms)
    cid_bar = _block_cid(bar_close_ms[pos], shift_ms)
    bi = (cid_av - cid0).astype(np.int64)
    m_blk = in_b & (cid_bar == cid_av) & (bi >= 0) & (bi < n_blocks)
    m_blk &= block_has_close[np.clip(bi, 0, n_blocks - 1)]
    if not np.any(m_blk):
        return out

    if all_kept and (av.size == len(raw_df)) and bool(np.all(m_blk)):
        fin_idx = None
    else:
        idx_ts = np.flatnonzero(m_ts) if keep_idx is None else keep_idx[m_ts]
        fin_idx = idx_ts[m_blk]
        av, ts, bi = av[m_blk], ts[m_blk], bi[m_blk]

    if fin_idx is None:
        sym_c = sym_all
        ex_c = ex_all
        var_c = var_all.astype(np.int64)
        ll_s = raw_df["long_liquidation"]
        sl_s = raw_df["short_liquidation"]
    else:
        sym_c = sym_all[fin_idx]
        ex_c = ex_all[fin_idx]
        var_c = var_all[fin_idx].astype(np.int64)
        ll_s = raw_df["long_liquidation"].iloc[fin_idx]
        sl_s = raw_df["short_liquidation"].iloc[fin_idx]

    ll_n, bad_ll = _parse_float_and_bad(ll_s)
    sl_n, bad_sl = _parse_float_and_bad(sl_s)
    bad = bad_ll | bad_sl
    if need_counts:
        lc_s = raw_df["long_count"] if fin_idx is None else raw_df["long_count"].iloc[fin_idx]
        sc_s = raw_df["short_count"] if fin_idx is None else raw_df["short_count"].iloc[fin_idx]
        lc_n, bad_lc = _parse_float_and_bad(lc_s)
        sc_n, bad_sc = _parse_float_and_bad(sc_s)
        bad = bad | bad_lc | bad_sc | (lc_n < 0.0) | (sc_n < 0.0)

    for vi, v in enumerate(venues):
        mv = ex_c == vi
        if not np.any(mv):
            continue
        for si, sym in enumerate(SYMBOLS):
            ms = mv & (sym_c == si)
            if not np.any(ms):
                continue
            b_sub = bi[ms].astype(np.int64)
            corrupt_blk = np.bincount(b_sub, weights=bad[ms].astype(np.float64), minlength=n_blocks)
            ok_row = corrupt_blk[b_sub] == 0.0
            if not np.any(ok_row):
                continue
            b_ok = b_sub[ok_row]
            var_ok = var_c[ms][ok_row]
            av_ok = av[ms][ok_row]
            ts_ok = ts[ms][ok_row]
            ll_ok = np.abs(np.nan_to_num(ll_n[ms][ok_row], nan=0.0))
            sl_ok = np.abs(np.nan_to_num(sl_n[ms][ok_row], nan=0.0))
            if need_counts:
                lc_ok = np.nan_to_num(lc_n[ms][ok_row], nan=0.0)
                sc_ok = np.nan_to_num(sc_n[ms][ok_row], nan=0.0)
            is_fast = (av_ok.size <= 1) or bool(
                np.all((av_ok[:-1] < av_ok[1:]) | ((av_ok[:-1] == av_ok[1:]) & (var_ok[:-1] < var_ok[1:])))
            )
            if not is_fast:
                order = np.lexsort((ts_ok, var_ok, av_ok))
                b_ok, var_ok, av_ok = b_ok[order], var_ok[order], av_ok[order]
                ll_ok, sl_ok = ll_ok[order], sl_ok[order]
                keep = np.ones(av_ok.size, dtype=bool)
                keep[:-1] = (av_ok[:-1] != av_ok[1:]) | (var_ok[:-1] != var_ok[1:])
                b_ok, var_ok, av_ok = b_ok[keep], var_ok[keep], av_ok[keep]
                ll_ok, sl_ok = ll_ok[keep], sl_ok[keep]
                if need_counts:
                    lc_ok = lc_ok[order][keep]
                    sc_ok = sc_ok[order][keep]
            mkey = (b_ok << 26) | (av_ok - block_start_ms[b_ok])
            u_mkey = mkey[np.concatenate(([True], mkey[1:] != mkey[:-1]))]
            min_cnt = np.bincount((u_mkey >> 26).astype(np.int64), minlength=n_blocks)
            valid_blk = block_has_close & (corrupt_blk == 0.0) & (min_cnt >= 240) & (block_close_ms >= raw_start_ms)
            z_b = (var_ok - 4.0).astype(np.float64)
            rec = out[(sym, v)]
            rec["S_U"] = np.where(valid_blk, np.bincount(b_ok, weights=sl_ok, minlength=n_blocks), np.nan)
            rec["L_U"] = np.where(valid_blk, np.bincount(b_ok, weights=ll_ok, minlength=n_blocks), np.nan)
            rec["S_ZU"] = np.where(valid_blk, np.bincount(b_ok, weights=sl_ok * z_b, minlength=n_blocks), np.nan)
            rec["L_ZU"] = np.where(valid_blk, np.bincount(b_ok, weights=ll_ok * z_b, minlength=n_blocks), np.nan)
            if need_counts:
                rec["S_N"] = np.where(valid_blk, np.bincount(b_ok, weights=sc_ok, minlength=n_blocks), np.nan)
                rec["L_N"] = np.where(valid_blk, np.bincount(b_ok, weights=lc_ok, minlength=n_blocks), np.nan)
                rec["S_ZN"] = np.where(valid_blk, np.bincount(b_ok, weights=sc_ok * z_b, minlength=n_blocks), np.nan)
                rec["L_ZN"] = np.where(valid_blk, np.bincount(b_ok, weights=lc_ok * z_b, minlength=n_blocks), np.nan)
    return out


def _ingest_hb_oi(raw_df, venues, bar_close_ms, cid0, n_blocks, block_has_close, block_close_ms, shift_ms, raw_start_ms):
    out = {
        (sym, v): dict(delta_o=np.full(n_blocks, np.nan, dtype=np.float64), frozen=np.zeros(n_blocks, dtype=bool))
        for v in venues
        for sym in SYMBOLS
    }
    if raw_df is None or len(raw_df) == 0 or len(venues) == 0:
        return out

    sym_lookup = {"BTCUSDT": 0, "ETHUSDT": 1}
    ven_lookup = {v: idx_v for idx_v, v in enumerate(venues)}

    def _map_sym(x):
        if pd.isna(x):
            return None
        return sym_lookup.get(str(x).strip())

    def _map_ex(x):
        if pd.isna(x):
            return None
        return ven_lookup.get(str(x).strip())

    def _map_var(x):
        if pd.isna(x):
            return None
        return 1 if str(x).strip() == "none" else None

    sym_all = _map_cat_or_obj(raw_df["symbol"], _map_sym)
    ex_all = _map_cat_or_obj(raw_df["exchange"], _map_ex)
    var_all = _map_cat_or_obj(raw_df["variant"], _map_var)
    m_keep = (sym_all >= 0) & (ex_all >= 0) & (var_all == 1)
    if not np.any(m_keep):
        return out
    all_kept = bool(np.all(m_keep))
    if all_kept:
        keep_idx = None
        av_s, ts_s = raw_df["available_ts"], raw_df["ts"]
    else:
        keep_idx = np.flatnonzero(m_keep)
        av_s, ts_s = raw_df["available_ts"].iloc[keep_idx], raw_df["ts"].iloc[keep_idx]

    av, ts, m_ts = _parse_ts_valid_range(av_s, ts_s, int(bar_close_ms[-1]))
    if av.size == 0:
        return out
    pos_raw = np.searchsorted(bar_close_ms, av, side="left")
    in_b = pos_raw < bar_close_ms.size
    pos = np.minimum(pos_raw, bar_close_ms.size - 1)
    cid_av = _block_cid(av, shift_ms)
    bi = (cid_av - cid0).astype(np.int64)
    m_blk = in_b & (_block_cid(bar_close_ms[pos], shift_ms) == cid_av) & (bi >= 0) & (bi < n_blocks)
    m_blk &= block_has_close[np.clip(bi, 0, n_blocks - 1)]
    if not np.any(m_blk):
        return out

    if all_kept and (av.size == len(raw_df)) and bool(np.all(m_blk)):
        fin_idx = None
    else:
        idx_ts = np.flatnonzero(m_ts) if keep_idx is None else keep_idx[m_ts]
        fin_idx = idx_ts[m_blk]
        av, ts, bi = av[m_blk], ts[m_blk], bi[m_blk]

    if fin_idx is None:
        sym_c = sym_all
        ex_c = ex_all
        cl_s = raw_df["close"]
    else:
        sym_c = sym_all[fin_idx]
        ex_c = ex_all[fin_idx]
        cl_s = raw_df["close"].iloc[fin_idx]

    cl_n, bad_cl = _parse_float_and_bad(cl_s)
    bad = bad_cl | (cl_n <= 0.0)

    for vi, v in enumerate(venues):
        mv = ex_c == vi
        if not np.any(mv):
            continue
        for si, sym in enumerate(SYMBOLS):
            ms = mv & (sym_c == si)
            if not np.any(ms):
                continue
            b_sub = bi[ms].astype(np.int64)
            corrupt = np.bincount(b_sub, weights=bad[ms].astype(np.float64), minlength=n_blocks)
            cl_ms = cl_n[ms]
            ok = (corrupt[b_sub] == 0.0) & np.isfinite(cl_ms) & (cl_ms > 0.0)
            if not np.any(ok):
                continue
            b_ok, av_ok, ts_ok, cl_ok = b_sub[ok], av[ms][ok], ts[ms][ok], cl_ms[ok]
            is_fast = (av_ok.size <= 1) or bool(np.all(av_ok[:-1] < av_ok[1:]))
            if not is_fast:
                ord_i = np.lexsort((ts_ok, av_ok))
                b_ok, av_ok, cl_ok = b_ok[ord_i], av_ok[ord_i], cl_ok[ord_i]
                kp = np.ones(av_ok.size, dtype=bool)
                kp[:-1] = av_ok[:-1] != av_ok[1:]
                b_ok, av_ok, cl_ok = b_ok[kp], av_ok[kp], cl_ok[kp]
            if b_ok.size > 1 and not bool(np.all(b_ok[:-1] <= b_ok[1:])):
                ord_b = np.argsort(b_ok, kind="mergesort")
                b_ok, av_ok, cl_ok = b_ok[ord_b], av_ok[ord_b], cl_ok[ord_b]
            ub, starts, cnts = np.unique(b_ok, return_index=True, return_counts=True)
            ser = np.full(n_blocks, np.nan, dtype=np.float64)
            froz = np.zeros(n_blocks, dtype=bool)
            for blk, st, ct in zip(ub, starts, cnts):
                if (ct < 48) or (block_close_ms[blk] < raw_start_ms):
                    continue
                sl_c = cl_ok[st : st + ct]
                med_c = float(np.median(sl_c))
                if float(np.ptp(sl_c)) <= 1e-12 * max(med_c, 1e-30):
                    froz[blk] = True
                    continue
                sl_t = av_ok[st : st + ct]
                b_end = int(block_close_ms[blk])
                b_beg = b_end - BLOCK_MS
                first_w = sl_c[(sl_t > b_beg) & (sl_t <= b_beg + 900_000)][:5]
                last_all = sl_c[(sl_t > b_end - 900_000) & (sl_t <= b_end)]
                last_w = last_all[max(0, last_all.size - 5):]
                if first_w.size >= 1 and last_w.size >= 1:
                    d_o = float(np.log(np.median(last_w) / np.median(first_w)))
                    if np.isfinite(d_o) and abs(d_o) <= 1.0:
                        ser[blk] = d_o
            run = 0
            for k in range(n_blocks):
                if np.isfinite(ser[k]) and abs(ser[k]) <= 1e-12:
                    run += 1
                    if run >= 3:
                        froz[k] = True
                        ser[k] = np.nan
                else:
                    run = 0
            froz[block_close_ms < raw_start_ms] = False
            out[(sym, v)] = dict(delta_o=ser, frozen=froz)
    return out


def _ingest_metrics_8h(ctx, col_name, bar_close_ms, cid0, n_blocks, block_has_close, shift_ms, raw_start_ms, block_close_ms):
    out = {}
    m_df = ctx.metric(col_name)
    bi = (_block_cid(bar_close_ms, shift_ms) - cid0).astype(np.int64)
    m_b = (bi >= 0) & (bi < n_blocks)
    for sym in SYMBOLS:
        ser = np.full(n_blocks, np.nan, dtype=np.float64)
        if m_df is not None and sym in m_df.columns:
            s = m_df[sym].reindex(ctx.index)
            num, bad_n = _parse_float_and_bad(s)
            bad = bad_n | (num <= 0.0) | (num > 1000.0)
            corrupt = np.bincount(bi[m_b], weights=bad[m_b].astype(np.float64), minlength=n_blocks)
            ok = m_b & np.isfinite(num) & (num > 0.0) & (num <= 1000.0)
            cnt = np.bincount(bi[ok], minlength=n_blocks)
            sums = np.bincount(bi[ok], weights=np.log(num[ok]), minlength=n_blocks)
            valid = block_has_close & (corrupt == 0.0) & (cnt >= 2) & (block_close_ms >= raw_start_ms)
            ser = np.where(valid, sums / np.where(valid, cnt, 1.0), np.nan)
        out[sym] = ser
    return out


def _eval_venue_signal(mode, sym_rec, oi_ext, oi_froz_ext, r8_ext, eval_mask_w90, H, need_counts, min_req_v):
    S_U = sym_rec["S_U"]
    L_U = sym_rec["L_U"]
    tot_u = S_U + L_U
    fin_ext = np.isfinite(S_U) & np.isfinite(L_U)
    if need_counts:
        S_N, L_N = sym_rec["S_N"], sym_rec["L_N"]
        tot_n = S_N + L_N
        fin_ext = fin_ext & np.isfinite(S_N) & np.isfinite(L_N)
    w90_slice = slice(3 * H, 3 * H + W90)
    fin_90 = fin_ext[w90_slice] & eval_mask_w90
    if (not fin_ext[-1]) or (not eval_mask_w90[-1]) or (int(np.sum(fin_90)) < min_req_v):
        return False, False, None
    pos_90 = fin_90 & (tot_u[w90_slice] > 0.0)
    if need_counts:
        pos_90 = pos_90 & (tot_n[w90_slice] > 0.0)
    if int(np.sum(pos_90)) < 20:
        return True, False, None
    tu_90 = tot_u[w90_slice]
    tu_p = tu_90[pos_90]
    med_u = float(np.median(tu_p))
    if (not np.isfinite(med_u)) or (med_u <= 0.0):
        return True, False, None

    if mode in ("usd_tier", "usd_tier_orth", "usd_tier_lam_orth", "whale_only", "retail_only", "usd_tier_oi_overhang", "usd_tier_oi_delev"):
        U0 = 0.5 * med_u
        szu_p = sym_rec["S_ZU"][w90_slice][pos_90]
        lzu_p = sym_rec["L_ZU"][w90_slice][pos_90]
        w_cap_p = np.minimum(tu_p, 5.0 * med_u)
        tier_p = (szu_p + lzu_p) / tu_p
        w_sum = float(np.sum(w_cap_p))
        if (not np.isfinite(w_sum)) or (w_sum <= 0.0):
            return True, False, None
        mu0 = float(np.sum(w_cap_p * tier_p) / w_sum)
        if not np.isfinite(mu0):
            return True, False, None
        D_S = np.where(fin_ext, (np.where(fin_ext, sym_rec["S_ZU"], 0.0) + U0 * mu0) / np.where(fin_ext, S_U + U0, 1.0), np.nan)
        D_L = np.where(fin_ext, (np.where(fin_ext, sym_rec["L_ZU"], 0.0) + U0 * mu0) / np.where(fin_ext, L_U + U0, 1.0), np.nan)
        A_parent = D_S - D_L
        if mode == "whale_only":
            A_raw = np.maximum(D_S - mu0, 0.0) - np.maximum(D_L - mu0, 0.0)
        elif mode == "retail_only":
            A_raw = np.minimum(D_S - mu0, 0.0) - np.minimum(D_L - mu0, 0.0)
        else:
            A_raw = A_parent
    elif mode == "exact_ticket":
        tn_p = tot_n[w90_slice][pos_90]
        med_n = float(np.median(tn_p))
        if (not np.isfinite(med_n)) or (med_n <= 0.0):
            return True, False, None
        C0 = max(0.5 * med_n, 1.0)
        cf_p = np.minimum(1.0, (5.0 * med_n) / tn_p)
        den_n = float(np.sum(tn_p * cf_p))
        if (not np.isfinite(den_n)) or (den_n <= 0.0):
            return True, False, None
        T0 = float(np.sum(tu_p * cf_p) / den_n)
        if (not np.isfinite(T0)) or (T0 <= 0.0):
            return True, False, None
        hat_TS = np.where(fin_ext, (np.where(fin_ext, S_U, 0.0) + C0 * T0) / np.where(fin_ext, S_N + C0, 1.0), np.nan)
        hat_TL = np.where(fin_ext, (np.where(fin_ext, L_U, 0.0) + C0 * T0) / np.where(fin_ext, L_N + C0, 1.0), np.nan)
        A_raw = np.where(fin_ext, np.log(np.where(fin_ext, hat_TS, 1.0) / np.where(fin_ext, hat_TL, 1.0)), np.nan)
        A_parent = A_raw
    elif mode == "count_geom":
        tn_p = tot_n[w90_slice][pos_90]
        med_n = float(np.median(tn_p))
        if (not np.isfinite(med_n)) or (med_n <= 0.0):
            return True, False, None
        C0 = max(0.5 * med_n, 1.0)
        cf_p = np.minimum(1.0, (5.0 * med_n) / tn_p)
        den_n = float(np.sum(tn_p * cf_p))
        if (not np.isfinite(den_n)) or (den_n <= 0.0):
            return True, False, None
        szn_p = sym_rec["S_ZN"][w90_slice][pos_90]
        lzn_p = sym_rec["L_ZN"][w90_slice][pos_90]
        mu0_c = float(np.sum((szn_p + lzn_p) * cf_p) / den_n)
        if not np.isfinite(mu0_c):
            return True, False, None
        G_S = np.where(fin_ext, (np.where(fin_ext, sym_rec["S_ZN"], 0.0) + C0 * mu0_c) / np.where(fin_ext, S_N + C0, 1.0), np.nan)
        G_L = np.where(fin_ext, (np.where(fin_ext, sym_rec["L_ZN"], 0.0) + C0 * mu0_c) / np.where(fin_ext, L_N + C0, 1.0), np.nan)
        A_raw = G_S - G_L
        A_parent = A_raw
    elif mode == "usd_flow":
        A_raw = np.where(fin_ext, np.log1p(np.where(fin_ext, S_U, 0.0) / med_u) - np.log1p(np.where(fin_ext, L_U, 0.0) / med_u), np.nan)
        A_parent = A_raw
    elif mode == "cnt_flow":
        tn_p = tot_n[w90_slice][pos_90]
        med_n = float(np.median(tn_p))
        if (not np.isfinite(med_n)) or (med_n <= 0.0):
            return True, False, None
        A_raw = np.where(fin_ext, np.log1p(np.where(fin_ext, S_N, 0.0) / med_n) - np.log1p(np.where(fin_ext, L_N, 0.0) / med_n), np.nan)
        A_parent = A_raw
    else:
        return False, False, None

    w_oi = None
    if mode in ("usd_tier_oi_overhang", "usd_tier_oi_delev"):
        if oi_froz_ext is not None and bool(oi_froz_ext[-1]):
            return True, False, None
        j_oi = fin_90 & np.isfinite(oi_ext[w90_slice]) & np.isfinite(r8_ext[w90_slice])
        if (not np.isfinite(oi_ext[-1])) or (not np.isfinite(r8_ext[-1])) or (int(np.sum(j_oi)) < min_req_v):
            return False, False, None
        idx_j = np.flatnonzero(j_oi)
        r_j = r8_ext[w90_slice][idx_j]
        o_j = oi_ext[w90_slice][idx_j]
        t_j = tu_90[idx_j]
        k_calm = int(np.floor(0.75 * idx_j.size))
        if k_calm < 60:
            return False, False, None
        calm_ord = np.lexsort((idx_j, t_j))[:k_calm]
        rc, oc = r_j[calm_ord], o_j[calm_ord]
        var_rc = float(np.var(rc, ddof=1))
        if (not np.isfinite(var_rc)) or (var_rc <= 1e-10):
            return True, False, None
        rm_c, om_c = float(np.mean(rc)), float(np.mean(oc))
        cov_ro = float(np.cov(rc, oc, ddof=1)[0, 1])
        beta_r = float(np.clip(cov_ro / var_rc, -2.0, 2.0))
        m_or = np.isfinite(oi_ext) & np.isfinite(r8_ext)
        y1 = np.where(m_or, (np.where(m_or, oi_ext, 0.0) - om_c) - beta_r * (np.where(m_or, r8_ext, 0.0) - rm_c), np.nan)
        y1_j = y1[w90_slice][idx_j]
        pos_tj = t_j[t_j > 0.0]
        if pos_tj.size >= 10:
            q75_p = float(np.quantile(pos_tj, 0.75))
            hm = (t_j > 0.0) & (t_j >= q75_p)
            if int(np.sum(hm)) >= 10:
                rho_hm = t_j[hm] / med_u
                beta_rho = min(0.0, float(np.median(y1_j[hm] / rho_hm)))
            else:
                beta_rho = 0.0
        else:
            beta_rho = 0.0
        rho_ext = np.where(fin_ext, np.where(fin_ext, tot_u, 0.0) / med_u, np.nan)
        m_eo = np.isfinite(y1) & np.isfinite(rho_ext)
        e_o = np.where(m_eo, np.where(m_eo, y1, 0.0) - np.maximum(beta_rho * np.where(m_eo, rho_ext, 0.0), -0.70), np.nan)
        e_j = e_o[w90_slice][idx_j]
        sc_o, sd_o = _mad_safe_scale(e_j)
        if (not np.isfinite(sc_o)) or (not np.isfinite(sd_o)) or (sd_o <= 1e-9) or _is_stuck_nonzero(e_o[w90_slice], max(2 * H, 6), sc_o):
            return True, False, None
        z_o = np.clip(np.where(m_eo, e_o, 0.0) / max(sc_o, 0.002), -3.0, 3.0)
        w_ov = np.where(m_eo, 1.0 / (1.0 + np.exp(-2.0 * z_o)), np.nan)
        w_oi = w_ov if mode == "usd_tier_oi_overhang" else (1.0 - w_ov)

    a_par_90 = A_parent[w90_slice][fin_90]
    a_raw_90 = A_raw[w90_slice][fin_90]
    sc_zero, sd_par = _mad_safe_scale(a_par_90)
    _, sd_raw = _mad_safe_scale(a_raw_90)
    if (not np.isfinite(sc_zero)) or (not np.isfinite(sd_par)) or (not np.isfinite(sd_raw)) or (sc_zero <= 1e-12) or (sd_par <= 1e-9) or (sd_raw <= 1e-9):
        return True, False, None
    if _is_stuck_nonzero(A_raw[w90_slice], max(2 * H, 6), sc_zero):
        return True, False, None
    m_ar = np.isfinite(A_raw)
    phi = np.where(m_ar, np.tanh(np.where(m_ar, A_raw, 0.0) / (2.0 * sc_zero)), np.nan)
    if w_oi is not None:
        m_po = np.isfinite(phi) & np.isfinite(w_oi)
        phi = np.where(m_po, np.where(m_po, phi, 0.0) * np.where(m_po, w_oi, 0.0), np.nan)
    if mode == "usd_tier_lam_orth":
        lam_ext = np.where(fin_ext, np.log1p(np.where(fin_ext, S_U, 0.0) / med_u) - np.log1p(np.where(fin_ext, L_U, 0.0) / med_u), np.nan)
        lam_90 = lam_ext[w90_slice][fin_90]
        sc_l, sd_l = _mad_safe_scale(lam_90)
        if (not np.isfinite(sc_l)) or (not np.isfinite(sd_l)) or (sc_l <= 1e-12) or (sd_l <= 1e-9):
            return True, False, None
        m_lm = np.isfinite(lam_ext)
        phi_lam = np.where(m_lm, np.tanh(np.where(m_lm, lam_ext, 0.0) / (2.0 * sc_l)), np.nan)
        return True, True, (phi, phi_lam)
    return True, True, phi


def target_weights(ctx, params):
    prof_name = str((params or {}).get("profile", "p01"))
    if prof_name not in PROFILES:
        raise ValueError(f"Unknown profile: {prof_name}")
    p = PROFILES[prof_name]
    mode, H, venues, vmode = p["mode"], int(p["H"]), p["venues"], p["vmode"]
    delay, shift_h, sign_m, s2_mode, leg_mode = int(p["delay"]), int(p["shift_h"]), int(p["sign"]), p["s2"], p["leg"]
    shift_ms = shift_h * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    max_hold_ms = (5 + delay) * BLOCK_MS
    floor_d = 0.08 / float(np.sqrt(float(H) / 6.0))
    exit_z = 0.25 if s2_mode == "zero" else 0.0
    span = 3 * H
    w_kern = np.power(2.0, -np.arange(span + 1, dtype=np.float64) / float(H))
    w_tot = float(w_kern.sum())
    tail_len = max(2 * H, 6)

    bar_ts_ms = _index_to_ms(ctx.index)
    bar_close_ms = bar_ts_ms + BAR_MS
    n_bars = bar_ts_ms.size
    out_w = np.zeros((n_bars, 2), dtype=np.float64)
    if n_bars == 0:
        return pd.DataFrame(out_w, index=ctx.index, columns=SYMBOLS, dtype=np.float64)

    close_btc = (
        pd.to_numeric(ctx.close["BTCUSDT"], errors="coerce").to_numpy(dtype=np.float64)
        if "BTCUSDT" in ctx.close.columns
        else np.full(n_bars, np.nan, dtype=np.float64)
    )
    close_eth = (
        pd.to_numeric(ctx.close["ETHUSDT"], errors="coerce").to_numpy(dtype=np.float64)
        if "ETHUSDT" in ctx.close.columns
        else np.full(n_bars, np.nan, dtype=np.float64)
    )
    t0_h, n_h, h_idx, d_btc, d_eth, r_btc, r_eth, beta_1h, cs_tuple = _compute_dense_1h_risk(bar_ts_ms, close_btc, close_eth)

    cid_bars = _block_cid(bar_close_ms, shift_ms)
    cid0, cid1 = int(cid_bars[0]), int(cid_bars[-1])
    n_blocks = cid1 - cid0 + 1
    block_close_ms = (np.arange(cid0, cid1 + 1, dtype=np.int64) * BLOCK_MS) + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    bar_ts_set = set(bar_ts_ms.tolist())
    block_has_close = np.array([(int(bc - BAR_MS) in bar_ts_set) for bc in block_close_ms], dtype=bool)
    r8 = {"BTCUSDT": np.full(n_blocks, np.nan, dtype=np.float64), "ETHUSDT": np.full(n_blocks, np.nan, dtype=np.float64)}
    r_sp_8h = np.full(n_blocks, np.nan, dtype=np.float64)
    for bi in range(n_blocks):
        if block_close_ms[bi] < raw_start_ms:
            continue
        hi_c = int((block_close_ms[bi] - BAR_MS - t0_h) // BAR_MS)
        hi_s = int((block_start_ms[bi] - BAR_MS - t0_h) // BAR_MS)
        if (0 <= hi_s < n_h) and (0 <= hi_c < n_h):
            if np.isfinite(d_btc[hi_s]) and np.isfinite(d_btc[hi_c]) and (d_btc[hi_s] > 0.0) and (d_btc[hi_c] > 0.0):
                rb = float(np.log(d_btc[hi_c] / d_btc[hi_s]))
                if abs(rb) <= 1.0:
                    r8["BTCUSDT"][bi] = rb
            if np.isfinite(d_eth[hi_s]) and np.isfinite(d_eth[hi_c]) and (d_eth[hi_s] > 0.0) and (d_eth[hi_c] > 0.0):
                re = float(np.log(d_eth[hi_c] / d_eth[hi_s]))
                if abs(re) <= 1.0:
                    r8["ETHUSDT"][bi] = re
            bp = beta_1h[hi_s]
            if np.isfinite(r8["ETHUSDT"][bi]) and np.isfinite(r8["BTCUSDT"][bi]) and np.isfinite(bp):
                r_sp_8h[bi] = (r8["ETHUSDT"][bi] - bp * r8["BTCUSDT"][bi]) / (1.0 + bp)

    need_liq = mode not in ("price_spread", "metrics_taker", "metrics_global")
    need_counts = mode in ("exact_ticket", "count_geom", "cnt_flow")
    need_oi = mode in ("usd_tier_oi_overhang", "usd_tier_oi_delev")
    liq_data = (
        _ingest_hb_liquidation(
            ctx.hyblock("hb_liquidation"),
            venues,
            need_counts,
            bar_close_ms,
            cid0,
            n_blocks,
            block_has_close,
            block_start_ms,
            block_close_ms,
            shift_ms,
            raw_start_ms,
        )
        if need_liq
        else None
    )
    oi_data = (
        _ingest_hb_oi(
            ctx.hyblock("hb_open_interest"),
            venues,
            bar_close_ms,
            cid0,
            n_blocks,
            block_has_close,
            block_close_ms,
            shift_ms,
            raw_start_ms,
        )
        if need_oi
        else None
    )
    met_data = None
    if mode == "metrics_taker":
        met_data = _ingest_metrics_8h(ctx, "taker_buy_sell_ratio", bar_close_ms, cid0, n_blocks, block_has_close, shift_ms, raw_start_ms, block_close_ms)
    elif mode == "metrics_global":
        met_data = _ingest_metrics_8h(ctx, "global_account_ls_ratio", bar_close_ms, cid0, n_blocks, block_has_close, shift_ms, raw_start_ms, block_close_ms)

    dec_lookup = {int(block_close_ms[bi]): bi for bi in range(n_blocks) if block_has_close[bi]}

    dir_state = 0
    locked_g = 0.0
    locked_beta = np.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None

    for i in range(n_bars):
        bc_ms = int(bar_close_ms[i])
        hi = int(h_idx[i])
        cb, ce = close_btc[i], close_eth[i]
        if (not np.isfinite(cb)) or (cb <= 0.0) or (not np.isfinite(ce)) or (ce <= 0.0):
            dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
            out_w[i, 0], out_w[i, 1] = 0.0, 0.0
            continue

        flushed_outage = False
        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((bc_ms - last_valid_dec_ts) > max_hold_ms):
                dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                flushed_outage = True

        fresh_event = flushed_outage
        if (not flushed_outage) and (bc_ms >= active_start_ms) and (bc_ms in dec_lookup):
            bi = dec_lookup[bc_ms]
            if _price_flat_24h(hi, d_btc, d_eth):
                dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                fresh_event = True
            else:
                eval_c = bi - delay
                we0 = eval_c - (W90 - 1) - span
                w0 = eval_c - (W90 - 1)
                sig_valid, flat_db, z_c = False, False, np.nan
                D_raw = None
                if we0 >= 0 and eval_c >= 0:
                    mean_ok_w90 = block_close_ms[w0 : eval_c + 1] >= mean_start_ms
                    if mode == "price_spread":
                        r_ext = r_sp_8h[we0 : eval_c + 1]
                        r_90 = r_ext[span:]
                        f90 = np.isfinite(r_90)
                        if np.isfinite(r_ext[-1]) and int(np.sum(f90)) >= MIN_V90:
                            sc_r, sd_r = _mad_safe_scale(r_90[f90])
                            if np.isfinite(sc_r) and sc_r > 1e-12 and sd_r > 1e-9 and (not _is_stuck_nonzero(r_90, tail_len, sc_r)):
                                m_r = _exp_smooth_w90(np.tanh(r_ext / (2.0 * sc_r)), w_kern, w_tot, span, mean_ok_w90)
                                if np.isfinite(m_r[-1]) and int(np.sum(np.isfinite(m_r))) >= MIN_V90:
                                    D_raw = float(sign_m) * m_r
                                    sig_valid = True
                            else:
                                sig_valid, flat_db = True, True
                    elif mode in ("metrics_taker", "metrics_global"):
                        e_ext = met_data["ETHUSDT"][we0 : eval_c + 1]
                        b_ext = met_data["BTCUSDT"][we0 : eval_c + 1]
                        f90 = np.isfinite(e_ext[span:]) & np.isfinite(b_ext[span:])
                        if np.isfinite(e_ext[-1]) and np.isfinite(b_ext[-1]) and int(np.sum(f90)) >= MIN_V90:
                            e90, b90 = e_ext[span:][f90], b_ext[span:][f90]
                            med_e, med_b = float(np.median(e90)), float(np.median(b90))
                            sc_e, sd_e = _mad_safe_scale(e90 - med_e)
                            sc_b, sd_b = _mad_safe_scale(b90 - med_b)
                            nu_ok = (np.unique(np.round(e90, 9)).size >= 3) and (np.unique(np.round(b90, 9)).size >= 3)
                            raw_ok = (not _is_stuck_any(e_ext[span:], tail_len, sc_e)) and (not _is_stuck_any(b_ext[span:], tail_len, sc_b))
                            if nu_ok and raw_ok and sc_e > 1e-12 and sc_b > 1e-12 and sd_e > 1e-9 and sd_b > 1e-9:
                                d_ext = np.tanh((e_ext - med_e) / (2.0 * sc_e)) - np.tanh((b_ext - med_b) / (2.0 * sc_b))
                                m_v = _exp_smooth_w90(d_ext, w_kern, w_tot, span, mean_ok_w90)
                                if np.isfinite(m_v[-1]) and int(np.sum(np.isfinite(m_v))) >= MIN_V90:
                                    D_raw = float(sign_m) * m_v
                                    sig_valid = True
                            else:
                                sig_valid, flat_db = True, True
                    else:
                        m_r_p16 = None
                        if mode == "usd_tier_orth":
                            r_ext = r_sp_8h[we0 : eval_c + 1]
                            r_90 = r_ext[span:]
                            f90_r = np.isfinite(r_90)
                            if np.isfinite(r_ext[-1]) and int(np.sum(f90_r)) >= MIN_V90:
                                sc_r, sd_r = _mad_safe_scale(r_90[f90_r])
                                if np.isfinite(sc_r) and sc_r > 1e-12 and sd_r > 1e-9 and (not _is_stuck_nonzero(r_90, tail_len, sc_r)):
                                    m_r_p16 = _exp_smooth_w90(np.tanh(r_ext / (2.0 * sc_r)), w_kern, w_tot, span, mean_ok_w90)
                        bybit_post = int(block_start_ms[eval_c]) >= BYBIT_RESET_MS
                        bybit_full_w90 = int(block_start_ms[w0]) >= BYBIT_RESET_MS
                        active_v = [
                            v
                            for v in venues
                            if not (v == "bybit_perp_coin" and vmode in ("core3_50_50", "coin2_only") and bybit_post and (not bybit_full_w90))
                        ]
                        with_data_v = []
                        live_dict = {}
                        min_req_hom = (
                            MIN_V90_BYBIT_POST
                            if (vmode == "solo" and venues == ("bybit_perp_coin",) and bybit_post and (not bybit_full_w90))
                            else MIN_V90
                        )
                        sl_ext = slice(we0, eval_c + 1)
                        for v in active_v:
                            is_byb_reset = (v == "bybit_perp_coin") and bybit_post
                            ev_mask = (block_start_ms[w0 : eval_c + 1] >= BYBIT_RESET_MS) if is_byb_reset else np.ones(W90, dtype=bool)
                            min_req_v = MIN_V90_BYBIT_POST if (is_byb_reset and (not bybit_full_w90)) else MIN_V90
                            res = {}
                            for sym in SYMBOLS:
                                if is_byb_reset:
                                    sub_rec = {k: arr[sl_ext].copy() for k, arr in liq_data[(sym, v)].items()}
                                    pre_m = block_start_ms[we0 : eval_c + 1] < BYBIT_RESET_MS
                                    for k in sub_rec:
                                        sub_rec[k][pre_m] = np.nan
                                else:
                                    sub_rec = {k: arr[sl_ext] for k, arr in liq_data[(sym, v)].items()}
                                oi_s = oi_data[(sym, v)]["delta_o"][sl_ext] if oi_data is not None else None
                                oi_f = oi_data[(sym, v)]["frozen"][sl_ext] if oi_data is not None else None
                                r8_s = r8[sym][sl_ext]
                                res[sym] = _eval_venue_signal(mode, sub_rec, oi_s, oi_f, r8_s, ev_mask, H, need_counts, min_req_v)
                            if not (res["ETHUSDT"][0] and res["BTCUSDT"][0]):
                                continue
                            if mode == "usd_tier_orth":
                                if (m_r_p16 is None) or (not np.isfinite(m_r_p16[-1])):
                                    continue
                            if not (res["ETHUSDT"][1] and res["BTCUSDT"][1]):
                                with_data_v.append(v)
                                continue
                            if mode == "usd_tier_lam_orth":
                                phi_e, lam_e = res["ETHUSDT"][2]
                                phi_b, lam_b = res["BTCUSDT"][2]
                                m_v = _exp_smooth_w90(phi_e - phi_b, w_kern, w_tot, span, mean_ok_w90)
                                m_lam = _exp_smooth_w90(lam_e - lam_b, w_kern, w_tot, span, mean_ok_w90)
                                if (not np.isfinite(m_v[-1])) or (not np.isfinite(m_lam[-1])):
                                    continue
                                jm = np.isfinite(m_v) & np.isfinite(m_lam)
                                if int(np.sum(jm)) < min_req_v:
                                    continue
                                with_data_v.append(v)
                                var_ml = float(np.var(m_lam[jm], ddof=1))
                                if np.isfinite(var_ml) and var_ml > 1e-10:
                                    cov_ml = float(np.cov(m_v[jm], m_lam[jm], ddof=1)[0, 1])
                                    beta_ml = float(np.clip(cov_ml / var_ml, -2.0, 2.0))
                                    m_v = np.where(jm, m_v - beta_ml * (m_lam - float(np.mean(m_lam[jm]))), np.nan)
                                else:
                                    m_v = np.where(jm, m_v, np.nan)
                            else:
                                d_v = res["ETHUSDT"][2] - res["BTCUSDT"][2]
                                m_v = _exp_smooth_w90(d_v, w_kern, w_tot, span, mean_ok_w90)
                                if (not np.isfinite(m_v[-1])) or (int(np.sum(np.isfinite(m_v))) < min_req_v):
                                    continue
                                if mode == "usd_tier_orth":
                                    jm = np.isfinite(m_v) & np.isfinite(m_r_p16)
                                    if int(np.sum(jm)) < min_req_v:
                                        continue
                                    with_data_v.append(v)
                                    var_mr = float(np.var(m_r_p16[jm], ddof=1))
                                    if (not np.isfinite(var_mr)) or (var_mr <= 1e-10):
                                        continue
                                    cov_mr = float(np.cov(m_v[jm], m_r_p16[jm], ddof=1)[0, 1])
                                    beta_mr = float(np.clip(cov_mr / var_mr, -2.0, 2.0))
                                    m_v = np.where(jm, m_v - beta_mr * (m_r_p16 - float(np.mean(m_r_p16[jm]))), np.nan)
                                else:
                                    with_data_v.append(v)
                            mv_fin = m_v[np.isfinite(m_v)]
                            if mv_fin.size >= 2 and float(np.std(mv_fin, ddof=1)) > 1e-6:
                                live_dict[v] = m_v
                        if not _quorum_ok(with_data_v, vmode):
                            sig_valid = False
                        elif not _quorum_ok(list(live_dict.keys()), vmode):
                            sig_valid, flat_db = True, True
                        else:
                            sel_v, hom = _select_homogeneous_pool(live_dict, vmode, min_req_hom)
                            if sel_v is not None:
                                pw = _pool_weights(sel_v, vmode)
                                acc = np.zeros(W90, dtype=np.float64)
                                for sv in sel_v:
                                    acc += pw[sv] * np.where(hom, live_dict[sv], 0.0)
                                D_raw = np.where(hom, float(sign_m) * acc, np.nan)
                                sig_valid = True

                if sig_valid and (not flat_db) and (D_raw is not None):
                    fd = np.isfinite(D_raw)
                    dv = D_raw[fd]
                    sd_d = float(np.std(dv, ddof=1)) if dv.size >= 2 else 0.0
                    if (not np.isfinite(sd_d)) or (sd_d <= 1e-6) or _is_stuck_nonzero(D_raw, tail_len, sd_d):
                        flat_db = True
                    elif s2_mode == "zero":
                        rms_d = float(np.sqrt(np.mean(dv * dv)))
                        z_c = float(D_raw[-1]) / max(rms_d, floor_d)
                    else:
                        med_d = float(np.median(dv))
                        mad_d = float(np.median(np.abs(dv - med_d)))
                        z_c = (float(D_raw[-1]) - med_d) / max(1.4826 * mad_d, 0.5 * sd_d, floor_d)

                if sig_valid:
                    last_valid_dec_ts = bc_ms
                    if flat_db or (not np.isfinite(z_c)):
                        dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                        fresh_event = True
                    else:
                        hb = float(beta_1h[hi])
                        u_e_new = (1.0 / (1.0 + hb)) if np.isfinite(hb) else np.nan
                        u_b_new = (-hb / (1.0 + hb)) if np.isfinite(hb) else np.nan
                        sig_new = _spread_sigma_eff(hi, u_e_new, u_b_new, cs_tuple) if np.isfinite(hb) else np.nan
                        want_dir = 1 if z_c >= 1.0 else (-1 if z_c <= -1.0 else 0)
                        if dir_state == 0:
                            if want_dir != 0 and np.isfinite(hb) and np.isfinite(sig_new):
                                eff_e = max(sig_new, VOL_FLR)
                                dir_state, locked_beta = want_dir, hb
                                locked_u_eth, locked_u_btc = u_e_new, u_b_new
                                locked_g, locked_sigma = min(G_CAP, VOL_TGT / eff_e), eff_e
                                fresh_event = True
                        else:
                            if want_dir == -dir_state:
                                if np.isfinite(hb) and np.isfinite(sig_new):
                                    eff_e = max(sig_new, VOL_FLR)
                                    dir_state, locked_beta = want_dir, hb
                                    locked_u_eth, locked_u_btc = u_e_new, u_b_new
                                    locked_g, locked_sigma = min(G_CAP, VOL_TGT / eff_e), eff_e
                                else:
                                    dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                                fresh_event = True
                            elif (dir_state == 1 and z_c <= exit_z) or (dir_state == -1 and z_c >= -exit_z):
                                dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                                fresh_event = True
                            elif np.isfinite(hb) and np.isfinite(sig_new) and abs(hb - locked_beta) / locked_beta >= 0.25:
                                eff_n = max(sig_new, VOL_FLR)
                                locked_beta, locked_u_eth, locked_u_btc = hb, u_e_new, u_b_new
                                locked_g = min(locked_g, min(G_CAP, VOL_TGT / eff_n))
                                locked_sigma = max(locked_sigma, eff_n)
                                fresh_event = True

        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((bc_ms - last_valid_dec_ts) >= max_hold_ms):
                dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
                fresh_event = True

        if (dir_state != 0) and (not fresh_event):
            sig_held = _spread_sigma_eff(hi, locked_u_eth, locked_u_btc, cs_tuple)
            if np.isfinite(sig_held):
                eff_now = max(sig_held, VOL_FLR)
                if eff_now >= 1.50 * locked_sigma:
                    locked_g = min(locked_g, min(G_CAP, VOL_TGT / eff_now), locked_g * (locked_sigma / eff_now))
                    locked_sigma = eff_now

        w_btc = float(dir_state) * locked_g * locked_u_btc if (dir_state != 0 and leg_mode != "eth_only") else 0.0
        w_eth = float(dir_state) * locked_g * locked_u_eth if (dir_state != 0 and leg_mode != "btc_only") else 0.0
        if (not np.isfinite(w_btc)) or (not np.isfinite(w_eth)):
            w_btc, w_eth = 0.0, 0.0
        gross = abs(w_btc) + abs(w_eth)
        if gross > 1.0:
            w_btc /= gross
            w_eth /= gross
        out_w[i, 0], out_w[i, 1] = w_btc, w_eth

    return pd.DataFrame(out_w, index=ctx.index, columns=SYMBOLS, dtype=np.float64)
