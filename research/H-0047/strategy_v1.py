import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_funding_rate@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "hb_funding_rate@okx_perp_coin",
    "funding",
    "metrics_5m",
]

BAR_MS = np.int64(3_600_000)
BLOCK_MS = np.int64(28_800_000)
BASE_RAW_START_MS = np.int64(1_702_627_200_000)
BASE_ACTIVE_START_MS = np.int64(1_711_958_400_000)
W90 = 270
MIN_V90 = 135
VOL_TGT = 0.06
VOL_FLOOR = 0.15
SYM_CAP = 0.175
TRIM_RATIO = 1.50
LIN_V = "binance_perp_stable"
COIN3_V = ("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin")
CORE4_V = (LIN_V,) + COIN3_V
BASE_RATE = {
    "binance_perp_stable": 0.01,
    "binance_perp_coin": 0.01,
    "bybit_perp_coin": 0.01,
    "okx_perp_coin": 0.00,
    "native_funding": 0.01,
    "native_metrics_ls": 0.00,
}


def _mk(
    H_ret=9,
    H_basis=4,
    shift_h=-1,
    col_mode="indicative",
    pool_mode="core4_eq",
    signal_mode="q_trapped",
    exit_mode="conj_hyst",
    center_basis="w90_median",
    delay_blocks=0,
    sign_mult=1.0,
    leg_filter="both",
    theta_in=0.20,
    theta_out=0.05,
):
    return dict(
        H_ret=H_ret,
        H_basis=H_basis,
        shift_h=shift_h,
        col_mode=col_mode,
        pool_mode=pool_mode,
        signal_mode=signal_mode,
        exit_mode=exit_mode,
        center_basis=center_basis,
        delay_blocks=delay_blocks,
        sign_mult=sign_mult,
        leg_filter=leg_filter,
        theta_in=theta_in,
        theta_out=theta_out,
    )


PROFILES = {
    "p01": _mk(H_ret=9, H_basis=4),
    "p02": _mk(H_ret=15, H_basis=4),
    "p03": _mk(H_ret=6, H_basis=4),
    "p04": _mk(H_ret=9, col_mode="none", pool_mode="none", signal_mode="price_only"),
    "p05": _mk(H_ret=15, col_mode="none", pool_mode="none", signal_mode="price_only"),
    "p06": _mk(H_ret=6, col_mode="none", pool_mode="none", signal_mode="price_only"),
    "p07": _mk(H_ret=9, H_basis=4, signal_mode="basis_only"),
    "p08": _mk(H_ret=9, col_mode="none", pool_mode="none", signal_mode="price_only", theta_in=0.4621, theta_out=0.1244),
    "p09": _mk(H_ret=9, H_basis=4, signal_mode="linear_sum"),
    "p10": _mk(H_ret=9, H_basis=4, shift_h=1, col_mode="native_settled", pool_mode="native_funding"),
    "p11": _mk(H_ret=15, H_basis=4, shift_h=1, col_mode="native_settled", pool_mode="native_funding"),
    "p12": _mk(H_ret=6, H_basis=4, shift_h=1, col_mode="native_settled", pool_mode="native_funding"),
    "p13": _mk(H_ret=9, H_basis=4, signal_mode="q_crowded"),
    "p14": _mk(H_ret=9, H_basis=4, sign_mult=-1.0),
    "p15": _mk(H_ret=9, H_basis=4, exit_mode="hold_trend"),
    "p16": _mk(H_ret=9, H_basis=9),
    "p17": _mk(H_ret=9, H_basis=4, delay_blocks=1),
    "p18": _mk(H_ret=15, H_basis=4, delay_blocks=1),
    "p19": _mk(H_ret=6, H_basis=4, delay_blocks=1),
    "p20": _mk(H_ret=9, H_basis=4, shift_h=1, col_mode="settled"),
    "p21": _mk(H_ret=9, H_basis=4, shift_h=3),
    "p22": _mk(H_ret=9, H_basis=4, center_basis="contract_base"),
    "p23": _mk(H_ret=9, H_basis=4, pool_mode="usdtm_only"),
    "p24": _mk(H_ret=9, H_basis=4, pool_mode="coin3_only"),
    "p25": _mk(H_ret=9, H_basis=4, pool_mode="okx_only"),
    "p26": _mk(H_ret=9, H_basis=4, pool_mode="core4_50_50"),
    "p27": _mk(H_ret=9, H_basis=4, pool_mode="strict_4of4"),
    "p28": _mk(H_ret=9, H_basis=4, col_mode="native_ls", pool_mode="native_metrics_ls"),
    "p29": _mk(H_ret=9, H_basis=4, leg_filter="long_only"),
    "p30": _mk(H_ret=9, H_basis=4, leg_filter="short_only"),
}


