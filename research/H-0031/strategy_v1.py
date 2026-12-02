import math

import numpy as np
import pandas as pd

from lab.harness.api import on_bars

DATASETS = [
    "hb_buy_volume@binance_spot",
    "hb_buy_volume@binance_perp_stable",
    "hb_sell_volume@binance_spot",
    "hb_sell_volume@binance_perp_stable",
]
TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
LEVERAGE = 1.0

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
RAW_START_CLOSE_TS = 1_703_030_400_000
SMOOTH_START_CLOSE_TS = 1_703_894_400_000
ACTIVE_START_CLOSE_TS = 1_709_251_200_000

MIN_ACTIVE_MINS = 240.0
RANK_WIN = 180
RANK_MIN_VALID = 90
TIE_EPS = 1e-12
ANN = float(np.sqrt(8760.0))
VOL_FAST_H = 120
VOL_FAST_MIN = 80
VOL_SLOW_H = 480
VOL_SLOW_MIN = 320
VOL_TARGET = 0.08
VOL_FLOOR = 0.15
SYM_CAP = 0.25
TRIM_RATIO = 1.50
MAX_MISS_BLOCKS = 3

LARGE_BUCKETS = frozenset({"bucket_4", "bucket_5", "bucket_6", "bucket_7"})
SMALL_BUCKETS = frozenset({"bucket_1", "bucket_2", "bucket_3"})
STRICT_SMALL_BUCKETS = frozenset({"bucket_1", "bucket_2"})
ALL_BUCKETS = LARGE_BUCKETS | SMALL_BUCKETS

PROFILES = {
    "p01": (15, "core_2v_full"),
    "p02": (21, "core_2v_full"),
    "p03": (30, "core_2v_full"),
    "p04": (15, "kl_price_ret"),
    "p05": (21, "kl_price_ret"),
    "p06": (30, "kl_price_ret"),
    "p07": (60, "kl_price_ret"),
    "p08": (21, "kl_perp_taker"),
    "p09": (21, "spot_only_full"),
    "p10": (21, "perp_only_full"),
    "p11": (21, "large_only_2v"),
    "p12": (21, "small_only_2v"),
    "p13": (21, "core_2v_strict"),
    "p14": (21, "core_2v_rawvol"),
}


def safe_on_bars_sum(ctx, df, col, symbols, bar_index, n_bars):
    out = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols}
    if df is None or len(df) == 0:
        return out
    res = on_bars(ctx, df, col, "sum")
    if res is None or len(res) == 0:
        return out
    res = res.reindex(bar_index)
    for s in symbols:
        if s in res.columns:
            out[s] = np.nan_to_num(res[s].to_numpy(dtype=np.float64), nan=0.0)
    return out


def sum_to_8h_blocks(arr_1h, dec_idx, block_id):
    m_dec = len(dec_idx)
    out = np.zeros(m_dec, dtype=np.float64)
    for c in range(m_dec):
        h = int(dec_idx[c])
        bid = block_id[h]
        j0 = 0 if h < 7 else h - 7
        acc = 0.0
        for j in range(j0, h + 1):
            if block_id[j] == bid:
                acc += arr_1h[j]
        out[c] = acc
    return out


