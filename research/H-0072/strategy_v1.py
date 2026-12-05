import itertools

import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_funding_rate@binance_perp_stable",
    "hb_funding_rate@binance_perp_coin",
    "hb_funding_rate@bybit_perp_coin",
    "hb_global_accounts@binance_perp_stable",
    "hb_global_accounts@binance_perp_coin",
    "hb_global_accounts@bybit_perp_coin",
    "funding",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLK_MS = 28_800_000
CHUNK_ROWS = 2_000_000
CORE3_F = ("binance_perp_stable", "binance_perp_coin", "bybit_perp_coin")
BASE_RAW_UTC_MS = 1_703_289_600_000
BASE_MEAN_UTC_MS = 1_704_585_600_000
BASE_ACTIVE_UTC_MS = 1_715_731_200_000
BYBIT_HACK_START_MS = 1_740_096_000_000
BYBIT_HACK_END_MS = 1_740_355_200_000
FLOOR_F = 0.002
FLOOR_F_STAT = 0.005
FLOOR_G = 0.25
FLOOR_RMS = 0.25
STAT_BASE_PCT = 0.01
W_CAP = 0.175
VOL_TGT = 0.06
VOL_FLR = 0.15


def _profiles():
    base = dict(
        mode="q_cov",
        h_ema=9,
        delay_b=0,
        shift_h=7,
        venues=(0, 1, 2),
        min_v=2,
        req_coin=True,
        f_col="indicative_funding_rate",
        use_stat_base=False,
        euphoria_cap=None,
        orth_mode="none",
        sgn=1.0,
        leg="both",
        th_q=0.25,
        th_1d=1.00,
    )

    def mk(**kw):
        d = dict(base)
        d.update(kw)
        return d

    return {
        "p01": mk(),
        "p02": mk(h_ema=6),
        "p03": mk(h_ema=15),
        "p04": mk(delay_b=1),
        "p05": mk(mode="native_twin", shift_h=1),
        "p06": mk(mode="kl_x_m5_glob"),
        "p07": mk(mode="kl_trend_only"),
        "p08": mk(mode="kl_w180_rvol"),
        "p09": mk(mode="m5_glob_only"),
        "p10": mk(mode="q2_q4_comp", sgn=1.0),
        "p11": mk(mode="q2_q4_comp", sgn=-1.0),
        "p12": mk(mode="hb_glob_only"),
        "p13": mk(mode="lin_cov_spread"),
        "p14": mk(mode="per_venue_conj"),
        "p15": mk(mode="hb_fund_only"),
        "p16": mk(orth_mode="ret_1var"),
        "p17": mk(orth_mode="ret_vol_2var"),
        "p18": mk(euphoria_cap=2.0),
        "p19": mk(use_stat_base=True),
        "p20": mk(shift_h=4),
        "p21": mk(shift_h=1, f_col="funding_rate"),
        "p22": mk(venues=(0, 1), min_v=2, req_coin=True),
        "p23": mk(min_v=3),
        "p24": mk(venues=(1, 2), min_v=2, req_coin=True),
        "p25": mk(venues=(0,), min_v=1, req_coin=False),
        "p26": mk(venues=(1,), min_v=1, req_coin=True),
        "p27": mk(venues=(2,), min_v=1, req_coin=True),
        "p28": mk(sgn=-1.0),
        "p29": mk(leg="long"),
        "p30": mk(leg="short"),
    }


def _index_to_ms(idx):
    if pd.api.types.is_integer_dtype(idx):
        if idx.isna().any():
            raise ValueError("Null integer timestamp index")
        arr = idx.to_numpy(dtype=np.int64, copy=True)
        med = float(np.median(arr)) if arr.size > 0 else 0.0
        if med > 1e14:
            return arr // 1_000_000
        if med > 1e11:
            return arr
        return arr * 1000
    dt = pd.to_datetime(idx, utc=True)
    if dt.isna().any():
        raise ValueError("NaT timestamp index")
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64, copy=True)


