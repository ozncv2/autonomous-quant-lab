import numpy as np
import pandas as pd

TIMEFRAME = "1h"
DATASETS = ["hb_open_interest", "metrics_5m"]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
BOUNDARY_MS = 900_000
BASE_RAW_START_MS = 1702598400000
BASE_MEAN_START_MS = 1703635200000
BASE_ACTIVE_START_MS = 1711929600000

W_90 = 270
MIN_VALID_90 = 135
SCALE_FLOOR = 0.002
VOL_TARGET = 0.055
VOL_FLOOR = 0.15
W_CAP = 0.15
TRIM_MULT = 1.50
Z_ENTRY = 1.00
Z_EXIT = 0.30

CORE4 = ("binance_perp_stable", "binance_perp_coin", "bybit_perp_coin", "okx_perp_coin")
COIN3 = ("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin")

PROFILES = {
    "p01": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p02": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 12, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p03": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 6, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p04": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "long_only", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p05": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "short_only", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p06": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 1, "phase_shift_h": 0},
    "p07": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 12, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 1, "phase_shift_h": 0},
    "p08": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 6, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 1, "phase_shift_h": 0},
    "p09": {"mode": "metrics_oi", "venues": ("metrics_5m_oi",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p10": {"mode": "metrics_oi", "venues": ("metrics_5m_oi",), "pool_mode": "equal", "min_venues": 1, "H": 12, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p11": {"mode": "metrics_oi", "venues": ("metrics_5m_oi",), "pool_mode": "equal", "min_venues": 1, "H": 6, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p12": {"mode": "metrics_oi", "venues": ("metrics_5m_oi",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "none", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p13": {"mode": "metrics_oival", "venues": ("metrics_5m_oi_value",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p14": {"mode": "price_trend", "venues": ("klines_r8h",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "none", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p15": {"mode": "price_trend", "venues": ("klines_r8h",), "pool_mode": "equal", "min_venues": 1, "H": 12, "ols_mode": "none", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p16": {"mode": "price_trend", "venues": ("klines_r8h",), "pool_mode": "equal", "min_venues": 1, "H": 6, "ols_mode": "none", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p17": {"mode": "price_rev", "venues": ("klines_r8h",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "none", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p18": {"mode": "hb_oi", "venues": COIN3, "pool_mode": "equal", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p19": {"mode": "hb_oi", "venues": ("bybit_perp_coin", "okx_perp_coin"), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p20": {"mode": "hb_oi", "venues": ("binance_perp_stable",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p21": {"mode": "hb_oi", "venues": ("binance_perp_coin",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p22": {"mode": "hb_oi", "venues": ("bybit_perp_coin",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p23": {"mode": "hb_oi", "venues": ("okx_perp_coin",), "pool_mode": "equal", "min_venues": 1, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p24": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "unit_snap", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p25": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_1.25", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p26": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "none", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p27": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": True, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 0},
    "p28": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 4},
    "p29": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": 1, "delay_blocks": 0, "phase_shift_h": 7},
    "p30": {"mode": "hb_oi", "venues": CORE4, "pool_mode": "balanced_50_50", "min_venues": 2, "H": 9, "ols_mode": "ols_2.0", "center_u": False, "side_filter": "both", "sign_mult": -1, "delay_blocks": 0, "phase_shift_h": 0},
}


def block_cid(ts_arr, shift_ms):
    return (ts_arr - shift_ms - 1) // BLOCK_MS + 1


def compute_1h_sigma_eff(bar_open_ts, close_arr):
    if len(bar_open_ts) == 0:
        return np.empty(0, dtype=float)
    t0 = int(bar_open_ts[0])
    n_cal = int((int(bar_open_ts[-1]) - t0) // BAR_MS) + 1
    cal_close = np.full(n_cal, np.nan, dtype=float)
    cal_idx = ((bar_open_ts - t0) // BAR_MS).astype(np.int64)
    valid_px = np.isfinite(close_arr) & (close_arr > 0.0)
    cal_close[cal_idx[valid_px]] = close_arr[valid_px]
    cal_ret = np.full(n_cal, np.nan, dtype=float)
    ok_pair = (
        np.isfinite(cal_close[1:])
        & np.isfinite(cal_close[:-1])
        & (cal_close[1:] > 0.0)
        & (cal_close[:-1] > 0.0)
    )
    cal_ret[1:][ok_pair] = np.log(cal_close[1:][ok_pair] / cal_close[:-1][ok_pair])
    s = pd.Series(cal_ret)
    sig_2d = s.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=float) * np.sqrt(8760.0)
    sig_20d = s.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=float) * np.sqrt(8760.0)
    eff = np.where(np.isfinite(sig_2d) & np.isfinite(sig_20d), np.maximum(sig_2d, sig_20d), np.nan)
    return eff[cal_idx]


def target_weights(ctx, params):
    profile_key = (params or {}).get("profile", "p01")
    cfg = PROFILES[profile_key]
    shift_ms = cfg["phase_shift_h"] * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms
    H = cfg["H"]
    k_lag = 3 * H
    alphas = 0.5 ** (np.arange(0, k_lag + 1, dtype=float) / float(H))
    w_tot = float(alphas.sum())
    floor_m = 0.025 / np.sqrt(H / 6.0)
    tail_len = max(2 * H, 6)

    weights = pd.DataFrame(0.0, index=ctx.index, columns=SYMBOLS, dtype=float)
    bar_open_ts = ctx.index.to_numpy(dtype=np.int64)
    n_bars = len(bar_open_ts)
    if n_bars == 0:
        return weights

    bar_close_ts = bar_open_ts + BAR_MS
    max_close_ts = int(bar_close_ts[-1])
    cid_0 = int(block_cid(int(bar_close_ts[0]), shift_ms))
    cid_last = int(block_cid(max_close_ts, shift_ms))
    n_blk = cid_last - cid_0 + 1
    blk_close_ts = (np.arange(cid_0, cid_last + 1, dtype=np.int64) * BLOCK_MS) + shift_ms
    blk_start_ts = blk_close_ts - BLOCK_MS
    close_ts_to_bar = {int(ts): i for i, ts in enumerate(bar_close_ts)}

    hb_df = None
    metric_df = None
    mode = cfg["mode"]
    if mode == "hb_oi":
        raw_hb = ctx.hyblock("hb_open_interest")
        hb_df = raw_hb[
            raw_hb["symbol"].isin(SYMBOLS)
            & raw_hb["exchange"].isin(cfg["venues"])
            & (raw_hb["variant"] == "none")
            & (raw_hb["available_ts"] <= max_close_ts)
        ]
    elif mode == "metrics_oi":
        metric_df = ctx.metric("oi")
    elif mode == "metrics_oival":
        metric_df = ctx.metric("oi_value")

    for sym in SYMBOLS:
        close_px = ctx.close[sym].to_numpy(dtype=float, na_value=np.nan)
        sigma_eff = compute_1h_sigma_eff(bar_open_ts, close_px)

        r_8h = np.full(n_blk, np.nan, dtype=float)
        block_has_close_bar = np.zeros(n_blk, dtype=bool)
        for b in range(n_blk):
            i_end = close_ts_to_bar.get(int(blk_close_ts[b]), -1)
            if i_end >= 0 and np.isfinite(close_px[i_end]) and close_px[i_end] > 0.0:
                block_has_close_bar[b] = True
                i_start = close_ts_to_bar.get(int(blk_start_ts[b]), -1)
                if i_start >= 0 and np.isfinite(close_px[i_start]) and close_px[i_start] > 0.0:
                    rv = float(np.log(close_px[i_end] / close_px[i_start]))
                    if np.isfinite(rv) and abs(rv) <= 1.0 and blk_close_ts[b] >= raw_start_ms:
                        r_8h[b] = rv

        delta_o_map = {}
        if mode == "hb_oi":
            sym_hb = hb_df[hb_df["symbol"] == sym]
            for v in cfg["venues"]:
                v_rows = sym_hb[sym_hb["exchange"] == v]
                arr = np.full(n_blk, np.nan, dtype=float)
                if len(v_rows) > 0:
                    avail = v_rows["available_ts"].to_numpy(dtype=np.int64)
                    idx = np.searchsorted(bar_close_ts, avail, side="left")
                    clamped = np.minimum(idx, n_bars - 1)
                    row_cid = block_cid(avail, shift_ms)
                    bar_cid = block_cid(bar_close_ts[clamped], shift_ms)
                    aligned = (idx < n_bars) & (bar_cid == row_cid)
                    if np.any(aligned):
                        avail = avail[aligned]
                        ts_col = v_rows["ts"].to_numpy(dtype=np.int64)[aligned]
                        cval = v_rows["close"].to_numpy(dtype=float, na_value=np.nan)[aligned]
                        b_arr = row_cid[aligned] - cid_0
                        valid_b = (b_arr >= 0) & (b_arr < n_blk)
                        avail = avail[valid_b]
                        ts_col = ts_col[valid_b]
                        cval = cval[valid_b]
                        b_arr = b_arr[valid_b]

                        is_corrupt = (~np.isnan(cval)) & ((~np.isfinite(cval)) | (cval <= 0.0))
                        corrupt_cnt = np.bincount(b_arr[is_corrupt], minlength=n_blk)

                        good = np.isfinite(cval) & (cval > 0.0)
                        avail = avail[good]
                        ts_col = ts_col[good]
                        cval = cval[good]
                        b_arr = b_arr[good]
                        if len(avail) > 0:
                            order = np.lexsort((ts_col, avail))
                            avail = avail[order]
                            cval = cval[order]
                            b_arr = b_arr[order]
                            keep = np.empty(len(avail), dtype=bool)
                            keep[:-1] = avail[:-1] != avail[1:]
                            keep[-1] = True
                            avail = avail[keep]
                            cval = cval[keep]
                            b_arr = b_arr[keep]

                            uniq_b, start_idx, counts = np.unique(b_arr, return_index=True, return_counts=True)
                            for ub, st, cnt in zip(uniq_b, start_idx, counts):
                                if (not block_has_close_bar[ub]) or corrupt_cnt[ub] > 0 or cnt < 48 or blk_close_ts[ub] < raw_start_ms:
                                    continue
                                sl_a = avail[st:st + cnt]
                                sl_c = cval[st:st + cnt]
                                if float(np.max(sl_c) - np.min(sl_c)) <= 1e-12:
                                    continue
                                first_mask = sl_a <= (blk_start_ts[ub] + BOUNDARY_MS)
                                last_mask = sl_a > (blk_close_ts[ub] - BOUNDARY_MS)
                                if (not np.any(first_mask)) or (not np.any(last_mask)):
                                    continue
                                med_first = float(np.median(sl_c[first_mask][:5]))
                                med_last = float(np.median(sl_c[last_mask][-5:]))
                                if med_first > 0.0 and med_last > 0.0:
                                    do_val = float(np.log(med_last / med_first))
                                    if np.isfinite(do_val) and abs(do_val) <= 1.0:
                                        arr[ub] = do_val

                streak = 0
                for b in range(n_blk):
                    if np.isfinite(arr[b]):
                        if abs(arr[b]) <= 1e-12:
                            streak += 1
                            if streak >= 3:
                                arr[b] = np.nan
                        else:
                            streak = 0
                delta_o_map[v] = arr

        elif mode in ("metrics_oi", "metrics_oival"):
            m_vals = metric_df[sym].to_numpy(dtype=float, na_value=np.nan)
            arr = np.full(n_blk, np.nan, dtype=float)
            for b in range(n_blk):
                if (not block_has_close_bar[b]) or blk_close_ts[b] < raw_start_ms:
                    continue
                i_start = close_ts_to_bar.get(int(blk_start_ts[b]), -1)
                i_end = close_ts_to_bar.get(int(blk_close_ts[b]), -1)
                if i_start < 0 or i_end < 0:
                    continue
                pre_vals = []
                win_vals = []
                corrupt = False
                b_start_i = int(blk_start_ts[b])
                for h_step in range(-2, 9):
                    idx_h = close_ts_to_bar.get(b_start_i + h_step * BAR_MS, -1)
                    if idx_h >= 0:
                        mv = m_vals[idx_h]
                        if not np.isnan(mv):
                            if (not np.isfinite(mv)) or (mv <= 0.0):
                                corrupt = True
                                break
                            if h_step <= 0:
                                pre_vals.append(float(mv))
                            else:
                                win_vals.append(float(mv))
                if corrupt or len(pre_vals) < 2 or len(set(pre_vals)) < 2 or len(win_vals) < 6 or len(set(win_vals)) < 4:
                    continue
                v0 = m_vals[i_start]
                v8 = m_vals[i_end]
                if np.isfinite(v0) and v0 > 0.0 and np.isfinite(v8) and v8 > 0.0:
                    do_val = float(np.log(v8 / v0))
                    if np.isfinite(do_val) and abs(do_val) <= 1.0:
                        arr[b] = do_val
            streak = 0
            for b in range(n_blk):
                if np.isfinite(arr[b]):
                    if abs(arr[b]) <= 1e-12:
                        streak += 1
                        if streak >= 3:
                            arr[b] = np.nan
                    else:
                        streak = 0
            delta_o_map[cfg["venues"][0]] = arr

        w_arr = np.zeros(n_bars, dtype=float)
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None

        ols_mode = cfg["ols_mode"]
        center_u = cfg["center_u"]
        pool_mode = cfg["pool_mode"]
        min_venues = cfg["min_venues"]
        side_filter = cfg["side_filter"]
        sign_mult = float(cfg["sign_mult"])
        delay_blocks = cfg["delay_blocks"]
        venues = cfg["venues"]

        for t in range(n_bars):
            ct = int(bar_close_ts[t])
            px = close_px[t]
            fresh_event = False

            if (not np.isfinite(px)) or (px <= 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                w_arr[t] = 0.0
                continue

            if ((ct - shift_ms) % BLOCK_MS == 0) and (ct >= active_start_ms):
                b_idx = int(block_cid(ct, shift_ms) - cid_0)
                eval_idx = b_idx - delay_blocks
                sig_valid = False
                flat_db = False
                z_m = np.nan

                if eval_idx >= 0:
                    w90_s = max(0, eval_idx - W_90 + 1)
                    wext_s = max(0, w90_s - k_lag)
                    ext_len = eval_idx - wext_s + 1
                    w90_offset = w90_s - wext_s
                    w90_len = eval_idx - w90_s + 1

                    q_pool = np.full(ext_len, np.nan, dtype=float)
                    r_ext = r_8h[wext_s:eval_idx + 1]
                    r_90 = r_ext[w90_offset:]

                    if mode in ("price_trend", "price_rev"):
                        j_mask = np.isfinite(r_90)
                        if int(j_mask.sum()) >= MIN_VALID_90 and float(np.std(r_90[j_mask], ddof=1)) > 1e-9:
                            scale_r = max(1.4826 * float(np.median(np.abs(r_90[j_mask]))), SCALE_FLOOR)
                            s_dir = 1.0 if mode == "price_trend" else -1.0
                            q_pool = np.where(np.isfinite(r_ext), s_dir * np.tanh(r_ext / (2.0 * scale_r)), np.nan)
                    else:
                        q_by_v = {}
                        r_ext_fin = np.isfinite(r_ext)
                        r_90_fin = r_ext_fin[w90_offset:]
                        for v in venues:
                            do_ext = delta_o_map[v][wext_s:eval_idx + 1]
                            do_ext_fin = np.isfinite(do_ext)
                            j_mask = do_ext_fin[w90_offset:] & r_90_fin
                            n_j = int(j_mask.sum())
                            if n_j < MIN_VALID_90:
                                continue
                            joint_ext = do_ext_fin & r_ext_fin
                            if ols_mode == "none":
                                u_ext = np.where(joint_ext, do_ext, np.nan)
                            else:
                                do_90 = do_ext[w90_offset:]
                                j_indices = np.flatnonzero(j_mask)
                                sort_ord = np.lexsort((j_indices, np.abs(r_90[j_indices])))
                                n_calm = int(np.floor(0.75 * n_j))
                                calm_idx = j_indices[sort_ord[:n_calm]]
                                x = r_90[calm_idx]
                                y = do_90[calm_idx]
                                xc = x - float(np.mean(x))
                                yc = y - float(np.mean(y))
                                var_x = float(np.dot(xc, xc))
                                if (var_x / n_calm) <= 1e-10:
                                    continue
                                raw_beta = float(np.dot(xc, yc) / var_x)
                                if ols_mode == "ols_2.0":
                                    beta_r = float(np.clip(raw_beta, -2.0, 2.0))
                                elif ols_mode == "ols_1.25":
                                    beta_r = float(np.clip(raw_beta, -1.25, 1.25))
                                else:
                                    beta_r = float(np.round(np.clip(raw_beta, -1.0, 1.0)))
                                u_ext = np.where(joint_ext, do_ext - beta_r * r_ext, np.nan)
                            u_90 = u_ext[w90_offset:]
                            if center_u:
                                med_u = float(np.median(u_90[j_mask]))
                                u_ext = u_ext - med_u
                                u_90 = u_ext[w90_offset:]
                            if float(np.std(u_90[j_mask], ddof=1)) <= 1e-9:
                                continue
                            scale_o = max(1.4826 * float(np.median(np.abs(u_90[j_mask]))), SCALE_FLOOR)
                            q_by_v[v] = np.where(
                                np.isfinite(u_ext),
                                sign_mult * (-1.0) * np.tanh(u_ext / (2.0 * scale_o)),
                                np.nan,
                            )

                        if pool_mode == "balanced_50_50":
                            coin_list = [v for v in COIN3 if v in q_by_v]
                            has_lin = "binance_perp_stable" in q_by_v
                            if len(coin_list) > 0:
                                coin_mat = np.vstack([q_by_v[v] for v in coin_list])
                                coin_fin = np.isfinite(coin_mat)
                                coin_cnt = coin_fin.sum(axis=0)
                                coin_sum = np.where(coin_fin, coin_mat, 0.0).sum(axis=0)
                                coin_mean = np.divide(
                                    coin_sum,
                                    coin_cnt.astype(float),
                                    out=np.full(ext_len, np.nan, dtype=float),
                                    where=coin_cnt > 0,
                                )
                                if has_lin:
                                    lin_arr = q_by_v["binance_perp_stable"]
                                    lin_fin = np.isfinite(lin_arr)
                                    both_ok = lin_fin & (coin_cnt >= 1)
                                    fb_ok = (~lin_fin) & (coin_cnt >= 2)
                                    q_pool[both_ok] = 0.5 * lin_arr[both_ok] + 0.5 * coin_mean[both_ok]
                                    q_pool[fb_ok] = coin_mean[fb_ok]
                                else:
                                    fb_ok = coin_cnt >= 2
                                    q_pool[fb_ok] = coin_mean[fb_ok]
                        else:
                            act_v = list(q_by_v.keys())
                            if len(act_v) >= min_venues:
                                mat = np.vstack([q_by_v[v] for v in act_v])
                                fin_m = np.isfinite(mat)
                                cnt_m = fin_m.sum(axis=0)
                                ok_cols = cnt_m >= min_venues
                                if np.any(ok_cols):
                                    sum_m = np.where(fin_m[:, ok_cols], mat[:, ok_cols], 0.0).sum(axis=0)
                                    q_pool[ok_cols] = sum_m / cnt_m[ok_cols].astype(float)

                    fin_all = np.isfinite(q_pool)
                    q_zero = np.where(fin_all, q_pool, 0.0)
                    fin_f = fin_all.astype(float)
                    w_sum_90 = np.convolve(fin_f, alphas, mode="full")[w90_offset:ext_len]
                    num_90 = np.convolve(q_zero, alphas, mode="full")[w90_offset:ext_len]
                    ok_m = (
                        (blk_close_ts[w90_s:eval_idx + 1] >= mean_start_ms)
                        & fin_all[w90_offset:ext_len]
                        & (w_sum_90 >= 0.50 * w_tot)
                    )
                    m_90 = np.divide(
                        num_90,
                        w_sum_90,
                        out=np.full(w90_len, np.nan, dtype=float),
                        where=ok_m,
                    )

                    m_cur = m_90[-1]
                    m_valid = m_90[np.isfinite(m_90)]
                    if np.isfinite(m_cur) and len(m_valid) >= MIN_VALID_90:
                        sig_valid = True
                        last_valid_dec_ts = ct
                        sd_m = float(np.std(m_valid, ddof=1))
                        tail_slice = q_pool[max(0, ext_len - tail_len):ext_len]
                        tail_q = tail_slice[np.isfinite(tail_slice)]
                        flat_db = (sd_m <= 1e-9) or (len(tail_q) >= 2 and float(tail_q.max() - tail_q.min()) <= 1e-12)
                        rms_m = float(np.sqrt(np.mean(m_valid * m_valid)))
                        z_m = float(m_cur / max(rms_m, floor_m))

                if sig_valid:
                    if flat_db:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        fresh_event = True
                    else:
                        new_dir = 0
                        if z_m >= Z_ENTRY and side_filter != "short_only":
                            new_dir = 1
                        elif z_m <= -Z_ENTRY and side_filter != "long_only":
                            new_dir = -1

                        if new_dir != 0 and new_dir != dir_state:
                            if np.isfinite(sigma_eff[t]):
                                eff = max(float(sigma_eff[t]), VOL_FLOOR)
                                locked_w = min(W_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                dir_state = new_dir
                                fresh_event = True
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_event = True
                        elif dir_state == 1 and z_m <= Z_EXIT:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_event = True
                        elif dir_state == -1 and z_m >= -Z_EXIT:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_event = True

            if dir_state != 0:
                if (last_valid_dec_ts is None) or ((ct - last_valid_dec_ts) // BLOCK_MS >= 4):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    fresh_event = True

            if dir_state != 0 and (not fresh_event) and np.isfinite(sigma_eff[t]):
                eff_now = max(float(sigma_eff[t]), VOL_FLOOR)
                if eff_now >= TRIM_MULT * locked_sigma:
                    locked_w = min(locked_w, min(W_CAP, VOL_TARGET / eff_now), locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            w_arr[t] = float(dir_state) * locked_w

        weights[sym] = w_arr

    gross = weights.abs().sum(axis=1)
    over = gross > 1.0
    if bool(over.any()):
        weights.loc[over] = weights.loc[over].div(gross[over], axis=0)
    return weights
