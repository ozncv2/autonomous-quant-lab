import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
EXTRA_TIMEFRAMES = []
DATASETS = [
    "hb_bid_ask_ratio@deribit_perp_stable",
    "hb_bid_ask_ratio@okx_qtrly",
    "metrics_5m",
]
LEVERAGE = 1.0

BAR_MS = 3600000
BLK_MS = 21600000
DAY_MS = 86400000
BASE_RAW_0_MS = 1700956800000
BASE_MEAN_0_MS = 1702252800000
BASE_ACTIVE_0_MS = 1715731200000
CHUNK_ROWS = 2000000
INST2_VENUES = ("deribit_perp_stable", "okx_qtrly")
W90_BLKS = 360
W90_MIN = 180
W180_BLKS = 720
W180_MIN = 360
VOL_TGT = 0.07
VOL_FLR = 0.15
W_CAP = 0.20


def _profiles():
    base = {
        "mode": "inst_only",
        "h_blk": 12,
        "delay_b": 0,
        "shift_h": 3,
        "band": "depth_2",
        "venues": INST2_VENUES,
        "min_v": 1,
        "pool_mode": "avg",
        "ret_orth": "lin",
        "use_med_tk": False,
        "out_sign": 1.0,
        "th_in": 1.00,
        "exit_th": 0.0,
        "leg": "both",
    }

    def mk(**kw):
        d = dict(base)
        d.update(kw)
        return d

    return {
        "p01": mk(),
        "p02": mk(h_blk=8),
        "p03": mk(h_blk=20),
        "p04": mk(delay_b=1),
        "p05": mk(mode="hf_ux_d"),
        "p06": mk(mode="hf_mu"),
        "p07": mk(mode="hf_w180_rv"),
        "p08": mk(mode="hf_glob"),
        "p09": mk(mode="hf_tk_rep"),
        "p10": mk(mode="hf_tk_rep", use_med_tk=True),
        "p11": mk(ret_orth="none"),
        "p12": mk(ret_orth="cubic"),
        "p13": mk(ret_orth="vol"),
        "p14": mk(ret_orth="neg_only"),
        "p15": mk(th_in=0.75),
        "p16": mk(th_in=1.25),
        "p17": mk(exit_th=-0.50),
        "p18": mk(band="depth_1"),
        "p19": mk(band="depth_5"),
        "p20": mk(band="depth_10"),
        "p21": mk(mode="conj_rep", th_in=0.25),
        "p22": mk(mode="lin_rep", th_in=0.40),
        "p23": mk(venues=("deribit_perp_stable",), min_v=1),
        "p24": mk(venues=("okx_qtrly",), min_v=1),
        "p25": mk(min_v=2),
        "p26": mk(pool_mode="diff", min_v=2),
        "p27": mk(shift_h=0),
        "p28": mk(out_sign=-1.0),
        "p29": mk(leg="long"),
        "p30": mk(leg="short"),
    }


def _epoch():
    return pd.Timestamp("1970-01-01", tz="UTC")


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype):
        if pd.isna(idx).any():
            raise ValueError("Integer index contains NA")
        return np.asarray(idx.to_numpy(dtype=np.int64))
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError("Datetime index contains NaT")
    return np.asarray(((dt - _epoch()) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64))


def _series_to_ms(s):
    n = len(s)
    out = np.full(n, -1, dtype=np.int64)
    if n == 0:
        return out
    if pd.api.types.is_integer_dtype(s.dtype):
        na = s.isna().to_numpy()
        if not na.all():
            out[~na] = s.iloc[np.flatnonzero(~na)].to_numpy(dtype=np.int64)
        return out
    if pd.api.types.is_float_dtype(s.dtype):
        arr = s.to_numpy(dtype=np.float64)
        ok = np.isfinite(arr)
        out[ok] = arr[ok].astype(np.int64)
        return out
    dt = pd.to_datetime(s, utc=True, errors="coerce")
    ok = dt.notna().to_numpy()
    if ok.any():
        out[ok] = ((dt.iloc[np.flatnonzero(ok)] - _epoch()) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)
    return out


def _col_lut(col, allowed_map):
    if isinstance(col.dtype, pd.CategoricalDtype):
        cats = col.cat.categories
        lut = np.full(len(cats), -1, dtype=np.int16)
        for i, cat in enumerate(cats):
            k = str(cat).strip()
            if k in allowed_map:
                lut[i] = allowed_map[k]
        codes = np.asarray(col.cat.codes.to_numpy(copy=False))
        return codes, lut
    codes, uniques = pd.factorize(col, sort=False)
    lut = np.full(len(uniques), -1, dtype=np.int16)
    for i, u in enumerate(uniques):
        if pd.notna(u):
            k = str(u).strip()
            if k in allowed_map:
                lut[i] = allowed_map[k]
    return np.asarray(codes), lut


def _map_codes(codes_sl, lut):
    out = np.full(len(codes_sl), -1, dtype=np.int16)
    if len(lut) == 0 or len(codes_sl) == 0:
        return out
    ok = codes_sl >= 0
    if ok.any():
        out[ok] = lut[codes_sl[ok]]
    return out


def _ms_view(col):
    dt = col.dtype
    if isinstance(dt, np.dtype) and dt.kind in "iu":
        return np.asarray(col.to_numpy(copy=False))
    return None


def _val_view(col):
    dt = col.dtype
    if isinstance(dt, np.dtype) and dt.kind == "f":
        return np.asarray(col.to_numpy(copy=False))
    return None


def _roll_vol_ann(r_1h, win, min_cnt):
    n = len(r_1h)
    fin = np.isfinite(r_1h)
    x = np.where(fin, r_1h, 0.0)
    cs_n = np.concatenate(([0], np.cumsum(fin, dtype=np.int64)))
    cs_x = np.concatenate(([0.0], np.cumsum(x, dtype=np.float64)))
    cs_x2 = np.concatenate(([0.0], np.cumsum(x * x, dtype=np.float64)))
    idx = np.arange(n, dtype=np.int64)
    lo = np.maximum(0, idx - win + 1)
    cnt = cs_n[idx + 1] - cs_n[lo]
    sx = cs_x[idx + 1] - cs_x[lo]
    sx2 = cs_x2[idx + 1] - cs_x2[lo]
    out = np.full(n, np.nan, dtype=np.float64)
    ok = cnt >= min_cnt
    if ok.any():
        c = cnt[ok].astype(np.float64)
        var = np.maximum(0.0, (sx2[ok] - (sx[ok] * sx[ok]) / c) / (c - 1.0))
        out[ok] = np.sqrt(var) * np.sqrt(8760.0)
    return out


