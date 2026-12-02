import math
import numpy as np
import pandas as pd
from lab.harness.api import on_bars

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DATASETS = [
    "metrics_5m",
    "hb_whale_retail_delta",
    "hb_top_trader_positions@binance_perp_coin",
    "hb_global_accounts@binance_perp_coin",
]

BAR_MS = 3600000
BLOCK_MS = 28800000
BUCKET_5M_MS = 300000
RAW_START_MS = 1703232000000
MEAN_START_MS = 1704067200000
ACTIVE_START_MS = 1709251200000
W60 = 180
W180 = 540
MIN_W60 = 90
TIE_EPS = 1e-12
SD_EPS = 1e-9
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
SYM_CAP = 0.175
TRIM_MULT = 1.5
MAX_OUTAGE_BLOCKS = 3
HOURS_PER_YEAR = 8760.0

PROFILES = {
    "p01": {"mode": "wrd_bin_coin", "L": 15, "sign": 1, "delay": 0},
    "p02": {"mode": "wrd_bin_coin", "L": 21, "sign": 1, "delay": 0},
    "p03": {"mode": "wrd_bin_coin", "L": 30, "sign": 1, "delay": 0},
    "p04": {"mode": "neg_global_bin_coin", "L": 15, "sign": 1, "delay": 0},
    "p05": {"mode": "neg_global_bin_coin", "L": 21, "sign": 1, "delay": 0},
    "p06": {"mode": "neg_global_bin_coin", "L": 30, "sign": 1, "delay": 0},
    "p07": {"mode": "pos_whale_bin_coin", "L": 15, "sign": 1, "delay": 0},
    "p08": {"mode": "pos_whale_bin_coin", "L": 21, "sign": 1, "delay": 0},
    "p09": {"mode": "pos_whale_bin_coin", "L": 30, "sign": 1, "delay": 0},
    "p10": {"mode": "wrd_okx_coin", "L": 21, "sign": 1, "delay": 0},
    "p11": {"mode": "wrd_coin2_resilient", "L": 21, "sign": 1, "delay": 0},
    "p12": {"mode": "wrd_bin_stable", "L": 21, "sign": 1, "delay": 0},
    "p13": {"mode": "wrd_bin_coin_plus_stable", "L": 21, "sign": 1, "delay": 0},
    "p14": {"mode": "metrics_native_wrd", "L": 15, "sign": 1, "delay": 0},
    "p15": {"mode": "metrics_native_wrd", "L": 21, "sign": 1, "delay": 0},
    "p16": {"mode": "metrics_native_wrd", "L": 30, "sign": 1, "delay": 0},
    "p17": {"mode": "price_trend", "L": 15, "sign": 1, "delay": 0},
    "p18": {"mode": "price_trend", "L": 21, "sign": 1, "delay": 0},
    "p19": {"mode": "price_trend", "L": 30, "sign": 1, "delay": 0},
    "p20": {"mode": "wrd_bin_coin_flow", "L": 30, "sign": 1, "delay": 0},
    "p21": {"mode": "wrd_bin_coin", "L": 21, "sign": -1, "delay": 0},
    "p22": {"mode": "wrd_bin_coin", "L": 15, "sign": 1, "delay": 1},
    "p23": {"mode": "wrd_bin_coin", "L": 21, "sign": 1, "delay": 1},
    "p24": {"mode": "wrd_bin_coin", "L": 30, "sign": 1, "delay": 1},
}


def block_cid(ts):
    return (ts - 1) // BLOCK_MS + 1


def to_float_array(series):
    if pd.api.types.is_numeric_dtype(series.dtype):
        return series.to_numpy(dtype=np.float64, na_value=np.nan)
    return pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)


