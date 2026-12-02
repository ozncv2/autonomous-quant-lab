import numpy as np
import pandas as pd
from lab.harness.api import on_bars

TIMEFRAME = "1h"
BAR_MS = 3600000
BLOCK_MS = 28800000
RAW_START_TS = 1700956800000
SMOOTH_START_TS = 1701820800000
ACTIVE_START_TS = 1707091200000

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DATASETS = [
    "hb_bid_ask@binance_spot",
    "hb_bid_ask@binance_perp_stable",
    "hb_bid_ask@okx_perp_coin",
    "hb_bid_ask_spread@binance_spot",
    "hb_bid_ask_spread@binance_perp_stable",
    "hb_bid_ask_spread@okx_perp_coin",
]

VENUE_SETS = {
    "core3": ["binance_spot", "binance_perp_stable", "okx_perp_coin"],
    "binance_spot_only": ["binance_spot"],
    "binance_perp_only": ["binance_perp_stable"],
    "okx_coin_only": ["okx_perp_coin"],
    "klines": [],
}

BAND_MAP = {
    "d1_d10": ("depth_1", "depth_10"),
    "d2_d20": ("depth_2", "depth_20"),
    "none": ("", ""),
}

PROFILE_MAP = {
    "p01": (21, "a_norm", "both", "d1_d10", "core3", 1.0, 0),
    "p02": (15, "a_norm", "both", "d1_d10", "core3", 1.0, 0),
    "p03": (30, "a_norm", "both", "d1_d10", "core3", 1.0, 0),
    "p04": (21, "a_norm", "none", "d1_d10", "core3", 1.0, 0),
    "p05": (15, "a_norm", "none", "d1_d10", "core3", 1.0, 0),
    "p06": (30, "a_norm", "none", "d1_d10", "core3", 1.0, 0),
    "p07": (21, "kl_ret", "none", "none", "klines", 1.0, 0),
    "p08": (15, "kl_ret", "none", "none", "klines", 1.0, 0),
    "p09": (30, "kl_ret", "none", "none", "klines", 1.0, 0),
    "p10": (21, "kl_ret", "rvol", "none", "klines", 1.0, 0),
    "p11": (21, "r_near", "both", "d1_d10", "core3", 1.0, 0),
    "p12": (21, "r_outer", "both", "d1_d10", "core3", 1.0, 0),
    "p13": (21, "a_norm", "spread_level", "d1_d10", "core3", 1.0, 0),
    "p14": (21, "a_norm", "hollow", "d1_d10", "core3", 1.0, 0),
    "p15": (21, "a_norm", "burst", "d1_d10", "core3", 1.0, 0),
    "p16": (21, "a_norm", "both", "d1_d10", "binance_spot_only", 1.0, 0),
    "p17": (21, "a_norm", "both", "d1_d10", "binance_perp_only", 1.0, 0),
    "p18": (21, "a_norm", "both", "d1_d10", "okx_coin_only", 1.0, 0),
    "p19": (21, "a_norm", "both", "d2_d20", "core3", 1.0, 0),
    "p20": (21, "a_norm", "both", "d1_d10", "core3", -1.0, 0),
    "p21": (21, "a_norm", "both", "d1_d10", "core3", 1.0, 1),
}


def _causal_same_block_filter(df, bar_close_ts, bar_cid):
    if df.empty:
        return df
    avail = df["available_ts"].to_numpy(dtype=np.int64)
    n_bars = len(bar_close_ts)
    idx = np.searchsorted(bar_close_ts, avail, side="left")
    in_range = idx < n_bars
    if not np.any(in_range):
        return df.loc[in_range]
    row_cid = (avail[in_range] - 1) // BLOCK_MS + 1
    mapped_cid = bar_cid[idx[in_range]]
    keep = np.zeros(len(df), dtype=bool)
    keep[in_range] = row_cid == mapped_cid
    return df.loc[keep]


def _agg_to_8h(ctx, sym, df_filt, col, bar_c_idx, n_cycles):
    out = np.zeros(n_cycles, dtype=np.float64)
    if df_filt.empty:
        return out
    res = on_bars(ctx, df_filt, col, "sum")
    if isinstance(res, pd.DataFrame):
        if sym not in res.columns:
            return out
        arr1h = res[sym].to_numpy(dtype=np.float64)
    else:
        arr1h = np.asarray(res, dtype=np.float64)
    arr1h = np.nan_to_num(arr1h, nan=0.0, posinf=0.0, neginf=0.0)
    np.add.at(out, bar_c_idx, arr1h)
    return out


def _sort_dedup_last_2(ts, avail, v1, v2):
    m = len(avail)
    if m == 0:
        empty_i = np.empty(0, dtype=np.int64)
        empty_f = np.empty(0, dtype=np.float64)
        return empty_i, empty_f, empty_f
    order = np.lexsort((ts, avail))
    avail_s = avail[order]
    v1_s = v1[order]
    v2_s = v2[order]
    if m == 1:
        return avail_s, v1_s, v2_s
    keep = np.ones(m, dtype=bool)
    keep[0 : m - 1] = avail_s[0 : m - 1] != avail_s[1:m]
    return avail_s[keep], v1_s[keep], v2_s[keep]


