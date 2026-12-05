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
    "hb_open_interest@deribit_perp_stable",
    "metrics_5m",
]
PARAMS = {
    "profile": [
        "p01", "p02", "p03", "p04", "p05",
        "p06", "p07", "p08", "p09", "p10",
        "p11", "p12", "p13", "p14", "p15",
        "p16", "p17", "p18", "p19", "p20",
        "p21", "p22", "p23", "p24", "p25",
        "p26", "p27", "p28", "p29", "p30",
    ]
}

EXCHANGES = (
    "binance_perp_stable",
    "binance_perp_coin",
    "bybit_perp_coin",
    "okx_perp_coin",
    "deribit_perp_stable",
)
LIN_VENUES = (0, 4)
COIN_VENUES = (1, 2, 3)

BAR_MS = 3_600_000
BLK_MS = 43_200_000
HB_LAG_MS = 60_000
M5_LAG_MS = 300_000

W90_BLKS = 180
MIN_W90 = 90
W180_BLKS = 360
MIN_W180 = 180
MIN_BETA_HRS = 360
ALLOW_MISS = 3

W180_MEAN_MS = 1_701_216_000_000
BASE_ACTIVE_MS = 1_717_200_000_000
BYBIT_HACK_START_MS = 1_740_146_400_000
BYBIT_HACK_END_MS = 1_740_405_600_000

TARGET_VOL = 0.08
VOL_FLOOR = 0.25
MAX_GROSS = 0.50


def _mk_prof(**kw):
    base = {
        "src": "hb_oi",
        "mode": "raw_open",
        "h": 8,
        "delay": 0,
        "shift_h": 6,
        "venues": (0, 1, 2, 3),
        "pool": "core4_50_50",
        "min_v": 2,
        "req_coin": True,
        "sgn": 1.0,
        "th_in": 1.0,
        "th_out": 0.0,
        "oi_med": False,
        "center_d": False,
        "sp_orth": False,
        "snap_oi": True,
        "dir_keep": 0,
    }
    base.update(kw)
    return base