def _series_to_ms(ser):
    n = len(ser)
    out = np.full(n, -1, dtype=np.int64)
    if n == 0:
        return out
    if pd.api.types.is_datetime64_any_dtype(ser.dtype):
        dt = pd.to_datetime(ser, utc=True, errors="coerce")
        ok = dt.notna().to_numpy(dtype=bool, copy=True)
        if np.any(ok):
            epoch = pd.Timestamp("1970-01-01", tz="UTC")
            sel = np.flatnonzero(ok)
            out[sel] = ((dt.iloc[sel] - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64, copy=True)
        return out
    if pd.api.types.is_integer_dtype(ser.dtype):
        ok = ser.notna().to_numpy(dtype=bool, copy=True)
        if np.any(ok):
            sel = np.flatnonzero(ok)
            vals = ser.iloc[sel].to_numpy(dtype=np.int64, copy=True)
            med = float(np.median(vals))
            if med > 1e14:
                out[sel] = vals // 1_000_000
            elif med > 1e11:
                out[sel] = vals
            else:
                out[sel] = vals * 1000
        return out
    num = pd.to_numeric(ser, errors="coerce").to_numpy(dtype=np.float64, copy=True)
    ok_num = np.isfinite(num)
    if np.any(ok_num):
        vals = num[ok_num]
        med = float(np.median(vals))
        if med > 1e14:
            out[ok_num] = np.floor(vals / 1_000_000.0).astype(np.int64)
        elif med > 1e11:
            out[ok_num] = np.rint(vals).astype(np.int64)
        else:
            out[ok_num] = np.rint(vals * 1000.0).astype(np.int64)
    if not np.all(ok_num):
        rem = np.flatnonzero(~ok_num)
        dt = pd.to_datetime(ser.iloc[rem], utc=True, errors="coerce")
        ok_dt = dt.notna().to_numpy(dtype=bool, copy=True)
        if np.any(ok_dt):
            epoch = pd.Timestamp("1970-01-01", tz="UTC")
            sel = np.flatnonzero(ok_dt)
            out[rem[sel]] = ((dt.iloc[sel] - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64, copy=True)
    return out


def _ema_clip_free(x, h_half, min_w_frac=0.50):
    klen = 3 * h_half + 1
    w = np.power(2.0, -np.arange(klen, dtype=np.float64) / float(h_half))
    w_sum = float(np.sum(w))
    fin = np.isfinite(x)
    x0 = np.where(fin, x, 0.0)
    pad = np.zeros(klen - 1, dtype=np.float64)
    num = np.convolve(np.concatenate([pad, x0]), w, mode="valid")
    den = np.convolve(np.concatenate([pad, fin.astype(np.float64)]), w, mode="valid")
    ok = fin & (den >= min_w_frac * w_sum) & (den > 0.0)
    return np.where(ok, num / np.where(den > 0.0, den, 1.0), np.nan)


def _ema_reach(mask_bool, h_half, min_w_frac=0.50):
    klen = 3 * h_half + 1
    w = np.power(2.0, -np.arange(klen, dtype=np.float64) / float(h_half))
    w_sum = float(np.sum(w))
    pad = np.zeros(klen - 1, dtype=np.float64)
    den = np.convolve(np.concatenate([pad, mask_bool.astype(np.float64)]), w, mode="valid")
    return mask_bool & (den >= min_w_frac * w_sum)


def _winsor_mad_scale(arr, ref_center, floor_val):
    diff = arr - ref_center
    mad = float(np.median(np.abs(diff)))
    if arr.size >= 2:
        q05, q95 = np.quantile(arr, [0.05, 0.95])
        w_arr = np.clip(arr, q05, q95)
        sd_w = float(np.std(w_arr, ddof=1))
    else:
        sd_w = 0.0
    return max(1.4826 * mad, 0.5 * sd_w, floor_val)


def _gs_orth_unit_rms(y_cm, x1_cm, x2_cm=None):
    sy = float(np.sqrt(np.mean(y_cm * y_cm)))
    if not np.isfinite(sy) or sy <= 1e-12:
        return None
    yn = y_cm / sy
    s1 = float(np.sqrt(np.mean(x1_cm * x1_cm)))
    if not np.isfinite(s1) or s1 <= 1e-12:
        return None
    x1n = x1_cm / s1
    b1 = float(np.clip(np.mean(yn * x1n), -2.0, 2.0))
    if x2_cm is not None:
        x2o = x2_cm - float(np.mean(x2_cm * x1n)) * x1n
        s2 = float(np.sqrt(np.mean(x2o * x2o)))
        if np.isfinite(s2) and s2 > 1e-12:
            x2n = x2o / s2
            b2 = float(np.clip(np.mean(yn * x2n), -2.0, 2.0))
            return sy * (yn - b1 * x1n - b2 * x2n)
    return sy * (yn - b1 * x1n)


def _prep_lut(series, targets):
    t_map = {name: i for i, name in enumerate(targets)}
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = series.cat.categories
        codes = series.cat.codes.to_numpy(copy=False)
        if len(cats) == 0:
            return codes, np.full(1, -1, dtype=np.int16)
        lut = np.array([t_map.get(str(c), -1) for c in cats], dtype=np.int16)
        return codes, lut
    codes, uniques = pd.factorize(series, sort=False)
    codes = np.asarray(codes)
    if len(uniques) == 0:
        return codes, np.full(1, -1, dtype=np.int16)
    lut = np.array([t_map.get(str(u), -1) for u in uniques], dtype=np.int16)
    return codes, lut


def _map_codes(codes, lut, st, en):
    c = codes[st:en]
    ok = c >= 0
    safe = np.where(ok, c, 0)
    return np.where(ok, lut[safe], np.int16(-1))


def _dedup_keep_last_3key(b_arr, av_arr, ts_arr):
    n = b_arr.size
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    is_mono = bool(np.all(
        (b_arr[1:] > b_arr[:-1])
        | ((b_arr[1:] == b_arr[:-1]) & (av_arr[1:] > av_arr[:-1]))
        | ((b_arr[1:] == b_arr[:-1]) & (av_arr[1:] == av_arr[:-1]) & (ts_arr[1:] >= ts_arr[:-1]))
    ))
    order = np.arange(n, dtype=np.int64) if is_mono else np.lexsort((ts_arr, av_arr, b_arr))
    bs, avs, tss = b_arr[order], av_arr[order], ts_arr[order]
    keep = np.empty(n, dtype=bool)
    keep[:-1] = (bs[:-1] != bs[1:]) | (avs[:-1] != avs[1:]) | (tss[:-1] != tss[1:])
    keep[-1] = True
    return order[keep]


def _scan_funding_freeze_32h(raw_arr):
    n_blk = raw_arr.size
    frz = np.zeros(n_blk, dtype=bool)
    for b in range(n_blk):
        if not np.isfinite(raw_arr[b]):
            continue
        sl = raw_arr[max(0, b - 4):b + 1]
        fv = sl[np.isfinite(sl)]
        if fv.size >= 4 and (float(np.max(fv) - np.min(fv)) <= 1e-12):
            val = float(raw_arr[b])
            if abs(val - STAT_BASE_PCT) > 5e-4 and abs(val) > 5e-4:
                frz[b] = True
    return frz


def _scan_global_freeze_32h(raw_arr, intra_flat):
    n_blk = raw_arr.size
    frz = np.zeros(n_blk, dtype=bool)
    for b in range(n_blk):
        if not np.isfinite(raw_arr[b]):
            continue
        sl = raw_arr[max(0, b - 3):b + 1]
        fin = np.isfinite(sl)
        fv = sl[fin]
        sl_if = intra_flat[max(0, b - 3):b + 1][fin]
        c2 = sl_if.size >= 2 and bool(sl_if[-1]) and bool(sl_if[-2])
        if c2 or (fv.size >= 3 and float(np.max(fv) - np.min(fv)) <= 1e-12):
            frz[b] = True
    return frz


def _block_index_rows(st, en, s_codes, s_lut, e_codes, e_lut, v_codes, v_lut, col_ts, col_av, bar_close_ms, block_close_ms, blk_has_close, shift_ms, raw_start_ms, c_first_id, n_blk, max_close_ms, final_hour_only):
    sc = _map_codes(s_codes, s_lut, st, en)
    ec = _map_codes(e_codes, e_lut, st, en)
    vc = _map_codes(v_codes, v_lut, st, en)
    m0 = (sc >= 0) & (ec >= 0) & (vc == 0)
    if not np.any(m0):
        return None
    idx = np.flatnonzero(m0)
    sc_i, ec_i = sc[idx], ec[idx]
    del sc, ec, vc, m0
    pos_abs = idx + st
    ts_i = _series_to_ms(col_ts.iloc[pos_abs])
    av_i = _series_to_ms(col_av.iloc[pos_abs])
    ok_t = (ts_i > 0) & (av_i > 0) & (av_i <= max_close_ms) & (av_i >= ts_i)
    if not np.any(ok_t):
        return None
    kt = np.flatnonzero(ok_t)
    pos_k = pos_abs[kt]
    sc_k, ec_k = sc_i[kt], ec_i[kt]
    ts_k, av_k = ts_i[kt], av_i[kt]
    del idx, pos_abs, sc_i, ec_i, ts_i, av_i, ok_t, kt
    pos = np.searchsorted(bar_close_ms, av_k, side="left")
    in_r = pos < bar_close_ms.size
    pos_c = np.where(in_r, pos, 0)
    b_cid_av = (av_k - shift_ms - 1) // BLK_MS + 1
    b_cid_bar = (bar_close_ms[pos_c] - shift_ms - 1) // BLK_MS + 1
    b_idx = b_cid_av - c_first_id
    ok_b = in_r & (b_cid_av == b_cid_bar) & (b_idx >= 0) & (b_idx < n_blk)
    b_idx_c = np.where(ok_b, b_idx, 0)
    ok_w = ok_b & blk_has_close[b_idx_c] & (block_close_ms[b_idx_c] >= raw_start_ms)
    if final_hour_only:
        ok_w = ok_w & (av_k > block_close_ms[b_idx_c] - BAR_MS) & (av_k <= block_close_ms[b_idx_c])
    if not np.any(ok_w):
        return None
    kw = np.flatnonzero(ok_w)
    return pos_k[kw], sc_k[kw], ec_k[kw], b_idx[kw], av_k[kw], ts_k[kw]


def _ingest_hb_funding(ctx, bar_close_ms, block_close_ms, blk_has_close, shift_ms, f_col, raw_start_ms, bybit_q):
    n_blk = block_close_ms.size
    max_close_ms = int(bar_close_ms[-1])
    c_first_id = int((block_close_ms[0] - shift_ms) // BLK_MS)
    raw_f = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
    corrupt = np.zeros((2, 3, n_blk), dtype=bool)
    buf = [[([], [], [], []) for _ in range(3)] for _ in range(2)]
    df = ctx.hyblock("hb_funding_rate")
    if df is not None and len(df) > 0:
        n_rows = len(df)
        s_codes, s_lut = _prep_lut(df["symbol"], SYMBOLS)
        e_codes, e_lut = _prep_lut(df["exchange"], CORE3_F)
        v_codes, v_lut = _prep_lut(df["variant"], ("native",))
        col_ts = df["ts"]
        col_av = df["available_ts"]
        col_v = df[f_col]
        for st in range(0, n_rows, CHUNK_ROWS):
            en = min(st + CHUNK_ROWS, n_rows)
            res = _block_index_rows(
                st, en, s_codes, s_lut, e_codes, e_lut, v_codes, v_lut, col_ts, col_av,
                bar_close_ms, block_close_ms, blk_has_close, shift_ms, raw_start_ms,
                c_first_id, n_blk, max_close_ms, True,
            )
            if res is None:
                continue
            pos_w, sc_w, ec_w, bi_w, av_w, ts_w = res
            raw_ser = col_v.iloc[pos_w]
            non_null = raw_ser.notna().to_numpy(dtype=bool, copy=True)
            v_num = pd.to_numeric(raw_ser, errors="coerce").to_numpy(dtype=np.float64, copy=True)
            bad = non_null & (~np.isfinite(v_num) | (np.abs(v_num) > 5.0))
            if np.any(bad):
                for s_b, e_b, bi_b in zip(sc_w[bad], ec_w[bad], bi_w[bad]):
                    corrupt[s_b, e_b, bi_b] = True
            for s_id in (0, 1):
                for e_id in (0, 1, 2):
                    m_se = (sc_w == s_id) & (ec_w == e_id)
                    if np.any(m_se):
                        buf[s_id][e_id][0].append(bi_w[m_se])
                        buf[s_id][e_id][1].append(av_w[m_se])
                        buf[s_id][e_id][2].append(ts_w[m_se])
                        buf[s_id][e_id][3].append(v_num[m_se])
            del res, pos_w, sc_w, ec_w, bi_w, av_w, ts_w, raw_ser, non_null, v_num, bad
        del s_codes, e_codes, v_codes, col_ts, col_av, col_v
    del df
    min_cnt = 1 if f_col == "funding_rate" else 5
    for s_id in (0, 1):
        for e_id in (0, 1, 2):
            if not buf[s_id][e_id][0]:
                continue
            b_all = np.concatenate(buf[s_id][e_id][0])
            av_all = np.concatenate(buf[s_id][e_id][1])
            ts_all = np.concatenate(buf[s_id][e_id][2])
            v_all = np.concatenate(buf[s_id][e_id][3])
            buf[s_id][e_id] = None
            keep = _dedup_keep_last_3key(b_all, av_all, ts_all)
            bk, vk = b_all[keep], v_all[keep]
            fin = np.isfinite(vk)
            bk, vk = bk[fin], vk[fin]
            if bk.size > 0:
                u_b, starts, counts = np.unique(bk, return_index=True, return_counts=True)
                for ub, st_i, cnt in zip(u_b, starts, counts):
                    if not corrupt[s_id, e_id, ub] and cnt >= min_cnt:
                        sl = vk[st_i:st_i + cnt]
                        raw_f[s_id, e_id, ub] = float(sl[-1]) if f_col == "funding_rate" else float(np.median(sl))
            del b_all, av_all, ts_all, v_all, keep, bk, vk
        raw_f[s_id, 2, bybit_q] = np.nan
    blk_frz = np.zeros((2, 3, n_blk), dtype=bool)
    for s_id in (0, 1):
        for e_id in (0, 1, 2):
            blk_frz[s_id, e_id] = _scan_funding_freeze_32h(raw_f[s_id, e_id])
    return np.where(blk_frz, np.nan, raw_f), blk_frz


def _ingest_hb_global(ctx, bar_close_ms, block_close_ms, blk_has_close, shift_ms, raw_start_ms, bybit_q):
    n_blk = block_close_ms.size
    max_close_ms = int(bar_close_ms[-1])
    c_first_id = int((block_close_ms[0] - shift_ms) // BLK_MS)
    raw_g = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
    intra_flat = np.zeros((2, 3, n_blk), dtype=bool)
    corrupt = np.zeros((2, 3, n_blk), dtype=bool)
    buf = [[([], [], [], [], [], []) for _ in range(3)] for _ in range(2)]
    df = ctx.hyblock("hb_global_accounts")
    if df is not None and len(df) > 0:
        n_rows = len(df)
        s_codes, s_lut = _prep_lut(df["symbol"], SYMBOLS)
        e_codes, e_lut = _prep_lut(df["exchange"], CORE3_F)
        v_codes, v_lut = _prep_lut(df["variant"], ("native",))
        col_ts = df["ts"]
        col_av = df["available_ts"]
        col_lp = df["long_pct"]
        col_sp = df["short_pct"]
        col_lr = df["ls_ratio"]
        for st in range(0, n_rows, CHUNK_ROWS):
            en = min(st + CHUNK_ROWS, n_rows)
            res = _block_index_rows(
                st, en, s_codes, s_lut, e_codes, e_lut, v_codes, v_lut, col_ts, col_av,
                bar_close_ms, block_close_ms, blk_has_close, shift_ms, raw_start_ms,
                c_first_id, n_blk, max_close_ms, False,
            )
            if res is None:
                continue
            pos_w, sc_w, ec_w, bi_w, av_w, ts_w = res
            lp_s, sp_s, lr_s = col_lp.iloc[pos_w], col_sp.iloc[pos_w], col_lr.iloc[pos_w]
            lp_nn = lp_s.notna().to_numpy(dtype=bool, copy=True)
            sp_nn = sp_s.notna().to_numpy(dtype=bool, copy=True)
            lr_nn = lr_s.notna().to_numpy(dtype=bool, copy=True)
            lp = pd.to_numeric(lp_s, errors="coerce").to_numpy(dtype=np.float64, copy=True)
            sp = pd.to_numeric(sp_s, errors="coerce").to_numpy(dtype=np.float64, copy=True)
            lr = pd.to_numeric(lr_s, errors="coerce").to_numpy(dtype=np.float64, copy=True)
            bad = (
                (lp_nn & (~np.isfinite(lp) | (lp < 0.0) | (lp > 100.5)))
                | (sp_nn & (~np.isfinite(sp) | (sp < 0.0) | (sp > 100.5)))
                | (lr_nn & (~np.isfinite(lr) | (lr < 0.0)))
            )
            if np.any(bad):
                for s_b, e_b, bi_b in zip(sc_w[bad], ec_w[bad], bi_w[bad]):
                    corrupt[s_b, e_b, bi_b] = True
            for s_id in (0, 1):
                for e_id in (0, 1, 2):
                    m_se = (sc_w == s_id) & (ec_w == e_id)
                    if np.any(m_se):
                        buf[s_id][e_id][0].append(bi_w[m_se])
                        buf[s_id][e_id][1].append(av_w[m_se])
                        buf[s_id][e_id][2].append(ts_w[m_se])
                        buf[s_id][e_id][3].append(lp[m_se])
                        buf[s_id][e_id][4].append(sp[m_se])
                        buf[s_id][e_id][5].append(lr[m_se])
            del res, pos_w, sc_w, ec_w, bi_w, av_w, ts_w, lp_s, sp_s, lr_s, lp_nn, sp_nn, lr_nn, lp, sp, lr, bad
        del s_codes, e_codes, v_codes, col_ts, col_av, col_lp, col_sp, col_lr
    del df
    min_prints = (24, 24, 6)
    for s_id in (0, 1):
        for e_id in (0, 1, 2):
            if not buf[s_id][e_id][0]:
                continue
            b_all = np.concatenate(buf[s_id][e_id][0])
            av_all = np.concatenate(buf[s_id][e_id][1])
            ts_all = np.concatenate(buf[s_id][e_id][2])
            lp_a = np.concatenate(buf[s_id][e_id][3])
            sp_a = np.concatenate(buf[s_id][e_id][4])
            lr_a = np.concatenate(buf[s_id][e_id][5])
            buf[s_id][e_id] = None
            keep = _dedup_keep_last_3key(b_all, av_all, ts_all)
            bk, avk, tsk = b_all[keep], av_all[keep], ts_all[keep]
            lpk, spk, lrk = lp_a[keep], sp_a[keep], lr_a[keep]
            has_pos = (
                (np.isfinite(lpk) & (lpk > 0.0))
                | (np.isfinite(spk) & (spk > 0.0))
                | (np.isfinite(lrk) & (lrk > 0.0))
            )
            bk, avk, tsk = bk[has_pos], avk[has_pos], tsk[has_pos]
            lpk, spk, lrk = lpk[has_pos], spk[has_pos], lrk[has_pos]
            if bk.size > 0:
                s100 = np.isfinite(lpk) & np.isfinite(spk) & (lpk + spk >= 98.5) & (lpk + spk <= 101.5)
                s001 = (~s100) & np.isfinite(lpk) & np.isfinite(spk) & (lpk + spk >= 0.985) & (lpk + spk <= 1.015)
                flr = (~s100) & (~s001) & np.isfinite(lrk) & (lrk > 0.0) & (lrk <= 1000.0)
                peff = np.where(
                    s100,
                    np.clip(lpk, 0.0, 100.0),
                    np.where(
                        s001,
                        np.clip(100.0 * lpk, 0.0, 100.0),
                        np.where(flr, 100.0 * lrk / (1.0 + lrk), np.nan),
                    ),
                )
                u_b, starts, counts = np.unique(bk, return_index=True, return_counts=True)
                for ub, st_i, cnt in zip(u_b, starts, counts):
                    if corrupt[s_id, e_id, ub]:
                        continue
                    sl_p = peff[st_i:st_i + cnt]
                    ok_p = np.isfinite(sl_p)
                    n_ok = int(np.sum(ok_p))
                    n_anom = cnt - n_ok
                    if n_anom > 0.10 * cnt or n_ok == 0:
                        continue
                    b5 = tsk[st_i:st_i + cnt][ok_p] // 300_000
                    av5 = avk[st_i:st_i + cnt][ok_p]
                    ts5 = tsk[st_i:st_i + cnt][ok_p]
                    p5 = sl_p[ok_p]
                    ord5 = np.lexsort((ts5, av5, b5))
                    b5s = b5[ord5]
                    k5 = np.empty(b5s.size, dtype=bool)
                    k5[:-1] = b5s[:-1] != b5s[1:]
                    k5[-1] = True
                    vals = p5[ord5[k5]]
                    if vals.size >= min_prints[e_id]:
                        raw_g[s_id, e_id, ub] = float(np.median(vals))
                        if vals.size >= 6 and float(np.max(vals) - np.min(vals)) <= 1e-12:
                            intra_flat[s_id, e_id, ub] = True
            del b_all, av_all, ts_all, lp_a, sp_a, lr_a, keep
        raw_g[s_id, 2, bybit_q] = np.nan
    blk_frz = np.zeros((2, 3, n_blk), dtype=bool)
    for s_id in (0, 1):
        for e_id in (0, 1, 2):
            blk_frz[s_id, e_id] = _scan_global_freeze_32h(raw_g[s_id, e_id], intra_flat[s_id, e_id])
    return np.where(blk_frz, np.nan, raw_g), blk_frz


def _ingest_native_funding(ctx, close_index, blk_bar_idx, n_blk):
    raw_f = np.full((2, n_blk), np.nan, dtype=np.float64)
    fr_df = ctx.funding_rate
    ih_df = ctx.funding_interval_hours
    if fr_df is None or len(fr_df) == 0:
        return raw_f, np.zeros((2, n_blk), dtype=bool)
    fr_re = fr_df[SYMBOLS].reindex(close_index)
    fr_mat = np.vstack([pd.to_numeric(fr_re[s], errors="coerce").to_numpy(dtype=np.float64, copy=True) for s in SYMBOLS])
    if ih_df is not None and len(ih_df) > 0:
        ih_re = ih_df[SYMBOLS].reindex(close_index)
        ih_mat = np.vstack([pd.to_numeric(ih_re[s], errors="coerce").to_numpy(dtype=np.float64, copy=True) for s in SYMBOLS])
    else:
        ih_mat = np.full_like(fr_mat, 8.0)
    for b in range(n_blk):
        bi = int(blk_bar_idx[b])
        if bi < 0:
            continue
        for s_id in (0, 1):
            fr_v = fr_mat[s_id, bi]
            if not np.isfinite(fr_v):
                continue
            ih_v = ih_mat[s_id, bi]
            ih_eff = float(ih_v) if (np.isfinite(ih_v) and ih_v > 0.0) else 8.0
            pct_8h = 100.0 * float(fr_v) * (8.0 / ih_eff)
            if np.isfinite(pct_8h) and abs(pct_8h) <= 5.0:
                raw_f[s_id, b] = pct_8h
    blk_frz = np.zeros((2, n_blk), dtype=bool)
    for s_id in (0, 1):
        blk_frz[s_id] = _scan_funding_freeze_32h(raw_f[s_id])
    return np.where(blk_frz, np.nan, raw_f), blk_frz


def _ingest_m5_global(ctx, close_index, cal_idx, n_cal, blk_cal_idx, n_blk):
    raw_g = np.full((2, n_blk), np.nan, dtype=np.float64)
    intra_flat = np.zeros((2, n_blk), dtype=bool)
    cal_flat = np.zeros((2, n_blk), dtype=bool)
    m5_df = ctx.metric("global_account_ls_ratio")
    if m5_df is None or len(m5_df) == 0:
        return raw_g, np.zeros((2, n_blk), dtype=bool)
    m5_re = m5_df[SYMBOLS].reindex(close_index)
    cal_lp = np.full((2, n_cal), np.nan, dtype=np.float64)
    for s_id, sym in enumerate(SYMBOLS):
        arr = pd.to_numeric(m5_re[sym], errors="coerce").to_numpy(dtype=np.float64, copy=True)
        ok = np.isfinite(arr) & (arr >= 1e-3) & (arr <= 1000.0)
        lp = np.where(ok, 100.0 * arr / (1.0 + arr), np.nan)
        cal_lp[s_id, cal_idx] = lp
    for s_id in (0, 1):
        for b in range(n_blk):
            ci = int(blk_cal_idx[b])
            if ci < 7 or ci >= n_cal:
                continue
            seg = cal_lp[s_id, ci - 7:ci + 1]
            fin = seg[np.isfinite(seg)]
            if fin.size >= 4:
                raw_g[s_id, b] = float(np.median(fin))
                if fin.size >= 6 and float(np.max(fin) - np.min(fin)) <= 1e-12:
                    intra_flat[s_id, b] = True
            seg32 = cal_lp[s_id, max(0, ci - 31):ci + 1]
            fin32 = seg32[np.isfinite(seg32)]
            if fin32.size >= 12 and np.unique(np.round(fin32, 8)).size < 3:
                cal_flat[s_id, b] = True
    blk_frz = np.zeros((2, n_blk), dtype=bool)
    for s_id in (0, 1):
        blk_frz[s_id] = _scan_global_freeze_32h(raw_g[s_id], intra_flat[s_id]) | cal_flat[s_id]
    return np.where(blk_frz, np.nan, raw_g), blk_frz


def _candidate_subsets(venues, min_v, req_coin):
    v_list = list(venues)
    subs = []
    for k in range(len(v_list), min_v - 1, -1):
        for comb in itertools.combinations(v_list, k):
            if (not req_coin) or any(v in (1, 2) for v in comb):
                subs.append(tuple(comb))
    return subs


def _pack_eval(mode, sgn, th_q, th_1d, euph_cap, sig_valid, a1_ok, a2_ok, f_fl, g_fl, z_f, z_ng, q_override=None, agree_ok=True):
    q_ovr = np.nan if q_override is None else q_override
    if mode in ("q_cov", "native_twin", "kl_x_m5_glob"):
        z1 = sgn * z_f if a1_ok else np.nan
        z2 = sgn * z_ng if a2_ok else np.nan
        q_val = np.nan
        cand_dir = 0
        if sig_valid:
            pf, pg = float(np.tanh(z1 / 2.0)), float(np.tanh(z2 / 2.0))
            q_val = float(np.sign(pf) * min(abs(pf), abs(pg))) if (pf * pg > 0.0) else 0.0
            if euph_cap is None or abs(z_f) <= euph_cap:
                if q_val >= th_q:
                    cand_dir = 1
                elif q_val <= -th_q:
                    cand_dir = -1
        return dict(
            kind="2d", sig_valid=sig_valid, a1_ok=a1_ok, a2_ok=a2_ok,
            f_fl=f_fl, g_fl=g_fl, z1=z1, z2=z2, z_f_raw=z_f, q_val=q_val, cand_dir=cand_dir,
        )
    if mode == "q2_q4_comp":
        z1 = sgn * z_f if a1_ok else np.nan
        z2 = -sgn * z_ng if a2_ok else np.nan
        q_val = np.nan
        cand_dir = 0
        if sig_valid:
            pf, pg = float(np.tanh(z1 / 2.0)), float(np.tanh(z2 / 2.0))
            q_val = float(np.sign(pf) * min(abs(pf), abs(pg))) if (pf * pg > 0.0) else 0.0
            if q_val >= th_q:
                cand_dir = 1
            elif q_val <= -th_q:
                cand_dir = -1
        return dict(
            kind="2d", sig_valid=sig_valid, a1_ok=a1_ok, a2_ok=a2_ok,
            f_fl=f_fl, g_fl=g_fl, z1=z1, z2=z2, z_f_raw=z_f, q_val=q_val, cand_dir=cand_dir,
        )
    if mode == "per_venue_conj":
        q_val = sgn * q_ovr if sig_valid else np.nan
        cand_dir = 0
        if sig_valid and agree_ok:
            if q_val >= th_q:
                cand_dir = 1
            elif q_val <= -th_q:
                cand_dir = -1
        return dict(
            kind="1d", sig_valid=sig_valid, a1_ok=sig_valid, a2_ok=sig_valid,
            f_fl=f_fl, g_fl=g_fl, z1=q_val, z2=q_val, z_f_raw=z_f, q_val=q_val, cand_dir=cand_dir,
        )
    q_val = sgn * q_ovr if sig_valid else np.nan
    cand_dir = 0
    if sig_valid:
        if q_val >= th_1d:
            cand_dir = 1
        elif q_val <= -th_1d:
            cand_dir = -1
    return dict(
        kind="1d", sig_valid=sig_valid, a1_ok=sig_valid, a2_ok=sig_valid,
        f_fl=f_fl, g_fl=g_fl, z1=q_val, z2=q_val, z_f_raw=z_f, q_val=q_val, cand_dir=cand_dir,
    )


def _eval_core3_bar(eval_b, cfg, f_clean, f_frz, g_clean, g_frz, r_8h, rv_24h, mean_start_b, bybit_q):
    mode = cfg["mode"]
    h_ema = cfg["h_ema"]
    sgn = cfg["sgn"]
    th_q = cfg["th_q"]
    th_1d = cfg["th_1d"]
    ecap = cfg["euphoria_cap"]
    w0 = eval_b - 269
    we0 = w0 - 3 * h_ema
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return _pack_eval(mode, sgn, th_q, th_1d, ecap, False, False, False, False, False, np.nan, np.nan)

    sl_e = slice(we0, eval_b + 1)
    n_ext = eval_b - we0 + 1
    off_90 = w0 - we0
    mean_ok_ext = np.arange(we0, eval_b + 1) >= mean_start_b
    need_f = mode != "hb_glob_only"
    need_g = mode != "hb_fund_only"

    out_v = {}
    for v in cfg["venues"]:
        mf5 = need_f and (eval_b >= 4) and bool(np.all((~np.isfinite(f_clean[v, eval_b - 4:eval_b + 1])) & (~f_frz[v, eval_b - 4:eval_b + 1])))
        mg5 = need_g and (eval_b >= 4) and bool(np.all((~np.isfinite(g_clean[v, eval_b - 4:eval_b + 1])) & (~g_frz[v, eval_b - 4:eval_b + 1])))
        out_v[v] = (v == 2 and bool(bybit_q[eval_b])) or mf5 or mg5

    subs = _candidate_subsets(cfg["venues"], cfg["min_v"], cfg["req_coin"])
    active_sub = None
    for sub in subs:
        if any(out_v[v] for v in sub):
            continue
        hd_joint = np.ones(n_ext, dtype=bool)
        for v in sub:
            if need_f:
                hd_joint &= np.isfinite(f_clean[v, sl_e])
            if need_g:
                hd_joint &= np.isfinite(g_clean[v, sl_e])
        if cfg["orth_mode"] != "none":
            hd_joint &= np.isfinite(r_8h[sl_e])
            if cfg["orth_mode"] == "ret_vol_2var":
                hd_joint &= np.isfinite(rv_24h[sl_e])
        rch = _ema_reach(hd_joint, h_ema) & mean_ok_ext
        if int(np.sum(hd_joint[off_90:-1])) >= 135 and int(np.sum(rch[off_90:-1])) >= 135:
            active_sub = sub
            break

    if active_sub is None:
        return _pack_eval(mode, sgn, th_q, th_1d, ecap, False, False, False, False, False, np.nan, np.nan)

    f_fl = need_f and any(bool(f_frz[v, eval_b]) for v in active_sub)
    g_fl = need_g and any(bool(g_frz[v, eval_b]) for v in active_sub)
    if f_fl or g_fl:
        return _pack_eval(mode, sgn, th_q, th_1d, ecap, False, False, False, f_fl, g_fl, np.nan, np.nan)

    cm_f_ext = np.ones(n_ext, dtype=bool)
    cm_g_ext = np.ones(n_ext, dtype=bool)
    for v in active_sub:
        if need_f:
            cm_f_ext &= np.isfinite(f_clean[v, sl_e])
        if need_g:
            cm_g_ext &= np.isfinite(g_clean[v, sl_e])
    if need_f and need_g:
        cm_joint_ext = cm_f_ext & cm_g_ext
    elif need_f:
        cm_joint_ext = cm_f_ext.copy()
    else:
        cm_joint_ext = cm_g_ext.copy()
    if cfg["orth_mode"] != "none":
        if cfg["orth_mode"] == "ret_vol_2var":
            r_fin = np.isfinite(r_8h[sl_e]) & np.isfinite(rv_24h[sl_e])
        else:
            r_fin = np.isfinite(r_8h[sl_e])
        cm_f_ext = cm_f_ext & r_fin
        cm_g_ext = cm_g_ext & r_fin
        cm_joint_ext = cm_joint_ext & r_fin

    def _compute_axis(raw_arr, cm_ext, sign_a, floor_a, fixed_center=None):
        cm_90 = cm_ext[off_90:]
        if (not cm_ext[-1]) or int(np.sum(cm_90)) < 135:
            return False, np.nan, None, None
        m_v_list = []
        for v in active_sub:
            x_ext = np.where(cm_ext, raw_arr[v, sl_e], np.nan)
            x_90 = x_ext[off_90:][cm_90]
            ref_c = fixed_center if fixed_center is not None else float(np.median(x_90))
            sc = _winsor_mad_scale(x_90, ref_c, floor_a)
            u_ext = np.where(cm_ext, 3.0 * np.tanh(sign_a * (x_ext - ref_c) / (3.0 * sc)), np.nan)
            m_v = np.where(mean_ok_ext, _ema_clip_free(u_ext, h_ema), np.nan)
            m_v_list.append(m_v)
        m_stack = np.vstack(m_v_list)
        m_pool = np.mean(m_stack, axis=0)
        m_90 = m_pool[off_90:]
        cm_m = np.isfinite(m_90)
        if (not np.isfinite(m_90[-1])) or int(np.sum(cm_m)) < 135:
            return False, np.nan, None, None
        rms = float(np.sqrt(np.mean(m_90[cm_m] ** 2)))
        return True, float(m_90[-1] / max(rms, FLOOR_RMS)), m_90, m_stack[:, off_90:]

    def _orth_axis(m_90, cm_ext):
        if m_90 is None:
            return False, np.nan
        r_ext = np.where(cm_ext, r_8h[sl_e], np.nan)
        r_90 = r_ext[off_90:][cm_ext[off_90:]]
        if r_90.size < 135:
            return False, np.nan
        sc_r = _winsor_mad_scale(r_90, 0.0, 1e-4)
        mu_ext = np.where(mean_ok_ext, _ema_clip_free(np.where(cm_ext, 3.0 * np.tanh(r_ext / (3.0 * sc_r)), np.nan), h_ema), np.nan)
        mu_90 = mu_ext[off_90:]
        cm_m = np.isfinite(m_90) & np.isfinite(mu_90)
        x2_full = None
        if cfg["orth_mode"] == "ret_vol_2var":
            rv_ext = np.where(cm_ext, rv_24h[sl_e], np.nan)
            rv_90 = rv_ext[off_90:][cm_ext[off_90:]]
            if rv_90.size < 135:
                return False, np.nan
            med_rv = float(np.median(rv_90))
            sc_rv = _winsor_mad_scale(rv_90, med_rv, 0.02)
            zrv_90 = np.clip((rv_ext[off_90:] - med_rv) / sc_rv, -3.0, 3.0)
            cm_m &= np.isfinite(zrv_90)
            x2_full = mu_90 * zrv_90
        if (not cm_m[-1]) or int(np.sum(cm_m)) < 135:
            return False, np.nan
        x2_cm = x2_full[cm_m] if x2_full is not None else None
        e_vec = _gs_orth_unit_rms(m_90[cm_m], mu_90[cm_m], x2_cm)
        if e_vec is None:
            return False, np.nan
        return True, float(e_vec[-1] / max(float(np.sqrt(np.mean(e_vec * e_vec))), FLOOR_RMS))

    fl_f = FLOOR_F_STAT if cfg["use_stat_base"] else FLOOR_F
    fc_f = STAT_BASE_PCT if cfg["use_stat_base"] else None
    use_joint = bool(cm_joint_ext[-1]) and int(np.sum(cm_joint_ext[off_90:])) >= 135
    mask_f = cm_joint_ext if use_joint else cm_f_ext
    mask_g = cm_joint_ext if use_joint else cm_g_ext

    if need_f:
        f_ok, z_f, mf_90, mf_st = _compute_axis(f_clean, mask_f, 1.0, fl_f, fc_f)
    else:
        f_ok, z_f, mf_90, mf_st = False, np.nan, None, None
    if need_g:
        g_ok, z_ng, mg_90, mg_st = _compute_axis(g_clean, mask_g, -1.0, FLOOR_G, None)
    else:
        g_ok, z_ng, mg_90, mg_st = False, np.nan, None, None

    if cfg["orth_mode"] != "none":
        if f_ok:
            f_ok, z_f = _orth_axis(mf_90, mask_f)
        if g_ok:
            g_ok, z_ng = _orth_axis(mg_90, mask_g)

    sig_valid = bool(use_joint and (f_ok if need_f else True) and (g_ok if need_g else True))
    q_ov = np.nan
    agree_ok = True
    if sig_valid:
        if mode == "lin_cov_spread":
            cm_s = np.isfinite(mf_90) & np.isfinite(mg_90)
            rms_f = max(float(np.sqrt(np.mean(mf_90[cm_s] ** 2))), FLOOR_RMS)
            rms_g = max(float(np.sqrt(np.mean(mg_90[cm_s] ** 2))), FLOOR_RMS)
            s_90 = 0.5 * (mf_90 / rms_f + mg_90 / rms_g)
            rms_s = max(float(np.sqrt(np.mean(s_90[cm_s] ** 2))), FLOOR_RMS)
            q_ov = float(s_90[-1] / rms_s)
        elif mode == "per_venue_conj":
            qs = []
            for vi in range(len(active_sub)):
                mv_f, mv_g = mf_st[vi], mg_st[vi]
                cm_v = np.isfinite(mv_f) & np.isfinite(mv_g)
                zvf = float(mv_f[-1] / max(float(np.sqrt(np.mean(mv_f[cm_v] ** 2))), FLOOR_RMS))
                zvg = float(mv_g[-1] / max(float(np.sqrt(np.mean(mv_g[cm_v] ** 2))), FLOOR_RMS))
                pf, pg = float(np.tanh(zvf / 2.0)), float(np.tanh(zvg / 2.0))
                qs.append(float(np.sign(pf) * min(abs(pf), abs(pg))) if (pf * pg > 0.0) else 0.0)
            q_ov = float(np.mean(qs))
            req_ag = min(2, len(active_sub))
            if q_ov > 0.0:
                agree_ok = sum(1 for q in qs if q > 0.0) >= req_ag
            elif q_ov < 0.0:
                agree_ok = sum(1 for q in qs if q < 0.0) >= req_ag
        elif mode == "hb_glob_only":
            q_ov = z_ng
        elif mode == "hb_fund_only":
            q_ov = z_f

    return _pack_eval(mode, sgn, th_q, th_1d, ecap, sig_valid, f_ok, g_ok, False, False, z_f, z_ng, q_ov, agree_ok)


def _eval_native_bar(eval_b, cfg, f_nat, f_frz, g_m5, g_frz, r_8h, qv_8h, mean_start_b):
    mode = cfg["mode"]
    h_ema = cfg["h_ema"]
    sgn = cfg["sgn"]
    th_q = cfg["th_q"]
    th_1d = cfg["th_1d"]
    if mode == "kl_w180_rvol":
        w0 = eval_b - 539
        we0 = w0 - 3 * h_ema
        if eval_b < 0 or w0 < 0 or we0 < 0:
            return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, False, False, np.nan, np.nan)
        sl_e = slice(we0, eval_b + 1)
        off_180 = w0 - we0
        cm_ext = np.isfinite(r_8h[sl_e]) & np.isfinite(qv_8h[sl_e]) & (qv_8h[sl_e] >= 0.0)
        cm_180 = cm_ext[off_180:]
        if (not cm_ext[-1]) or int(np.sum(cm_180)) < 270:
            return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, False, False, np.nan, np.nan)
        qv_180 = qv_8h[sl_e][off_180:][cm_180]
        med_qv = max(float(np.median(qv_180)), 1e-9)
        raw_rv = np.where(cm_ext, np.sign(r_8h[sl_e]) * np.log1p(np.maximum(0.0, qv_8h[sl_e]) / med_qv), np.nan)
        sc_rv = _winsor_mad_scale(raw_rv[off_180:][cm_180], 0.0, 1e-4)
        u_ext = np.where(cm_ext, 3.0 * np.tanh(raw_rv / (3.0 * sc_rv)), np.nan)
        m_ext = _ema_clip_free(u_ext, h_ema)
        m_180 = m_ext[off_180:]
        cm_m = np.isfinite(m_180)
        if (not np.isfinite(m_180[-1])) or int(np.sum(cm_m)) < 270:
            return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, False, False, np.nan, np.nan)
        z_rv = float(m_180[-1] / max(float(np.sqrt(np.mean(m_180[cm_m] ** 2))), FLOOR_RMS))
        return _pack_eval(mode, sgn, th_q, th_1d, None, True, True, True, False, False, z_rv, np.nan, z_rv)

    w0 = eval_b - 269
    we0 = w0 - 3 * h_ema
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, False, False, np.nan, np.nan)
    sl_e = slice(we0, eval_b + 1)
    off_90 = w0 - we0
    mean_ok_ext = np.arange(we0, eval_b + 1) >= mean_start_b

    def _axis_1d(arr, cm_ext, sign_a, floor_a, fixed_center=None):
        cm_90 = cm_ext[off_90:]
        if (not cm_ext[-1]) or int(np.sum(cm_90)) < 135:
            return False, np.nan
        x_ext = np.where(cm_ext, arr[sl_e], np.nan)
        x_90 = x_ext[off_90:][cm_90]
        ref_c = fixed_center if fixed_center is not None else float(np.median(x_90))
        sc = _winsor_mad_scale(x_90, ref_c, floor_a)
        u_ext = np.where(cm_ext, 3.0 * np.tanh(sign_a * (x_ext - ref_c) / (3.0 * sc)), np.nan)
        m_ext = np.where(mean_ok_ext, _ema_clip_free(u_ext, h_ema), np.nan)
        m_90 = m_ext[off_90:]
        cm_m = np.isfinite(m_90)
        if (not np.isfinite(m_90[-1])) or int(np.sum(cm_m)) < 135:
            return False, np.nan
        return True, float(m_90[-1] / max(float(np.sqrt(np.mean(m_90[cm_m] ** 2))), FLOOR_RMS))

    if mode == "kl_trend_only":
        ok_r, z_r = _axis_1d(r_8h, np.isfinite(r_8h[sl_e]), 1.0, 1e-4, 0.0)
        return _pack_eval(mode, sgn, th_q, th_1d, None, ok_r, ok_r, ok_r, False, False, z_r, np.nan, z_r)
    if mode == "m5_glob_only":
        g_fl = bool(g_frz[eval_b])
        if g_fl:
            return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, False, True, np.nan, np.nan)
        ok_g, z_ng = _axis_1d(g_m5, np.isfinite(g_m5[sl_e]), -1.0, FLOOR_G, None)
        return _pack_eval(mode, sgn, th_q, th_1d, None, ok_g, ok_g, ok_g, False, False, np.nan, z_ng, z_ng)
    if mode == "native_twin":
        f_fl, g_fl = bool(f_frz[eval_b]), bool(g_frz[eval_b])
        if f_fl or g_fl:
            return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, f_fl, g_fl, np.nan, np.nan)
        cm_f, cm_g = np.isfinite(f_nat[sl_e]), np.isfinite(g_m5[sl_e])
        cm_j = cm_f & cm_g
        use_j = bool(cm_j[-1]) and int(np.sum(cm_j[off_90:])) >= 135
        ok_f, z_f = _axis_1d(f_nat, cm_j if use_j else cm_f, 1.0, FLOOR_F, None)
        ok_g, z_ng = _axis_1d(g_m5, cm_j if use_j else cm_g, -1.0, FLOOR_G, None)
        return _pack_eval(mode, sgn, th_q, th_1d, None, bool(use_j and ok_f and ok_g), ok_f, ok_g, False, False, z_f, z_ng)
    g_fl = bool(g_frz[eval_b])
    if g_fl:
        return _pack_eval(mode, sgn, th_q, th_1d, None, False, False, False, False, True, np.nan, np.nan)
    cm_r, cm_g = np.isfinite(r_8h[sl_e]), np.isfinite(g_m5[sl_e])
    cm_j = cm_r & cm_g
    use_j = bool(cm_j[-1]) and int(np.sum(cm_j[off_90:])) >= 135
    ok_r, z_r = _axis_1d(r_8h, cm_j if use_j else cm_r, 1.0, 1e-4, 0.0)
    ok_g, z_ng = _axis_1d(g_m5, cm_j if use_j else cm_g, -1.0, FLOOR_G, None)
    return _pack_eval(mode, sgn, th_q, th_1d, None, bool(use_j and ok_r and ok_g), ok_r, ok_g, False, False, z_r, z_ng)


