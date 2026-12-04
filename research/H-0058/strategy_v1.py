import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
EXTRA_TIMEFRAMES = []
LEVERAGE = 1.0
DATASETS = [
    "hb_top_trader_positions@binance_perp_coin",
    "hb_top_trader_positions@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "hb_funding_rate@binance_perp_stable",
    "funding",
    "metrics_5m",
]

BAR_MS = 3_600_000
DAY_MS = 86_400_000
CYC_MS = 28_800_000
CHUNK_ROWS = 2_000_000
POS_VENUES = ("binance_perp_coin", "binance_perp_stable")
FUND_VENUES = ("binance_perp_coin", "bybit_perp_coin", "binance_perp_stable")
BASE_RAW_UTC = 1703289600000
BASE_ACTIVE_UTC = 1714521600000
STAT_BASE_PCT = 0.01
FLOOR_P = 0.25
FLOOR_RMS_P = 0.25
VOL_TGT = 0.06
VOL_FLR = 0.15
W_CAP = 0.175


def _make_cfg(
    mode="q_carry", h_pos=4, h_fund=4, delay_d=0, shift_h=7,
    theta_in=0.25, pos_v=(0,), pos_min_v=1, pos_req_coin=True,
    pos_combine="mean", fund_v=(0, 1, 2), fund_min_v=2, fund_req_coin=True,
    fund_col="indicative_funding_rate", fund_anchor="stat_001",
    floor_f=0.005, floor_rms_f=0.50, ret_orth=False, climax_cap=None,
    hold_pos_only=False, post_transform="none"
):
    return {
        "mode": mode, "h_pos": int(h_pos), "h_fund": int(h_fund),
        "delay_d": int(delay_d), "shift_h": int(shift_h),
        "theta_in": float(theta_in), "pos_v": tuple(pos_v),
        "pos_min_v": int(pos_min_v), "pos_req_coin": bool(pos_req_coin),
        "pos_combine": str(pos_combine), "fund_v": tuple(fund_v),
        "fund_min_v": int(fund_min_v), "fund_req_coin": bool(fund_req_coin),
        "fund_col": str(fund_col), "fund_anchor": str(fund_anchor),
        "floor_f": float(floor_f), "floor_rms_f": float(floor_rms_f),
        "ret_orth": bool(ret_orth), "climax_cap": climax_cap,
        "hold_pos_only": bool(hold_pos_only),
        "post_transform": str(post_transform),
    }


