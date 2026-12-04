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
DEFAULT_PARAMS = {"profile": "p01"}

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
CORE3_F = ("binance_perp_stable", "binance_perp_coin", "bybit_perp_coin")
COIN2_F = ("binance_perp_coin", "bybit_perp_coin")
COIN_SET = frozenset(COIN2_F)

BASE_RAW_START_MS = 1702627200000
BASE_ACTIVE_START_MS = 1714550400000
W90 = 270
MIN_V90 = 135
W180 = 540
MIN_V180 = 270
FLOOR_F = 0.002
FLOOR_D = 0.003
FLOOR_ZD = 0.08
FLOOR_LVL_RMS = 0.25
FLOOR_DISP_RMS = 0.25
VOL_TGT = 0.06
VOL_FLR = 0.15
SYM_CAP = 0.175
CHUNK_ROWS = 2_000_000


def _mk_cfg(
    src="hb_ind",
    venues=CORE3_F,
    min_v=2,
    req_coin=True,
    shift_h=-1,
    h_lvl=12,
    h_fast=4,
    h_disp=12,
    disp_op="ge",
    disp_thr=0.50,
    disp_mode="raw_pct",
    lvl_in=0.75,
    lvl_out=0.15,
    use_turn=True,
    turn_mode="ema_diff",
    turn_in=0.15,
    turn_stop=0.25,
    use_inval_stop=True,
    quad_mode="rollover",
    fixed_anchor=False,
    ret_orth=False,
    spread_mode="pool",
    delay_b=0,
    post_transform="none",
):
    return {
        "src": src,
        "venues": tuple(venues),
        "min_v": int(min_v),
        "req_coin": bool(req_coin),
        "shift_h": int(shift_h),
        "h_lvl": int(h_lvl),
        "h_fast": int(h_fast),
        "h_disp": int(h_disp),
        "disp_op": disp_op,
        "disp_thr": float(disp_thr),
        "disp_mode": disp_mode,
        "lvl_in": float(lvl_in),
        "lvl_out": float(lvl_out),
        "use_turn": bool(use_turn),
        "turn_mode": turn_mode,
        "turn_in": float(turn_in),
        "turn_stop": float(turn_stop),
        "use_inval_stop": bool(use_inval_stop),
        "quad_mode": quad_mode,
        "fixed_anchor": bool(fixed_anchor),
        "ret_orth": bool(ret_orth),
        "spread_mode": spread_mode,
        "delay_b": int(delay_b),
        "post_transform": post_transform,
    }