def _build_dense_1h(close_df):
    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    h0 = int(bar_close_ms[0])
    h_end = int(bar_close_ms[len(bar_close_ms) - 1])
    n_h = int((h_end - h0) // BAR_MS + 1)
    h_pos = ((bar_close_ms - h0) // BAR_MS).astype(np.int64)
    px_h = np.full((2, n_h), np.nan, dtype=np.float64)
    r_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    sig_eff = np.full((2, n_h), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_h), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_h), dtype=bool)
    for s, sym in enumerate(SYMBOLS):
        if sym not in close_df.columns:
            continue
        raw = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        raw = np.where(np.isfinite(raw) & (raw > 0.0), raw, np.nan)
        px_h[s, h_pos] = raw
        p0 = px_h[s, :-1]
        p1 = px_h[s, 1:]
        ok_r = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.full(n_h - 1, np.nan, dtype=np.float64)
        lr[ok_r] = np.log(p1[ok_r] / p0[ok_r])
        lr = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        r_1h[s, 1:] = lr
        s48 = _roll_vol_ann(r_1h[s], 48, 24)
        s480 = _roll_vol_ann(r_1h[s], 480, 240)
        both = np.isfinite(s48) & np.isfinite(s480)
        sig_eff[s, both] = np.maximum(s48[both], s480[both])
        fin = np.isfinite(r_1h[s])
        r2 = np.where(fin, r_1h[s] * r_1h[s], 0.0)
        cn = np.concatenate(([0], np.cumsum(fin, dtype=np.int64)))
        cr2 = np.concatenate(([0.0], np.cumsum(r2, dtype=np.float64)))
        idx = np.arange(n_h, dtype=np.int64)
        lo = np.maximum(0, idx - 23)
        cnt24 = cn[idx + 1] - cn[lo]
        msq = np.where(cnt24 >= 12, (cr2[idx + 1] - cr2[lo]) / np.maximum(cnt24, 1), np.nan)
        frz = np.isfinite(msq) & (msq <= 1e-24)
        rv_frz[s] = frz
        ok_rv = np.isfinite(msq) & (~frz)
        rv_24h[s, ok_rv] = 0.5 * np.log(msq[ok_rv])
    return bar_open_ms, bar_close_ms, h0, n_h, h_pos, px_h, r_1h, sig_eff, rv_24h, rv_frz