def _index_to_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if pd.api.types.is_datetime64_any_dtype(idx):
        dt = pd.DatetimeIndex(idx)
        if dt.tz is not None:
            dt = dt.tz_convert("UTC").tz_localize(None)
        return dt.to_numpy(dtype="datetime64[ms]").astype(np.int64)
    if pd.api.types.is_integer_dtype(idx) or pd.api.types.is_float_dtype(idx):
        return idx.to_numpy(dtype=np.int64)
    num = pd.to_numeric(pd.Series(idx), errors="coerce")
    if bool(num.notna().all()):
        return num.to_numpy(dtype=np.int64)
    dt = pd.DatetimeIndex(idx)
    if dt.tz is not None:
        dt = dt.tz_convert("UTC").tz_localize(None)
    return dt.to_numpy(dtype="datetime64[ms]").astype(np.int64)


def _to_float64(series):
    return pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)


def _block_cid(ts_ms, shift_ms):
    return (ts_ms - shift_ms - np.int64(1)) // BLOCK_MS + np.int64(1)


def _map_to_vocab(series, vocab):
    n = len(series)
    out = np.full(n, -1, dtype=np.int16)
    if n == 0:
        return out
    lookup = {val: idx for idx, val in enumerate(vocab)}
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        codes = series.cat.codes.to_numpy()
        cat_map = np.array([lookup.get(str(c).strip(), -1) for c in cats], dtype=np.int16)
        valid = codes >= 0
        out[valid] = cat_map[codes[valid]]
        return out
    codes, uniques = pd.factorize(series, sort=False)
    u_map = np.array([lookup.get(str(u).strip(), -1) for u in uniques], dtype=np.int16)
    valid = codes >= 0
    out[valid] = u_map[codes[valid]]
    return out


def _ema_fixed_kernel(x, H, blk_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    L = 3 * int(H)
    k = np.power(2.0, -np.arange(L + 1, dtype=np.float64) / float(H))
    k_sum = float(k.sum())
    fin = np.isfinite(x)
    x0 = np.where(fin, x, 0.0)
    num = np.convolve(x0, k, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), k, mode="full")[:n]
    ok = fin & (den >= 0.50 * k_sum) & (blk_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _compute_1h_sigma_eff(px_1h):
    n = len(px_1h)
    r = np.full(n, np.nan, dtype=np.float64)
    if n >= 2:
        p_cur = px_1h[1:]
        p_prv = px_1h[:-1]
        ok = np.isfinite(p_cur) & np.isfinite(p_prv) & (p_cur > 0.0) & (p_prv > 0.0)
        ratio = np.where(ok, p_cur / np.where(ok, p_prv, 1.0), 1.0)
        lr = np.where(ok, np.log(ratio), np.nan)
        lr = np.where(np.abs(lr) <= 1.0, lr, np.nan)
        r[1:] = lr
    fin = np.isfinite(r).astype(np.int64)
    r2 = np.where(np.isfinite(r), r * r, 0.0)
    cs_c = np.concatenate([np.zeros(1, dtype=np.int64), np.cumsum(fin, dtype=np.int64)])
    cs_s = np.concatenate([np.zeros(1, dtype=np.float64), np.cumsum(r2, dtype=np.float64)])
    idx = np.arange(n, dtype=np.int64)

    def _roll_vol(win, min_v):
        lo = np.maximum(0, idx - win + 1)
        cnt = cs_c[idx + 1] - cs_c[lo]
        ssq = cs_s[idx + 1] - cs_s[lo]
        v = np.full(n, np.nan, dtype=np.float64)
        ok_v = cnt >= min_v
        v[ok_v] = np.sqrt(np.maximum(0.0, ssq[ok_v] / cnt[ok_v]) * 8760.0)
        return v

    s2 = _roll_vol(48, 24)
    s20 = _roll_vol(480, 240)
    return np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)


