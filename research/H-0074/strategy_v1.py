import numpy as np
import pandas as pd

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DATASETS = ["hb_buy_volume", "hb_sell_volume", "metrics_5m"]

INST2 = ("deribit_perp_stable", "okx_qtrly")
SYM_MAP = {"BTCUSDT": 0, "ETHUSDT": 1}
BUCKET_MAP = {"bucket_1": 0, "bucket_2": 1, "bucket_3": 2, "bucket_4": 3, "bucket_5": 4, "bucket_6": 5, "bucket_7": 6}

BAR_MS = 3600000
BLK_MS = 43200000
MAX_HOLD_MS = 172800000
CHUNK_ROWS = 2000000
ACTIVE_BASE_MS = 1717200000000
AVAIL_LAG_MS = 60000

VOL_TARGET = 0.06
VOL_FLOOR = 0.15
MAX_SYM_W = 0.175
GROSS_CAP = 0.35
TRIM_RATIO = 1.5

FLOOR_I = 0.02
FLOOR_I_M5GL = 0.25
FLOOR_R = 0.002
FLOOR_RV = 0.0005
FLOOR_RMS_P = 0.05
FLOOR_RMS_EMA = 0.01

MIN_PRES_ROWS_HR = 210
MIN_PRES_HRS_BLK = 6
MIN_TRADE_HRS_BLK = 2

PROFILE_BASE = {
    "mode": "breakout",
    "n_ent": 20,
    "n_ext": 10,
    "min_ent": 14,
    "min_ext": 6,
    "th_bar": 0.5,
    "min_exc": 2.0,
    "w_win": 180,
    "h_ema": 6,
    "shift_h": 9,
    "lag_blk": 0,
    "use_med": True,
    "agg": "hr_tanh",
    "bmode": "all7",
    "orth": "none",
    "ex_sel": (0, 1),
    "min_v": 1,
    "sgn": 1,
    "dir_mask": 0,
}

PROFILE_OVERRIDES = {
    "p01": {},
    "p02": {"n_ent": 12, "n_ext": 6, "min_ent": 8, "min_ext": 3, "min_exc": 1.5},
    "p03": {"n_ent": 28, "n_ext": 14, "min_ent": 20, "min_ext": 8, "min_exc": 2.5},
    "p04": {"lag_blk": 1},
    "p05": {"mode": "px_breakout", "ex_sel": ()},
    "p06": {"mode": "ret_breakout", "ex_sel": ()},
    "p07": {"mode": "kl_osc", "w_win": 180, "h_ema": 6, "ex_sel": ()},
    "p08": {"mode": "kl_osc", "w_win": 360, "h_ema": 6, "ex_sel": ()},
    "p09": {"mode": "m5_breakout", "ex_sel": ()},
    "p10": {"mode": "m5_osc", "w_win": 180, "h_ema": 6, "ex_sel": ()},
    "p11": {"mode": "ema_osc", "w_win": 180, "h_ema": 6},
    "p12": {"use_med": False},
    "p13": {"agg": "blk_vw"},
    "p14": {"bmode": "large"},
    "p15": {"bmode": "whale"},
    "p16": {"bmode": "small"},
    "p17": {"bmode": "f_gap"},
    "p18": {"bmode": "bucket_eq"},
    "p19": {"th_bar": 0.0, "min_exc": 0.0},
    "p20": {"w_win": 360},
    "p21": {"orth": "ret"},
    "p22": {"orth": "ret_vol"},
    "p23": {"ex_sel": (0,)},
    "p24": {"ex_sel": (1,)},
    "p25": {"min_v": 2},
    "p26": {"shift_h": 3},
    "p27": {"mode": "beta_pair"},
    "p28": {"sgn": -1},
    "p29": {"dir_mask": 1},
    "p30": {"dir_mask": -1},
}


def _profile_cfg(name):
    if name not in PROFILE_OVERRIDES:
        raise ValueError("Unknown profile: " + str(name))
    cfg = dict(PROFILE_BASE)
    cfg.update(PROFILE_OVERRIDES[name])
    return cfg


def _resolve_col(cols, candidates):
    for c in candidates:
        if c in cols:
            return c
    raise KeyError("Missing expected column among " + str(candidates))


