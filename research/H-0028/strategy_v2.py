import numpy as np
import pandas as pd

from lab.harness.api import on_bars

TIMEFRAME = "4h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DATASETS = [
    "hb_buy_volume@binance_spot",
    "hb_buy_volume@binance_perp_stable",
    "hb_sell_volume@binance_spot",
    "hb_sell_volume@binance_perp_stable",
]

ALL_BUCKETS = (
    "bucket_1",
    "bucket_2",
    "bucket_3",
    "bucket_4",
    "bucket_5",
    "bucket_6",
    "bucket_7",
)
GE10K_BUCKETS = ("bucket_4", "bucket_5", "bucket_6", "bucket_7")
LT10K_BUCKETS = ("bucket_1", "bucket_2", "bucket_3")
REQUIRED_EXCHANGES = ("binance_spot", "binance_perp_stable")
DIAG_PROFILES = frozenset({"p05", "p06", "p07", "p08", "p09", "p10"})
DIAG_COMMON_START_MS = 1705708800000
SPOT_CHECK_TS_MS = 1703462400000
BAR_MS_4H = 14400000

PROFILES = {
    "p01": ("two_venue", "binance_spot", ALL_BUCKETS, "binance_perp_stable", ALL_BUCKETS, 12, 6, 1),
    "p02": ("two_venue", "binance_spot", ALL_BUCKETS, "binance_perp_stable", ALL_BUCKETS, 18, 9, 1),
    "p03": ("two_venue", "binance_spot", GE10K_BUCKETS, "binance_perp_stable", GE10K_BUCKETS, 12, 6, 1),
    "p04": ("two_venue", "binance_spot", GE10K_BUCKETS, "binance_perp_stable", GE10K_BUCKETS, 18, 9, 1),
    "p05": ("single_hb", "binance_spot", ALL_BUCKETS, None, None, 12, 6, 1),
    "p06": ("single_hb", "binance_perp_stable", ALL_BUCKETS, None, None, 12, 6, -1),
    "p07": ("two_venue", "binance_spot", GE10K_BUCKETS, "binance_perp_stable", LT10K_BUCKETS, 12, 6, 1),
    "p08": ("same_venue", "binance_perp_stable", GE10K_BUCKETS, "binance_perp_stable", LT10K_BUCKETS, 12, 6, 1),
    "p09": ("klines_nt", None, None, None, None, 12, 6, -1),
    "p10": ("klines_rt", None, None, None, None, 12, 2, 1),
}


def _safe_on_bars(ctx, rows, col, how, bar_index, symbols, empty_fill):
    if len(rows) == 0:
        return pd.DataFrame(empty_fill, index=bar_index, columns=symbols, dtype=np.float64)
    out = on_bars(ctx, rows, col, how)
    return out.reindex(index=bar_index, columns=symbols).astype(np.float64)


