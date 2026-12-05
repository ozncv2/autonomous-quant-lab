import math

import numpy as np
import pandas as pd

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
CORE3_L = ("binance_perp_stable", "bybit_perp_coin", "okx_perp_coin")
DATASETS = [
    "hb_liquidation@binance_perp_stable",
    "hb_liquidation@bybit_perp_coin",
    "hb_liquidation@okx_perp_coin",
    "metrics_5m",
]
LEVERAGE = 1.0

BAR_MS = 3600000
DAY_MS = 86400000
MEAS_MS = 172800000
WEEK_MS = 604800000
CHUNK_ROWS = 2000000

RAW_MIN_MS = 1700697600000
BASE_ACTIVE_START_MS = 1716681600000
BYBIT_RESET_MS = 1740096000000

V_TGT = 0.06
V_FLR = 0.15
W_CAP = 0.175
FLOOR_R = 0.002
FLOOR_L = 0.05
FLOOR_M5 = 0.005
FLOOR_RMS_AXIS = 0.15
FLOOR_RMS_Z = 0.25

PROFILE_OVERRIDES = {
    "p01": {},
    "p02": {"mode": "rank_deming"},
    "p03": {"lag_h": 12, "hold_h": 108},
    "p04": {"anchor_h": 95, "shift_h": 23},
    "p05": {"mode": "pos_ret"},
    "p06": {"mode": "neg_ret"},
    "p07": {"mode": "pos_liq"},
    "p08": {"mode": "neg_liq"},
    "p09": {"mode": "mech_sum"},
    "p10": {"mode": "ols_orth_ret"},
    "p11": {"mode": "convex_orth_ret"},
    "p12": {"anchor_h": 165},
    "p13": {"anchor_h": 45, "hold_h": 48},
    "p14": {"hold_h": 168, "cont_roll": True},
    "p15": {"hold_h": 72},
    "p16": {"midweek_stop": True},
    "p17": {"weak_band": True},
    "p18": {"mode": "rvol_ret"},
    "p19": {"mode": "m5_taker_abs"},
    "p20": {"mode": "m5_oi_proxy"},
    "p21": {"mode": "m5_global"},
    "p22": {"use_counts": True},
    "p23": {"whale_only": True},
    "p24": {"all_days_cal": True},
    "p25": {"venues": ("binance_perp_stable",), "min_v": 1, "req_coin": False},
    "p26": {"venues": ("bybit_perp_coin",), "min_v": 1, "req_coin": True},
    "p27": {"venues": ("okx_perp_coin",), "min_v": 1, "req_coin": True},
    "p28": {"negate_out": True},
    "p29": {"leg_mode": "long_only"},
    "p30": {"leg_mode": "short_only"},
}