PROFILE_CFG = {
    "p01": _make_cfg(),
    "p02": _make_cfg(h_pos=6, h_fund=6),
    "p03": _make_cfg(h_pos=2, h_fund=2),
    "p04": _make_cfg(delay_d=1),
    "p05": _make_cfg(mode="native_twin"),
    "p06": _make_cfg(mode="native_pos_only", theta_in=0.462),
    "p07": _make_cfg(mode="native_global_ls", theta_in=0.462),
    "p08": _make_cfg(mode="kl_trend", theta_in=0.462),
    "p09": _make_cfg(mode="kl_rvol_w180", theta_in=0.462),
    "p10": _make_cfg(mode="native_acct_minus_pos"),
    "p11": _make_cfg(mode="pos_only_hb", theta_in=0.462),
    "p12": _make_cfg(mode="fund_only_hb", theta_in=0.462),
    "p13": _make_cfg(mode="linear_sum_hb", theta_in=0.25),
    "p14": _make_cfg(mode="q2q4_comp"),
    "p15": _make_cfg(h_pos=4, h_fund=2),
    "p16": _make_cfg(fund_v=(2,), fund_min_v=1, fund_req_coin=False),
    "p17": _make_cfg(pos_v=(0, 1), pos_min_v=2, pos_req_coin=True, pos_combine="coin_minus_usdt"),
    "p18": _make_cfg(climax_cap=2.0),
    "p19": _make_cfg(hold_pos_only=True),
    "p20": _make_cfg(fund_col="funding_rate"),
    "p21": _make_cfg(fund_anchor="w90_med", floor_f=0.002, floor_rms_f=0.25),
    "p22": _make_cfg(ret_orth=True),
    "p23": _make_cfg(pos_v=(0, 1), pos_min_v=1, pos_req_coin=True, pos_combine="mean"),
    "p24": _make_cfg(pos_v=(1,), pos_min_v=1, pos_req_coin=False),
    "p25": _make_cfg(fund_min_v=3),
    "p26": _make_cfg(post_transform="negate"),
    "p27": _make_cfg(shift_h=4),
    "p28": _make_cfg(shift_h=0),
    "p29": _make_cfg(post_transform="long_only"),
    "p30": _make_cfg(post_transform="short_only"),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if bool(np.any(pd.isna(idx))):
        raise ValueError("Missing timestamp in index")
    if pd.api.types.is_integer_dtype(idx):
        vals = np.asarray(idx, dtype=np.int64)
        return vals // 1_000_000 if int(np.max(np.abs(vals))) > 10**14 else vals
    dt = pd.to_datetime(idx, utc=True)
    if bool(np.any(pd.isna(dt))):
        raise ValueError("NaT after UTC conversion")
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    return np.asarray((dt - epoch) // pd.Timedelta(milliseconds=1), dtype=np.int64)


def _factorize_map(series, allowed_dict):
    codes, uniques = pd.factorize(series, sort=False)
    codes = np.asarray(codes)
    out = np.full(len(codes), -1, dtype=np.int8)
    if len(uniques) == 0:
        return out
    lut = np.full(len(uniques), -1, dtype=np.int8)
    for i, u in enumerate(uniques):
        if pd.isna(u):
            continue
        k = str(u).strip()
        if k in allowed_dict:
            lut[i] = allowed_dict[k]
    ok = codes >= 0
    if np.any(ok):
        out[ok] = lut[codes[ok]]
    return out


def _dedup_keep_last_av_ts(av, ts):
    n = len(av)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_mono = bool(np.all((av[1:] > av[:-1]) | ((av[1:] == av[:-1]) & (ts[1:] >= ts[:-1]))))
    order = np.arange(n, dtype=np.int64) if is_mono else np.lexsort((ts, av))
    av_s = av[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = av_s[:-1] != av_s[1:]
    keep[-1] = True
    return order[keep]


def _winsor_mad_scale(x, floor_val):
    fin = x[np.isfinite(x)]
    n = len(fin)
    if n == 0:
        return float(floor_val)
    med = float(np.median(fin))
    mad_sc = 1.4826 * float(np.median(np.abs(fin - med)))
    if n >= 2:
        q05, q95 = np.percentile(fin, [5.0, 95.0])
        sd_w = float(np.std(np.clip(fin, q05, q95), ddof=1))
    else:
        sd_w = 0.0
    return max(mad_sc, 0.5 * sd_w, float(floor_val))


def _winsor_abs_scale(dx, floor_val):
    fin = dx[np.isfinite(dx)]
    n = len(fin)
    if n == 0:
        return float(floor_val)
    mad0 = 1.4826 * float(np.median(np.abs(fin)))
    if n >= 2:
        q05, q95 = np.percentile(fin, [5.0, 95.0])
        sd_w = float(np.std(np.clip(fin, q05, q95), ddof=1))
    else:
        sd_w = 0.0
    return max(mad0, 0.5 * sd_w, float(floor_val))


def _ema_clip_free(x, close_ms, mean_start_ms, h_days):
    n = len(x)
    k_len = 3 * h_days + 1
    kern = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(h_days))
    w_tot = float(np.sum(kern))
    fin = np.isfinite(x)
    xv = np.where(fin, x, 0.0)
    num = np.convolve(xv, kern, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), kern, mode="full")[:n]
    out = np.full(n, np.nan, dtype=np.float64)
    ok = fin & (den >= 0.5 * w_tot) & (close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(mask_bool, close_ms, mean_start_ms, h_days):
    n = len(mask_bool)
    k_len = 3 * h_days + 1
    kern = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(h_days))
    w_tot = float(np.sum(kern))
    den = np.convolve(mask_bool.astype(np.float64), kern, mode="full")[:n]
    return mask_bool & (den >= 0.5 * w_tot) & (close_ms >= mean_start_ms)


def _quarantine_pos_3of4(out, frz):
    n_sym, n_ex, n_days = out.shape
    for si in range(n_sym):
        for ei in range(n_ex):
            raw_copy = out[si, ei].copy()
            for di in range(n_days):
                if not np.isfinite(raw_copy[di]):
                    continue
                sl = raw_copy[max(0, di - 3): di + 1]
                fin = sl[np.isfinite(sl)]
                if len(fin) >= 3 and float(np.ptp(fin)) <= 1e-12:
                    frz[si, ei, di] = True
                    out[si, ei, di] = np.nan


def _quarantine_fund_4of5(out):
    frz = np.zeros(out.shape, dtype=bool)
    n_sym, n_ex, n_days = out.shape
    for si in range(n_sym):
        for ei in range(n_ex):
            raw_copy = out[si, ei].copy()
            for di in range(n_days):
                if not np.isfinite(raw_copy[di]):
                    continue
                sl = raw_copy[max(0, di - 4): di + 1]
                fin = sl[np.isfinite(sl)]
                if len(fin) >= 4 and float(np.ptp(fin)) <= 1e-12:
                    v0 = float(fin[-1])
                    if abs(v0 - STAT_BASE_PCT) > 5e-4 and abs(v0) > 5e-4:
                        frz[si, ei, di] = True
                        out[si, ei, di] = np.nan
    return frz


def _build_calendar_grids(close_df, shift_h):
    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(shift_h) * BAR_MS
    h_start = int(bar_close_ms[0])
    h_end = int(bar_close_ms[-1])
    n_h = int((h_end - h_start) // BAR_MS) + 1
    h_idx_of_bar = ((bar_close_ms - h_start) // BAR_MS).astype(np.int64)
    px_h = np.full((2, n_h), np.nan, dtype=np.float64)
    for si, sym in enumerate(SYMBOLS):
        raw_c = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        raw_c = np.where(np.isfinite(raw_c) & (raw_c > 0.0), raw_c, np.nan)
        px_h[si, h_idx_of_bar] = raw_c
    r_1h = np.full((2, n_h), np.nan, dtype=np.float64)
    valid_pair = np.isfinite(px_h[:, 1:]) & np.isfinite(px_h[:, :-1])
    lr = np.full((2, n_h - 1), np.nan, dtype=np.float64)
    lr[valid_pair] = np.log(px_h[:, 1:][valid_pair] / px_h[:, :-1][valid_pair])
    lr = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
    r_1h[:, 1:] = lr

    sigma_eff_h = np.full((2, n_h), np.nan, dtype=np.float64)
    ann = np.sqrt(8760.0)
    for si in range(2):
        r_s = pd.Series(r_1h[si])
        s2 = r_s.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ann
        s20 = r_s.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann
        ok_v = np.isfinite(s2) & np.isfinite(s20)
        sigma_eff_h[si, ok_v] = np.maximum(s2[ok_v], s20[ok_v])

    cid_bars = (bar_close_ms - shift_ms - 1) // DAY_MS + 1
    cid_min = int(cid_bars[0])
    cid_max = int(cid_bars[-1])
    n_days = cid_max - cid_min + 1
    day_close_ms = (np.arange(cid_min, cid_max + 1, dtype=np.int64) * DAY_MS) + shift_ms
    day_start_ms = day_close_ms - DAY_MS
    close_bar_pos = np.full(n_days, -1, dtype=np.int64)
    is_day_close_bar = ((bar_close_ms - shift_ms) % DAY_MS == 0)
    d_of_bar = cid_bars - cid_min
    close_pos_idx = np.flatnonzero(is_day_close_bar)
    close_bar_pos[d_of_bar[close_pos_idx]] = close_pos_idx
    day_has_close = close_bar_pos >= 0

    px_day = np.full((2, n_days), np.nan, dtype=np.float64)
    ok_d = np.flatnonzero(day_has_close)
    for si in range(2):
        px_day[si, ok_d] = px_h[si, h_idx_of_bar[close_bar_pos[ok_d]]]

    r_1d = np.full((2, n_days), np.nan, dtype=np.float64)
    rv_1d = np.full((2, n_days), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_days), dtype=bool)
    for si in range(2):
        vp = np.isfinite(px_day[si, 1:]) & np.isfinite(px_day[si, :-1])
        ld = np.full(n_days - 1, np.nan, dtype=np.float64)
        ld[vp] = np.log(px_day[si, 1:][vp] / px_day[si, :-1][vp])
        r_1d[si, 1:] = np.where(np.isfinite(ld) & (np.abs(ld) <= 1.0), ld, np.nan)
        for d in ok_d:
            hc = int(h_idx_of_bar[close_bar_pos[d]])
            lo = max(0, hc - 23)
            sl = r_1h[si, lo: hc + 1]
            fin = sl[np.isfinite(sl)]
            if len(fin) >= 12:
                msq = float(np.mean(fin * fin))
                if msq <= 1e-24:
                    rv_frz[si, d] = True
                else:
                    rv_1d[si, d] = 0.5 * np.log(msq)

    return {
        "bar_close_ms": bar_close_ms, "n_bars": n_bars, "shift_ms": shift_ms,
        "h_idx_of_bar": h_idx_of_bar, "px_h": px_h, "sigma_eff_h": sigma_eff_h,
        "cid_min": cid_min, "n_days": n_days, "day_close_ms": day_close_ms,
        "day_start_ms": day_start_ms, "close_bar_pos": close_bar_pos,
        "day_has_close": day_has_close, "d_of_bar": d_of_bar, "r_1d": r_1d,
        "rv_1d": rv_1d, "rv_frz": rv_frz, "is_day_close_bar": is_day_close_bar,
    }


def _ingest_hb_top_pos(ctx, g, raw_start_ms, active_pos_v):
    n_days = g["n_days"]
    out = np.full((2, 2, n_days), np.nan, dtype=np.float64)
    frz = np.zeros((2, 2, n_days), dtype=bool)
    corrupt = np.zeros((2, 2, n_days), dtype=bool)
    raw_df = ctx.hyblock("hb_top_trader_positions")
    if raw_df is None or len(raw_df) == 0:
        return out, frz

    bar_close_ms = g["bar_close_ms"]
    max_close_ms = int(bar_close_ms[-1])
    shift_ms = g["shift_ms"]
    cid_min = g["cid_min"]
    day_has_close = g["day_has_close"]
    day_close_ms = g["day_close_ms"]
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {POS_VENUES[e]: e for e in active_pos_v}
    var_map = {"native": 0}
    buckets = [[[] for _ in range(2)] for _ in range(2)]

    n_rows = len(raw_df)
    for start in range(0, n_rows, CHUNK_ROWS):
        ch = raw_df.iloc[start: min(start + CHUNK_ROWS, n_rows)]
        s_arr = _factorize_map(ch["symbol"], sym_map)
        e_arr = _factorize_map(ch["exchange"], ex_map)
        v_arr = _factorize_map(ch["variant"], var_map)
        keep = (s_arr >= 0) & (e_arr >= 0) & (v_arr == 0)
        if not np.any(keep):
            continue
        sub = ch.iloc[np.flatnonzero(keep)]
        s_k = s_arr[keep]
        e_k = e_arr[keep]
        av = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype=np.float64)
        ts = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype=np.float64)
        t_ok = np.isfinite(av) & np.isfinite(ts) & (av > 0) & (av <= max_close_ms) & (av >= ts)
        if not np.any(t_ok):
            continue
        av_i = av[t_ok].astype(np.int64)
        ts_i = ts[t_ok].astype(np.int64)
        s_k = s_k[t_ok]
        e_k = e_k[t_ok]
        sub_t = sub.iloc[np.flatnonzero(t_ok)]

        pos = np.searchsorted(bar_close_ms, av_i, side="left")
        in_rng = pos < len(bar_close_ms)
        if not np.any(in_rng):
            continue
        pos = pos[in_rng]
        av_i = av_i[in_rng]
        ts_i = ts_i[in_rng]
        s_k = s_k[in_rng]
        e_k = e_k[in_rng]
        sub_t = sub_t.iloc[np.flatnonzero(in_rng)]

        cid_av = (av_i - shift_ms - 1) // DAY_MS + 1
        cid_bar = (bar_close_ms[pos] - shift_ms - 1) // DAY_MS + 1
        d_idx = cid_av - cid_min
        align_ok = (cid_av == cid_bar) & (d_idx >= 0) & (d_idx < n_days)
        if not np.any(align_ok):
            continue
        d_c = np.clip(d_idx, 0, n_days - 1)
        align_ok = align_ok & day_has_close[d_c] & (day_close_ms[d_c] >= raw_start_ms)
        if not np.any(align_ok):
            continue
        av_i = av_i[align_ok]
        ts_i = ts_i[align_ok]
        d_idx = d_idx[align_ok].astype(np.int32)
        s_k = s_k[align_ok]
        e_k = e_k[align_ok]
        sub_a = sub_t.iloc[np.flatnonzero(align_ok)]

        bad_row = np.zeros(len(sub_a), dtype=bool)
        cols_num = {}
        for cname in ("long_pct", "short_pct", "ls_ratio"):
            raw_col = sub_a[cname]
            nn = raw_col.notna().to_numpy(dtype=bool)
            num = pd.to_numeric(raw_col, errors="coerce").to_numpy(dtype=np.float64)
            bad = (nn & (~np.isfinite(num))) | (np.isfinite(num) & (num < 0.0))
            if cname != "ls_ratio":
                bad = bad | (np.isfinite(num) & (num > 100.5))
            bad_row = bad_row | bad
            cols_num[cname] = num
        if np.any(bad_row):
            b_pos = np.flatnonzero(bad_row)
            corrupt[s_k[b_pos], e_k[b_pos], d_idx[b_pos]] = True
        for si in range(2):
            for ei in active_pos_v:
                m = (s_k == si) & (e_k == ei)
                if np.any(m):
                    buckets[si][ei].append((
                        av_i[m], ts_i[m], d_idx[m],
                        cols_num["long_pct"][m], cols_num["short_pct"][m], cols_num["ls_ratio"][m],
                    ))
    del raw_df

    for si in range(2):
        for ei in active_pos_v:
            parts = buckets[si][ei]
            if not parts:
                continue
            av_all = np.concatenate([p[0] for p in parts])
            ts_all = np.concatenate([p[1] for p in parts])
            d_all = np.concatenate([p[2] for p in parts])
            lp_all = np.concatenate([p[3] for p in parts])
            sp_all = np.concatenate([p[4] for p in parts])
            lr_all = np.concatenate([p[5] for p in parts])
            parts.clear()

            keep_idx = _dedup_keep_last_av_ts(av_all, ts_all)
            av_all = av_all[keep_idx]
            ts_all = ts_all[keep_idx]
            d_all = d_all[keep_idx]
            lp_all = lp_all[keep_idx]
            sp_all = sp_all[keep_idx]
            lr_all = lr_all[keep_idx]

            non_blank = np.isfinite(lp_all) | np.isfinite(sp_all) | np.isfinite(lr_all)
            if not np.any(non_blank):
                continue
            av_nb = av_all[non_blank]
            ts_nb = ts_all[non_blank]
            d_nb = d_all[non_blank]
            lp_nb = lp_all[non_blank]
            sp_nb = sp_all[non_blank]
            lr_nb = lr_all[non_blank]

            s_pct = lp_nb + sp_nb
            m100 = np.isfinite(lp_nb) & np.isfinite(sp_nb) & (s_pct >= 98.5) & (s_pct <= 101.5)
            m01 = (~m100) & np.isfinite(lp_nb) & np.isfinite(sp_nb) & (s_pct >= 0.985) & (s_pct <= 1.015)
            mlr = (~m100) & (~m01) & np.isfinite(lr_nb) & (lr_nb > 0.0) & (lr_nb <= 1000.0)
            p_val = np.full(len(av_nb), np.nan, dtype=np.float64)
            p_val[m100] = np.clip(lp_nb[m100], 0.0, 100.0)
            p_val[m01] = np.clip(100.0 * lp_nb[m01], 0.0, 100.0)
            p_val[mlr] = 100.0 * lr_nb[mlr] / (1.0 + lr_nb[mlr])
            v_ok = np.isfinite(p_val)

            nb_cnt = np.bincount(d_nb, minlength=n_days)
            anom_cnt = np.bincount(d_nb[~v_ok], minlength=n_days)
            if not np.any(v_ok):
                continue
            av_v = av_nb[v_ok]
            ts_v = ts_nb[v_ok]
            d_v = d_nb[v_ok]
            p_v = p_val[v_ok]

            b5 = ts_v // 300_000
            ord5 = np.lexsort((ts_v, av_v, b5, d_v))
            d_s = d_v[ord5]
            b5_s = b5[ord5]
            p_s = p_v[ord5]
            k5 = np.empty(len(ord5), dtype=bool)
            k5[:-1] = (d_s[:-1] != d_s[1:]) | (b5_s[:-1] != b5_s[1:])
            k5[-1] = True
            d_u = d_s[k5]
            p_u = p_s[k5]
            splits = np.flatnonzero(np.diff(d_u)) + 1
            starts = np.concatenate(([0], splits))
            ends = np.concatenate((splits, [len(d_u)]))
            for a, b in zip(starts, ends):
                di = int(d_u[a])
                if corrupt[si, ei, di]:
                    continue
                if nb_cnt[di] > 0 and anom_cnt[di] > 0.10 * nb_cnt[di]:
                    continue
                seg = p_u[a:b]
                if len(seg) < 48:
                    continue
                if float(np.ptp(seg)) <= 1e-12:
                    frz[si, ei, di] = True
                else:
                    out[si, ei, di] = float(np.median(seg))

    _quarantine_pos_3of4(out, frz)
    return out, frz