def build_calendar_grid(ctx):
    open_arr = ctx.index.to_numpy(dtype=np.int64)
    close_arr = open_arr + BAR_MS
    n_bars = len(close_arr)
    if n_bars == 0:
        empty_i64 = np.empty(0, dtype=np.int64)
        empty_bool = np.empty(0, dtype=bool)
        return open_arr, close_arr, 0, empty_i64, empty_bool, empty_i64
    cid_min = int(block_cid(int(close_arr[0])))
    cid_max = int(block_cid(int(close_arr[n_bars - 1])))
    cal_cids = np.arange(cid_min, cid_max + 1, dtype=np.int64)
    close_set = set(close_arr.tolist())
    has_close_bar = np.array([(int(cid) * BLOCK_MS) in close_set for cid in cal_cids], dtype=bool)
    bar_cidx = block_cid(close_arr) - cid_min
    return open_arr, close_arr, cid_min, cal_cids, has_close_bar, bar_cidx


def same_block_filter(df, close_arr):
    if len(df) == 0 or len(close_arr) == 0:
        return df.iloc[0:0]
    avail = df["available_ts"].to_numpy(dtype=np.int64)
    idx = np.searchsorted(close_arr, avail, side="left")
    safe_idx = np.minimum(idx, len(close_arr) - 1)
    keep = (idx < len(close_arr)) & (block_cid(close_arr[safe_idx]) == block_cid(avail))
    return df.loc[keep]


def sum_1h_to_8h(arr_1h, bar_cidx, m_cal):
    return np.bincount(bar_cidx, weights=arr_1h, minlength=m_cal)


def filter_hb_rows(hb_df, sym, exch):
    if len(hb_df) == 0:
        return hb_df.iloc[0:0]
    mask = (
        (hb_df["symbol"] == sym)
        & (hb_df["exchange"] == exch)
        & (hb_df["variant"] == "native")
    ).fillna(False).to_numpy(dtype=bool)
    return hb_df.loc[mask]


def extract_wrd_8h(ctx, hb_wrd_df, sym, exch, close_arr, cal_cids, has_close_bar, bar_cidx):
    n_bars = len(close_arr)
    m_cal = len(cal_cids)
    sub = same_block_filter(filter_hb_rows(hb_wrd_df, sym, exch), close_arr)
    raw = sub["whale_retail_delta"]
    raw_f = to_float_array(raw)
    raw_nn = raw.notna().to_numpy(dtype=bool)
    corrupt_mask = raw_nn & ((~np.isfinite(raw_f)) | (np.abs(raw_f) > 100.001))
    corrupt_df = sub.loc[corrupt_mask]
    if len(corrupt_df) == 0:
        c1h = np.zeros(n_bars, dtype=np.float64)
    else:
        c1h = np.nan_to_num(
            on_bars(ctx, corrupt_df.assign(_flag=1.0), "_flag", "sum")[sym].to_numpy(dtype=np.float64),
            nan=0.0,
        )
    valid_mask = raw_nn & (~corrupt_mask)
    valid = sub.loc[valid_mask].copy()
    is_bin = exch in ("binance_perp_coin", "binance_perp_stable")
    min_cnt = 24 if is_bin else 4
    if len(valid) > 0:
        valid["_val"] = raw_f[valid_mask]
        valid = valid.sort_values(["available_ts", "ts"], ascending=True, kind="mergesort")
        if is_bin:
            valid["cid"] = block_cid(valid["available_ts"].to_numpy(dtype=np.int64))
            valid["b5m"] = valid["ts"].to_numpy(dtype=np.int64) // BUCKET_5M_MS
            valid = valid.drop_duplicates(["symbol", "exchange", "cid", "b5m"], keep="last")
        else:
            valid = valid.drop_duplicates(["symbol", "exchange", "available_ts"], keep="last")
    if len(valid) == 0:
        s1h = np.zeros(n_bars, dtype=np.float64)
        n1h = np.zeros(n_bars, dtype=np.float64)
    else:
        s1h = np.nan_to_num(
            on_bars(ctx, valid, "_val", "sum")[sym].to_numpy(dtype=np.float64),
            nan=0.0,
        )
        n1h = np.nan_to_num(
            on_bars(ctx, valid.assign(_one=1.0), "_one", "sum")[sym].to_numpy(dtype=np.float64),
            nan=0.0,
        )
    c8 = sum_1h_to_8h(c1h, bar_cidx, m_cal)
    s8 = sum_1h_to_8h(s1h, bar_cidx, m_cal)
    n8 = sum_1h_to_8h(n1h, bar_cidx, m_cal)
    w_arr = np.full(m_cal, np.nan, dtype=np.float64)
    ok = has_close_bar & (c8 == 0.0) & (n8 >= float(min_cnt)) & (cal_cids * BLOCK_MS >= RAW_START_MS)
    w_arr[ok] = s8[ok] / n8[ok]
    w_arr[~np.isfinite(w_arr)] = np.nan
    return w_arr


