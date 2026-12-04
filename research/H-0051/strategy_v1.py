import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_funding_rate@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "funding",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
BASE_RAW_START_MS = 1702627200000
BASE_MEAN_START_MS = 1703923200000
BASE_ACTIVE_START_MS = 1711958400000
W90_BLKS = 270
MIN_W90 = 135
W180_BLKS = 540
MIN_W180 = 270
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
MAX_SYM_W = 0.175
TRIM_RATIO = 1.50
STAT_BASE_PCT = 0.01
CORE3_VENUES = ("binance_perp_stable", "binance_perp_coin", "bybit_perp_coin")
COIN_VENUES = frozenset(("binance_perp_coin", "bybit_perp_coin"))


def _mk_prof(
    h_ret=12,
    h_basis=4,
    w_b=0.50,
    comb="lin",
    entry_align=True,
    entry_trend_floor=0.15,
    hold_trend_cap=0.15,
    basis_src="hb_ind",
    venues=CORE3_VENUES,
    min_v=2,
    req_coin=True,
    basis_sign=-1.0,
    sign_mult=1.0,
    use_base_anchor=False,
    floor_f=0.002,
    theta_in=0.20,
    theta_out=0.05,
    shift_h=-1,
    delay=0,
    leg_mode="both",
):
    return {
        "h_ret": int(h_ret),
        "h_basis": int(h_basis),
        "w_b": float(w_b),
        "comb": str(comb),
        "entry_align": bool(entry_align),
        "entry_trend_floor": float(entry_trend_floor),
        "hold_trend_cap": float(hold_trend_cap),
        "basis_src": str(basis_src),
        "venues": tuple(venues),
        "min_v": int(min_v),
        "req_coin": bool(req_coin),
        "basis_sign": float(basis_sign),
        "sign_mult": float(sign_mult),
        "use_base_anchor": bool(use_base_anchor),
        "floor_f": float(floor_f),
        "theta_in": float(theta_in),
        "theta_out": float(theta_out),
        "shift_h": int(shift_h),
        "delay": int(delay),
        "leg_mode": str(leg_mode),
    }


PROFILES = {
    "p01": _mk_prof(),
    "p02": _mk_prof(h_ret=15),
    "p03": _mk_prof(h_ret=9),
    "p04": _mk_prof(delay=1),
    "p05": _mk_prof(
        w_b=0.00,
        comb="price_only",
        basis_src="none",
        venues=(),
        min_v=0,
        req_coin=False,
        theta_in=0.40,
        theta_out=0.10,
    ),
    "p06": _mk_prof(
        h_ret=15,
        w_b=0.00,
        comb="price_only",
        basis_src="none",
        venues=(),
        min_v=0,
        req_coin=False,
        theta_in=0.40,
        theta_out=0.10,
    ),
    "p07": _mk_prof(
        h_ret=9,
        w_b=0.00,
        comb="price_only",
        basis_src="none",
        venues=(),
        min_v=0,
        req_coin=False,
        theta_in=0.40,
        theta_out=0.10,
    ),
    "p08": _mk_prof(
        w_b=0.00,
        comb="price_only",
        basis_src="none",
        venues=(),
        min_v=0,
        req_coin=False,
        theta_in=0.20,
        theta_out=0.05,
    ),
    "p09": _mk_prof(entry_align=False, entry_trend_floor=0.0, hold_trend_cap=0.0),
    "p10": _mk_prof(comb="mult_brake", theta_in=0.40, theta_out=0.10),
    "p11": _mk_prof(
        w_b=1.00,
        comb="basis_only",
        entry_align=False,
        entry_trend_floor=0.0,
        hold_trend_cap=0.0,
        theta_in=0.40,
        theta_out=0.10,
    ),
    "p12": _mk_prof(basis_sign=1.0),
    "p13": _mk_prof(comb="q1q4_min", theta_in=0.20, theta_out=0.05),
    "p14": _mk_prof(sign_mult=-1.0),
    "p15": _mk_prof(
        basis_src="native_funding",
        venues=("native_funding",),
        min_v=1,
        req_coin=False,
        shift_h=1,
    ),
    "p16": _mk_prof(
        h_ret=15,
        basis_src="native_funding",
        venues=("native_funding",),
        min_v=1,
        req_coin=False,
        shift_h=1,
    ),
    "p17": _mk_prof(
        h_ret=9,
        basis_src="native_funding",
        venues=("native_funding",),
        min_v=1,
        req_coin=False,
        shift_h=1,
    ),
    "p18": _mk_prof(
        w_b=0.00,
        comb="rvol_ret",
        entry_align=False,
        entry_trend_floor=0.0,
        hold_trend_cap=0.0,
        basis_src="none",
        venues=(),
        min_v=0,
        req_coin=False,
        floor_f=0.0,
        theta_in=1.00,
        theta_out=0.25,
    ),
    "p19": _mk_prof(
        basis_src="metrics_retail",
        venues=("metrics_retail",),
        min_v=1,
        req_coin=False,
        floor_f=0.25,
    ),
    "p20": _mk_prof(basis_src="hb_settle", shift_h=1),
    "p21": _mk_prof(use_base_anchor=True),
    "p22": _mk_prof(h_basis=12),
    "p23": _mk_prof(
        venues=("binance_perp_coin", "bybit_perp_coin"),
        min_v=1,
        req_coin=True,
    ),
    "p24": _mk_prof(
        venues=("binance_perp_stable",),
        min_v=1,
        req_coin=False,
    ),
    "p25": _mk_prof(
        venues=("binance_perp_coin",),
        min_v=1,
        req_coin=True,
    ),
    "p26": _mk_prof(
        venues=("bybit_perp_coin",),
        min_v=1,
        req_coin=True,
    ),
    "p27": _mk_prof(min_v=3),
    "p28": _mk_prof(shift_h=3),
    "p29": _mk_prof(leg_mode="long"),
    "p30": _mk_prof(leg_mode="short"),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(idx, pd.DatetimeIndex):
        dt = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
        epoch = pd.Timestamp("1970-01-01T00:00:00Z")
        return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype) and not idx.isna().any():
        return idx.to_numpy(dtype=np.int64)
    arr = pd.to_numeric(pd.Index(idx), errors="coerce").to_numpy(dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError("Non-finite index timestamp")
    return arr.astype(np.int64)


def _series_to_float64(ser):
    if pd.api.types.is_integer_dtype(ser.dtype) or pd.api.types.is_float_dtype(ser.dtype):
        return ser.to_numpy(dtype=np.float64, na_value=np.nan)
    return pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64)


