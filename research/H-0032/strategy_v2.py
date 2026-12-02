import math
import numpy as np
import pandas as pd
from lab.harness.api import on_bars

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_buy_volume@binance_spot",
    "hb_sell_volume@binance_spot",
    "hb_funding_rate@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "hb_funding_rate@okx_perp_coin",
    "funding",
]

BAR_MS = 3600000
CYCLE_MS = 28800000
RAW_START_MS = 1703034000000
M_START_MS = 1703898000000
TRADE_START_MS = 1709254800000

RANK_WIN = 180
MIN_RANK_OBS = 90
SCALE_WIN = 540
FLOOR_I = 0.01
FLOOR_F = 0.002
FLOOR_PX = 0.0005
FLAT_EPS_I = 1e-6
FLAT_EPS_F = 1e-4
FLAT_EPS_PX = 1e-8
TIE_EPS = 1e-12
MIN_DISP_PHI = 0.05
VOL_TARGET = 0.08
VOL_FLOOR = 0.125
GROSS_CAP = 0.65
HOURS_PER_YEAR = 8760.0

BUCKETS_ALL = (
    "bucket_1",
    "bucket_2",
    "bucket_3",
    "bucket_4",
    "bucket_5",
    "bucket_6",
    "bucket_7",
)
FUND_VENUES_4 = (
    "binance_perp_stable",
    "binance_perp_coin",
    "bybit_perp_coin",
    "okx_perp_coin",
)
FUND_VENUES_USDTM = ("binance_perp_stable",)

PROFILE_MAP = {
    "p01": ("spot_4v_div", 15),
    "p02": ("spot_4v_div", 21),
    "p03": ("spot_4v_div", 30),
    "p04": ("spot_only", 15),
    "p05": ("spot_only", 21),
    "p06": ("spot_only", 30),
    "p07": ("fund4v_only", 15),
    "p08": ("fund4v_only", 21),
    "p09": ("fund4v_only", 30),
    "p10": ("native_div", 21),
    "p11": ("native_fund_only", 21),
    "p12": ("price_mom", 21),
    "p13": ("price_rev", 21),
    "p14": ("spot_usdtm_div", 21),
    "p15": ("comove", 21),
    "p16": ("reverse_div", 21),
}

JOINT_MODES = (
    "spot_4v_div",
    "native_div",
    "spot_usdtm_div",
    "comove",
    "reverse_div",
)


def safe_on_bars(ctx, rows, column, how, fill_zero):
    n_bars = len(ctx.index)
    if rows is None or len(rows) == 0:
        fill_val = 0.0 if fill_zero else np.nan
        return (
            np.full(n_bars, fill_val, dtype=np.float64),
            np.full(n_bars, fill_val, dtype=np.float64),
        )
    wide = on_bars(ctx, rows, column, how)
    if "ETHUSDT" in wide.columns:
        eth_arr = wide["ETHUSDT"].to_numpy(dtype=np.float64, copy=True)
    else:
        eth_arr = np.full(n_bars, np.nan, dtype=np.float64)
    if "BTCUSDT" in wide.columns:
        btc_arr = wide["BTCUSDT"].to_numpy(dtype=np.float64, copy=True)
    else:
        btc_arr = np.full(n_bars, np.nan, dtype=np.float64)
    if fill_zero:
        eth_arr = np.nan_to_num(eth_arr, nan=0.0, posinf=np.inf, neginf=-np.inf)
        btc_arr = np.nan_to_num(btc_arr, nan=0.0, posinf=np.inf, neginf=-np.inf)
    return eth_arr, btc_arr


def to_float_and_notnull(series):
    not_null = series.notna().to_numpy()
    if pd.api.types.is_numeric_dtype(series):
        vals = series.to_numpy(dtype=np.float64, na_value=np.nan)
    else:
        vals = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64)
    return vals, not_null


def extract_spot_side(ctx, dataset_name, value_col):
    n_bars = len(ctx.index)
    zeros_e = np.zeros(n_bars, dtype=np.float64)
    zeros_b = np.zeros(n_bars, dtype=np.float64)
    rows = ctx.hyblock(dataset_name)
    if rows is None or len(rows) == 0:
        return zeros_e, zeros_b, zeros_e.copy(), zeros_b.copy(), None
    mask = (
        rows["symbol"].isin(SYMBOLS)
        & (rows["exchange"] == "binance_spot")
        & rows["variant"].isin(BUCKETS_ALL)
    )
    sub = rows.loc[mask]
    if len(sub) == 0:
        return zeros_e, zeros_b, zeros_e.copy(), zeros_b.copy(), None
    vals, not_null = to_float_and_notnull(sub[value_col])
    avail_ok = sub["available_ts"].notna().to_numpy()
    corrupt_mask = not_null & ((~np.isfinite(vals)) | (vals < 0.0)) & avail_ok
    if corrupt_mask.any():
        corrupt_df = pd.DataFrame(
            {
                "symbol": sub["symbol"].to_numpy()[corrupt_mask],
                "available_ts": sub["available_ts"].to_numpy()[corrupt_mask],
                "flag_col": np.ones(int(np.sum(corrupt_mask)), dtype=np.float64),
            }
        )
        corr_e, corr_b = safe_on_bars(ctx, corrupt_df, "flag_col", "sum", True)
    else:
        corr_e = zeros_e.copy()
        corr_b = zeros_b.copy()
    valid_mask = not_null & np.isfinite(vals) & (vals >= 0.0) & avail_ok
    if not valid_mask.any():
        return zeros_e, zeros_b, corr_e, corr_b, None
    clean = pd.DataFrame(
        {
            "symbol": sub["symbol"].to_numpy()[valid_mask],
            "exchange": sub["exchange"].to_numpy()[valid_mask],
            "variant": sub["variant"].to_numpy()[valid_mask],
            "available_ts": sub["available_ts"].to_numpy()[valid_mask],
            "ts": sub["ts"].to_numpy()[valid_mask],
            "val": vals[valid_mask],
        }
    )
    clean = clean.sort_values(["available_ts", "ts"], kind="mergesort")
    clean = clean.drop_duplicates(
        ["symbol", "exchange", "variant", "available_ts"], keep="last"
    )
    vol_e, vol_b = safe_on_bars(ctx, clean, "val", "sum", True)
    pos_mask = clean["val"].to_numpy(dtype=np.float64) > 0.0
    if pos_mask.any():
        pos_df = pd.DataFrame(
            {
                "symbol": clean["symbol"].to_numpy()[pos_mask],
                "available_ts": clean["available_ts"].to_numpy()[pos_mask],
                "ts": clean["ts"].to_numpy()[pos_mask],
            }
        )
        pos_df = pos_df.sort_values(["available_ts", "ts"], kind="mergesort")
        pos_df = pos_df.drop_duplicates(["symbol", "available_ts"], keep="last")
    else:
        pos_df = None
    return vol_e, vol_b, corr_e, corr_b, pos_df