def extract_pct_table_8h(ctx, hb_df, sym, exch, val_sign, close_arr, cal_cids, has_close_bar, bar_cidx):
    n_bars = len(close_arr)
    m_cal = len(cal_cids)
    sub = same_block_filter(filter_hb_rows(hb_df, sym, exch), close_arr)
    lp = sub["long_pct"]
    sp = sub["short_pct"]
    lsr = sub["ls_ratio"]
    lp_f = to_float_array(lp)
    sp_f = to_float_array(sp)
    lsr_f = to_float_array(lsr)
    lp_nn = lp.notna().to_numpy(dtype=bool)
    sp_nn = sp.notna().to_numpy(dtype=bool)
    lsr_nn = lsr.notna().to_numpy(dtype=bool)
    is_empty = (~lp_nn) & (~sp_nn) & (~lsr_nn)
    lp_fin = lp_nn & np.isfinite(lp_f)
    sp_fin = sp_nn & np.isfinite(sp_f)
    lp_safe = np.where(lp_fin, lp_f, 0.0)
    sp_safe = np.where(sp_fin, sp_f, 0.0)
    corrupt_mask = (
        (lp_nn & ((~np.isfinite(lp_f)) | (lp_f < -0.001) | (lp_f > 100.001)))
        | (sp_nn & ((~np.isfinite(sp_f)) | (sp_f < -0.001) | (sp_f > 100.001)))
        | (lsr_nn & ((~np.isfinite(lsr_f)) | (lsr_f < 0.0)))
        | (lp_nn ^ sp_nn)
        | (lp_fin & sp_fin & (np.abs(lp_safe + sp_safe - 100.0) > 1.0))
    )
    corrupt_df = sub.loc[corrupt_mask]
    if len(corrupt_df) == 0:
        c1h = np.zeros(n_bars, dtype=np.float64)
    else:
        c1h = np.nan_to_num(
            on_bars(ctx, corrupt_df.assign(_flag=1.0), "_flag", "sum")[sym].to_numpy(dtype=np.float64),
            nan=0.0,
        )
    valid_mask = (~is_empty) & (~corrupt_mask)
    valid = sub.loc[valid_mask].copy()
    if len(valid) > 0:
        use_pct = lp_nn[valid_mask] & sp_nn[valid_mask]
        lp_v = np.clip(np.where(use_pct, lp_f[valid_mask], 0.0), 0.0, 100.0)
        lsr_v = np.where(use_pct, 0.0, lsr_f[valid_mask])
        eff_pct = np.where(use_pct, lp_v, 100.0 * lsr_v / (1.0 + lsr_v))
        valid["_val"] = float(val_sign) * eff_pct
        valid = valid.sort_values(["available_ts", "ts"], ascending=True, kind="mergesort")
        valid["cid"] = block_cid(valid["available_ts"].to_numpy(dtype=np.int64))
        valid["b5m"] = valid["ts"].to_numpy(dtype=np.int64) // BUCKET_5M_MS
        valid = valid.drop_duplicates(["symbol", "exchange", "cid", "b5m"], keep="last")
    if len(valid) == 0:
        s1h = np.zeros(n_bars, dtype=np.float64)
        n1h = np.zeros(n_bars, dtype=np.float64)
    else:
        s1h = np.nan_to_num(
            on_bars(ctx, valid, "_val", "sum")[sym].to_numpy(dtype=np.float64),
            nan=0.0,
        )
        n1h = np.nan_to_num(
            on_bars(ctx, valid.assign(_one=1.0), "_one", "sum")[sym].to_numpy(dtype=np.float64),
            nan=0.0,
        )
    c8 = sum_1h_to_8h(c1h, bar_cidx, m_cal)
    s8 = sum_1h_to_8h(s1h, bar_cidx, m_cal)
    n8 = sum_1h_to_8h(n1h, bar_cidx, m_cal)
    w_arr = np.full(m_cal, np.nan, dtype=np.float64)
    ok = has_close_bar & (c8 == 0.0) & (n8 >= 24.0) & (cal_cids * BLOCK_MS >= RAW_START_MS)
    w_arr[ok] = s8[ok] / n8[ok]
    w_arr[~np.isfinite(w_arr)] = np.nan
    return w_arr