def compute_hourly_vol(close, bar_open_ts, bar_close_ts):
    n_bars = len(close)
    r = np.full(n_bars, np.nan, dtype=np.float64)
    for h in range(1, n_bars):
        if (
            bar_open_ts[h] - bar_open_ts[h - 1] == BAR_MS
            and np.isfinite(close[h])
            and close[h] > 0.0
            and np.isfinite(close[h - 1])
            and close[h - 1] > 0.0
        ):
            r[h] = float(np.log(close[h] / close[h - 1]))
    sigma_eff = np.full(n_bars, np.nan, dtype=np.float64)
    if n_bars <= VOL_SLOW_MIN:
        return sigma_eff
    is_fin = np.isfinite(r)
    fin_cs = np.zeros(n_bars + 1, dtype=np.int64)
    fin_cs[1:] = np.cumsum(is_fin, dtype=np.int64)
    fast_win_ms = VOL_FAST_H * BAR_MS
    slow_win_ms = VOL_SLOW_H * BAR_MS
    for h in range(VOL_SLOW_MIN, n_bars):
        j0_f = 1 if h < VOL_FAST_H else h - VOL_FAST_H + 1
        cnt_f = int(fin_cs[h + 1] - fin_cs[j0_f])
        if cnt_f < VOL_FAST_MIN:
            continue
        j0_s = 1 if h < VOL_SLOW_H else h - VOL_SLOW_H + 1
        cnt_s = int(fin_cs[h + 1] - fin_cs[j0_s])
        if cnt_s < VOL_SLOW_MIN:
            continue
        if (bar_close_ts[h] - bar_close_ts[j0_f]) < fast_win_ms and cnt_f == (h + 1 - j0_f):
            vf = r[j0_f : h + 1]
        else:
            win_f = r[j0_f : h + 1]
            ts_f = bar_close_ts[j0_f : h + 1]
            vf = win_f[is_fin[j0_f : h + 1] & ((bar_close_ts[h] - ts_f) < fast_win_ms)]
            if len(vf) < VOL_FAST_MIN:
                continue
        if (bar_close_ts[h] - bar_close_ts[j0_s]) < slow_win_ms and cnt_s == (h + 1 - j0_s):
            vs = r[j0_s : h + 1]
        else:
            win_s = r[j0_s : h + 1]
            ts_s = bar_close_ts[j0_s : h + 1]
            vs = win_s[is_fin[j0_s : h + 1] & ((bar_close_ts[h] - ts_s) < slow_win_ms)]
            if len(vs) < VOL_SLOW_MIN:
                continue
        s5 = float(np.std(vf, ddof=1)) * ANN
        s20 = float(np.std(vs, ddof=1)) * ANN
        if np.isfinite(s5) and s5 > 0.0 and np.isfinite(s20) and s20 > 0.0:
            sigma_eff[h] = s5 if s5 >= s20 else s20
    return sigma_eff


def rolling_equal_mean(bar_sig, block_close_ts, length):
    m_dec = len(bar_sig)
    out = np.full(m_dec, np.nan, dtype=np.float64)
    min_valid = int(math.ceil(0.50 * length))
    win_ms = length * BLOCK_MS
    for c in range(m_dec):
        if block_close_ts[c] < SMOOTH_START_CLOSE_TS or not np.isfinite(bar_sig[c]):
            continue
        c0 = 0 if c < length - 1 else c - length + 1
        seg = bar_sig[c0 : c + 1]
        ts_seg = block_close_ts[c0 : c + 1]
        valid = seg[np.isfinite(seg) & ((block_close_ts[c] - ts_seg) < win_ms)]
        if len(valid) >= min_valid:
            out[c] = float(np.mean(valid))
    return out


def causal_mid_rank(signal_m, block_close_ts):
    m_dec = len(signal_m)
    u = np.full(m_dec, np.nan, dtype=np.float64)
    win_ms = RANK_WIN * BLOCK_MS
    for c in range(m_dec):
        cur = signal_m[c]
        if not np.isfinite(cur):
            continue
        c0 = 0 if c < RANK_WIN - 1 else c - RANK_WIN + 1
        seg = signal_m[c0 : c + 1]
        ts_seg = block_close_ts[c0 : c + 1]
        valid = seg[np.isfinite(seg) & ((block_close_ts[c] - ts_seg) < win_ms)]
        n_valid = len(valid)
        if n_valid < RANK_MIN_VALID:
            continue
        n_less = int(np.sum(valid < cur - TIE_EPS))
        n_eq = int(np.sum(np.abs(valid - cur) <= TIE_EPS))
        u[c] = 0.50 if n_eq == n_valid else (n_less + 0.5 * n_eq) / float(n_valid)
    return u