def _ingest_hb_funding(ctx, g, raw_start_ms, fund_col, active_fund_v):
    n_days = g["n_days"]
    out = np.full((2, 3, n_days), np.nan, dtype=np.float64)
    corrupt_day = np.zeros((2, 3, n_days), dtype=bool)
    raw_df = ctx.hyblock("hb_funding_rate")
    if raw_df is None or len(raw_df) == 0:
        return out, np.zeros(out.shape, dtype=bool)

    bar_close_ms = g["bar_close_ms"]
    max_close_ms = int(bar_close_ms[-1])
    shift_ms = g["shift_ms"]
    cid_min = g["cid_min"]
    day_has_close = g["day_has_close"]
    day_close_ms = g["day_close_ms"]
    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ex_map = {FUND_VENUES[e]: e for e in active_fund_v}
    var_map = {"native": 0}
    buckets = [[[] for _ in range(3)] for _ in range(2)]
    is_ind = (fund_col == "indicative_funding_rate")

    n_rows = len(raw_df)
    for start in range(0, n_rows, CHUNK_ROWS):
        ch = raw_df.iloc[start: min(start + CHUNK_ROWS, n_rows)]
        s_arr = _factorize_map(ch["symbol"], sym_map)
        e_arr = _factorize_map(ch["exchange"], ex_map)
        v_arr = _factorize_map(ch["variant"], var_map)
        keep = (s_arr >= 0) & (e_arr >= 0) & (v_arr == 0)
        if not np.any(keep):
            continue
        sub = ch.iloc[np.flatnonzero(keep)]
        s_k = s_arr[keep]
        e_k = e_arr[keep]
        av = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype=np.float64)
        ts = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype=np.float64)
        t_ok = np.isfinite(av) & np.isfinite(ts) & (av > 0) & (av <= max_close_ms) & (av >= ts)
        if not np.any(t_ok):
            continue
        av_i = av[t_ok].astype(np.int64)
        ts_i = ts[t_ok].astype(np.int64)
        s_k = s_k[t_ok]
        e_k = e_k[t_ok]
        sub_t = sub.iloc[np.flatnonzero(t_ok)]

        mod_cyc = (av_i - 1) % CYC_MS
        if is_ind:
            win_ok = (mod_cyc >= 21_600_000) & (mod_cyc < 25_200_000)
        else:
            win_ok = (mod_cyc >= BAR_MS) & (mod_cyc < 2 * BAR_MS)
        if not np.any(win_ok):
            continue
        av_i = av_i[win_ok]
        ts_i = ts_i[win_ok]
        s_k = s_k[win_ok]
        e_k = e_k[win_ok]
        sub_t = sub_t.iloc[np.flatnonzero(win_ok)]

        pos = np.searchsorted(bar_close_ms, av_i, side="left")
        in_rng = pos < len(bar_close_ms)
        if not np.any(in_rng):
            continue
        pos = pos[in_rng]
        av_i = av_i[in_rng]
        ts_i = ts_i[in_rng]
        s_k = s_k[in_rng]
        e_k = e_k[in_rng]
        sub_t = sub_t.iloc[np.flatnonzero(in_rng)]

        cid_av = (av_i - shift_ms - 1) // DAY_MS + 1
        cid_bar = (bar_close_ms[pos] - shift_ms - 1) // DAY_MS + 1
        d_idx = cid_av - cid_min
        align_ok = (cid_av == cid_bar) & (d_idx >= 0) & (d_idx < n_days)
        if not np.any(align_ok):
            continue
        d_c = np.clip(d_idx, 0, n_days - 1)
        align_ok = align_ok & day_has_close[d_c] & (day_close_ms[d_c] >= raw_start_ms)
        if not np.any(align_ok):
            continue
        av_i = av_i[align_ok]
        ts_i = ts_i[align_ok]
        d_idx = d_idx[align_ok].astype(np.int32)
        s_k = s_k[align_ok]
        e_k = e_k[align_ok]
        sub_a = sub_t.iloc[np.flatnonzero(align_ok)]
        cyc_id = (av_i - 1) // CYC_MS

        raw_col = sub_a[fund_col]
        nn = raw_col.notna().to_numpy(dtype=bool)
        val = pd.to_numeric(raw_col, errors="coerce").to_numpy(dtype=np.float64)
        bad = (nn & (~np.isfinite(val))) | (np.isfinite(val) & (np.abs(val) > 5.0))
        if np.any(bad):
            b_pos = np.flatnonzero(bad)
            corrupt_day[s_k[b_pos], e_k[b_pos], d_idx[b_pos]] = True
        for si in range(2):
            for ei in active_fund_v:
                m = (s_k == si) & (e_k == ei)
                if np.any(m):
                    buckets[si][ei].append((av_i[m], ts_i[m], d_idx[m], cyc_id[m], val[m]))
    del raw_df

    for si in range(2):
        for ei in active_fund_v:
            parts = buckets[si][ei]
            if not parts:
                continue
            av_all = np.concatenate([p[0] for p in parts])
            ts_all = np.concatenate([p[1] for p in parts])
            d_all = np.concatenate([p[2] for p in parts])
            c_all = np.concatenate([p[3] for p in parts])
            v_all = np.concatenate([p[4] for p in parts])
            parts.clear()

            keep_idx = _dedup_keep_last_av_ts(av_all, ts_all)
            av_all = av_all[keep_idx]
            ts_all = ts_all[keep_idx]
            d_all = d_all[keep_idx]
            c_all = c_all[keep_idx]
            v_all = v_all[keep_idx]

            fin = np.isfinite(v_all)
            if not np.any(fin):
                continue
            av_f = av_all[fin]
            ts_f = ts_all[fin]
            d_f = d_all[fin]
            c_f = c_all[fin]
            v_f = v_all[fin]
            ord_c = np.lexsort((ts_f, av_f, c_f, d_f))
            d_s = d_f[ord_c]
            c_s = c_f[ord_c]
            v_s = v_f[ord_c]
            splits = np.flatnonzero((d_s[1:] != d_s[:-1]) | (c_s[1:] != c_s[:-1])) + 1
            starts = np.concatenate(([0], splits))
            ends = np.concatenate((splits, [len(d_s)]))
            day_vals = {}
            for a, b in zip(starts, ends):
                di = int(d_s[a])
                if corrupt_day[si, ei, di]:
                    continue
                seg = v_s[a:b]
                if is_ind:
                    if len(seg) < 10:
                        continue
                    f_c = float(np.median(seg))
                else:
                    if len(seg) < 1:
                        continue
                    f_c = float(seg[-1])
                day_vals.setdefault(di, []).append(f_c)
            for di, lst in day_vals.items():
                if len(lst) >= 2:
                    out[si, ei, di] = float(np.mean(lst))

    frz = _quarantine_fund_4of5(out)
    return out, frz


