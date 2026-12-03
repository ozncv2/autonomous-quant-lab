import math
import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_bid_ask_spread@binance_spot",
    "hb_bid_ask_spread@binance_perp_stable",
    "hb_bid_ask@binance_spot",
    "hb_bid_ask@binance_perp_stable",
    "metrics_5m",
]

BAR_MS = 3_600_000
DAY_MS = 86_400_000
BASE_RAW_START_MS = 1_700_956_800_000
BASE_MEAN_START_MS = 1_702_252_800_000
BASE_ACTIVE_START_MS = 1_717_200_000_000

VENUES_BOTH = ("binance_spot", "binance_perp_stable")


def _p(
    H=3,
    delay_days=0,
    dir_source="hb_wall",
    band="depth_5",
    center_wall=True,
    orth_ret=False,
    gate_mode="spread",
    sp_col="blend",
    price_norm_spread=False,
    venues=VENUES_BOTH,
    min_v=1,
    sign_mult=1.0,
    shift_h=4,
    leg_mode="both",
):
    return {
        "H": H,
        "delay_days": delay_days,
        "dir_source": dir_source,
        "band": band,
        "center_wall": center_wall,
        "orth_ret": orth_ret,
        "gate_mode": gate_mode,
        "sp_col": sp_col,
        "price_norm_spread": price_norm_spread,
        "venues": tuple(venues),
        "min_v": min_v,
        "sign_mult": float(sign_mult),
        "shift_h": shift_h,
        "leg_mode": leg_mode,
    }


PROFILES = {
    "p01": _p(H=3),
    "p02": _p(H=5),
    "p03": _p(H=2),
    "p04": _p(H=3, delay_days=1),
    "p05": _p(H=5, delay_days=1),
    "p06": _p(H=2, delay_days=1),
    "p07": _p(H=3, gate_mode="none", sp_col=None),
    "p08": _p(H=5, gate_mode="none", sp_col=None),
    "p09": _p(H=2, gate_mode="none", sp_col=None),
    "p10": _p(H=3, gate_mode="calm_complement"),
    "p11": _p(H=3, sign_mult=-1.0),
    "p12": _p(H=3, orth_ret=True),
    "p13": _p(H=3, gate_mode="rvol", sp_col=None),
    "p14": _p(H=5, gate_mode="rvol", sp_col=None),
    "p15": _p(H=2, gate_mode="rvol", sp_col=None),
    "p16": _p(
        H=3,
        dir_source="kl_ret_1d",
        band=None,
        center_wall=False,
        gate_mode="rvol",
        sp_col=None,
        venues=("_sym",),
    ),
    "p17": _p(
        H=5,
        dir_source="kl_ret_1d",
        band=None,
        center_wall=False,
        gate_mode="rvol",
        sp_col=None,
        venues=("_sym",),
    ),
    "p18": _p(
        H=2,
        dir_source="kl_ret_1d",
        band=None,
        center_wall=False,
        gate_mode="rvol",
        sp_col=None,
        venues=("_sym",),
    ),
    "p19": _p(
        H=3,
        dir_source="metrics_taker",
        band=None,
        center_wall=False,
        gate_mode="rvol",
        sp_col=None,
        venues=("_sym",),
    ),
    "p20": _p(H=3, venues=("binance_spot",), min_v=1),
    "p21": _p(H=3, venues=("binance_perp_stable",), min_v=1),
    "p22": _p(H=3, venues=VENUES_BOTH, min_v=2),
    "p23": _p(H=3, center_wall=False),
    "p24": _p(H=3, sp_col="avg_only"),
    "p25": _p(H=3, sp_col="max_only"),
    "p26": _p(H=3, price_norm_spread=True),
    "p27": _p(H=3, band="depth_10"),
    "p28": _p(H=3, shift_h=0),
    "p29": _p(H=3, leg_mode="long_only"),
    "p30": _p(H=3, leg_mode="short_only"),
}


def _index_open_ms(idx):
    if isinstance(idx, pd.DatetimeIndex):
        arr = idx.tz_convert("UTC").tz_localize(None) if idx.tz is not None else idx
        return arr.to_numpy(dtype="datetime64[ms]").astype(np.int64, copy=False)
    return np.asarray(idx, dtype=np.int64)


def _day_cid(ts_ms, shift_ms):
    return (ts_ms - shift_ms - 1) // DAY_MS + 1


def _filter_variant(df, variant):
    if df is None or len(df) == 0:
        return df
    m = (df["variant"] == variant).to_numpy(dtype=bool, na_value=False)
    return df.iloc[np.flatnonzero(m)]


