import math
from itertools import combinations

import numpy as np
import pandas as pd

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
LEVERAGE = 1.0
DATASETS = [
    "hb_top_trader_accounts@binance_perp_coin",
    "hb_top_trader_accounts@okx_perp_coin",
    "hb_top_trader_accounts@binance_perp_stable",
    "hb_global_accounts@binance_perp_coin",
    "hb_global_accounts@okx_perp_coin",
    "hb_global_accounts@binance_perp_stable",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLK_MS = 43_200_000
W_90 = 180
MIN_W90 = 90
W_180 = 360
MIN_W180 = 180
CHUNK_ROWS = 2_000_000

BASE_RAW_START_MS = 1703289600000
BASE_MEAN_START_MS = 1706400000000
BASE_RVOL_MEAN_MS = 1699660800000
BASE_ACTIVE_START_MS = 1716595200000

CORE3_A = ("binance_perp_coin", "okx_perp_coin", "binance_perp_stable")
COIN2 = ("binance_perp_coin", "okx_perp_coin")
BIN2 = ("binance_perp_coin", "binance_perp_stable")
COIN_VENUES = ("binance_perp_coin", "okx_perp_coin")


def _cfg(base, **kw):
    d = dict(base)
    d.update(kw)
    return d


def _profiles():
    base = dict(
        src="hb_gap", venues=CORE3_A, min_v=2, req_coin=True,
        hf=4, hs=16, z_in=0.75, coh_mode="ge", coh_thr=0.50,
        align_lvl=False, exit_mode="vel_zero", n_exit=10,
        delay_b=0, shift_h=6, sign=1.0, leg="both",
    )
    return {
        "p01": _cfg(base),
        "p02": _cfg(base, hf=6, hs=24),
        "p03": _cfg(base, hf=3, hs=12),
        "p04": _cfg(base, delay_b=1),
        "p05": _cfg(base, src="m5_gap", venues=("m5",), min_v=1, req_coin=False, coh_mode="none"),
        "p06": _cfg(base, src="m5_glob", venues=("m5",), min_v=1, req_coin=False, coh_mode="none"),
        "p07": _cfg(base, src="kl_macd", venues=("kl",), min_v=1, req_coin=False, coh_mode="none"),
        "p08": _cfg(base, src="kl_ret", venues=("kl",), min_v=1, req_coin=False, hf=8, hs=8, coh_mode="none"),
        "p09": _cfg(base, src="kl_rvol", venues=("kl",), min_v=1, req_coin=False, hf=6, hs=6, coh_mode="none"),
        "p10": _cfg(base, coh_mode="none"),
        "p11": _cfg(base, coh_mode="lt", coh_thr=0.50),
        "p12": _cfg(base, z_in=1.25, coh_mode="none"),
        "p13": _cfg(base, coh_mode="disp_med"),
        "p14": _cfg(base, coh_mode="ge", coh_thr=0.40),
        "p15": _cfg(base, src="hb_neg_glob"),
        "p16": _cfg(base, src="hb_pos_top"),
        "p17": _cfg(base, src="hb_disp_eq"),
        "p18": _cfg(base, src="hb_stock_lvl", hf=6, hs=6),
        "p19": _cfg(base, align_lvl=True),
        "p20": _cfg(base, src="hb_gap_orth"),
        "p21": _cfg(base, exit_mode="trail_flip", n_exit=10),
        "p22": _cfg(base, sign=-1.0),
        "p23": _cfg(base, venues=COIN2, min_v=2, req_coin=True),
        "p24": _cfg(base, venues=BIN2, min_v=2, req_coin=True),
        "p25": _cfg(base, venues=("binance_perp_coin",), min_v=1, req_coin=True, coh_mode="none"),
        "p26": _cfg(base, venues=("okx_perp_coin",), min_v=1, req_coin=True, coh_mode="none"),
        "p27": _cfg(base, venues=("binance_perp_stable",), min_v=1, req_coin=False, coh_mode="none"),
        "p28": _cfg(base, shift_h=0),
        "p29": _cfg(base, leg="long"),
        "p30": _cfg(base, leg="short"),
    }


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError("NaT/NA timestamp in ctx.close.index")
    if pd.api.types.is_integer_dtype(idx.dtype):
        return idx.to_numpy(dtype=np.int64)
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError("NaT after UTC conversion in ctx.close.index")
    epoch = pd.Timestamp("1970-01-01T00:00:00Z")
    return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)


def _code_source(col, allowed):
    if isinstance(col.dtype, pd.CategoricalDtype):
        codes = col.cat.codes.to_numpy(copy=False)
        lut = np.array([allowed.get(str(c).strip(), -1) for c in col.cat.categories], dtype=np.int16)
        return codes, lut, None, allowed
    return None, None, col, allowed


def _code_chunk(src, start, stop):
    codes, lut, col, allowed = src
    if codes is not None:
        c = codes[start:stop]
        out = np.full(len(c), -1, dtype=np.int16)
        ok = c >= 0
        if ok.any() and len(lut) > 0:
            out[ok] = lut[c[ok]]
        return out
    fc, uniq = pd.factorize(col.iloc[start:stop], sort=False)
    out = np.full(len(fc), -1, dtype=np.int16)
    if len(fc) == 0 or len(uniq) == 0:
        return out
    lut2 = np.array([allowed.get(str(u).strip(), -1) for u in uniq], dtype=np.int16)
    ok = fc >= 0
    if ok.any():
        out[ok] = lut2[fc[ok]]
    return out


def _int_source(col):
    if isinstance(col.dtype, np.dtype) and col.dtype.kind in "iu":
        return col.to_numpy(copy=False), None
    return None, col