def _ingest_native_funding(ctx, close_df, g, raw_start_ms):
    n_days = g["n_days"]
    out = np.full((2, 1, n_days), np.nan, dtype=np.float64)
    fr_raw = ctx.funding_rate
    fi_raw = ctx.funding_interval_hours
    if fr_raw is None:
        return out, np.zeros(out.shape, dtype=bool)
    fr_df = fr_raw.reindex(close_df.index)
    fi_df = fi_raw.reindex(close_df.index) if fi_raw is not None else None
    bar_close_ms = g["bar_close_ms"]
    d_of_bar = g["d_of_bar"]
    day_has_close = g["day_has_close"]
    day_close_ms = g["day_close_ms"]
    is_post_settle = ((bar_close_ms % CYC_MS) == BAR_MS)
    pos_ps = np.flatnonzero(is_post_settle)
    for si, sym in enumerate(SYMBOLS):
        if sym not in fr_df.columns:
            continue
        r_ser = fr_df[sym]
        r_nn = r_ser.notna().to_numpy(dtype=bool)
        r_arr = pd.to_numeric(r_ser, errors="coerce").to_numpy(dtype=np.float64)
        if fi_df is not None and sym in fi_df.columns:
            i_ser = fi_df[sym]
            i_nn = i_ser.notna().to_numpy(dtype=bool)
            i_arr = pd.to_numeric(i_ser, errors="coerce").to_numpy(dtype=np.float64)
        else:
            i_nn = np.zeros(len(r_arr), dtype=bool)
            i_arr = np.full(len(r_arr), 8.0, dtype=np.float64)

        corrupt_d = np.zeros(n_days, dtype=bool)
        day_vals = {}
        for p in pos_ps:
            di = int(d_of_bar[p])
            if di < 0 or di >= n_days or not day_has_close[di] or day_close_ms[di] < raw_start_ms:
                continue
            if r_nn[p] and (not np.isfinite(r_arr[p])):
                corrupt_d[di] = True
                continue
            if i_nn[p] and ((not np.isfinite(i_arr[p])) or i_arr[p] <= 0.0 or i_arr[p] > 24.0):
                corrupt_d[di] = True
                continue
            if not np.isfinite(r_arr[p]):
                continue
            iv = float(i_arr[p]) if i_nn[p] else 8.0
            val_pct = float(r_arr[p]) * 100.0 * (8.0 / iv)
            if abs(val_pct) > 5.0:
                corrupt_d[di] = True
                continue
            day_vals.setdefault(di, []).append(val_pct)
        for di, lst in day_vals.items():
            if (not corrupt_d[di]) and len(lst) >= 2:
                out[si, 0, di] = float(np.mean(lst))

    frz = _quarantine_fund_4of5(out)
    return out, frz