def _ema_valid_mask(fin_arr, half_life, allow_mask):
    n = len(fin_arr)
    if n == 0:
        return np.empty(0, dtype=bool)
    k_len = 3 * half_life + 1
    k_w = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(half_life))
    w_tot = float(np.sum(k_w))
    w_sum = np.convolve(fin_arr.astype(np.float64), k_w, mode="full")[:n]
    return fin_arr & allow_mask & (w_sum >= 0.50 * w_tot) & (w_sum > 0.0)


def _ema_clip_free(x, half_life, allow_mask):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    k_len = 3 * half_life + 1
    k_w = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(half_life))
    w_tot = float(np.sum(k_w))
    fin = np.isfinite(x)
    vals = np.where(fin, x, 0.0)
    num = np.convolve(vals, k_w, mode="full")[:n]
    w_sum = np.convolve(fin.astype(np.float64), k_w, mode="full")[:n]
    ok = fin & allow_mask & (w_sum >= 0.50 * w_tot) & (w_sum > 0.0)
    out[ok] = num[ok] / w_sum[ok]
    return out


def _compute_dense_1h_and_vol(close_vals, bar_close_ms):
    h0 = int(bar_close_ms[0])
    h_idx = ((bar_close_ms - h0) // BAR_MS).astype(np.int64)
    n_h = int(h_idx[-1]) + 1
    dense_px = np.full(n_h, np.nan, dtype=np.float64)
    clean_px = np.where(np.isfinite(close_vals) & (close_vals > 0.0), close_vals, np.nan)
    dense_px[h_idx] = clean_px
    r_1h = np.full(n_h, np.nan, dtype=np.float64)
    if n_h > 1:
        p0 = dense_px[:-1]
        p1 = dense_px[1:]
        ok_r = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.full(n_h - 1, np.nan, dtype=np.float64)
        lr[ok_r] = np.log(p1[ok_r] / p0[ok_r])
        lr[np.abs(lr) > 1.0] = np.nan
        r_1h[1:] = lr

    def _roll_vol(r_arr, win, min_cnt):
        fin = np.isfinite(r_arr)
        rv = np.where(fin, r_arr, 0.0)
        c_cnt = np.concatenate(([0], np.cumsum(fin.astype(np.int64))))
        c_sum = np.concatenate(([0.0], np.cumsum(rv)))
        c_sq = np.concatenate(([0.0], np.cumsum(rv * rv)))
        end = np.arange(1, len(r_arr) + 1)
        start = np.maximum(0, end - win)
        cnt = c_cnt[end] - c_cnt[start]
        s1 = c_sum[end] - c_sum[start]
        s2 = c_sq[end] - c_sq[start]
        vol = np.full(len(r_arr), np.nan, dtype=np.float64)
        ok = cnt >= min_cnt
        n_ok = cnt[ok].astype(np.float64)
        var = np.maximum(0.0, (s2[ok] - (s1[ok] * s1[ok]) / n_ok) / np.maximum(n_ok - 1.0, 1.0))
        vol[ok] = np.sqrt(var) * np.sqrt(8760.0)
        return vol

    sig2 = _roll_vol(r_1h, 48, 24)
    sig20 = _roll_vol(r_1h, 480, 240)
    sig_eff_h = np.where(np.isfinite(sig2) & np.isfinite(sig20), np.maximum(sig2, sig20), np.nan)
    return dense_px, r_1h, h_idx, h0, sig_eff_h[h_idx]


def _price_flat_24h(dense_px, hi):
    lo = max(0, hi - 23)
    sl = dense_px[lo : hi + 1]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if hi >= 23 and len(fin) < 2:
        return True
    if len(fin) < 2:
        return False
    med_p = float(np.median(fin))
    if med_p <= 1e-30:
        return True
    return float(np.max(fin) - np.min(fin)) <= 1e-12 * med_p


def _map_unique_codes(series, allowed_map):
    codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(len(uniques), -1, dtype=np.int16)
    for i, u in enumerate(uniques):
        if pd.isna(u):
            continue
        k = str(u).strip()
        if k in allowed_map:
            lut[i] = allowed_map[k]
    out = np.full(len(codes), -1, dtype=np.int16)
    valid = codes >= 0
    if np.any(valid):
        out[valid] = lut[codes[valid]]
    return out


def _ingest_hb_funding(
    rows,
    venues,
    col_name,
    agg_mode,
    bar_close_ms,
    cid_bars,
    cid0,
    n_blk,
    block_close_ms,
    block_has_close,
    shift_ms,
    raw_start_ms,
):
    n_sym = len(SYMBOLS)
    n_ex = len(venues)
    out = np.full((n_sym, n_ex, n_blk), np.nan, dtype=np.float64)
    if rows is None or len(rows) == 0 or n_ex == 0:
        return out
    req_cols = ("symbol", "exchange", "variant", "ts", "available_ts", col_name)
    for col in req_cols:
        if col not in rows.columns:
            return out
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {v: i for i, v in enumerate(venues)}
    var_map = {"native": 0}
    sym_c = _map_unique_codes(rows["symbol"], sym_map)
    ex_c = _map_unique_codes(rows["exchange"], ex_map)
    var_c = _map_unique_codes(rows["variant"], var_map)
    m_meta = (sym_c >= 0) & (ex_c >= 0) & (var_c == 0)
    if not np.any(m_meta):
        return out
    idx_meta = np.flatnonzero(m_meta)
    av_num = _series_to_float64(rows["available_ts"].iloc[idx_meta])
    ts_num = _series_to_float64(rows["ts"].iloc[idx_meta])
    max_close_ms = int(bar_close_ms[-1])
    m_ts = (
        np.isfinite(av_num)
        & np.isfinite(ts_num)
        & (av_num > 0.0)
        & (av_num <= float(max_close_ms))
        & (av_num >= ts_num)
    )
    if not np.any(m_ts):
        return out
    idx_sel = idx_meta[m_ts]
    av = av_num[m_ts].astype(np.int64)
    ts = ts_num[m_ts].astype(np.int64)
    sc = sym_c[idx_sel]
    ec = ex_c[idx_sel]
    pos = np.searchsorted(bar_close_ms, av, side="left")
    m_pos = pos < len(bar_close_ms)
    if not np.any(m_pos):
        return out
    idx_sel, av, ts, sc, ec, pos = (
        idx_sel[m_pos],
        av[m_pos],
        ts[m_pos],
        sc[m_pos],
        ec[m_pos],
        pos[m_pos],
    )
    row_cid = (av - shift_ms - 1) // BLOCK_MS + 1
    b_idx = row_cid - cid0
    m_blk = (cid_bars[pos] == row_cid) & (b_idx >= 0) & (b_idx < n_blk)
    if not np.any(m_blk):
        return out
    idx_sel, av, ts, sc, ec = (
        idx_sel[m_blk],
        av[m_blk],
        ts[m_blk],
        sc[m_blk],
        ec[m_blk],
    )
    b_idx = b_idx[m_blk].astype(np.int64)
    m_win = (
        block_has_close[b_idx]
        & (av > (block_close_ms[b_idx] - BAR_MS))
        & (av <= block_close_ms[b_idx])
    )
    if not np.any(m_win):
        return out
    idx_sel, av, ts, sc, ec, b_idx = (
        idx_sel[m_win],
        av[m_win],
        ts[m_win],
        sc[m_win],
        ec[m_win],
        b_idx[m_win],
    )

    raw_s = rows[col_name].iloc[idx_sel]
    non_null = raw_s.notna().to_numpy(dtype=bool)
    vals_f = _series_to_float64(raw_s)
    bad = non_null & ((~np.isfinite(vals_f)) | (np.abs(vals_f) > 5.0))
    corrupt_blk = np.zeros((n_sym, n_ex, n_blk), dtype=np.int32)
    if np.any(bad):
        np.add.at(corrupt_blk, (sc[bad], ec[bad], b_idx[bad]), 1)

    key_u = (sc.astype(np.int32) * n_ex + ec.astype(np.int32)).astype(np.int32)
    is_sorted = True
    if len(key_u) > 1:
        k_gt = key_u[:-1] > key_u[1:]
        k_eq = key_u[:-1] == key_u[1:]
        a_gt = av[:-1] > av[1:]
        a_eq = av[:-1] == av[1:]
        t_gt = ts[:-1] > ts[1:]
        is_sorted = not bool(np.any(k_gt | (k_eq & a_gt) | (k_eq & a_eq & t_gt)))
    if not is_sorted:
        order = np.lexsort((ts, av, key_u))
        key_u = key_u[order]
        av = av[order]
        sc = sc[order]
        ec = ec[order]
        b_idx = b_idx[order]
        vals_f = vals_f[order]

    keep = np.ones(len(key_u), dtype=bool)
    if len(key_u) > 1:
        keep[:-1] = (key_u[:-1] != key_u[1:]) | (av[:-1] != av[1:])
    sc, ec, b_idx, vals_f = sc[keep], ec[keep], b_idx[keep], vals_f[keep]

    fin = np.isfinite(vals_f) & (np.abs(vals_f) <= 5.0) & (corrupt_blk[sc, ec, b_idx] == 0)
    if not np.any(fin):
        return out
    sc, ec, b_idx, vals_f = sc[fin], ec[fin], b_idx[fin], vals_f[fin]
    grp = (sc.astype(np.int64) * n_ex + ec.astype(np.int64)) * n_blk + b_idx
    g_ord = np.argsort(grp, kind="mergesort")
    grp_s = grp[g_ord]
    val_s = vals_f[g_ord]
    starts = np.concatenate(([0], np.flatnonzero(grp_s[1:] != grp_s[:-1]) + 1))
    ends = np.concatenate((starts[1:], [len(grp_s)]))
    for st, en in zip(starts, ends):
        g = int(grp_s[st])
        b = g % n_blk
        rem = g // n_blk
        e = rem % n_ex
        s = rem // n_ex
        if block_close_ms[b] < raw_start_ms:
            continue
        sl = val_s[st:en]
        out[s, e, b] = float(sl[-1]) if agg_mode == "last_post_settle" else float(np.median(sl))
    return out


def _ingest_native_funding(
    ctx,
    close_df,
    bar_close_ms,
    cid_bars,
    cid0,
    n_blk,
    block_close_ms,
    block_has_close,
    close_bar_pos,
    raw_start_ms,
):
    n_sym = len(SYMBOLS)
    out = np.full((n_sym, 1, n_blk), np.nan, dtype=np.float64)
    fr_df = ctx.funding_rate
    if fr_df is None or len(fr_df) == 0:
        return out
    try:
        fi_df = ctx.funding_interval_hours
    except AttributeError:
        fi_df = None
    fw = fr_df.reindex(close_df.index)
    iw = fi_df.reindex(close_df.index) if (fi_df is not None and len(fi_df) > 0) else None
    b_all = (cid_bars - cid0).astype(np.int64)
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in fw.columns:
            continue
        raw_s = fw[sym]
        r_nn = raw_s.notna().to_numpy(dtype=bool)
        r_num = _series_to_float64(raw_s)
        if iw is not None and sym in iw.columns:
            ih_s = iw[sym]
            ih_nn = ih_s.notna().to_numpy(dtype=bool)
            ih_num = _series_to_float64(ih_s)
            zero_pad = ih_nn & r_nn & (ih_num == 0.0) & (r_num == 0.0)
            bad_ih = ih_nn & (~zero_pad) & ((~np.isfinite(ih_num)) | (ih_num <= 0.0) | (ih_num > 24.0))
            ih_eff = np.where(ih_nn & (~bad_ih) & (ih_num > 0.0), ih_num, 8.0)
        else:
            bad_ih = np.zeros(len(r_num), dtype=bool)
            ih_eff = np.full(len(r_num), 8.0, dtype=np.float64)
        vals = np.full(len(r_num), np.nan, dtype=np.float64)
        ok_v = np.isfinite(r_num) & (~bad_ih)
        if np.any(ok_v):
            vals[ok_v] = r_num[ok_v] * 100.0 * (8.0 / ih_eff[ok_v])
        bad = (r_nn & ((~np.isfinite(r_num)) | (~np.isfinite(vals)) | (np.abs(vals) > 5.0))) | bad_ih
        corrupt = np.zeros(n_blk, dtype=np.int32)
        if np.any(bad):
            vb = b_all[bad]
            vb = vb[(vb >= 0) & (vb < n_blk)]
            np.add.at(corrupt, vb, 1)
        for b in range(n_blk):
            if (not block_has_close[b]) or corrupt[b] > 0 or block_close_ms[b] < raw_start_ms:
                continue
            ci = int(close_bar_pos[b])
            if 0 <= ci < len(vals) and np.isfinite(vals[ci]) and vals[ci] != 0.0:
                out[s_i, 0, b] = float(vals[ci])
                continue
            lo_i = int(np.searchsorted(bar_close_ms, block_close_ms[b] - BLOCK_MS, side="right"))
            hi_i = int(np.searchsorted(bar_close_ms, block_close_ms[b], side="right"))
            if hi_i <= lo_i:
                continue
            sl = vals[lo_i:hi_i]
            fin = sl[np.isfinite(sl)]
            if len(fin) == 0:
                continue
            nz = fin[fin != 0.0]
            if len(nz) > 0:
                out[s_i, 0, b] = float(nz[-1])
            elif 0 <= ci < len(vals) and np.isfinite(vals[ci]):
                out[s_i, 0, b] = float(vals[ci])
            else:
                out[s_i, 0, b] = float(fin[-1])
    return out


def _ingest_metrics_retail(
    ctx,
    close_df,
    bar_close_ms,
    cid_bars,
    cid0,
    n_blk,
    block_close_ms,
    block_has_close,
    raw_start_ms,
):
    n_sym = len(SYMBOLS)
    out = np.full((n_sym, 1, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((n_sym, 1, n_blk), dtype=bool)
    m_df = ctx.metric("global_account_ls_ratio")
    if m_df is None or len(m_df) == 0:
        return out, frz
    mw = m_df.reindex(close_df.index)
    b_all = (cid_bars - cid0).astype(np.int64)
    for s_i, sym in enumerate(SYMBOLS):
        if sym not in mw.columns:
            continue
        raw_s = mw[sym]
        nn = raw_s.notna().to_numpy(dtype=bool)
        r_vals = _series_to_float64(raw_s)
        bad = nn & ((~np.isfinite(r_vals)) | (r_vals < 0.0) | (r_vals > 1000.0))
        corrupt = np.zeros(n_blk, dtype=np.int32)
        if np.any(bad):
            vb = b_all[bad]
            vb = vb[(vb >= 0) & (vb < n_blk)]
            np.add.at(corrupt, vb, 1)
        ok_p = nn & (~bad) & (r_vals > 0.0)
        p_pct = np.full(len(r_vals), np.nan, dtype=np.float64)
        if np.any(ok_p):
            rp = r_vals[ok_p]
            p_pct[ok_p] = 100.0 * rp / (1.0 + rp)
        for b in range(n_blk):
            if (not block_has_close[b]) or corrupt[b] > 0 or block_close_ms[b] < raw_start_ms:
                continue
            lo_b = int(np.searchsorted(bar_close_ms, block_close_ms[b] - BLOCK_MS, side="right"))
            hi_b = int(np.searchsorted(bar_close_ms, block_close_ms[b], side="right"))
            if hi_b <= lo_b:
                continue
            nn_b = nn[lo_b:hi_b]
            n_nb = int(np.sum(nn_b))
            if n_nb < 4:
                continue
            r_nb = r_vals[lo_b:hi_b][nn_b]
            pos_b = r_nb > 0.0
            if int(np.sum(~pos_b)) > 0.10 * n_nb:
                continue
            r_pos = r_nb[pos_b]
            if len(r_pos) < 4:
                continue
            out[s_i, 0, b] = float(np.mean(100.0 * r_pos / (1.0 + r_pos)))
            lo_32 = int(np.searchsorted(bar_close_ms, block_close_ms[b] - 4 * BLOCK_MS, side="right"))
            sl_32 = p_pct[lo_32:hi_b]
            fin_32 = sl_32[np.isfinite(sl_32)]
            if len(fin_32) >= 12 and len(np.unique(np.round(fin_32, 8))) < 3:
                frz[s_i, 0, b] = True
    return out, frz


def _enumerate_subsets_of_size(cands, k, req_coin):
    n = len(cands)
    if k <= 0 or k > n:
        return []
    subs = []
    idx = list(range(k))
    while True:
        sub = tuple(cands[j] for j in idx)
        if (not req_coin) or any(v in COIN_VENUES for v in sub):
            subs.append(sub)
        i = k - 1
        while i >= 0 and idx[i] == i + n - k:
            i -= 1
        if i < 0:
            break
        idx[i] += 1
        for j in range(i + 1, k):
            idx[j] = idx[j - 1] + 1
    return subs


def _is_stuck_72h(raw_v, eval_b, is_funding):
    lo = max(0, eval_b - 8)
    sl = raw_v[lo : eval_b + 1]
    fin = sl[np.isfinite(sl)]
    if len(fin) < 7:
        return False
    if float(np.max(fin) - np.min(fin)) > 1e-12:
        return False
    c_val = float(fin[-1])
    if is_funding and (abs(c_val - STAT_BASE_PCT) <= 5e-4 or abs(c_val) <= 5e-4):
        return False
    return True


def _eval_r_axis(r_8h_sym, eval_b, h_ret, block_close_ms, mean_start_ms):
    w0 = eval_b - W90_BLKS + 1
    off = 3 * h_ret
    we0 = w0 - off
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    r_ext = r_8h_sym[we0 : eval_b + 1]
    allow_ext = block_close_ms[we0 : eval_b + 1] >= mean_start_ms
    fin_ext = np.isfinite(r_ext)
    rm = fin_ext[off:]
    if (not rm[-1]) or int(np.sum(rm)) < MIN_W90:
        return False, False, np.nan
    em = _ema_valid_mask(fin_ext, h_ret, allow_ext)[off:]
    if (not em[-1]) or int(np.sum(em)) < MIN_W90:
        return False, False, np.nan

    tr_r = r_8h_sym[max(0, eval_b - 3) : eval_b + 1]
    tr_r_f = tr_r[np.isfinite(tr_r)]
    if len(tr_r_f) >= 3 and float(np.max(tr_r_f) - np.min(tr_r_f)) <= 1e-12:
        return True, True, np.nan
    r_fin = r_ext[off:][rm]
    sd_r0 = float(np.std(r_fin, ddof=1))
    if sd_r0 <= 1e-12:
        return True, True, np.nan
    sc_r0 = max(1.4826 * float(np.median(np.abs(r_fin))), 0.5 * sd_r0)
    if (not np.isfinite(sc_r0)) or sc_r0 <= 1e-12:
        return True, True, np.nan

    u_r_ext = np.tanh(r_ext / (2.0 * sc_r0))
    m_r_90 = _ema_clip_free(u_r_ext, h_ret, allow_ext)[off:]
    m_fin = m_r_90[np.isfinite(m_r_90)]
    if (not np.isfinite(m_r_90[-1])) or len(m_fin) < MIN_W90:
        return False, False, np.nan
    sd_mr = float(np.std(m_fin, ddof=1))
    if sd_mr <= 1e-9:
        return True, True, np.nan
    sc_mr = max(1.4826 * float(np.median(np.abs(m_fin))), 0.5 * sd_mr)
    if (not np.isfinite(sc_mr)) or sc_mr <= 1e-9:
        return True, True, np.nan
    phi_r = float(np.tanh(m_r_90[-1] / (2.0 * sc_mr)))
    return True, False, phi_r


def _eval_basis_axis(
    raw_f_sym,
    frz_f_sym,
    venues,
    eval_b,
    h_basis,
    min_v,
    req_coin,
    is_funding,
    use_base_anchor,
    floor_f,
    basis_sign,
    block_close_ms,
    mean_start_ms,
):
    w0 = eval_b - W90_BLKS + 1
    off = 3 * h_basis
    we0 = w0 - off
    if eval_b < 0 or w0 < 0 or we0 < 0 or len(venues) < min_v:
        return False, False, np.nan, np.nan
    allow_ext = block_close_ms[we0 : eval_b + 1] >= mean_start_ms

    wd_names = []
    v_to_i = {}
    rm_map = {}
    em_map = {}
    for e_i, v in enumerate(venues):
        raw_ext = raw_f_sym[e_i, we0 : eval_b + 1]
        fin_ext = np.isfinite(raw_ext)
        rm = fin_ext[off:]
        if (not rm[-1]) or int(np.sum(rm)) < MIN_W90:
            continue
        em = _ema_valid_mask(fin_ext, h_basis, allow_ext)[off:]
        if (not em[-1]) or int(np.sum(em)) < MIN_W90:
            continue
        wd_names.append(v)
        v_to_i[v] = e_i
        rm_map[v] = rm
        em_map[v] = em

    wd_found = False
    for k in range(len(wd_names), min_v - 1, -1):
        for sub in _enumerate_subsets_of_size(wd_names, k, req_coin):
            cm_r = rm_map[sub[0]].copy()
            cm_e = em_map[sub[0]].copy()
            for v in sub[1:]:
                cm_r &= rm_map[v]
                cm_e &= em_map[v]
            if cm_r[-1] and cm_e[-1] and int(np.sum(cm_r)) >= MIN_W90 and int(np.sum(cm_e)) >= MIN_W90:
                wd_found = True
                break
        if wd_found:
            break
    if not wd_found:
        return False, False, np.nan, np.nan

    lv_names = []
    for v in wd_names:
        e_i = v_to_i[v]
        if frz_f_sym is not None and bool(frz_f_sym[e_i, eval_b]):
            continue
        if _is_stuck_72h(raw_f_sym[e_i], eval_b, is_funding):
            continue
        lv_names.append(v)

    for k in range(len(lv_names), min_v - 1, -1):
        best_key = None
        best_z_vals = None
        for sub in _enumerate_subsets_of_size(lv_names, k, req_coin):
            cm_r = rm_map[sub[0]].copy()
            cm_e = em_map[sub[0]].copy()
            for v in sub[1:]:
                cm_r &= rm_map[v]
                cm_e &= em_map[v]
            n_r = int(np.sum(cm_r))
            n_e = int(np.sum(cm_e))
            if (not cm_r[-1]) or (not cm_e[-1]) or n_r < MIN_W90 or n_e < MIN_W90:
                continue
            z_vals = []
            ok_sub = True
            for v in sub:
                e_i = v_to_i[v]
                raw_ext = raw_f_sym[e_i, we0 : eval_b + 1]
                arr_raw = raw_ext[off:][cm_r]
                sd_v = float(np.std(arr_raw, ddof=1))
                if sd_v <= 1e-9:
                    ok_sub = False
                    break
                med_v = STAT_BASE_PCT if use_base_anchor else float(np.median(arr_raw))
                mad_v = float(np.median(np.abs(arr_raw - med_v)))
                sc_v = max(1.4826 * mad_v, 0.5 * sd_v, floor_f)
                if (not np.isfinite(sc_v)) or sc_v <= 1e-9:
                    ok_sub = False
                    break
                z_raw_ext = 3.0 * np.tanh((raw_ext - med_v) / (3.0 * sc_v))
                z_ema_90 = _ema_clip_free(z_raw_ext, h_basis, allow_ext)[off:]
                if (not np.isfinite(z_ema_90[-1])) or float(np.std(z_ema_90[cm_e], ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                z_vals.append(float(z_ema_90[-1]))
            if not ok_sub:
                continue
            key = (len(sub), n_e, n_r)
            if best_key is None or key > best_key:
                best_key = key
                best_z_vals = z_vals
        if best_z_vals is not None:
            z_pool = float(np.mean(best_z_vals))
            phi_b = float(np.tanh((basis_sign * z_pool) / 2.0))
            return True, False, z_pool, phi_b

    return True, True, np.nan, np.nan


def _eval_rvol_ret(r_8h_sym, rv_24h_sym, rv_frz_sym, eval_b, h_rv, sign_mult, block_close_ms, mean_start_ms):
    w0 = eval_b - W90_BLKS + 1
    off = 3 * h_rv
    we0 = w0 - off
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    w180_0 = max(0, eval_b - W180_BLKS + 1)
    r_ext = r_8h_sym[we0 : eval_b + 1]
    rv_ext = rv_24h_sym[we0 : eval_b + 1]
    r_90 = r_ext[off:]
    rv_90 = rv_ext[off:]
    rv_180 = rv_24h_sym[w180_0 : eval_b + 1]
    j_90 = np.isfinite(r_90) & np.isfinite(rv_90)
    rv_180_fin = np.isfinite(rv_180)
    if (not np.isfinite(r_90[-1])) or ((not np.isfinite(rv_90[-1])) and (not bool(rv_frz_sym[eval_b]))):
        return False, False, np.nan
    if int(np.sum(j_90)) < MIN_W90 or int(np.sum(rv_180_fin)) < MIN_W180:
        return False, False, np.nan
    if bool(rv_frz_sym[eval_b]):
        return True, True, np.nan

    allow_ext = block_close_ms[we0 : eval_b + 1] >= mean_start_ms
    em = _ema_valid_mask(np.isfinite(r_ext) & np.isfinite(rv_ext), h_rv, allow_ext)[off:]
    if (not em[-1]) or int(np.sum(em)) < MIN_W90:
        return False, False, np.nan

    tr_r = r_8h_sym[max(0, eval_b - 3) : eval_b + 1]
    tr_r_f = tr_r[np.isfinite(tr_r)]
    if len(tr_r_f) >= 3 and float(np.max(tr_r_f) - np.min(tr_r_f)) <= 1e-12:
        return True, True, np.nan
    r_j = r_90[j_90]
    rv_180_vals = rv_180[rv_180_fin]
    sd_r0 = float(np.std(r_j, ddof=1))
    sd_rv = float(np.std(rv_180_vals, ddof=1))
    if sd_r0 <= 1e-12 or sd_rv <= 1e-9:
        return True, True, np.nan
    sc_r0 = max(1.4826 * float(np.median(np.abs(r_j))), 0.5 * sd_r0)
    med_rv = float(np.median(rv_180_vals))
    sc_rv = max(1.4826 * float(np.median(np.abs(rv_180_vals - med_rv))), 0.5 * sd_rv)
    if (not np.isfinite(sc_r0)) or sc_r0 <= 1e-12 or (not np.isfinite(sc_rv)) or sc_rv <= 1e-9:
        return True, True, np.nan

    z_rv_e = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
    w_rv_e = 1.0 / (1.0 + np.exp(-2.5 * (z_rv_e - 1.0)))
    q_ext = np.tanh(r_ext / (2.0 * sc_r0)) * w_rv_e
    m_90 = _ema_clip_free(q_ext, h_rv, allow_ext)[off:]
    m_fin = m_90[np.isfinite(m_90)]
    if (not np.isfinite(m_90[-1])) or len(m_fin) < MIN_W90:
        return False, False, np.nan
    if float(np.std(m_fin, ddof=1)) <= 1e-9:
        return True, True, np.nan
    rms_m = float(np.sqrt(np.mean(m_fin * m_fin)))
    return True, False, sign_mult * float(m_90[-1]) / max(rms_m, 0.04)


def target_weights(ctx, params=None):
    prof_name = (
        "p01"
        if (params is None or "profile" not in params or params["profile"] is None)
        else str(params["profile"])
    )
    if prof_name not in PROFILES:
        raise ValueError(f"Unknown profile: {prof_name}")
    cfg = PROFILES[prof_name]

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        if close_df is not None:
            return pd.DataFrame(index=close_df.index, columns=SYMBOLS, dtype=np.float64)
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_open_ms)
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    cid_bars = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    cid0 = int(cid_bars[0])
    cid1 = int(cid_bars[-1])
    n_blk = cid1 - cid0 + 1
    block_close_ms = (np.arange(n_blk, dtype=np.int64) + cid0) * BLOCK_MS + shift_ms

    close_bar_pos = np.full(n_blk, -1, dtype=np.int64)
    is_blk_close_bar = (bar_close_ms - shift_ms) % BLOCK_MS == 0
    for i in np.flatnonzero(is_blk_close_bar):
        b = int(cid_bars[i] - cid0)
        if 0 <= b < n_blk:
            close_bar_pos[b] = i
    block_has_close = close_bar_pos >= 0

    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    n_sym = len(SYMBOLS)
    close_raw_list, dense_px_list, h_idx_list, sig_eff_list = [], [], [], []
    r_8h = np.full((n_sym, n_blk), np.nan, dtype=np.float64)
    rv_24h = np.full((n_sym, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((n_sym, n_blk), dtype=bool)
    for s_i, sym in enumerate(SYMBOLS):
        if sym in close_df.columns:
            c_arr = _series_to_float64(close_df[sym])
        else:
            c_arr = np.full(n_bars, np.nan, dtype=np.float64)
        close_raw_list.append(c_arr)
        d_px, r1, h_i, h0, s_eff = _compute_dense_1h_and_vol(c_arr, bar_close_ms)
        dense_px_list.append(d_px)
        h_idx_list.append(h_i)
        sig_eff_list.append(s_eff)
        for b in range(n_blk):
            if not block_has_close[b]:
                continue
            hc = int((block_close_ms[b] - h0) // BAR_MS)
            if block_close_ms[b] >= raw_start_ms:
                hs = hc - 8
                if 0 <= hs and hc < len(d_px):
                    p0, p1 = d_px[hs], d_px[hc]
                    if np.isfinite(p0) and np.isfinite(p1) and p0 > 0.0 and p1 > 0.0:
                        lr = float(np.log(p1 / p0))
                        if abs(lr) <= 1.0:
                            r_8h[s_i, b] = lr
            if cfg["comb"] == "rvol_ret" and 23 <= hc < len(r1):
                sl_r = r1[hc - 23 : hc + 1]
                fin_r = sl_r[np.isfinite(sl_r)]
                if len(fin_r) >= 12:
                    msq = float(np.mean(fin_r * fin_r))
                    if msq <= 1e-24:
                        rv_frz[s_i, b] = True
                    else:
                        rv_24h[s_i, b] = 0.5 * float(np.log(msq))

    basis_src = cfg["basis_src"]
    venues = cfg["venues"]
    raw_f = None
    frz_f = None
    is_funding_src = basis_src in ("hb_ind", "hb_settle", "native_funding")
    if basis_src == "hb_ind":
        raw_f = _ingest_hb_funding(
            ctx.hyblock("hb_funding_rate"),
            venues,
            "indicative_funding_rate",
            "median_last_1h",
            bar_close_ms,
            cid_bars,
            cid0,
            n_blk,
            block_close_ms,
            block_has_close,
            shift_ms,
            raw_start_ms,
        )
    elif basis_src == "hb_settle":
        raw_f = _ingest_hb_funding(
            ctx.hyblock("hb_funding_rate"),
            venues,
            "funding_rate",
            "last_post_settle",
            bar_close_ms,
            cid_bars,
            cid0,
            n_blk,
            block_close_ms,
            block_has_close,
            shift_ms,
            raw_start_ms,
        )
    elif basis_src == "native_funding":
        raw_f = _ingest_native_funding(
            ctx,
            close_df,
            bar_close_ms,
            cid_bars,
            cid0,
            n_blk,
            block_close_ms,
            block_has_close,
            close_bar_pos,
            raw_start_ms,
        )
    elif basis_src == "metrics_retail":
        raw_f, frz_f = _ingest_metrics_retail(
            ctx,
            close_df,
            bar_close_ms,
            cid_bars,
            cid0,
            n_blk,
            block_close_ms,
            block_has_close,
            raw_start_ms,
        )

    weights = np.zeros((n_bars, n_sym), dtype=np.float64)
    delay_blocks = int(cfg["delay"])
    max_hold_ms = (5 + delay_blocks) * BLOCK_MS
    comb = cfg["comb"]
    w_b = float(cfg["w_b"])
    theta_in = float(cfg["theta_in"])
    theta_out = float(cfg["theta_out"])
    sign_mult = float(cfg["sign_mult"])
    basis_sign = float(cfg["basis_sign"])
    entry_align = bool(cfg["entry_align"])
    entry_trend_floor = float(cfg["entry_trend_floor"])
    hold_trend_cap = float(cfg["hold_trend_cap"])
    use_base_anchor = bool(cfg["use_base_anchor"])
    floor_f = float(cfg["floor_f"])

    for s_i in range(n_sym):
        c_arr = close_raw_list[s_i]
        d_px = dense_px_list[s_i]
        h_idx = h_idx_list[s_i]
        sig_eff_arr = sig_eff_list[s_i]
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None

        for i in range(n_bars):
            px_i = c_arr[i]
            if (not np.isfinite(px_i)) or (px_i <= 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                weights[i, s_i] = 0.0
                continue

            ts_close = int(bar_close_ms[i])
            flushed_outage = False
            fresh_action = False

            if dir_state != 0:
                if last_valid_dec_ts is None or (ts_close - last_valid_dec_ts) > max_hold_ms:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    flushed_outage = True
                    fresh_action = True

            if (not flushed_outage) and bool(is_blk_close_bar[i]) and (ts_close >= active_start_ms):
                b = int(cid_bars[i] - cid0)
                eval_b = b - delay_blocks
                if _price_flat_24h(d_px, int(h_idx[i])):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    fresh_action = True
                else:
                    sig_valid = False
                    flat_db = False
                    r_valid = False
                    r_flat = False
                    phi_r = np.nan
                    phi_b = np.nan
                    z_pool = np.nan
                    score = np.nan

                    if comb == "rvol_ret":
                        sig_valid, flat_db, score = _eval_rvol_ret(
                            r_8h[s_i],
                            rv_24h[s_i],
                            rv_frz[s_i],
                            eval_b,
                            int(cfg["h_ret"]),
                            sign_mult,
                            block_close_ms,
                            mean_start_ms,
                        )
                    else:
                        need_ret = comb != "basis_only"
                        need_basis = comb != "price_only"
                        if need_ret:
                            r_valid, r_flat, phi_r = _eval_r_axis(
                                r_8h[s_i],
                                eval_b,
                                int(cfg["h_ret"]),
                                block_close_ms,
                                mean_start_ms,
                            )
                        b_valid = False
                        b_flat = False
                        if need_basis:
                            b_valid, b_flat, z_pool, phi_b = _eval_basis_axis(
                                raw_f[s_i],
                                (frz_f[s_i] if frz_f is not None else None),
                                venues,
                                eval_b,
                                int(cfg["h_basis"]),
                                int(cfg["min_v"]),
                                bool(cfg["req_coin"]),
                                is_funding_src,
                                use_base_anchor,
                                floor_f,
                                basis_sign,
                                block_close_ms,
                                mean_start_ms,
                            )
                        sig_valid = (r_valid if need_ret else True) and (b_valid if need_basis else True)
                        flat_db = (r_flat if need_ret else False) or (b_flat if need_basis else False)
                        if sig_valid and (not flat_db):
                            if comb == "price_only":
                                score = sign_mult * phi_r
                            elif comb == "basis_only":
                                score = sign_mult * phi_b
                            elif comb == "lin":
                                score = sign_mult * ((1.0 - w_b) * phi_r + w_b * phi_b)
                            elif comb == "mult_brake":
                                if phi_r == 0.0:
                                    score = 0.0
                                else:
                                    c_cr = float(np.clip(np.sign(phi_r) * z_pool, -3.0, 3.0))
                                    w_c = 2.0 / (1.0 + float(np.exp(c_cr)))
                                    score = sign_mult * phi_r * w_c
                            elif comb == "q1q4_min":
                                if phi_r * phi_b > 0.0:
                                    score = sign_mult * float(np.sign(phi_r)) * min(abs(phi_r), abs(phi_b))
                                else:
                                    score = 0.0

                    if r_valid and r_flat:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        last_valid_dec_ts = None
                        fresh_action = True
                    elif sig_valid:
                        last_valid_dec_ts = ts_close
                        if flat_db or (not np.isfinite(score)):
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
                        else:
                            r_eff = (sign_mult * phi_r) if np.isfinite(phi_r) else 0.0
                            long_trig = (score >= theta_in) and ((not entry_align) or (r_eff >= entry_trend_floor))
                            short_trig = (score <= -theta_in) and ((not entry_align) or (r_eff <= -entry_trend_floor))
                            sig_now = sig_eff_arr[i]
                            if dir_state == 0:
                                if long_trig and np.isfinite(sig_now):
                                    eff_e = max(float(sig_now), VOL_FLOOR)
                                    dir_state = 1
                                    locked_w = min(MAX_SYM_W, VOL_TARGET / eff_e)
                                    locked_sigma = eff_e
                                    fresh_action = True
                                elif short_trig and np.isfinite(sig_now):
                                    eff_e = max(float(sig_now), VOL_FLOOR)
                                    dir_state = -1
                                    locked_w = min(MAX_SYM_W, VOL_TARGET / eff_e)
                                    locked_sigma = eff_e
                                    fresh_action = True
                            elif dir_state == 1:
                                if short_trig:
                                    if np.isfinite(sig_now):
                                        eff_e = max(float(sig_now), VOL_FLOOR)
                                        dir_state = -1
                                        locked_w = min(MAX_SYM_W, VOL_TARGET / eff_e)
                                        locked_sigma = eff_e
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_action = True
                                elif (score <= theta_out) or (hold_trend_cap > 0.0 and r_eff <= -hold_trend_cap):
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_action = True
                            else:
                                if long_trig:
                                    if np.isfinite(sig_now):
                                        eff_e = max(float(sig_now), VOL_FLOOR)
                                        dir_state = 1
                                        locked_w = min(MAX_SYM_W, VOL_TARGET / eff_e)
                                        locked_sigma = eff_e
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_action = True
                                elif (score >= -theta_out) or (hold_trend_cap > 0.0 and r_eff >= hold_trend_cap):
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_action = True

            if dir_state != 0:
                if last_valid_dec_ts is None or (ts_close - last_valid_dec_ts) >= max_hold_ms:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    fresh_action = True

            if dir_state != 0 and (not fresh_action):
                sig_now = sig_eff_arr[i]
                if np.isfinite(sig_now) and np.isfinite(locked_sigma):
                    eff_now = max(float(sig_now), VOL_FLOOR)
                    if eff_now >= TRIM_RATIO * locked_sigma:
                        locked_w = min(
                            locked_w,
                            min(MAX_SYM_W, VOL_TARGET / eff_now),
                            locked_w * (locked_sigma / eff_now),
                        )
                        locked_sigma = eff_now

            weights[i, s_i] = float(dir_state) * locked_w if dir_state != 0 else 0.0

    gross = np.sum(np.abs(weights), axis=1)
    over = gross > 1.0
    if np.any(over):
        weights[over] = weights[over] / gross[over, None]

    leg_mode = cfg["leg_mode"]
    if leg_mode == "long":
        weights = np.where(weights > 0.0, weights, 0.0)
    elif leg_mode == "short":
        weights = np.where(weights < 0.0, weights, 0.0)

    return pd.DataFrame(weights, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