def _pool_venues(pool_mode):
    if pool_mode in ("core4_eq", "core4_50_50", "strict_4of4"):
        return list(CORE4_V)
    if pool_mode == "coin3_only":
        return list(COIN3_V)
    if pool_mode == "usdtm_only":
        return [LIN_V]
    if pool_mode == "okx_only":
        return ["okx_perp_coin"]
    if pool_mode == "native_funding":
        return ["native_funding"]
    if pool_mode == "native_metrics_ls":
        return ["native_metrics_ls"]
    return []


def _valid_quorum(vset, pool_mode):
    if pool_mode in ("core4_eq", "core4_50_50"):
        c = len(vset.intersection(COIN3_V))
        return (len(vset) >= 2) and (c >= 1)
    if pool_mode == "strict_4of4":
        return len(vset) == 4
    if pool_mode == "coin3_only":
        return len(vset.intersection(COIN3_V)) >= 2
    return len(vset) == 1


def _select_homog_quorum(vset, m_f_sym, sl, pool_mode):
    vlist = sorted(vset)
    best_sub = None
    best_mask = None
    best_key = None
    m = len(vlist)
    for mask in range(1, 1 << m):
        sub = {vlist[i] for i in range(m) if (mask >> i) & 1}
        if not _valid_quorum(sub, pool_mode):
            continue
        common = np.ones(W90, dtype=bool)
        for v in sub:
            common &= np.isfinite(m_f_sym[v][sl])
        ccnt = int(common.sum())
        if ccnt < MIN_V90 or not bool(common[-1]):
            continue
        lin_pref = (1 if (LIN_V in sub) else 0) if pool_mode == "core4_50_50" else 0
        key = (len(sub), lin_pref, ccnt, tuple(sorted(sub)))
        if (best_key is None) or (key > best_key):
            best_key = key
            best_sub = sub
            best_mask = common
    return best_sub, best_mask


