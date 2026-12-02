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


def filter_same_8h_block(df, bar_close_ts, block_id):
    if df is None or len(df) == 0 or len(bar_close_ts) == 0:
        return df
    avail = df["available_ts"].to_numpy(dtype=np.int64, copy=False)
    idx = np.searchsorted(bar_close_ts, avail, side="left")
    in_range = idx < len(bar_close_ts)
    if not in_range.any():
        return df.loc[in_range]
    safe_idx = np.where(in_range, idx, 0)
    row_bid = (avail - 1) // BLOCK_MS
    same_block = in_range & (block_id[safe_idx] == row_bid)
    if same_block.all():
        return df
    return df.loc[same_block]


def safe_on_bars_sum(ctx, df, col, symbols, bar_index, n_bars, bar_close_ts, block_id):
    out = {s: np.zeros(n_bars, dtype=np.float64) for s in symbols}
    if df is None or len(df) == 0:
        return out
    df_f = filter_same_8h_block(df, bar_close_ts, block_id)
    if df_f is None or len(df_f) == 0:
        return out
    res = on_bars(ctx, df_f, col, "sum")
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


def _process_hyblock_side(
    ctx,
    raw_df,
    val_col,
    venue,
    symbol_set,
    symbols,
    bar_index,
    n_bars,
    bar_close_ts,
    block_id,
    dec_idx,
    need_large,
    need_small,
    need_strict_small,
):
    m_dec = len(dec_idx)
    corrupt_8h = {s: np.zeros(m_dec, dtype=np.float64) for s in symbols}
    vol_large_8h = {s: np.zeros(m_dec, dtype=np.float64) for s in symbols}
    vol_small_8h = {s: np.zeros(m_dec, dtype=np.float64) for s in symbols}
    vol_strict_8h = {s: np.zeros(m_dec, dtype=np.float64) for s in symbols}

    if raw_df is None or len(raw_df) == 0:
        return corrupt_8h, vol_large_8h, vol_small_8h, vol_strict_8h, None

    mask = (
        (raw_df["exchange"] == venue)
        & raw_df["symbol"].isin(symbol_set)
        & raw_df["variant"].isin(ALL_BUCKETS)
    )
    if not mask.any():
        return corrupt_8h, vol_large_8h, vol_small_8h, vol_strict_8h, None

    df_v = raw_df.loc[mask, ["symbol", "exchange", "variant", "available_ts", val_col]]
    val_series = df_v[val_col]
    not_null = val_series.notna().to_numpy(dtype=np.bool_, copy=False)
    vals = val_series.to_numpy(dtype=np.float64, na_value=np.nan)

    corrupt_mask = not_null & ((~np.isfinite(vals)) | (vals < 0.0))
    if corrupt_mask.any():
        df_corrupt = df_v.loc[corrupt_mask, ["symbol", "available_ts"]].copy()
        df_corrupt["_flag"] = 1.0
        c_1h = safe_on_bars_sum(
            ctx, df_corrupt, "_flag", symbols, bar_index, n_bars, bar_close_ts, block_id
        )
        for s in symbols:
            corrupt_8h[s] = sum_to_8h_blocks(c_1h[s], dec_idx, block_id)

    valid_mask = not_null & np.isfinite(vals) & (vals >= 0.0)
    if not valid_mask.any():
        return corrupt_8h, vol_large_8h, vol_small_8h, vol_strict_8h, None

    df_valid = df_v.loc[valid_mask].drop_duplicates(
        subset=["symbol", "exchange", "variant", "available_ts"], keep="last"
    )
    pos_vals = df_valid[val_col].to_numpy(dtype=np.float64, na_value=np.nan)
    pos_mask = pos_vals > 0.0
    if not pos_mask.any():
        return corrupt_8h, vol_large_8h, vol_small_8h, vol_strict_8h, None

    df_pos = df_valid.loc[pos_mask]
    act_keys = df_pos[["symbol", "available_ts"]].drop_duplicates(
        subset=["symbol", "available_ts"]
    )

    if need_large:
        l_mask = df_pos["variant"].isin(LARGE_BUCKETS)
        if l_mask.any():
            l_1h = safe_on_bars_sum(
                ctx, df_pos.loc[l_mask], val_col, symbols, bar_index, n_bars, bar_close_ts, block_id
            )
            for s in symbols:
                vol_large_8h[s] = sum_to_8h_blocks(l_1h[s], dec_idx, block_id)

    if need_small:
        s_mask = df_pos["variant"].isin(SMALL_BUCKETS)
        if s_mask.any():
            s_1h = safe_on_bars_sum(
                ctx, df_pos.loc[s_mask], val_col, symbols, bar_index, n_bars, bar_close_ts, block_id
            )
            for s in symbols:
                vol_small_8h[s] = sum_to_8h_blocks(s_1h[s], dec_idx, block_id)

    if need_strict_small:
        ss_mask = df_pos["variant"].isin(STRICT_SMALL_BUCKETS)
        if ss_mask.any():
            ss_1h = safe_on_bars_sum(
                ctx, df_pos.loc[ss_mask], val_col, symbols, bar_index, n_bars, bar_close_ts, block_id
            )
            for s in symbols:
                vol_strict_8h[s] = sum_to_8h_blocks(ss_1h[s], dec_idx, block_id)

    return corrupt_8h, vol_large_8h, vol_small_8h, vol_strict_8h, act_keys