def _make_cfg(over):
    base = {
        "mode": "deming_abs",
        "venues": CORE3_L,
        "min_v": 2,
        "req_coin": True,
        "use_counts": False,
        "whale_only": False,
        "th_in": 0.75,
        "weak_band": False,
        "anchor_h": 93,
        "shift_h": 21,
        "lag_h": 0,
        "hold_h": 120,
        "cont_roll": False,
        "midweek_stop": False,
        "all_days_cal": False,
        "negate_out": False,
        "leg_mode": "both",
    }
    for k in sorted(over.keys()):
        base[k] = over[k]
    return base


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype):
        arr = np.asarray(idx, dtype=np.int64)
        if np.any(arr <= 0):
            raise ValueError("Invalid non-positive integer timestamp index")
        return arr
    if idx.isna().any():
        raise ValueError("NaT in DatetimeIndex")
    dti = pd.DatetimeIndex(idx)
    if dti.tz is not None:
        dti = dti.tz_convert("UTC").tz_localize(None)
    epoch = pd.Timestamp("1970-01-01")
    return np.asarray((dti - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)


def _norm_key(v):
    k = str(v).strip()
    if k.endswith(".0"):
        k = k[:-2]
    return k


def _cat_lut(series, allowed_map):
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        lut = np.full(len(cats), -1, dtype=np.int16)
        for i, v in enumerate(cats):
            k = _norm_key(v)
            if k in allowed_map:
                lut[i] = allowed_map[k]
        codes = series.cat.codes.to_numpy(copy=False)
        return lut, codes
    return None, None


def _map_chunk(series, lut, codes, st, en, allowed_map):
    if lut is not None:
        c = codes[st:en]
        out = np.full(len(c), -1, dtype=np.int16)
        okc = c >= 0
        if np.any(okc) and len(lut) > 0:
            out[okc] = lut[c[okc]]
        return out
    sub = series.iloc[st:en]
    fc, uniq = pd.factorize(sub, sort=False)
    lut2 = np.full(len(uniq) + 1, -1, dtype=np.int16)
    for i, v in enumerate(uniq):
        k = _norm_key(v)
        if k in allowed_map:
            lut2[i + 1] = allowed_map[k]
    return lut2[np.asarray(fc, dtype=np.int64) + 1]


def _num_view(series):
    dt = series.dtype
    if isinstance(dt, np.dtype) and dt.kind in "iuf":
        return series.to_numpy(copy=False)
    return None


def _int_chunk(series, view, st, en):
    if view is not None:
        a = view[st:en]
        if a.dtype.kind in "iu":
            return a.astype(np.int64, copy=False), np.ones(len(a), dtype=bool)
        f = a.astype(np.float64, copy=False)
    else:
        f = pd.to_numeric(series.iloc[st:en], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    ok = np.isfinite(f)
    out = np.zeros(len(f), dtype=np.int64)
    out[ok] = f[ok].astype(np.int64)
    return out, ok


def _val_sel(series, view, st, en, idx):
    if view is not None:
        a = view[st:en][idx]
        if a.dtype.kind == "f":
            v = a.astype(np.float64, copy=False)
            return ~np.isnan(v), v
        return np.ones(len(a), dtype=bool), a.astype(np.float64)
    sub = series.iloc[st:en].iloc[idx]
    nn = sub.notna().to_numpy(dtype=bool)
    v = pd.to_numeric(sub, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    return nn, v


def _winsor10_sd(vals):
    n = len(vals)
    if n < 2:
        return 0.0
    lo = float(np.quantile(vals, 0.10))
    hi = float(np.quantile(vals, 0.90))
    w = np.clip(vals, lo, hi)
    return float(np.std(w, ddof=1))


def _mad10_zero_scale(vals, floor_v):
    med_abs = float(np.median(np.abs(vals)))
    sd_w = _winsor10_sd(vals)
    return max(1.4826 * med_abs, 0.5 * sd_w, floor_v)


def _rms(vals):
    if len(vals) == 0:
        return 0.0
    return float(np.sqrt(np.mean(vals * vals)))


def _signed_log1p(vals, floor_v, min_pos):
    av = np.abs(vals)
    pos = av > 0.0
    if int(np.sum(pos)) < min_pos:
        return None
    s_med = max(float(np.median(av[pos])), floor_v)
    return np.sign(vals) * np.log1p(av / s_med)


def _norm_ppf(p):
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
         1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
         6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    d = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
         3.754408661907416e+00)
    p_c = np.clip(np.asarray(p, dtype=np.float64), 1e-12, 1.0 - 1e-12)
    out = np.empty_like(p_c)
    p_lo = 0.02425
    p_hi = 1.0 - 0.02425
    m_lo = p_c < p_lo
    m_hi = p_c > p_hi
    m_mid = ~(m_lo | m_hi)
    if np.any(m_lo):
        q = np.sqrt(-2.0 * np.log(p_c[m_lo]))
        num = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
        den = ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
        out[m_lo] = num / den
    if np.any(m_mid):
        q = p_c[m_mid] - 0.5
        r = q * q
        num = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
        den = (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
        out[m_mid] = num / den
    if np.any(m_hi):
        q = np.sqrt(-2.0 * np.log(1.0 - p_c[m_hi]))
        num = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
        den = ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
        out[m_hi] = -num / den
    return out


def _blom_scores(vals):
    v = np.asarray(vals, dtype=np.float64)
    n = len(v)
    diff = v[:, None] - v[None, :]
    n_less = np.sum(diff > 1e-12, axis=1).astype(np.float64)
    n_eq = np.sum(np.abs(diff) <= 1e-12, axis=1).astype(np.float64)
    rank_1 = n_less + 0.5 * (n_eq + 1.0)
    p_b = (rank_1 - 0.375) / (float(n) + 0.25)
    return _norm_ppf(p_b)


def _build_dense_1h(close_df, bar_close_ms):
    t0 = int(bar_close_ms[0])
    t1 = int(bar_close_ms[-1])
    h_n = int((t1 - t0) // BAR_MS) + 1
    bar_h_idx = ((bar_close_ms - t0) // BAR_MS).astype(np.int64)
    dense_px = {}
    sigma_eff = {}
    r_1h_map = {}
    for sym in SYMBOLS:
        px_grid = np.full(h_n, np.nan, dtype=np.float64)
        if sym in close_df.columns:
            raw_p = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
            ok = np.isfinite(raw_p) & (raw_p > 0.0)
            px_grid[bar_h_idx[ok]] = raw_p[ok]
        dense_px[sym] = px_grid
        r1 = np.full(h_n, np.nan, dtype=np.float64)
        if h_n > 1:
            valid = np.isfinite(px_grid[1:]) & np.isfinite(px_grid[:-1])
            lr = np.zeros(h_n - 1, dtype=np.float64)
            lr[valid] = np.log(px_grid[1:][valid] / px_grid[:-1][valid])
            valid &= (np.abs(lr) <= 1.0)
            r1[1:][valid] = lr[valid]
        r_1h_map[sym] = r1
        fin = np.isfinite(r1).astype(np.int64)
        rv = np.where(np.isfinite(r1), r1, 0.0)
        cs_n = np.concatenate(([0], np.cumsum(fin)))
        cs_1 = np.concatenate(([0.0], np.cumsum(rv)))
        cs_2 = np.concatenate(([0.0], np.cumsum(rv * rv)))
        sig = np.full(h_n, np.nan, dtype=np.float64)
        sig_fast = np.full(h_n, np.nan, dtype=np.float64)
        sig_slow = np.full(h_n, np.nan, dtype=np.float64)
        for win, min_v in ((48, 24), (480, 240)):
            idx = np.arange(h_n, dtype=np.int64)
            j0 = np.maximum(0, idx - win + 1)
            cnt = cs_n[idx + 1] - cs_n[j0]
            s1 = cs_1[idx + 1] - cs_1[j0]
            s2 = cs_2[idx + 1] - cs_2[j0]
            ok_w = cnt >= min_v
            var = np.full(h_n, np.nan, dtype=np.float64)
            num = np.maximum(0.0, s2[ok_w] - (s1[ok_w] * s1[ok_w]) / cnt[ok_w])
            var[ok_w] = num / (cnt[ok_w] - 1.0)
            ann = np.sqrt(var * 8760.0)
            if win == 48:
                sig_fast = ann
            else:
                sig_slow = ann
        both_ok = np.isfinite(sig_fast) & np.isfinite(sig_slow)
        sig[both_ok] = np.maximum(sig_fast[both_ok], sig_slow[both_ok])
        sigma_eff[sym] = sig
    return t0, h_n, bar_h_idx, dense_px, r_1h_map, sigma_eff


def _price_flat_grid(px_grid):
    n = len(px_grid)
    out = np.zeros(n, dtype=bool)
    if n == 0:
        return out
    s = pd.Series(px_grid, dtype=np.float64)
    cnt = s.rolling(24, min_periods=0).count().to_numpy(dtype=np.float64)
    roll = s.rolling(24, min_periods=1)
    mx = roll.max().to_numpy(dtype=np.float64)
    mn = roll.min().to_numpy(dtype=np.float64)
    md = roll.median().to_numpy(dtype=np.float64)
    h = np.arange(n)
    low = cnt < 2.0
    out[low & (h >= 23)] = True
    ok2 = ~low
    tiny = ok2 & (md <= 1e-30)
    out[tiny] = True
    rest = ok2 & ~(md <= 1e-30)
    out[rest] = (mx[rest] - mn[rest]) <= 1e-12 * md[rest]
    return out


def _dedup_2key_last(key_arr, av_arr, ts_arr, s_arr, l_arr):
    n = len(key_arr)
    if n <= 1:
        return key_arr, av_arr, s_arr, l_arr
    k_eq = key_arr[1:] == key_arr[:-1]
    av_eq = av_arr[1:] == av_arr[:-1]
    is_sorted = bool(
        np.all(
            (key_arr[1:] > key_arr[:-1])
            | (k_eq & (av_arr[1:] > av_arr[:-1]))
            | (k_eq & av_eq & (ts_arr[1:] >= ts_arr[:-1]))
        )
    )
    if not is_sorted:
        order = np.lexsort((ts_arr, av_arr, key_arr))
        key_arr = key_arr[order]
        av_arr = av_arr[order]
        s_arr = s_arr[order]
        l_arr = l_arr[order]
        del order
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (key_arr[:-1] != key_arr[1:]) | (av_arr[:-1] != av_arr[1:])
    keep[-1] = True
    return key_arr[keep], av_arr[keep], s_arr[keep], l_arr[keep]


def _ingest_hb_liq_daily(ctx, cfg, bar_close_ms, day_start_ms, day_close_ms, day_has_close, active_day_mask):
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    n_days = len(day_close_ms)
    n_bars = len(bar_close_ms)
    day_cid0 = int((int(day_close_ms[0]) - shift_ms - 1) // DAY_MS) + 1
    max_close_ms = int(bar_close_ms[-1])
    venues = tuple(cfg["venues"])
    nv = len(venues)
    ex_map = {v: i for i, v in enumerate(venues)}
    var_map = {str(k): k for k in range(1, 8)}
    use_counts = bool(cfg["use_counts"])
    whale_only = bool(cfg["whale_only"])
    s_col = "short_count" if use_counts else "short_liquidation"
    l_col = "long_count" if use_counts else "long_liquidation"

    S_day = {s: {v: np.full(n_days, np.nan, dtype=np.float64) for v in venues} for s in SYMBOLS}
    L_day = {s: {v: np.full(n_days, np.nan, dtype=np.float64) for v in venues} for s in SYMBOLS}
    D_frz = {s: {v: np.zeros(n_days, dtype=bool) for v in venues} for s in SYMBOLS}

    liq_df = ctx.hyblock("hb_liquidation")
    n_rows = 0 if liq_df is None else len(liq_df)
    if n_rows == 0:
        return S_day, L_day, D_frz

    req_cols = ("symbol", "exchange", "variant", "ts", "available_ts", s_col, l_col)
    for col in req_cols:
        if col not in liq_df.columns:
            raise ValueError(f"Missing required hb_liquidation column: {col}")

    sym_ser = liq_df["symbol"]
    ex_ser = liq_df["exchange"]
    var_ser = liq_df["variant"]
    av_ser = liq_df["available_ts"]
    ts_ser = liq_df["ts"]
    s_ser = liq_df[s_col]
    l_ser = liq_df[l_col]
    ex_lut, ex_codes = _cat_lut(ex_ser, ex_map)
    var_lut, var_codes = _cat_lut(var_ser, var_map)
    av_view = _num_view(av_ser)
    ts_view = _num_view(ts_ser)
    s_view = _num_view(s_ser)
    l_view = _num_view(l_ser)

    min_frz_n = 120 if use_counts else 60
    for sym in SYMBOLS:
        sym_map = {sym: 0}
        sym_lut, sym_codes = _cat_lut(sym_ser, sym_map)
        corrupt = np.zeros((nv, n_days), dtype=bool)
        day_frz = np.zeros((nv, n_days), dtype=bool)
        buckets = [[[], [], [], [], []] for _ in range(nv)]

        for st in range(0, n_rows, CHUNK_ROWS):
            en = min(st + CHUNK_ROWS, n_rows)
            sc = _map_chunk(sym_ser, sym_lut, sym_codes, st, en, sym_map)
            m = sc == 0
            del sc
            if not np.any(m):
                continue
            ec = _map_chunk(ex_ser, ex_lut, ex_codes, st, en, ex_map)
            vc = _map_chunk(var_ser, var_lut, var_codes, st, en, var_map)
            m &= (ec >= 0) & (vc >= 1)
            if not np.any(m):
                del ec, vc, m
                continue
            idx = np.flatnonzero(m)
            del m
            av_c, av_okc = _int_chunk(av_ser, av_view, st, en)
            ts_c, ts_okc = _int_chunk(ts_ser, ts_view, st, en)
            av = av_c[idx]
            ts = ts_c[idx]
            ok = av_okc[idx] & ts_okc[idx] & (av > 0) & (av <= max_close_ms) & (av >= ts)
            del av_c, av_okc, ts_c, ts_okc
            if not np.any(ok):
                del ec, vc, idx, av, ts, ok
                continue
            idx = idx[ok]
            av = av[ok]
            ts = ts[ok]
            b_av = ((av - shift_ms - 1) // DAY_MS) + 1 - day_cid0
            ok = (b_av >= 0) & (b_av < n_days)
            if not np.any(ok):
                del ec, vc, idx, av, ts, ok, b_av
                continue
            idx = idx[ok]
            av = av[ok]
            ts = ts[ok]
            b_av = b_av[ok]
            ok = active_day_mask[b_av] & day_has_close[b_av] & (day_close_ms[b_av] >= RAW_MIN_MS)
            if not np.any(ok):
                del ec, vc, idx, av, ts, ok, b_av
                continue
            idx = idx[ok]
            av = av[ok]
            ts = ts[ok]
            b_av = b_av[ok]
            pos = np.searchsorted(bar_close_ms, av, side="left")
            ok = pos < n_bars
            if not np.any(ok):
                del ec, vc, idx, av, ts, ok, b_av, pos
                continue
            idx = idx[ok]
            av = av[ok]
            ts = ts[ok]
            b_av = b_av[ok]
            pos = pos[ok]
            b_bar = ((bar_close_ms[pos] - shift_ms - 1) // DAY_MS) + 1 - day_cid0
            ok = b_bar == b_av
            del pos, b_bar
            if not np.any(ok):
                del ec, vc, idx, av, ts, ok, b_av
                continue
            idx = idx[ok]
            av = av[ok]
            ts = ts[ok]
            b_idx = b_av[ok].astype(np.int64)
            del b_av, ok
            ec_s = ec[idx].astype(np.int64)
            vc_s = vc[idx].astype(np.int64)
            del ec, vc

            s_nn, sv = _val_sel(s_ser, s_view, st, en, idx)
            l_nn, lv = _val_sel(l_ser, l_view, st, en, idx)
            del idx
            if use_counts:
                bad = (s_nn & (~np.isfinite(sv) | (sv < 0.0))) | (l_nn & (~np.isfinite(lv) | (lv < 0.0)))
            else:
                bad = (s_nn & ~np.isfinite(sv)) | (l_nn & ~np.isfinite(lv))
            if np.any(bad):
                corrupt[ec_s[bad], b_idx[bad]] = True
            sv = np.where(s_nn, sv, np.nan)
            lv = np.where(l_nn, lv, np.nan)
            del s_nn, l_nn, bad

            key_dv = (b_idx << 3) | vc_s
            for ei in range(nv):
                em = ec_s == ei
                if np.any(em):
                    bk = buckets[ei]
                    bk[0].append(key_dv[em])
                    bk[1].append(av[em])
                    bk[2].append(ts[em])
                    bk[3].append(sv[em])
                    bk[4].append(lv[em])
            del b_idx, av, ts, ec_s, vc_s, sv, lv, key_dv

        for ei, v in enumerate(venues):
            bk = buckets[ei]
            if not bk[0]:
                continue
            k_all = np.concatenate(bk[0])
            av_all = np.concatenate(bk[1])
            ts_all = np.concatenate(bk[2])
            s_all = np.concatenate(bk[3])
            l_all = np.concatenate(bk[4])
            bk.clear()

            k_all, av_all, s_all, l_all = _dedup_2key_last(k_all, av_all, ts_all, s_all, l_all)
            del ts_all

            d_idx = (k_all >> 3).astype(np.int64)
            v_code = (k_all & 7).astype(np.int64)
            del k_all

            s_num = np.where(np.isfinite(s_all), s_all if use_counts else np.abs(s_all), 0.0)
            l_num = np.where(np.isfinite(l_all), l_all if use_counts else np.abs(l_all), 0.0)
            del s_all, l_all

            min_in_day = np.clip((av_all - day_start_ms[d_idx] - 1) // 60000, 0, 1439)
            pack_dm = (d_idx << 11) | min_in_day
            uniq_dm, inv_dm = np.unique(pack_dm, return_inverse=True)
            inv_dm = np.asarray(inv_dm).reshape(-1)
            min_cnt = np.bincount(uniq_dm >> 11, minlength=n_days)
            s_min = np.bincount(inv_dm, weights=s_num, minlength=len(uniq_dm))
            l_min = np.bincount(inv_dm, weights=l_num, minlength=len(uniq_dm))
            del av_all, min_in_day, pack_dm, inv_dm

            pos_m = (s_min + l_min) > 0.0
            if np.any(pos_m):
                dm_p = uniq_dm[pos_m]
                sp_p = s_min[pos_m]
                lp_p = l_min[pos_m]
                d_p = dm_p >> 11
                u_d, st_d, cnt_d = np.unique(d_p, return_index=True, return_counts=True)
                for d_id, st0, ci in zip(u_d, st_d, cnt_d):
                    if ci < min_frz_n:
                        continue
                    sp = sp_p[st0 : st0 + ci]
                    lp = lp_p[st0 : st0 + ci]
                    mp = dm_p[st0 : st0 + ci]
                    ms = max(float(np.median(sp)), 1.0)
                    ml = max(float(np.median(lp)), 1.0)
                    if (not use_counts) or float(np.max(sp + lp)) >= 2.0:
                        if float(np.ptp(sp)) <= 1e-12 * ms and float(np.ptp(lp)) <= 1e-12 * ml:
                            day_frz[ei, d_id] = True
                            continue
                    same_step = (
                        (mp[1:] == mp[:-1] + 1)
                        & (np.abs(sp[1:] - sp[:-1]) <= 1e-12 * np.maximum(sp[1:], 1.0))
                        & (np.abs(lp[1:] - lp[:-1]) <= 1e-12 * np.maximum(lp[1:], 1.0))
                    )
                    if use_counts:
                        same_step &= ((sp[1:] + lp[1:]) >= 2.0)
                    if np.any(same_step):
                        padded = np.concatenate(([False], same_step, [False]))
                        edges = np.flatnonzero(padded[1:] != padded[:-1])
                        if len(edges) >= 2 and int(np.max(edges[1::2] - edges[0::2])) >= (min_frz_n - 1):
                            day_frz[ei, d_id] = True
                del dm_p, sp_p, lp_p, d_p, u_d, st_d, cnt_d
            del uniq_dm, s_min, l_min, pos_m

            if whale_only:
                wm = v_code >= 4
                s_sum = np.bincount(d_idx[wm], weights=s_num[wm], minlength=n_days)
                l_sum = np.bincount(d_idx[wm], weights=l_num[wm], minlength=n_days)
                del wm
            else:
                s_sum = np.bincount(d_idx, weights=s_num, minlength=n_days)
                l_sum = np.bincount(d_idx, weights=l_num, minlength=n_days)
            del d_idx, v_code, s_num, l_num

            valid_d = (
                active_day_mask
                & day_has_close
                & (~corrupt[ei])
                & (~day_frz[ei])
                & (min_cnt >= 720)
                & (day_close_ms >= RAW_MIN_MS)
            )
            if v == "bybit_perp_coin":
                straddle = (day_start_ms < BYBIT_RESET_MS) & (day_close_ms > BYBIT_RESET_MS)
                valid_d &= ~straddle
                day_frz[ei, straddle] = False
            S_day[sym][v][valid_d] = s_sum[valid_d]
            L_day[sym][v][valid_d] = l_sum[valid_d]
            D_frz[sym][v] = day_frz[ei].copy()
            del s_sum, l_sum, min_cnt, valid_d
        del buckets, corrupt, day_frz

    del liq_df, sym_ser, ex_ser, var_ser, av_ser, ts_ser, s_ser, l_ser
    return S_day, L_day, D_frz


def _ingest_m5_daily(ctx, col_name, close_df, bar_close_ms, day_close_ms, day_has_close):
    n_days = len(day_close_ms)
    n_bars = len(bar_close_ms)
    m5_df = ctx.metric(col_name)
    out = {s: np.full(n_days, np.nan, dtype=np.float64) for s in SYMBOLS}
    frz = {s: np.zeros(n_days, dtype=bool) for s in SYMBOLS}
    if m5_df is None or len(m5_df) == 0:
        return out, frz
    m5_al = m5_df.reindex(close_df.index)
    pos_end = np.searchsorted(bar_close_ms, day_close_ms, side="left")
    is_ratio = col_name in ("taker_buy_sell_ratio", "global_account_ls_ratio")
    for sym in SYMBOLS:
        if sym not in m5_al.columns:
            continue
        ser = m5_al[sym]
        nn = ser.notna().to_numpy(dtype=bool)
        vals = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64)
        bad = nn & (~np.isfinite(vals) | (vals < 0.0))
        if is_ratio:
            soft = nn & (~bad) & ((vals <= 0.0) | (vals > 1000.0))
        else:
            soft = nn & (~bad) & (vals <= 0.0)
        vals_ok = np.where(nn & (~bad) & (~soft), vals, np.nan)
        for d in range(n_days):
            if not day_has_close[d] or day_close_ms[d] < RAW_MIN_MS:
                continue
            hi = int(pos_end[d])
            if hi >= n_bars or bar_close_ms[hi] != day_close_ms[d]:
                continue
            lo = int(np.searchsorted(bar_close_ms, day_close_ms[d] - DAY_MS, side="right"))
            if lo > hi:
                continue
            if np.any(bad[lo : hi + 1]):
                continue
            nn_cnt = int(np.sum(nn[lo : hi + 1]))
            if nn_cnt > 0 and float(np.sum(soft[lo : hi + 1])) / nn_cnt > 0.10:
                continue
            sl = vals_ok[lo : hi + 1]
            fin = sl[np.isfinite(sl)]
            if len(fin) < 12:
                continue
            lo36 = int(np.searchsorted(bar_close_ms, day_close_ms[d] - 36 * BAR_MS, side="right"))
            fin36 = vals_ok[lo36 : hi + 1]
            fin36 = fin36[np.isfinite(fin36)]
            if len(fin36) >= 12 and len(np.unique(np.round(fin36, 10))) < 3:
                frz[sym][d] = True
                continue
            if col_name == "oi":
                lo2 = int(np.searchsorted(bar_close_ms, day_close_ms[d] - 2 * BAR_MS, side="right"))
                fin2 = vals_ok[lo2 : hi + 1]
                fin2 = fin2[np.isfinite(fin2)]
                if len(fin2) >= 1:
                    out[sym][d] = float(fin2[-1])
            elif col_name == "taker_buy_sell_ratio":
                out[sym][d] = float(np.mean(np.log(fin)))
            else:
                pct = 100.0 * fin / (1.0 + fin)
                out[sym][d] = float(np.median(pct))
    return out, frz


def _scan_48h_freeze(S_arr, L_arr):
    n = len(S_arr)
    frz = np.zeros(n, dtype=bool)
    for i in range(n):
        if not (np.isfinite(S_arr[i]) and np.isfinite(L_arr[i])):
            continue
        j0 = max(0, i - 3)
        s_sl = S_arr[j0 : i + 1]
        l_sl = L_arr[j0 : i + 1]
        ok = np.isfinite(s_sl) & np.isfinite(l_sl)
        if int(np.sum(ok)) < 3:
            continue
        sf = s_sl[ok][-3:]
        lf = l_sl[ok][-3:]
        tf = sf + lf
        if np.all(tf > 0.0):
            ms = max(float(np.median(sf)), 1.0)
            ml = max(float(np.median(lf)), 1.0)
            if float(np.ptp(sf)) <= 1e-12 * ms and float(np.ptp(lf)) <= 1e-12 * ml:
                frz[i] = True
    return frz


def _valid_subsets(venues, min_v, req_coin):
    subs = []
    nv = len(venues)
    for mask in range(1, 1 << nv):
        sub = tuple(venues[i] for i in range(nv) if (mask >> i) & 1)
        if len(sub) < min_v:
            continue
        if req_coin and not any(v.endswith("_coin") for v in sub):
            continue
        subs.append(sub)
    subs.sort(key=lambda s: (-len(s), s))
    return subs


def _pool_50_50(phi_map, lv_q):
    lin = [phi_map[v] for v in lv_q if v == "binance_perp_stable"]
    coin = [phi_map[v] for v in lv_q if v != "binance_perp_stable"]
    if lin and coin:
        return 0.5 * lin[0] + 0.5 * (sum(coin) / len(coin))
    if coin:
        return sum(coin) / len(coin)
    return lin[0]


def _unit_r_axis(r_cm, min_pos_win):
    if float(np.std(r_cm, ddof=1)) <= 1e-9:
        return None
    rho_r = _signed_log1p(r_cm, FLOOR_R, min_pos_win)
    if rho_r is None or float(np.std(rho_r, ddof=1)) <= 1e-9:
        return None
    sc_r = _mad10_zero_scale(rho_r, FLOOR_L)
    phi_r = np.tanh(rho_r / (2.0 * sc_r))
    rms_r = _rms(phi_r)
    if rms_r <= 1e-6:
        return None
    return phi_r / max(rms_r, FLOOR_RMS_AXIS)


def _eval_signal(cfg, w_idx, meas_start_ms, meas_close_ms, r_48h, rv_48h, rv_frz_48,
                 S_clean, L_clean, blk_frz, m5_tk_48h, m5_oi_48h, m5_gl_48h, m5_frz):
    mode = cfg["mode"]
    w_len = 180 if cfg["all_days_cal"] else 26
    min_v_win = 90 if cfg["all_days_cal"] else 13
    min_pos_win = 40 if cfg["all_days_cal"] else 8
    w0 = w_idx - w_len + 1
    if w0 < 0:
        return False, False, 0.0

    r_w = r_48h[w0 : w_idx + 1]
    if not np.isfinite(r_w[-1]):
        return False, False, 0.0
    r_fin_mask = np.isfinite(r_w)
    if int(np.sum(r_fin_mask)) < min_v_win:
        return False, False, 0.0

    if mode in ("pos_ret", "neg_ret", "rvol_ret"):
        if mode in ("pos_ret", "neg_ret"):
            u_r = _unit_r_axis(r_w[r_fin_mask], min_pos_win)
            if u_r is None:
                return True, True, 0.0
            return True, False, float(u_r[-1] if mode == "pos_ret" else -u_r[-1])
        rv_w = rv_48h[w0 : w_idx + 1]
        rvf_w = rv_frz_48[w0 : w_idx + 1]
        hd = r_fin_mask & (np.isfinite(rv_w) | rvf_w)
        if not hd[-1] or int(np.sum(hd)) < min_v_win:
            return False, False, 0.0
        if rvf_w[-1]:
            return True, True, 0.0
        cm = r_fin_mask & np.isfinite(rv_w) & (~rvf_w)
        if not cm[-1] or int(np.sum(cm)) < min_v_win:
            return True, True, 0.0
        rv_cm = rv_w[cm]
        if float(np.std(rv_cm, ddof=1)) <= 1e-9:
            return True, True, 0.0
        if float(rv_cm[-1]) < float(np.median(rv_cm)):
            return True, False, 0.0
        u_r2 = _unit_r_axis(r_w[cm], min_pos_win)
        if u_r2 is None:
            return True, True, 0.0
        return True, False, float(u_r2[-1])

    if mode in ("m5_taker_abs", "m5_oi_proxy", "m5_global"):
        if mode == "m5_taker_abs":
            src_arr = m5_tk_48h
        elif mode == "m5_oi_proxy":
            src_arr = m5_oi_48h
        else:
            src_arr = m5_gl_48h
        arr_w = src_arr[w0 : w_idx + 1]
        frz_w = m5_frz[w0 : w_idx + 1]
        hd = (np.isfinite(arr_w) | frz_w) & r_fin_mask
        if not hd[-1] or int(np.sum(hd)) < min_v_win:
            return False, False, 0.0
        if frz_w[-1]:
            return True, True, 0.0
        cm = np.isfinite(arr_w) & (~frz_w) & r_fin_mask
        if not cm[-1] or int(np.sum(cm)) < min_v_win:
            return True, True, 0.0
        x_cm = arr_w[cm]
        if float(np.std(x_cm, ddof=1)) <= 1e-9:
            return True, True, 0.0
        if mode == "m5_global":
            med_x = float(np.median(x_cm))
            sc_x = _mad10_zero_scale(x_cm - med_x, 0.25)
            phi_x = np.tanh(-(x_cm - med_x) / (2.0 * sc_x))
            rms_x = _rms(phi_x)
            if rms_x <= 1e-6:
                return True, True, 0.0
            return True, False, float(phi_x[-1] / max(rms_x, FLOOR_RMS_AXIS))
        r_cm = r_w[cm]
        u_r = _unit_r_axis(r_cm, min_pos_win)
        if u_r is None:
            return True, True, 0.0
        if mode == "m5_taker_abs":
            rho_t = _signed_log1p(x_cm, FLOOR_M5, min_pos_win)
            if rho_t is None or float(np.std(rho_t, ddof=1)) <= 1e-9:
                return True, True, 0.0
            sc_t = _mad10_zero_scale(rho_t, FLOOR_L)
            phi_t = np.tanh(rho_t / (2.0 * sc_t))
            rms_t = _rms(phi_t)
            if rms_t <= 1e-6:
                return True, True, 0.0
            u_t = phi_t / max(rms_t, FLOOR_RMS_AXIS)
            d_m5 = u_r - u_t
            return True, False, float(d_m5[-1] / max(_rms(d_m5), FLOOR_RMS_Z))
        av_o = np.abs(x_cm)
        pos_o = av_o > 0.0
        if int(np.sum(pos_o)) < min_pos_win:
            return True, True, 0.0
        s_o = max(float(np.median(av_o[pos_o])), FLOOR_M5)
        rho_o = np.sign(r_cm) * np.log1p(np.maximum(0.0, -x_cm) / s_o)
        sc_o = _mad10_zero_scale(rho_o, FLOOR_L)
        phi_o = np.tanh(rho_o / (2.0 * sc_o))
        rms_o = _rms(phi_o)
        u_o = (phi_o / max(rms_o, FLOOR_RMS_AXIS)) if rms_o > 1e-6 else np.zeros_like(u_r)
        d_m5 = u_r - u_o
        return True, False, float(d_m5[-1] / max(_rms(d_m5), FLOOR_RMS_Z))

    venues = tuple(cfg["venues"])
    multi = len(venues) > 1
    byb_post = int(meas_close_ms[w_idx]) > BYBIT_RESET_MS
    byb_quar = multi and byb_post and (int(meas_start_ms[w0]) < BYBIT_RESET_MS)
    cand_venues = tuple(v for v in venues if not (v == "bybit_perp_coin" and byb_quar))
    subs = _valid_subsets(cand_venues, cfg["min_v"], cfg["req_coin"])
    if not subs:
        return False, False, 0.0

    hd_map = {}
    lv_map = {}
    for v in cand_venues:
        sv = S_clean[v][w0 : w_idx + 1]
        lv = L_clean[v][w0 : w_idx + 1]
        fv = blk_frz[v][w0 : w_idx + 1]
        if v == "bybit_perp_coin" and byb_post:
            pre = meas_start_ms[w0 : w_idx + 1] < BYBIT_RESET_MS
            sv = np.where(pre, np.nan, sv)
            lv = np.where(pre, np.nan, lv)
            fv = np.where(pre, False, fv)
        fin = np.isfinite(sv) & np.isfinite(lv)
        hd_map[v] = (fin | fv) & r_fin_mask
        lv_map[v] = fin & (~fv) & r_fin_mask

    wd_q = None
    for sub in subs:
        cm_hd = np.ones(w_len, dtype=bool)
        for v in sub:
            cm_hd &= hd_map[v]
        if cm_hd[-1] and int(np.sum(cm_hd)) >= min_v_win:
            wd_q = sub
            break
    if wd_q is None:
        return False, False, 0.0

    for sub in subs:
        cm_w = np.ones(w_len, dtype=bool)
        for v in sub:
            cm_w &= lv_map[v]
        if not cm_w[-1] or int(np.sum(cm_w)) < min_v_win:
            continue
        r_cm = r_w[cm_w]
        u_r = _unit_r_axis(r_cm, min_pos_win)
        if u_r is None:
            continue
        phi_map = {}
        ok_sub = True
        for v in sub:
            sv = S_clean[v][w0 : w_idx + 1][cm_w]
            lv = L_clean[v][w0 : w_idx + 1][cm_w]
            tv = sv + lv
            pos = tv > 0.0
            if int(np.sum(pos)) < min_pos_win:
                ok_sub = False
                break
            s_med = float(np.median(tv[pos]))
            if s_med <= 0.0:
                ok_sub = False
                break
            lam = np.log1p(sv / s_med) - np.log1p(lv / s_med)
            if float(np.std(lam, ddof=1)) <= 1e-9:
                ok_sub = False
                break
            sc_l = _mad10_zero_scale(lam, FLOOR_L)
            phi_map[v] = np.tanh(lam / (2.0 * sc_l))
        if not ok_sub:
            continue

        phi_L_raw = _pool_50_50(phi_map, sub)
        if mode == "rank_deming":
            g_r = _blom_scores(r_cm)
            g_L = _blom_scores(phi_L_raw)
            rms_gr = _rms(g_r)
            rms_gL = _rms(g_L)
            if rms_gr <= 1e-6 or rms_gL <= 1e-6:
                continue
            d_rk = (g_r / max(rms_gr, FLOOR_RMS_AXIS)) - (g_L / max(rms_gL, FLOOR_RMS_AXIS))
            return True, False, float(d_rk[-1] / max(_rms(d_rk), FLOOR_RMS_Z))

        rms_L = _rms(phi_L_raw)
        if rms_L <= 1e-6:
            continue
        u_L = phi_L_raw / max(rms_L, FLOOR_RMS_AXIS)

        if mode == "deming_abs":
            d_vec = u_r - u_L
            return True, False, float(d_vec[-1] / max(_rms(d_vec), FLOOR_RMS_Z))
        if mode == "mech_sum":
            m_vec = u_r + u_L
            return True, False, float(m_vec[-1] / max(_rms(m_vec), FLOOR_RMS_Z))
        if mode == "pos_liq":
            return True, False, float(u_L[-1])
        if mode == "neg_liq":
            return True, False, float(-u_L[-1])
        if mode == "ols_orth_ret":
            b_lr = float(np.clip(np.dot(u_L, u_r) / max(float(np.dot(u_r, u_r)), 1e-12), -2.0, 2.0))
            e_vec = b_lr * u_r - u_L
            return True, False, float(e_vec[-1] / max(_rms(e_vec), FLOOR_RMS_Z))
        if mode == "convex_orth_ret":
            X = np.column_stack((u_r, u_r * np.abs(u_r)))
            gram = X.T @ X + 1e-9 * np.eye(2)
            beta = np.clip(np.linalg.solve(gram, X.T @ (-u_L)), -2.0, 2.0)
            e_vec = (-u_L) - (X @ beta)
            if float(np.std(e_vec, ddof=1)) <= 1e-9:
                continue
            return True, False, float(e_vec[-1] / max(_rms(e_vec), FLOOR_RMS_Z))

    return True, True, 0.0


def target_weights(ctx, params=None):
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)
    prof = "p01"
    if params is not None and params.get("profile") is not None:
        prof = str(params["profile"])
    if prof not in PROFILE_OVERRIDES:
        raise ValueError(f"Unknown profile: {prof}")
    cfg = _make_cfg(PROFILE_OVERRIDES[prof])

    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    t0, h_n, bar_h_idx, dense_px, r_1h_map, sigma_eff = _build_dense_1h(close_df, bar_close_ms)

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    cid0 = int((int(bar_close_ms[0]) - shift_ms - 1) // DAY_MS) + 1
    cid1 = int((int(bar_close_ms[-1]) - shift_ms - 1) // DAY_MS) + 1
    n_days = cid1 - cid0 + 1
    day_close_ms = (np.arange(cid0, cid1 + 1, dtype=np.int64) * DAY_MS) + shift_ms
    day_start_ms = day_close_ms - DAY_MS
    pos_d = np.searchsorted(bar_close_ms, day_close_ms, side="left")
    day_has_close = (pos_d < n_bars) & (bar_close_ms[np.minimum(pos_d, n_bars - 1)] == day_close_ms)

    anchor_mod_ms = (int(cfg["anchor_h"]) % 168) * BAR_MS
    if cfg["all_days_cal"]:
        seq_days = np.arange(1, n_days, dtype=np.int64)
        active_day_mask = np.ones(n_days, dtype=bool)
    else:
        seq_days = np.flatnonzero((day_close_ms % WEEK_MS == anchor_mod_ms) & (np.arange(n_days) >= 1))
        active_day_mask = np.zeros(n_days, dtype=bool)
        active_day_mask[seq_days] = True
        active_day_mask[seq_days - 1] = True
    n_seq = len(seq_days)
    meas_close_ms = day_close_ms[seq_days]
    meas_start_ms = meas_close_ms - MEAS_MS

    need_hb = cfg["mode"] not in ("pos_ret", "neg_ret", "rvol_ret", "m5_taker_abs", "m5_oi_proxy", "m5_global")
    if need_hb:
        S_day, L_day, D_frz = _ingest_hb_liq_daily(
            ctx, cfg, bar_close_ms, day_start_ms, day_close_ms, day_has_close, active_day_mask
        )
    else:
        S_day, L_day, D_frz = {}, {}, {}
    m5_tk_d, m5_tk_frz = ({}, {})
    m5_oi_d, m5_oi_frz = ({}, {})
    m5_gl_d, m5_gl_frz = ({}, {})
    if cfg["mode"] == "m5_taker_abs":
        m5_tk_d, m5_tk_frz = _ingest_m5_daily(ctx, "taker_buy_sell_ratio", close_df, bar_close_ms, day_close_ms, day_has_close)
    elif cfg["mode"] == "m5_oi_proxy":
        m5_oi_d, m5_oi_frz = _ingest_m5_daily(ctx, "oi", close_df, bar_close_ms, day_close_ms, day_has_close)
    elif cfg["mode"] == "m5_global":
        m5_gl_d, m5_gl_frz = _ingest_m5_daily(ctx, "global_account_ls_ratio", close_df, bar_close_ms, day_close_ms, day_has_close)

    lag_ms = int(cfg["lag_h"]) * BAR_MS
    hold_ms = int(cfg["hold_h"]) * BAR_MS
    dec_exec_map = {}
    for wi in range(n_seq):
        if (int(meas_close_ms[wi]) % WEEK_MS) == anchor_mod_ms:
            dec_exec_map[int(meas_close_ms[wi]) + lag_ms] = wi

    use_counts = bool(cfg["use_counts"])
    out_w = np.zeros((n_bars, len(SYMBOLS)), dtype=np.float64)
    for si, sym in enumerate(SYMBOLS):
        px_h = dense_px[sym]
        r1_h = r_1h_map[sym]
        sig_h = sigma_eff[sym]
        flat_h = _price_flat_grid(px_h)

        r_48h = np.full(n_seq, np.nan, dtype=np.float64)
        rv_48h = np.full(n_seq, np.nan, dtype=np.float64)
        rv_frz_48 = np.zeros(n_seq, dtype=bool)
        for wi in range(n_seq):
            d = int(seq_days[wi])
            h_end = int((int(day_close_ms[d]) - t0) // BAR_MS)
            h_beg = h_end - 48
            if 0 <= h_beg and h_end < h_n:
                p0 = px_h[h_beg]
                p1 = px_h[h_end]
                if np.isfinite(p0) and np.isfinite(p1) and p0 > 0.0 and p1 > 0.0:
                    lr = math.log(p1 / p0)
                    if abs(lr) <= 1.0:
                        r_48h[wi] = lr
                sl_r = r1_h[h_beg + 1 : h_end + 1]
                fin_r = sl_r[np.isfinite(sl_r)]
                if len(fin_r) >= 24:
                    msq = float(np.mean(fin_r * fin_r))
                    if msq <= 1e-24:
                        rv_frz_48[wi] = True
                    else:
                        rv_48h[wi] = 0.5 * math.log(msq)

        S_clean = {}
        L_clean = {}
        blk_frz = {}
        if need_hb:
            for v in cfg["venues"]:
                sd = S_day[sym][v]
                ld = L_day[sym][v]
                dfz = D_frz[sym][v]
                s48 = np.full(n_seq, np.nan, dtype=np.float64)
                l48 = np.full(n_seq, np.nan, dtype=np.float64)
                frz_d48 = np.zeros(n_seq, dtype=bool)
                for wi in range(n_seq):
                    d = int(seq_days[wi])
                    if dfz[d - 1] or dfz[d]:
                        frz_d48[wi] = True
                        continue
                    if np.isfinite(sd[d - 1]) and np.isfinite(sd[d]) and np.isfinite(ld[d - 1]) and np.isfinite(ld[d]):
                        tot_d = sd[d] + ld[d]
                        if (
                            tot_d > 0.0
                            and (not use_counts or tot_d >= 10.0)
                            and abs(sd[d] - sd[d - 1]) <= 1e-12 * max(sd[d], 1.0)
                            and abs(ld[d] - ld[d - 1]) <= 1e-12 * max(ld[d], 1.0)
                        ):
                            frz_d48[wi] = True
                            continue
                        s48[wi] = sd[d - 1] + sd[d]
                        l48[wi] = ld[d - 1] + ld[d]
                frz_w48 = _scan_48h_freeze(s48, l48)
                frz_all = frz_d48 | frz_w48
                S_clean[v] = np.where(frz_all, np.nan, s48)
                L_clean[v] = np.where(frz_all, np.nan, l48)
                blk_frz[v] = frz_all

        m5_tk_48 = np.full(n_seq, np.nan, dtype=np.float64)
        m5_oi_48 = np.full(n_seq, np.nan, dtype=np.float64)
        m5_gl_48 = np.full(n_seq, np.nan, dtype=np.float64)
        m5_frz_48 = np.zeros(n_seq, dtype=bool)
        if cfg["mode"] == "m5_taker_abs":
            td = m5_tk_d[sym]
            tf = m5_tk_frz[sym]
            for wi in range(n_seq):
                d = int(seq_days[wi])
                m5_frz_48[wi] = bool(tf[d - 1] or tf[d])
                if (not m5_frz_48[wi]) and np.isfinite(td[d - 1]) and np.isfinite(td[d]):
                    m5_tk_48[wi] = 0.5 * (td[d - 1] + td[d])
        elif cfg["mode"] == "m5_oi_proxy":
            od = m5_oi_d[sym]
            of = m5_oi_frz[sym]
            for wi in range(n_seq):
                d = int(seq_days[wi])
                if d >= 2:
                    m5_frz_48[wi] = bool(of[d - 2] or of[d - 1] or of[d])
                    if (not m5_frz_48[wi]) and np.isfinite(od[d - 2]) and np.isfinite(od[d]) and od[d - 2] > 0.0 and od[d] > 0.0:
                        do = math.log(od[d] / od[d - 2])
                        if abs(do) <= 1.0:
                            m5_oi_48[wi] = do
        elif cfg["mode"] == "m5_global":
            gd = m5_gl_d[sym]
            gf = m5_gl_frz[sym]
            for wi in range(n_seq):
                d = int(seq_days[wi])
                m5_frz_48[wi] = bool(gf[d - 1] or gf[d])
                if (not m5_frz_48[wi]) and np.isfinite(gd[d - 1]) and np.isfinite(gd[d]):
                    m5_gl_48[wi] = 0.5 * (gd[d - 1] + gd[d])

        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        active_exit_ms = -1
        entry_px = np.nan
        entry_sig_lock = np.nan

        for bi in range(n_bars):
            ts_now = int(bar_close_ms[bi])
            hi = int(bar_h_idx[bi])
            px_now = px_h[hi]

            if not (np.isfinite(px_now) and px_now > 0.0):
                dir_state, locked_w, locked_sigma, active_exit_ms, entry_px, entry_sig_lock = 0, 0.0, np.nan, -1, np.nan, np.nan
                out_w[bi, si] = 0.0
                continue

            if flat_h[hi]:
                dir_state, locked_w, locked_sigma, active_exit_ms, entry_px, entry_sig_lock = 0, 0.0, np.nan, -1, np.nan, np.nan
                out_w[bi, si] = 0.0
                continue

            fresh_event = False
            is_dec = (ts_now >= BASE_ACTIVE_START_MS) and (ts_now in dec_exec_map)

            if dir_state != 0 and ts_now >= active_exit_ms:
                if not (cfg["cont_roll"] and is_dec and ts_now == active_exit_ms):
                    dir_state, locked_w, locked_sigma, active_exit_ms, entry_px, entry_sig_lock = 0, 0.0, np.nan, -1, np.nan, np.nan
                    fresh_event = True

            if is_dec:
                wi = dec_exec_map[ts_now]
                sig_valid, flat_db, z_val = _eval_signal(
                    cfg, wi, meas_start_ms, meas_close_ms, r_48h, rv_48h, rv_frz_48,
                    S_clean, L_clean, blk_frz, m5_tk_48, m5_oi_48, m5_gl_48, m5_frz_48
                )
                new_dir = 0
                if sig_valid and (not flat_db) and np.isfinite(z_val):
                    if cfg["weak_band"]:
                        if 0.0 < abs(z_val) < cfg["th_in"]:
                            new_dir = 1 if z_val > 0.0 else -1
                    else:
                        if z_val >= cfg["th_in"]:
                            new_dir = 1
                        elif z_val <= -cfg["th_in"]:
                            new_dir = -1

                if cfg["cont_roll"] and dir_state != 0 and ts_now == active_exit_ms:
                    if new_dir == dir_state:
                        active_exit_ms = ts_now + hold_ms
                    else:
                        dir_state, locked_w, locked_sigma, active_exit_ms, entry_px, entry_sig_lock = 0, 0.0, np.nan, -1, np.nan, np.nan
                        fresh_event = True

                if dir_state == 0 and new_dir != 0:
                    se = sig_h[hi]
                    if np.isfinite(se):
                        eff = max(float(se), V_FLR)
                        dir_state = new_dir
                        locked_w = min(W_CAP, V_TGT / eff)
                        locked_sigma = eff
                        active_exit_ms = ts_now + hold_ms
                        entry_px = float(px_now)
                        entry_sig_lock = eff
                        fresh_event = True

            if cfg["midweek_stop"] and dir_state != 0 and (not fresh_event) and np.isfinite(entry_px) and entry_px > 0.0:
                cum_r = float(dir_state) * math.log(float(px_now) / entry_px)
                if cum_r <= -2.0 * (entry_sig_lock / math.sqrt(365.0)):
                    dir_state, locked_w, locked_sigma, active_exit_ms, entry_px, entry_sig_lock = 0, 0.0, np.nan, -1, np.nan, np.nan
                    fresh_event = True

            if dir_state != 0 and (not fresh_event):
                se = sig_h[hi]
                if np.isfinite(se):
                    eff_now = max(float(se), V_FLR)
                    if eff_now >= 1.50 * locked_sigma:
                        locked_w = min(locked_w, min(W_CAP, V_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now

            out_w[bi, si] = float(dir_state * locked_w) if dir_state != 0 else 0.0

    gross = np.sum(np.abs(out_w), axis=1)
    over = gross > 1.0
    if np.any(over):
        out_w[over] = out_w[over] / gross[over, None]

    if cfg["negate_out"]:
        out_w = -out_w
    if cfg["leg_mode"] == "long_only":
        out_w = np.maximum(out_w, 0.0)
    elif cfg["leg_mode"] == "short_only":
        out_w = np.minimum(out_w, 0.0)

    res = pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
    cols = [s for s in SYMBOLS if s in close_df.columns]
    return res[cols]