PROFILES = {
    "p01": _mk_cfg(),
    "p02": _mk_cfg(h_lvl=15, h_fast=5, h_disp=15),
    "p03": _mk_cfg(h_lvl=9, h_fast=4, h_disp=9),
    "p04": _mk_cfg(delay_b=1),
    "p05": _mk_cfg(src="native_funding", venues=("binance_native",), min_v=1, req_coin=False, shift_h=1, disp_op="none"),
    "p06": _mk_cfg(src="native_funding", venues=("binance_native",), min_v=1, req_coin=False, shift_h=1, disp_op="ge", disp_mode="rv_24h"),
    "p07": _mk_cfg(src="kl_rollover", venues=("klines",), min_v=1, req_coin=False, shift_h=-1, disp_op="ge", disp_mode="rv_24h"),
    "p08": _mk_cfg(src="kl_trend", venues=("klines",), min_v=1, req_coin=False, shift_h=-1, disp_op="none"),
    "p09": _mk_cfg(src="kl_rvol_ret", venues=("klines",), min_v=1, req_coin=False, shift_h=-1, disp_op="none"),
    "p10": _mk_cfg(src="m5_global_ls", venues=("metrics_5m",), min_v=1, req_coin=False, shift_h=-1, disp_op="none"),
    "p11": _mk_cfg(disp_op="none"),
    "p12": _mk_cfg(disp_op="none", use_turn=False, use_inval_stop=False),
    "p13": _mk_cfg(use_turn=False, use_inval_stop=False),
    "p14": _mk_cfg(disp_op="lt"),
    "p15": _mk_cfg(quad_mode="accel"),
    "p16": _mk_cfg(disp_op="none", lvl_in=1.25),
    "p17": _mk_cfg(disp_mode="std_z"),
    "p18": _mk_cfg(turn_mode="ind_minus_set"),
    "p19": _mk_cfg(use_inval_stop=False),
    "p20": _mk_cfg(src="hb_set", shift_h=1),
    "p21": _mk_cfg(fixed_anchor=True),
    "p22": _mk_cfg(ret_orth=True),
    "p23": _mk_cfg(post_transform="neg"),
    "p24": _mk_cfg(spread_mode="coin_minus_usdt", min_v=2, req_coin=True),
    "p25": _mk_cfg(venues=COIN2_F, min_v=2, req_coin=True),
    "p26": _mk_cfg(venues=("binance_perp_stable",), min_v=1, req_coin=False, disp_op="none"),
    "p27": _mk_cfg(h_lvl=4, h_fast=4, h_disp=4, disp_op="none", use_turn=False, use_inval_stop=False),
    "p28": _mk_cfg(shift_h=3),
    "p29": _mk_cfg(post_transform="long_only"),
    "p30": _mk_cfg(post_transform="short_only"),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError("Index contains NaT/NaN timestamps")
    if isinstance(idx, pd.DatetimeIndex):
        dt = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
        epoch = pd.Timestamp("1970-01-01T00:00:00Z")
        return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)
    if pd.api.types.is_integer_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.int64)
    arr = pd.to_numeric(pd.Index(idx), errors="coerce").to_numpy(dtype=np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError("Non-finite index timestamp")
    return arr.astype(np.int64)


def _winsor_sd(arr):
    if len(arr) <= 1:
        return 0.0
    q05, q95 = np.percentile(arr, [5.0, 95.0])
    return float(np.std(np.clip(arr, q05, q95), ddof=1))


def _dedup_keep_last(key_u, av, ts):
    n = len(key_u)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_mono = bool(
        np.all(
            (key_u[1:] > key_u[:-1])
            | ((key_u[1:] == key_u[:-1]) & (av[1:] > av[:-1]))
            | ((key_u[1:] == key_u[:-1]) & (av[1:] == av[:-1]) & (ts[1:] >= ts[:-1]))
        )
    )
    if is_mono:
        keep = np.empty(n, dtype=bool)
        keep[:-1] = (key_u[:-1] != key_u[1:]) | (av[:-1] != av[1:])
        keep[-1] = True
        return np.flatnonzero(keep)
    order = np.lexsort((ts, av, key_u))
    k_s = key_u[order]
    a_s = av[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (k_s[:-1] != k_s[1:]) | (a_s[:-1] != a_s[1:])
    keep[-1] = True
    return order[keep]


def _ema_clip_free(x, half_life, blk_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    k_len = 3 * int(half_life) + 1
    w = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(half_life))
    w_tot = float(np.sum(w))
    fin = np.isfinite(x)
    xv = np.where(fin, x, 0.0)
    num = np.convolve(xv, w, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:n]
    ok = fin & (den >= 0.50 * w_tot) & (den > 0.0) & (blk_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(fin_mask, half_life, blk_close_ms, mean_start_ms):
    n = len(fin_mask)
    if n == 0:
        return np.zeros(0, dtype=bool)
    k_len = 3 * int(half_life) + 1
    w = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(half_life))
    w_tot = float(np.sum(w))
    den = np.convolve(fin_mask.astype(np.float64), w, mode="full")[:n]
    return fin_mask & (den >= 0.50 * w_tot) & (den > 0.0) & (blk_close_ms >= mean_start_ms)


def _compute_1h_vol_and_price_grid(close_vals, bar_close_ms):
    t0 = int(bar_close_ms[0])
    t1 = int(bar_close_ms[-1])
    nh = int((t1 - t0) // BAR_MS) + 1
    h_idx = ((bar_close_ms - t0) // BAR_MS).astype(np.int64)
    px_h = np.full(nh, np.nan, dtype=np.float64)
    clean_c = np.where(np.isfinite(close_vals) & (close_vals > 0.0), close_vals, np.nan)
    px_h[h_idx] = clean_c

    r_1h = np.full(nh, np.nan, dtype=np.float64)
    if nh > 1:
        ok = np.isfinite(px_h[1:]) & np.isfinite(px_h[:-1])
        lr = np.full(nh - 1, np.nan, dtype=np.float64)
        lr[ok] = np.log(px_h[1:][ok] / px_h[:-1][ok])
        lr = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        r_1h[1:] = lr

    fin_r = np.isfinite(r_1h).astype(np.int64)
    r_zero = np.where(np.isfinite(r_1h), r_1h, 0.0)
    cs_n = np.concatenate(([0], np.cumsum(fin_r)))
    cs_s = np.concatenate(([0.0], np.cumsum(r_zero)))
    cs_sq = np.concatenate(([0.0], np.cumsum(r_zero * r_zero)))

    def _roll_vol(win, min_n):
        out = np.full(nh, np.nan, dtype=np.float64)
        idx = np.arange(nh, dtype=np.int64)
        lo = np.maximum(0, idx - win + 1)
        cnt = cs_n[idx + 1] - cs_n[lo]
        ok_v = cnt >= min_n
        if np.any(ok_v):
            c_ok = cnt[ok_v].astype(np.float64)
            s_ok = cs_s[idx[ok_v] + 1] - cs_s[lo[ok_v]]
            sq_ok = cs_sq[idx[ok_v] + 1] - cs_sq[lo[ok_v]]
            var = np.maximum(0.0, (sq_ok - (s_ok * s_ok) / c_ok) / np.maximum(c_ok - 1.0, 1.0))
            out[ok_v] = np.sqrt(var * 8760.0)
        return out

    s2 = _roll_vol(48, 24)
    s20 = _roll_vol(480, 240)
    sigma_eff_h = np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)
    return t0, nh, h_idx, px_h, r_1h, sigma_eff_h


def _price_flat_24h(px_h, hi):
    lo = max(0, int(hi) - 23)
    sl = px_h[lo : int(hi) + 1]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if int(hi) >= 23 and len(fin) < 2:
        return True
    if len(fin) < 2:
        return False
    med = float(np.median(fin))
    if med <= 1e-30:
        return True
    return float(np.ptp(fin)) <= 1e-12 * med


def _ingest_hb_funding(
    ctx,
    venues,
    bar_close_ms,
    cid0,
    n_blk,
    blk_close_ms,
    blk_start_ms,
    blk_has_close,
    raw_start_ms,
    shift_ms,
    need_ind,
    need_set,
    set_final_1h_only,
):
    rows = ctx.hyblock("hb_funding_rate")
    nv = len(venues)
    f_ind = np.full((2, nv, n_blk), np.nan, dtype=np.float64)
    f_set = np.full((2, nv, n_blk), np.nan, dtype=np.float64)
    if rows is None or len(rows) == 0:
        return f_ind, f_set
    req_cols = ["symbol", "exchange", "variant", "ts", "available_ts"]
    if need_ind:
        req_cols.append("indicative_funding_rate")
    if need_set:
        req_cols.append("funding_rate")
    for col in req_cols:
        if col not in rows.columns:
            return f_ind, f_set

    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {v: i for i, v in enumerate(venues)}
    max_close_ms = int(bar_close_ms[-1])
    corrupt_ind = np.zeros((2, nv, n_blk), dtype=bool)
    corrupt_set = np.zeros((2, nv, n_blk), dtype=bool)
    buckets = {(si, vi): [] for si in range(2) for vi in range(nv)}

    n_rows = len(rows)
    for start in range(0, n_rows, CHUNK_ROWS):
        ch = rows.iloc[start : min(start + CHUNK_ROWS, n_rows)]
        s_codes, s_uniques = pd.factorize(ch["symbol"], sort=False)
        if len(s_uniques) == 0:
            continue
        s_lut = np.array([sym_map.get(str(u).strip(), -1) if pd.notna(u) else -1 for u in s_uniques], dtype=np.int16)
        sc = np.where(s_codes >= 0, s_lut[np.maximum(s_codes, 0)], -1)
        m = sc >= 0
        if not np.any(m):
            continue

        e_codes, e_uniques = pd.factorize(ch["exchange"], sort=False)
        if len(e_uniques) == 0:
            continue
        e_lut = np.array([ex_map.get(str(u).strip(), -1) if pd.notna(u) else -1 for u in e_uniques], dtype=np.int16)
        ec = np.where(e_codes >= 0, e_lut[np.maximum(e_codes, 0)], -1)
        m &= ec >= 0
        if not np.any(m):
            continue

        v_codes, v_uniques = pd.factorize(ch["variant"], sort=False)
        if len(v_uniques) == 0:
            continue
        v_lut = np.array([1 if (pd.notna(u) and str(u).strip() == "native") else 0 for u in v_uniques], dtype=np.int8)
        m &= np.where(v_codes >= 0, v_lut[np.maximum(v_codes, 0)] == 1, False)
        if not np.any(m):
            continue

        idx_m = np.flatnonzero(m)
        sub = ch.iloc[idx_m]
        sc_m = sc[idx_m]
        ec_m = ec[idx_m]

        av = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype=np.float64)
        ts = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype=np.float64)
        ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close_ms)) & (av >= ts)
        if not np.any(ok_t):
            continue

        av_i = av[ok_t].astype(np.int64)
        ts_i = ts[ok_t].astype(np.int64)
        sc_m = sc_m[ok_t]
        ec_m = ec_m[ok_t]

        pos = np.searchsorted(bar_close_ms, av_i, side="left")
        in_rng = pos < len(bar_close_ms)
        if not np.any(in_rng):
            continue
        pos = pos[in_rng]
        av_i = av_i[in_rng]
        ts_i = ts_i[in_rng]
        sc_m = sc_m[in_rng]
        ec_m = ec_m[in_rng]

        b_av = ((av_i - shift_ms - 1) // BLOCK_MS + 1) - cid0
        b_bar = ((bar_close_ms[pos] - shift_ms - 1) // BLOCK_MS + 1) - cid0
        ok_b = (b_av == b_bar) & (b_av >= 0) & (b_av < n_blk)
        if not np.any(ok_b):
            continue
        b_clip = np.clip(b_av, 0, n_blk - 1)
        ok_b &= blk_has_close[b_clip] & (blk_close_ms[b_clip] >= raw_start_ms)
        if not np.any(ok_b):
            continue

        sub_idx = np.flatnonzero(ok_t)[in_rng][ok_b]
        av_i = av_i[ok_b]
        ts_i = ts_i[ok_b]
        b_i = b_av[ok_b].astype(np.int32)
        sc_m = sc_m[ok_b]
        ec_m = ec_m[ok_b]

        in_final_1h = (av_i > (blk_close_ms[b_i] - BAR_MS)) & (av_i <= blk_close_ms[b_i])
        in_post_set = in_final_1h if set_final_1h_only else ((av_i > (blk_start_ms[b_i] + BAR_MS)) & (av_i <= blk_close_ms[b_i]))

        ind_num = np.full(len(av_i), np.nan, dtype=np.float64)
        set_num = np.full(len(av_i), np.nan, dtype=np.float64)

        if need_ind:
            raw_col = sub["indicative_funding_rate"].iloc[sub_idx]
            nn = raw_col.notna().to_numpy()
            parsed = pd.to_numeric(raw_col, errors="coerce").to_numpy(dtype=np.float64)
            bad = in_final_1h & nn & (~np.isfinite(parsed) | (np.abs(parsed) > 5.0))
            if np.any(bad):
                corrupt_ind[sc_m[bad], ec_m[bad], b_i[bad]] = True
            ind_num = np.where(in_final_1h & np.isfinite(parsed) & (np.abs(parsed) <= 5.0), parsed, np.nan)

        if need_set:
            raw_col = sub["funding_rate"].iloc[sub_idx]
            nn = raw_col.notna().to_numpy()
            parsed = pd.to_numeric(raw_col, errors="coerce").to_numpy(dtype=np.float64)
            bad = in_post_set & nn & (~np.isfinite(parsed) | (np.abs(parsed) > 5.0))
            if np.any(bad):
                corrupt_set[sc_m[bad], ec_m[bad], b_i[bad]] = True
            set_num = np.where(in_post_set & np.isfinite(parsed) & (np.abs(parsed) <= 5.0), parsed, np.nan)

        keep_win = (in_final_1h if need_ind else np.zeros(len(av_i), dtype=bool)) | (
            in_post_set if need_set else np.zeros(len(av_i), dtype=bool)
        )
        if not np.any(keep_win):
            continue
        for si in range(2):
            for vi in range(nv):
                mm = keep_win & (sc_m == si) & (ec_m == vi)
                if np.any(mm):
                    buckets[(si, vi)].append(
                        (av_i[mm], ts_i[mm], b_i[mm], in_final_1h[mm], in_post_set[mm], ind_num[mm], set_num[mm])
                    )

    del rows

    for si in range(2):
        for vi in range(nv):
            parts = buckets[(si, vi)]
            if not parts:
                continue
            av_a = np.concatenate([p[0] for p in parts])
            ts_a = np.concatenate([p[1] for p in parts])
            b_a = np.concatenate([p[2] for p in parts])
            w1_a = np.concatenate([p[3] for p in parts])
            ws_a = np.concatenate([p[4] for p in parts])
            ind_a = np.concatenate([p[5] for p in parts])
            set_a = np.concatenate([p[6] for p in parts])
            buckets[(si, vi)] = []

            k_u = np.zeros(len(av_a), dtype=np.int8)
            keep = _dedup_keep_last(k_u, av_a, ts_a)
            av_a = av_a[keep]
            ts_a = ts_a[keep]
            b_a = b_a[keep]
            w1_a = w1_a[keep]
            ws_a = ws_a[keep]
            ind_a = ind_a[keep]
            set_a = set_a[keep]

            if need_ind:
                ok_i = w1_a & np.isfinite(ind_a) & (~corrupt_ind[si, vi, b_a])
                if np.any(ok_i):
                    bi_u = b_a[ok_i]
                    vi_u = ind_a[ok_i]
                    ord_b = np.argsort(bi_u, kind="mergesort")
                    bi_u = bi_u[ord_b]
                    vi_u = vi_u[ord_b]
                    uniq_b, starts, counts = np.unique(bi_u, return_index=True, return_counts=True)
                    for ub, st, cn in zip(uniq_b, starts, counts):
                        f_ind[si, vi, ub] = float(np.median(vi_u[st : st + cn]))

            if need_set:
                ok_s = ws_a & np.isfinite(set_a) & (~corrupt_set[si, vi, b_a])
                if np.any(ok_s):
                    bi_s = b_a[ok_s]
                    av_s = av_a[ok_s]
                    ts_s = ts_a[ok_s]
                    vs_s = set_a[ok_s]
                    ord_s = np.lexsort((ts_s, av_s, bi_s))
                    bi_s = bi_s[ord_s]
                    vs_s = vs_s[ord_s]
                    last_m = np.empty(len(bi_s), dtype=bool)
                    last_m[:-1] = bi_s[:-1] != bi_s[1:]
                    last_m[-1] = True
                    f_set[si, vi, bi_s[last_m]] = vs_s[last_m]

    pre_mask = blk_close_ms < raw_start_ms
    f_ind[:, :, pre_mask] = np.nan
    f_set[:, :, pre_mask] = np.nan
    return f_ind, f_set


def _ingest_native_funding(ctx, close_df, close_bar_pos, n_blk, blk_close_ms, blk_has_close, raw_start_ms):
    out = np.full((2, 1, n_blk), np.nan, dtype=np.float64)
    fr_df = ctx.funding_rate
    fi_df = ctx.funding_interval_hours
    if fr_df is None or len(fr_df) == 0:
        return out

    fr_w = fr_df.reindex(close_df.index)
    fi_w = fi_df.reindex(close_df.index) if fi_df is not None else None

    for si, sym in enumerate(SYMBOLS):
        if sym not in fr_w.columns:
            continue
        raw_r = fr_w[sym]
        r_nn = raw_r.notna().to_numpy(dtype=bool)
        r_num = pd.to_numeric(raw_r, errors="coerce").to_numpy(dtype=np.float64)

        has_fi = (fi_w is not None) and (sym in fi_w.columns)
        if has_fi:
            raw_i = fi_w[sym]
            i_nn = raw_i.notna().to_numpy(dtype=bool)
            i_num = pd.to_numeric(raw_i, errors="coerce").to_numpy(dtype=np.float64)
        else:
            i_nn = np.zeros(len(r_num), dtype=bool)
            i_num = np.full(len(r_num), 8.0, dtype=np.float64)

        for bi in range(n_blk):
            if (not blk_has_close[bi]) or (blk_close_ms[bi] < raw_start_ms):
                continue
            ci = int(close_bar_pos[bi])
            if ci < 0 or ci >= len(r_num) or (not r_nn[ci]):
                continue
            rv = r_num[ci]
            if not np.isfinite(rv):
                continue
            if i_nn[ci]:
                iv = i_num[ci]
                if (not np.isfinite(iv)) or iv <= 0.0 or iv > 24.0:
                    continue
            else:
                iv = 8.0
            val_pct = float(rv) * 100.0 * (8.0 / float(iv))
            if np.isfinite(val_pct) and abs(val_pct) <= 5.0:
                out[si, 0, bi] = val_pct
    return out


def _ingest_m5_global_ls(ctx, close_df, bar_close_ms, n_blk, blk_close_ms, blk_has_close, raw_start_ms):
    out = np.full((2, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, n_blk), dtype=bool)
    df_m = ctx.metric("global_account_ls_ratio")
    if df_m is None or len(df_m) == 0:
        return out, frz
    df_m = df_m.reindex(close_df.index)
    for si, sym in enumerate(SYMBOLS):
        if sym not in df_m.columns:
            continue
        raw_s = df_m[sym]
        nn = raw_s.notna().to_numpy(dtype=bool)
        vals = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64)
        for bi in range(n_blk):
            if (not blk_has_close[bi]) or (blk_close_ms[bi] < raw_start_ms):
                continue
            bc = int(blk_close_ms[bi])
            bs = bc - BLOCK_MS
            lo = int(np.searchsorted(bar_close_ms, bs, side="right"))
            hi = int(np.searchsorted(bar_close_ms, bc, side="right"))
            if hi <= lo:
                continue
            sl_nn = nn[lo:hi]
            sl_v = vals[lo:hi]
            hard_bad = sl_nn & (~np.isfinite(sl_v) | (sl_v < 0.0) | (sl_v > 1000.0))
            if np.any(hard_bad):
                continue
            n_nn = int(np.sum(sl_nn))
            if n_nn == 0:
                continue
            soft_zero = sl_nn & (sl_v == 0.0)
            if float(np.sum(soft_zero)) > 0.10 * float(n_nn):
                continue
            good = sl_nn & np.isfinite(sl_v) & (sl_v > 0.0) & (sl_v <= 1000.0)
            if int(np.sum(good)) < 2:
                continue
            p_contr = -100.0 * sl_v[good] / (1.0 + sl_v[good])
            lo32 = int(np.searchsorted(bar_close_ms, bc - 32 * BAR_MS, side="right"))
            sl32 = vals[lo32:hi]
            g32 = sl32[np.isfinite(sl32) & (sl32 > 0.0) & (sl32 <= 1000.0)]
            if len(g32) >= 6 and len(np.unique(np.round(g32, 10))) < 3:
                frz[si, bi] = True
                continue
            out[si, bi] = float(np.mean(p_contr))
    return out, frz


def _venue_stuck_72h(arr, eval_b):
    lo = max(0, int(eval_b) - 8)
    sl = arr[lo : int(eval_b) + 1]
    fin = sl[np.isfinite(sl)]
    if len(fin) < 7:
        return False
    c_val = float(fin[-1])
    if float(np.ptp(fin)) <= 1e-12 and abs(c_val - 0.01) > 5e-4 and abs(c_val) > 5e-4:
        return True
    return False


def _enumerate_subsets(indices, min_v, req_coin, venues):
    m = len(indices)
    out = []
    for k in range(m, min_v - 1, -1):
        if k == 3 and m == 3:
            cands = [tuple(indices)]
        elif k == 2:
            cands = [(indices[i], indices[j]) for i in range(m) for j in range(i + 1, m)]
        elif k == 1:
            cands = [(indices[i],) for i in range(m)]
        else:
            cands = []
        for c in cands:
            if req_coin and not any(venues[i] in COIN_SET for i in c):
                continue
            out.append(c)
    return out


def _eval_funding_block(
    cfg,
    f_ind_s,
    f_set_s,
    r8_s,
    rv24_s,
    rv_frz_s,
    blk_close_ms,
    mean_start_ms,
    eval_b,
):
    h_lvl = cfg["h_lvl"]
    h_fast = cfg["h_fast"]
    h_disp = cfg["h_disp"]
    max_h = max(h_lvl, h_fast, h_disp)
    w0 = eval_b - (W90 - 1)
    we0 = w0 - 3 * max_h
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, 0.0, 0.0, 0.0

    venues = cfg["venues"]
    nv = len(venues)
    min_v = cfg["min_v"]
    req_coin = cfg["req_coin"]
    bc_ext = blk_close_ms[we0 : eval_b + 1]
    off = w0 - we0

    f_act = f_set_s if cfg["src"] == "hb_set" else f_ind_s
    need_set_in_turn = cfg["turn_mode"] == "ind_minus_set"

    wd_idx = [
        vi
        for vi in range(nv)
        if np.isfinite(f_act[vi, eval_b]) and ((not need_set_in_turn) or np.isfinite(f_set_s[vi, eval_b]))
    ]
    if len(wd_idx) < min_v:
        return False, False, 0.0, 0.0, 0.0

    wd_subs = _enumerate_subsets(wd_idx, min_v, req_coin, venues)
    wd_q = None
    for sub in wd_subs:
        if cfg["spread_mode"] == "coin_minus_usdt":
            if 0 not in sub or not any(venues[i] in COIN_SET for i in sub):
                continue
        cm_ext = np.ones(eval_b - we0 + 1, dtype=bool)
        for vi in sub:
            cm_ext &= np.isfinite(f_act[vi, we0 : eval_b + 1])
            if need_set_in_turn:
                cm_ext &= np.isfinite(f_set_s[vi, we0 : eval_b + 1])
        if cfg["ret_orth"]:
            cm_ext &= np.isfinite(r8_s[we0 : eval_b + 1])
        cm_r = cm_ext[off:]
        if (not cm_r[-1]) or int(np.sum(cm_r)) < MIN_V90:
            continue
        r_lvl = _ema_reach(cm_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        r_fst = _ema_reach(cm_ext, h_fast, bc_ext, mean_start_ms)[off:]
        if not (r_lvl[-1] and r_fst[-1] and int(np.sum(r_lvl)) >= MIN_V90 and int(np.sum(r_fst)) >= MIN_V90):
            continue
        if cfg["disp_op"] != "none" and cfg["disp_mode"] in ("raw_pct", "std_z"):
            r_dsp = _ema_reach(cm_ext, h_disp, bc_ext, mean_start_ms)[off:]
            if not (r_dsp[-1] and int(np.sum(r_dsp)) >= MIN_V90):
                continue
        wd_q = sub
        break

    if wd_q is None:
        return False, False, 0.0, 0.0, 0.0

    rv_gate_val = 0.0
    if cfg["disp_op"] != "none" and cfg["disp_mode"] == "rv_24h":
        rv_ext = rv24_s[we0 : eval_b + 1]
        rv_frz_ext = rv_frz_s[we0 : eval_b + 1]
        rv_hd = np.isfinite(rv_ext) | rv_frz_ext
        rv_hd_reach = _ema_reach(rv_hd, h_disp, bc_ext, mean_start_ms)[off:]
        if (not rv_hd[off:][-1]) or int(np.sum(rv_hd[off:])) < MIN_V90 or (not rv_hd_reach[-1]) or int(np.sum(rv_hd_reach)) < MIN_V90:
            return False, False, 0.0, 0.0, 0.0
        if rv_frz_ext[-1]:
            return True, True, 0.0, 0.0, 0.0
        rv_fin = np.isfinite(rv_ext) & (~rv_frz_ext)
        rv_fin_reach = _ema_reach(rv_fin, h_disp, bc_ext, mean_start_ms)[off:]
        if (not rv_fin[off:][-1]) or int(np.sum(rv_fin[off:])) < MIN_V90 or (not rv_fin_reach[-1]) or int(np.sum(rv_fin_reach)) < MIN_V90:
            return True, True, 0.0, 0.0, 0.0
        rv_90 = rv_ext[off:][rv_fin[off:]]
        sd_rv = float(np.std(rv_90, ddof=1)) if len(rv_90) > 1 else 0.0
        if sd_rv <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        med_rv = float(np.median(rv_90))
        mad_rv = float(np.median(np.abs(rv_90 - med_rv)))
        sc_rv = max(1.4826 * mad_rv, 0.5 * sd_rv)
        z_rv_ext = 3.0 * np.tanh((np.where(rv_fin, rv_ext, np.nan) - med_rv) / (3.0 * sc_rv))
        m_rv = _ema_clip_free(z_rv_ext, h_disp, bc_ext, mean_start_ms)[off:]
        m_rv_fin = m_rv[np.isfinite(m_rv)]
        if (not np.isfinite(m_rv[-1])) or len(m_rv_fin) < MIN_V90 or float(np.std(m_rv_fin, ddof=1)) <= 1e-9:
            return True, True, 0.0, 0.0, 0.0
        rms_rv = float(np.sqrt(np.mean(m_rv_fin * m_rv_fin)))
        rv_gate_val = float(m_rv[-1]) / max(rms_rv, FLOOR_DISP_RMS)

    lv_idx = [
        vi
        for vi in wd_idx
        if (not _venue_stuck_72h(f_act[vi], eval_b)) and ((not need_set_in_turn) or (not _venue_stuck_72h(f_set_s[vi], eval_b)))
    ]
    if len(lv_idx) < min_v:
        return True, True, 0.0, 0.0, 0.0

    lv_subs = _enumerate_subsets(lv_idx, min_v, req_coin, venues)
    for sub in lv_subs:
        if cfg["spread_mode"] == "coin_minus_usdt":
            if 0 not in sub or not any(venues[i] in COIN_SET for i in sub):
                continue
        cm_ext = np.ones(eval_b - we0 + 1, dtype=bool)
        for vi in sub:
            cm_ext &= np.isfinite(f_act[vi, we0 : eval_b + 1])
            if need_set_in_turn:
                cm_ext &= np.isfinite(f_set_s[vi, we0 : eval_b + 1])
        if cfg["ret_orth"]:
            cm_ext &= np.isfinite(r8_s[we0 : eval_b + 1])
        cm_r = cm_ext[off:]
        if (not cm_r[-1]) or int(np.sum(cm_r)) < MIN_V90:
            continue
        r_lvl = _ema_reach(cm_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        r_fst = _ema_reach(cm_ext, h_fast, bc_ext, mean_start_ms)[off:]
        if not (r_lvl[-1] and r_fst[-1] and int(np.sum(r_lvl)) >= MIN_V90 and int(np.sum(r_fst)) >= MIN_V90):
            continue
        if cfg["disp_op"] != "none" and cfg["disp_mode"] in ("raw_pct", "std_z"):
            r_dsp = _ema_reach(cm_ext, h_disp, bc_ext, mean_start_ms)[off:]
            if not (r_dsp[-1] and int(np.sum(r_dsp)) >= MIN_V90):
                continue

        m_c = len(sub)
        z_mat = np.full((m_c, len(cm_ext)), np.nan, dtype=np.float64)
        surp_mat = np.full((m_c, len(cm_ext)), np.nan, dtype=np.float64)

        for j, vi in enumerate(sub):
            x_ext = np.where(cm_ext, f_act[vi, we0 : eval_b + 1], np.nan)
            x_90 = x_ext[off:][cm_r]
            med_v = 0.01 if cfg["fixed_anchor"] else float(np.median(x_90))
            mad_v = float(np.median(np.abs(x_90 - med_v)))
            sd_w = _winsor_sd(x_90)
            sc_v = max(1.4826 * mad_v, 0.5 * sd_w, FLOOR_F)
            z_mat[j] = 3.0 * np.tanh((x_ext - med_v) / (3.0 * sc_v))

            if need_set_in_turn:
                s_ext = np.where(cm_ext, f_act[vi, we0 : eval_b + 1] - f_set_s[vi, we0 : eval_b + 1], np.nan)
                s_90 = s_ext[off:][cm_r]
                mad_s = float(np.median(np.abs(s_90)))
                sd_sw = _winsor_sd(s_90)
                sc_s = max(1.4826 * mad_s, 0.5 * sd_sw, FLOOR_F)
                surp_mat[j] = 3.0 * np.tanh(s_ext / (3.0 * sc_s))

        if cfg["spread_mode"] == "coin_minus_usdt":
            usdt_pos = sub.index(0)
            coin_pos = [j for j, vi in enumerate(sub) if venues[vi] in COIN_SET]
            z_bar_raw = np.mean(z_mat[coin_pos], axis=0) - z_mat[usdt_pos]
        else:
            z_bar_raw = np.mean(z_mat, axis=0)

        z_bar_90 = z_bar_raw[off:][cm_r]
        if len(z_bar_90) < MIN_V90 or float(np.std(z_bar_90, ddof=1)) <= 1e-9:
            continue

        m_lvl_90 = _ema_clip_free(z_bar_raw, h_lvl, bc_ext, mean_start_ms)[off:]
        m_fast_90 = _ema_clip_free(z_bar_raw, h_fast, bc_ext, mean_start_ms)[off:]
        cm_m = np.isfinite(m_lvl_90) & np.isfinite(m_fast_90)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_V90:
            continue

        if cfg["ret_orth"]:
            r_ext = np.where(cm_ext, r8_s[we0 : eval_b + 1], np.nan)
            r_90 = r_ext[off:][cm_r]
            sd_r = float(np.std(r_90, ddof=1)) if len(r_90) > 1 else 0.0
            if sd_r <= 1e-12:
                continue
            sc_r = max(1.4826 * float(np.median(np.abs(r_90))), 0.5 * sd_r)
            u_r_ext = np.tanh(r_ext / (2.0 * sc_r))
            mr_lvl = _ema_clip_free(u_r_ext, h_lvl, bc_ext, mean_start_ms)[off:]
            mr_fast = _ema_clip_free(u_r_ext, h_fast, bc_ext, mean_start_ms)[off:]
            cm_m = cm_m & np.isfinite(mr_lvl) & np.isfinite(mr_fast)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_V90:
                continue
            y_lvl = m_lvl_90[cm_m]
            x_lvl = mr_lvl[cm_m]
            xc = x_lvl - float(np.mean(x_lvl))
            vx = float(np.dot(xc, xc))
            if vx <= 1e-12:
                continue
            b_lvl = float(np.dot(xc, y_lvl - float(np.mean(y_lvl)))) / vx
            lvl_vec = y_lvl - b_lvl * x_lvl

            y_trn = m_fast_90[cm_m] - m_lvl_90[cm_m]
            x_trn = mr_fast[cm_m] - mr_lvl[cm_m]
            xd = x_trn - float(np.mean(x_trn))
            vxd = float(np.dot(xd, xd))
            if vxd <= 1e-12:
                continue
            b_trn = float(np.dot(xd, y_trn - float(np.mean(y_trn)))) / vxd
            trn_vec = y_trn - b_trn * x_trn
        else:
            lvl_vec = m_lvl_90[cm_m]
            trn_vec = m_fast_90[cm_m] - m_lvl_90[cm_m]

        if float(np.std(lvl_vec, ddof=1)) <= 1e-9:
            continue

        rms_lvl = float(np.sqrt(np.mean(lvl_vec * lvl_vec)))
        flr_lvl = 0.20 if cfg["spread_mode"] == "coin_minus_usdt" else FLOOR_LVL_RMS
        scale_lvl = max(rms_lvl, flr_lvl)
        m_lvl_cur = float(lvl_vec[-1]) / scale_lvl

        if need_set_in_turn:
            surp_pool = np.mean(surp_mat, axis=0)
            m_surp = _ema_clip_free(surp_pool, h_fast, bc_ext, mean_start_ms)[off:]
            cm_s = cm_m & np.isfinite(m_surp)
            if (not cm_s[-1]) or int(np.sum(cm_s)) < MIN_V90:
                continue
            s_vec = m_surp[cm_s]
            if float(np.std(s_vec, ddof=1)) <= 1e-9:
                continue
            rms_s = float(np.sqrt(np.mean(s_vec * s_vec)))
            d_turn_cur = 0.75 * float(s_vec[-1]) / max(rms_s, FLOOR_LVL_RMS)
        else:
            d_turn_cur = float(trn_vec[-1]) / scale_lvl

        z_disp_cur = 0.0
        if cfg["disp_op"] != "none":
            if cfg["disp_mode"] == "rv_24h":
                z_disp_cur = rv_gate_val
            else:
                if m_c < 2:
                    continue
                pairs = []
                for a in range(m_c):
                    for b_i in range(a + 1, m_c):
                        if cfg["disp_mode"] == "std_z":
                            pairs.append(np.abs(z_mat[a] - z_mat[b_i]))
                        else:
                            va = np.where(cm_ext, f_act[sub[a], we0 : eval_b + 1], np.nan)
                            vb = np.where(cm_ext, f_act[sub[b_i], we0 : eval_b + 1], np.nan)
                            pairs.append(np.abs(va - vb))
                disp_ext = np.mean(np.stack(pairs, axis=0), axis=0)
                disp_90 = disp_ext[off:][cm_r]
                med_d = float(np.median(disp_90))
                mad_d = float(np.median(np.abs(disp_90 - med_d)))
                sd_dw = _winsor_sd(disp_90)
                flr_d = FLOOR_ZD if cfg["disp_mode"] == "std_z" else FLOOR_D
                sc_d = max(1.4826 * mad_d, 0.5 * sd_dw, flr_d)
                z_disp_ext = 3.0 * np.tanh((disp_ext - med_d) / (3.0 * sc_d))
                m_disp = _ema_clip_free(z_disp_ext, h_disp, bc_ext, mean_start_ms)[off:]
                cm_d = cm_m & np.isfinite(m_disp)
                if (not cm_d[-1]) or int(np.sum(cm_d)) < MIN_V90:
                    continue
                d_vec = m_disp[cm_d]
                rms_d = float(np.sqrt(np.mean(d_vec * d_vec)))
                z_disp_cur = float(d_vec[-1]) / max(rms_d, FLOOR_DISP_RMS)

        return True, False, m_lvl_cur, d_turn_cur, z_disp_cur

    return True, True, 0.0, 0.0, 0.0


def _eval_non_funding_block(cfg, r8_s, rv24_s, rv_frz_s, m5_s, m5_frz_s, blk_close_ms, mean_start_ms, eval_b):
    src = cfg["src"]
    h_lvl = cfg["h_lvl"]
    h_fast = cfg["h_fast"]
    h_disp = cfg["h_disp"]
    max_h = max(h_lvl, h_fast, h_disp)
    w0 = eval_b - (W90 - 1)
    we0 = w0 - 3 * max_h
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, 0.0, 0.0, 0.0
    bc_ext = blk_close_ms[we0 : eval_b + 1]
    off = w0 - we0

    if src == "kl_rollover":
        r_ext = r8_s[we0 : eval_b + 1]
        rv_ext = rv24_s[we0 : eval_b + 1]
        rv_fz = rv_frz_s[we0 : eval_b + 1]
        hd = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rv_fz)
        hd_lvl = _ema_reach(hd, h_lvl, bc_ext, mean_start_ms)[off:]
        hd_fst = _ema_reach(hd, h_fast, bc_ext, mean_start_ms)[off:]
        hd_dsp = _ema_reach(hd, h_disp, bc_ext, mean_start_ms)[off:]
        if (
            (not hd[off:][-1])
            or int(np.sum(hd[off:])) < MIN_V90
            or (not hd_lvl[-1])
            or int(np.sum(hd_lvl)) < MIN_V90
            or (not hd_fst[-1])
            or int(np.sum(hd_fst)) < MIN_V90
            or (not hd_dsp[-1])
            or int(np.sum(hd_dsp)) < MIN_V90
        ):
            return False, False, 0.0, 0.0, 0.0
        if rv_fz[-1]:
            return True, True, 0.0, 0.0, 0.0
        cm_ext = np.isfinite(r_ext) & np.isfinite(rv_ext) & (~rv_fz)
        cm_r = cm_ext[off:]
        r_lvl = _ema_reach(cm_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        r_fst = _ema_reach(cm_ext, h_fast, bc_ext, mean_start_ms)[off:]
        r_dsp = _ema_reach(cm_ext, h_disp, bc_ext, mean_start_ms)[off:]
        if (
            (not cm_r[-1])
            or int(np.sum(cm_r)) < MIN_V90
            or (not r_lvl[-1])
            or int(np.sum(r_lvl)) < MIN_V90
            or (not r_fst[-1])
            or int(np.sum(r_fst)) < MIN_V90
            or (not r_dsp[-1])
            or int(np.sum(r_dsp)) < MIN_V90
        ):
            return True, True, 0.0, 0.0, 0.0
        tr4 = r8_s[max(0, eval_b - 3) : eval_b + 1]
        tr4_f = tr4[np.isfinite(tr4)]
        if len(tr4_f) >= 3 and float(np.ptp(tr4_f)) <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        r_90 = r_ext[off:][cm_r]
        rv_90 = rv_ext[off:][cm_r]
        sd_r = float(np.std(r_90, ddof=1))
        sd_rv = float(np.std(rv_90, ddof=1))
        if sd_r <= 1e-12 or sd_rv <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        sc_r = max(1.4826 * float(np.median(np.abs(r_90))), 0.5 * sd_r)
        z_r_ext = 3.0 * np.tanh(np.where(cm_ext, r_ext, np.nan) / (3.0 * sc_r))
        m_lvl = _ema_clip_free(z_r_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        m_fst = _ema_clip_free(z_r_ext, h_fast, bc_ext, mean_start_ms)[off:]
        med_rv = float(np.median(rv_90))
        sc_rv = max(1.4826 * float(np.median(np.abs(rv_90 - med_rv))), 0.5 * sd_rv)
        z_rv_ext = 3.0 * np.tanh((np.where(cm_ext, rv_ext, np.nan) - med_rv) / (3.0 * sc_rv))
        m_rv = _ema_clip_free(z_rv_ext, h_disp, bc_ext, mean_start_ms)[off:]
        cm_m = np.isfinite(m_lvl) & np.isfinite(m_fst) & np.isfinite(m_rv)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_V90:
            return True, True, 0.0, 0.0, 0.0
        lvl_v = m_lvl[cm_m]
        rv_v = m_rv[cm_m]
        if float(np.std(lvl_v, ddof=1)) <= 1e-9 or float(np.std(rv_v, ddof=1)) <= 1e-9:
            return True, True, 0.0, 0.0, 0.0
        scale_lvl = max(float(np.sqrt(np.mean(lvl_v * lvl_v))), 0.04)
        scale_rv = max(float(np.sqrt(np.mean(rv_v * rv_v))), FLOOR_DISP_RMS)
        return True, False, float(m_lvl[-1]) / scale_lvl, float(m_fst[-1] - m_lvl[-1]) / scale_lvl, float(m_rv[-1]) / scale_rv

    if src == "kl_trend":
        r_ext = r8_s[we0 : eval_b + 1]
        fin = np.isfinite(r_ext)
        em = _ema_reach(fin, h_lvl, bc_ext, mean_start_ms)[off:]
        if (not fin[off:][-1]) or int(np.sum(fin[off:])) < MIN_V90 or (not em[-1]) or int(np.sum(em)) < MIN_V90:
            return False, False, 0.0, 0.0, 0.0
        tr4 = r8_s[max(0, eval_b - 3) : eval_b + 1]
        tr4_f = tr4[np.isfinite(tr4)]
        if len(tr4_f) >= 3 and float(np.ptp(tr4_f)) <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        r_90 = r_ext[off:][fin[off:]]
        sd_r = float(np.std(r_90, ddof=1))
        if sd_r <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        sc_r = max(1.4826 * float(np.median(np.abs(r_90))), 0.5 * sd_r)
        phi_r = np.tanh(r_ext / (2.0 * sc_r))
        m_r = _ema_clip_free(phi_r, h_lvl, bc_ext, mean_start_ms)[off:]
        m_fin = m_r[np.isfinite(m_r)]
        if (not np.isfinite(m_r[-1])) or len(m_fin) < MIN_V90:
            return False, False, 0.0, 0.0, 0.0
        if float(np.std(m_fin, ddof=1)) <= 1e-9:
            return True, True, 0.0, 0.0, 0.0
        rms = float(np.sqrt(np.mean(m_fin * m_fin)))
        return True, False, float(m_r[-1]) / max(rms, 0.04), 0.0, 0.0

    if src == "kl_rvol_ret":
        w180_0 = eval_b - (W180 - 1)
        if w180_0 < 0:
            return False, False, 0.0, 0.0, 0.0
        r_ext = r8_s[we0 : eval_b + 1]
        rv_180 = rv24_s[w180_0 : eval_b + 1]
        rv_fz_180 = rv_frz_s[w180_0 : eval_b + 1]
        rv_ext = rv24_s[we0 : eval_b + 1]
        rv_fz_ext = rv_frz_s[we0 : eval_b + 1]
        hd_180 = np.isfinite(rv_180) | rv_fz_180
        hd_ext = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rv_fz_ext)
        hd_em = _ema_reach(hd_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        if (
            (not hd_ext[off:][-1])
            or int(np.sum(hd_ext[off:])) < MIN_V90
            or int(np.sum(hd_180)) < MIN_V180
            or (not hd_em[-1])
            or int(np.sum(hd_em)) < MIN_V90
        ):
            return False, False, 0.0, 0.0, 0.0
        if rv_fz_ext[-1]:
            return True, True, 0.0, 0.0, 0.0
        rv_180_fin = rv_180[np.isfinite(rv_180) & (~rv_fz_180)]
        cm_ext = np.isfinite(r_ext) & np.isfinite(rv_ext) & (~rv_fz_ext)
        cm_r = cm_ext[off:]
        fin_em = _ema_reach(cm_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        if (
            (not cm_r[-1])
            or int(np.sum(cm_r)) < MIN_V90
            or len(rv_180_fin) < MIN_V180
            or (not fin_em[-1])
            or int(np.sum(fin_em)) < MIN_V90
        ):
            return True, True, 0.0, 0.0, 0.0
        tr4 = r8_s[max(0, eval_b - 3) : eval_b + 1]
        tr4_f = tr4[np.isfinite(tr4)]
        if len(tr4_f) >= 3 and float(np.ptp(tr4_f)) <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        r_90 = r_ext[off:][cm_r]
        sd_r = float(np.std(r_90, ddof=1))
        sd_rv = float(np.std(rv_180_fin, ddof=1))
        if sd_r <= 1e-12 or sd_rv <= 1e-12:
            return True, True, 0.0, 0.0, 0.0
        sc_r = max(1.4826 * float(np.median(np.abs(r_90))), 0.5 * sd_r)
        med_rv = float(np.median(rv_180_fin))
        sc_rv = max(1.4826 * float(np.median(np.abs(rv_180_fin - med_rv))), 0.5 * sd_rv)
        z_rv_ext = np.clip((np.where(cm_ext, rv_ext, np.nan) - med_rv) / sc_rv, -3.0, 3.0)
        w_rv_ext = 1.0 / (1.0 + np.exp(-2.5 * (z_rv_ext - 1.0)))
        q_ext = np.tanh(np.where(cm_ext, r_ext, np.nan) / (2.0 * sc_r)) * w_rv_ext
        m_90 = _ema_clip_free(q_ext, h_lvl, bc_ext, mean_start_ms)[off:]
        m_fin = m_90[np.isfinite(m_90)]
        if (not np.isfinite(m_90[-1])) or len(m_fin) < MIN_V90 or float(np.std(m_fin, ddof=1)) <= 1e-9:
            return True, True, 0.0, 0.0, 0.0
        rms = float(np.sqrt(np.mean(m_fin * m_fin)))
        return True, False, float(m_90[-1]) / max(rms, 0.04), 0.0, 0.0

    x_ext = m5_s[we0 : eval_b + 1]
    fz_ext = m5_frz_s[we0 : eval_b + 1]
    hd = np.isfinite(x_ext) | fz_ext
    hd_em = _ema_reach(hd, h_lvl, bc_ext, mean_start_ms)[off:]
    if (not hd[off:][-1]) or int(np.sum(hd[off:])) < MIN_V90 or (not hd_em[-1]) or int(np.sum(hd_em)) < MIN_V90:
        return False, False, 0.0, 0.0, 0.0
    if fz_ext[-1]:
        return True, True, 0.0, 0.0, 0.0
    fin = np.isfinite(x_ext) & (~fz_ext)
    fin_em = _ema_reach(fin, h_lvl, bc_ext, mean_start_ms)[off:]
    if (not fin[off:][-1]) or int(np.sum(fin[off:])) < MIN_V90 or (not fin_em[-1]) or int(np.sum(fin_em)) < MIN_V90:
        return True, True, 0.0, 0.0, 0.0
    tr4 = m5_s[max(0, eval_b - 3) : eval_b + 1]
    tr4_f = tr4[np.isfinite(tr4)]
    if len(tr4_f) >= 3 and float(np.ptp(tr4_f)) <= 1e-12:
        return True, True, 0.0, 0.0, 0.0
    x_90 = x_ext[off:][fin[off:]]
    sd_x = float(np.std(x_90, ddof=1))
    if sd_x <= 1e-6:
        return True, True, 0.0, 0.0, 0.0
    med_x = float(np.median(x_90))
    sc_x = max(1.4826 * float(np.median(np.abs(x_90 - med_x))), 0.5 * sd_x)
    phi_x = np.tanh((np.where(fin, x_ext, np.nan) - med_x) / (2.0 * sc_x))
    m_x = _ema_clip_free(phi_x, h_lvl, bc_ext, mean_start_ms)[off:]
    m_fin = m_x[np.isfinite(m_x)]
    if (not np.isfinite(m_x[-1])) or len(m_fin) < MIN_V90 or float(np.std(m_fin, ddof=1)) <= 1e-9:
        return True, True, 0.0, 0.0, 0.0
    rms = float(np.sqrt(np.mean(m_fin * m_fin)))
    return True, False, float(m_x[-1]) / max(rms, 0.06 / np.sqrt(float(h_lvl) / 9.0)), 0.0, 0.0


def target_weights(ctx, params=None):
    prof = "p01" if (params is None or "profile" not in params or params["profile"] is None) else str(params["profile"])
    if prof not in PROFILES:
        raise ValueError(f"Unknown profile: {prof}")
    cfg = PROFILES[prof]

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(0.0, index=ctx.index[:0], columns=SYMBOLS, dtype=np.float64)

    out = pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
    if any(s not in close_df.columns for s in SYMBOLS):
        return out

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = cfg["shift_h"] * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = raw_start_ms + 45 * BLOCK_MS
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    bar_cids = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    cid0 = int(bar_cids[0])
    cid1 = int(bar_cids[-1])
    n_blk = cid1 - cid0 + 1
    blk_cids = np.arange(cid0, cid1 + 1, dtype=np.int64)
    blk_close_ms = blk_cids * BLOCK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLOCK_MS
    is_blk_close_bar = (bar_close_ms - shift_ms) % BLOCK_MS == 0
    close_bar_pos = np.full(n_blk, -1, dtype=np.int64)
    for pi in np.flatnonzero(is_blk_close_bar):
        bi = int(bar_cids[pi] - cid0)
        if 0 <= bi < n_blk:
            close_bar_pos[bi] = pi
    blk_has_close = close_bar_pos >= 0

    px_grids = []
    r8_all = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv24_all = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz_all = np.zeros((2, n_blk), dtype=bool)

    for si, sym in enumerate(SYMBOLS):
        c_vals = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        t0, nh, h_idx, px_h, r_1h, sigma_eff_h = _compute_1h_vol_and_price_grid(c_vals, bar_close_ms)
        px_grids.append((c_vals, t0, nh, h_idx, px_h, sigma_eff_h))

        for bi in range(n_blk):
            if not blk_has_close[bi]:
                continue
            bc = int(blk_close_ms[bi])
            hi_c = (bc - t0) // BAR_MS
            hi_s = (bc - BLOCK_MS - t0) // BAR_MS
            if 0 <= hi_c < nh and 0 <= hi_s < nh and blk_close_ms[bi] >= raw_start_ms:
                p_c = px_h[hi_c]
                p_s = px_h[hi_s]
                if np.isfinite(p_c) and np.isfinite(p_s) and p_c > 0.0 and p_s > 0.0:
                    lr = float(np.log(p_c / p_s))
                    if abs(lr) <= 1.0:
                        r8_all[si, bi] = lr
            if 0 <= hi_c < nh:
                lo_r = max(0, hi_c - 23)
                sl_r = r_1h[lo_r : hi_c + 1]
                fin_r = sl_r[np.isfinite(sl_r)]
                if len(fin_r) >= 12:
                    msq = float(np.mean(fin_r * fin_r))
                    if msq <= 1e-24:
                        rv_frz_all[si, bi] = True
                    else:
                        rv24_all[si, bi] = 0.5 * float(np.log(msq))

    src = cfg["src"]
    f_ind = None
    f_set = None
    m5_arr = None
    m5_frz = None

    if src in ("hb_ind", "hb_set"):
        need_ind = src == "hb_ind"
        need_set = (src == "hb_set") or (cfg["turn_mode"] == "ind_minus_set")
        f_ind, f_set = _ingest_hb_funding(
            ctx,
            cfg["venues"],
            bar_close_ms,
            cid0,
            n_blk,
            blk_close_ms,
            blk_start_ms,
            blk_has_close,
            raw_start_ms,
            shift_ms,
            need_ind,
            need_set,
            set_final_1h_only=(src == "hb_set"),
        )
    elif src == "native_funding":
        f_ind = _ingest_native_funding(
            ctx, close_df, close_bar_pos, n_blk, blk_close_ms, blk_has_close, raw_start_ms
        )
        f_set = f_ind
    elif src == "m5_global_ls":
        m5_arr, m5_frz = _ingest_m5_global_ls(
            ctx, close_df, bar_close_ms, n_blk, blk_close_ms, blk_has_close, raw_start_ms
        )

    max_hold_ms = (5 + cfg["delay_b"]) * BLOCK_MS
    weights = np.zeros((n_bars, 2), dtype=np.float64)

    for si in range(2):
        c_vals, t0, nh, h_idx, px_h, sigma_eff_h = px_grids[si]
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None

        for i in range(n_bars):
            ts_now = int(bar_close_ms[i])
            c_now = c_vals[i]
            hi = int(h_idx[i])
            sig_eff = float(sigma_eff_h[hi]) if (0 <= hi < nh) else np.nan

            if not (np.isfinite(c_now) and c_now > 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                weights[i, si] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0:
                if last_valid_dec_ts is None or (ts_now - last_valid_dec_ts) > max_hold_ms:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    flushed_outage = True

            fresh_event = flushed_outage

            if is_blk_close_bar[i] and ts_now >= active_start_ms and not flushed_outage:
                bi = int(bar_cids[i] - cid0)
                eval_b = bi - cfg["delay_b"]
                if _price_flat_24h(px_h, hi):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    fresh_event = True
                else:
                    if src in ("hb_ind", "hb_set", "native_funding"):
                        sig_valid, flat_db, m_lvl, d_turn, z_disp = _eval_funding_block(
                            cfg,
                            f_ind[si],
                            f_set[si],
                            r8_all[si],
                            rv24_all[si],
                            rv_frz_all[si],
                            blk_close_ms,
                            mean_start_ms,
                            eval_b,
                        )
                    else:
                        sig_valid, flat_db, m_lvl, d_turn, z_disp = _eval_non_funding_block(
                            cfg,
                            r8_all[si],
                            rv24_all[si],
                            rv_frz_all[si],
                            m5_arr[si] if m5_arr is not None else np.empty(0),
                            m5_frz[si] if m5_frz is not None else np.empty(0, dtype=bool),
                            blk_close_ms,
                            mean_start_ms,
                            eval_b,
                        )

                    if sig_valid:
                        last_valid_dec_ts = ts_now
                        if flat_db or (not np.isfinite(m_lvl)) or (not np.isfinite(d_turn)) or (not np.isfinite(z_disp)):
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_event = True
                        elif src in ("kl_trend", "kl_rvol_ret", "m5_global_ls"):
                            z_m = m_lvl
                            long_t = z_m >= 1.00
                            short_t = z_m <= -1.00
                            if dir_state == 1:
                                if short_t:
                                    if np.isfinite(sig_eff):
                                        eff = max(sig_eff, VOL_FLR)
                                        dir_state = -1
                                        locked_w = min(SYM_CAP, VOL_TGT / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_event = True
                                elif z_m <= 0.25:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                            elif dir_state == -1:
                                if long_t:
                                    if np.isfinite(sig_eff):
                                        eff = max(sig_eff, VOL_FLR)
                                        dir_state = 1
                                        locked_w = min(SYM_CAP, VOL_TGT / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_event = True
                                elif z_m >= -0.25:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                            else:
                                if (long_t or short_t) and np.isfinite(sig_eff):
                                    eff = max(sig_eff, VOL_FLR)
                                    dir_state = 1 if long_t else -1
                                    locked_w = min(SYM_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    fresh_event = True
                        else:
                            if cfg["disp_op"] == "ge":
                                disp_ok = z_disp >= cfg["disp_thr"]
                            elif cfg["disp_op"] == "lt":
                                disp_ok = z_disp < cfg["disp_thr"]
                            else:
                                disp_ok = True

                            lvl_in = cfg["lvl_in"]
                            lvl_out = cfg["lvl_out"]
                            turn_in = cfg["turn_in"]
                            turn_stop = cfg["turn_stop"]

                            if cfg["quad_mode"] == "accel":
                                long_t = disp_ok and (m_lvl >= lvl_in) and (d_turn >= turn_in)
                                short_t = disp_ok and (m_lvl <= -lvl_in) and (d_turn <= -turn_in)
                                exit_l = (m_lvl <= lvl_out) or (cfg["use_inval_stop"] and d_turn <= -turn_stop)
                                exit_s = (m_lvl >= -lvl_out) or (cfg["use_inval_stop"] and d_turn >= turn_stop)
                            else:
                                if cfg["use_turn"]:
                                    short_t = disp_ok and (m_lvl >= lvl_in) and (d_turn <= -turn_in)
                                    long_t = disp_ok and (m_lvl <= -lvl_in) and (d_turn >= turn_in)
                                else:
                                    short_t = disp_ok and (m_lvl >= lvl_in)
                                    long_t = disp_ok and (m_lvl <= -lvl_in)
                                exit_s = (m_lvl <= lvl_out) or (cfg["use_inval_stop"] and d_turn >= turn_stop)
                                exit_l = (m_lvl >= -lvl_out) or (cfg["use_inval_stop"] and d_turn <= -turn_stop)

                            if dir_state == 1:
                                if short_t:
                                    if np.isfinite(sig_eff):
                                        eff = max(sig_eff, VOL_FLR)
                                        dir_state = -1
                                        locked_w = min(SYM_CAP, VOL_TGT / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_event = True
                                elif exit_l:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                            elif dir_state == -1:
                                if long_t:
                                    if np.isfinite(sig_eff):
                                        eff = max(sig_eff, VOL_FLR)
                                        dir_state = 1
                                        locked_w = min(SYM_CAP, VOL_TGT / eff)
                                        locked_sigma = eff
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_event = True
                                elif exit_s:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                            else:
                                if (long_t or short_t) and np.isfinite(sig_eff):
                                    eff = max(sig_eff, VOL_FLR)
                                    dir_state = 1 if long_t else -1
                                    locked_w = min(SYM_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    fresh_event = True

            if dir_state != 0:
                if last_valid_dec_ts is None or (ts_now - last_valid_dec_ts) >= max_hold_ms:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    fresh_event = True

            if dir_state != 0 and (not fresh_event) and np.isfinite(sig_eff) and np.isfinite(locked_sigma):
                eff_now = max(sig_eff, VOL_FLR)
                if eff_now >= 1.50 * locked_sigma:
                    w_raw = min(SYM_CAP, VOL_TGT / eff_now)
                    locked_w = min(locked_w, w_raw, locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            weights[i, si] = float(dir_state) * locked_w if dir_state != 0 else 0.0

    row_gross = np.abs(weights[:, 0]) + np.abs(weights[:, 1])
    over = row_gross > 1.0
    if np.any(over):
        weights[over] = weights[over] / row_gross[over, None]

    tf = cfg["post_transform"]
    if tf == "neg":
        weights = -weights
    elif tf == "long_only":
        weights = np.maximum(weights, 0.0)
    elif tf == "short_only":
        weights = np.minimum(weights, 0.0)

    out[SYMBOLS[0]] = weights[:, 0]
    out[SYMBOLS[1]] = weights[:, 1]
    return out