def extract_venue_data(
    ctx,
    raw_buy,
    raw_sell,
    venue,
    symbols,
    bar_index,
    n_bars,
    bar_close_ts,
    block_id,
    dec_idx,
    need_large,
    need_small,
    need_strict_small,
):
    symbol_set = frozenset(symbols)
    m_dec = len(dec_idx)
    c_buy, bl_8h, bs_8h, bss_8h, act_buy = _process_hyblock_side(
        ctx,
        raw_buy,
        "buy_volume",
        venue,
        symbol_set,
        symbols,
        bar_index,
        n_bars,
        bar_close_ts,
        block_id,
        dec_idx,
        need_large,
        need_small,
        need_strict_small,
    )
    c_sell, sl_8h, ss_8h, sss_8h, act_sell = _process_hyblock_side(
        ctx,
        raw_sell,
        "sell_volume",
        venue,
        symbol_set,
        symbols,
        bar_index,
        n_bars,
        bar_close_ts,
        block_id,
        dec_idx,
        need_large,
        need_small,
        need_strict_small,
    )

    corrupt_8h = {s: c_buy[s] + c_sell[s] for s in symbols}
    act_8h = {s: np.zeros(m_dec, dtype=np.float64) for s in symbols}

    if act_buy is not None and act_sell is not None:
        act_df = pd.concat([act_buy, act_sell], ignore_index=True).drop_duplicates(
            subset=["symbol", "available_ts"]
        )
    elif act_buy is not None:
        act_df = act_buy.copy()
    elif act_sell is not None:
        act_df = act_sell.copy()
    else:
        act_df = None

    if act_df is not None and len(act_df) > 0:
        act_df = act_df.copy()
        act_df["_act"] = 1.0
        act_1h = safe_on_bars_sum(
            ctx, act_df, "_act", symbols, bar_index, n_bars, bar_close_ts, block_id
        )
        for s in symbols:
            act_8h[s] = sum_to_8h_blocks(act_1h[s], dec_idx, block_id)

    return {
        "corrupt": corrupt_8h,
        "act": act_8h,
        "b_l": bl_8h,
        "s_l": sl_8h,
        "b_s": bs_8h,
        "s_s": ss_8h,
        "b_ss": bss_8h,
        "s_ss": sss_8h,
    }


