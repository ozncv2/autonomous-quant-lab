import math
import numpy as np
import pandas as pd

DATASETS = [
    "hb_global_accounts",
    "hb_open_interest",
    "hb_top_trader_accounts",
    "metrics_5m",
]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0

BAR_MS = 3600000
BLK_MS = 43200000
BUCKET_5M_MS = 300000
CHUNK_ROWS = 2000000

POS_VENUES = ("binance_perp_coin", "okx_perp_coin", "binance_perp_stable")
POS_MIN_PRINTS = (36, 6, 36)
POS_MIN_CH = (6, 4, 6)
POS_MIN_LAST4H = (8, 2, 8)
OI_VENUES = (
    "binance_perp_stable",
    "binance_perp_coin",
    "bybit_perp_coin",
    "okx_perp_coin",
)

W_90 = 180
W_180 = 360
W_120_H = 2880
W_120_B = 240
VOL_WIN_H = 720
VOL_MIN_H = 168

ENTRY_Z = 0.75
OI_THR = 0.25
FLOOR_E = 0.15
TARGET_VOL = 0.12
VOL_FLOOR = 0.25
MAX_SYM_W = 0.175

BASE_CFG = {
    "hf": 4,
    "hs": 16,
    "hoi": 4,
    "shift_h": 6,
    "delay_b": 0,
    "pos_src": "hb",
    "pos_venues": (0, 1),
    "pos_min_v": 1,
    "pos_req_coin": True,
    "pos_mode": "spread",
    "stock_mode": False,
    "ret_orth": True,
    "oi_src": "hb",
    "oi_venues": (0, 1, 2, 3),
    "oi_pool": "core4_50_50",
    "oi_min_v": 2,
    "oi_req_coin": True,
    "oi_mode": "disc_1h",
    "oi_orth": True,
    "use_med_oi": True,
    "phys_exp": True,
    "gate_mode": "expand",
    "onset_only": True,
    "sign_mult": 1.0,
    "leg_filter": "both",
}

PROFILE_OVERRIDES = {
    "p01": {},
    "p02": {"hf": 3, "hs": 12, "hoi": 3},
    "p03": {"hf": 5, "hs": 20, "hoi": 6},
    "p04": {"delay_b": 1},
    "p05": {
        "pos_src": "m5",
        "pos_venues": (0,),
        "pos_min_v": 1,
        "pos_req_coin": False,
        "pos_mode": "spread",
        "oi_src": "m5",
        "oi_venues": (0,),
        "oi_pool": "eq",
        "oi_min_v": 1,
        "oi_req_coin": False,
    },
    "p06": {
        "pos_src": "m5",
        "pos_venues": (0,),
        "pos_min_v": 1,
        "pos_req_coin": False,
        "pos_mode": "glob",
        "oi_src": "m5",
        "oi_venues": (0,),
        "oi_pool": "eq",
        "oi_min_v": 1,
        "oi_req_coin": False,
    },
    "p07": {"pos_src": "kl_macd", "ret_orth": False, "sign_mult": -1.0},
    "p08": {"pos_src": "kl_rvol", "ret_orth": False, "oi_src": "none", "gate_mode": "none"},
    "p09": {"oi_src": "none", "gate_mode": "none"},
    "p10": {"gate_mode": "not_expand"},
    "p11": {"ret_orth": False},
    "p12": {"oi_orth": False},
    "p13": {"ret_orth": False, "oi_orth": False},
    "p14": {"pos_src": "kl_macd", "ret_orth": False, "sign_mult": 1.0},
    "p15": {"oi_venues": (1, 3), "oi_pool": "eq", "oi_min_v": 1, "oi_req_coin": True},
    "p16": {"onset_only": False},
    "p17": {"stock_mode": True, "ret_orth": False},
    "p18": {"pos_mode": "glob"},
    "p19": {"pos_mode": "top"},
    "p20": {"use_med_oi": False, "phys_exp": False},
    "p21": {"oi_mode": "cont_ols"},
    "p22": {"pos_venues": (0, 1, 2), "pos_min_v": 2, "pos_req_coin": True},
    "p23": {"pos_venues": (0,), "pos_min_v": 1, "pos_req_coin": True},
    "p24": {"pos_venues": (1,), "pos_min_v": 1, "pos_req_coin": True},
    "p25": {"pos_venues": (0, 1), "pos_min_v": 2, "pos_req_coin": True},
    "p26": {"oi_venues": (0,), "oi_pool": "eq", "oi_min_v": 1, "oi_req_coin": False},
    "p27": {"sign_mult": -1.0},
    "p28": {"shift_h": 0},
    "p29": {"leg_filter": "long"},
    "p30": {"leg_filter": "short"},
}