def _values_to_ms(values):
    ser = values if isinstance(values, pd.Series) else pd.Series(values)
    n = len(ser)
    if n == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(ser.dtype) or pd.api.types.is_float_dtype(ser.dtype):
        arr = ser.to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
        fin = np.isfinite(arr)
        if np.any(fin):
            med = float(np.median(np.abs(arr[fin])))
            if med > 1e17:
                arr = np.floor(arr / 1e6)
            elif med > 1e14:
                arr = np.floor(arr / 1e3)
            elif med < 1e11:
                arr = np.floor(arr * 1e3)
        return np.where(fin, arr, -1.0).astype(np.int64)
    epoch = pd.Timestamp("1970-01-01T00:00:00Z")
    one_ms = pd.Timedelta(milliseconds=1)
    dt = pd.to_datetime(ser, utc=True, errors="coerce")
    valid = dt.notna().to_numpy(dtype=bool, copy=True)
    out = np.full(n, -1, dtype=np.int64)
    if np.any(valid):
        out[valid] = ((dt[valid] - epoch) // one_ms).to_numpy(dtype=np.int64, copy=True)
    return out


def _rolling_rms_ann(r_1h, win, min_v):
    n = len(r_1h)
    fin = np.isfinite(r_1h)
    sq = np.where(fin, r_1h * r_1h, 0.0)
    cs_sq = np.concatenate((np.zeros(1), np.cumsum(sq)))
    cs_cnt = np.concatenate((np.zeros(1), np.cumsum(fin.astype(np.float64))))
    idx = np.arange(1, n + 1, dtype=np.int64)
    lo = np.maximum(0, idx - win)
    sum_sq = cs_sq[idx] - cs_sq[lo]
    cnt = cs_cnt[idx] - cs_cnt[lo]
    mean_sq = np.maximum(sum_sq / np.where(cnt > 0.0, cnt, 1.0), 0.0)
    return np.where(cnt >= min_v, np.sqrt(mean_sq) * np.sqrt(8760.0), np.nan)


def _build_grid(ctx, shift_h):
    ctx_ms = _values_to_ms(ctx.close.index)
    if not np.all(np.diff(ctx_ms) > 0):
        raise ValueError("ctx.close index must be strictly increasing")
    g0 = int((int(ctx_ms[0]) // BAR_MS) * BAR_MS)
    g1 = int((int(ctx_ms[-1]) // BAR_MS) * BAR_MS)
    n_hr = int((g1 - g0) // BAR_MS) + 1
    hr_open_ms = g0 + np.arange(n_hr, dtype=np.int64) * BAR_MS
    hr_close_ms = hr_open_ms + BAR_MS
    on_grid = ((ctx_ms - g0) % BAR_MS) == 0
    slots = ((ctx_ms[on_grid] - g0) // BAR_MS).astype(np.int64)
    dense_close = np.full((2, n_hr), np.nan, dtype=np.float64)
    close_cols = list(ctx.close.columns)
    for si, sym in enumerate(SYMBOLS):
        if sym not in close_cols:
            continue
        raw = pd.to_numeric(ctx.close[sym], errors="coerce").to_numpy(dtype=np.float64, copy=True)
        vals = raw[on_grid]
        ok = np.isfinite(vals) & (vals > 0.0)
        dense_close[si, slots[ok]] = vals[ok]

    r_1h = np.full((2, n_hr), np.nan, dtype=np.float64)
    ann_vol = np.full((2, n_hr), np.nan, dtype=np.float64)
    kl_hr_frz = np.zeros((2, n_hr), dtype=bool)
    for si in range(2):
        c = dense_close[si]
        if n_hr >= 2:
            cur = c[1:]
            prev = c[:-1]
            fin2 = np.isfinite(cur) & np.isfinite(prev)
            ok = fin2 & (cur > 0.0) & (prev > 0.0)
            ratio = np.where(ok, cur / np.where(ok, prev, 1.0), 1.0)
            r_1h[si, 1:] = np.where(ok, np.log(ratio), np.nan)
            eq = np.zeros(n_hr, dtype=bool)
            diff = np.where(fin2, np.abs(np.where(fin2, cur, 0.0) - np.where(fin2, prev, 0.0)), np.inf)
            tol = 1e-12 * np.maximum(np.where(fin2, cur, 0.0), 1e-12)
            eq[1:] = fin2 & (diff <= tol)
            cs = np.concatenate((np.zeros(1, dtype=np.int64), np.cumsum(eq.astype(np.int64))))
            if n_hr >= 5:
                hh = np.arange(4, n_hr, dtype=np.int64)
                kl_hr_frz[si, 4:] = (cs[hh + 1] - cs[hh - 4]) >= 5
        ann_vol[si] = _rolling_rms_ann(r_1h[si], 480, 240)

    shift_ms = int(shift_h) * BAR_MS
    h_blk_end = np.flatnonzero(((hr_close_ms - shift_ms) % BLK_MS) == 0).astype(np.int64)
    n_blk = int(len(h_blk_end))
    hb_idx = h_blk_end[:, None] - 11 + np.arange(12, dtype=np.int64)[None, :]
    hb_ok = hb_idx >= 0
    hb_c = np.where(hb_ok, hb_idx, 0)
    blk_of_hr = np.full(n_hr, -1, dtype=np.int64)
    blk_of_hr[h_blk_end] = np.arange(n_blk, dtype=np.int64)

    blk_close = dense_close[:, h_blk_end]
    has12 = h_blk_end >= 12
    prev_i = np.where(has12, h_blk_end - 12, 0)
    c_cur = dense_close[:, h_blk_end]
    c_prev = dense_close[:, prev_i]
    ok12 = has12[None, :] & np.isfinite(c_cur) & np.isfinite(c_prev) & (c_prev > 0.0)
    r_12h = np.where(ok12, np.log(np.where(ok12, c_cur / np.where(ok12, c_prev, 1.0), 1.0)), np.nan)
    r_g = np.where(hb_ok[None, :, :], r_1h[:, hb_c], np.nan)
    fin_g = np.isfinite(r_g)
    cnt_g = fin_g.sum(axis=2)
    ssq = np.where(fin_g, r_g * r_g, 0.0).sum(axis=2)
    rv_12h = np.where(cnt_g >= 6, np.sqrt(ssq / np.maximum(cnt_g, 1)), np.nan)
    rv_blk_frz = np.any(kl_hr_frz[:, hb_c] & hb_ok[None, :, :], axis=2)

    return {
        "ctx_ms": ctx_ms,
        "g0": g0,
        "n_hr": n_hr,
        "on_grid": on_grid,
        "slots": slots,
        "hr_open_ms": hr_open_ms,
        "hr_close_ms": hr_close_ms,
        "dense_close": dense_close,
        "r_1h": r_1h,
        "ann_vol": ann_vol,
        "kl_hr_frz": kl_hr_frz,
        "h_blk_end": h_blk_end,
        "n_blk": n_blk,
        "hb_c": hb_c,
        "hb_ok": hb_ok,
        "blk_of_hr": blk_of_hr,
        "blk_close": blk_close,
        "r_12h": r_12h,
        "rv_12h": rv_12h,
        "rv_blk_frz": rv_blk_frz,
    }


def _codes_lut(col, mapping):
    if isinstance(col.dtype, pd.CategoricalDtype):
        codes = col.cat.codes.to_numpy(copy=False)
        cats = list(col.cat.categories)
    else:
        raw, uniq = pd.factorize(col, sort=False)
        codes = np.asarray(raw)
        cats = list(uniq)
    lut = np.array([mapping.get(str(c), -1) for c in cats] + [-1], dtype=np.int64)
    return codes, lut


def _map_codes(codes, lut):
    ok = codes >= 0
    return np.where(ok, lut[np.where(ok, codes, 0)], -1)


def _stream_vol_table(ctx, name, val_cands, ex_map, n_ex, grid, vol_flat, rows_flat):
    df = ctx.hyblock(name)
    if df is None or len(df) == 0:
        return
    cols = list(df.columns)
    sym_col = _resolve_col(cols, ("symbol",))
    ex_col = _resolve_col(cols, ("exchange",))
    var_col = _resolve_col(cols, ("variant", "bucket"))
    val_col = _resolve_col(cols, val_cands)
    s_codes, s_lut = _codes_lut(df[sym_col], SYM_MAP)
    e_codes, e_lut = _codes_lut(df[ex_col], ex_map)
    b_codes, b_lut = _codes_lut(df[var_col], BUCKET_MAP)
    if "available_ts" in cols:
        av_ser = df["available_ts"]
        lag = 0
    else:
        av_ser = df[_resolve_col(cols, ("ts", "timestamp", "time"))]
        lag = AVAIL_LAG_MS
    if av_ser.dtype == np.int64:
        av_arr = av_ser.to_numpy(copy=False)
    else:
        av_arr = _values_to_ms(av_ser)
    v_ser = df[val_col]
    v_arr = v_ser.to_numpy(copy=False) if v_ser.dtype == np.float64 else None
    g_lo = int(grid["hr_open_ms"][0])
    g_hi = int(grid["hr_close_ms"][-1])
    n_hr = int(grid["n_hr"])
    size_v = int(vol_flat.shape[0])
    size_r = int(rows_flat.shape[0])
    n_rows = len(df)
    for st in range(0, n_rows, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_rows)
        ei_all = _map_codes(e_codes[st:en], e_lut)
        sel = np.flatnonzero(ei_all >= 0)
        if len(sel) == 0:
            continue
        ei = ei_all[sel]
        si = _map_codes(s_codes[st:en][sel], s_lut)
        bi = _map_codes(b_codes[st:en][sel], b_lut)
        av = av_arr[st:en][sel].astype(np.int64) + lag
        if v_arr is not None:
            val = np.asarray(v_arr[st:en][sel], dtype=np.float64)
        else:
            val = pd.to_numeric(v_ser.iloc[st:en], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)[sel]
        m1 = (si >= 0) & (bi >= 0) & np.isfinite(val) & (val >= 0.0) & (av > g_lo) & (av <= g_hi)
        if not np.any(m1):
            continue
        h_idx = (av[m1] - 1 - g_lo) // BAR_MS
        flat_r = (si[m1] * n_ex + ei[m1]) * n_hr + h_idx
        flat_v = flat_r * 7 + bi[m1]
        vol_flat += np.bincount(flat_v, weights=val[m1], minlength=size_v)
        rows_flat += np.bincount(flat_r, minlength=size_r)
    del df


def _consec_equal_positive(pres, a, b, k):
    n = pres.shape[-1]
    out = np.zeros(pres.shape, dtype=bool)
    if n < k:
        return out
    m = n - k + 1
    shp = pres.shape[:-1] + (m,)
    allp = np.ones(shp, dtype=bool)
    amax = np.full(shp, -np.inf)
    amin = np.full(shp, np.inf)
    bmax = np.full(shp, -np.inf)
    bmin = np.full(shp, np.inf)
    for j in range(k):
        aj = a[..., j:j + m]
        bj = b[..., j:j + m]
        allp = allp & pres[..., j:j + m] & (aj > 0.0) & (bj > 0.0)
        amax = np.maximum(amax, aj)
        amin = np.minimum(amin, aj)
        bmax = np.maximum(bmax, bj)
        bmin = np.minimum(bmin, bj)
    cond = allp & ((amax - amin) <= 1e-12 * amax) & ((bmax - bmin) <= 1e-12 * bmax)
    out[..., k - 1:] = cond
    return out


def _consec_flat_value(pres, x, k):
    n = pres.shape[-1]
    out = np.zeros(pres.shape, dtype=bool)
    if n < k:
        return out
    m = n - k + 1
    shp = pres.shape[:-1] + (m,)
    allp = np.ones(shp, dtype=bool)
    xmax = np.full(shp, -np.inf)
    xmin = np.full(shp, np.inf)
    amax = np.zeros(shp)
    for j in range(k):
        pj = pres[..., j:j + m]
        xj = np.where(pj, x[..., j:j + m], 0.0)
        allp = allp & pj
        xmax = np.maximum(xmax, xj)
        xmin = np.minimum(xmin, xj)
        amax = np.maximum(amax, np.abs(xj))
    cond = allp & ((xmax - xmin) <= 1e-12 * np.maximum(amax, 1e-6))
    out[..., k - 1:] = cond
    return out


def _ingest_inst_vol(ctx, grid, active_ex):
    n_ex = len(active_ex)
    n_hr = int(grid["n_hr"])
    ex_map = {ex: i for i, ex in enumerate(active_ex)}
    b_flat = np.zeros(2 * n_ex * n_hr * 7, dtype=np.float64)
    s_flat = np.zeros(2 * n_ex * n_hr * 7, dtype=np.float64)
    br_flat = np.zeros(2 * n_ex * n_hr, dtype=np.int64)
    sr_flat = np.zeros(2 * n_ex * n_hr, dtype=np.int64)
    _stream_vol_table(ctx, "hb_buy_volume", ("buy_volume", "buyVolume", "volume", "value"), ex_map, n_ex, grid, b_flat, br_flat)
    _stream_vol_table(ctx, "hb_sell_volume", ("sell_volume", "sellVolume", "volume", "value"), ex_map, n_ex, grid, s_flat, sr_flat)
    B_hr = b_flat.reshape((2, n_ex, n_hr, 7))
    S_hr = s_flat.reshape((2, n_ex, n_hr, 7))
    B_rows = br_flat.reshape((2, n_ex, n_hr))
    S_rows = sr_flat.reshape((2, n_ex, n_hr))
    hr_pres = (B_rows >= MIN_PRES_ROWS_HR) & (S_rows >= MIN_PRES_ROWS_HR)
    B_tot_hr = B_hr.sum(axis=3)
    S_tot_hr = S_hr.sum(axis=3)
    hr_stuck = _consec_equal_positive(hr_pres, B_tot_hr, S_tot_hr, 6)
    hb_c = grid["hb_c"]
    hb_ok = grid["hb_ok"]
    pr = hr_pres[:, :, hb_c] & hb_ok[None, None, :, :]
    blk_pres_hrs = pr.sum(axis=3)
    B_tot_blk = np.where(pr, B_tot_hr[:, :, hb_c], 0.0).sum(axis=3)
    S_tot_blk = np.where(pr, S_tot_hr[:, :, hb_c], 0.0).sum(axis=3)
    blk_frz = np.any(hr_stuck[:, :, hb_c] & hb_ok[None, None, :, :], axis=3)
    blk_frz = blk_frz | _consec_equal_positive(blk_pres_hrs >= MIN_PRES_HRS_BLK, B_tot_blk, S_tot_blk, 3)
    return {
        "B_hr": B_hr,
        "S_hr": S_hr,
        "hr_pres": hr_pres,
        "blk_pres_hrs": blk_pres_hrs,
        "blk_frz": blk_frz,
    }


def _compute_hourly_imb(vd, bmode):
    B_hr = vd["B_hr"]
    S_hr = vd["S_hr"]
    hr_pres = vd["hr_pres"]
    if bmode == "bucket_eq":
        tot_k = B_hr + S_hr
        ok_k = tot_k > 0.0
        imb_k = np.where(ok_k, (B_hr - S_hr) / np.where(ok_k, tot_k, 1.0), 0.0)
        cnt_k = np.sum(ok_k, axis=3)
        ok = hr_pres & (cnt_k >= 1)
        imb = np.where(ok, np.sum(imb_k, axis=3) / np.where(ok, cnt_k, 1), np.nan)
        return imb, B_hr.sum(axis=3), S_hr.sum(axis=3)
    if bmode == "all7":
        lo, hi = 0, 7
    elif bmode == "large":
        lo, hi = 3, 7
    elif bmode == "whale":
        lo, hi = 4, 7
    elif bmode == "small":
        lo, hi = 0, 3
    else:
        raise ValueError("Unsupported bmode: " + str(bmode))
    b_s = B_hr[:, :, :, lo:hi].sum(axis=3)
    s_s = S_hr[:, :, :, lo:hi].sum(axis=3)
    tot = b_s + s_s
    ok = hr_pres & (tot > 0.0)
    imb = np.where(ok, (b_s - s_s) / np.where(ok, tot, 1.0), np.nan)
    return imb, b_s, s_s


def _ingest_m5(ctx, grid, mode):
    name = "taker_buy_sell_ratio" if mode == "m5_breakout" else "global_account_ls_ratio"
    frame = ctx.metric(name).reindex(ctx.close.index)
    n_hr = int(grid["n_hr"])
    I_hr = np.full((2, n_hr), np.nan, dtype=np.float64)
    on_grid = grid["on_grid"]
    slots = grid["slots"]
    fcols = list(frame.columns)
    for si, sym in enumerate(SYMBOLS):
        if sym not in fcols:
            continue
        raw = pd.to_numeric(frame[sym], errors="coerce").to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
        if len(raw) != len(on_grid):
            continue
        vals = raw[on_grid]
        ok = np.isfinite(vals) & (vals >= 0.0)
        safe = np.where(ok, vals, 0.0)
        if mode == "m5_breakout":
            tr = (safe - 1.0) / (safe + 1.0)
        else:
            tr = -100.0 * safe / (1.0 + safe)
        I_hr[si, slots[ok]] = tr[ok]
    hr_pres = np.isfinite(I_hr)
    hr_stuck = _consec_flat_value(hr_pres, I_hr, 6)
    hb_c = grid["hb_c"]
    hb_ok = grid["hb_ok"]
    pr = hr_pres[:, hb_c] & hb_ok[None, :, :]
    blk_pres_hrs = pr.sum(axis=2)
    ssum = np.where(pr, I_hr[:, hb_c], 0.0).sum(axis=2)
    blk_mean = np.where(blk_pres_hrs >= MIN_PRES_HRS_BLK, ssum / np.maximum(blk_pres_hrs, 1), np.nan)
    blk_frz = np.any(hr_stuck[:, hb_c] & hb_ok[None, :, :], axis=2)
    blk_frz = blk_frz | _consec_flat_value(np.isfinite(blk_mean), blk_mean, 3)
    return {
        "I_hr": I_hr[:, None, :],
        "hr_pres": hr_pres[:, None, :],
        "blk_pres_hrs": blk_pres_hrs[:, None, :],
        "blk_frz": blk_frz[:, None, :],
    }


def _ema_clip_free(x, h_ema):
    k = len(x)
    decay = 0.5 ** (1.0 / float(h_ema))
    w = decay ** np.arange(k, dtype=np.float64)
    fin = np.isfinite(x)
    xz = np.where(fin, x, 0.0)
    num = np.convolve(xz, w, mode="full")[:k]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:k]
    fden = np.convolve(np.ones(k, dtype=np.float64), w, mode="full")[:k]
    reach = np.where(fden > 0.0, den / np.where(fden > 0.0, fden, 1.0), 0.0)
    ema = np.where(reach >= 0.5, num / np.where(den > 0.0, den, 1.0), np.nan)
    return ema, reach


def _winsor_med_scale(vals, use_med, floor_sc):
    med_v = float(np.median(vals)) if use_med else 0.0
    q = np.percentile(vals, [5.0, 95.0])
    vw = np.clip(vals, q[0], q[1])
    med_w = float(np.median(vw)) if use_med else 0.0
    mad_w = float(np.median(np.abs(vw - med_w)))
    return med_v, max(1.4826 * mad_w, floor_sc)


def _orth_causal(y, r_w, rv_w, orth_mode):
    if orth_mode == "none":
        return y
    ok_r = np.isfinite(y) & np.isfinite(r_w)
    if int(np.sum(ok_r)) < 60:
        return np.full_like(y, np.nan)
    _, sc_r = _winsor_med_scale(r_w[ok_r], False, FLOOR_R)
    xr = np.where(np.isfinite(r_w), np.tanh(r_w / (2.0 * sc_r)), np.nan)
    denom_r = float(np.dot(xr[ok_r], xr[ok_r])) + 1e-12
    beta_r = float(np.dot(y[ok_r], xr[ok_r])) / denom_r
    y1 = np.where(np.isfinite(y) & np.isfinite(xr), y - beta_r * xr, np.nan)
    if orth_mode == "ret":
        return y1
    ok_v = np.isfinite(y1) & np.isfinite(rv_w) & np.isfinite(xr)
    if int(np.sum(ok_v)) < 60:
        return np.full_like(y, np.nan)
    med_rv, sc_rv = _winsor_med_scale(rv_w[ok_v], True, FLOOR_RV)
    xv = np.where(np.isfinite(rv_w), np.tanh((rv_w - med_rv) / (2.0 * sc_rv)), np.nan)
    proj_vr = float(np.dot(xv[ok_v], xr[ok_v])) / (float(np.dot(xr[ok_v], xr[ok_v])) + 1e-12)
    xvp = np.where(np.isfinite(xv) & np.isfinite(xr), xv - proj_vr * xr, np.nan)
    denom_v = float(np.dot(xvp[ok_v], xvp[ok_v])) + 1e-12
    beta_v = float(np.dot(y1[ok_v], xvp[ok_v])) / denom_v
    return np.where(np.isfinite(y1) & np.isfinite(xvp), y1 - beta_v * xvp, np.nan)


def _venue_series(I_e, B_e, S_e, pres_e, bp_e, bf_e, grid, b0, b1, use_med, agg, floor_i):
    m = b1 - b0 + 1
    hb_c = grid["hb_c"][b0:b1 + 1]
    hb_ok = grid["hb_ok"][b0:b1 + 1]
    clean = (~bf_e[b0:b1 + 1]) & (bp_e[b0:b1 + 1] >= MIN_PRES_HRS_BLK)
    nanv = np.full(m, np.nan, dtype=np.float64)
    if agg == "blk_vw":
        pr = pres_e[hb_c] & hb_ok
        bs = np.where(pr, B_e[hb_c], 0.0)
        ss = np.where(pr, S_e[hb_c], 0.0)
        act = pr & ((bs + ss) > 0.0)
        n_act = act.sum(axis=1)
        tot = (bs + ss).sum(axis=1)
        good = clean & (n_act >= MIN_TRADE_HRS_BLK) & (tot > 0.0)
        raw_b = np.where(good, (bs - ss).sum(axis=1) / np.where(good, tot, 1.0), np.nan)
        fin = raw_b[np.isfinite(raw_b)]
        if len(fin) < max(30, m // 2):
            return nanv
        med_v, sc_v = _winsor_med_scale(fin, use_med, floor_i)
        return np.where(np.isfinite(raw_b), np.tanh((np.where(np.isfinite(raw_b), raw_b, 0.0) - med_v) / (2.0 * sc_v)), np.nan)
    I_w = np.where(hb_ok, I_e[hb_c], np.nan)
    fin_w = np.isfinite(I_w)
    est = clean[:, None] & fin_w
    if int(np.sum(est)) < 60:
        return nanv
    med_v, sc_v = _winsor_med_scale(I_w[est], use_med, floor_i)
    z = np.where(fin_w, np.tanh((np.where(fin_w, I_w, 0.0) - med_v) / (2.0 * sc_v)), np.nan)
    cnt = fin_w.sum(axis=1)
    sz = np.where(fin_w, z, 0.0).sum(axis=1)
    good = clean & (cnt >= MIN_TRADE_HRS_BLK)
    return np.where(good, sz / np.maximum(cnt, 1), np.nan)


def _breakout_signal(u_tail, n_ent, n_ext, min_ent, min_ext, th_bar, min_exc, sgn):
    none = (False, False, False, False, False)
    if len(u_tail) < n_ent or not np.isfinite(u_tail[-1]):
        return none
    u_tail = u_tail[len(u_tail) - n_ent:]
    if int(np.sum(np.isfinite(u_tail))) < min_ent or int(np.sum(np.isfinite(u_tail[n_ent - n_ext:]))) < min_ext:
        return none
    u_s = float(sgn) * u_tail
    u_cur = float(u_s[-1])
    c = np.zeros(n_ent + 1, dtype=np.float64)
    c[1:] = np.cumsum(np.where(np.isfinite(u_s), u_s, 0.0))
    c_cur = float(c[n_ent])
    hi_ent = float(np.max(c[0:n_ent]))
    lo_ent = float(np.min(c[0:n_ent]))
    hi_ext = float(np.max(c[n_ent - n_ext:n_ent]))
    lo_ext = float(np.min(c[n_ent - n_ext:n_ent]))
    enter_long = (c_cur > hi_ent) and (u_cur >= th_bar) and ((c_cur - lo_ent) >= min_exc)
    enter_short = (c_cur < lo_ent) and (u_cur <= -th_bar) and ((hi_ent - c_cur) >= min_exc)
    exit_long = c_cur < lo_ext
    exit_short = c_cur > hi_ext
    return True, bool(enter_long), bool(enter_short), bool(exit_long), bool(exit_short)


def _u_pool(si, eval_b, cfg, grid, src, locked_sub, in_pos):
    mode = cfg["mode"]
    w_win = int(cfg["w_win"])
    h_ema = int(cfg["h_ema"])
    pad = 3 * h_ema if mode in ("ema_osc", "m5_osc") else 0
    b0_ext = eval_b - w_win - pad + 1
    if b0_ext < 0:
        return False, False, (), None
    I_all = src["I_hr"]
    n_ex = int(I_all.shape[1])
    blk_frz = src["blk_frz"][si]
    if in_pos:
        for e in locked_sub:
            if bool(blk_frz[e, eval_b]):
                return True, False, locked_sub, None
    floor_i = FLOOR_I_M5GL if mode == "m5_osc" else FLOOR_I
    width = w_win + pad
    v_mat = np.full((n_ex, width), np.nan, dtype=np.float64)
    ready = [False] * n_ex
    B_sub = src.get("B_sub")
    S_sub = src.get("S_sub")
    r_win = grid["r_12h"][si, b0_ext:eval_b + 1]
    rv_win = grid["rv_12h"][si, b0_ext:eval_b + 1]
    use_med = bool(cfg["use_med"])
    n_ent = int(cfg["n_ent"])
    n_ext = int(cfg["n_ext"])
    for e in range(n_ex):
        if bool(blk_frz[e, eval_b]):
            continue
        pres_e = src["hr_pres"][si, e]
        bp_e = src["blk_pres_hrs"][si, e]
        bf_e = blk_frz[e]
        if cfg["bmode"] == "f_gap" and mode in ("breakout", "beta_pair"):
            v_l = _venue_series(src["I_hr_l"][si, e], None, None, pres_e, bp_e, bf_e, grid, b0_ext, eval_b, use_med, "hr_tanh", floor_i)
            v_s = _venue_series(src["I_hr_s"][si, e], None, None, pres_e, bp_e, bf_e, grid, b0_ext, eval_b, use_med, "hr_tanh", floor_i)
            ve = np.where(np.isfinite(v_l) & np.isfinite(v_s), v_l - v_s, np.nan)
        else:
            b_e = B_sub[si, e] if B_sub is not None else None
            s_e = S_sub[si, e] if S_sub is not None else None
            ve = _venue_series(I_all[si, e], b_e, s_e, pres_e, bp_e, bf_e, grid, b0_ext, eval_b, use_med, cfg["agg"], floor_i)
        ve = _orth_causal(ve, r_win, rv_win, cfg["orth"])
        v_mat[e] = ve
        ve_w = ve[width - w_win:]
        w_cov = float(np.sum(np.isfinite(ve_w))) / float(w_win)
        if not np.isfinite(ve_w[-1]) or w_cov < 0.5:
            continue
        if mode in ("ema_osc", "m5_osc"):
            _, rch = _ema_clip_free(ve, h_ema)
            ready[e] = bool(rch[-1] >= 0.5)
        else:
            ent_ok = int(np.sum(np.isfinite(ve_w[w_win - n_ent:]))) >= int(cfg["min_ent"])
            ext_ok = int(np.sum(np.isfinite(ve_w[w_win - n_ext:]))) >= int(cfg["min_ext"])
            ready[e] = bool(ent_ok and ext_ok)
    if in_pos:
        sub = tuple(locked_sub)
        if len(sub) == 0:
            return False, False, sub, None
        for e in sub:
            if not ready[e]:
                return False, False, sub, None
    else:
        cand = tuple(e for e in range(n_ex) if ready[e])
        if len(cand) < int(cfg["min_v"]):
            all_frz = all(bool(blk_frz[e, eval_b]) for e in range(n_ex))
            return all_frz, False, (), None
        sub = cand
    sub_mat = v_mat[list(sub)]
    all_fin = np.all(np.isfinite(sub_mat), axis=0)
    pooled_ext = np.where(all_fin, np.mean(np.where(all_fin[None, :], sub_mat, 0.0), axis=0), np.nan)
    if mode in ("ema_osc", "m5_osc"):
        ema_ext, rch_ext = _ema_clip_free(pooled_ext, h_ema)
        ema_w = ema_ext[width - w_win:]
        if not np.isfinite(ema_w[-1]) or rch_ext[-1] < 0.5:
            return False, False, sub, None
        fin = ema_w[np.isfinite(ema_w)]
        if len(fin) < max(30, w_win // 2):
            return False, False, sub, None
        rms = max(float(np.sqrt(np.mean(fin * fin))), FLOOR_RMS_EMA)
        return False, True, sub, ema_w / rms
    pooled_w = pooled_ext[width - w_win:]
    fin = pooled_w[np.isfinite(pooled_w)]
    if len(fin) < max(30, w_win // 2):
        return False, False, sub, None
    rms = max(float(np.sqrt(np.mean(fin * fin))), FLOOR_RMS_P)
    return False, True, sub, pooled_w / rms


def _run_directional(cfg, grid, src, si, out_dense):
    mode = cfg["mode"]
    n_ent = int(cfg["n_ent"])
    n_ext = int(cfg["n_ext"])
    min_ent = int(cfg["min_ent"])
    min_ext = int(cfg["min_ext"])
    th_bar = float(cfg["th_bar"])
    min_exc = float(cfg["min_exc"])
    sgn = int(cfg["sgn"])
    w_win = int(cfg["w_win"])
    h_ema = int(cfg["h_ema"])
    lag = int(cfg["lag_blk"])
    dm = int(cfg["dir_mask"])
    n_hr = int(grid["n_hr"])
    hr_close = grid["hr_close_ms"]
    blk_of_hr = grid["blk_of_hr"]
    kl = grid["kl_hr_frz"][si]
    ann = grid["ann_vol"][si]
    rv_frz = grid["rv_blk_frz"][si]
    blk_close = grid["blk_close"][si]
    r12 = grid["r_12h"][si]
    active_start = ACTIVE_BASE_MS + int(cfg["shift_h"]) * BAR_MS
    cur_dir = 0
    cur_w = 0.0
    entry_vol = VOL_FLOOR
    locked = ()
    last_valid = -1
    for h in range(n_hr):
        t_ms = int(hr_close[h])
        if kl[h]:
            cur_dir = 0
            cur_w = 0.0
            locked = ()
            last_valid = -1
            out_dense[si, h] = 0.0
            continue
        b = int(blk_of_hr[h])
        if b >= 0 and t_ms >= active_start:
            eval_b = b - lag
            if eval_b >= 0:
                flat_db = False
                sig_ok = False
                e_l = False
                e_s = False
                x_l = False
                x_s = False
                new_sub = locked
                if mode == "px_breakout":
                    if rv_frz[eval_b]:
                        flat_db = True
                    elif eval_b >= n_ent:
                        p_sl = blk_close[eval_b - n_ent:eval_b + 1]
                        prior = p_sl[:n_ent]
                        ext = p_sl[n_ent - n_ext:n_ent]
                        if np.isfinite(p_sl[n_ent]) and int(np.sum(np.isfinite(prior))) >= min_ent and int(np.sum(np.isfinite(ext))) >= min_ext:
                            sig_ok = True
                            p_cur = float(p_sl[n_ent])
                            p_ent = prior[np.isfinite(prior)]
                            p_ext = ext[np.isfinite(ext)]
                            e_l = p_cur > float(np.max(p_ent))
                            e_s = p_cur < float(np.min(p_ent))
                            x_l = p_cur < float(np.min(p_ext))
                            x_s = p_cur > float(np.max(p_ext))
                elif mode == "ret_breakout":
                    if rv_frz[eval_b]:
                        flat_db = True
                    elif eval_b >= w_win:
                        r_w = r12[eval_b - w_win + 1:eval_b + 1]
                        rf = r_w[np.isfinite(r_w)]
                        if len(rf) >= w_win // 2 and np.isfinite(r_w[-1]):
                            _, sc_r = _winsor_med_scale(rf, False, FLOOR_R)
                            ur = np.where(np.isfinite(r_w), np.tanh(r_w / (2.0 * sc_r)), np.nan)
                            urf = ur[np.isfinite(ur)]
                            rms_r = max(float(np.sqrt(np.mean(urf * urf))), FLOOR_RMS_P)
                            uu = ur / rms_r
                            sig_ok, e_l, e_s, x_l, x_s = _breakout_signal(uu[len(uu) - n_ent:], n_ent, n_ext, min_ent, min_ext, th_bar, min_exc, sgn)
                elif mode == "kl_osc":
                    if rv_frz[eval_b]:
                        flat_db = True
                    else:
                        pad = 3 * h_ema
                        b0_ext = eval_b - w_win - pad + 1
                        if b0_ext >= 0:
                            r_ext = r12[b0_ext:eval_b + 1]
                            r_tail = r_ext[len(r_ext) - w_win:]
                            rf = r_tail[np.isfinite(r_tail)]
                            if len(rf) >= w_win // 2 and np.isfinite(r_ext[-1]):
                                _, sc_r = _winsor_med_scale(rf, False, FLOOR_R)
                                ur_ext = np.where(np.isfinite(r_ext), np.tanh(r_ext / (2.0 * sc_r)), np.nan)
                                ema_ext, rch_ext = _ema_clip_free(ur_ext, h_ema)
                                ema_w = ema_ext[len(ema_ext) - w_win:]
                                ef = ema_w[np.isfinite(ema_w)]
                                if np.isfinite(ema_w[-1]) and rch_ext[-1] >= 0.5 and len(ef) >= w_win // 2:
                                    z_cur = float(sgn) * float(ema_w[-1]) / max(float(np.sqrt(np.mean(ef * ef))), FLOOR_RMS_EMA)
                                    sig_ok = True
                                    e_l = z_cur >= 0.75
                                    e_s = z_cur <= -0.75
                                    x_l = z_cur <= 0.0
                                    x_s = z_cur >= 0.0
                else:
                    flat_db, u_ok, new_sub, u_w = _u_pool(si, eval_b, cfg, grid, src, locked, cur_dir != 0)
                    if not flat_db and u_ok:
                        if mode in ("ema_osc", "m5_osc"):
                            z_cur = float(sgn) * float(u_w[-1])
                            sig_ok = True
                            e_l = z_cur >= 0.75
                            e_s = z_cur <= -0.75
                            x_l = z_cur <= 0.0
                            x_s = z_cur >= 0.0
                        else:
                            sig_ok, e_l, e_s, x_l, x_s = _breakout_signal(u_w[len(u_w) - n_ent:], n_ent, n_ext, min_ent, min_ext, th_bar, min_exc, sgn)
                if flat_db:
                    cur_dir = 0
                    cur_w = 0.0
                    locked = ()
                    last_valid = -1
                elif sig_ok:
                    last_valid = t_ms
                    if cur_dir == 1 and x_l:
                        cur_dir = 0
                        cur_w = 0.0
                        locked = ()
                    elif cur_dir == -1 and x_s:
                        cur_dir = 0
                        cur_w = 0.0
                        locked = ()
                    new_dir = cur_dir
                    if e_l and dm != -1 and cur_dir != 1:
                        new_dir = 1
                    elif e_s and dm != 1 and cur_dir != -1:
                        new_dir = -1
                    if new_dir != cur_dir and new_dir != 0:
                        av = ann[h]
                        if np.isfinite(av):
                            eff_v = max(float(av), VOL_FLOOR)
                            cur_dir = new_dir
                            cur_w = float(cur_dir) * min(MAX_SYM_W, 0.5 * (VOL_TARGET / eff_v))
                            entry_vol = eff_v
                            locked = new_sub
        if cur_dir != 0 and last_valid >= 0 and (t_ms - last_valid) >= MAX_HOLD_MS:
            cur_dir = 0
            cur_w = 0.0
            locked = ()
            last_valid = -1
        if cur_dir != 0 and np.isfinite(ann[h]):
            cur_v = max(float(ann[h]), VOL_FLOOR)
            if cur_v >= TRIM_RATIO * entry_vol:
                cur_w = float(cur_dir) * min(abs(cur_w), 0.5 * (VOL_TARGET / cur_v))
                entry_vol = cur_v
        out_dense[si, h] = cur_w


def _run_beta_pair(cfg, grid, src, out_dense):
    n_ent = int(cfg["n_ent"])
    n_ext = int(cfg["n_ext"])
    min_ent = int(cfg["min_ent"])
    min_ext = int(cfg["min_ext"])
    th_bar = float(cfg["th_bar"])
    min_exc = float(cfg["min_exc"])
    sgn = int(cfg["sgn"])
    w_win = int(cfg["w_win"])
    lag = int(cfg["lag_blk"])
    n_hr = int(grid["n_hr"])
    hr_close = grid["hr_close_ms"]
    blk_of_hr = grid["blk_of_hr"]
    kl = grid["kl_hr_frz"]
    r1 = grid["r_1h"]
    r12 = grid["r_12h"]
    rvf = grid["rv_blk_frz"]
    active_start = ACTIVE_BASE_MS + int(cfg["shift_h"]) * BAR_MS
    pair_dir = 0
    w_eth = 0.0
    w_btc = 0.0
    entry_beta = 1.0
    entry_vol_sp = VOL_FLOOR
    locked = ((), ())
    last_valid = -1
    for h in range(n_hr):
        t_ms = int(hr_close[h])
        if kl[0, h] or kl[1, h]:
            pair_dir = 0
            w_eth = 0.0
            w_btc = 0.0
            locked = ((), ())
            last_valid = -1
            out_dense[0, h] = 0.0
            out_dense[1, h] = 0.0
            continue
        b = int(blk_of_hr[h])
        if b >= 0 and t_ms >= active_start:
            eval_b = b - lag
            if eval_b >= w_win:
                in_pos = pair_dir != 0
                f0, ok0, sub0, u0 = _u_pool(0, eval_b, cfg, grid, src, locked[0], in_pos)
                f1, ok1, sub1, u1 = _u_pool(1, eval_b, cfg, grid, src, locked[1], in_pos)
                if f0 or f1 or rvf[0, eval_b] or rvf[1, eval_b]:
                    pair_dir = 0
                    w_eth = 0.0
                    w_btc = 0.0
                    locked = ((), ())
                    last_valid = -1
                elif ok0 and ok1:
                    u_sp = np.where(np.isfinite(u0) & np.isfinite(u1), (u1 - u0) / np.sqrt(2.0), np.nan)
                    sig_ok, e_l, e_s, x_l, x_s = _breakout_signal(u_sp[len(u_sp) - n_ent:], n_ent, n_ext, min_ent, min_ext, th_bar, min_exc, sgn)
                    r0_w = r12[0, eval_b - 179:eval_b + 1]
                    r1_w = r12[1, eval_b - 179:eval_b + 1]
                    ok_b = np.isfinite(r0_w) & np.isfinite(r1_w)
                    beta_ok = False
                    beta_hat = 1.0
                    if int(np.sum(ok_b)) >= 90:
                        a0 = r0_w[ok_b]
                        a1 = r1_w[ok_b]
                        v0 = float(np.var(a0))
                        if v0 > 1e-10:
                            c01 = float(np.mean((a0 - np.mean(a0)) * (a1 - np.mean(a1))))
                            beta_hat = float(np.clip(c01 / v0, 0.5, 2.0))
                            beta_ok = True
                    if sig_ok and beta_ok:
                        last_valid = t_ms
                        if pair_dir == 1 and x_l:
                            pair_dir = 0
                            w_eth = 0.0
                            w_btc = 0.0
                            locked = ((), ())
                        elif pair_dir == -1 and x_s:
                            pair_dir = 0
                            w_eth = 0.0
                            w_btc = 0.0
                            locked = ((), ())
                        new_dir = pair_dir
                        if e_l and pair_dir != 1:
                            new_dir = 1
                        elif e_s and pair_dir != -1:
                            new_dir = -1
                        if new_dir != pair_dir and new_dir != 0:
                            lo = max(0, h - 479)
                            r_sp = r1[1, lo:h + 1] - beta_hat * r1[0, lo:h + 1]
                            r_f = r_sp[np.isfinite(r_sp)]
                            if len(r_f) >= 240:
                                v_sp = max(float(np.sqrt(np.mean(r_f * r_f)) * np.sqrt(8760.0)), VOL_FLOOR)
                                gw = min(GROSS_CAP, VOL_TARGET / v_sp)
                                pair_dir = new_dir
                                entry_beta = beta_hat
                                entry_vol_sp = v_sp
                                w_eth = float(pair_dir) * gw / (1.0 + entry_beta)
                                w_btc = -float(pair_dir) * gw * entry_beta / (1.0 + entry_beta)
                                locked = (sub0, sub1)
        if pair_dir != 0 and last_valid >= 0 and (t_ms - last_valid) >= MAX_HOLD_MS:
            pair_dir = 0
            w_eth = 0.0
            w_btc = 0.0
            locked = ((), ())
            last_valid = -1
        if pair_dir != 0:
            lo = max(0, h - 479)
            r_sp = r1[1, lo:h + 1] - entry_beta * r1[0, lo:h + 1]
            r_f = r_sp[np.isfinite(r_sp)]
            if len(r_f) >= 240:
                cur_v = max(float(np.sqrt(np.mean(r_f * r_f)) * np.sqrt(8760.0)), VOL_FLOOR)
                if cur_v >= TRIM_RATIO * entry_vol_sp:
                    cur_g = abs(w_eth) + abs(w_btc)
                    new_g = min(cur_g, VOL_TARGET / cur_v)
                    scale = new_g / cur_g if cur_g > 0.0 else 0.0
                    w_eth = w_eth * scale
                    w_btc = w_btc * scale
                    entry_vol_sp = cur_v
        o_btc = w_btc
        o_eth = w_eth
        g_out = abs(o_btc) + abs(o_eth)
        if g_out > GROSS_CAP:
            sc_out = (GROSS_CAP / g_out) * (1.0 - 1e-12)
            o_btc = o_btc * sc_out
            o_eth = o_eth * sc_out
        out_dense[0, h] = o_btc
        out_dense[1, h] = o_eth


def target_weights(ctx, params):
    params = params if isinstance(params, dict) else {}
    prof = str(params.get("profile", "p01"))
    cfg = _profile_cfg(prof)
    idx = ctx.close.index
    close_cols = list(ctx.close.columns)
    cols = [s for s in SYMBOLS if s in close_cols]
    if len(idx) < 2:
        return pd.DataFrame(np.zeros((len(idx), len(cols))), index=idx, columns=cols)
    grid = _build_grid(ctx, int(cfg["shift_h"]))
    mode = cfg["mode"]
    src = None
    if mode in ("breakout", "ema_osc", "beta_pair"):
        active_ex = tuple(INST2[i] for i in cfg["ex_sel"])
        vd = _ingest_inst_vol(ctx, grid, active_ex)
        if cfg["bmode"] == "f_gap":
            I_l, _, _ = _compute_hourly_imb(vd, "large")
            I_s, _, _ = _compute_hourly_imb(vd, "small")
            src = {
                "I_hr": I_l,
                "I_hr_l": I_l,
                "I_hr_s": I_s,
                "hr_pres": vd["hr_pres"],
                "blk_pres_hrs": vd["blk_pres_hrs"],
                "blk_frz": vd["blk_frz"],
            }
        else:
            I_hr, B_sub, S_sub = _compute_hourly_imb(vd, cfg["bmode"])
            src = {
                "I_hr": I_hr,
                "B_sub": B_sub,
                "S_sub": S_sub,
                "hr_pres": vd["hr_pres"],
                "blk_pres_hrs": vd["blk_pres_hrs"],
                "blk_frz": vd["blk_frz"],
            }
        del vd
    elif mode in ("m5_breakout", "m5_osc"):
        src = _ingest_m5(ctx, grid, mode)
    out_dense = np.zeros((2, int(grid["n_hr"])), dtype=np.float64)
    if mode == "beta_pair":
        _run_beta_pair(cfg, grid, src, out_dense)
    else:
        for si in range(2):
            _run_directional(cfg, grid, src, si, out_dense)
    on_grid = grid["on_grid"]
    slots = grid["slots"]
    out_ctx = np.zeros((len(idx), 2), dtype=np.float64)
    out_ctx[on_grid, 0] = out_dense[0, slots]
    out_ctx[on_grid, 1] = out_dense[1, slots]
    frame = pd.DataFrame(out_ctx, index=idx, columns=list(SYMBOLS))
    return frame[cols]