def _rolling_cal_std_1h(r, valid, bar_close_ts, win_h, min_obs):
    n_bars = len(r)
    out = np.full(n_bars, np.nan, dtype=np.float64)
    if n_bars < min_obs:
        return out

    valid_cs = np.zeros(n_bars + 1, dtype=np.int64)
    np.cumsum(valid, dtype=np.int64, out=valid_cs[1 : n_bars + 1])

    cutoffs = bar_close_ts - (win_h - 1) * BAR_MS
    left_idx = np.searchsorted(bar_close_ts, cutoffs, side="left")
    idx_arr = np.arange(n_bars, dtype=np.int64)
    cnt = valid_cs[1 : n_bars + 1] - valid_cs[left_idx]

    enough = cnt >= min_obs
    if not enough.any():
        return out

    fast_mask = (
        enough
        & (idx_arr >= (win_h - 1))
        & (cnt == win_h)
        & ((idx_arr - left_idx + 1) == win_h)
    )
    if fast_mask.any():
        view = np.lib.stride_tricks.sliding_window_view(r, win_h)
        fast_h = np.flatnonzero(fast_mask)
        fast_k = fast_h - (win_h - 1)
        chunk_size = 4096
        n_fast = len(fast_h)
        for start in range(0, n_fast, chunk_size):
            end = start + chunk_size
            if end > n_fast:
                end = n_fast
            blk = view[fast_k[start:end]]
            out[fast_h[start:end]] = np.std(blk, axis=1, ddof=1) * ANN

    slow_mask = enough & (~fast_mask)
    if slow_mask.any():
        slow_h = np.flatnonzero(slow_mask)
        for h_val in slow_h:
            h = int(h_val)
            l_i = int(left_idx[h])
            seg_r = r[l_i : h + 1]
            seg_v = valid[l_i : h + 1]
            out[h] = float(np.std(seg_r[seg_v], ddof=1)) * ANN

    return out


def compute_hourly_vol(close, bar_open_ts, bar_close_ts):
    n_bars = len(close)
    r = np.full(n_bars, np.nan, dtype=np.float64)
    valid = np.zeros(n_bars, dtype=np.bool_)
    if n_bars >= 2:
        c_prev = close[0 : n_bars - 1]
        c_curr = close[1:n_bars]
        dt = bar_open_ts[1:n_bars] - bar_open_ts[0 : n_bars - 1]
        ok = (
            (dt == BAR_MS)
            & np.isfinite(c_prev)
            & np.isfinite(c_curr)
            & (c_prev > 0.0)
            & (c_curr > 0.0)
        )
        valid[1:n_bars] = ok
        r_slice = np.full(n_bars - 1, np.nan, dtype=np.float64)
        r_slice[ok] = np.log(c_curr[ok] / c_prev[ok])
        r[1:n_bars] = r_slice

    s5 = _rolling_cal_std_1h(r, valid, bar_close_ts, VOL_FAST_H, VOL_FAST_MIN)
    s20 = _rolling_cal_std_1h(r, valid, bar_close_ts, VOL_SLOW_H, VOL_SLOW_MIN)
    sigma_eff = np.full(n_bars, np.nan, dtype=np.float64)
    both_ok = np.isfinite(s5) & np.isfinite(s20) & (s5 > 0.0) & (s20 > 0.0)
    sigma_eff[both_ok] = np.maximum(s5[both_ok], s20[both_ok])
    return sigma_eff


def rolling_equal_mean(bar_sig, block_close_ts, length):
    m_dec = len(bar_sig)
    out = np.full(m_dec, np.nan, dtype=np.float64)
    min_valid = int(math.ceil(0.50 * length))
    win_ms = length * BLOCK_MS
    left = 0
    for c in range(m_dec):
        t_c = int(block_close_ts[c])
        while left <= c and (t_c - int(block_close_ts[left])) >= win_ms:
            left += 1
        if t_c < SMOOTH_START_CLOSE_TS:
            continue
        if not np.isfinite(bar_sig[c]):
            continue
        seg = bar_sig[left : c + 1]
        valid = seg[np.isfinite(seg)]
        if len(valid) >= min_valid:
            out[c] = float(np.mean(valid))
    return out