def process_side(ctx, raw_df, val_col, venue, symbols, bar_index, n_bars, need_strict):
    zeros_c = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols}
    zeros_l = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols}
    zeros_s = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols}
    zeros_s2 = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols} if need_strict else None
    if raw_df is None or len(raw_df) == 0:
        return zeros_c, None, zeros_l, zeros_s, zeros_s2
    mask_v = (
        (raw_df["exchange"] == venue)
        & raw_df["symbol"].isin(symbols)
        & raw_df["variant"].isin(ALL_BUCKETS)
    )
    if not mask_v.any():
        return zeros_c, None, zeros_l, zeros_s, zeros_s2
    sub = raw_df.loc[mask_v, ["symbol", "exchange", "variant", "available_ts", val_col]]
    s_col = sub[val_col]
    raw_not_null = s_col.notna().to_numpy(dtype=bool)
    if s_col.dtype == np.float64:
        vals = s_col.to_numpy(dtype=np.float64, copy=False)
    elif pd.api.types.is_numeric_dtype(s_col.dtype):
        vals = s_col.to_numpy(dtype=np.float64, na_value=np.nan)
    else:
        vals = pd.to_numeric(s_col, errors="coerce").to_numpy(dtype=np.float64)
    corrupt_mask = raw_not_null & ((~np.isfinite(vals)) | (vals < 0.0))
    if corrupt_mask.any():
        corrupt_df = sub.loc[corrupt_mask, ["symbol", "available_ts"]].copy()
        corrupt_df["_flag"] = 1.0
        corrupt_1h = safe_on_bars_sum(ctx, corrupt_df, "_flag", symbols, bar_index, n_bars)
    else:
        corrupt_1h = zeros_c
    valid_mask = raw_not_null & np.isfinite(vals) & (vals >= 0.0)
    if not valid_mask.any():
        return corrupt_1h, None, zeros_l, zeros_s, zeros_s2
    clean = sub.loc[valid_mask, ["symbol", "exchange", "variant", "available_ts"]].copy()
    clean[val_col] = vals[valid_mask]
    clean = clean.drop_duplicates(
        subset=["symbol", "exchange", "variant", "available_ts"], keep="last"
    )
    pos_mask = clean[val_col].to_numpy(dtype=np.float64) > 0.0
    if not pos_mask.any():
        return corrupt_1h, None, zeros_l, zeros_s, zeros_s2
    clean_pos = clean.loc[pos_mask]
    act_keys = clean_pos[["symbol", "available_ts"]].drop_duplicates(
        subset=["symbol", "available_ts"]
    )
    var_col = clean_pos["variant"]
    large_df = clean_pos.loc[var_col.isin(LARGE_BUCKETS)]
    small_df = clean_pos.loc[var_col.isin(SMALL_BUCKETS)]
    v_l = safe_on_bars_sum(ctx, large_df, val_col, symbols, bar_index, n_bars)
    v_s = safe_on_bars_sum(ctx, small_df, val_col, symbols, bar_index, n_bars)
    v_s2 = None
    if need_strict:
        strict_df = clean_pos.loc[var_col.isin(STRICT_SMALL_BUCKETS)]
        v_s2 = safe_on_bars_sum(ctx, strict_df, val_col, symbols, bar_index, n_bars)
    return corrupt_1h, act_keys, v_l, v_s, v_s2


