import math
import numpy as np
import pandas as pd

TIMEFRAME = "1h"
DATASETS = ["hb_global_accounts", "metrics_5m"]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]

COIN3 = ("binance_perp_coin", "bybit_perp_coin", "okx_perp_coin")
NONBIN2 = ("bybit_perp_coin", "okx_perp_coin")

PROFILE_CFG = {
    "p01": {"mode": "coin3_consensus", "ex": COIN3, "min_v": 2, "L": 15, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p02": {"mode": "coin3_consensus", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p03": {"mode": "coin3_consensus", "ex": COIN3, "min_v": 2, "L": 30, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p04": {"mode": "nonbin_coin2", "ex": NONBIN2, "min_v": 2, "L": 15, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p05": {"mode": "nonbin_coin2", "ex": NONBIN2, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p06": {"mode": "nonbin_coin2", "ex": NONBIN2, "min_v": 2, "L": 30, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p07": {"mode": "bin_coin_only", "ex": ("binance_perp_coin",), "min_v": 1, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p08": {"mode": "bybit_coin_only", "ex": ("bybit_perp_coin",), "min_v": 1, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p09": {"mode": "okx_coin_only", "ex": ("okx_perp_coin",), "min_v": 1, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p10": {"mode": "bin_usdtm_only", "ex": ("binance_perp_stable",), "min_v": 1, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p11": {"mode": "coin3_strict3", "ex": COIN3, "min_v": 3, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p12": {"mode": "coin_minus_usdtm_spread", "ex": COIN3 + ("binance_perp_stable",), "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p13": {"mode": "sep_std_coin3", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p14": {"mode": "metrics_5m_only", "ex": (), "min_v": 1, "L": 15, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p15": {"mode": "metrics_5m_only", "ex": (), "min_v": 1, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p16": {"mode": "metrics_5m_only", "ex": (), "min_v": 1, "L": 30, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p17": {"mode": "price_spread_trend", "ex": (), "min_v": 1, "L": 15, "sign": 1, "gate": "z90", "pair": "beta", "delay": 0},
    "p18": {"mode": "price_spread_trend", "ex": (), "min_v": 1, "L": 21, "sign": 1, "gate": "z90", "pair": "beta", "delay": 0},
    "p19": {"mode": "price_spread_trend", "ex": (), "min_v": 1, "L": 30, "sign": 1, "gate": "z90", "pair": "beta", "delay": 0},
    "p20": {"mode": "price_spread_reversion", "ex": (), "min_v": 1, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 0},
    "p21": {"mode": "coin3_delay8h", "ex": COIN3, "min_v": 2, "L": 15, "sign": -1, "gate": "z90", "pair": "beta", "delay": 1},
    "p22": {"mode": "coin3_delay8h", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "beta", "delay": 1},
    "p23": {"mode": "coin3_delay8h", "ex": COIN3, "min_v": 2, "L": 30, "sign": -1, "gate": "z90", "pair": "beta", "delay": 1},
    "p24": {"mode": "coin3_sign_flip", "ex": COIN3, "min_v": 2, "L": 21, "sign": 1, "gate": "z90", "pair": "beta", "delay": 0},
    "p25": {"mode": "coin3_rank60_legacy", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "rank60_legacy", "pair": "beta", "delay": 0},
    "p26": {"mode": "coin3_z180_matched", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z180", "pair": "beta", "delay": 0},
    "p27": {"mode": "coin3_dollar_neutral", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "dollar", "delay": 0},
    "p28": {"mode": "coin3_eth_only", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "eth_only", "delay": 0},
    "p29": {"mode": "coin3_btc_only", "ex": COIN3, "min_v": 2, "L": 21, "sign": -1, "gate": "z90", "pair": "btc_only", "delay": 0},
}

BAR_MS = 3600000
BLOCK_MS = 28800000
BUCKET_5M_MS = 300000
RAW_START_MS = 1703232000000
MEAN_START_MS = 1704067200000
ACTIVE_START_MS = 1711929600000

PAIR_TGT = 0.07
PAIR_FLR = 0.14
PAIR_CAP = 0.50
SGL_TGT = 0.0525
SGL_FLR = 0.15
SGL_CAP = 0.35
BETA_MIN = 0.50
BETA_MAX = 2.00
COMPOSITE_FLOOR = 0.20
FLOOR_R_POS = 0.02
FLOOR_R_PX = 1e-4
SQRT_8760 = math.sqrt(8760.0)


def block_cid(ts):
    return (ts - 1) // BLOCK_MS + 1


def std_ddof1(vals):
    n = len(vals)
    if n < 2:
        return math.nan
    d = vals - float(np.mean(vals))
    var = float(np.dot(d, d)) / (n - 1)
    if (not math.isfinite(var)) or var < 0.0:
        return math.nan
    return math.sqrt(var)


def smooth_series(arr, block_close_ts, lookback_l, min_l):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    for c in range(n):
        if block_close_ts[c] >= MEAN_START_MS and np.isfinite(arr[c]):
            lo = 0 if c - lookback_l + 1 < 0 else c - lookback_l + 1
            win = arr[lo : c + 1]
            fin = win[np.isfinite(win)]
            if len(fin) >= min_l:
                out[c] = float(np.mean(fin))
    return out


def target_weights(ctx, params):
    profile = "p02" if not params else str(params.get("profile", "p02"))
    if profile not in PROFILE_CFG:
        raise ValueError("Unknown profile: " + profile)
    cfg = PROFILE_CFG[profile]
    mode = cfg["mode"]
    ex_tuple = cfg["ex"]
    min_v = cfg["min_v"]
    lookback_l = cfg["L"]
    min_l = math.ceil(0.50 * lookback_l)
    sign_val = float(cfg["sign"])
    gate = cfg["gate"]
    pair_mode = cfg["pair"]
    delay_blocks = cfg["delay"]

    n_bars = len(ctx.index)
    if n_bars == 0:
        return pd.DataFrame(
            {"BTCUSDT": np.empty(0, dtype=np.float64), "ETHUSDT": np.empty(0, dtype=np.float64)},
            index=ctx.index,
            columns=["BTCUSDT", "ETHUSDT"],
            dtype=np.float64,
        )

    bar_start_ts = np.asarray(ctx.index, dtype=np.int64)
    bar_close_ts = bar_start_ts + BAR_MS

    btc_ser = ctx.close["BTCUSDT"]
    eth_ser = ctx.close["ETHUSDT"]
    btc_notna = pd.notna(btc_ser).to_numpy(dtype=bool)
    eth_notna = pd.notna(eth_ser).to_numpy(dtype=bool)
    c_btc = btc_ser.to_numpy(dtype=np.float64, na_value=np.nan)
    c_eth = eth_ser.to_numpy(dtype=np.float64, na_value=np.nan)
    valid_px = (
        btc_notna
        & np.isfinite(c_btc)
        & (c_btc > 0.0)
        & eth_notna
        & np.isfinite(c_eth)
        & (c_eth > 0.0)
    )

    t0 = int(bar_start_ts[0])
    t_last = int(bar_start_ts[-1])
    cal_1h_len = int((t_last - t0) // BAR_MS) + 1
    g_idx = (bar_start_ts - t0) // BAR_MS

    grid_btc = np.full(cal_1h_len, np.nan, dtype=np.float64)
    grid_eth = np.full(cal_1h_len, np.nan, dtype=np.float64)
    if np.any(valid_px):
        g_valid = g_idx[valid_px]
        grid_btc[g_valid] = c_btc[valid_px]
        grid_eth[g_valid] = c_eth[valid_px]

    r_btc = np.full(cal_1h_len, np.nan, dtype=np.float64)
    r_eth = np.full(cal_1h_len, np.nan, dtype=np.float64)
    if cal_1h_len >= 2:
        ok_b = (
            np.isfinite(grid_btc[1:])
            & (grid_btc[1:] > 0.0)
            & np.isfinite(grid_btc[:-1])
            & (grid_btc[:-1] > 0.0)
        )
        ok_e = (
            np.isfinite(grid_eth[1:])
            & (grid_eth[1:] > 0.0)
            & np.isfinite(grid_eth[:-1])
            & (grid_eth[:-1] > 0.0)
        )
        if np.any(ok_b):
            r_btc[1:][ok_b] = np.log(grid_btc[1:][ok_b] / grid_btc[:-1][ok_b])
        if np.any(ok_e):
            r_eth[1:][ok_e] = np.log(grid_eth[1:][ok_e] / grid_eth[:-1][ok_e])
    r_valid = np.isfinite(r_btc) & np.isfinite(r_eth)

    beta_cache = {}

    def get_hat_beta(bar_pos):
        cached = beta_cache.get(bar_pos)
        if cached is not None:
            return cached
        g = int(g_idx[bar_pos])
        lo = 0 if g - 1439 < 0 else g - 1439
        sl_m = r_valid[lo : g + 1]
        n_obs = int(np.sum(sl_m))
        res = math.nan
        if n_obs >= 720:
            rb = r_btc[lo : g + 1][sl_m]
            re = r_eth[lo : g + 1][sl_m]
            dx = rb - float(np.mean(rb))
            dy = re - float(np.mean(re))
            vx = float(np.dot(dx, dx))
            cxy = float(np.dot(dx, dy))
            var_x = vx / (n_obs - 1)
            cov_xy = cxy / (n_obs - 1)
            if math.isfinite(var_x) and math.isfinite(cov_xy) and var_x > 1e-12 and cov_xy > 0.0:
                raw_b = cov_xy / var_x
                if math.isfinite(raw_b):
                    if raw_b < BETA_MIN:
                        res = BETA_MIN
                    elif raw_b > BETA_MAX:
                        res = BETA_MAX
                    else:
                        res = raw_b
        beta_cache[bar_pos] = res
        return res

    def sigma_eff(u_e, u_b, g):
        if g < 240:
            return math.nan
        s480 = 0 if g - 479 < 0 else g - 479
        s120 = 0 if g - 119 < 0 else g - 119
        sl = slice(s480, g + 1)
        m480 = r_valid[sl]
        n480 = int(np.sum(m480))
        if n480 < 240:
            return math.nan
        off = s120 - s480
        m120 = m480[off:]
        n120 = int(np.sum(m120))
        if n120 < 60:
            return math.nan
        re_w = r_eth[sl]
        rb_w = r_btc[sl]
        rp480 = u_e * re_w[m480] + u_b * rb_w[m480]
        d480 = rp480 - float(np.mean(rp480))
        v480 = float(np.dot(d480, d480)) / (n480 - 1)
        if (not math.isfinite(v480)) or v480 < 0.0:
            return math.nan
        s20 = math.sqrt(v480) * SQRT_8760
        rp120 = u_e * re_w[off:][m120] + u_b * rb_w[off:][m120]
        d120 = rp120 - float(np.mean(rp120))
        v120 = float(np.dot(d120, d120)) / (n120 - 1)
        if (not math.isfinite(v120)) or v120 < 0.0:
            return math.nan
        s5 = math.sqrt(v120) * SQRT_8760
        if math.isfinite(s5) and math.isfinite(s20):
            return s5 if s5 >= s20 else s20
        return math.nan

    cid_min = int(block_cid(bar_close_ts[0]))
    cid_max = int(block_cid(bar_close_ts[-1]))
    cal_cids = np.arange(cid_min, cid_max + 1, dtype=np.int64)
    n_cids = len(cal_cids)
    block_close_ts = cal_cids * BLOCK_MS
    close_bar_map = {}
    for t in range(n_bars):
        close_bar_map[int(bar_close_ts[t])] = t
    block_has_close_bar = np.array([int(ts) in close_bar_map for ts in block_close_ts], dtype=bool)
    raw_start_mask = block_close_ts >= RAW_START_MS

    r_src = {}
    m_src = {}
    x_eth_src = {}
    x_btc_src = {}
    m_eth_src = {}
    m_btc_src = {}

    if len(ex_tuple) > 0:
        active_pool = list(ex_tuple)
        for v in active_pool:
            r_src[v] = np.full(n_cids, np.nan, dtype=np.float64)
            if mode == "sep_std_coin3":
                x_eth_src[v] = np.full(n_cids, np.nan, dtype=np.float64)
                x_btc_src[v] = np.full(n_cids, np.nan, dtype=np.float64)

        rows = ctx.hyblock("hb_global_accounts")
        if rows is not None and len(rows) > 0:
            ex_set = set(ex_tuple)
            sel = (
                rows["exchange"].isin(ex_set)
                & rows["symbol"].isin(("BTCUSDT", "ETHUSDT"))
                & (rows["variant"] == "native")
                & pd.notna(rows["available_ts"])
                & pd.notna(rows["ts"])
            ).to_numpy(dtype=bool)
            if np.any(sel):
                sel_idx = np.flatnonzero(sel)
                avail_sel = rows["available_ts"].iloc[sel_idx].to_numpy(dtype=np.int64)
                idx = np.searchsorted(bar_close_ts, avail_sel, side="left")
                idx_clamped = np.minimum(idx, n_bars - 1)
                avail_cid = block_cid(avail_sel)
                bar_cid_matched = block_cid(bar_close_ts[idx_clamped])
                keep = (idx < n_bars) & (bar_cid_matched == avail_cid)
                if np.any(keep):
                    sel_idx = sel_idx[keep]
                    cid_all = avail_cid[keep] - cid_min
                    avail_all = avail_sel[keep]
                    ts_all = rows["ts"].iloc[sel_idx].to_numpy(dtype=np.int64)
                    sym_all = rows["symbol"].iloc[sel_idx].to_numpy()
                    ex_all = rows["exchange"].iloc[sel_idx].to_numpy()

                    lp_s = rows["long_pct"].iloc[sel_idx]
                    sp_s = rows["short_pct"].iloc[sel_idx]
                    lr_s = rows["ls_ratio"].iloc[sel_idx]
                    lp_notna = pd.notna(lp_s).to_numpy(dtype=bool)
                    sp_notna = pd.notna(sp_s).to_numpy(dtype=bool)
                    lr_notna = pd.notna(lr_s).to_numpy(dtype=bool)
                    lp_arr = lp_s.to_numpy(dtype=np.float64, na_value=np.nan)
                    sp_arr = sp_s.to_numpy(dtype=np.float64, na_value=np.nan)
                    lr_arr = lr_s.to_numpy(dtype=np.float64, na_value=np.nan)

                    hard_bad_all = (
                        (lp_notna & ((~np.isfinite(lp_arr)) | (lp_arr < 0.0) | (lp_arr > 100.5)))
                        | (sp_notna & ((~np.isfinite(sp_arr)) | (sp_arr < 0.0) | (sp_arr > 100.5)))
                        | (lr_notna & ((~np.isfinite(lr_arr)) | (lr_arr < 0.0)))
                    )
                    non_empty_all = lp_notna | sp_notna | lr_notna
                    both_pct_ok_base = (~hard_bad_all) & lp_notna & sp_notna
                    sum_pct = np.full(len(sel_idx), np.nan, dtype=np.float64)
                    if np.any(both_pct_ok_base):
                        sum_pct[both_pct_ok_base] = lp_arr[both_pct_ok_base] + sp_arr[both_pct_ok_base]
                    pct_ok_all = (
                        both_pct_ok_base
                        & (lp_arr > 0.0)
                        & (sp_arr > 0.0)
                        & (
                            ((sum_pct >= 98.5) & (sum_pct <= 101.5))
                            | ((sum_pct >= 0.985) & (sum_pct <= 1.015))
                        )
                    )
                    lr_ok_all = (~hard_bad_all) & (~pct_ok_all) & lr_notna & (lr_arr > 0.0) & (lr_arr <= 1000.0)
                    x_row_all = np.full(len(sel_idx), np.nan, dtype=np.float64)
                    if np.any(pct_ok_all):
                        x_row_all[pct_ok_all] = np.log(lp_arr[pct_ok_all] / sp_arr[pct_ok_all])
                    if np.any(lr_ok_all):
                        x_row_all[lr_ok_all] = np.log(lr_arr[lr_ok_all])
                    x_valid_all = (pct_ok_all | lr_ok_all) & np.isfinite(x_row_all) & (np.abs(x_row_all) <= 6.0)
                    anom_all = non_empty_all & (~hard_bad_all) & (~x_valid_all)

                    for v in active_pool:
                        v_mask = ex_all == v
                        if not np.any(v_mask):
                            continue
                        mean_by_sym = {}
                        healthy_by_sym = {}
                        for sym in ("BTCUSDT", "ETHUSDT"):
                            sm = v_mask & (sym_all == sym)
                            if not np.any(sm):
                                mean_by_sym[sym] = np.full(n_cids, np.nan, dtype=np.float64)
                                healthy_by_sym[sym] = np.zeros(n_cids, dtype=bool)
                                continue
                            s_cid = cid_all[sm]
                            s_hb = hard_bad_all[sm]
                            s_ne = non_empty_all[sm]
                            s_an = anom_all[sm]
                            s_xv = x_valid_all[sm]

                            corrupt_8h = np.bincount(s_cid[s_hb], minlength=n_cids)
                            non_empty_8h = np.bincount(s_cid[s_ne], minlength=n_cids)
                            anom_8h = np.bincount(s_cid[s_an], minlength=n_cids)
                            anom_frac = anom_8h / np.maximum(non_empty_8h, 1)

                            if np.any(s_xv):
                                v_cid = s_cid[s_xv]
                                v_avail = avail_all[sm][s_xv]
                                v_ts = ts_all[sm][s_xv]
                                v_x = x_row_all[sm][s_xv]
                                order = np.lexsort((v_ts, v_avail))
                                v_cid = v_cid[order]
                                v_ts = v_ts[order]
                                v_x = v_x[order]
                                bucket_5m = v_ts // BUCKET_5M_MS
                                dedup_df = pd.DataFrame({"c": v_cid, "b": bucket_5m, "x": v_x})
                                dedup_df = dedup_df.drop_duplicates(subset=["c", "b"], keep="last")
                                d_cid = dedup_df["c"].to_numpy(dtype=np.int64)
                                d_x = dedup_df["x"].to_numpy(dtype=np.float64)
                                valid_8h = np.bincount(d_cid, minlength=n_cids)
                                sum_x = np.bincount(d_cid, weights=d_x, minlength=n_cids)
                                mean_x = np.where(valid_8h > 0, sum_x / np.maximum(valid_8h, 1), np.nan)
                            else:
                                valid_8h = np.zeros(n_cids, dtype=np.int64)
                                mean_x = np.full(n_cids, np.nan, dtype=np.float64)

                            healthy = (
                                block_has_close_bar
                                & (corrupt_8h == 0)
                                & (valid_8h >= 2)
                                & (anom_frac <= 0.10)
                            )
                            mean_by_sym[sym] = mean_x
                            healthy_by_sym[sym] = healthy

                        joint_h = healthy_by_sym["ETHUSDT"] & healthy_by_sym["BTCUSDT"] & raw_start_mask
                        r_src[v] = np.where(joint_h, mean_by_sym["ETHUSDT"] - mean_by_sym["BTCUSDT"], np.nan)
                        if mode == "sep_std_coin3":
                            x_eth_src[v] = np.where(joint_h, mean_by_sym["ETHUSDT"], np.nan)
                            x_btc_src[v] = np.where(joint_h, mean_by_sym["BTCUSDT"], np.nan)

    elif mode == "metrics_5m_only":
        active_pool = ["metrics_5m"]
        m_frame = ctx.metric("global_account_ls_ratio")
        cid_bar = block_cid(bar_close_ts) - cid_min
        mean_by_sym = {}
        healthy_by_sym = {}
        for sym in ("BTCUSDT", "ETHUSDT"):
            s_ser = m_frame[sym]
            val_notna = pd.notna(s_ser).to_numpy(dtype=bool)
            val = s_ser.to_numpy(dtype=np.float64, na_value=np.nan)
            hard_bad = val_notna & ((~np.isfinite(val)) | (val < 0.0))
            val_ok = val_notna & (~hard_bad) & (val > 0.0) & (val <= 1000.0)
            x_bar = np.full(n_bars, np.nan, dtype=np.float64)
            if np.any(val_ok):
                x_bar[val_ok] = np.log(val[val_ok])
            x_valid = val_ok & np.isfinite(x_bar) & (np.abs(x_bar) <= 6.0)
            anom_bar = val_notna & (~hard_bad) & (~x_valid)

            sum_hb = np.bincount(cid_bar[hard_bad], minlength=n_cids)
            sum_ne = np.bincount(cid_bar[val_notna], minlength=n_cids)
            sum_an = np.bincount(cid_bar[anom_bar], minlength=n_cids)
            sum_xv = np.bincount(cid_bar[x_valid], minlength=n_cids)
            sum_x = np.bincount(cid_bar[x_valid], weights=x_bar[x_valid], minlength=n_cids)
            mean_x = np.where(sum_xv > 0, sum_x / np.maximum(sum_xv, 1), np.nan)
            anom_frac = sum_an / np.maximum(sum_ne, 1)
            healthy = (
                block_has_close_bar
                & (sum_hb == 0)
                & (sum_xv >= 2)
                & (anom_frac <= 0.10)
            )
            mean_by_sym[sym] = mean_x
            healthy_by_sym[sym] = healthy

        joint_h = healthy_by_sym["ETHUSDT"] & healthy_by_sym["BTCUSDT"] & raw_start_mask
        r_src["metrics_5m"] = np.where(joint_h, mean_by_sym["ETHUSDT"] - mean_by_sym["BTCUSDT"], np.nan)

    else:
        active_pool = ["price_spread"]
        px_bad = (
            (btc_notna & ((~np.isfinite(c_btc)) | (c_btc <= 0.0)))
            | (eth_notna & ((~np.isfinite(c_eth)) | (c_eth <= 0.0)))
        )
        cid_bar = block_cid(bar_close_ts) - cid_min
        corrupt_px_8h = np.bincount(cid_bar[px_bad], minlength=n_cids)
        r_px = np.full(n_cids, np.nan, dtype=np.float64)
        for c in range(1, n_cids):
            if (
                block_close_ts[c] >= RAW_START_MS
                and block_has_close_bar[c]
                and block_has_close_bar[c - 1]
                and corrupt_px_8h[c] == 0
            ):
                t_cur = close_bar_map[int(block_close_ts[c])]
                t_prev = close_bar_map[int(block_close_ts[c - 1])]
                if valid_px[t_cur] and valid_px[t_prev]:
                    b_prev = get_hat_beta(t_prev)
                    if math.isfinite(b_prev):
                        u_e = 1.0 / (1.0 + b_prev)
                        u_b = -b_prev / (1.0 + b_prev)
                        r_val = u_e * math.log(c_eth[t_cur] / c_eth[t_prev]) + u_b * math.log(c_btc[t_cur] / c_btc[t_prev])
                        if math.isfinite(r_val):
                            r_px[c] = r_val
        r_src["price_spread"] = r_px

    for v in active_pool:
        m_src[v] = smooth_series(r_src[v], block_close_ts, lookback_l, min_l)
        if mode == "sep_std_coin3":
            m_eth_src[v] = smooth_series(x_eth_src[v], block_close_ts, lookback_l, min_l)
            m_btc_src[v] = smooth_series(x_btc_src[v], block_close_ts, lookback_l, min_l)

    floor_r = FLOOR_R_PX if mode in ("price_spread_trend", "price_spread_reversion") else FLOOR_R_POS

    def eval_signal(eval_c):
        if eval_c < 0:
            return (False, False, False, False, False, False)
        if gate == "z90":
            sc_lo = 0 if eval_c - 269 < 0 else eval_c - 269
            min_sc = 135
            rk_lo = -1
        elif gate == "z180":
            sc_lo = 0 if eval_c - 539 < 0 else eval_c - 539
            min_sc = 180
            rk_lo = -1
        else:
            sc_lo = 0 if eval_c - 539 < 0 else eval_c - 539
            min_sc = 180
            rk_lo = 0 if eval_c - 179 < 0 else eval_c - 179
        sc_hi = eval_c + 1
        win_len = sc_hi - sc_lo
        r_lo = 0 if eval_c - lookback_l + 1 < 0 else eval_c - lookback_l + 1

        data_ok_map = {}
        active_map = {}
        for v in active_pool:
            if mode == "sep_std_coin3":
                me_sl = m_eth_src[v][sc_lo:sc_hi]
                mb_sl = m_btc_src[v][sc_lo:sc_hi]
                ve = me_sl[np.isfinite(me_sl)]
                vb = mb_sl[np.isfinite(mb_sl)]
                dok = bool(
                    np.isfinite(m_eth_src[v][eval_c])
                    and np.isfinite(m_btc_src[v][eval_c])
                    and len(ve) >= min_sc
                    and len(vb) >= min_sc
                )
                if dok:
                    sde = std_ddof1(ve)
                    sdb = std_ddof1(vb)
                    rw = r_src[v][r_lo:sc_hi]
                    rw = rw[np.isfinite(rw)]
                    ew = x_eth_src[v][r_lo:sc_hi]
                    ew = ew[np.isfinite(ew)]
                    bw = x_btc_src[v][r_lo:sc_hi]
                    bw = bw[np.isfinite(bw)]
                    stuck = bool(
                        (not math.isfinite(sde))
                        or (not math.isfinite(sdb))
                        or sde <= 1e-6
                        or sdb <= 1e-6
                        or (len(rw) >= 2 and float(np.ptp(rw)) <= 1e-12)
                        or (len(ew) >= 2 and float(np.ptp(ew)) <= 1e-12)
                        or (len(bw) >= 2 and float(np.ptp(bw)) <= 1e-12)
                    )
                else:
                    stuck = False
            else:
                mv_sl = m_src[v][sc_lo:sc_hi]
                vv = mv_sl[np.isfinite(mv_sl)]
                if rk_lo < 0:
                    rk_ok = True
                else:
                    rk_ok = int(np.sum(np.isfinite(m_src[v][rk_lo:sc_hi]))) >= 90
                dok = bool(np.isfinite(m_src[v][eval_c]) and len(vv) >= min_sc and rk_ok)
                if dok:
                    sdv = std_ddof1(vv)
                    rw = r_src[v][r_lo:sc_hi]
                    rw = rw[np.isfinite(rw)]
                    stuck = bool(
                        (not math.isfinite(sdv))
                        or sdv <= 1e-6
                        or (len(rw) >= 2 and float(np.ptp(rw)) <= 1e-12)
                    )
                else:
                    stuck = False
            data_ok_map[v] = dok
            active_map[v] = dok and (not stuck)

        if mode == "coin_minus_usdtm_spread":
            usdtm_v = "binance_perp_stable"
            a_coin = [v for v in COIN3 if active_map[v]]
            h_coin = [v for v in COIN3 if data_ok_map[v]]
            if not (len(a_coin) >= 2 and active_map[usdtm_v]):
                if len(h_coin) >= 2 and data_ok_map[usdtm_v]:
                    return (True, True, False, False, False, False)
                return (False, False, False, False, False, False)

            psi_coin_list = []
            for v in a_coin:
                msl = m_src[v][sc_lo:sc_hi]
                vv = msl[np.isfinite(msl)]
                med_v = float(np.median(vv))
                sd_v = std_ddof1(vv)
                s_v = sd_v if sd_v >= 0.02 else 0.02
                psi_coin_list.append(np.tanh((msl - med_v) / (2.0 * s_v)))
            psi_mat = np.vstack(psi_coin_list)
            fin_mat = np.isfinite(psi_mat)
            cnt = np.sum(fin_mat, axis=0)
            sums = np.sum(np.where(fin_mat, psi_mat, 0.0), axis=0)
            c_coin = np.where(cnt >= 2, sums / np.maximum(cnt, 1), np.nan)

            m_u = m_src[usdtm_v][sc_lo:sc_hi]
            vu = m_u[np.isfinite(m_u)]
            med_u0 = float(np.median(vu))
            sd_u0 = std_ddof1(vu)
            s_u0 = sd_u0 if sd_u0 >= 0.02 else 0.02
            psi_usdtm = np.tanh((m_u - med_u0) / (2.0 * s_u0))

            jmask = np.isfinite(c_coin) & np.isfinite(psi_usdtm)
            if (not jmask[-1]) or (int(np.sum(jmask)) < min_sc):
                return (False, False, False, False, False, False)
            c_j = c_coin[jmask]
            u_j = psi_usdtm[jmask]
            med_c = float(np.median(c_j))
            sd_c = std_ddof1(c_j)
            med_u = float(np.median(u_j))
            sd_u = std_ddof1(u_j)
            if (not math.isfinite(sd_c)) or (not math.isfinite(sd_u)) or sd_c <= 1e-6 or sd_u <= 1e-6:
                return (True, True, False, False, False, False)
            sd_bar = 0.5 * (sd_c + sd_u)
            sc_c = sd_c if sd_c >= COMPOSITE_FLOOR else COMPOSITE_FLOOR
            sc_u = sd_u if sd_u >= COMPOSITE_FLOOR else COMPOSITE_FLOOR
            eq_coin_j = (c_j - med_c) * (sd_bar / sc_c)
            eq_usdtm_j = (u_j - med_u) * (sd_bar / sc_u)
            d_raw = np.full(win_len, np.nan, dtype=np.float64)
            d_raw[jmask] = sign_val * (eq_coin_j - eq_usdtm_j)
        else:
            a_list = [v for v in active_pool if active_map[v]]
            h_list = [v for v in active_pool if data_ok_map[v]]
            if len(a_list) < min_v:
                if len(h_list) >= min_v:
                    return (True, True, False, False, False, False)
                return (False, False, False, False, False, False)
            psi_list = []
            if mode == "sep_std_coin3":
                for v in a_list:
                    me_sl = m_eth_src[v][sc_lo:sc_hi]
                    mb_sl = m_btc_src[v][sc_lo:sc_hi]
                    ve = me_sl[np.isfinite(me_sl)]
                    vb = mb_sl[np.isfinite(mb_sl)]
                    med_e = float(np.median(ve))
                    sd_e = std_ddof1(ve)
                    med_b = float(np.median(vb))
                    sd_b = std_ddof1(vb)
                    s_e = sd_e if sd_e >= 0.02 else 0.02
                    s_b = sd_b if sd_b >= 0.02 else 0.02
                    psi_v = np.tanh((me_sl - med_e) / (2.0 * s_e)) - np.tanh((mb_sl - med_b) / (2.0 * s_b))
                    psi_list.append(psi_v)
            else:
                for v in a_list:
                    msl = m_src[v][sc_lo:sc_hi]
                    vv = msl[np.isfinite(msl)]
                    med_v = float(np.median(vv))
                    sd_v = std_ddof1(vv)
                    s_v = sd_v if sd_v >= floor_r else floor_r
                    psi_list.append(np.tanh((msl - med_v) / (2.0 * s_v)))
            psi_mat = np.vstack(psi_list)
            fin_mat = np.isfinite(psi_mat)
            cnt = np.sum(fin_mat, axis=0)
            sums = np.sum(np.where(fin_mat, psi_mat, 0.0), axis=0)
            d_raw = np.where(cnt >= min_v, sign_val * (sums / np.maximum(cnt, 1)), np.nan)
            if (not np.isfinite(d_raw[-1])) or (int(np.sum(np.isfinite(d_raw))) < min_sc):
                return (False, False, False, False, False, False)

        if gate in ("z90", "z180"):
            d_vals = d_raw[np.isfinite(d_raw)]
            med_d = float(np.median(d_vals))
            sd_d = std_ddof1(d_vals)
            if (not math.isfinite(sd_d)) or sd_d <= 1e-6:
                return (True, True, False, False, False, False)
            denom_d = sd_d if sd_d >= COMPOSITE_FLOOR else COMPOSITE_FLOOR
            z_c = (float(d_raw[-1]) - med_d) / denom_d
            return (True, False, z_c >= 1.00, z_c <= -1.00, z_c <= 0.0, z_c >= 0.0)

        d_60_sl = d_raw[rk_lo - sc_lo :]
        d_60 = d_60_sl[np.isfinite(d_60_sl)]
        d_180 = d_raw[np.isfinite(d_raw)]
        cur = float(d_raw[-1])
        if len(d_60) < 90:
            return (False, False, False, False, False, False)
        sd_60 = std_ddof1(d_60)
        sd_180 = std_ddof1(d_180)
        if (not math.isfinite(sd_180)) or sd_180 <= 1e-6:
            return (True, True, False, False, False, False)
        n_60 = len(d_60)
        n_less = int(np.sum(d_60 < cur - 1e-12))
        n_gt = int(np.sum(d_60 > cur + 1e-12))
        n_eq = n_60 - n_less - n_gt
        u_lo = n_less / n_60
        u_hi = n_gt / n_60
        u_mid = (n_less + 0.5 * n_eq) / n_60
        s60_val = sd_60 if math.isfinite(sd_60) else 0.0
        denom = s60_val if s60_val >= 0.35 * sd_180 else 0.35 * sd_180
        disp_ok = (denom > 1e-9) and (abs(cur - float(np.median(d_60))) >= 0.25 * denom)
        return (
            True,
            False,
            bool(disp_ok and u_lo >= 0.80),
            bool(disp_ok and u_hi >= 0.80),
            bool(u_mid <= 0.50),
            bool(u_mid >= 0.50),
        )

    if pair_mode in ("eth_only", "btc_only"):
        v_tgt = SGL_TGT
        v_flr = SGL_FLR
        g_cap = SGL_CAP
    else:
        v_tgt = PAIR_TGT
        v_flr = PAIR_FLR
        g_cap = PAIR_CAP

    dir_state = 0
    locked_g = 0.0
    locked_beta = math.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    locked_sigma = math.nan
    last_valid_dec_ts = None

    w_btc_arr = np.zeros(n_bars, dtype=np.float64)
    w_eth_arr = np.zeros(n_bars, dtype=np.float64)

    for t in range(n_bars):
        if not valid_px[t]:
            dir_state = 0
            locked_g = 0.0
            locked_beta = math.nan
            locked_u_eth = 0.0
            locked_u_btc = 0.0
            locked_sigma = math.nan
            last_valid_dec_ts = None
            w_btc_arr[t] = 0.0
            w_eth_arr[t] = 0.0
            continue

        fresh_action = False
        b_close = int(bar_close_ts[t])

        if (b_close % BLOCK_MS == 0) and (b_close >= ACTIVE_START_MS):
            c = int(block_cid(b_close) - cid_min)
            sig_valid, flat_db, want_long, want_short, exit_long, exit_short = eval_signal(c - delay_blocks)
            if sig_valid:
                last_valid_dec_ts = b_close
                if flat_db:
                    dir_state = 0
                    locked_g = 0.0
                    locked_beta = math.nan
                    locked_u_eth = 0.0
                    locked_u_btc = 0.0
                    locked_sigma = math.nan
                    fresh_action = True
                else:
                    req_dir = 1 if want_long else (-1 if want_short else 0)
                    if req_dir != 0 and req_dir != dir_state:
                        if pair_mode == "beta":
                            beta_new = get_hat_beta(t)
                            beta_ok = math.isfinite(beta_new)
                            if beta_ok:
                                u_e_new = 1.0 / (1.0 + beta_new)
                                u_b_new = -beta_new / (1.0 + beta_new)
                            else:
                                u_e_new = 0.0
                                u_b_new = 0.0
                        elif pair_mode == "dollar":
                            beta_new = 1.0
                            beta_ok = True
                            u_e_new = 0.5
                            u_b_new = -0.5
                        elif pair_mode == "eth_only":
                            beta_new = math.nan
                            beta_ok = True
                            u_e_new = 1.0
                            u_b_new = 0.0
                        else:
                            beta_new = math.nan
                            beta_ok = True
                            u_e_new = 0.0
                            u_b_new = -1.0

                        se = sigma_eff(u_e_new, u_b_new, int(g_idx[t])) if beta_ok else math.nan
                        if beta_ok and math.isfinite(se):
                            eff = se if se >= v_flr else v_flr
                            dir_state = req_dir
                            locked_beta = beta_new
                            locked_u_eth = u_e_new
                            locked_u_btc = u_b_new
                            g_tgt = v_tgt / eff
                            locked_g = g_cap if g_cap <= g_tgt else g_tgt
                            locked_sigma = eff
                            fresh_action = True
                        else:
                            dir_state = 0
                            locked_g = 0.0
                            locked_beta = math.nan
                            locked_u_eth = 0.0
                            locked_u_btc = 0.0
                            locked_sigma = math.nan
                            fresh_action = True
                    elif (dir_state == 1 and exit_long) or (dir_state == -1 and exit_short):
                        dir_state = 0
                        locked_g = 0.0
                        locked_beta = math.nan
                        locked_u_eth = 0.0
                        locked_u_btc = 0.0
                        locked_sigma = math.nan
                        fresh_action = True
                    elif dir_state != 0 and pair_mode == "beta":
                        b_now = get_hat_beta(t)
                        if (
                            math.isfinite(b_now)
                            and math.isfinite(locked_beta)
                            and locked_beta > 0.0
                            and abs(b_now - locked_beta) / locked_beta >= 0.25
                        ):
                            u_e_new = 1.0 / (1.0 + b_now)
                            u_b_new = -b_now / (1.0 + b_now)
                            se = sigma_eff(u_e_new, u_b_new, int(g_idx[t]))
                            if math.isfinite(se):
                                eff_new = se if se >= PAIR_FLR else PAIR_FLR
                                locked_beta = b_now
                                locked_u_eth = u_e_new
                                locked_u_btc = u_b_new
                                g_cand = PAIR_CAP if PAIR_CAP <= (PAIR_TGT / eff_new) else (PAIR_TGT / eff_new)
                                if g_cand < locked_g:
                                    locked_g = g_cand
                                if eff_new > locked_sigma:
                                    locked_sigma = eff_new
                                fresh_action = True
            else:
                if dir_state != 0:
                    elapsed = (b_close - last_valid_dec_ts) // BLOCK_MS if last_valid_dec_ts is not None else 999
                    if elapsed >= 4:
                        dir_state = 0
                        locked_g = 0.0
                        locked_beta = math.nan
                        locked_u_eth = 0.0
                        locked_u_btc = 0.0
                        locked_sigma = math.nan
                        fresh_action = True

        if dir_state != 0 and not fresh_action:
            se_h = sigma_eff(locked_u_eth, locked_u_btc, int(g_idx[t]))
            if math.isfinite(se_h):
                eff_now = se_h if se_h >= v_flr else v_flr
                if eff_now >= 1.50 * locked_sigma:
                    g_vol = g_cap if g_cap <= (v_tgt / eff_now) else (v_tgt / eff_now)
                    g_prop = locked_g * (locked_sigma / eff_now)
                    g_next = locked_g
                    if g_vol < g_next:
                        g_next = g_vol
                    if g_prop < g_next:
                        g_next = g_prop
                    locked_g = g_next
                    locked_sigma = eff_now

        if dir_state != 0:
            w_eth = dir_state * locked_g * locked_u_eth
            w_btc = dir_state * locked_g * locked_u_btc
            gross = abs(w_eth) + abs(w_btc)
            if gross > 1.0:
                w_eth = w_eth / gross
                w_btc = w_btc / gross
            w_btc_arr[t] = w_btc
            w_eth_arr[t] = w_eth

    return pd.DataFrame(
        {"BTCUSDT": w_btc_arr, "ETHUSDT": w_eth_arr},
        index=ctx.index,
        columns=["BTCUSDT", "ETHUSDT"],
        dtype=np.float64,
    )
