import math

import numpy as np
import pandas as pd
from pandas.api.types import is_integer_dtype

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_bid_ask@binance_spot",
    "hb_bid_ask@binance_perp_stable",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 14_400_000
W90_BLKS = 540
MIN_W90 = 270
W180_BLKS = 1080
MIN_W180 = 540
RET_BLKS = 6
REARM_CD = 6
CHUNK_ROWS = 2_000_000

BASE_RAW_START_MS = 1_700_956_800_000
BASE_MEAN_START_MS = 1_701_734_400_000
BASE_ACTIVE_START_MS = 1_714_521_600_000

VOL_TGT = 0.06
VOL_FLR = 0.15
SYM_CAP = 0.175
TRIM_MULT = 1.50
FLOOR_D_BASE = 0.06


def _mk_prof(**kw):
    d = {
        "mode": "spot_led_liq",
        "sig_kind": "hollow",
        "bands": ("depth_1", "depth_10"),
        "h_h": 6,
        "n_exit": 30,
        "delay": 0,
        "shift_h": 2,
        "theta_h": 0.75,
        "theta_r": 0.75,
        "orth": "none",
        "post": "none",
    }
    d.update(kw)
    return d


PROFILES = {
    "p01": _mk_prof(),
    "p02": _mk_prof(n_exit=42),
    "p03": _mk_prof(n_exit=21),
    "p04": _mk_prof(delay=1),
    "p05": _mk_prof(delay=2),
    "p06": _mk_prof(mode="kl_ungated"),
    "p07": _mk_prof(mode="kl_rvol_hi"),
    "p08": _mk_prof(mode="kl_rvol_lo"),
    "p09": _mk_prof(mode="kl_donchian"),
    "p10": _mk_prof(mode="perp_hollow_comp"),
    "p11": _mk_prof(mode="non_p01_comp"),
    "p12": _mk_prof(mode="m5_taker"),
    "p13": _mk_prof(mode="m5_global"),
    "p14": _mk_prof(mode="spot_only"),
    "p15": _mk_prof(mode="perp_deep_only"),
    "p16": _mk_prof(mode="both_hollow"),
    "p17": _mk_prof(mode="strict_quad_q1"),
    "p18": _mk_prof(bands=("depth_1", "depth_5")),
    "p19": _mk_prof(bands=("depth_5", "depth_10")),
    "p20": _mk_prof(orth="rvol_absret"),
    "p21": _mk_prof(mode="unconstrained_zh"),
    "p22": _mk_prof(bands=("depth_2", "depth_20")),
    "p23": _mk_prof(h_h=18),
    "p24": _mk_prof(mode="pure_wall", sig_kind="neg_delta", bands=("depth_2",), theta_h=1.00),
    "p25": _mk_prof(mode="pure_wall", sig_kind="neg_ratio", bands=("depth_2",), theta_h=1.00),
    "p26": _mk_prof(mode="contra_with_stop"),
    "p27": _mk_prof(post="neg"),
    "p28": _mk_prof(shift_h=0),
    "p29": _mk_prof(post="long_only"),
    "p30": _mk_prof(post="short_only"),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError("Close index contains NaN/NaT timestamps")
    if isinstance(idx, pd.DatetimeIndex):
        u = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
        epoch = pd.Timestamp("1970-01-01", tz="UTC")
        return np.asarray((u - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)
    if is_integer_dtype(idx.dtype):
        return np.asarray(idx, dtype=np.int64)
    dt = pd.to_datetime(idx, utc=True, errors="raise")
    if dt.isna().any():
        raise ValueError("Parsed close index contains NaT timestamps")
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    return np.asarray((dt - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)


def _factorize_map(series, mapping):
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = np.asarray(series.cat.codes.to_numpy(), dtype=np.int64)
        uniques = series.cat.categories
    else:
        codes, uniques = pd.factorize(series, sort=False)
        codes = np.asarray(codes, dtype=np.int64)
    lut = np.full(len(uniques) + 1, -1, dtype=np.int16)
    for i, u in enumerate(uniques):
        if pd.notna(u):
            s = str(u).strip()
            if s in mapping:
                lut[i] = mapping[s]
    out = np.full(len(codes), -1, dtype=np.int16)
    ok = codes >= 0
    out[ok] = lut[codes[ok]]
    return out


def _dedup_3key_last(key_u, av, ts):
    n = len(key_u)
    if n == 0:
        return np.empty(0, dtype=np.int64)
    if n == 1:
        return np.array([0], dtype=np.int64)
    k_gt = key_u[1:] > key_u[:-1]
    k_eq = key_u[1:] == key_u[:-1]
    a_gt = av[1:] > av[:-1]
    a_eq = av[1:] == av[:-1]
    t_ge = ts[1:] >= ts[:-1]
    if bool(np.all(k_gt | (k_eq & (a_gt | (a_eq & t_ge))))):
        order = np.arange(n, dtype=np.int64)
    else:
        order = np.lexsort((ts, av, key_u)).astype(np.int64)
    ks = key_u[order]
    avs = av[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (ks[:-1] != ks[1:]) | (avs[:-1] != avs[1:])
    keep[-1] = True
    return order[keep]


def _ema_clip_free(x, h_half, block_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    max_lag = 3 * h_half
    lags = np.arange(max_lag + 1, dtype=np.float64)
    w = np.power(0.5, lags / float(h_half))
    w_tot = float(np.sum(w))
    fin = np.isfinite(x)
    xv = np.where(fin, x, 0.0)
    num = np.convolve(xv, w, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:n]
    ok = fin & (den >= 0.50 * w_tot) & (block_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(hd_mask, h_half, block_close_ms, mean_start_ms):
    n = len(hd_mask)
    if n == 0:
        return np.zeros(0, dtype=bool)
    max_lag = 3 * h_half
    lags = np.arange(max_lag + 1, dtype=np.float64)
    w = np.power(0.5, lags / float(h_half))
    w_tot = float(np.sum(w))
    den = np.convolve(hd_mask.astype(np.float64), w, mode="full")[:n]
    return hd_mask & (den >= 0.50 * w_tot) & (block_close_ms >= mean_start_ms)


def _roll_std(c_cnt, c_sum, c_sq, idx_h, n_h, win, min_v, ann):
    j0 = np.maximum(0, idx_h - win + 1)
    cnt = c_cnt[idx_h + 1] - c_cnt[j0]
    s1 = c_sum[idx_h + 1] - c_sum[j0]
    s2 = c_sq[idx_h + 1] - c_sq[j0]
    out = np.full(n_h, np.nan, dtype=np.float64)
    ok = cnt >= min_v
    cf = cnt[ok].astype(np.float64)
    var = np.maximum(0.0, (s2[ok] - (s1[ok] * s1[ok]) / cf) / (cf - 1.0))
    out[ok] = np.sqrt(var) * ann
    return out


def _compute_dense_1h_and_4h(close_df, bar_close_ms, shift_ms, raw_start_ms):
    h0 = int(bar_close_ms[0])
    h_end = int(bar_close_ms[-1])
    n_h = (h_end - h0) // BAR_MS + 1
    bar_hi = ((bar_close_ms - h0) // BAR_MS).astype(np.int64)

    cid_bars = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    c0 = int(cid_bars[0])
    c_end = int(cid_bars[-1])
    n_blk = c_end - c0 + 1
    bar_bi = (cid_bars - c0).astype(np.int64)
    block_close_ms = (np.arange(c0, c_end + 1, dtype=np.int64) * BLOCK_MS) + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    block_has_close = np.zeros(n_blk, dtype=bool)
    is_blk_close_bar = bar_close_ms == block_close_ms[bar_bi]
    block_has_close[bar_bi[is_blk_close_bar]] = True

    ann = math.sqrt(8760.0)
    dense_px = np.full((2, n_h), np.nan, dtype=np.float64)
    r1h = np.full((2, n_h), np.nan, dtype=np.float64)
    sig_eff = np.full((2, n_h), np.nan, dtype=np.float64)
    px_4h = np.full((2, n_blk), np.nan, dtype=np.float64)
    r_24h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blk), dtype=bool)
    idx_h = np.arange(n_h, dtype=np.int64)

    for s, sym in enumerate(SYMBOLS):
        px = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        px = np.where(np.isfinite(px) & (px > 0.0), px, np.nan)
        dense_px[s, bar_hi] = px
        if n_h > 1:
            prev = dense_px[s, :-1]
            curr = dense_px[s, 1:]
            ok_r = np.isfinite(prev) & np.isfinite(curr) & (prev > 0.0) & (curr > 0.0)
            lr = np.full(n_h - 1, np.nan, dtype=np.float64)
            lr[ok_r] = np.log(curr[ok_r] / prev[ok_r])
            lr[np.abs(lr) > 1.0] = np.nan
            r1h[s, 1:] = lr

        fin_r = np.isfinite(r1h[s])
        rv = np.where(fin_r, r1h[s], 0.0)
        c_cnt = np.concatenate(([0], np.cumsum(fin_r, dtype=np.int64)))
        c_sum = np.concatenate(([0.0], np.cumsum(rv)))
        c_sq = np.concatenate(([0.0], np.cumsum(rv * rv)))

        s2d = _roll_std(c_cnt, c_sum, c_sq, idx_h, n_h, 48, 24, ann)
        s20d = _roll_std(c_cnt, c_sum, c_sq, idx_h, n_h, 480, 240, ann)
        ok_se = np.isfinite(s2d) & np.isfinite(s20d)
        sig_eff[s, ok_se] = np.maximum(s2d[ok_se], s20d[ok_se])

        px_4h[s, bar_bi[is_blk_close_bar]] = px[is_blk_close_bar]
        for b in range(n_blk):
            if block_close_ms[b] >= raw_start_ms and b >= RET_BLKS:
                if np.isfinite(px_4h[s, b]) and np.isfinite(px_4h[s, b - RET_BLKS]):
                    ret = math.log(px_4h[s, b] / px_4h[s, b - RET_BLKS])
                    if abs(ret) <= 1.0:
                        r_24h[s, b] = ret
            if block_has_close[b]:
                hi_b = (int(block_close_ms[b]) - h0) // BAR_MS
                if 0 <= hi_b < n_h:
                    j0 = max(0, hi_b - 23)
                    sl = r1h[s, j0 : hi_b + 1]
                    fin = sl[np.isfinite(sl)]
                    if len(fin) >= 12:
                        msq = float(np.mean(fin * fin))
                        if msq <= 1e-24:
                            rv_frz[s, b] = True
                        else:
                            rv_24h[s, b] = 0.5 * math.log(msq)

    return {
        "h0": h0,
        "n_h": n_h,
        "bar_hi": bar_hi,
        "n_blk": n_blk,
        "bar_bi": bar_bi,
        "block_start_ms": block_start_ms,
        "block_close_ms": block_close_ms,
        "block_has_close": block_has_close,
        "is_blk_close_bar": is_blk_close_bar,
        "dense_px": dense_px,
        "sig_eff": sig_eff,
        "px_4h": px_4h,
        "r_24h": r_24h,
        "rv_24h": rv_24h,
        "rv_frz": rv_frz,
    }


def _ingest_hb_bid_ask_chunked(ctx, bar_close_ms, g, bands, raw_start_ms, sig_kind):
    n_blk = g["n_blk"]
    raw_4h = np.full((2, 2, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, 2, n_blk), dtype=bool)

    rows = ctx.hyblock("hb_bid_ask")
    if rows is None or len(rows) == 0:
        return raw_4h, blk_frz

    sym_map = {"BTCUSDT": 0, "ETHUSDT": 1}
    ex_map = {"binance_spot": 0, "binance_perp_stable": 1}
    var_map = {b_name: i for i, b_name in enumerate(bands)}
    n_var = len(var_map)
    corrupt = np.zeros((2, 2, n_var, n_blk), dtype=bool)
    buckets = [[[] for _ in range(2)] for _ in range(2)]

    n_rows = len(rows)
    n_bars = len(bar_close_ms)
    max_close_f = float(bar_close_ms[-1])
    bar_bi = g["bar_bi"]
    blk_has = g["block_has_close"]
    blk_st = g["block_start_ms"]
    blk_cl = g["block_close_ms"]

    for st in range(0, n_rows, CHUNK_ROWS):
        ch = rows.iloc[st : st + CHUNK_ROWS]
        sym_c = _factorize_map(ch["symbol"], sym_map)
        ex_c = _factorize_map(ch["exchange"], ex_map)
        var_c = _factorize_map(ch["variant"], var_map)
        m_key = (sym_c >= 0) & (ex_c >= 0) & (var_c >= 0)
        if not np.any(m_key):
            continue

        idx_k = np.flatnonzero(m_key)
        sub = ch.iloc[idx_k]
        sym_c = sym_c[idx_k]
        ex_c = ex_c[idx_k]
        var_c = var_c[idx_k]

        av_num = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype=np.float64)
        ts_num = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype=np.float64)
        ok_t = (
            np.isfinite(av_num)
            & np.isfinite(ts_num)
            & (av_num > 0.0)
            & (ts_num > 0.0)
            & (av_num <= max_close_f)
            & (av_num >= ts_num)
        )
        if not np.any(ok_t):
            continue

        idx_t = np.flatnonzero(ok_t)
        sym_c, ex_c, var_c = sym_c[idx_t], ex_c[idx_t], var_c[idx_t]
        av = av_num[idx_t].astype(np.int64)
        ts = ts_num[idx_t].astype(np.int64)

        pos = np.searchsorted(bar_close_ms, av, side="left")
        in_rng = pos < n_bars
        pos_c = np.where(in_rng, pos, 0)
        b_idx = bar_bi[pos_c]
        ok_blk = (
            in_rng
            & blk_has[b_idx]
            & (blk_cl[b_idx] >= raw_start_ms)
            & (av > blk_st[b_idx])
            & (av <= blk_cl[b_idx])
        )
        if not np.any(ok_blk):
            continue

        idx_b = np.flatnonzero(ok_blk)
        sym_c, ex_c, var_c = sym_c[idx_b], ex_c[idx_b], var_c[idx_b]
        av, ts, b_idx = av[idx_b], ts[idx_b], b_idx[idx_b]
        sub_b = sub.iloc[idx_t[idx_b]]

        bid_s = sub_b["bid"]
        ask_s = sub_b["ask"]
        bid_nn = bid_s.notna().to_numpy(dtype=bool)
        ask_nn = ask_s.notna().to_numpy(dtype=bool)
        bid_v = pd.to_numeric(bid_s, errors="coerce").to_numpy(dtype=np.float64)
        ask_v = pd.to_numeric(ask_s, errors="coerce").to_numpy(dtype=np.float64)

        bad_row = (bid_nn & (~np.isfinite(bid_v) | (bid_v < 0.0))) | (
            ask_nn & (~np.isfinite(ask_v) | (ask_v < 0.0))
        )
        if np.any(bad_row):
            corrupt[sym_c[bad_row], ex_c[bad_row], var_c[bad_row], b_idx[bad_row]] = True

        nb = bid_nn | ask_nn
        for s in (0, 1):
            for v in (0, 1):
                msv = (sym_c == s) & (ex_c == v)
                if np.any(msv):
                    buckets[s][v].append(
                        (
                            var_c[msv].astype(np.int8),
                            b_idx[msv].astype(np.int32),
                            av[msv],
                            ts[msv],
                            bid_v[msv],
                            ask_v[msv],
                            nb[msv],
                        )
                    )
        del ch, sub, sub_b, bid_s, ask_s

    del rows

    for s in (0, 1):
        for v in (0, 1):
            parts = buckets[s][v]
            buckets[s][v] = None
            if not parts:
                continue
            vc = np.concatenate([p[0] for p in parts])
            bi = np.concatenate([p[1] for p in parts])
            av = np.concatenate([p[2] for p in parts])
            ts = np.concatenate([p[3] for p in parts])
            bv = np.concatenate([p[4] for p in parts])
            av_ask = np.concatenate([p[5] for p in parts])
            nb = np.concatenate([p[6] for p in parts])
            del parts

            keep = _dedup_3key_last(vc.astype(np.int32), av, ts)
            vc, bi, av = vc[keep], bi[keep], av[keep]
            bv, av_ask, nb = bv[keep], av_ask[keep], nb[keep]
            del ts, keep

            vc, bi, av = vc[nb], bi[nb], av[nb]
            bv, av_ask = bv[nb], av_ask[nb]
            del nb
            if len(vc) == 0:
                continue

            if sig_kind == "hollow":
                mn = vc == 0
                mf = vc == 1
                bn_arr, avn_arr, bidn_arr, askn_arr = bi[mn], av[mn], bv[mn], av_ask[mn]
                bf_arr, avf_arr, bidf_arr, askf_arr = bi[mf], av[mf], bv[mf], av_ask[mf]
                u_blks = np.union1d(np.unique(bn_arr), np.unique(bf_arr))
                for b in u_blks:
                    b = int(b)
                    if corrupt[s, v, 0, b] or corrupt[s, v, 1, b]:
                        continue
                    ln0 = int(np.searchsorted(bn_arr, b, side="left"))
                    ln1 = int(np.searchsorted(bn_arr, b, side="right"))
                    lf0 = int(np.searchsorted(bf_arr, b, side="left"))
                    lf1 = int(np.searchsorted(bf_arr, b, side="right"))
                    avn, bn_sl, an_sl = avn_arr[ln0:ln1], bidn_arr[ln0:ln1], askn_arr[ln0:ln1]
                    avf, bf_sl, af_sl = avf_arr[lf0:lf1], bidf_arr[lf0:lf1], askf_arr[lf0:lf1]
                    n_union = len(np.union1d(avn, avf))
                    if n_union < 60:
                        continue
                    _, in_i, if_i = np.intersect1d(avn, avf, assume_unique=True, return_indices=True)
                    if len(in_i) < 60:
                        continue
                    bn, an = bn_sl[in_i], an_sl[in_i]
                    bf, af = bf_sl[if_i], af_sl[if_i]
                    vm = (
                        np.isfinite(bn)
                        & np.isfinite(an)
                        & np.isfinite(bf)
                        & np.isfinite(af)
                        & (bn > 0.0)
                        & (an > 0.0)
                        & (bf > 0.0)
                        & (af > 0.0)
                        & (bf >= 0.98 * bn)
                        & (af >= 0.98 * an)
                    )
                    n_val = int(np.sum(vm))
                    if n_val < 60 or (n_union - n_val) > 0.10 * n_union:
                        continue
                    l_near = bn[vm] + an[vm]
                    l_far = np.maximum(bf[vm] + af[vm], l_near)
                    h_min = np.log(l_far / l_near)
                    med_h = float(np.median(h_min))
                    if float(np.max(h_min) - np.min(h_min)) <= 1e-9 * max(med_h, 1.0):
                        blk_frz[s, v, b] = True
                    else:
                        raw_4h[s, v, b] = float(np.mean(h_min))
            else:
                for b in np.unique(bi):
                    b = int(b)
                    if corrupt[s, v, 0, b]:
                        continue
                    l0 = int(np.searchsorted(bi, b, side="left"))
                    l1 = int(np.searchsorted(bi, b, side="right"))
                    b_sl, a_sl = bv[l0:l1], av_ask[l0:l1]
                    n_tot = len(b_sl)
                    if n_tot < 60:
                        continue
                    vm = np.isfinite(b_sl) & np.isfinite(a_sl) & (b_sl > 0.0) & (a_sl > 0.0)
                    n_val = int(np.sum(vm))
                    if n_val < 60 or (n_tot - n_val) > 0.10 * n_tot:
                        continue
                    if sig_kind == "neg_delta":
                        vals = -(b_sl[vm] - a_sl[vm])
                        ma = float(np.median(np.abs(vals)))
                        if ma <= 1e-30 or float(np.max(vals) - np.min(vals)) <= 1e-12 * ma:
                            blk_frz[s, v, b] = True
                        else:
                            raw_4h[s, v, b] = float(np.median(vals))
                    else:
                        vals = -(b_sl[vm] - a_sl[vm]) / (b_sl[vm] + a_sl[vm])
                        if float(np.max(vals) - np.min(vals)) <= 1e-9:
                            blk_frz[s, v, b] = True
                        else:
                            raw_4h[s, v, b] = float(np.median(vals))

    return raw_4h, blk_frz


def _ingest_metrics_5m(ctx, close_df, bar_close_ms, g, col_name, raw_start_ms):
    n_blk = g["n_blk"]
    out = np.full((2, 1, n_blk), np.nan, dtype=np.float64)
    frz = np.zeros((2, 1, n_blk), dtype=bool)
    df = ctx.metric(col_name)
    if df is None or len(df) == 0:
        return out, frz
    df_al = df.reindex(close_df.index)
    for s, sym in enumerate(SYMBOLS):
        if sym not in df_al.columns:
            continue
        ser = df_al[sym]
        nn = ser.notna().to_numpy(dtype=bool)
        val = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64)
        bad_hard = nn & (~np.isfinite(val) | (val < 0.0) | (val > 1000.0))
        val_pos = np.where(nn & np.isfinite(val) & (val > 0.0) & (val <= 1000.0), val, np.nan)
        for b in range(n_blk):
            if not g["block_has_close"][b] or g["block_close_ms"][b] < raw_start_ms:
                continue
            l0 = int(np.searchsorted(bar_close_ms, g["block_start_ms"][b], side="right"))
            l1 = int(np.searchsorted(bar_close_ms, g["block_close_ms"][b], side="right"))
            if l1 <= l0 or np.any(bad_hard[l0:l1]):
                continue
            n_nn = int(np.sum(nn[l0:l1]))
            sl = val_pos[l0:l1]
            fin = sl[np.isfinite(sl)]
            if len(fin) < 2 or (n_nn - len(fin)) > 0.10 * max(n_nn, 1):
                continue
            t0 = int(g["block_close_ms"][b]) - 32 * BAR_MS
            s0 = int(np.searchsorted(bar_close_ms, t0, side="right"))
            win32 = val_pos[s0:l1]
            wfin = win32[np.isfinite(win32)]
            if len(wfin) >= 8 and len(np.unique(np.round(wfin, 9))) < 3:
                frz[s, 0, b] = True
                continue
            if col_name == "global_account_ls_ratio":
                out[s, 0, b] = float(np.mean(-100.0 * fin / (1.0 + fin)))
            else:
                out[s, 0, b] = float(np.mean(np.log(fin)))
    return out, frz


def _mad_tanh_vec(x_cm):
    med = float(np.median(x_cm))
    mad = float(np.median(np.abs(x_cm - med)))
    sd = float(np.std(x_cm, ddof=1)) if len(x_cm) >= 2 else 0.0
    if sd <= 1e-12:
        return None
    sc = max(1.4826 * mad, 0.5 * sd)
    return np.tanh((x_cm - med) / (2.0 * sc))


def _eval_gate_axis(raw_s, frz_s, eval_b, cfg, block_close_ms, mean_start_ms, rv_s, rvf_s, r24_s):
    mode = cfg["mode"]
    h_h = cfg["h_h"]
    floor_d = FLOOR_D_BASE / math.sqrt(float(h_h) / 6.0)

    if mode in ("kl_ungated", "kl_donchian"):
        return True, False, np.nan, np.nan, np.nan

    if mode in ("kl_rvol_hi", "kl_rvol_lo"):
        w0_180 = eval_b - W180_BLKS + 1
        if eval_b < 0 or w0_180 < 0:
            return False, False, np.nan, np.nan, np.nan
        rv_w = rv_s[w0_180 : eval_b + 1]
        rvf_w = rvf_s[w0_180 : eval_b + 1]
        hd = np.isfinite(rv_w) | rvf_w
        if (not hd[-1]) or int(np.sum(hd)) < MIN_W180:
            return False, False, np.nan, np.nan, np.nan
        if rvf_w[-1] or (not np.isfinite(rv_w[-1])):
            return True, True, np.nan, np.nan, np.nan
        fin = np.isfinite(rv_w)
        if int(np.sum(fin)) < MIN_W180:
            return True, True, np.nan, np.nan, np.nan
        rv_f = rv_w[fin]
        tr6 = rv_w[-6:][np.isfinite(rv_w[-6:])]
        sd_rv = float(np.std(rv_f, ddof=1))
        if sd_rv <= 1e-9 or (len(tr6) >= 4 and float(np.max(tr6) - np.min(tr6)) <= 1e-9):
            return True, True, np.nan, np.nan, np.nan
        phi_rv = _mad_tanh_vec(rv_f)
        if phi_rv is None or float(np.std(phi_rv, ddof=1)) <= 1e-9:
            return True, True, np.nan, np.nan, np.nan
        rms_rv = math.sqrt(float(np.mean(phi_rv * phi_rv)))
        return True, False, float(phi_rv[-1] / max(rms_rv, FLOOR_D_BASE)), np.nan, np.nan

    w0 = eval_b - W90_BLKS + 1
    we0 = w0 - 3 * h_h
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan, np.nan, np.nan

    if mode in ("m5_taker", "m5_global"):
        need_v = (0,)
    elif mode == "spot_only":
        need_v = (0,)
    elif mode == "perp_deep_only":
        need_v = (1,)
    else:
        need_v = (0, 1)

    sl_bc = block_close_ms[we0 : eval_b + 1]
    cm_hr = np.ones(W90_BLKS, dtype=bool)
    cm_hm = np.ones(W90_BLKS, dtype=bool)
    for v in need_v:
        hd_e = np.isfinite(raw_s[v, we0 : eval_b + 1]) | frz_s[v, we0 : eval_b + 1]
        cm_hr &= hd_e[3 * h_h :]
        cm_hm &= _ema_reach(hd_e, h_h, sl_bc, mean_start_ms)[3 * h_h :]

    need_orth = cfg["orth"] == "rvol_absret"
    if need_orth:
        hd_rv = np.isfinite(rv_s[w0 : eval_b + 1]) | rvf_s[w0 : eval_b + 1]
        hd_r24 = np.isfinite(r24_s[w0 : eval_b + 1])
        cm_hm &= hd_rv & hd_r24

    if (not cm_hr[-1]) or (not cm_hm[-1]) or int(np.sum(cm_hr)) < MIN_W90 or int(np.sum(cm_hm)) < MIN_W90:
        return False, False, np.nan, np.nan, np.nan

    for v in need_v:
        if frz_s[v, eval_b] or (not np.isfinite(raw_s[v, eval_b])):
            return True, True, np.nan, np.nan, np.nan
    if need_orth and (rvf_s[eval_b] or (not np.isfinite(rv_s[eval_b])) or (not np.isfinite(r24_s[eval_b]))):
        return True, True, np.nan, np.nan, np.nan

    cm_r = np.ones(W90_BLKS, dtype=bool)
    for v in need_v:
        cm_r &= np.isfinite(raw_s[v, w0 : eval_b + 1])
    if (not cm_r[-1]) or int(np.sum(cm_r)) < MIN_W90:
        return True, True, np.nan, np.nan, np.nan

    m_dict = {}
    for v in need_v:
        x_ext = raw_s[v, we0 : eval_b + 1]
        x_w = x_ext[3 * h_h :]
        x_cm = x_w[cm_r]
        ma = float(np.median(np.abs(x_cm)))
        sd = float(np.std(x_cm, ddof=1))
        tr6 = x_w[-6:][np.isfinite(x_w[-6:])]
        if ma <= 1e-30 or sd <= 1e-12 * ma or (len(tr6) >= 4 and float(np.max(tr6) - np.min(tr6)) <= 1e-12 * ma):
            return True, True, np.nan, np.nan, np.nan
        med_v = float(np.median(x_cm))
        mad_v = float(np.median(np.abs(x_cm - med_v)))
        sc_v = max(1.4826 * mad_v, 0.5 * sd)
        phi_ext = np.tanh((x_ext - med_v) / (2.0 * sc_v))
        m_dict[v] = _ema_clip_free(phi_ext, h_h, sl_bc, mean_start_ms)[3 * h_h :]

    cm_m = np.ones(W90_BLKS, dtype=bool)
    for v in need_v:
        cm_m &= np.isfinite(m_dict[v])
    if need_orth:
        cm_m &= np.isfinite(rv_s[w0 : eval_b + 1]) & np.isfinite(r24_s[w0 : eval_b + 1])
    if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_W90:
        return True, True, np.nan, np.nan, np.nan

    m_spot_cur = float(m_dict[0][-1]) if 0 in m_dict else np.nan
    m_perp_cur = float(m_dict[1][-1]) if 1 in m_dict else np.nan

    if mode in ("m5_taker", "m5_global", "spot_only"):
        d_cm = m_dict[0][cm_m]
    elif mode == "perp_deep_only":
        d_cm = -m_dict[1][cm_m]
    elif mode in ("both_hollow", "pure_wall"):
        d_cm = 0.5 * (m_dict[0][cm_m] + m_dict[1][cm_m])
    else:
        d_cm = m_dict[0][cm_m] - m_dict[1][cm_m]

    if need_orth:
        u1 = _mad_tanh_vec(rv_s[w0 : eval_b + 1][cm_m])
        u2 = _mad_tanh_vec(np.abs(r24_s[w0 : eval_b + 1][cm_m]))
        if u1 is None:
            return True, True, np.nan, np.nan, np.nan
        x1 = u1 - float(np.mean(u1))
        v11 = float(np.dot(x1, x1))
        if v11 <= 1e-12:
            return True, True, np.nan, np.nan, np.nan
        c1 = float(np.dot(d_cm, x1))
        if u2 is not None:
            x2 = u2 - float(np.mean(u2))
            v22 = float(np.dot(x2, x2))
            v12 = float(np.dot(x1, x2))
            det = v11 * v22 - v12 * v12
            if det > 1e-12 * max(v11 * v22, 1.0):
                c2 = float(np.dot(d_cm, x2))
                b1 = (v22 * c1 - v12 * c2) / det
                b2 = (v11 * c2 - v12 * c1) / det
                d_cm = d_cm - b1 * x1 - b2 * x2
            else:
                d_cm = d_cm - (c1 / v11) * x1
        else:
            d_cm = d_cm - (c1 / v11) * x1

    if float(np.std(d_cm, ddof=1)) <= 1e-9:
        return True, True, np.nan, np.nan, np.nan
    rms_d = math.sqrt(float(np.mean(d_cm * d_cm)))
    z_h = float(d_cm[-1] / max(rms_d, floor_d))
    return True, False, z_h, m_spot_cur, m_perp_cur


def _eval_triggers_and_hot(mode, cfg, z_r, z_h, m_spot, m_perp, px_eval, hi_ent, lo_ent):
    th_h = cfg["theta_h"]
    th_r = cfg["theta_r"]
    if mode == "kl_donchian":
        return bool(px_eval > hi_ent), bool(px_eval < lo_ent), False, False
    if mode == "kl_ungated":
        return bool(z_r >= th_r), bool(z_r <= -th_r), bool(z_r > 0.25), bool(z_r < -0.25)
    if mode == "pure_wall":
        return bool(z_h >= th_h), bool(z_h <= -th_h), bool(z_h > 0.25), bool(z_h < -0.25)
    if mode in ("m5_taker", "m5_global"):
        lt = (z_r >= th_r) and (z_h >= th_h)
        st = (z_r <= -th_r) and (z_h <= -th_h)
        return bool(lt), bool(st), bool((z_r > 0.25) and (z_h > 0.25)), bool((z_r < -0.25) and (z_h < -0.25))
    if mode == "spot_led_liq":
        g_ok = (z_h >= th_h) and (m_spot > 0.0) and (m_perp <= 0.50)
        g_hot = (z_h > 0.25) and (m_spot > 0.0) and (m_perp <= 0.50)
        return (
            bool(g_ok and (z_r >= th_r)),
            bool(g_ok and (z_r <= -th_r)),
            bool(g_hot and (z_r > 0.25)),
            bool(g_hot and (z_r < -0.25)),
        )
    if mode == "strict_quad_q1":
        g_ok = (z_h >= th_h) and (m_spot > 0.0) and (m_perp <= 0.0)
        g_hot = (z_h > 0.25) and (m_spot > 0.0) and (m_perp <= 0.0)
        return (
            bool(g_ok and (z_r >= th_r)),
            bool(g_ok and (z_r <= -th_r)),
            bool(g_hot and (z_r > 0.25)),
            bool(g_hot and (z_r < -0.25)),
        )
    if mode == "contra_with_stop":
        g_ok = (z_h >= th_h) and (m_spot > 0.0) and (m_perp <= 0.50)
        g_hot = (z_h > 0.25) and (m_spot > 0.0) and (m_perp <= 0.50)
        return (
            bool(g_ok and (z_r <= -th_r)),
            bool(g_ok and (z_r >= th_r)),
            bool(g_hot and (z_r < -0.25)),
            bool(g_hot and (z_r > 0.25)),
        )
    if mode == "non_p01_comp":
        p01_ok = (z_h >= th_h) and (m_spot > 0.0) and (m_perp <= 0.50)
        g_ok = not p01_ok
        return (
            bool(g_ok and (z_r >= th_r)),
            bool(g_ok and (z_r <= -th_r)),
            bool(g_ok and (z_r > 0.25)),
            bool(g_ok and (z_r < -0.25)),
        )
    if mode in ("perp_hollow_comp", "kl_rvol_lo"):
        g_ok = z_h <= -th_h
        g_hot = z_h < -0.25
        return (
            bool(g_ok and (z_r >= th_r)),
            bool(g_ok and (z_r <= -th_r)),
            bool(g_hot and (z_r > 0.25)),
            bool(g_hot and (z_r < -0.25)),
        )
    g_ok = z_h >= th_h
    g_hot = z_h > 0.25
    return (
        bool(g_ok and (z_r >= th_r)),
        bool(g_ok and (z_r <= -th_r)),
        bool(g_hot and (z_r > 0.25)),
        bool(g_hot and (z_r < -0.25)),
    )


def target_weights(ctx, params=None):
    if params is None:
        prof_id = "p01"
    else:
        raw_p = params.get("profile", "p01")
        prof_id = "p01" if raw_p is None else str(raw_p)
    if prof_id not in PROFILES:
        raise ValueError(f"Unknown profile: {prof_id}")
    cfg = PROFILES[prof_id]

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(0.0, index=pd.Index([], dtype=np.int64), columns=SYMBOLS, dtype=np.float64)
    for sym in SYMBOLS:
        if sym not in close_df.columns:
            return pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    n_exit = int(cfg["n_exit"])
    delay_b = int(cfg["delay"])
    mode = cfg["mode"]
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    max_hold_ms = (10 + delay_b) * BLOCK_MS

    g = _compute_dense_1h_and_4h(close_df, bar_close_ms, shift_ms, raw_start_ms)

    need_hb = mode not in ("kl_ungated", "kl_rvol_hi", "kl_rvol_lo", "kl_donchian", "m5_taker", "m5_global")
    if need_hb:
        raw_gate, frz_gate = _ingest_hb_bid_ask_chunked(
            ctx, bar_close_ms, g, cfg["bands"], raw_start_ms, cfg["sig_kind"]
        )
    elif mode in ("m5_taker", "m5_global"):
        col = "taker_buy_sell_ratio" if mode == "m5_taker" else "global_account_ls_ratio"
        raw_gate, frz_gate = _ingest_metrics_5m(ctx, close_df, bar_close_ms, g, col, raw_start_ms)
    else:
        raw_gate = None
        frz_gate = None

    weights = np.zeros((n_bars, 2), dtype=np.float64)
    min_exit_v = int(math.ceil(0.75 * n_exit))
    min_ent_v = int(math.ceil(0.75 * 60))
    bar_hi_arr = g["bar_hi"]
    bar_bi_arr = g["bar_bi"]
    is_bc_arr = g["is_blk_close_bar"]
    dense_px = g["dense_px"]
    px_4h_all = g["px_4h"]
    r24_all = g["r_24h"]
    sig_all = g["sig_eff"]

    for s, sym in enumerate(SYMBOLS):
        px_bar = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        px4 = px_4h_all[s]
        r24 = r24_all[s]
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        rearm_long = True
        rearm_short = True
        stop_long_b = -1
        stop_short_b = -1

        for i in range(n_bars):
            ts_now = int(bar_close_ms[i])
            hi = int(bar_hi_arr[i])
            b = int(bar_bi_arr[i])
            px_now = float(px_bar[i])

            if (not np.isfinite(px_now)) or px_now <= 0.0:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_b = -1
                stop_short_b = -1
                weights[i, s] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0 and (last_valid_dec_ts is None or (ts_now - last_valid_dec_ts) > max_hold_ms):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_b = -1
                stop_short_b = -1
                flushed_outage = True

            fresh_action = flushed_outage
            se_now = float(sig_all[s, hi])
            se_ok = bool(np.isfinite(se_now) and se_now > 0.0)

            if bool(is_bc_arr[i]) and ts_now >= active_start_ms and (not flushed_outage):
                j0_p = max(0, hi - 23)
                sl_p = dense_px[s, j0_p : hi + 1]
                fin_p = sl_p[np.isfinite(sl_p) & (sl_p > 0.0)]
                if hi >= 23 and len(fin_p) < 2:
                    price_flat = True
                elif len(fin_p) >= 2:
                    med_p = float(np.median(fin_p))
                    price_flat = (med_p <= 1e-30) or (float(np.max(fin_p) - np.min(fin_p)) <= 1e-12 * med_p)
                else:
                    price_flat = False

                eval_b = b - delay_b
                w0 = eval_b - W90_BLKS + 1
                px_eval = float(px4[eval_b]) if eval_b >= 0 else np.nan
                px_ok = bool(np.isfinite(px_eval) and px_eval > 0.0)

                exit_ch_ok = False
                lo_exit = np.nan
                hi_exit = np.nan
                ch_flat = False
                if eval_b >= n_exit:
                    sl_c = px4[eval_b - n_exit : eval_b]
                    fc = sl_c[np.isfinite(sl_c) & (sl_c > 0.0)]
                    if len(fc) >= min_exit_v:
                        exit_ch_ok = True
                        lo_exit = float(np.min(fc))
                        hi_exit = float(np.max(fc))
                        med_c = float(np.median(fc))
                        ch_flat = (med_c <= 1e-30) or ((hi_exit - lo_exit) <= 1e-12 * med_c)

                ent_ch_ok = False
                ent_ch_flat = False
                lo_ent = np.nan
                hi_ent = np.nan
                if mode == "kl_donchian" and eval_b >= 60:
                    sl_e = px4[eval_b - 60 : eval_b]
                    fe = sl_e[np.isfinite(sl_e) & (sl_e > 0.0)]
                    if len(fe) >= min_ent_v:
                        ent_ch_ok = True
                        lo_ent = float(np.min(fe))
                        hi_ent = float(np.max(fe))
                        med_e = float(np.median(fe))
                        ent_ch_flat = (med_e <= 1e-30) or ((hi_ent - lo_ent) <= 1e-12 * med_e)

                r_valid = False
                r_flat = False
                z_r = np.nan
                if mode in ("kl_donchian", "pure_wall"):
                    r_valid = True
                elif eval_b >= 0 and w0 >= 0 and np.isfinite(r24[eval_b]):
                    r_win = r24[w0 : eval_b + 1]
                    r_fin = r_win[np.isfinite(r_win)]
                    if len(r_fin) >= MIN_W90:
                        r_valid = True
                        tr_r = r24[max(0, eval_b - 5) : eval_b + 1]
                        tr_rf = tr_r[np.isfinite(tr_r)]
                        sd_r = float(np.std(r_fin, ddof=1))
                        ma_r = float(np.median(np.abs(r_fin)))
                        if ma_r <= 1e-30 or sd_r <= 1e-12 * ma_r or (
                            len(tr_rf) >= 4 and float(np.max(tr_rf) - np.min(tr_rf)) <= 1e-12 * ma_r
                        ):
                            r_flat = True
                        else:
                            sc_r = max(1.4826 * ma_r, 0.5 * sd_r)
                            z_r = float(r24[eval_b]) / sc_r

                gate_valid, gate_flat, z_h, m_spot_cur, m_perp_cur = _eval_gate_axis(
                    raw_gate[s] if raw_gate is not None else None,
                    frz_gate[s] if frz_gate is not None else None,
                    eval_b,
                    cfg,
                    g["block_close_ms"],
                    mean_start_ms,
                    g["rv_24h"][s],
                    g["rv_frz"][s],
                    r24,
                )
                if mode == "kl_donchian":
                    gate_valid = ent_ch_ok
                    gate_flat = ent_ch_flat

                dec_valid = bool(gate_valid and r_valid and px_ok and exit_ch_ok)

                if price_flat or ch_flat:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    rearm_long = True
                    rearm_short = True
                    stop_long_b = -1
                    stop_short_b = -1
                    fresh_action = True
                elif (gate_valid and gate_flat) or (r_valid and r_flat):
                    if dec_valid:
                        last_valid_dec_ts = ts_now
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    rearm_long = True
                    rearm_short = True
                    stop_long_b = -1
                    stop_short_b = -1
                    fresh_action = True
                else:
                    if dec_valid:
                        last_valid_dec_ts = ts_now

                    long_trig = False
                    short_trig = False
                    hot_l = False
                    hot_s = False
                    if dec_valid:
                        long_trig, short_trig, hot_l, hot_s = _eval_triggers_and_hot(
                            mode, cfg, z_r, z_h, m_spot_cur, m_perp_cur, px_eval, hi_ent, lo_ent
                        )

                    if dir_state == 0 and mode != "kl_donchian":
                        if not rearm_long:
                            if (dec_valid and (not hot_l)) or (stop_long_b >= 0 and (b - stop_long_b) >= REARM_CD):
                                rearm_long = True
                                stop_long_b = -1
                        if not rearm_short:
                            if (dec_valid and (not hot_s)) or (stop_short_b >= 0 and (b - stop_short_b) >= REARM_CD):
                                rearm_short = True
                                stop_short_b = -1

                    if dir_state == 1:
                        if mode == "kl_donchian" and dec_valid and short_trig:
                            if se_ok:
                                eff = max(se_now, VOL_FLR)
                                dir_state = -1
                                locked_w = min(SYM_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                            fresh_action = True
                        elif exit_ch_ok and px_ok and px_eval < lo_exit:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            if mode != "kl_donchian" and ((not dec_valid) or hot_l):
                                rearm_long = False
                                stop_long_b = b
                            fresh_action = True
                    elif dir_state == -1:
                        if mode == "kl_donchian" and dec_valid and long_trig:
                            if se_ok:
                                eff = max(se_now, VOL_FLR)
                                dir_state = 1
                                locked_w = min(SYM_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                            fresh_action = True
                        elif exit_ch_ok and px_ok and px_eval > hi_exit:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            if mode != "kl_donchian" and ((not dec_valid) or hot_s):
                                rearm_short = False
                                stop_short_b = b
                            fresh_action = True
                    else:
                        if dec_valid and se_ok:
                            can_l = long_trig and (px_eval >= lo_exit) and (True if mode == "kl_donchian" else rearm_long)
                            can_s = short_trig and (px_eval <= hi_exit) and (True if mode == "kl_donchian" else rearm_short)
                            if can_l and (not can_s):
                                eff = max(se_now, VOL_FLR)
                                dir_state = 1
                                locked_w = min(SYM_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                fresh_action = True
                            elif can_s and (not can_l):
                                eff = max(se_now, VOL_FLR)
                                dir_state = -1
                                locked_w = min(SYM_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                fresh_action = True

            if dir_state != 0 and (last_valid_dec_ts is None or (ts_now - last_valid_dec_ts) >= max_hold_ms):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_b = -1
                stop_short_b = -1
                fresh_action = True

            if dir_state != 0 and (not fresh_action) and se_ok and np.isfinite(locked_sigma):
                eff_now = max(se_now, VOL_FLR)
                if eff_now >= TRIM_MULT * locked_sigma:
                    locked_w = min(locked_w, min(SYM_CAP, VOL_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            weights[i, s] = float(dir_state) * locked_w

    gross = np.abs(weights[:, 0]) + np.abs(weights[:, 1])
    over = gross > 1.0
    if np.any(over):
        weights[over] = weights[over] / gross[over][:, None]

    if cfg["post"] == "neg":
        weights = -weights
    elif cfg["post"] == "long_only":
        weights = np.maximum(weights, 0.0)
    elif cfg["post"] == "short_only":
        weights = np.minimum(weights, 0.0)

    return pd.DataFrame(weights, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