def _ingest_metrics_5m(ctx, close_df, g, col_name, raw_start_ms):
    n_days = g["n_days"]
    out = np.full((2, 1, n_days), np.nan, dtype=np.float64)
    frz = np.zeros((2, 1, n_days), dtype=bool)
    m_raw = ctx.metric(col_name)
    if m_raw is None:
        return out, frz
    m_df = m_raw.reindex(close_df.index)
    bar_close_ms = g["bar_close_ms"]
    day_has_close = g["day_has_close"]
    day_close_ms = g["day_close_ms"]
    day_start_ms = g["day_start_ms"]
    for si, sym in enumerate(SYMBOLS):
        if sym not in m_df.columns:
            continue
        raw_s = m_df[sym]
        nn = raw_s.notna().to_numpy(dtype=bool)
        num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64)
        bad = (nn & (~np.isfinite(num))) | (np.isfinite(num) & ((num < 0.0) | (num > 1000.0)))
        zero_m = np.isfinite(num) & (num == 0.0)
        ok = np.isfinite(num) & (num > 0.0) & (num <= 1000.0)
        pct = np.full(len(num), np.nan, dtype=np.float64)
        pct[ok] = 100.0 * num[ok] / (1.0 + num[ok])

        for di in np.flatnonzero(day_has_close):
            if day_close_ms[di] < raw_start_ms:
                continue
            lo = int(np.searchsorted(bar_close_ms, day_start_ms[di], side="right"))
            hi = int(np.searchsorted(bar_close_ms, day_close_ms[di], side="right"))
            if lo >= hi or np.any(bad[lo:hi]):
                continue
            nb = int(np.sum(nn[lo:hi]))
            if nb > 0 and int(np.sum(zero_m[lo:hi])) > 0.10 * nb:
                continue
            seg = pct[lo:hi]
            fin = seg[np.isfinite(seg)]
            if len(fin) < 6:
                continue
            lo36 = int(np.searchsorted(bar_close_ms, day_close_ms[di] - 36 * BAR_MS, side="right"))
            seg36 = pct[lo36:hi]
            fin36 = seg36[np.isfinite(seg36)]
            if float(np.ptp(fin)) <= 1e-12 or (len(fin36) >= 6 and len(np.unique(np.round(fin36, 10))) < 3):
                frz[si, 0, di] = True
            else:
                out[si, 0, di] = float(np.median(fin))

    _quarantine_pos_3of4(out, frz)
    return out, frz


def _subsets_desc(venues, min_v, req_coin, coin_set):
    res = []
    n = len(venues)
    for mask in range((1 << n) - 1, 0, -1):
        sub = tuple(venues[i] for i in range(n) if (mask >> i) & 1)
        if len(sub) < min_v:
            continue
        if req_coin and not any(v in coin_set for v in sub):
            continue
        res.append(sub)
    res.sort(key=lambda t: (-len(t), t))
    return res