def extract_spot_delta_i(ctx, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts):
    buy_e, buy_b, corr_buy_e, corr_buy_b, pos_buy = extract_spot_side(
        ctx, "hb_buy_volume", "buy_volume"
    )
    sell_e, sell_b, corr_sell_e, corr_sell_b, pos_sell = extract_spot_side(
        ctx, "hb_sell_volume", "sell_volume"
    )
    corr_e = corr_buy_e + corr_sell_e
    corr_b = corr_buy_b + corr_sell_b
    n_bars = len(ctx.index)
    if pos_buy is not None and pos_sell is not None:
        pos_all = pd.concat([pos_buy, pos_sell], ignore_index=True)
    elif pos_buy is not None:
        pos_all = pos_buy
    elif pos_sell is not None:
        pos_all = pos_sell
    else:
        pos_all = None
    if pos_all is not None and len(pos_all) > 0:
        pos_all = pos_all.sort_values(["available_ts", "ts"], kind="mergesort")
        pos_all = pos_all.drop_duplicates(["symbol", "available_ts"], keep="last")
        pos_agg = pd.DataFrame(
            {
                "symbol": pos_all["symbol"].to_numpy(),
                "available_ts": pos_all["available_ts"].to_numpy(),
                "min_flag": np.ones(len(pos_all), dtype=np.float64),
            }
        )
        act_e, act_b = safe_on_bars(ctx, pos_agg, "min_flag", "sum", True)
    else:
        act_e = np.zeros(n_bars, dtype=np.float64)
        act_b = np.zeros(n_bars, dtype=np.float64)
    delta_i = np.full(n_cyc, np.nan, dtype=np.float64)
    n_dec = len(dec_bars)
    for i in range(n_dec):
        t = int(dec_bars[i])
        c = int(bar_to_cyc[t])
        t_close = int(bar_close_ts[t])
        if t_close < RAW_START_MS:
            continue
        win_lo = t_close - CYCLE_MS
        j_start = t - 7 if t >= 7 else 0
        be = 0.0
        se = 0.0
        ce = 0.0
        ae = 0.0
        bb = 0.0
        sb = 0.0
        cb = 0.0
        ab = 0.0
        for j in range(j_start, t + 1):
            jc = int(bar_close_ts[j])
            if jc > win_lo and jc <= t_close:
                be += buy_e[j]
                se += sell_e[j]
                ce += corr_e[j]
                ae += act_e[j]
                bb += buy_b[j]
                sb += sell_b[j]
                cb += corr_b[j]
                ab += act_b[j]
        tot_e = be + se
        tot_b = bb + sb
        if (
            ce == 0.0
            and cb == 0.0
            and ae >= 240.0
            and ab >= 240.0
            and math.isfinite(tot_e)
            and math.isfinite(tot_b)
            and tot_e > 0.0
            and tot_b > 0.0
        ):
            i_e = (be - se) / tot_e
            i_b = (bb - sb) / tot_b
            if math.isfinite(i_e) and math.isfinite(i_b):
                delta_i[c] = i_e - i_b
    delta_i[cyc_close_ts < RAW_START_MS] = np.nan
    return delta_i


