import numpy as np
import pandas as pd

TIMEFRAME = "1h"
DATASETS = ["hb_funding_rate", "hb_open_interest", "funding", "metrics_5m"]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
SHIFT_PRE_MS = 3_600_000
SHIFT_POST_MS = -3_600_000

RAW_START_PRE_MS = 1_702_623_600_000
MEAN_START_PRE_MS = 1_703_660_400_000
ACTIVE_START_PRE_MS = 1_711_954_800_000

RAW_START_POST_MS = 1_702_602_000_000
MEAN_START_POST_MS = 1_703_638_800_000
ACTIVE_START_POST_MS = 1_711_933_200_000

W_90 = 270
MIN_VALID_90 = 135
MIN_CALM_OBS = 60
DEADBAND_EPS = 1e-4
CAP_S_PCT = 0.10
FLOOR_F = 0.002
FLOOR_O = 0.002
FLOOR_R = 0.001
BETA_CLIP = 1.25
GATE_SLOPE = 2.5
Z_ENTRY = 1.00
Z_EXIT = 0.30
MAD_SCALE = 1.4826

VOL_TARGET = 0.055
VOL_FLOOR = 0.15
SYM_CAP = 0.15
TRIM_MULT = 1.50
ANN_FACTOR = float(np.sqrt(8760.0))

LINEAR_VENUE = "binance_perp_stable"
COIN_VENUES = ("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin")
ALL_VENUES = (LINEAR_VENUE,) + COIN_VENUES