def load_venue_block_stats(
    ctx, buy_raw, sell_raw, venue, symbols, bar_index, n_bars, dec_idx, block_id, need_strict
):
    c_b, act_b, bl_1h, bs_1h, bs2_1h = process_side(
        ctx, buy_raw, "buy_volume", venue, symbols, bar_index, n_bars, need_strict
    )
    c_s, act_s, sl_1h, ss_1h, ss2_1h = process_side(
        ctx, sell_raw, "sell_volume", venue, symbols, bar_index, n_bars, need_strict
    )
    if act_b is None and act_s is None:
        act_1h = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols}
    else:
        if act_b is None:
            act_df = act_s.copy()
        elif act_s is None:
            act_df = act_b.copy()
        else:
            act_df = (
                pd.concat([act_b, act_s], ignore_index=True)
                .drop_duplicates(subset=["symbol", "available_ts"])
                .copy()
            )
        act_df["_act"] = 1.0
        act_1h = safe_on_bars_sum(ctx, act_df, "_act", symbols, bar_index, n_bars)
    stats = {}
    for s in symbols:
        entry = {
            "corrupt": sum_to_8h_blocks(c_b[s] + c_s[s], dec_idx, block_id),
            "act": sum_to_8h_blocks(act_1h[s], dec_idx, block_id),
            "bl": sum_to_8h_blocks(bl_1h[s], dec_idx, block_id),
            "sl": sum_to_8h_blocks(sl_1h[s], dec_idx, block_id),
            "bs": sum_to_8h_blocks(bs_1h[s], dec_idx, block_id),
            "ss": sum_to_8h_blocks(ss_1h[s], dec_idx, block_id),
        }
        if need_strict:
            entry["bs2"] = sum_to_8h_blocks(bs2_1h[s], dec_idx, block_id)
            entry["ss2"] = sum_to_8h_blocks(ss2_1h[s], dec_idx, block_id)
        stats[s] = entry
    return stats


def venue_base_health(st, block_close_ts):
    tot_vol = st["bl"] + st["sl"] + st["bs"] + st["ss"]
    return (
        (block_close_ts >= RAW_START_CLOSE_TS)
        & (st["corrupt"] == 0.0)
        & (st["act"] >= MIN_ACTIVE_MINS)
        & (tot_vol > 0.0)
    )


def venue_per_block_signal(st, mode, block_close_ts):
    m_dec = len(block_close_ts)
    base_h = venue_base_health(st, block_close_ts)
    val = np.full(m_dec, np.nan, dtype=np.float64)
    if mode in ("core_2v_full", "spot_only_full", "perp_only_full"):
        den_l = st["bl"] + st["sl"]
        den_s = st["bs"] + st["ss"]
        h = base_h & (den_l > 0.0) & (den_s > 0.0)
        if h.any():
            val[h] = (st["bl"][h] - st["sl"][h]) / den_l[h] - (st["bs"][h] - st["ss"][h]) / den_s[h]
        return h, val
    if mode == "large_only_2v":
        den_l = st["bl"] + st["sl"]
        h = base_h & (den_l > 0.0)
        if h.any():
            val[h] = (st["bl"][h] - st["sl"][h]) / den_l[h]
        return h, val
    if mode == "small_only_2v":
        den_s = st["bs"] + st["ss"]
        h = base_h & (den_s > 0.0)
        if h.any():
            val[h] = -(st["bs"][h] - st["ss"][h]) / den_s[h]
        return h, val
    if mode == "core_2v_strict":
        den_l = st["bl"] + st["sl"]
        den_s2 = st["bs2"] + st["ss2"]
        h = base_h & (den_l > 0.0) & (den_s2 > 0.0)
        if h.any():
            val[h] = (st["bl"][h] - st["sl"][h]) / den_l[h] - (st["bs2"][h] - st["ss2"][h]) / den_s2[h]
        return h, val
    raise ValueError(f"Unsupported per-block mode: {mode}")