def extract_hb_funding_delta_f(ctx, venues, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts):
    n_bars = len(ctx.index)
    delta_f = np.full(n_cyc, np.nan, dtype=np.float64)
    rows = ctx.hyblock("hb_funding_rate")
    if rows is None or len(rows) == 0:
        return delta_f
    n_venues = len(venues)
    n_dec = len(dec_bars)
    eth_mat = np.full((n_venues, n_dec), np.nan, dtype=np.float64)
    btc_mat = np.full((n_venues, n_dec), np.nan, dtype=np.float64)
    base_mask = rows["symbol"].isin(SYMBOLS) & (rows["variant"] == "native")
    base_rows = rows.loc[base_mask]
    if len(base_rows) == 0:
        return delta_f
    for v_idx in range(n_venues):
        exch = venues[v_idx]
        sub = base_rows.loc[base_rows["exchange"] == exch]
        if len(sub) == 0:
            return delta_f
        vals, not_null = to_float_and_notnull(sub["funding_rate"])
        avail_ok = sub["available_ts"].notna().to_numpy()
        corrupt_mask = not_null & ((~np.isfinite(vals)) | (np.abs(vals) > 5.0)) & avail_ok
        if corrupt_mask.any():
            corrupt_df = pd.DataFrame(
                {
                    "symbol": sub["symbol"].to_numpy()[corrupt_mask],
                    "available_ts": sub["available_ts"].to_numpy()[corrupt_mask],
                    "flag_col": np.ones(int(np.sum(corrupt_mask)), dtype=np.float64),
                }
            )
            corr_e, corr_b = safe_on_bars(ctx, corrupt_df, "flag_col", "sum", True)
        else:
            corr_e = np.zeros(n_bars, dtype=np.float64)
            corr_b = np.zeros(n_bars, dtype=np.float64)
        valid_mask = not_null & np.isfinite(vals) & (np.abs(vals) <= 5.0) & avail_ok
        if not valid_mask.any():
            return delta_f
        clean = pd.DataFrame(
            {
                "symbol": sub["symbol"].to_numpy()[valid_mask],
                "exchange": sub["exchange"].to_numpy()[valid_mask],
                "available_ts": sub["available_ts"].to_numpy()[valid_mask],
                "ts": sub["ts"].to_numpy()[valid_mask],
                "funding_rate": vals[valid_mask],
                "cnt_flag": np.ones(int(np.sum(valid_mask)), dtype=np.float64),
            }
        )
        clean = clean.sort_values(["available_ts", "ts"], kind="mergesort")
        clean = clean.drop_duplicates(
            ["symbol", "exchange", "available_ts"], keep="last"
        )
        last_e, last_b = safe_on_bars(ctx, clean, "funding_rate", "last", False)
        cnt_e, cnt_b = safe_on_bars(ctx, clean, "cnt_flag", "sum", True)
        for i in range(n_dec):
            t = int(dec_bars[i])
            if corr_e[t] == 0.0 and cnt_e[t] >= 1.0 and math.isfinite(last_e[t]):
                eth_mat[v_idx, i] = last_e[t]
            if corr_b[t] == 0.0 and cnt_b[t] >= 1.0 and math.isfinite(last_b[t]):
                btc_mat[v_idx, i] = last_b[t]
    for i in range(n_dec):
        t = int(dec_bars[i])
        c = int(bar_to_cyc[t])
        if cyc_close_ts[c] < RAW_START_MS:
            continue
        e_vals = eth_mat[:, i]
        b_vals = btc_mat[:, i]
        if np.all(np.isfinite(e_vals)) and np.all(np.isfinite(b_vals)):
            delta_f[c] = float(np.median(e_vals)) - float(np.median(b_vals))
    delta_f[cyc_close_ts < RAW_START_MS] = np.nan
    return delta_f


def extract_native_flow_delta_i(
    ctx, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
):
    qv_e = ctx.quote_volume["ETHUSDT"].to_numpy(dtype=np.float64)
    tb_e = ctx.taker_buy_quote_volume["ETHUSDT"].to_numpy(dtype=np.float64)
    qv_b = ctx.quote_volume["BTCUSDT"].to_numpy(dtype=np.float64)
    tb_b = ctx.taker_buy_quote_volume["BTCUSDT"].to_numpy(dtype=np.float64)
    delta_i = np.full(n_cyc, np.nan, dtype=np.float64)
    n_dec = len(dec_bars)
    for i in range(n_dec):
        t = int(dec_bars[i])
        c = int(bar_to_cyc[t])
        t_close = int(bar_close_ts[t])
        if t_close < RAW_START_MS:
            continue
        win_lo = t_close - CYCLE_MS
        j_start = t - 7 if t >= 7 else 0
        corr_e = 0
        val_e = 0
        sq_e = 0.0
        st_e = 0.0
        corr_b = 0
        val_b = 0
        sq_b = 0.0
        st_b = 0.0
        for j in range(j_start, t + 1):
            jc = int(bar_close_ts[j])
            if jc > win_lo and jc <= t_close:
                q = qv_e[j]
                tb = tb_e[j]
                if (
                    (not math.isfinite(q))
                    or (not math.isfinite(tb))
                    or q < 0.0
                    or tb < 0.0
                    or tb > q * (1.0 + 1e-9)
                ):
                    corr_e += 1
                elif q > 0.0:
                    val_e += 1
                    sq_e += q
                    st_e += tb if tb <= q else q
                q = qv_b[j]
                tb = tb_b[j]
                if (
                    (not math.isfinite(q))
                    or (not math.isfinite(tb))
                    or q < 0.0
                    or tb < 0.0
                    or tb > q * (1.0 + 1e-9)
                ):
                    corr_b += 1
                elif q > 0.0:
                    val_b += 1
                    sq_b += q
                    st_b += tb if tb <= q else q
        if (
            corr_e == 0
            and corr_b == 0
            and val_e >= 4
            and val_b >= 4
            and sq_e > 0.0
            and sq_b > 0.0
        ):
            i_e = (2.0 * st_e - sq_e) / sq_e
            i_b = (2.0 * st_b - sq_b) / sq_b
            if math.isfinite(i_e) and math.isfinite(i_b):
                delta_i[c] = i_e - i_b
    delta_i[cyc_close_ts < RAW_START_MS] = np.nan
    return delta_i