def _build_profiles():
    return {
        "p01": _mk_prof(),
        "p02": _mk_prof(h=5),
        "p03": _mk_prof(h=12),
        "p04": _mk_prof(delay=1),
        "p05": _mk_prof(src="m5_oi", venues=(0,), pool="eq", min_v=1, req_coin=False),
        "p06": _mk_prof(src="kl_ret", mode="sp_mom", venues=(), pool="none", min_v=0, req_coin=False),
        "p07": _mk_prof(src="kl_ret", mode="sp_mom", sgn=-1.0, venues=(), pool="none", min_v=0, req_coin=False),
        "p08": _mk_prof(src="kl_w180", mode="w180_rvol", venues=(), pool="none", min_v=0, req_coin=False),
        "p09": _mk_prof(src="m5_glob", mode="m5_glob_fade", venues=(0,), pool="eq", min_v=1, req_coin=False),
        "p10": _mk_prof(mode="raw_close"),
        "p11": _mk_prof(mode="four_quad"),
        "p12": _mk_prof(mode="abs_churn"),
        "p13": _mk_prof(mode="term2_macro_doi"),
        "p14": _mk_prof(mode="term1_oi_sp"),
        "p15": _mk_prof(mode="stein_open"),
        "p16": _mk_prof(mode="raw_open", center_d=True),
        "p17": _mk_prof(sp_orth=True),
        "p18": _mk_prof(oi_med=True),
        "p19": _mk_prof(mode="unsigned_oi_pro"),
        "p20": _mk_prof(mode="post_ema_mult"),
        "p21": _mk_prof(snap_oi=False),
        "p22": _mk_prof(shift_h=0),
        "p23": _mk_prof(venues=(1, 2, 3), pool="eq", min_v=2, req_coin=True),
        "p24": _mk_prof(venues=(0,), pool="eq", min_v=1, req_coin=False),
        "p25": _mk_prof(min_v=4, req_coin=True),
        "p26": _mk_prof(venues=(4,), pool="eq", min_v=1, req_coin=False),
        "p27": _mk_prof(venues=(0, 1, 2, 3, 4), pool="core5_50_50", min_v=2, req_coin=True),
        "p28": _mk_prof(sgn=-1.0),
        "p29": _mk_prof(dir_keep=1),
        "p30": _mk_prof(dir_keep=-1),
    }


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.int64).copy()
    if pd.api.types.is_float_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.float64).astype(np.int64)
    dt = pd.DatetimeIndex(pd.to_datetime(idx, utc=True))
    epoch = pd.Timestamp("1970-01-01T00:00:00Z")
    delta = dt - epoch
    return np.asarray(delta // pd.Timedelta(milliseconds=1), dtype=np.int64).copy()


def _rolling_ols_slope(x, y, win, min_cnt, require_pos_cov, lo, hi):
    n = len(x)
    ok = np.isfinite(x) & np.isfinite(y)
    xv = np.where(ok, x, 0.0)
    yv = np.where(ok, y, 0.0)
    z0 = np.array([0.0], dtype=np.float64)
    c_n = np.concatenate((z0, np.cumsum(ok.astype(np.float64))))
    c_x = np.concatenate((z0, np.cumsum(xv)))
    c_y = np.concatenate((z0, np.cumsum(yv)))
    c_xx = np.concatenate((z0, np.cumsum(xv * xv)))
    c_xy = np.concatenate((z0, np.cumsum(xv * yv)))
    idx = np.arange(n, dtype=np.int64)
    start = np.maximum(0, idx - int(win) + 1)
    end = idx + 1
    cnt = c_n[end] - c_n[start]
    sx = c_x[end] - c_x[start]
    sy = c_y[end] - c_y[start]
    sxx = c_xx[end] - c_xx[start]
    sxy = c_xy[end] - c_xy[start]
    valid = cnt >= float(min_cnt)
    safe_cnt = np.where(valid, cnt, 1.0)
    var_x = sxx - (sx * sx) / safe_cnt
    cov_xy = sxy - (sx * sy) / safe_cnt
    good = valid & (var_x > 1e-12)
    if require_pos_cov:
        good = good & (cov_xy > 0.0)
    slope = np.where(good, cov_xy / np.where(good, var_x, 1.0), np.nan)
    if (lo is not None) and (hi is not None):
        slope = np.where(good, np.clip(slope, lo, hi), np.nan)
    return slope


def _rolling_ann_vol(x, win, min_cnt):
    n = len(x)
    ok = np.isfinite(x)
    xv = np.where(ok, x, 0.0)
    z0 = np.array([0.0], dtype=np.float64)
    c_n = np.concatenate((z0, np.cumsum(ok.astype(np.float64))))
    c_x = np.concatenate((z0, np.cumsum(xv)))
    c_xx = np.concatenate((z0, np.cumsum(xv * xv)))
    idx = np.arange(n, dtype=np.int64)
    start = np.maximum(0, idx - int(win) + 1)
    end = idx + 1
    cnt = c_n[end] - c_n[start]
    sx = c_x[end] - c_x[start]
    sxx = c_xx[end] - c_xx[start]
    valid = cnt >= float(max(int(min_cnt), 2))
    safe_cnt = np.where(valid, cnt, 2.0)
    var = np.maximum(0.0, (sxx - (sx * sx) / safe_cnt) / (safe_cnt - 1.0))
    return np.where(valid, np.sqrt(var * 8760.0), np.nan)


def _causal_flat_run(arr, min_run):
    n = len(arr)
    z_run = np.zeros(n, dtype=bool)
    run_len = 0
    for i in range(1, n):
        if np.isfinite(arr[i]) and np.isfinite(arr[i - 1]) and (arr[i] == arr[i - 1]):
            run_len += 1
        else:
            run_len = 0
        if run_len >= min_run:
            z_run[i] = True
    return z_run


def _has_consec_true(mask, min_run):
    run = 0
    for flag in mask:
        if bool(flag):
            run += 1
            if run >= min_run:
                return True
        else:
            run = 0
    return False


def _ema_alpha(h):
    return 1.0 - math.pow(2.0, -1.0 / float(h))


def _ema_reach(cm, h, allow_m):
    n = len(cm)
    out = np.zeros(n, dtype=bool)
    a = _ema_alpha(h)
    lam = 1.0 - a
    den = 0.0
    miss = 0
    for i in range(n):
        if bool(cm[i]):
            den = lam * den + a
            miss = 0
            if den >= 0.50 - 1e-12:
                out[i] = True
        else:
            miss += 1
            if miss <= allow_m:
                den = lam * den
            else:
                den = 0.0
    return out


def _ema_series(x, cm, h, allow_m):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    a = _ema_alpha(h)
    lam = 1.0 - a
    num = 0.0
    den = 0.0
    miss = 0
    for i in range(n):
        if bool(cm[i]) and np.isfinite(x[i]):
            num = lam * num + a * float(x[i])
            den = lam * den + a
            miss = 0
            if den >= 0.50 - 1e-12:
                out[i] = num / den
        else:
            miss += 1
            if miss <= allow_m:
                num = lam * num
                den = lam * den
            else:
                num = 0.0
                den = 0.0
    return out


def _build_1h_grid(close_df):
    exec_open_ms = _index_to_ms(close_df.index)
    t0 = int(exec_open_ms[0])
    t1 = int(exec_open_ms[len(exec_open_ms) - 1])
    n_hr = int((t1 - t0) // BAR_MS) + 1
    hr_open_ms = t0 + np.arange(n_hr, dtype=np.int64) * BAR_MS
    hr_close_ms = hr_open_ms + BAR_MS

    px = np.full((2, n_hr), np.nan, dtype=np.float64)
    diff = exec_open_ms - t0
    aligned = (diff >= 0) & ((diff % BAR_MS) == 0)
    hpos = (diff[aligned] // BAR_MS).astype(np.int64)
    for si, sym in enumerate(SYMBOLS):
        if sym in close_df.columns:
            raw = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
            vals = raw[aligned]
            good = np.isfinite(vals) & (vals > 0.0)
            px[si, hpos[good]] = vals[good]

    r_1h = np.full((2, n_hr), np.nan, dtype=np.float64)
    for si in (0, 1):
        p_prev = px[si, :-1]
        p_cur = px[si, 1:]
        ok_p = np.isfinite(p_prev) & (p_prev > 0.0) & np.isfinite(p_cur) & (p_cur > 0.0)
        ratio = np.where(ok_p, p_cur / np.where(ok_p, p_prev, 1.0), 1.0)
        lr = np.where(ok_p, np.log(ratio), np.nan)
        r_1h[si, 1:] = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)

    hat_beta = _rolling_ols_slope(r_1h[0], r_1h[1], 1440, MIN_BETA_HRS, True, 0.50, 2.00)

    r_sp_1h = np.full(n_hr, np.nan, dtype=np.float64)
    if n_hr > 1:
        b_lag = hat_beta[:-1]
        ok_sp = np.isfinite(b_lag) & np.isfinite(r_1h[0, 1:]) & np.isfinite(r_1h[1, 1:])
        r_sp_1h[1:] = np.where(
            ok_sp,
            (r_1h[1, 1:] - b_lag * r_1h[0, 1:]) / (1.0 + np.where(ok_sp, b_lag, 1.0)),
            np.nan,
        )

    rv_120h = _rolling_ann_vol(r_sp_1h, 120, 60)
    rv_480h = _rolling_ann_vol(r_sp_1h, 480, 240)
    rv_sp_24h = _rolling_ann_vol(r_sp_1h, 24, 18)

    return {
        "exec_open_ms": exec_open_ms,
        "t0": t0,
        "n_hr": n_hr,
        "hr_open_ms": hr_open_ms,
        "hr_close_ms": hr_close_ms,
        "px": px,
        "r_1h": r_1h,
        "hat_beta": hat_beta,
        "r_sp_1h": r_sp_1h,
        "rv_120h": rv_120h,
        "rv_480h": rv_480h,
        "rv_sp_24h": rv_sp_24h,
    }


def _build_12h_grid(g1h, shift_h):
    shift_ms = int(shift_h) * BAR_MS
    hr_close_ms = g1h["hr_close_ms"]
    is_blk = ((hr_close_ms - shift_ms) % BLK_MS) == 0
    blk_close_hpos = np.flatnonzero(is_blk).astype(np.int64)
    n_blk = len(blk_close_hpos)
    blk_close_ms = hr_close_ms[blk_close_hpos]

    px = g1h["px"]
    r_1h = g1h["r_1h"]
    hat_beta = g1h["hat_beta"]
    rv_sp_24h_hr = g1h["rv_sp_24h"]

    r_12h = np.full((2, n_blk), np.nan, dtype=np.float64)
    px_flat = np.zeros((2, n_blk), dtype=bool)
    r_sp_12h = np.full(n_blk, np.nan, dtype=np.float64)
    rv_sp_24h = np.full(n_blk, np.nan, dtype=np.float64)
    bybit_hack = np.zeros(n_blk, dtype=bool)

    for b in range(n_blk):
        hc = int(blk_close_hpos[b])
        hs = hc - 12
        bc_ms = int(blk_close_ms[b])
        if (bc_ms > BYBIT_HACK_START_MS) and ((bc_ms - BLK_MS) < BYBIT_HACK_END_MS):
            bybit_hack[b] = True
        if hs < 0:
            continue
        rv_sp_24h[b] = rv_sp_24h_hr[hc]
        for si in (0, 1):
            p_win = px[si, hs:hc + 1]
            r_win = r_1h[si, hs + 1:hc + 1]
            n_r = int(np.sum(np.isfinite(r_win)))
            n_p = int(np.sum(np.isfinite(p_win)))
            if (n_p >= 6) and np.isfinite(px[si, hs]) and np.isfinite(px[si, hc]):
                if float(np.nanmax(p_win)) == float(np.nanmin(p_win)):
                    px_flat[si, b] = True
                    continue
            if (not px_flat[si, b]) and (n_r >= 6) and np.isfinite(px[si, hs]) and np.isfinite(px[si, hc]):
                raw_r = math.log(float(px[si, hc]) / float(px[si, hs]))
                if math.isfinite(raw_r) and (abs(raw_r) <= 2.0):
                    r_12h[si, b] = raw_r
        b_s = hat_beta[hs]
        if (
            np.isfinite(b_s)
            and np.isfinite(r_12h[0, b])
            and np.isfinite(r_12h[1, b])
            and (not px_flat[0, b])
            and (not px_flat[1, b])
        ):
            r_sp_12h[b] = (r_12h[1, b] - b_s * r_12h[0, b]) / (1.0 + b_s)

    return {
        "shift_ms": shift_ms,
        "blk_close_hpos": blk_close_hpos,
        "blk_close_ms": blk_close_ms,
        "n_blk": n_blk,
        "r_12h": r_12h,
        "px_flat": px_flat,
        "px_flat_any": px_flat[0] | px_flat[1],
        "r_sp_12h": r_sp_12h,
        "rv_sp_24h": rv_sp_24h,
        "bybit_hack": bybit_hack,
    }


def _assign_last(out, idx, val):
    if len(idx) == 0:
        return
    rev_u, rev_pos = np.unique(idx[::-1], return_index=True)
    out[rev_u] = val[len(idx) - 1 - rev_pos]


def _mark_true(out, idx):
    if len(idx) == 0:
        return
    out[np.unique(idx)] = True


def _align_rows_to_1h(avail_ms, non_null, vals, g1h, allow_zero_soft):
    n_hr = g1h["n_hr"]
    t0 = g1h["t0"]
    hr_val = np.full(n_hr, np.nan, dtype=np.float64)
    hr_corrupt = np.zeros(n_hr, dtype=bool)
    hr_anom = np.zeros(n_hr, dtype=bool)
    if len(avail_ms) == 0:
        return hr_val, hr_corrupt, hr_anom

    order = np.argsort(avail_ms, kind="mergesort")
    avail_s = avail_ms[order]
    nn = non_null[order]
    vv = vals[order]

    b_idx = (avail_s - t0 - 1) // BAR_MS
    in_rng = (b_idx >= 0) & (b_idx < n_hr)
    b_idx = b_idx[in_rng]
    nn = nn[in_rng]
    vv = vv[in_rng]
    if len(b_idx) == 0:
        return hr_val, hr_corrupt, hr_anom

    fin = np.isfinite(vv)
    if not allow_zero_soft:
        corrupt_r = nn & ((~fin) | (np.where(fin, vv, 0.0) <= 0.0))
        good_r = nn & fin & (np.where(fin, vv, 0.0) > 0.0)
        _mark_true(hr_corrupt, b_idx[corrupt_r])
        _assign_last(hr_val, b_idx[good_r], vv[good_r])
        hr_val = np.where(hr_corrupt, np.nan, hr_val)
    else:
        vz = np.where(fin, vv, 0.0)
        corrupt_r = nn & ((~fin) | (vz < 0.0))
        ok_r = (~corrupt_r) & nn & fin & (vz >= 1e-3) & (vz <= 1000.0)
        anom_r = nn & (~corrupt_r) & (~ok_r)
        _mark_true(hr_corrupt, b_idx[corrupt_r])
        _mark_true(hr_anom, b_idx[anom_r])
        _assign_last(hr_val, b_idx[ok_r], np.log(vv[ok_r]))
        hr_anom = hr_anom & (~hr_corrupt)
        hr_val = np.where(hr_corrupt | hr_anom, np.nan, hr_val)

    return hr_val, hr_corrupt, hr_anom


def _cat_index(col, names):
    n = len(col)
    if isinstance(col.dtype, pd.CategoricalDtype):
        cats = [str(c) for c in col.cat.categories]
        lut_list = []
        for c in cats:
            lut_list.append(names.index(c) if c in names else -1)
        lut_list.append(-1)
        lut = np.array(lut_list, dtype=np.int16)
        codes = col.cat.codes.to_numpy(copy=False)
        safe = np.where(codes >= 0, codes.astype(np.int32), len(cats))
        return lut[safe]
    arr = col.astype(str).to_numpy(dtype=object, copy=True)
    out = np.full(n, -1, dtype=np.int16)
    for i, nm in enumerate(names):
        out = np.where(arr == nm, np.int16(i), out)
    return out


def _load_hb_rows(ctx):
    rows = ctx.hyblock("hb_open_interest")
    if rows is None or len(rows) == 0:
        return None
    for c in ("ts", "symbol", "exchange", "close"):
        if c not in rows.columns:
            return None
    sym_i = _cat_index(rows["symbol"], list(SYMBOLS))
    ex_i = _cat_index(rows["exchange"], list(EXCHANGES))
    if "variant" in rows.columns:
        var_ok = _cat_index(rows["variant"], ["none"]) == 0
    else:
        var_ok = np.ones(len(rows), dtype=bool)
    ts_col = rows["ts"]
    if pd.api.types.is_integer_dtype(ts_col.dtype):
        ts_arr = ts_col.to_numpy(dtype=np.int64, copy=True)
    else:
        ts_arr = _index_to_ms(ts_col)
    avail = ts_arr + HB_LAG_MS
    if "available_ts" in rows.columns:
        av_col = rows["available_ts"]
        if pd.api.types.is_integer_dtype(av_col.dtype):
            avail = np.maximum(avail, av_col.to_numpy(dtype=np.int64, copy=True))
    col = rows["close"]
    non_null = col.notna().to_numpy(dtype=bool, copy=True)
    vals = pd.to_numeric(col, errors="coerce").to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
    return {"sym_i": sym_i, "ex_i": ex_i, "var_ok": var_ok, "avail": avail, "non_null": non_null, "vals": vals}


def _compute_snapped_dc(oi_1h, hr_corrupt, r_1h_sym, g12, si, is_bybit):
    n_hr = len(oi_1h)
    n_blk = g12["n_blk"]
    blk_close_hpos = g12["blk_close_hpos"]
    r_12h_sym = g12["r_12h"][si]
    bybit_hack = g12["bybit_hack"]

    z_run = _causal_flat_run(oi_1h, 6)
    z_prev = np.concatenate((np.array([False], dtype=bool), z_run[:-1]))

    do_1h = np.full(n_hr, np.nan, dtype=np.float64)
    if n_hr > 1:
        o0 = oi_1h[:-1]
        o1 = oi_1h[1:]
        ok_o = np.isfinite(o0) & (o0 > 0.0) & np.isfinite(o1) & (o1 > 0.0)
        do_1h[1:] = np.where(ok_o, np.log(np.where(ok_o, o1 / np.where(ok_o, o0, 1.0), 1.0)), np.nan)

    clean_do_1h = np.where(z_run | z_prev, np.nan, do_1h)
    trim_ok = (
        np.isfinite(clean_do_1h)
        & np.isfinite(r_1h_sym)
        & (np.abs(np.where(np.isfinite(clean_do_1h), clean_do_1h, 0.0)) <= 0.50)
        & (np.abs(np.where(np.isfinite(r_1h_sym), r_1h_sym, 0.0)) <= 0.50)
    )
    r_trim = np.where(trim_ok, r_1h_sym, np.nan)
    do_trim = np.where(trim_ok, clean_do_1h, np.nan)
    gamma_ols = _rolling_ols_slope(r_trim, do_trim, 2880, 720, False, None, None)
    gamma_snap = np.where(np.isfinite(gamma_ols), np.where(gamma_ols >= 0.5, 1.0, 0.0), np.nan)

    do_snap = np.full(n_blk, np.nan, dtype=np.float64)
    do_raw = np.full(n_blk, np.nan, dtype=np.float64)
    blk_frz = np.zeros(n_blk, dtype=bool)

    for b in range(n_blk):
        hc = int(blk_close_hpos[b])
        hs = hc - 12
        if hs < 0:
            continue
        if is_bybit and bool(bybit_hack[b]):
            continue
        if bool(hr_corrupt[hs]) or bool(np.any(hr_corrupt[hs + 1:hc + 1])):
            continue
        sl_oi = oi_1h[hs + 1:hc + 1]
        sl_z = z_run[hs + 1:hc + 1]
        n_frz = int(np.sum(sl_z))
        n_fin = int(np.sum(np.isfinite(sl_oi)))
        n_live = int(np.sum(np.isfinite(sl_oi) & (~sl_z)))
        all_flat = False
        if (n_fin >= 6) and np.isfinite(oi_1h[hs]) and np.isfinite(oi_1h[hc]):
            full_sl = oi_1h[hs:hc + 1]
            all_flat = float(np.nanmax(full_sl)) == float(np.nanmin(full_sl))
        if bool(z_run[hc]) or (n_frz >= 6) or all_flat:
            blk_frz[b] = True
            continue
        if bool(z_run[hs]):
            continue
        if (
            (n_live >= 6)
            and np.isfinite(oi_1h[hs])
            and np.isfinite(oi_1h[hc])
            and np.isfinite(r_12h_sym[b])
            and np.isfinite(gamma_snap[hs])
        ):
            raw_v = math.log(float(oi_1h[hc]) / float(oi_1h[hs]))
            snap_v = raw_v - float(gamma_snap[hs]) * float(r_12h_sym[b])
            if math.isfinite(snap_v) and (abs(snap_v) <= 1.5):
                do_snap[b] = snap_v
            if math.isfinite(raw_v) and (abs(raw_v) <= 1.5):
                do_raw[b] = raw_v

    return do_snap, do_raw, blk_frz


def _ingest_hb_oi_12h(ctx, g1h, g12, venues):
    n_blk = g12["n_blk"]
    n_hr = g1h["n_hr"]
    n_ex = len(EXCHANGES)
    do_snap = np.full((2, n_ex, n_blk), np.nan, dtype=np.float64)
    do_raw = np.full((2, n_ex, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_ex, n_blk), dtype=bool)
    if len(venues) == 0:
        return {"do_snap": do_snap, "do_raw": do_raw, "frz": frz}
    hb = _load_hb_rows(ctx)
    for v in venues:
        is_bybit = (v == 2)
        for si in (0, 1):
            if hb is None:
                oi_1h = np.full(n_hr, np.nan, dtype=np.float64)
                hr_corrupt = np.zeros(n_hr, dtype=bool)
            else:
                m = (hb["sym_i"] == si) & (hb["ex_i"] == v) & hb["var_ok"]
                oi_1h, hr_corrupt, _ = _align_rows_to_1h(
                    hb["avail"][m], hb["non_null"][m], hb["vals"][m], g1h, False
                )
            ds, dr, bf = _compute_snapped_dc(oi_1h, hr_corrupt, g1h["r_1h"][si], g12, si, is_bybit)
            do_snap[si, v] = ds
            do_raw[si, v] = dr
            frz[si, v] = bf
    return {"do_snap": do_snap, "do_raw": do_raw, "frz": frz}


def _metric_rows(ctx, name, si):
    frame = ctx.metric(name)
    sym = SYMBOLS[si]
    if (frame is None) or (len(frame) == 0) or (sym not in frame.columns):
        return np.empty(0, dtype=np.int64), np.empty(0, dtype=bool), np.empty(0, dtype=np.float64)
    ms = _index_to_ms(frame.index)
    ser = frame[sym]
    non_null = ser.notna().to_numpy(dtype=bool, copy=True)
    vals = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
    return ms + BAR_MS, non_null, vals


def _ingest_m5_oi_12h(ctx, g1h, g12):
    n_blk = g12["n_blk"]
    blk_close_hpos = g12["blk_close_hpos"]
    r_12h = g12["r_12h"]
    do_m5 = np.full((2, 1, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, 1, n_blk), dtype=bool)
    for si in (0, 1):
        av, nn, vv = _metric_rows(ctx, "oi", si)
        v_1h, hr_corrupt, _ = _align_rows_to_1h(av, nn, vv, g1h, False)
        hr_f = _causal_flat_run(v_1h, 6)
        for b in range(n_blk):
            hc = int(blk_close_hpos[b])
            hs = hc - 12
            if hs < 0:
                continue
            if bool(hr_corrupt[hs]) or bool(np.any(hr_corrupt[hs + 1:hc + 1])):
                continue
            sl_v = v_1h[hs + 1:hc + 1]
            sl_f = hr_f[hs + 1:hc + 1]
            n_frz = int(np.sum(sl_f))
            n_fin = int(np.sum(np.isfinite(sl_v)))
            n_live = int(np.sum(np.isfinite(sl_v) & (~sl_f)))
            all_flat = False
            if (n_fin >= 6) and np.isfinite(v_1h[hs]) and np.isfinite(v_1h[hc]):
                full_sl = v_1h[hs:hc + 1]
                all_flat = float(np.nanmax(full_sl)) == float(np.nanmin(full_sl))
            if bool(hr_f[hc]) or (n_frz >= 6) or all_flat:
                frz[si, 0, b] = True
                continue
            if bool(hr_f[hs]):
                continue
            if (
                (n_live >= 6)
                and np.isfinite(v_1h[hs])
                and np.isfinite(v_1h[hc])
                and np.isfinite(r_12h[si, b])
            ):
                raw_do = math.log(float(v_1h[hc]) / float(v_1h[hs]))
                if math.isfinite(raw_do) and (abs(raw_do) <= 1.5):
                    do_m5[si, 0, b] = raw_do
    return {"do": do_m5, "frz": frz}


def _ingest_m5_glob_12h(ctx, g1h, g12):
    n_blk = g12["n_blk"]
    blk_close_hpos = g12["blk_close_hpos"]
    val_12h = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_blk), dtype=bool)
    for si in (0, 1):
        av, nn, vv = _metric_rows(ctx, "global_account_ls_ratio", si)
        g_1h, hr_corrupt, hr_anom = _align_rows_to_1h(av, nn, vv, g1h, True)
        hr_f = _causal_flat_run(g_1h, 6)
        for b in range(n_blk):
            hc = int(blk_close_hpos[b])
            hs = hc - 12
            if hs < 0:
                continue
            if bool(np.any(hr_corrupt[hs + 1:hc + 1])) or (int(np.sum(hr_anom[hs + 1:hc + 1])) > 2):
                continue
            sl_g = g_1h[hs + 1:hc + 1]
            sl_f = hr_f[hs + 1:hc + 1]
            n_frz = int(np.sum(sl_f))
            n_fin = int(np.sum(np.isfinite(sl_g)))
            live_m = np.isfinite(sl_g) & (~sl_f)
            n_live = int(np.sum(live_m))
            all_flat = (n_fin >= 6) and (float(np.nanmax(sl_g)) == float(np.nanmin(sl_g)))
            if bool(hr_f[hc]) or (n_frz >= 6) or all_flat:
                frz[si, b] = True
                continue
            if n_live >= 6:
                val_12h[si, b] = float(np.mean(sl_g[live_m]))
    return {"val": val_12h, "frz": frz}


