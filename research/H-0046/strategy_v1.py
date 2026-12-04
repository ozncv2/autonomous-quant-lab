import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_whale_retail_delta@binance_perp_coin",
    "hb_whale_retail_delta@binance_perp_stable",
    "hb_whale_retail_delta@okx_perp_coin",
    "hb_liquidation@binance_perp_stable",
    "hb_liquidation@bybit_perp_coin",
    "hb_liquidation@okx_perp_coin",
    "hb_top_trader_positions@binance_perp_coin",
    "hb_global_accounts@binance_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
W_90 = 270
MIN_W90 = 135
W_180 = 540
MIN_W180 = 270
H_LIQ = 4
K_ONSET_STD = 6

LIQ_RAW_START_MS = 1_700_697_600_000
LIQ_MEAN_START_MS = 1_701_043_200_000
RET_RAW_START_MS = 1_701_475_200_000
RET_MEAN_START_MS = 1_702_771_200_000
POS_RAW_START_MS = 1_703_289_600_000
POS_MEAN_START_MS = 1_704_585_600_000
BASE_ACTIVE_START_MS = 1_717_200_000_000
BYBIT_RESET_MS = 1_740_096_000_000

CORE3 = ("binance_perp_stable", "bybit_perp_coin", "okx_perp_coin")
NO_BYB = ("binance_perp_stable", "okx_perp_coin")
VOL_TGT = 0.07
VOL_FLR = 0.14
G_CAP = 0.50

