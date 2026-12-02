import math

import numpy as np
import pandas as pd

from lab.harness.api import on_bars

TIMEFRAME = "8h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DATASETS = [
    "hb_top_trader_positions",
    "hb_top_trader_accounts",
    "metrics_5m",
    "funding",
]

RAW_MASK_START_MS = 1703203200000
RANK_START_MS = 1703462400000
ACTIVE_START_MS = 1706745600000
MIN_MATCHED_TICKS = 24
MAX_PAIR_SKEW_MS = 120000
BUCKET_5M_MS = 300000
VOL_TARGET = 0.08
VOL_FLOOR = 0.10
GROSS_CAP = 0.65
BETA_MIN = 0.50
BETA_MAX = 2.00
BETA_REANCHOR_REL = 0.25
TRIM_TRIGGER_RATIO = 0.65
ANNUALIZE_8H = math.sqrt(1095.0)

PROFILE_CFG = {
    "p01": ("coin_skew", 6, 3),
    "p02": ("coin_skew", 9, 5),
    "p03": ("coin_skew", 12, 6),
    "p04": ("coin_pos_only", 9, 5),
    "p05": ("coin_neg_acct_only", 9, 5),
    "p06": ("stable_skew", 9, 5),
    "p07": ("native_metrics5m_skew", 9, 5),
    "p08": ("native_price_trend_14d", 1, 1),
    "p09": ("native_funding_diff", 9, 5),
}


def _log_ret_valid(close):
    n = len(close)
    out = np.full(n, np.nan, dtype=np.float64)
    if n < 2:
        return out
    c0 = close[:-1]
    c1 = close[1:]
    valid = np.isfinite(c0) & (c0 > 0.0) & np.isfinite(c1) & (c1 > 0.0)
    safe_c0 = np.where(valid, c0, 1.0)
    safe_c1 = np.where(valid, c1, 1.0)
    out[1:] = np.where(valid, np.log(safe_c1 / safe_c0), np.nan)
    return out


def _ratio_to_long_pct(r):
    valid = np.isfinite(r) & (r >= 0.0)
    safe_r = np.where(valid, r, 0.0)
    return np.where(valid, 100.0 * safe_r / (1.0 + safe_r), np.nan)


def _latest_settled_funding_8h(ctx, symbol):
    rate = ctx.funding_rate[symbol].to_numpy(dtype=np.float64, na_value=np.nan)
    interval = ctx.funding_interval_hours[symbol].to_numpy(dtype=np.float64, na_value=np.nan)
    valid = np.isfinite(rate) & np.isfinite(interval) & (interval > 0.0)
    safe_interval = np.where(valid, interval, 1.0)
    return np.where(valid, rate * (8.0 / safe_interval), np.nan)


def _sum_across_symbols(grid, symbols, n_bars):
    total = np.zeros(n_bars, dtype=np.float64)
    for sym in symbols:
        if sym in grid.columns:
            total = total + grid[sym].to_numpy(dtype=np.float64, na_value=0.0)
    return total


def _split_corrupt_and_valid(ctx, df, n_bars):
    if len(df) == 0:
        empty = pd.DataFrame(columns=["symbol", "ts", "available_ts", "long_pct", "bucket_5m"])
        return empty, np.zeros(n_bars, dtype=np.float64)

    lp = df["long_pct"].to_numpy(dtype=np.float64, na_value=np.nan)
    sp = df["short_pct"].to_numpy(dtype=np.float64, na_value=np.nan)
    lp_present = ~np.isnan(lp)
    sp_present = ~np.isnan(sp)
    any_present = lp_present | sp_present
    both_present = lp_present & sp_present
    finite_both = np.isfinite(lp) & np.isfinite(sp)
    lp_safe = np.where(finite_both, lp, 0.0)
    sp_safe = np.where(finite_both, sp, 0.0)
    valid_mask = (
        both_present
        & finite_both
        & (lp_safe >= 0.0)
        & (lp_safe <= 100.0)
        & (sp_safe >= 0.0)
        & (sp_safe <= 100.0)
        & (np.abs(lp_safe + sp_safe - 100.0) <= 1.0)
    )
    corrupt_mask = any_present & (~valid_mask)

    if np.any(corrupt_mask):
        cdf = df.loc[corrupt_mask, ["symbol", "available_ts"]].reset_index(drop=True).copy()
        cdf["symbol"] = cdf["symbol"].astype(str)
        cdf["available_ts"] = cdf["available_ts"].to_numpy(dtype=np.int64)
        cdf["_c"] = 1.0
        c_grid = on_bars(ctx, cdf, "_c", "count").fillna(0.0)
        bar_corrupt = _sum_across_symbols(c_grid, SYMBOLS, n_bars)
    else:
        bar_corrupt = np.zeros(n_bars, dtype=np.float64)

    if np.any(valid_mask):
        vdf = df.loc[valid_mask, ["symbol", "ts", "available_ts"]].reset_index(drop=True).copy()
        vdf["symbol"] = vdf["symbol"].astype(str)
        vdf["ts"] = vdf["ts"].to_numpy(dtype=np.int64)
        vdf["available_ts"] = vdf["available_ts"].to_numpy(dtype=np.int64)
        vdf["long_pct"] = lp[valid_mask]
        vdf["bucket_5m"] = vdf["ts"] // BUCKET_5M_MS
        vdf = vdf.sort_values(["symbol", "available_ts", "ts"], kind="mergesort")
        vdf = vdf.drop_duplicates(subset=["symbol", "bucket_5m"], keep="last")
    else:
        vdf = pd.DataFrame(columns=["symbol", "ts", "available_ts", "long_pct", "bucket_5m"])

    return vdf, bar_corrupt


