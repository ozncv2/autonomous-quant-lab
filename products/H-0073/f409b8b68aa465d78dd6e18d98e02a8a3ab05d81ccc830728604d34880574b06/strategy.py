import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_bid_ask_delta@binance_perp_stable",
    "hb_bid_ask_delta@binance_perp_coin",
    "hb_bid_ask_delta@bybit_perp_coin",
    "metrics_5m",
]

VENUES = ("binance_perp_stable", "binance_perp_coin", "bybit_perp_coin")
BAR_MS = 3_600_000
DAY_MS = 86_400_000
CHUNK_ROWS = 2_000_000

BASE_RAW_MS = 1_703_203_200_000
BASE_MEAN_MS = 1_704_499_200_000
W180_MEAN_MS = 1_699_747_200_000
BASE_ACTIVE_MS = 1_716_163_200_000
BYB_HACK_START_MS = 1_740_096_000_000
BYB_HACK_END_MS = 1_740_355_200_000

W_CAL = 90
MIN_VAL_90 = 45
W_180 = 180
MIN_VAL_180 = 90
MIN_PRINTS_DAY = 240
MIN_PAIRS_DAY = 120


def _cfg_for(profile):
    base = dict(
        src="hb_scr_cent",
        band="depth_2",
        venues=(0, 1, 2),
        min_v=1,
        strict_all=False,
        req_lin=False,
        req_coin=False,
        pool_mode="pool",
        h_ema=3,
        delay_d=0,
        shift_h=4,
        ret_orth=True,
        orth_mode="lin",
        use_med_s1=False,
        sgn=1.0,
        leg_mode="both",
    )
    overrides = {
        "p01": {},
        "p02": dict(h_ema=2),
        "p03": dict(h_ema=5),
        "p04": dict(delay_d=1),
        "p05": dict(src="kl_mu", venues=(0,), ret_orth=False, sgn=1.0),
        "p06": dict(src="kl_mu", venues=(0,), ret_orth=False, sgn=-1.0),
        "p07": dict(src="kl_r_rv", venues=(0,), ret_orth=False, sgn=1.0),
        "p08": dict(src="kl_w180", venues=(0,), ret_orth=False, sgn=1.0),
        "p09": dict(src="m5_tk", venues=(0,), ret_orth=False, sgn=1.0),
        "p10": dict(src="m5_gl", venues=(0,), ret_orth=False, use_med_s1=True, sgn=1.0),
        "p11": dict(ret_orth=False),
        "p12": dict(src="hb_scr_uncent", use_med_s1=True),
        "p13": dict(src="hb_slow_churn"),
        "p14": dict(orth_mode="cubic"),
        "p15": dict(orth_mode="lvl_vol"),
        "p16": dict(src="hb_scr_wmean"),
        "p17": dict(src="hb_pers_d", use_med_s1=True),
        "p18": dict(band="depth_1"),
        "p19": dict(band="depth_5"),
        "p20": dict(band="depth_full"),
        "p21": dict(shift_h=0),
        "p22": dict(min_v=3, strict_all=True),
        "p23": dict(pool_mode="diff", min_v=2, req_lin=True, req_coin=True),
        "p24": dict(venues=(0,), min_v=1),
        "p25": dict(venues=(1,), min_v=1),
        "p26": dict(venues=(2,), min_v=1),
        "p27": dict(venues=(1, 2), min_v=1),
        "p28": dict(sgn=-1.0),
        "p29": dict(leg_mode="long"),
        "p30": dict(leg_mode="short"),
    }
    if profile not in overrides:
        raise ValueError(f"Unknown profile: {profile}")
    cfg = dict(base)
    cfg.update(overrides[profile])
    return cfg


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx):
        if pd.isna(idx).any():
            raise ValueError("Integer timestamp index contains NA")
        return np.asarray(idx, dtype=np.int64).copy()
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError("Datetime timestamp index contains NaT")
    ms = (dt - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)
    return np.asarray(ms, dtype=np.int64).copy()


def _series_to_ms(ser):
    n = len(ser)
    if n == 0:
        return np.empty(0, dtype=np.int64), np.empty(0, dtype=bool)
    if pd.api.types.is_integer_dtype(ser.dtype):
        na = pd.isna(ser).to_numpy(dtype=bool, copy=True)
        raw = pd.to_numeric(ser, errors="coerce").fillna(-1).to_numpy(dtype=np.int64, copy=True)
        ok = (~na) & (raw > 0)
        return np.where(ok, raw, -1).astype(np.int64), ok
    if pd.api.types.is_float_dtype(ser.dtype):
        vals = ser.to_numpy(dtype=np.float64, copy=True)
        ok = np.isfinite(vals) & (vals > 0.0)
        out = np.where(ok, np.rint(np.where(ok, vals, 0.0)), -1.0).astype(np.int64)
        ok = ok & (out > 0)
        return np.where(ok, out, -1).astype(np.int64), ok
    dt = pd.to_datetime(ser, utc=True, errors="coerce")
    ok = (~dt.isna()).to_numpy(dtype=bool, copy=True)
    ms_ser = (dt - pd.Timestamp("1970-01-01", tz="UTC")) // pd.Timedelta(milliseconds=1)
    ms_arr = ms_ser.fillna(-1).to_numpy(dtype=np.int64, copy=True)
    ok = ok & (ms_arr > 0)
    return np.where(ok, ms_arr, -1).astype(np.int64), ok


def _cat_codes_lut(col, mapping):
    if isinstance(col.dtype, pd.CategoricalDtype):
        cats = col.cat.categories
        lut = np.full(len(cats) + 1, -1, dtype=np.int16)
        for i in range(len(cats)):
            s = str(cats[i]).strip()
            if s in mapping:
                lut[i + 1] = mapping[s]
        codes = col.cat.codes.to_numpy(copy=False)
        return codes, lut
    codes, uniques = pd.factorize(col, sort=False)
    lut = np.full(len(uniques) + 1, -1, dtype=np.int16)
    for i in range(len(uniques)):
        u = uniques[i]
        if pd.notna(u):
            s = str(u).strip()
            if s in mapping:
                lut[i + 1] = mapping[s]
    return np.asarray(codes), lut


def _map_codes(codes, lut, st, en):
    c = codes[st:en].astype(np.int64)
    return lut[np.where(c >= 0, c + 1, 0)]


def _ts_source(col):
    if col.dtype == np.int64:
        return col.to_numpy(copy=False), None
    return None, col


def _ts_take(arr, ser, idx):
    if arr is not None:
        a = arr[idx].astype(np.int64)
        ok = a > 0
        return np.where(ok, a, -1).astype(np.int64), ok
    return _series_to_ms(ser.iloc[idx])


def _val_source(col):
    if col.dtype == np.float64:
        return col.to_numpy(copy=False), None
    return None, col