def _compute_klines_vol(open_ts, close_arr):
    valid_close = np.isfinite(close_arr) & (close_arr > 0.0)
    hid_all = open_ts // BAR_MS
    hid_min = int(hid_all[0])
    hid_max = int(hid_all[len(hid_all) - 1])
    n_hours = hid_max - hid_min + 1
    bar_h_idx = (hid_all - hid_min).astype(np.int64)

    p_hour = np.full(n_hours, np.nan, dtype=np.float64)
    p_hour[bar_h_idx] = np.where(valid_close, close_arr, np.nan)

    ret_1h = np.full(n_hours, np.nan, dtype=np.float64)
    if n_hours > 1:
        p_prev = p_hour[0 : n_hours - 1]
        p_curr = p_hour[1:n_hours]
        both_ok = np.isfinite(p_prev) & (p_prev > 0.0) & np.isfinite(p_curr) & (p_curr > 0.0)
        ret_slice = np.full(n_hours - 1, np.nan, dtype=np.float64)
        ret_slice[both_ok] = np.log(p_curr[both_ok] / p_prev[both_ok])
        ret_1h[1:n_hours] = ret_slice

    s_ret = pd.Series(ret_1h, dtype="float64")
    ann = np.sqrt(8760.0)
    sigma_5d_h = s_ret.rolling(window=120, min_periods=60).std(ddof=1).to_numpy(dtype=np.float64) * ann
    sigma_20d_h = s_ret.rolling(window=480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann

    sigma_5d_bar = sigma_5d_h[bar_h_idx]
    sigma_20d_bar = sigma_20d_h[bar_h_idx]
    both_sig = np.isfinite(sigma_5d_bar) & np.isfinite(sigma_20d_bar)
    sigma_eff_bar = np.where(both_sig, np.maximum(sigma_5d_bar, sigma_20d_bar), np.nan)
    return valid_close, sigma_5d_bar, sigma_20d_bar, sigma_eff_bar


def _compute_venue_ba_8h(
    ctx,
    sym,
    sub_ba,
    near_var,
    deep_var,
    dir_mode,
    need_h,
    close_ts,
    bar_cid,
    bar_c_idx,
    block_has_close_bar,
    n_cycles,
):
    zeros = np.zeros(n_cycles, dtype=np.float64)
    nans = np.full(n_cycles, np.nan, dtype=np.float64)
    false_arr = np.zeros(n_cycles, dtype=bool)
    if sub_ba is None or sub_ba.empty:
        return false_arr, nans, nans
    filt = _causal_same_block_filter(sub_ba, close_ts, bar_cid)
    if filt.empty:
        return false_arr, nans, nans

    bid_raw = filt["bid"].to_numpy(dtype=np.float64, na_value=np.nan)
    ask_raw = filt["ask"].to_numpy(dtype=np.float64, na_value=np.nan)
    avail_all = filt["available_ts"].to_numpy(dtype=np.int64)
    ts_all = filt["ts"].to_numpy(dtype=np.int64)
    var_all = filt["variant"].to_numpy(dtype=object)

    bid_notna = ~np.isnan(bid_raw)
    ask_notna = ~np.isnan(ask_raw)
    corrupt_mask = (bid_notna & (~np.isfinite(bid_raw) | (bid_raw < 0.0))) | (
        ask_notna & (~np.isfinite(ask_raw) | (ask_raw < 0.0))
    )
    if np.any(corrupt_mask):
        c_cnt = int(np.sum(corrupt_mask))
        df_corr = pd.DataFrame(
            {
                "symbol": np.full(c_cnt, sym, dtype=object),
                "available_ts": avail_all[corrupt_mask],
                "_flag": np.ones(c_cnt, dtype=np.float64),
            }
        )
        corrupt_ba_8h = _agg_to_8h(ctx, sym, df_corr, "_flag", bar_c_idx, n_cycles)
    else:
        corrupt_ba_8h = zeros

    clean_mask = np.isfinite(bid_raw) & np.isfinite(ask_raw) & (bid_raw >= 0.0) & (ask_raw >= 0.0)
    near_mask = clean_mask & (var_all == near_var)
    deep_mask = clean_mask & (var_all == deep_var)

    if (not np.any(near_mask)) or (not np.any(deep_mask)):
        return false_arr, nans, nans

    near_avail, near_bid, near_ask = _sort_dedup_last_2(
        ts_all[near_mask], avail_all[near_mask], bid_raw[near_mask], ask_raw[near_mask]
    )
    deep_avail, deep_bid, deep_ask = _sort_dedup_last_2(
        ts_all[deep_mask], avail_all[deep_mask], bid_raw[deep_mask], ask_raw[deep_mask]
    )

    common_ts, idx_n, idx_d = np.intersect1d(
        near_avail, deep_avail, assume_unique=True, return_indices=True
    )
    if len(common_ts) == 0:
        return false_arr, nans, nans

    b1 = near_bid[idx_n]
    a1 = near_ask[idx_n]
    b10 = deep_bid[idx_d]
    a10 = deep_ask[idx_d]

    pos_deep = (b10 > 0.0) & (a10 > 0.0)
    if not np.any(pos_deep):
        return false_arr, nans, nans

    ts_p = common_ts[pos_deep]
    b1 = b1[pos_deep]
    a1 = a1[pos_deep]
    b10 = b10[pos_deep]
    a10 = a10[pos_deep]

    anom = (b1 > b10 * 1.02) | (a1 > a10 * 1.02)
    if np.any(anom):
        a_cnt = int(np.sum(anom))
        df_anom = pd.DataFrame(
            {
                "symbol": np.full(a_cnt, sym, dtype=object),
                "available_ts": ts_p[anom],
                "_flag": np.ones(a_cnt, dtype=np.float64),
            }
        )
        anom_ba_8h = _agg_to_8h(ctx, sym, df_anom, "_flag", bar_c_idx, n_cycles)
    else:
        anom_ba_8h = zeros

    valid = ~anom
    if not np.any(valid):
        return false_arr, nans, nans

    ts_v = ts_p[valid]
    b1_v = b1[valid]
    a1_v = a1[valid]
    b10_v = b10[valid]
    a10_v = a10[valid]

    if dir_mode == "a_norm":
        c_bid = np.clip(b1_v / b10_v, 0.0, 1.0)
        c_ask = np.clip(a1_v / a10_v, 0.0, 1.0)
        c_sum = c_bid + c_ask
        dir_min = np.where(c_sum > 0.0, (c_bid - c_ask) / np.where(c_sum > 0.0, c_sum, 1.0), 0.0)
    elif dir_mode == "r_near":
        s1 = b1_v + a1_v
        dir_min = np.where(s1 > 0.0, (b1_v - a1_v) / np.where(s1 > 0.0, s1, 1.0), 0.0)
    else:
        dir_min = -(b10_v - a10_v) / (b10_v + a10_v)

    v_cnt = len(ts_v)
    df_data = {
        "symbol": np.full(v_cnt, sym, dtype=object),
        "available_ts": ts_v,
        "dir_val": dir_min,
        "_one": np.ones(v_cnt, dtype=np.float64),
    }
    if need_h:
        df_data["h_val"] = -np.clip((b1_v + a1_v) / (b10_v + a10_v), 0.0, 1.0)
    df_v = pd.DataFrame(df_data)

    sum_dir = _agg_to_8h(ctx, sym, df_v, "dir_val", bar_c_idx, n_cycles)
    valid_ba_8h = _agg_to_8h(ctx, sym, df_v, "_one", bar_c_idx, n_cycles)

    healthy_ba = (
        block_has_close_bar
        & (corrupt_ba_8h == 0.0)
        & (valid_ba_8h >= 240.0)
        & (anom_ba_8h <= 0.10 * (valid_ba_8h + anom_ba_8h))
    )
    safe_cnt = np.where(valid_ba_8h > 0.0, valid_ba_8h, 1.0)
    a_8h = np.where(healthy_ba, sum_dir / safe_cnt, np.nan)
    if need_h:
        sum_h = _agg_to_8h(ctx, sym, df_v, "h_val", bar_c_idx, n_cycles)
        h_8h = np.where(healthy_ba, sum_h / safe_cnt, np.nan)
    else:
        h_8h = nans
    return healthy_ba, a_8h, h_8h


def _compute_venue_sp_8h(
    ctx,
    sym,
    sub_sp,
    stress_mode,
    close_ts,
    bar_cid,
    bar_c_idx,
    block_has_close_bar,
    n_cycles,
):
    zeros = np.zeros(n_cycles, dtype=np.float64)
    nans = np.full(n_cycles, np.nan, dtype=np.float64)
    false_arr = np.zeros(n_cycles, dtype=bool)
    if sub_sp is None or sub_sp.empty:
        return false_arr, nans
    filt = _causal_same_block_filter(sub_sp, close_ts, bar_cid)
    if filt.empty:
        return false_arr, nans

    avg_raw = filt["avg_spread"].to_numpy(dtype=np.float64, na_value=np.nan)
    max_raw = filt["max_spread"].to_numpy(dtype=np.float64, na_value=np.nan)
    avail_all = filt["available_ts"].to_numpy(dtype=np.int64)
    ts_all = filt["ts"].to_numpy(dtype=np.int64)

    avg_notna = ~np.isnan(avg_raw)
    max_notna = ~np.isnan(max_raw)
    corrupt_mask = (avg_notna & (~np.isfinite(avg_raw) | (avg_raw < 0.0))) | (
        max_notna & (~np.isfinite(max_raw) | (max_raw < 0.0))
    )
    if np.any(corrupt_mask):
        c_cnt = int(np.sum(corrupt_mask))
        df_corr = pd.DataFrame(
            {
                "symbol": np.full(c_cnt, sym, dtype=object),
                "available_ts": avail_all[corrupt_mask],
                "_flag": np.ones(c_cnt, dtype=np.float64),
            }
        )
        corrupt_sp_8h = _agg_to_8h(ctx, sym, df_corr, "_flag", bar_c_idx, n_cycles)
    else:
        corrupt_sp_8h = zeros

    clean_mask = np.isfinite(avg_raw) & np.isfinite(max_raw) & (avg_raw > 0.0) & (max_raw > 0.0)
    if not np.any(clean_mask):
        return false_arr, nans

    avail_c, avg_c, max_c = _sort_dedup_last_2(
        ts_all[clean_mask], avail_all[clean_mask], avg_raw[clean_mask], max_raw[clean_mask]
    )
    if len(avail_c) == 0:
        return false_arr, nans

    anom = max_c < avg_c * 0.98
    if np.any(anom):
        a_cnt = int(np.sum(anom))
        df_anom = pd.DataFrame(
            {
                "symbol": np.full(a_cnt, sym, dtype=object),
                "available_ts": avail_c[anom],
                "_flag": np.ones(a_cnt, dtype=np.float64),
            }
        )
        anom_sp_8h = _agg_to_8h(ctx, sym, df_anom, "_flag", bar_c_idx, n_cycles)
    else:
        anom_sp_8h = zeros

    valid = ~anom
    if not np.any(valid):
        return false_arr, nans

    ts_v = avail_c[valid]
    avg_v = avg_c[valid]
    max_v = max_c[valid]
    max_eff = np.maximum(max_v, avg_v)
    if stress_mode == "burst":
        s_min = np.log(max_eff / avg_v)
    else:
        s_min = np.log(0.5 * (avg_v + max_eff))

    v_cnt = len(ts_v)
    df_v = pd.DataFrame(
        {
            "symbol": np.full(v_cnt, sym, dtype=object),
            "available_ts": ts_v,
            "s_val": s_min,
            "_one": np.ones(v_cnt, dtype=np.float64),
        }
    )

    sum_s = _agg_to_8h(ctx, sym, df_v, "s_val", bar_c_idx, n_cycles)
    valid_sp_8h = _agg_to_8h(ctx, sym, df_v, "_one", bar_c_idx, n_cycles)

    healthy_sp = (
        block_has_close_bar
        & (corrupt_sp_8h == 0.0)
        & (valid_sp_8h >= 60.0)
        & (anom_sp_8h <= 0.10 * (valid_sp_8h + anom_sp_8h))
    )
    safe_cnt = np.where(valid_sp_8h > 0.0, valid_sp_8h, 1.0)
    s_8h = np.where(healthy_sp, sum_s / safe_cnt, np.nan)
    return healthy_sp, s_8h


def _smooth_hyblock(
    n_cycles,
    n_venues,
    window_l,
    need_h,
    need_sp,
    cycle_close_ts,
    joint_ok,
    raw_a,
    raw_h,
    raw_s,
):
    min_valid = (window_l + 1) // 2
    m_a = np.full((n_venues, n_cycles), np.nan, dtype=np.float64)
    m_h = np.full((n_venues, n_cycles), np.nan, dtype=np.float64) if need_h else None
    m_s = np.full((n_venues, n_cycles), np.nan, dtype=np.float64) if need_sp else None
    flat_db = np.zeros(n_cycles, dtype=bool)
    smooth_ok = np.zeros(n_cycles, dtype=bool)

    for c in range(n_cycles):
        if (not joint_ok[c]) or (cycle_close_ts[c] < SMOOTH_START_TS):
            continue
        w_start = c - window_l + 1 if c >= window_l - 1 else 0
        win_ok = joint_ok[w_start : c + 1]
        if int(np.sum(win_ok)) < min_valid:
            continue
        win_idx = w_start + np.flatnonzero(win_ok)
        is_flat = False
        for v_idx in range(n_venues):
            a_vals = raw_a[v_idx, win_idx]
            m_a[v_idx, c] = float(np.mean(a_vals))
            if float(np.max(a_vals) - np.min(a_vals)) <= 1e-12:
                is_flat = True
            if need_h:
                m_h[v_idx, c] = float(np.mean(raw_h[v_idx, win_idx]))
            if need_sp:
                m_s[v_idx, c] = float(np.mean(raw_s[v_idx, win_idx]))
        flat_db[c] = is_flat
        smooth_ok[c] = True

    return m_a, m_h, m_s, flat_db, smooth_ok


def _smooth_klines(n_cycles, window_l, need_rvol, cycle_close_ts, joint_ok, raw_r, raw_v):
    min_valid = (window_l + 1) // 2
    m_r = np.full(n_cycles, np.nan, dtype=np.float64)
    m_v = np.full(n_cycles, np.nan, dtype=np.float64) if need_rvol else None
    flat_db = np.zeros(n_cycles, dtype=bool)
    smooth_ok = np.zeros(n_cycles, dtype=bool)

    for c in range(n_cycles):
        if (not joint_ok[c]) or (cycle_close_ts[c] < SMOOTH_START_TS):
            continue
        w_start = c - window_l + 1 if c >= window_l - 1 else 0
        win_ok = joint_ok[w_start : c + 1]
        if int(np.sum(win_ok)) < min_valid:
            continue
        win_idx = w_start + np.flatnonzero(win_ok)
        r_vals = raw_r[win_idx]
        m_r[c] = float(np.mean(r_vals))
        flat_db[c] = float(np.max(r_vals) - np.min(r_vals)) <= 1e-12
        if need_rvol:
            m_v[c] = float(np.mean(raw_v[win_idx]))
        smooth_ok[c] = True

    return m_r, m_v, flat_db, smooth_ok


def _standardize_cycles(
    n_cycles,
    dir_mode,
    stress_mode,
    sign,
    smooth_ok,
    flat_db,
    m_a,
    m_h,
    m_s,
    m_r,
    m_v,
):
    u_low = np.full(n_cycles, np.nan, dtype=np.float64)
    u_high = np.full(n_cycles, np.nan, dtype=np.float64)
    u_mid = np.full(n_cycles, np.nan, dtype=np.float64)
    phi_out = np.full(n_cycles, np.nan, dtype=np.float64)
    disp_ok = np.zeros(n_cycles, dtype=bool)
    sig_valid = np.zeros(n_cycles, dtype=bool)

    is_klines = dir_mode == "kl_ret"
    n_venues = 0 if is_klines else m_a.shape[0]
    need_h = stress_mode in ("both", "hollow", "burst")
    need_sp = stress_mode in ("both", "spread_level", "burst")
    floor_s = 0.02 if stress_mode == "burst" else 0.05

    for c in range(n_cycles):
        if (not smooth_ok[c]) or flat_db[c]:
            continue
        w60_start = c - 179 if c >= 179 else 0
        w180_start = c - 539 if c >= 539 else 0
        rel180 = np.flatnonzero(smooth_ok[w180_start : c + 1])
        idx180 = w180_start + rel180
        n60 = int(np.sum(idx180 >= w60_start))
        if n60 < 90:
            continue
        n180 = len(idx180)
        off60 = n180 - n60

        if is_klines:
            mr_180 = m_r[idx180]
            med60_r = float(np.median(mr_180[off60:n180]))
            sd180_r = float(np.std(mr_180, ddof=1))
            scale_r = sd180_r if sd180_r > 0.001 else 0.001
            phi_180 = sign * np.tanh((mr_180 - med60_r) / (2.0 * scale_r))
        else:
            z_a_sum = np.zeros(n180, dtype=np.float64)
            for v_idx in range(n_venues):
                ma_180 = m_a[v_idx, idx180]
                med60_a = float(np.median(ma_180[off60:n180]))
                sd180_a = float(np.std(ma_180, ddof=1))
                scale_a = sd180_a if sd180_a > 0.01 else 0.01
                z_a_sum = z_a_sum + (ma_180 - med60_a) / scale_a
            z_a_raw = z_a_sum / float(n_venues)
            z_a = z_a_raw - float(np.median(z_a_raw[off60:n180]))
            phi_180 = sign * np.tanh(z_a / 2.0)

        if stress_mode == "none":
            g_180 = np.ones(n180, dtype=np.float64)
        elif stress_mode == "rvol":
            mv_180 = m_v[idx180]
            med180_v = float(np.median(mv_180))
            sd180_v = float(np.std(mv_180, ddof=1))
            scale_v = sd180_v if sd180_v > 0.02 else 0.02
            z_stress = (mv_180 - med180_v) / scale_v
            g_180 = 0.25 + 1.50 / (1.0 + np.exp(-np.clip(z_stress, -3.0, 3.0)))
        else:
            if need_h:
                z_h_sum = np.zeros(n180, dtype=np.float64)
                for v_idx in range(n_venues):
                    mh_180 = m_h[v_idx, idx180]
                    med180_h = float(np.median(mh_180))
                    sd180_h = float(np.std(mh_180, ddof=1))
                    scale_h = sd180_h if sd180_h > 0.01 else 0.01
                    z_h_sum = z_h_sum + (mh_180 - med180_h) / scale_h
                z_h = z_h_sum / float(n_venues)
            if need_sp:
                z_s_sum = np.zeros(n180, dtype=np.float64)
                for v_idx in range(n_venues):
                    ms_180 = m_s[v_idx, idx180]
                    med180_s = float(np.median(ms_180))
                    sd180_s = float(np.std(ms_180, ddof=1))
                    scale_s = sd180_s if sd180_s > floor_s else floor_s
                    z_s_sum = z_s_sum + (ms_180 - med180_s) / scale_s
                z_s = z_s_sum / float(n_venues)
            if stress_mode in ("both", "burst"):
                z_stress = 0.5 * z_h + 0.5 * z_s
            elif stress_mode == "spread_level":
                z_stress = z_s
            else:
                z_stress = z_h
            g_180 = 0.25 + 1.50 / (1.0 + np.exp(-np.clip(z_stress, -3.0, 3.0)))

        d_180 = phi_180 * g_180
        d_60 = d_180[off60:n180]
        d_cur = float(d_180[n180 - 1])
        phi_cur = float(phi_180[n180 - 1])

        diff = d_60 - d_cur
        n_less = int(np.sum(diff < -1e-12))
        n_greater = int(np.sum(diff > 1e-12))
        n_equal = n60 - n_less - n_greater

        u_low[c] = float(n_less) / float(n60)
        u_high[c] = float(n_greater) / float(n60)
        if n_equal == n60:
            u_mid[c] = 0.50
        else:
            u_mid[c] = (float(n_less) + 0.5 * float(n_equal)) / float(n60)

        sd60_d = float(np.std(d_60, ddof=1))
        sd180_d = float(np.std(d_180, ddof=1))
        med60_d = float(np.median(d_60))
        denom = sd60_d if sd60_d >= 0.35 * sd180_d else 0.35 * sd180_d
        disp_thresh = 0.25 * denom if 0.25 * denom >= 0.03 else 0.03
        disp_ok[c] = (denom > 1e-12) and (abs(d_cur - med60_d) >= disp_thresh)
        phi_out[c] = phi_cur
        sig_valid[c] = True

    return u_low, u_high, u_mid, phi_out, disp_ok, sig_valid


def _apply_delay(
    delay_blocks,
    n_cycles,
    u_low,
    u_high,
    u_mid,
    phi_out,
    disp_ok,
    flat_db,
    sig_valid,
):
    if delay_blocks <= 0:
        return u_low, u_high, u_mid, phi_out, disp_ok, flat_db, sig_valid
    u_low_s = np.full(n_cycles, np.nan, dtype=np.float64)
    u_high_s = np.full(n_cycles, np.nan, dtype=np.float64)
    u_mid_s = np.full(n_cycles, np.nan, dtype=np.float64)
    phi_out_s = np.full(n_cycles, np.nan, dtype=np.float64)
    disp_ok_s = np.zeros(n_cycles, dtype=bool)
    flat_db_s = np.zeros(n_cycles, dtype=bool)
    sig_valid_s = np.zeros(n_cycles, dtype=bool)
    if n_cycles > delay_blocks:
        src_end = n_cycles - delay_blocks
        u_low_s[delay_blocks:n_cycles] = u_low[0:src_end]
        u_high_s[delay_blocks:n_cycles] = u_high[0:src_end]
        u_mid_s[delay_blocks:n_cycles] = u_mid[0:src_end]
        phi_out_s[delay_blocks:n_cycles] = phi_out[0:src_end]
        disp_ok_s[delay_blocks:n_cycles] = disp_ok[0:src_end]
        flat_db_s[delay_blocks:n_cycles] = flat_db[0:src_end]
        sig_valid_s[delay_blocks:n_cycles] = sig_valid[0:src_end]
    return u_low_s, u_high_s, u_mid_s, phi_out_s, disp_ok_s, flat_db_s, sig_valid_s


def _run_state_machine(
    n_bars,
    close_ts,
    bar_c_idx,
    valid_close,
    sigma_eff_bar,
    u_low,
    u_high,
    u_mid,
    phi_out,
    disp_ok,
    flat_db,
    sig_valid,
):
    w = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_w = 0.0
    locked_sigma = np.nan
    has_valid_dec = False
    last_valid_dec_ts = 0

    for i in range(n_bars):
        if not valid_close[i]:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            w[i] = 0.0
            continue
        ts_i = int(close_ts[i])
        if ts_i < ACTIVE_START_TS:
            w[i] = 0.0
            continue
        fresh_action = False
        if ts_i % BLOCK_MS == 0:
            c = int(bar_c_idx[i])
            if flat_db[c]:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
            elif sig_valid[c]:
                has_valid_dec = True
                last_valid_dec_ts = ts_i
                long_trig = bool(disp_ok[c]) and (u_low[c] >= 0.80) and (phi_out[c] > 0.0)
                short_trig = bool(disp_ok[c]) and (u_high[c] >= 0.80) and (phi_out[c] < 0.0)
                if long_trig:
                    if dir_state != 1:
                        sig_i = float(sigma_eff_bar[i])
                        if np.isfinite(sig_i):
                            eff = sig_i if sig_i >= 0.15 else 0.15
                            dir_state = 1
                            raw_w = 0.07 / eff
                            locked_w = raw_w if raw_w <= 0.20 else 0.20
                            locked_sigma = eff
                            fresh_action = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                elif short_trig:
                    if dir_state != -1:
                        sig_i = float(sigma_eff_bar[i])
                        if np.isfinite(sig_i):
                            eff = sig_i if sig_i >= 0.15 else 0.15
                            dir_state = -1
                            raw_w = 0.07 / eff
                            locked_w = raw_w if raw_w <= 0.20 else 0.20
                            locked_sigma = eff
                            fresh_action = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                elif (dir_state == 1 and (u_mid[c] <= 0.50 or phi_out[c] <= 0.0)) or (
                    dir_state == -1 and (u_mid[c] >= 0.50 or phi_out[c] >= 0.0)
                ):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
            else:
                if dir_state != 0:
                    if (not has_valid_dec) or ((ts_i - last_valid_dec_ts) // BLOCK_MS >= 4):
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
        if dir_state != 0 and (not fresh_action):
            sig_i = float(sigma_eff_bar[i])
            if np.isfinite(sig_i):
                eff_now = sig_i if sig_i >= 0.15 else 0.15
                if eff_now >= 1.50 * locked_sigma:
                    raw_w = 0.07 / eff_now
                    w_target = raw_w if raw_w <= 0.20 else 0.20
                    w_prop = locked_w * (locked_sigma / eff_now)
                    locked_w = min(locked_w, w_target, w_prop)
                    locked_sigma = eff_now
        w[i] = float(dir_state) * locked_w

    return w


def target_weights(ctx, params):
    profile = "p01" if params is None else str(params.get("profile", "p01"))
    if profile not in PROFILE_MAP:
        raise ValueError("Unknown profile: " + profile)

    window_l, dir_mode, stress_mode, band_key, venues_key, sign, delay_blocks = PROFILE_MAP[profile]
    venues = VENUE_SETS[venues_key]
    near_var, deep_var = BAND_MAP[band_key]
    out_symbols = [s for s in SYMBOLS if s in ctx.symbols]
    n_bars = len(ctx.index)

    if n_bars == 0 or len(out_symbols) == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=out_symbols, dtype="float64")

    open_ts = ctx.index.to_numpy(dtype=np.int64)
    close_ts = ctx.bar_close_ts.to_numpy(dtype=np.int64)
    bar_cid = (close_ts - 1) // BLOCK_MS + 1
    cid_min = int(bar_cid[0])
    cid_max = int(bar_cid[n_bars - 1])
    n_cycles = cid_max - cid_min + 1
    bar_c_idx = (bar_cid - cid_min).astype(np.int64)
    cycle_close_ts = (np.arange(n_cycles, dtype=np.int64) + cid_min) * BLOCK_MS

    block_has_close_bar = np.zeros(n_cycles, dtype=bool)
    block_close_bar_idx = np.zeros(n_cycles, dtype=np.int64)
    is_block_close = close_ts == cycle_close_ts[bar_c_idx]
    close_bar_positions = np.flatnonzero(is_block_close)
    if len(close_bar_positions) > 0:
        c_pos = bar_c_idx[close_bar_positions]
        block_has_close_bar[c_pos] = True
        block_close_bar_idx[c_pos] = close_bar_positions

    need_ba = dir_mode != "kl_ret"
    need_sp = stress_mode in ("both", "spread_level", "burst")
    need_h = stress_mode in ("both", "hollow", "burst")
    need_rvol = stress_mode == "rvol"

    ba_groups = {}
    if need_ba:
        ba_raw = ctx.hyblock("hb_bid_ask")
        ba_cols = ["symbol", "ts", "available_ts", "exchange", "variant", "bid", "ask"]
        if not ba_raw.empty:
            ba_mask = (
                ba_raw["exchange"].isin(venues)
                & ba_raw["variant"].isin([near_var, deep_var])
                & ba_raw["symbol"].isin(out_symbols)
            )
            ba_sub = ba_raw.loc[ba_mask, ba_cols]
            if not ba_sub.empty:
                for grp_key, grp_df in ba_sub.groupby(["symbol", "exchange"], sort=False, observed=True):
                    ba_groups[grp_key] = grp_df

    sp_groups = {}
    if need_sp:
        sp_raw = ctx.hyblock("hb_bid_ask_spread")
        sp_cols = ["symbol", "ts", "available_ts", "exchange", "variant", "avg_spread", "max_spread"]
        if not sp_raw.empty:
            sp_mask = (
                sp_raw["exchange"].isin(venues)
                & sp_raw["variant"].isin(["quote"])
                & sp_raw["symbol"].isin(out_symbols)
            )
            sp_sub = sp_raw.loc[sp_mask, sp_cols]
            if not sp_sub.empty:
                for grp_key, grp_df in sp_sub.groupby(["symbol", "exchange"], sort=False, observed=True):
                    sp_groups[grp_key] = grp_df

    weights_by_sym = {}
    n_venues = len(venues)

    for sym in out_symbols:
        close_arr = ctx.close[sym].to_numpy(dtype=np.float64, na_value=np.nan)
        valid_close, sigma_5d_bar, sigma_20d_bar, sigma_eff_bar = _compute_klines_vol(open_ts, close_arr)

        if need_ba:
            raw_a = np.full((n_venues, n_cycles), np.nan, dtype=np.float64)
            raw_h = np.full((n_venues, n_cycles), np.nan, dtype=np.float64) if need_h else None
            raw_s = np.full((n_venues, n_cycles), np.nan, dtype=np.float64) if need_sp else None
            joint_ok = block_has_close_bar & (cycle_close_ts >= RAW_START_TS)

            for v_idx in range(n_venues):
                venue = venues[v_idx]
                sub_ba = ba_groups.pop((sym, venue), None)
                h_ba, a_8h, h_8h = _compute_venue_ba_8h(
                    ctx,
                    sym,
                    sub_ba,
                    near_var,
                    deep_var,
                    dir_mode,
                    need_h,
                    close_ts,
                    bar_cid,
                    bar_c_idx,
                    block_has_close_bar,
                    n_cycles,
                )
                raw_a[v_idx] = a_8h
                joint_ok = joint_ok & h_ba & np.isfinite(a_8h)
                if need_h:
                    raw_h[v_idx] = h_8h
                    joint_ok = joint_ok & np.isfinite(h_8h)
                if need_sp:
                    sub_sp = sp_groups.pop((sym, venue), None)
                    h_sp, s_8h = _compute_venue_sp_8h(
                        ctx,
                        sym,
                        sub_sp,
                        stress_mode,
                        close_ts,
                        bar_cid,
                        bar_c_idx,
                        block_has_close_bar,
                        n_cycles,
                    )
                    raw_s[v_idx] = s_8h
                    joint_ok = joint_ok & h_sp & np.isfinite(s_8h)

            for v_idx in range(n_venues):
                raw_a[v_idx] = np.where(joint_ok, raw_a[v_idx], np.nan)
                if need_h:
                    raw_h[v_idx] = np.where(joint_ok, raw_h[v_idx], np.nan)
                if need_sp:
                    raw_s[v_idx] = np.where(joint_ok, raw_s[v_idx], np.nan)

            m_a, m_h, m_s, flat_db, smooth_ok = _smooth_hyblock(
                n_cycles,
                n_venues,
                window_l,
                need_h,
                need_sp,
                cycle_close_ts,
                joint_ok,
                raw_a,
                raw_h,
                raw_s,
            )
            m_r = None
            m_v = None
        else:
            p_8h = np.full(n_cycles, np.nan, dtype=np.float64)
            valid_close_cycle = np.zeros(n_cycles, dtype=bool)
            for c in range(n_cycles):
                if block_has_close_bar[c]:
                    b_idx = int(block_close_bar_idx[c])
                    if valid_close[b_idx]:
                        p_8h[c] = close_arr[b_idx]
                        valid_close_cycle[c] = True

            raw_r = np.full(n_cycles, np.nan, dtype=np.float64)
            if n_cycles > 1:
                adj_ok = (
                    valid_close_cycle[1:n_cycles]
                    & valid_close_cycle[0 : n_cycles - 1]
                    & (cycle_close_ts[1:n_cycles] >= RAW_START_TS)
                )
                r_slice = np.full(n_cycles - 1, np.nan, dtype=np.float64)
                p_curr = p_8h[1:n_cycles]
                p_prev = p_8h[0 : n_cycles - 1]
                r_slice[adj_ok] = np.log(p_curr[adj_ok] / p_prev[adj_ok])
                raw_r[1:n_cycles] = r_slice

            raw_v = None
            if need_rvol:
                raw_v = np.full(n_cycles, np.nan, dtype=np.float64)
                for c in range(n_cycles):
                    if block_has_close_bar[c] and (cycle_close_ts[c] >= RAW_START_TS):
                        b_idx = int(block_close_bar_idx[c])
                        s5 = sigma_5d_bar[b_idx]
                        s20 = sigma_20d_bar[b_idx]
                        if np.isfinite(s5) and np.isfinite(s20) and (s5 > 0.0) and (s20 > 0.0):
                            raw_v[c] = np.log(s5 / s20)
                joint_ok = (
                    block_has_close_bar
                    & (cycle_close_ts >= RAW_START_TS)
                    & np.isfinite(raw_r)
                    & np.isfinite(raw_v)
                )
                raw_r = np.where(joint_ok, raw_r, np.nan)
                raw_v = np.where(joint_ok, raw_v, np.nan)
            else:
                joint_ok = block_has_close_bar & (cycle_close_ts >= RAW_START_TS) & np.isfinite(raw_r)
                raw_r = np.where(joint_ok, raw_r, np.nan)

            m_r, m_v, flat_db, smooth_ok = _smooth_klines(
                n_cycles, window_l, need_rvol, cycle_close_ts, joint_ok, raw_r, raw_v
            )
            m_a = None
            m_h = None
            m_s = None

        u_low, u_high, u_mid, phi_out, disp_ok, sig_valid = _standardize_cycles(
            n_cycles,
            dir_mode,
            stress_mode,
            sign,
            smooth_ok,
            flat_db,
            m_a,
            m_h,
            m_s,
            m_r,
            m_v,
        )

        u_low, u_high, u_mid, phi_out, disp_ok, flat_db, sig_valid = _apply_delay(
            delay_blocks,
            n_cycles,
            u_low,
            u_high,
            u_mid,
            phi_out,
            disp_ok,
            flat_db,
            sig_valid,
        )

        weights_by_sym[sym] = _run_state_machine(
            n_bars,
            close_ts,
            bar_c_idx,
            valid_close,
            sigma_eff_bar,
            u_low,
            u_high,
            u_mid,
            phi_out,
            disp_ok,
            flat_db,
            sig_valid,
        )

    weights_mat = np.column_stack([weights_by_sym[s] for s in out_symbols])
    weights_mat = np.nan_to_num(weights_mat, nan=0.0, posinf=0.0, neginf=0.0)
    gross = np.sum(np.abs(weights_mat), axis=1)
    over = gross > 1.0
    if np.any(over):
        weights_mat[over] = weights_mat[over] / gross[over, np.newaxis]
    return pd.DataFrame(weights_mat, index=ctx.index, columns=out_symbols, dtype="float64")