def extract_metrics_native_wrd_8h(rp_df, rg_df, sym, cal_cids, has_close_bar, bar_cidx):
    m_cal = len(cal_cids)
    rp_s = rp_df[sym]
    rg_s = rg_df[sym]
    rp = to_float_array(rp_s)
    rg = to_float_array(rg_s)
    rp_nn = rp_s.notna().to_numpy(dtype=bool)
    rg_nn = rg_s.notna().to_numpy(dtype=bool)
    corrupt_1h = (rp_nn & ((~np.isfinite(rp)) | (rp <= 0.0))) | (
        rg_nn & ((~np.isfinite(rg)) | (rg <= 0.0))
    )
    valid_1h = (~corrupt_1h) & rp_nn & rg_nn
    rp_safe = np.where(valid_1h, rp, 1.0)
    rg_safe = np.where(valid_1h, rg, 1.0)
    val_1h = np.where(
        valid_1h,
        100.0 * rp_safe / (1.0 + rp_safe) - 100.0 * rg_safe / (1.0 + rg_safe),
        0.0,
    )
    c8 = sum_1h_to_8h(corrupt_1h.astype(np.float64), bar_cidx, m_cal)
    s8 = sum_1h_to_8h(val_1h, bar_cidx, m_cal)
    n8 = sum_1h_to_8h(valid_1h.astype(np.float64), bar_cidx, m_cal)
    w_arr = np.full(m_cal, np.nan, dtype=np.float64)
    ok = has_close_bar & (c8 == 0.0) & (n8 >= 4.0) & (cal_cids * BLOCK_MS >= RAW_START_MS)
    w_arr[ok] = s8[ok] / n8[ok]
    w_arr[~np.isfinite(w_arr)] = np.nan
    return w_arr