def _load_paired_hyblock_pair_series(ctx, exchange, n_bars):
    pos_raw = ctx.hyblock("hb_top_trader_positions")
    acct_raw = ctx.hyblock("hb_top_trader_accounts")
    pos_f = pos_raw.loc[
        (pos_raw["exchange"] == exchange)
        & (pos_raw["variant"] == "native")
        & pos_raw["symbol"].isin(SYMBOLS)
    ]
    acct_f = acct_raw.loc[
        (acct_raw["exchange"] == exchange)
        & (acct_raw["variant"] == "native")
        & acct_raw["symbol"].isin(SYMBOLS)
    ]

    pos_v, pos_corrupt = _split_corrupt_and_valid(ctx, pos_f, n_bars)
    acct_v, acct_corrupt = _split_corrupt_and_valid(ctx, acct_f, n_bars)
    corrupt_total = pos_corrupt + acct_corrupt

    if len(pos_v) == 0 or len(acct_v) == 0:
        nan_vec = np.full(n_bars, np.nan, dtype=np.float64)
        return nan_vec, nan_vec.copy(), nan_vec.copy()

    sym_paired = pd.merge(
        pos_v,
        acct_v,
        on=["symbol", "bucket_5m"],
        how="inner",
        suffixes=("_p", "_a"),
    )
    if len(sym_paired) == 0:
        nan_vec = np.full(n_bars, np.nan, dtype=np.float64)
        return nan_vec, nan_vec.copy(), nan_vec.copy()

    avail_p = sym_paired["available_ts_p"].to_numpy(dtype=np.int64)
    avail_a = sym_paired["available_ts_a"].to_numpy(dtype=np.int64)
    skew_sym = np.abs(avail_p - avail_a) <= MAX_PAIR_SKEW_MS
    sym_paired = sym_paired.loc[skew_sym].copy()
    if len(sym_paired) == 0:
        nan_vec = np.full(n_bars, np.nan, dtype=np.float64)
        return nan_vec, nan_vec.copy(), nan_vec.copy()

    sym_paired["sym_avail"] = np.maximum(avail_p[skew_sym], avail_a[skew_sym])
    sym_paired["s_tick"] = sym_paired["long_pct_p"] - sym_paired["long_pct_a"]
    sym_paired["p_tick"] = sym_paired["long_pct_p"]
    sym_paired["neg_a_tick"] = -sym_paired["long_pct_a"]

    cols = ["bucket_5m", "sym_avail", "s_tick", "p_tick", "neg_a_tick"]
    eth_p = sym_paired.loc[sym_paired["symbol"] == "ETHUSDT", cols]
    btc_p = sym_paired.loc[sym_paired["symbol"] == "BTCUSDT", cols]
    if len(eth_p) == 0 or len(btc_p) == 0:
        nan_vec = np.full(n_bars, np.nan, dtype=np.float64)
        return nan_vec, nan_vec.copy(), nan_vec.copy()

    pair_df = pd.merge(eth_p, btc_p, on=["bucket_5m"], how="inner", suffixes=("_e", "_b"))
    if len(pair_df) == 0:
        nan_vec = np.full(n_bars, np.nan, dtype=np.float64)
        return nan_vec, nan_vec.copy(), nan_vec.copy()

    avail_e = pair_df["sym_avail_e"].to_numpy(dtype=np.int64)
    avail_b = pair_df["sym_avail_b"].to_numpy(dtype=np.int64)
    skew_pair = np.abs(avail_e - avail_b) <= MAX_PAIR_SKEW_MS
    pair_df = pair_df.loc[skew_pair].reset_index(drop=True).copy()
    if len(pair_df) == 0:
        nan_vec = np.full(n_bars, np.nan, dtype=np.float64)
        return nan_vec, nan_vec.copy(), nan_vec.copy()

    pair_df["available_ts"] = np.maximum(avail_e[skew_pair], avail_b[skew_pair])
    pair_df["symbol"] = "BTCUSDT"
    pair_df["d_tick"] = pair_df["s_tick_e"] - pair_df["s_tick_b"]
    pair_df["p_diff_tick"] = pair_df["p_tick_e"] - pair_df["p_tick_b"]
    pair_df["neg_a_diff_tick"] = pair_df["neg_a_tick_e"] - pair_df["neg_a_tick_b"]

    cnt = on_bars(ctx, pair_df, "d_tick", "count")["BTCUSDT"].fillna(0.0).to_numpy(dtype=np.float64)
    d_mean = on_bars(ctx, pair_df, "d_tick", "mean")["BTCUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
    p_mean = on_bars(ctx, pair_df, "p_diff_tick", "mean")["BTCUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
    na_mean = on_bars(ctx, pair_df, "neg_a_diff_tick", "mean")["BTCUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)

    healthy = (
        (corrupt_total == 0.0)
        & (cnt >= MIN_MATCHED_TICKS)
        & np.isfinite(d_mean)
        & np.isfinite(p_mean)
        & np.isfinite(na_mean)
    )
    return (
        np.where(healthy, d_mean, np.nan),
        np.where(healthy, p_mean, np.nan),
        np.where(healthy, na_mean, np.nan),
    )


def _compute_g_raw_for_legs(u_eth, u_btc, r_eth, r_btc, b):
    lo_f = 0 if b < 14 else b - 14
    lo_s = 0 if b < 59 else b - 59
    r_fast = u_eth * r_eth[lo_f : b + 1] + u_btc * r_btc[lo_f : b + 1]
    r_slow = u_eth * r_eth[lo_s : b + 1] + u_btc * r_btc[lo_s : b + 1]
    mf = np.isfinite(r_fast)
    ms = np.isfinite(r_slow)
    if int(np.sum(mf)) < 10 or int(np.sum(ms)) < 30:
        return np.nan
    sig5 = float(np.std(r_fast[mf], ddof=1)) * ANNUALIZE_8H
    sig20 = float(np.std(r_slow[ms], ddof=1)) * ANNUALIZE_8H
    if not (math.isfinite(sig5) and math.isfinite(sig20)):
        return np.nan
    sig_eff = sig5 if sig5 >= sig20 else sig20
    denom = sig_eff if sig_eff >= VOL_FLOOR else VOL_FLOOR
    val = VOL_TARGET / denom
    return GROSS_CAP if val > GROSS_CAP else val


def target_weights(ctx, params):
    profile = params.get("profile", "p02") if params else "p02"
    if profile not in PROFILE_CFG:
        raise ValueError(f"Unknown profile: {profile}")
    mode, win_l, min_l = PROFILE_CFG[profile]

    n_bars = len(ctx.index)
    if n_bars == 0:
        return pd.DataFrame(index=ctx.index, columns=SYMBOLS, dtype="float64")

    bar_open_ts = ctx.index.to_numpy(dtype=np.int64)
    bar_close_ts = ctx.bar_close_ts.to_numpy(dtype=np.int64)
    close_btc = ctx.close["BTCUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
    close_eth = ctx.close["ETHUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)

    r_btc = _log_ret_valid(close_btc)
    r_eth = _log_ret_valid(close_eth)

    hat_beta = np.full(n_bars, np.nan, dtype=np.float64)
    u_eth_new = np.full(n_bars, np.nan, dtype=np.float64)
    u_btc_new = np.full(n_bars, np.nan, dtype=np.float64)
    g_raw_new = np.full(n_bars, np.nan, dtype=np.float64)

    for b in range(n_bars):
        lo = 0 if b < 179 else b - 179
        rb = r_btc[lo : b + 1]
        re = r_eth[lo : b + 1]
        m = np.isfinite(rb) & np.isfinite(re)
        cnt_m = int(np.sum(m))
        if cnt_m >= 90:
            rb_m = rb[m]
            re_m = re[m]
            rb_d = rb_m - np.mean(rb_m)
            re_d = re_m - np.mean(re_m)
            denom = cnt_m - 1
            vb = float(np.dot(rb_d, rb_d) / denom)
            if math.isfinite(vb) and vb > 1e-12:
                cov_eb = float(np.dot(re_d, rb_d) / denom)
                if math.isfinite(cov_eb):
                    bv = cov_eb / vb
                    if bv < BETA_MIN:
                        bv = BETA_MIN
                    elif bv > BETA_MAX:
                        bv = BETA_MAX
                    ue = 1.0 / (1.0 + bv)
                    ub = -bv / (1.0 + bv)
                    hat_beta[b] = bv
                    u_eth_new[b] = ue
                    u_btc_new[b] = ub
                    g_raw_new[b] = _compute_g_raw_for_legs(ue, ub, r_eth, r_btc, b)

    if mode in ("coin_skew", "coin_pos_only", "coin_neg_acct_only"):
        d_skew, d_pos, d_neg_a = _load_paired_hyblock_pair_series(ctx, "binance_perp_coin", n_bars)
        if mode == "coin_skew":
            d_raw = d_skew
        elif mode == "coin_pos_only":
            d_raw = d_pos
        else:
            d_raw = d_neg_a
    elif mode == "stable_skew":
        d_raw, _, _ = _load_paired_hyblock_pair_series(ctx, "binance_perp_stable", n_bars)
    elif mode == "native_metrics5m_skew":
        rp = ctx.metric("top_position_ls_ratio")
        ra = ctx.metric("top_account_ls_ratio")
        rp_eth = rp["ETHUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
        ra_eth = ra["ETHUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
        rp_btc = rp["BTCUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
        ra_btc = ra["BTCUSDT"].to_numpy(dtype=np.float64, na_value=np.nan)
        k_eth = _ratio_to_long_pct(rp_eth) - _ratio_to_long_pct(ra_eth)
        k_btc = _ratio_to_long_pct(rp_btc) - _ratio_to_long_pct(ra_btc)
        d_raw = k_eth - k_btc
    elif mode == "native_price_trend_14d":
        d_raw = np.full(n_bars, np.nan, dtype=np.float64)
        for b in range(42, n_bars):
            ce_now = close_eth[b]
            ce_prev = close_eth[b - 42]
            cb_now = close_btc[b]
            cb_prev = close_btc[b - 42]
            hb_now = hat_beta[b]
            if (
                math.isfinite(ce_now)
                and ce_now > 0.0
                and math.isfinite(ce_prev)
                and ce_prev > 0.0
                and math.isfinite(cb_now)
                and cb_now > 0.0
                and math.isfinite(cb_prev)
                and cb_prev > 0.0
                and math.isfinite(hb_now)
            ):
                d_raw[b] = math.log(ce_now / ce_prev) - hb_now * math.log(cb_now / cb_prev)
    elif mode == "native_funding_diff":
        f_eth = _latest_settled_funding_8h(ctx, "ETHUSDT")
        f_btc = _latest_settled_funding_8h(ctx, "BTCUSDT")
        d_raw = np.where(np.isfinite(f_eth) & np.isfinite(f_btc), f_eth - f_btc, np.nan)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    d_masked = np.where(bar_open_ts >= RAW_MASK_START_MS, d_raw, np.nan)

    m_vals = np.full(n_bars, np.nan, dtype=np.float64)
    for b in range(n_bars):
        if bar_open_ts[b] < RANK_START_MS:
            continue
        lo = 0 if b < win_l - 1 else b - win_l + 1
        win = d_masked[lo : b + 1]
        fv = win[np.isfinite(win)]
        if len(fv) >= min_l:
            m_vals[b] = float(np.mean(fv))

    u_vals = np.full(n_bars, np.nan, dtype=np.float64)
    for b in range(n_bars):
        mb = m_vals[b]
        if math.isfinite(mb):
            lo = 0 if b < 179 else b - 179
            win = m_vals[lo : b + 1]
            fv = win[np.isfinite(win)]
            n_fv = len(fv)
            if n_fv >= 90:
                n_less = float(np.sum(fv < mb))
                n_eq = float(np.sum(fv == mb))
                u_vals[b] = (n_less + 0.5 * n_eq) / n_fv

    w_btc = np.zeros(n_bars, dtype=np.float64)
    w_eth = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_g = 0.0
    locked_beta = np.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    miss_streak = 0

    def apply_open_risk_guards(b):
        nonlocal locked_g, locked_beta, locked_u_eth, locked_u_btc
        hb = hat_beta[b]
        if math.isfinite(hb) and math.isfinite(locked_beta) and locked_beta > 0.0:
            if abs(hb - locked_beta) / locked_beta >= BETA_REANCHOR_REL:
                locked_beta = float(hb)
                locked_u_eth = float(u_eth_new[b])
                locked_u_btc = float(u_btc_new[b])
                gn = g_raw_new[b]
                if math.isfinite(gn):
                    capped_gn = GROSS_CAP if gn > GROSS_CAP else float(gn)
                    if capped_gn < locked_g:
                        locked_g = capped_gn
                return
        g_held = _compute_g_raw_for_legs(locked_u_eth, locked_u_btc, r_eth, r_btc, b)
        if math.isfinite(g_held) and locked_g > 0.0 and g_held <= TRIM_TRIGGER_RATIO * locked_g:
            if g_held < locked_g:
                locked_g = float(g_held)

    for b in range(n_bars):
        if bar_close_ts[b] < ACTIVE_START_MS:
            dir_state = 0
            locked_g = 0.0
            locked_beta = np.nan
            locked_u_eth = 0.0
            locked_u_btc = 0.0
            miss_streak = 0
            continue

        cb = close_btc[b]
        ce = close_eth[b]
        if not (math.isfinite(cb) and cb > 0.0 and math.isfinite(ce) and ce > 0.0):
            dir_state = 0
            locked_g = 0.0
            locked_beta = np.nan
            locked_u_eth = 0.0
            locked_u_btc = 0.0
            miss_streak = 0
            continue

        ub = u_vals[b]
        if not math.isfinite(ub):
            if dir_state != 0:
                miss_streak += 1
                if miss_streak >= 3:
                    dir_state = 0
                    locked_g = 0.0
                    locked_beta = np.nan
                    locked_u_eth = 0.0
                    locked_u_btc = 0.0
                    miss_streak = 0
                else:
                    apply_open_risk_guards(b)
            if dir_state != 0:
                we = dir_state * locked_g * locked_u_eth
                wb = dir_state * locked_g * locked_u_btc
                gross_now = abs(we) + abs(wb)
                if gross_now > GROSS_CAP:
                    scale = GROSS_CAP / gross_now
                    we *= scale
                    wb *= scale
                    locked_g = GROSS_CAP
                w_eth[b] = we
                w_btc[b] = wb
            continue

        miss_streak = 0
        new_dir = dir_state
        if dir_state == 0:
            if ub >= 0.80:
                new_dir = 1
            elif ub <= 0.20:
                new_dir = -1
        elif dir_state == 1:
            if ub <= 0.20:
                new_dir = -1
            elif ub < 0.50:
                new_dir = 0
        elif dir_state == -1:
            if ub >= 0.80:
                new_dir = 1
            elif ub > 0.50:
                new_dir = 0

        if new_dir == 0:
            dir_state = 0
            locked_g = 0.0
            locked_beta = np.nan
            locked_u_eth = 0.0
            locked_u_btc = 0.0
        elif new_dir != dir_state:
            hb = hat_beta[b]
            gn = g_raw_new[b]
            if math.isfinite(hb) and math.isfinite(gn):
                dir_state = new_dir
                locked_beta = float(hb)
                locked_u_eth = float(u_eth_new[b])
                locked_u_btc = float(u_btc_new[b])
                locked_g = GROSS_CAP if gn > GROSS_CAP else float(gn)
            else:
                dir_state = 0
                locked_g = 0.0
                locked_beta = np.nan
                locked_u_eth = 0.0
                locked_u_btc = 0.0
        else:
            apply_open_risk_guards(b)

        if dir_state != 0:
            we = dir_state * locked_g * locked_u_eth
            wb = dir_state * locked_g * locked_u_btc
            gross_now = abs(we) + abs(wb)
            if gross_now > GROSS_CAP:
                scale = GROSS_CAP / gross_now
                we *= scale
                wb *= scale
                locked_g = GROSS_CAP
            w_eth[b] = we
            w_btc[b] = wb

    return pd.DataFrame({"BTCUSDT": w_btc, "ETHUSDT": w_eth}, index=ctx.index, dtype="float64")