def _ingest_hb_funding(
    ctx, active_venues, col_mode, bar_close_ms, cid0, n_blk, blk_close_ms, blk_has_close, shift_ms, raw_start_ms
):
    out = {s: {v: np.full(n_blk, np.nan, dtype=np.float64) for v in active_venues} for s in SYMBOLS}
    rows = ctx.hyblock("hb_funding_rate")
    if rows is None or len(rows) == 0:
        return out
    col = "indicative_funding_rate" if col_mode == "indicative" else "funding_rate"
    req_cols = ("symbol", "exchange", "variant", "ts", "available_ts", col)
    if any(c not in rows.columns for c in req_cols):
        return out
    sym_id = _map_to_vocab(rows["symbol"], SYMBOLS)
    ex_id = _map_to_vocab(rows["exchange"], active_venues)
    var_id = _map_to_vocab(rows["variant"], ("native",))
    idx = np.flatnonzero((sym_id >= 0) & (ex_id >= 0) & (var_id >= 0))
    if len(idx) == 0:
        return out
    sym_k = sym_id[idx]
    ex_k = ex_id[idx]
    av_all = _to_float64(rows["available_ts"].iloc[idx])
    ts_all = _to_float64(rows["ts"].iloc[idx])
    t_ok = np.isfinite(av_all) & np.isfinite(ts_all) & (av_all > 0.0) & (av_all <= float(bar_close_ms[-1]))
    if not np.any(t_ok):
        return out
    idx = idx[t_ok]
    sym_k = sym_k[t_ok]
    ex_k = ex_k[t_ok]
    av_i = av_all[t_ok].astype(np.int64)
    ts_i = ts_all[t_ok].astype(np.int64)
    pos = np.searchsorted(bar_close_ms, av_i, side="left")
    in_b = pos < len(bar_close_ms)
    if not np.any(in_b):
        return out
    idx = idx[in_b]
    sym_k = sym_k[in_b]
    ex_k = ex_k[in_b]
    av_i = av_i[in_b]
    ts_i = ts_i[in_b]
    pos = pos[in_b]
    cid_av = _block_cid(av_i, shift_ms)
    cid_bar = _block_cid(bar_close_ms[pos], shift_ms)
    bi = (cid_av - np.int64(cid0)).astype(np.int64)
    same_blk = (cid_av == cid_bar) & (bi >= 0) & (bi < n_blk)
    if not np.any(same_blk):
        return out
    idx = idx[same_blk]
    sym_k = sym_k[same_blk]
    ex_k = ex_k[same_blk]
    av_i = av_i[same_blk]
    ts_i = ts_i[same_blk]
    bi = bi[same_blk]
    in_win = blk_has_close[bi] & (av_i > blk_close_ms[bi] - BAR_MS) & (av_i <= blk_close_ms[bi])
    if not np.any(in_win):
        return out
    idx = idx[in_win]
    sym_k = sym_k[in_win]
    ex_k = ex_k[in_win]
    av_i = av_i[in_win]
    ts_i = ts_i[in_win]
    bi = bi[in_win]
    raw_s = rows[col].iloc[idx]
    is_nn = raw_s.notna().to_numpy(dtype=bool)
    vals = _to_float64(raw_s)
    bad = is_nn & ((~np.isfinite(vals)) | (np.abs(vals) > 5.0))
    for s_i, s in enumerate(SYMBOLS):
        ms = sym_k == s_i
        if not np.any(ms):
            continue
        for v_i, v in enumerate(active_venues):
            m = ms & (ex_k == v_i)
            if not np.any(m):
                continue
            av_m, ts_m, bi_m, v_m, bad_m = av_i[m], ts_i[m], bi[m], vals[m], bad[m]
            corrupt_cnt = np.bincount(bi_m[bad_m].astype(np.int64), minlength=n_blk)
            if len(av_m) > 1 and not np.all(
                (av_m[:-1] < av_m[1:]) | ((av_m[:-1] == av_m[1:]) & (ts_m[:-1] <= ts_m[1:]))
            ):
                order = np.lexsort((ts_m, av_m))
                av_m, ts_m, bi_m, v_m = av_m[order], ts_m[order], bi_m[order], v_m[order]
            keep_last = np.ones(len(av_m), dtype=bool)
            if len(av_m) > 1:
                keep_last[:-1] = av_m[:-1] != av_m[1:]
            bi_d, v_d = bi_m[keep_last], v_m[keep_last]
            fin_d = np.isfinite(v_d)
            bi_f, v_f = bi_d[fin_d], v_d[fin_d]
            if len(bi_f) == 0:
                continue
            order_b = np.argsort(bi_f, kind="mergesort")
            bi_f, v_f = bi_f[order_b], v_f[order_b]
            ub, starts, counts = np.unique(bi_f, return_index=True, return_counts=True)
            arr = out[s][v]
            for b_id, st, cnt in zip(ub, starts, counts):
                if corrupt_cnt[b_id] == 0 and blk_close_ms[b_id] >= raw_start_ms:
                    sl_v = v_f[st : st + cnt]
                    arr[b_id] = float(np.median(sl_v)) if col_mode == "indicative" else float(sl_v[-1])
    return out


def _ingest_native_funding(ctx, n_bars, n_blk, bar_is_blk_close, bar_to_blk, blk_close_ms, raw_start_ms):
    out = {s: {"native_funding": np.full(n_blk, np.nan, dtype=np.float64)} for s in SYMBOLS}
    try:
        f_obj = ctx.funding_rate
    except AttributeError:
        return out
    if f_obj is None:
        return out
    try:
        fi_obj = ctx.funding_interval_hours
    except AttributeError:
        fi_obj = None
    for s in SYMBOLS:
        if isinstance(f_obj, pd.DataFrame) and s in f_obj.columns:
            ser_f = f_obj[s].reindex(ctx.index)
        elif isinstance(f_obj, dict) and s in f_obj:
            raw_f = f_obj[s]
            ser_f = raw_f.reindex(ctx.index) if isinstance(raw_f, pd.Series) else pd.Series(raw_f, index=ctx.index)
        else:
            continue
        nn_f = ser_f.notna().to_numpy(dtype=bool)
        val_f = _to_float64(ser_f)
        has_int = False
        nn_i = np.zeros(n_bars, dtype=bool)
        val_i = np.full(n_bars, 8.0, dtype=np.float64)
        if fi_obj is not None:
            if isinstance(fi_obj, pd.DataFrame) and s in fi_obj.columns:
                ser_i = fi_obj[s].reindex(ctx.index)
                has_int = True
            elif isinstance(fi_obj, dict) and s in fi_obj:
                raw_i = fi_obj[s]
                ser_i = raw_i.reindex(ctx.index) if isinstance(raw_i, pd.Series) else pd.Series(raw_i, index=ctx.index)
                has_int = True
            if has_int:
                nn_i = ser_i.notna().to_numpy(dtype=bool)
                val_i = _to_float64(ser_i)
        arr = out[s]["native_funding"]
        for i in range(n_bars):
            if not bar_is_blk_close[i]:
                continue
            b = int(bar_to_blk[i])
            if blk_close_ms[b] < raw_start_ms or not nn_f[i]:
                continue
            if not np.isfinite(val_f[i]):
                continue
            ih = 8.0
            if has_int and nn_i[i]:
                if (not np.isfinite(val_i[i])) or val_i[i] <= 0.0:
                    continue
                ih = float(val_i[i])
            rp = float(val_f[i]) * 100.0 * (8.0 / ih)
            if np.isfinite(rp) and abs(rp) <= 5.0:
                arr[b] = rp
    return out