def _build_6h_grid(bar_close_ms, h_pos, px_h, rv_24h, rv_frz, shift_h):
    shift_ms = int(shift_h) * BAR_MS
    raw_start_ms = BASE_RAW_0_MS + shift_ms
    mean_start_ms = BASE_MEAN_0_MS + shift_ms
    active_start_ms = BASE_ACTIVE_0_MS + shift_ms
    cids = (bar_close_ms - shift_ms - 1) // BLK_MS + 1
    c0 = int(cids[0])
    c_end = int(cids[len(cids) - 1])
    n_b = int(c_end - c0 + 1)
    blk_close_ms = (c0 + np.arange(n_b, dtype=np.int64)) * BLK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLK_MS
    blk_has_close = np.zeros(n_b, dtype=bool)
    close_bar_pos = np.full(n_b, -1, dtype=np.int64)
    close_h_pos = np.full(n_b, -1, dtype=np.int64)
    is_boundary = ((bar_close_ms - shift_ms) % BLK_MS) == 0
    b_idx_arr = ((bar_close_ms - shift_ms - 1) // BLK_MS + 1 - c0).astype(np.int64)
    for pos in np.flatnonzero(is_boundary):
        bi = int(b_idx_arr[pos])
        if 0 <= bi < n_b:
            blk_has_close[bi] = True
            close_bar_pos[bi] = int(pos)
            close_h_pos[bi] = int(h_pos[pos])
    px_blk = np.full((2, n_b), np.nan, dtype=np.float64)
    r_6h = np.full((2, n_b), np.nan, dtype=np.float64)
    rv_6h = np.full((2, n_b), np.nan, dtype=np.float64)
    rv_blk_frz = np.zeros((2, n_b), dtype=bool)
    for b in np.flatnonzero(blk_has_close):
        hc = int(close_h_pos[b])
        for s in range(2):
            px_blk[s, b] = px_h[s, hc]
            rv_6h[s, b] = rv_24h[s, hc]
            rv_blk_frz[s, b] = rv_frz[s, hc]
    for s in range(2):
        p0 = px_blk[s, :-1]
        p1 = px_blk[s, 1:]
        ok = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.full(n_b - 1, np.nan, dtype=np.float64)
        lr[ok] = np.log(p1[ok] / p0[ok])
        lr = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        r_6h[s, 1:] = lr
        r_6h[s, blk_close_ms < raw_start_ms] = np.nan
    return (
        shift_ms, raw_start_ms, mean_start_ms, active_start_ms,
        c0, n_b, blk_start_ms, blk_close_ms, blk_has_close,
        close_bar_pos, close_h_pos, px_blk, r_6h, rv_6h, rv_blk_frz,
    )


def _ingest_hb_ratio_6h(ctx, bar_close_ms, blk_close_ms, blk_has_close, c0, shift_ms, raw_start_ms, band_name, venues):
    n_b = len(blk_close_ms)
    n_v = len(venues)
    raw_r = np.full((2, n_v, n_b), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, n_v, n_b), dtype=bool)
    raw_df = ctx.hyblock("hb_bid_ask_ratio")
    if raw_df is None or len(raw_df) == 0:
        return raw_r, blk_frz
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {v: i for i, v in enumerate(venues)}
    band_map = {band_name: 0}
    n_bc = len(bar_close_ms)
    max_close_ms = int(bar_close_ms[n_bc - 1])
    corrupt = np.zeros((2, n_v, n_b), dtype=bool)
    buf_b = [[[] for _ in range(n_v)] for _ in range(2)]
    buf_av = [[[] for _ in range(n_v)] for _ in range(2)]
    buf_ts = [[[] for _ in range(n_v)] for _ in range(2)]
    buf_val = [[[] for _ in range(n_v)] for _ in range(2)]
    sym_codes, sym_lut = _col_lut(raw_df["symbol"], sym_map)
    ex_codes, ex_lut = _col_lut(raw_df["exchange"], ex_map)
    var_codes, var_lut = _col_lut(raw_df["variant"], band_map)
    av_col = raw_df["available_ts"]
    ts_col = raw_df["ts"]
    val_col = raw_df["bid_ask_ratio"]
    av_all = _ms_view(av_col)
    ts_all = _ms_view(ts_col)
    val_all = _val_view(val_col)
    n_tot = len(raw_df)
    for st in range(0, n_tot, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_tot)
        sc = _map_codes(sym_codes[st:en], sym_lut)
        ec = _map_codes(ex_codes[st:en], ex_lut)
        vc = _map_codes(var_codes[st:en], var_lut)
        idx = np.flatnonzero((sc >= 0) & (ec >= 0) & (vc == 0))
        del vc
        if idx.size == 0:
            del sc, ec, idx
            continue
        sc_k = sc[idx]
        ec_k = ec[idx]
        del sc, ec
        if av_all is not None:
            av = np.asarray(av_all[st:en][idx], dtype=np.int64)
        else:
            av = _series_to_ms(av_col.iloc[st:en].iloc[idx])
        if ts_all is not None:
            ts = np.asarray(ts_all[st:en][idx], dtype=np.int64)
        else:
            ts = _series_to_ms(ts_col.iloc[st:en].iloc[idx])
        t_ok = (av > 0) & (ts > 0) & (av >= ts) & (av <= max_close_ms)
        if not t_ok.any():
            del av, ts, t_ok, idx, sc_k, ec_k
            continue
        t_idx = np.flatnonzero(t_ok)
        av_k = av[t_idx]
        ts_k = ts[t_idx]
        sc_k = sc_k[t_idx]
        ec_k = ec_k[t_idx]
        del av, ts, t_ok
        pos = np.searchsorted(bar_close_ms, av_k, side="left")
        in_rng = pos < n_bc
        if not in_rng.any():
            del pos, in_rng, av_k, ts_k
            continue
        r_idx = np.flatnonzero(in_rng)
        pos_r = pos[r_idx]
        av_r = av_k[r_idx]
        b_bar = ((bar_close_ms[pos_r] - shift_ms - 1) // BLK_MS + 1 - c0).astype(np.int64)
        b_av = ((av_r - shift_ms - 1) // BLK_MS + 1 - c0).astype(np.int64)
        same_b = (b_bar == b_av) & (b_bar >= 0) & (b_bar < n_b)
        if not same_b.any():
            del pos, in_rng, b_bar, b_av, same_b
            continue
        sb_idx = np.flatnonzero(same_b)
        b_fin = b_bar[sb_idx]
        keep_b = blk_has_close[b_fin] & (blk_close_ms[b_fin] >= raw_start_ms)
        if not keep_b.any():
            del pos, in_rng, b_bar, b_av, same_b, b_fin, keep_b
            continue
        kb_idx = np.flatnonzero(keep_b)
        sel = r_idx[sb_idx[kb_idx]]
        row_sel = t_idx[sel]
        b_sel = b_fin[kb_idx]
        sc_sel = sc_k[sel]
        ec_sel = ec_k[sel]
        av_sel = av_r[sb_idx[kb_idx]]
        ts_sel = ts_k[sel]
        g_pos = st + idx[row_sel]
        if val_all is not None:
            vals = np.array(val_all[g_pos], dtype=np.float64)
            non_null = ~np.isnan(vals)
        else:
            val_s = val_col.iloc[g_pos]
            non_null = val_s.notna().to_numpy()
            vals = pd.to_numeric(val_s, errors="coerce").to_numpy(dtype=np.float64)
            del val_s
        bad = non_null & ((~np.isfinite(vals)) | (np.abs(vals) > 1.0001))
        if bad.any():
            b_bad = np.flatnonzero(bad)
            corrupt[sc_sel[b_bad], ec_sel[b_bad], b_sel[b_bad]] = True
        for s in range(2):
            for v in range(n_v):
                m = (sc_sel == s) & (ec_sel == v)
                if m.any():
                    buf_b[s][v].append(b_sel[m])
                    buf_av[s][v].append(av_sel[m])
                    buf_ts[s][v].append(ts_sel[m])
                    buf_val[s][v].append(vals[m])
        del pos, in_rng, b_bar, b_av, same_b, b_fin, keep_b, vals, bad, non_null, g_pos
    del raw_df, sym_codes, ex_codes, var_codes, av_all, ts_all, val_all
    for s in range(2):
        for v in range(n_v):
            if not buf_b[s][v]:
                continue
            b_arr = np.concatenate(buf_b[s][v])
            av_arr = np.concatenate(buf_av[s][v])
            ts_arr = np.concatenate(buf_ts[s][v])
            v_arr = np.concatenate(buf_val[s][v])
            buf_b[s][v] = []
            buf_av[s][v] = []
            buf_ts[s][v] = []
            buf_val[s][v] = []
            n = len(b_arr)
            if n > 1:
                is_sorted = bool(np.all(
                    (b_arr[:-1] < b_arr[1:])
                    | ((b_arr[:-1] == b_arr[1:]) & (
                        (av_arr[:-1] < av_arr[1:])
                        | ((av_arr[:-1] == av_arr[1:]) & (ts_arr[:-1] <= ts_arr[1:]))
                    ))
                ))
                if not is_sorted:
                    ord_i = np.lexsort((ts_arr, av_arr, b_arr))
                    b_arr = b_arr[ord_i]
                    av_arr = av_arr[ord_i]
                    v_arr = v_arr[ord_i]
                    del ord_i
                keep_last = np.empty(n, dtype=bool)
                keep_last[n - 1] = True
                keep_last[:-1] = (b_arr[:-1] != b_arr[1:]) | (av_arr[:-1] != av_arr[1:])
                b_arr = b_arr[keep_last]
                v_arr = v_arr[keep_last]
            del av_arr, ts_arr
            if len(b_arr) == 0:
                continue
            u_b, starts, counts = np.unique(b_arr, return_index=True, return_counts=True)
            for bi, st_i, cnt_i in zip(u_b, starts, counts):
                bi = int(bi)
                if corrupt[s, v, bi]:
                    continue
                sl_all = v_arr[st_i: st_i + cnt_i]
                nb = np.isfinite(sl_all)
                n_nb = int(nb.sum())
                if n_nb == 0:
                    continue
                good = nb & (np.abs(sl_all) < (1.0 - 1e-9))
                n_g = int(good.sum())
                n_soft = n_nb - n_g
                if n_g < 30 or n_soft > 0.20 * n_nb:
                    continue
                sl = sl_all[good]
                med_v = float(np.median(sl))
                med_abs = float(np.median(np.abs(sl)))
                rng_sl = float(np.max(sl) - np.min(sl))
                if (rng_sl <= 1e-12 * max(med_abs, 1.0)) or (np.unique(np.round(sl, 9)).size < 3):
                    blk_frz[s, v, bi] = True
                    raw_r[s, v, bi] = np.nan
                else:
                    raw_r[s, v, bi] = med_v
            del b_arr, v_arr
            snap = raw_r[s, v].copy()
            frz_add = np.zeros(n_b, dtype=bool)
            for bi in np.flatnonzero(np.isfinite(snap)):
                bi = int(bi)
                w = snap[max(0, bi - 5): bi + 1]
                wf = w[np.isfinite(w)]
                if len(wf) >= 4:
                    rng_w = float(np.max(wf) - np.min(wf))
                    if rng_w <= 1e-12 * max(float(np.median(np.abs(wf))), 1.0):
                        frz_add[bi] = True
            blk_frz[s, v] |= frz_add
            raw_r[s, v, frz_add] = np.nan
    return raw_r, blk_frz


def _ingest_m5_6h(ctx, close_df, h_pos, n_h, close_h_pos, blk_has_close, blk_close_ms, raw_start_ms, col_name, mode):
    n_b = len(blk_close_ms)
    hr_mat = np.full((2, n_b, 6), np.nan, dtype=np.float64)
    raw_blk = np.full((2, n_b), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, n_b), dtype=bool)
    m5_df = ctx.metric(col_name)
    if m5_df is None or len(m5_df) == 0:
        return hr_mat, raw_blk, blk_frz
    for s, sym in enumerate(SYMBOLS):
        if sym not in m5_df.columns:
            continue
        s_raw = m5_df[sym].reindex(close_df.index)
        non_null = s_raw.notna().to_numpy()
        vals = pd.to_numeric(s_raw, errors="coerce").to_numpy(dtype=np.float64)
        bad = non_null & ((~np.isfinite(vals)) | (vals < 0.0))
        hr_val = np.full(n_h, np.nan, dtype=np.float64)
        hr_bad = np.zeros(n_h, dtype=bool)
        hr_nn = np.zeros(n_h, dtype=bool)
        hr_val[h_pos] = vals
        hr_bad[h_pos] = bad
        hr_nn[h_pos] = non_null
        good_hr = (~hr_bad) & np.isfinite(hr_val) & (hr_val >= 1e-3) & (hr_val <= 1000.0)
        x_hr = np.full(n_h, np.nan, dtype=np.float64)
        if mode == "taker":
            x_hr[good_hr] = np.log(hr_val[good_hr])
        else:
            r_g = hr_val[good_hr]
            x_hr[good_hr] = -100.0 * r_g / (1.0 + r_g)
        x_snap = x_hr.copy()
        hr_frz = np.zeros(n_h, dtype=bool)
        for hi in np.flatnonzero(np.isfinite(x_snap)):
            hi = int(hi)
            sl = x_snap[max(0, hi - 35): hi + 1]
            fin = sl[np.isfinite(sl)]
            if len(fin) >= 12:
                med_a = float(np.median(np.abs(fin)))
                rng_f = float(np.max(fin) - np.min(fin))
                if (np.unique(np.round(fin, 12)).size < 3) or (rng_f <= 1e-12 * max(med_a, 1.0)):
                    hr_frz[hi] = True
        for b in np.flatnonzero(blk_has_close & (blk_close_ms >= raw_start_ms)):
            b = int(b)
            hc = int(close_h_pos[b])
            if hc < 5:
                continue
            if hr_bad[hc - 5: hc + 1].any():
                continue
            sl_nn = int(hr_nn[hc - 5: hc + 1].sum())
            sl_g = good_hr[hc - 5: hc + 1]
            n_g = int(sl_g.sum())
            n_soft = sl_nn - n_g
            if n_g < 3 or n_soft > 1:
                continue
            sl_x = x_hr[hc - 5: hc + 1]
            sl_f = hr_frz[hc - 5: hc + 1]
            fin_x = sl_x[sl_g]
            med_a = float(np.median(np.abs(fin_x)))
            n_frz_g = int((sl_g & sl_f).sum())
            sl_clean = np.where(sl_g & (~sl_f), sl_x, np.nan)
            live_fin = sl_clean[np.isfinite(sl_clean)]
            n_live = int(live_fin.size)
            live_flat = (n_live >= 4) and (
                float(np.max(live_fin) - np.min(live_fin)) <= 1e-12 * max(float(np.median(np.abs(live_fin))), 1.0)
            )
            all_flat = (n_g >= 4) and (
                float(np.max(fin_x) - np.min(fin_x)) <= 1e-12 * max(med_a, 1.0)
            )
            if (n_frz_g >= 3) or all_flat or live_flat or (n_live < 3 and n_frz_g > 0):
                blk_frz[s, b] = True
            elif n_live >= 3:
                hr_mat[s, b, :] = sl_clean
                raw_blk[s, b] = float(np.nanmean(sl_clean))
    return hr_mat, raw_blk, blk_frz


def _ema_weights(h_blk):
    klen = 3 * int(h_blk) + 1
    w = np.power(2.0, -np.arange(klen, dtype=np.float64) / float(h_blk))
    return w, float(w.sum())


def _ema_clip_free(x, h_blk, blk_close_ms_sl, mean_start_ms):
    n = len(x)
    w, w_sum = _ema_weights(h_blk)
    fin = np.isfinite(x)
    num = np.convolve(np.where(fin, x, 0.0), w, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:n]
    ok = fin & (den >= 0.50 * w_sum) & (blk_close_ms_sl >= mean_start_ms)
    return np.where(ok, num / np.maximum(den, 1e-30), np.nan)


def _ema_reach(mask, h_blk, blk_close_ms_sl, mean_start_ms):
    n = len(mask)
    w, w_sum = _ema_weights(h_blk)
    den = np.convolve(mask.astype(np.float64), w, mode="full")[:n]
    return mask & (den >= 0.50 * w_sum) & (blk_close_ms_sl >= mean_start_ms)


def _w_mad_scale(x, floor_v, use_med):
    c = float(np.median(x)) if use_med else 0.0
    d = x - c
    mad = 1.4826 * float(np.median(np.abs(d)))
    q05, q95 = np.quantile(d, [0.05, 0.95])
    dw = np.clip(d, q05, q95)
    sd_w = float(np.std(dw, ddof=1)) if len(dw) >= 2 else 0.0
    return c, max(mad, 0.5 * sd_w, float(floor_v))


def _eval_taker_axis(hr_mat_s, blk_frz_s, blk_close_ms, eval_b, h_blk, mean_start_ms, use_med_tk):
    klen = 3 * h_blk + 1
    w0 = eval_b - W90_BLKS + 1
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    off = w0 - we0
    cm_ms = blk_close_ms[we0: eval_b + 1]
    cnt_ext = np.sum(np.isfinite(hr_mat_s[we0: eval_b + 1]), axis=1)
    fin_ext = cnt_ext >= 3
    frz_ext = blk_frz_s[we0: eval_b + 1]
    hd_ext = fin_ext | frz_ext
    hd_m = _ema_reach(hd_ext, h_blk, cm_ms, mean_start_ms)
    if (not hd_ext[-1]) or (int(hd_ext[off:].sum()) < W90_MIN) or (not hd_m[-1]) or (int(hd_m[off:].sum()) < W90_MIN):
        return False, False, np.nan
    if frz_ext[-1] or (not fin_ext[-1]) or (int(fin_ext[off:].sum()) < W90_MIN):
        return True, True, np.nan
    hr_w90 = hr_mat_s[w0: eval_b + 1]
    vals_90 = hr_w90[np.isfinite(hr_w90)]
    if len(vals_90) < 3 * W90_MIN:
        return True, True, np.nan
    if float(np.std(vals_90, ddof=1)) <= 1e-12 * max(float(np.median(np.abs(vals_90))), 1.0):
        return True, True, np.nan
    med_h, sc_h = _w_mad_scale(vals_90, 0.01, use_med_tk)
    hr_ext = hr_mat_s[we0: eval_b + 1]
    phi_hr = np.tanh((hr_ext - med_h) / (2.0 * sc_h))
    cnt_f = np.sum(np.isfinite(phi_hr), axis=1)
    p_ext = np.where(cnt_f >= 3, np.nansum(phi_hr, axis=1) / np.maximum(cnt_f, 1), np.nan)
    m_ext = _ema_clip_free(p_ext, h_blk, cm_ms, mean_start_ms)
    m90 = m_ext[off:]
    m_ok = np.isfinite(m90)
    if (not np.isfinite(m90[-1])) or (int(m_ok.sum()) < W90_MIN):
        return True, True, np.nan
    m_fin = m90[m_ok]
    if float(np.std(m_fin, ddof=1)) <= 1e-9:
        return True, True, np.nan
    rms_m = float(np.sqrt(np.mean(m_fin * m_fin)))
    return True, False, float(m90[-1] / max(rms_m, 0.01))


def _eval_m5_glob_axis(raw_blk_s, blk_frz_s, blk_close_ms, eval_b, h_blk, mean_start_ms):
    klen = 3 * h_blk + 1
    w0 = eval_b - W90_BLKS + 1
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    off = w0 - we0
    cm_ms = blk_close_ms[we0: eval_b + 1]
    x_ext = raw_blk_s[we0: eval_b + 1]
    frz_ext = blk_frz_s[we0: eval_b + 1]
    fin_ext = np.isfinite(x_ext)
    hd_ext = fin_ext | frz_ext
    hd_m = _ema_reach(hd_ext, h_blk, cm_ms, mean_start_ms)
    if (not hd_ext[-1]) or (int(hd_ext[off:].sum()) < W90_MIN) or (not hd_m[-1]) or (int(hd_m[off:].sum()) < W90_MIN):
        return False, False, np.nan
    if frz_ext[-1] or (not fin_ext[-1]) or (int(fin_ext[off:].sum()) < W90_MIN):
        return True, True, np.nan
    x90 = x_ext[off:]
    xf = x90[np.isfinite(x90)]
    if float(np.std(xf, ddof=1)) <= 1e-9:
        return True, True, np.nan
    med_g, sc_g = _w_mad_scale(xf, 0.25, True)
    phi_ext = 3.0 * np.tanh((x_ext - med_g) / (3.0 * sc_g))
    m_ext = _ema_clip_free(phi_ext, h_blk, cm_ms, mean_start_ms)
    m90 = m_ext[off:]
    m_ok = np.isfinite(m90)
    if (not np.isfinite(m90[-1])) or (int(m_ok.sum()) < W90_MIN):
        return True, True, np.nan
    mf = m90[m_ok]
    if float(np.std(mf, ddof=1)) <= 1e-9:
        return True, True, np.nan
    return True, False, float(m90[-1] / max(float(np.sqrt(np.mean(mf * mf))), 0.15))


def _eval_mu_axis(r_6h_s, blk_close_ms, eval_b, h_blk, mean_start_ms):
    klen = 3 * h_blk + 1
    w0 = eval_b - W90_BLKS + 1
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    off = w0 - we0
    cm_ms = blk_close_ms[we0: eval_b + 1]
    r_ext = r_6h_s[we0: eval_b + 1]
    fin_ext = np.isfinite(r_ext)
    m_reach = _ema_reach(fin_ext, h_blk, cm_ms, mean_start_ms)
    if (not fin_ext[-1]) or (int(fin_ext[off:].sum()) < W90_MIN) or (not m_reach[-1]) or (int(m_reach[off:].sum()) < W90_MIN):
        return False, False, np.nan
    r90 = r_ext[off:]
    rf = r90[np.isfinite(r90)]
    if float(np.std(rf, ddof=1)) <= 1e-12:
        return True, True, np.nan
    _, sc_r = _w_mad_scale(rf, 0.001, False)
    u_ext = np.tanh(r_ext / (2.0 * sc_r))
    m_ext = _ema_clip_free(u_ext, h_blk, cm_ms, mean_start_ms)
    m90 = m_ext[off:]
    m_ok = np.isfinite(m90)
    if (not np.isfinite(m90[-1])) or (int(m_ok.sum()) < W90_MIN):
        return True, True, np.nan
    mf = m90[m_ok]
    if float(np.std(mf, ddof=1)) <= 1e-9:
        return True, True, np.nan
    return True, False, float(m90[-1] / max(float(np.sqrt(np.mean(mf * mf))), 0.05))


def _eval_ux_d_axis(r_6h_s, blk_close_ms, eval_b, h_blk, mean_start_ms):
    klen = 3 * h_blk + 1
    w0 = eval_b - W90_BLKS + 1
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    off = w0 - we0
    cm_ms = blk_close_ms[we0: eval_b + 1]
    r_ext = r_6h_s[we0: eval_b + 1]
    cm_r = np.isfinite(r_ext)
    if (not cm_r[-1]) or (int(cm_r[off:].sum()) < W90_MIN):
        return False, False, np.nan
    cm_m = _ema_reach(cm_r, h_blk, cm_ms, mean_start_ms)
    if (not cm_m[-1]) or (int(cm_m[off:].sum()) < W90_MIN):
        return False, False, np.nan
    m_mask_90 = cm_m[off:]
    r_cm90 = r_ext[off:][cm_r[off:]]
    if float(np.std(r_cm90, ddof=1)) <= 1e-12:
        return True, True, np.nan
    _, sc_r = _w_mad_scale(r_cm90, 0.001, False)
    u_r_masked = np.where(cm_r, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
    m_u_90 = _ema_clip_free(u_r_masked, h_blk, cm_ms, mean_start_ms)[off:]
    mu_cm = m_u_90[m_mask_90]
    if float(np.std(mu_cm, ddof=1)) <= 1e-9:
        return True, True, np.nan
    med_mu, sc_mu = _w_mad_scale(mu_cm, 0.005, True)
    ux_cm = 3.0 * np.tanh((mu_cm - med_mu) / (3.0 * sc_mu))
    ux_d = ux_cm - float(np.mean(ux_cm))
    s1 = float(np.sqrt(np.mean(ux_d * ux_d)))
    if (not np.isfinite(s1)) or s1 <= 1e-6:
        return True, True, np.nan
    x1_n = ux_d / s1
    return True, False, float(x1_n[-1])


def _eval_w180_rvol(r_6h_s, rv_6h_s, rv_frz_s, blk_close_ms, eval_b, h_blk, mean_start_ms):
    klen = 3 * h_blk + 1
    w0_180 = eval_b - W180_BLKS + 1
    w0_90 = eval_b - W90_BLKS + 1
    we0 = w0_90 - (klen - 1)
    if eval_b < 0 or w0_180 < 0 or we0 < 0:
        return False, False, np.nan
    off = w0_90 - we0
    cm_ms = blk_close_ms[we0: eval_b + 1]
    rv_180 = rv_6h_s[w0_180: eval_b + 1]
    rvf_180 = rv_frz_s[w0_180: eval_b + 1]
    hd_rv_180 = np.isfinite(rv_180) | rvf_180
    r_ext = r_6h_s[we0: eval_b + 1]
    rv_ext = rv_6h_s[we0: eval_b + 1]
    rvf_ext = rv_frz_s[we0: eval_b + 1]
    hd_ext = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rvf_ext)
    hd_m = _ema_reach(hd_ext, h_blk, cm_ms, mean_start_ms)
    if (not hd_rv_180[-1]) or (int(hd_rv_180.sum()) < W180_MIN) or (not hd_ext[-1]) or (int(hd_ext[off:].sum()) < W90_MIN) or (not hd_m[-1]) or (int(hd_m[off:].sum()) < W90_MIN):
        return False, False, np.nan
    if rvf_ext[-1] or (not np.isfinite(rv_ext[-1])) or (int(np.isfinite(rv_180).sum()) < W180_MIN):
        return True, True, np.nan
    rv_fin_180 = rv_180[np.isfinite(rv_180)]
    if float(np.std(rv_fin_180, ddof=1)) <= 1e-9:
        return True, True, np.nan
    med_rv, sc_rv = _w_mad_scale(rv_fin_180, 0.02, True)
    z_rv_ext = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
    w_rv_ext = 1.0 / (1.0 + np.exp(-2.5 * (z_rv_ext - 1.0)))
    r90 = r_ext[off:]
    rf = r90[np.isfinite(r90)]
    if len(rf) < W90_MIN or float(np.std(rf, ddof=1)) <= 1e-12:
        return True, True, np.nan
    _, sc_r = _w_mad_scale(rf, 0.001, False)
    q_ext = np.tanh(r_ext / (2.0 * sc_r)) * w_rv_ext
    m_ext = _ema_clip_free(q_ext, h_blk, cm_ms, mean_start_ms)
    m90 = m_ext[off:]
    m_ok = np.isfinite(m90)
    if (not np.isfinite(m90[-1])) or (int(m_ok.sum()) < W90_MIN):
        return True, True, np.nan
    mf = m90[m_ok]
    if float(np.std(mf, ddof=1)) <= 1e-9:
        return True, True, np.nan
    return True, False, float(m90[-1] / max(float(np.sqrt(np.mean(mf * mf))), 0.04))


def _eval_book_axis(raw_r_s, blk_frz_s, r_6h_s, rv_6h_s, rv_frz_s, blk_close_ms, eval_b, h_blk, mean_start_ms, min_v, pool_mode, ret_orth):
    n_v = raw_r_s.shape[0]
    klen = 3 * h_blk + 1
    w0 = eval_b - W90_BLKS + 1
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    off = w0 - we0
    cm_ms = blk_close_ms[we0: eval_b + 1]
    need_r = ret_orth != "none"
    need_rv = ret_orth == "vol"
    r_ext = r_6h_s[we0: eval_b + 1]
    r_fin = np.isfinite(r_ext) if need_r else np.ones(len(cm_ms), dtype=bool)
    rv_ext = rv_6h_s[we0: eval_b + 1]
    rvf_ext = rv_frz_s[we0: eval_b + 1]
    rv_hd = (np.isfinite(rv_ext) | rvf_ext) if need_rv else np.ones(len(cm_ms), dtype=bool)
    rv_lv = np.isfinite(rv_ext) if need_rv else np.ones(len(cm_ms), dtype=bool)

    active_sub = None
    if n_v == 2:
        hd0 = np.isfinite(raw_r_s[0, we0: eval_b + 1]) | blk_frz_s[0, we0: eval_b + 1]
        hd1 = np.isfinite(raw_r_s[1, we0: eval_b + 1]) | blk_frz_s[1, we0: eval_b + 1]
        hd_01 = r_fin & rv_hd & hd0 & hd1
        rch_01 = _ema_reach(hd_01, h_blk, cm_ms, mean_start_ms)
        if int(hd_01[off:].sum()) >= W90_MIN and int(rch_01[off:].sum()) >= W90_MIN:
            active_sub = (0, 1)
        elif min_v <= 1:
            best_sub = None
            best_fin = -1
            for v in (0, 1):
                hd_v = r_fin & rv_hd & (hd0 if v == 0 else hd1)
                rch_v = _ema_reach(hd_v, h_blk, cm_ms, mean_start_ms)
                if int(hd_v[off:].sum()) >= W90_MIN and int(rch_v[off:].sum()) >= W90_MIN:
                    c_fin = int((r_fin[off:] & rv_lv[off:] & np.isfinite(raw_r_s[v, w0: eval_b + 1])).sum())
                    if c_fin > best_fin:
                        best_fin = c_fin
                        best_sub = (v,)
            active_sub = best_sub
    else:
        if min_v <= 1:
            hd_0 = r_fin & rv_hd & (np.isfinite(raw_r_s[0, we0: eval_b + 1]) | blk_frz_s[0, we0: eval_b + 1])
            rch_0 = _ema_reach(hd_0, h_blk, cm_ms, mean_start_ms)
            if int(hd_0[off:].sum()) >= W90_MIN and int(rch_0[off:].sum()) >= W90_MIN:
                active_sub = (0,)

    if active_sub is None or len(active_sub) < min_v:
        return False, False, np.nan

    frz_cur = (bool(rvf_ext[-1]) if need_rv else False) or any(bool(blk_frz_s[v, eval_b]) for v in active_sub)
    if frz_cur:
        return True, True, np.nan

    hd_sub = r_fin & rv_hd
    for v in active_sub:
        hd_sub = hd_sub & (np.isfinite(raw_r_s[v, we0: eval_b + 1]) | blk_frz_s[v, we0: eval_b + 1])
    rch_sub = _ema_reach(hd_sub, h_blk, cm_ms, mean_start_ms)
    if (not hd_sub[-1]) or (not rch_sub[-1]):
        return False, False, np.nan

    cm_r = r_fin & rv_lv
    for v in active_sub:
        cm_r = cm_r & np.isfinite(raw_r_s[v, we0: eval_b + 1])
    if (not cm_r[-1]) or (int(cm_r[off:].sum()) < W90_MIN):
        return True, True, np.nan
    cm_m = _ema_reach(cm_r, h_blk, cm_ms, mean_start_ms)
    if (not cm_m[-1]) or (int(cm_m[off:].sum()) < W90_MIN):
        return True, True, np.nan
    m_mask_90 = cm_m[off:]

    x1_n = None
    x2_n = None
    if need_r:
        r_cm90 = r_ext[off:][cm_r[off:]]
        if float(np.std(r_cm90, ddof=1)) <= 1e-12:
            return True, True, np.nan
        _, sc_r = _w_mad_scale(r_cm90, 0.001, False)
        u_r_masked = np.where(cm_r, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
        m_u_90 = _ema_clip_free(u_r_masked, h_blk, cm_ms, mean_start_ms)[off:]
        mu_cm = m_u_90[m_mask_90]
        if float(np.std(mu_cm, ddof=1)) <= 1e-9:
            return True, True, np.nan
        med_mu, sc_mu = _w_mad_scale(mu_cm, 0.005, True)
        ux_cm = 3.0 * np.tanh((mu_cm - med_mu) / (3.0 * sc_mu))
        ux_d = ux_cm - float(np.mean(ux_cm))
        s1 = float(np.sqrt(np.mean(ux_d * ux_d)))
        if (not np.isfinite(s1)) or s1 <= 1e-6:
            return True, True, np.nan
        x1_n = ux_d / s1
        if ret_orth == "cubic":
            x2_raw = ux_d * np.abs(ux_d)
            x2_c = x2_raw - float(np.mean(x2_raw))
            x2_o = x2_c - (float(np.dot(x2_c, x1_n)) / float(np.dot(x1_n, x1_n))) * x1_n
            s2 = float(np.sqrt(np.mean(x2_o * x2_o)))
            if np.isfinite(s2) and s2 > 1e-6:
                x2_n = x2_o / s2
        elif ret_orth == "vol":
            rv_cm90 = rv_ext[off:][cm_r[off:]]
            if float(np.std(rv_cm90, ddof=1)) <= 1e-9:
                return True, True, np.nan
            med_rv, sc_rv = _w_mad_scale(rv_cm90, 0.02, True)
            z_rv_m = np.where(cm_r, np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0), np.nan)
            m_rv_90 = _ema_clip_free(z_rv_m, h_blk, cm_ms, mean_start_ms)[off:]
            x2_raw = ux_d * m_rv_90[m_mask_90]
            x2_c = x2_raw - float(np.mean(x2_raw))
            x2_o = x2_c - (float(np.dot(x2_c, x1_n)) / float(np.dot(x1_n, x1_n))) * x1_n
            s2 = float(np.sqrt(np.mean(x2_o * x2_o)))
            if np.isfinite(s2) and s2 > 1e-6:
                x2_n = x2_o / s2

    z_vecs = []
    for v in active_sub:
        y_masked = np.where(cm_r, raw_r_s[v, we0: eval_b + 1], np.nan)
        m_y_90 = _ema_clip_free(y_masked, h_blk, cm_ms, mean_start_ms)[off:]
        my_cm = m_y_90[m_mask_90]
        if float(np.std(my_cm, ddof=1)) <= 1e-9:
            return True, True, np.nan
        med_y, sc_y = _w_mad_scale(my_cm, 0.005, True)
        uy_cm = 3.0 * np.tanh((my_cm - med_y) / (3.0 * sc_y))
        uy_d = uy_cm - float(np.mean(uy_cm))
        sy = float(np.sqrt(np.mean(uy_d * uy_d)))
        if (not np.isfinite(sy)) or sy <= 1e-6:
            return True, True, np.nan
        if need_r:
            uy_n = uy_d / sy
            b1_raw = float(np.dot(uy_n, x1_n) / np.dot(x1_n, x1_n))
            if ret_orth == "neg_only":
                b1 = float(np.clip(b1_raw, -2.0, 0.0))
            else:
                b1 = float(np.clip(b1_raw, -2.0, 2.0))
            e_n = uy_n - b1 * x1_n
            if x2_n is not None:
                b2 = float(np.clip(np.dot(uy_n, x2_n) / np.dot(x2_n, x2_n), -2.0, 2.0))
                e_n = e_n - b2 * x2_n
            e_cm = sy * e_n
        else:
            e_cm = uy_d
        if float(np.std(e_cm, ddof=1)) <= 1e-9:
            return True, True, np.nan
        _, sc_e = _w_mad_scale(e_cm, 0.25, False)
        z_vecs.append(3.0 * np.tanh(e_cm / (3.0 * sc_e)))

    if pool_mode == "diff" and len(z_vecs) == 2:
        mu_z = 0.5 * (z_vecs[0] - z_vecs[1])
    else:
        mu_z = np.mean(np.vstack(z_vecs), axis=0)
    if float(np.std(mu_z, ddof=1)) <= 1e-9:
        return True, True, np.nan
    rms_z = float(np.sqrt(np.mean(mu_z * mu_z)))
    return True, False, float(mu_z[-1] / max(rms_z, 0.15))


def _price_flat_24h(px_h_s, hc):
    if hc < 23:
        return False
    sl = px_h_s[hc - 23: hc + 1]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if len(fin) < 2:
        return True
    med_p = float(np.median(fin))
    return (med_p <= 1e-30) or (float(np.max(fin) - np.min(fin)) <= 1e-12 * med_p)


def target_weights(ctx, params=None):
    profs = _profiles()
    p_name = "p01" if (params is None or params.get("profile") is None) else str(params["profile"])
    if p_name not in profs:
        raise ValueError(f"Unknown profile: {p_name}")
    cfg = profs[p_name]
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        idx = close_df.index if close_df is not None else pd.Index([], dtype=np.int64)
        return pd.DataFrame(index=idx, columns=SYMBOLS, dtype="float64")
    n_bars = len(close_df)
    (
        bar_open_ms, bar_close_ms, h0, n_h, h_pos, px_h, r_1h, sig_eff, rv_24h, rv_frz,
    ) = _build_dense_1h(close_df)
    (
        shift_ms, raw_start_ms, mean_start_ms, active_start_ms,
        c0, n_b, blk_start_ms, blk_close_ms, blk_has_close,
        close_bar_pos, close_h_pos, px_blk, r_6h, rv_6h, rv_blk_frz,
    ) = _build_6h_grid(bar_close_ms, h_pos, px_h, rv_24h, rv_frz, cfg["shift_h"])

    mode = cfg["mode"]
    need_hb = mode in ("inst_only", "conj_rep", "lin_rep")
    need_tk = mode in ("hf_tk_rep", "conj_rep", "lin_rep")
    need_gl = mode == "hf_glob"

    raw_r = None
    blk_r_frz = None
    if need_hb:
        raw_r, blk_r_frz = _ingest_hb_ratio_6h(
            ctx, bar_close_ms, blk_close_ms, blk_has_close, c0, shift_ms,
            raw_start_ms, cfg["band"], cfg["venues"],
        )
    tk_hr = None
    tk_frz = None
    if need_tk:
        tk_hr, _, tk_frz = _ingest_m5_6h(
            ctx, close_df, h_pos, n_h, close_h_pos, blk_has_close, blk_close_ms,
            raw_start_ms, "taker_buy_sell_ratio", "taker",
        )
    gl_blk = None
    gl_frz = None
    if need_gl:
        _, gl_blk, gl_frz = _ingest_m5_6h(
            ctx, close_df, h_pos, n_h, close_h_pos, blk_has_close, blk_close_ms,
            raw_start_ms, "global_account_ls_ratio", "neg_global",
        )

    bar_to_blk = np.full(n_bars, -1, dtype=np.int64)
    for b in np.flatnonzero(blk_has_close):
        bar_to_blk[int(close_bar_pos[b])] = int(b)

    h_blk = int(cfg["h_blk"])
    delay_b = int(cfg["delay_b"])
    max_hold_ms = (6 + delay_b) * BLK_MS
    th_in = float(cfg["th_in"])
    exit_th = float(cfg["exit_th"])
    out_sign = float(cfg["out_sign"])

    out_arr = np.zeros((n_bars, 2), dtype=np.float64)
    for s in range(2):
        dir_st = 0
        locked_w = 0.0
        locked_sig = np.nan
        last_valid_ts = None
        for i in range(n_bars):
            hc = int(h_pos[i])
            ts_now = int(bar_close_ms[i])
            px_now = px_h[s, hc]
            if (not np.isfinite(px_now)) or (px_now <= 0.0):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                continue
            flushed_outage = False
            if dir_st != 0 and (last_valid_ts is None or (ts_now - last_valid_ts) > max_hold_ms):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                flushed_outage = True
            b_cur = int(bar_to_blk[i])
            acted = flushed_outage
            if b_cur >= 0 and ts_now >= active_start_ms and (not flushed_outage):
                if _price_flat_24h(px_h[s], hc):
                    dir_st = 0
                    locked_w = 0.0
                    locked_sig = np.nan
                    last_valid_ts = None
                    acted = True
                else:
                    eval_b = b_cur - delay_b
                    if mode in ("conj_rep", "lin_rep"):
                        a1_v, a1_fl, z1 = _eval_taker_axis(tk_hr[s], tk_frz[s], blk_close_ms, eval_b, h_blk, mean_start_ms, cfg["use_med_tk"])
                        a2_v, a2_fl, z2 = _eval_book_axis(raw_r[s], blk_r_frz[s], r_6h[s], rv_6h[s], rv_blk_frz[s], blk_close_ms, eval_b, h_blk, mean_start_ms, cfg["min_v"], cfg["pool_mode"], cfg["ret_orth"])
                        a1_ok = a1_v and (not a1_fl) and np.isfinite(z1)
                        a2_ok = a2_v and (not a2_fl) and np.isfinite(z2)
                        any_fl = (a1_v and a1_fl) or (a2_v and a2_fl)
                        sig_valid = a1_ok and a2_ok
                        z1_eff = z1 if a1_ok else np.nan
                    else:
                        if mode == "inst_only":
                            av, afl, zv = _eval_book_axis(raw_r[s], blk_r_frz[s], r_6h[s], rv_6h[s], rv_blk_frz[s], blk_close_ms, eval_b, h_blk, mean_start_ms, cfg["min_v"], cfg["pool_mode"], cfg["ret_orth"])
                        elif mode == "hf_ux_d":
                            av, afl, zv = _eval_ux_d_axis(r_6h[s], blk_close_ms, eval_b, h_blk, mean_start_ms)
                        elif mode == "hf_mu":
                            av, afl, zv = _eval_mu_axis(r_6h[s], blk_close_ms, eval_b, h_blk, mean_start_ms)
                        elif mode == "hf_w180_rv":
                            av, afl, zv = _eval_w180_rvol(r_6h[s], rv_6h[s], rv_blk_frz[s], blk_close_ms, eval_b, h_blk, mean_start_ms)
                        elif mode == "hf_glob":
                            av, afl, zv = _eval_m5_glob_axis(gl_blk[s], gl_frz[s], blk_close_ms, eval_b, h_blk, mean_start_ms)
                        else:
                            av, afl, zv = _eval_taker_axis(tk_hr[s], tk_frz[s], blk_close_ms, eval_b, h_blk, mean_start_ms, cfg["use_med_tk"])
                        a1_ok = av and (not afl) and np.isfinite(zv)
                        a2_ok = a1_ok
                        any_fl = av and afl
                        sig_valid = a1_ok
                        z1_eff = zv
                        z2 = zv

                    if any_fl:
                        dir_st = 0
                        locked_w = 0.0
                        locked_sig = np.nan
                        last_valid_ts = None
                        acted = True
                    else:
                        if sig_valid:
                            last_valid_ts = ts_now
                        prev_dir = dir_st
                        cand_dir = 0
                        score_lin = np.nan
                        if sig_valid:
                            if mode == "conj_rep":
                                p1 = float(np.tanh(z1_eff / 2.0))
                                p2 = float(np.tanh(z2 / 2.0))
                                q_val = float(np.sign(p1) * min(abs(p1), abs(p2))) if (p1 * p2 > 0.0) else 0.0
                                if q_val >= th_in:
                                    cand_dir = 1
                                elif q_val <= -th_in:
                                    cand_dir = -1
                            elif mode == "lin_rep":
                                score_lin = 0.5 * (float(np.tanh(z1_eff / 2.0)) + float(np.tanh(z2 / 2.0)))
                                if score_lin >= th_in:
                                    cand_dir = 1
                                elif score_lin <= -th_in:
                                    cand_dir = -1
                            else:
                                if z1_eff >= th_in:
                                    cand_dir = 1
                                elif z1_eff <= -th_in:
                                    cand_dir = -1

                        exited = False
                        if prev_dir != 0:
                            if mode == "conj_rep":
                                ex_1 = a1_ok and (prev_dir * z1_eff <= 0.0)
                                ex_2 = a2_ok and (prev_dir * z2 <= exit_th)
                                if ex_1 or ex_2 or (cand_dir == -prev_dir):
                                    exited = True
                            elif mode == "lin_rep":
                                if (sig_valid and prev_dir * score_lin <= 0.0) or (cand_dir == -prev_dir):
                                    exited = True
                            else:
                                if (a1_ok and prev_dir * z1_eff <= exit_th) or (cand_dir == -prev_dir):
                                    exited = True
                            if exited:
                                dir_st = 0
                                locked_w = 0.0
                                locked_sig = np.nan
                                acted = True

                        if dir_st == 0 and sig_valid and cand_dir != 0 and (not (exited and cand_dir == prev_dir)):
                            sv = sig_eff[s, hc]
                            if np.isfinite(sv):
                                eff = max(float(sv), VOL_FLR)
                                dir_st = cand_dir
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sig = eff
                                acted = True

            if dir_st != 0 and (last_valid_ts is None or (ts_now - last_valid_ts) >= max_hold_ms):
                dir_st = 0
                locked_w = 0.0
                locked_sig = np.nan
                last_valid_ts = None
                acted = True

            if dir_st != 0 and (not acted):
                sv = sig_eff[s, hc]
                if np.isfinite(sv):
                    eff_now = max(float(sv), VOL_FLR)
                    if eff_now >= 1.50 * locked_sig:
                        locked_w = min(locked_w, min(W_CAP, VOL_TGT / eff_now), locked_w * (locked_sig / eff_now))
                        locked_sig = eff_now

            out_arr[i, s] = out_sign * dir_st * locked_w

    gross = np.abs(out_arr[:, 0]) + np.abs(out_arr[:, 1])
    over = gross > 1.0
    if over.any():
        out_arr[over] = out_arr[over] / gross[over, None]
    if cfg["leg"] == "long":
        out_arr = np.maximum(out_arr, 0.0)
    elif cfg["leg"] == "short":
        out_arr = np.minimum(out_arr, 0.0)
    return pd.DataFrame(out_arr, index=close_df.index, columns=SYMBOLS, dtype="float64")