def _aggregate_venue(ctx, buy_raw, sell_raw, exchange_name, bucket_subset, bar_index, symbols):
    b_ex_mask = (
        (buy_raw["exchange"] == exchange_name).fillna(False).to_numpy(dtype=bool)
        & buy_raw["variant"].isin(ALL_BUCKETS).fillna(False).to_numpy(dtype=bool)
    )
    s_ex_mask = (
        (sell_raw["exchange"] == exchange_name).fillna(False).to_numpy(dtype=bool)
        & sell_raw["variant"].isin(ALL_BUCKETS).fillna(False).to_numpy(dtype=bool)
    )
    b_ex = buy_raw.loc[b_ex_mask, ["symbol", "available_ts", "variant", "buy_volume"]]
    s_ex = sell_raw.loc[s_ex_mask, ["symbol", "available_ts", "variant", "sell_volume"]]

    b_val = b_ex["buy_volume"].to_numpy(dtype=np.float64, na_value=np.nan)
    s_val = s_ex["sell_volume"].to_numpy(dtype=np.float64, na_value=np.nan)

    b_bad_mask = (~np.isnan(b_val)) & ((~np.isfinite(b_val)) | (b_val < 0.0))
    s_bad_mask = (~np.isnan(s_val)) & ((~np.isfinite(s_val)) | (s_val < 0.0))
    b_bad = b_ex.loc[b_bad_mask]
    s_bad = s_ex.loc[s_bad_mask]
    n_bad_b = _safe_on_bars(ctx, b_bad, "available_ts", "count", bar_index, symbols, 0.0).fillna(0.0)
    n_bad_s = _safe_on_bars(ctx, s_bad, "available_ts", "count", bar_index, symbols, 0.0).fillna(0.0)

    b_pos_mask = np.isfinite(b_val) & (b_val > 0.0)
    s_pos_mask = np.isfinite(s_val) & (s_val > 0.0)
    b_pos = b_ex.loc[b_pos_mask]
    s_pos = s_ex.loc[s_pos_mask]

    b_min_rows = b_pos.drop_duplicates(subset=["symbol", "available_ts"])
    s_min_rows = s_pos.drop_duplicates(subset=["symbol", "available_ts"])
    n_buy_min = _safe_on_bars(ctx, b_min_rows, "buy_volume", "count", bar_index, symbols, 0.0).fillna(0.0)
    n_sell_min = _safe_on_bars(ctx, s_min_rows, "sell_volume", "count", bar_index, symbols, 0.0).fillna(0.0)
    b_all = _safe_on_bars(ctx, b_pos, "buy_volume", "sum", bar_index, symbols, np.nan)
    s_all = _safe_on_bars(ctx, s_pos, "sell_volume", "sum", bar_index, symbols, np.nan)

    healthy = (
        (n_bad_b == 0.0)
        & (n_bad_s == 0.0)
        & (n_buy_min >= 120.0)
        & (n_sell_min >= 120.0)
        & np.isfinite(b_all)
        & np.isfinite(s_all)
        & (b_all > 0.0)
        & (s_all > 0.0)
    )

    if bucket_subset == ALL_BUCKETS:
        raw_b = b_all
        raw_s = s_all
    else:
        b_sub = b_pos.loc[b_pos["variant"].isin(bucket_subset).fillna(False).to_numpy(dtype=bool)]
        s_sub = s_pos.loc[s_pos["variant"].isin(bucket_subset).fillna(False).to_numpy(dtype=bool)]
        raw_b = _safe_on_bars(ctx, b_sub, "buy_volume", "sum", bar_index, symbols, np.nan)
        raw_s = _safe_on_bars(ctx, s_sub, "sell_volume", "sum", bar_index, symbols, np.nan)

    b_sub_out = raw_b.fillna(0.0).where(healthy, np.nan)
    s_sub_out = raw_s.fillna(0.0).where(healthy, np.nan)
    return healthy, b_sub_out, s_sub_out


def _compute_mid_rank(d_frame, symbols):
    result = {}
    for sym in symbols:
        d_arr = d_frame[sym].to_numpy(dtype=np.float64)
        n_len = len(d_arr)
        u_arr = np.full(n_len, np.nan, dtype=np.float64)
        for k in range(n_len):
            dk = d_arr[k]
            if not np.isfinite(dk):
                continue
            start = 0 if k < 359 else k - 359
            end = k + 1
            win = d_arr[start:end]
            win = win[np.isfinite(win)]
            n_obs = win.size
            if n_obs >= 180:
                less_cnt = int(np.count_nonzero(win < dk))
                eq_cnt = int(np.count_nonzero(win == dk))
                u_arr[k] = (less_cnt + 0.5 * eq_cnt) / float(n_obs)
        result[sym] = u_arr
    return result