def _eval_ret_ext(r_arr, eval_d, h, day_close_ms, mean_start_ms):
    w0 = eval_d - 89
    we0 = w0 - 3 * h
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, None
    raw_ext = r_arr[we0: eval_d + 1]
    hd_ext = np.isfinite(raw_ext)
    er = _ema_reach(hd_ext, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
    if (not hd_ext[-1]) or int(np.sum(hd_ext[-90:])) < 45 or (not er[-1]) or int(np.sum(er[-90:])) < 45:
        return False, False, None
    sl4 = r_arr[max(0, eval_d - 3): eval_d + 1]
    f4 = sl4[np.isfinite(sl4)]
    if len(f4) >= 3 and float(np.ptp(f4)) <= 1e-12:
        return True, True, None
    raw_90 = raw_ext[-90:]
    fin_90 = raw_90[np.isfinite(raw_90)]
    sd_r = float(np.std(fin_90, ddof=1))
    if sd_r <= 1e-12:
        return True, True, None
    sc_r = max(1.4826 * float(np.median(np.abs(fin_90))), 0.5 * sd_r)
    if (not np.isfinite(sc_r)) or sc_r <= 1e-12:
        return True, True, None
    u_ext = np.where(hd_ext, np.tanh(raw_ext / (2.0 * sc_r)), np.nan)
    m_ext = _ema_clip_free(u_ext, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
    m_90 = m_ext[-90:]
    fin_m = m_90[np.isfinite(m_90)]
    if (not np.isfinite(m_90[-1])) or len(fin_m) < 45:
        return False, False, None
    if float(np.std(fin_m, ddof=1)) <= 1e-9:
        return True, True, None
    return True, False, m_ext


def _eval_pos_axis(
    p_arr, frz_arr, eval_d, cfg, day_close_ms, mean_start_ms,
    ret_orth=False, r_arr=None, r_valid=True, r_flat=False, m_r_ext=None, sign_p=-1.0
):
    h = int(cfg["h_pos"])
    w0 = eval_d - 89
    we0 = w0 - 3 * h
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan, np.nan
    if ret_orth and (not r_valid):
        return False, False, np.nan, np.nan
    subs = _subsets_desc(cfg["pos_v"], cfg["pos_min_v"], cfg["pos_req_coin"], {0})
    wd_ok = False
    for sub in subs:
        hd_cm = np.ones(eval_d - we0 + 1, dtype=bool)
        for v in sub:
            hd_cm = hd_cm & (np.isfinite(p_arr[v, we0: eval_d + 1]) | frz_arr[v, we0: eval_d + 1])
        if ret_orth:
            hd_cm = hd_cm & np.isfinite(r_arr[we0: eval_d + 1])
        if (not hd_cm[-1]) or int(np.sum(hd_cm[-90:])) < 45:
            continue
        er = _ema_reach(hd_cm, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
        if er[-1] and int(np.sum(er[-90:])) >= 45:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan, np.nan
    if ret_orth and (r_flat or m_r_ext is None):
        return True, True, np.nan, np.nan

    for sub in subs:
        lv_ok = True
        cm_ext = np.ones(eval_d - we0 + 1, dtype=bool)
        for v in sub:
            if frz_arr[v, eval_d] or (not np.isfinite(p_arr[v, eval_d])):
                lv_ok = False
                break
            cm_ext = cm_ext & np.isfinite(p_arr[v, we0: eval_d + 1]) & (~frz_arr[v, we0: eval_d + 1])
        if not lv_ok:
            continue
        cm_r = cm_ext[-90:]
        if (not cm_r[-1]) or int(np.sum(cm_r)) < 45:
            continue
        u_list = []
        v_valid = True
        for v in sub:
            raw_ext = p_arr[v, we0: eval_d + 1]
            raw_cm = raw_ext[-90:][cm_r]
            if float(np.std(raw_cm, ddof=1)) <= 1e-6:
                v_valid = False
                break
            med_v = float(np.median(raw_cm))
            sc_v = _winsor_mad_scale(raw_cm, FLOOR_P)
            u_v = np.where(cm_ext, 3.0 * np.tanh(sign_p * (raw_ext - med_v) / (3.0 * sc_v)), np.nan)
            u_list.append(u_v)
        if not v_valid:
            continue
        if cfg["pos_combine"] == "coin_minus_usdt" and len(u_list) == 2:
            u_bar = 0.5 * (u_list[0] - u_list[1])
        else:
            u_bar = np.mean(np.vstack(u_list), axis=0)
        if float(np.std(u_bar[-90:][cm_r], ddof=1)) <= 1e-6:
            continue
        m_ext = _ema_clip_free(u_bar, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
        m_90 = m_ext[-90:]
        cm_m = np.isfinite(m_90)
        if ret_orth:
            cm_m = cm_m & np.isfinite(m_r_ext[-90:])
        if (not cm_m[-1]) or int(np.sum(cm_m)) < 45:
            continue
        y_cm = m_90[cm_m]
        if ret_orth:
            x_cm = m_r_ext[-90:][cm_m]
            denom_x = float(np.sum(x_cm * x_cm))
            if denom_x <= 1e-12:
                continue
            b_ols = float(np.sum(y_cm * x_cm)) / denom_x
            y_cm = y_cm - b_ols * x_cm
        if float(np.std(y_cm, ddof=1)) <= 1e-6:
            continue
        rms_p = float(np.sqrt(np.mean(y_cm * y_cm)))
        z_p = float(y_cm[-1]) / max(rms_p, FLOOR_RMS_P)
        phi_p = float(np.tanh(z_p / 2.0))
        return True, False, phi_p, z_p
    return True, True, np.nan, np.nan


def _eval_fund_axis(
    f_arr, f_frz, eval_d, cfg, day_close_ms, mean_start_ms,
    ret_orth=False, r_arr=None, r_valid=True, r_flat=False, m_r_ext=None
):
    h = int(cfg["h_fund"])
    w0 = eval_d - 89
    we0 = w0 - 3 * h
    if eval_d < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan, np.nan
    if ret_orth and (not r_valid):
        return False, False, np.nan, np.nan
    subs = _subsets_desc(cfg["fund_v"], cfg["fund_min_v"], cfg["fund_req_coin"], {0, 1})
    wd_ok = False
    for sub in subs:
        hd_cm = np.ones(eval_d - we0 + 1, dtype=bool)
        for v in sub:
            hd_cm = hd_cm & (np.isfinite(f_arr[v, we0: eval_d + 1]) | f_frz[v, we0: eval_d + 1])
        if ret_orth:
            hd_cm = hd_cm & np.isfinite(r_arr[we0: eval_d + 1])
        if (not hd_cm[-1]) or int(np.sum(hd_cm[-90:])) < 45:
            continue
        er = _ema_reach(hd_cm, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
        if er[-1] and int(np.sum(er[-90:])) >= 45:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan, np.nan
    if ret_orth and (r_flat or m_r_ext is None):
        return True, True, np.nan, np.nan

    use_stat = (cfg["fund_anchor"] == "stat_001")
    fl_f = float(cfg["floor_f"])
    fl_rms = float(cfg["floor_rms_f"])
    for sub in subs:
        lv_ok = True
        cm_ext = np.ones(eval_d - we0 + 1, dtype=bool)
        for v in sub:
            if f_frz[v, eval_d] or (not np.isfinite(f_arr[v, eval_d])):
                lv_ok = False
                break
            cm_ext = cm_ext & np.isfinite(f_arr[v, we0: eval_d + 1]) & (~f_frz[v, we0: eval_d + 1])
        if not lv_ok:
            continue
        cm_r = cm_ext[-90:]
        if (not cm_r[-1]) or int(np.sum(cm_r)) < 45:
            continue
        u_list = []
        for v in sub:
            raw_ext = f_arr[v, we0: eval_d + 1]
            raw_cm = raw_ext[-90:][cm_r]
            if use_stat:
                ref_v = STAT_BASE_PCT
                sc_v = _winsor_abs_scale(raw_cm - ref_v, fl_f)
            else:
                ref_v = float(np.median(raw_cm))
                sc_v = _winsor_mad_scale(raw_cm, fl_f)
            u_v = np.where(cm_ext, 3.0 * np.tanh((raw_ext - ref_v) / (3.0 * sc_v)), np.nan)
            u_list.append(u_v)
        u_bar = np.mean(np.vstack(u_list), axis=0)
        if float(np.std(u_bar[-90:][cm_r], ddof=1)) <= 1e-6:
            continue
        m_ext = _ema_clip_free(u_bar, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
        m_90 = m_ext[-90:]
        cm_m = np.isfinite(m_90)
        if ret_orth:
            cm_m = cm_m & np.isfinite(m_r_ext[-90:])
        if (not cm_m[-1]) or int(np.sum(cm_m)) < 45:
            continue
        y_cm = m_90[cm_m]
        if ret_orth:
            x_cm = m_r_ext[-90:][cm_m]
            denom_x = float(np.sum(x_cm * x_cm))
            if denom_x <= 1e-12:
                continue
            b_ols = float(np.sum(y_cm * x_cm)) / denom_x
            y_cm = y_cm - b_ols * x_cm
        if float(np.std(y_cm, ddof=1)) <= 1e-6:
            continue
        rms_f = float(np.sqrt(np.mean(y_cm * y_cm)))
        z_f = float(y_cm[-1]) / max(rms_f, fl_rms)
        phi_f = float(np.tanh(z_f / 2.0))
        return True, False, phi_f, z_f
    return True, True, np.nan, np.nan


def _eval_kl_rvol(r_arr, rv_arr, rv_frz, eval_d, h, day_close_ms, mean_start_ms):
    w0 = eval_d - 89
    we0 = w0 - 3 * h
    w180_0 = eval_d - 179
    if eval_d < 0 or w0 < 0 or we0 < 0 or w180_0 < 0:
        return False, False, np.nan
    r_hd = np.isfinite(r_arr[we0: eval_d + 1])
    rv_hd_ext = np.isfinite(rv_arr[we0: eval_d + 1]) | rv_frz[we0: eval_d + 1]
    rv_hd_180 = np.isfinite(rv_arr[w180_0: eval_d + 1]) | rv_frz[w180_0: eval_d + 1]
    joint_hd = r_hd & rv_hd_ext
    er_j = _ema_reach(joint_hd, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
    if (
        (not er_j[-1])
        or int(np.sum(joint_hd[-90:])) < 45
        or int(np.sum(er_j[-90:])) < 45
        or (not rv_hd_180[-1])
        or int(np.sum(rv_hd_180)) < 90
    ):
        return False, False, np.nan
    if rv_frz[eval_d] or (not np.isfinite(rv_arr[eval_d])):
        return True, True, np.nan
    rv_180 = rv_arr[w180_0: eval_d + 1]
    fin_rv = rv_180[np.isfinite(rv_180)]
    if len(fin_rv) < 90 or float(np.std(fin_rv, ddof=1)) <= 1e-9:
        return True, True, np.nan
    r_ext = r_arr[we0: eval_d + 1]
    rv_ext = rv_arr[we0: eval_d + 1]
    j_90 = np.isfinite(r_ext[-90:]) & np.isfinite(rv_ext[-90:])
    if (not j_90[-1]) or int(np.sum(j_90)) < 45:
        return True, True, np.nan
    sl4 = r_arr[max(0, eval_d - 3): eval_d + 1]
    f4 = sl4[np.isfinite(sl4)]
    if len(f4) >= 3 and float(np.ptp(f4)) <= 1e-12:
        return True, True, np.nan
    r_j = r_ext[-90:][j_90]
    sd_r0 = float(np.std(r_j, ddof=1))
    if sd_r0 <= 1e-12:
        return True, True, np.nan
    sc_r0 = max(1.4826 * float(np.median(np.abs(r_j))), 0.5 * sd_r0)
    med_rv = float(np.median(fin_rv))
    sc_rv = _winsor_mad_scale(fin_rv, 1e-6)
    z_rv_ext = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
    w_rv_ext = 1.0 / (1.0 + np.exp(-2.0 * (z_rv_ext - 0.5)))
    q_ext = np.where(np.isfinite(r_ext) & np.isfinite(rv_ext), np.tanh(r_ext / (2.0 * sc_r0)) * w_rv_ext, np.nan)
    m_ext = _ema_clip_free(q_ext, day_close_ms[we0: eval_d + 1], mean_start_ms, h)
    m_90 = m_ext[-90:]
    cm_m = np.isfinite(m_90)
    if (not cm_m[-1]) or int(np.sum(cm_m)) < 45 or float(np.std(m_90[cm_m], ddof=1)) <= 1e-9:
        return True, True, np.nan
    rms_m = float(np.sqrt(np.mean(m_90[cm_m] ** 2)))
    phi_q = float(np.tanh((float(m_90[-1]) / max(rms_m, 0.04)) / 2.0))
    return True, False, phi_q


def _flat_state():
    return 0, 0.0, np.nan


def target_weights(ctx, params=None):
    raw_p = (params or {}).get("profile")
    prof = "p01" if raw_p is None else str(raw_p)
    if prof not in PROFILE_CFG:
        raise ValueError(f"Unknown profile: {prof}")
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(0.0, index=pd.Index([], dtype=np.int64), columns=SYMBOLS, dtype=np.float64)
    for sym in SYMBOLS:
        if sym not in close_df.columns:
            return pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)

    cfg = dict(PROFILE_CFG[prof])
    mode = cfg["mode"]
    g = _build_calendar_grids(close_df, cfg["shift_h"])
    raw_start_ms = BASE_RAW_UTC + g["shift_ms"]
    mean_start_ms = raw_start_ms + 18 * DAY_MS
    active_start_ms = BASE_ACTIVE_UTC + g["shift_ms"]

    r_1d = g["r_1d"].copy()
    r_1d[:, g["day_close_ms"] < raw_start_ms] = np.nan

    p_arr, p_frz = None, None
    f_arr, f_frz = None, None
    pos_sign = -1.0
    use_pos = mode in (
        "q_carry", "pos_only_hb", "linear_sum_hb", "q2q4_comp",
        "native_twin", "native_pos_only", "native_global_ls", "native_acct_minus_pos",
    )
    use_fund = mode in (
        "q_carry", "fund_only_hb", "linear_sum_hb", "q2q4_comp",
        "native_twin", "native_acct_minus_pos",
    )
    is_kl = mode in ("kl_trend", "kl_rvol_w180")

    if mode in ("q_carry", "pos_only_hb", "linear_sum_hb", "q2q4_comp"):
        p_arr, p_frz = _ingest_hb_top_pos(ctx, g, raw_start_ms, cfg["pos_v"])
    elif mode in ("native_twin", "native_pos_only"):
        p_arr, p_frz = _ingest_metrics_5m(ctx, close_df, g, "top_position_ls_ratio", raw_start_ms)
        cfg["pos_v"], cfg["pos_min_v"], cfg["pos_req_coin"] = (0,), 1, False
    elif mode == "native_global_ls":
        p_arr, p_frz = _ingest_metrics_5m(ctx, close_df, g, "global_account_ls_ratio", raw_start_ms)
        cfg["pos_v"], cfg["pos_min_v"], cfg["pos_req_coin"] = (0,), 1, False
    elif mode == "native_acct_minus_pos":
        pa, fa = _ingest_metrics_5m(ctx, close_df, g, "top_account_ls_ratio", raw_start_ms)
        pp, fp = _ingest_metrics_5m(ctx, close_df, g, "top_position_ls_ratio", raw_start_ms)
        p_frz = fa | fp
        both = np.isfinite(pa) & np.isfinite(pp) & (~p_frz)
        p_arr = np.where(both, pa - pp, np.nan)
        _quarantine_pos_3of4(p_arr, p_frz)
        pos_sign = 1.0
        cfg["pos_v"], cfg["pos_min_v"], cfg["pos_req_coin"] = (0,), 1, False

    if mode in ("q_carry", "fund_only_hb", "linear_sum_hb", "q2q4_comp"):
        f_arr, f_frz = _ingest_hb_funding(ctx, g, raw_start_ms, cfg["fund_col"], cfg["fund_v"])
    elif mode in ("native_twin", "native_acct_minus_pos"):
        f_arr, f_frz = _ingest_native_funding(ctx, close_df, g, raw_start_ms)
        cfg["fund_v"], cfg["fund_min_v"], cfg["fund_req_coin"] = (0,), 1, False

    n_bars = g["n_bars"]
    weights = np.zeros((n_bars, 2), dtype=np.float64)
    max_hold_ms = (3 + int(cfg["delay_d"])) * DAY_MS
    bar_close_arr = g["bar_close_ms"]
    h_idx_arr = g["h_idx_of_bar"]
    px_h = g["px_h"]
    sig_h = g["sigma_eff_h"]
    is_dc = g["is_day_close_bar"]
    d_of_bar = g["d_of_bar"]
    day_close_ms = g["day_close_ms"]
    th_in = float(cfg["theta_in"])
    cap = cfg["climax_cap"]

    for si in range(2):
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None

        for bi in range(n_bars):
            ts_now = int(bar_close_arr[bi])
            hi = int(h_idx_arr[bi])
            px_now = px_h[si, hi]
            if (not np.isfinite(px_now)) or px_now <= 0.0:
                dir_state, locked_w, locked_sigma = _flat_state()
                last_valid_dec_ts = None
                weights[bi, si] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0 and (last_valid_dec_ts is None or (ts_now - last_valid_dec_ts) > max_hold_ms):
                dir_state, locked_w, locked_sigma = _flat_state()
                last_valid_dec_ts = None
                flushed_outage = True

            acted = flushed_outage
            if (not flushed_outage) and bool(is_dc[bi]) and ts_now >= active_start_ms:
                p24 = px_h[si, max(0, hi - 23): hi + 1]
                f24 = p24[np.isfinite(p24) & (p24 > 0.0)]
                price_flat = (hi >= 23 and len(f24) < 2)
                if (not price_flat) and len(f24) >= 2:
                    med_p = float(np.median(f24))
                    price_flat = (med_p <= 1e-30) or (float(np.ptp(f24)) <= 1e-12 * med_p)
                if price_flat:
                    dir_state, locked_w, locked_sigma = _flat_state()
                    last_valid_dec_ts = None
                    acted = True
                else:
                    eval_d = int(d_of_bar[bi]) - int(cfg["delay_d"])
                    pos_v, pos_fl, phi_p, z_p = (True, False, np.nan, np.nan)
                    fnd_v, fnd_fl, phi_f, z_f = (True, False, np.nan, np.nan)
                    kl_v, kl_fl, phi_kl = (True, False, np.nan)

                    if use_pos:
                        rp_v, rp_fl, mr_p = (True, False, None)
                        if cfg["ret_orth"]:
                            rp_v, rp_fl, mr_p = _eval_ret_ext(r_1d[si], eval_d, cfg["h_pos"], day_close_ms, mean_start_ms)
                        pos_v, pos_fl, phi_p, z_p = _eval_pos_axis(
                            p_arr[si], p_frz[si], eval_d, cfg, day_close_ms, mean_start_ms,
                            ret_orth=cfg["ret_orth"], r_arr=r_1d[si], r_valid=rp_v, r_flat=rp_fl,
                            m_r_ext=mr_p, sign_p=pos_sign,
                        )
                    if use_fund:
                        rf_v, rf_fl, mr_f = (True, False, None)
                        if cfg["ret_orth"]:
                            rf_v, rf_fl, mr_f = _eval_ret_ext(r_1d[si], eval_d, cfg["h_fund"], day_close_ms, mean_start_ms)
                        fnd_v, fnd_fl, phi_f, z_f = _eval_fund_axis(
                            f_arr[si], f_frz[si], eval_d, cfg, day_close_ms, mean_start_ms,
                            ret_orth=cfg["ret_orth"], r_arr=r_1d[si], r_valid=rf_v, r_flat=rf_fl,
                            m_r_ext=mr_f,
                        )
                    if mode == "kl_trend":
                        rk_v, rk_fl, mr_k = _eval_ret_ext(r_1d[si], eval_d, cfg["h_pos"], day_close_ms, mean_start_ms)
                        if not rk_v:
                            kl_v, kl_fl = False, False
                        elif rk_fl or mr_k is None:
                            kl_v, kl_fl = True, True
                        else:
                            m90 = mr_k[-90:]
                            cm = np.isfinite(m90)
                            rms_r = float(np.sqrt(np.mean(m90[cm] ** 2)))
                            phi_kl = float(np.tanh((float(m90[-1]) / max(rms_r, 0.04)) / 2.0))
                            kl_v, kl_fl = True, False
                    elif mode == "kl_rvol_w180":
                        kl_v, kl_fl, phi_kl = _eval_kl_rvol(
                            r_1d[si], g["rv_1d"][si], g["rv_frz"][si], eval_d,
                            cfg["h_pos"], day_close_ms, mean_start_ms,
                        )

                    confirmed_frozen = (
                        (use_pos and pos_v and pos_fl)
                        or (use_fund and fnd_v and fnd_fl)
                        or (is_kl and kl_v and kl_fl)
                    )
                    sig_valid = (
                        ((not use_pos) or pos_v)
                        and ((not use_fund) or fnd_v)
                        and ((not is_kl) or kl_v)
                        and (not confirmed_frozen)
                    )

                    if confirmed_frozen:
                        dir_state, locked_w, locked_sigma = _flat_state()
                        acted = True
                    elif cfg["hold_pos_only"] and dir_state != 0 and pos_v and (not pos_fl) and (not sig_valid):
                        last_valid_dec_ts = ts_now
                        if (dir_state == 1 and phi_p <= 0.0) or (dir_state == -1 and phi_p >= 0.0):
                            dir_state, locked_w, locked_sigma = _flat_state()
                            acted = True
                    elif sig_valid:
                        last_valid_dec_ts = ts_now
                        if mode in ("q_carry", "native_twin", "native_acct_minus_pos"):
                            score = float(np.sign(phi_p) * min(abs(phi_p), abs(phi_f))) if (phi_p * phi_f > 0.0) else 0.0
                        elif mode == "q2q4_comp":
                            score = float(np.sign(phi_f) * min(abs(phi_p), abs(phi_f))) if (phi_p * phi_f < 0.0) else 0.0
                        elif mode == "linear_sum_hb":
                            score = 0.5 * (phi_p + phi_f)
                        elif mode in ("pos_only_hb", "native_pos_only", "native_global_ls"):
                            score = phi_p
                        elif mode == "fund_only_hb":
                            score = phi_f
                        else:
                            score = phi_kl

                        long_trig = bool(score >= th_in)
                        short_trig = bool(score <= -th_in)
                        if cap is not None and np.isfinite(z_f):
                            if z_f >= cap:
                                long_trig = False
                            if z_f <= -cap:
                                short_trig = False

                        sig_eff = sig_h[si, hi]
                        if dir_state == 0:
                            if long_trig and np.isfinite(sig_eff):
                                eff = max(float(sig_eff), VOL_FLR)
                                dir_state = 1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                acted = True
                            elif short_trig and np.isfinite(sig_eff):
                                eff = max(float(sig_eff), VOL_FLR)
                                dir_state = -1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                acted = True
                        elif dir_state == 1:
                            exit_cond = bool(phi_p <= 0.0) if cfg["hold_pos_only"] else bool(score <= 0.0)
                            if cap is not None and np.isfinite(z_f) and z_f >= cap:
                                exit_cond = True
                            if short_trig:
                                if np.isfinite(sig_eff):
                                    eff = max(float(sig_eff), VOL_FLR)
                                    dir_state = -1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                else:
                                    dir_state, locked_w, locked_sigma = _flat_state()
                                acted = True
                            elif exit_cond:
                                dir_state, locked_w, locked_sigma = _flat_state()
                                acted = True
                        elif dir_state == -1:
                            exit_cond = bool(phi_p >= 0.0) if cfg["hold_pos_only"] else bool(score >= 0.0)
                            if cap is not None and np.isfinite(z_f) and z_f <= -cap:
                                exit_cond = True
                            if long_trig:
                                if np.isfinite(sig_eff):
                                    eff = max(float(sig_eff), VOL_FLR)
                                    dir_state = 1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                else:
                                    dir_state, locked_w, locked_sigma = _flat_state()
                                acted = True
                            elif exit_cond:
                                dir_state, locked_w, locked_sigma = _flat_state()
                                acted = True

            if dir_state != 0 and (last_valid_dec_ts is None or (ts_now - last_valid_dec_ts) >= max_hold_ms):
                dir_state, locked_w, locked_sigma = _flat_state()
                last_valid_dec_ts = None
                acted = True

            if dir_state != 0 and (not acted):
                sig_eff = sig_h[si, hi]
                if np.isfinite(sig_eff):
                    eff_now = max(float(sig_eff), VOL_FLR)
                    if eff_now >= 1.50 * locked_sigma:
                        locked_w = min(locked_w, min(W_CAP, VOL_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now

            weights[bi, si] = float(dir_state) * locked_w

    row_gross = np.abs(weights[:, 0]) + np.abs(weights[:, 1])
    over = row_gross > 1.0
    if np.any(over):
        weights[over, :] = weights[over, :] / row_gross[over, None]

    pt = cfg["post_transform"]
    if pt == "negate":
        weights = -weights
    elif pt == "long_only":
        weights = np.clip(weights, 0.0, None)
    elif pt == "short_only":
        weights = np.clip(weights, None, 0.0)

    weights = np.where(np.isfinite(weights), weights, 0.0)
    return pd.DataFrame(weights, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