def build_signal_m(
    mode,
    length,
    sym,
    venue_stats,
    close,
    qv,
    tbqv,
    dec_idx,
    block_id,
    block_close_ts,
    close_ts_to_h,
):
    m_dec = len(dec_idx)
    if mode == "kl_price_ret":
        signal_m = np.full(m_dec, np.nan, dtype=np.float64)
        lag_ms = length * BLOCK_MS
        for c in range(m_dec):
            if block_close_ts[c] < SMOOTH_START_CLOSE_TS:
                continue
            h_now = int(dec_idx[c])
            h_prev = close_ts_to_h.get(int(block_close_ts[c] - lag_ms))
            if (
                h_prev is not None
                and np.isfinite(close[h_now])
                and close[h_now] > 0.0
                and np.isfinite(close[h_prev])
                and close[h_prev] > 0.0
            ):
                signal_m[c] = float(np.log(close[h_now] / close[h_prev]))
        return signal_m
    if mode == "kl_perp_taker":
        bar_sig = np.full(m_dec, np.nan, dtype=np.float64)
        for c in range(m_dec):
            if block_close_ts[c] < RAW_START_CLOSE_TS:
                continue
            h = int(dec_idx[c])
            bid = block_id[h]
            j0 = 0 if h < 7 else h - 7
            valid_bars = 0
            sum_qv = 0.0
            sum_tbqv = 0.0
            for j in range(j0, h + 1):
                if block_id[j] != bid:
                    continue
                q_j = qv[j]
                t_j = tbqv[j]
                if (
                    np.isfinite(q_j)
                    and q_j > 0.0
                    and np.isfinite(t_j)
                    and t_j >= 0.0
                    and t_j <= q_j * (1.0 + 1e-6)
                ):
                    valid_bars += 1
                    sum_qv += q_j
                    sum_tbqv += q_j if t_j > q_j else t_j
            if valid_bars >= 4 and sum_qv > 0.0:
                bar_sig[c] = (2.0 * sum_tbqv - sum_qv) / sum_qv
        return rolling_equal_mean(bar_sig, block_close_ts, length)
    if mode == "core_2v_rawvol":
        signal_m = np.full(m_dec, np.nan, dtype=np.float64)
        st_spot = venue_stats["binance_spot"][sym]
        st_perp = venue_stats["binance_perp_stable"][sym]
        joint_h = venue_base_health(st_spot, block_close_ts) & venue_base_health(
            st_perp, block_close_ts
        )
        min_valid = int(math.ceil(0.50 * length))
        win_ms = length * BLOCK_MS
        bl_s_arr = st_spot["bl"]
        sl_s_arr = st_spot["sl"]
        bs_s_arr = st_spot["bs"]
        ss_s_arr = st_spot["ss"]
        bl_p_arr = st_perp["bl"]
        sl_p_arr = st_perp["sl"]
        bs_p_arr = st_perp["bs"]
        ss_p_arr = st_perp["ss"]
        for c in range(m_dec):
            if block_close_ts[c] < SMOOTH_START_CLOSE_TS or not joint_h[c]:
                continue
            c0 = 0 if c < length - 1 else c - length + 1
            cnt = 0
            bl_s = 0.0
            sl_s = 0.0
            bs_s = 0.0
            ss_s = 0.0
            bl_p = 0.0
            sl_p = 0.0
            bs_p = 0.0
            ss_p = 0.0
            for j in range(c0, c + 1):
                if joint_h[j] and (block_close_ts[c] - block_close_ts[j]) < win_ms:
                    cnt += 1
                    bl_s += bl_s_arr[j]
                    sl_s += sl_s_arr[j]
                    bs_s += bs_s_arr[j]
                    ss_s += ss_s_arr[j]
                    bl_p += bl_p_arr[j]
                    sl_p += sl_p_arr[j]
                    bs_p += bs_p_arr[j]
                    ss_p += ss_p_arr[j]
            if cnt < min_valid:
                continue
            den_l_s = bl_s + sl_s
            den_s_s = bs_s + ss_s
            den_l_p = bl_p + sl_p
            den_s_p = bs_p + ss_p
            if den_l_s > 0.0 and den_s_s > 0.0 and den_l_p > 0.0 and den_s_p > 0.0:
                f_spot = (bl_s - sl_s) / den_l_s - (bs_s - ss_s) / den_s_s
                f_perp = (bl_p - sl_p) / den_l_p - (bs_p - ss_p) / den_s_p
                signal_m[c] = 0.5 * (f_spot + f_perp)
        return signal_m
    if mode == "spot_only_full":
        _, bar_sig = venue_per_block_signal(venue_stats["binance_spot"][sym], mode, block_close_ts)
        return rolling_equal_mean(bar_sig, block_close_ts, length)
    if mode == "perp_only_full":
        _, bar_sig = venue_per_block_signal(
            venue_stats["binance_perp_stable"][sym], mode, block_close_ts
        )
        return rolling_equal_mean(bar_sig, block_close_ts, length)
    h_spot, val_spot = venue_per_block_signal(
        venue_stats["binance_spot"][sym], mode, block_close_ts
    )
    h_perp, val_perp = venue_per_block_signal(
        venue_stats["binance_perp_stable"][sym], mode, block_close_ts
    )
    joint_h = h_spot & h_perp
    bar_sig = np.full(m_dec, np.nan, dtype=np.float64)
    if joint_h.any():
        bar_sig[joint_h] = 0.5 * (val_spot[joint_h] + val_perp[joint_h])
    return rolling_equal_mean(bar_sig, block_close_ts, length)