def target_weights(ctx, params):
    profile = params["profile"] if params and "profile" in params else "p01"
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")

    bar_index = ctx.index
    symbols = list(ctx.symbols)
    n_bars = len(bar_index)
    if n_bars == 0:
        return pd.DataFrame(0.0, index=bar_index, columns=symbols, dtype=np.float64)

    mode, ex_a, buck_a, ex_b, buck_b, window_bars, min_valid, sign = PROFILES[profile]
    bar_close_ts_arr = bar_index.to_numpy(dtype=np.int64) + BAR_MS_4H
    close = ctx.close.reindex(index=bar_index, columns=symbols).astype(np.float64)

    if mode in ("two_venue", "same_venue", "single_hb"):
        buy_raw = ctx.hyblock("hb_buy_volume")
        sell_raw = ctx.hyblock("hb_sell_volume")
        last_idx = n_bars - 1
        if int(bar_close_ts_arr[last_idx]) >= SPOT_CHECK_TS_MS:
            for req_ex in REQUIRED_EXCHANGES:
                if not bool((buy_raw["exchange"] == req_ex).fillna(False).any()):
                    raise ValueError(f"Missing required exchange {req_ex} in hb_buy_volume")
                if not bool((sell_raw["exchange"] == req_ex).fillna(False).any()):
                    raise ValueError(f"Missing required exchange {req_ex} in hb_sell_volume")

        if mode in ("two_venue", "same_venue"):
            h_a, ba, sa = _aggregate_venue(ctx, buy_raw, sell_raw, ex_a, buck_a, bar_index, symbols)
            h_b, bb, sb = _aggregate_venue(ctx, buy_raw, sell_raw, ex_b, buck_b, bar_index, symbols)
            joint = h_a & h_b
            cnt = joint.astype(np.float64).rolling(window_bars, min_periods=1).sum()
            sum_ba = ba.where(joint, 0.0).rolling(window_bars, min_periods=1).sum()
            sum_sa = sa.where(joint, 0.0).rolling(window_bars, min_periods=1).sum()
            sum_bb = bb.where(joint, 0.0).rolling(window_bars, min_periods=1).sum()
            sum_sb = sb.where(joint, 0.0).rolling(window_bars, min_periods=1).sum()
            den_a = sum_ba + sum_sa
            den_b = sum_bb + sum_sb
            ok = joint & (cnt >= float(min_valid)) & (den_a > 0.0) & (den_b > 0.0)
            imb_a = (sum_ba - sum_sa) / den_a.where(den_a > 0.0, 1.0)
            imb_b = (sum_bb - sum_sb) / den_b.where(den_b > 0.0, 1.0)
            d_frame = (imb_a - imb_b).where(ok, np.nan)
        else:
            h_a, ba, sa = _aggregate_venue(ctx, buy_raw, sell_raw, ex_a, buck_a, bar_index, symbols)
            cnt = h_a.astype(np.float64).rolling(window_bars, min_periods=1).sum()
            sum_ba = ba.where(h_a, 0.0).rolling(window_bars, min_periods=1).sum()
            sum_sa = sa.where(h_a, 0.0).rolling(window_bars, min_periods=1).sum()
            den_a = sum_ba + sum_sa
            ok = h_a & (cnt >= float(min_valid)) & (den_a > 0.0)
            imb_a = (sum_ba - sum_sa) / den_a.where(den_a > 0.0, 1.0)
            d_frame = (float(sign) * imb_a).where(ok, np.nan)
    elif mode == "klines_nt":
        qv = ctx.quote_volume.reindex(index=bar_index, columns=symbols).astype(np.float64)
        tbqv = ctx.taker_buy_quote_volume.reindex(index=bar_index, columns=symbols).astype(np.float64)
        valid_kl = (
            np.isfinite(close)
            & (close > 0.0)
            & np.isfinite(qv)
            & (qv > 0.0)
            & np.isfinite(tbqv)
            & (tbqv >= 0.0)
            & (tbqv <= qv * (1.0 + 1e-6))
        )
        tbqv_c = np.minimum(np.maximum(tbqv, 0.0), qv)
        cnt = valid_kl.astype(np.float64).rolling(window_bars, min_periods=1).sum()
        sum_num = (2.0 * tbqv_c - qv).where(valid_kl, 0.0).rolling(window_bars, min_periods=1).sum()
        sum_den = qv.where(valid_kl, 0.0).rolling(window_bars, min_periods=1).sum()
        ok = valid_kl & (cnt >= float(min_valid)) & (sum_den > 0.0)
        d_frame = (float(sign) * (sum_num / sum_den.where(sum_den > 0.0, 1.0))).where(ok, np.nan)
    elif mode == "klines_rt":
        close_lag = close.shift(12)
        ok = np.isfinite(close) & (close > 0.0) & np.isfinite(close_lag) & (close_lag > 0.0)
        ratio = (close / close_lag.where(ok, 1.0)).where(ok, 1.0)
        d_frame = np.log(ratio).where(ok, np.nan)
    else:
        raise ValueError(f"Unsupported profile mode: {mode}")

    u_map = _compute_mid_rank(d_frame, symbols)

    prev_close = close.shift(1)
    valid_ret = np.isfinite(close) & (close > 0.0) & np.isfinite(prev_close) & (prev_close > 0.0)
    ret_ratio = (close / prev_close.where(valid_ret, 1.0)).where(valid_ret, 1.0)
    ret_4h = np.log(ret_ratio).where(valid_ret, np.nan)
    ann_factor = np.sqrt(6.0 * 365.0)
    sigma_20d = ret_4h.rolling(120, min_periods=60).std(ddof=1) * ann_factor
    sigma_5d = ret_4h.rolling(30, min_periods=15).std(ddof=1) * ann_factor
    both_fin = np.isfinite(sigma_20d) & np.isfinite(sigma_5d)
    sigma_eff = np.maximum(sigma_20d, sigma_5d).where(both_fin, np.nan)
    safe_denom = np.maximum(sigma_eff.where(both_fin, 0.15), 0.15)
    w_raw = (0.08 / safe_denom).clip(upper=0.25).where(both_fin, np.nan)

    is_diag = profile in DIAG_PROFILES
    target_data = {}
    for sym in symbols:
        close_arr = close[sym].to_numpy(dtype=np.float64)
        u_arr = u_map[sym]
        w_arr = w_raw[sym].to_numpy(dtype=np.float64)
        tgt_arr = np.zeros(n_bars, dtype=np.float64)
        dir_state = 0
        locked_w = 0.0
        miss_streak = 0

        for k in range(n_bars):
            ck = close_arr[k]
            if not (np.isfinite(ck) and ck > 0.0):
                dir_state = 0
                locked_w = 0.0
                miss_streak = 0
                tgt_arr[k] = 0.0
                continue

            if is_diag and bar_close_ts_arr[k] < DIAG_COMMON_START_MS:
                dir_state = 0
                locked_w = 0.0
                miss_streak = 0
                tgt_arr[k] = 0.0
                continue

            uk = u_arr[k]
            wk = w_arr[k]
            if not np.isfinite(uk):
                if dir_state == 0:
                    miss_streak = 0
                    tgt_arr[k] = 0.0
                else:
                    miss_streak += 1
                    if miss_streak >= 3:
                        dir_state = 0
                        locked_w = 0.0
                        miss_streak = 0
                        tgt_arr[k] = 0.0
                    else:
                        if np.isfinite(wk) and wk <= 0.65 * locked_w:
                            locked_w = wk
                        tgt_arr[k] = dir_state * locked_w
                continue

            miss_streak = 0
            if dir_state == 0:
                if uk >= 0.80 and np.isfinite(wk):
                    dir_state = 1
                    locked_w = wk
                elif uk <= 0.20 and np.isfinite(wk):
                    dir_state = -1
                    locked_w = wk
            elif dir_state == 1:
                if uk <= 0.20:
                    if np.isfinite(wk):
                        dir_state = -1
                        locked_w = wk
                    else:
                        dir_state = 0
                        locked_w = 0.0
                elif uk < 0.50:
                    dir_state = 0
                    locked_w = 0.0
                elif np.isfinite(wk) and wk <= 0.65 * locked_w:
                    locked_w = wk
            elif dir_state == -1:
                if uk >= 0.80:
                    if np.isfinite(wk):
                        dir_state = 1
                        locked_w = wk
                    else:
                        dir_state = 0
                        locked_w = 0.0
                elif uk > 0.50:
                    dir_state = 0
                    locked_w = 0.0
                elif np.isfinite(wk) and wk <= 0.65 * locked_w:
                    locked_w = wk

            tgt_arr[k] = dir_state * locked_w

        target_data[sym] = tgt_arr

    return pd.DataFrame(target_data, index=bar_index, columns=symbols, dtype=np.float64)
