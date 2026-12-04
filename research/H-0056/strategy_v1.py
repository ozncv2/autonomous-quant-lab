import math

import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_global_accounts@binance_perp_coin",
    "hb_global_accounts@bybit_perp_coin",
    "hb_global_accounts@okx_perp_coin",
    "hb_global_accounts@binance_perp_stable",
    "hb_funding_rate@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "funding",
    "metrics_5m",
]

ONE_MIN_MS = 60_000
FIVE_MIN_MS = 300_000
BAR_MS = 3_600_000
EIGHT_H_MS = 28_800_000
DAY_MS = 86_400_000
CHUNK_ROWS = 2_000_000

POS_VENUES = ("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin", "binance_perp_stable")
COIN3_POS = ("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin")
POS_MIN_BKT = {"binance_perp_coin": 72, "bybit_perp_coin": 6, "okx_perp_coin": 6, "binance_perp_stable": 72}

FUND_VENUES = ("binance_perp_stable", "binance_perp_coin", "bybit_perp_coin")
FUND_COIN_IDX = {1, 2}

W90_DAYS = 90
MIN_W90_DAYS = 45
W90_SLOTS = 270
MIN_W90_SLOTS = 135
FLOOR_G = 0.25
FLOOR_F = 0.002
FLOOR_RET = 0.005
FLOOR_RV = 0.05
FLOOR_RMS_POS = 0.15
FLOOR_RMS_F = 0.25
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
SYM_CAP = 0.175
VOL_TRIM_MULT = 1.50
OUTAGE_SIG_MS = 72 * BAR_MS
OUTAGE_KLINE_MS = 96 * BAR_MS

RAW_START_BASE_MS = int(pd.Timestamp("2023-12-24T00:00:00Z").timestamp()) * 1000
MEAN_START_BASE_MS = int(pd.Timestamp("2024-01-11T00:00:00Z").timestamp()) * 1000
ACTIVE_START_BASE_MS = int(pd.Timestamp("2024-05-01T00:00:00Z").timestamp()) * 1000

I64_MIN = np.iinfo(np.int64).min


def _build_profile_cfg(profile):
    base = {
        "mode": "climax_gate",
        "shift_h": -1,
        "h_pos": 4.0,
        "h_cyc": 3.0,
        "imm_w": 0.50,
        "tau_f": 1.25,
        "k_f": 0.50,
        "climax_veto": 1.50,
        "th_in": 0.85,
        "p_min": 0.35,
        "th_out": 0.00,
        "lag_days": 0,
        "sign_mult": 1.0,
        "fund_sign": 1.0,
        "pos_venues": COIN3_POS,
        "min_pos_v": 2,
        "fund_venues": FUND_VENUES,
        "min_fund_v": 2,
        "req_coin_f": True,
        "fund_col": "indicative_funding_rate",
        "use_med_center_f": True,
        "ret_orth": False,
        "leg_mode": "both",
    }
    ov = {
        "p01": {},
        "p02": {"h_pos": 6.0},
        "p03": {"h_pos": 2.0},
        "p04": {"lag_days": 1},
        "p05": {"mode": "pos_only", "k_f": 0.0, "climax_veto": 1e9},
        "p06": {"mode": "kl_trend"},
        "p07": {"mode": "kl_rvol_ret"},
        "p08": {"mode": "ret_climax"},
        "p09": {"mode": "sym_linear"},
        "p10": {"k_f": 0.0},
        "p11": {"mode": "fund_only"},
        "p12": {"fund_sign": -1.0},
        "p13": {"tau_f": 1.00, "climax_veto": 1.25},
        "p14": {"sign_mult": -1.0},
        "p15": {"mode": "native_twin", "shift_h": 1},
        "p16": {"imm_w": 1.00},
        "p17": {"h_cyc": 6.0},
        "p18": {"mode": "native_m5_only"},
        "p19": {"fund_col": "funding_rate", "shift_h": 1},
        "p20": {"use_med_center_f": False},
        "p21": {"pos_venues": ("binance_perp_coin",), "min_pos_v": 1},
        "p22": {"pos_venues": ("bybit_perp_coin",), "min_pos_v": 1},
        "p23": {"pos_venues": ("okx_perp_coin",), "min_pos_v": 1},
        "p24": {"pos_venues": ("binance_perp_stable",), "min_pos_v": 1},
        "p25": {"fund_venues": ("binance_perp_stable",), "min_fund_v": 1, "req_coin_f": False},
        "p26": {"min_pos_v": 3, "min_fund_v": 3},
        "p27": {"ret_orth": True},
        "p28": {"shift_h": 7},
        "p29": {"leg_mode": "long"},
        "p30": {"leg_mode": "short"},
    }
    if profile not in ov:
        raise ValueError(f"Unknown profile: {profile}")
    base.update(ov[profile])
    return base