def run_state_machine(close, bar_close_ts, sigma_eff, dec_idx, u):
    n_bars = len(close)
    is_dec = np.zeros(n_bars, dtype=bool)
    u_1h = np.full(n_bars, np.nan, dtype=np.float64)
    if len(dec_idx) > 0:
        is_dec[dec_idx] = True
        u_1h[dec_idx] = u
    w = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_w = 0.0
    locked_sigma = np.nan
    miss_streak = 0
    for h in range(n_bars):
        if bar_close_ts[h] < ACTIVE_START_CLOSE_TS or not (np.isfinite(close[h]) and close[h] > 0.0):
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            miss_streak = 0
            w[h] = 0.0
            continue
        if not is_dec[h]:
            if dir_state != 0 and np.isfinite(sigma_eff[h]):
                eff = sigma_eff[h] if sigma_eff[h] >= VOL_FLOOR else VOL_FLOOR
                if eff >= TRIM_RATIO * locked_sigma:
                    w_raw = VOL_TARGET / eff
                    if w_raw > SYM_CAP:
                        w_raw = SYM_CAP
                    locked_w = min(locked_w, w_raw, locked_w * (locked_sigma / eff))
                    locked_sigma = eff
            w[h] = dir_state * locked_w
            continue
        u_val = u_1h[h]
        if not np.isfinite(u_val):
            if dir_state != 0:
                miss_streak += 1
                if miss_streak > MAX_MISS_BLOCKS:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    miss_streak = 0
                    w[h] = 0.0
                else:
                    if np.isfinite(sigma_eff[h]):
                        eff = sigma_eff[h] if sigma_eff[h] >= VOL_FLOOR else VOL_FLOOR
                        if eff >= TRIM_RATIO * locked_sigma:
                            w_raw = VOL_TARGET / eff
                            if w_raw > SYM_CAP:
                                w_raw = SYM_CAP
                            locked_w = min(locked_w, w_raw, locked_w * (locked_sigma / eff))
                            locked_sigma = eff
                    w[h] = dir_state * locked_w
            else:
                miss_streak = 0
                w[h] = 0.0
            continue
        miss_streak = 0
        new_dir = dir_state
        if dir_state == 0:
            if u_val >= 0.80:
                new_dir = 1
            elif u_val <= 0.20:
                new_dir = -1
        elif dir_state == 1:
            if u_val <= 0.20:
                new_dir = -1
            elif u_val <= 0.50:
                new_dir = 0
        else:
            if u_val >= 0.80:
                new_dir = 1
            elif u_val >= 0.50:
                new_dir = 0
        if new_dir == 0:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            w[h] = 0.0
        elif new_dir != dir_state:
            if np.isfinite(sigma_eff[h]):
                eff = sigma_eff[h] if sigma_eff[h] >= VOL_FLOOR else VOL_FLOOR
                w_raw = VOL_TARGET / eff
                locked_w = SYM_CAP if w_raw > SYM_CAP else w_raw
                locked_sigma = eff
                dir_state = new_dir
                w[h] = dir_state * locked_w
            else:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                w[h] = 0.0
        else:
            if np.isfinite(sigma_eff[h]):
                eff = sigma_eff[h] if sigma_eff[h] >= VOL_FLOOR else VOL_FLOOR
                if eff >= TRIM_RATIO * locked_sigma:
                    w_raw = VOL_TARGET / eff
                    if w_raw > SYM_CAP:
                        w_raw = SYM_CAP
                    locked_w = min(locked_w, w_raw, locked_w * (locked_sigma / eff))
                    locked_sigma = eff
            w[h] = dir_state * locked_w
    return w


