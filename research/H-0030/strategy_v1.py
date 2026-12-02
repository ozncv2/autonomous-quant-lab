import math
import numpy as np
import pandas as pd
from lab.harness.api import on_bars

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_funding_rate@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "hb_funding_rate@okx_perp_coin",
    "hb_funding_rate@deribit_perp_stable",
    "funding",
]

BAR_MS = 3_600_000
CYCLE_MS = 28_800_000
DAY_MS = 86_400_000
RAW_START_MS = 1702598400000
RANK_START_MS = 1703203200000
TRADE_START_MS = 1706745600000
RANK_WIN = 180
MIN_RANK_OBS = 90
DISP_WIN = 540
TIE_EPS = 1e-12
ANN_1H = math.sqrt(8760.0)
SQRT_17 = math.sqrt(17.0)
VOL_FLOOR = 0.15
VOL_TARGET = 0.08
SYM_CAP = 0.25
VOL_TRIM_MULT = 1.50
ENTRY_THRESH = 0.80
EXIT_THRESH = 0.50

EXCH_USDT = "binance_perp_stable"
EXCH_COIN_BIN = "binance_perp_coin"
EXCH_COIN_BYB = "bybit_perp_coin"
EXCH_COIN_OKX = "okx_perp_coin"
EXCH_DERIBIT = "deribit_perp_stable"

HYBLOCK_FREE_KINDS = {"native_funding", "price_trend_3_20", "price_mom_5d"}