def _dense_vol_and_flat(cal_close):
    n_cal = cal_close.shape[1]
    sig_eff = np.full((2, n_cal), np.nan, dtype=np.float64)
    pflat_24 = np.zeros((2, n_cal), dtype=bool)
    for s_id in (0, 1):
        c = cal_close[s_id]
        r1 = np.full(n_cal, np.nan, dtype=np.float64)
        ok_p = np.isfinite(c[1:]) & np.isfinite(c[:-1]) & (c[1:] > 0.0) & (c[:-1] > 0.0)
        lr = np.where(ok_p, np.log(np.where(ok_p, c[1:], 1.0) / np.where(ok_p, c[:-1], 1.0)), np.nan)
        r1[1:] = np.where(np.isfinite(lr) & (np.abs(lr) <= 1.0), lr, np.nan)
        fin = np.isfinite(r1)
        r2 = np.where(fin, r1 * r1, 0.0)
        cs_r2 = np.concatenate([[0.0], np.cumsum(r2)])
        cs_n = np.concatenate([[0], np.cumsum(fin.astype(np.int64))])
        idx = np.arange(n_cal, dtype=np.int64)
        lo48 = np.maximum(0, idx - 47)
        n48 = cs_n[idx + 1] - cs_n[lo48]
        s48 = np.maximum(0.0, cs_r2[idx + 1] - cs_r2[lo48])
        v48 = np.where(n48 >= 24, np.sqrt((s48 / np.where(n48 > 0, n48, 1)) * 8760.0), np.nan)
        lo480 = np.maximum(0, idx - 479)
        n480 = cs_n[idx + 1] - cs_n[lo480]
        s480 = np.maximum(0.0, cs_r2[idx + 1] - cs_r2[lo480])
        v480 = np.where(n480 >= 240, np.sqrt((s480 / np.where(n480 > 0, n480, 1)) * 8760.0), np.nan)
        both = np.isfinite(v48) & np.isfinite(v480)
        sig_eff[s_id] = np.where(both, np.maximum(v48, v480), np.nan)
        for t in range(n_cal):
            sl = c[max(0, t - 23):t + 1]
            fv = sl[np.isfinite(sl)]
            if fv.size >= 12:
                med = float(np.median(fv))
                if float(np.max(fv) - np.min(fv)) <= 1e-12 * max(med, 1.0):
                    pflat_24[s_id, t] = True
    return sig_eff, pflat_24