def _descending_subsets(venues, min_v, req_coin):
    vlist = list(venues)
    n = len(vlist)
    out = []
    for k in range(n, int(min_v) - 1, -1):
        stack = [(0, [])]
        subs_k = []
        while stack:
            idx, cur = stack.pop()
            if len(cur) == k:
                if (not req_coin) or any(v in COIN_VENUES for v in cur):
                    subs_k.append(tuple(cur))
                continue
            if (n - idx) < (k - len(cur)):
                continue
            stack.append((idx + 1, cur))
            stack.append((idx + 1, cur + [vlist[idx]]))
        out.extend(subs_k)
    return out


def _select_locked_quorum(venues, min_v, req_coin, do_ext, frz_ext, r_ok_ext, hack_ext, w_off, h, allow_m, is_hb):
    ext_len = len(r_ok_ext)
    cand_subs = _descending_subsets(venues, min_v, req_coin)
    if not cand_subs:
        return None, False, False

    fin_v = {}
    frz_v = {}
    hd_v = {}
    long_out = {}
    rec_tail = {}
    tail_len = min(ext_len, w_off + 3)

    for v in venues:
        is_bybit = is_hb and (v == 2)
        fv = np.isfinite(do_ext[0, v]) & np.isfinite(do_ext[1, v]) & (~frz_ext[0, v]) & (~frz_ext[1, v])
        zv = frz_ext[0, v] | frz_ext[1, v]
        if is_bybit:
            fv = fv & (~hack_ext)
            zv = zv & (~hack_ext)
        hv = (fv | zv) & r_ok_ext
        fin_v[v] = fv
        frz_v[v] = zv
        hd_v[v] = hv
        lo = (is_bybit and bool(hack_ext[-1])) or ((ext_len >= 4) and bool(np.all(~hv[-4:])))
        long_out[v] = lo
        had_gap = _has_consec_true(~hv[-tail_len:], 4) or (is_bybit and bool(np.any(hack_ext[-tail_len:])))
        rec_tail[v] = had_gap and (not lo) and bool(hv[-1])

    active_sub = None
    for sub in cand_subs:
        if any(long_out[v] for v in sub):
            continue
        joint_c = r_ok_ext.copy()
        joint_hd = r_ok_ext.copy()
        for v in sub:
            joint_c = joint_c & fin_v[v]
            joint_hd = joint_hd & hd_v[v]
        if int(np.sum(joint_c[w_off:-1])) < MIN_W90:
            continue
        reach_c = _ema_reach(joint_c, h, allow_m)
        if int(np.sum(reach_c[w_off:-1])) < MIN_W90:
            continue
        if any(rec_tail[v] for v in sub):
            any_f_sub = any(bool(frz_v[v][-1]) for v in sub)
            if not any_f_sub:
                if not bool(reach_c[-1]):
                    continue
            else:
                reach_hd = _ema_reach(joint_hd, h, allow_m)
                if not bool(reach_hd[-1]):
                    continue
        active_sub = sub
        break

    if active_sub is not None:
        if any(bool(frz_v[v][-1]) for v in active_sub):
            return active_sub, True, True
        joint_c = r_ok_ext.copy()
        for v in active_sub:
            joint_c = joint_c & fin_v[v]
        reach_c = _ema_reach(joint_c, h, allow_m)
        if (
            bool(joint_c[-1])
            and bool(reach_c[-1])
            and (int(np.sum(joint_c[w_off:])) >= MIN_W90)
            and (int(np.sum(reach_c[w_off:])) >= MIN_W90)
        ):
            return active_sub, True, False
        return active_sub, False, False

    for sub in cand_subs:
        joint_hd = r_ok_ext.copy()
        for v in sub:
            joint_hd = joint_hd & hd_v[v]
        if (
            (int(np.sum(joint_hd[w_off:])) >= MIN_W90)
            and bool(joint_hd[-1])
            and any(bool(frz_v[v][-1]) for v in sub)
        ):
            return None, True, True

    return None, False, False