def _ingest_metrics_ls(ctx, n_blk, bar_to_blk, blk_close_ms, blk_has_close, raw_start_ms):
    out_val = {s: {"native_metrics_ls": np.full(n_blk, np.nan, dtype=np.float64)} for s in SYMBOLS}
    out_frz = {s: np.zeros(n_blk, dtype=bool) for s in SYMBOLS}
    m_df = ctx.metric("global_account_ls_ratio")
    if m_df is None or len(m_df) == 0:
        return out_val, out_frz
    starts = np.searchsorted(bar_to_blk, np.arange(n_blk, dtype=np.int64), side="left")
    ends = np.searchsorted(bar_to_blk, np.arange(n_blk, dtype=np.int64), side="right")
    for s in SYMBOLS:
        if s not in m_df:
            continue
        ser = m_df[s].reindex(ctx.index)
        nn = ser.notna().to_numpy(dtype=bool)
        lv = _to_float64(ser)
        arr = out_val[s]["native_metrics_ls"]
        frz = out_frz[s]
        for b in range(n_blk):
            if blk_close_ms[b] < raw_start_ms or not blk_has_close[b]:
                continue
            st, en = int(starts[b]), int(ends[b])
            if en <= st:
                continue
            nn_b = nn[st:en]
            lv_b = lv[st:en]
            bad_b = nn_b & ((~np.isfinite(lv_b)) | (lv_b <= 0.0) | (lv_b > 1000.0))
            if np.any(bad_b):
                continue
            ok_v = lv_b[np.isfinite(lv_b)]
            if len(ok_v) >= 4:
                lx = np.log(ok_v)
                if np.any(np.abs(lx) > 6.0):
                    continue
                arr[b] = float(np.mean(lx))
                frz[b] = len(np.unique(np.round(ok_v, 12))) < 3
    return out_val, out_frz