def eval_native_funding_window(fr_arr, iv_arr, bar_open_ts, j_start, t, win_lo, t_close):
    corrupt = False
    vals_sum = 0.0
    vals_cnt = 0
    for j in range(j_start, t + 1):
        jo = int(bar_open_ts[j])
        if jo <= win_lo or jo >= t_close:
            continue
        fr = fr_arr[j]
        iv = iv_arr[j]
        fr_isnan = math.isnan(fr)
        iv_isnan = math.isnan(iv)
        if fr_isnan and iv_isnan:
            continue
        if (not math.isfinite(iv)) or iv <= 0.0:
            if (jo % CYCLE_MS) == 0 or j == 0:
                corrupt = True
            else:
                prev_fr = fr_arr[j - 1]
                prev_iv = iv_arr[j - 1]
                same_fr = (fr_isnan and math.isnan(prev_fr)) or (fr == prev_fr)
                same_iv = (iv_isnan and math.isnan(prev_iv)) or (iv == prev_iv)
                if (not same_fr) or (not same_iv):
                    corrupt = True
            continue
        iv_ms = int(round(iv * float(BAR_MS)))
        if iv_ms <= 0:
            corrupt = True
            continue
        if (jo % iv_ms) != 0:
            continue
        if fr_isnan:
            continue
        if not math.isfinite(fr):
            corrupt = True
            continue
        rate_8h_pct = fr * 100.0 * (8.0 / iv)
        if (not math.isfinite(rate_8h_pct)) or abs(rate_8h_pct) > 5.0:
            corrupt = True
            continue
        vals_sum += rate_8h_pct
        vals_cnt += 1
    if corrupt or vals_cnt < 1:
        return math.nan
    return vals_sum / float(vals_cnt)


def extract_native_funding_delta_f(
    ctx, bar_open_ts, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
):
    fr_e = ctx.funding_rate["ETHUSDT"].to_numpy(dtype=np.float64)
    iv_e = ctx.funding_interval_hours["ETHUSDT"].to_numpy(dtype=np.float64)
    fr_b = ctx.funding_rate["BTCUSDT"].to_numpy(dtype=np.float64)
    iv_b = ctx.funding_interval_hours["BTCUSDT"].to_numpy(dtype=np.float64)
    delta_f = np.full(n_cyc, np.nan, dtype=np.float64)
    n_dec = len(dec_bars)
    for i in range(n_dec):
        t = int(dec_bars[i])
        c = int(bar_to_cyc[t])
        t_close = int(bar_close_ts[t])
        if t_close < RAW_START_MS:
            continue
        win_lo = t_close - CYCLE_MS
        j_start = t - 7 if t >= 7 else 0
        fe = eval_native_funding_window(fr_e, iv_e, bar_open_ts, j_start, t, win_lo, t_close)
        fb = eval_native_funding_window(fr_b, iv_b, bar_open_ts, j_start, t, win_lo, t_close)
        if math.isfinite(fe) and math.isfinite(fb):
            delta_f[c] = fe - fb
    delta_f[cyc_close_ts < RAW_START_MS] = np.nan
    return delta_f


def extract_price_spread_d_px(
    c_eth_bar,
    c_btc_bar,
    hat_beta_bar,
    bar_close_ts,
    dec_bars,
    cyc_of_dec,
    cyc_to_bar,
    n_cyc,
    cyc_close_ts,
):
    cyc_c_eth = np.full(n_cyc, np.nan, dtype=np.float64)
    cyc_c_btc = np.full(n_cyc, np.nan, dtype=np.float64)
    cyc_beta = np.full(n_cyc, np.nan, dtype=np.float64)
    cyc_c_eth[cyc_of_dec] = c_eth_bar[dec_bars]
    cyc_c_btc[cyc_of_dec] = c_btc_bar[dec_bars]
    cyc_beta[cyc_of_dec] = hat_beta_bar[dec_bars]
    d_px = np.full(n_cyc, np.nan, dtype=np.float64)
    for c in range(1, n_cyc):
        if cyc_close_ts[c] < RAW_START_MS:
            continue
        b_now = int(cyc_to_bar[c])
        b_prev = int(cyc_to_bar[c - 1])
        if b_now < 0 or b_prev < 0:
            continue
        if (int(bar_close_ts[b_now]) - int(bar_close_ts[b_prev])) != CYCLE_MS:
            continue
        ce_now = cyc_c_eth[c]
        ce_prev = cyc_c_eth[c - 1]
        cb_now = cyc_c_btc[c]
        cb_prev = cyc_c_btc[c - 1]
        hb_prev = cyc_beta[c - 1]
        if (
            math.isfinite(ce_now)
            and ce_now > 0.0
            and math.isfinite(ce_prev)
            and ce_prev > 0.0
            and math.isfinite(cb_now)
            and cb_now > 0.0
            and math.isfinite(cb_prev)
            and cb_prev > 0.0
            and math.isfinite(hb_prev)
        ):
            val = math.log(ce_now / ce_prev) - hb_prev * math.log(cb_now / cb_prev)
            if math.isfinite(val):
                d_px[c] = val
    d_px[cyc_close_ts < RAW_START_MS] = np.nan
    return d_px


def smooth_leg(raw_x, cyc_close_ts, win_l, flat_eps):
    n_cyc = len(raw_x)
    m_x = np.full(n_cyc, np.nan, dtype=np.float64)
    flat_x = np.zeros(n_cyc, dtype=bool)
    min_v = int(math.ceil(0.50 * float(win_l)))
    for c in range(n_cyc):
        if cyc_close_ts[c] < M_START_MS or (not math.isfinite(raw_x[c])):
            continue
        s = c - win_l + 1 if (c - win_l + 1) > 0 else 0
        win = raw_x[s : c + 1]
        fin = win[np.isfinite(win)]
        if len(fin) >= min_v:
            m_x[c] = float(np.mean(fin))
            flat_x[c] = bool((float(np.max(fin)) - float(np.min(fin))) <= flat_eps)
    return m_x, flat_x


