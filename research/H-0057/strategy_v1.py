from itertools import combinations

import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_open_interest@binance_perp_stable",
    "hb_open_interest@binance_perp_coin",
    "hb_open_interest@bybit_perp_coin",
    "hb_open_interest@okx_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 14_400_000
WIN_15M_MS = 900_000
CHUNK_ROWS = 2_000_000
CORE4 = ["binance_perp_stable", "binance_perp_coin", "bybit_perp_coin", "okx_perp_coin"]
COIN3 = ["binance_perp_coin", "bybit_perp_coin", "okx_perp_coin"]

BASE_RAW_START_MS = int(pd.Timestamp("2023-12-14T00:00:00Z").value // 1_000_000)
BASE_ACTIVE_START_MS = int(pd.Timestamp("2024-05-15T00:00:00Z").value // 1_000_000)


def _make_profiles():
    base = dict(
        mode="hb_oi",
        venues=CORE4,
        pool="bal_50_50",
        min_v=2,
        req_coin=True,
        unit_mode="snap_1h",
        oi_metric="flow_4h",
        use_med_center=True,
        h_oi=9,
        n_entry=60,
        n_exit=30,
        gate_mode="sym_expand",
        theta_oi=0.25,
        onset_only=True,
        pre_shift=0,
        ret_orth=False,
        delay_b=0,
        shift_h=2,
        negate_final=False,
        leg_only="both",
    )

    def mk(**kw):
        d = dict(base)
        d.update(kw)
        return d

    return {
        "p01": mk(),
        "p02": mk(n_entry=84, n_exit=42),
        "p03": mk(n_entry=42, n_exit=21),
        "p04": mk(delay_b=1),
        "p05": mk(delay_b=2),
        "p06": mk(mode="pure_donchian"),
        "p07": mk(mode="w180_rvol"),
        "p08": mk(mode="m5_oi", unit_mode="no_ols"),
        "p09": mk(mode="m5_global"),
        "p10": mk(gate_mode="sym_comp"),
        "p11": mk(gate_mode="asym_uncrowded", theta_oi=0.0),
        "p12": mk(gate_mode="sym_contract"),
        "p13": mk(theta_oi=0.0),
        "p14": mk(theta_oi=0.50),
        "p15": mk(onset_only=False),
        "p16": mk(pre_shift=1),
        "p17": mk(unit_mode="calm75_ols"),
        "p18": mk(unit_mode="no_ols"),
        "p19": mk(use_med_center=False),
        "p20": mk(oi_metric="er_1h"),
        "p21": mk(negate_final=True),
        "p22": mk(ret_orth=True),
        "p23": mk(pool="equal"),
        "p24": mk(venues=COIN3, pool="equal", min_v=2, req_coin=True),
        "p25": mk(venues=["binance_perp_stable"], pool="equal", min_v=1, req_coin=False),
        "p26": mk(venues=["bybit_perp_coin"], pool="equal", min_v=1, req_coin=True),
        "p27": mk(min_v=4),
        "p28": mk(shift_h=0),
        "p29": mk(leg_only="long"),
        "p30": mk(leg_only="short"),
    }


PROFILES = _make_profiles()


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if idx.isna().any():
        raise ValueError("Close index contains NaT/NaN timestamps")
    if isinstance(idx, pd.DatetimeIndex):
        tz_idx = idx.tz_convert("UTC") if idx.tz is not None else idx.tz_localize("UTC")
        arr = tz_idx.tz_localize(None).to_numpy()
        return arr.astype("datetime64[ms]").astype(np.int64)
    arr = np.asarray(idx)
    if np.issubdtype(arr.dtype, np.datetime64):
        return arr.astype("datetime64[ms]").astype(np.int64)
    vals = arr.astype(np.int64)
    if np.max(np.abs(vals)) > 10**14:
        return vals // 1_000_000
    return vals


def _winsor_sd(arr):
    if len(arr) < 2:
        return 0.0
    lo, hi = np.percentile(arr, [5.0, 95.0])
    return float(np.std(np.clip(arr, lo, hi), ddof=1))


def _ema_clip_free(x, h, valid_mask_start_idx):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    lags = np.arange(0, 3 * h + 1, dtype=np.float64)
    kern = np.power(2.0, -lags / float(h))
    k_tot = float(np.sum(kern))
    fin = np.isfinite(x)
    xv = np.where(fin, x, 0.0)
    num = np.convolve(xv, kern, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), kern, mode="full")[:n]
    ok = fin & (den >= 0.50 * k_tot)
    if valid_mask_start_idx > 0:
        ok[:valid_mask_start_idx] = False
    out[ok] = num[ok] / den[ok]
    return out


def _ema_reach(has_data_ext, h, mean_rel_idx):
    n = len(has_data_ext)
    lags = np.arange(0, 3 * h + 1, dtype=np.float64)
    kern = np.power(2.0, -lags / float(h))
    k_tot = float(np.sum(kern))
    den = np.convolve(has_data_ext.astype(np.float64), kern, mode="full")[:n]
    ok = has_data_ext & (den >= 0.50 * k_tot)
    if mean_rel_idx > 0:
        ok[:mean_rel_idx] = False
    return ok


def _compute_1h_sigma_eff(px_1h):
    n = len(px_1h)
    r_1h = np.full(n, np.nan, dtype=np.float64)
    if n >= 2:
        p0, p1 = px_1h[:-1], px_1h[1:]
        ok = np.isfinite(p0) & np.isfinite(p1) & (p0 > 0.0) & (p1 > 0.0)
        lr = np.full(n - 1, np.nan, dtype=np.float64)
        lr[ok] = np.log(p1[ok] / p0[ok])
        lr[np.abs(lr) > 1.0] = np.nan
        r_1h[1:] = lr

    def roll_vol(win, min_v):
        fin = np.isfinite(r_1h).astype(np.int64)
        rv = np.where(fin > 0, r_1h, 0.0)
        cs_n = np.concatenate(([0], np.cumsum(fin)))
        cs_1 = np.concatenate(([0.0], np.cumsum(rv)))
        cs_2 = np.concatenate(([0.0], np.cumsum(rv * rv)))
        idx = np.arange(n, dtype=np.int64)
        j0 = np.maximum(0, idx - win + 1)
        cnt = cs_n[idx + 1] - cs_n[j0]
        s1 = cs_1[idx + 1] - cs_1[j0]
        s2 = cs_2[idx + 1] - cs_2[j0]
        out = np.full(n, np.nan, dtype=np.float64)
        ok = cnt >= min_v
        var = np.maximum(0.0, (s2[ok] - (s1[ok] * s1[ok]) / cnt[ok]) / np.maximum(cnt[ok] - 1, 1))
        out[ok] = np.sqrt(var * 8760.0)
        return out

    s2 = roll_vol(48, 24)
    s20 = roll_vol(480, 240)
    sig = np.full(n, np.nan, dtype=np.float64)
    both = np.isfinite(s2) & np.isfinite(s20)
    sig[both] = np.maximum(s2[both], s20[both])
    return r_1h, sig


def _ingest_hb_oi(ctx, active_venues, bar_open_ms, bar_close_ms, h_origin_ms, n_h,
                  blk_cid_origin, n_b, blk_has_close, blk_close_ms, shift_ms, raw_start_ms):
    rows = ctx.hyblock("hb_open_interest")
    n_s = len(SYMBOLS)
    n_v = len(active_venues)
    do_1h = np.full((n_s, n_v, n_h), np.nan, dtype=np.float64)
    hr_frz = np.zeros((n_s, n_v, n_h), dtype=bool)
    do_4h = np.full((n_s, n_v, n_b), np.nan, dtype=np.float64)
    blk_frz = np.zeros((n_s, n_v, n_b), dtype=bool)
    if rows is None or len(rows) == 0:
        return do_1h, hr_frz, do_4h, blk_frz

    sym_map = {s: i for i, s in enumerate(SYMBOLS)}
    ven_map = {v: i for i, v in enumerate(active_venues)}
    max_close_ms = int(bar_close_ms[-1])
    corrupt_1h = np.zeros((n_s, n_v, n_h), dtype=bool)
    corrupt_4h = np.zeros((n_s, n_v, n_b), dtype=bool)
    buckets = [[[] for _ in range(n_v)] for _ in range(n_s)]

    n_rows = len(rows)
    for start in range(0, n_rows, CHUNK_ROWS):
        ch = rows.iloc[start:start + CHUNK_ROWS]
        v_codes, v_unq = pd.factorize(ch["variant"], sort=False)
        v_ok = np.array([str(u).strip() == "none" for u in v_unq], dtype=bool)
        if len(v_ok) == 0:
            continue
        m_var = (v_codes >= 0) & v_ok[np.maximum(v_codes, 0)]
        if not np.any(m_var):
            continue
        s_codes, s_unq = pd.factorize(ch["symbol"], sort=False)
        s_lut = np.array([sym_map.get(str(u).strip(), -1) for u in s_unq], dtype=np.int8)
        if len(s_lut) == 0:
            continue
        s_idx = np.where(s_codes >= 0, s_lut[np.maximum(s_codes, 0)], -1)
        e_codes, e_unq = pd.factorize(ch["exchange"], sort=False)
        e_lut = np.array([ven_map.get(str(u).strip(), -1) for u in e_unq], dtype=np.int8)
        if len(e_lut) == 0:
            continue
        e_idx = np.where(e_codes >= 0, e_lut[np.maximum(e_codes, 0)], -1)
        m_key = m_var & (s_idx >= 0) & (e_idx >= 0)
        if not np.any(m_key):
            continue

        idx_key = np.flatnonzero(m_key)
        av_raw = pd.to_numeric(ch["available_ts"].iloc[idx_key], errors="coerce").to_numpy(dtype=np.float64)
        ts_raw = pd.to_numeric(ch["ts"].iloc[idx_key], errors="coerce").to_numpy(dtype=np.float64)
        t_ok = np.isfinite(av_raw) & np.isfinite(ts_raw) & (av_raw > 0.0) & (av_raw <= float(max_close_ms)) & (av_raw >= ts_raw)
        if not np.any(t_ok):
            continue

        idx_t = idx_key[t_ok]
        av = av_raw[t_ok].astype(np.int64)
        ts = ts_raw[t_ok].astype(np.int64)
        pos = np.searchsorted(bar_close_ms, av, side="left")
        pos_c = np.minimum(pos, len(bar_close_ms) - 1)
        in_bar = (pos < len(bar_close_ms)) & (av > bar_open_ms[pos_c]) & (av <= bar_close_ms[pos_c])
        if not np.any(in_bar):
            continue

        sel_idx = idx_t[in_bar]
        s_sub = s_idx[sel_idx]
        e_sub = e_idx[sel_idx]
        av = av[in_bar]
        ts = ts[in_bar]
        pos = pos[in_bar]

        raw_col = ch["close"].iloc[sel_idx]
        non_null = raw_col.notna().to_numpy(dtype=bool)
        vals = pd.to_numeric(raw_col, errors="coerce").to_numpy(dtype=np.float64)
        bad = non_null & (~np.isfinite(vals) | (vals <= 0.0))

        h_arr = ((bar_close_ms[pos] - h_origin_ms) // BAR_MS).astype(np.int32)
        b_cid = (bar_close_ms[pos] - shift_ms - 1) // BLOCK_MS + 1
        av_cid = (av - shift_ms - 1) // BLOCK_MS + 1
        b_arr = (b_cid - blk_cid_origin).astype(np.int32)
        same_b = (b_cid == av_cid) & (b_arr >= 0) & (b_arr < n_b)

        if np.any(bad):
            bs, be, bh, bb, bsb = s_sub[bad], e_sub[bad], h_arr[bad], b_arr[bad], same_b[bad]
            corrupt_1h[bs, be, bh] = True
            if np.any(bsb):
                corrupt_4h[bs[bsb], be[bsb], bb[bsb]] = True

        keep_r = ~bad
        for si in range(n_s):
            for ei in range(n_v):
                m_se = keep_r & (s_sub == si) & (e_sub == ei)
                if np.any(m_se):
                    buckets[si][ei].append((av[m_se], ts[m_se], vals[m_se], h_arr[m_se], np.where(same_b[m_se], b_arr[m_se], -1)))
        del ch
    del rows

    for si in range(n_s):
        for ei in range(n_v):
            parts = buckets[si][ei]
            if not parts:
                continue
            av = np.concatenate([p[0] for p in parts])
            ts = np.concatenate([p[1] for p in parts])
            val = np.concatenate([p[2] for p in parts])
            h_i = np.concatenate([p[3] for p in parts])
            b_i = np.concatenate([p[4] for p in parts])
            buckets[si][ei] = []

            n_all = len(av)
            if n_all == 0:
                continue
            mono = (n_all <= 1) or bool(np.all((av[1:] > av[:-1]) | ((av[1:] == av[:-1]) & (ts[1:] >= ts[:-1]))))
            if not mono:
                order = np.lexsort((ts, av))
                av, ts, val, h_i, b_i = av[order], ts[order], val[order], h_i[order], b_i[order]
            keep = np.empty(n_all, dtype=bool)
            keep[:-1] = av[:-1] != av[1:]
            keep[-1] = True
            av, val, h_i, b_i = av[keep], val[keep], h_i[keep], b_i[keep]

            fin = np.isfinite(val) & (val > 0.0)
            av, val, h_i, b_i = av[fin], val[fin], h_i[fin], b_i[fin]
            if len(av) == 0:
                continue

            oi_1h = np.full(n_h, np.nan, dtype=np.float64)
            ord_h = np.argsort(h_i, kind="mergesort")
            hh, av_h, val_h = h_i[ord_h], av[ord_h], val[ord_h]
            uh, idx_h, cnt_h = np.unique(hh, return_index=True, return_counts=True)
            for k in range(len(uh)):
                hk = int(uh[k])
                if corrupt_1h[si, ei, hk] or cnt_h[k] < 4:
                    continue
                sl = slice(idx_h[k], idx_h[k] + cnt_h[k])
                vv = val_h[sl]
                hc_ms = h_origin_ms + hk * BAR_MS
                m15 = av_h[sl] > (hc_ms - WIN_15M_MS)
                if not np.any(m15):
                    continue
                med_v = float(np.median(vv))
                if med_v <= 1e-30 or float(np.ptp(vv)) <= 1e-12 * med_v:
                    hr_frz[si, ei, hk] = True
                    continue
                oi_1h[hk] = float(vv[m15][-1])

            cz1 = 0
            for hk in range(1, n_h):
                if (h_origin_ms + hk * BAR_MS) < raw_start_ms:
                    cz1 = 0
                    continue
                if hr_frz[si, ei, hk]:
                    cz1 = 0
                    continue
                if np.isfinite(oi_1h[hk]) and np.isfinite(oi_1h[hk - 1]):
                    d1 = float(np.log(oi_1h[hk] / oi_1h[hk - 1]))
                    if abs(d1) <= 1.0:
                        if abs(d1) <= 1e-12:
                            cz1 += 1
                            if cz1 >= 3:
                                hr_frz[si, ei, hk] = True
                                continue
                        else:
                            cz1 = 0
                        do_1h[si, ei, hk] = d1
                    else:
                        cz1 = 0
                else:
                    cz1 = 0

            d4_tmp = np.full(n_b, np.nan, dtype=np.float64)
            m_b = b_i >= 0
            if np.any(m_b):
                bb, av_b, val_b = b_i[m_b], av[m_b], val[m_b]
                ord_b = np.argsort(bb, kind="mergesort")
                bb, av_b, val_b = bb[ord_b], av_b[ord_b], val_b[ord_b]
                ub, idx_b, cnt_b = np.unique(bb, return_index=True, return_counts=True)
                for k in range(len(ub)):
                    bk = int(ub[k])
                    bc_ms = int(blk_close_ms[bk])
                    bs_ms = bc_ms - BLOCK_MS
                    if (not blk_has_close[bk]) or corrupt_4h[si, ei, bk] or cnt_b[k] < 24 or bc_ms < raw_start_ms:
                        continue
                    sl = slice(idx_b[k], idx_b[k] + cnt_b[k])
                    av_s = av_b[sl]
                    vv = val_b[sl]
                    m_st = av_s <= (bs_ms + WIN_15M_MS)
                    m_en = av_s > (bc_ms - WIN_15M_MS)
                    if (not np.any(m_st)) or (not np.any(m_en)):
                        continue
                    med_v = float(np.median(vv))
                    if med_v <= 1e-30 or float(np.ptp(vv)) <= 1e-12 * med_v:
                        blk_frz[si, ei, bk] = True
                        continue
                    d4 = float(np.log(float(vv[m_en][-1]) / float(vv[m_st][0])))
                    if abs(d4) <= 1.0:
                        d4_tmp[bk] = d4

            cz4 = 0
            for bk in range(n_b):
                if blk_frz[si, ei, bk]:
                    cz4 = 0
                    continue
                if np.isfinite(d4_tmp[bk]):
                    if abs(d4_tmp[bk]) <= 1e-12:
                        cz4 += 1
                        if cz4 >= 3:
                            blk_frz[si, ei, bk] = True
                            continue
                    else:
                        cz4 = 0
                    do_4h[si, ei, bk] = d4_tmp[bk]
                else:
                    cz4 = 0
    return do_1h, hr_frz, do_4h, blk_frz


def _ingest_metrics_5m(ctx, close_df, bar_close_ms, blk_cid_origin, n_b, blk_has_close, blk_close_bar, blk_close_ms, shift_ms, raw_start_ms, col_name):
    n_s = len(SYMBOLS)
    raw_4h = np.full((n_s, n_b), np.nan, dtype=np.float64)
    blk_frz = np.zeros((n_s, n_b), dtype=bool)
    m_df = ctx.metric(col_name)
    if m_df is None or len(m_df) == 0:
        return raw_4h, blk_frz
    m_df = m_df.reindex(close_df.index)
    b_cid = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    b_idx = (b_cid - blk_cid_origin).astype(np.int32)
    ub, idx_b, cnt_b = np.unique(b_idx, return_index=True, return_counts=True)

    for si, sym in enumerate(SYMBOLS):
        if sym not in m_df.columns:
            continue
        ser = m_df[sym]
        nn = ser.notna().to_numpy(dtype=bool)
        vals = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64)
        if col_name == "oi":
            bad = nn & (~np.isfinite(vals) | (vals <= 0.0))
            oi_4h = np.full(n_b, np.nan, dtype=np.float64)
            for k in range(len(ub)):
                bk = int(ub[k])
                if bk < 0 or bk >= n_b or (not blk_has_close[bk]):
                    continue
                sl = slice(idx_b[k], idx_b[k] + cnt_b[k])
                if np.any(bad[sl]):
                    continue
                vv = vals[sl]
                fin = np.isfinite(vv) & (vv > 0.0)
                if int(np.sum(fin)) < 2:
                    continue
                cb = int(blk_close_bar[bk])
                if np.isfinite(vals[cb]) and vals[cb] > 0.0:
                    oi_4h[bk] = float(vals[cb])
                else:
                    oi_4h[bk] = float(vv[fin][-1])
            cz = 0
            for bk in range(1, n_b):
                if blk_close_ms[bk] < raw_start_ms:
                    cz = 0
                    continue
                if np.isfinite(oi_4h[bk]) and np.isfinite(oi_4h[bk - 1]):
                    d4 = float(np.log(oi_4h[bk] / oi_4h[bk - 1]))
                    if abs(d4) <= 1.0:
                        if abs(d4) <= 1e-12:
                            cz += 1
                            if cz >= 3:
                                blk_frz[si, bk] = True
                                continue
                        else:
                            cz = 0
                        raw_4h[si, bk] = d4
                    else:
                        cz = 0
                else:
                    cz = 0
        else:
            hard_bad = nn & (~np.isfinite(vals) | (vals < 0.0) | (vals > 1000.0))
            soft_zero = nn & np.isfinite(vals) & (vals == 0.0)
            ok_all = np.isfinite(vals) & (vals > 0.0) & (vals <= 1000.0)
            valid_ts = bar_close_ms[ok_all]
            valid_p = -100.0 * vals[ok_all] / (1.0 + vals[ok_all])
            for k in range(len(ub)):
                bk = int(ub[k])
                if bk < 0 or bk >= n_b or (not blk_has_close[bk]) or blk_close_ms[bk] < raw_start_ms:
                    continue
                sl = slice(idx_b[k], idx_b[k] + cnt_b[k])
                if np.any(hard_bad[sl]):
                    continue
                n_nn = int(np.sum(nn[sl]))
                if n_nn == 0 or (int(np.sum(soft_zero[sl])) / float(n_nn)) > 0.10:
                    continue
                v_ok = vals[sl]
                v_ok = v_ok[np.isfinite(v_ok) & (v_ok > 0.0) & (v_ok <= 1000.0)]
                if len(v_ok) < 2:
                    continue
                bc_ms = int(blk_close_ms[bk])
                i0 = int(np.searchsorted(valid_ts, bc_ms - 36 * BAR_MS, side="right"))
                i1 = int(np.searchsorted(valid_ts, bc_ms, side="right"))
                if len(np.unique(np.round(valid_p[i0:i1], 8))) < 3:
                    blk_frz[si, bk] = True
                    continue
                raw_4h[si, bk] = float(np.median(-100.0 * v_ok / (1.0 + v_ok)))
    return raw_4h, blk_frz


def _pool_weights(sub_names, pool_mode):
    if pool_mode == "equal" or len(sub_names) == 1:
        return np.full(len(sub_names), 1.0 / float(len(sub_names)), dtype=np.float64)
    has_lin = "binance_perp_stable" in sub_names
    coin_idx = [i for i, v in enumerate(sub_names) if v != "binance_perp_stable"]
    if has_lin and len(coin_idx) >= 1:
        w = np.zeros(len(sub_names), dtype=np.float64)
        for i, v in enumerate(sub_names):
            w[i] = 0.50 if v == "binance_perp_stable" else 0.50 / float(len(coin_idx))
        return w
    return np.full(len(sub_names), 1.0 / float(len(sub_names)), dtype=np.float64)


def _valid_subsets(cand_indices, venue_names, cfg):
    min_v = int(cfg["min_v"])
    req_coin = bool(cfg["req_coin"])
    out = []
    for k in range(len(cand_indices), min_v - 1, -1):
        if k <= 0:
            break
        for comb in combinations(cand_indices, k):
            names = [venue_names[i] for i in comb]
            if req_coin:
                n_coin = sum(1 for v in names if v in COIN3)
                if n_coin < 1:
                    continue
                if cfg["pool"] == "bal_50_50" and ("binance_perp_stable" not in names) and n_coin < 2:
                    continue
            out.append((list(comb), names))
    return out


def _snap_gamma_1h(do_1h_sym, hr_frz_sym, r_1h, h_end):
    h0 = h_end - 2879
    if h0 < 0 or h_end >= len(r_1h):
        return False, None
    x = r_1h[h0:h_end + 1]
    y = do_1h_sym[h0:h_end + 1]
    f = hr_frz_sym[h0:h_end + 1]
    hd = np.isfinite(x) & (np.isfinite(y) | f)
    if int(np.sum(hd)) < 720:
        return False, None
    nf = np.isfinite(x) & np.isfinite(y) & (~f)
    n_j = int(np.sum(nf))
    if n_j < 720:
        return True, None
    xj, yj = x[nf], y[nf]
    order = np.lexsort((np.arange(n_j, dtype=np.int64), np.abs(xj)))
    n_c = int(np.floor(0.75 * n_j))
    xc, yc = xj[order[:n_c]], yj[order[:n_c]]
    dx = xc - float(np.mean(xc))
    dy = yc - float(np.mean(yc))
    vx = float(np.dot(dx, dx)) / float(n_c - 1)
    if vx <= 1e-10:
        return True, None
    beta_1h = (float(np.dot(dx, dy)) / float(n_c - 1)) / vx
    return True, float(np.round(np.clip(beta_1h, -1.0, 1.0)))


def _eval_oi_gate(cfg, si, gate_b, h_gate, do_1h, hr_frz, do_4h, blk_frz, r_1h, r_4h, mean_start_idx, do1_4, hf1_4, r1_4):
    h_oi = int(cfg["h_oi"])
    w0 = gate_b - 539
    we0 = w0 - 3 * h_oi
    if gate_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan

    venues = cfg["venues"]
    n_v = len(venues)
    n_ext = gate_b - we0 + 1
    rel_w0 = w0 - we0
    mean_rel = max(0, mean_start_idx - we0)
    r_ext = r_4h[we0:gate_b + 1]
    r_fin = np.isfinite(r_ext)
    is_er = cfg["oi_metric"] == "er_1h"

    r4s = None
    if is_er:
        r4s = r1_4[si, we0:gate_b + 1, :]
        r4_ok = np.all(np.isfinite(r4s), axis=1)

    wd_cands, lv_cands = [], []
    gammas, has_data_map, non_frz_map = {}, {}, {}
    need_r = cfg["unit_mode"] in ("snap_1h", "calm75_ols")
    for vi in range(n_v):
        if is_er:
            d4s = do1_4[si, vi, we0:gate_b + 1, :]
            f4s = hf1_4[si, vi, we0:gate_b + 1, :]
            hd_ext = r4_ok & np.all(np.isfinite(d4s) | f4s, axis=1)
            frz_ext = hd_ext & np.any(f4s, axis=1)
            nf_ext = r4_ok & np.all(np.isfinite(d4s) & (~f4s), axis=1)
        else:
            do_ext = do_4h[si, vi, we0:gate_b + 1]
            frz_ext = blk_frz[si, vi, we0:gate_b + 1]
            if need_r:
                hd_ext = (np.isfinite(do_ext) | frz_ext) & r_fin
                nf_ext = np.isfinite(do_ext) & (~frz_ext) & r_fin
            else:
                hd_ext = np.isfinite(do_ext) | frz_ext
                nf_ext = np.isfinite(do_ext) & (~frz_ext)

        if cfg["unit_mode"] == "snap_1h":
            hd_1h_ok, g_hat = _snap_gamma_1h(do_1h[si, vi], hr_frz[si, vi], r_1h, h_gate)
            if not hd_1h_ok:
                continue
            gammas[vi] = g_hat
        else:
            gammas[vi] = 0.0
        has_data_map[vi] = hd_ext
        non_frz_map[vi] = nf_ext
        wd_cands.append(vi)
        if (gammas[vi] is not None) and (not bool(frz_ext[-1])):
            lv_cands.append(vi)

    wd_ok = False
    for comb, _ in _valid_subsets(wd_cands, venues, cfg):
        cm_hd = np.ones(n_ext, dtype=bool)
        for vi in comb:
            cm_hd &= has_data_map[vi]
        if cfg["ret_orth"]:
            cm_hd &= r_fin
        rch = _ema_reach(cm_hd, h_oi, mean_rel)
        if cm_hd[-1] and int(np.sum(cm_hd[rel_w0:])) >= 270 and rch[-1] and int(np.sum(rch[rel_w0:])) >= 270:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan

    for comb, names in _valid_subsets(lv_cands, venues, cfg):
        cm_ext = np.ones(n_ext, dtype=bool)
        for vi in comb:
            cm_ext &= non_frz_map[vi]
        if cfg["ret_orth"]:
            cm_ext &= r_fin
        cm_r = cm_ext[rel_w0:]
        if (not cm_ext[-1]) or int(np.sum(cm_r)) < 270:
            continue

        m_list = []
        sub_ok = True
        for vi in comb:
            if is_er:
                d4s = do1_4[si, vi, we0:gate_b + 1, :]
                g_hat = gammas[vi]
                dc4 = d4s - g_hat * r4s if g_hat != 0.0 else d4s
                nc_ext = np.where(cm_ext, np.sum(dc4, axis=1), np.nan)
                gc_ext = np.where(cm_ext, np.sum(np.abs(dc4), axis=1), np.nan)
                gc_cm = gc_ext[rel_w0:][cm_r]
                pos_g = gc_cm > 1e-12
                if int(np.sum(pos_g)) < 20:
                    sub_ok = False
                    break
                c0 = 0.50 * float(np.median(gc_cm[pos_g]))
                dc_ext = np.where(cm_ext, nc_ext / (gc_ext + c0), np.nan)
                floor_raw = 0.005
            else:
                do_ext = do_4h[si, vi, we0:gate_b + 1]
                if cfg["unit_mode"] == "calm75_ols":
                    xc, yc = r_ext[rel_w0:][cm_r], do_ext[rel_w0:][cm_r]
                    ord_c = np.lexsort((np.arange(len(xc), dtype=np.int64), np.abs(xc)))
                    nc = int(np.floor(0.75 * len(xc)))
                    dx = xc[ord_c[:nc]] - float(np.mean(xc[ord_c[:nc]]))
                    dy = yc[ord_c[:nc]] - float(np.mean(yc[ord_c[:nc]]))
                    vx = float(np.dot(dx, dx)) / float(nc - 1)
                    if vx <= 1e-10:
                        sub_ok = False
                        break
                    b_r = float(np.clip((float(np.dot(dx, dy)) / float(nc - 1)) / vx, -2.0, 2.0))
                    dc_ext = np.where(cm_ext, do_ext - b_r * r_ext, np.nan)
                else:
                    g_hat = gammas[vi]
                    dc_ext = np.where(cm_ext, do_ext - g_hat * r_ext if g_hat != 0.0 else do_ext, np.nan)
                floor_raw = 0.001

            dc_cm = dc_ext[rel_w0:][cm_r]
            tail6 = dc_ext[-6:][np.isfinite(dc_ext[-6:])]
            if float(np.std(dc_cm, ddof=1)) <= 1e-9 or (len(tail6) >= 3 and float(np.ptp(tail6)) <= 1e-12):
                sub_ok = False
                break
            med_v = float(np.median(dc_cm)) if cfg["use_med_center"] else 0.0
            mad_v = float(np.median(np.abs(dc_cm - med_v)))
            sc_v = max(1.4826 * mad_v, 0.5 * _winsor_sd(dc_cm), floor_raw)
            phi_ext = np.where(cm_ext, np.tanh((dc_ext - med_v) / (2.0 * sc_v)), np.nan)
            m_v = _ema_clip_free(phi_ext, h_oi, mean_rel)
            m_list.append(m_v[rel_w0:])

        if not sub_ok:
            continue
        m_mat = np.vstack(m_list)
        cm_m = np.all(np.isfinite(m_mat), axis=0)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < 270:
            continue

        wts = _pool_weights(names, cfg["pool"])
        d_oi = np.tensordot(wts, m_mat, axes=([0], [0]))

        if cfg["ret_orth"]:
            r_cm = r_ext[rel_w0:][cm_r]
            ar_ext = np.abs(r_ext)
            ar_cm = ar_ext[rel_w0:][cm_r]
            sc_r = max(1.4826 * float(np.median(np.abs(r_cm))), 0.5 * _winsor_sd(r_cm), 1e-4)
            med_a = float(np.median(ar_cm))
            sc_a = max(1.4826 * float(np.median(np.abs(ar_cm - med_a))), 0.5 * _winsor_sd(ar_cm), 1e-4)
            phi_r_ext = np.where(cm_ext, np.tanh(r_ext / (2.0 * sc_r)), np.nan)
            phi_a_ext = np.where(cm_ext, np.tanh((ar_ext - med_a) / (2.0 * sc_a)), np.nan)
            m_r = _ema_clip_free(phi_r_ext, h_oi, mean_rel)[rel_w0:]
            m_a = _ema_clip_free(phi_a_ext, h_oi, mean_rel)[rel_w0:]
            cm_m = cm_m & np.isfinite(m_r) & np.isfinite(m_a)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < 270:
                continue
            xr, xa, yd = m_r[cm_m], m_a[cm_m], d_oi[cm_m]
            mxr, mxa, myd = float(np.mean(xr)), float(np.mean(xa)), float(np.mean(yd))
            dx1, dx2, dy = xr - mxr, xa - mxa, yd - myd
            s11, s22, s12 = float(np.dot(dx1, dx1)), float(np.dot(dx2, dx2)), float(np.dot(dx1, dx2))
            det = s11 * s22 - s12 * s12
            if det <= 1e-12 * max(s11 * s22, 1.0):
                continue
            c1, c2 = float(np.dot(dx1, dy)), float(np.dot(dx2, dy))
            b1 = (s22 * c1 - s12 * c2) / det
            b2 = (s11 * c2 - s12 * c1) / det
            d_oi = d_oi - b1 * m_r - b2 * (m_a - mxa)

        d_cm = d_oi[cm_m]
        if float(np.std(d_cm, ddof=1)) <= 1e-6:
            continue
        rms_d = float(np.sqrt(np.mean(d_cm * d_cm)))
        return True, False, float(d_oi[-1] / max(rms_d, 0.025))

    return True, True, np.nan


def _eval_single_stream_gate(cfg, raw_s, frz_s, gate_b, mean_start_idx, win_len, min_v, floor_raw, floor_rms, winsor_tanh3=False):
    h_oi = int(cfg["h_oi"])
    w0 = gate_b - win_len + 1
    we0 = w0 - 3 * h_oi
    if gate_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    rel_w0 = w0 - we0
    mean_rel = max(0, mean_start_idx - we0)
    x_ext = raw_s[we0:gate_b + 1]
    f_ext = frz_s[we0:gate_b + 1]
    hd_ext = np.isfinite(x_ext) | f_ext
    rch = _ema_reach(hd_ext, h_oi, mean_rel)
    if (not hd_ext[-1]) or int(np.sum(hd_ext[rel_w0:])) < min_v or (not rch[-1]) or int(np.sum(rch[rel_w0:])) < min_v:
        return False, False, np.nan
    if bool(f_ext[-1]):
        return True, True, np.nan
    nf_ext = np.isfinite(x_ext) & (~f_ext)
    cm_r = nf_ext[rel_w0:]
    if (not nf_ext[-1]) or int(np.sum(cm_r)) < min_v:
        return True, True, np.nan
    x_cm = x_ext[rel_w0:][cm_r]
    tail6 = x_ext[-6:][np.isfinite(x_ext[-6:])]
    if float(np.std(x_cm, ddof=1)) <= 1e-9 or (len(tail6) >= 3 and float(np.ptp(tail6)) <= 1e-12):
        return True, True, np.nan
    med_x = float(np.median(x_cm)) if cfg["use_med_center"] else 0.0
    sc_x = max(1.4826 * float(np.median(np.abs(x_cm - med_x))), 0.5 * _winsor_sd(x_cm), floor_raw)
    if winsor_tanh3:
        phi_ext = np.where(nf_ext, 3.0 * np.tanh((x_ext - med_x) / (3.0 * sc_x)), np.nan)
    else:
        phi_ext = np.where(nf_ext, np.tanh((x_ext - med_x) / (2.0 * sc_x)), np.nan)
    m_x = _ema_clip_free(phi_ext, h_oi, mean_rel)[rel_w0:]
    cm_m = np.isfinite(m_x)
    if (not cm_m[-1]) or int(np.sum(cm_m)) < min_v or float(np.std(m_x[cm_m], ddof=1)) <= 1e-6:
        return True, True, np.nan
    rms_x = float(np.sqrt(np.mean(m_x[cm_m] * m_x[cm_m])))
    return True, False, float(m_x[-1] / max(rms_x, floor_rms))


def _update_wave(wave_dir, wave_age, break_up, break_dn, stop_up, stop_dn):
    if break_up:
        if wave_dir != 1:
            return 1, 0
        return 1, wave_age + 1
    if break_dn:
        if wave_dir != -1:
            return -1, 0
        return -1, wave_age + 1
    if wave_dir == 1:
        if stop_up:
            return 0, -1
        return 1, wave_age + 1
    if wave_dir == -1:
        if stop_dn:
            return 0, -1
        return -1, wave_age + 1
    return 0, -1


def target_weights(ctx, params=None):
    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        idx_empty = close_df.index if close_df is not None else pd.Index([], dtype=np.int64)
        return pd.DataFrame(0.0, index=idx_empty, columns=SYMBOLS, dtype=np.float64)
    params = params or {}
    prof_name = str(params.get("profile") or "p01")
    cfg = PROFILES[prof_name]

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = raw_start_ms + 27 * BLOCK_MS
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    h_origin_ms = int(bar_close_ms[0])
    h_pos = ((bar_close_ms - h_origin_ms) // BAR_MS).astype(np.int64)
    n_h = int(h_pos[-1]) + 1

    bar_cid = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    blk_cid_origin = int(bar_cid[0])
    n_b = int(bar_cid[-1] - blk_cid_origin) + 1
    blk_close_ms = (blk_cid_origin + np.arange(n_b, dtype=np.int64)) * BLOCK_MS + shift_ms
    blk_has_close = np.zeros(n_b, dtype=bool)
    blk_close_bar = np.full(n_b, -1, dtype=np.int64)
    blk_close_h = np.full(n_b, -1, dtype=np.int64)
    is_blk_close = (bar_close_ms - shift_ms) % BLOCK_MS == 0
    for i in np.where(is_blk_close)[0]:
        b = int(bar_cid[i] - blk_cid_origin)
        blk_has_close[b] = True
        blk_close_bar[b] = int(i)
        blk_close_h[b] = int(h_pos[i])
    mean_start_idx = int(np.searchsorted(blk_close_ms, mean_start_ms, side="left"))

    n_s = len(SYMBOLS)
    px_1h = np.full((n_s, n_h), np.nan, dtype=np.float64)
    r_1h = np.full((n_s, n_h), np.nan, dtype=np.float64)
    sig_1h = np.full((n_s, n_h), np.nan, dtype=np.float64)
    px_4h = np.full((n_s, n_b), np.nan, dtype=np.float64)
    r_4h = np.full((n_s, n_b), np.nan, dtype=np.float64)
    rv_4h = np.full((n_s, n_b), np.nan, dtype=np.float64)
    rv_frz = np.zeros((n_s, n_b), dtype=bool)

    for si, sym in enumerate(SYMBOLS):
        if sym not in close_df.columns:
            continue
        p_raw = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64).copy()
        p_raw[~np.isfinite(p_raw) | (p_raw <= 0.0)] = np.nan
        px_1h[si, h_pos] = p_raw
        r_1h[si], sig_1h[si] = _compute_1h_sigma_eff(px_1h[si])
        for b in range(n_b):
            if blk_has_close[b]:
                px_4h[si, b] = p_raw[blk_close_bar[b]]
            if b >= 1 and blk_close_ms[b] >= raw_start_ms and np.isfinite(px_4h[si, b]) and np.isfinite(px_4h[si, b - 1]):
                lr = float(np.log(px_4h[si, b] / px_4h[si, b - 1]))
                if abs(lr) <= 1.0:
                    r_4h[si, b] = lr
            if blk_has_close[b] and cfg["mode"] == "w180_rvol":
                hc = int(blk_close_h[b])
                r24 = r_1h[si, max(0, hc - 23):hc + 1]
                rf = r24[np.isfinite(r24)]
                if len(rf) >= 12:
                    msq = float(np.mean(rf * rf))
                    if msq <= 1e-24:
                        rv_frz[si, b] = True
                    else:
                        rv_4h[si, b] = 0.5 * float(np.log(msq))

    do_1h = hr_frz = do_4h = blk_frz = m5_raw = m5_frz = None
    do1_4 = hf1_4 = r1_4 = None
    if cfg["mode"] == "hb_oi":
        do_1h, hr_frz, do_4h, blk_frz = _ingest_hb_oi(
            ctx, cfg["venues"], bar_open_ms, bar_close_ms, h_origin_ms, n_h,
            blk_cid_origin, n_b, blk_has_close, blk_close_ms, shift_ms, raw_start_ms,
        )
        if cfg["oi_metric"] == "er_1h":
            n_v = len(cfg["venues"])
            do1_4 = np.full((n_s, n_v, n_b, 4), np.nan, dtype=np.float64)
            hf1_4 = np.zeros((n_s, n_v, n_b, 4), dtype=bool)
            r1_4 = np.full((n_s, n_b, 4), np.nan, dtype=np.float64)
            for b in range(n_b):
                if blk_has_close[b] and blk_close_h[b] >= 3 and blk_close_ms[b] >= raw_start_ms:
                    hc = int(blk_close_h[b])
                    r1_4[:, b, :] = r_1h[:, hc - 3:hc + 1]
                    do1_4[:, :, b, :] = do_1h[:, :, hc - 3:hc + 1]
                    hf1_4[:, :, b, :] = hr_frz[:, :, hc - 3:hc + 1]
    elif cfg["mode"] == "m5_oi":
        m5_raw, m5_frz = _ingest_metrics_5m(
            ctx, close_df, bar_close_ms, blk_cid_origin, n_b, blk_has_close, blk_close_bar, blk_close_ms, shift_ms, raw_start_ms, "oi"
        )
    elif cfg["mode"] == "m5_global":
        m5_raw, m5_frz = _ingest_metrics_5m(
            ctx, close_df, bar_close_ms, blk_cid_origin, n_b, blk_has_close, blk_close_bar, blk_close_ms, shift_ms, raw_start_ms, "global_account_ls_ratio"
        )

    out_w = np.zeros((n_bars, n_s), dtype=np.float64)
    n_ent, n_ext = int(cfg["n_entry"]), int(cfg["n_exit"])
    min_ent, min_ext = int(np.ceil(0.75 * n_ent)), int(np.ceil(0.75 * n_ext))
    delay_b, pre_shift = int(cfg["delay_b"]), int(cfg["pre_shift"])
    max_hold_ms = (10 + delay_b) * BLOCK_MS

    for si in range(n_s):
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_exit_ts = None
        wave_dir = 0
        wave_age = -1

        for i in range(n_bars):
            ts_now = int(bar_close_ms[i])
            hi = int(h_pos[i])
            px_now = px_1h[si, hi]

            if (not np.isfinite(px_now)) or px_now <= 0.0:
                dir_state, locked_w, locked_sigma, last_valid_exit_ts, wave_dir, wave_age = 0, 0.0, np.nan, None, 0, -1
                out_w[i, si] = 0.0
                continue

            if is_blk_close[i] and ts_now < active_start_ms:
                b_pre = int(bar_cid[i] - blk_cid_origin) - delay_b
                if b_pre >= n_ent and np.isfinite(px_4h[si, b_pre]) and px_4h[si, b_pre] > 0.0:
                    we_s = px_4h[si, b_pre - n_ent:b_pre]
                    we_f = we_s[np.isfinite(we_s) & (we_s > 0.0)]
                    wx_s = px_4h[si, b_pre - n_ext:b_pre]
                    wx_f = wx_s[np.isfinite(wx_s) & (wx_s > 0.0)]
                    if len(we_f) >= min_ent and len(wx_f) >= min_ext:
                        pv = float(px_4h[si, b_pre])
                        wave_dir, wave_age = _update_wave(
                            wave_dir, wave_age,
                            pv > float(np.max(we_f)), pv < float(np.min(we_f)),
                            pv < float(np.min(wx_f)), pv > float(np.max(wx_f)),
                        )
                out_w[i, si] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0 and (last_valid_exit_ts is None or (ts_now - last_valid_exit_ts) > max_hold_ms):
                dir_state, locked_w, locked_sigma, last_valid_exit_ts = 0, 0.0, np.nan, None
                flushed_outage = True

            fresh_action = False
            if is_blk_close[i] and ts_now >= active_start_ms and (not flushed_outage):
                b = int(bar_cid[i] - blk_cid_origin)
                eval_b = b - delay_b
                gate_b = eval_b - pre_shift
                h_gate = int(blk_close_h[gate_b]) if (0 <= gate_b < n_b) else -1

                p24 = px_1h[si, max(0, hi - 23):hi + 1]
                p24f = p24[np.isfinite(p24) & (p24 > 0.0)]
                price_flat = (hi >= 23 and len(p24f) < 2) or (
                    len(p24f) >= 2 and (float(np.median(p24f)) <= 1e-30 or float(np.ptp(p24f)) <= 1e-12 * float(np.median(p24f)))
                )

                px_eval = px_4h[si, eval_b] if (0 <= eval_b < n_b) else np.nan
                px_ok = bool(np.isfinite(px_eval) and px_eval > 0.0)
                ent_ch_ok = exit_ch_ok = False
                hi_ent = lo_ent = hi_ext = lo_ext = np.nan
                ch_flat = False
                if eval_b >= n_ent:
                    we_s = px_4h[si, eval_b - n_ent:eval_b]
                    we_f = we_s[np.isfinite(we_s) & (we_s > 0.0)]
                    if len(we_f) >= min_ent:
                        ent_ch_ok = True
                        hi_ent, lo_ent = float(np.max(we_f)), float(np.min(we_f))
                if eval_b >= n_ext:
                    wx_s = px_4h[si, eval_b - n_ext:eval_b]
                    wx_f = wx_s[np.isfinite(wx_s) & (wx_s > 0.0)]
                    if len(wx_f) >= min_ext:
                        exit_ch_ok = True
                        hi_ext, lo_ext = float(np.max(wx_f)), float(np.min(wx_f))
                        med_c = float(np.median(wx_f))
                        ch_flat = (med_c <= 1e-30) or ((hi_ext - lo_ext) <= 1e-12 * med_c)

                break_up = bool(px_ok and ent_ch_ok and (px_eval > hi_ent))
                break_dn = bool(px_ok and ent_ch_ok and (px_eval < lo_ent))
                stop_up = bool(px_ok and exit_ch_ok and (px_eval < lo_ext))
                stop_dn = bool(px_ok and exit_ch_ok and (px_eval > hi_ext))
                if px_ok and ent_ch_ok and exit_ch_ok:
                    wave_dir, wave_age = _update_wave(wave_dir, wave_age, break_up, break_dn, stop_up, stop_dn)
                elif stop_up and wave_dir == 1:
                    wave_dir, wave_age = 0, -1
                elif stop_dn and wave_dir == -1:
                    wave_dir, wave_age = 0, -1

                if cfg["mode"] == "pure_donchian":
                    gate_valid, gate_flat, z_val = True, False, 0.0
                elif cfg["mode"] == "hb_oi":
                    gate_valid, gate_flat, z_val = _eval_oi_gate(
                        cfg, si, gate_b, h_gate, do_1h, hr_frz, do_4h, blk_frz, r_1h[si], r_4h[si], mean_start_idx, do1_4, hf1_4, r1_4
                    )
                elif cfg["mode"] == "w180_rvol":
                    gate_valid, gate_flat, z_val = _eval_single_stream_gate(
                        cfg, rv_4h[si], rv_frz[si], gate_b, 0, 1080, 540, 0.01, 0.05, winsor_tanh3=True
                    )
                elif cfg["mode"] == "m5_oi":
                    gate_valid, gate_flat, z_val = _eval_single_stream_gate(
                        cfg, m5_raw[si], m5_frz[si], gate_b, mean_start_idx, 540, 270, 0.001, 0.025, winsor_tanh3=False
                    )
                else:
                    gate_valid, gate_flat, z_val = _eval_single_stream_gate(
                        cfg, m5_raw[si], m5_frz[si], gate_b, mean_start_idx, 540, 270, 0.05, 0.06, winsor_tanh3=False
                    )

                exit_valid = bool(exit_ch_ok and px_ok)
                entry_valid = bool(gate_valid and (not gate_flat) and ent_ch_ok and exit_ch_ok and px_ok)

                if price_flat or ch_flat:
                    dir_state, locked_w, locked_sigma, last_valid_exit_ts, wave_dir, wave_age = 0, 0.0, np.nan, None, 0, -1
                    fresh_action = True
                elif gate_valid and gate_flat:
                    if exit_valid:
                        last_valid_exit_ts = ts_now
                    dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                    fresh_action = True
                else:
                    if exit_valid:
                        last_valid_exit_ts = ts_now

                    fresh_up = bool(wave_dir == 1 and wave_age == 0) if cfg["onset_only"] else break_up
                    fresh_dn = bool(wave_dir == -1 and wave_age == 0) if cfg["onset_only"] else break_dn

                    long_trig = short_trig = False
                    if entry_valid:
                        th = float(cfg["theta_oi"])
                        if cfg["mode"] == "pure_donchian":
                            l_ok = s_ok = True
                        elif cfg["mode"] == "w180_rvol":
                            l_ok = s_ok = bool(z_val >= th)
                        elif cfg["mode"] == "m5_global":
                            l_ok = bool(z_val >= th)
                            s_ok = bool(-z_val >= th)
                        elif cfg["gate_mode"] == "sym_expand":
                            l_ok = s_ok = bool(z_val >= th)
                        elif cfg["gate_mode"] == "sym_comp":
                            l_ok = s_ok = bool(z_val < th)
                        elif cfg["gate_mode"] == "asym_uncrowded":
                            l_ok = bool(-z_val >= th)
                            s_ok = bool(z_val >= th)
                        else:
                            l_ok = s_ok = bool(-z_val >= th)
                        long_trig = bool(fresh_up and l_ok)
                        short_trig = bool(fresh_dn and s_ok)

                    sig_now = sig_1h[si, hi]
                    sig_ok = bool(np.isfinite(sig_now))

                    if dir_state == 1:
                        if short_trig:
                            if sig_ok:
                                eff = max(float(sig_now), 0.15)
                                dir_state, locked_w, locked_sigma = -1, min(0.175, 0.06 / eff), eff
                            else:
                                dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            fresh_action = True
                        elif stop_up or (cfg["onset_only"] and fresh_dn):
                            dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            fresh_action = True
                    elif dir_state == -1:
                        if long_trig:
                            if sig_ok:
                                eff = max(float(sig_now), 0.15)
                                dir_state, locked_w, locked_sigma = 1, min(0.175, 0.06 / eff), eff
                            else:
                                dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            fresh_action = True
                        elif stop_dn or (cfg["onset_only"] and fresh_up):
                            dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            fresh_action = True
                    else:
                        if long_trig and sig_ok:
                            eff = max(float(sig_now), 0.15)
                            dir_state, locked_w, locked_sigma = 1, min(0.175, 0.06 / eff), eff
                            fresh_action = True
                        elif short_trig and sig_ok:
                            eff = max(float(sig_now), 0.15)
                            dir_state, locked_w, locked_sigma = -1, min(0.175, 0.06 / eff), eff
                            fresh_action = True

            if dir_state != 0 and (last_valid_exit_ts is None or (ts_now - last_valid_exit_ts) >= max_hold_ms):
                dir_state, locked_w, locked_sigma, last_valid_exit_ts = 0, 0.0, np.nan, None
                fresh_action = True

            if dir_state != 0 and (not fresh_action):
                sig_now = sig_1h[si, hi]
                if np.isfinite(sig_now) and np.isfinite(locked_sigma):
                    eff_now = max(float(sig_now), 0.15)
                    if eff_now >= 1.50 * locked_sigma:
                        locked_w = min(locked_w, min(0.175, 0.06 / eff_now), locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now

            out_w[i, si] = float(dir_state) * locked_w if dir_state != 0 else 0.0

    gross = np.sum(np.abs(out_w), axis=1)
    over = gross > 1.0
    if np.any(over):
        out_w[over] = out_w[over] / gross[over, None]
    if cfg["negate_final"]:
        out_w = -out_w
    elif cfg["leg_only"] == "long":
        out_w = np.where(out_w > 0.0, out_w, 0.0)
    elif cfg["leg_only"] == "short":
        out_w = np.where(out_w < 0.0, out_w, 0.0)

    out_df = pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
    cols_out = [s for s in SYMBOLS if s in close_df.columns]
    return out_df[cols_out]