def _venue_weights(active_sub, pool):
    wts = {}
    if pool in ("core4_50_50", "core5_50_50"):
        lin_vs = [v for v in active_sub if v in LIN_VENUES]
        coin_vs = [v for v in active_sub if v in COIN_VENUES]
        if lin_vs and coin_vs:
            for v in lin_vs:
                wts[v] = 0.5 / float(len(lin_vs))
            for v in coin_vs:
                wts[v] = 0.5 / float(len(coin_vs))
            return wts
    eq_w = 1.0 / float(len(active_sub))
    for v in active_sub:
        wts[v] = eq_w
    return wts


def _eval_signal_detail(eval_b, cfg, g12, oi_data, m5_oi_data, m5_glob_data):
    src = cfg["src"]
    mode = cfg["mode"]
    h = cfg["h"]
    klen = 6 * h
    sgn = float(cfg["sgn"])
    px_flat_any = g12["px_flat_any"]

    if src == "kl_w180":
        if eval_b < (W180_BLKS - 1):
            return np.nan, False, False, np.nan
        if bool(px_flat_any[eval_b]):
            return np.nan, True, True, np.nan
        w0 = eval_b - W180_BLKS + 1
        ext0 = max(0, w0 - klen)
        w_off = w0 - ext0
        sp_ext = g12["r_sp_12h"][ext0:eval_b + 1]
        rv_ext = g12["rv_sp_24h"][ext0:eval_b + 1]
        frz_p = px_flat_any[ext0:eval_b + 1]
        allow180 = g12["blk_close_ms"][ext0:eval_b + 1] >= (W180_MEAN_MS + g12["shift_ms"])
        cm = np.isfinite(sp_ext) & np.isfinite(rv_ext) & (np.where(np.isfinite(rv_ext), rv_ext, 0.0) > 1e-6) & (~frz_p)
        w_cm = cm[w_off:] & allow180[w_off:]
        if (not bool(cm[-1])) or (int(np.sum(w_cm)) < MIN_W180):
            return np.nan, False, False, np.nan
        sp_w = sp_ext[w_off:][w_cm]
        rv_w = rv_ext[w_off:][w_cm]
        sc_sp = 1.4826 * float(np.median(np.abs(sp_w)))
        med_rv = float(np.median(rv_w))
        sc_rv = 1.4826 * float(np.median(np.abs(rv_w - med_rv)))
        if (not math.isfinite(sc_sp)) or (sc_sp <= 1e-7) or (not math.isfinite(sc_rv)) or (sc_rv <= 1e-7):
            return np.nan, True, True, np.nan
        phi_sp = np.where(cm, np.tanh(sp_ext / sc_sp), np.nan)
        g_vol = np.where(cm, np.maximum(0.0, np.tanh((rv_ext - med_rv) / sc_rv)), np.nan)
        d_ext = np.where(cm, phi_sp * g_vol, np.nan)
        m_ext = _ema_series(d_ext, cm, h, ALLOW_MISS)
        mv = m_ext[w_off:]
        vm = np.isfinite(mv) & allow180[w_off:]
        if (not np.isfinite(m_ext[-1])) or (int(np.sum(vm)) < MIN_W180):
            return np.nan, False, False, np.nan
        vals = mv[vm]
        rms_m = math.sqrt(float(np.mean(vals * vals)))
        if (not math.isfinite(rms_m)) or (rms_m <= 1e-12):
            return 0.0, True, False, float(m_ext[-1])
        return sgn * float(m_ext[-1]) / rms_m, True, False, float(m_ext[-1])

    if eval_b < (W90_BLKS - 1):
        return np.nan, False, False, np.nan
    w0 = eval_b - W90_BLKS + 1
    ext0 = max(0, w0 - klen)
    w_off = w0 - ext0

    if src == "kl_ret":
        if bool(px_flat_any[eval_b]):
            return np.nan, True, True, np.nan
        sp_ext = g12["r_sp_12h"][ext0:eval_b + 1]
        frz_p = px_flat_any[ext0:eval_b + 1]
        cm = np.isfinite(sp_ext) & (~frz_p)
        w_cm = cm[w_off:]
        if (not bool(cm[-1])) or (int(np.sum(w_cm)) < MIN_W90):
            return np.nan, False, False, np.nan
        sc_sp = 1.4826 * float(np.median(np.abs(sp_ext[w_off:][w_cm])))
        if (not math.isfinite(sc_sp)) or (sc_sp <= 1e-7):
            return np.nan, True, True, np.nan
        d_ext = np.where(cm, np.tanh(sp_ext / sc_sp), np.nan)
        m_ext = _ema_series(d_ext, cm, h, ALLOW_MISS)
        mv = m_ext[w_off:]
        vm = np.isfinite(mv)
        if (not np.isfinite(m_ext[-1])) or (int(np.sum(vm)) < MIN_W90):
            return np.nan, False, False, np.nan
        vals = mv[vm]
        if float(np.std(vals, ddof=1)) <= 1e-7:
            return np.nan, True, True, np.nan
        rms_m = math.sqrt(float(np.mean(vals * vals)))
        if (not math.isfinite(rms_m)) or (rms_m <= 1e-12):
            return np.nan, True, True, np.nan
        return sgn * float(m_ext[-1]) / rms_m, True, False, float(m_ext[-1])

    if src == "m5_glob":
        g_ext = m5_glob_data["val"][:, ext0:eval_b + 1]
        frz_g = m5_glob_data["frz"][:, ext0:eval_b + 1]
        frz_p = px_flat_any[ext0:eval_b + 1]
        if bool(frz_p[-1]) or bool(frz_g[0, -1]) or bool(frz_g[1, -1]):
            return np.nan, True, True, np.nan
        cm = np.isfinite(g_ext[0]) & np.isfinite(g_ext[1]) & (~frz_g[0]) & (~frz_g[1]) & (~frz_p)
        w_cm = cm[w_off:]
        if (not bool(cm[-1])) or (int(np.sum(w_cm)) < MIN_W90):
            return np.nan, False, False, np.nan
        u_g = np.full((2, len(cm)), np.nan, dtype=np.float64)
        for si in (0, 1):
            gw = g_ext[si, w_off:][w_cm]
            med_g = float(np.median(gw))
            sc_g = 1.4826 * float(np.median(np.abs(gw - med_g)))
            if (not math.isfinite(sc_g)) or (sc_g <= 1e-7):
                return np.nan, True, True, np.nan
            u_g[si] = np.where(cm, np.tanh((g_ext[si] - med_g) / sc_g), np.nan)
        d_ext = np.where(cm, -(u_g[1] - u_g[0]), np.nan)
        m_ext = _ema_series(d_ext, cm, h, ALLOW_MISS)
        mv = m_ext[w_off:]
        vm = np.isfinite(mv)
        if (not np.isfinite(m_ext[-1])) or (int(np.sum(vm)) < MIN_W90):
            return np.nan, False, False, np.nan
        vals = mv[vm]
        if float(np.std(vals, ddof=1)) <= 1e-7:
            return np.nan, True, True, np.nan
        rms_m = math.sqrt(float(np.mean(vals * vals)))
        if (not math.isfinite(rms_m)) or (rms_m <= 1e-12):
            return np.nan, True, True, np.nan
        return sgn * float(m_ext[-1]) / rms_m, True, False, float(m_ext[-1])

    r_ext = g12["r_12h"][:, ext0:eval_b + 1]
    frz_p = px_flat_any[ext0:eval_b + 1]
    if bool(frz_p[-1]):
        return np.nan, True, True, np.nan
    r_ok_ext = np.isfinite(r_ext[0]) & np.isfinite(r_ext[1]) & (~frz_p)

    is_hb = (src == "hb_oi")
    if is_hb:
        do_all = oi_data["do_snap"] if cfg["snap_oi"] else oi_data["do_raw"]
        do_ext = do_all[:, :, ext0:eval_b + 1]
        frz_ext = oi_data["frz"][:, :, ext0:eval_b + 1]
        hack_ext = g12["bybit_hack"][ext0:eval_b + 1]
    else:
        do_ext = m5_oi_data["do"][:, :, ext0:eval_b + 1]
        frz_ext = m5_oi_data["frz"][:, :, ext0:eval_b + 1]
        hack_ext = np.zeros(len(r_ok_ext), dtype=bool)

    active_sub, sig_ok, is_frz = _select_locked_quorum(
        cfg["venues"], cfg["min_v"], cfg["req_coin"],
        do_ext, frz_ext, r_ok_ext, hack_ext, w_off, h, ALLOW_MISS, is_hb
    )
    if is_frz:
        return np.nan, True, True, np.nan
    if (not sig_ok) or (active_sub is None):
        return np.nan, False, False, np.nan

    cm_ext = r_ok_ext.copy()
    for v in active_sub:
        cm_ext = cm_ext & np.isfinite(do_ext[0, v]) & np.isfinite(do_ext[1, v]) & (~frz_ext[0, v]) & (~frz_ext[1, v])
        if is_hb and (v == 2):
            cm_ext = cm_ext & (~hack_ext)
    w_cm = cm_ext[w_off:]
    if (not bool(cm_ext[-1])) or (int(np.sum(w_cm)) < MIN_W90):
        return np.nan, False, False, np.nan

    wts = _venue_weights(active_sub, cfg["pool"])
    ext_len = len(cm_ext)
    phi_r = np.full((2, ext_len), np.nan, dtype=np.float64)
    u_oi = np.zeros((2, ext_len), dtype=np.float64)

    for si in (0, 1):
        rw = r_ext[si, w_off:][w_cm]
        sc_r = 1.4826 * float(np.median(np.abs(rw)))
        if (not math.isfinite(sc_r)) or (sc_r <= 1e-7):
            return np.nan, True, True, np.nan
        phi_r[si] = np.where(cm_ext, np.tanh(r_ext[si] / sc_r), np.nan)
        for v in active_sub:
            dw = do_ext[si, v, w_off:][w_cm]
            if cfg["oi_med"]:
                loc_v = float(np.median(dw))
                sc_v = 1.4826 * float(np.median(np.abs(dw - loc_v)))
            else:
                loc_v = 0.0
                sc_v = 1.4826 * float(np.median(np.abs(dw)))
            if (not math.isfinite(sc_v)) or (sc_v <= 1e-7):
                return np.nan, True, True, np.nan
            u_v = np.where(cm_ext, np.tanh((do_ext[si, v] - loc_v) / sc_v), 0.0)
            u_oi[si] = u_oi[si] + wts[v] * u_v

    u_oi = np.where(cm_ext[None, :], u_oi, np.nan)
    g_open = np.where(cm_ext[None, :], np.maximum(0.0, u_oi), np.nan)
    g_close = np.where(cm_ext[None, :], np.maximum(0.0, -u_oi), np.nan)

    is_rect = True
    if mode == "raw_open":
        d_ext = np.where(cm_ext, phi_r[1] * g_open[1] - phi_r[0] * g_open[0], np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
    elif mode == "raw_close":
        d_ext = np.where(cm_ext, phi_r[1] * g_close[1] - phi_r[0] * g_close[0], np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
    elif mode == "four_quad":
        d_ext = np.where(cm_ext, phi_r[1] * u_oi[1] - phi_r[0] * u_oi[0], np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
        is_rect = False
    elif mode == "abs_churn":
        d_ext = np.where(cm_ext, phi_r[1] * np.abs(u_oi[1]) - phi_r[0] * np.abs(u_oi[0]), np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
        is_rect = False
    elif mode == "term2_macro_doi":
        d_ext = np.where(cm_ext, 0.5 * (phi_r[1] + phi_r[0]) * (g_open[1] - g_open[0]), np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
    elif mode == "term1_oi_sp":
        d_ext = np.where(cm_ext, 0.5 * (g_open[1] + g_open[0]) * (phi_r[1] - phi_r[0]), np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
    elif mode == "stein_open":
        q_st = np.full((2, ext_len), np.nan, dtype=np.float64)
        for si in (0, 1):
            pr_w = phi_r[si, w_off:][w_cm]
            gw = g_open[si, w_off:][w_cm]
            mg = float(np.mean(gw))
            if mg < 0.005:
                ds = 0.0
            else:
                mr = float(np.mean(pr_w))
                cov_rg = float(np.mean((pr_w - mr) * (gw - mg)))
                ds = max(-0.50, min(0.50, cov_rg / mg))
            q_st[si] = np.where(cm_ext, (phi_r[si] - ds) * g_open[si], np.nan)
        d_ext = np.where(cm_ext, q_st[1] - q_st[0], np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
    elif mode == "unsigned_oi_pro":
        d_ext = np.where(cm_ext, u_oi[1] - u_oi[0], np.nan)
        m_ext = _ema_series(d_ext, cm_ext, h, ALLOW_MISS)
        is_rect = False
    else:
        mr0 = _ema_series(phi_r[0], cm_ext, h, ALLOW_MISS)
        mr1 = _ema_series(phi_r[1], cm_ext, h, ALLOW_MISS)
        mo0 = _ema_series(u_oi[0], cm_ext, h, ALLOW_MISS)
        mo1 = _ema_series(u_oi[1], cm_ext, h, ALLOW_MISS)
        ok_pe = np.isfinite(mr0) & np.isfinite(mr1) & np.isfinite(mo0) & np.isfinite(mo1)
        m_ext = np.where(ok_pe, mr1 * np.maximum(0.0, mo1) - mr0 * np.maximum(0.0, mo0), np.nan)
        d_ext = None

    if cfg["sp_orth"] and (d_ext is not None):
        r_sp_ext = g12["r_sp_12h"][ext0:eval_b + 1]
        cm_sp = cm_ext & np.isfinite(r_sp_ext)
        w_cm_sp = cm_sp[w_off:]
        if (not bool(cm_sp[-1])) or (int(np.sum(w_cm_sp)) < MIN_W90):
            return np.nan, False, False, np.nan
        sc_sp = 1.4826 * float(np.median(np.abs(r_sp_ext[w_off:][w_cm_sp])))
        if (not math.isfinite(sc_sp)) or (sc_sp <= 1e-7):
            return np.nan, True, True, np.nan
        phi_sp = np.where(cm_sp, np.tanh(r_sp_ext / sc_sp), np.nan)
        m_y = _ema_series(d_ext, cm_sp, h, ALLOW_MISS)
        m_x = _ema_series(phi_sp, cm_sp, h, ALLOW_MISS)
        vm = np.isfinite(m_y[w_off:]) & np.isfinite(m_x[w_off:])
        if (not np.isfinite(m_y[-1])) or (not np.isfinite(m_x[-1])) or (int(np.sum(vm)) < MIN_W90):
            return np.nan, False, False, np.nan
        y_j = m_y[w_off:][vm]
        x_j = m_x[w_off:][vm]
        sy = math.sqrt(float(np.mean(y_j * y_j)))
        sx = math.sqrt(float(np.mean(x_j * x_j)))
        if (not math.isfinite(sy)) or (sy <= 1e-12):
            return 0.0, True, False, float(m_y[-1])
        if (not math.isfinite(sx)) or (sx <= 1e-12):
            return np.nan, True, True, np.nan
        y_n = y_j / sy
        x_n = x_j / sx
        b1 = max(-2.0, min(2.0, float(np.dot(y_n, x_n)) / float(len(y_n))))
        res_j = sy * (y_n - b1 * x_n)
        res_cur = float(m_y[-1]) - b1 * (sy / sx) * float(m_x[-1])
        rms_res = math.sqrt(float(np.mean(res_j * res_j)))
        if (not math.isfinite(rms_res)) or (rms_res <= 1e-12):
            return 0.0, True, False, res_cur
        return sgn * res_cur / rms_res, True, False, res_cur

    mv = m_ext[w_off:]
    vm = np.isfinite(mv)
    if (not np.isfinite(m_ext[-1])) or (int(np.sum(vm)) < MIN_W90):
        return np.nan, False, False, np.nan
    vals = mv[vm]
    if cfg["center_d"]:
        med_m = float(np.median(vals))
        adj_vals = vals - med_m
        cur_m = float(m_ext[-1]) - med_m
    else:
        adj_vals = vals
        cur_m = float(m_ext[-1])

    if (not is_rect) and (float(np.std(adj_vals, ddof=1)) <= 1e-7):
        return np.nan, True, True, np.nan
    rms_m = math.sqrt(float(np.mean(adj_vals * adj_vals)))
    if (not math.isfinite(rms_m)) or (rms_m <= 1e-12):
        if is_rect:
            return 0.0, True, False, float(m_ext[-1])
        return np.nan, True, True, np.nan
    return sgn * cur_m / rms_m, True, False, float(m_ext[-1])


def _eval_signal(eval_b, cfg, g12, oi_data, m5_oi_data, m5_glob_data):
    z_eff, sig_ok, is_frz, _ = _eval_signal_detail(eval_b, cfg, g12, oi_data, m5_oi_data, m5_glob_data)
    return z_eff, sig_ok, is_frz


def target_weights(ctx, params=None):
    close_df = ctx.close
    if (close_df is None) or (len(close_df) == 0):
        empty_idx = close_df.index if close_df is not None else ctx.index
        return pd.DataFrame(0.0, index=empty_idx, columns=list(SYMBOLS), dtype=np.float64)

    profiles = _build_profiles()
    prof = "p01"
    if isinstance(params, dict) and ("profile" in params):
        prof = str(params["profile"])
    cfg = profiles[prof]

    g1h = _build_1h_grid(close_df)
    g12 = _build_12h_grid(g1h, cfg["shift_h"])

    oi_data = None
    m5_oi_data = None
    m5_glob_data = None
    if cfg["src"] == "hb_oi":
        oi_data = _ingest_hb_oi_12h(ctx, g1h, g12, cfg["venues"])
    elif cfg["src"] == "m5_oi":
        m5_oi_data = _ingest_m5_oi_12h(ctx, g1h, g12)
    elif cfg["src"] == "m5_glob":
        m5_glob_data = _ingest_m5_glob_12h(ctx, g1h, g12)

    n_hr = g1h["n_hr"]
    n_blk = g12["n_blk"]
    blk_close_hpos = g12["blk_close_hpos"]
    blk_close_ms = g12["blk_close_ms"]
    active_ms = BASE_ACTIVE_MS + g12["shift_ms"]
    hat_beta = g1h["hat_beta"]
    rv_120h = g1h["rv_120h"]
    rv_480h = g1h["rv_480h"]

    w_dense = np.zeros((2, n_hr), dtype=np.float64)
    dir_state = 0
    outage_cnt = 0
    cur_w_btc = 0.0
    cur_w_eth = 0.0
    th_in = float(cfg["th_in"])
    th_out = float(cfg["th_out"])
    dk = int(cfg["dir_keep"])
    delay = int(cfg["delay"])

    for b in range(n_blk):
        hc = int(blk_close_hpos[b])
        next_hc = int(blk_close_hpos[b + 1]) if (b + 1 < n_blk) else n_hr
        if int(blk_close_ms[b]) < active_ms:
            continue
        eval_b = b - delay
        if eval_b < 0:
            continue

        z_eff, sig_ok, is_frz = _eval_signal(eval_b, cfg, g12, oi_data, m5_oi_data, m5_glob_data)
        if is_frz:
            dir_state = 0
            outage_cnt = 0
            cur_w_btc = 0.0
            cur_w_eth = 0.0
        elif (not sig_ok) or (not math.isfinite(z_eff)):
            outage_cnt += 1
            if outage_cnt > 4:
                dir_state = 0
                cur_w_btc = 0.0
                cur_w_eth = 0.0
        else:
            outage_cnt = 0
            if dir_state == 0:
                if z_eff >= th_in:
                    dir_state = 1
                elif z_eff <= -th_in:
                    dir_state = -1
            elif dir_state == 1:
                if z_eff <= -th_in:
                    dir_state = -1
                elif z_eff <= th_out:
                    dir_state = 0
            else:
                if z_eff >= th_in:
                    dir_state = 1
                elif z_eff >= -th_out:
                    dir_state = 0

            if dir_state == 0:
                cur_w_btc = 0.0
                cur_w_eth = 0.0
            else:
                beta_now = hat_beta[hc]
                rv120 = rv_120h[hc]
                rv480 = rv_480h[hc]
                if (not np.isfinite(beta_now)) or (not np.isfinite(rv120)) or (not np.isfinite(rv480)):
                    dir_state = 0
                    cur_w_btc = 0.0
                    cur_w_eth = 0.0
                else:
                    sigma_pair = max(float(rv120), float(rv480), VOL_FLOOR)
                    g_gross = min(MAX_GROSS, max(0.0, TARGET_VOL / sigma_pair))
                    w_eth = float(dir_state) * g_gross / (1.0 + float(beta_now))
                    w_btc = -float(beta_now) * w_eth
                    gross = abs(w_eth) + abs(w_btc)
                    if gross > 1.0:
                        sc = 1.0 / gross
                        w_eth *= sc
                        w_btc *= sc
                    if (dk != 0) and (dir_state != dk):
                        w_eth = 0.0
                        w_btc = 0.0
                    cur_w_btc = w_btc
                    cur_w_eth = w_eth

        w_dense[0, hc:next_hc] = cur_w_btc
        w_dense[1, hc:next_hc] = cur_w_eth

    exec_open_ms = g1h["exec_open_ms"]
    t0 = g1h["t0"]
    out_arr = np.zeros((len(exec_open_ms), 2), dtype=np.float64)
    diff = exec_open_ms - t0
    aligned = (diff >= 0) & ((diff % BAR_MS) == 0)
    hpos = (diff[aligned] // BAR_MS).astype(np.int64)
    out_arr[aligned, 0] = w_dense[0, hpos]
    out_arr[aligned, 1] = w_dense[1, hpos]
    return pd.DataFrame(out_arr, index=close_df.index, columns=list(SYMBOLS), dtype=np.float64)