def _make_cfg(name):
    cfg = dict(BASE_CFG)
    cfg.update(PROFILE_OVERRIDES[name])
    return cfg


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.int64)
    idx_utc = pd.to_datetime(idx, utc=True)
    epoch = pd.Timestamp("1970-01-01T00:00:00Z")
    return np.asarray((idx_utc - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)


def _col_to_utc_ms(col):
    n = len(col)
    if n == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_numeric_dtype(col.dtype):
        arr = pd.to_numeric(col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        out = np.full(n, -1, dtype=np.int64)
        fin = np.isfinite(arr)
        if np.any(fin):
            vals = arr[fin]
            med = float(np.median(np.abs(vals)))
            if med > 1e15:
                out[fin] = np.rint(vals / 1000000.0).astype(np.int64)
            elif med < 1e11:
                out[fin] = np.rint(vals * 1000.0).astype(np.int64)
            else:
                out[fin] = np.rint(vals).astype(np.int64)
        return out
    dt = pd.to_datetime(col, utc=True, errors="coerce")
    out = np.full(n, -1, dtype=np.int64)
    ok = dt.notna().to_numpy()
    if np.any(ok):
        epoch = pd.Timestamp("1970-01-01T00:00:00Z")
        out[ok] = np.asarray((dt[ok] - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)
    return out


def _ms_column(col):
    if col.dtype == np.int64:
        return col.to_numpy(copy=False)
    return _col_to_utc_ms(col)


def _f64_column(frame, name):
    if name not in frame.columns:
        return None
    col = frame[name]
    if col.dtype == np.float64:
        return col.to_numpy(copy=False)
    return pd.to_numeric(col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)


def _codes_lut(col, mapping):
    if isinstance(col.dtype, pd.CategoricalDtype):
        codes = col.cat.codes.to_numpy(copy=False)
        cats = list(col.cat.categories)
    else:
        raw_codes, uniques = pd.factorize(col, sort=False)
        codes = np.asarray(raw_codes)
        cats = list(uniques)
    lut = np.array([mapping.get(str(c), -1) for c in cats] + [-1], dtype=np.int64)
    return codes, lut


def _map_codes(c, lut):
    ok = c >= 0
    return np.where(ok, lut[np.where(ok, c, 0)], -1)


def _dedup_last_2(k0, k1, ord0, ord1):
    n = len(k0)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    row_ord = np.arange(n, dtype=np.int64)
    order = np.lexsort((row_ord, ord1, ord0, k1, k0))
    s0 = k0[order]
    s1 = k1[order]
    is_last = np.ones(n, dtype=bool)
    is_last[:-1] = (s0[:-1] != s0[1:]) | (s1[:-1] != s1[1:])
    return order[is_last]


def _grp_stats(keys, vals, n_out):
    cnt = np.zeros(n_out, dtype=np.int64)
    med = np.full(n_out, np.nan, dtype=np.float64)
    lo = np.full(n_out, np.nan, dtype=np.float64)
    hi = np.full(n_out, np.nan, dtype=np.float64)
    if len(keys) == 0:
        return cnt, med, lo, hi
    order = np.lexsort((vals, keys))
    ks = keys[order]
    vs = vals[order]
    uk, st, ct = np.unique(ks, return_index=True, return_counts=True)
    i_lo = st + (ct - 1) // 2
    i_hi = st + ct // 2
    cnt[uk] = ct
    med[uk] = (vs[i_lo] + vs[i_hi]) / 2.0
    lo[uk] = vs[st]
    hi[uk] = vs[st + ct - 1]
    return cnt, med, lo, hi


def _zero_run3(d_arr, adj):
    n = len(d_arr)
    out = np.zeros(n, dtype=bool)
    if n < 3:
        return out
    with np.errstate(invalid="ignore"):
        z = adj & np.isfinite(d_arr) & (np.abs(d_arr) <= 1e-12)
    out[2:] = z[2:] & z[1:-1] & z[:-2]
    return out


def _causal_ema_1d(arr, hl, max_gap=4):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    alpha = 1.0 - 2.0 ** (-1.0 / float(hl))
    state = np.nan
    gap = 0
    for i in range(n):
        x = float(arr[i])
        if math.isfinite(x):
            if (not math.isfinite(state)) or (gap > max_gap):
                state = x
            else:
                state = alpha * x + (1.0 - alpha) * state
            gap = 0
            out[i] = state
        else:
            gap += 1
            if gap > max_gap:
                state = np.nan
            out[i] = np.nan
    return out


def _concat_parts(plist, n_fields):
    return [np.concatenate([p[i] for p in plist]) for i in range(n_fields)]


def _scan_table(ctx, table, venue_names, active, value_names, grid_close, grid_start):
    n_sym = len(SYMBOLS)
    n_g = len(grid_close)
    keys = [(s, int(v)) for s in range(n_sym) for v in active]
    parts = {k: [] for k in keys}
    if n_g == 0 or len(keys) == 0:
        return keys, parts
    rows = ctx.hyblock(table)
    if rows is None or len(rows) == 0:
        return keys, parts
    cols = list(rows.columns)
    if "exchange" not in cols or "ts" not in cols or "symbol" not in cols:
        return keys, parts
    av_name = "available_ts" if "available_ts" in cols else "ts"
    sym_codes, sym_lut = _codes_lut(rows["symbol"], {s: i for i, s in enumerate(SYMBOLS)})
    ex_codes, ex_lut = _codes_lut(rows["exchange"], {venue_names[v]: int(v) for v in active})
    ts_arr = _ms_column(rows["ts"])
    av_arr = _ms_column(rows[av_name])
    val_arrs = [_f64_column(rows, nm) for nm in value_names]
    n_rows = len(rows)
    del rows
    for st in range(0, n_rows, CHUNK_ROWS):
        en = min(st + CHUNK_ROWS, n_rows)
        s_i = _map_codes(sym_codes[st:en], sym_lut)
        v_i = _map_codes(ex_codes[st:en], ex_lut)
        idx = np.flatnonzero((s_i >= 0) & (v_i >= 0))
        if len(idx) == 0:
            continue
        ts_c = np.asarray(ts_arr[st:en][idx], dtype=np.int64)
        av_c = np.asarray(av_arr[st:en][idx], dtype=np.int64)
        g_c = np.searchsorted(grid_close, av_c, side="left")
        m_ok = (
            (g_c < n_g)
            & (ts_c > 0)
            & (av_c > 0)
            & (ts_c <= av_c)
            & ((av_c - ts_c) <= BAR_MS)
        )
        idx2 = np.flatnonzero(m_ok)
        if len(idx2) == 0:
            continue
        g_ok = g_c[idx2]
        av_ok = av_c[idx2]
        m_bnd = (av_ok <= grid_close[g_ok]) & (av_ok > grid_start[g_ok])
        idx3 = np.flatnonzero(m_bnd)
        if len(idx3) == 0:
            continue
        pos_in = idx2[idx3]
        sel = idx[pos_in]
        g_f = np.asarray(g_ok[idx3], dtype=np.int64)
        av_f = av_ok[idx3]
        ts_f = ts_c[pos_in]
        s_f = s_i[sel]
        v_f = v_i[sel]
        vals_f = []
        for arr in val_arrs:
            if arr is None:
                vals_f.append(np.full(len(sel), np.nan, dtype=np.float64))
            else:
                vals_f.append(np.asarray(arr[st:en][sel], dtype=np.float64))
        for k in keys:
            mk = (s_f == k[0]) & (v_f == k[1])
            if np.any(mk):
                parts[k].append([g_f[mk], av_f[mk], ts_f[mk]] + [vf[mk] for vf in vals_f])
    return keys, parts


def _ingest_pos(ctx, table, blk_start_ms, blk_close_ms, adj_12h, active):
    n_sym = len(SYMBOLS)
    n_blks = len(blk_close_ms)
    out = np.full((n_sym, len(POS_VENUES), n_blks), np.nan, dtype=np.float64)
    if n_blks == 0 or len(active) == 0:
        return out
    keys, parts = _scan_table(
        ctx,
        table,
        POS_VENUES,
        active,
        ("long_pct", "short_pct", "ls_ratio"),
        blk_close_ms,
        blk_start_ms,
    )
    for k in keys:
        plist = parts[k]
        if len(plist) == 0:
            continue
        s_idx, v_id = k
        b_all, av_all, ts_all, lp_all, sp_all, lsr_all = _concat_parts(plist, 6)
        parts[k] = []
        kept = _dedup_last_2(b_all, av_all, ts_all, np.arange(len(b_all), dtype=np.int64))
        b_d = b_all[kept]
        av_d = av_all[kept]
        ts_d = ts_all[kept]
        lp_d = lp_all[kept]
        sp_d = sp_all[kept]
        lsr_d = lsr_all[kept]
        del b_all, av_all, ts_all, lp_all, sp_all, lsr_all, kept
        not_blank = np.isfinite(lp_d) | np.isfinite(sp_d) | np.isfinite(lsr_d)
        if not np.any(not_blank):
            continue
        b_d = b_d[not_blank]
        av_d = av_d[not_blank]
        ts_d = ts_d[not_blank]
        lp_d = lp_d[not_blank]
        sp_d = sp_d[not_blank]
        lsr_d = lsr_d[not_blank]
        y = np.full(len(b_d), np.nan, dtype=np.float64)
        with np.errstate(invalid="ignore", divide="ignore"):
            pct_sum = lp_d + sp_d
            ok_pct = (
                np.isfinite(lp_d)
                & np.isfinite(sp_d)
                & (lp_d > 0.0)
                & (sp_d > 0.0)
                & ((np.abs(pct_sum - 100.0) <= 5.0) | (np.abs(pct_sum - 1.0) <= 0.05))
            )
            if np.any(ok_pct):
                y[ok_pct] = np.log(lp_d[ok_pct] / sp_d[ok_pct])
            need_lsr = (~ok_pct) & np.isfinite(lsr_d) & (lsr_d > 1e-6) & (lsr_d < 1e6)
            if np.any(need_lsr):
                y[need_lsr] = np.log(lsr_d[need_lsr])
            ok_y = np.isfinite(y) & (np.abs(y) <= 6.0)
        if not np.any(ok_y):
            continue
        b_d = b_d[ok_y]
        av_d = av_d[ok_y]
        ts_d = ts_d[ok_y]
        y = y[ok_y]
        k5 = (av_d - blk_start_ms[b_d] - 1) // BUCKET_5M_MS
        ok_k = (k5 >= 0) & (k5 < 144)
        if not np.any(ok_k):
            continue
        b_d = b_d[ok_k]
        av_d = av_d[ok_k]
        ts_d = ts_d[ok_k]
        y = y[ok_k]
        k5 = k5[ok_k]
        kept5 = _dedup_last_2(b_d, k5, av_d, ts_d)
        b_5 = b_d[kept5]
        k_5 = k5[kept5]
        y_5 = y[kept5]
        h_5 = k_5 // 12
        ok_h = (h_5 >= 0) & (h_5 < 12)
        b_5 = b_5[ok_h]
        y_5 = y_5[ok_h]
        h_5 = h_5[ok_h]
        if len(b_5) == 0:
            continue
        min_pr = POS_MIN_PRINTS[v_id]
        min_ch = POS_MIN_CH[v_id]
        min_l4 = POS_MIN_LAST4H[v_id]
        cnt, _med_all, lo, hi = _grp_stats(b_5, y_5, n_blks)
        hk = np.unique(b_5 * 12 + h_5)
        nh = np.bincount(hk // 12, minlength=n_blks)[:n_blks]
        m4 = h_5 >= 8
        cnt4, med4, _lo4, _hi4 = _grp_stats(b_5[m4], y_5[m4], n_blks)
        live = (cnt >= min_pr) & (nh >= min_ch) & (cnt4 >= min_l4)
        with np.errstate(invalid="ignore"):
            blk_frz = live & (cnt >= 24) & ((hi - lo) <= 1e-12)
        raw_blk = np.where(live, med4, np.nan)
        d_raw = np.full(n_blks, np.nan, dtype=np.float64)
        if n_blks > 1:
            d_raw[1:] = np.where(adj_12h[1:], raw_blk[1:] - raw_blk[:-1], np.nan)
        blk_frz = blk_frz | _zero_run3(d_raw, adj_12h)
        cleaned = raw_blk.copy()
        cleaned[blk_frz] = np.nan
        out[s_idx, v_id, :] = cleaned
    return out


def _ingest_hb_oi(ctx, bar_start_ms, bar_close_ms, dec_idx, adj_1h, adj_12h, active):
    n_sym = len(SYMBOLS)
    n_bars = len(bar_close_ms)
    n_blks = len(dec_idx)
    n_v = len(OI_VENUES)
    do_1h = np.full((n_sym, n_v, n_bars), np.nan, dtype=np.float64)
    do_12h = np.full((n_sym, n_v, n_blks), np.nan, dtype=np.float64)
    if n_bars == 0 or n_blks == 0 or len(active) == 0:
        return do_1h, do_12h
    keys, parts = _scan_table(
        ctx,
        "hb_open_interest",
        OI_VENUES,
        active,
        ("close",),
        bar_close_ms,
        bar_start_ms,
    )
    cs_hc = dec_idx[1:] if n_blks > 1 else np.empty(0, dtype=np.int64)
    cs_hp = dec_idx[:-1] if n_blks > 1 else np.empty(0, dtype=np.int64)
    for k in keys:
        plist = parts[k]
        if len(plist) == 0:
            continue
        s_idx, v_id = k
        h_all, av_all, ts_all, cl_all = _concat_parts(plist, 4)
        parts[k] = []
        kept = _dedup_last_2(h_all, av_all, ts_all, np.arange(len(h_all), dtype=np.int64))
        h_d = h_all[kept]
        av_d = av_all[kept]
        cl_d = cl_all[kept]
        del h_all, av_all, ts_all, cl_all, kept
        ok_cl = np.isfinite(cl_d) & (cl_d > 0.0)
        if not np.any(ok_cl):
            continue
        h_d = h_d[ok_cl]
        av_d = av_d[ok_cl]
        cl_d = cl_d[ok_cl]
        cnt, med_all, lo, hi = _grp_stats(h_d, cl_d, n_bars)
        m15 = av_d > (bar_close_ms[h_d] - 900000)
        cnt15, med15, _lo15, _hi15 = _grp_stats(h_d[m15], cl_d[m15], n_bars)
        has = cnt >= 12
        with np.errstate(invalid="ignore"):
            snap_frz = has & ((hi - lo) <= 1e-12 * np.maximum(med_all, 1e-30))
        oi_1h_raw = np.where(has, np.where(cnt15 >= 5, med15, med_all), np.nan)
        do_1h_raw = np.full(n_bars, np.nan, dtype=np.float64)
        hr_frz = np.zeros(n_bars, dtype=bool)
        if n_bars > 1:
            a_c = oi_1h_raw[1:]
            a_p = oi_1h_raw[:-1]
            with np.errstate(invalid="ignore", divide="ignore"):
                ok1 = adj_1h[1:] & np.isfinite(a_c) & np.isfinite(a_p) & (a_c > 0.0) & (a_p > 0.0)
                lr1 = np.full(n_bars - 1, np.nan, dtype=np.float64)
                lr1[ok1] = np.log(a_c[ok1] / a_p[ok1])
                lr1[~(np.abs(lr1) <= 1.0)] = np.nan
            do_1h_raw[1:] = lr1
            hr_frz[1:] = snap_frz[1:] | snap_frz[:-1]
        hr_frz = hr_frz | _zero_run3(do_1h_raw, adj_1h)
        cleaned_1h = do_1h_raw.copy()
        cleaned_1h[hr_frz] = np.nan
        do_1h[s_idx, v_id, :] = cleaned_1h
        do_12h_raw = np.full(n_blks, np.nan, dtype=np.float64)
        blk_frz = np.zeros(n_blks, dtype=bool)
        if n_blks > 1:
            cs = np.zeros(n_bars + 1, dtype=np.int64)
            cs[1:] = np.cumsum(hr_frz.astype(np.int64))
            f12 = (
                snap_frz[cs_hc]
                | snap_frz[cs_hp]
                | ((cs_hc > cs_hp) & ((cs[cs_hc + 1] - cs[cs_hp + 1]) >= 6))
            )
            blk_frz[1:] = f12
            b_c = oi_1h_raw[cs_hc]
            b_p = oi_1h_raw[cs_hp]
            with np.errstate(invalid="ignore", divide="ignore"):
                ok12 = adj_12h[1:] & np.isfinite(b_c) & np.isfinite(b_p) & (b_c > 0.0) & (b_p > 0.0)
                lr12 = np.full(n_blks - 1, np.nan, dtype=np.float64)
                lr12[ok12] = np.log(b_c[ok12] / b_p[ok12])
                lr12[~(np.abs(lr12) <= 1.5)] = np.nan
            do_12h_raw[1:] = lr12
        blk_frz = blk_frz | _zero_run3(do_12h_raw, adj_12h)
        cleaned_12h = do_12h_raw.copy()
        cleaned_12h[blk_frz] = np.nan
        do_12h[s_idx, v_id, :] = cleaned_12h
    return do_1h, do_12h


def _mask_m5_stale(arr, win_h, min_fin):
    n = len(arr)
    stale = np.zeros(n, dtype=bool)
    for h in range(n):
        if not math.isfinite(float(arr[h])):
            continue
        sl = arr[max(0, h - win_h + 1) : h + 1]
        fin = sl[np.isfinite(sl)]
        if len(fin) >= min_fin and len(np.unique(np.round(fin, 10))) < 3:
            stale[h] = True
    out = arr.copy()
    out[stale] = np.nan
    return out


def _read_metric_aligned(ctx, metric_name, index):
    df_m = ctx.metric(metric_name)
    if df_m is None or len(df_m) == 0:
        return None
    return df_m.reindex(index)


def _ingest_m5(ctx, close_df, dec_idx, adj_1h, adj_12h, need_pos, need_oi):
    n_sym = len(SYMBOLS)
    n_bars = len(close_df)
    n_blks = len(dec_idx)
    m5_top = np.full((n_sym, 1, n_blks), np.nan, dtype=np.float64)
    m5_glob = np.full((n_sym, 1, n_blks), np.nan, dtype=np.float64)
    m5_do_1h = np.full((n_sym, 1, n_bars), np.nan, dtype=np.float64)
    m5_do_12h = np.full((n_sym, 1, n_blks), np.nan, dtype=np.float64)
    if n_bars == 0 or n_blks == 0:
        return m5_top, m5_glob, m5_do_1h, m5_do_12h
    if need_pos:
        for metric_name, target in (
            ("top_account_ls_ratio", m5_top),
            ("global_account_ls_ratio", m5_glob),
        ):
            aligned = _read_metric_aligned(ctx, metric_name, close_df.index)
            if aligned is None:
                continue
            for s_idx, sym in enumerate(SYMBOLS):
                if sym not in aligned.columns:
                    continue
                raw = pd.to_numeric(aligned[sym], errors="coerce").to_numpy(
                    dtype=np.float64, na_value=np.nan
                )
                lr = np.full(n_bars, np.nan, dtype=np.float64)
                ok = np.isfinite(raw) & (raw > 1e-6) & (raw < 1e6)
                if np.any(ok):
                    lr[ok] = np.log(raw[ok])
                with np.errstate(invalid="ignore"):
                    lr[np.abs(lr) > 6.0] = np.nan
                clean = _mask_m5_stale(lr, 48, 8)
                for b_i in range(n_blks):
                    hc = int(dec_idx[b_i])
                    sl12 = clean[max(0, hc - 11) : hc + 1]
                    sl4 = clean[max(0, hc - 3) : hc + 1]
                    fin12 = sl12[np.isfinite(sl12)]
                    fin4 = sl4[np.isfinite(sl4)]
                    if len(fin12) >= 6 and len(fin4) >= 2:
                        target[s_idx, 0, b_i] = float(np.median(fin4))
            del aligned
    if need_oi:
        aligned_oi = _read_metric_aligned(ctx, "oi", close_df.index)
        if aligned_oi is not None:
            for s_idx, sym in enumerate(SYMBOLS):
                if sym not in aligned_oi.columns:
                    continue
                raw = pd.to_numeric(aligned_oi[sym], errors="coerce").to_numpy(
                    dtype=np.float64, na_value=np.nan
                )
                with np.errstate(invalid="ignore"):
                    raw = np.where(np.isfinite(raw) & (raw > 0.0), raw, np.nan)
                clean = _mask_m5_stale(raw, 36, 6)
                for h_i in range(1, n_bars):
                    if (
                        adj_1h[h_i]
                        and math.isfinite(clean[h_i])
                        and math.isfinite(clean[h_i - 1])
                    ):
                        lr = math.log(clean[h_i] / clean[h_i - 1])
                        if abs(lr) <= 1.0:
                            m5_do_1h[s_idx, 0, h_i] = lr
                for b_i in range(1, n_blks):
                    if not adj_12h[b_i]:
                        continue
                    hc = int(dec_idx[b_i])
                    hp = int(dec_idx[b_i - 1])
                    if not math.isfinite(clean[hc]):
                        continue
                    base_val = clean[hp]
                    if (not math.isfinite(base_val)) and (hp + 1 < hc):
                        base_val = clean[hp + 1]
                    if math.isfinite(base_val) and base_val > 0.0:
                        lr12 = math.log(clean[hc] / base_val)
                        if abs(lr12) <= 1.5:
                            m5_do_12h[s_idx, 0, b_i] = lr12
            del aligned_oi
    return m5_top, m5_glob, m5_do_1h, m5_do_12h


def _eval_pos_axis(cfg, pos_top, pos_glob, ln_close_blk, r_12h, vol_12h):
    n_sym, n_blks = ln_close_blk.shape
    z_pos = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    src = cfg["pos_src"]
    hf = cfg["hf"]
    hs = cfg["hs"]
    sign_mult = float(cfg["sign_mult"])

    if src == "kl_macd":
        for s_idx in range(n_sym):
            u_px = _causal_ema_1d(ln_close_blk[s_idx], hf) - _causal_ema_1d(ln_close_blk[s_idx], hs)
            for b_i in range(n_blks):
                if not math.isfinite(u_px[b_i]):
                    continue
                sl = u_px[max(0, b_i - W_90 + 1) : b_i + 1]
                fin = sl[np.isfinite(sl)]
                if len(fin) < 60:
                    continue
                rms = max(math.sqrt(float(np.mean(fin * fin))), 1e-4)
                z_pos[s_idx, b_i] = sign_mult * (float(u_px[b_i]) / rms)
        return z_pos

    if src == "kl_rvol":
        for s_idx in range(n_sym):
            raw_s = np.full(n_blks, np.nan, dtype=np.float64)
            for b_i in range(n_blks):
                r_b = float(r_12h[s_idx, b_i])
                if not math.isfinite(r_b):
                    continue
                w_rv = 1.0
                v_b = float(vol_12h[s_idx, b_i])
                if math.isfinite(v_b) and v_b > 0.0:
                    v_sl = vol_12h[s_idx, max(0, b_i - W_180 + 1) : b_i + 1]
                    v_fin = v_sl[np.isfinite(v_sl) & (v_sl > 0.0)]
                    if len(v_fin) >= 60:
                        med_v = float(np.median(v_fin))
                        if med_v > 0.0:
                            w_rv = max(0.5, min(2.0, v_b / med_v))
                raw_s[b_i] = r_b * w_rv
            sm = _causal_ema_1d(raw_s, hf)
            for b_i in range(n_blks):
                if not math.isfinite(sm[b_i]):
                    continue
                sl = sm[max(0, b_i - W_180 + 1) : b_i + 1]
                fin = sl[np.isfinite(sl)]
                if len(fin) < 60:
                    continue
                rms = max(math.sqrt(float(np.mean(fin * fin))), 1e-4)
                z_pos[s_idx, b_i] = sign_mult * (float(sm[b_i]) / rms)
        return z_pos

    if pos_top is None or pos_glob is None:
        return z_pos

    venues = tuple(cfg["pos_venues"])
    pos_mode = cfg["pos_mode"]
    stock_mode = bool(cfg["stock_mode"])
    ret_orth = bool(cfg["ret_orth"])
    pos_min_v = int(cfg["pos_min_v"])
    pos_req_coin = bool(cfg["pos_req_coin"])

    for s_idx in range(n_sym):
        u_px = _causal_ema_1d(ln_close_blk[s_idx], hf) - _causal_ema_1d(ln_close_blk[s_idx], hs)
        a_mat = {}
        u_mat = {}
        for v_id in venues:
            if pos_mode == "spread":
                a_v = pos_top[s_idx, v_id] - pos_glob[s_idx, v_id]
            elif pos_mode == "glob":
                a_v = -pos_glob[s_idx, v_id]
            else:
                a_v = pos_top[s_idx, v_id].copy()
            a_mat[v_id] = a_v
            if not stock_mode:
                u_mat[v_id] = _causal_ema_1d(a_v, hf) - _causal_ema_1d(a_v, hs)

        for b_i in range(n_blks):
            w0 = max(0, b_i - W_90 + 1)
            z_vals = []
            n_coin = 0
            for v_id in venues:
                if stock_mode:
                    cur_a = float(a_mat[v_id][b_i])
                    if not math.isfinite(cur_a):
                        continue
                    a_w = a_mat[v_id][w0 : b_i + 1]
                    a_fin = a_w[np.isfinite(a_w)]
                    if len(a_fin) < 60:
                        continue
                    med_a = float(np.median(a_fin))
                    d_a = a_fin - med_a
                    rms_a = max(math.sqrt(float(np.mean(d_a * d_a))), 1e-4)
                    z_v = (cur_a - med_a) / rms_a
                else:
                    cur_u = float(u_mat[v_id][b_i])
                    cur_p = float(u_px[b_i])
                    if not (math.isfinite(cur_u) and math.isfinite(cur_p)):
                        continue
                    u_w = u_mat[v_id][w0 : b_i + 1]
                    p_w = u_px[w0 : b_i + 1]
                    m = np.isfinite(u_w) & np.isfinite(p_w)
                    if int(np.sum(m)) < 60:
                        continue
                    u_m = u_w[m]
                    p_m = p_w[m]
                    rms_u = max(math.sqrt(float(np.mean(u_m * u_m))), 1e-4)
                    u_std = u_m / rms_u
                    if ret_orth:
                        rms_p = max(math.sqrt(float(np.mean(p_m * p_m))), 1e-4)
                        p_std = p_m / rms_p
                        denom = float(np.dot(p_std, p_std))
                        b_v = float(np.dot(u_std, p_std)) / denom if denom > 1e-10 else 0.0
                        b_v = max(-2.0, min(2.0, b_v))
                        e_std = u_std - b_v * p_std
                        rms_e = max(math.sqrt(float(np.mean(e_std * e_std))), FLOOR_E)
                        z_v = float(e_std[-1]) / rms_e
                    else:
                        z_v = float(u_std[-1])

                z_vals.append(z_v)
                if (src == "hb") and (v_id in (0, 1)):
                    n_coin += 1

            if len(z_vals) >= pos_min_v and ((not pos_req_coin) or (n_coin >= 1)):
                z_pos[s_idx, b_i] = sign_mult * (sum(z_vals) / float(len(z_vals)))

    return z_pos


def _eval_oi_axis(cfg, do_1h, do_12h, r_1h, r_12h, dec_idx):
    n_sym, n_blks = r_12h.shape
    z_oi = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    m_oi_phys = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    if cfg["oi_src"] == "none" or cfg["gate_mode"] == "none" or do_12h is None or do_1h is None:
        return z_oi, m_oi_phys

    oi_venues = tuple(cfg["oi_venues"])
    oi_pool = cfg["oi_pool"]
    oi_min_v = int(cfg["oi_min_v"])
    oi_req_coin = bool(cfg["oi_req_coin"])
    oi_mode = cfg["oi_mode"]
    oi_orth = bool(cfg["oi_orth"])
    use_med_oi = bool(cfg["use_med_oi"])
    hoi = cfg["hoi"]

    for s_idx in range(n_sym):
        d_c = np.full((do_12h.shape[1], n_blks), np.nan, dtype=np.float64)
        for v_id in oi_venues:
            for b_i in range(1, n_blks):
                raw_12 = float(do_12h[s_idx, v_id, b_i])
                r_b = float(r_12h[s_idx, b_i])
                if not (math.isfinite(raw_12) and math.isfinite(r_b)):
                    continue
                gamma_v = np.nan
                if oi_mode == "disc_1h":
                    hc = int(dec_idx[b_i])
                    h0 = max(0, hc - W_120_H + 1)
                    d_sl = do_1h[s_idx, v_id, h0 : hc + 1]
                    r_sl = r_1h[s_idx, h0 : hc + 1]
                    m = np.isfinite(d_sl) & np.isfinite(r_sl)
                    if int(np.sum(m)) >= 240:
                        d_m = d_sl[m]
                        r_m = r_sl[m]
                        q75 = float(np.quantile(np.abs(r_m), 0.75))
                        calm = np.abs(r_m) <= q75
                        if int(np.sum(calm)) >= 120:
                            d_c0 = d_m[calm]
                            r_c0 = r_m[calm]
                        else:
                            d_c0 = d_m
                            r_c0 = r_m
                        rc = r_c0 - float(np.mean(r_c0))
                        dc = d_c0 - float(np.mean(d_c0))
                        var_r = float(np.dot(rc, rc))
                        if var_r > 1e-12:
                            beta = float(np.dot(dc, rc)) / var_r
                            if beta >= 0.5:
                                gamma_v = 1.0
                            elif beta <= -0.5:
                                gamma_v = -1.0
                            else:
                                gamma_v = 0.0
                else:
                    b0 = max(0, b_i - W_120_B + 1)
                    d_sl = do_12h[s_idx, v_id, b0 : b_i + 1]
                    r_sl = r_12h[s_idx, b0 : b_i + 1]
                    m = np.isfinite(d_sl) & np.isfinite(r_sl)
                    if int(np.sum(m)) >= 60:
                        d_m = d_sl[m]
                        r_m = r_sl[m]
                        q75 = float(np.quantile(np.abs(r_m), 0.75))
                        calm = np.abs(r_m) <= q75
                        if int(np.sum(calm)) >= 40:
                            d_c0 = d_m[calm]
                            r_c0 = r_m[calm]
                        else:
                            d_c0 = d_m
                            r_c0 = r_m
                        rc = r_c0 - float(np.mean(r_c0))
                        dc = d_c0 - float(np.mean(d_c0))
                        var_r = float(np.dot(rc, rc))
                        if var_r > 1e-12:
                            gamma_v = max(-1.5, min(1.5, float(np.dot(dc, rc)) / var_r))

                if math.isfinite(gamma_v):
                    val_dc = raw_12 - gamma_v * r_b
                    d_c[v_id, b_i] = max(-1.5, min(1.5, val_dc))

        dc_pool = np.full(n_blks, np.nan, dtype=np.float64)
        for b_i in range(n_blks):
            if oi_pool == "core4_50_50":
                usdt_v = float(d_c[0, b_i])
                usdt_ok = math.isfinite(usdt_v)
                coin_vals = [
                    float(d_c[v_id, b_i])
                    for v_id in (1, 2, 3)
                    if math.isfinite(float(d_c[v_id, b_i]))
                ]
                n_coin = len(coin_vals)
                n_tot = (1 if usdt_ok else 0) + n_coin
                if n_tot >= oi_min_v and ((not oi_req_coin) or (n_coin >= 1)):
                    if usdt_ok and n_coin >= 1:
                        dc_pool[b_i] = 0.5 * usdt_v + 0.5 * (sum(coin_vals) / float(n_coin))
                    elif n_coin >= 2:
                        dc_pool[b_i] = sum(coin_vals) / float(n_coin)
            else:
                vals = [
                    float(d_c[v_id, b_i])
                    for v_id in oi_venues
                    if math.isfinite(float(d_c[v_id, b_i]))
                ]
                if len(vals) >= oi_min_v:
                    dc_pool[b_i] = sum(vals) / float(len(vals))

        m_oi = _causal_ema_1d(dc_pool, hoi)
        m_r = _causal_ema_1d(r_12h[s_idx], hoi)
        m_ar = _causal_ema_1d(np.abs(r_12h[s_idx]), hoi)

        for b_i in range(n_blks):
            if not (
                math.isfinite(m_oi[b_i])
                and math.isfinite(m_r[b_i])
                and math.isfinite(m_ar[b_i])
            ):
                continue
            w0 = max(0, b_i - W_90 + 1)
            yw = m_oi[w0 : b_i + 1]
            mrw = m_r[w0 : b_i + 1]
            maw = m_ar[w0 : b_i + 1]
            m = np.isfinite(yw) & np.isfinite(mrw) & np.isfinite(maw)
            if int(np.sum(m)) < 60:
                continue
            y_v = yw[m]
            mr_v = mrw[m]
            ma_v = maw[m]
            m_oi_phys[s_idx, b_i] = float(m_oi[b_i])

            if oi_orth:
                if use_med_oi:
                    yc = y_v - float(np.mean(y_v))
                    x0 = mr_v - float(np.mean(mr_v))
                    x1 = ma_v - float(np.mean(ma_v))
                    xtx00 = float(np.dot(x0, x0)) + 1e-10
                    xtx01 = float(np.dot(x0, x1))
                    xtx11 = float(np.dot(x1, x1)) + 1e-10
                    xty0 = float(np.dot(x0, yc))
                    xty1 = float(np.dot(x1, yc))
                    det = xtx00 * xtx11 - xtx01 * xtx01
                    if abs(det) > 1e-18:
                        c0 = (xtx11 * xty0 - xtx01 * xty1) / det
                        c1 = (xtx00 * xty1 - xtx01 * xty0) / det
                    else:
                        c0, c1 = 0.0, 0.0
                    res_w = yc - c0 * x0 - c1 * x1
                    med_res = float(np.median(res_w))
                    d_res = res_w - med_res
                    sc = max(math.sqrt(float(np.mean(d_res * d_res))), 1e-4)
                    z_oi[s_idx, b_i] = float(d_res[-1]) / sc
                else:
                    x0 = mr_v
                    x1 = ma_v - float(np.mean(ma_v))
                    xtx00 = float(np.dot(x0, x0)) + 1e-10
                    xtx01 = float(np.dot(x0, x1))
                    xtx11 = float(np.dot(x1, x1)) + 1e-10
                    xty0 = float(np.dot(x0, y_v))
                    xty1 = float(np.dot(x1, y_v))
                    det = xtx00 * xtx11 - xtx01 * xtx01
                    if abs(det) > 1e-18:
                        c0 = (xtx11 * xty0 - xtx01 * xty1) / det
                        c1 = (xtx00 * xty1 - xtx01 * xty0) / det
                    else:
                        c0, c1 = 0.0, 0.0
                    res_w = y_v - c0 * x0 - c1 * x1
                    sc = max(math.sqrt(float(np.mean(res_w * res_w))), 1e-4)
                    z_oi[s_idx, b_i] = float(res_w[-1]) / sc
            else:
                if use_med_oi:
                    med_y = float(np.median(y_v))
                    d_y = y_v - med_y
                    sc = max(math.sqrt(float(np.mean(d_y * d_y))), 1e-4)
                    z_oi[s_idx, b_i] = float(d_y[-1]) / sc
                else:
                    sc = max(math.sqrt(float(np.mean(y_v * y_v))), 1e-4)
                    z_oi[s_idx, b_i] = float(y_v[-1]) / sc

    return z_oi, m_oi_phys


def _run_state_machine(cfg, z_pos, z_oi, m_oi_phys):
    n_sym, n_blks = z_pos.shape
    blk_side = np.zeros((n_sym, n_blks), dtype=np.float64)
    gate_mode = cfg["gate_mode"]
    onset_only = bool(cfg["onset_only"])
    phys_exp = bool(cfg["phys_exp"])

    for s_idx in range(n_sym):
        pos_side = 0
        wave_dir = 0
        wave_age = -1
        na_streak = 0
        for b_i in range(n_blks):
            zp = float(z_pos[s_idx, b_i])
            if not math.isfinite(zp):
                na_streak += 1
                if na_streak >= 3:
                    pos_side = 0
                    wave_dir = 0
                    wave_age = -1
                blk_side[s_idx, b_i] = float(pos_side)
                continue

            na_streak = 0
            if wave_dir == 1:
                if zp <= 0.0:
                    wave_dir = 0
                    wave_age = -1
                else:
                    wave_age += 1
            elif wave_dir == -1:
                if zp >= 0.0:
                    wave_dir = 0
                    wave_age = -1
                else:
                    wave_age += 1

            if wave_dir == 0:
                if zp >= ENTRY_Z:
                    wave_dir = 1
                    wave_age = 0
                elif zp <= -ENTRY_Z:
                    wave_dir = -1
                    wave_age = 0

            if pos_side == 1 and zp <= 0.0:
                pos_side = 0
            elif pos_side == -1 and zp >= 0.0:
                pos_side = 0

            if pos_side == 0:
                onset_ok = (wave_age == 0) if onset_only else (abs(zp) >= ENTRY_Z)
                cand_dir = wave_dir if onset_ok else 0
                if cand_dir != 0:
                    if gate_mode == "none":
                        gate_ok = True
                    else:
                        zo = float(z_oi[s_idx, b_i])
                        mp = float(m_oi_phys[s_idx, b_i])
                        if not (math.isfinite(zo) and math.isfinite(mp)):
                            gate_ok = False
                        else:
                            expanded = (zo >= OI_THR) and ((not phys_exp) or (mp > 0.0))
                            gate_ok = expanded if gate_mode == "expand" else (not expanded)
                    if gate_ok:
                        pos_side = cand_dir

            blk_side[s_idx, b_i] = float(pos_side)

    return blk_side


def _compute_vol_weights(r_1h, dec_idx):
    n_sym = r_1h.shape[0]
    n_blks = len(dec_idx)
    blk_mag = np.zeros((n_sym, n_blks), dtype=np.float64)
    ann_scale = math.sqrt(8760.0)
    for s_idx in range(n_sym):
        for b_i in range(n_blks):
            hc = int(dec_idx[b_i])
            sl = r_1h[s_idx, max(0, hc - VOL_WIN_H + 1) : hc + 1]
            fin = sl[np.isfinite(sl)]
            if len(fin) < VOL_MIN_H:
                continue
            ann_vol = float(np.std(fin, ddof=1)) * ann_scale
            blk_mag[s_idx, b_i] = min(MAX_SYM_W, TARGET_VOL / max(ann_vol, VOL_FLOOR))
    return blk_mag


def target_weights(ctx, params=None):
    raw_p = None
    if params is not None:
        raw_p = params.get("profile")
    p_name = "p01" if raw_p is None else str(raw_p)
    if p_name not in PROFILE_OVERRIDES:
        raise ValueError("Unknown profile: " + p_name)
    cfg = _make_cfg(p_name)

    if ctx is None:
        return pd.DataFrame(columns=list(SYMBOLS), dtype=np.float64)
    close_df = ctx.close
    if close_df is None:
        return pd.DataFrame(columns=list(SYMBOLS), dtype=np.float64)
    out_cols = [s for s in SYMBOLS if s in close_df.columns]
    if len(close_df) == 0:
        return pd.DataFrame(index=close_df.index, columns=out_cols, dtype=np.float64)

    n_bars = len(close_df)
    n_sym = len(SYMBOLS)
    bar_start_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_start_ms + BAR_MS
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    dec_idx = np.flatnonzero(((bar_close_ms - shift_ms) % BLK_MS) == 0).astype(np.int64)
    n_blks = len(dec_idx)
    if n_blks < 2:
        return pd.DataFrame(0.0, index=close_df.index, columns=out_cols, dtype=np.float64)

    blk_close_ms = bar_close_ms[dec_idx]
    blk_start_ms = blk_close_ms - BLK_MS
    adj_1h = np.zeros(n_bars, dtype=bool)
    adj_1h[1:] = (bar_start_ms[1:] - bar_start_ms[:-1]) == BAR_MS
    adj_12h = np.zeros(n_blks, dtype=bool)
    adj_12h[1:] = (blk_close_ms[1:] - blk_close_ms[:-1]) == BLK_MS

    close_arr = np.full((n_sym, n_bars), np.nan, dtype=np.float64)
    for s_idx, sym in enumerate(SYMBOLS):
        if sym in close_df.columns:
            c_v = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(
                dtype=np.float64, na_value=np.nan
            )
            with np.errstate(invalid="ignore"):
                close_arr[s_idx] = np.where(np.isfinite(c_v) & (c_v > 0.0), c_v, np.nan)

    r_1h = np.full((n_sym, n_bars), np.nan, dtype=np.float64)
    if n_bars > 1:
        with np.errstate(invalid="ignore", divide="ignore"):
            lr_all = np.log(close_arr[:, 1:] / close_arr[:, :-1])
        r_1h[:, 1:] = np.where(adj_1h[1:][None, :], lr_all, np.nan)

    with np.errstate(invalid="ignore", divide="ignore"):
        ln_close_blk = np.log(close_arr[:, dec_idx])
    r_12h = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    r_12h[:, 1:] = np.where(
        adj_12h[1:][None, :], ln_close_blk[:, 1:] - ln_close_blk[:, :-1], np.nan
    )

    vol_12h = np.full((n_sym, n_blks), np.nan, dtype=np.float64)
    if cfg["pos_src"] == "kl_rvol":
        vol_df = ctx.volume
        if vol_df is not None and len(vol_df) > 0:
            vol_al = vol_df.reindex(close_df.index)
            for s_idx, sym in enumerate(SYMBOLS):
                if sym not in vol_al.columns:
                    continue
                v_arr = pd.to_numeric(vol_al[sym], errors="coerce").to_numpy(
                    dtype=np.float64, na_value=np.nan
                )
                for b_i in range(1, n_blks):
                    if not adj_12h[b_i]:
                        continue
                    hc = int(dec_idx[b_i])
                    hp = int(dec_idx[b_i - 1])
                    sl = v_arr[hp + 1 : hc + 1]
                    fin = sl[np.isfinite(sl) & (sl >= 0.0)]
                    if len(fin) >= 6:
                        vol_12h[s_idx, b_i] = float(np.sum(fin))
            del vol_al

    pos_top = None
    pos_glob = None
    do_1h = None
    do_12h = None

    if cfg["pos_src"] == "hb":
        active_pv = tuple(cfg["pos_venues"])
        if cfg["pos_mode"] in ("spread", "top"):
            pos_top = _ingest_pos(
                ctx, "hb_top_trader_accounts", blk_start_ms, blk_close_ms, adj_12h, active_pv
            )
        else:
            pos_top = np.full((n_sym, len(POS_VENUES), n_blks), np.nan, dtype=np.float64)
        if cfg["pos_mode"] in ("spread", "glob"):
            pos_glob = _ingest_pos(
                ctx, "hb_global_accounts", blk_start_ms, blk_close_ms, adj_12h, active_pv
            )
        else:
            pos_glob = np.full((n_sym, len(POS_VENUES), n_blks), np.nan, dtype=np.float64)

    if cfg["oi_src"] == "hb":
        do_1h, do_12h = _ingest_hb_oi(
            ctx,
            bar_start_ms,
            bar_close_ms,
            dec_idx,
            adj_1h,
            adj_12h,
            tuple(cfg["oi_venues"]),
        )

    need_m5_pos = cfg["pos_src"] == "m5"
    need_m5_oi = cfg["oi_src"] == "m5"
    if need_m5_pos or need_m5_oi:
        m5_top, m5_glob, m5_do_1h, m5_do_12h = _ingest_m5(
            ctx, close_df, dec_idx, adj_1h, adj_12h, need_m5_pos, need_m5_oi
        )
        if need_m5_pos:
            pos_top = m5_top
            pos_glob = m5_glob
        if need_m5_oi:
            do_1h = m5_do_1h
            do_12h = m5_do_12h

    z_pos = _eval_pos_axis(cfg, pos_top, pos_glob, ln_close_blk, r_12h, vol_12h)
    z_oi, m_oi_phys = _eval_oi_axis(cfg, do_1h, do_12h, r_1h, r_12h, dec_idx)
    blk_side = _run_state_machine(cfg, z_pos, z_oi, m_oi_phys)
    blk_mag = _compute_vol_weights(r_1h, dec_idx)
    blk_w = blk_side * blk_mag

    d_b = int(cfg["delay_b"])
    if d_b > 0:
        shifted = np.zeros_like(blk_w)
        if d_b < n_blks:
            shifted[:, d_b:] = blk_w[:, :-d_b]
        blk_w = shifted

    leg = cfg["leg_filter"]
    if leg == "long":
        blk_w = np.maximum(blk_w, 0.0)
    elif leg == "short":
        blk_w = np.minimum(blk_w, 0.0)

    bar_w = np.zeros((n_sym, n_bars), dtype=np.float64)
    for b_i in range(n_blks):
        h0 = int(dec_idx[b_i])
        h1 = int(dec_idx[b_i + 1]) if (b_i + 1) < n_blks else n_bars
        bar_w[:, h0:h1] = blk_w[:, b_i : b_i + 1]

    data = {sym: bar_w[s_idx] for s_idx, sym in enumerate(SYMBOLS) if sym in out_cols}
    return pd.DataFrame(data, index=close_df.index, columns=out_cols, dtype=np.float64)