def target_weights(ctx, params=None):
    raw_prof = (params or {}).get("profile")
    prof_id = "p01" if raw_prof is None else str(raw_prof)
    if prof_id not in PROFILES:
        raise ValueError(f"Unknown profile: {prof_id}")
    cfg = PROFILES[prof_id]
    H_ret = int(cfg["H_ret"])
    H_basis = int(cfg["H_basis"])
    shift_ms = np.int64(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = raw_start_ms + np.int64(45) * BLOCK_MS
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    max_hold_ms = np.int64(5 + int(cfg["delay_blocks"])) * BLOCK_MS

    bar_open_ms = _index_to_ms(ctx.index)
    n_bars = len(bar_open_ms)
    if n_bars == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=SYMBOLS, dtype=np.float64)
    bar_close_ms = bar_open_ms + BAR_MS

    h0 = int(bar_open_ms[0])
    n_h = int((int(bar_open_ms[-1]) - h0) // int(BAR_MS)) + 1
    bar_to_h = ((bar_open_ms - np.int64(h0)) // BAR_MS).astype(np.int64)

    cid0 = int(_block_cid(bar_close_ms[0], shift_ms))
    cid1 = int(_block_cid(bar_close_ms[-1], shift_ms))
    n_blk = cid1 - cid0 + 1
    cids = np.arange(cid0, cid1 + 1, dtype=np.int64)
    blk_close_ms = cids * BLOCK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLOCK_MS
    bar_close_set = set(bar_close_ms.tolist())
    blk_has_close = np.array([int(x) in bar_close_set for x in blk_close_ms], dtype=bool)
    bar_to_blk = (_block_cid(bar_close_ms, shift_ms) - np.int64(cid0)).astype(np.int64)
    bar_is_blk_close = bar_close_ms == blk_close_ms[bar_to_blk]

    px_1h, sig_eff_1h, r_8h, m_ret = {}, {}, {}, {}
    for s in SYMBOLS:
        if s in ctx.close.columns:
            raw_c = _to_float64(ctx.close[s].reindex(ctx.index))
        else:
            raw_c = np.full(n_bars, np.nan, dtype=np.float64)
        raw_c = np.where(np.isfinite(raw_c) & (raw_c > 0.0), raw_c, np.nan)
        p1 = np.full(n_h, np.nan, dtype=np.float64)
        p1[bar_to_h] = raw_c
        px_1h[s] = p1
        sig_eff_1h[s] = _compute_1h_sigma_eff(p1)
        r8 = np.full(n_blk, np.nan, dtype=np.float64)
        for b in range(n_blk):
            if blk_close_ms[b] < raw_start_ms or not blk_has_close[b]:
                continue
            hi_c = int((int(blk_close_ms[b]) - int(BAR_MS) - h0) // int(BAR_MS))
            hi_s = int((int(blk_start_ms[b]) - int(BAR_MS) - h0) // int(BAR_MS))
            if 0 <= hi_s < n_h and 0 <= hi_c < n_h:
                pc, ps = p1[hi_c], p1[hi_s]
                if np.isfinite(pc) and np.isfinite(ps) and pc > 0.0 and ps > 0.0:
                    lr = float(np.log(pc / ps))
                    if abs(lr) <= 1.0:
                        r8[b] = lr
        r_8h[s] = r8
        m_ret[s] = _ema_fixed_kernel(r8, H_ret, blk_close_ms, mean_start_ms)

    pool_mode = cfg["pool_mode"]
    active_venues = _pool_venues(pool_mode)
    f_raw = {s: {} for s in SYMBOLS}
    m_f = {s: {} for s in SYMBOLS}
    blk_m_frozen = {s: np.zeros(n_blk, dtype=bool) for s in SYMBOLS}
    if pool_mode in ("core4_eq", "core4_50_50", "strict_4of4", "coin3_only", "usdtm_only", "okx_only"):
        f_raw = _ingest_hb_funding(
            ctx, active_venues, cfg["col_mode"], bar_close_ms, cid0, n_blk, blk_close_ms, blk_has_close, shift_ms, raw_start_ms
        )
    elif pool_mode == "native_funding":
        f_raw = _ingest_native_funding(ctx, n_bars, n_blk, bar_is_blk_close, bar_to_blk, blk_close_ms, raw_start_ms)
    elif pool_mode == "native_metrics_ls":
        f_raw, blk_m_frozen = _ingest_metrics_ls(ctx, n_blk, bar_to_blk, blk_close_ms, blk_has_close, raw_start_ms)

    for s in SYMBOLS:
        for v in active_venues:
            m_f[s][v] = _ema_fixed_kernel(f_raw[s][v], H_basis, blk_close_ms, mean_start_ms)

    raw_w = np.zeros((n_bars, len(SYMBOLS)), dtype=np.float64)
    need_price = cfg["signal_mode"] in ("q_trapped", "q_crowded", "linear_sum", "price_only")
    need_basis = cfg["signal_mode"] in ("q_trapped", "q_crowded", "linear_sum", "basis_only")

    for s_idx, s in enumerate(SYMBOLS):
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        p1 = px_1h[s]
        se1 = sig_eff_1h[s]

        for i in range(n_bars):
            hi = int(bar_to_h[i])
            bc_ms = int(bar_close_ms[i])
            c_now = p1[hi]
            if not np.isfinite(c_now) or c_now <= 0.0:
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                raw_w[i, s_idx] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0 and ((last_valid_dec_ts is None) or (bc_ms - last_valid_dec_ts > int(max_hold_ms))):
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                flushed_outage = True

            did_trade_or_flatten = flushed_outage
            se_now = float(se1[hi]) if np.isfinite(se1[hi]) else np.nan

            if bar_is_blk_close[i] and (bc_ms >= int(active_start_ms)) and (not flushed_outage):
                p_win = p1[max(0, hi - 23) : hi + 1]
                p_fin = p_win[np.isfinite(p_win) & (p_win > 0.0)]
                if (hi >= 23 and len(p_fin) < 2) or len(p_fin) == 0:
                    price_flat_24h = True
                else:
                    med_p = float(np.median(p_fin))
                    price_flat_24h = (med_p <= 1e-30) or (float(np.max(p_fin) - np.min(p_fin)) <= 1e-12 * med_p)

                if price_flat_24h:
                    dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                    did_trade_or_flatten = True
                else:
                    b = int(bar_to_blk[i])
                    eval_b = b - int(cfg["delay_blocks"])
                    price_valid, price_flat, phi_R = True, False, 0.0
                    basis_valid, basis_flat, phi_B = True, False, 0.0

                    if eval_b < W90 - 1:
                        price_valid, basis_valid = False, False
                    else:
                        sl = slice(eval_b - W90 + 1, eval_b + 1)
                        if need_price:
                            mr_w = m_ret[s][sl]
                            fin_r = np.isfinite(mr_w)
                            if (not np.isfinite(m_ret[s][eval_b])) or (int(fin_r.sum()) < MIN_V90):
                                price_valid = False
                            else:
                                rv = mr_w[fin_r]
                                sd_r = float(np.std(rv, ddof=1))
                                if sd_r <= 1e-12:
                                    price_flat = True
                                else:
                                    sc_r = max(1.4826 * float(np.median(np.abs(rv))), 0.5 * sd_r)
                                    phi_R = float(np.tanh(float(m_ret[s][eval_b]) / (2.0 * sc_r)))

                        if need_basis:
                            with_data = set()
                            for v in active_venues:
                                mf_w = m_f[s][v][sl]
                                if np.isfinite(m_f[s][v][eval_b]) and int(np.isfinite(mf_w).sum()) >= MIN_V90:
                                    with_data.add(v)
                            wd_q, _ = _select_homog_quorum(with_data, m_f[s], sl, pool_mode)
                            if wd_q is None:
                                basis_valid = False
                            else:
                                live_cand = set()
                                for v in with_data:
                                    if pool_mode == "native_metrics_ls":
                                        tr_raw = f_raw[s][v][max(0, eval_b - 3) : eval_b + 1]
                                        tr_fin = tr_raw[np.isfinite(tr_raw)]
                                        stuck = bool(blk_m_frozen[s][eval_b]) or (
                                            (len(tr_fin) >= 3) and (float(np.max(tr_fin) - np.min(tr_fin)) <= 1e-12)
                                        )
                                    else:
                                        tr_raw = f_raw[s][v][max(0, eval_b - 8) : eval_b + 1]
                                        tr_fin = tr_raw[np.isfinite(tr_raw)]
                                        stuck = (
                                            (len(tr_fin) >= 7)
                                            and (float(np.max(tr_fin) - np.min(tr_fin)) <= 1e-12)
                                            and (abs(float(tr_fin[-1]) - BASE_RATE[v]) > 1e-5)
                                        )
                                    if not stuck:
                                        live_cand.add(v)

                                cand = set(live_cand)
                                lv_q = None
                                z_map = {}
                                while cand:
                                    q_sub, common_mask = _select_homog_quorum(cand, m_f[s], sl, pool_mode)
                                    if q_sub is None:
                                        break
                                    bad_v = []
                                    tmp_z = {}
                                    for v in q_sub:
                                        vals_v = m_f[s][v][sl][common_mask]
                                        sd_v = float(np.std(vals_v, ddof=1))
                                        if sd_v <= 1e-9:
                                            bad_v.append(v)
                                            continue
                                        ctr = float(np.median(vals_v)) if cfg["center_basis"] == "w90_median" else BASE_RATE[v]
                                        sc_v = max(1.4826 * float(np.median(np.abs(vals_v - ctr))), 0.5 * sd_v)
                                        if sc_v <= 1e-9:
                                            bad_v.append(v)
                                            continue
                                        tmp_z[v] = float(np.clip((float(m_f[s][v][eval_b]) - ctr) / sc_v, -3.0, 3.0))
                                    if not bad_v:
                                        lv_q = q_sub
                                        z_map = tmp_z
                                        break
                                    for bv in bad_v:
                                        cand.discard(bv)

                                if lv_q is None:
                                    basis_flat = True
                                else:
                                    if pool_mode == "core4_50_50" and (LIN_V in lv_q):
                                        c_vals = [z_map[v] for v in COIN3_V if v in lv_q]
                                        z_pool = 0.5 * z_map[LIN_V] + 0.5 * float(np.mean(c_vals))
                                    else:
                                        z_pool = float(np.mean([z_map[v] for v in sorted(lv_q)]))
                                    phi_B = float(np.tanh(-z_pool / 2.0))

                    sig_valid = price_valid and basis_valid
                    flat_db = price_flat or basis_flat

                    if sig_valid:
                        last_valid_dec_ts = bc_ms
                        if flat_db:
                            dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            did_trade_or_flatten = True
                        else:
                            sm = cfg["signal_mode"]
                            sgn = float(cfg["sign_mult"])
                            if sm == "q_trapped":
                                q = sgn * float(np.sign(phi_R)) * min(abs(phi_R), abs(phi_B)) if (phi_R * phi_B > 0.0) else 0.0
                            elif sm == "q_crowded":
                                q = sgn * float(np.sign(phi_R)) * min(abs(phi_R), abs(phi_B)) if (phi_R * (-phi_B) > 0.0) else 0.0
                            elif sm == "linear_sum":
                                q = sgn * 0.5 * (phi_R + phi_B)
                            elif sm == "price_only":
                                q = sgn * phi_R
                            else:
                                q = sgn * phi_B

                            tin, tout = float(cfg["theta_in"]), float(cfg["theta_out"])
                            l_trig = q >= tin
                            s_trig = q <= -tin
                            if cfg["exit_mode"] == "hold_trend":
                                ex_l = phi_R <= tout
                                ex_s = phi_R >= -tout
                            else:
                                ex_l = q <= tout
                                ex_s = q >= -tout

                            if dir_state == 1:
                                if s_trig:
                                    if np.isfinite(se_now):
                                        eff = max(se_now, VOL_FLOOR)
                                        dir_state = -1
                                        locked_w = min(SYM_CAP, VOL_TGT / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                                    did_trade_or_flatten = True
                                elif ex_l:
                                    dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                                    did_trade_or_flatten = True
                            elif dir_state == -1:
                                if l_trig:
                                    if np.isfinite(se_now):
                                        eff = max(se_now, VOL_FLOOR)
                                        dir_state = 1
                                        locked_w = min(SYM_CAP, VOL_TGT / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                                    did_trade_or_flatten = True
                                elif ex_s:
                                    dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                                    did_trade_or_flatten = True
                            else:
                                if l_trig and np.isfinite(se_now):
                                    eff = max(se_now, VOL_FLOOR)
                                    dir_state = 1
                                    locked_w = min(SYM_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    did_trade_or_flatten = True
                                elif s_trig and np.isfinite(se_now):
                                    eff = max(se_now, VOL_FLOOR)
                                    dir_state = -1
                                    locked_w = min(SYM_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    did_trade_or_flatten = True
                    elif (cfg["exit_mode"] == "hold_trend") and (dir_state != 0) and price_valid:
                        if price_flat or (
                            (dir_state == 1 and phi_R <= float(cfg["theta_out"]))
                            or (dir_state == -1 and phi_R >= -float(cfg["theta_out"]))
                        ):
                            dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            did_trade_or_flatten = True

            if dir_state != 0 and ((last_valid_dec_ts is None) or (bc_ms - last_valid_dec_ts >= int(max_hold_ms))):
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                did_trade_or_flatten = True

            if dir_state != 0 and (not did_trade_or_flatten) and np.isfinite(se_now):
                eff_now = max(se_now, VOL_FLOOR)
                if eff_now >= TRIM_RATIO * locked_sigma:
                    locked_w = min(locked_w, min(SYM_CAP, VOL_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            raw_w[i, s_idx] = float(dir_state) * locked_w if dir_state != 0 else 0.0

    gross = np.sum(np.abs(raw_w), axis=1, keepdims=True)
    scale = np.where(gross > 1.0, 1.0 / np.maximum(gross, 1e-12), 1.0)
    raw_w = raw_w * scale
    if cfg["leg_filter"] == "long_only":
        raw_w = np.where(raw_w > 0.0, raw_w, 0.0)
    elif cfg["leg_filter"] == "short_only":
        raw_w = np.where(raw_w < 0.0, raw_w, 0.0)
    return pd.DataFrame(raw_w, index=ctx.index, columns=SYMBOLS, dtype=np.float64)