def compute_rank_and_disp(mode, m_i, m_f, m_px, n_cyc):
    u_low = np.full(n_cyc, np.nan, dtype=np.float64)
    u_high = np.full(n_cyc, np.nan, dtype=np.float64)
    u_mid = np.full(n_cyc, np.nan, dtype=np.float64)
    u_valid = np.zeros(n_cyc, dtype=bool)
    disp_ok = np.zeros(n_cyc, dtype=bool)
    is_joint = mode in JOINT_MODES
    m_single = None
    floor_single = 0.0
    sign_single = 1.0
    if not is_joint:
        if mode == "spot_only":
            m_single = m_i
            floor_single = FLOOR_I
            sign_single = 1.0
        elif mode == "fund4v_only" or mode == "native_fund_only":
            m_single = m_f
            floor_single = FLOOR_F
            sign_single = -1.0
        elif mode == "price_mom":
            m_single = m_px
            floor_single = FLOOR_PX
            sign_single = 1.0
        else:
            m_single = m_px
            floor_single = FLOOR_PX
            sign_single = -1.0
    for c in range(n_cyc):
        s60 = c - RANK_WIN + 1 if (c - RANK_WIN + 1) > 0 else 0
        s180 = c - SCALE_WIN + 1 if (c - SCALE_WIN + 1) > 0 else 0
        if is_joint:
            if (not math.isfinite(m_i[c])) or (not math.isfinite(m_f[c])):
                continue
            mi_w180 = m_i[s180 : c + 1]
            mf_w180 = m_f[s180 : c + 1]
            ok_180 = np.isfinite(mi_w180) & np.isfinite(mf_w180)
            ok_60 = np.isfinite(m_i[s60 : c + 1]) & np.isfinite(m_f[s60 : c + 1])
            n60 = int(np.sum(ok_60))
            if n60 < MIN_RANK_OBS:
                continue
            mi_180 = mi_w180[ok_180]
            mf_180 = mf_w180[ok_180]
            med_i = float(np.median(mi_180))
            sd_i_raw = float(np.std(mi_180, ddof=1))
            s_i = sd_i_raw if (math.isfinite(sd_i_raw) and sd_i_raw > FLOOR_I) else FLOOR_I
            med_f = float(np.median(mf_180))
            sd_f_raw = float(np.std(mf_180, ddof=1))
            s_f = sd_f_raw if (math.isfinite(sd_f_raw) and sd_f_raw > FLOOR_F) else FLOOR_F
            phi_i = np.tanh((mi_180 - med_i) / (2.0 * s_i))
            phi_f = np.tanh((mf_180 - med_f) / (2.0 * s_f))
            if mode == "comove":
                d_180 = phi_i + phi_f
            elif mode == "reverse_div":
                d_180 = -phi_i + phi_f
            else:
                d_180 = phi_i - phi_f
        else:
            if not math.isfinite(m_single[c]):
                continue
            mx_w180 = m_single[s180 : c + 1]
            ok_180 = np.isfinite(mx_w180)
            ok_60 = np.isfinite(m_single[s60 : c + 1])
            n60 = int(np.sum(ok_60))
            if n60 < MIN_RANK_OBS:
                continue
            mx_180 = mx_w180[ok_180]
            med_x = float(np.median(mx_180))
            sd_x_raw = float(np.std(mx_180, ddof=1))
            s_x = (
                sd_x_raw
                if (math.isfinite(sd_x_raw) and sd_x_raw > floor_single)
                else floor_single
            )
            phi_x = np.tanh((mx_180 - med_x) / (2.0 * s_x))
            d_180 = sign_single * phi_x
        n180 = len(d_180)
        d_60 = d_180[n180 - n60 : n180]
        d_now = float(d_60[n60 - 1])
        n_less = int(np.sum(d_60 < (d_now - TIE_EPS)))
        n_greater = int(np.sum(d_60 > (d_now + TIE_EPS)))
        n_eq = n60 - n_less - n_greater
        n60_f = float(n60)
        u_low[c] = float(n_less) / n60_f
        u_high[c] = float(n_greater) / n60_f
        u_mid[c] = (float(n_less) + 0.5 * float(n_eq)) / n60_f
        u_valid[c] = True
        med60 = float(np.median(d_60))
        sd60 = float(np.std(d_60, ddof=1))
        sd180 = float(np.std(d_180, ddof=1))
        if math.isfinite(sd60) and math.isfinite(sd180):
            s_alt = 0.35 * sd180
            denom = sd60 if sd60 >= s_alt else s_alt
            if math.isfinite(denom) and denom > TIE_EPS:
                thr = 0.25 * denom
                if MIN_DISP_PHI > thr:
                    thr = MIN_DISP_PHI
                disp_ok[c] = abs(d_now - med60) >= thr
    return u_low, u_high, u_mid, u_valid, disp_ok