def target_weights(ctx, params):
    profile = str(params.get("profile", "p02")) if params is not None else "p02"
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    length, mode = PROFILES[profile]
    symbols = list(ctx.symbols)
    bar_index = ctx.index
    n_bars = len(bar_index)
    if n_bars == 0 or len(symbols) == 0:
        return pd.DataFrame(0.0, index=bar_index, columns=symbols, dtype=np.float64)
    bar_open_ts = bar_index.to_numpy(dtype=np.int64)
    bar_close_ts = bar_open_ts + BAR_MS
    block_id = (bar_close_ts - 1) // BLOCK_MS
    dec_idx = np.flatnonzero((bar_close_ts % BLOCK_MS) == 0)
    block_close_ts = bar_close_ts[dec_idx]
    close_ts_to_h = (
        {int(bar_close_ts[h]): h for h in range(n_bars)}
        if mode == "kl_price_ret"
        else None
    )
    venue_stats = {}
    if mode not in ("kl_price_ret", "kl_perp_taker"):
        buy_raw = ctx.hyblock("hb_buy_volume")
        sell_raw = ctx.hyblock("hb_sell_volume")
        if mode == "spot_only_full":
            req_venues = ("binance_spot",)
        elif mode == "perp_only_full":
            req_venues = ("binance_perp_stable",)
        else:
            req_venues = ("binance_spot", "binance_perp_stable")
        need_strict = mode == "core_2v_strict"
        for venue in req_venues:
            venue_stats[venue] = load_venue_block_stats(
                ctx,
                buy_raw,
                sell_raw,
                venue,
                symbols,
                bar_index,
                n_bars,
                dec_idx,
                block_id,
                need_strict,
            )
    out = {}
    for sym in symbols:
        if sym in ctx.close.columns:
            close = ctx.close[sym].to_numpy(dtype=np.float64, na_value=np.nan)
        else:
            close = np.full(n_bars, np.nan, dtype=np.float64)
        if mode == "kl_perp_taker":
            qv = (
                ctx.quote_volume[sym].to_numpy(dtype=np.float64, na_value=np.nan)
                if sym in ctx.quote_volume.columns
                else np.full(n_bars, np.nan, dtype=np.float64)
            )
            tbqv = (
                ctx.taker_buy_quote_volume[sym].to_numpy(dtype=np.float64, na_value=np.nan)
                if sym in ctx.taker_buy_quote_volume.columns
                else np.full(n_bars, np.nan, dtype=np.float64)
            )
        else:
            qv = None
            tbqv = None
        sigma_eff = compute_hourly_vol(close, bar_open_ts, bar_close_ts)
        signal_m = build_signal_m(
            mode,
            length,
            sym,
            venue_stats,
            close,
            qv,
            tbqv,
            dec_idx,
            block_id,
            block_close_ts,
            close_ts_to_h,
        )
        u = causal_mid_rank(signal_m, block_close_ts)
        out[sym] = run_state_machine(close, bar_close_ts, sigma_eff, dec_idx, u)
    return pd.DataFrame(out, index=bar_index, columns=symbols, dtype=np.float64)