def _val_take(arr, ser, idx):
    if arr is not None:
        v = arr[idx].astype(np.float64)
        nn = ~np.isnan(v)
        return v, nn
    raw = ser.iloc[idx]
    nn = pd.notna(raw).to_numpy(dtype=bool, copy=True)
    v = pd.to_numeric(raw, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    return np.asarray(v, dtype=np.float64).copy(), nn


def _winsor_sd(arr):
    if arr.size < 2:
        return 0.0
    lo, hi = np.quantile(arr, [0.05, 0.95])
    c = np.clip(arr, lo, hi)
    return float(np.std(c, ddof=1))


def _winsor_mad_scale(arr, ctr_val, floor_val):
    if arr.size < 2:
        return floor_val
    mad = 1.4826 * float(np.median(np.abs(arr - ctr_val)))
    sd_w = 0.5 * _winsor_sd(arr)
    return max(mad, sd_w, floor_val)


def _ema_clip_free(x, valid_mask, h_ema):
    n = x.size
    klen = 3 * h_ema + 1
    w = np.power(2.0, -np.arange(klen, dtype=np.float64) / float(h_ema))
    w_tot = float(np.sum(w))
    m = valid_mask & np.isfinite(x)
    xv = np.where(m, x, 0.0)
    mv = m.astype(np.float64)
    num = np.convolve(xv, w, mode="full")[:n]
    den = np.convolve(mv, w, mode="full")[:n]
    ok = m & (den >= 0.50 * w_tot)
    out = np.where(ok, num / np.where(ok, den, 1.0), np.nan)
    return out, ok


def _ema_reach(mask_ext, h_ema, mean_mask_ext):
    n = mask_ext.size
    klen = 3 * h_ema + 1
    w = np.power(2.0, -np.arange(klen, dtype=np.float64) / float(h_ema))
    w_tot = float(np.sum(w))
    mv = mask_ext.astype(np.float64)
    den = np.convolve(mv, w, mode="full")[:n]
    return mask_ext & mean_mask_ext & (den >= 0.50 * w_tot)


def _roll_ann_vol(cs_c, cs_s, cs_q, idx_h, win, min_c):
    lo = np.maximum(0, idx_h - win + 1)
    cnt = cs_c[idx_h + 1] - cs_c[lo]
    s1 = cs_s[idx_h + 1] - cs_s[lo]
    s2 = cs_q[idx_h + 1] - cs_q[lo]
    ok = cnt >= min_c
    cnt_f = np.where(ok, cnt.astype(np.float64), 2.0)
    var = np.maximum(0.0, (s2 - (s1 * s1) / cnt_f) / np.maximum(cnt_f - 1.0, 1.0))
    return np.where(ok, np.sqrt(var * 8760.0), np.nan)


def _build_dense_1h(close_df, bar_open_ms, bar_close_ms, shift_ms):
    n_bars = len(bar_open_ms)
    h0 = int(bar_close_ms[0])
    h_last = int(bar_close_ms[-1])
    n_h = (h_last - h0) // BAR_MS + 1
    bar_to_h = ((bar_close_ms - h0) // BAR_MS).astype(np.int64)

    day_cids = (bar_close_ms - shift_ms - 1) // DAY_MS + 1
    cid0 = int(day_cids[0])
    cid_last = int(day_cids[-1])
    n_d = cid_last - cid0 + 1
    d_close_ms = (np.arange(cid0, cid_last + 1, dtype=np.int64)) * DAY_MS + shift_ms
    d_start_ms = d_close_ms - DAY_MS

    bar_is_d_close = ((bar_close_ms - shift_ms) % DAY_MS == 0)
    d_has_close = np.zeros(n_d, dtype=bool)
    d_close_hpos = np.full(n_d, -1, dtype=np.int64)
    d_close_bar = np.full(n_d, -1, dtype=np.int64)
    for bi in np.flatnonzero(bar_is_d_close):
        di = int(day_cids[bi] - cid0)
        d_has_close[di] = True
        d_close_hpos[di] = int(bar_to_h[bi])
        d_close_bar[di] = int(bi)

    px_1h = {}
    sig_eff_1h = {}
    pflat_24h = {}
    r_1d = {}
    rv_24h = {}
    rv_frz = {}
    r_over_rv = {}

    for sym in SYMBOLS:
        if sym in close_df.columns:
            raw_p = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64, copy=True)
        else:
            raw_p = np.full(n_bars, np.nan, dtype=np.float64)
        p_grid = np.full(n_h, np.nan, dtype=np.float64)
        ok_p = np.isfinite(raw_p) & (raw_p > 0.0)
        p_grid[bar_to_h[ok_p]] = raw_p[ok_p]
        px_1h[sym] = p_grid

        r1 = np.full(n_h, np.nan, dtype=np.float64)
        ok_r1 = np.isfinite(p_grid[1:]) & np.isfinite(p_grid[:-1])
        lr1 = np.where(ok_r1, np.log(np.where(ok_r1, p_grid[1:] / np.where(ok_r1, p_grid[:-1], 1.0), 1.0)), np.nan)
        r1[1:] = np.where(ok_r1 & (np.abs(np.where(ok_r1, lr1, 0.0)) <= 1.0), lr1, np.nan)

        rf = np.isfinite(r1)
        r0 = np.where(rf, r1, 0.0)
        cs_c = np.concatenate(([0], np.cumsum(rf.astype(np.int64))))
        cs_s = np.concatenate(([0.0], np.cumsum(r0)))
        cs_q = np.concatenate(([0.0], np.cumsum(r0 * r0)))
        idx_h = np.arange(n_h, dtype=np.int64)

        s48 = _roll_ann_vol(cs_c, cs_s, cs_q, idx_h, 48, 24)
        s480 = _roll_ann_vol(cs_c, cs_s, cs_q, idx_h, 480, 240)
        sig_eff_1h[sym] = np.where(np.isfinite(s48) & np.isfinite(s480), np.maximum(s48, s480), np.nan)

        pf = np.zeros(n_h, dtype=bool)
        for hi in range(n_h):
            sl = p_grid[max(0, hi - 23):hi + 1]
            fin = sl[np.isfinite(sl)]
            if hi >= 23 and fin.size < 2:
                pf[hi] = True
            elif fin.size >= 2:
                med_p = float(np.median(fin))
                if med_p <= 1e-30 or float(np.ptp(fin)) <= 1e-12 * med_p:
                    pf[hi] = True
        pflat_24h[sym] = pf

        rd = np.full(n_d, np.nan, dtype=np.float64)
        rvd = np.full(n_d, np.nan, dtype=np.float64)
        rvf = np.zeros(n_d, dtype=bool)
        rrv = np.full(n_d, np.nan, dtype=np.float64)
        for di in range(n_d):
            if not d_has_close[di]:
                continue
            hc = int(d_close_hpos[di])
            if di > 0 and d_has_close[di - 1]:
                hp = int(d_close_hpos[di - 1])
                if np.isfinite(p_grid[hc]) and np.isfinite(p_grid[hp]):
                    val_r = float(np.log(p_grid[hc] / p_grid[hp]))
                    if abs(val_r) <= 1.0:
                        rd[di] = val_r
            sl_r = r1[max(0, hc - 23):hc + 1]
            fin_r = sl_r[np.isfinite(sl_r)]
            if fin_r.size >= 12:
                msq = float(np.mean(fin_r * fin_r))
                if msq <= 1e-24:
                    rvf[di] = True
                else:
                    rv_raw = np.sqrt(msq)
                    rvd[di] = 0.5 * np.log(msq)
                    if np.isfinite(rd[di]):
                        rrv[di] = rd[di] / rv_raw
        r_1d[sym] = rd
        rv_24h[sym] = rvd
        rv_frz[sym] = rvf
        r_over_rv[sym] = rrv

    return dict(
        h0=h0, n_h=n_h, bar_to_h=bar_to_h, cid0=cid0, n_d=n_d,
        d_close_ms=d_close_ms, d_start_ms=d_start_ms, d_has_close=d_has_close,
        d_close_hpos=d_close_hpos, d_close_bar=d_close_bar, bar_is_d_close=bar_is_d_close,
        px_1h=px_1h, sig_eff_1h=sig_eff_1h, pflat_24h=pflat_24h,
        r_1d=r_1d, rv_24h=rv_24h, rv_frz=rv_frz, r_over_rv=r_over_rv,
    )


def _ingest_hb_delta(ctx, grid, bar_close_ms, cfg, raw_start_ms):
    n_d = grid["n_d"]
    cid0 = grid["cid0"]
    d_has_close = grid["d_has_close"]
    d_close_ms = grid["d_close_ms"]
    d_start_ms = grid["d_start_ms"]
    shift_ms = cfg["shift_h"] * BAR_MS
    max_close_ms = int(bar_close_ms[-1])

    l_out = {s: np.full((3, n_d), np.nan, dtype=np.float64) for s in SYMBOLS}
    wm_out = {s: np.full((3, n_d), np.nan, dtype=np.float64) for s in SYMBOLS}
    ch_out = {s: np.full((3, n_d), np.nan, dtype=np.float64) for s in SYMBOLS}
    pers_out = {s: np.full((3, n_d), np.nan, dtype=np.float64) for s in SYMBOLS}
    frz_out = {s: np.zeros((3, n_d), dtype=bool) for s in SYMBOLS}
    corrupt_d = np.zeros((2, 3, n_d), dtype=bool)

    df = ctx.hyblock("hb_bid_ask_delta")
    if df is None or len(df) == 0:
        return l_out, wm_out, ch_out, pers_out, frz_out

    sym_map = {SYMBOLS[0]: 0, SYMBOLS[1]: 1}
    ex_map = {VENUES[v]: v for v in cfg["venues"]}
    var_map = {cfg["band"]: 1}
    buckets = [[([], [], [], []) for _ in range(3)] for _ in range(2)]

    n_rows = len(df)
    v_codes, v_lut = _cat_codes_lut(df["variant"], var_map)
    s_codes, s_lut = _cat_codes_lut(df["symbol"], sym_map)
    e_codes, e_lut = _cat_codes_lut(df["exchange"], ex_map)
    av_arr, av_ser = _ts_source(df["available_ts"])
    ts_arr, ts_ser = _ts_source(df["ts"])
    vl_arr, vl_ser = _val_source(df["bid_ask_delta"])
    n_bc = len(bar_close_ms)

    for st in range(0, n_rows, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_rows)
        vc = _map_codes(v_codes, v_lut, st, en)
        m0 = vc == 1
        if not np.any(m0):
            continue
        sc = _map_codes(s_codes, s_lut, st, en)
        ec = _map_codes(e_codes, e_lut, st, en)
        m1 = m0 & (sc >= 0) & (ec >= 0)
        if not np.any(m1):
            continue
        rel_k = np.flatnonzero(m1)
        idx_k = rel_k + st
        sc_k = sc[rel_k]
        ec_k = ec[rel_k]
        del vc, sc, ec, m0, m1

        av_k, av_ok = _ts_take(av_arr, av_ser, idx_k)
        ts_k, ts_ok = _ts_take(ts_arr, ts_ser, idx_k)
        t_ok = av_ok & ts_ok & (av_k <= max_close_ms) & (av_k >= ts_k)
        if not np.any(t_ok):
            continue
        idx_t = idx_k[t_ok]
        sc_t = sc_k[t_ok]
        ec_t = ec_k[t_ok]
        av_t = av_k[t_ok]
        ts_t = ts_k[t_ok]

        pos = np.searchsorted(bar_close_ms, av_t, side="left")
        pos = np.minimum(pos, n_bc - 1)
        b_cl = bar_close_ms[pos]
        d_bar = ((b_cl - shift_ms - 1) // DAY_MS + 1) - cid0
        d_av = ((av_t - shift_ms - 1) // DAY_MS + 1) - cid0
        in_d = (d_bar == d_av) & (d_bar >= 0) & (d_bar < n_d)
        if not np.any(in_d):
            continue
        d_clip = np.clip(d_bar, 0, n_d - 1)
        ok_day = in_d & d_has_close[d_clip] & (d_close_ms[d_clip] >= raw_start_ms)
        if not np.any(ok_day):
            continue
        idx_d = idx_t[ok_day]
        sc_d = sc_t[ok_day]
        ec_d = ec_t[ok_day]
        di_d = d_bar[ok_day].astype(np.int32)
        av_d = av_t[ok_day]
        ts_d = ts_t[ok_day]

        vals, non_null = _val_take(vl_arr, vl_ser, idx_d)
        bad = non_null & ((~np.isfinite(vals)) | (np.abs(np.where(np.isfinite(vals), vals, 0.0)) > 1e18))
        if np.any(bad):
            corrupt_d[sc_d[bad], ec_d[bad], di_d[bad]] = True
        vals = np.where(bad, np.nan, vals)

        for si in (0, 1):
            ms = sc_d == si
            if not np.any(ms):
                continue
            for vi in cfg["venues"]:
                mv = ms & (ec_d == vi)
                if np.any(mv):
                    bkt = buckets[si][vi]
                    bkt[0].append(di_d[mv])
                    bkt[1].append(av_d[mv])
                    bkt[2].append(ts_d[mv])
                    bkt[3].append(vals[mv])
    del df, v_codes, s_codes, e_codes, av_arr, av_ser, ts_arr, ts_ser, vl_arr, vl_ser

    for si in (0, 1):
        sym = SYMBOLS[si]
        for vi in cfg["venues"]:
            bkt = buckets[si][vi]
            if not bkt[0]:
                continue
            di_a = np.concatenate(bkt[0])
            av_a = np.concatenate(bkt[1])
            ts_a = np.concatenate(bkt[2])
            vl_a = np.concatenate(bkt[3])
            buckets[si][vi] = ([], [], [], [])
            del bkt

            if di_a.size > 1:
                is_sorted = bool(np.all(
                    (di_a[:-1] < di_a[1:])
                    | ((di_a[:-1] == di_a[1:]) & (av_a[:-1] < av_a[1:]))
                    | ((di_a[:-1] == di_a[1:]) & (av_a[:-1] == av_a[1:]) & (ts_a[:-1] <= ts_a[1:]))
                ))
                if not is_sorted:
                    ord_i = np.lexsort((ts_a, av_a, di_a))
                    di_a = di_a[ord_i]
                    av_a = av_a[ord_i]
                    vl_a = vl_a[ord_i]
                    del ord_i
                keep = np.ones(di_a.size, dtype=bool)
                keep[:-1] = (di_a[:-1] != di_a[1:]) | (av_a[:-1] != av_a[1:])
                di_a = di_a[keep]
                av_a = av_a[keep]
                vl_a = vl_a[keep]
            del ts_a

            fin = np.isfinite(vl_a)
            di_a = di_a[fin]
            av_a = av_a[fin]
            vl_a = vl_a[fin]
            if di_a.size == 0:
                continue

            uniq_d, starts = np.unique(di_a, return_index=True)
            ends = np.append(starts[1:], di_a.size)

            l_day = np.full(n_d, np.nan, dtype=np.float64)
            wm_day = np.full(n_d, np.nan, dtype=np.float64)
            ch_day = np.full(n_d, np.nan, dtype=np.float64)
            ps_day = np.full(n_d, np.nan, dtype=np.float64)
            fz_day = np.zeros(n_d, dtype=bool)

            for k_u in range(uniq_d.size):
                d = int(uniq_d[k_u])
                if corrupt_d[si, vi, d]:
                    continue
                if vi == 2 and (d_start_ms[d] < BYB_HACK_END_MS) and (d_close_ms[d] > BYB_HACK_START_MS):
                    continue
                sl = vl_a[starts[k_u]:ends[k_u]]
                av_sl = av_a[starts[k_u]:ends[k_u]]
                if sl.size < MIN_PRINTS_DAY:
                    continue

                abs_sl = np.abs(sl)
                max_abs = float(np.max(abs_sl))
                med_abs = float(np.median(abs_sl))
                if max_abs <= 1e-30 or med_abs <= 1e-30:
                    fz_day[d] = True
                    continue
                tol_c = 1e-12 * max_abs
                if float(np.mean(abs_sl > tol_c)) < 0.50 or float(np.ptp(sl)) <= tol_c:
                    fz_day[d] = True
                    continue

                dt_ms = av_sl[1:] - av_sl[:-1]
                m_pair = (dt_ms >= 60_000) & (dt_ms <= 300_000) & ((dt_ms % 60_000) == 0)
                if int(np.sum(m_pair)) < MIN_PAIRS_DAY:
                    continue
                dt_min = (dt_ms[m_pair].astype(np.float64)) / 60_000.0
                adx_1m = np.abs(sl[1:][m_pair] - sl[:-1][m_pair]) / np.sqrt(dt_min)
                if float(np.mean(adx_1m > tol_c)) < 0.10:
                    fz_day[d] = True
                    continue

                eq_c = np.abs(sl[1:] - sl[:-1]) <= tol_c
                if np.any(eq_c):
                    pad = np.concatenate(([False], eq_c, [False]))
                    chg = np.flatnonzero(pad[1:] != pad[:-1])
                    if chg.size >= 2 and int(np.max(chg[1::2] - chg[0::2])) >= 59:
                        fz_day[d] = True
                        continue

                q98 = float(np.quantile(adx_1m, 0.98))
                ch1 = float(np.sqrt(np.mean(np.minimum(adx_1m, q98) ** 2)))
                if (not np.isfinite(ch1)) or ch1 <= tol_c:
                    fz_day[d] = True
                    continue

                q005, q995 = np.quantile(sl, [0.005, 0.995])
                w_sl = np.clip(sl, q005, q995)
                wm_net = float(np.mean(w_sl))
                rms_w = float(np.sqrt(np.mean(w_sl * w_sl)))
                if (not np.isfinite(rms_w)) or rms_w <= tol_c:
                    fz_day[d] = True
                    continue

                l_day[d] = float(np.median(sl))
                wm_day[d] = wm_net
                ch_day[d] = ch1
                ps_day[d] = wm_net / rms_w

            fz_scan = fz_day.copy()
            for d in range(n_d):
                if not np.isfinite(l_day[d]):
                    continue
                lo = max(0, d - 3)
                sl_l = l_day[lo:d + 1]
                sl_c = ch_day[lo:d + 1]
                m_f = np.isfinite(sl_l) & np.isfinite(sl_c)
                if int(np.sum(m_f)) >= 3:
                    fin_l = sl_l[m_f]
                    fin_c = sl_c[m_f]
                    ref_l = float(np.max(np.abs(fin_l)))
                    ref_c = float(np.max(np.abs(fin_c)))
                    if ref_l <= 1e-30 or float(np.ptp(fin_l)) <= 1e-12 * ref_l or ref_c <= 1e-30 or float(np.ptp(fin_c)) <= 1e-12 * ref_c:
                        fz_scan[d] = True

            l_out[sym][vi] = np.where(fz_scan, np.nan, l_day)
            wm_out[sym][vi] = np.where(fz_scan, np.nan, wm_day)
            ch_out[sym][vi] = np.where(fz_scan, np.nan, ch_day)
            pers_out[sym][vi] = np.where(fz_scan, np.nan, ps_day)
            frz_out[sym][vi] = fz_scan
            del di_a, av_a, vl_a

    return l_out, wm_out, ch_out, pers_out, frz_out


def _ingest_m5_daily(ctx, close_df, grid, mode, raw_start_ms):
    n_h = grid["n_h"]
    n_d = grid["n_d"]
    bar_to_h = grid["bar_to_h"]
    d_has_close = grid["d_has_close"]
    d_close_hpos = grid["d_close_hpos"]
    d_close_ms = grid["d_close_ms"]
    col = "taker_buy_sell_ratio" if mode == "m5_tk" else "global_account_ls_ratio"
    m_df = ctx.metric(col)

    out_day = {s: np.full(n_d, np.nan, dtype=np.float64) for s in SYMBOLS}
    out_hr = {s: np.full((n_d, 24), np.nan, dtype=np.float64) for s in SYMBOLS}
    frz_day = {s: np.zeros(n_d, dtype=bool) for s in SYMBOLS}
    if m_df is None or len(m_df) == 0:
        return out_day, out_hr, frz_day

    aligned = m_df.reindex(close_df.index)
    for sym in SYMBOLS:
        if sym not in aligned.columns:
            continue
        ser = aligned[sym]
        non_null = pd.notna(ser).to_numpy(dtype=bool, copy=True)
        vals = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64, copy=True, na_value=np.nan)
        fin_v = np.isfinite(vals)
        hard_bad = non_null & ((~fin_v) | (np.where(fin_v, vals, 0.0) < 0.0))
        soft_bad = non_null & (~hard_bad) & ((vals < 1e-3) | (vals > 1000.0))
        clean_v = np.where(non_null & (~hard_bad) & (~soft_bad), vals, np.nan)

        v_grid = np.full(n_h, np.nan, dtype=np.float64)
        hb_grid = np.zeros(n_h, dtype=bool)
        sb_grid = np.zeros(n_h, dtype=bool)
        v_grid[bar_to_h] = clean_v
        hb_grid[bar_to_h] = hard_bad
        sb_grid[bar_to_h] = soft_bad

        hr_frz = np.zeros(n_h, dtype=bool)
        for hi in range(n_h):
            if not np.isfinite(v_grid[hi]):
                continue
            sl = v_grid[max(0, hi - 47):hi + 1]
            fin = sl[np.isfinite(sl)]
            if fin.size >= 12:
                ma = float(np.median(np.abs(fin)))
                if ma <= 1e-30 or float(np.ptp(fin)) <= 1e-12 * ma or np.unique(np.round(fin, 12)).size < 3:
                    hr_frz[hi] = True
        live_grid = np.where(hr_frz, np.nan, v_grid)

        for d in range(n_d):
            if not d_has_close[d] or d_close_ms[d] < raw_start_ms:
                continue
            hc = int(d_close_hpos[d])
            lo = hc - 23
            if lo < 0:
                continue
            if np.any(hb_grid[lo:hc + 1]) or int(np.sum(sb_grid[lo:hc + 1])) > 2:
                continue
            sl_raw = v_grid[lo:hc + 1]
            sl_fz = hr_frz[lo:hc + 1]
            sl_lv = live_grid[lo:hc + 1]
            n_val = int(np.sum(np.isfinite(sl_raw)))
            n_fz = int(np.sum(sl_fz))
            n_lv = int(np.sum(np.isfinite(sl_lv)))
            if n_val >= 12 and (n_fz >= 6 or n_lv < 12):
                frz_day[sym][d] = True
                continue
            if n_lv < 12:
                continue
            if mode == "m5_tk":
                fin_lv = np.isfinite(sl_lv)
                x_hr = np.where(fin_lv, np.log(np.where(fin_lv, sl_lv, 1.0)), np.nan)
                out_hr[sym][d] = x_hr
                out_day[sym][d] = float(np.sum(np.where(fin_lv, x_hr, 0.0)) / float(n_lv))
            else:
                fin_lv = np.isfinite(sl_lv)
                g_lv = -100.0 * sl_lv[fin_lv] / (1.0 + sl_lv[fin_lv])
                out_day[sym][d] = float(np.median(g_lv))

    return out_day, out_hr, frz_day


def _venue_weights(sub, pool_mode):
    has_lin = 0 in sub
    coins = [v for v in sub if v in (1, 2)]
    w = {}
    if pool_mode == "diff":
        w[0] = 0.50
        for c in coins:
            w[c] = -0.50 / float(len(coins))
        return w
    if has_lin and coins:
        w[0] = 0.50
        for c in coins:
            w[c] = 0.50 / float(len(coins))
    else:
        for v in sub:
            w[v] = 1.0 / float(len(sub))
    return w


def _select_locked_quorum(
    eval_d, venues_allowed, min_v, strict_all, req_lin, req_coin,
    vals_3, ch_3, frz_3, r_ok_ext, d_close_ms, d_start_ms, mean_start_ms, h_ema
):
    klen = 3 * h_ema + 1
    w0 = eval_d - (W_CAL - 1)
    we0 = w0 - (klen - 1)
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return None
    mean_m_ext = d_close_ms[we0:eval_d + 1] >= mean_start_ms
    n_ext = eval_d - we0 + 1
    off = w0 - we0

    clean_v = {}
    for v in venues_allowed:
        mv = np.isfinite(vals_3[v, we0:eval_d + 1]) & (~frz_3[v, we0:eval_d + 1])
        if ch_3 is not None:
            ch_sl = ch_3[v, we0:eval_d + 1]
            mv = mv & np.isfinite(ch_sl) & (np.where(np.isfinite(ch_sl), ch_sl, 0.0) > 0.0)
        clean_v[v] = mv

    avail_v = []
    recovering = {}
    for v in venues_allowed:
        if v == 2 and (d_start_ms[eval_d] < BYB_HACK_END_MS) and (d_close_ms[eval_d] > BYB_HACK_START_MS):
            continue
        sl_c = clean_v[v][-3:] if n_ext >= 3 else clean_v[v]
        sl_f = frz_3[v, max(0, eval_d - 2):eval_d + 1]
        if sl_c.size == 3 and sl_f.size == 3 and np.all((~sl_c) & (~sl_f)):
            continue
        avail_v.append(v)
        rec = False
        tail_len = min(klen - 1, eval_d)
        if tail_len >= 1:
            t_start = eval_d - tail_len
            t_frz = frz_3[v, t_start:eval_d]
            t_clean = clean_v[v][n_ext - 1 - tail_len:n_ext - 1]
            t_miss = (~t_clean) & (~t_frz)
            if v == 2:
                t_hack = (d_start_ms[t_start:eval_d] < BYB_HACK_END_MS) & (d_close_ms[t_start:eval_d] > BYB_HACK_START_MS)
                if np.any(t_hack):
                    rec = True
            if (not rec) and t_miss.size >= 3:
                pad = np.concatenate(([False], t_miss, [False]))
                chg = np.flatnonzero(pad[1:] != pad[:-1])
                if chg.size >= 2 and int(np.max(chg[1::2] - chg[0::2])) >= 3:
                    rec = True
        recovering[v] = rec

    if strict_all:
        cands = [tuple(venues_allowed)]
    else:
        vlist = list(venues_allowed)
        pref = [(0, 1, 2), (0, 1), (0, 2), (1, 2), (0,), (1,), (2,)]
        cands = [
            c for c in pref
            if len(c) >= min_v
            and all(x in vlist for x in c)
            and ((not req_lin) or (0 in c))
            and ((not req_coin) or any(x in (1, 2) for x in c))
        ]

    for sub in cands:
        if not all(x in avail_v for x in sub):
            continue
        joint_clean = np.ones(n_ext, dtype=bool)
        for v in sub:
            joint_clean &= clean_v[v]
        if r_ok_ext is not None:
            joint_clean &= r_ok_ext
        past_only = joint_clean.copy()
        past_only[-1] = True
        reach_past = _ema_reach(past_only, h_ema, mean_m_ext)
        if int(np.sum(joint_clean[off:-1])) < MIN_VAL_90 or int(np.sum(reach_past[off:-1])) < MIN_VAL_90:
            continue
        if any(recovering[v] for v in sub):
            non_rec_frz = any((not recovering[v]) and bool(frz_3[v, eval_d]) for v in sub)
            if not non_rec_frz:
                reach_cur = _ema_reach(joint_clean, h_ema, mean_m_ext)
                if not bool(reach_cur[-1]):
                    continue
        return sub
    return None


def _eval_signal(eval_d, sym, cfg, grid, hb_pack, m5_pack, mean_start_ms, w180_mean_start_ms):
    h_ema = cfg["h_ema"]
    klen = 3 * h_ema + 1
    w0 = eval_d - (W_CAL - 1)
    we0 = w0 - (klen - 1)
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    d_close_ms = grid["d_close_ms"]
    d_start_ms = grid["d_start_ms"]
    mean_m_ext = d_close_ms[we0:eval_d + 1] >= mean_start_ms
    off = w0 - we0
    src = cfg["src"]

    if src == "kl_w180":
        w180_0 = eval_d - (W_180 - 1)
        we180 = w180_0 - (klen - 1)
        if w180_0 < 0 or we180 < 0:
            return False, False, np.nan
        rv_e = grid["rv_24h"][sym][we180:eval_d + 1]
        rvf_e = grid["rv_frz"][sym][we180:eval_d + 1]
        r_e = grid["r_1d"][sym][we180:eval_d + 1]
        if rvf_e[-1]:
            return True, True, np.nan
        cm = np.isfinite(rv_e) & (~rvf_e) & np.isfinite(r_e)
        off180 = w180_0 - we180
        if not cm[-1] or int(np.sum(cm[off180:])) < MIN_VAL_180:
            return False, False, np.nan
        rv_180 = rv_e[off180:][cm[off180:]]
        r_180 = r_e[off180:][cm[off180:]]
        rv_ref = float(np.max(np.abs(rv_180)))
        r_ref = float(np.max(np.abs(r_180)))
        if rv_ref <= 1e-30 or float(np.std(rv_180, ddof=1)) <= 1e-12 * rv_ref:
            return True, True, np.nan
        if r_ref <= 1e-30 or float(np.std(r_180, ddof=1)) <= 1e-12 * r_ref:
            return True, True, np.nan
        med_rv = float(np.median(rv_180))
        sc_rv = _winsor_mad_scale(rv_180, med_rv, 0.05)
        z_rv = np.clip((rv_e - med_rv) / sc_rv, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
        sc_r = _winsor_mad_scale(r_180, 0.0, 0.002)
        q_e = np.tanh(r_e / (2.0 * sc_r)) * w_rv
        m_e, ok_e = _ema_clip_free(q_e, cm, h_ema)
        ok_m = ok_e & (d_close_ms[we180:eval_d + 1] >= w180_mean_start_ms)
        if not ok_m[-1] or int(np.sum(ok_m[off180:])) < MIN_VAL_180:
            return False, False, np.nan
        m_w = m_e[off180:][ok_m[off180:]]
        rms_m = float(np.sqrt(np.mean(m_w * m_w)))
        z_val = cfg["sgn"] * float(m_e[-1]) / max(rms_m, 0.04 / np.sqrt(h_ema / 3.0))
        return True, False, z_val

    if src in ("kl_mu", "kl_r_rv", "m5_tk", "m5_gl"):
        if src == "kl_mu":
            arr_e = grid["r_1d"][sym][we0:eval_d + 1]
            frz_e = np.zeros(arr_e.shape, dtype=bool)
            flr = 0.002
            flr_z = 0.06
        elif src == "kl_r_rv":
            arr_e = grid["r_over_rv"][sym][we0:eval_d + 1]
            frz_e = grid["rv_frz"][sym][we0:eval_d + 1]
            flr = 0.05
            flr_z = 0.10
        elif src == "m5_tk":
            hr_e = m5_pack[1][sym][we0:eval_d + 1]
            arr_e = m5_pack[0][sym][we0:eval_d + 1]
            frz_e = m5_pack[2][sym][we0:eval_d + 1]
            if frz_e[-1]:
                return True, True, np.nan
            cm = np.isfinite(arr_e) & (~frz_e)
            if not cm[-1] or int(np.sum(cm[off:])) < MIN_VAL_90:
                return False, False, np.nan
            hr_90 = hr_e[off:][cm[off:]]
            hr_fin = hr_90[np.isfinite(hr_90)]
            if hr_fin.size < 100:
                return False, False, np.nan
            hr_ref = float(np.max(np.abs(hr_fin)))
            if hr_ref <= 1e-30 or float(np.std(hr_fin, ddof=1)) <= 1e-12 * hr_ref:
                return True, True, np.nan
            sc_hr = _winsor_mad_scale(hr_fin, 0.0, 0.01)
            fin_hr = np.isfinite(hr_e)
            phi_hr = np.where(fin_hr, np.tanh(np.where(fin_hr, hr_e, 0.0) / (2.0 * sc_hr)), 0.0)
            cnt_hr = np.sum(fin_hr, axis=1)
            sum_hr = np.sum(phi_hr, axis=1)
            p_ext = np.where(cm & (cnt_hr >= 12), sum_hr / np.maximum(cnt_hr, 1), np.nan)
            m_e, ok_e = _ema_clip_free(p_ext, cm & (cnt_hr >= 12), h_ema)
            ok_m = ok_e & mean_m_ext
            if not ok_m[-1] or int(np.sum(ok_m[off:])) < MIN_VAL_90:
                return False, False, np.nan
            m_w = m_e[off:][ok_m[off:]]
            rms_m = float(np.sqrt(np.mean(m_w * m_w)))
            return True, False, cfg["sgn"] * float(m_e[-1]) / max(rms_m, 0.10)
        else:
            arr_e = m5_pack[0][sym][we0:eval_d + 1]
            frz_e = m5_pack[2][sym][we0:eval_d + 1]
            flr = 0.25
            flr_z = 0.15

        if frz_e[-1]:
            return True, True, np.nan
        cm = np.isfinite(arr_e) & (~frz_e)
        if not cm[-1] or int(np.sum(cm[off:])) < MIN_VAL_90:
            return False, False, np.nan
        raw_90 = arr_e[off:][cm[off:]]
        r_ref = float(np.max(np.abs(raw_90)))
        if r_ref <= 1e-30 or float(np.std(raw_90, ddof=1)) <= 1e-12 * r_ref:
            return True, True, np.nan
        med_v = float(np.median(raw_90)) if cfg["use_med_s1"] else 0.0
        sc_v = _winsor_mad_scale(raw_90, med_v, flr)
        phi_e = np.tanh((arr_e - med_v) / (2.0 * sc_v))
        m_e, ok_e = _ema_clip_free(phi_e, cm, h_ema)
        ok_m = ok_e & mean_m_ext
        if not ok_m[-1] or int(np.sum(ok_m[off:])) < MIN_VAL_90:
            return False, False, np.nan
        m_w = m_e[off:][ok_m[off:]]
        rms_m = float(np.sqrt(np.mean(m_w * m_w)))
        return True, False, cfg["sgn"] * float(m_e[-1]) / max(rms_m, flr_z)

    l_3, wm_3, ch_3, pers_3, frz_3 = hb_pack
    if src == "hb_scr_wmean":
        vals_3 = wm_3[sym]
        denom_3 = ch_3[sym]
        flr_s1 = 0.05
    elif src == "hb_pers_d":
        vals_3 = pers_3[sym]
        denom_3 = None
        flr_s1 = 0.01
    else:
        vals_3 = l_3[sym]
        denom_3 = ch_3[sym]
        flr_s1 = 0.05
    frz_m = frz_3[sym]

    r_e = grid["r_1d"][sym][we0:eval_d + 1]
    rv_e = grid["rv_24h"][sym][we0:eval_d + 1]
    rvf_e = grid["rv_frz"][sym][we0:eval_d + 1]
    need_r = cfg["ret_orth"]
    need_rv = cfg["ret_orth"] and (cfg["orth_mode"] == "lvl_vol")
    r_ok_ext = None
    if need_r:
        r_ok_ext = np.isfinite(r_e)
        if need_rv:
            r_ok_ext = r_ok_ext & np.isfinite(rv_e) & (~rvf_e)

    active_sub = _select_locked_quorum(
        eval_d, cfg["venues"], cfg["min_v"], cfg["strict_all"], cfg["req_lin"], cfg["req_coin"],
        vals_3, denom_3, frz_m, r_ok_ext, d_close_ms, d_start_ms, mean_start_ms, h_ema
    )
    if active_sub is None:
        if any(bool(frz_m[v, eval_d]) for v in cfg["venues"]):
            return True, True, np.nan
        return False, False, np.nan

    if any(bool(frz_m[v, eval_d]) for v in active_sub):
        return True, True, np.nan
    if need_rv and bool(rvf_e[-1]):
        return True, True, np.nan

    cm_ext = np.ones(eval_d - we0 + 1, dtype=bool)
    for v in active_sub:
        cm_ext &= np.isfinite(vals_3[v, we0:eval_d + 1]) & (~frz_m[v, we0:eval_d + 1])
        if denom_3 is not None:
            dn = denom_3[v, we0:eval_d + 1]
            cm_ext &= np.isfinite(dn) & (np.where(np.isfinite(dn), dn, 0.0) > 0.0)
    if r_ok_ext is not None:
        cm_ext &= r_ok_ext

    cm_r = cm_ext[off:]
    if (not cm_ext[-1]) or int(np.sum(cm_r)) < MIN_VAL_90:
        return False, False, np.nan

    m_x_ext = None
    m_rv_ext = None
    if need_r:
        r_90 = r_e[off:][cm_r]
        r_ref = float(np.max(np.abs(r_90)))
        if r_ref <= 1e-30 or float(np.std(r_90, ddof=1)) <= 1e-12 * r_ref:
            return True, True, np.nan
        sc_r = _winsor_mad_scale(r_90, 0.0, 0.002)
        u_r_ext = np.tanh(r_e / (2.0 * sc_r))
        m_x_ext, ok_x = _ema_clip_free(u_r_ext, cm_ext, h_ema)
        ok_m = ok_x & mean_m_ext
        if need_rv:
            rv_90 = rv_e[off:][cm_r]
            rv_ref = float(np.max(np.abs(rv_90)))
            if rv_ref <= 1e-30 or float(np.std(rv_90, ddof=1)) <= 1e-12 * rv_ref:
                return True, True, np.nan
            med_rv = float(np.median(rv_90))
            sc_rv = _winsor_mad_scale(rv_90, med_rv, 0.05)
            z_rv_ext = np.clip((rv_e - med_rv) / sc_rv, -3.0, 3.0)
            m_rv_ext, ok_rv = _ema_clip_free(z_rv_ext, cm_ext, h_ema)
            ok_m = ok_m & ok_rv
    else:
        ok_m = _ema_reach(cm_ext, h_ema, mean_m_ext)

    cm_m = ok_m[off:]
    if (not ok_m[-1]) or int(np.sum(cm_m)) < MIN_VAL_90:
        return False, False, np.nan

    x1_n = None
    x2_n = None
    if need_r:
        mx_w = m_x_ext[off:][cm_m]
        ux_d = mx_w - float(np.mean(mx_w))
        sx = float(np.sqrt(np.mean(ux_d * ux_d)))
        if sx <= 1e-9:
            return True, True, np.nan
        x1_n = ux_d / sx
        if cfg["orth_mode"] in ("cubic", "lvl_vol"):
            if cfg["orth_mode"] == "cubic":
                x2_raw = ux_d * np.abs(ux_d)
            else:
                x2_raw = m_rv_ext[off:][cm_m]
            x2_c = x2_raw - float(np.mean(x2_raw))
            x2_o = x2_c - float(np.mean(x2_c * x1_n)) * x1_n
            s2 = float(np.sqrt(np.mean(x2_o * x2_o)))
            if s2 > 1e-9:
                x2_n = x2_o / s2

    w_v = _venue_weights(active_sub, cfg["pool_mode"])
    n_cm_m = int(np.sum(cm_m))
    mu_z = np.zeros(n_cm_m, dtype=np.float64)

    for v in active_sub:
        v_ext = vals_3[v, we0:eval_d + 1]
        v_90 = v_ext[off:][cm_r]
        v_ref = float(np.max(np.abs(v_90)))
        if v_ref <= 1e-30 or float(np.std(v_90, ddof=1)) <= 1e-12 * v_ref:
            return True, True, np.nan

        if src in ("hb_scr_cent", "hb_scr_wmean"):
            ch_ext = denom_3[v, we0:eval_d + 1]
            med_v = float(np.median(v_90))
            feat_ext = np.where(cm_ext, (v_ext - med_v) / np.where(cm_ext, ch_ext, 1.0), np.nan)
            ctr_s1 = 0.0
        elif src == "hb_slow_churn":
            ch_ext = denom_3[v, we0:eval_d + 1]
            med_v = float(np.median(v_90))
            med_ch = float(np.median(ch_ext[off:][cm_r]))
            if med_ch <= 1e-30:
                return True, True, np.nan
            feat_ext = np.where(cm_ext, (v_ext - med_v) / med_ch, np.nan)
            ctr_s1 = 0.0
        elif src == "hb_scr_uncent":
            ch_ext = denom_3[v, we0:eval_d + 1]
            feat_ext = np.where(cm_ext, v_ext / np.where(cm_ext, ch_ext, 1.0), np.nan)
            ctr_s1 = float(np.median(feat_ext[off:][cm_r]))
        else:
            feat_ext = v_ext
            ctr_s1 = float(np.median(v_90))

        feat_90 = feat_ext[off:][cm_r]
        f_ref = float(np.max(np.abs(feat_90)))
        if f_ref <= 1e-30 or float(np.std(feat_90, ddof=1)) <= 1e-12 * f_ref:
            return True, True, np.nan
        sc_v = _winsor_mad_scale(feat_90, ctr_s1, flr_s1)
        phi_e = np.tanh((feat_ext - ctr_s1) / (2.0 * sc_v))
        m_y_ext, _unused = _ema_clip_free(phi_e, cm_ext, h_ema)
        my_w = m_y_ext[off:][cm_m]

        if need_r:
            uy_d = my_w - float(np.mean(my_w))
            sy = float(np.sqrt(np.mean(uy_d * uy_d)))
            if sy <= 1e-9:
                return True, True, np.nan
            uy_n = uy_d / sy
            b1 = float(np.clip(np.mean(uy_n * x1_n), -2.0, 2.0))
            res_n = uy_n - b1 * x1_n
            if x2_n is not None:
                b2 = float(np.clip(np.mean(uy_n * x2_n), -2.0, 2.0))
                res_n = res_n - b2 * x2_n
            e_cm = sy * res_n
            sc_e = max(_winsor_mad_scale(e_cm, 0.0, 1e-9), 0.25 * sy)
        else:
            e_cm = my_w
            sy = float(np.sqrt(np.mean(e_cm * e_cm)))
            if sy <= 1e-9:
                return True, True, np.nan
            sc_e = max(_winsor_mad_scale(e_cm, 0.0, 1e-9), 0.25 * sy)

        z_v = 3.0 * np.tanh(e_cm / (3.0 * sc_e))
        mu_z += w_v[v] * z_v

    rms_mu = float(np.sqrt(np.mean(mu_z * mu_z)))
    z_eff = cfg["sgn"] * float(mu_z[-1]) / max(rms_mu, 0.15)
    return True, False, z_eff


def target_weights(ctx, params=None):
    profile = "p01"
    if params is not None and params.get("profile") is not None:
        profile = str(params["profile"])
    cfg = _cfg_for(profile)

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        idx_e = close_df.index if close_df is not None else pd.Index([], dtype=np.int64)
        return pd.DataFrame(index=idx_e, columns=SYMBOLS, dtype=np.float64)

    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    shift_ms = cfg["shift_h"] * BAR_MS
    raw_start_ms = BASE_RAW_MS + shift_ms
    mean_start_ms = BASE_MEAN_MS + shift_ms
    w180_mean_start_ms = W180_MEAN_MS + shift_ms
    active_start_ms = BASE_ACTIVE_MS + shift_ms
    max_hold_ms = (3 + cfg["delay_d"]) * DAY_MS

    grid = _build_dense_1h(close_df, bar_open_ms, bar_close_ms, shift_ms)
    hb_pack = None
    m5_pack = None
    if cfg["src"].startswith("hb_"):
        hb_pack = _ingest_hb_delta(ctx, grid, bar_close_ms, cfg, raw_start_ms)
    elif cfg["src"] in ("m5_tk", "m5_gl"):
        m5_pack = _ingest_m5_daily(ctx, close_df, grid, cfg["src"], raw_start_ms)

    n_bars = len(bar_open_ms)
    raw_w = np.zeros((n_bars, 2), dtype=np.float64)
    day_cids = (bar_close_ms - shift_ms - 1) // DAY_MS + 1
    bar_to_h = grid["bar_to_h"]
    bar_is_d_close = grid["bar_is_d_close"]
    cid0 = grid["cid0"]

    for si in range(len(SYMBOLS)):
        sym = SYMBOLS[si]
        p_grid = grid["px_1h"][sym]
        se_grid = grid["sig_eff_1h"][sym]
        pf_grid = grid["pflat_24h"][sym]
        dir_st = 0
        locked_w = 0.0
        locked_sig = np.nan
        last_valid_ts = None

        for bi in range(n_bars):
            ts_now = int(bar_close_ms[bi])
            hi = int(bar_to_h[bi])
            px = p_grid[hi]

            if (not np.isfinite(px)) or px <= 0.0:
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                raw_w[bi, si] = 0.0
                continue

            flushed_outage = False
            if dir_st != 0 and (last_valid_ts is None or (ts_now - last_valid_ts) > max_hold_ms):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                flushed_outage = True

            fresh_act = flushed_outage
            se_now = se_grid[hi]

            if bool(bar_is_d_close[bi]) and ts_now >= active_start_ms and (not flushed_outage):
                di = int(day_cids[bi] - cid0)
                eval_d = di - cfg["delay_d"]

                if pf_grid[hi]:
                    dir_st = 0
                    locked_w = 0.0
                    locked_sig = np.nan
                    last_valid_ts = None
                    fresh_act = True
                else:
                    sig_valid, flat_db, z_eff = _eval_signal(
                        eval_d, sym, cfg, grid, hb_pack, m5_pack, mean_start_ms, w180_mean_start_ms
                    )
                    if sig_valid and flat_db:
                        dir_st = 0
                        locked_w = 0.0
                        locked_sig = np.nan
                        last_valid_ts = None
                        fresh_act = True
                    elif sig_valid:
                        last_valid_ts = ts_now
                        prev_dir = dir_st
                        exited = False
                        cand_dir = 0
                        if np.isfinite(z_eff):
                            if z_eff >= 1.0:
                                cand_dir = 1
                            elif z_eff <= -1.0:
                                cand_dir = -1

                        if prev_dir == 1:
                            if (not np.isfinite(z_eff)) or z_eff <= 0.0 or cand_dir == -1:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                exited = True
                                fresh_act = True
                        elif prev_dir == -1:
                            if (not np.isfinite(z_eff)) or z_eff >= 0.0 or cand_dir == 1:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                exited = True
                                fresh_act = True

                        if dir_st == 0 and cand_dir != 0 and (not (exited and cand_dir == prev_dir)):
                            if np.isfinite(se_now):
                                eff_e = max(float(se_now), 0.15)
                                dir_st = cand_dir
                                locked_w = min(0.175, 0.06 / eff_e)
                                locked_sig = eff_e
                                fresh_act = True

            if dir_st != 0 and (last_valid_ts is None or (ts_now - last_valid_ts) >= max_hold_ms):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                fresh_act = True

            if dir_st != 0 and (not fresh_act) and np.isfinite(se_now):
                eff_now = max(float(se_now), 0.15)
                if eff_now >= 1.50 * locked_sig:
                    locked_w = min(locked_w, min(0.175, 0.06 / eff_now), locked_w * (locked_sig / eff_now))
                    locked_sig = eff_now

            raw_w[bi, si] = float(dir_st) * locked_w

    gross = np.abs(raw_w[:, 0]) + np.abs(raw_w[:, 1])
    scale = np.where(gross > 1.0, 1.0 / np.where(gross > 1.0, gross, 1.0), 1.0)
    out_w = raw_w * scale[:, None]
    if cfg["leg_mode"] == "long":
        out_w = np.where(out_w > 0.0, out_w, 0.0)
    elif cfg["leg_mode"] == "short":
        out_w = np.where(out_w < 0.0, out_w, 0.0)

    return pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