def eval_sigma_eff(t, u_e, u_b, ve1_bar, vb1_bar, ce1_bar, ve2_bar, vb2_bar, ce2_bar):
    ve1 = ve1_bar[t]
    vb1 = vb1_bar[t]
    ce1 = ce1_bar[t]
    ve2 = ve2_bar[t]
    vb2 = vb2_bar[t]
    ce2 = ce2_bar[t]
    if not (
        math.isfinite(ve1)
        and math.isfinite(vb1)
        and math.isfinite(ce1)
        and math.isfinite(ve2)
        and math.isfinite(vb2)
        and math.isfinite(ce2)
    ):
        return math.nan
    var_5d = u_e * u_e * ve1 + u_b * u_b * vb1 + 2.0 * u_e * u_b * ce1
    var_20d = u_e * u_e * ve2 + u_b * u_b * vb2 + 2.0 * u_e * u_b * ce2
    sig_5d = math.sqrt(HOURS_PER_YEAR * (var_5d if var_5d > 0.0 else 0.0))
    sig_20d = math.sqrt(HOURS_PER_YEAR * (var_20d if var_20d > 0.0 else 0.0))
    return sig_5d if sig_5d >= sig_20d else sig_20d


def target_weights(ctx, params):
    out = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols), dtype="float64")
    profile = "p02" if params is None else str(params.get("profile", "p02"))
    if profile not in PROFILE_MAP:
        raise ValueError("Unknown profile: " + profile)
    mode, win_l = PROFILE_MAP[profile]
    n_bars = len(ctx.index)
    if n_bars == 0 or ("ETHUSDT" not in ctx.symbols) or ("BTCUSDT" not in ctx.symbols):
        return out
    bar_open_ts = ctx.index.to_numpy(dtype=np.int64)
    bar_close_ts = ctx.bar_close_ts.to_numpy(dtype=np.int64)
    c_eth_bar = ctx.close["ETHUSDT"].to_numpy(dtype=np.float64)
    c_btc_bar = ctx.close["BTCUSDT"].to_numpy(dtype=np.float64)

    open_ts_min = int(bar_open_ts[0])
    open_ts_max = int(bar_open_ts[n_bars - 1])
    h_idx = (bar_open_ts - open_ts_min) // BAR_MS
    n_hours = int((open_ts_max - open_ts_min) // BAR_MS) + 1
    c_eth_h = np.full(n_hours, np.nan, dtype=np.float64)
    c_btc_h = np.full(n_hours, np.nan, dtype=np.float64)
    ts_h = np.full(n_hours, -1, dtype=np.int64)
    c_eth_h[h_idx] = c_eth_bar
    c_btc_h[h_idx] = c_btc_bar
    ts_h[h_idx] = bar_open_ts

    r_eth_h = np.full(n_hours, np.nan, dtype=np.float64)
    r_btc_h = np.full(n_hours, np.nan, dtype=np.float64)
    if n_hours >= 2:
        prev_e = c_eth_h[0 : n_hours - 1]
        curr_e = c_eth_h[1:n_hours]
        prev_b = c_btc_h[0 : n_hours - 1]
        curr_b = c_btc_h[1:n_hours]
        gap_ok = (
            (ts_h[0 : n_hours - 1] >= 0)
            & (ts_h[1:n_hours] >= 0)
            & ((ts_h[1:n_hours] - ts_h[0 : n_hours - 1]) == BAR_MS)
        )
        ok_e = (
            gap_ok
            & np.isfinite(prev_e)
            & np.isfinite(curr_e)
            & (prev_e > 0.0)
            & (curr_e > 0.0)
        )
        ok_b = (
            gap_ok
            & np.isfinite(prev_b)
            & np.isfinite(curr_b)
            & (prev_b > 0.0)
            & (curr_b > 0.0)
        )
        joint_r = ok_e & ok_b
        r_eth_sub = np.full(n_hours - 1, np.nan, dtype=np.float64)
        r_btc_sub = np.full(n_hours - 1, np.nan, dtype=np.float64)
        r_eth_sub[joint_r] = np.log(curr_e[joint_r] / prev_e[joint_r])
        r_btc_sub[joint_r] = np.log(curr_b[joint_r] / prev_b[joint_r])
        both_fin = np.isfinite(r_eth_sub) & np.isfinite(r_btc_sub)
        r_eth_sub = np.where(both_fin, r_eth_sub, np.nan)
        r_btc_sub = np.where(both_fin, r_btc_sub, np.nan)
        r_eth_h[1:n_hours] = r_eth_sub
        r_btc_h[1:n_hours] = r_btc_sub

    s_e = pd.Series(r_eth_h)
    s_b = pd.Series(r_btc_h)
    v_e_120_h = s_e.rolling(120, min_periods=60).var(ddof=1).to_numpy(dtype=np.float64)
    v_b_120_h = s_b.rolling(120, min_periods=60).var(ddof=1).to_numpy(dtype=np.float64)
    c_eb_120_h = s_e.rolling(120, min_periods=60).cov(s_b, ddof=1).to_numpy(dtype=np.float64)
    v_e_480_h = s_e.rolling(480, min_periods=240).var(ddof=1).to_numpy(dtype=np.float64)
    v_b_480_h = s_b.rolling(480, min_periods=240).var(ddof=1).to_numpy(dtype=np.float64)
    c_eb_480_h = s_e.rolling(480, min_periods=240).cov(s_b, ddof=1).to_numpy(dtype=np.float64)
    v_b_1440_h = s_b.rolling(1440, min_periods=720).var(ddof=1).to_numpy(dtype=np.float64)
    c_eb_1440_h = s_e.rolling(1440, min_periods=720).cov(s_b, ddof=1).to_numpy(dtype=np.float64)

    hat_beta_h = np.full(n_hours, np.nan, dtype=np.float64)
    beta_ok = np.isfinite(c_eb_1440_h) & np.isfinite(v_b_1440_h) & (v_b_1440_h > 1e-12)
    hat_beta_h[beta_ok] = np.clip(c_eb_1440_h[beta_ok] / v_b_1440_h[beta_ok], 0.50, 2.00)

    v_e_120_bar = v_e_120_h[h_idx]
    v_b_120_bar = v_b_120_h[h_idx]
    c_eb_120_bar = c_eb_120_h[h_idx]
    v_e_480_bar = v_e_480_h[h_idx]
    v_b_480_bar = v_b_480_h[h_idx]
    c_eb_480_bar = c_eb_480_h[h_idx]
    hat_beta_bar = hat_beta_h[h_idx]

    dec_bars = np.flatnonzero((bar_close_ts % CYCLE_MS) == BAR_MS)
    if len(dec_bars) == 0:
        return out
    cid_dec = (bar_close_ts[dec_bars] - BAR_MS) // CYCLE_MS
    cid_min = int(cid_dec[0])
    cid_max = int(cid_dec[len(cid_dec) - 1])
    n_cyc = cid_max - cid_min + 1
    cyc_of_dec = cid_dec - cid_min
    bar_to_cyc = np.full(n_bars, -1, dtype=np.int64)
    bar_to_cyc[dec_bars] = cyc_of_dec
    cyc_to_bar = np.full(n_cyc, -1, dtype=np.int64)
    cyc_to_bar[cyc_of_dec] = dec_bars
    cyc_close_ts = (cid_min + np.arange(n_cyc, dtype=np.int64)) * CYCLE_MS + BAR_MS

    raw_i = None
    raw_f = None
    raw_px = None
    if mode in ("spot_4v_div", "comove", "reverse_div"):
        raw_i = extract_spot_delta_i(
            ctx, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
        raw_f = extract_hb_funding_delta_f(
            ctx, FUND_VENUES_4, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
    elif mode == "spot_only":
        raw_i = extract_spot_delta_i(
            ctx, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
    elif mode == "fund4v_only":
        raw_f = extract_hb_funding_delta_f(
            ctx, FUND_VENUES_4, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
    elif mode == "spot_usdtm_div":
        raw_i = extract_spot_delta_i(
            ctx, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
        raw_f = extract_hb_funding_delta_f(
            ctx, FUND_VENUES_USDTM, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
    elif mode == "native_div":
        raw_i = extract_native_flow_delta_i(
            ctx, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
        raw_f = extract_native_funding_delta_f(
            ctx, bar_open_ts, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
    elif mode == "native_fund_only":
        raw_f = extract_native_funding_delta_f(
            ctx, bar_open_ts, bar_close_ts, dec_bars, bar_to_cyc, n_cyc, cyc_close_ts
        )
    elif mode in ("price_mom", "price_rev"):
        raw_px = extract_price_spread_d_px(
            c_eth_bar,
            c_btc_bar,
            hat_beta_bar,
            bar_close_ts,
            dec_bars,
            cyc_of_dec,
            cyc_to_bar,
            n_cyc,
            cyc_close_ts,
        )

    m_i = None
    m_f = None
    m_px = None
    if mode in JOINT_MODES:
        joint_ok = np.isfinite(raw_i) & np.isfinite(raw_f)
        raw_i = np.where(joint_ok, raw_i, np.nan)
        raw_f = np.where(joint_ok, raw_f, np.nan)
        m_i, flat_i = smooth_leg(raw_i, cyc_close_ts, win_l, FLAT_EPS_I)
        m_f, flat_f = smooth_leg(raw_f, cyc_close_ts, win_l, FLAT_EPS_F)
        flat_db = flat_i & flat_f & np.isfinite(m_i) & np.isfinite(m_f)
    elif mode == "spot_only":
        m_i, flat_i = smooth_leg(raw_i, cyc_close_ts, win_l, FLAT_EPS_I)
        flat_db = flat_i & np.isfinite(m_i)
    elif mode in ("fund4v_only", "native_fund_only"):
        m_f, flat_f = smooth_leg(raw_f, cyc_close_ts, win_l, FLAT_EPS_F)
        flat_db = flat_f & np.isfinite(m_f)
    else:
        m_px, flat_px = smooth_leg(raw_px, cyc_close_ts, win_l, FLAT_EPS_PX)
        flat_db = flat_px & np.isfinite(m_px)

    u_low, u_high, u_mid, u_valid, disp_ok = compute_rank_and_disp(
        mode, m_i, m_f, m_px, n_cyc
    )

    w_eth = np.zeros(n_bars, dtype=np.float64)
    w_btc = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_g = 0.0
    locked_sigma = 0.0
    locked_beta = 0.0
    locked_u_e = 0.0
    locked_u_b = 0.0
    miss_cycles = 0

    for t in range(n_bars):
        ce = c_eth_bar[t]
        cb = c_btc_bar[t]
        if (not math.isfinite(ce)) or ce <= 0.0 or (not math.isfinite(cb)) or cb <= 0.0:
            dir_state = 0
            locked_g = 0.0
            locked_sigma = 0.0
            locked_beta = 0.0
            locked_u_e = 0.0
            locked_u_b = 0.0
            miss_cycles = 0
            w_eth[t] = 0.0
            w_btc[t] = 0.0
            continue
        if bar_close_ts[t] < TRADE_START_MS:
            dir_state = 0
            locked_g = 0.0
            locked_sigma = 0.0
            locked_beta = 0.0
            locked_u_e = 0.0
            locked_u_b = 0.0
            miss_cycles = 0
            w_eth[t] = 0.0
            w_btc[t] = 0.0
            continue
        acted = False
        c = int(bar_to_cyc[t])
        if c >= 0:
            if flat_db[c]:
                dir_state = 0
                locked_g = 0.0
                locked_sigma = 0.0
                locked_beta = 0.0
                locked_u_e = 0.0
                locked_u_b = 0.0
                miss_cycles = 0
                acted = True
            elif u_valid[c]:
                miss_cycles = 0
                long_trig = (u_low[c] >= 0.80) and bool(disp_ok[c])
                short_trig = (u_high[c] >= 0.80) and bool(disp_ok[c])
                want_open = 0
                if dir_state == 0:
                    if long_trig:
                        want_open = 1
                    elif short_trig:
                        want_open = -1
                elif dir_state == 1:
                    if short_trig:
                        want_open = -1
                    elif u_mid[c] <= 0.50:
                        dir_state = 0
                        locked_g = 0.0
                        locked_sigma = 0.0
                        locked_beta = 0.0
                        locked_u_e = 0.0
                        locked_u_b = 0.0
                        acted = True
                elif dir_state == -1:
                    if long_trig:
                        want_open = 1
                    elif u_mid[c] >= 0.50:
                        dir_state = 0
                        locked_g = 0.0
                        locked_sigma = 0.0
                        locked_beta = 0.0
                        locked_u_e = 0.0
                        locked_u_b = 0.0
                        acted = True
                if want_open != 0:
                    acted = True
                    hb = hat_beta_bar[t]
                    if math.isfinite(hb):
                        u_e = 1.0 / (1.0 + hb)
                        u_b = -hb / (1.0 + hb)
                        sig_new = eval_sigma_eff(
                            t,
                            u_e,
                            u_b,
                            v_e_120_bar,
                            v_b_120_bar,
                            c_eb_120_bar,
                            v_e_480_bar,
                            v_b_480_bar,
                            c_eb_480_bar,
                        )
                        if math.isfinite(sig_new):
                            eff_e = sig_new if sig_new >= VOL_FLOOR else VOL_FLOOR
                            dir_state = want_open
                            locked_beta = hb
                            locked_u_e = u_e
                            locked_u_b = u_b
                            g_raw = VOL_TARGET / eff_e
                            locked_g = g_raw if g_raw <= GROSS_CAP else GROSS_CAP
                            locked_sigma = eff_e
                        else:
                            dir_state = 0
                            locked_g = 0.0
                            locked_sigma = 0.0
                            locked_beta = 0.0
                            locked_u_e = 0.0
                            locked_u_b = 0.0
                    else:
                        dir_state = 0
                        locked_g = 0.0
                        locked_sigma = 0.0
                        locked_beta = 0.0
                        locked_u_e = 0.0
                        locked_u_b = 0.0
                elif dir_state != 0 and (not acted):
                    hb = hat_beta_bar[t]
                    if (
                        math.isfinite(hb)
                        and locked_beta > 0.0
                        and (abs(hb - locked_beta) / locked_beta) >= 0.25
                    ):
                        u_e = 1.0 / (1.0 + hb)
                        u_b = -hb / (1.0 + hb)
                        sig_new = eval_sigma_eff(
                            t,
                            u_e,
                            u_b,
                            v_e_120_bar,
                            v_b_120_bar,
                            c_eb_120_bar,
                            v_e_480_bar,
                            v_b_480_bar,
                            c_eb_480_bar,
                        )
                        if math.isfinite(sig_new):
                            eff_n = sig_new if sig_new >= VOL_FLOOR else VOL_FLOOR
                            locked_beta = hb
                            locked_u_e = u_e
                            locked_u_b = u_b
                            g_raw = VOL_TARGET / eff_n
                            g_cap = g_raw if g_raw <= GROSS_CAP else GROSS_CAP
                            if g_cap < locked_g:
                                locked_g = g_cap
                            if eff_n > locked_sigma:
                                locked_sigma = eff_n
                            acted = True
            else:
                if dir_state != 0:
                    miss_cycles += 1
                    if miss_cycles >= 4:
                        dir_state = 0
                        locked_g = 0.0
                        locked_sigma = 0.0
                        locked_beta = 0.0
                        locked_u_e = 0.0
                        locked_u_b = 0.0
                        miss_cycles = 0
                        acted = True
        if dir_state != 0 and (not acted):
            sig_held = eval_sigma_eff(
                t,
                locked_u_e,
                locked_u_b,
                v_e_120_bar,
                v_b_120_bar,
                c_eb_120_bar,
                v_e_480_bar,
                v_b_480_bar,
                c_eb_480_bar,
            )
            if math.isfinite(sig_held):
                eff_now = sig_held if sig_held >= VOL_FLOOR else VOL_FLOOR
                if eff_now >= 1.50 * locked_sigma:
                    g_cap = VOL_TARGET / eff_now
                    if GROSS_CAP < g_cap:
                        g_cap = GROSS_CAP
                    g_prop = locked_g * (locked_sigma / eff_now)
                    new_g = locked_g
                    if g_cap < new_g:
                        new_g = g_cap
                    if g_prop < new_g:
                        new_g = g_prop
                    locked_g = new_g
                    locked_sigma = eff_now
        w_eth[t] = float(dir_state) * locked_g * locked_u_e
        w_btc[t] = float(dir_state) * locked_g * locked_u_b

    out["ETHUSDT"] = w_eth
    out["BTCUSDT"] = w_btc
    return out