def rolling_rawvol_signal(
    joint_h,
    b_l_spot,
    s_l_spot,
    b_s_spot,
    s_s_spot,
    b_l_perp,
    s_l_perp,
    b_s_perp,
    s_s_perp,
    block_close_ts,
    length,
):
    m_dec = len(joint_h)
    out = np.full(m_dec, np.nan, dtype=np.float64)
    min_valid = int(math.ceil(0.50 * length))
    win_ms = length * BLOCK_MS
    left = 0
    for c in range(m_dec):
        t_c = int(block_close_ts[c])
        while left <= c and (t_c - int(block_close_ts[left])) >= win_ms:
            left += 1
        if t_c < SMOOTH_START_CLOSE_TS:
            continue
        if not joint_h[c]:
            continue
        h_seg = joint_h[left : c + 1]
        if int(np.sum(h_seg)) < min_valid:
            continue
        bl_sp = float(np.sum(b_l_spot[left : c + 1][h_seg]))
        sl_sp = float(np.sum(s_l_spot[left : c + 1][h_seg]))
        bs_sp = float(np.sum(b_s_spot[left : c + 1][h_seg]))
        ss_sp = float(np.sum(s_s_spot[left : c + 1][h_seg]))
        bl_pp = float(np.sum(b_l_perp[left : c + 1][h_seg]))
        sl_pp = float(np.sum(s_l_perp[left : c + 1][h_seg]))
        bs_pp = float(np.sum(b_s_perp[left : c + 1][h_seg]))
        ss_pp = float(np.sum(s_s_perp[left : c + 1][h_seg]))
        dl_sp = bl_sp + sl_sp
        ds_sp = bs_sp + ss_sp
        dl_pp = bl_pp + sl_pp
        ds_pp = bs_pp + ss_pp
        if dl_sp > 0.0 and ds_sp > 0.0 and dl_pp > 0.0 and ds_pp > 0.0:
            f_sp = (bl_sp - sl_sp) / dl_sp - (bs_sp - ss_sp) / ds_sp
            f_pp = (bl_pp - sl_pp) / dl_pp - (bs_pp - ss_pp) / ds_pp
            out[c] = 0.5 * (f_sp + f_pp)
    return out


def compute_price_ret_signal(close, dec_idx, block_close_ts, close_ts_to_h, length):
    m_dec = len(dec_idx)
    out = np.full(m_dec, np.nan, dtype=np.float64)
    lag_ms = length * BLOCK_MS
    for c in range(m_dec):
        t_c = int(block_close_ts[c])
        if t_c < SMOOTH_START_CLOSE_TS:
            continue
        h_now = int(dec_idx[c])
        p_now = close[h_now]
        if not (np.isfinite(p_now) and p_now > 0.0):
            continue
        h_prev = close_ts_to_h.get(t_c - lag_ms)
        if h_prev is None:
            continue
        p_prev = close[h_prev]
        if np.isfinite(p_prev) and p_prev > 0.0:
            out[c] = math.log(p_now / p_prev)
    return out


def compute_kl_perp_taker_signal(
    quote_vol, taker_buy_quote_vol, dec_idx, block_id, block_close_ts, length
):
    m_dec = len(dec_idx)
    bar_sig = np.full(m_dec, np.nan, dtype=np.float64)
    for c in range(m_dec):
        if int(block_close_ts[c]) < RAW_START_CLOSE_TS:
            continue
        h = int(dec_idx[c])
        bid = block_id[h]
        j0 = 0 if h < 7 else h - 7
        qv_sum = 0.0
        tb_sum = 0.0
        valid_bars = 0
        corrupt = False
        for j in range(j0, h + 1):
            if block_id[j] != bid:
                continue
            qv = quote_vol[j]
            tb = taker_buy_quote_vol[j]
            if np.isfinite(qv) and np.isfinite(tb):
                if qv < 0.0 or tb < 0.0 or tb > qv * (1.0 + 1e-9):
                    corrupt = True
                    break
                qv_sum += qv
                tb_sum += tb
                valid_bars += 1
        if (not corrupt) and valid_bars >= 4 and qv_sum > 0.0:
            imb = (2.0 * tb_sum - qv_sum) / qv_sum
            if imb > 1.0:
                imb = 1.0
            elif imb < -1.0:
                imb = -1.0
            bar_sig[c] = imb
    return rolling_equal_mean(bar_sig, block_close_ts, length)


