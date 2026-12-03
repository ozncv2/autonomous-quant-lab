import math
import numpy as np
import pandas as pd

TIMEFRAME = "4h"
DATASETS = ["hb_best_bid_ask", "metrics_5m"]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]

BAR_MS = 14_400_000
RAW_START_MS = 1700956800000
MEAN_START_MS = 1701475200000
ACTIVE_START_MS = 1707955200000
W_60 = 360
MIN_VALID_60 = 180
FLOOR_D = 0.15
OUTAGE_MAX_ELAPSED = 10
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
W_CAP = 0.175
ANN_4H = math.sqrt(2190.0)

CORE4 = ("binance_spot", "binance_perp_stable", "bybit_perp_coin", "okx_perp_coin")
BINANCE_GROUP = ("binance_spot", "binance_perp_stable")
COIN_GROUP = ("bybit_perp_coin", "okx_perp_coin")

HB_MODES = (
    "obi_breakout",
    "obi_prebreakout",
    "obi_ret_adj",
    "obi_standalone",
    "spot_minus_perp_obi",
    "l1_instability_gate",
)

PROFILES = {
    "p01": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p02": {"mode": "obi_breakout", "n_entry": 84, "n_exit": 42, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p03": {"mode": "obi_breakout", "n_entry": 42, "n_exit": 21, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p04": {"mode": "donchian_only", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.0, "gate_sign": 0, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": (), "min_venues": 0},
    "p05": {"mode": "donchian_only", "n_entry": 84, "n_exit": 42, "l_obi": 6, "theta": 0.0, "gate_sign": 0, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": (), "min_venues": 0},
    "p06": {"mode": "donchian_only", "n_entry": 42, "n_exit": 21, "l_obi": 6, "theta": 0.0, "gate_sign": 0, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": (), "min_venues": 0},
    "p07": {"mode": "ret24h_gate", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": ("ret24h",), "min_venues": 1},
    "p08": {"mode": "metrics_taker_gate", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": ("metrics_taker",), "min_venues": 1},
    "p09": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": -1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p10": {"mode": "obi_breakout", "n_entry": 84, "n_exit": 42, "l_obi": 6, "theta": 0.25, "gate_sign": -1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p11": {"mode": "obi_breakout", "n_entry": 42, "n_exit": 21, "l_obi": 6, "theta": 0.25, "gate_sign": -1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p12": {"mode": "obi_prebreakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p13": {"mode": "obi_ret_adj", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p14": {"mode": "obi_standalone", "n_entry": 0, "n_exit": 0, "l_obi": 6, "theta": 1.0, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p15": {"mode": "obi_standalone", "n_entry": 0, "n_exit": 0, "l_obi": 6, "theta": 1.0, "gate_sign": -1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p16": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.0, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p17": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.75, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p18": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 1, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p19": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 18, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p20": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": ("binance_spot",), "min_venues": 1},
    "p21": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": ("binance_perp_stable",), "min_venues": 1},
    "p22": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": ("bybit_perp_coin",), "min_venues": 1},
    "p23": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": ("okx_perp_coin",), "min_venues": 1},
    "p24": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": COIN_GROUP, "min_venues": 1},
    "p25": {"mode": "spot_minus_perp_obi", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": BINANCE_GROUP, "min_venues": 2},
    "p26": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 1, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p27": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 2, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p28": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": False, "venues": CORE4, "min_venues": 2},
    "p29": {"mode": "obi_breakout", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": False, "allow_short": True, "venues": CORE4, "min_venues": 2},
    "p30": {"mode": "l1_instability_gate", "n_entry": 60, "n_exit": 30, "l_obi": 6, "theta": 0.25, "gate_sign": 1, "delay_bars": 0, "allow_long": True, "allow_short": True, "venues": CORE4, "min_venues": 2},
}


def bar_cid(ts_ms):
    return (ts_ms - 1) // BAR_MS + 1


def index_to_ms(idx):
    if isinstance(idx, pd.DatetimeIndex):
        return idx.as_unit("ms").asi8.astype(np.int64)
    return idx.to_numpy(dtype=np.int64)


def compute_calendar_grid(bar_start_ms):
    bar_close_ms = bar_start_ms + BAR_MS
    present_cids = bar_cid(bar_close_ms)
    min_cid = int(present_cids[0])
    max_cid = int(present_cids[-1])
    n_cal = max_cid - min_cid + 1
    cal_idx = present_cids - min_cid
    present_mask = np.zeros(n_cal, dtype=bool)
    present_mask[cal_idx] = True
    return min_cid, n_cal, cal_idx, bar_close_ms, present_cids, present_mask


def compute_dense_price_vol(close_arr, cal_idx, n_cal):
    close_cal = np.full(n_cal, np.nan, dtype=np.float64)
    valid_px = np.isfinite(close_arr) & (close_arr > 0.0)
    close_cal[cal_idx[valid_px]] = close_arr[valid_px]
    ret_cal = np.full(n_cal, np.nan, dtype=np.float64)
    if n_cal > 1:
        p0 = close_cal[:-1]
        p1 = close_cal[1:]
        ok_r = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        if np.any(ok_r):
            lr = np.log(p1[ok_r] / p0[ok_r])
            keep_r = np.abs(lr) <= 1.0
            idx_r = np.flatnonzero(ok_r) + 1
            ret_cal[idx_r[keep_r]] = lr[keep_r]
    sigma_eff = np.full(n_cal, np.nan, dtype=np.float64)
    for c in range(n_cal):
        sl_f = ret_cal[max(0, c - 17) : c + 1]
        vf = sl_f[np.isfinite(sl_f)]
        if len(vf) < 9:
            continue
        sl_s = ret_cal[max(0, c - 119) : c + 1]
        vs = sl_s[np.isfinite(sl_s)]
        if len(vs) < 60:
            continue
        sf = float(np.std(vf, ddof=1)) * ANN_4H
        ss = float(np.std(vs, ddof=1)) * ANN_4H
        if np.isfinite(sf) and np.isfinite(ss) and sf > 0.0 and ss > 0.0:
            sigma_eff[c] = max(sf, ss)
    return close_cal, sigma_eff


def compute_r24_cal(close_cal, min_cid):
    n_cal = len(close_cal)
    r24 = np.full(n_cal, np.nan, dtype=np.float64)
    for c in range(6, n_cal):
        if (min_cid + c) * BAR_MS < MEAN_START_MS:
            continue
        p0 = close_cal[c - 6]
        p1 = close_cal[c]
        if np.isfinite(p0) and np.isfinite(p1) and p0 > 0.0 and p1 > 0.0:
            r = math.log(p1 / p0)
            if abs(r) <= 1.0:
                r24[c] = r
    return r24


def group_hb_best_bid_ask(raw_df, venues, max_close_ms):
    groups = {}
    if raw_df is None or len(raw_df) == 0:
        return groups
    mask = (
        raw_df["symbol"].isin(SYMBOLS)
        & raw_df["exchange"].isin(venues)
        & (raw_df["variant"] == "quote")
        & raw_df["available_ts"].notna()
        & (raw_df["available_ts"] <= max_close_ms)
    )
    filtered = raw_df.loc[mask.fillna(False).to_numpy(dtype=bool)]
    if len(filtered) == 0:
        return groups
    for key, grp in filtered.groupby(["symbol", "exchange"], sort=False, observed=True):
        groups[key] = grp
    return groups


def aggregate_hb_best_bid_ask_venue(df, present_close_ms, present_cids, min_cid, n_cal, present_mask):
    obi_cal = np.full(n_cal, np.nan, dtype=np.float64)
    vl_cal = np.full(n_cal, np.nan, dtype=np.float64)
    if df is None or len(df) == 0:
        return obi_cal, vl_cal
    avail = df["available_ts"].to_numpy(dtype=np.int64)
    pos = np.searchsorted(present_close_ms, avail, side="left")
    in_b = pos < len(present_close_ms)
    same_bar = np.zeros(len(avail), dtype=bool)
    if np.any(in_b):
        pos_in = pos[in_b]
        same_bar[in_b] = bar_cid(avail[in_b]) == present_cids[pos_in]
    keep_idx = np.flatnonzero(same_bar)
    if len(keep_idx) == 0:
        return obi_cal, vl_cal
    df = df.iloc[keep_idx]
    avail_f = avail[keep_idx]
    cal_pos = bar_cid(avail_f) - min_cid
    b_raw = df["best_bid"]
    a_raw = df["best_ask"]
    b_nn = b_raw.notna().to_numpy(dtype=bool)
    a_nn = a_raw.notna().to_numpy(dtype=bool)
    b_v = pd.to_numeric(b_raw, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    a_v = pd.to_numeric(a_raw, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    corrupt = (b_nn & (~np.isfinite(b_v) | (b_v < 0.0))) | (a_nn & (~np.isfinite(a_v) | (a_v < 0.0)))
    corrupt_cnt = np.bincount(cal_pos[corrupt], minlength=n_cal)
    both_nn = b_nn & a_nn & (~corrupt)
    zero_side = both_nn & ((b_v == 0.0) | (a_v == 0.0))
    both_nn_cnt = np.bincount(cal_pos[both_nn], minlength=n_cal)
    zero_cnt = np.bincount(cal_pos[zero_side], minlength=n_cal)
    ok = both_nn & (b_v > 0.0) & (a_v > 0.0)
    if not np.any(ok):
        return obi_cal, vl_cal
    ok_idx = np.flatnonzero(ok)
    avail_ok = avail_f[ok_idx]
    ts_raw = df["ts"].iloc[ok_idx]
    if pd.api.types.is_integer_dtype(ts_raw.dtype) and ts_raw.notna().all():
        ts_ok = ts_raw.to_numpy(dtype=np.int64)
    else:
        ts_ok = pd.to_numeric(ts_raw, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    sort_ord = np.lexsort((ts_ok, avail_ok))
    avail_s = avail_ok[sort_ord]
    dedup_mask = np.empty(len(avail_s), dtype=bool)
    dedup_mask[:-1] = avail_s[:-1] != avail_s[1:]
    dedup_mask[-1] = True
    sel = sort_ord[dedup_mask]
    avail_u = avail_ok[sel]
    b_ok = b_v[ok_idx[sel]]
    a_ok = a_v[ok_idx[sel]]
    tot = b_ok + a_ok
    obi_m = (b_ok - a_ok) / tot
    lt_m = np.log(tot)
    c_ok = bar_cid(avail_u) - min_cid
    uniq_c, starts, counts = np.unique(c_ok, return_index=True, return_counts=True)
    for u, st, cnt in zip(uniq_c, starts, counts):
        u_i = int(u)
        bar_close_ms = (min_cid + u_i) * BAR_MS
        if bar_close_ms < RAW_START_MS or (not present_mask[u_i]):
            continue
        if corrupt_cnt[u_i] > 0 or (zero_cnt[u_i] * 10 > both_nn_cnt[u_i]) or cnt < 60:
            continue
        sl_obi = obi_m[st : st + cnt]
        if float(np.max(sl_obi) - np.min(sl_obi)) > 1e-9:
            obi_cal[u_i] = float(np.mean(sl_obi))
        sl_lt = lt_m[st : st + cnt]
        if float(np.max(sl_lt) - np.min(sl_lt)) > 1e-9:
            med_lt = float(np.median(sl_lt))
            vl_cal[u_i] = 1.4826 * float(np.median(np.abs(sl_lt - med_lt)))
    return obi_cal, vl_cal


def aggregate_metrics_taker(metric_df, sym, ctx_index, cal_idx, min_cid, n_cal, present_mask):
    raw_cal = np.full(n_cal, np.nan, dtype=np.float64)
    if metric_df is None or sym not in metric_df.columns:
        return raw_cal
    raw_s = metric_df[sym] if metric_df.index.equals(ctx_index) else metric_df[sym].reindex(ctx_index)
    nn = raw_s.notna().to_numpy(dtype=bool)
    vals = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    for i in range(len(cal_idx)):
        u = int(cal_idx[i])
        if (min_cid + u) * BAR_MS < RAW_START_MS or (not present_mask[u]):
            continue
        if nn[i] and np.isfinite(vals[i]) and (0.01 <= vals[i] <= 100.0):
            raw_cal[u] = math.log(float(vals[i]))
    return raw_cal


def smooth_calendar(raw_cal, min_cid, l_win):
    n_cal = len(raw_cal)
    min_v = int(math.ceil(0.50 * l_win))
    out = np.full(n_cal, np.nan, dtype=np.float64)
    for c in range(n_cal):
        if (min_cid + c) * BAR_MS < MEAN_START_MS or (not np.isfinite(raw_cal[c])):
            continue
        sl = raw_cal[max(0, c - l_win + 1) : c + 1]
        v = sl[np.isfinite(sl)]
        if len(v) >= min_v:
            out[c] = float(np.mean(v))
    return out


def compute_pooled_z(raw_map, smooth_map, r24_cal, venues, min_venues, mode, scale_floor_1, n_cal):
    z_pool = np.full(n_cal, np.nan, dtype=np.float64)
    for c in range(n_cal):
        lo = max(0, c - W_60 + 1)
        win_len = c - lo + 1
        if win_len < MIN_VALID_60:
            continue
        phi_map = {}
        r_win = r24_cal[lo : c + 1] if mode == "obi_ret_adj" else None
        for v in venues:
            m_win = smooth_map[v][lo : c + 1]
            if not np.isfinite(m_win[-1]):
                continue
            tail_r = raw_map[v][max(0, c - 5) : c + 1]
            tr = tail_r[np.isfinite(tail_r)]
            if (len(tr) >= 2) and (float(np.max(tr) - np.min(tr)) <= 1e-9):
                continue
            if mode == "obi_ret_adj":
                v_mask = np.isfinite(m_win) & np.isfinite(r_win)
                if not v_mask[-1]:
                    continue
            else:
                v_mask = np.isfinite(m_win)
            v_idx = np.flatnonzero(v_mask)
            if len(v_idx) < MIN_VALID_60:
                continue
            mv = m_win[v_idx]
            if float(np.std(mv, ddof=1)) <= 1e-6:
                continue
            med_v = float(np.median(mv))
            sc_v = max(1.4826 * float(np.median(np.abs(mv - med_v))), scale_floor_1)
            phi_v = np.tanh((mv - med_v) / (2.0 * sc_v))
            if mode == "obi_ret_adj":
                rv = r_win[v_idx]
                med_r = float(np.median(rv))
                sc_r = max(1.4826 * float(np.median(np.abs(rv - med_r))), 0.005)
                xr = np.tanh((rv - med_r) / (2.0 * sc_r))
                k_calm = int(math.floor(0.75 * len(v_idx)))
                ord_c = np.lexsort((v_idx, np.abs(rv)))[:k_calm]
                xc = xr[ord_c]
                pc = phi_v[ord_c]
                dx = xc - float(np.mean(xc))
                dp = pc - float(np.mean(pc))
                var_x = float(np.dot(dx, dx)) / float(k_calm)
                if var_x <= 1e-10:
                    continue
                beta_r = float(np.clip((float(np.dot(dp, dx)) / float(k_calm)) / var_x, -1.0, 1.0))
                phi_v = phi_v - beta_r * xr
            phi_vec = np.full(win_len, np.nan, dtype=np.float64)
            phi_vec[v_idx] = phi_v
            phi_map[v] = phi_vec
        if mode == "spot_minus_perp_obi":
            if ("binance_spot" not in phi_map) or ("binance_perp_stable" not in phi_map):
                continue
            d_raw = phi_map["binance_spot"] - phi_map["binance_perp_stable"]
        else:
            active_v = list(phi_map.keys())
            if len(active_v) < min_venues:
                continue
            mat = np.vstack([phi_map[v] for v in active_v])
            fin_cnt = np.sum(np.isfinite(mat), axis=0)
            ok_k = fin_cnt >= min_venues
            if not ok_k[-1]:
                continue
            d_raw = np.full(win_len, np.nan, dtype=np.float64)
            d_raw[ok_k] = np.nanmean(mat[:, ok_k], axis=0)
        if not np.isfinite(d_raw[-1]):
            continue
        dv = d_raw[np.isfinite(d_raw)]
        if len(dv) < MIN_VALID_60 or float(np.std(dv, ddof=1)) <= 1e-6:
            continue
        med_d = float(np.median(dv))
        sc_d = max(1.4826 * float(np.median(np.abs(dv - med_d))), FLOOR_D)
        z_pool[c] = (float(d_raw[-1]) - med_d) / sc_d
    return z_pool


def run_symbol_state_machine(cfg, close_arr, z_pool_cal, cal_idx, bar_close_ms, close_cal, sigma_eff):
    n_bars = len(close_arr)
    weights = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_w = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None
    mode = cfg["mode"]
    n_entry = cfg["n_entry"]
    n_exit = cfg["n_exit"]
    delay_bars = cfg["delay_bars"]
    theta = float(cfg["theta"])
    gate_sign = float(cfg["gate_sign"])
    allow_long = cfg["allow_long"]
    allow_short = cfg["allow_short"]
    min_entry_v = int(math.ceil(0.75 * n_entry))
    min_exit_v = int(math.ceil(0.75 * n_exit))
    for i in range(n_bars):
        c = int(cal_idx[i])
        t_close = int(bar_close_ms[i])
        px_now = close_arr[i]
        if (not np.isfinite(px_now)) or (px_now <= 0.0):
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            last_valid_dec_ts = None
            weights[i] = 0.0
            continue
        if t_close < ACTIVE_START_MS:
            weights[i] = 0.0
            continue
        fresh_action = False
        eval_c = c - delay_bars
        gate_c = (eval_c - 1) if mode == "obi_prebreakout" else eval_c
        if eval_c >= 0:
            if mode == "obi_standalone":
                sig_valid = (gate_c >= 0) and np.isfinite(z_pool_cal[gate_c])
                if sig_valid:
                    last_valid_dec_ts = t_close
                    z_eff = gate_sign * float(z_pool_cal[gate_c])
                    want_long = allow_long and (z_eff >= theta)
                    want_short = allow_short and (z_eff <= -theta)
                    if dir_state == 0:
                        if want_long and np.isfinite(sigma_eff[c]):
                            eff = max(float(sigma_eff[c]), VOL_FLOOR)
                            dir_state = 1
                            locked_w = min(W_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                        elif want_short and np.isfinite(sigma_eff[c]):
                            eff = max(float(sigma_eff[c]), VOL_FLOOR)
                            dir_state = -1
                            locked_w = min(W_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                    elif dir_state == 1:
                        if want_short:
                            if np.isfinite(sigma_eff[c]):
                                eff = max(float(sigma_eff[c]), VOL_FLOOR)
                                dir_state = -1
                                locked_w = min(W_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_action = True
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_action = True
                        elif z_eff <= 0.25:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
                    elif dir_state == -1:
                        if want_long:
                            if np.isfinite(sigma_eff[c]):
                                eff = max(float(sigma_eff[c]), VOL_FLOOR)
                                dir_state = 1
                                locked_w = min(W_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_action = True
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_action = True
                        elif z_eff >= -0.25:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
            else:
                px_ev = close_cal[eval_c]
                px_ok = np.isfinite(px_ev) and (px_ev > 0.0)
                sl_e = close_cal[max(0, eval_c - n_entry) : eval_c]
                ve = sl_e[np.isfinite(sl_e) & (sl_e > 0.0)]
                sl_x = close_cal[max(0, eval_c - n_exit) : eval_c]
                vx = sl_x[np.isfinite(sl_x) & (sl_x > 0.0)]
                entry_ch_ok = px_ok and (len(ve) >= min_entry_v)
                exit_ch_ok = px_ok and (len(vx) >= min_exit_v)
                break_up = entry_ch_ok and (px_ev > float(np.max(ve)))
                break_dn = entry_ch_ok and (px_ev < float(np.min(ve)))
                exit_long_px = exit_ch_ok and (px_ev < float(np.min(vx)))
                exit_short_px = exit_ch_ok and (px_ev > float(np.max(vx)))
                gate_ready = True if mode == "donchian_only" else ((gate_c >= 0) and np.isfinite(z_pool_cal[gate_c]))
                sig_valid = entry_ch_ok and exit_ch_ok and gate_ready
                flat_db = False
                if sig_valid:
                    last_valid_dec_ts = t_close
                    flat_db = float(np.max(ve) - np.min(ve)) <= 1e-12
                if mode == "donchian_only":
                    long_gate_ok = True
                    short_gate_ok = True
                elif mode == "l1_instability_gate":
                    ok_inst = sig_valid and (not flat_db) and (float(z_pool_cal[gate_c]) >= theta)
                    long_gate_ok = ok_inst
                    short_gate_ok = ok_inst
                else:
                    zv = (gate_sign * float(z_pool_cal[gate_c])) if (sig_valid and not flat_db) else np.nan
                    long_gate_ok = sig_valid and (not flat_db) and (zv >= theta)
                    short_gate_ok = sig_valid and (not flat_db) and (zv <= -theta)
                if sig_valid and flat_db:
                    if dir_state != 0:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        fresh_action = True
                elif dir_state == 0:
                    if sig_valid and (not flat_db) and np.isfinite(sigma_eff[c]):
                        if allow_long and break_up and long_gate_ok:
                            eff = max(float(sigma_eff[c]), VOL_FLOOR)
                            dir_state = 1
                            locked_w = min(W_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                        elif allow_short and break_dn and short_gate_ok:
                            eff = max(float(sigma_eff[c]), VOL_FLOOR)
                            dir_state = -1
                            locked_w = min(W_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                elif dir_state == 1:
                    if sig_valid and (not flat_db) and allow_short and break_dn and short_gate_ok:
                        if np.isfinite(sigma_eff[c]):
                            eff = max(float(sigma_eff[c]), VOL_FLOOR)
                            dir_state = -1
                            locked_w = min(W_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
                    elif exit_long_px:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        fresh_action = True
                elif dir_state == -1:
                    if sig_valid and (not flat_db) and allow_long and break_up and long_gate_ok:
                        if np.isfinite(sigma_eff[c]):
                            eff = max(float(sigma_eff[c]), VOL_FLOOR)
                            dir_state = 1
                            locked_w = min(W_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
                    elif exit_short_px:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        fresh_action = True
        if dir_state != 0:
            if (last_valid_dec_ts is None) or ((t_close - last_valid_dec_ts) // BAR_MS >= OUTAGE_MAX_ELAPSED):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                fresh_action = True
        if (dir_state != 0) and (not fresh_action) and np.isfinite(sigma_eff[c]):
            eff_now = max(float(sigma_eff[c]), VOL_FLOOR)
            if eff_now >= 1.50 * locked_sigma:
                locked_w = min(locked_w, min(W_CAP, VOL_TARGET / eff_now), locked_w * (locked_sigma / eff_now))
                locked_sigma = eff_now
        weights[i] = float(dir_state) * locked_w
    return weights


def target_weights(ctx, params):
    profile = params["profile"] if (params is not None and "profile" in params) else "p01"
    cfg = PROFILES[profile]
    mode = cfg["mode"]
    n_bars = len(ctx.index)
    if n_bars == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=SYMBOLS, dtype=np.float64)
    bar_start_ms = index_to_ms(ctx.index)
    min_cid, n_cal, cal_idx, bar_close_ms, present_cids, present_mask = compute_calendar_grid(bar_start_ms)
    need_hb = mode in HB_MODES
    need_metrics = mode == "metrics_taker_gate"
    need_r24 = mode in ("ret24h_gate", "obi_ret_adj")
    hb_groups = group_hb_best_bid_ask(ctx.hyblock("hb_best_bid_ask"), cfg["venues"], int(bar_close_ms[-1])) if need_hb else None
    metric_df = ctx.metric("taker_buy_sell_ratio") if need_metrics else None
    close_df = ctx.close
    weights = np.zeros((n_bars, len(SYMBOLS)), dtype=np.float64)
    for s_i, sym in enumerate(SYMBOLS):
        close_arr = close_df[sym].to_numpy(dtype=np.float64, na_value=np.nan)
        close_cal, sigma_eff = compute_dense_price_vol(close_arr, cal_idx, n_cal)
        r24_cal = compute_r24_cal(close_cal, min_cid) if need_r24 else None
        if mode == "donchian_only":
            z_pool_cal = None
        elif mode == "ret24h_gate":
            raw_map = {"ret24h": r24_cal}
            smooth_map = {"ret24h": r24_cal}
            z_pool_cal = compute_pooled_z(raw_map, smooth_map, None, cfg["venues"], cfg["min_venues"], mode, 0.005, n_cal)
        elif mode == "metrics_taker_gate":
            raw_tk = aggregate_metrics_taker(metric_df, sym, ctx.index, cal_idx, min_cid, n_cal, present_mask)
            sm_tk = smooth_calendar(raw_tk, min_cid, cfg["l_obi"])
            z_pool_cal = compute_pooled_z({"metrics_taker": raw_tk}, {"metrics_taker": sm_tk}, None, cfg["venues"], cfg["min_venues"], mode, 0.02, n_cal)
        else:
            raw_map = {}
            smooth_map = {}
            for v in cfg["venues"]:
                obi_v, vl_v = aggregate_hb_best_bid_ask_venue(
                    hb_groups.get((sym, v)),
                    bar_close_ms,
                    present_cids,
                    min_cid,
                    n_cal,
                    present_mask,
                )
                raw_v = vl_v if mode == "l1_instability_gate" else obi_v
                raw_map[v] = raw_v
                smooth_map[v] = smooth_calendar(raw_v, min_cid, cfg["l_obi"])
            sc_floor = 0.01 if mode == "l1_instability_gate" else 0.005
            z_pool_cal = compute_pooled_z(raw_map, smooth_map, r24_cal, cfg["venues"], cfg["min_venues"], mode, sc_floor, n_cal)
        weights[:, s_i] = run_symbol_state_machine(cfg, close_arr, z_pool_cal, cal_idx, bar_close_ms, close_cal, sigma_eff)
    gross = np.sum(np.abs(weights), axis=1)
    over = gross > 1.0
    if np.any(over):
        weights[over] = weights[over] / gross[over, None]
    return pd.DataFrame(weights, index=ctx.index, columns=SYMBOLS)