def _dedup_last_indices(av, ts_v):
    n = len(av)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_mono = bool(np.all((av[1:] > av[:-1]) | ((av[1:] == av[:-1]) & (ts_v[1:] >= ts_v[:-1]))))
    order = np.arange(n, dtype=np.int64) if is_mono else np.lexsort((ts_v, av)).astype(np.int64)
    av_s = av[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = av_s[:-1] != av_s[1:]
    keep[-1] = True
    return order[keep]


def _align_rows(df, sym, venue, variant, close_ms, shift_ms, min_cid, n_days, day_has_close_bar):
    if df is None or len(df) == 0:
        return None
    m = (
        (df["symbol"] == sym).to_numpy(dtype=bool, na_value=False)
        & (df["exchange"] == venue).to_numpy(dtype=bool, na_value=False)
    )
    if variant is not None:
        m = m & (df["variant"] == variant).to_numpy(dtype=bool, na_value=False)
    if not np.any(m):
        return None
    sub = df.iloc[np.flatnonzero(m)]
    av_col = sub["available_ts"]
    ts_col = sub["ts"]
    max_close_i = int(close_ms[-1])
    if (
        isinstance(av_col.dtype, np.dtype)
        and av_col.dtype.kind == "i"
        and isinstance(ts_col.dtype, np.dtype)
        and ts_col.dtype.kind == "i"
    ):
        av_raw = av_col.to_numpy(dtype=np.int64, copy=False)
        ts_raw = ts_col.to_numpy(dtype=np.int64, copy=False)
        ok_t = (av_raw > 0) & (av_raw <= max_close_i)
        if not np.any(ok_t):
            return None
        sel_t = np.flatnonzero(ok_t)
        sub = sub.iloc[sel_t]
        av_i = av_raw[sel_t]
        ts_i = ts_raw[sel_t]
    else:
        av = pd.to_numeric(av_col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        ts_v = pd.to_numeric(ts_col, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        ok_t = np.isfinite(av) & np.isfinite(ts_v) & (av > 0.0) & (av <= float(max_close_i))
        if not np.any(ok_t):
            return None
        sel_t = np.flatnonzero(ok_t)
        sub = sub.iloc[sel_t]
        av_i = av[sel_t].astype(np.int64)
        ts_i = ts_v[sel_t].astype(np.int64)
    pos = np.searchsorted(close_ms, av_i, side="left")
    in_b = pos < len(close_ms)
    if not np.any(in_b):
        return None
    sel_b = np.flatnonzero(in_b)
    pos_b = pos[sel_b]
    d_row = _day_cid(av_i[sel_b], shift_ms)
    d_bar = _day_cid(close_ms[pos_b], shift_ms)
    d_idx = d_row - min_cid
    same = (d_row == d_bar) & (d_idx >= 0) & (d_idx < n_days)
    same = same & day_has_close_bar[np.clip(d_idx, 0, n_days - 1)]
    if not np.any(same):
        return None
    sel_s = sel_b[same]
    return (
        sub.iloc[sel_s],
        av_i[sel_s],
        ts_i[sel_s],
        d_idx[same].astype(np.int64),
        pos_b[same].astype(np.int64),
    )


def _ingest_spread(
    df,
    sym,
    venues,
    sp_col,
    price_norm,
    px_raw,
    close_ms,
    shift_ms,
    min_cid,
    n_days,
    day_has_close_bar,
    raw_start_ms,
    d_close_ms,
    variant_filtered=False,
):
    out = {}
    variant_arg = None if variant_filtered else "quote"
    for v in venues:
        arr = np.full(n_days, np.nan, dtype=np.float64)
        aligned = _align_rows(df, sym, v, variant_arg, close_ms, shift_ms, min_cid, n_days, day_has_close_bar)
        if aligned is not None:
            sub, av_i, ts_i, d_idx, bar_pos = aligned
            r_avg = sub["avg_spread"]
            r_max = sub["max_spread"]
            avg_v = pd.to_numeric(r_avg, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            max_v = pd.to_numeric(r_max, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            nn_avg = r_avg.notna().to_numpy(dtype=bool, na_value=False)
            nn_max = r_max.notna().to_numpy(dtype=bool, na_value=False)

            if sp_col == "avg_only":
                corrupt = nn_avg & (~np.isfinite(avg_v) | (avg_v < 0.0))
            elif sp_col == "max_only":
                corrupt = nn_max & (~np.isfinite(max_v) | (max_v < 0.0))
            else:
                corrupt = (nn_avg & (~np.isfinite(avg_v) | (avg_v < 0.0))) | (
                    nn_max & (~np.isfinite(max_v) | (max_v < 0.0))
                )
            corrupt_1d = np.bincount(d_idx[corrupt].astype(np.int64, copy=False), minlength=n_days)

            keep = _dedup_last_indices(av_i, ts_i)
            d_s = d_idx[keep]
            a_s = avg_v[keep]
            m_s = max_v[keep]
            px_s = px_raw[bar_pos[keep]]

            if sp_col == "avg_only":
                ne = np.isfinite(a_s)
                valid_r = ne & (a_s > 0.0)
            elif sp_col == "max_only":
                ne = np.isfinite(m_s)
                valid_r = ne & (m_s > 0.0)
            else:
                ne = np.isfinite(a_s) | np.isfinite(m_s)
                valid_r = (
                    ne
                    & np.isfinite(a_s)
                    & np.isfinite(m_s)
                    & (a_s >= 0.0)
                    & (m_s > 0.0)
                    & (m_s >= 0.98 * a_s)
                )
            if price_norm:
                valid_r = valid_r & np.isfinite(px_s) & (px_s > 0.0)

            tot_1d = np.bincount(d_s[ne].astype(np.int64, copy=False), minlength=n_days)
            anom_1d = np.bincount(d_s[ne & (~valid_r)].astype(np.int64, copy=False), minlength=n_days)
            val_1d = np.bincount(d_s[valid_r].astype(np.int64, copy=False), minlength=n_days)

            if np.any(valid_r):
                dv = d_s[valid_r]
                if sp_col == "avg_only":
                    sm = a_s[valid_r]
                elif sp_col == "max_only":
                    sm = m_s[valid_r]
                else:
                    av_ok = a_s[valid_r]
                    mx_ok = np.maximum(m_s[valid_r], av_ok)
                    sm = 0.5 * (av_ok + mx_ok)
                if price_norm:
                    sm = sm / px_s[valid_r]
                ord_d = np.argsort(dv, kind="mergesort")
                dv_o = dv[ord_d]
                sm_o = sm[ord_d]
                uniq_d, starts, counts = np.unique(dv_o, return_index=True, return_counts=True)
                for u_d, st, cnt in zip(uniq_d, starts, counts):
                    if (
                        corrupt_1d[u_d] == 0
                        and tot_1d[u_d] > 0
                        and anom_1d[u_d] <= 0.10 * tot_1d[u_d]
                        and val_1d[u_d] >= 360
                    ):
                        seg = sm_o[st : st + cnt]
                        p998 = float(np.percentile(seg, 99.8))
                        mval = float(np.mean(np.minimum(seg, p998)))
                        if mval > 0.0 and np.isfinite(mval):
                            arr[u_d] = math.log(mval)
        arr[d_close_ms < raw_start_ms] = np.nan
        out[v] = arr
    return out


def _ingest_book(
    df,
    sym,
    venues,
    band,
    close_ms,
    shift_ms,
    min_cid,
    n_days,
    day_has_close_bar,
    raw_start_ms,
    d_close_ms,
    variant_filtered=False,
):
    out_val, out_frz = {}, {}
    variant_arg = None if variant_filtered else band
    for v in venues:
        arr = np.full(n_days, np.nan, dtype=np.float64)
        frz = np.zeros(n_days, dtype=bool)
        aligned = _align_rows(df, sym, v, variant_arg, close_ms, shift_ms, min_cid, n_days, day_has_close_bar)
        if aligned is not None:
            sub, av_i, ts_i, d_idx, _ = aligned
            r_b = sub["bid"]
            r_a = sub["ask"]
            b_v = pd.to_numeric(r_b, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            a_v = pd.to_numeric(r_a, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            corrupt = (
                (r_b.notna().to_numpy(dtype=bool, na_value=False) & (~np.isfinite(b_v) | (b_v < 0.0)))
                | (r_a.notna().to_numpy(dtype=bool, na_value=False) & (~np.isfinite(a_v) | (a_v < 0.0)))
            )
            corrupt_1d = np.bincount(d_idx[corrupt].astype(np.int64, copy=False), minlength=n_days)

            keep = _dedup_last_indices(av_i, ts_i)
            d_s = d_idx[keep]
            bs = b_v[keep]
            as_ = a_v[keep]
            ne = np.isfinite(bs) | np.isfinite(as_)
            valid_r = ne & np.isfinite(bs) & np.isfinite(as_) & (bs > 0.0) & (as_ > 0.0)

            tot_1d = np.bincount(d_s[ne].astype(np.int64, copy=False), minlength=n_days)
            anom_1d = np.bincount(d_s[ne & (~valid_r)].astype(np.int64, copy=False), minlength=n_days)
            val_1d = np.bincount(d_s[valid_r].astype(np.int64, copy=False), minlength=n_days)

            if np.any(valid_r):
                dv = d_s[valid_r]
                bv_ok = bs[valid_r]
                av_ok = as_[valid_r]
                xm = (bv_ok - av_ok) / (bv_ok + av_ok)
                ord_d = np.argsort(dv, kind="mergesort")
                dv_o = dv[ord_d]
                xm_o = xm[ord_d]
                uniq_d, starts, counts = np.unique(dv_o, return_index=True, return_counts=True)
                for u_d, st, cnt in zip(uniq_d, starts, counts):
                    if (
                        corrupt_1d[u_d] == 0
                        and tot_1d[u_d] > 0
                        and anom_1d[u_d] <= 0.10 * tot_1d[u_d]
                        and val_1d[u_d] >= 360
                    ):
                        seg = xm_o[st : st + cnt]
                        if float(np.ptp(seg)) <= 1e-9:
                            frz[u_d] = True
                        else:
                            arr[u_d] = float(np.mean(seg))
        arr[d_close_ms < raw_start_ms] = np.nan
        frz[d_close_ms < raw_start_ms] = False
        out_val[v] = arr
        out_frz[v] = frz
    return out_val, out_frz


def _ingest_metrics_1d(ctx, sym, metric_name, close_ms, shift_ms, min_cid, n_days, day_has_close_bar, raw_start_ms, d_close_ms):
    arr = np.full(n_days, np.nan, dtype=np.float64)
    frz = np.zeros(n_days, dtype=bool)
    m_df = ctx.metric(metric_name)
    if m_df is not None and sym in m_df.columns:
        ser = m_df[sym].reindex(ctx.index)
        vals = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        raw_nn = ser.notna().to_numpy(dtype=bool, na_value=False)
        d_idx = (_day_cid(close_ms, shift_ms) - min_cid).astype(np.int64)
        in_r = (d_idx >= 0) & (d_idx < n_days)
        corrupt = raw_nn & (~np.isfinite(vals) | (vals < 0.0))
        corrupt_1d = np.bincount(d_idx[in_r & corrupt].astype(np.int64, copy=False), minlength=n_days)
        non_null = in_r & np.isfinite(vals)
        valid_r = non_null & (vals > 0.0) & (vals <= 1000.0)
        tot_1d = np.bincount(d_idx[non_null].astype(np.int64, copy=False), minlength=n_days)
        anom_1d = np.bincount(d_idx[non_null & (~valid_r)].astype(np.int64, copy=False), minlength=n_days)
        if np.any(valid_r):
            dv = d_idx[valid_r]
            lv = np.log(vals[valid_r])
            ord_d = np.argsort(dv, kind="mergesort")
            dv_o, lv_o = dv[ord_d], lv[ord_d]
            uniq_d, starts, counts = np.unique(dv_o, return_index=True, return_counts=True)
            for u_d, st, cnt in zip(uniq_d, starts, counts):
                if (
                    day_has_close_bar[u_d]
                    and corrupt_1d[u_d] == 0
                    and tot_1d[u_d] > 0
                    and anom_1d[u_d] <= 0.10 * tot_1d[u_d]
                    and cnt >= 6
                ):
                    seg = lv_o[st : st + cnt]
                    if len(np.unique(np.round(seg, 12))) < 3:
                        frz[u_d] = True
                    else:
                        arr[u_d] = float(np.mean(seg))
    arr[d_close_ms < raw_start_ms] = np.nan
    frz[d_close_ms < raw_start_ms] = False
    return arr, frz


def _std_mad_safe(x_ext, x_ref, min_valid, use_median=True, zero_floor_tol=1e-9, scale_inv=False):
    v = x_ref[np.isfinite(x_ref)]
    if len(v) < min_valid:
        return False, None
    sd = float(np.std(v, ddof=1))
    if scale_inv:
        med_abs = float(np.median(np.abs(v)))
        if med_abs <= 1e-30 or sd <= 1e-12 * med_abs:
            return False, None
    else:
        if sd <= zero_floor_tol:
            return False, None
    if use_median:
        med = float(np.median(v))
        mad = float(np.median(np.abs(v - med)))
    else:
        med = 0.0
        mad = float(np.median(np.abs(v)))
    sc = max(1.4826 * mad, 0.5 * sd)
    if sc <= 1e-30:
        return False, None
    return True, (x_ext - med) / sc


def _eval_daily_signal(d, cfg, dir_val, dir_frz, gate_val, gate_frz, r_1d, d_close_ms, mean_start_ms):
    H = cfg["H"]
    eval_d = d - cfg["delay_days"]
    w0 = eval_d - 89
    we0 = w0 - 3 * H
    w180_0 = eval_d - 179
    if eval_d < 0 or we0 < 0 or w180_0 < 0:
        return False, False, np.nan

    venues = cfg["venues"]
    min_v = cfg["min_v"]
    gate_mode = cfg["gate_mode"]
    dir_source = cfg["dir_source"]
    is_scale_inv = dir_source == "kl_ret_1d"
    dir_sign = -1.0 if dir_source == "hb_wall" else 1.0
    sign_mult = cfg["sign_mult"]
    trail_len = max(2 * H, 4)

    z_rvol_ext = None
    if gate_mode == "rvol":
        rv_180 = gate_val["_sym"][w180_0 : eval_d + 1]
        rf_180 = gate_frz["_sym"][w180_0 : eval_d + 1]
        rv_wd = (
            (np.isfinite(gate_val["_sym"][eval_d]) or bool(gate_frz["_sym"][eval_d]))
            and int(np.sum(np.isfinite(rv_180) | rf_180)) >= 90
        )
        if not rv_wd:
            return False, False, np.nan
        if bool(gate_frz["_sym"][eval_d]) or not np.isfinite(gate_val["_sym"][eval_d]):
            return True, True, np.nan
        tr_rv = gate_val["_sym"][max(0, eval_d - trail_len + 1) : eval_d + 1]
        tr_rv_f = tr_rv[np.isfinite(tr_rv)]
        if len(tr_rv_f) >= 2 and float(np.ptp(tr_rv_f)) <= 1e-12:
            return True, True, np.nan
        ok_rv, z_rv = _std_mad_safe(
            gate_val["_sym"][we0 : eval_d + 1],
            rv_180,
            min_valid=90,
            use_median=True,
            zero_floor_tol=1e-9,
            scale_inv=False,
        )
        if not ok_rv:
            return True, True, np.nan
        z_rvol_ext = np.clip(z_rv, -3.0, 3.0)

    j_wd, j_live = [], []
    phi_map, zg_map = {}, {}

    for v in venues:
        rv = dir_val[v]
        fv = dir_frz[v]
        raw_90 = rv[w0 : eval_d + 1]
        frz_90 = fv[w0 : eval_d + 1]

        if gate_mode in ("spread", "calm_complement"):
            gv = gate_val[v]
            gfrz = gate_frz[v]
            g_180 = gv[w180_0 : eval_d + 1]
            gf_180 = gfrz[w180_0 : eval_d + 1]
            g_90 = gv[w0 : eval_d + 1]
            gf_90 = gfrz[w0 : eval_d + 1]
            g_eval_wd = np.isfinite(gv[eval_d]) or bool(gfrz[eval_d])
            g_180_cnt = int(np.sum(np.isfinite(g_180) | gf_180))
            g_90_wd_mask = np.isfinite(g_90) | gf_90
        elif gate_mode == "rvol":
            g_eval_wd = True
            g_180_cnt = 90
            g_90_wd_mask = np.isfinite(gate_val["_sym"][w0 : eval_d + 1]) | gate_frz["_sym"][w0 : eval_d + 1]
        else:
            g_eval_wd = True
            g_180_cnt = 90
            g_90_wd_mask = np.ones(90, dtype=bool)

        if cfg["orth_ret"]:
            r90 = r_1d[w0 : eval_d + 1]
            d_eval_wd = (np.isfinite(rv[eval_d]) or bool(fv[eval_d])) and np.isfinite(r_1d[eval_d])
            d_90_wd_mask = (np.isfinite(raw_90) | frz_90) & np.isfinite(r90)
        else:
            d_eval_wd = np.isfinite(rv[eval_d]) or bool(fv[eval_d])
            d_90_wd_mask = np.isfinite(raw_90) | frz_90

        if not (d_eval_wd and g_eval_wd and g_180_cnt >= 90 and int(np.sum(d_90_wd_mask & g_90_wd_mask)) >= 45):
            continue
        j_wd.append(v)

        if bool(fv[eval_d]) or not np.isfinite(rv[eval_d]):
            continue
        v90_f = raw_90[np.isfinite(raw_90)]
        if len(v90_f) < 45:
            continue
        tr_raw = rv[max(0, eval_d - trail_len + 1) : eval_d + 1]
        tr_fin = tr_raw[np.isfinite(tr_raw)]
        if is_scale_inv:
            med_abs_raw = float(np.median(np.abs(v90_f)))
            if med_abs_raw <= 1e-30:
                continue
            tol_r = 1e-12 * med_abs_raw
        else:
            tol_r = 1e-9
        if len(tr_fin) >= 2 and float(np.ptp(tr_fin)) <= tol_r:
            continue

        if cfg["orth_ret"]:
            j_fin = np.isfinite(raw_90) & np.isfinite(r90)
            if int(np.sum(j_fin)) < 45:
                continue
            xj = raw_90[j_fin]
            rj = r90[j_fin]
            if float(np.std(xj, ddof=1)) <= 1e-9:
                continue
            ok_r, z_r_ext = _std_mad_safe(r_1d[we0 : eval_d + 1], rj, min_valid=45, use_median=False, scale_inv=True)
            if not ok_r:
                continue
            u_r_ext = np.tanh(z_r_ext / 2.0)
            uj = u_r_ext[3 * H :][j_fin]
            var_u = float(np.var(uj, ddof=1))
            if var_u <= 1e-10:
                continue
            beta_u = float(np.cov(xj, uj, ddof=1)[0, 1]) / var_u
            mu_x = float(np.mean(xj))
            mu_u = float(np.mean(uj))
            x_ext = (rv[we0 : eval_d + 1] - mu_x) - beta_u * (u_r_ext - mu_u)
            ok_d, z_d = _std_mad_safe(
                x_ext,
                x_ext[3 * H :],
                min_valid=45,
                use_median=True,
                zero_floor_tol=1e-9,
                scale_inv=False,
            )
        else:
            ok_d, z_d = _std_mad_safe(
                rv[we0 : eval_d + 1],
                raw_90,
                min_valid=45,
                use_median=cfg["center_wall"],
                zero_floor_tol=1e-9,
                scale_inv=is_scale_inv,
            )
        if not ok_d:
            continue
        phi_v = sign_mult * dir_sign * np.tanh(z_d / 2.0)

        if gate_mode in ("spread", "calm_complement"):
            if bool(gfrz[eval_d]) or not np.isfinite(gv[eval_d]):
                continue
            g180_f = g_180[np.isfinite(g_180)]
            if len(g180_f) < 90:
                continue
            tr_g = gv[max(0, eval_d - trail_len + 1) : eval_d + 1]
            tr_gf = tr_g[np.isfinite(tr_g)]
            elev_stuck = (
                (len(tr_gf) >= 2)
                and (float(np.ptp(tr_gf)) <= 1e-12)
                and (float(gv[eval_d]) > float(np.min(g180_f)) + 1e-9)
            )
            if elev_stuck:
                continue
            ok_g, z_g = _std_mad_safe(
                gv[we0 : eval_d + 1],
                g_180,
                min_valid=90,
                use_median=True,
                zero_floor_tol=1e-9,
                scale_inv=False,
            )
            if not ok_g:
                continue
            zg_v = np.clip(z_g, -3.0, 3.0)
        elif gate_mode == "rvol":
            zg_v = z_rvol_ext
        else:
            zg_v = None

        j_live.append(v)
        phi_map[v] = phi_v
        zg_map[v] = zg_v

    if len(j_wd) < min_v:
        return False, False, np.nan
    if len(j_live) < min_v:
        return True, True, np.nan

    g_ker = 0.5 ** (np.arange(3 * H + 1, dtype=np.float64) / float(H))
    w_tot = float(g_ker.sum())
    w90_close = d_close_ms[w0 : eval_d + 1]

    def _eval_subset(sub_venues):
        phi_stack = np.vstack([phi_map[v] for v in sub_venues])
        hom = np.all(np.isfinite(phi_stack), axis=0)
        if gate_mode != "none":
            zg_stack = np.vstack([zg_map[v] for v in sub_venues])
            hom = hom & np.all(np.isfinite(zg_stack), axis=0)
        q_ext = np.full(phi_stack.shape[1], np.nan, dtype=np.float64)
        if np.any(hom):
            phi_p = np.mean(phi_stack[:, hom], axis=0)
            if gate_mode == "none":
                q_ext[hom] = phi_p
            else:
                zg_p = np.mean(zg_stack[:, hom], axis=0)
                wg = 1.0 / (1.0 + np.exp(-2.5 * (zg_p - 1.00)))
                if gate_mode == "calm_complement":
                    wg = 1.0 - wg
                q_ext[hom] = phi_p * wg
        vq = np.isfinite(q_ext)
        num = np.convolve(np.where(vq, q_ext, 0.0), g_ker, mode="valid")
        den = np.convolve(vq.astype(np.float64), g_ker, mode="valid")
        m90 = np.where(
            vq[3 * H :] & (den >= 0.50 * w_tot) & (w90_close >= mean_start_ms),
            num / np.where(den > 0.0, den, 1.0),
            np.nan,
        )
        m_fin = m90[np.isfinite(m90)]
        ok_m = bool(np.isfinite(m90[-1])) and (len(m_fin) >= 45)
        return ok_m, q_ext, m90, m_fin

    ok_m, q_ext, m90, m_fin = _eval_subset(j_live)
    if (not ok_m) and len(j_live) == 2 and min_v == 1:
        best = None
        for v in j_live:
            ok_v, q_v, m_v, mf_v = _eval_subset([v])
            if ok_v:
                rank_key = (-len(mf_v), venues.index(v))
                if best is None or rank_key < best[0]:
                    best = (rank_key, ok_v, q_v, m_v, mf_v)
        if best is not None:
            _, ok_m, q_ext, m90, m_fin = best

    if not ok_m:
        return False, False, np.nan

    tr_q = q_ext[-trail_len:]
    tr_q = tr_q[np.isfinite(tr_q)]
    stuck_q = (len(tr_q) >= 2) and (float(np.ptp(tr_q)) <= 1e-12) and (float(np.max(np.abs(tr_q))) > 1e-12)
    if float(np.std(m_fin, ddof=1)) <= 1e-9 or stuck_q:
        return True, True, np.nan

    rms_m = math.sqrt(float(np.mean(m_fin ** 2)))
    floor_m = 0.04 / math.sqrt(float(H) / 3.0)
    z_m = float(m90[-1]) / max(rms_m, floor_m)
    return True, False, z_m


def target_weights(ctx, params):
    if not isinstance(params, dict) or "profile" not in params or params["profile"] not in PROFILES:
        raise ValueError(f"Unknown or missing profile: {params!r}")
    cfg = PROFILES[params["profile"]]
    shift_ms = cfg["shift_h"] * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    max_hold_ms = (3 + cfg["delay_days"]) * DAY_MS

    open_ms = _index_open_ms(ctx.index)
    close_ms = open_ms + BAR_MS
    n_bars = len(close_ms)
    active_symbols = [s for s in SYMBOLS if s in ctx.close.columns]
    weights = pd.DataFrame(0.0, index=ctx.index, columns=active_symbols, dtype=np.float64)
    if n_bars == 0 or not active_symbols:
        return weights

    min_close, max_close = int(close_ms[0]), int(close_ms[-1])
    n_dense_h = (max_close - min_close) // BAR_MS + 1
    min_cid = int(_day_cid(min_close, shift_ms))
    max_cid = int(_day_cid(max_close, shift_ms))
    n_days = max_cid - min_cid + 1
    d_close_ms = (np.arange(min_cid, max_cid + 1, dtype=np.int64) * DAY_MS) + shift_ms
    close_set = set(int(x) for x in close_ms)
    day_has_close_bar = np.array([int(x) in close_set for x in d_close_ms], dtype=bool)

    df_sp = (
        _filter_variant(ctx.hyblock("hb_bid_ask_spread"), "quote")
        if cfg["gate_mode"] in ("spread", "calm_complement")
        else None
    )
    df_ba = (
        _filter_variant(ctx.hyblock("hb_bid_ask"), cfg["band"])
        if cfg["dir_source"] == "hb_wall"
        else None
    )

    for sym in active_symbols:
        px_raw = pd.to_numeric(ctx.close[sym], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        px_raw = np.where(np.isfinite(px_raw) & (px_raw > 0.0), px_raw, np.nan)
        px_dense = np.full(n_dense_h, np.nan, dtype=np.float64)
        h_idx_arr = np.full(n_bars, -1, dtype=np.int64)
        aligned_h = ((close_ms - min_close) % BAR_MS) == 0
        h_idx_arr[aligned_h] = (close_ms[aligned_h] - min_close) // BAR_MS
        valid_h = aligned_h & np.isfinite(px_raw)
        px_dense[h_idx_arr[valid_h]] = px_raw[valid_h]

        r_1h = np.full(n_dense_h, np.nan, dtype=np.float64)
        if n_dense_h > 1:
            ok_r = np.isfinite(px_dense[1:]) & np.isfinite(px_dense[:-1])
            lr = np.full(n_dense_h - 1, np.nan, dtype=np.float64)
            lr[ok_r] = np.log(px_dense[1:][ok_r] / px_dense[:-1][ok_r])
            lr = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
            r_1h[1:] = lr

        r1h_s = pd.Series(r_1h)
        s2 = r1h_s.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * math.sqrt(8760.0)
        s20 = r1h_s.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * math.sqrt(8760.0)
        sigma_eff_1h = np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)

        r_1d = np.full(n_days, np.nan, dtype=np.float64)
        s_rv = np.full(n_days, np.nan, dtype=np.float64)
        rv_frz = np.zeros(n_days, dtype=bool)
        for d in range(n_days):
            if not day_has_close_bar[d]:
                continue
            dc = int(d_close_ms[d])
            ds = dc - DAY_MS
            if (dc - min_close) % BAR_MS != 0:
                continue
            hc = (dc - min_close) // BAR_MS
            hs = (ds - min_close) // BAR_MS
            if 0 <= hc < n_dense_h and 0 <= hs < n_dense_h and np.isfinite(px_dense[hc]) and np.isfinite(px_dense[hs]):
                val_r = math.log(px_dense[hc] / px_dense[hs])
                if abs(val_r) <= 1.0:
                    r_1d[d] = val_r
            lo_h = max(0, hs + 1)
            hi_h = min(n_dense_h - 1, hc)
            if hi_h >= lo_h:
                seg = r_1h[lo_h : hi_h + 1]
                sf = seg[np.isfinite(seg)]
                if len(sf) >= 12:
                    rv_val = math.sqrt(float(np.mean(sf ** 2)))
                    if rv_val <= 1e-12:
                        rv_frz[d] = True
                    else:
                        s_rv[d] = math.log(rv_val)
        r_1d[d_close_ms < raw_start_ms] = np.nan
        s_rv[d_close_ms < raw_start_ms] = np.nan
        rv_frz[d_close_ms < raw_start_ms] = False

        if cfg["dir_source"] == "hb_wall":
            dir_val, dir_frz = _ingest_book(
                df_ba,
                sym,
                cfg["venues"],
                cfg["band"],
                close_ms,
                shift_ms,
                min_cid,
                n_days,
                day_has_close_bar,
                raw_start_ms,
                d_close_ms,
                variant_filtered=True,
            )
        elif cfg["dir_source"] == "kl_ret_1d":
            dir_val, dir_frz = {"_sym": r_1d}, {"_sym": np.zeros(n_days, dtype=bool)}
        else:
            mv, mf = _ingest_metrics_1d(
                ctx,
                sym,
                "taker_buy_sell_ratio",
                close_ms,
                shift_ms,
                min_cid,
                n_days,
                day_has_close_bar,
                raw_start_ms,
                d_close_ms,
            )
            dir_val, dir_frz = {"_sym": mv}, {"_sym": mf}

        if cfg["gate_mode"] in ("spread", "calm_complement"):
            gate_val = _ingest_spread(
                df_sp,
                sym,
                cfg["venues"],
                cfg["sp_col"],
                cfg["price_norm_spread"],
                px_raw,
                close_ms,
                shift_ms,
                min_cid,
                n_days,
                day_has_close_bar,
                raw_start_ms,
                d_close_ms,
                variant_filtered=True,
            )
            gate_frz = {v: np.zeros(n_days, dtype=bool) for v in cfg["venues"]}
        elif cfg["gate_mode"] == "rvol":
            gate_val, gate_frz = {"_sym": s_rv}, {"_sym": rv_frz}
        else:
            gate_val, gate_frz = {}, {}

        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        w_out = np.zeros(n_bars, dtype=np.float64)

        for i in range(n_bars):
            bar_close = int(close_ms[i])
            hi = int(h_idx_arr[i])
            if not np.isfinite(px_raw[i]) or hi < 0:
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                w_out[i] = 0.0
                continue

            flushed_outage = False
            changed_bar = False
            if dir_state != 0 and (last_valid_dec_ts is None or (bar_close - last_valid_dec_ts) > max_hold_ms):
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                flushed_outage = True
                changed_bar = True

            if ((bar_close - shift_ms) % DAY_MS == 0) and (bar_close >= active_start_ms) and (not flushed_outage):
                p_seg = px_dense[max(0, hi - 23) : hi + 1]
                pv = p_seg[np.isfinite(p_seg)]
                price_flat_24h = len(pv) >= 2 and (
                    float(np.median(pv)) <= 1e-30 or float(np.ptp(pv)) <= 1e-12 * float(np.median(pv))
                )
                if price_flat_24h:
                    if dir_state != 0:
                        dir_state, locked_w, locked_sigma, changed_bar = 0, 0.0, np.nan, True
                    last_valid_dec_ts = None
                else:
                    d_cur = int(_day_cid(bar_close, shift_ms)) - min_cid
                    sig_valid, flat_db, z_m = _eval_daily_signal(
                        d_cur, cfg, dir_val, dir_frz, gate_val, gate_frz, r_1d, d_close_ms, mean_start_ms
                    )
                    if sig_valid:
                        last_valid_dec_ts = bar_close
                        if flat_db:
                            if dir_state != 0:
                                dir_state, locked_w, locked_sigma, changed_bar = 0, 0.0, np.nan, True
                        else:
                            s_eff = float(sigma_eff_1h[hi])
                            want_long = z_m >= 1.00
                            want_short = z_m <= -1.00
                            if dir_state == 0:
                                if want_long and np.isfinite(s_eff):
                                    eff = max(s_eff, 0.15)
                                    dir_state, locked_w, locked_sigma, changed_bar = 1, min(0.175, 0.06 / eff), eff, True
                                elif want_short and np.isfinite(s_eff):
                                    eff = max(s_eff, 0.15)
                                    dir_state, locked_w, locked_sigma, changed_bar = -1, min(0.175, 0.06 / eff), eff, True
                            elif dir_state == 1:
                                if want_short:
                                    if np.isfinite(s_eff):
                                        eff = max(s_eff, 0.15)
                                        dir_state, locked_w, locked_sigma = -1, min(0.175, 0.06 / eff), eff
                                    else:
                                        dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                                    changed_bar = True
                                elif z_m <= 0.25:
                                    dir_state, locked_w, locked_sigma, changed_bar = 0, 0.0, np.nan, True
                            else:
                                if want_long:
                                    if np.isfinite(s_eff):
                                        eff = max(s_eff, 0.15)
                                        dir_state, locked_w, locked_sigma = 1, min(0.175, 0.06 / eff), eff
                                    else:
                                        dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                                    changed_bar = True
                                elif z_m >= -0.25:
                                    dir_state, locked_w, locked_sigma, changed_bar = 0, 0.0, np.nan, True

            if dir_state != 0 and (last_valid_dec_ts is None or (bar_close - last_valid_dec_ts) >= max_hold_ms):
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                changed_bar = True

            if dir_state != 0 and (not changed_bar):
                s_eff = float(sigma_eff_1h[hi])
                if np.isfinite(s_eff):
                    eff_now = max(s_eff, 0.15)
                    if eff_now >= 1.50 * locked_sigma:
                        locked_w = min(locked_w, min(0.175, 0.06 / eff_now), locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now

            w_val = float(dir_state) * locked_w
            if cfg["leg_mode"] == "long_only":
                w_val = max(w_val, 0.0)
            elif cfg["leg_mode"] == "short_only":
                w_val = min(w_val, 0.0)
            w_out[i] = w_val
        weights[sym] = w_out

    gross = weights.abs().sum(axis=1)
    over = gross > 1.0
    if bool(over.any()):
        weights.loc[over] = weights.loc[over].div(gross.loc[over], axis=0)
    return weights