def causal_mid_rank(signal_m, block_close_ts):
    m_dec = len(signal_m)
    out = np.full(m_dec, np.nan, dtype=np.float64)
    win_ms = RANK_WIN * BLOCK_MS
    left = 0
    for c in range(m_dec):
        t_c = int(block_close_ts[c])
        while left <= c and (t_c - int(block_close_ts[left])) >= win_ms:
            left += 1
        cur = signal_m[c]
        if not np.isfinite(cur):
            continue
        seg = signal_m[left : c + 1]
        valid = seg[np.isfinite(seg)]
        n_valid = len(valid)
        if n_valid < RANK_MIN_VALID:
            continue
        diff = valid - cur
        n_less = int(np.sum(diff < -TIE_EPS))
        n_eq = int(np.sum(np.abs(diff) <= TIE_EPS))
        if n_eq == n_valid:
            out[c] = 0.50
        else:
            out[c] = (n_less + 0.5 * n_eq) / float(n_valid)
    return out


def _apply_downward_trim(locked_w, locked_sigma, sig):
    eff_now = max(float(sig), VOL_FLOOR)
    if eff_now >= TRIM_RATIO * locked_sigma:
        w_raw_now = min(SYM_CAP, VOL_TARGET / eff_now)
        locked_w = min(locked_w, w_raw_now, locked_w * (locked_sigma / eff_now))
        locked_sigma = eff_now
    return locked_w, locked_sigma