PROFILES = {
    "p01": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p02": (15, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p03": (6, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p04": (9, 1, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p05": (15, 1, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p06": (6, 1, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p07": (9, 0, 0, "wrd", ("binance_perp_coin",), "none", (), +1.0, K_ONSET_STD, "std"),
    "p08": (15, 0, 0, "wrd", ("binance_perp_coin",), "none", (), +1.0, K_ONSET_STD, "std"),
    "p09": (6, 0, 0, "wrd", ("binance_perp_coin",), "none", (), +1.0, K_ONSET_STD, "std"),
    "p10": (9, 0, 0, "wrd", ("binance_perp_coin",), "onset_complement", CORE3, +1.0, K_ONSET_STD, "std"),
    "p11": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, 999999, "std"),
    "p12": (9, 0, 0, "wrd", ("binance_perp_coin",), "liq_dir_only", CORE3, +1.0, K_ONSET_STD, "std"),
    "p13": (9, 0, 0, "wrd", ("binance_perp_coin",), "liq_stress_only", CORE3, +1.0, K_ONSET_STD, "std"),
    "p14": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_whale_only", CORE3, +1.0, K_ONSET_STD, "std"),
    "p15": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_count_geom", CORE3, +1.0, K_ONSET_STD, "std"),
    "p16": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p17": (9, 0, 0, "wrd", ("binance_perp_coin",), "rvol_ret", (), +1.0, K_ONSET_STD, "std"),
    "p18": (9, 0, 0, "m5_wrd", ("metrics_5m",), "rvol_ret", (), +1.0, K_ONSET_STD, "std"),
    "p19": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, -1.0, K_ONSET_STD, "std"),
    "p20": (9, 0, 0, "px_mom", ("klines_1m",), "none", (), +1.0, K_ONSET_STD, "std"),
    "p21": (9, 0, 0, "tp_pos", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p22": (9, 0, 0, "ga_neg", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p23": (9, 0, 0, "wrd", ("binance_perp_stable",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p24": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "pos_ret_orth"),
    "p25": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", NO_BYB, +1.0, K_ONSET_STD, "std"),
    "p26": (9, 0, 0, "wrd", ("binance_perp_coin", "okx_perp_coin"), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p27": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "stg2_ctr"),
    "p28": (9, 0, 4, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "std"),
    "p29": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "eth_only"),
    "p30": (9, 0, 0, "wrd", ("binance_perp_coin",), "stress_non_adverse", CORE3, +1.0, K_ONSET_STD, "btc_only"),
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
    idx_obj = pd.Index(idx)
    if len(idx_obj) == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(idx_obj.dtype, np.dtype) and np.issubdtype(idx_obj.dtype, np.integer):
        ai = idx_obj.to_numpy(dtype=np.int64)
        med = int(np.median(np.abs(ai)))
        if med > 10_000_000_000_000_000:
            return (ai // 1_000_000).astype(np.int64)
        if med > 100_000_000_000_000:
            return (ai // 1_000).astype(np.int64)
        if 0 < med < 100_000_000_000:
            return (ai * 1_000).astype(np.int64)
        return ai
    arr = pd.to_numeric(idx_obj, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    fin = arr[np.isfinite(arr)]
    med = float(np.median(np.abs(fin))) if fin.size else 0.0
    if med > 1e16:
        return (arr // 1_000_000).astype(np.int64)
    if med > 1e14:
        return (arr // 1_000).astype(np.int64)
    if 0.0 < med < 1e11:
        return (arr * 1_000).astype(np.int64)
    return arr.astype(np.int64)


def _block_cid(ts_ms, shift_ms):
    return (ts_ms - shift_ms - 1) // BLOCK_MS + 1


def _mad_safe_scale(vals, center=None, floor=0.0):
    if vals.size < 2:
        return np.nan
    c = float(np.median(vals)) if center is None else float(center)
    mad = float(np.median(np.abs(vals - c)))
    sd = float(np.std(vals, ddof=1))
    return max(1.4826 * mad, 0.5 * sd, float(floor))


def _dedup_keep_last(keys, av_arr, ts_arr):
    n = keys.size
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    k_inc = keys[1:] >= keys[:-1]
    k_eq = keys[1:] == keys[:-1]
    a_inc = av_arr[1:] >= av_arr[:-1]
    a_eq = av_arr[1:] == av_arr[:-1]
    t_inc = ts_arr[1:] >= ts_arr[:-1]
    ordered = bool(np.all(k_inc & (~k_eq | a_inc) & (~(k_eq & a_eq) | t_inc)))
    order = np.arange(n, dtype=np.int64) if ordered else np.lexsort((ts_arr, av_arr, keys)).astype(np.int64)
    ks = keys[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = ks[:-1] != ks[1:]
    keep[-1] = True
    return order[keep]


def _ema_fixed_kernel(arr_ext, h_val, mean_ok_ext):
    n = arr_ext.size
    w = np.power(2.0, -np.arange(3 * h_val + 1, dtype=np.float64) / float(h_val))
    w_tot = float(np.sum(w))
    fin = np.isfinite(arr_ext)
    num = np.convolve(np.where(fin, arr_ext, 0.0), w, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:n]
    ok = fin & mean_ok_ext & (den >= 0.50 * w_tot)
    out = np.full(n, np.nan, dtype=np.float64)
    out[ok] = num[ok] / den[ok]
    return out


def _map_filtered(series, mapping, default_val, dtype):
    if isinstance(series.dtype, pd.CategoricalDtype):
        lut = np.array([mapping.get(c, default_val) for c in series.cat.categories], dtype=dtype)
        return lut[series.cat.codes.to_numpy()]
    return series.map(mapping).to_numpy(dtype=dtype)


def _align_rows_to_blocks(df, present_close_ms, block_c0, n_blocks, block_has_close, shift_ms):
    e = np.empty(0, dtype=np.int64)
    if df is None or len(df) == 0 or present_close_ms.size == 0:
        return e, e, e, e
    av_col = df["available_ts"]
    ts_col = df["ts"]
    av_is_int = isinstance(av_col.dtype, np.dtype) and np.issubdtype(av_col.dtype, np.integer)
    ts_is_int = isinstance(ts_col.dtype, np.dtype) and np.issubdtype(ts_col.dtype, np.integer)
    if av_is_int and ts_is_int:
        av_all = av_col.to_numpy(dtype=np.int64)
        ts_all = ts_col.to_numpy(dtype=np.int64)
        max_close_i = int(present_close_ms[-1])
        ok_ts = (av_all > 0) & (av_all <= max_close_i)
        if bool(np.all(ok_ts)):
            idx = np.arange(av_all.size, dtype=np.int64)
            av = av_all
            ts = ts_all
        else:
            idx = np.flatnonzero(ok_ts).astype(np.int64)
            if idx.size == 0:
                return e, e, e, e
            av = av_all[idx]
            ts = ts_all[idx]
    else:
        av_raw = pd.to_numeric(av_col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        ts_raw = pd.to_numeric(ts_col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        max_close_ms = float(present_close_ms[-1])
        ok_ts = np.isfinite(av_raw) & np.isfinite(ts_raw) & (av_raw > 0.0) & (av_raw <= max_close_ms)
        idx = np.flatnonzero(ok_ts).astype(np.int64)
        if idx.size == 0:
            return e, e, e, e
        av = av_raw[idx].astype(np.int64)
        ts = ts_raw[idx].astype(np.int64)
    pos_raw = np.searchsorted(present_close_ms, av, side="left")
    in_rng = pos_raw < present_close_ms.size
    pos = np.minimum(pos_raw, present_close_ms.size - 1)
    cid_av = _block_cid(av, shift_ms)
    cid_bar = _block_cid(present_close_ms[pos], shift_ms)
    bi = (cid_av - block_c0).astype(np.int64)
    same = in_rng & (cid_av == cid_bar) & (bi >= 0) & (bi < n_blocks)
    same &= block_has_close[np.clip(bi, 0, n_blocks - 1)]
    if not np.any(same):
        return e, e, e, e
    if bool(np.all(same)):
        return idx, bi, av, ts
    return idx[same], bi[same], av[same], ts[same]


def _ingest_hb_pos(raw, mode, venues, present_close_ms, block_c0, n_blocks, block_has_close, shift_ms, raw_start_ms, block_close_ms):
    mean_map = {(s, v): np.full(n_blocks, np.nan, dtype=np.float64) for s in SYMBOLS for v in venues}
    frz_map = {(s, v): np.zeros(n_blocks, dtype=bool) for s in SYMBOLS for v in venues}
    if raw is None or len(raw) == 0:
        return mean_map, frz_map
    sym_map = {x: str(x).strip() for x in pd.unique(raw["symbol"]) if pd.notna(x) and str(x).strip() in SYMBOLS}
    ex_map = {x: str(x).strip() for x in pd.unique(raw["exchange"]) if pd.notna(x) and str(x).strip() in venues}
    var_ok = {x for x in pd.unique(raw["variant"]) if pd.notna(x) and str(x).strip() == "native"}
    if (not sym_map) or (not ex_map) or (not var_ok):
        return mean_map, frz_map
    m_keep = raw["symbol"].isin(set(sym_map)) & raw["exchange"].isin(set(ex_map)) & raw["variant"].isin(var_ok)
    if not bool(m_keep.any()):
        return mean_map, frz_map
    sub = raw if bool(m_keep.all()) else raw.loc[m_keep]
    sym_arr = _map_filtered(sub["symbol"], sym_map, "", object)
    ex_arr = _map_filtered(sub["exchange"], ex_map, "", object)
    for v in venues:
        mv = ex_arr == v
        if not np.any(mv):
            continue
        min_cnt = 2 if v == "okx_perp_coin" else 24
        for s in SYMBOLS:
            ms = mv & (sym_arr == s)
            if not np.any(ms):
                continue
            df = sub.loc[ms]
            idx, bi, av, ts = _align_rows_to_blocks(df, present_close_ms, block_c0, n_blocks, block_has_close, shift_ms)
            if idx.size == 0:
                continue
            corrupt = np.zeros(n_blocks, dtype=np.int64)
            if mode == "wrd":
                raw_col = df["whale_retail_delta"].iloc[idx]
                nn = raw_col.notna().to_numpy(dtype=bool)
                num = pd.to_numeric(raw_col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
                bad = nn & (~np.isfinite(num) | (np.abs(num) > 100.001))
                if np.any(bad):
                    corrupt += np.bincount(bi[bad].astype(np.int64), minlength=n_blocks)
                d_all = _dedup_keep_last(av, av, ts)
                bi_d = bi[d_all]
                av_d = av[d_all]
                ts_d = ts[d_all]
                nn_d = nn[d_all]
                bad_d = bad[d_all]
                num_d = num[d_all]
                good = nn_d & (~bad_d)
                if not np.any(good):
                    continue
                bi_g = bi_d[good]
                av_g = av_d[good]
                ts_g = ts_d[good]
                val_g = num_d[good]
                anom_ok = np.ones(n_blocks, dtype=bool)
            else:
                lp_s = df["long_pct"].iloc[idx]
                sp_s = df["short_pct"].iloc[idx]
                lr_s = df["ls_ratio"].iloc[idx]
                nn_lp = lp_s.notna().to_numpy(dtype=bool)
                nn_sp = sp_s.notna().to_numpy(dtype=bool)
                nn_lr = lr_s.notna().to_numpy(dtype=bool)
                lp = pd.to_numeric(lp_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
                sp = pd.to_numeric(sp_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
                lr = pd.to_numeric(lr_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
                bad = (
                    (nn_lp & (~np.isfinite(lp) | (lp < 0.0) | (lp > 100.5)))
                    | (nn_sp & (~np.isfinite(sp) | (sp < 0.0) | (sp > 100.5)))
                    | (nn_lr & (~np.isfinite(lr) | (lr < 0.0)))
                )
                if np.any(bad):
                    corrupt += np.bincount(bi[bad].astype(np.int64), minlength=n_blocks)
                d_all = _dedup_keep_last(av, av, ts)
                bi_d = bi[d_all]
                av_d = av[d_all]
                ts_d = ts[d_all]
                nn_lp_d = nn_lp[d_all]
                nn_sp_d = nn_sp[d_all]
                nn_lr_d = nn_lr[d_all]
                lp_d = lp[d_all]
                sp_d = sp[d_all]
                lr_d = lr[d_all]
                bad_d = bad[d_all]
                any_nn = (nn_lp_d | nn_sp_d | nn_lr_d) & (~bad_d)
                tot_obs = (
                    np.bincount(bi_d[any_nn].astype(np.int64), minlength=n_blocks)
                    if np.any(any_nn)
                    else np.zeros(n_blocks, dtype=np.int64)
                )
                ps = lp_d + sp_d
                ok_pct = (
                    nn_lp_d
                    & nn_sp_d
                    & (~bad_d)
                    & (lp_d > 0.0)
                    & (sp_d > 0.0)
                    & (((ps >= 98.5) & (ps <= 101.5)) | ((ps >= 0.985) & (ps <= 1.015)))
                )
                ok_lr = (~ok_pct) & nn_lr_d & (~bad_d) & (lr_d > 0.0) & (lr_d <= 1000.0)
                x = np.full(d_all.size, np.nan, dtype=np.float64)
                x[ok_pct] = np.log(lp_d[ok_pct] / sp_d[ok_pct])
                x[ok_lr] = np.log(lr_d[ok_lr])
                ok_x = np.isfinite(x) & (np.abs(x) <= 6.0)
                anom = any_nn & (~ok_x)
                soft_anom = (
                    np.bincount(bi_d[anom].astype(np.int64), minlength=n_blocks)
                    if np.any(anom)
                    else np.zeros(n_blocks, dtype=np.int64)
                )
                anom_ok = (tot_obs == 0) | (soft_anom <= 0.10 * tot_obs)
                if not np.any(ok_x):
                    continue
                bi_g = bi_d[ok_x]
                av_g = av_d[ok_x]
                ts_g = ts_d[ok_x]
                val_g = (-x[ok_x]) if mode == "ga_neg" else x[ok_x]
            b5 = ts_g // 300_000
            keys_5m = (bi_g.astype(np.int64) << 32) | (b5.astype(np.int64) & 0xFFFFFFFF)
            keep_i = _dedup_keep_last(keys_5m, av_g, ts_g)
            bi_k = bi_g[keep_i].astype(np.int64)
            v_k = val_g[keep_i]
            cnt = np.bincount(bi_k, minlength=n_blocks)
            vsum = np.bincount(bi_k, weights=v_k, minlength=n_blocks)
            vmax = np.full(n_blocks, -np.inf, dtype=np.float64)
            vmin = np.full(n_blocks, +np.inf, dtype=np.float64)
            np.maximum.at(vmax, bi_k, v_k)
            np.minimum.at(vmin, bi_k, v_k)
            ok_blk = (corrupt == 0) & (cnt >= min_cnt) & anom_ok & (block_close_ms >= raw_start_ms)
            arr = mean_map[(s, v)]
            arr[ok_blk] = vsum[ok_blk] / cnt[ok_blk]
            frz = frz_map[(s, v)]
            frz[ok_blk] = (cnt[ok_blk] >= 2) & ((vmax[ok_blk] - vmin[ok_blk]) <= 1e-12)
    return mean_map, frz_map


def _ingest_hb_liq(raw, venues, need_tier, need_counts, present_close_ms, block_c0, n_blocks, block_has_close, block_start_ms, shift_ms, raw_start_ms, block_close_ms):
    keys = ["S_U", "L_U", "T_U"]
    if need_tier:
        keys += ["S_ZU", "L_ZU"]
    if need_counts:
        keys += ["S_N", "L_N", "S_ZN", "L_ZN"]
    out = {(s, v): {k: np.full(n_blocks, np.nan, dtype=np.float64) for k in keys} for s in SYMBOLS for v in venues}
    if len(venues) == 0 or raw is None or len(raw) == 0:
        return out
    sym_map = {x: str(x).strip() for x in pd.unique(raw["symbol"]) if pd.notna(x) and str(x).strip() in SYMBOLS}
    ex_map = {x: str(x).strip() for x in pd.unique(raw["exchange"]) if pd.notna(x) and str(x).strip() in venues}
    var_map = {}
    for x in pd.unique(raw["variant"]):
        if pd.notna(x):
            sv = str(x).strip()
            if sv.endswith(".0"):
                sv = sv[:-2]
            if sv in ("1", "2", "3", "4", "5", "6", "7"):
                var_map[x] = int(sv)
    if (not sym_map) or (not ex_map) or (not var_map):
        return out
    m_keep = raw["symbol"].isin(set(sym_map)) & raw["exchange"].isin(set(ex_map)) & raw["variant"].isin(set(var_map))
    if not bool(m_keep.any()):
        return out
    sub = raw if bool(m_keep.all()) else raw.loc[m_keep]
    idx, bi, av, ts = _align_rows_to_blocks(sub, present_close_ms, block_c0, n_blocks, block_has_close, shift_ms)
    if idx.size == 0:
        return out
    if idx.size != len(sub):
        sub = sub.iloc[idx]
    sym_arr = _map_filtered(sub["symbol"], sym_map, "", object)
    ex_arr = _map_filtered(sub["exchange"], ex_map, "", object)
    var_i = _map_filtered(sub["variant"], var_map, -1, np.int64)
    sl_s = sub["short_liquidation"]
    ll_s = sub["long_liquidation"]
    sl_n = pd.to_numeric(sl_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    ll_n = pd.to_numeric(ll_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    bad = (sl_s.notna().to_numpy(dtype=bool) & (~np.isfinite(sl_n))) | (
        ll_s.notna().to_numpy(dtype=bool) & (~np.isfinite(ll_n))
    )
    if need_counts:
        sc_s = sub["short_count"]
        lc_s = sub["long_count"]
        sc_n = pd.to_numeric(sc_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        lc_n = pd.to_numeric(lc_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        bad |= sc_s.notna().to_numpy(dtype=bool) & (~np.isfinite(sc_n) | (sc_n < 0.0))
        bad |= lc_s.notna().to_numpy(dtype=bool) & (~np.isfinite(lc_n) | (lc_n < 0.0))
    for v in venues:
        mv = ex_arr == v
        if not np.any(mv):
            continue
        for s in SYMBOLS:
            ms = mv & (sym_arr == s)
            if not np.any(ms):
                continue
            b_sub = bi[ms].astype(np.int64)
            bad_ms = bad[ms]
            if np.any(bad_ms):
                corrupt = np.bincount(b_sub[bad_ms].astype(np.int64), minlength=n_blocks)
                ok_r = corrupt[b_sub] == 0
                if not np.any(ok_r):
                    continue
                b_ok = b_sub[ok_r]
                var_ok = var_i[ms][ok_r]
                av_ok = av[ms][ok_r]
                ts_ok = ts[ms][ok_r]
                sl_ok = np.abs(np.nan_to_num(sl_n[ms][ok_r], nan=0.0))
                ll_ok = np.abs(np.nan_to_num(ll_n[ms][ok_r], nan=0.0))
                if need_counts:
                    sc_ok = np.nan_to_num(sc_n[ms][ok_r], nan=0.0)
                    lc_ok = np.nan_to_num(lc_n[ms][ok_r], nan=0.0)
            else:
                corrupt = np.zeros(n_blocks, dtype=np.int64)
                b_ok = b_sub
                var_ok = var_i[ms]
                av_ok = av[ms]
                ts_ok = ts[ms]
                sl_ok = np.abs(np.nan_to_num(sl_n[ms], nan=0.0))
                ll_ok = np.abs(np.nan_to_num(ll_n[ms], nan=0.0))
                if need_counts:
                    sc_ok = np.nan_to_num(sc_n[ms], nan=0.0)
                    lc_ok = np.nan_to_num(lc_n[ms], nan=0.0)
            if av_ok.size <= 1:
                is_fast = True
            else:
                is_fast = bool(
                    np.all((av_ok[:-1] < av_ok[1:]) | ((av_ok[:-1] == av_ok[1:]) & (var_ok[:-1] < var_ok[1:])))
                ) or bool(
                    np.all((var_ok[:-1] < var_ok[1:]) | ((var_ok[:-1] == var_ok[1:]) & (av_ok[:-1] < av_ok[1:])))
                )
            if not is_fast:
                order = np.lexsort((ts_ok, av_ok, var_ok)).astype(np.int64)
                b_ok = b_ok[order]
                var_ok = var_ok[order]
                av_ok = av_ok[order]
                sl_ok = sl_ok[order]
                ll_ok = ll_ok[order]
                keep = np.ones(av_ok.size, dtype=bool)
                keep[:-1] = (var_ok[:-1] != var_ok[1:]) | (av_ok[:-1] != av_ok[1:])
                b_ok = b_ok[keep]
                var_ok = var_ok[keep]
                av_ok = av_ok[keep]
                sl_ok = sl_ok[keep]
                ll_ok = ll_ok[keep]
                if need_counts:
                    sc_ok = sc_ok[order][keep]
                    lc_ok = lc_ok[order][keep]
            min_off = (av_ok - block_start_ms[b_ok] - 1) // 60_000
            mkey = (b_ok << 10) | (min_off.astype(np.int64) & 0x3FF)
            u_mkey = np.unique(mkey)
            min_cnt = np.bincount((u_mkey >> 10).astype(np.int64), minlength=n_blocks)
            ok_blk = block_has_close & (corrupt == 0) & (min_cnt >= 240) & (block_close_ms >= raw_start_ms)
            rec = out[(s, v)]
            s_tot = np.bincount(b_ok, weights=sl_ok, minlength=n_blocks)
            l_tot = np.bincount(b_ok, weights=ll_ok, minlength=n_blocks)
            rec["S_U"] = np.where(ok_blk, s_tot, np.nan)
            rec["L_U"] = np.where(ok_blk, l_tot, np.nan)
            rec["T_U"] = np.where(ok_blk, s_tot + l_tot, np.nan)
            if need_tier or need_counts:
                z_b = (var_ok - 4.0).astype(np.float64)
            if need_tier:
                rec["S_ZU"] = np.where(ok_blk, np.bincount(b_ok, weights=sl_ok * z_b, minlength=n_blocks), np.nan)
                rec["L_ZU"] = np.where(ok_blk, np.bincount(b_ok, weights=ll_ok * z_b, minlength=n_blocks), np.nan)
            if need_counts:
                rec["S_N"] = np.where(ok_blk, np.bincount(b_ok, weights=sc_ok, minlength=n_blocks), np.nan)
                rec["L_N"] = np.where(ok_blk, np.bincount(b_ok, weights=lc_ok, minlength=n_blocks), np.nan)
                rec["S_ZN"] = np.where(ok_blk, np.bincount(b_ok, weights=sc_ok * z_b, minlength=n_blocks), np.nan)
                rec["L_ZN"] = np.where(ok_blk, np.bincount(b_ok, weights=lc_ok * z_b, minlength=n_blocks), np.nan)
    return out


def _ingest_metrics_5m_wrd(ctx, idx, bar_gi, g0_ms, n_grid, n_blocks, block_has_close, block_start_ms, block_close_ms, raw_start_ms):
    mean_map = {(s, "metrics_5m"): np.full(n_blocks, np.nan, dtype=np.float64) for s in SYMBOLS}
    frz_map = {(s, "metrics_5m"): np.zeros(n_blocks, dtype=bool) for s in SYMBOLS}
    tp_df = ctx.metric("top_position_ls_ratio")
    ga_df = ctx.metric("global_account_ls_ratio")
    if tp_df is None or ga_df is None:
        return mean_map, frz_map
    for s in SYMBOLS:
        if (s not in tp_df.columns) or (s not in ga_df.columns):
            continue
        tp_r = tp_df[s].reindex(idx)
        ga_r = ga_df[s].reindex(idx)
        tp_nn = tp_r.notna().to_numpy(dtype=bool)
        ga_nn = ga_r.notna().to_numpy(dtype=bool)
        tp_n = pd.to_numeric(tp_r, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        ga_n = pd.to_numeric(ga_r, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        bad_m = (tp_nn & (~np.isfinite(tp_n) | (tp_n <= 0.0) | (tp_n > 1000.0))) | (
            ga_nn & (~np.isfinite(ga_n) | (ga_n <= 0.0) | (ga_n > 1000.0))
        )
        ok_m = tp_nn & ga_nn & (~bad_m)
        val_1h = np.full(n_grid, np.nan, dtype=np.float64)
        bad_1h = np.zeros(n_grid, dtype=bool)
        if np.any(ok_m):
            wrd_lin = 100.0 * (tp_n[ok_m] / (1.0 + tp_n[ok_m])) - 100.0 * (ga_n[ok_m] / (1.0 + ga_n[ok_m]))
            val_1h[bar_gi[ok_m]] = wrd_lin
        if np.any(bad_m):
            bad_1h[bar_gi[bad_m]] = True
        arr_m = mean_map[(s, "metrics_5m")]
        frz_m = frz_map[(s, "metrics_5m")]
        for bi in range(n_blocks):
            if (not block_has_close[bi]) or (block_close_ms[bi] < raw_start_ms):
                continue
            gi_end = int((block_close_ms[bi] - g0_ms) // BAR_MS)
            gi_st = int((block_start_ms[bi] - g0_ms) // BAR_MS)
            if gi_st < 0 or gi_end >= n_grid or bool(np.any(bad_1h[gi_st + 1 : gi_end + 1])):
                continue
            seg = val_1h[gi_st + 1 : gi_end + 1]
            fseg = seg[np.isfinite(seg)]
            if fseg.size >= 2:
                arr_m[bi] = float(np.mean(fseg))
                t24 = val_1h[max(0, gi_end - 23) : gi_end + 1]
                ft24 = t24[np.isfinite(t24)]
                if ft24.size >= 3 and (np.unique(np.round(ft24, 9)).size < 3 or float(np.ptp(ft24)) <= 1e-12):
                    frz_m[bi] = True
    return mean_map, frz_map


def _liq_quorum_ok(vlist):
    has_lin = "binance_perp_stable" in vlist
    coins = [v for v in vlist if v != "binance_perp_stable"]
    if has_lin and len(coins) >= 1:
        return True
    if (not has_lin) and len(coins) >= 2:
        return True
    return False


def _liq_pool_weights(vlist):
    has_lin = "binance_perp_stable" in vlist
    coins = [v for v in vlist if v != "binance_perp_stable"]
    if has_lin and len(coins) >= 1:
        w = {"binance_perp_stable": 0.50}
        for c in coins:
            w[c] = 0.50 / float(len(coins))
        return w
    if (not has_lin) and len(coins) >= 2:
        return {c: 1.0 / float(len(coins)) for c in coins}
    return {}


def _select_liq_pool(live_vs, m_tau_d, m_dir_d, need_dir, sl_180):
    def _hom_mask(vset):
        m = np.ones(m_tau_d[vset[0]].size, dtype=bool)
        for v in vset:
            m &= np.isfinite(m_tau_d[v])
            if need_dir:
                m &= np.isfinite(m_dir_d[v])
        return m

    if _liq_quorum_ok(live_vs):
        hm = _hom_mask(live_vs)
        if hm[-1] and int(np.sum(hm[sl_180])) >= MIN_W180:
            return list(live_vs), hm
    if len(live_vs) == 3:
        best_p = None
        best_h = None
        best_c = -1
        for pair in (
            ("binance_perp_stable", "okx_perp_coin"),
            ("binance_perp_stable", "bybit_perp_coin"),
            ("bybit_perp_coin", "okx_perp_coin"),
        ):
            hm = _hom_mask(pair)
            cnt = int(np.sum(hm[sl_180]))
            if hm[-1] and cnt >= MIN_W180 and cnt > best_c:
                best_p = list(pair)
                best_h = hm
                best_c = cnt
        if best_p is not None:
            return best_p, best_h
    return None, None


def _compute_pair_sigma_eff(cs_tuple, hi, u_eth, u_btc):
    cs_n, cs_b, cs_e, cs_bb, cs_be, cs_ee = cs_tuple
    sigs = []
    for win, min_c in ((120, 60.0), (480, 240.0)):
        if hi + 1 < win:
            return np.nan
        i1 = hi + 1
        i0 = hi + 1 - win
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
    if hi < 23:
        return False
    for arr in (d_btc, d_eth):
        sl = arr[hi - 23 : hi + 1]
        fin = sl[np.isfinite(sl) & (sl > 0.0)]
        if fin.size < 2:
            return True
        med = float(np.median(fin))
        if (med <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * med):
            return True
    return False


def target_weights(ctx, params=None):
    raw_p = (params or {}).get("profile")
    prof = "p01" if raw_p is None else str(raw_p)
    if prof not in PROFILES:
        raise ValueError(f"Unknown profile: {prof}")
    H_pos, delay, shift_h, pos_src, pos_venues, cat_mode, liq_venues, sign_mult, k_onset, mode_flag = PROFILES[prof]

    idx = ctx.index
    n_bars = len(idx)
    out = pd.DataFrame(0.0, index=idx, columns=SYMBOLS, dtype=np.float64)
    if n_bars == 0:
        return out

    bar_ts_ms = _index_to_ms(idx)
    bar_close_ms = bar_ts_ms + BAR_MS
    shift_ms = shift_h * BAR_MS
    liq_raw_ms = LIQ_RAW_START_MS + shift_ms
    liq_mean_ms = LIQ_MEAN_START_MS + shift_ms
    ret_raw_ms = RET_RAW_START_MS + shift_ms
    ret_mean_ms = RET_MEAN_START_MS + shift_ms
    pos_raw_ms = POS_RAW_START_MS + shift_ms
    pos_mean_ms = POS_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    max_hold_ms = (5 + delay) * BLOCK_MS

    g0_ms = int(bar_close_ms[0])
    n_grid = int((int(bar_close_ms[-1]) - g0_ms) // BAR_MS) + 1
    bar_gi = ((bar_close_ms - g0_ms) // BAR_MS).astype(np.int64)
    px_g = {}
    r1h_g = {}
    for s in SYMBOLS:
        arr = np.full(n_grid, np.nan, dtype=np.float64)
        if s in ctx.close.columns:
            raw_cl = pd.to_numeric(ctx.close[s], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            ok_cl = np.isfinite(raw_cl) & (raw_cl > 0.0)
            arr[bar_gi[ok_cl]] = raw_cl[ok_cl]
        px_g[s] = arr
        r = np.full(n_grid, np.nan, dtype=np.float64)
        p0 = arr[:-1]
        p1 = arr[1:]
        ok_r = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.where(ok_r, np.log(np.where(ok_r, p1 / np.where(ok_r, p0, 1.0), 1.0)), np.nan)
        r[1:] = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        r1h_g[s] = r

    re = r1h_g["ETHUSDT"]
    rb = r1h_g["BTCUSDT"]
    jf = np.isfinite(re) & np.isfinite(rb)
    jb = np.where(jf, rb, 0.0)
    je = np.where(jf, re, 0.0)
    cs_n = np.concatenate(([0.0], np.cumsum(jf.astype(np.float64))))
    cs_b = np.concatenate(([0.0], np.cumsum(jb)))
    cs_e = np.concatenate(([0.0], np.cumsum(je)))
    cs_bb = np.concatenate(([0.0], np.cumsum(jb * jb)))
    cs_be = np.concatenate(([0.0], np.cumsum(jb * je)))
    cs_ee = np.concatenate(([0.0], np.cumsum(je * je)))
    cs_tuple = (cs_n, cs_b, cs_e, cs_bb, cs_be, cs_ee)

    i1 = np.arange(1, n_grid + 1, dtype=np.int64)
    i0 = np.maximum(0, i1 - 1440)
    cnt_b = cs_n[i1] - cs_n[i0]
    sb_w = cs_b[i1] - cs_b[i0]
    se_w = cs_e[i1] - cs_e[i0]
    sbb_w = cs_bb[i1] - cs_bb[i0]
    sbe_w = cs_be[i1] - cs_be[i0]
    ok_b = cnt_b >= 720.0
    cs_safe = np.where(ok_b, cnt_b, 2.0)
    var_b = np.where(ok_b, (sbb_w - (sb_w * sb_w) / cs_safe) / (cs_safe - 1.0), np.nan)
    cov_eb = np.where(ok_b, (sbe_w - (sb_w * se_w) / cs_safe) / (cs_safe - 1.0), np.nan)
    valid_b = ok_b & np.isfinite(var_b) & np.isfinite(cov_eb) & (var_b > 1e-12) & (cov_eb > 0.0)
    hat_beta_g = np.where(valid_b, np.clip(cov_eb / np.where(valid_b, var_b, 1.0), 0.50, 2.00), np.nan)

    c_all = _block_cid(bar_close_ms, shift_ms)
    block_c0 = int(c_all[0])
    block_c1 = int(c_all[-1])
    n_blocks = block_c1 - block_c0 + 1
    block_close_ms = (np.arange(block_c0, block_c1 + 1, dtype=np.int64) * BLOCK_MS) + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    pos_mean_ok_blk = block_close_ms >= pos_mean_ms
    liq_mean_ok_blk = block_close_ms >= liq_mean_ms
    ret_mean_ok_blk = block_close_ms >= ret_mean_ms
    close_set = set(bar_close_ms.tolist())
    block_has_close = np.array([int(x) in close_set for x in block_close_ms], dtype=bool)

    r_sp_8h = np.full(n_blocks, np.nan, dtype=np.float64)
    rv8h = {s: np.full(n_blocks, np.nan, dtype=np.float64) for s in SYMBOLS}
    rv_frz = {s: np.zeros(n_blocks, dtype=bool) for s in SYMBOLS}
    for bi in range(n_blocks):
        if not block_has_close[bi]:
            continue
        gi_end = int((block_close_ms[bi] - g0_ms) // BAR_MS)
        gi_st = int((block_start_ms[bi] - g0_ms) // BAR_MS)
        if gi_st < 0 or gi_end >= n_grid:
            continue
        if block_close_ms[bi] >= liq_raw_ms:
            for s in SYMBOLS:
                seg = r1h_g[s][gi_st + 1 : gi_end + 1]
                fseg = seg[np.isfinite(seg)]
                if fseg.size >= 4:
                    msq = float(np.mean(fseg * fseg))
                    if msq <= 1e-24:
                        rv8h[s][bi] = np.nan
                        rv_frz[s][bi] = True
                    else:
                        rv8h[s][bi] = 0.5 * float(np.log(msq))
        if block_close_ms[bi] >= ret_raw_ms:
            pe0 = px_g["ETHUSDT"][gi_st]
            pe1 = px_g["ETHUSDT"][gi_end]
            pb0 = px_g["BTCUSDT"][gi_st]
            pb1 = px_g["BTCUSDT"][gi_end]
            bp = hat_beta_g[gi_st]
            if np.isfinite(bp) and np.isfinite(pe0) and np.isfinite(pe1) and np.isfinite(pb0) and np.isfinite(pb1):
                re8 = float(np.log(pe1 / pe0))
                rb8 = float(np.log(pb1 / pb0))
                if abs(re8) <= 1.0 and abs(rb8) <= 1.0:
                    r_sp_8h[bi] = (re8 - bp * rb8) / (1.0 + bp)

    pos_mean = {}
    pos_frz = {}
    if pos_src == "wrd":
        pos_mean, pos_frz = _ingest_hb_pos(
            ctx.hyblock("hb_whale_retail_delta"),
            "wrd",
            pos_venues,
            bar_close_ms,
            block_c0,
            n_blocks,
            block_has_close,
            shift_ms,
            pos_raw_ms,
            block_close_ms,
        )
    elif pos_src == "tp_pos":
        pos_mean, pos_frz = _ingest_hb_pos(
            ctx.hyblock("hb_top_trader_positions"),
            "tp_pos",
            pos_venues,
            bar_close_ms,
            block_c0,
            n_blocks,
            block_has_close,
            shift_ms,
            pos_raw_ms,
            block_close_ms,
        )
    elif pos_src == "ga_neg":
        pos_mean, pos_frz = _ingest_hb_pos(
            ctx.hyblock("hb_global_accounts"),
            "ga_neg",
            pos_venues,
            bar_close_ms,
            block_c0,
            n_blocks,
            block_has_close,
            shift_ms,
            pos_raw_ms,
            block_close_ms,
        )
    elif pos_src == "m5_wrd":
        pos_mean, pos_frz = _ingest_metrics_5m_wrd(
            ctx, idx, bar_gi, g0_ms, n_grid, n_blocks, block_has_close, block_start_ms, block_close_ms, pos_raw_ms
        )

    need_tier = cat_mode == "stress_whale_only"
    need_counts = cat_mode == "stress_count_geom"
    liq_data = (
        _ingest_hb_liq(
            ctx.hyblock("hb_liquidation"),
            liq_venues,
            need_tier,
            need_counts,
            bar_close_ms,
            block_c0,
            n_blocks,
            block_has_close,
            block_start_ms,
            shift_ms,
            liq_raw_ms,
            block_close_ms,
        )
        if len(liq_venues) > 0
        else {}
    )

    floor_pos = 0.06 / float(np.sqrt(float(H_pos) / 9.0))

    def _eval_pos_pillar(eval_c):
        w0 = eval_c - (W_90 - 1)
        we0 = w0 - 3 * H_pos
        if eval_c < 0 or we0 < 0:
            return False, False, np.nan
        n_ext = eval_c - we0 + 1
        sl_90 = slice(3 * H_pos, n_ext)
        p_ok_ext = pos_mean_ok_blk[we0 : eval_c + 1]

        if pos_src == "px_mom":
            r_ext = r_sp_8h[we0 : eval_c + 1]
            r90 = r_ext[sl_90]
            f90 = r90[np.isfinite(r90)]
            if (not np.isfinite(r_ext[-1])) or (f90.size < MIN_W90):
                return False, False, np.nan
            tr = r_ext[-4:]
            ftr = tr[np.isfinite(tr)]
            sc_r = _mad_safe_scale(f90, center=0.0)
            if (
                (not np.isfinite(sc_r))
                or (sc_r <= 1e-9)
                or (float(np.std(f90, ddof=1)) <= 1e-9)
                or (ftr.size >= 3 and float(np.ptp(ftr)) <= 1e-12)
            ):
                return True, True, np.nan
            phi_r = np.tanh(r_ext / (2.0 * sc_r))
            m_r = _ema_fixed_kernel(phi_r, H_pos, ret_mean_ok_blk[we0 : eval_c + 1])
            m90 = m_r[sl_90]
            fm = m90[np.isfinite(m90)]
            if (not np.isfinite(m90[-1])) or (fm.size < MIN_W90):
                return False, False, np.nan
            if float(np.std(fm, ddof=1)) <= 1e-6:
                return True, True, np.nan
            rms_m = float(np.sqrt(np.mean(fm * fm)))
            return True, False, sign_mult * float(m90[-1]) / max(rms_m, floor_pos)

        m_r_orth = None
        if mode_flag == "pos_ret_orth":
            r_ext = r_sp_8h[we0 : eval_c + 1]
            r90 = r_ext[sl_90]
            f90_r = r90[np.isfinite(r90)]
            if (not np.isfinite(r_ext[-1])) or (f90_r.size < MIN_W90):
                return False, False, np.nan
            tr_r = r_ext[-4:]
            ftr_r = tr_r[np.isfinite(tr_r)]
            sc_r = _mad_safe_scale(f90_r, center=0.0)
            if (
                (not np.isfinite(sc_r))
                or (sc_r <= 1e-9)
                or (float(np.std(f90_r, ddof=1)) <= 1e-9)
                or (ftr_r.size >= 3 and float(np.ptp(ftr_r)) <= 1e-12)
            ):
                return True, True, np.nan
            m_r_orth = _ema_fixed_kernel(np.tanh(r_ext / (2.0 * sc_r)), H_pos, ret_mean_ok_blk[we0 : eval_c + 1])
            if (not np.isfinite(m_r_orth[-1])) or (int(np.sum(np.isfinite(m_r_orth[sl_90]))) < MIN_W90):
                return False, False, np.nan

        pos_wd = []
        pos_live = []
        m_by_v = {}
        for v in pos_venues:
            we = pos_mean[("ETHUSDT", v)][we0 : eval_c + 1]
            wb = pos_mean[("BTCUSDT", v)][we0 : eval_c + 1]
            fe90 = we[sl_90][np.isfinite(we[sl_90])]
            fb90 = wb[sl_90][np.isfinite(wb[sl_90])]
            if (not np.isfinite(we[-1])) or (not np.isfinite(wb[-1])) or (fe90.size < MIN_W90) or (fb90.size < MIN_W90):
                continue
            pos_wd.append(v)
            if pos_frz[("ETHUSDT", v)][eval_c] or pos_frz[("BTCUSDT", v)][eval_c]:
                continue
            tre = we[-4:]
            ftre = tre[np.isfinite(tre)]
            trb = wb[-4:]
            ftrb = trb[np.isfinite(trb)]
            if (ftre.size >= 3 and float(np.ptp(ftre)) <= 1e-9) or (ftrb.size >= 3 and float(np.ptp(ftrb)) <= 1e-9):
                continue
            if float(np.std(fe90, ddof=1)) <= 1e-6 or float(np.std(fb90, ddof=1)) <= 1e-6:
                continue
            sce = _mad_safe_scale(fe90)
            scb = _mad_safe_scale(fb90)
            if (not np.isfinite(sce)) or (sce <= 1e-9) or (not np.isfinite(scb)) or (scb <= 1e-9):
                continue
            pe = np.tanh((we - float(np.median(fe90))) / (2.0 * sce))
            pb = np.tanh((wb - float(np.median(fb90))) / (2.0 * scb))
            d_ext = 0.5 * (pe - pb)
            m_v = _ema_fixed_kernel(d_ext, H_pos, p_ok_ext)
            if (not np.isfinite(m_v[-1])) or (int(np.sum(np.isfinite(m_v[sl_90]))) < MIN_W90):
                continue
            if mode_flag == "pos_ret_orth":
                jm = np.isfinite(m_v[sl_90]) & np.isfinite(m_r_orth[sl_90])
                if int(np.sum(jm)) < MIN_W90:
                    continue
                mv90 = m_v[sl_90][jm]
                mr90 = m_r_orth[sl_90][jm]
                var_mr = float(np.var(mr90, ddof=1))
                if (not np.isfinite(var_mr)) or (var_mr <= 1e-10):
                    continue
                slope = float(np.clip(float(np.cov(mv90, mr90, ddof=1)[0, 1]) / var_mr, -2.0, 2.0))
                mu_r = float(np.mean(mr90))
                m_v = np.where(np.isfinite(m_v) & np.isfinite(m_r_orth), m_v - slope * (m_r_orth - mu_r), np.nan)
            fm = m_v[sl_90][np.isfinite(m_v[sl_90])]
            if fm.size < MIN_W90 or float(np.std(fm, ddof=1)) <= 1e-6:
                continue
            pos_live.append(v)
            m_by_v[v] = m_v

        if len(pos_wd) < 1:
            return False, False, np.nan
        if len(pos_live) < 1:
            return True, True, np.nan
        chosen_m = None
        cand_sets = [tuple(pos_live)] + ([(v,) for v in pos_live] if len(pos_live) > 1 else [])
        for cs in cand_sets:
            af = np.ones(n_ext, dtype=bool)
            for v in cs:
                af &= np.isfinite(m_by_v[v])
            if af[-1] and int(np.sum(af[sl_90])) >= MIN_W90:
                chosen_m = np.full(n_ext, np.nan, dtype=np.float64)
                chosen_m[af] = np.mean([m_by_v[v][af] for v in cs], axis=0)
                break
        if chosen_m is None:
            return False, False, np.nan
        m90 = chosen_m[sl_90]
        fm = m90[np.isfinite(m90)]
        if float(np.std(fm, ddof=1)) <= 1e-6:
            return True, True, np.nan
        if mode_flag == "stg2_ctr":
            med_m = float(np.median(fm))
            sc_m = _mad_safe_scale(fm, center=med_m, floor=floor_pos)
            return True, False, sign_mult * (float(m90[-1]) - med_m) / sc_m
        rms_m = float(np.sqrt(np.mean(fm * fm)))
        return True, False, sign_mult * float(m90[-1]) / max(rms_m, floor_pos)

    def _eval_cat_pillar(eval_c):
        if cat_mode == "none":
            return True, False, np.nan, np.nan
        if cat_mode == "rvol_ret":
            w0_180 = eval_c - (W_180 - 1)
            we0_180 = w0_180 - 3 * H_LIQ
            w0_90 = eval_c - (W_90 - 1)
            we0_90 = w0_90 - 3 * H_LIQ
            if eval_c < 0 or we0_180 < 0 or we0_90 < 0:
                return False, False, np.nan, np.nan
            sl_180 = slice(3 * H_LIQ, eval_c - we0_180 + 1)
            sl_90 = slice(3 * H_LIQ, eval_c - we0_90 + 1)
            rve = rv8h["ETHUSDT"][we0_180 : eval_c + 1]
            rvb = rv8h["BTCUSDT"][we0_180 : eval_c + 1]
            fe_f = np.isfinite(rve[sl_180]) | rv_frz["ETHUSDT"][w0_180 : eval_c + 1]
            fb_f = np.isfinite(rvb[sl_180]) | rv_frz["BTCUSDT"][w0_180 : eval_c + 1]
            r_ext = r_sp_8h[we0_90 : eval_c + 1]
            f90_r = r_ext[sl_90][np.isfinite(r_ext[sl_90])]
            if (not (np.isfinite(rve[-1]) or rv_frz["ETHUSDT"][eval_c])) or (
                not (np.isfinite(rvb[-1]) or rv_frz["BTCUSDT"][eval_c])
            ):
                return False, False, np.nan, np.nan
            if (
                int(np.sum(fe_f)) < MIN_W180
                or int(np.sum(fb_f)) < MIN_W180
                or (not np.isfinite(r_ext[-1]))
                or (f90_r.size < MIN_W90)
            ):
                return False, False, np.nan, np.nan
            if rv_frz["ETHUSDT"][eval_c] or rv_frz["BTCUSDT"][eval_c]:
                return True, True, np.nan, np.nan
            fe180 = rve[sl_180][np.isfinite(rve[sl_180])]
            fb180 = rvb[sl_180][np.isfinite(rvb[sl_180])]
            if fe180.size < MIN_W180 or fb180.size < MIN_W180:
                return True, True, np.nan, np.nan
            sce = _mad_safe_scale(fe180)
            scb = _mad_safe_scale(fb180)
            sc_r = _mad_safe_scale(f90_r, center=0.0)
            if (
                (not np.isfinite(sce))
                or sce <= 1e-9
                or (not np.isfinite(scb))
                or scb <= 1e-9
                or (not np.isfinite(sc_r))
                or sc_r <= 1e-9
            ):
                return True, True, np.nan, np.nan
            if (
                float(np.std(fe180, ddof=1)) <= 1e-9
                or float(np.std(fb180, ddof=1)) <= 1e-9
                or float(np.std(f90_r, ddof=1)) <= 1e-9
            ):
                return True, True, np.nan, np.nan
            zrv_ext = 0.5 * (
                np.clip((rve - float(np.median(fe180))) / sce, -3.0, 3.0)
                + np.clip((rvb - float(np.median(fb180))) / scb, -3.0, 3.0)
            )
            m_rv = _ema_fixed_kernel(zrv_ext, H_LIQ, liq_mean_ok_blk[we0_180 : eval_c + 1])
            m_ret = _ema_fixed_kernel(np.tanh(r_ext / (2.0 * sc_r)), H_LIQ, ret_mean_ok_blk[we0_90 : eval_c + 1])
            fm_rv = m_rv[sl_180][np.isfinite(m_rv[sl_180])]
            fm_ret = m_ret[sl_90][np.isfinite(m_ret[sl_90])]
            if (not np.isfinite(m_rv[-1])) or fm_rv.size < MIN_W180 or (not np.isfinite(m_ret[-1])) or fm_ret.size < MIN_W90:
                return False, False, np.nan, np.nan
            if float(np.std(fm_rv, ddof=1)) <= 1e-6 or float(np.std(fm_ret, ddof=1)) <= 1e-6:
                return True, True, np.nan, np.nan
            med_rv = float(np.median(fm_rv))
            z_rv = (float(m_rv[-1]) - med_rv) / _mad_safe_scale(fm_rv, center=med_rv, floor=0.15)
            z_rt = sign_mult * float(m_ret[-1]) / max(float(np.sqrt(np.mean(fm_ret * fm_ret))), 0.08)
            return True, False, z_rv, z_rt

        w0_180 = eval_c - (W_180 - 1)
        we0_liq = w0_180 - 3 * H_LIQ
        if eval_c < 0 or we0_liq < 0:
            return False, False, np.nan, np.nan
        n_ext_l = eval_c - we0_liq + 1
        sl_180 = slice(3 * H_LIQ, n_ext_l)
        sl_ext = slice(we0_liq, eval_c + 1)
        l_ok_ext = liq_mean_ok_blk[sl_ext]
        byb_post = int(block_start_ms[eval_c]) >= BYBIT_RESET_MS
        byb_quar = ("bybit_perp_coin" in liq_venues) and byb_post and (int(block_start_ms[we0_liq]) < BYBIT_RESET_MS)
        act_lv = tuple(v for v in liq_venues if not (v == "bybit_perp_coin" and byb_quar))
        need_dir = cat_mode != "liq_stress_only"

        liq_wd = []
        liq_live = []
        m_tau_d = {}
        m_dir_d = {}
        for v in act_lv:
            is_byb_mask = (v == "bybit_perp_coin") and byb_post
            pre_m = (block_start_ms[sl_ext] < BYBIT_RESET_MS) if is_byb_mask else None
            sub = {}
            for s in SYMBOLS:
                if is_byb_mask:
                    rec_s = {k: np.where(pre_m, np.nan, arr[sl_ext]) for k, arr in liq_data[(s, v)].items()}
                else:
                    rec_s = {k: arr[sl_ext] for k, arr in liq_data[(s, v)].items()}
                sub[s] = rec_s
            fe_ext = np.isfinite(sub["ETHUSDT"]["T_U"])
            fb_ext = np.isfinite(sub["BTCUSDT"]["T_U"])
            if need_counts:
                fe_ext = fe_ext & np.isfinite(sub["ETHUSDT"]["S_N"]) & np.isfinite(sub["ETHUSDT"]["L_N"])
                fb_ext = fb_ext & np.isfinite(sub["BTCUSDT"]["S_N"]) & np.isfinite(sub["BTCUSDT"]["L_N"])
            fe180 = fe_ext[sl_180]
            fb180 = fb_ext[sl_180]
            if (not fe_ext[-1]) or (not fb_ext[-1]) or int(np.sum(fe180)) < MIN_W180 or int(np.sum(fb180)) < MIN_W180:
                continue
            liq_wd.append(v)

            te_180 = sub["ETHUSDT"]["T_U"][sl_180]
            tb_180 = sub["BTCUSDT"]["T_U"][sl_180]
            pos_e = fe180 & (te_180 > 0.0)
            pos_b = fb180 & (tb_180 > 0.0)
            if need_counts:
                pos_e = pos_e & ((sub["ETHUSDT"]["S_N"][sl_180] + sub["ETHUSDT"]["L_N"][sl_180]) > 0.0)
                pos_b = pos_b & ((sub["BTCUSDT"]["S_N"][sl_180] + sub["BTCUSDT"]["L_N"][sl_180]) > 0.0)
            if int(np.sum(pos_e)) < 40 or int(np.sum(pos_b)) < 40:
                continue
            s_e = float(np.median(te_180[pos_e]))
            s_b = float(np.median(tb_180[pos_b]))
            if (not np.isfinite(s_e)) or s_e <= 0.0 or (not np.isfinite(s_b)) or s_b <= 0.0:
                continue

            tau_e = np.where(fe_ext, np.log1p(sub["ETHUSDT"]["T_U"] / s_e), np.nan)
            tau_b = np.where(fb_ext, np.log1p(sub["BTCUSDT"]["T_U"] / s_b), np.nan)
            te_v = tau_e[sl_180][fe180]
            tb_v = tau_b[sl_180][fb180]
            sc_te = _mad_safe_scale(te_v)
            sc_tb = _mad_safe_scale(tb_v)
            if (not np.isfinite(sc_te)) or sc_te <= 1e-9 or (not np.isfinite(sc_tb)) or sc_tb <= 1e-9:
                continue
            if float(np.std(te_v, ddof=1)) <= 1e-9 or float(np.std(tb_v, ddof=1)) <= 1e-9:
                continue
            tze = tau_e[-4:]
            tze = tze[np.isfinite(tze) & (tze > 1e-12)]
            tzb = tau_b[-4:]
            tzb = tzb[np.isfinite(tzb) & (tzb > 1e-12)]
            if (tze.size >= 3 and float(np.ptp(tze)) <= 1e-12) or (tzb.size >= 3 and float(np.ptp(tzb)) <= 1e-12):
                continue
            zt_v = 0.5 * (
                np.clip((tau_e - float(np.median(te_v))) / sc_te, -3.0, 3.0)
                + np.clip((tau_b - float(np.median(tb_v))) / sc_tb, -3.0, 3.0)
            )
            m_tau_v = _ema_fixed_kernel(zt_v, H_LIQ, l_ok_ext)
            fm_tv = m_tau_v[sl_180][np.isfinite(m_tau_v[sl_180])]
            if (not np.isfinite(m_tau_v[-1])) or fm_tv.size < MIN_W180 or float(np.std(fm_tv, ddof=1)) <= 1e-6:
                continue

            m_dir_v = None
            if need_dir:
                phi_dir = {}
                dir_ok = True
                for s, f_ext_s, f180_s, pos_s, s_med in (
                    ("ETHUSDT", fe_ext, fe180, pos_e, s_e),
                    ("BTCUSDT", fb_ext, fb180, pos_b, s_b),
                ):
                    rs = sub[s]
                    if cat_mode == "stress_whale_only":
                        tu_p = rs["T_U"][sl_180][pos_s]
                        u0 = 0.5 * s_med
                        w_cap = np.minimum(tu_p, 5.0 * s_med)
                        tier_p = (rs["S_ZU"][sl_180][pos_s] + rs["L_ZU"][sl_180][pos_s]) / tu_p
                        ws = float(np.sum(w_cap))
                        if (not np.isfinite(ws)) or ws <= 0.0:
                            dir_ok = False
                            break
                        mu0 = float(np.sum(w_cap * tier_p) / ws)
                        d_s = np.where(f_ext_s, (rs["S_ZU"] + u0 * mu0) / (rs["S_U"] + u0), np.nan)
                        d_l = np.where(f_ext_s, (rs["L_ZU"] + u0 * mu0) / (rs["L_U"] + u0), np.nan)
                        a_par = d_s - d_l
                        a_raw = np.maximum(d_s - mu0, 0.0) - np.maximum(d_l - mu0, 0.0)
                    elif cat_mode == "stress_count_geom":
                        tn_180 = rs["S_N"][sl_180] + rs["L_N"][sl_180]
                        tn_p = tn_180[pos_s]
                        med_n = float(np.median(tn_p))
                        if (not np.isfinite(med_n)) or med_n <= 0.0:
                            dir_ok = False
                            break
                        c0 = max(0.5 * med_n, 1.0)
                        cf = np.minimum(1.0, (5.0 * med_n) / tn_p)
                        dn = float(np.sum(tn_p * cf))
                        if (not np.isfinite(dn)) or dn <= 0.0:
                            dir_ok = False
                            break
                        mu0_c = float(np.sum((rs["S_ZN"][sl_180][pos_s] + rs["L_ZN"][sl_180][pos_s]) * cf) / dn)
                        g_s = np.where(f_ext_s, (rs["S_ZN"] + c0 * mu0_c) / (rs["S_N"] + c0), np.nan)
                        g_l = np.where(f_ext_s, (rs["L_ZN"] + c0 * mu0_c) / (rs["L_N"] + c0), np.nan)
                        a_raw = g_s - g_l
                        a_par = a_raw
                    else:
                        a_raw = np.where(f_ext_s, np.log1p(rs["S_U"] / s_med) - np.log1p(rs["L_U"] / s_med), np.nan)
                        a_par = a_raw
                    ap_v = a_par[sl_180][f180_s]
                    ar_v = a_raw[sl_180][f180_s]
                    sc_a = _mad_safe_scale(ap_v, center=0.0)
                    if (
                        (not np.isfinite(sc_a))
                        or sc_a <= 1e-9
                        or float(np.std(ap_v, ddof=1)) <= 1e-9
                        or float(np.std(ar_v, ddof=1)) <= 1e-9
                    ):
                        dir_ok = False
                        break
                    tr_nz = a_raw[-4:]
                    tr_nz = tr_nz[np.isfinite(tr_nz) & (np.abs(tr_nz) > 1e-9)]
                    if tr_nz.size >= 3 and float(np.ptp(tr_nz)) <= 1e-9:
                        dir_ok = False
                        break
                    phi_dir[s] = np.tanh(a_raw / (2.0 * sc_a))
                if not dir_ok:
                    continue
                d_dir_v = 0.5 * (phi_dir["ETHUSDT"] - phi_dir["BTCUSDT"])
                m_dir_v = _ema_fixed_kernel(d_dir_v, H_LIQ, l_ok_ext)
                fm_dv = m_dir_v[sl_180][np.isfinite(m_dir_v[sl_180])]
                if (not np.isfinite(m_dir_v[-1])) or fm_dv.size < MIN_W180 or float(np.std(fm_dv, ddof=1)) <= 1e-6:
                    continue

            liq_live.append(v)
            m_tau_d[v] = m_tau_v
            if need_dir:
                m_dir_d[v] = m_dir_v

        if not _liq_quorum_ok(liq_wd):
            return False, False, np.nan, np.nan
        if not _liq_quorum_ok(liq_live):
            return True, True, np.nan, np.nan
        sel_v, hom = _select_liq_pool(liq_live, m_tau_d, m_dir_d, need_dir, sl_180)
        if sel_v is None:
            return False, False, np.nan, np.nan
        pw = _liq_pool_weights(sel_v)
        mt_pool = np.full(n_ext_l, np.nan, dtype=np.float64)
        mt_pool[hom] = sum(pw[v] * m_tau_d[v][hom] for v in sel_v)
        fmt = mt_pool[sl_180][np.isfinite(mt_pool[sl_180])]
        if float(np.std(fmt, ddof=1)) <= 1e-6:
            return True, True, np.nan, np.nan
        med_mt = float(np.median(fmt))
        z_tau = (float(mt_pool[-1]) - med_mt) / _mad_safe_scale(fmt, center=med_mt, floor=0.15)
        z_dir = np.nan
        if need_dir:
            md_pool = np.full(n_ext_l, np.nan, dtype=np.float64)
            md_pool[hom] = sum(pw[v] * m_dir_d[v][hom] for v in sel_v)
            fmd = md_pool[sl_180][np.isfinite(md_pool[sl_180])]
            if float(np.std(fmd, ddof=1)) <= 1e-6:
                return True, True, np.nan, np.nan
            z_dir = sign_mult * float(md_pool[-1]) / max(float(np.sqrt(np.mean(fmd * fmd))), 0.08)
        return True, False, z_tau, z_dir

    exit_thr = 0.0 if mode_flag == "stg2_ctr" else 0.25
    dir_state = 0
    locked_g = 0.0
    locked_beta = np.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None
    wave_dir = 0
    wave_start_bi = -1
    wave_confirmed = False
    wave_entered = False

    w_btc_arr = np.zeros(n_bars, dtype=np.float64)
    w_eth_arr = np.zeros(n_bars, dtype=np.float64)

    def _reset_wave():
        nonlocal wave_dir, wave_start_bi, wave_confirmed, wave_entered
        wave_dir = 0
        wave_start_bi = -1
        wave_confirmed = False
        wave_entered = False

    def _reset_pos(clear_ts=False, clear_wave=False):
        nonlocal dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma, last_valid_dec_ts
        dir_state = 0
        locked_g = 0.0
        locked_beta = np.nan
        locked_u_eth = 0.0
        locked_u_btc = 0.0
        locked_sigma = np.nan
        if clear_ts:
            last_valid_dec_ts = None
        if clear_wave:
            _reset_wave()

    for k in range(n_bars):
        t_close = int(bar_close_ms[k])
        hi = int(bar_gi[k])
        if (not np.isfinite(px_g["BTCUSDT"][hi])) or (not np.isfinite(px_g["ETHUSDT"][hi])):
            _reset_pos(clear_ts=True, clear_wave=True)
            continue

        flushed_outage = False
        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((t_close - last_valid_dec_ts) > max_hold_ms):
                _reset_pos(clear_ts=True, clear_wave=True)
                flushed_outage = True

        fresh_action = flushed_outage
        is_dec = ((t_close - shift_ms) % BLOCK_MS == 0) and (t_close >= active_start_ms)

        if is_dec and (not flushed_outage):
            if _price_flat_24h(hi, px_g["BTCUSDT"], px_g["ETHUSDT"]):
                _reset_pos(clear_ts=True, clear_wave=True)
                fresh_action = True
            else:
                bi = int(_block_cid(t_close, shift_ms) - block_c0)
                eval_c = bi - delay
                pos_valid, pos_flat, z_pos = _eval_pos_pillar(eval_c)
                if pos_valid:
                    last_valid_dec_ts = t_close
                    if pos_flat or (not np.isfinite(z_pos)):
                        _reset_pos(clear_ts=False, clear_wave=True)
                        fresh_action = True
                    else:
                        if wave_dir == 1:
                            if z_pos <= -1.00:
                                wave_dir = -1
                                wave_start_bi = bi
                                wave_confirmed = False
                                wave_entered = False
                            elif z_pos <= +exit_thr:
                                _reset_wave()
                        elif wave_dir == -1:
                            if z_pos >= +1.00:
                                wave_dir = 1
                                wave_start_bi = bi
                                wave_confirmed = False
                                wave_entered = False
                            elif z_pos >= -exit_thr:
                                _reset_wave()
                        else:
                            if z_pos >= +1.00:
                                wave_dir = 1
                                wave_start_bi = bi
                                wave_confirmed = False
                                wave_entered = False
                            elif z_pos <= -1.00:
                                wave_dir = -1
                                wave_start_bi = bi
                                wave_confirmed = False
                                wave_entered = False

                        wave_age = (bi - wave_start_bi) if wave_dir != 0 else 999999
                        need_cat_eval = (cat_mode != "none") and (wave_dir != 0) and (not wave_entered) and (wave_age < k_onset)
                        cat_valid, cat_flat, z_st, z_dr = (
                            _eval_cat_pillar(eval_c) if need_cat_eval else (True, False, np.nan, np.nan)
                        )
                        cat_ok = cat_valid and (not cat_flat)

                        cat_long = False
                        cat_short = False
                        if cat_mode == "none":
                            cat_long = True
                            cat_short = True
                        elif cat_ok:
                            if cat_mode in ("stress_non_adverse", "onset_complement", "stress_whale_only", "stress_count_geom", "rvol_ret"):
                                cat_long = (z_st >= 0.50) and (z_dr > 0.0)
                                cat_short = (z_st >= 0.50) and (z_dr < 0.0)
                            elif cat_mode == "liq_dir_only":
                                cat_long = z_dr >= 0.50
                                cat_short = z_dr <= -0.50
                            elif cat_mode == "liq_stress_only":
                                cat_long = z_st >= 0.50
                                cat_short = z_st >= 0.50
                            elif cat_mode == "stress_adverse":
                                cat_long = (z_st >= 0.50) and (z_dr < 0.0)
                                cat_short = (z_st >= 0.50) and (z_dr > 0.0)

                        if cat_mode == "onset_complement":
                            if (wave_dir == 1 and z_pos >= 1.00 and cat_long) or (
                                wave_dir == -1 and z_pos <= -1.00 and cat_short
                            ):
                                wave_confirmed = True
                            long_cond = (
                                (wave_dir == 1)
                                and (not wave_entered)
                                and (wave_age == k_onset - 1)
                                and (not wave_confirmed)
                                and (z_pos >= 1.00)
                                and cat_ok
                            )
                            short_cond = (
                                (wave_dir == -1)
                                and (not wave_entered)
                                and (wave_age == k_onset - 1)
                                and (not wave_confirmed)
                                and (z_pos <= -1.00)
                                and cat_ok
                            )
                        else:
                            long_cond = (
                                (wave_dir == 1)
                                and (not wave_entered)
                                and (wave_age < k_onset)
                                and (z_pos >= 1.00)
                                and cat_long
                            )
                            short_cond = (
                                (wave_dir == -1)
                                and (not wave_entered)
                                and (wave_age < k_onset)
                                and (z_pos <= -1.00)
                                and cat_short
                            )

                        hb = float(hat_beta_g[hi])
                        u_e_new = (1.0 / (1.0 + hb)) if np.isfinite(hb) else np.nan
                        u_b_new = (-hb / (1.0 + hb)) if np.isfinite(hb) else np.nan
                        sig_new = _compute_pair_sigma_eff(cs_tuple, hi, u_e_new, u_b_new) if np.isfinite(hb) else np.nan
                        can_enter = np.isfinite(hb) and np.isfinite(sig_new)

                        if dir_state == 0:
                            if long_cond and can_enter:
                                eff = max(sig_new, VOL_FLR)
                                dir_state = 1
                                locked_beta = hb
                                locked_u_eth = u_e_new
                                locked_u_btc = u_b_new
                                locked_g = min(G_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                wave_entered = True
                                fresh_action = True
                            elif short_cond and can_enter:
                                eff = max(sig_new, VOL_FLR)
                                dir_state = -1
                                locked_beta = hb
                                locked_u_eth = u_e_new
                                locked_u_btc = u_b_new
                                locked_g = min(G_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                wave_entered = True
                                fresh_action = True
                        elif dir_state == 1:
                            if short_cond:
                                if can_enter:
                                    eff = max(sig_new, VOL_FLR)
                                    dir_state = -1
                                    locked_beta = hb
                                    locked_u_eth = u_e_new
                                    locked_u_btc = u_b_new
                                    locked_g = min(G_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    wave_entered = True
                                else:
                                    _reset_pos(clear_ts=False, clear_wave=False)
                                fresh_action = True
                            elif z_pos <= +exit_thr:
                                _reset_pos(clear_ts=False, clear_wave=False)
                                fresh_action = True
                        elif dir_state == -1:
                            if long_cond:
                                if can_enter:
                                    eff = max(sig_new, VOL_FLR)
                                    dir_state = 1
                                    locked_beta = hb
                                    locked_u_eth = u_e_new
                                    locked_u_btc = u_b_new
                                    locked_g = min(G_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    wave_entered = True
                                else:
                                    _reset_pos(clear_ts=False, clear_wave=False)
                                fresh_action = True
                            elif z_pos >= -exit_thr:
                                _reset_pos(clear_ts=False, clear_wave=False)
                                fresh_action = True

                        if (dir_state != 0) and (not fresh_action) and can_enter and (abs(hb - locked_beta) / locked_beta >= 0.25):
                            eff_n = max(sig_new, VOL_FLR)
                            locked_beta = hb
                            locked_u_eth = u_e_new
                            locked_u_btc = u_b_new
                            locked_g = min(locked_g, min(G_CAP, VOL_TGT / eff_n))
                            locked_sigma = max(locked_sigma, eff_n)
                            fresh_action = True

        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((t_close - last_valid_dec_ts) >= max_hold_ms):
                _reset_pos(clear_ts=True, clear_wave=True)
                fresh_action = True

        if (dir_state != 0) and (not fresh_action):
            sig_held = _compute_pair_sigma_eff(cs_tuple, hi, locked_u_eth, locked_u_btc)
            if np.isfinite(sig_held):
                eff_now = max(sig_held, VOL_FLR)
                if eff_now >= 1.50 * locked_sigma:
                    locked_g = min(locked_g, min(G_CAP, VOL_TGT / eff_now), locked_g * (locked_sigma / eff_now))
                    locked_sigma = eff_now

        if dir_state != 0:
            we = float(dir_state) * locked_g * locked_u_eth
            wb = float(dir_state) * locked_g * locked_u_btc
            gross = abs(we) + abs(wb)
            if gross > 1.0:
                we /= gross
                wb /= gross
            if mode_flag == "eth_only":
                wb = 0.0
            elif mode_flag == "btc_only":
                we = 0.0
            w_btc_arr[k] = wb
            w_eth_arr[k] = we

    out["BTCUSDT"] = w_btc_arr
    out["ETHUSDT"] = w_eth_arr
    return out