def _int_chunk(src, start, stop):
    arr, col = src
    if arr is not None:
        v = arr[start:stop].astype(np.int64, copy=False)
        return v, np.ones(len(v), dtype=bool)
    s = col.iloc[start:stop]
    nn = s.notna().to_numpy(dtype=bool)
    f = pd.to_numeric(s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    ok = nn & np.isfinite(f)
    return np.where(ok, f, 0.0).astype(np.int64), ok


def _num_source(col):
    if isinstance(col.dtype, np.dtype) and col.dtype.kind == "f":
        return col.to_numpy(copy=False), None
    if pd.api.types.is_numeric_dtype(col.dtype) and not pd.api.types.is_bool_dtype(col.dtype):
        return col.to_numpy(dtype=np.float64, na_value=np.nan), None
    return None, col


def _num_chunk(src, start, stop, idx):
    arr, col = src
    if arr is not None:
        v = np.asarray(arr[start:stop][idx], dtype=np.float64)
        nn = ~np.isnan(v)
        return v, nn & (~np.isfinite(v)), nn
    s = col.iloc[start:stop].iloc[idx]
    nn = s.notna().to_numpy(dtype=bool)
    v = pd.to_numeric(s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    return v, nn & (~np.isfinite(v)), nn


def _parse_num(series):
    nn = series.notna().to_numpy(dtype=bool)
    val = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    return val, nn & (~np.isfinite(val)), nn


def _dedup_last_3key(k, av, ts):
    n = len(k)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    dk = k[1:] - k[:-1]
    da = av[1:] - av[:-1]
    dt = ts[1:] - ts[:-1]
    ordered = bool(np.all((dk > 0) | ((dk == 0) & ((da > 0) | ((da == 0) & (dt >= 0))))))
    order = np.arange(n, dtype=np.int64) if ordered else np.lexsort((ts, av, k))
    ks, avs = k[order], av[order]
    keep = np.empty(n, dtype=bool)
    keep[-1] = True
    keep[:-1] = (ks[:-1] != ks[1:]) | (avs[:-1] != avs[1:])
    return order[keep]


def _dedup_5m_last(b, ts5, av, ts):
    n = len(b)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    order = np.lexsort((ts, av, ts5, b))
    bs, t5s = b[order], ts5[order]
    keep = np.empty(n, dtype=bool)
    keep[-1] = True
    keep[:-1] = (bs[:-1] != bs[1:]) | (t5s[:-1] != t5s[1:])
    return order[keep]


def _winsor_mad_scale(x, floor_val, zero_anchor=True):
    x = x[np.isfinite(x)]
    if len(x) < 2:
        return floor_val
    ref = 0.0 if zero_anchor else float(np.median(x))
    mad = 1.4826 * float(np.median(np.abs(x - ref)))
    q05, q95 = np.quantile(x, [0.05, 0.95])
    xw = np.clip(x, q05, q95)
    sd_w = float(np.std(xw, ddof=1)) if len(xw) >= 2 else 0.0
    return max(mad, 0.5 * sd_w, floor_val)


def _ema_clip_free(x, h_half, klen, valid_mask, blk_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    w = 2.0 ** (-np.arange(klen, dtype=np.float64) / float(h_half))
    w_tot = float(w.sum())
    fin = valid_mask & np.isfinite(x)
    xv = np.where(fin, x, 0.0)
    num = np.convolve(xv, w, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), w, mode="full")[:n]
    ok = fin & (den >= 0.50 * w_tot) & (blk_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(mask_bool, h_half, klen, blk_close_ms, mean_start_ms):
    w = 2.0 ** (-np.arange(klen, dtype=np.float64) / float(h_half))
    w_tot = float(w.sum())
    den = np.convolve(mask_bool.astype(np.float64), w, mode="full")[:len(mask_bool)]
    return mask_bool & (den >= 0.50 * w_tot) & (blk_close_ms >= mean_start_ms)


def _quarantine_bounded_freeze(vals, intra_flat):
    n = len(vals)
    frz = np.zeros(n, dtype=bool)
    out = vals.copy()
    for b in range(n):
        if not np.isfinite(vals[b]):
            continue
        i0 = max(0, b - 3)
        sl_v = vals[i0:b + 1]
        sl_f = intra_flat[i0:b + 1]
        fin_idx = np.flatnonzero(np.isfinite(sl_v))
        is_frz = False
        if len(fin_idx) >= 2 and sl_f[fin_idx[-1]] and sl_f[fin_idx[-2]]:
            is_frz = True
        elif len(fin_idx) >= 3:
            fv3 = sl_v[fin_idx[-3:]]
            if float(np.max(fv3) - np.min(fv3)) <= 1e-12:
                is_frz = True
        if is_frz:
            frz[b] = True
            out[b] = np.nan
    return out, frz


def _ingest_hb_acct_table(ctx, table_name, venues, bar_close_ms, blk_cid0, n_blk,
                          blk_start_ms, blk_close_ms, blk_has_close, shift_ms, raw_start_ms):
    n_sym = len(SYMBOLS)
    n_ven = len(venues)
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ven_map = {v: i for i, v in enumerate(venues)}
    var_map = {"native": 1}
    hr_med = np.full((n_sym, n_ven, n_blk, 12), np.nan, dtype=np.float64)
    blk_mean = np.full((n_sym, n_ven, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((n_sym, n_ven, n_blk), dtype=bool)
    corrupt_blk = np.zeros((n_sym, n_ven, n_blk), dtype=bool)
    buckets = {}
    for s_k in range(n_sym):
        for v_k in range(n_ven):
            buckets[(s_k, v_k)] = []
    max_close_ms = int(bar_close_ms[-1])
    n_bc = len(bar_close_ms)

    raw_df = ctx.hyblock(table_name)
    n_rows = 0 if raw_df is None else len(raw_df)
    if n_rows > 0:
        src_s = _code_source(raw_df["symbol"], sym_map)
        src_e = _code_source(raw_df["exchange"], ven_map)
        src_r = _code_source(raw_df["variant"], var_map)
        src_av = _int_source(raw_df["available_ts"])
        src_ts = _int_source(raw_df["ts"])
        src_lp = _num_source(raw_df["long_pct"])
        src_sp = _num_source(raw_df["short_pct"])
        src_lr = _num_source(raw_df["ls_ratio"])
        for start in range(0, n_rows, CHUNK_ROWS):
            stop = min(start + CHUNK_ROWS, n_rows)
            sc = _code_chunk(src_s, start, stop)
            vc = _code_chunk(src_e, start, stop)
            rc = _code_chunk(src_r, start, stop)
            m = (sc >= 0) & (vc >= 0) & (rc == 1)
            if not m.any():
                continue
            idx = np.flatnonzero(m)
            av_all, av_ok_all = _int_chunk(src_av, start, stop)
            ts_all, ts_ok_all = _int_chunk(src_ts, start, stop)
            keep = av_ok_all[idx] & ts_ok_all[idx]
            if not keep.any():
                continue
            idx = idx[keep]
            av_i = av_all[idx]
            ts_i = ts_all[idx]
            keep = (av_i > 0) & (av_i <= max_close_ms) & (av_i >= ts_i)
            if not keep.any():
                continue
            idx = idx[keep]
            av_i = av_i[keep]
            ts_i = ts_i[keep]
            pos = np.searchsorted(bar_close_ms, av_i, side="left")
            keep = pos < n_bc
            if not keep.any():
                continue
            idx = idx[keep]
            av_i = av_i[keep]
            ts_i = ts_i[keep]
            pos = pos[keep]
            b_av = ((av_i - shift_ms - 1) // BLK_MS + 1) - blk_cid0
            b_bar = ((bar_close_ms[pos] - shift_ms - 1) // BLK_MS + 1) - blk_cid0
            keep = (b_av == b_bar) & (b_av >= 0) & (b_av < n_blk)
            if not keep.any():
                continue
            idx = idx[keep]
            av_i = av_i[keep]
            ts_i = ts_i[keep]
            pos = pos[keep]
            b_i = b_av[keep].astype(np.int64)
            h_l = (bar_close_ms[pos] - blk_start_ms[b_i]) // BAR_MS - 1
            keep = blk_has_close[b_i] & (blk_close_ms[b_i] >= raw_start_ms) & (h_l >= 0) & (h_l < 12)
            if not keep.any():
                continue
            idx = idx[keep]
            av_i = av_i[keep]
            ts_i = ts_i[keep]
            b_i = b_i[keep]
            h_i = h_l[keep].astype(np.int8)
            sc_f = sc[idx].astype(np.int64)
            vc_f = vc[idx].astype(np.int64)

            lp, lp_bad, lp_nn = _num_chunk(src_lp, start, stop, idx)
            sp, sp_bad, sp_nn = _num_chunk(src_sp, start, stop, idx)
            lr, lr_bad, lr_nn = _num_chunk(src_lr, start, stop, idx)
            with np.errstate(invalid="ignore"):
                bad_any = (
                    lp_bad | sp_bad | lr_bad
                    | (lp_nn & ((lp < 0.0) | (lp > 100.5)))
                    | (sp_nn & ((sp < 0.0) | (sp > 100.5)))
                    | (lr_nn & (lr < 0.0))
                )
            if bad_any.any():
                corrupt_blk[sc_f[bad_any], vc_f[bad_any], b_i[bad_any]] = True
            b_i32 = b_i.astype(np.int32)
            for s_k in range(n_sym):
                ms = sc_f == s_k
                if not ms.any():
                    continue
                for v_k in range(n_ven):
                    sv = ms & (vc_f == v_k)
                    if sv.any():
                        buckets[(s_k, v_k)].append((
                            b_i32[sv], av_i[sv], ts_i[sv], h_i[sv],
                            lp[sv], sp[sv], lr[sv], lp_nn[sv], sp_nn[sv], lr_nn[sv],
                        ))
    del raw_df

    for s_k in range(n_sym):
        for v_k, v_name in enumerate(venues):
            parts = buckets[(s_k, v_k)]
            if not parts:
                continue
            bi = np.concatenate([p[0] for p in parts]).astype(np.int64)
            av = np.concatenate([p[1] for p in parts])
            ts = np.concatenate([p[2] for p in parts])
            hi = np.concatenate([p[3] for p in parts])
            lp = np.concatenate([p[4] for p in parts])
            sp = np.concatenate([p[5] for p in parts])
            lr = np.concatenate([p[6] for p in parts])
            lpn = np.concatenate([p[7] for p in parts])
            spn = np.concatenate([p[8] for p in parts])
            lrn = np.concatenate([p[9] for p in parts])
            buckets[(s_k, v_k)] = None

            keep_av = _dedup_last_3key(bi, av, ts)
            bi, av, ts, hi = bi[keep_av], av[keep_av], ts[keep_av], hi[keep_av]
            lp, sp, lr = lp[keep_av], sp[keep_av], lr[keep_av]
            lpn, spn, lrn = lpn[keep_av], spn[keep_av], lrn[keep_av]

            nb = lpn | spn | lrn
            if not nb.any():
                continue
            bi, av, ts, hi = bi[nb], av[nb], ts[nb], hi[nb]
            lp, sp, lr = lp[nb], sp[nb], lr[nb]
            lpn, spn, lrn = lpn[nb], spn[nb], lrn[nb]

            p_eff = np.full(len(bi), np.nan, dtype=np.float64)
            with np.errstate(invalid="ignore"):
                both_p = lpn & spn & np.isfinite(lp) & np.isfinite(sp) & (lp >= 0.0) & (sp >= 0.0)
                ps = lp + sp
                ok_100 = both_p & (ps >= 98.5) & (ps <= 101.5)
                ok_1 = both_p & (~ok_100) & (ps >= 0.985) & (ps <= 1.015)
            p_eff[ok_100] = np.clip(lp[ok_100], 0.0, 100.0)
            p_eff[ok_1] = np.clip(100.0 * lp[ok_1], 0.0, 100.0)
            with np.errstate(invalid="ignore"):
                ok_lr = (~np.isfinite(p_eff)) & lrn & np.isfinite(lr) & (lr > 0.0) & (lr <= 1000.0)
            p_eff[ok_lr] = 100.0 * lr[ok_lr] / (1.0 + lr[ok_lr])

            val_ok = np.isfinite(p_eff)
            tot_nb = np.bincount(bi, minlength=n_blk)
            soft_bad = np.bincount(bi[~val_ok], minlength=n_blk) if (~val_ok).any() else np.zeros(n_blk, dtype=np.int64)
            soft_ok = (tot_nb == 0) | (10 * soft_bad <= tot_nb)
            vm = val_ok & (~corrupt_blk[s_k, v_k, bi]) & soft_ok[bi]
            if not vm.any():
                continue

            bv, avv, tsv, hv, pv = bi[vm], av[vm], ts[vm], hi[vm], p_eff[vm]
            k5 = _dedup_5m_last(bv, tsv // 300_000, avv, tsv)
            bv, hv, pv = bv[k5], hv[k5].astype(np.int64), pv[k5]

            min_pr = 36 if v_name.startswith("binance") else 3
            min_h = 6 if v_name.startswith("binance") else 3
            cnt_b = np.bincount(bv, minlength=n_blk)
            key = bv * 12 + hv
            pser = pd.Series(pv)
            hmed = pser.groupby(key, sort=True).median()
            hk = np.asarray(hmed.index, dtype=np.int64)
            hmat = np.full((n_blk, 12), np.nan, dtype=np.float64)
            hmat[hk // 12, hk % 12] = hmed.to_numpy(dtype=np.float64)
            nh = np.isfinite(hmat).sum(axis=1)
            ok_b = (cnt_b >= min_pr) & (nh >= min_h)
            grp_b = pser.groupby(bv, sort=True)
            rng_b = grp_b.max() - grp_b.min()
            ptp_b = np.full(n_blk, np.inf, dtype=np.float64)
            ptp_b[np.asarray(rng_b.index, dtype=np.int64)] = rng_b.to_numpy(dtype=np.float64)
            raw_tbl = np.full(n_blk, np.nan, dtype=np.float64)
            for ub in np.flatnonzero(ok_b):
                h_row = hmat[ub]
                h_fin = np.isfinite(h_row)
                hr_med[s_k, v_k, ub] = h_row
                raw_tbl[ub] = float(np.mean(h_row[h_fin]))
            intra_fl = ok_b & (cnt_b >= 6) & (ptp_b <= 1e-12)

            clean_tbl, frz_tbl = _quarantine_bounded_freeze(raw_tbl, intra_fl)
            blk_mean[s_k, v_k] = clean_tbl
            blk_frz[s_k, v_k] = frz_tbl
            if frz_tbl.any():
                hr_med[s_k, v_k, frz_tbl, :] = np.nan

    return blk_mean, hr_med, blk_frz


def _combine_hb_pos(top_m, top_h, top_f, glob_m, glob_h, glob_f, venues, src):
    if src == "hb_neg_glob":
        return -glob_m, glob_f, None, None
    if src == "hb_pos_top":
        return top_m.copy(), top_f, None, None
    n_s, n_v, n_b = top_m.shape
    raw = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    frz = np.zeros((n_s, n_v, n_b), dtype=bool)
    need_sep = (src == "hb_disp_eq")
    raw_t = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64) if need_sep else None
    raw_g = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64) if need_sep else None
    for s_i in range(n_s):
        for v_i, v_name in enumerate(venues):
            req_h = 6 if v_name.startswith("binance") else 3
            f0 = top_f[s_i, v_i] | glob_f[s_i, v_i]
            d_tmp = np.full(n_b, np.nan, dtype=np.float64)
            t_tmp = np.full(n_b, np.nan, dtype=np.float64) if need_sep else None
            g_tmp = np.full(n_b, np.nan, dtype=np.float64) if need_sep else None
            for b in range(n_b):
                if f0[b]:
                    continue
                th = top_h[s_i, v_i, b]
                gh = glob_h[s_i, v_i, b]
                cm = np.isfinite(th) & np.isfinite(gh)
                if int(cm.sum()) >= req_h:
                    tm = float(np.mean(th[cm]))
                    gm = float(np.mean(gh[cm]))
                    d_tmp[b] = tm - gm
                    if need_sep:
                        t_tmp[b] = tm
                        g_tmp[b] = gm
            clean_d, frz_d = _quarantine_bounded_freeze(d_tmp, np.zeros(n_b, dtype=bool))
            frz_tot = f0 | frz_d
            raw[s_i, v_i] = clean_d
            frz[s_i, v_i] = frz_tot
            if need_sep:
                raw_t[s_i, v_i] = np.where(frz_tot, np.nan, t_tmp)
                raw_g[s_i, v_i] = np.where(frz_tot, np.nan, g_tmp)
    return raw, frz, raw_t, raw_g


def _ingest_metrics_5m(ctx, close_df, bar_close_ms, blk_cid0, n_blk,
                       blk_close_ms, blk_has_close, shift_ms, raw_start_ms, gap_mode):
    n_sym = len(SYMBOLS)
    raw = np.full((n_sym, 1, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((n_sym, 1, n_blk), dtype=bool)
    g_raw = ctx.metric("global_account_ls_ratio")
    g_df = g_raw.reindex(close_df.index) if g_raw is not None else None
    t_df = None
    if gap_mode:
        t_raw = ctx.metric("top_account_ls_ratio")
        t_df = t_raw.reindex(close_df.index) if t_raw is not None else None
    b_bar = ((bar_close_ms - shift_ms - 1) // BLK_MS + 1) - blk_cid0
    i_lo = np.searchsorted(bar_close_ms, blk_close_ms - 3 * BLK_MS, side="right")
    i_hi = np.searchsorted(bar_close_ms, blk_close_ms, side="right")

    for s_i, sym in enumerate(SYMBOLS):
        if g_df is None or sym not in g_df.columns:
            continue
        gv, g_bad, g_nn = _parse_num(g_df[sym])
        with np.errstate(invalid="ignore"):
            g_hard = g_bad | (g_nn & (gv < 0.0))
            g_ok = np.isfinite(gv) & (gv > 0.0) & (gv <= 1000.0)
        pg = np.where(g_ok, 100.0 * gv / (1.0 + np.where(g_ok, gv, 0.0)), np.nan)
        if gap_mode:
            if t_df is None or sym not in t_df.columns:
                continue
            tv, t_bad, t_nn = _parse_num(t_df[sym])
            with np.errstate(invalid="ignore"):
                t_hard = t_bad | (t_nn & (tv < 0.0))
                t_ok = np.isfinite(tv) & (tv > 0.0) & (tv <= 1000.0)
            pt = np.where(t_ok, 100.0 * tv / (1.0 + np.where(t_ok, tv, 0.0)), np.nan)
            bad_h = g_hard | t_hard
            nn_h = g_nn | t_nn
            x_h = pt - pg
        else:
            pt = None
            bad_h = g_hard
            nn_h = g_nn
            x_h = -pg

        tmp = np.full(n_blk, np.nan, dtype=np.float64)
        stale_36h = np.zeros(n_blk, dtype=bool)
        valid_b_mask = (b_bar >= 0) & (b_bar < n_blk)
        ord_b = np.argsort(b_bar[valid_b_mask], kind="mergesort")
        idx_all = np.flatnonzero(valid_b_mask)[ord_b]
        b_sorted = b_bar[idx_all]
        uniq_b, starts, counts = np.unique(b_sorted, return_index=True, return_counts=True)
        for b, st, cnt in zip(uniq_b, starts, counts):
            if (not blk_has_close[b]) or blk_close_ms[b] < raw_start_ms:
                continue
            sl_i = idx_all[st:st + cnt]
            if bad_h[sl_i].any():
                continue
            n_nn = int(nn_h[sl_i].sum())
            xv = x_h[sl_i]
            fin = xv[np.isfinite(xv)]
            if n_nn > 0 and 10 * (n_nn - len(fin)) > n_nn:
                continue
            if len(fin) >= 6:
                tmp[b] = float(np.mean(fin))
                lo, hi = int(i_lo[b]), int(i_hi[b])
                wg = pg[lo:hi]
                wg = wg[np.isfinite(wg)]
                is_st = len(wg) >= 12 and len(np.unique(np.round(wg, 10))) < 3
                if (not is_st) and gap_mode:
                    wt = pt[lo:hi]
                    wt = wt[np.isfinite(wt)]
                    is_st = len(wt) >= 12 and len(np.unique(np.round(wt, 10))) < 3
                if is_st:
                    stale_36h[b] = True

        clean_m, frz_m = _quarantine_bounded_freeze(tmp, np.zeros(n_blk, dtype=bool))
        tot_frz = frz_m | stale_36h
        raw[s_i, 0] = np.where(tot_frz, np.nan, clean_m)
        blk_frz[s_i, 0] = tot_frz
    return raw, blk_frz


def _build_subsets(venues, min_v, req_coin):
    n_ven = len(venues)
    subs = []
    for k in range(n_ven, min_v - 1, -1):
        for comb in combinations(range(n_ven), k):
            if req_coin and not any(venues[j] in COIN_VENUES for j in comb):
                continue
            subs.append(comb)
    return subs


def _eval_signal_block(s_i, eval_b, cfg, subs, raw_main, frz_main, raw_top, raw_glob,
                       ln_px_blk, r12_arr, rv24_arr, rv_frz, blk_close_ms,
                       mean_start_ms, rvol_mean_ms):
    hf = cfg["hf"]
    hs = cfg["hs"]
    src = cfg["src"]

    if src == "kl_rvol":
        klen_rv = 3 * hf + 1
        w180_0 = eval_b - W_180 + 1
        we180 = w180_0 - 3 * hf
        if eval_b < 0 or w180_0 < 0 or we180 < 0:
            return False, False, np.nan, np.nan, False, np.nan
        sl = slice(we180, eval_b + 1)
        bc_ext = blk_close_ms[sl]
        r_ext = r12_arr[s_i, sl]
        rv_ext = rv24_arr[s_i, sl]
        rf_ext = rv_frz[s_i, sl]
        hd = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rf_ext)
        hd_r = _ema_reach(hd, hf, klen_rv, bc_ext, rvol_mean_ms)
        if (not hd_r[-1]) or int(hd_r[-W_180:].sum()) < MIN_W180:
            return False, False, np.nan, np.nan, False, np.nan
        lv = np.isfinite(r_ext) & np.isfinite(rv_ext) & (~rf_ext)
        if (not lv[-1]) or int(lv[-W_180:].sum()) < MIN_W180:
            return True, True, np.nan, np.nan, False, np.nan
        r_180 = r_ext[-W_180:][lv[-W_180:]]
        rv_180 = rv_ext[-W_180:][lv[-W_180:]]
        if float(np.std(r_180, ddof=1)) <= 1e-9 or float(np.std(rv_180, ddof=1)) <= 1e-9:
            return True, True, np.nan, np.nan, False, np.nan
        sc_r = _winsor_mad_scale(r_180, 0.001, zero_anchor=True)
        med_rv = float(np.median(rv_180))
        sc_rv = _winsor_mad_scale(rv_180, 0.02, zero_anchor=False)
        z_rv = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
        q_ext = np.tanh(r_ext / (2.0 * sc_r)) * w_rv
        m_ext = _ema_clip_free(q_ext, hf, klen_rv, lv, bc_ext, rvol_mean_ms)
        m_180 = m_ext[-W_180:]
        cm = np.isfinite(m_180)
        if (not cm[-1]) or int(cm.sum()) < MIN_W180 or float(np.std(m_180[cm], ddof=1)) <= 1e-9:
            return True, True, np.nan, np.nan, False, np.nan
        rms = float(np.sqrt(np.mean(m_180[cm] ** 2)))
        return True, False, float(cfg["sign"] * m_180[-1] / max(rms, 0.04)), 1.0, True, np.nan

    klen = 3 * hs + 1
    w0 = eval_b - W_90 + 1
    we0 = w0 - 3 * hs
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan, np.nan, False, np.nan

    sl_ext = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    bc_ext = blk_close_ms[sl_ext]
    px_ext = ln_px_blk[s_i, sl_ext] if src == "hb_gap_orth" else None
    px_fin = np.isfinite(px_ext) if src == "hb_gap_orth" else None

    wd_ok = False
    for sub in subs:
        hd_j = np.ones(n_ext, dtype=bool)
        for j in sub:
            hd_j &= (np.isfinite(raw_main[s_i, j, sl_ext]) | frz_main[s_i, j, sl_ext])
        if src == "hb_gap_orth":
            hd_j &= px_fin
        if (not hd_j[-1]) or int(hd_j[-W_90:].sum()) < MIN_W90:
            continue
        rf = _ema_reach(hd_j, hf, klen, bc_ext, mean_start_ms)
        rs = rf if hf == hs else _ema_reach(hd_j, hs, klen, bc_ext, mean_start_ms)
        rj = (rf & rs)[-W_90:]
        if rj[-1] and int(rj.sum()) >= MIN_W90:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan, np.nan, False, np.nan

    floor_v = 0.005 if src == "kl_macd" else (0.001 if src == "kl_ret" else 0.25)
    for sub in subs:
        cm_r = np.ones(n_ext, dtype=bool)
        for j in sub:
            cm_r &= np.isfinite(raw_main[s_i, j, sl_ext]) & (~frz_main[s_i, j, sl_ext])
        if src == "hb_gap_orth":
            cm_r &= px_fin
        if (not cm_r[-1]) or int(cm_r[-W_90:].sum()) < MIN_W90:
            continue

        px_cm = None
        px_denom = 0.0
        if src == "hb_gap_orth":
            ef_p = _ema_clip_free(px_ext, hf, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
            es_p = _ema_clip_free(px_ext, hs, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
            pv_90 = ef_p - es_p
            cm_p = np.isfinite(pv_90)
            if (not cm_p[-1]) or int(cm_p.sum()) < MIN_W90 or float(np.std(pv_90[cm_p], ddof=1)) <= 1e-9:
                continue
            sc_p = _winsor_mad_scale(pv_90[cm_p], 0.005, zero_anchor=True)
            px_cm = 3.0 * np.tanh(pv_90 / (3.0 * sc_p))

        z_list = []
        lvl_list = []
        ok_sub = True
        cm_m = None
        for j in sub:
            x_ext = raw_main[s_i, j, sl_ext]
            if src == "hb_stock_lvl":
                x_90 = x_ext[-W_90:][cm_r[-W_90:]]
                if float(np.std(x_90, ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                med_x = float(np.median(x_90))
                sc_x = _winsor_mad_scale(x_90, 0.25, zero_anchor=False)
                u_ext = 3.0 * np.tanh((x_ext - med_x) / (3.0 * sc_x))
                m_90 = _ema_clip_free(u_ext, hf, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                cm_j = np.isfinite(m_90)
                if (not cm_j[-1]) or int(cm_j.sum()) < MIN_W90 or float(np.std(m_90[cm_j], ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                sc_m = _winsor_mad_scale(m_90[cm_j], 0.15, zero_anchor=True)
                zv = 3.0 * np.tanh(m_90 / (3.0 * sc_m))
            elif src == "kl_ret":
                x_90 = x_ext[-W_90:][cm_r[-W_90:]]
                if float(np.std(x_90, ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                sc_x = _winsor_mad_scale(x_90, floor_v, zero_anchor=True)
                u_ext = 3.0 * np.tanh(x_ext / (3.0 * sc_x))
                m_90 = _ema_clip_free(u_ext, hf, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                cm_j = np.isfinite(m_90)
                if (not cm_j[-1]) or int(cm_j.sum()) < MIN_W90 or float(np.std(m_90[cm_j], ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                zv = m_90
            elif src == "hb_disp_eq":
                ef_t = _ema_clip_free(raw_top[s_i, j, sl_ext], hf, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                es_t = _ema_clip_free(raw_top[s_i, j, sl_ext], hs, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                ef_g = _ema_clip_free(raw_glob[s_i, j, sl_ext], hf, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                es_g = _ema_clip_free(raw_glob[s_i, j, sl_ext], hs, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                vt = ef_t - es_t
                vg = ef_g - es_g
                cm_j = np.isfinite(vt) & np.isfinite(vg)
                if (not cm_j[-1]) or int(cm_j.sum()) < MIN_W90:
                    ok_sub = False
                    break
                if float(np.std(vt[cm_j], ddof=1)) <= 1e-9 or float(np.std(vg[cm_j], ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                sct = _winsor_mad_scale(vt[cm_j], 0.25, zero_anchor=True)
                scg = _winsor_mad_scale(vg[cm_j], 0.25, zero_anchor=True)
                vd = 3.0 * np.tanh(vt / (3.0 * sct)) - 3.0 * np.tanh(vg / (3.0 * scg))
                if float(np.std(vd[cm_j], ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                scd = _winsor_mad_scale(vd[cm_j], 0.10, zero_anchor=True)
                zv = 3.0 * np.tanh(vd / (3.0 * scd))
            else:
                ef = _ema_clip_free(x_ext, hf, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                es = _ema_clip_free(x_ext, hs, klen, cm_r, bc_ext, mean_start_ms)[-W_90:]
                v_90 = ef - es
                cm_j = np.isfinite(v_90)
                if (not cm_j[-1]) or int(cm_j.sum()) < MIN_W90 or float(np.std(v_90[cm_j], ddof=1)) <= 1e-9:
                    ok_sub = False
                    break
                sc_v = _winsor_mad_scale(v_90[cm_j], floor_v, zero_anchor=True)
                zv = 3.0 * np.tanh(v_90 / (3.0 * sc_v))
                if src == "hb_gap_orth":
                    cm_j = cm_j & np.isfinite(px_cm)
                    if (not cm_j[-1]) or int(cm_j.sum()) < MIN_W90:
                        ok_sub = False
                        break
                    px_denom = float(np.dot(px_cm[cm_j], px_cm[cm_j]))
                    if px_denom <= 1e-12:
                        ok_sub = False
                        break
                    bv = float(np.dot(zv[cm_j], px_cm[cm_j]) / px_denom)
                    z_res = zv - bv * px_cm
                    if float(np.std(z_res[cm_j], ddof=1)) <= 1e-6:
                        ok_sub = False
                        break
                    sc_o = _winsor_mad_scale(z_res[cm_j], 0.10, zero_anchor=True)
                    zv = 3.0 * np.tanh(z_res / (3.0 * sc_o))
                if cfg["align_lvl"]:
                    x_90 = x_ext[-W_90:][cm_r[-W_90:]]
                    med_x = float(np.median(x_90))
                    sc_x = _winsor_mad_scale(x_90, 0.25, zero_anchor=False)
                    lvl_list.append((float(es[-1]) - med_x) / sc_x)

            cm_m = cm_j if cm_m is None else (cm_m & cm_j)
            z_list.append(zv)

        if (not ok_sub) or cm_m is None or (not cm_m[-1]) or int(cm_m.sum()) < MIN_W90:
            continue

        z_mat = np.vstack(z_list)
        mu_z = np.mean(z_mat, axis=0)
        if float(np.std(mu_z[cm_m], ddof=1)) <= 1e-6:
            continue
        rms_floor = 0.15 if src == "kl_ret" else 0.25
        rms_mu = float(np.sqrt(np.mean(mu_z[cm_m] ** 2)))
        z_vel = float(cfg["sign"] * mu_z[-1] / max(rms_mu, rms_floor))

        if len(sub) >= 2:
            pair_diffs = [
                np.abs(z_mat[a] - z_mat[b])
                for a in range(len(sub))
                for b in range(a + 1, len(sub))
            ]
            disp_vec = np.mean(pair_diffs, axis=0)
            disp_cur = float(disp_vec[-1])
            disp_med = float(np.median(disp_vec[cm_m]))
            abs_mu = abs(float(mu_z[-1]))
            coh = (abs_mu / (abs_mu + disp_cur)) if (abs_mu + disp_cur) > 1e-12 else 0.0
            disp_ok = disp_cur <= disp_med
        else:
            coh = 1.0
            disp_ok = True

        slow_lvl = float(np.mean(lvl_list)) if lvl_list else np.nan
        return True, False, z_vel, coh, disp_ok, slow_lvl

    return True, True, np.nan, np.nan, False, np.nan


def target_weights(ctx, params=None):
    profile_cfg = _profiles()
    raw_prof = (params or {}).get("profile")
    prof = "p01" if raw_prof is None else raw_prof
    if prof not in profile_cfg:
        raise ValueError(f"Unknown profile: {prof}")
    cfg = profile_cfg[prof]
    ann_1h = math.sqrt(8760.0)

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)
    for sym in SYMBOLS:
        if sym not in close_df.columns:
            return pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    rvol_mean_ms = BASE_RVOL_MEAN_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    t0 = int(bar_close_ms[0])
    t1 = int(bar_close_ms[-1])
    n_h = int((t1 - t0) // BAR_MS) + 1
    h_pos = ((bar_close_ms - t0) // BAR_MS).astype(np.int64)
    px_h = np.full((2, n_h), np.nan, dtype=np.float64)
    sigma_eff = np.full((2, n_bars), np.nan, dtype=np.float64)
    price_flat_24h = np.zeros((2, n_bars), dtype=bool)
    for s_i, sym in enumerate(SYMBOLS):
        c_raw = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        with np.errstate(invalid="ignore"):
            c_ok = np.where(np.isfinite(c_raw) & (c_raw > 0.0), c_raw, np.nan)
        px_h[s_i, h_pos] = c_ok
        r1 = np.full(n_h, np.nan, dtype=np.float64)
        p0, p1 = px_h[s_i, :-1], px_h[s_i, 1:]
        ok_r = np.isfinite(p0) & np.isfinite(p1)
        lr = np.full(n_h - 1, np.nan, dtype=np.float64)
        lr[ok_r] = np.log(p1[ok_r] / p0[ok_r])
        with np.errstate(invalid="ignore"):
            r1[1:] = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        r1_s = pd.Series(r1)
        s2 = r1_s.rolling(48, min_periods=24).std(ddof=1).to_numpy() * ann_1h
        s20 = r1_s.rolling(480, min_periods=240).std(ddof=1).to_numpy() * ann_1h
        se = np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)
        sigma_eff[s_i] = se[h_pos]
        px_s = pd.Series(px_h[s_i])
        fin_cnt = pd.Series(np.isfinite(px_h[s_i]).astype(np.float64)).rolling(24, min_periods=1).sum().to_numpy()
        roll = px_s.rolling(24, min_periods=1)
        mx = roll.max().to_numpy()
        mn = roll.min().to_numpy()
        md = roll.median().to_numpy()
        with np.errstate(invalid="ignore"):
            flat_h = (fin_cnt < 2) | (md <= 1e-30) | ((mx - mn) <= 1e-12 * md)
        flat_h[:23] = False
        price_flat_24h[s_i] = flat_h[h_pos]

    cid_all = (bar_close_ms - shift_ms - 1) // BLK_MS + 1
    blk_cid0 = int(cid_all[0])
    n_blk = int(cid_all[-1] - blk_cid0) + 1
    blk_close_ms = (blk_cid0 + np.arange(n_blk, dtype=np.int64)) * BLK_MS + shift_ms
    blk_start_ms = blk_close_ms - BLK_MS
    bar_to_blk = np.full(n_bars, -1, dtype=np.int32)
    blk_has_close = np.zeros(n_blk, dtype=bool)
    b_ids = (cid_all - blk_cid0).astype(np.int64)
    is_close = bar_close_ms == blk_close_ms[b_ids]
    bar_to_blk[is_close] = b_ids[is_close]
    blk_has_close[b_ids[is_close]] = True

    px_12h = np.full((2, n_blk), np.nan, dtype=np.float64)
    ln_px_blk = np.full((2, n_blk), np.nan, dtype=np.float64)
    r12_arr = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv24_arr = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blk), dtype=bool)
    for s_i in range(2):
        for b in range(n_blk):
            if not blk_has_close[b]:
                continue
            hp = int((blk_close_ms[b] - t0) // BAR_MS)
            if 0 <= hp < n_h and np.isfinite(px_h[s_i, hp]):
                px_12h[s_i, b] = px_h[s_i, hp]
                ln_px_blk[s_i, b] = math.log(px_h[s_i, hp])
                if hp >= 12 and np.isfinite(px_h[s_i, hp - 12]):
                    r_v = math.log(px_h[s_i, hp] / px_h[s_i, hp - 12])
                    if abs(r_v) <= 1.0:
                        r12_arr[s_i, b] = r_v
                if hp >= 24:
                    sl_p = px_h[s_i, hp - 24:hp + 1]
                    rr = np.log(sl_p[1:] / sl_p[:-1])
                    with np.errstate(invalid="ignore"):
                        rr = rr[np.isfinite(rr) & (np.abs(rr) <= 1.0)]
                    if len(rr) >= 12:
                        msq = float(np.mean(rr ** 2))
                        if msq <= 1e-24:
                            rv_frz[s_i, b] = True
                        else:
                            rv24_arr[s_i, b] = 0.5 * math.log(msq)

    src = cfg["src"]
    venues = cfg["venues"]
    raw_top = None
    raw_glob = None
    if src in ("m5_gap", "m5_glob"):
        raw_main, frz_main = _ingest_metrics_5m(
            ctx, close_df, bar_close_ms, blk_cid0, n_blk,
            blk_close_ms, blk_has_close, shift_ms, raw_start_ms, src == "m5_gap",
        )
    elif src == "kl_macd":
        raw_main = np.where(blk_close_ms[None, None, :] >= raw_start_ms, ln_px_blk[:, None, :], np.nan)
        frz_main = np.zeros_like(raw_main, dtype=bool)
    elif src in ("kl_ret", "kl_rvol"):
        raw_main = np.where(blk_close_ms[None, None, :] >= raw_start_ms, r12_arr[:, None, :], np.nan)
        frz_main = np.zeros_like(raw_main, dtype=bool)
    else:
        need_top = src in ("hb_gap", "hb_pos_top", "hb_disp_eq", "hb_stock_lvl", "hb_gap_orth")
        need_glob = src in ("hb_gap", "hb_neg_glob", "hb_disp_eq", "hb_stock_lvl", "hb_gap_orth")
        top_m, top_h, top_f = (
            _ingest_hb_acct_table(
                ctx, "hb_top_trader_accounts", venues, bar_close_ms, blk_cid0, n_blk,
                blk_start_ms, blk_close_ms, blk_has_close, shift_ms, raw_start_ms,
            )
            if need_top else (None, None, None)
        )
        glob_m, glob_h, glob_f = (
            _ingest_hb_acct_table(
                ctx, "hb_global_accounts", venues, bar_close_ms, blk_cid0, n_blk,
                blk_start_ms, blk_close_ms, blk_has_close, shift_ms, raw_start_ms,
            )
            if need_glob else (None, None, None)
        )
        raw_main, frz_main, raw_top, raw_glob = _combine_hb_pos(
            top_m, top_h, top_f, glob_m, glob_h, glob_f, venues, src,
        )
        del top_m, top_h, top_f, glob_m, glob_h, glob_f

    subs = _build_subsets(venues, cfg["min_v"], cfg["req_coin"])
    max_hold_ms = (4 + int(cfg["delay_b"])) * BLK_MS
    use_trail = (cfg["exit_mode"] == "trail_flip")
    n_ex = int(cfg["n_exit"])
    z_in = float(cfg["z_in"])
    weights = np.zeros((n_bars, 2), dtype=np.float64)

    for s_i, sym in enumerate(SYMBOLS):
        c_raw = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        dir_st = 0
        locked_w = 0.0
        locked_sig = np.nan
        last_val_ts = None
        w_dir = 0
        w_age = -1
        last_w_ts = None

        for idx_b in range(n_bars):
            ts_now = int(bar_close_ms[idx_b])
            px_now = c_raw[idx_b]

            if (not np.isfinite(px_now)) or px_now <= 0.0:
                dir_st, locked_w, locked_sig, last_val_ts = 0, 0.0, np.nan, None
                w_dir, w_age, last_w_ts = 0, -1, None
                weights[idx_b, s_i] = 0.0
                continue

            flushed = False
            if dir_st != 0 and (last_val_ts is None or (ts_now - last_val_ts) > max_hold_ms):
                dir_st, locked_w, locked_sig, last_val_ts = 0, 0.0, np.nan, None
                flushed = True
            if last_w_ts is not None and (ts_now - last_w_ts) > max_hold_ms:
                w_dir, w_age, last_w_ts = 0, -1, None

            b_id = int(bar_to_blk[idx_b])
            fresh_act = False
            if b_id >= 0:
                eval_b = b_id - int(cfg["delay_b"])
                px_fl = bool(price_flat_24h[s_i, idx_b])
                px_eval = px_12h[s_i, eval_b] if eval_b >= 0 else np.nan
                px_ok = bool(np.isfinite(px_eval) and px_eval > 0.0)

                ex_ch_ok, ch_flat, lo_ex, hi_ex = False, False, np.nan, np.nan
                if use_trail and eval_b >= n_ex:
                    sl_p = px_12h[s_i, eval_b - n_ex:eval_b]
                    fp_c = sl_p[np.isfinite(sl_p)]
                    if len(fp_c) >= int(math.ceil(0.75 * n_ex)):
                        lo_ex, hi_ex = float(np.min(fp_c)), float(np.max(fp_c))
                        med_c = float(np.median(fp_c))
                        ex_ch_ok = True
                        ch_flat = (med_c <= 1e-30) or ((hi_ex - lo_ex) <= 1e-12 * med_c)

                sig_ok, flat_db, z_vel, coh, disp_ok, slow_lvl = _eval_signal_block(
                    s_i, eval_b, cfg, subs, raw_main, frz_main, raw_top, raw_glob,
                    ln_px_blk, r12_arr, rv24_arr, rv_frz, blk_close_ms,
                    mean_start_ms, rvol_mean_ms,
                )

                if px_fl or (use_trail and ch_flat) or (sig_ok and flat_db):
                    w_dir, w_age, last_w_ts = 0, -1, None
                elif sig_ok and np.isfinite(z_vel):
                    last_w_ts = ts_now
                    if z_vel >= z_in and w_dir != 1:
                        w_dir, w_age = 1, 0
                    elif z_vel <= -z_in and w_dir != -1:
                        w_dir, w_age = -1, 0
                    elif (w_dir == 1 and z_vel <= 0.0) or (w_dir == -1 and z_vel >= 0.0):
                        w_dir, w_age = 0, -1
                    elif w_dir != 0:
                        w_age += 1

                if ts_now >= active_start_ms:
                    exit_valid = bool(ex_ch_ok and px_ok) if use_trail else bool(sig_ok)
                    if px_fl or (use_trail and ch_flat):
                        dir_st, locked_w, locked_sig, last_val_ts, fresh_act = 0, 0.0, np.nan, None, True
                    elif sig_ok and flat_db:
                        last_val_ts = ts_now if exit_valid else None
                        dir_st, locked_w, locked_sig, fresh_act = 0, 0.0, np.nan, True
                    else:
                        if exit_valid:
                            last_val_ts = ts_now
                        if dir_st != 0:
                            if use_trail and exit_valid:
                                if (dir_st == 1 and px_eval < lo_ex) or (dir_st == -1 and px_eval > hi_ex):
                                    dir_st, locked_w, locked_sig, fresh_act = 0, 0.0, np.nan, True
                            elif (not use_trail) and sig_ok:
                                if (dir_st == 1 and z_vel <= 0.0) or (dir_st == -1 and z_vel >= 0.0):
                                    dir_st, locked_w, locked_sig, fresh_act = 0, 0.0, np.nan, True

                        if (not flushed) and sig_ok and (not flat_db) and (w_age == 0):
                            cmode = cfg["coh_mode"]
                            if cmode == "ge":
                                gate_ok = (coh >= cfg["coh_thr"])
                            elif cmode == "lt":
                                gate_ok = (coh < cfg["coh_thr"])
                            elif cmode == "disp_med":
                                gate_ok = disp_ok
                            else:
                                gate_ok = True
                            want = 1 if (z_vel >= z_in and gate_ok) else (-1 if (z_vel <= -z_in and gate_ok) else 0)
                            if want != 0 and cfg["align_lvl"]:
                                if (not np.isfinite(slow_lvl)) or (float(want) * slow_lvl <= 0.0):
                                    want = 0
                            if want != 0 and want != dir_st:
                                compat = True
                                if use_trail:
                                    compat = bool(
                                        ex_ch_ok and px_ok
                                        and ((want == 1 and px_eval >= lo_ex) or (want == -1 and px_eval <= hi_ex))
                                    )
                                if compat:
                                    se_v = sigma_eff[s_i, idx_b]
                                    if np.isfinite(se_v):
                                        eff = max(float(se_v), 0.15)
                                        dir_st = want
                                        locked_w = min(0.175, 0.06 / eff)
                                        locked_sig = eff
                                        last_val_ts = ts_now
                                        fresh_act = True
                                    elif dir_st != 0:
                                        dir_st, locked_w, locked_sig, fresh_act = 0, 0.0, np.nan, True

            if dir_st != 0 and (last_val_ts is None or (ts_now - last_val_ts) >= max_hold_ms):
                dir_st, locked_w, locked_sig, last_val_ts, fresh_act = 0, 0.0, np.nan, None, True

            if dir_st != 0 and (not fresh_act):
                se_v = sigma_eff[s_i, idx_b]
                if np.isfinite(se_v):
                    eff_now = max(float(se_v), 0.15)
                    if eff_now >= 1.50 * locked_sig:
                        locked_w = min(locked_w, min(0.175, 0.06 / eff_now), locked_w * (locked_sig / eff_now))
                        locked_sig = eff_now

            weights[idx_b, s_i] = float(dir_st) * locked_w if dir_st != 0 else 0.0

    gross = np.abs(weights[:, 0]) + np.abs(weights[:, 1])
    over = gross > 1.0
    if over.any():
        weights[over] /= gross[over, None]
    if cfg["leg"] == "long":
        weights = np.where(weights > 0.0, weights, 0.0)
    elif cfg["leg"] == "short":
        weights = np.where(weights < 0.0, weights, 0.0)
    return pd.DataFrame(weights, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