PROFILE_TABLE = {
    "p01": ("delev_cont", "balanced_50_50", 6, 0, 1, 0.75, True, "pre"),
    "p02": ("delev_cont", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p03": ("delev_cont", "balanced_50_50", 12, 0, 1, 0.75, True, "pre"),
    "p04": ("surprise_only", "balanced_50_50", 6, 0, 1, 0.75, True, "pre"),
    "p05": ("surprise_only", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p06": ("surprise_only", "balanced_50_50", 12, 0, 1, 0.75, True, "pre"),
    "p07": ("oi_only", "balanced_50_50", 6, 0, 1, 0.75, True, "pre"),
    "p08": ("oi_only", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p09": ("oi_only", "balanced_50_50", 12, 0, 1, 0.75, True, "pre"),
    "p10": ("four_quad_p1", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p11": ("expand_fade", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p12": ("expand_init", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p13": ("delev_cont", "balanced_50_50", 9, 0, -1, 0.75, True, "pre"),
    "p14": ("native_twin", "native_usdtm", 6, 0, 1, 0.75, False, "post"),
    "p15": ("native_twin", "native_usdtm", 9, 0, 1, 0.75, False, "post"),
    "p16": ("native_twin", "native_usdtm", 12, 0, 1, 0.75, False, "post"),
    "p17": ("price_trend", "klines_only", 6, 0, 1, 0.75, False, "pre"),
    "p18": ("price_trend", "klines_only", 9, 0, 1, 0.75, False, "pre"),
    "p19": ("price_trend", "klines_only", 12, 0, 1, 0.75, False, "pre"),
    "p20": ("delev_cont", "balanced_50_50", 6, 1, 1, 0.75, True, "pre"),
    "p21": ("delev_cont", "balanced_50_50", 9, 1, 1, 0.75, True, "pre"),
    "p22": ("delev_cont", "balanced_50_50", 12, 1, 1, 0.75, True, "pre"),
    "p23": ("delev_cont", "usdtm_only", 9, 0, 1, 0.75, True, "pre"),
    "p24": ("delev_cont", "coin3_only", 9, 0, 1, 0.75, True, "pre"),
    "p25": ("delev_cont", "eq4", 9, 0, 1, 0.75, True, "pre"),
    "p26": ("post_settle_hb", "balanced_50_50", 9, 0, 1, 0.75, True, "post"),
    "p27": ("delev_cont", "balanced_50_50", 9, 0, 1, 0.75, False, "pre"),
    "p28": ("delev_cont", "balanced_50_50", 9, 0, 1, 0.50, True, "pre"),
    "p29": ("level_excess_honest", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
    "p30": ("kl_ret_x_delev", "balanced_50_50", 9, 0, 1, 0.75, True, "pre"),
}


def _block_cid(ts_ms, shift_ms):
    return (ts_ms + shift_ms - 1) // BLOCK_MS + 1


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def _sort_dedup_last(avail_arr, ts_arr, val_arr, cid_idx_arr):
    n = len(avail_arr)
    if n == 0:
        return avail_arr, val_arr, cid_idx_arr
    if n > 1 and bool(np.all(avail_arr[:-1] < avail_arr[1:])):
        return avail_arr, val_arr, cid_idx_arr
    order = np.lexsort((ts_arr, avail_arr))
    a_s = avail_arr[order]
    v_s = val_arr[order]
    ci_s = cid_idx_arr[order]
    if n == 1:
        return a_s, v_s, ci_s
    keep = np.empty(n, dtype=bool)
    keep[:-1] = a_s[:-1] != a_s[1:]
    keep[-1] = True
    return a_s[keep], v_s[keep], ci_s[keep]


def _apply_stuck_oi_guard(delta_o):
    run = 0
    for u in range(len(delta_o)):
        v = float(delta_o[u])
        if not np.isfinite(v):
            run = 0
            continue
        if abs(v) <= 1e-12:
            run += 1
            if run >= 3:
                delta_o[u] = np.nan
        else:
            run = 0
    return delta_o


def _apply_stuck_s_guard(s_arr, f_ind_arr, check_s, check_f):
    run = 0
    prev_s = np.nan
    prev_f = np.nan
    for u in range(len(s_arr)):
        sv = float(s_arr[u])
        if not np.isfinite(sv):
            run = 0
            prev_s = np.nan
            prev_f = np.nan
            continue
        fv = float(f_ind_arr[u]) if check_f else 0.0
        if check_f and (not np.isfinite(fv)):
            run = 0
            prev_s = np.nan
            prev_f = np.nan
            continue
        if abs(sv) > DEADBAND_EPS:
            same = run > 0
            if same and check_s:
                same = abs(sv - prev_s) <= 1e-12
            if same and check_f:
                same = abs(fv - prev_f) <= 1e-12
            if same:
                run += 1
            else:
                run = 1
            prev_s = sv
            prev_f = fv
            if run >= 3:
                s_arr[u] = np.nan
        else:
            run = 0
            prev_s = np.nan
            prev_f = np.nan
    return s_arr


def _filter_causal_hyblock(rows, symbols, active_venues, variant_val, bar_close_arr, shift_ms, cid_min, n_blocks):
    if len(rows) == 0 or len(bar_close_arr) == 0:
        return None
    sym_col = rows["symbol"]
    exch_col = rows["exchange"]
    var_col = rows["variant"]
    keep = (
        sym_col.isin(symbols).fillna(False).to_numpy(dtype=bool)
        & exch_col.isin(active_venues).fillna(False).to_numpy(dtype=bool)
        & (var_col == variant_val).fillna(False).to_numpy(dtype=bool)
    )
    pos_keep = np.flatnonzero(keep)
    if len(pos_keep) == 0:
        return None
    avail_sub = rows["available_ts"].iloc[pos_keep].to_numpy(dtype=np.int64)
    n_bars = len(bar_close_arr)
    idx = np.searchsorted(bar_close_arr, avail_sub, side="left")
    in_rng = idx < n_bars
    mapped = bar_close_arr[np.minimum(idx, n_bars - 1)]
    cid_avail = _block_cid(avail_sub, shift_ms)
    cid_mapped = _block_cid(mapped, shift_ms)
    c_keep = in_rng & (avail_sub <= mapped) & (cid_mapped == cid_avail)
    pos_final = pos_keep[c_keep]
    if len(pos_final) == 0:
        return None
    cid_idx = cid_avail[c_keep] - cid_min
    in_b = (cid_idx >= 0) & (cid_idx < n_blocks)
    if not bool(np.all(in_b)):
        pos_final = pos_final[in_b]
        if len(pos_final) == 0:
            return None
        avail_final = avail_sub[c_keep][in_b]
        cid_idx = cid_idx[in_b]
    else:
        avail_final = avail_sub[c_keep]
    return (
        pos_final,
        sym_col.iloc[pos_final].to_numpy(),
        exch_col.iloc[pos_final].to_numpy(),
        avail_final,
        rows["ts"].iloc[pos_final].to_numpy(dtype=np.int64),
        cid_idx,
    )


def _extract_hb_funding(
    rows,
    symbols,
    active_venues,
    mode,
    phase,
    bar_close_arr,
    shift_ms,
    cid_min,
    n_blocks,
    b_start_arr,
    b_close_arr,
    raw_start_ms,
    has_close_by_sym,
):
    out = {sym: {v: np.full(n_blocks, np.nan, dtype=np.float64) for v in active_venues} for sym in symbols}
    filtered = _filter_causal_hyblock(rows, symbols, active_venues, "native", bar_close_arr, shift_ms, cid_min, n_blocks)
    if filtered is None:
        return out
    pos_final, sym_arr, exch_arr, avail_arr, ts_arr, cid_idx_arr = filtered
    need_ind = phase == "pre"
    need_set = (phase == "post") or (mode != "level_excess_honest")
    ind_all = rows["indicative_funding_rate"].iloc[pos_final].to_numpy(dtype=np.float64, na_value=np.nan) if need_ind else None
    fset_all = rows["funding_rate"].iloc[pos_final].to_numpy(dtype=np.float64, na_value=np.nan) if need_set else None
    for sym in symbols:
        has_close = has_close_by_sym[sym]
        sym_m = sym_arr == sym
        if not bool(np.any(sym_m)):
            continue
        for venue in active_venues:
            m = sym_m & (exch_arr == venue)
            if not bool(np.any(m)):
                continue
            a_v = avail_arr[m]
            t_v = ts_arr[m]
            ci_v = cid_idx_arr[m]
            bc_v = b_close_arr[ci_v]
            bs_v = b_start_arr[ci_v]
            if phase == "pre":
                f_ind = np.full(n_blocks, np.nan, dtype=np.float64)
                in_ind = (a_v > (bc_v - BAR_MS)) & (a_v <= bc_v)
                if bool(np.any(in_ind)):
                    ai = a_v[in_ind]
                    ti = t_v[in_ind]
                    cii = ci_v[in_ind]
                    vi = ind_all[m][in_ind]
                    corrupt_i = (~np.isnan(vi)) & ((~np.isfinite(vi)) | (np.abs(vi) > 5.0))
                    corrupt_cnt_i = np.bincount(cii[corrupt_i], minlength=n_blocks)
                    good_i = np.isfinite(vi) & (np.abs(vi) <= 5.0)
                    if bool(np.any(good_i)):
                        au, vu, ciu = _sort_dedup_last(ai[good_i], ti[good_i], vi[good_i], cii[good_i])
                        uniq_ci, first_idx, counts = np.unique(ciu, return_index=True, return_counts=True)
                        for idx_g in range(len(uniq_ci)):
                            u = int(uniq_ci[idx_g])
                            if b_close_arr[u] >= raw_start_ms and has_close[u] and corrupt_cnt_i[u] == 0:
                                s0 = int(first_idx[idx_g])
                                c0 = int(counts[idx_g])
                                if c0 >= 1:
                                    f_ind[u] = float(np.median(vu[s0:s0 + c0]))
                if mode == "level_excess_honest":
                    s_arr = np.full(n_blocks, np.nan, dtype=np.float64)
                    for u in range(n_blocks):
                        fi = float(f_ind[u])
                        if not np.isfinite(fi):
                            continue
                        if venue == "okx_perp_coin":
                            s_arr[u] = fi if abs(fi) > DEADBAND_EPS else 0.0
                        else:
                            if fi > 0.01 + DEADBAND_EPS:
                                s_arr[u] = fi - 0.01
                            elif fi < -DEADBAND_EPS:
                                s_arr[u] = fi
                            else:
                                s_arr[u] = 0.0
                    out[sym][venue] = _apply_stuck_s_guard(s_arr, f_ind, False, True)
                else:
                    f_set = np.full(n_blocks, np.nan, dtype=np.float64)
                    in_set = (a_v > (bs_v + BAR_MS)) & (a_v <= bc_v)
                    if bool(np.any(in_set)):
                        aset = a_v[in_set]
                        tset = t_v[in_set]
                        ciset = ci_v[in_set]
                        vset = fset_all[m][in_set]
                        corrupt_s = (~np.isnan(vset)) & ((~np.isfinite(vset)) | (np.abs(vset) > 5.0))
                        corrupt_cnt_s = np.bincount(ciset[corrupt_s], minlength=n_blocks)
                        good_s = np.isfinite(vset) & (np.abs(vset) <= 5.0)
                        if bool(np.any(good_s)):
                            au, vu, ciu = _sort_dedup_last(aset[good_s], tset[good_s], vset[good_s], ciset[good_s])
                            uniq_ci, first_idx, counts = np.unique(ciu, return_index=True, return_counts=True)
                            for idx_g in range(len(uniq_ci)):
                                u = int(uniq_ci[idx_g])
                                if b_close_arr[u] >= raw_start_ms and has_close[u] and corrupt_cnt_s[u] == 0:
                                    s0 = int(first_idx[idx_g])
                                    c0 = int(counts[idx_g])
                                    if c0 >= 1:
                                        f_set[u] = float(vu[s0 + c0 - 1])
                    both_ok = np.isfinite(f_ind) & np.isfinite(f_set)
                    raw_s = np.where(both_ok, f_ind - f_set, np.nan)
                    s_arr = np.where(both_ok, np.where(np.abs(raw_s) <= DEADBAND_EPS, 0.0, raw_s), np.nan)
                    out[sym][venue] = _apply_stuck_s_guard(s_arr, f_ind, True, True)
            else:
                f_set = np.full(n_blocks, np.nan, dtype=np.float64)
                in_set = (a_v > (bc_v - BAR_MS)) & (a_v <= bc_v)
                if bool(np.any(in_set)):
                    aset = a_v[in_set]
                    tset = t_v[in_set]
                    ciset = ci_v[in_set]
                    vset = fset_all[m][in_set]
                    corrupt_s = (~np.isnan(vset)) & ((~np.isfinite(vset)) | (np.abs(vset) > 5.0))
                    corrupt_cnt_s = np.bincount(ciset[corrupt_s], minlength=n_blocks)
                    good_s = np.isfinite(vset) & (np.abs(vset) <= 5.0)
                    if bool(np.any(good_s)):
                        au, vu, ciu = _sort_dedup_last(aset[good_s], tset[good_s], vset[good_s], ciset[good_s])
                        uniq_ci, first_idx, counts = np.unique(ciu, return_index=True, return_counts=True)
                        min_close_post = raw_start_ms - BLOCK_MS
                        for idx_g in range(len(uniq_ci)):
                            u = int(uniq_ci[idx_g])
                            if b_close_arr[u] >= min_close_post and has_close[u] and corrupt_cnt_s[u] == 0:
                                s0 = int(first_idx[idx_g])
                                c0 = int(counts[idx_g])
                                if c0 >= 1:
                                    f_set[u] = float(vu[s0 + c0 - 1])
                s_arr = np.full(n_blocks, np.nan, dtype=np.float64)
                if n_blocks > 1:
                    prev_f = f_set[:-1]
                    curr_f = f_set[1:]
                    ok_s = np.isfinite(curr_f) & np.isfinite(prev_f) & (b_close_arr[1:] >= raw_start_ms)
                    raw_s = np.where(ok_s, curr_f - prev_f, np.nan)
                    s_arr[1:] = np.where(ok_s, np.where(np.abs(raw_s) <= DEADBAND_EPS, 0.0, raw_s), np.nan)
                out[sym][venue] = _apply_stuck_s_guard(s_arr, None, True, False)
    return out


def _extract_hb_oi(
    rows,
    symbols,
    active_venues,
    bar_close_arr,
    shift_ms,
    cid_min,
    n_blocks,
    b_start_arr,
    b_close_arr,
    raw_start_ms,
    has_close_by_sym,
):
    out = {sym: {v: np.full(n_blocks, np.nan, dtype=np.float64) for v in active_venues} for sym in symbols}
    filtered = _filter_causal_hyblock(rows, symbols, active_venues, "none", bar_close_arr, shift_ms, cid_min, n_blocks)
    if filtered is None:
        return out
    pos_final, sym_arr, exch_arr, avail_arr, ts_arr, cid_idx_arr = filtered
    val_all = rows["close"].iloc[pos_final].to_numpy(dtype=np.float64, na_value=np.nan)
    for sym in symbols:
        has_close = has_close_by_sym[sym]
        sym_m = sym_arr == sym
        if not bool(np.any(sym_m)):
            continue
        for venue in active_venues:
            m = sym_m & (exch_arr == venue)
            if not bool(np.any(m)):
                continue
            a_v = avail_arr[m]
            t_v = ts_arr[m]
            ci_v = cid_idx_arr[m]
            val_v = val_all[m]
            corrupt = (~np.isnan(val_v)) & ((~np.isfinite(val_v)) | (val_v <= 0.0))
            corrupt_cnt = np.bincount(ci_v[corrupt], minlength=n_blocks)
            good = np.isfinite(val_v) & (val_v > 0.0)
            if not bool(np.any(good)):
                continue
            au, vu, ciu = _sort_dedup_last(a_v[good], t_v[good], val_v[good], ci_v[good])
            uniq_ci, first_idx, counts = np.unique(ciu, return_index=True, return_counts=True)
            delta_o = np.full(n_blocks, np.nan, dtype=np.float64)
            for idx_g in range(len(uniq_ci)):
                u = int(uniq_ci[idx_g])
                c0 = int(counts[idx_g])
                if b_close_arr[u] < raw_start_ms or (not has_close[u]) or corrupt_cnt[u] != 0 or c0 < 48:
                    continue
                s0 = int(first_idx[idx_g])
                a_blk = au[s0:s0 + c0]
                v_blk = vu[s0:s0 + c0]
                b_start = int(b_start_arr[u])
                b_close = int(b_close_arr[u])
                beg_end = int(np.searchsorted(a_blk, b_start + 900_000, side="right"))
                if beg_end < 1:
                    continue
                end_beg = int(np.searchsorted(a_blk, b_close - 900_000, side="right"))
                if end_beg >= c0:
                    continue
                beg_vals = v_blk[:min(beg_end, 5)]
                end_vals = v_blk[max(end_beg, c0 - 5):]
                med_beg = float(np.median(beg_vals))
                med_end = float(np.median(end_vals))
                if med_beg > 0.0 and med_end > 0.0:
                    d_o = float(np.log(med_end / med_beg))
                    if abs(d_o) <= 1.0:
                        delta_o[u] = d_o
            out[sym][venue] = _apply_stuck_oi_guard(delta_o)
    return out


def _extract_native_twin(
    ctx,
    symbols,
    bar_close_arr,
    shift_ms,
    cid_min,
    n_blocks,
    b_start_arr,
    b_close_arr,
    raw_start_ms,
    has_close_by_sym,
):
    s_out = {sym: {"native_usdtm": np.full(n_blocks, np.nan, dtype=np.float64)} for sym in symbols}
    do_out = {sym: {"native_usdtm": np.full(n_blocks, np.nan, dtype=np.float64)} for sym in symbols}
    fr_df = ctx.funding_rate
    oi_df = ctx.metric("oi")
    bar_cid_idx = _block_cid(bar_close_arr, shift_ms) - cid_min
    uniq_bc, bc_first, bc_counts = np.unique(bar_cid_idx, return_index=True, return_counts=True)
    min_close_post = raw_start_ms - BLOCK_MS
    for sym in symbols:
        has_close = has_close_by_sym[sym]
        if sym in fr_df.columns:
            fr_raw = fr_df[sym].to_numpy(dtype=np.float64, na_value=np.nan)
            f_nat = np.full(n_blocks, np.nan, dtype=np.float64)
            for idx_g in range(len(uniq_bc)):
                u = int(uniq_bc[idx_g])
                if b_close_arr[u] < min_close_post or (not has_close[u]):
                    continue
                s0 = int(bc_first[idx_g])
                c0 = int(bc_counts[idx_g])
                blk_fr = fr_raw[s0:s0 + c0]
                non_null = blk_fr[~np.isnan(blk_fr)]
                if len(non_null) >= 1:
                    rate_pct = float(non_null[-1]) * 100.0
                    if np.isfinite(rate_pct) and abs(rate_pct) <= 5.0:
                        f_nat[u] = rate_pct
            s_arr = np.full(n_blocks, np.nan, dtype=np.float64)
            if n_blocks > 1:
                prev_f = f_nat[:-1]
                curr_f = f_nat[1:]
                ok_s = np.isfinite(curr_f) & np.isfinite(prev_f) & (b_close_arr[1:] >= raw_start_ms)
                raw_s = np.where(ok_s, curr_f - prev_f, np.nan)
                s_arr[1:] = np.where(ok_s, np.where(np.abs(raw_s) <= DEADBAND_EPS, 0.0, raw_s), np.nan)
            s_out[sym]["native_usdtm"] = _apply_stuck_s_guard(s_arr, None, True, False)
        if sym in oi_df.columns:
            oi_raw = oi_df[sym].to_numpy(dtype=np.float64, na_value=np.nan)
            oi_by_ts = pd.Series(oi_raw, index=bar_close_arr, dtype="float64")
            oi_end_arr = oi_by_ts.reindex(b_close_arr).to_numpy(dtype=np.float64)
            oi_beg0_arr = oi_by_ts.reindex(b_start_arr).to_numpy(dtype=np.float64)
            oi_beg1_arr = oi_by_ts.reindex(b_start_arr + BAR_MS).to_numpy(dtype=np.float64)
            delta_o = np.full(n_blocks, np.nan, dtype=np.float64)
            for idx_g in range(len(uniq_bc)):
                u = int(uniq_bc[idx_g])
                if b_close_arr[u] < raw_start_ms or (not has_close[u]):
                    continue
                s0 = int(bc_first[idx_g])
                c0 = int(bc_counts[idx_g])
                blk_oi = oi_raw[s0:s0 + c0]
                if bool(np.any((~np.isnan(blk_oi)) & ((~np.isfinite(blk_oi)) | (blk_oi <= 0.0)))):
                    continue
                valid_oi = blk_oi[np.isfinite(blk_oi) & (blk_oi > 0.0)]
                if len(valid_oi) < 6 or len(np.unique(valid_oi)) < 2:
                    continue
                oi_end = float(oi_end_arr[u])
                oi_b0 = float(oi_beg0_arr[u])
                oi_b1 = float(oi_beg1_arr[u])
                oi_beg = oi_b0 if (np.isfinite(oi_b0) and oi_b0 > 0.0) else oi_b1
                if np.isfinite(oi_end) and oi_end > 0.0 and np.isfinite(oi_beg) and oi_beg > 0.0:
                    d_o = float(np.log(oi_end / oi_beg))
                    if abs(d_o) <= 1.0:
                        delta_o[u] = d_o
            do_out[sym]["native_usdtm"] = _apply_stuck_oi_guard(delta_o)
    return s_out, do_out


def _evaluate_decisions(
    mode,
    pool,
    half_life,
    delay_blocks,
    sign_mult,
    theta_gate,
    use_ols,
    eval_venues,
    n_blocks,
    b_close_arr,
    mean_start_ms,
    active_start_ms,
    has_close,
    r_8h,
    s_by_venue,
    do_by_venue,
):
    sig_valid = np.zeros(n_blocks, dtype=bool)
    z_m_arr = np.full(n_blocks, np.nan, dtype=np.float64)
    flat_db_arr = np.zeros(n_blocks, dtype=bool)
    k_lags = 3 * half_life
    j_arr = np.arange(k_lags + 1, dtype=np.float64)
    a_w = 0.5 ** (j_arr / float(half_life))
    min_a = 0.50 * float(np.sum(a_w))
    floor_m = 0.025 / float(np.sqrt(half_life / 6.0))
    trail_len = max(2 * half_life, 6)
    sign_f = float(sign_mult)
    for c_idx in range(n_blocks):
        if b_close_arr[c_idx] < active_start_ms or (not has_close[c_idx]):
            continue
        eval_c = c_idx - delay_blocks
        if eval_c < 0:
            continue
        w90_beg = max(0, eval_c - (W_90 - 1))
        w90_end = eval_c + 1
        wext_beg = max(0, eval_c - (W_90 - 1) - k_lags)
        wext_end = eval_c + 1
        off = w90_beg - wext_beg
        len_wext = wext_end - wext_beg
        len_w90 = w90_end - w90_beg
        r_ext = r_8h[wext_beg:wext_end]
        r_w90 = r_ext[off:]
        if mode == "price_trend":
            fin_r = np.isfinite(r_w90)
            if int(np.sum(fin_r)) < MIN_VALID_90:
                continue
            scale_r = max(MAD_SCALE * float(np.median(np.abs(r_w90[fin_r]))), FLOOR_R)
            q_pool = sign_f * np.tanh(r_ext / (2.0 * scale_r))
        else:
            q_by_venue = {}
            for v in eval_venues:
                do_ext = do_by_venue[v][wext_beg:wext_end]
                do_w90 = do_ext[off:]
                if mode == "kl_ret_x_delev":
                    jv_mask = np.isfinite(do_w90) & np.isfinite(r_w90)
                    s_ext = None
                    s_w90 = None
                else:
                    s_ext = s_by_venue[v][wext_beg:wext_end]
                    s_w90 = s_ext[off:]
                    jv_mask = np.isfinite(s_w90) & np.isfinite(do_w90) & np.isfinite(r_w90)
                if int(np.sum(jv_mask)) < MIN_VALID_90:
                    continue
                r_jv = r_w90[jv_mask]
                do_jv = do_w90[jv_mask]
                sd_o_raw = float(np.std(do_jv, ddof=1))
                if sd_o_raw <= 1e-6:
                    continue
                if use_ols:
                    abs_r_jv = np.abs(r_jv)
                    thr_r = float(np.quantile(abs_r_jv, 0.75))
                    calm_mask = abs_r_jv <= thr_r
                    if int(np.sum(calm_mask)) < MIN_CALM_OBS:
                        r_calm = r_jv
                        do_calm = do_jv
                    else:
                        r_calm = r_jv[calm_mask]
                        do_calm = do_jv[calm_mask]
                    rc = r_calm - float(np.mean(r_calm))
                    yc = do_calm - float(np.mean(do_calm))
                    var_r = float(np.sum(rc * rc))
                    if var_r <= 1e-10:
                        continue
                    beta_r = float(np.clip(float(np.sum(rc * yc)) / var_r, -BETA_CLIP, BETA_CLIP))
                else:
                    beta_r = 0.0
                u_o = do_ext - beta_r * r_ext
                u_o_jv = u_o[off:][jv_mask]
                if float(np.std(u_o_jv, ddof=1)) <= 1e-6:
                    continue
                scale_o = max(MAD_SCALE * float(np.median(np.abs(u_o_jv))), FLOOR_O)
                z_o = np.clip(u_o / scale_o, -3.0, 3.0)
                if mode == "oi_only":
                    psi_o = np.tanh(u_o / (2.0 * scale_o))
                    q_by_venue[v] = -sign_f * psi_o
                elif mode == "kl_ret_x_delev":
                    q_by_venue[v] = _sigmoid(GATE_SLOPE * (-z_o - theta_gate))
                else:
                    s_clip = np.clip(s_w90[jv_mask], -CAP_S_PCT, CAP_S_PCT)
                    scale_f = max(float(np.sqrt(np.mean(s_clip * s_clip))), FLOOR_F)
                    phi_f = np.tanh(s_ext / (2.0 * scale_f))
                    if mode == "surprise_only":
                        q_by_venue[v] = sign_f * phi_f
                    elif mode == "four_quad_p1":
                        psi_o = np.tanh(u_o / (2.0 * scale_o))
                        q_by_venue[v] = -sign_f * phi_f * psi_o
                    elif mode == "expand_fade":
                        w_exp = _sigmoid(GATE_SLOPE * (z_o - theta_gate))
                        q_by_venue[v] = -sign_f * phi_f * w_exp
                    elif mode == "expand_init":
                        w_exp = _sigmoid(GATE_SLOPE * (z_o - theta_gate))
                        q_by_venue[v] = sign_f * phi_f * w_exp
                    else:
                        w_delev = _sigmoid(GATE_SLOPE * (-z_o - theta_gate))
                        q_by_venue[v] = sign_f * phi_f * w_delev
            if not q_by_venue:
                continue
            if pool == "balanced_50_50":
                lin_arr = q_by_venue.get(LINEAR_VENUE)
                lin_ok = np.isfinite(lin_arr) if lin_arr is not None else np.zeros(len_wext, dtype=bool)
                coin_list = [q_by_venue[v] for v in COIN_VENUES if v in q_by_venue]
                if coin_list:
                    c_stack = np.vstack(coin_list)
                    c_fin = np.isfinite(c_stack)
                    c_cnt = np.sum(c_fin, axis=0)
                    c_sum = np.sum(np.where(c_fin, c_stack, 0.0), axis=0)
                    c_mean = np.where(c_cnt > 0, c_sum / np.where(c_cnt > 0, c_cnt, 1), np.nan)
                else:
                    c_cnt = np.zeros(len_wext, dtype=np.int64)
                    c_mean = np.full(len_wext, np.nan, dtype=np.float64)
                val_pool = np.full(len_wext, np.nan, dtype=np.float64)
                if lin_arr is not None:
                    both_case = lin_ok & (c_cnt >= 1)
                    val_pool = np.where(both_case, 0.5 * lin_arr + 0.5 * c_mean, val_pool)
                fb_case = (~lin_ok) & (c_cnt >= 2)
                val_pool = np.where(fb_case, c_mean, val_pool)
            elif pool == "usdtm_only":
                if LINEAR_VENUE not in q_by_venue:
                    continue
                val_pool = q_by_venue[LINEAR_VENUE]
            elif pool == "native_usdtm":
                if "native_usdtm" not in q_by_venue:
                    continue
                val_pool = q_by_venue["native_usdtm"]
            elif pool == "coin3_only":
                coin_list = [q_by_venue[v] for v in COIN_VENUES if v in q_by_venue]
                if len(coin_list) < 2:
                    continue
                c_stack = np.vstack(coin_list)
                c_fin = np.isfinite(c_stack)
                c_cnt = np.sum(c_fin, axis=0)
                c_sum = np.sum(np.where(c_fin, c_stack, 0.0), axis=0)
                val_pool = np.where(c_cnt >= 2, c_sum / np.where(c_cnt >= 2, c_cnt, 1), np.nan)
            else:
                all_list = [q_by_venue[v] for v in ALL_VENUES if v in q_by_venue]
                if len(all_list) < 2:
                    continue
                a_stack = np.vstack(all_list)
                a_fin = np.isfinite(a_stack)
                a_cnt = np.sum(a_fin, axis=0)
                a_sum = np.sum(np.where(a_fin, a_stack, 0.0), axis=0)
                val_pool = np.where(a_cnt >= 2, a_sum / np.where(a_cnt >= 2, a_cnt, 1), np.nan)
            if mode == "kl_ret_x_delev":
                fin_r = np.isfinite(r_w90)
                if int(np.sum(fin_r)) < MIN_VALID_90:
                    continue
                scale_r = max(MAD_SCALE * float(np.median(np.abs(r_w90[fin_r]))), FLOOR_R)
                q_pool = sign_f * np.tanh(r_ext / (2.0 * scale_r)) * val_pool
            else:
                q_pool = val_pool
        q_fin = np.isfinite(q_pool)
        if not bool(q_fin[-1]):
            continue
        q_zero = np.where(q_fin, q_pool, 0.0)
        num = np.zeros(len_w90, dtype=np.float64)
        den = np.zeros(len_w90, dtype=np.float64)
        for j in range(k_lags + 1):
            w_j = float(a_w[j])
            s_j = off - j
            e_j = len_wext - j
            if s_j >= 0:
                num += w_j * q_zero[s_j:e_j]
                den += w_j * q_fin[s_j:e_j]
            else:
                d0 = -s_j
                if d0 < len_w90 and e_j > 0:
                    num[d0:] += w_j * q_zero[:e_j]
                    den[d0:] += w_j * q_fin[:e_j]
        m_ok = q_fin[off:] & (den >= min_a) & (b_close_arr[w90_beg:w90_end] >= mean_start_ms)
        m_arr = np.where(m_ok, num / np.where(m_ok, den, 1.0), np.nan)
        m_cur = float(m_arr[-1])
        if not np.isfinite(m_cur):
            continue
        m_valid = m_arr[np.isfinite(m_arr)]
        if len(m_valid) < MIN_VALID_90:
            continue
        rms_m = float(np.sqrt(np.mean(m_valid * m_valid)))
        z_m_arr[c_idx] = m_cur / max(rms_m, floor_m)
        q_tail = q_pool[max(0, len_wext - trail_len):]
        q_tr = q_tail[np.isfinite(q_tail)]
        stuck_nz_q = (
            (len(q_tr) >= 2)
            and (float(np.max(q_tr) - np.min(q_tr)) <= 1e-12)
            and (abs(float(q_tr[-1])) > 1e-12)
        )
        flat_db_arr[c_idx] = (float(np.std(m_valid, ddof=1)) <= 1e-9) or stuck_nz_q
        sig_valid[c_idx] = True
    return sig_valid, z_m_arr, flat_db_arr


def _run_hourly_state_machine(
    bar_close_arr,
    close_raw,
    sigma_eff_bars,
    shift_ms,
    cid_min,
    active_start_ms,
    sig_valid,
    z_m_arr,
    flat_db_arr,
):
    n_bars = len(bar_close_arr)
    w_out = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_w = 0.0
    locked_sigma = 0.0
    last_valid_dec_ts = None
    for t in range(n_bars):
        c_val = float(close_raw[t])
        if (not np.isfinite(c_val)) or c_val <= 0.0:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = 0.0
            last_valid_dec_ts = None
            w_out[t] = 0.0
            continue
        close_ts = int(bar_close_arr[t])
        sig_eff_val = float(sigma_eff_bars[t])
        fresh_change = False
        if close_ts >= active_start_ms and ((close_ts + shift_ms) % BLOCK_MS == 0):
            c_idx = int((close_ts + shift_ms - 1) // BLOCK_MS + 1) - cid_min
            if 0 <= c_idx < len(sig_valid) and bool(sig_valid[c_idx]):
                last_valid_dec_ts = close_ts
                if bool(flat_db_arr[c_idx]):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = 0.0
                    fresh_change = True
                else:
                    z_now = float(z_m_arr[c_idx])
                    if z_now >= Z_ENTRY:
                        want_dir = 1
                    elif z_now <= -Z_ENTRY:
                        want_dir = -1
                    else:
                        want_dir = 0
                    if dir_state == 0:
                        if want_dir != 0 and np.isfinite(sig_eff_val):
                            eff = max(sig_eff_val, VOL_FLOOR)
                            dir_state = want_dir
                            locked_w = min(SYM_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_change = True
                    else:
                        if want_dir == -dir_state:
                            if np.isfinite(sig_eff_val):
                                eff = max(sig_eff_val, VOL_FLOOR)
                                dir_state = want_dir
                                locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_change = True
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = 0.0
                                fresh_change = True
                        else:
                            exit_sig = (z_now <= Z_EXIT) if dir_state == 1 else (z_now >= -Z_EXIT)
                            if exit_sig:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = 0.0
                                fresh_change = True
        if dir_state != 0:
            if (last_valid_dec_ts is None) or (((close_ts - last_valid_dec_ts) // BLOCK_MS) >= 4):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = 0.0
                fresh_change = True
        if dir_state != 0 and (not fresh_change) and np.isfinite(sig_eff_val):
            eff_now = max(sig_eff_val, VOL_FLOOR)
            if eff_now >= TRIM_MULT * locked_sigma:
                locked_w = min(locked_w, min(SYM_CAP, VOL_TARGET / eff_now), locked_w * (locked_sigma / eff_now))
                locked_sigma = eff_now
        w_out[t] = (float(dir_state) * locked_w) if dir_state != 0 else 0.0
    return w_out


def target_weights(ctx, params):
    profile_name = params.get("profile", "p01") if params else "p01"
    if profile_name not in PROFILE_TABLE:
        raise ValueError("Unknown profile: " + str(profile_name))
    mode, pool, half_life, delay_blocks, sign_mult, theta_gate, use_ols, phase = PROFILE_TABLE[profile_name]
    symbols = [s for s in SYMBOLS if s in ctx.symbols]
    if (not symbols) or len(ctx.index) == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=symbols, dtype="float64")
    if phase == "pre":
        shift_ms = SHIFT_PRE_MS
        raw_start_ms = RAW_START_PRE_MS
        mean_start_ms = MEAN_START_PRE_MS
        active_start_ms = ACTIVE_START_PRE_MS
    else:
        shift_ms = SHIFT_POST_MS
        raw_start_ms = RAW_START_POST_MS
        mean_start_ms = MEAN_START_POST_MS
        active_start_ms = ACTIVE_START_POST_MS
    bar_start_arr = ctx.index.to_numpy(dtype=np.int64)
    bar_close_arr = bar_start_arr + BAR_MS
    cal_start = int(bar_close_arr[0])
    cal_end = int(bar_close_arr[-1])
    n_cal = int((cal_end - cal_start) // BAR_MS) + 1
    cal_ts = cal_start + np.arange(n_cal, dtype=np.int64) * BAR_MS
    cid_min = int(_block_cid(bar_close_arr[0], shift_ms))
    cid_max = int(_block_cid(bar_close_arr[-1], shift_ms))
    n_blocks = cid_max - cid_min + 1
    cid_arr = np.arange(cid_min, cid_max + 1, dtype=np.int64)
    b_close_arr = cid_arr * BLOCK_MS - shift_ms
    b_start_arr = b_close_arr - BLOCK_MS
    close_raw_by_sym = {}
    sigma_eff_by_sym = {}
    has_close_by_sym = {}
    r_8h_by_sym = {}
    for sym in symbols:
        c_raw = ctx.close[sym].to_numpy(dtype=np.float64, na_value=np.nan)
        close_raw_by_sym[sym] = c_raw
        c_clean = np.where(np.isfinite(c_raw) & (c_raw > 0.0), c_raw, np.nan)
        c_by_ts = pd.Series(c_clean, index=bar_close_arr, dtype="float64")
        c_cal = c_by_ts.reindex(cal_ts).to_numpy(dtype=np.float64)
        ret_1h = np.full(n_cal, np.nan, dtype=np.float64)
        if n_cal > 1:
            p0 = c_cal[:-1]
            p1 = c_cal[1:]
            ok_r = np.isfinite(p0) & (p0 > 0.0) & np.isfinite(p1) & (p1 > 0.0)
            ret_1h[1:] = np.where(ok_r, np.log(np.where(ok_r, p1 / np.where(ok_r, p0, 1.0), 1.0)), np.nan)
        ret_s = pd.Series(ret_1h, index=cal_ts, dtype="float64")
        sig_2d = ret_s.rolling(window=48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ANN_FACTOR
        sig_20d = ret_s.rolling(window=480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ANN_FACTOR
        both_s = np.isfinite(sig_2d) & np.isfinite(sig_20d)
        sig_eff_cal = np.where(both_s, np.maximum(sig_2d, sig_20d), np.nan)
        sigma_eff_by_sym[sym] = pd.Series(sig_eff_cal, index=cal_ts, dtype="float64").reindex(bar_close_arr).to_numpy(dtype=np.float64)
        c_end = c_by_ts.reindex(b_close_arr).to_numpy(dtype=np.float64)
        c_beg = c_by_ts.reindex(b_start_arr).to_numpy(dtype=np.float64)
        has_close = np.isfinite(c_end) & (c_end > 0.0)
        has_close_by_sym[sym] = has_close
        ok_r8 = has_close & np.isfinite(c_beg) & (c_beg > 0.0) & (b_close_arr >= raw_start_ms)
        r_8h_by_sym[sym] = np.where(ok_r8, np.log(np.where(ok_r8, c_end / np.where(ok_r8, c_beg, 1.0), 1.0)), np.nan)
    if pool == "balanced_50_50" or pool == "eq4":
        active_venues = ALL_VENUES
    elif pool == "usdtm_only":
        active_venues = (LINEAR_VENUE,)
    elif pool == "coin3_only":
        active_venues = COIN_VENUES
    elif pool == "native_usdtm":
        active_venues = ("native_usdtm",)
    else:
        active_venues = ()
    s_by_sym = None
    do_by_sym = None
    if mode == "native_twin":
        s_by_sym, do_by_sym = _extract_native_twin(
            ctx,
            symbols,
            bar_close_arr,
            shift_ms,
            cid_min,
            n_blocks,
            b_start_arr,
            b_close_arr,
            raw_start_ms,
            has_close_by_sym,
        )
    elif mode != "price_trend":
        if mode != "kl_ret_x_delev":
            s_by_sym = _extract_hb_funding(
                ctx.hyblock("hb_funding_rate"),
                symbols,
                active_venues,
                mode,
                phase,
                bar_close_arr,
                shift_ms,
                cid_min,
                n_blocks,
                b_start_arr,
                b_close_arr,
                raw_start_ms,
                has_close_by_sym,
            )
        do_by_sym = _extract_hb_oi(
            ctx.hyblock("hb_open_interest"),
            symbols,
            active_venues,
            bar_close_arr,
            shift_ms,
            cid_min,
            n_blocks,
            b_start_arr,
            b_close_arr,
            raw_start_ms,
            has_close_by_sym,
        )
    w_cols = []
    for sym in symbols:
        sig_valid, z_m_arr, flat_db_arr = _evaluate_decisions(
            mode,
            pool,
            half_life,
            delay_blocks,
            sign_mult,
            theta_gate,
            use_ols,
            active_venues,
            n_blocks,
            b_close_arr,
            mean_start_ms,
            active_start_ms,
            has_close_by_sym[sym],
            r_8h_by_sym[sym],
            s_by_sym[sym] if s_by_sym is not None else None,
            do_by_sym[sym] if do_by_sym is not None else None,
        )
        w_sym = _run_hourly_state_machine(
            bar_close_arr,
            close_raw_by_sym[sym],
            sigma_eff_by_sym[sym],
            shift_ms,
            cid_min,
            active_start_ms,
            sig_valid,
            z_m_arr,
            flat_db_arr,
        )
        w_cols.append(w_sym)
    w_mat = np.column_stack(w_cols)
    gross = np.sum(np.abs(w_mat), axis=1)
    over = gross > 1.0
    if bool(np.any(over)):
        w_mat[over] = w_mat[over] / gross[over, None]
    return pd.DataFrame(w_mat, index=ctx.index, columns=symbols, dtype="float64")