def target_weights(ctx, params=None):
    profs = _profiles()
    pname = "p01" if (params is None or params.get("profile") is None) else str(params["profile"])
    if pname not in profs:
        raise ValueError("Unknown profile: " + pname)
    cfg = profs[pname]

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        return pd.DataFrame(0.0, index=pd.Index([]), columns=SYMBOLS, dtype=np.float64)
    close_sub = close_df[SYMBOLS]
    bar_open_ms = _index_to_ms(close_sub.index)
    if bar_open_ms.size > 1 and not bool(np.all(np.diff(bar_open_ms) > 0)):
        raise ValueError("ctx.close index must be strictly increasing")
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = bar_open_ms.size

    cal_start = int(bar_open_ms[0])
    cal_end = int(bar_open_ms[-1])
    n_cal = int((cal_end - cal_start) // BAR_MS) + 1
    cal_open_ms = cal_start + np.arange(n_cal, dtype=np.int64) * BAR_MS
    cal_close_ms = cal_open_ms + BAR_MS
    cal_idx = np.searchsorted(cal_open_ms, bar_open_ms)
    raw_close = np.vstack([
        pd.to_numeric(close_sub[s], errors="coerce").to_numpy(dtype=np.float64, copy=True)
        for s in SYMBOLS
    ])
    cal_close = np.full((2, n_cal), np.nan, dtype=np.float64)
    for s_id in (0, 1):
        ok_c = np.isfinite(raw_close[s_id]) & (raw_close[s_id] > 0.0)
        cal_close[s_id, cal_idx[ok_c]] = raw_close[s_id, ok_c]

    sig_eff_cal, pflat_cal = _dense_vol_and_flat(cal_close)

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_UTC_MS + shift_ms
    mean_start_ms = BASE_MEAN_UTC_MS + shift_ms
    active_start_ms = BASE_ACTIVE_UTC_MS + shift_ms
    max_hold_ms = (5 + int(cfg["delay_b"])) * BLK_MS

    c_first_id = int((bar_close_ms[0] - shift_ms - 1) // BLK_MS + 1)
    c_last_id = int((bar_close_ms[-1] - shift_ms) // BLK_MS)
    if c_first_id > c_last_id:
        return pd.DataFrame(0.0, index=close_sub.index, columns=SYMBOLS, dtype=np.float64)

    block_close_ms = shift_ms + np.arange(c_first_id, c_last_id + 1, dtype=np.int64) * BLK_MS
    n_blk = block_close_ms.size
    mean_start_b = int(np.searchsorted(block_close_ms, mean_start_ms, side="left"))
    bybit_q = (block_close_ms >= BYBIT_HACK_START_MS) & (block_close_ms < BYBIT_HACK_END_MS)

    pos_bar = np.searchsorted(bar_close_ms, block_close_ms)
    blk_has_close = (pos_bar < n_bars) & (bar_close_ms[np.minimum(pos_bar, n_bars - 1)] == block_close_ms)
    blk_bar_idx = np.where(blk_has_close, pos_bar, -1)
    bar_to_blk = np.full(n_bars, -1, dtype=np.int64)
    for b in range(n_blk):
        if blk_bar_idx[b] >= 0:
            bar_to_blk[blk_bar_idx[b]] = b

    pos_cal = np.searchsorted(cal_close_ms, block_close_ms)
    blk_cal_idx = np.where((pos_cal < n_cal) & (cal_close_ms[np.minimum(pos_cal, n_cal - 1)] == block_close_ms), pos_cal, -1)

    r_8h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_blk), np.nan, dtype=np.float64)
    for s_id in (0, 1):
        pb = np.where(blk_cal_idx >= 0, cal_close[s_id, np.maximum(blk_cal_idx, 0)], np.nan)
        for b in range(1, n_blk):
            if np.isfinite(pb[b]) and np.isfinite(pb[b - 1]) and pb[b] > 0.0 and pb[b - 1] > 0.0:
                lrv = float(np.log(pb[b] / pb[b - 1]))
                if abs(lrv) <= 1.0:
                    r_8h[s_id, b] = lrv
        for b in range(2, n_blk):
            seg = r_8h[s_id, b - 2:b + 1]
            if np.all(np.isfinite(seg)):
                rv_24h[s_id, b] = float(np.sqrt(np.mean(seg * seg) * 1095.0))

    mode = cfg["mode"]
    is_native = mode in ("native_twin", "kl_x_m5_glob", "kl_trend_only", "kl_w180_rvol", "m5_glob_only")

    f_clean = None
    f_frz = None
    g_clean = None
    g_frz = None
    f_nat = None
    f_nat_frz = None
    g_m5 = None
    g_m5_frz = None
    qv_8h = None

    if is_native:
        if mode == "native_twin":
            f_nat, f_nat_frz = _ingest_native_funding(ctx, close_sub.index, blk_bar_idx, n_blk)
        if mode in ("native_twin", "kl_x_m5_glob", "m5_glob_only"):
            g_m5, g_m5_frz = _ingest_m5_global(ctx, close_sub.index, cal_idx, n_cal, blk_cal_idx, n_blk)
        if mode == "kl_w180_rvol":
            qv_df = ctx.quote_volume[SYMBOLS].reindex(close_sub.index)
            cal_qv = np.full((2, n_cal), np.nan, dtype=np.float64)
            for s_id, sym in enumerate(SYMBOLS):
                arr = pd.to_numeric(qv_df[sym], errors="coerce").to_numpy(dtype=np.float64, copy=True)
                ok_q = np.isfinite(arr) & (arr >= 0.0)
                cal_qv[s_id, cal_idx[ok_q]] = arr[ok_q]
            qv_8h = np.full((2, n_blk), np.nan, dtype=np.float64)
            for s_id in (0, 1):
                for b in range(n_blk):
                    ci_b = int(blk_cal_idx[b])
                    if ci_b >= 7 and ci_b < n_cal:
                        seg = cal_qv[s_id, ci_b - 7:ci_b + 1]
                        if np.all(np.isfinite(seg)):
                            qv_8h[s_id, b] = float(np.sum(seg))
    else:
        if mode != "hb_glob_only":
            f_clean, f_frz = _ingest_hb_funding(ctx, bar_close_ms, block_close_ms, blk_has_close, shift_ms, cfg["f_col"], raw_start_ms, bybit_q)
        else:
            f_clean = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
            f_frz = np.zeros((2, 3, n_blk), dtype=bool)
        if mode != "hb_fund_only":
            g_clean, g_frz = _ingest_hb_global(ctx, bar_close_ms, block_close_ms, blk_has_close, shift_ms, raw_start_ms, bybit_q)
        else:
            g_clean = np.full((2, 3, n_blk), np.nan, dtype=np.float64)
            g_frz = np.zeros((2, 3, n_blk), dtype=bool)

    out = np.zeros((n_bars, 2), dtype=np.float64)
    dir_st = [0, 0]
    locked_w = [0.0, 0.0]
    locked_sig = [np.nan, np.nan]
    last_valid_ts = [None, None]
    delay_b = int(cfg["delay_b"])
    euph_cap = cfg["euphoria_cap"]

    for i in range(n_bars):
        ts_now = int(bar_close_ms[i])
        ci = int(cal_idx[i])
        blk_b = int(bar_to_blk[i])
        is_decision = (blk_b >= 0) and (ts_now >= active_start_ms)

        for s_id in (0, 1):
            px = raw_close[s_id, i]
            if (not np.isfinite(px)) or px <= 0.0:
                dir_st[s_id] = 0
                locked_w[s_id] = 0.0
                locked_sig[s_id] = np.nan
                last_valid_ts[s_id] = None
                out[i, s_id] = 0.0
                continue

            if ts_now < active_start_ms:
                dir_st[s_id] = 0
                locked_w[s_id] = 0.0
                locked_sig[s_id] = np.nan
                last_valid_ts[s_id] = None
                out[i, s_id] = 0.0
                continue

            sig_now = float(sig_eff_cal[s_id, ci])
            pflat_now = bool(pflat_cal[s_id, ci])
            did_action = False
            flushed_outage = False

            if dir_st[s_id] != 0 and (last_valid_ts[s_id] is None or (ts_now - last_valid_ts[s_id]) > max_hold_ms):
                dir_st[s_id] = 0
                locked_w[s_id] = 0.0
                locked_sig[s_id] = np.nan
                last_valid_ts[s_id] = None
                flushed_outage = True
                did_action = True

            if is_decision and not flushed_outage:
                eval_b = blk_b - delay_b
                if is_native:
                    ev = _eval_native_bar(
                        eval_b, cfg,
                        f_nat[s_id] if f_nat is not None else None,
                        f_nat_frz[s_id] if f_nat_frz is not None else None,
                        g_m5[s_id] if g_m5 is not None else None,
                        g_m5_frz[s_id] if g_m5_frz is not None else None,
                        r_8h[s_id],
                        qv_8h[s_id] if qv_8h is not None else None,
                        mean_start_b,
                    )
                else:
                    ev = _eval_core3_bar(
                        eval_b, cfg,
                        f_clean[s_id], f_frz[s_id],
                        g_clean[s_id], g_frz[s_id],
                        r_8h[s_id], rv_24h[s_id],
                        mean_start_b, bybit_q,
                    )

                if pflat_now or ev["f_fl"] or ev["g_fl"]:
                    dir_st[s_id] = 0
                    locked_w[s_id] = 0.0
                    locked_sig[s_id] = np.nan
                    last_valid_ts[s_id] = None
                    did_action = True
                else:
                    if ev["sig_valid"]:
                        last_valid_ts[s_id] = ts_now
                    prev_dir = dir_st[s_id]
                    exited = False
                    if prev_dir != 0:
                        if ev["kind"] == "2d":
                            ex_axis = (ev["a1_ok"] and (prev_dir * ev["z1"] <= 0.0)) or (ev["a2_ok"] and (prev_dir * ev["z2"] <= 0.0))
                            ex_euph = (euph_cap is not None) and ev["a1_ok"] and (abs(ev["z_f_raw"]) > euph_cap)
                            ex_flip = ev["sig_valid"] and (ev["cand_dir"] == -prev_dir)
                            do_exit = ex_axis or ex_euph or ex_flip
                        else:
                            do_exit = ev["sig_valid"] and ((prev_dir * ev["q_val"] <= 0.0) or (ev["cand_dir"] == -prev_dir))
                        if do_exit:
                            dir_st[s_id] = 0
                            locked_w[s_id] = 0.0
                            locked_sig[s_id] = np.nan
                            exited = True
                            did_action = True
                    if dir_st[s_id] == 0 and ev["sig_valid"] and ev["cand_dir"] != 0:
                        if not (exited and ev["cand_dir"] == prev_dir) and np.isfinite(sig_now):
                            eff = max(sig_now, VOL_FLR)
                            dir_st[s_id] = ev["cand_dir"]
                            locked_w[s_id] = min(W_CAP, VOL_TGT / eff)
                            locked_sig[s_id] = eff
                            did_action = True

            if dir_st[s_id] != 0 and (last_valid_ts[s_id] is None or (ts_now - last_valid_ts[s_id]) >= max_hold_ms):
                dir_st[s_id] = 0
                locked_w[s_id] = 0.0
                locked_sig[s_id] = np.nan
                last_valid_ts[s_id] = None
                did_action = True

            if dir_st[s_id] != 0 and (not did_action) and np.isfinite(sig_now):
                eff_now = max(sig_now, VOL_FLR)
                if eff_now >= 1.50 * locked_sig[s_id]:
                    locked_w[s_id] = min(locked_w[s_id], min(W_CAP, VOL_TGT / eff_now), locked_w[s_id] * (locked_sig[s_id] / eff_now))
                    locked_sig[s_id] = eff_now

            out[i, s_id] = float(dir_st[s_id]) * locked_w[s_id]

        gross = abs(out[i, 0]) + abs(out[i, 1])
        if gross > 1.0:
            scale = 1.0 / gross
            out[i, 0] *= scale
            out[i, 1] *= scale

    if cfg["leg"] == "long":
        out = np.maximum(out, 0.0)
    elif cfg["leg"] == "short":
        out = np.minimum(out, 0.0)

    return pd.DataFrame(out, index=close_sub.index, columns=SYMBOLS, dtype=np.float64)