PROFILE_MAP = {
    "p01": {"kind": "coin_usdtm_spread", "L": 9, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p02": {"kind": "coin_usdtm_spread", "L": 15, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p03": {"kind": "coin_usdtm_spread", "L": 21, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p04": {"kind": "coin_usdtm_spread", "L": 15, "col": "indicative_funding_rate", "cycle_mod": 0},
    "p05": {"kind": "rank_matched_coin_usdtm", "L": 15, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p06": {"kind": "coin_only", "L": 15, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p07": {"kind": "usdtm_contrarian", "L": 15, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p08": {"kind": "native_funding", "L": 15, "col": None, "cycle_mod": BAR_MS},
    "p09": {"kind": "deribit_rank_spread", "L": 15, "col": "funding_rate", "cycle_mod": BAR_MS},
    "p10": {"kind": "price_trend_3_20", "L": 15, "col": None, "cycle_mod": BAR_MS},
    "p11": {"kind": "price_mom_5d", "L": 15, "col": None, "cycle_mod": BAR_MS},
    "p12": {"kind": "negated_spread", "L": 15, "col": "funding_rate", "cycle_mod": BAR_MS},
}


def _rolling_std_1d(arr, win_len, min_obs):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    eff_min = min_obs if min_obs >= 2 else 2
    if n == 0 or win_len < 2 or eff_min > win_len:
        return out
    pad_len = win_len - 1
    padded = np.empty(n + pad_len, dtype=np.float64)
    padded[0:pad_len] = np.nan
    padded[pad_len : n + pad_len] = arr
    view = np.lib.stride_tricks.sliding_window_view(padded, win_len)
    step = 2048
    for start in range(0, n, step):
        stop = start + step if start + step < n else n
        blk = view[start:stop]
        fin = np.isfinite(blk)
        cnt = fin.sum(axis=1)
        ok = cnt >= eff_min
        if not ok.any():
            continue
        blk_ok = blk[ok]
        fin_ok = fin[ok]
        cnt_ok = cnt[ok].astype(np.float64)
        safe = np.where(fin_ok, blk_ok, 0.0)
        mean = safe.sum(axis=1) / cnt_ok
        mean_col = mean.reshape(len(mean), 1)
        diff = np.where(fin_ok, blk_ok - mean_col, 0.0)
        var = (diff * diff).sum(axis=1) / (cnt_ok - 1.0)
        std_vals = np.sqrt(np.maximum(var, 0.0))
        out_slice = out[start:stop]
        out_slice[ok] = std_vals
    return out


def _rolling_mean_curr(arr, win_len, min_obs):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    for c in range(n):
        if not np.isfinite(arr[c]):
            continue
        start = c - win_len + 1 if c >= win_len - 1 else 0
        win = arr[start : c + 1]
        fin = win[np.isfinite(win)]
        if len(fin) >= min_obs:
            out[c] = float(np.mean(fin))
    return out


def _extract_hb_exch_1h(exch_df, symbols, col, max_abs, how, ctx, n_bars):
    out = {sym: np.full(n_bars, np.nan, dtype=np.float64) for sym in symbols}
    if n_bars == 0 or exch_df is None or len(exch_df) == 0 or col not in exch_df.columns:
        return out
    sym_mask = exch_df["symbol"].isin(symbols)
    if not sym_mask.any():
        return out
    sub = exch_df.loc[sym_mask]
    col_s = sub[col]
    not_null = pd.notna(col_s).to_numpy()
    vals = pd.to_numeric(col_s, errors="coerce").to_numpy(dtype=np.float64)
    corrupt_mask = not_null & ((~np.isfinite(vals)) | (np.abs(vals) > max_abs))
    if corrupt_mask.any():
        corrupt_df = sub.loc[corrupt_mask, ["symbol", "ts", "available_ts"]].copy()
        corrupt_df["_flag"] = 1.0
        cres = on_bars(ctx, corrupt_df, "_flag", "count")
    else:
        cres = None
    valid_mask = not_null & np.isfinite(vals) & (np.abs(vals) <= max_abs)
    if not valid_mask.any():
        return out
    valid_df = sub.loc[valid_mask, ["symbol", "exchange", "ts", "available_ts"]].copy()
    valid_df[col] = vals[valid_mask]
    valid_df = valid_df.sort_values(["available_ts", "ts"], kind="mergesort").drop_duplicates(
        ["symbol", "exchange", "available_ts"], keep="last"
    )
    vres = on_bars(ctx, valid_df, col, how)
    nres = on_bars(ctx, valid_df, col, "count")
    for sym in symbols:
        if cres is not None and sym in cres.columns:
            corrupt_cnt = np.nan_to_num(cres[sym].to_numpy(dtype=np.float64), nan=0.0)
        else:
            corrupt_cnt = np.zeros(n_bars, dtype=np.float64)
        if sym in vres.columns:
            val_arr = vres[sym].to_numpy(dtype=np.float64)
        else:
            val_arr = np.full(n_bars, np.nan, dtype=np.float64)
        if sym in nres.columns:
            cnt_arr = np.nan_to_num(nres[sym].to_numpy(dtype=np.float64), nan=0.0)
        else:
            cnt_arr = np.zeros(n_bars, dtype=np.float64)
        out[sym] = np.where(
            (corrupt_cnt == 0.0) & (cnt_arr >= 1.0) & np.isfinite(val_arr),
            val_arr,
            np.nan,
        )
    return out


def _smooth_with_deadband(s_cyc, win_len):
    n = len(s_cyc)
    min_v = int(math.ceil(0.50 * win_len))
    m_arr = np.full(n, np.nan, dtype=np.float64)
    flat_db = np.zeros(n, dtype=bool)
    for c in range(n):
        if not np.isfinite(s_cyc[c]):
            continue
        start = c - win_len + 1 if c >= win_len - 1 else 0
        win = s_cyc[start : c + 1]
        fin = win[np.isfinite(win)]
        if len(fin) >= min_v:
            m_arr[c] = float(np.mean(fin))
            flat_db[c] = bool((float(np.max(fin)) - float(np.min(fin))) <= TIE_EPS)
    return m_arr, flat_db


def _causal_mid_rank(arr, win_len, min_obs):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    for c in range(n):
        xc = arr[c]
        if not np.isfinite(xc):
            continue
        start = c - win_len + 1 if c >= win_len - 1 else 0
        win = arr[start : c + 1]
        fin = win[np.isfinite(win)]
        nv = len(fin)
        if nv >= min_obs:
            n_less = int(np.sum(fin < xc - TIE_EPS))
            n_greater = int(np.sum(fin > xc + TIE_EPS))
            n_eq = nv - n_less - n_greater
            out[c] = (n_less + 0.5 * n_eq) / float(nv)
    return out


def _compute_outer_ranks(m_cyc, cyc_close_ts):
    n = len(m_cyc)
    mm = np.where(cyc_close_ts >= RANK_START_MS, m_cyc, np.nan)
    u_low = np.full(n, np.nan, dtype=np.float64)
    u_high = np.full(n, np.nan, dtype=np.float64)
    u_mid = np.full(n, np.nan, dtype=np.float64)
    disp_ok = np.zeros(n, dtype=bool)
    for c in range(n):
        xc = mm[c]
        if not np.isfinite(xc):
            continue
        s60 = c - RANK_WIN + 1 if c >= RANK_WIN - 1 else 0
        win60 = mm[s60 : c + 1]
        fin60 = win60[np.isfinite(win60)]
        nv = len(fin60)
        if nv >= MIN_RANK_OBS:
            n_less = int(np.sum(fin60 < xc - TIE_EPS))
            n_greater = int(np.sum(fin60 > xc + TIE_EPS))
            n_eq = nv - n_less - n_greater
            u_low[c] = n_less / float(nv)
            u_high[c] = n_greater / float(nv)
            u_mid[c] = (n_less + 0.5 * n_eq) / float(nv)
            s180 = c - DISP_WIN + 1 if c >= DISP_WIN - 1 else 0
            win180 = mm[s180 : c + 1]
            fin180 = win180[np.isfinite(win180)]
            sd60 = float(np.std(fin60, ddof=1))
            sd180 = float(np.std(fin180, ddof=1))
            sd_floor = sd60 if sd60 >= 0.35 * sd180 else 0.35 * sd180
            med60 = float(np.median(fin60))
            disp_ok[c] = bool((sd_floor > TIE_EPS) and (abs(xc - med60) >= 0.25 * sd_floor))
    return u_low, u_high, u_mid, disp_ok


def _build_vol_arrays(close_arr, bar_open_ts):
    n_bars = len(close_arr)
    r_1h = np.full(n_bars, np.nan, dtype=np.float64)
    if n_bars >= 2:
        c_prev = close_arr[0 : n_bars - 1]
        c_curr = close_arr[1:n_bars]
        gap_ok = (bar_open_ts[1:n_bars] - bar_open_ts[0 : n_bars - 1]) == BAR_MS
        val_ok = gap_ok & np.isfinite(c_prev) & np.isfinite(c_curr) & (c_prev > 0.0) & (c_curr > 0.0)
        safe_prev = np.where(val_ok, c_prev, 1.0)
        safe_curr = np.where(val_ok, c_curr, 1.0)
        r_1h[1:n_bars] = np.where(val_ok, np.log(safe_curr / safe_prev), np.nan)
    sigma_5d = _rolling_std_1d(r_1h, 120, 80) * ANN_1H
    sigma_20d = _rolling_std_1d(r_1h, 480, 320) * ANN_1H
    both_sig = np.isfinite(sigma_5d) & np.isfinite(sigma_20d)
    sigma_eff = np.where(both_sig, np.maximum(sigma_5d, sigma_20d), np.nan)
    eff_floor = np.where(both_sig, np.maximum(sigma_eff, VOL_FLOOR), 1.0)
    w_raw = np.where(both_sig, np.minimum(SYM_CAP, VOL_TARGET / eff_floor), np.nan)
    return sigma_eff, w_raw


def _trim_position(locked_w, locked_sigma, sig_t, wt):
    eff = float(sig_t) if sig_t >= VOL_FLOOR else VOL_FLOOR
    if eff >= VOL_TRIM_MULT * locked_sigma:
        scaled = locked_w * (locked_sigma / eff)
        new_w = locked_w
        if wt < new_w:
            new_w = float(wt)
        if scaled < new_w:
            new_w = float(scaled)
        return float(new_w), float(eff)
    return locked_w, locked_sigma


def _run_state_loop(
    close_arr,
    bar_close_ts,
    sigma_eff,
    w_raw,
    is_cycle_1h,
    u_low_1h,
    u_high_1h,
    u_mid_1h,
    disp_ok_1h,
    flat_db_1h,
):
    n_bars = len(close_arr)
    target = np.zeros(n_bars, dtype=np.float64)
    dir_state = 0
    locked_w = 0.0
    locked_sigma = 0.0
    miss_streak = 0
    for t in range(n_bars):
        ct = close_arr[t]
        if bar_close_ts[t] < TRADE_START_MS or (not np.isfinite(ct)) or ct <= 0.0:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = 0.0
            miss_streak = 0
            target[t] = 0.0
            continue
        sig_t = sigma_eff[t]
        sig_ok = bool(np.isfinite(sig_t))
        if not is_cycle_1h[t]:
            if dir_state != 0 and sig_ok:
                locked_w, locked_sigma = _trim_position(locked_w, locked_sigma, sig_t, w_raw[t])
            target[t] = float(dir_state) * locked_w
            continue
        if flat_db_1h[t]:
            dir_state = 0
            locked_w = 0.0
            locked_sigma = 0.0
            miss_streak = 0
            target[t] = 0.0
            continue
        ui = u_mid_1h[t]
        if not np.isfinite(ui):
            if dir_state != 0:
                miss_streak += 1
                if miss_streak >= 2:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = 0.0
                    miss_streak = 0
                elif sig_ok:
                    locked_w, locked_sigma = _trim_position(locked_w, locked_sigma, sig_t, w_raw[t])
            target[t] = float(dir_state) * locked_w
            continue
        miss_streak = 0
        long_trig = bool((u_low_1h[t] >= ENTRY_THRESH) and disp_ok_1h[t])
        short_trig = bool((u_high_1h[t] >= ENTRY_THRESH) and disp_ok_1h[t])
        if long_trig:
            if dir_state != 1:
                if sig_ok:
                    dir_state = 1
                    locked_w = float(w_raw[t])
                    locked_sigma = float(sig_t) if sig_t >= VOL_FLOOR else VOL_FLOOR
                else:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = 0.0
            elif sig_ok:
                locked_w, locked_sigma = _trim_position(locked_w, locked_sigma, sig_t, w_raw[t])
        elif short_trig:
            if dir_state != -1:
                if sig_ok:
                    dir_state = -1
                    locked_w = float(w_raw[t])
                    locked_sigma = float(sig_t) if sig_t >= VOL_FLOOR else VOL_FLOOR
                else:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = 0.0
            elif sig_ok:
                locked_w, locked_sigma = _trim_position(locked_w, locked_sigma, sig_t, w_raw[t])
        elif (dir_state == 1 and ui <= EXIT_THRESH) or (dir_state == -1 and ui >= EXIT_THRESH):
            dir_state = 0
            locked_w = 0.0
            locked_sigma = 0.0
        elif dir_state != 0 and sig_ok:
            locked_w, locked_sigma = _trim_position(locked_w, locked_sigma, sig_t, w_raw[t])
        target[t] = float(dir_state) * locked_w
    return target


def target_weights(ctx, params):
    profile = str((params or {}).get("profile", "p02"))
    if profile not in PROFILE_MAP:
        raise ValueError(f"Unknown profile: {profile}")
    cfg = PROFILE_MAP[profile]
    kind = cfg["kind"]
    win_l = cfg["L"]
    col = cfg["col"]
    cycle_mod = cfg["cycle_mod"]

    symbols = list(ctx.symbols)
    n_bars = len(ctx.index)
    out = pd.DataFrame(0.0, index=ctx.index, columns=symbols, dtype=np.float64)
    if n_bars == 0 or len(symbols) == 0:
        return out

    bar_open_ts = ctx.index.to_numpy(dtype=np.int64)
    bar_close_ts = ctx.bar_close_ts.to_numpy(dtype=np.int64)
    cyc_idx = np.flatnonzero((bar_close_ts % CYCLE_MS) == cycle_mod)
    cyc_close_ts = bar_close_ts[cyc_idx]
    n_cyc = len(cyc_idx)

    hb_series = {}
    if kind not in HYBLOCK_FREE_KINDS:
        df_hb = ctx.hyblock("hb_funding_rate")
        if len(df_hb) > 0 and "variant" in df_hb.columns and "exchange" in df_hb.columns:
            df_native = df_hb[df_hb["variant"] == "native"]
            exch_groups = {
                str(k): g for k, g in df_native.groupby("exchange", sort=False, observed=True)
            }
        else:
            exch_groups = {}
        if kind == "deribit_rank_spread":
            hb_series[EXCH_DERIBIT] = _extract_hb_exch_1h(
                exch_groups.get(EXCH_DERIBIT), symbols, col, 500.0, "mean", ctx, n_bars
            )
            hb_series[EXCH_USDT] = _extract_hb_exch_1h(
                exch_groups.get(EXCH_USDT), symbols, col, 5.0, "last", ctx, n_bars
            )
        else:
            for exch in (EXCH_USDT, EXCH_COIN_BIN, EXCH_COIN_BYB, EXCH_COIN_OKX):
                hb_series[exch] = _extract_hb_exch_1h(
                    exch_groups.get(exch), symbols, col, 5.0, "last", ctx, n_bars
                )

    fr_df = ctx.funding_rate if kind == "native_funding" else None
    fi_df = ctx.funding_interval_hours if kind == "native_funding" else None

    for sym in symbols:
        if sym not in ctx.close.columns:
            continue
        close_arr = pd.to_numeric(ctx.close[sym], errors="coerce").to_numpy(dtype=np.float64)
        sigma_eff, w_raw = _build_vol_arrays(close_arr, bar_open_ts)

        if n_cyc == 0:
            m_cyc = np.empty(0, dtype=np.float64)
            flat_db_cyc = np.empty(0, dtype=bool)
        elif kind in ("coin_usdtm_spread", "negated_spread", "coin_only", "usdtm_contrarian"):
            v_usdtm = hb_series[EXCH_USDT][sym][cyc_idx]
            v_bc = hb_series[EXCH_COIN_BIN][sym][cyc_idx]
            v_byc = hb_series[EXCH_COIN_BYB][sym][cyc_idx]
            v_oc = hb_series[EXCH_COIN_OKX][sym][cyc_idx]
            joint_ok = (
                np.isfinite(v_usdtm)
                & np.isfinite(v_bc)
                & np.isfinite(v_byc)
                & np.isfinite(v_oc)
            )
            safe_bc = np.where(joint_ok, v_bc, 0.0)
            safe_byc = np.where(joint_ok, v_byc, 0.0)
            safe_oc = np.where(joint_ok, v_oc, 0.0)
            coin_med = np.sort(np.vstack([safe_bc, safe_byc, safe_oc]), axis=0)[1]
            if kind == "coin_usdtm_spread":
                raw_val = coin_med - v_usdtm
            elif kind == "negated_spread":
                raw_val = -(coin_med - v_usdtm)
            elif kind == "coin_only":
                raw_val = coin_med
            else:
                raw_val = -v_usdtm
            s_cyc = np.where(joint_ok & (cyc_close_ts >= RAW_START_MS), raw_val, np.nan)
            m_cyc, flat_db_cyc = _smooth_with_deadband(s_cyc, win_l)
        elif kind == "rank_matched_coin_usdtm":
            v_usdtm = hb_series[EXCH_USDT][sym][cyc_idx]
            v_bc = hb_series[EXCH_COIN_BIN][sym][cyc_idx]
            v_byc = hb_series[EXCH_COIN_BYB][sym][cyc_idx]
            v_oc = hb_series[EXCH_COIN_OKX][sym][cyc_idx]
            joint_ok = (
                np.isfinite(v_usdtm)
                & np.isfinite(v_bc)
                & np.isfinite(v_byc)
                & np.isfinite(v_oc)
            )
            safe_bc = np.where(joint_ok, v_bc, 0.0)
            safe_byc = np.where(joint_ok, v_byc, 0.0)
            safe_oc = np.where(joint_ok, v_oc, 0.0)
            coin_med = np.sort(np.vstack([safe_bc, safe_byc, safe_oc]), axis=0)[1]
            mask_ok = joint_ok & (cyc_close_ts >= RAW_START_MS)
            a_cyc = np.where(mask_ok, coin_med, np.nan)
            b_cyc = np.where(mask_ok, v_usdtm, np.nan)
            m_a, flat_a = _smooth_with_deadband(a_cyc, win_l)
            m_b, flat_b = _smooth_with_deadband(b_cyc, win_l)
            r_a = _causal_mid_rank(m_a, RANK_WIN, 15)
            r_b = _causal_mid_rank(m_b, RANK_WIN, 15)
            m_cyc = np.where(np.isfinite(r_a) & np.isfinite(r_b), r_a - r_b, np.nan)
            flat_db_cyc = flat_a & flat_b
        elif kind == "deribit_rank_spread":
            der_1h = hb_series[EXCH_DERIBIT][sym]
            der_8h = np.full(n_cyc, np.nan, dtype=np.float64)
            for c in range(n_cyc):
                t = int(cyc_idx[c])
                lo_ts = bar_close_ts[t] - CYCLE_MS
                hi_ts = bar_close_ts[t] - BAR_MS
                j_start = t - 8 if t >= 8 else 0
                acc = 0.0
                cnt = 0
                for j in range(j_start, t):
                    ts_j = bar_close_ts[j]
                    if ts_j >= lo_ts and ts_j <= hi_ts:
                        vj = der_1h[j]
                        if np.isfinite(vj):
                            acc += float(vj)
                            cnt += 1
                if cnt >= 4:
                    der_8h[c] = acc / float(cnt)
            v_usdtm = hb_series[EXCH_USDT][sym][cyc_idx]
            mask_ok = np.isfinite(der_8h) & np.isfinite(v_usdtm) & (cyc_close_ts >= RAW_START_MS)
            a_cyc = np.where(mask_ok, der_8h, np.nan)
            b_cyc = np.where(mask_ok, v_usdtm, np.nan)
            m_a, flat_a = _smooth_with_deadband(a_cyc, win_l)
            m_b, flat_b = _smooth_with_deadband(b_cyc, win_l)
            r_a = _causal_mid_rank(m_a, RANK_WIN, 15)
            r_b = _causal_mid_rank(m_b, RANK_WIN, 15)
            m_cyc = np.where(np.isfinite(r_a) & np.isfinite(r_b), r_a - r_b, np.nan)
            flat_db_cyc = flat_a & flat_b
        elif kind == "native_funding":
            s_cyc = np.full(n_cyc, np.nan, dtype=np.float64)
            if fr_df is not None and fi_df is not None and sym in fr_df.columns and sym in fi_df.columns:
                fr_s = fr_df[sym]
                fi_s = fi_df[sym]
                fr_notna = pd.notna(fr_s).to_numpy()
                fr_arr = pd.to_numeric(fr_s, errors="coerce").to_numpy(dtype=np.float64)
                fi_arr = pd.to_numeric(fi_s, errors="coerce").to_numpy(dtype=np.float64)
                for c in range(n_cyc):
                    if cyc_close_ts[c] < RAW_START_MS:
                        continue
                    t = int(cyc_idx[c])
                    t_close = bar_close_ts[t]
                    j = t
                    found = False
                    while j >= 0 and (t_close - bar_open_ts[j]) <= DAY_MS:
                        if fr_notna[j]:
                            found = True
                            break
                        j -= 1
                    if found:
                        fv = float(fr_arr[j])
                        iv = float(fi_arr[j])
                        if math.isfinite(fv) and math.isfinite(iv) and iv > 1e-9:
                            rate_8h_pct = fv * 100.0 * (8.0 / iv)
                            if math.isfinite(rate_8h_pct) and abs(rate_8h_pct) <= 5.0:
                                s_cyc[c] = -rate_8h_pct
            m_cyc, flat_db_cyc = _smooth_with_deadband(s_cyc, win_l)
        elif kind == "price_trend_3_20":
            c_cyc = close_arr[cyc_idx]
            c_ok = np.isfinite(c_cyc) & (c_cyc > 0.0)
            lp = np.where(c_ok, np.log(np.where(c_ok, c_cyc, 1.0)), np.nan)
            r_8h = np.full(n_cyc, np.nan, dtype=np.float64)
            if n_cyc >= 2:
                lp_prev = lp[0 : n_cyc - 1]
                lp_curr = lp[1:n_cyc]
                gap_ok = (cyc_close_ts[1:n_cyc] - cyc_close_ts[0 : n_cyc - 1]) == CYCLE_MS
                r_ok = gap_ok & np.isfinite(lp_prev) & np.isfinite(lp_curr)
                r_8h[1:n_cyc] = np.where(r_ok, lp_curr - lp_prev, np.nan)
            m9 = _rolling_mean_curr(lp, 9, 5)
            m60 = _rolling_mean_curr(lp, 60, 30)
            sd60 = _rolling_std_1d(r_8h, 180, 36)
            sd180 = _rolling_std_1d(r_8h, 540, 36)
            both_sd = np.isfinite(sd60) & np.isfinite(sd180)
            sd_eff = np.where(both_sd, np.maximum(sd60, 0.35 * sd180), np.nan)
            denom = sd_eff * SQRT_17
            valid_t = np.isfinite(m9) & np.isfinite(m60) & np.isfinite(denom) & (denom > TIE_EPS)
            safe_denom = np.where(valid_t, denom, 1.0)
            m_cyc = np.where(valid_t, (m9 - m60) / safe_denom, np.nan)
            flat_db_cyc = np.zeros(n_cyc, dtype=bool)
        else:
            c_cyc = close_arr[cyc_idx]
            c_ok = np.isfinite(c_cyc) & (c_cyc > 0.0)
            lp = np.where(c_ok, np.log(np.where(c_ok, c_cyc, 1.0)), np.nan)
            m_cyc = np.full(n_cyc, np.nan, dtype=np.float64)
            for c in range(15, n_cyc):
                if (cyc_close_ts[c] - cyc_close_ts[c - 15]) == 15 * CYCLE_MS:
                    lp_curr = lp[c]
                    lp_prev = lp[c - 15]
                    if np.isfinite(lp_curr) and np.isfinite(lp_prev):
                        m_cyc[c] = lp_curr - lp_prev
            flat_db_cyc = np.zeros(n_cyc, dtype=bool)

        u_low_cyc, u_high_cyc, u_mid_cyc, disp_ok_cyc = _compute_outer_ranks(m_cyc, cyc_close_ts)
        is_cycle_1h = np.zeros(n_bars, dtype=bool)
        u_low_1h = np.full(n_bars, np.nan, dtype=np.float64)
        u_high_1h = np.full(n_bars, np.nan, dtype=np.float64)
        u_mid_1h = np.full(n_bars, np.nan, dtype=np.float64)
        disp_ok_1h = np.zeros(n_bars, dtype=bool)
        flat_db_1h = np.zeros(n_bars, dtype=bool)
        if n_cyc > 0:
            is_cycle_1h[cyc_idx] = True
            u_low_1h[cyc_idx] = u_low_cyc
            u_high_1h[cyc_idx] = u_high_cyc
            u_mid_1h[cyc_idx] = u_mid_cyc
            disp_ok_1h[cyc_idx] = disp_ok_cyc
            flat_db_1h[cyc_idx] = flat_db_cyc

        out[sym] = _run_state_loop(
            close_arr,
            bar_close_ts,
            sigma_eff,
            w_raw,
            is_cycle_1h,
            u_low_1h,
            u_high_1h,
            u_mid_1h,
            disp_ok_1h,
            flat_db_1h,
        )

    return out