def _index_to_utc_ms(idx):
    if pd.api.types.is_integer_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.int64).copy()
    if pd.api.types.is_float_dtype(idx.dtype):
        arr = np.asarray(idx, dtype=np.float64)
        if not np.all(np.isfinite(arr)):
            raise ValueError("Non-finite values detected in timestamp index")
        return np.rint(arr).astype(np.int64)
    if idx.isna().any():
        raise ValueError("NaT values detected in timestamp index")
    dti = pd.DatetimeIndex(idx)
    if dti.tz is not None:
        dti = dti.tz_convert("UTC").tz_localize(None)
    ds = str(dti.dtype)
    raw = dti.asi8
    if "[ns]" in ds:
        return (raw // 1_000_000).astype(np.int64)
    if "[us]" in ds:
        return (raw // 1_000).astype(np.int64)
    if "[ms]" in ds:
        return raw.astype(np.int64, copy=True)
    if "[s]" in ds:
        return (raw * 1_000).astype(np.int64)
    raise ValueError(f"Unsupported datetime dtype: {ds}")


def _series_to_utc_ms(s):
    if pd.api.types.is_datetime64_any_dtype(s):
        dti = pd.DatetimeIndex(s)
        ok = ~dti.isna()
        if dti.tz is not None:
            dti = dti.tz_convert("UTC").tz_localize(None)
        ds = str(dti.dtype)
        raw = dti.asi8
        out = np.zeros(len(raw), dtype=np.int64)
        if "[ns]" in ds:
            out[ok] = raw[ok] // 1_000_000
        elif "[us]" in ds:
            out[ok] = raw[ok] // 1_000
        elif "[ms]" in ds:
            out[ok] = raw[ok]
        elif "[s]" in ds:
            out[ok] = raw[ok] * 1_000
        else:
            raise ValueError(f"Unsupported datetime dtype: {ds}")
        return out, np.asarray(ok, dtype=bool)
    arr = pd.to_numeric(s, errors="coerce").to_numpy(dtype=np.float64, copy=False)
    ok = np.isfinite(arr)
    out = np.zeros(len(arr), dtype=np.int64)
    if np.any(ok):
        med_abs = float(np.median(np.abs(arr[ok])))
        if med_abs >= 1e17:
            out[ok] = np.rint(arr[ok] / 1_000_000.0).astype(np.int64)
        elif med_abs >= 1e14:
            out[ok] = np.rint(arr[ok] / 1_000.0).astype(np.int64)
        elif med_abs >= 1e11:
            out[ok] = np.rint(arr[ok]).astype(np.int64)
        else:
            out[ok] = np.rint(arr[ok] * 1_000.0).astype(np.int64)
    return out, ok


def _map_cat_codes(series, allowed_map):
    codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(len(uniques), -1, dtype=np.int16)
    for i, val in enumerate(uniques):
        if pd.notna(val):
            s_val = str(val)
            if s_val in allowed_map:
                lut[i] = allowed_map[s_val]
    out = np.full(len(codes), -1, dtype=np.int16)
    valid = codes >= 0
    out[valid] = lut[codes[valid]]
    return out


def _chunk_bounds(df):
    n = len(df)
    bounds = []
    start = 0
    has_av = "available_ts" in df.columns
    av_col = df["available_ts"] if has_av else None
    while start < n:
        end = min(start + CHUNK_ROWS, n)
        if has_av:
            while end < n and av_col.iat[end] == av_col.iat[end - 1]:
                end += 1
        bounds.append((start, end))
        start = end
    return bounds


def _winsor_med_mad(x, floor):
    lo, hi = np.percentile(x, [5.0, 95.0])
    xw = np.clip(x, lo, hi)
    med = float(np.median(xw))
    mad = float(np.median(np.abs(xw - med)))
    return med, max(1.4826 * mad, floor)


def _clip_free_ema(u, valid_mask, start_i, half_life):
    n = len(u)
    ema = np.full(n, np.nan, dtype=np.float64)
    reach = np.zeros(n, dtype=bool)
    last_t = -1
    cur = np.nan
    for t in range(max(0, start_i), n):
        if valid_mask[t] and np.isfinite(u[t]):
            if last_t < 0:
                cur = float(u[t])
            else:
                decay = 2.0 ** (-(t - last_t) / half_life)
                cur = decay * cur + (1.0 - decay) * float(u[t])
            ema[t] = cur
            reach[t] = True
            last_t = t
    return ema, reach


def _ingest_hb_global_accounts(df, day_cid0, n_days, shift_ms, max_av_ms):
    n_s, n_v = len(SYMBOLS), len(POS_VENUES)
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    exch_map = {e: i for i, e in enumerate(POS_VENUES)}
    total_slots = n_s * n_v * n_days * 288
    best_av = np.full(total_slots, I64_MIN, dtype=np.int64)
    best_ts = np.full(total_slots, I64_MIN, dtype=np.int64)
    best_val = np.full(total_slots, np.nan, dtype=np.float64)
    seen = np.zeros(total_slots, dtype=bool)

    has_av = "available_ts" in df.columns
    has_sp = "short_pct" in df.columns
    has_ls = "ls_ratio" in df.columns
    has_var = "variant" in df.columns

    for start, end in _chunk_bounds(df):
        ch = df.iloc[start:end]
        sc = _map_cat_codes(ch["symbol"], sym_map)
        vc = _map_cat_codes(ch["exchange"], exch_map)
        m = (sc >= 0) & (vc >= 0)
        if has_var:
            m &= _map_cat_codes(ch["variant"], {"native": 0}) == 0
        if not np.any(m):
            continue
        sel = np.flatnonzero(m)
        sub = ch.iloc[sel]
        s_i = sc[sel].astype(np.int64)
        v_i = vc[sel].astype(np.int64)
        ts_c, ts_ok = _series_to_utc_ms(sub["ts"])
        if has_av:
            av_c, av_ok = _series_to_utc_ms(sub["available_ts"])
        else:
            av_c, av_ok = ts_c + ONE_MIN_MS, ts_ok
        t_ok = ts_ok & av_ok & (av_c >= ts_c) & (av_c <= max_av_ms)
        if not np.any(t_ok):
            continue
        day_idx = ((av_c - shift_ms - 1) // DAY_MS + 1) - day_cid0
        t_ok &= (day_idx >= 0) & (day_idx < n_days)
        if not np.any(t_ok):
            continue
        kr = np.flatnonzero(t_ok)
        s_i, v_i, ts_c, av_c, day_idx = s_i[kr], v_i[kr], ts_c[kr], av_c[kr], day_idx[kr]
        sub_t = sub.iloc[kr]

        lp = pd.to_numeric(sub_t["long_pct"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
        val = np.full(len(lp), np.nan, dtype=np.float64)
        blank = ~np.isfinite(lp)
        lp_ok = np.isfinite(lp) & (lp >= 0.0) & (lp <= 100.0)
        if has_sp:
            sp = pd.to_numeric(sub_t["short_pct"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
            blank &= ~np.isfinite(sp)
            sp_bad = np.isfinite(sp) & ((sp < 0.0) | (sp > 100.0) | (np.abs(lp + sp - 100.0) > 1.0))
            use_lp = lp_ok & (~sp_bad)
        else:
            use_lp = lp_ok
        val[use_lp] = lp[use_lp]
        if has_ls:
            ls = pd.to_numeric(sub_t["ls_ratio"], errors="coerce").to_numpy(dtype=np.float64, copy=False)
            blank &= ~np.isfinite(ls)
            use_ls = (~use_lp) & np.isfinite(ls) & (ls > 0.0)
            val[use_ls] = 100.0 * ls[use_ls] / (1.0 + ls[use_ls])

        day_start_ms = (day_cid0 + day_idx - 1) * DAY_MS + shift_ms
        bkt = (av_c - day_start_ms - 1) // FIVE_MIN_MS
        flat = ((s_i * n_v + v_i) * n_days + day_idx) * 288 + bkt
        row_pos = np.arange(len(flat), dtype=np.int64)
        ord_i = np.lexsort((row_pos, ts_c, av_c, flat))
        f_s = flat[ord_i]
        a_s = av_c[ord_i]
        t_s = ts_c[ord_i]
        last_key = np.empty(len(ord_i), dtype=bool)
        last_key[-1] = True
        last_key[:-1] = (f_s[:-1] != f_s[1:]) | (a_s[:-1] != a_s[1:]) | (t_s[:-1] != t_s[1:])
        surv = ord_i[last_key]
        surv = surv[~blank[surv]]
        if len(surv) == 0:
            continue
        f_v = flat[surv]
        keep = np.empty(len(surv), dtype=bool)
        keep[-1] = True
        keep[:-1] = f_v[:-1] != f_v[1:]
        win = surv[keep]
        u = flat[win]
        av_u, ts_u, val_u = av_c[win], ts_c[win], val[win]
        upd = (~seen[u]) | (av_u > best_av[u]) | ((av_u == best_av[u]) & (ts_u >= best_ts[u]))
        uu = u[upd]
        best_av[uu] = av_u[upd]
        best_ts[uu] = ts_u[upd]
        best_val[uu] = val_u[upd]
        seen[uu] = True

    vals_4d = best_val.reshape(n_s, n_v, n_days, 288)
    seen_4d = seen.reshape(n_s, n_v, n_days, 288)
    raw = np.full((n_s, n_v, n_days), np.nan, dtype=np.float64)
    frz = np.zeros((n_s, n_v, n_days), dtype=bool)

    for s_i in range(n_s):
        for v_i, v_name in enumerate(POS_VENUES):
            min_b = POS_MIN_BKT[v_name]
            prev_m = np.nan
            same_run = 0
            for d in range(n_days):
                n_sn = int(seen_4d[s_i, v_i, d].sum())
                if n_sn < min_b:
                    continue
                vv = vals_4d[s_i, v_i, d]
                fin = np.isfinite(vv)
                n_fn = int(fin.sum())
                if n_fn < min_b or ((n_sn - n_fn) / float(n_sn)) > 0.10:
                    continue
                fv = vv[fin]
                med = float(np.median(fv))
                rng = float(np.max(fv) - np.min(fv))
                if np.isfinite(prev_m) and abs(med - prev_m) <= 1e-12:
                    same_run += 1
                else:
                    same_run = 1
                prev_m = med
                if rng <= 1e-12 or same_run >= 3:
                    frz[s_i, v_i, d] = True
                else:
                    raw[s_i, v_i, d] = med
    raw[frz] = np.nan
    return raw, frz


def _ingest_hb_funding_rate(df, day_cid0, n_days, shift_ms, max_av_ms, col_name):
    n_s, n_v, n_slots = len(SYMBOLS), len(FUND_VENUES), 3 * n_days
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    exch_map = {e: i for i, e in enumerate(FUND_VENUES)}
    slot8_cid0 = 3 * day_cid0 - 2
    total_cells = n_s * n_v * n_slots * 60
    best_av = np.full(total_cells, I64_MIN, dtype=np.int64)
    best_ts = np.full(total_cells, I64_MIN, dtype=np.int64)
    best_val = np.full(total_cells, np.nan, dtype=np.float64)
    seen = np.zeros(total_cells, dtype=bool)

    has_av = "available_ts" in df.columns
    has_var = "variant" in df.columns

    for start, end in _chunk_bounds(df):
        ch = df.iloc[start:end]
        sc = _map_cat_codes(ch["symbol"], sym_map)
        vc = _map_cat_codes(ch["exchange"], exch_map)
        m = (sc >= 0) & (vc >= 0)
        if has_var:
            m &= _map_cat_codes(ch["variant"], {"native": 0}) == 0
        if not np.any(m):
            continue
        sel = np.flatnonzero(m)
        sub = ch.iloc[sel]
        s_i = sc[sel].astype(np.int64)
        v_i = vc[sel].astype(np.int64)
        ts_c, ts_ok = _series_to_utc_ms(sub["ts"])
        if has_av:
            av_c, av_ok = _series_to_utc_ms(sub["available_ts"])
        else:
            av_c, av_ok = ts_c + ONE_MIN_MS, ts_ok
        t_ok = ts_ok & av_ok & (av_c >= ts_c) & (av_c <= max_av_ms)
        if not np.any(t_ok):
            continue
        slot8_cid = (av_c - shift_ms - 1) // EIGHT_H_MS + 1
        slot8_idx = slot8_cid - slot8_cid0
        slot_close_ms = slot8_cid * EIGHT_H_MS + shift_ms
        win_off = av_c - (slot_close_ms - BAR_MS)
        t_ok &= (slot8_idx >= 0) & (slot8_idx < n_slots) & (win_off > 0) & (win_off <= BAR_MS)
        if not np.any(t_ok):
            continue
        kr = np.flatnonzero(t_ok)
        s_i, v_i = s_i[kr], v_i[kr]
        ts_c, av_c, slot8_idx, win_off = ts_c[kr], av_c[kr], slot8_idx[kr], win_off[kr]
        sub_t = sub.iloc[kr]

        val = pd.to_numeric(sub_t[col_name], errors="coerce").to_numpy(dtype=np.float64, copy=True)
        bad_v = (~np.isfinite(val)) | (np.abs(val) > 5.0)
        val[bad_v] = np.nan

        min_i = (win_off - 1) // ONE_MIN_MS
        flat = ((s_i * n_v + v_i) * n_slots + slot8_idx) * 60 + min_i
        row_pos = np.arange(len(flat), dtype=np.int64)
        ord_i = np.lexsort((row_pos, ts_c, av_c, flat))
        f_s = flat[ord_i]
        keep = np.empty(len(ord_i), dtype=bool)
        keep[-1] = True
        keep[:-1] = f_s[:-1] != f_s[1:]
        win = ord_i[keep]
        u = flat[win]
        av_u, ts_u, val_u = av_c[win], ts_c[win], val[win]
        upd = (~seen[u]) | (av_u > best_av[u]) | ((av_u == best_av[u]) & (ts_u >= best_ts[u]))
        uu = u[upd]
        best_av[uu] = av_u[upd]
        best_ts[uu] = ts_u[upd]
        best_val[uu] = val_u[upd]
        seen[uu] = True

    vals_4d = best_val.reshape(n_s, n_v, n_slots, 60)
    seen_4d = seen.reshape(n_s, n_v, n_slots, 60)
    raw = np.full((n_s, n_v, n_slots), np.nan, dtype=np.float64)
    frz = np.zeros((n_s, n_v, n_slots), dtype=bool)

    for s_i in range(n_s):
        for v_i in range(n_v):
            prev_f = np.nan
            same_run = 0
            for sl in range(n_slots):
                n_sn = int(seen_4d[s_i, v_i, sl].sum())
                if n_sn < 10:
                    continue
                vv = vals_4d[s_i, v_i, sl]
                fin = np.isfinite(vv)
                n_fn = int(fin.sum())
                if n_fn < 10 or ((n_sn - n_fn) / float(n_sn)) > 0.10:
                    continue
                med = float(np.median(vv[fin]))
                is_db = (abs(med - 0.01) <= 1e-6) or (abs(med) <= 1e-6)
                if (not is_db) and np.isfinite(prev_f) and abs(med - prev_f) <= 1e-9:
                    same_run += 1
                else:
                    same_run = 1 if not is_db else 0
                prev_f = med
                if (not is_db) and same_run >= 15:
                    frz[s_i, v_i, sl] = True
                else:
                    raw[s_i, v_i, sl] = med
    raw[frz] = np.nan
    return raw, frz


def _ingest_metrics_glob(ctx, day_cid0, n_days, shift_ms, max_av_ms, bar_open_ms):
    m5 = ctx.metric("global_account_ls_ratio")
    n_s = len(SYMBOLS)
    raw = np.full((n_s, 1, n_days), np.nan, dtype=np.float64)
    frz = np.zeros((n_s, 1, n_days), dtype=bool)
    if m5 is None or len(m5) == 0:
        return raw, frz
    ts_ms = _index_to_utc_ms(m5.index)
    aligned = len(ts_ms) == len(bar_open_ms) and bool(np.array_equal(ts_ms, bar_open_ms))
    if aligned:
        av_ms = ts_ms + BAR_MS
        min_cnt = max(1, int(math.ceil(72.0 * FIVE_MIN_MS / BAR_MS)))
    else:
        av_ms = ts_ms + FIVE_MIN_MS
        min_cnt = 72
    day_idx = ((av_ms - shift_ms - 1) // DAY_MS + 1) - day_cid0
    valid_t = (av_ms <= max_av_ms) & (day_idx >= 0) & (day_idx < n_days)
    if not np.any(valid_t):
        return raw, frz
    d_sel = day_idx[valid_t]
    order = np.argsort(d_sel, kind="mergesort")
    ds_ord = d_sel[order]
    starts = np.searchsorted(ds_ord, np.arange(n_days), side="left")
    ends = np.searchsorted(ds_ord, np.arange(n_days), side="right")
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in m5.columns:
            continue
        ls = pd.to_numeric(m5[sym], errors="coerce").to_numpy(dtype=np.float64, copy=False)[valid_t]
        ls_ord = ls[order]
        prev_m = np.nan
        same_run = 0
        for d in range(n_days):
            n_sn = int(ends[d] - starts[d])
            if n_sn < min_cnt:
                continue
            seg = ls_ord[starts[d] : ends[d]]
            ok = np.isfinite(seg) & (seg > 0.0)
            n_fn = int(ok.sum())
            if n_fn < min_cnt or ((n_sn - n_fn) / float(n_sn)) > 0.10:
                continue
            pct = 100.0 * seg[ok] / (1.0 + seg[ok])
            med = float(np.median(pct))
            rng = float(np.max(pct) - np.min(pct))
            if np.isfinite(prev_m) and abs(med - prev_m) <= 1e-12:
                same_run += 1
            else:
                same_run = 1
            prev_m = med
            if rng <= 1e-12 or same_run >= 3:
                frz[s_i, 0, d] = True
            else:
                raw[s_i, 0, d] = med
    raw[frz] = np.nan
    return raw, frz


def _ingest_native_funding(ctx, day_cid0, n_days, shift_ms, max_av_ms, bar_open_ms):
    fr_w = ctx.funding_rate
    iv_w = ctx.funding_interval_hours
    n_s, n_slots = len(SYMBOLS), 3 * n_days
    slot8_cid0 = 3 * day_cid0 - 2
    raw = np.full((n_s, 1, n_slots), np.nan, dtype=np.float64)
    frz = np.zeros((n_s, 1, n_slots), dtype=bool)
    if fr_w is None or len(fr_w) == 0:
        return raw, frz
    idx_ms = _index_to_utc_ms(fr_w.index)
    aligned = len(idx_ms) == len(bar_open_ms) and bool(np.array_equal(idx_ms, bar_open_ms))
    av_ms = idx_ms + BAR_MS if aligned else idx_ms
    slot8_cid = (av_ms - shift_ms - 1) // EIGHT_H_MS + 1
    slot8_idx = slot8_cid - slot8_cid0
    valid_t = (av_ms <= max_av_ms) & (slot8_idx >= 0) & (slot8_idx < n_slots)
    if not np.any(valid_t):
        return raw, frz
    av_sel = av_ms[valid_t]
    sl_sel = slot8_idx[valid_t]

    for s_i, sym in enumerate(SYMBOLS):
        if sym not in fr_w.columns:
            continue
        vals = pd.to_numeric(fr_w[sym], errors="coerce").to_numpy(dtype=np.float64, copy=False)[valid_t] * 100.0
        if iv_w is not None and sym in iv_w.columns:
            iv_ser = iv_w[sym].reindex(fr_w.index)
            iv_null = pd.isna(iv_ser).to_numpy()[valid_t]
            iv_num = pd.to_numeric(iv_ser, errors="coerce").to_numpy(dtype=np.float64, copy=False)[valid_t]
            iv_ok = iv_null | (np.isfinite(iv_num) & (iv_num > 0.0) & (iv_num <= 24.0))
        else:
            iv_ok = np.ones(len(vals), dtype=bool)

        best_t = np.full(n_slots, I64_MIN, dtype=np.int64)
        best_v = np.full(n_slots, np.nan, dtype=np.float64)
        for k in range(len(sl_sel)):
            v_k = vals[k]
            if aligned and not np.isfinite(v_k):
                continue
            sl = int(sl_sel[k])
            t_k = int(av_sel[k])
            if t_k >= best_t[sl]:
                best_t[sl] = t_k
                best_v[sl] = v_k if (iv_ok[k] and np.isfinite(v_k) and abs(v_k) <= 5.0) else np.nan

        prev_f = np.nan
        same_run = 0
        for sl in range(n_slots):
            v = best_v[sl]
            if not np.isfinite(v):
                continue
            is_db = (abs(v - 0.01) <= 1e-6) or (abs(v) <= 1e-6)
            if (not is_db) and np.isfinite(prev_f) and abs(v - prev_f) <= 1e-9:
                same_run += 1
            else:
                same_run = 1 if not is_db else 0
            prev_f = v
            if (not is_db) and same_run >= 15:
                frz[s_i, 0, sl] = True
            else:
                raw[s_i, 0, sl] = v
    raw[frz] = np.nan
    return raw, frz


def _causal_ols_resid(y, x):
    xm = float(np.mean(x))
    ym = float(np.mean(y))
    dx = x - xm
    var_x = float(np.dot(dx, dx))
    if var_x > 1e-12:
        beta = float(np.dot(dx, y - ym)) / var_x
        return y - (ym + beta * dx)
    return y - ym


def _eval_pos_axis(raw_s, frz_s, v_indices, min_v, h_pos, mean_idx, active_idx, ret_orth, r_1d):
    n_v, n_days = raw_s.shape
    u_mat = np.full((n_v, n_days), np.nan, dtype=np.float64)
    for v in v_indices:
        arr = raw_s[v]
        for d in range(n_days):
            if not np.isfinite(arr[d]):
                continue
            w = arr[max(0, d - W90_DAYS + 1) : d + 1]
            wf = w[np.isfinite(w)]
            if len(wf) < MIN_W90_DAYS:
                continue
            med, sc = _winsor_med_mad(wf, FLOOR_G)
            u_mat[v, d] = np.tanh(-(arr[d] - med) / (2.0 * sc))

    cache = {}
    val_out = np.zeros(n_days, dtype=bool)
    flt_out = np.zeros(n_days, dtype=bool)
    z_out = np.zeros(n_days, dtype=np.float64)

    for d in range(active_idx, n_days):
        clean_vs = tuple(v for v in v_indices if np.isfinite(raw_s[v, d]))
        frz_vs = tuple(v for v in v_indices if frz_s[v, d])
        if len(clean_vs) < min_v:
            if len(clean_vs) + len(frz_vs) >= min_v:
                val_out[d] = True
                flt_out[d] = True
            continue
        if clean_vs not in cache:
            sub_u = u_mat[list(clean_vs), :]
            u_ok = np.all(np.isfinite(sub_u), axis=0)
            if ret_orth:
                u_ok = u_ok & np.isfinite(r_1d)
            u_comb = np.full(n_days, np.nan, dtype=np.float64)
            u_comb[u_ok] = np.mean(sub_u[:, u_ok], axis=0)
            cache[clean_vs] = _clip_free_ema(u_comb, u_ok, mean_idx, h_pos)
        m_comb, reach = cache[clean_vs]
        if not reach[d]:
            continue
        w0 = max(mean_idx, d - W90_DAYS + 1)
        w_mask = reach[w0 : d + 1]
        if int(w_mask.sum()) < MIN_W90_DAYS:
            continue
        vals = m_comb[w0 : d + 1][w_mask]
        if ret_orth:
            vals = _causal_ols_resid(vals, r_1d[w0 : d + 1][w_mask])
        sc_m = max(float(np.sqrt(np.mean(vals * vals))), FLOOR_RMS_POS)
        val_out[d] = True
        z_out[d] = float(vals[-1]) / sc_m
    return val_out, flt_out, z_out


def _eval_fund_axis(f_raw_s, f_frz_s, v_indices, min_v, req_coin, h_cyc, imm_w, use_med_center_f,
                    fund_sign, mean_idx, active_idx, ret_orth, r_1d):
    n_v, n_slots = f_raw_s.shape
    n_days = n_slots // 3
    u_mat = np.full((n_v, n_slots), np.nan, dtype=np.float64)
    for v in v_indices:
        arr = f_raw_s[v]
        for sl in range(n_slots):
            if not np.isfinite(arr[sl]):
                continue
            w = arr[max(0, sl - W90_SLOTS + 1) : sl + 1]
            wf = w[np.isfinite(w)]
            if len(wf) < MIN_W90_SLOTS:
                continue
            med, sc = _winsor_med_mad(wf, FLOOR_F)
            base_m = med if use_med_center_f else 0.01
            u_mat[v, sl] = 3.0 * np.tanh((arr[sl] - base_m) / (3.0 * sc))

    s23_all = 3 * np.arange(n_days) + 2
    cache = {}
    val_out = np.zeros(n_days, dtype=bool)
    flt_out = np.zeros(n_days, dtype=bool)
    z_out = np.zeros(n_days, dtype=np.float64)

    def _has_q(vs):
        return (len(vs) >= min_v) and ((not req_coin) or any(v in FUND_COIN_IDX for v in vs))

    for d in range(active_idx, n_days):
        s23 = 3 * d + 2
        clean_vs = tuple(v for v in v_indices if np.isfinite(f_raw_s[v, s23]))
        frz_vs = tuple(v for v in v_indices if f_frz_s[v, s23])
        if not _has_q(clean_vs):
            if _has_q(clean_vs + frz_vs):
                val_out[d] = True
                flt_out[d] = True
            continue
        if clean_vs not in cache:
            sub_u = u_mat[list(clean_vs), :]
            u_ok_s = np.all(np.isfinite(sub_u), axis=0)
            u_bar_s = np.full(n_slots, np.nan, dtype=np.float64)
            u_bar_s[u_ok_s] = np.mean(sub_u[:, u_ok_s], axis=0)
            m_f_s, reach_f_s = _clip_free_ema(u_bar_s, u_ok_s, 3 * mean_idx, h_cyc)
            d_ok = reach_f_s[s23_all] & u_ok_s[s23_all]
            if ret_orth:
                d_ok = d_ok & np.isfinite(r_1d)
            c_d = np.full(n_days, np.nan, dtype=np.float64)
            c_d[d_ok] = imm_w * u_bar_s[s23_all][d_ok] + (1.0 - imm_w) * m_f_s[s23_all][d_ok]
            cache[clean_vs] = (c_d, d_ok)
        c_d, d_ok = cache[clean_vs]
        if not d_ok[d]:
            continue
        w0 = max(mean_idx, d - W90_DAYS + 1)
        w_mask = d_ok[w0 : d + 1]
        if int(w_mask.sum()) < MIN_W90_DAYS:
            continue
        vals = c_d[w0 : d + 1][w_mask]
        if ret_orth:
            vals = _causal_ols_resid(vals, r_1d[w0 : d + 1][w_mask])
        sc_c = max(float(np.sqrt(np.mean(vals * vals))), FLOOR_RMS_F)
        val_out[d] = True
        z_out[d] = fund_sign * float(vals[-1]) / sc_c
    return val_out, flt_out, z_out


def _eval_kl_axis(r_1d, rv_d, rv_frz, h_pos, mean_idx, active_idx, use_rv):
    n_days = len(r_1d)
    u_ret = np.full(n_days, np.nan, dtype=np.float64)
    for d in range(n_days):
        if not np.isfinite(r_1d[d]):
            continue
        w = r_1d[max(0, d - W90_DAYS + 1) : d + 1]
        wf = w[np.isfinite(w)]
        if len(wf) < MIN_W90_DAYS:
            continue
        med, sc = _winsor_med_mad(wf, FLOOR_RET)
        u_ret[d] = np.tanh((r_1d[d] - med) / (2.0 * sc))
    m_ret, reach = _clip_free_ema(u_ret, np.isfinite(u_ret), mean_idx, h_pos)
    log_rv = np.full(n_days, np.nan, dtype=np.float64)
    rv_good = np.isfinite(rv_d) & (rv_d > 0.0)
    log_rv[rv_good] = np.log(rv_d[rv_good])

    val_out = np.zeros(n_days, dtype=bool)
    flt_out = np.zeros(n_days, dtype=bool)
    z_out = np.zeros(n_days, dtype=np.float64)
    for d in range(active_idx, n_days):
        if use_rv and rv_frz[d]:
            val_out[d] = True
            flt_out[d] = True
            continue
        if not reach[d]:
            continue
        w0 = max(mean_idx, d - W90_DAYS + 1)
        w_mask = reach[w0 : d + 1]
        if int(w_mask.sum()) < MIN_W90_DAYS:
            continue
        vals = m_ret[w0 : d + 1][w_mask]
        sc_m = max(float(np.sqrt(np.mean(vals * vals))), FLOOR_RMS_POS)
        z_r = float(vals[-1]) / sc_m
        if use_rv:
            if not np.isfinite(log_rv[d]):
                continue
            w_rv = log_rv[max(0, d - W90_DAYS + 1) : d + 1]
            wf_rv = w_rv[np.isfinite(w_rv)]
            if len(wf_rv) < MIN_W90_DAYS:
                continue
            med_v, sc_v = _winsor_med_mad(wf_rv, FLOOR_RV)
            z_rv = (log_rv[d] - med_v) / sc_v
            gate_rv = 1.0 / (1.0 + float(np.exp(-2.5 * (z_rv - 1.0))))
            z_r = z_r * gate_rv
        val_out[d] = True
        z_out[d] = z_r
    return val_out, flt_out, z_out


def target_weights(ctx, params=None):
    profile = "p01" if (not params or params.get("profile") is None) else str(params["profile"])
    cfg = _build_profile_cfg(profile)

    close_df = ctx.close.reindex(columns=SYMBOLS)
    idx = close_df.index
    n_bars = len(idx)
    n_sym = len(SYMBOLS)
    if n_bars == 0:
        return pd.DataFrame(0.0, index=idx, columns=SYMBOLS, dtype=np.float64)

    bar_open_ms = _index_to_utc_ms(idx)
    bar_close_ms = bar_open_ms + BAR_MS
    max_av_ms = int(bar_close_ms[-1])

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = RAW_START_BASE_MS + shift_ms
    mean_start_ms = MEAN_START_BASE_MS + shift_ms
    active_start_ms = ACTIVE_START_BASE_MS + shift_ms

    day_cid0 = (raw_start_ms - shift_ms - 1) // DAY_MS + 1
    day_cid_end = (max_av_ms - shift_ms - 1) // DAY_MS + 1
    n_days = int(day_cid_end - day_cid0 + 1)
    if n_days <= 0:
        return pd.DataFrame(0.0, index=idx, columns=SYMBOLS, dtype=np.float64)
    mean_idx = int(((mean_start_ms - shift_ms - 1) // DAY_MS + 1) - day_cid0)
    active_idx = int(((active_start_ms - shift_ms - 1) // DAY_MS + 1) - day_cid0)
    day_close_ms = (day_cid0 + np.arange(n_days, dtype=np.int64)) * DAY_MS + shift_ms

    close_np = close_df.to_numpy(dtype=np.float64, copy=True)
    c_ok = np.isfinite(close_np) & (close_np > 0.0)
    r_1h = np.full((n_bars, n_sym), np.nan, dtype=np.float64)
    contig = np.zeros(n_bars, dtype=bool)
    contig[1:] = (bar_close_ms[1:] - bar_close_ms[:-1]) == BAR_MS
    for s_i in range(n_sym):
        ok_r = contig & c_ok[:, s_i] & np.r_[False, c_ok[:-1, s_i]]
        pos_r = np.flatnonzero(ok_r)
        r_1h[pos_r, s_i] = np.log(close_np[pos_r, s_i] / close_np[pos_r - 1, s_i])

    sigma_h = np.full((n_bars, n_sym), np.nan, dtype=np.float64)
    ann = float(np.sqrt(8760.0))
    for s_i in range(n_sym):
        r_ser = pd.Series(r_1h[:, s_i])
        sigma_h[:, s_i] = r_ser.rolling(168, min_periods=72).std(ddof=1).to_numpy(dtype=np.float64) * ann

    bar_day_map = {int(bar_close_ms[b]): b for b in range(n_bars)}
    c_day = np.full((n_sym, n_days), np.nan, dtype=np.float64)
    r_1d = np.full((n_sym, n_days), np.nan, dtype=np.float64)
    rv_d = np.full((n_sym, n_days), np.nan, dtype=np.float64)
    rv_frz = np.zeros((n_sym, n_days), dtype=bool)
    for d in range(n_days):
        b = bar_day_map.get(int(day_close_ms[d]))
        if b is not None:
            for s_i in range(n_sym):
                if c_ok[b, s_i]:
                    c_day[s_i, d] = close_np[b, s_i]
                seg = r_1h[max(0, b - 23) : b + 1, s_i]
                sf = seg[np.isfinite(seg)]
                if len(sf) >= 18:
                    rv_val = float(np.sqrt(np.mean(sf * sf)))
                    if rv_val <= 1e-12:
                        rv_frz[s_i, d] = True
                    else:
                        rv_d[s_i, d] = rv_val
    for s_i in range(n_sym):
        ok_d = np.isfinite(c_day[s_i, 1:]) & np.isfinite(c_day[s_i, :-1]) & (c_day[s_i, :-1] > 0.0)
        tgt = r_1d[s_i, 1:]
        tgt[ok_d] = np.log(c_day[s_i, 1:][ok_d] / c_day[s_i, :-1][ok_d])
        r_1d[s_i, 1:] = tgt

    mode = cfg["mode"]
    need_hb_ga = mode in ("climax_gate", "pos_only", "sym_linear")
    need_hb_fr = mode in ("climax_gate", "ret_climax", "sym_linear", "fund_only")
    need_m5 = mode in ("native_twin", "native_m5_only")
    need_nf = mode == "native_twin"

    pos_raw = pos_frz = fund_raw = fund_frz = None
    if need_hb_ga:
        ga_df = ctx.hyblock("hb_global_accounts")
        pos_raw, pos_frz = _ingest_hb_global_accounts(ga_df, day_cid0, n_days, shift_ms, max_av_ms)
        del ga_df
    elif need_m5:
        pos_raw, pos_frz = _ingest_metrics_glob(ctx, day_cid0, n_days, shift_ms, max_av_ms, bar_open_ms)

    if need_hb_fr:
        fr_df = ctx.hyblock("hb_funding_rate")
        fund_raw, fund_frz = _ingest_hb_funding_rate(fr_df, day_cid0, n_days, shift_ms, max_av_ms, cfg["fund_col"])
        del fr_df
    elif need_nf:
        fund_raw, fund_frz = _ingest_native_funding(ctx, day_cid0, n_days, shift_ms, max_av_ms, bar_open_ms)

    pos_v_idx = (0,) if need_m5 else tuple(POS_VENUES.index(v) for v in cfg["pos_venues"])
    pos_min_v = 1 if need_m5 else int(cfg["min_pos_v"])
    fund_v_idx = (0,) if need_nf else tuple(FUND_VENUES.index(v) for v in cfg["fund_venues"])
    fund_min_v = 1 if need_nf else int(cfg["min_fund_v"])
    req_coin_f = False if need_nf else bool(cfg["req_coin_f"])

    p_val_all = np.ones((n_sym, n_days), dtype=bool)
    p_flt_all = np.zeros((n_sym, n_days), dtype=bool)
    z_pos_all = np.zeros((n_sym, n_days), dtype=np.float64)
    f_val_all = np.ones((n_sym, n_days), dtype=bool)
    f_flt_all = np.zeros((n_sym, n_days), dtype=bool)
    z_f_all = np.zeros((n_sym, n_days), dtype=np.float64)

    for s_i in range(n_sym):
        if need_hb_ga or need_m5:
            p_val_all[s_i], p_flt_all[s_i], z_pos_all[s_i] = _eval_pos_axis(
                pos_raw[s_i], pos_frz[s_i], pos_v_idx, pos_min_v,
                cfg["h_pos"], mean_idx, active_idx, cfg["ret_orth"], r_1d[s_i],
            )
        elif mode in ("kl_trend", "kl_rvol_ret", "ret_climax"):
            p_val_all[s_i], p_flt_all[s_i], z_pos_all[s_i] = _eval_kl_axis(
                r_1d[s_i], rv_d[s_i], rv_frz[s_i], cfg["h_pos"], mean_idx, active_idx, mode == "kl_rvol_ret"
            )
        if need_hb_fr or need_nf:
            f_val_all[s_i], f_flt_all[s_i], z_f_all[s_i] = _eval_fund_axis(
                fund_raw[s_i], fund_frz[s_i], fund_v_idx, fund_min_v, req_coin_f,
                cfg["h_cyc"], cfg["imm_w"], cfg["use_med_center_f"], cfg["fund_sign"],
                mean_idx, active_idx, cfg["ret_orth"], r_1d[s_i],
            )

    day_by_close = {int(day_close_ms[d]): d for d in range(n_days)}
    lag_d = int(cfg["lag_days"])
    sm = float(cfg["sign_mult"])
    w_mat = np.zeros((n_bars, n_sym), dtype=np.float64)

    for s_i in range(n_sym):
        state = 0
        abs_w = 0.0
        entry_sig = np.nan
        last_k_ms = -1
        last_s_ms = -1
        for b in range(n_bars):
            bc = int(bar_close_ms[b])
            if c_ok[b, s_i]:
                last_k_ms = bc
            if bc < active_start_ms:
                state, abs_w, entry_sig = 0, 0.0, np.nan
                continue
            if last_k_ms < 0 or (bc - last_k_ms) >= OUTAGE_KLINE_MS:
                state, abs_w, entry_sig = 0, 0.0, np.nan
                continue

            d = day_by_close.get(bc)
            if d is not None:
                d_eff = d - lag_d
                if d_eff < active_idx:
                    sig_valid, sig_flat = False, False
                else:
                    pv = bool(p_val_all[s_i, d_eff])
                    pf = bool(p_flt_all[s_i, d_eff])
                    fv = bool(f_val_all[s_i, d_eff])
                    ff = bool(f_flt_all[s_i, d_eff])
                    any_frz = (pv and pf) or (fv and ff)
                    if any_frz:
                        sig_valid, sig_flat = True, True
                    elif pv and fv and c_ok[b, s_i] and np.isfinite(sigma_h[b, s_i]):
                        sig_valid, sig_flat = True, False
                    else:
                        sig_valid, sig_flat = False, False

                if sig_valid:
                    last_s_ms = bc
                    if sig_flat:
                        state, abs_w, entry_sig = 0, 0.0, np.nan
                    else:
                        zp = float(z_pos_all[s_i, d_eff])
                        zf = float(z_f_all[s_i, d_eff])
                        if mode == "sym_linear":
                            pp = float(np.tanh(zp / 2.0))
                            pf_s = float(np.tanh(-zf / 2.0))
                            s_l = sm * 0.5 * (pp + pf_s)
                            p_l = sm * pp
                            if s_l >= 0.20 and p_l >= 0.15:
                                state = 1
                            elif s_l <= -0.20 and p_l <= -0.15:
                                state = -1
                            elif state == 1 and (s_l <= 0.05 or p_l <= -0.15):
                                state = 0
                            elif state == -1 and (s_l >= -0.05 or p_l >= 0.15):
                                state = 0
                        elif mode == "fund_only":
                            fe = sm * zf
                            if -fe >= cfg["climax_veto"]:
                                state = 1
                            elif fe >= cfg["climax_veto"]:
                                state = -1
                            elif state == 1 and fe >= 0.0:
                                state = 0
                            elif state == -1 and fe <= 0.0:
                                state = 0
                        else:
                            if mode in ("pos_only", "kl_trend", "kl_rvol_ret", "native_m5_only"):
                                gf, zf_use, cv = 0.0, 0.0, 1e9
                            else:
                                gf = max(0.0, zf - cfg["tau_f"]) - max(0.0, -zf - cfg["tau_f"])
                                zf_use, cv = zf, cfg["climax_veto"]
                            ze = zp - cfg["k_f"] * gf
                            se, pe, fe = sm * ze, sm * zp, sm * zf_use
                            if se >= cfg["th_in"] and pe >= cfg["p_min"] and fe < cv:
                                state = 1
                            elif se <= -cfg["th_in"] and pe <= -cfg["p_min"] and fe > -cv:
                                state = -1
                            elif state == 1 and (se <= cfg["th_out"] or fe >= cv):
                                state = 0
                            elif state == -1 and (se >= -cfg["th_out"] or fe <= -cv):
                                state = 0
                        if state == 0:
                            abs_w, entry_sig = 0.0, np.nan
                        else:
                            cur_sig = float(sigma_h[b, s_i])
                            abs_w = min(VOL_TARGET / max(cur_sig, VOL_FLOOR), SYM_CAP)
                            entry_sig = cur_sig
            if state != 0 and (last_s_ms < 0 or (bc - last_s_ms) >= OUTAGE_SIG_MS):
                state, abs_w, entry_sig = 0, 0.0, np.nan
            elif state != 0 and np.isfinite(sigma_h[b, s_i]) and np.isfinite(entry_sig):
                cur_sig = float(sigma_h[b, s_i])
                if cur_sig >= VOL_TRIM_MULT * entry_sig:
                    abs_w = min(abs_w, min(VOL_TARGET / max(cur_sig, VOL_FLOOR), SYM_CAP))
            w_mat[b, s_i] = float(state) * abs_w

    gross = np.sum(np.abs(w_mat), axis=1)
    over = gross > 1.0
    if np.any(over):
        w_mat[over] = w_mat[over] / gross[over, None]
    if cfg["leg_mode"] == "long":
        w_mat = np.maximum(w_mat, 0.0)
    elif cfg["leg_mode"] == "short":
        w_mat = np.minimum(w_mat, 0.0)

    w_mat = np.where(np.isfinite(w_mat), w_mat, 0.0)
    return pd.DataFrame(w_mat, index=idx, columns=SYMBOLS, dtype=np.float64)