def run_state_machine(close, bar_close_ts, sigma_eff, dec_idx, u):
    n_bars = len(close)
    w = np.zeros(n_bars, dtype=np.float64)
    is_dec = np.zeros(n_bars, dtype=np.bool_)
    u_1h = np.full(n_bars, np.nan, dtype=np.float64)
    if len(dec_idx) > 0:
        is_dec[dec_idx] = True
        u_1h[dec_idx] = u

    dir_state = 0
    locked_w = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = -1

    for h in range(n_bars):
        t_h = int(bar_close_ts[h])
        px = close[h]
        if t_h < ACTIVE_START_CLOSE_TS or not (np.isfinite(px) and px > 0.0):
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            last_valid_dec_ts = -1
            w[h] = 0.0
            continue

        sig = sigma_eff[h]
        sig_ok = bool(np.isfinite(sig) and sig > 0.0)

        if not is_dec[h]:
            if dir_state != 0:
                if last_valid_dec_ts >= 0:
                    elapsed = (t_h - last_valid_dec_ts) // BLOCK_MS
                else:
                    elapsed = MAX_MISS_BLOCKS + 1
                if elapsed > MAX_MISS_BLOCKS:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = -1
                    w[h] = 0.0
                    continue
                if sig_ok:
                    locked_w, locked_sigma = _apply_downward_trim(locked_w, locked_sigma, sig)
                w[h] = dir_state * locked_w
            else:
                w[h] = 0.0
            continue

        u_val = u_1h[h]
        if not np.isfinite(u_val):
            if dir_state != 0:
                if last_valid_dec_ts >= 0:
                    elapsed = (t_h - last_valid_dec_ts) // BLOCK_MS
                else:
                    elapsed = MAX_MISS_BLOCKS + 1
                if elapsed > MAX_MISS_BLOCKS:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = -1
                    w[h] = 0.0
                else:
                    if sig_ok:
                        locked_w, locked_sigma = _apply_downward_trim(locked_w, locked_sigma, sig)
                    w[h] = dir_state * locked_w
            else:
                w[h] = 0.0
            continue

        if dir_state != 0:
            if last_valid_dec_ts >= 0:
                prior_missed = ((t_h - last_valid_dec_ts) // BLOCK_MS) - 1
            else:
                prior_missed = MAX_MISS_BLOCKS + 1
            if prior_missed > MAX_MISS_BLOCKS:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = -1

        if dir_state == 0:
            if u_val >= 0.80:
                new_dir = 1
            elif u_val <= 0.20:
                new_dir = -1
            else:
                new_dir = 0
        elif dir_state == 1:
            if u_val <= 0.20:
                new_dir = -1
            elif u_val <= 0.50:
                new_dir = 0
            else:
                new_dir = 1
        else:
            if u_val >= 0.80:
                new_dir = 1
            elif u_val >= 0.50:
                new_dir = 0
            else:
                new_dir = -1

        if new_dir == 0:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            last_valid_dec_ts = -1
            w[h] = 0.0
        elif new_dir != dir_state:
            if sig_ok:
                eff_entry = max(float(sig), VOL_FLOOR)
                locked_w = min(SYM_CAP, VOL_TARGET / eff_entry)
                locked_sigma = eff_entry
                dir_state = new_dir
                last_valid_dec_ts = t_h
                w[h] = dir_state * locked_w
            else:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = -1
                w[h] = 0.0
        else:
            last_valid_dec_ts = t_h
            if sig_ok:
                locked_w, locked_sigma = _apply_downward_trim(locked_w, locked_sigma, sig)
            w[h] = dir_state * locked_w

    return w


def _build_hyblock_signal_m(mode, length, s, block_close_ts, spot_data, perp_data):
    m_dec = len(block_close_ts)
    raw_ok = block_close_ts >= RAW_START_CLOSE_TS
    bar_sig = np.full(m_dec, np.nan, dtype=np.float64)

    if mode == "spot_only_full":
        bl = spot_data["b_l"][s]
        sl = spot_data["s_l"][s]
        bs = spot_data["b_s"][s]
        ss = spot_data["s_s"][s]
        dl = bl + sl
        ds = bs + ss
        h_sp = (
            raw_ok
            & (spot_data["corrupt"][s] == 0.0)
            & (spot_data["act"][s] >= MIN_ACTIVE_MINS)
            & (dl > 0.0)
            & (ds > 0.0)
        )
        bar_sig[h_sp] = (bl[h_sp] - sl[h_sp]) / dl[h_sp] - (bs[h_sp] - ss[h_sp]) / ds[h_sp]
        return rolling_equal_mean(bar_sig, block_close_ts, length)

    if mode == "perp_only_full":
        bl = perp_data["b_l"][s]
        sl = perp_data["s_l"][s]
        bs = perp_data["b_s"][s]
        ss = perp_data["s_s"][s]
        dl = bl + sl
        ds = bs + ss
        h_pp = (
            raw_ok
            & (perp_data["corrupt"][s] == 0.0)
            & (perp_data["act"][s] >= MIN_ACTIVE_MINS)
            & (dl > 0.0)
            & (ds > 0.0)
        )
        bar_sig[h_pp] = (bl[h_pp] - sl[h_pp]) / dl[h_pp] - (bs[h_pp] - ss[h_pp]) / ds[h_pp]
        return rolling_equal_mean(bar_sig, block_close_ts, length)

    base_sp = raw_ok & (spot_data["corrupt"][s] == 0.0) & (spot_data["act"][s] >= MIN_ACTIVE_MINS)
    base_pp = raw_ok & (perp_data["corrupt"][s] == 0.0) & (perp_data["act"][s] >= MIN_ACTIVE_MINS)

    if mode == "large_only_2v":
        bl_sp = spot_data["b_l"][s]
        sl_sp = spot_data["s_l"][s]
        dl_sp = bl_sp + sl_sp
        bl_pp = perp_data["b_l"][s]
        sl_pp = perp_data["s_l"][s]
        dl_pp = bl_pp + sl_pp
        joint_h = base_sp & base_pp & (dl_sp > 0.0) & (dl_pp > 0.0)
        val_sp = (bl_sp[joint_h] - sl_sp[joint_h]) / dl_sp[joint_h]
        val_pp = (bl_pp[joint_h] - sl_pp[joint_h]) / dl_pp[joint_h]
        bar_sig[joint_h] = 0.5 * (val_sp + val_pp)
        return rolling_equal_mean(bar_sig, block_close_ts, length)

    if mode == "small_only_2v":
        bs_sp = spot_data["b_s"][s]
        ss_sp = spot_data["s_s"][s]
        ds_sp = bs_sp + ss_sp
        bs_pp = perp_data["b_s"][s]
        ss_pp = perp_data["s_s"][s]
        ds_pp = bs_pp + ss_pp
        joint_h = base_sp & base_pp & (ds_sp > 0.0) & (ds_pp > 0.0)
        val_sp = -(bs_sp[joint_h] - ss_sp[joint_h]) / ds_sp[joint_h]
        val_pp = -(bs_pp[joint_h] - ss_pp[joint_h]) / ds_pp[joint_h]
        bar_sig[joint_h] = 0.5 * (val_sp + val_pp)
        return rolling_equal_mean(bar_sig, block_close_ts, length)

    if mode == "core_2v_strict":
        bl_sp = spot_data["b_l"][s]
        sl_sp = spot_data["s_l"][s]
        dl_sp = bl_sp + sl_sp
        bss_sp = spot_data["b_ss"][s]
        sss_sp = spot_data["s_ss"][s]
        dss_sp = bss_sp + sss_sp
        bl_pp = perp_data["b_l"][s]
        sl_pp = perp_data["s_l"][s]
        dl_pp = bl_pp + sl_pp
        bss_pp = perp_data["b_ss"][s]
        sss_pp = perp_data["s_ss"][s]
        dss_pp = bss_pp + sss_pp
        joint_h = (
            base_sp
            & base_pp
            & (dl_sp > 0.0)
            & (dss_sp > 0.0)
            & (dl_pp > 0.0)
            & (dss_pp > 0.0)
        )
        val_sp = (
            (bl_sp[joint_h] - sl_sp[joint_h]) / dl_sp[joint_h]
            - (bss_sp[joint_h] - sss_sp[joint_h]) / dss_sp[joint_h]
        )
        val_pp = (
            (bl_pp[joint_h] - sl_pp[joint_h]) / dl_pp[joint_h]
            - (bss_pp[joint_h] - sss_pp[joint_h]) / dss_pp[joint_h]
        )
        bar_sig[joint_h] = 0.5 * (val_sp + val_pp)
        return rolling_equal_mean(bar_sig, block_close_ts, length)

    bl_sp = spot_data["b_l"][s]
    sl_sp = spot_data["s_l"][s]
    bs_sp = spot_data["b_s"][s]
    ss_sp = spot_data["s_s"][s]
    dl_sp = bl_sp + sl_sp
    ds_sp = bs_sp + ss_sp

    bl_pp = perp_data["b_l"][s]
    sl_pp = perp_data["s_l"][s]
    bs_pp = perp_data["b_s"][s]
    ss_pp = perp_data["s_s"][s]
    dl_pp = bl_pp + sl_pp
    ds_pp = bs_pp + ss_pp

    joint_h = (
        base_sp
        & base_pp
        & (dl_sp > 0.0)
        & (ds_sp > 0.0)
        & (dl_pp > 0.0)
        & (ds_pp > 0.0)
    )

    if mode == "core_2v_rawvol":
        return rolling_rawvol_signal(
            joint_h,
            bl_sp,
            sl_sp,
            bs_sp,
            ss_sp,
            bl_pp,
            sl_pp,
            bs_pp,
            ss_pp,
            block_close_ts,
            length,
        )

    val_sp = (
        (bl_sp[joint_h] - sl_sp[joint_h]) / dl_sp[joint_h]
        - (bs_sp[joint_h] - ss_sp[joint_h]) / ds_sp[joint_h]
    )
    val_pp = (
        (bl_pp[joint_h] - sl_pp[joint_h]) / dl_pp[joint_h]
        - (bs_pp[joint_h] - ss_pp[joint_h]) / ds_pp[joint_h]
    )
    bar_sig[joint_h] = 0.5 * (val_sp + val_pp)
    return rolling_equal_mean(bar_sig, block_close_ts, length)


def target_weights(ctx, params):
    if params is None or params.get("profile") is None:
        profile = "p03"
    else:
        profile = str(params.get("profile"))
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")

    length, mode = PROFILES[profile]
    symbols = list(ctx.symbols)
    bar_index = ctx.index
    n_bars = len(bar_index)
    if n_bars == 0 or len(symbols) == 0:
        return pd.DataFrame(0.0, index=bar_index, columns=symbols, dtype=np.float64)

    bar_open_ts = bar_index.to_numpy(dtype=np.int64)
    bar_close_ts = ctx.bar_close_ts.to_numpy(dtype=np.int64)
    block_id = (bar_close_ts - 1) // BLOCK_MS
    dec_idx = np.flatnonzero((bar_close_ts % BLOCK_MS) == 0)
    block_close_ts = bar_close_ts[dec_idx]

    close_ts_to_h = None
    spot_data = None
    perp_data = None

    if mode == "kl_price_ret":
        close_ts_to_h = {int(bar_close_ts[i]): i for i in range(n_bars)}
    elif mode != "kl_perp_taker":
        raw_buy = ctx.hyblock("hb_buy_volume")
        raw_sell = ctx.hyblock("hb_sell_volume")
        need_spot = mode != "perp_only_full"
        need_perp = mode != "spot_only_full"
        need_large = mode != "small_only_2v"
        need_small = mode not in ("large_only_2v", "core_2v_strict")
        need_strict_small = mode == "core_2v_strict"

        if need_spot:
            spot_data = extract_venue_data(
                ctx,
                raw_buy,
                raw_sell,
                "binance_spot",
                symbols,
                bar_index,
                n_bars,
                bar_close_ts,
                block_id,
                dec_idx,
                need_large,
                need_small,
                need_strict_small,
            )
        if need_perp:
            perp_data = extract_venue_data(
                ctx,
                raw_buy,
                raw_sell,
                "binance_perp_stable",
                symbols,
                bar_index,
                n_bars,
                bar_close_ts,
                block_id,
                dec_idx,
                need_large,
                need_small,
                need_strict_small,
            )

    weights_map = {}
    for s in symbols:
        if s in ctx.close.columns:
            close_arr = ctx.close[s].to_numpy(dtype=np.float64, copy=False)
        else:
            close_arr = np.full(n_bars, np.nan, dtype=np.float64)

        sigma_eff = compute_hourly_vol(close_arr, bar_open_ts, bar_close_ts)

        if mode == "kl_price_ret":
            signal_m = compute_price_ret_signal(
                close_arr, dec_idx, block_close_ts, close_ts_to_h, length
            )
        elif mode == "kl_perp_taker":
            if s in ctx.quote_volume.columns:
                qv_arr = ctx.quote_volume[s].to_numpy(dtype=np.float64, copy=False)
            else:
                qv_arr = np.full(n_bars, np.nan, dtype=np.float64)
            if s in ctx.taker_buy_quote_volume.columns:
                tb_arr = ctx.taker_buy_quote_volume[s].to_numpy(dtype=np.float64, copy=False)
            else:
                tb_arr = np.full(n_bars, np.nan, dtype=np.float64)
            signal_m = compute_kl_perp_taker_signal(
                qv_arr, tb_arr, dec_idx, block_id, block_close_ts, length
            )
        else:
            signal_m = _build_hyblock_signal_m(
                mode, length, s, block_close_ts, spot_data, perp_data
            )

        u = causal_mid_rank(signal_m, block_close_ts)
        weights_map[s] = run_state_machine(close_arr, bar_close_ts, sigma_eff, dec_idx, u)

    weights_df = pd.DataFrame(weights_map, index=bar_index, columns=symbols, dtype=np.float64)
    gross = weights_df.abs().sum(axis=1)
    over = gross > LEVERAGE
    if over.any():
        weights_df.loc[over] = weights_df.loc[over].div(gross.loc[over], axis=0) * LEVERAGE
    return weights_df