def compute_signal_states(mode, horizon_l, sign, delay, w_map, close_1h, price_ok_1h, close_arr, cal_cids, cid_min):
    m_cal = len(cal_cids)
    m_map = {}
    if mode == "price_trend":
        close_8h = np.full(m_cal, np.nan, dtype=np.float64)
        for t in range(len(close_arr)):
            ts_c = int(close_arr[t])
            if (ts_c % BLOCK_MS == 0) and price_ok_1h[t]:
                close_8h[(ts_c // BLOCK_MS) - cid_min] = close_1h[t]
        mp = np.full(m_cal, np.nan, dtype=np.float64)
        for c in range(horizon_l, m_cal):
            if (
                (int(cal_cids[c]) * BLOCK_MS >= MEAN_START_MS)
                and np.isfinite(close_8h[c])
                and np.isfinite(close_8h[c - horizon_l])
            ):
                mp[c] = math.log(close_8h[c] / close_8h[c - horizon_l])
        m_map["price"] = mp
        base_venues = ["price"]
    elif mode == "wrd_bin_coin_flow":
        w_arr = w_map["bin_coin"]
        mf = np.full(m_cal, np.nan, dtype=np.float64)
        for c in range(m_cal):
            if (int(cal_cids[c]) * BLOCK_MS >= MEAN_START_MS) and np.isfinite(w_arr[c]):
                lo_f = 0 if c < 8 else c - 8
                lo_s = 0 if c < 29 else c - 29
                w_fast = w_arr[lo_f : c + 1]
                vf = w_fast[np.isfinite(w_fast)]
                w_slow = w_arr[lo_s : c + 1]
                vs = w_slow[np.isfinite(w_slow)]
                if len(vf) >= 5 and len(vs) >= 15:
                    mf[c] = float(np.mean(vf) - np.mean(vs))
        m_map["bin_coin"] = mf
        base_venues = ["bin_coin"]
    elif mode == "wrd_bin_coin_plus_stable":
        wc = w_map["bin_coin"]
        ws = w_map["bin_stable"]
        joint_w = np.isfinite(wc) & np.isfinite(ws)
        min_v = int(math.ceil(0.5 * horizon_l))
        mc = np.full(m_cal, np.nan, dtype=np.float64)
        ms = np.full(m_cal, np.nan, dtype=np.float64)
        for c in range(m_cal):
            if (int(cal_cids[c]) * BLOCK_MS >= MEAN_START_MS) and joint_w[c]:
                lo = 0 if c < horizon_l - 1 else c - horizon_l + 1
                mask = joint_w[lo : c + 1]
                if int(np.sum(mask)) >= min_v:
                    mc[c] = float(np.mean(wc[lo : c + 1][mask]))
                    ms[c] = float(np.mean(ws[lo : c + 1][mask]))
        m_map["bin_coin"] = mc
        m_map["bin_stable"] = ms
        base_venues = ["bin_coin", "bin_stable"]
    else:
        min_v = int(math.ceil(0.5 * horizon_l))
        for v, w_arr in w_map.items():
            mv = np.full(m_cal, np.nan, dtype=np.float64)
            for c in range(m_cal):
                if (int(cal_cids[c]) * BLOCK_MS >= MEAN_START_MS) and np.isfinite(w_arr[c]):
                    lo = 0 if c < horizon_l - 1 else c - horizon_l + 1
                    sl = w_arr[lo : c + 1]
                    vv = sl[np.isfinite(sl)]
                    if len(vv) >= min_v:
                        mv[c] = float(np.mean(vv))
            m_map[v] = mv
        base_venues = list(w_map.keys())

    sig_valid = np.zeros(m_cal, dtype=bool)
    flat_db = np.zeros(m_cal, dtype=bool)
    disp_ok = np.zeros(m_cal, dtype=bool)
    u_low = np.full(m_cal, np.nan, dtype=np.float64)
    u_high = np.full(m_cal, np.nan, dtype=np.float64)
    u_mid = np.full(m_cal, np.nan, dtype=np.float64)
    l_chk = 9 if mode == "wrd_bin_coin_flow" else horizon_l

    for c in range(m_cal):
        eval_c = c - delay
        if eval_c < 0:
            continue
        if mode == "wrd_coin2_resilient":
            if not np.isfinite(m_map["bin_coin"][eval_c]):
                continue
            v_act = ["bin_coin"]
            if np.isfinite(m_map["okx_coin"][eval_c]):
                lo60 = 0 if eval_c < W60 - 1 else eval_c - W60 + 1
                lo180 = 0 if eval_c < W180 - 1 else eval_c - W180 + 1
                j60 = np.isfinite(m_map["bin_coin"][lo60 : eval_c + 1]) & np.isfinite(
                    m_map["okx_coin"][lo60 : eval_c + 1]
                )
                j180 = np.isfinite(m_map["bin_coin"][lo180 : eval_c + 1]) & np.isfinite(
                    m_map["okx_coin"][lo180 : eval_c + 1]
                )
                okx_lo = 0 if eval_c < l_chk - 1 else eval_c - l_chk + 1
                okx_sl = w_map["okx_coin"][okx_lo : eval_c + 1]
                okx_l = okx_sl[np.isfinite(okx_sl)]
                if int(np.sum(j60)) >= MIN_W60:
                    okx_180 = m_map["okx_coin"][lo180 : eval_c + 1][j180]
                    okx_sd = float(np.std(okx_180, ddof=1)) if len(okx_180) >= 2 else np.nan
                    if (
                        np.isfinite(okx_sd)
                        and (okx_sd > SD_EPS)
                        and (len(okx_l) < 2 or float(np.ptp(okx_l)) > TIE_EPS)
                    ):
                        v_act = ["bin_coin", "okx_coin"]
        else:
            v_act = base_venues
            if not all(np.isfinite(m_map[v][eval_c]) for v in v_act):
                continue

        lo60 = 0 if eval_c < W60 - 1 else eval_c - W60 + 1
        lo180 = 0 if eval_c < W180 - 1 else eval_c - W180 + 1
        j_mask = np.ones(eval_c - lo180 + 1, dtype=bool)
        for v in v_act:
            j_mask &= np.isfinite(m_map[v][lo180 : eval_c + 1])
        w180_idx = lo180 + np.nonzero(j_mask)[0]
        w60_pos = np.nonzero(w180_idx >= lo60)[0]
        if len(w60_pos) < MIN_W60:
            continue

        sig_valid[c] = True
        is_flat = False
        scales = {}
        for v in v_act:
            vals_180 = m_map[v][w180_idx]
            sd_v = float(np.std(vals_180, ddof=1))
            chk_src = m_map[v] if mode == "price_trend" else w_map[v]
            chk_lo = 0 if eval_c < l_chk - 1 else eval_c - l_chk + 1
            chk_sl = chk_src[chk_lo : eval_c + 1]
            chk_v = chk_sl[np.isfinite(chk_sl)]
            if (
                (not np.isfinite(sd_v))
                or (sd_v <= SD_EPS)
                or ((len(chk_v) >= 2) and (float(np.ptp(chk_v)) <= TIE_EPS))
            ):
                is_flat = True
                break
            scales[v] = (float(np.median(vals_180)), sd_v)
        if is_flat:
            flat_db[c] = True
            continue

        phi_sum = np.zeros(len(w180_idx), dtype=np.float64)
        for v in v_act:
            med_v, sd_v = scales[v]
            phi_sum += np.tanh((m_map[v][w180_idx] - med_v) / (3.0 * sd_v))
        d_180 = float(sign) * (phi_sum / float(len(v_act)))
        d_60 = d_180[w60_pos]
        n60 = len(d_60)
        cur = float(d_60[n60 - 1])
        n_less = int(np.sum(d_60 < cur - TIE_EPS))
        n_gt = int(np.sum(d_60 > cur + TIE_EPS))
        n_eq = n60 - n_less - n_gt
        u_low[c] = float(n_less) / float(n60)
        u_high[c] = float(n_gt) / float(n60)
        u_mid[c] = (float(n_less) + 0.5 * float(n_eq)) / float(n60)
        sd60 = float(np.std(d_60, ddof=1))
        sd180 = float(np.std(d_180, ddof=1))
        if np.isfinite(sd60) and np.isfinite(sd180):
            denom = sd60 if sd60 >= 0.35 * sd180 else 0.35 * sd180
            disp_ok[c] = bool(
                (denom > SD_EPS) and (abs(cur - float(np.median(d_60))) >= 0.25 * denom)
            )
        else:
            disp_ok[c] = False

    return sig_valid, flat_db, disp_ok, u_low, u_high, u_mid


def run_symbol_state_machine(open_arr, close_arr, close_1h, price_ok_1h, sig_states, cid_min):
    n_bars = len(close_arr)
    sig_valid, flat_db, disp_ok, u_low, u_high, u_mid = sig_states
    r_1h = np.full(n_bars, np.nan, dtype=np.float64)
    if n_bars >= 2:
        contig = (
            (open_arr[1:] - open_arr[: n_bars - 1] == BAR_MS)
            & price_ok_1h[1:]
            & price_ok_1h[: n_bars - 1]
        )
        c_num = np.where(contig, close_1h[1:], 1.0)
        c_den = np.where(contig, close_1h[: n_bars - 1], 1.0)
        r_1h[1:] = np.where(contig, np.log(c_num / c_den), np.nan)

    dt_idx = pd.to_datetime(close_arr, unit="ms")
    s_r = pd.Series(r_1h, index=dt_idx)
    ann_scale = math.sqrt(HOURS_PER_YEAR)
    sigma_5d = (
        s_r.rolling(pd.Timedelta(hours=120), min_periods=60, closed="right")
        .std(ddof=1)
        .to_numpy(dtype=np.float64)
        * ann_scale
    )
    sigma_20d = (
        s_r.rolling(pd.Timedelta(hours=480), min_periods=240, closed="right")
        .std(ddof=1)
        .to_numpy(dtype=np.float64)
        * ann_scale
    )
    both_ok = np.isfinite(sigma_5d) & np.isfinite(sigma_20d)
    s5_safe = np.where(both_ok, sigma_5d, 0.0)
    s20_safe = np.where(both_ok, sigma_20d, 0.0)
    sigma_eff = np.where(both_ok, np.maximum(s5_safe, s20_safe), np.nan)

    dir_state = 0
    locked_w = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None
    w = np.zeros(n_bars, dtype=np.float64)

    for t in range(n_bars):
        ts_close = int(close_arr[t])
        if ts_close < ACTIVE_START_MS:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            w[t] = 0.0
            continue
        if not price_ok_1h[t]:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = np.nan
            w[t] = 0.0
            continue
        fresh_action = False
        if ts_close % BLOCK_MS == 0:
            c_idx = (ts_close // BLOCK_MS) - cid_min
            if sig_valid[c_idx]:
                last_valid_dec_ts = ts_close
                if flat_db[c_idx]:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    fresh_action = True
                else:
                    long_trig = bool(disp_ok[c_idx] and (u_low[c_idx] >= 0.80))
                    short_trig = bool(disp_ok[c_idx] and (u_high[c_idx] >= 0.80))
                    sig_t = float(sigma_eff[t])
                    sig_t_ok = math.isfinite(sig_t)
                    if dir_state == 0:
                        if (long_trig or short_trig) and sig_t_ok:
                            dir_state = 1 if long_trig else -1
                            eff = sig_t if sig_t > VOL_FLOOR else VOL_FLOOR
                            locked_w = min(SYM_CAP, VOL_TARGET / eff)
                            locked_sigma = eff
                            fresh_action = True
                    elif dir_state == 1:
                        if short_trig:
                            if sig_t_ok:
                                dir_state = -1
                                eff = sig_t if sig_t > VOL_FLOOR else VOL_FLOOR
                                locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                            fresh_action = True
                        elif u_mid[c_idx] <= 0.50:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
                    elif dir_state == -1:
                        if long_trig:
                            if sig_t_ok:
                                dir_state = 1
                                eff = sig_t if sig_t > VOL_FLOOR else VOL_FLOOR
                                locked_w = min(SYM_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                            else:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                            fresh_action = True
                        elif u_mid[c_idx] >= 0.50:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_action = True
            else:
                if dir_state != 0:
                    elapsed = (
                        None
                        if last_valid_dec_ts is None
                        else (ts_close - last_valid_dec_ts) // BLOCK_MS
                    )
                    if (elapsed is None) or (elapsed > MAX_OUTAGE_BLOCKS):
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        fresh_action = True
        if (not fresh_action) and (dir_state != 0):
            sig_t = float(sigma_eff[t])
            if math.isfinite(sig_t):
                eff_now = sig_t if sig_t > VOL_FLOOR else VOL_FLOOR
                if eff_now >= TRIM_MULT * locked_sigma:
                    locked_w = min(
                        locked_w,
                        min(SYM_CAP, VOL_TARGET / eff_now),
                        locked_w * (locked_sigma / eff_now),
                    )
                    locked_sigma = eff_now
        w[t] = float(dir_state) * locked_w
    return w


def target_weights(ctx, params):
    profile_id = params.get("profile", "p02") if params else "p02"
    if profile_id not in PROFILES:
        raise ValueError("Unknown profile: " + str(profile_id))
    cfg = PROFILES[profile_id]
    mode = cfg["mode"]
    horizon_l = cfg["L"]
    sign = cfg["sign"]
    delay = cfg["delay"]

    run_syms = [s for s in SYMBOLS if s in ctx.symbols]
    if len(ctx.index) == 0 or len(run_syms) == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=run_syms, dtype="float64")

    open_arr, close_arr, cid_min, cal_cids, has_close_bar, bar_cidx = build_calendar_grid(ctx)

    hb_wrd_df = None
    hb_ga_df = None
    hb_ttp_df = None
    rp_df = None
    rg_df = None
    if mode in (
        "wrd_bin_coin",
        "wrd_okx_coin",
        "wrd_coin2_resilient",
        "wrd_bin_stable",
        "wrd_bin_coin_plus_stable",
        "wrd_bin_coin_flow",
    ):
        hb_wrd_df = ctx.hyblock("hb_whale_retail_delta")
    elif mode == "neg_global_bin_coin":
        hb_ga_df = ctx.hyblock("hb_global_accounts")
    elif mode == "pos_whale_bin_coin":
        hb_ttp_df = ctx.hyblock("hb_top_trader_positions")
    elif mode == "metrics_native_wrd":
        rp_df = ctx.metric("top_position_ls_ratio")
        rg_df = ctx.metric("global_account_ls_ratio")

    weights = pd.DataFrame(0.0, index=ctx.index, columns=run_syms, dtype="float64")
    for sym in run_syms:
        close_1h = to_float_array(ctx.close[sym])
        price_ok_1h = np.isfinite(close_1h) & (close_1h > 0.0)
        w_map = {}
        if mode in ("wrd_bin_coin", "wrd_bin_coin_flow"):
            w_map["bin_coin"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "binance_perp_coin", close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "wrd_okx_coin":
            w_map["okx_coin"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "okx_perp_coin", close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "wrd_coin2_resilient":
            w_map["bin_coin"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "binance_perp_coin", close_arr, cal_cids, has_close_bar, bar_cidx
            )
            w_map["okx_coin"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "okx_perp_coin", close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "wrd_bin_stable":
            w_map["bin_stable"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "binance_perp_stable", close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "wrd_bin_coin_plus_stable":
            w_map["bin_coin"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "binance_perp_coin", close_arr, cal_cids, has_close_bar, bar_cidx
            )
            w_map["bin_stable"] = extract_wrd_8h(
                ctx, hb_wrd_df, sym, "binance_perp_stable", close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "neg_global_bin_coin":
            w_map["bin_coin"] = extract_pct_table_8h(
                ctx, hb_ga_df, sym, "binance_perp_coin", -1.0, close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "pos_whale_bin_coin":
            w_map["bin_coin"] = extract_pct_table_8h(
                ctx, hb_ttp_df, sym, "binance_perp_coin", 1.0, close_arr, cal_cids, has_close_bar, bar_cidx
            )
        elif mode == "metrics_native_wrd":
            w_map["metrics_native"] = extract_metrics_native_wrd_8h(
                rp_df, rg_df, sym, cal_cids, has_close_bar, bar_cidx
            )
        sig_states = compute_signal_states(
            mode, horizon_l, sign, delay, w_map, close_1h, price_ok_1h, close_arr, cal_cids, cid_min
        )
        weights[sym] = run_symbol_state_machine(
            open_arr, close_arr, close_1h, price_ok_1h, sig_states, cid_min
        )

    gross = weights.abs().sum(axis=1)
    over = gross > 1.0
    if bool(over.any()):
        weights.loc[over] = weights.loc[over].div(gross.loc[over], axis=0)
    return weights
