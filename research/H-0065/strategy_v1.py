import numpy as np
import pandas as pd

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
LEVERAGE = 1.0
DATASETS = [
    "hb_buy_volume@binance_perp_stable",
    "hb_sell_volume@binance_perp_stable",
    "hb_buy_volume@bybit_perp_coin",
    "hb_sell_volume@bybit_perp_coin",
    "metrics_5m",
]

PERP2 = ("binance_perp_stable", "bybit_perp_coin")
BUCKETS_ALL = (
    "bucket_1", "bucket_2", "bucket_3", "bucket_4",
    "bucket_5", "bucket_6", "bucket_7",
)

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
CHUNK_ROWS = 2_000_000

BASE_RAW_START_MS = 1_700_784_000_000
BASE_MEAN_START_MS = 1_702_080_000_000
BASE_KL_RAW_MS = 1_698_883_200_000
BASE_KL_MEAN_MS = 1_699_488_000_000
BASE_ACTIVE_START_MS = 1_715_731_200_000

W_90 = 270
MIN_VALID_90 = 135
W_180 = 540
MIN_VALID_180 = 270
MIN_POS_V0 = 20

VOL_TARGET = 0.06
VOL_FLOOR = 0.15
W_CAP = 0.175
TRIM_MULT = 1.50
REARM_BLKS = 6

VENUE_LIVENESS = {
    "binance_perp_stable": {"min_grid": 240, "min_hrs": 6, "min_pos": 180},
    "bybit_perp_coin": {"min_grid": 240, "min_hrs": 4, "min_pos": 48},
}


def _mp(**kw):
    d = {
        "src": "hb",
        "kind": "small_1_3",
        "venues": PERP2,
        "min_v": 1,
        "pool": "avg",
        "H": 6,
        "n_exit": 15,
        "exit_mode": "trail_only",
        "rearm": True,
        "use_med_center": True,
        "orth": False,
        "delay_b": 0,
        "shift_h": 4,
        "sgn": 1.0,
        "leg": "both",
    }
    d.update(kw)
    return d


def _profiles():
    return {
        "p01": _mp(),
        "p02": _mp(n_exit=9),
        "p03": _mp(n_exit=21),
        "p04": _mp(H=4),
        "p05": _mp(H=9),
        "p06": _mp(delay_b=1),
        "p07": _mp(src="kl_ret", kind="kl_ret", venues=("klines",), use_med_center=False),
        "p08": _mp(src="kl_rvol", kind="kl_rvol", venues=("klines",), use_med_center=False),
        "p09": _mp(src="m5_taker_pro", kind="m5_taker_pro", venues=("metrics_5m",)),
        "p10": _mp(src="m5_global_fade", kind="m5_global_fade", venues=("metrics_5m",)),
        "p11": _mp(src="donchian", kind="donchian", venues=(), exit_mode="donchian_30_15", rearm=False),
        "p12": _mp(exit_mode="pure_hb_osc", rearm=False),
        "p13": _mp(sgn=-1.0),
        "p14": _mp(exit_mode="trail_flip"),
        "p15": _mp(rearm=False),
        "p16": _mp(kind="mid_ret_2_3"),
        "p17": _mp(kind="micro_1_2"),
        "p18": _mp(kind="eb4"),
        "p19": _mp(kind="fgap_10k"),
        "p20": _mp(kind="large_4_7"),
        "p21": _mp(kind="all_1_7"),
        "p22": _mp(use_med_center=False),
        "p23": _mp(orth=True),
        "p24": _mp(venues=("binance_perp_stable",), min_v=1),
        "p25": _mp(venues=("bybit_perp_coin",), min_v=1),
        "p26": _mp(min_v=2),
        "p27": _mp(min_v=2, pool="usdt_minus_coin"),
        "p28": _mp(shift_h=0),
        "p29": _mp(leg="long_only"),
        "p30": _mp(leg="short_only"),
    }


def _index_to_utc_ms(idx):
    if idx is None or len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if isinstance(idx.dtype, np.dtype) and np.issubdtype(idx.dtype, np.integer):
        arr = idx.to_numpy(dtype=np.int64)
        mx = int(np.max(np.abs(arr))) if arr.size > 0 else 0
        if mx > 10**14:
            return arr // 1_000_000
        if mx > 10**11:
            return arr
        return arr * 1_000
    dt = pd.to_datetime(idx, utc=True, errors="coerce")
    if bool(dt.isna().any()):
        raise ValueError("Non-parseable timestamp in close index")
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)


def _arr_to_ms(arr):
    if arr.size == 0:
        return np.empty(0, dtype=np.int64)
    if np.issubdtype(arr.dtype, np.integer):
        a = arr.astype(np.int64, copy=False)
        mx = int(np.max(np.abs(a)))
        if mx > 10**14:
            return a // 1_000_000
        if mx > 10**11:
            return a
        return a * 1_000
    if np.issubdtype(arr.dtype, np.datetime64):
        return arr.astype("datetime64[ms]").astype(np.int64)
    arr_f = pd.to_numeric(pd.Series(arr), errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    out = np.full(len(arr_f), -1, dtype=np.int64)
    fin = np.isfinite(arr_f)
    if not np.any(fin):
        return out
    mx = float(np.max(np.abs(arr_f[fin])))
    if mx > 1e14:
        out[fin] = (arr_f[fin] // 1_000_000.0).astype(np.int64)
    elif mx > 1e11:
        out[fin] = np.rint(arr_f[fin]).astype(np.int64)
    else:
        out[fin] = np.rint(arr_f[fin] * 1_000.0).astype(np.int64)
    return out


def _cat_lut(series, allowed_tuple):
    allow_map = {str(v): i for i, v in enumerate(allowed_tuple)}
    if isinstance(series.dtype, pd.CategoricalDtype):
        cats = list(series.cat.categories)
        codes = series.cat.codes.to_numpy(copy=False)
    else:
        codes_raw, uniques = pd.factorize(series, sort=False)
        cats = list(uniques)
        codes = np.asarray(codes_raw)
    lut = np.full(max(len(cats), 1), -1, dtype=np.int16)
    for i, c in enumerate(cats):
        if pd.notna(c):
            s = str(c).strip()
            if s in allow_map:
                lut[i] = allow_map[s]
    return codes, lut


def _apply_lut(codes_slice, lut):
    out = np.full(len(codes_slice), -1, dtype=np.int16)
    ok = codes_slice >= 0
    if np.any(ok):
        out[ok] = lut[codes_slice[ok]]
    return out


def _value_source(vcol):
    dt = vcol.dtype
    if isinstance(dt, np.dtype) and np.issubdtype(dt, np.floating):
        return 0, vcol.to_numpy(copy=False)
    if pd.api.types.is_numeric_dtype(dt) and not pd.api.types.is_bool_dtype(dt):
        return 0, vcol.to_numpy(dtype=np.float64, na_value=np.nan)
    return 1, None


def _dedup_keep_last_3key(key_u, av, ts):
    n = len(key_u)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    k0, k1 = key_u[:-1], key_u[1:]
    a0, a1 = av[:-1], av[1:]
    t0, t1 = ts[:-1], ts[1:]
    ordered = bool(np.all((k1 > k0) | ((k1 == k0) & ((a1 > a0) | ((a1 == a0) & (t1 >= t0))))))
    order = np.arange(n, dtype=np.int64) if ordered else np.lexsort((ts, av, key_u))
    ku_s = key_u[order]
    av_s = av[order]
    keep = np.empty(n, dtype=np.bool_)
    keep[:-1] = (ku_s[:-1] != ku_s[1:]) | (av_s[:-1] != av_s[1:])
    keep[-1] = True
    return order[keep]


def _winsor_scale(x, use_med_center, floor_val):
    if len(x) < 2:
        return float(floor_val)
    if use_med_center:
        med = float(np.median(x))
        s_mad = 1.4826 * float(np.median(np.abs(x - med)))
        lo, hi = np.percentile(x, [5.0, 95.0])
        s_win = float(np.std(np.clip(x, lo, hi), ddof=1))
        return float(max(s_mad, 0.5 * s_win, floor_val))
    s_mad = 1.4826 * float(np.median(np.abs(x)))
    hi_abs = float(np.percentile(np.abs(x), 95.0))
    clipped = np.clip(x, -hi_abs, hi_abs)
    s_win = float(np.sqrt(np.mean(clipped * clipped)))
    return float(max(s_mad, 0.5 * s_win, floor_val))


def _ema_clip_free(x, half_life, block_close_ms, mean_start_ms):
    n = len(x)
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0:
        return out
    k_len = 3 * half_life + 1
    ker = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(half_life))
    ker_sum = float(np.sum(ker))
    fin = np.isfinite(x)
    x0 = np.where(fin, x, 0.0)
    num = np.convolve(x0, ker, mode="full")[:n]
    den = np.convolve(fin.astype(np.float64), ker, mode="full")[:n]
    ok = fin & (den >= 0.50 * ker_sum) & (block_close_ms >= mean_start_ms)
    out[ok] = num[ok] / den[ok]
    return out


def _ema_valid_mask(fin_x, half_life, block_close_ms, mean_start_ms):
    n = len(fin_x)
    if n == 0:
        return np.zeros(0, dtype=np.bool_)
    k_len = 3 * half_life + 1
    ker = np.power(2.0, -np.arange(k_len, dtype=np.float64) / float(half_life))
    ker_sum = float(np.sum(ker))
    den = np.convolve(fin_x.astype(np.float64), ker, mode="full")[:n]
    return fin_x & (den >= 0.50 * ker_sum) & (block_close_ms >= mean_start_ms)


def _stream_collapse_vol_side(df, venues, val_col, bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_has_close, shift_ms):
    n_ex = len(venues)
    corrupt_blk = np.zeros((2, n_ex, n_blk), dtype=np.bool_)
    summaries = {}
    req_cols = ("symbol", "exchange", "variant", "ts", "available_ts", val_col)
    if df is None or len(df) == 0 or len(bar_close_ms) == 0 or n_blk == 0 or n_ex == 0:
        return summaries, corrupt_blk
    for col in req_cols:
        if col not in df.columns:
            return summaries, corrupt_blk

    n_rows = len(df)
    max_close_ms = int(bar_close_ms[-1])
    n_bars = len(bar_close_ms)

    sym_codes, sym_lut = _cat_lut(df["symbol"], tuple(SYMBOLS))
    ex_codes, ex_lut = _cat_lut(df["exchange"], tuple(venues))
    var_codes, var_lut = _cat_lut(df["variant"], BUCKETS_ALL)
    av_arr = df["available_ts"].to_numpy(copy=False)
    ts_arr = df["ts"].to_numpy(copy=False)
    vcol = df[val_col]
    val_mode, val_arr = _value_source(vcol)

    for s_i in range(2):
        bufs = [[] for _ in range(n_ex)]
        for start in range(0, n_rows, CHUNK_ROWS):
            stop = min(start + CHUNK_ROWS, n_rows)
            sc = _apply_lut(sym_codes[start:stop], sym_lut)
            m0 = sc == s_i
            if not np.any(m0):
                continue
            ec = _apply_lut(ex_codes[start:stop], ex_lut)
            vc = _apply_lut(var_codes[start:stop], var_lut)
            m0 &= (ec >= 0) & (vc >= 0)
            if not np.any(m0):
                continue
            idx0 = np.flatnonzero(m0)
            ex_c = ec[idx0]
            var_c = vc[idx0]
            av_i = _arr_to_ms(av_arr[start:stop][idx0])
            ts_i = _arr_to_ms(ts_arr[start:stop][idx0])
            t_ok = (av_i > 0) & (ts_i > 0) & (av_i >= ts_i) & (av_i <= max_close_ms)
            if not np.any(t_ok):
                continue
            idx1 = idx0[t_ok]
            ex_c = ex_c[t_ok]
            var_c = var_c[t_ok]
            av_i = av_i[t_ok]
            ts_i = ts_i[t_ok]

            pos = np.searchsorted(bar_close_ms, av_i, side="left")
            cid_av = (av_i - shift_ms - 1) // BLOCK_MS + 1
            b_idx = cid_av - block_cid0
            pos_safe = np.minimum(pos, n_bars - 1)
            b_safe = np.clip(b_idx, 0, n_blk - 1)
            in_blk = (pos < n_bars) & (b_idx >= 0) & (b_idx < n_blk)
            in_blk &= (cid_bars[pos_safe] == cid_av) & block_has_close[b_safe]
            if not np.any(in_blk):
                continue
            idx2 = idx1[in_blk]
            ex_c = ex_c[in_blk]
            var_c = var_c[in_blk]
            av_i = av_i[in_blk]
            ts_i = ts_i[in_blk]
            b_idx = b_idx[in_blk]
            pos = pos[in_blk]

            if val_mode == 0:
                val_num = np.asarray(val_arr[start:stop][idx2], dtype=np.float64)
                non_null = ~np.isnan(val_num)
            else:
                raw_s = vcol.iloc[start:stop].iloc[idx2]
                non_null = raw_s.notna().to_numpy(dtype=np.bool_)
                val_num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            corrupt_row = non_null & ((~np.isfinite(val_num)) | (val_num < 0.0))
            if np.any(corrupt_row):
                corrupt_blk[s_i, ex_c[corrupt_row], b_idx[corrupt_row]] = True

            h_sub = np.clip((bar_close_ms[pos] - block_start_ms[b_idx]) // BAR_MS - 1, 0, 7).astype(np.int8)
            for e_i in range(n_ex):
                me = ex_c == e_i
                if np.any(me):
                    bufs[e_i].append((
                        var_c[me].astype(np.int8),
                        b_idx[me].astype(np.int32),
                        h_sub[me],
                        av_i[me],
                        ts_i[me],
                        val_num[me],
                    ))

        for e_i in range(n_ex):
            parts = bufs[e_i]
            bufs[e_i] = None
            if not parts:
                continue
            v_all = np.concatenate([p[0] for p in parts])
            b_all = np.concatenate([p[1] for p in parts])
            h_all = np.concatenate([p[2] for p in parts])
            av_all = np.concatenate([p[3] for p in parts])
            ts_all = np.concatenate([p[4] for p in parts])
            val_all = np.concatenate([p[5] for p in parts])
            del parts

            keep = _dedup_keep_last_3key(v_all.astype(np.int64), av_all, ts_all)
            v_k = v_all[keep]
            b_k = b_all[keep]
            h_k = h_all[keep]
            av_k = av_all[keep]
            val_kk = val_all[keep]
            val_k = np.where(np.isfinite(val_kk), val_kk, 0.0)
            del v_all, b_all, h_all, av_all, ts_all, val_all, keep, val_kk

            if len(av_k) == 0:
                continue
            if len(av_k) > 1 and not bool(np.all(av_k[1:] >= av_k[:-1])):
                ord_a = np.argsort(av_k, kind="mergesort")
                v_k = v_k[ord_a]
                b_k = b_k[ord_a]
                h_k = h_k[ord_a]
                av_k = av_k[ord_a]
                val_k = val_k[ord_a]
                del ord_a

            chg = np.empty(len(av_k), dtype=np.bool_)
            chg[0] = True
            chg[1:] = av_k[1:] != av_k[:-1]
            st = np.flatnonzero(chg)
            u_av = av_k[st]
            u_blk = b_k[st]
            u_hr = h_k[st]
            u_id = np.cumsum(chg, dtype=np.int64) - 1
            m_7 = np.zeros((len(u_av), 7), dtype=np.float64)
            m_7[u_id, v_k.astype(np.int64)] = val_k
            tot_min = np.sum(m_7, axis=1)
            summaries[(s_i, e_i)] = (u_av, u_blk, u_hr, m_7, tot_min)
            del v_k, b_k, h_k, av_k, val_k, chg, st, u_id
        del bufs
    return summaries, corrupt_blk


def _ingest_hb_vol_perp2(ctx, venues, bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_close_ms, block_has_close, shift_ms, raw_start_ms):
    buy_df = ctx.hyblock("hb_buy_volume")
    buy_sum, b_cor = _stream_collapse_vol_side(
        buy_df, venues, "buy_volume", bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_has_close, shift_ms
    )
    del buy_df

    sell_df = ctx.hyblock("hb_sell_volume")
    sell_sum, s_cor = _stream_collapse_vol_side(
        sell_df, venues, "sell_volume", bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_has_close, shift_ms
    )
    del sell_df

    B_bk = {v: {s: np.zeros((n_blk, 7), dtype=np.float64) for s in SYMBOLS} for v in venues}
    S_bk = {v: {s: np.zeros((n_blk, 7), dtype=np.float64) for s in SYMBOLS} for v in venues}
    good_blk = {v: {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS} for v in venues}
    fb_out = {v: {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS} for v in venues}
    fs_out = {v: {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS} for v in venues}

    for s_i, sym in enumerate(SYMBOLS):
        for e_i, ven in enumerate(venues):
            b_pack = buy_sum.pop((s_i, e_i), None)
            s_pack = sell_sum.pop((s_i, e_i), None)
            if b_pack is None or s_pack is None:
                continue
            u_av_b, u_bb, u_hb, b_m7, tot_b_min = b_pack
            u_av_s, _u_bs, _u_hs, s_m7, tot_s_min = s_pack

            common_av, idx_cb, idx_cs = np.intersect1d(
                u_av_b, u_av_s, assume_unique=True, return_indices=True
            )
            if len(common_av) == 0:
                continue
            b_cm = u_bb[idx_cb].astype(np.int64)
            h_cm = u_hb[idx_cb].astype(np.int64)
            tb_cm = tot_b_min[idx_cb]
            ts_cm = tot_s_min[idx_cs]
            grid_cm_cnt = np.bincount(b_cm, minlength=n_blk)

            bh_cm = b_cm * 8 + h_cm
            pos_b_1h = np.bincount(bh_cm[tb_cm > 0.0], minlength=n_blk * 8).reshape(n_blk, 8)
            pos_s_1h = np.bincount(bh_cm[ts_cm > 0.0], minlength=n_blk * 8).reshape(n_blk, 8)
            h_live = (pos_b_1h > 0) & (pos_s_1h > 0)
            n_h_live = np.sum(h_live, axis=1)
            in_hl = h_live[b_cm, h_cm]
            if not np.any(in_hl):
                continue

            pb_mask = in_hl & (tb_cm > 0.0)
            ps_mask = in_hl & (ts_cm > 0.0)
            pos_b_blk = np.bincount(b_cm[pb_mask], minlength=n_blk)
            pos_s_blk = np.bincount(b_cm[ps_mask], minlength=n_blk)

            if np.any(pb_mask):
                b_pb, v_pb = b_cm[pb_mask], tb_cm[pb_mask]
                b_min = np.full(n_blk, np.inf, dtype=np.float64)
                b_max = np.full(n_blk, -np.inf, dtype=np.float64)
                np.minimum.at(b_min, b_pb, v_pb)
                np.maximum.at(b_max, b_pb, v_pb)
                b_sum = np.bincount(b_pb, weights=v_pb, minlength=n_blk)
                b_mean = np.where(pos_b_blk > 0, b_sum / np.maximum(pos_b_blk, 1), 0.0)
                fb_out[ven][sym] = (pos_b_blk >= 12) & ((b_max - b_min) <= 1e-12 * np.maximum(b_mean, 1e-30))
            if np.any(ps_mask):
                b_ps, v_ps = b_cm[ps_mask], ts_cm[ps_mask]
                s_min = np.full(n_blk, np.inf, dtype=np.float64)
                s_max = np.full(n_blk, -np.inf, dtype=np.float64)
                np.minimum.at(s_min, b_ps, v_ps)
                np.maximum.at(s_max, b_ps, v_ps)
                s_sum = np.bincount(b_ps, weights=v_ps, minlength=n_blk)
                s_mean = np.where(pos_s_blk > 0, s_sum / np.maximum(pos_s_blk, 1), 0.0)
                fs_out[ven][sym] = (pos_s_blk >= 12) & ((s_max - s_min) <= 1e-12 * np.maximum(s_mean, 1e-30))

            b_live = b_cm[in_hl]
            bm_live = b_m7[idx_cb[in_hl]]
            sm_live = s_m7[idx_cs[in_hl]]
            for k_b in range(7):
                B_bk[ven][sym][:, k_b] = np.bincount(b_live, weights=bm_live[:, k_b], minlength=n_blk)
                S_bk[ven][sym][:, k_b] = np.bincount(b_live, weights=sm_live[:, k_b], minlength=n_blk)
            B_tot = np.sum(B_bk[ven][sym], axis=1)
            S_tot = np.sum(S_bk[ven][sym], axis=1)

            v_cfg = VENUE_LIVENESS[ven]
            good_blk[ven][sym] = (
                block_has_close
                & (~b_cor[s_i, e_i]) & (~s_cor[s_i, e_i])
                & (grid_cm_cnt >= v_cfg["min_grid"])
                & (n_h_live >= v_cfg["min_hrs"])
                & (pos_b_blk >= v_cfg["min_pos"])
                & (pos_s_blk >= v_cfg["min_pos"])
                & (B_tot > 0.0) & (S_tot > 0.0)
                & (block_close_ms >= raw_start_ms)
            )
            del b_pack, s_pack, u_av_b, u_bb, u_hb, b_m7, tot_b_min, u_av_s, s_m7, tot_s_min, bm_live, sm_live
    return B_bk, S_bk, good_blk, fb_out, fs_out


def _immutable_hb_freeze(raw_arr, raw_fin, flat_b, flat_s, check_tail_raw=True):
    n = len(raw_fin)
    frz = np.zeros(n, dtype=np.bool_)
    for b in range(n):
        if not raw_fin[b]:
            continue
        s0 = max(0, b - 3)
        cb = 0
        cs = 0
        for j in range(b, s0 - 1, -1):
            if raw_fin[j]:
                if flat_b[j]:
                    cb += 1
                else:
                    break
        for j in range(b, s0 - 1, -1):
            if raw_fin[j]:
                if flat_s[j]:
                    cs += 1
                else:
                    break
        if cb >= 2 or cs >= 2:
            frz[b] = True
            continue
        if check_tail_raw:
            seg = raw_arr[s0 : b + 1]
            fin = seg[np.isfinite(seg)]
            if len(fin) >= 3:
                ref = float(np.median(np.abs(fin)))
                if float(np.ptp(fin)) <= 1e-12 * max(ref, 1e-30):
                    frz[b] = True
    return frz


def _build_hb_series(B_bk, S_bk, good_blk, fb_dict, fs_dict, venues, kind):
    has_data = {v: {} for v in venues}
    clean_raw = {v: {} for v in venues}
    live_eb = {v: {} for v in venues}
    for v in venues:
        for sym in SYMBOLS:
            B = B_bk[v][sym]
            S = S_bk[v][sym]
            gd = good_blk[v][sym]
            n_blk = len(gd)
            raw = np.full(n_blk, np.nan, dtype=np.float64)
            if kind == "eb4":
                tot = np.sum(B, axis=1) + np.sum(S, axis=1)
                rfin = gd & (tot > 0.0)
                frz = _immutable_hb_freeze(raw, rfin, fb_dict[v][sym], fs_dict[v][sym], check_tail_raw=False)
                has_data[v][sym] = rfin
                clean_raw[v][sym] = raw
                live_eb[v][sym] = rfin & (~frz)
                continue

            if kind == "small_1_3":
                bs, ss = np.sum(B[:, 0:3], axis=1), np.sum(S[:, 0:3], axis=1)
                ts = bs + ss
                ok = gd & (ts > 0.0)
                raw[ok] = -(bs[ok] - ss[ok]) / ts[ok]
            elif kind == "mid_ret_2_3":
                bs, ss = np.sum(B[:, 1:3], axis=1), np.sum(S[:, 1:3], axis=1)
                ts = bs + ss
                ok = gd & (ts > 0.0)
                raw[ok] = -(bs[ok] - ss[ok]) / ts[ok]
            elif kind == "micro_1_2":
                bs, ss = np.sum(B[:, 0:2], axis=1), np.sum(S[:, 0:2], axis=1)
                ts = bs + ss
                ok = gd & (ts > 0.0)
                raw[ok] = -(bs[ok] - ss[ok]) / ts[ok]
            elif kind == "fgap_10k":
                bs, ss = np.sum(B[:, 0:3], axis=1), np.sum(S[:, 0:3], axis=1)
                bl, sl = np.sum(B[:, 3:7], axis=1), np.sum(S[:, 3:7], axis=1)
                ts, tl = bs + ss, bl + sl
                ok = gd & (ts > 0.0) & (tl > 0.0)
                raw[ok] = (bl[ok] - sl[ok]) / tl[ok] - (bs[ok] - ss[ok]) / ts[ok]
            elif kind == "large_4_7":
                bl, sl = np.sum(B[:, 3:7], axis=1), np.sum(S[:, 3:7], axis=1)
                tl = bl + sl
                ok = gd & (tl > 0.0)
                raw[ok] = (bl[ok] - sl[ok]) / tl[ok]
            elif kind == "all_1_7":
                ba, sa = np.sum(B, axis=1), np.sum(S, axis=1)
                ta = ba + sa
                ok = gd & (ta > 0.0)
                raw[ok] = (ba[ok] - sa[ok]) / ta[ok]

            rfin = np.isfinite(raw)
            frz = _immutable_hb_freeze(raw, rfin, fb_dict[v][sym], fs_dict[v][sym], check_tail_raw=True)
            has_data[v][sym] = rfin
            clean_raw[v][sym] = np.where(frz, np.nan, raw)
            live_eb[v][sym] = np.isfinite(clean_raw[v][sym])
    return has_data, clean_raw, live_eb


def _ingest_metrics_5m(ctx, close_index, h_idx_bars, n_hrs, h0_ms, cid_bars, block_cid0, n_blk, block_close_ms, block_has_close, raw_start_ms, kind):
    col_name = "taker_buy_sell_ratio" if kind == "m5_taker_pro" else "global_account_ls_ratio"
    hd_out = {"metrics_5m": {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS}}
    cl_out = {"metrics_5m": {s: np.full(n_blk, np.nan, dtype=np.float64) for s in SYMBOLS}}
    raw_df = ctx.metric(col_name)
    if raw_df is None or len(raw_df) == 0 or len(close_index) == 0:
        return hd_out, cl_out
    m5 = raw_df.reindex(close_index)
    b_bars = cid_bars - block_cid0
    in_b = (b_bars >= 0) & (b_bars < n_blk)
    for sym in SYMBOLS:
        if sym not in m5.columns:
            continue
        s_raw = m5[sym]
        non_null = s_raw.notna().to_numpy(dtype=np.bool_)
        v_num = pd.to_numeric(s_raw, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        corrupt_row = in_b & non_null & ((~np.isfinite(v_num)) | (v_num < 0.0))
        corrupt_blk = np.zeros(n_blk, dtype=np.bool_)
        if np.any(corrupt_row):
            corrupt_blk[b_bars[corrupt_row]] = True
        v_ok = in_b & np.isfinite(v_num) & (v_num > 0.0) & (v_num <= 1000.0)
        soft_bad = in_b & non_null & (~corrupt_row) & (~v_ok)
        nn_cnt = np.bincount(b_bars[in_b & non_null], minlength=n_blk)
        sb_cnt = np.bincount(b_bars[soft_bad], minlength=n_blk)
        soft_ok = (nn_cnt == 0) | (sb_cnt <= 0.10 * nn_cnt)

        tr = np.full(len(v_num), np.nan, dtype=np.float64)
        if kind == "m5_taker_pro":
            tr[v_ok] = np.log(v_num[v_ok])
        else:
            tr[v_ok] = -100.0 * v_num[v_ok] / (1.0 + v_num[v_ok])
        cnt = np.bincount(b_bars[v_ok], minlength=n_blk)
        sm = np.bincount(b_bars[v_ok], weights=tr[v_ok], minlength=n_blk)
        good = block_has_close & (~corrupt_blk) & soft_ok & (cnt >= 4) & (block_close_ms >= raw_start_ms)
        raw_blk = np.full(n_blk, np.nan, dtype=np.float64)
        raw_blk[good] = sm[good] / cnt[good]

        tr_dense = np.full(n_hrs, np.nan, dtype=np.float64)
        tr_dense[h_idx_bars] = tr
        frz_hr = np.zeros(n_hrs, dtype=np.bool_)
        counts = {}
        fin_win = 0
        for h_i in range(n_hrs):
            v_add = tr_dense[h_i]
            if np.isfinite(v_add):
                k_a = round(float(v_add), 10)
                counts[k_a] = counts.get(k_a, 0) + 1
                fin_win += 1
            if h_i >= 32:
                v_rem = tr_dense[h_i - 32]
                if np.isfinite(v_rem):
                    k_r = round(float(v_rem), 10)
                    c_r = counts.get(k_r, 0) - 1
                    if c_r <= 0:
                        counts.pop(k_r, None)
                    else:
                        counts[k_r] = c_r
                    fin_win -= 1
            if fin_win >= 12 and len(counts) < 3:
                frz_hr[h_i] = True

        m5_frz = np.zeros(n_blk, dtype=np.bool_)
        for b in np.flatnonzero(good):
            hi_c = int((block_close_ms[b] - BAR_MS - h0_ms) // BAR_MS)
            if 0 <= hi_c < n_hrs and frz_hr[hi_c]:
                m5_frz[b] = True
        hd_out["metrics_5m"][sym] = good
        cl_out["metrics_5m"][sym] = np.where(m5_frz, np.nan, raw_blk)
    return hd_out, cl_out


def _price_flat_24h(px_dense, hi_c):
    sl = px_dense[max(0, hi_c - 23) : hi_c + 1]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if hi_c >= 23 and len(fin) < 2:
        return True
    if len(fin) < 2:
        return False
    med_p = float(np.median(fin))
    return (med_p <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * med_p)


def _tail4_flat_at(arr, idx, scale_ref):
    s0 = max(0, idx - 3)
    sl = arr[s0 : idx + 1]
    fin = sl[np.isfinite(sl)]
    return (len(fin) >= 3) and (float(np.ptp(fin)) <= 1e-12 * max(scale_ref, 1e-30))


def _channel_bounds(px_blk, bi, n_win):
    if bi < n_win:
        return False, np.nan, np.nan, False
    seg = px_blk[bi - n_win : bi]
    fin = seg[np.isfinite(seg) & (seg > 0.0)]
    min_req = int(np.ceil(0.75 * float(n_win)))
    if len(fin) < min_req:
        return False, np.nan, np.nan, False
    lo_v = float(np.min(fin))
    hi_v = float(np.max(fin))
    med_v = float(np.median(fin))
    ch_flat = (med_v <= 1e-30) or ((hi_v - lo_v) <= 1e-12 * med_v)
    return True, lo_v, hi_v, ch_flat


def _compute_eb4_ext(B_ext, S_ext, live_ext, cm_r, rel_w0):
    n_ext = len(live_ext)
    B_t = np.zeros((n_ext, 4), dtype=np.float64)
    S_t = np.zeros((n_ext, 4), dtype=np.float64)
    B_t[:, 0] = B_ext[:, 0] + B_ext[:, 1]
    S_t[:, 0] = S_ext[:, 0] + S_ext[:, 1]
    B_t[:, 1] = B_ext[:, 2]
    S_t[:, 1] = S_ext[:, 2]
    B_t[:, 2] = B_ext[:, 3]
    S_t[:, 2] = S_ext[:, 3]
    B_t[:, 3] = B_ext[:, 4] + B_ext[:, 5] + B_ext[:, 6]
    S_t[:, 3] = S_ext[:, 4] + S_ext[:, 5] + S_ext[:, 6]
    V_t = B_t + S_t
    D_t = B_t - S_t
    B_all = np.sum(B_t, axis=1)
    S_all = np.sum(S_t, axis=1)
    V_all = B_all + S_all

    v0_t = np.full(4, np.inf, dtype=np.float64)
    for t in range(4):
        vt_90 = V_t[rel_w0:, t]
        pos_v = vt_90[cm_r & (vt_90 > 0.0)]
        if len(pos_v) >= MIN_POS_V0:
            v0_t[t] = 0.25 * float(np.median(pos_v))

    out = np.full(n_ext, np.nan, dtype=np.float64)
    ok = live_ext & (V_all > 0.0)
    if not np.any(ok):
        return out
    I_all = np.zeros(n_ext, dtype=np.float64)
    I_all[ok] = (B_all[ok] - S_all[ok]) / V_all[ok]
    It = np.zeros((n_ext, 4), dtype=np.float64)
    for t in range(4):
        if np.isfinite(v0_t[t]):
            It[ok, t] = (D_t[ok, t] + v0_t[t] * I_all[ok]) / (V_t[ok, t] + v0_t[t])
        else:
            It[ok, t] = I_all[ok]
    out[ok] = 0.30 * (It[ok, 3] - It[ok, 0]) + 0.10 * (It[ok, 2] - It[ok, 1])
    return out


def _eval_block_signal(sym, eval_c, cfg, hd_dict, cl_dict, live_eb_dict, B_bk, S_bk, r8_dict, rv_dict, rv_frz, block_close_ms, mean_start_ms, kl_mean_start_ms):
    H = int(cfg["H"])
    kind = cfg["kind"]

    if kind == "kl_rvol":
        w0 = eval_c - (W_180 - 1)
        we0 = w0 - 3 * H
        if eval_c < 0 or w0 < 0 or we0 < 0:
            return False, False, np.nan
        sl_ext = slice(we0, eval_c + 1)
        rel_w0 = w0 - we0
        bc_ext = block_close_ms[sl_ext]
        r_ext = r8_dict[sym][sl_ext]
        rv_ext = rv_dict[sym][sl_ext]
        rvf_ext = rv_frz[sym][sl_ext]
        fin_r = np.isfinite(r_ext)
        wd_raw = fin_r & (np.isfinite(rv_ext) | rvf_ext)
        wd_m = _ema_valid_mask(wd_raw, H, bc_ext, kl_mean_start_ms)[rel_w0:]
        if (not wd_raw[-1]) or int(np.sum(wd_raw[rel_w0:])) < MIN_VALID_180 or (not wd_m[-1]) or int(np.sum(wd_m)) < MIN_VALID_180:
            return False, False, np.nan
        fin_j = fin_r & np.isfinite(rv_ext)
        cm_r = fin_j[rel_w0:]
        if rvf_ext[-1] or (not fin_j[-1]) or int(np.sum(cm_r)) < MIN_VALID_180:
            return True, True, np.nan
        r_cm = r_ext[rel_w0:][cm_r]
        rv_cm = rv_ext[rel_w0:][cm_r]
        med_abs_r = float(np.median(np.abs(r_cm)))
        sd_r = float(np.std(r_cm, ddof=1))
        med_rv = float(np.median(rv_cm))
        mad_rv = float(np.median(np.abs(rv_cm - med_rv)))
        sd_rv = float(np.std(rv_cm, ddof=1))
        ref_rv = max(abs(med_rv), 1.4826 * mad_rv, sd_rv)
        if (med_abs_r <= 1e-30) or (sd_r <= 1e-12 * med_abs_r) or (ref_rv <= 1e-30) or (sd_rv <= 1e-12 * ref_rv):
            return True, True, np.nan
        if _tail4_flat_at(r8_dict[sym], eval_c, med_abs_r) or _tail4_flat_at(rv_dict[sym], eval_c, ref_rv):
            return True, True, np.nan
        sc_r = _winsor_scale(r_cm, False, 0.0)
        sc_rv = _winsor_scale(rv_cm, True, 1e-6)
        phi_r = 3.0 * np.tanh(r_ext / (3.0 * sc_r))
        z_rv = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.00)))
        q_ext = np.where(fin_j, phi_r * w_rv, np.nan)
        m_180 = _ema_clip_free(q_ext, H, bc_ext, kl_mean_start_ms)[rel_w0:]
        cm_m = np.isfinite(m_180)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_VALID_180:
            return True, True, np.nan
        m_cm = m_180[cm_m]
        rms_m = float(np.sqrt(np.mean(m_cm * m_cm)))
        if float(np.std(m_cm, ddof=1)) <= 1e-12 * max(rms_m, 1e-30):
            return True, True, np.nan
        return True, False, float(cfg["sgn"]) * float(m_180[-1]) / max(rms_m, 0.04)

    w0 = eval_c - (W_90 - 1)
    we0 = w0 - 3 * H
    if eval_c < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    sl_ext = slice(we0, eval_c + 1)
    rel_w0 = w0 - we0
    bc_ext = block_close_ms[sl_ext]

    venues = cfg["venues"]
    min_v = int(cfg["min_v"])
    need_ret = bool(cfg["orth"])
    if need_ret:
        r_ext_all = r8_dict[sym][sl_ext]
        fin_r_ext = np.isfinite(r_ext_all)
    else:
        r_ext_all = None
        fin_r_ext = None

    def _subsets(cands):
        if len(cands) < min_v:
            return []
        if len(cands) == 2 and min_v == 1:
            return [cands, [cands[0]], [cands[1]]]
        return [cands]

    wd_cands = []
    for v in venues:
        h_ext = hd_dict[v][sym][sl_ext]
        if h_ext[-1] and int(np.sum(h_ext[rel_w0:])) >= MIN_VALID_90:
            wd_cands.append(v)

    wd_ok = False
    for sub in _subsets(wd_cands):
        cm_hd_ext = np.ones(len(bc_ext), dtype=np.bool_)
        for v in sub:
            cm_hd_ext &= hd_dict[v][sym][sl_ext]
        if need_ret:
            cm_hd_ext &= fin_r_ext
        cm_hd_r = cm_hd_ext[rel_w0:]
        cm_hd_m = _ema_valid_mask(cm_hd_ext, H, bc_ext, mean_start_ms)[rel_w0:]
        if cm_hd_r[-1] and int(np.sum(cm_hd_r)) >= MIN_VALID_90 and cm_hd_m[-1] and int(np.sum(cm_hd_m)) >= MIN_VALID_90:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan

    lv_cands = []
    for v in wd_cands:
        lv_ext = live_eb_dict[v][sym][sl_ext] if kind == "eb4" else np.isfinite(cl_dict[v][sym][sl_ext])
        if lv_ext[-1] and int(np.sum(lv_ext[rel_w0:])) >= MIN_VALID_90:
            lv_cands.append(v)

    floor_s = 0.0 if kind == "kl_ret" else (0.25 if kind == "m5_global_fade" else 0.005)
    use_med = bool(cfg["use_med_center"])

    for sub in _subsets(lv_cands):
        cm_ext = np.ones(len(bc_ext), dtype=np.bool_)
        for v in sub:
            lv_v = live_eb_dict[v][sym][sl_ext] if kind == "eb4" else np.isfinite(cl_dict[v][sym][sl_ext])
            cm_ext &= lv_v
        if need_ret:
            cm_ext &= fin_r_ext
        cm_r = cm_ext[rel_w0:]
        if (not cm_r[-1]) or int(np.sum(cm_r)) < MIN_VALID_90:
            continue
        cm_m_pre = _ema_valid_mask(cm_ext, H, bc_ext, mean_start_ms)[rel_w0:]
        if (not cm_m_pre[-1]) or int(np.sum(cm_m_pre)) < MIN_VALID_90:
            continue

        m_list = []
        sub_valid = True
        for v in sub:
            if kind == "eb4":
                rv_ext = _compute_eb4_ext(B_bk[v][sym][sl_ext], S_bk[v][sym][sl_ext], cm_ext, cm_r, rel_w0)
            else:
                rv_ext = np.where(cm_ext, cl_dict[v][sym][sl_ext], np.nan)
            rv_cm = rv_ext[rel_w0:][cm_r]
            if not np.all(np.isfinite(rv_cm)):
                sub_valid = False
                break
            if use_med:
                med_v = float(np.median(rv_cm))
                mad_v = float(np.median(np.abs(rv_cm - med_v)))
                sd_v = float(np.std(rv_cm, ddof=1))
                ref_v = max(abs(med_v), 1.4826 * mad_v, sd_v)
            else:
                med_v = 0.0
                mad_v = float(np.median(np.abs(rv_cm)))
                sd_v = float(np.std(rv_cm, ddof=1))
                ref_v = max(mad_v, sd_v)
            if (ref_v <= 1e-30) or (sd_v <= 1e-12 * ref_v):
                sub_valid = False
                break
            if kind in ("eb4", "kl_ret") and _tail4_flat_at(rv_ext, len(rv_ext) - 1, ref_v):
                sub_valid = False
                break
            sc_v = _winsor_scale(rv_cm, use_med, floor_s)
            if sc_v <= 1e-30:
                sub_valid = False
                break
            phi_ext = np.where(cm_ext, 3.0 * np.tanh((rv_ext - med_v) / (3.0 * sc_v)), np.nan)
            m_90 = _ema_clip_free(phi_ext, H, bc_ext, mean_start_ms)[rel_w0:]
            m_list.append(m_90)
        if not sub_valid:
            continue

        cm_m = np.ones(W_90, dtype=np.bool_)
        for m_90 in m_list:
            cm_m &= np.isfinite(m_90)
        if cfg["pool"] == "usdt_minus_coin":
            d_raw = 0.5 * (m_list[0] - m_list[1])
        else:
            d_raw = np.mean(np.vstack(m_list), axis=0)

        if need_ret:
            r_cm = r_ext_all[rel_w0:][cm_r]
            med_abs_r = float(np.median(np.abs(r_cm)))
            sd_r = float(np.std(r_cm, ddof=1))
            if (med_abs_r <= 1e-30) or (sd_r <= 1e-12 * med_abs_r) or _tail4_flat_at(r8_dict[sym], eval_c, med_abs_r):
                continue
            sc_r = _winsor_scale(r_cm, False, 0.0)
            ar_ext = np.abs(r_ext_all)
            ar_cm = ar_ext[rel_w0:][cm_r]
            med_ar = float(np.median(ar_cm))
            sc_ar = _winsor_scale(ar_cm, True, 1e-6)
            u_r_ext = np.where(cm_ext, 3.0 * np.tanh(r_ext_all / (3.0 * sc_r)), np.nan)
            u_ar_ext = np.where(cm_ext, 3.0 * np.tanh((ar_ext - med_ar) / (3.0 * sc_ar)), np.nan)
            mr_90 = _ema_clip_free(u_r_ext, H, bc_ext, mean_start_ms)[rel_w0:]
            mar_90 = _ema_clip_free(u_ar_ext, H, bc_ext, mean_start_ms)[rel_w0:]
            cm_m &= np.isfinite(mr_90) & np.isfinite(mar_90)
            if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_VALID_90:
                continue
            y_w = d_raw[cm_m]
            xr_w = mr_90[cm_m]
            ar_mu = float(np.mean(mar_90[cm_m]))
            xa_w = mar_90[cm_m] - ar_mu
            s_rr = float(np.dot(xr_w, xr_w)) + 1e-10
            s_aa = float(np.dot(xa_w, xa_w)) + 1e-10
            s_ra = float(np.dot(xr_w, xa_w))
            det = s_rr * s_aa - s_ra * s_ra
            if det > 1e-18:
                s_ry = float(np.dot(xr_w, y_w))
                s_ay = float(np.dot(xa_w, y_w))
                b_r = float(np.clip((s_aa * s_ry - s_ra * s_ay) / det, -3.0, 3.0))
                b_a = float(np.clip((s_rr * s_ay - s_ra * s_ry) / det, -3.0, 3.0))
                d_raw = d_raw - b_r * mr_90 - b_a * (mar_90 - ar_mu)

        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_VALID_90:
            continue
        d_cm = d_raw[cm_m]
        rms_d = float(np.sqrt(np.mean(d_cm * d_cm)))
        if float(np.std(d_cm, ddof=1)) <= 1e-12 * max(rms_d, 1e-30):
            continue
        floor_rms = 0.10 / float(np.sqrt(float(H) / 6.0))
        z_eff = float(cfg["sgn"]) * float(d_raw[-1]) / max(rms_d, floor_rms)
        return True, False, z_eff

    return True, True, np.nan


def target_weights(ctx, params=None):
    profiles = _profiles()
    raw_p = (params or {}).get("profile")
    prof = "p01" if raw_p is None else str(raw_p)
    if prof not in profiles:
        raise ValueError("Unknown profile: " + prof)
    cfg = profiles[prof]

    if ctx is None or ctx.close is None or len(ctx.close) == 0:
        return pd.DataFrame(columns=SYMBOLS, dtype=np.float64)
    if any(s not in ctx.close.columns for s in SYMBOLS):
        present = [s for s in SYMBOLS if s in ctx.close.columns]
        return pd.DataFrame(0.0, index=ctx.close.index, columns=present, dtype=np.float64)

    close_df = ctx.close[SYMBOLS]

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_open_ms)
    h0_ms = int(bar_open_ms[0])
    h_idx_bars = ((bar_open_ms - h0_ms) // BAR_MS).astype(np.int64)
    n_hrs = int(h_idx_bars[-1]) + 1

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    kl_raw_start_ms = BASE_KL_RAW_MS + shift_ms
    kl_mean_start_ms = BASE_KL_MEAN_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    cid_bars = (bar_close_ms - shift_ms - 1) // BLOCK_MS + 1
    block_cid0 = int(cid_bars[0])
    n_blk = int(cid_bars[-1]) - block_cid0 + 1
    block_close_ms = (block_cid0 + np.arange(n_blk, dtype=np.int64)) * BLOCK_MS + shift_ms
    block_start_ms = block_close_ms - BLOCK_MS
    is_blk_close = ((bar_close_ms - shift_ms) % BLOCK_MS) == 0
    block_has_close = np.zeros(n_blk, dtype=np.bool_)
    block_has_close[cid_bars[is_blk_close] - block_cid0] = True

    px_dense = {}
    px_blk_dict = {}
    sigma_eff_bars = {}
    r8_dict = {}
    rv_dict = {}
    rv_frz = {}
    ann_sqrt = float(np.sqrt(8760.0))
    r8_start_ms = kl_raw_start_ms if cfg["kind"] == "kl_rvol" else raw_start_ms

    for sym in SYMBOLS:
        raw_px = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        px_clean = np.where(np.isfinite(raw_px) & (raw_px > 0.0), raw_px, np.nan)
        pd_arr = np.full(n_hrs, np.nan, dtype=np.float64)
        pd_arr[h_idx_bars] = px_clean
        px_dense[sym] = pd_arr

        r1 = np.full(n_hrs, np.nan, dtype=np.float64)
        if n_hrs > 1:
            ok_p = np.isfinite(pd_arr[1:]) & np.isfinite(pd_arr[:-1])
            lr = np.full(n_hrs - 1, np.nan, dtype=np.float64)
            lr[ok_p] = np.log(pd_arr[1:][ok_p] / pd_arr[:-1][ok_p])
            lr[np.abs(lr) > 1.0] = np.nan
            r1[1:] = lr
        s_r1 = pd.Series(r1)
        sig2 = s_r1.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ann_sqrt
        sig20 = s_r1.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann_sqrt
        sig_eff_d = np.where(np.isfinite(sig2) & np.isfinite(sig20), np.maximum(sig2, sig20), np.nan)
        sigma_eff_bars[sym] = sig_eff_d[h_idx_bars]

        px_b = np.full(n_blk, np.nan, dtype=np.float64)
        px_b[cid_bars[is_blk_close] - block_cid0] = px_clean[is_blk_close]
        px_blk_dict[sym] = px_b

        r8 = np.full(n_blk, np.nan, dtype=np.float64)
        rv24 = np.full(n_blk, np.nan, dtype=np.float64)
        rvf = np.zeros(n_blk, dtype=np.bool_)
        for b in np.flatnonzero(block_has_close & (block_close_ms >= r8_start_ms)):
            if b >= 1 and np.isfinite(px_b[b]) and np.isfinite(px_b[b - 1]):
                val8 = float(np.log(px_b[b] / px_b[b - 1]))
                if abs(val8) <= 1.0:
                    r8[b] = val8
            if cfg["kind"] == "kl_rvol":
                hi_c = int((block_close_ms[b] - BAR_MS - h0_ms) // BAR_MS)
                if 0 <= hi_c < n_hrs:
                    sl24 = r1[max(0, hi_c - 23) : hi_c + 1]
                    f24 = sl24[np.isfinite(sl24)]
                    if len(f24) >= 12:
                        msq = float(np.mean(f24 * f24))
                        if msq <= 1e-24:
                            rvf[b] = True
                        else:
                            rv24[b] = 0.5 * float(np.log(msq))
        r8_dict[sym] = r8
        rv_dict[sym] = rv24
        rv_frz[sym] = rvf

    hd_dict = {}
    cl_dict = {}
    live_eb_dict = {}
    B_bk = {}
    S_bk = {}
    if cfg["src"] == "hb":
        B_bk, S_bk, gd_blk, fb_d, fs_d = _ingest_hb_vol_perp2(
            ctx, cfg["venues"], bar_close_ms, cid_bars, block_cid0, n_blk,
            block_start_ms, block_close_ms, block_has_close, shift_ms, raw_start_ms,
        )
        hd_dict, cl_dict, live_eb_dict = _build_hb_series(
            B_bk, S_bk, gd_blk, fb_d, fs_d, cfg["venues"], cfg["kind"]
        )
    elif cfg["src"] in ("m5_taker_pro", "m5_global_fade"):
        hd_dict, cl_dict = _ingest_metrics_5m(
            ctx, close_df.index, h_idx_bars, n_hrs, h0_ms, cid_bars, block_cid0, n_blk,
            block_close_ms, block_has_close, raw_start_ms, cfg["kind"],
        )
    elif cfg["src"] == "kl_ret":
        hd_dict = {"klines": {s: np.isfinite(r8_dict[s]) for s in SYMBOLS}}
        cl_dict = {"klines": {s: r8_dict[s] for s in SYMBOLS}}

    w_mat = np.zeros((n_bars, 2), dtype=np.float64)
    delay_b = int(cfg["delay_b"])
    max_hold_ms = (5 + delay_b) * BLOCK_MS
    exit_mode = cfg["exit_mode"]
    n_exit = int(cfg["n_exit"])
    rearm_on = bool(cfg["rearm"])

    for s_i, sym in enumerate(SYMBOLS):
        px_bars = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        sig_bars = sigma_eff_bars[sym]
        pd_arr = px_dense[sym]
        px_blk = px_blk_dict[sym]

        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        rearm_long = True
        rearm_short = True
        stop_long_bi = -1
        stop_short_bi = -1

        for i in range(n_bars):
            px_now = px_bars[i]
            bc_ms = int(bar_close_ms[i])
            hi_now = int(h_idx_bars[i])

            if not (np.isfinite(px_now) and px_now > 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_bi = -1
                stop_short_bi = -1
                w_mat[i, s_i] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0 and (last_valid_dec_ts is None or (bc_ms - last_valid_dec_ts) > max_hold_ms):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_bi = -1
                stop_short_bi = -1
                flushed_outage = True

            fresh_event = flushed_outage
            sig_eff = sig_bars[i]

            if is_blk_close[i] and bc_ms >= active_start_ms and (not flushed_outage):
                bi = int(cid_bars[i] - block_cid0)
                px_cur = float(px_blk[bi])
                p_flat = _price_flat_24h(pd_arr, hi_now)

                if exit_mode == "donchian_30_15":
                    exit_ok, lo_x, hi_x, ch_flat = _channel_bounds(px_blk, bi, n_exit)
                    ent_ok, lo_e, hi_e, ent_flat = _channel_bounds(px_blk, bi, 30)
                    if p_flat or (exit_ok and ch_flat) or (ent_ok and ent_flat):
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        last_valid_dec_ts = None
                        fresh_event = True
                    else:
                        if exit_ok and ent_ok:
                            last_valid_dec_ts = bc_ms
                        stopped_now = False
                        if dir_state == 1:
                            if ent_ok and px_cur < lo_e:
                                if np.isfinite(sig_eff):
                                    eff = max(float(sig_eff), VOL_FLOOR)
                                    dir_state = -1
                                    locked_w = min(W_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                fresh_event = True
                            elif exit_ok and px_cur < lo_x:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_event = True
                                stopped_now = True
                        elif dir_state == -1:
                            if ent_ok and px_cur > hi_e:
                                if np.isfinite(sig_eff):
                                    eff = max(float(sig_eff), VOL_FLOOR)
                                    dir_state = 1
                                    locked_w = min(W_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                fresh_event = True
                            elif exit_ok and px_cur > hi_x:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_event = True
                                stopped_now = True
                        if dir_state == 0 and (not stopped_now) and ent_ok and exit_ok and np.isfinite(sig_eff):
                            if px_cur > hi_e:
                                eff = max(float(sig_eff), VOL_FLOOR)
                                dir_state = 1
                                locked_w = min(W_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_event = True
                            elif px_cur < lo_e:
                                eff = max(float(sig_eff), VOL_FLOOR)
                                dir_state = -1
                                locked_w = min(W_CAP, VOL_TARGET / eff)
                                locked_sigma = eff
                                fresh_event = True
                else:
                    eval_c = bi - delay_b
                    sig_valid, flat_db, z_eff = _eval_block_signal(
                        sym, eval_c, cfg, hd_dict, cl_dict, live_eb_dict, B_bk, S_bk,
                        r8_dict, rv_dict, rv_frz, block_close_ms, mean_start_ms, kl_mean_start_ms,
                    )
                    if exit_mode == "pure_hb_osc":
                        if p_flat:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            last_valid_dec_ts = None
                            fresh_event = True
                        elif sig_valid:
                            last_valid_dec_ts = bc_ms
                            if flat_db:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_event = True
                            else:
                                if dir_state == 1:
                                    if z_eff <= -1.00:
                                        if np.isfinite(sig_eff):
                                            eff = max(float(sig_eff), VOL_FLOOR)
                                            dir_state = -1
                                            locked_w = min(W_CAP, VOL_TARGET / eff)
                                            locked_sigma = eff
                                        else:
                                            dir_state = 0
                                            locked_w = 0.0
                                            locked_sigma = np.nan
                                        fresh_event = True
                                    elif z_eff <= 0.0:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                        fresh_event = True
                                elif dir_state == -1:
                                    if z_eff >= 1.00:
                                        if np.isfinite(sig_eff):
                                            eff = max(float(sig_eff), VOL_FLOOR)
                                            dir_state = 1
                                            locked_w = min(W_CAP, VOL_TARGET / eff)
                                            locked_sigma = eff
                                        else:
                                            dir_state = 0
                                            locked_w = 0.0
                                            locked_sigma = np.nan
                                        fresh_event = True
                                    elif z_eff >= 0.0:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                        fresh_event = True
                                else:
                                    if z_eff >= 1.00 and np.isfinite(sig_eff):
                                        eff = max(float(sig_eff), VOL_FLOOR)
                                        dir_state = 1
                                        locked_w = min(W_CAP, VOL_TARGET / eff)
                                        locked_sigma = eff
                                        fresh_event = True
                                    elif z_eff <= -1.00 and np.isfinite(sig_eff):
                                        eff = max(float(sig_eff), VOL_FLOOR)
                                        dir_state = -1
                                        locked_w = min(W_CAP, VOL_TARGET / eff)
                                        locked_sigma = eff
                                        fresh_event = True
                    else:
                        exit_ok, lo_x, hi_x, ch_flat = _channel_bounds(px_blk, bi, n_exit)
                        if p_flat or (exit_ok and ch_flat):
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            last_valid_dec_ts = None
                            rearm_long = True
                            rearm_short = True
                            stop_long_bi = -1
                            stop_short_bi = -1
                            fresh_event = True
                        elif sig_valid and flat_db:
                            if exit_ok:
                                last_valid_dec_ts = bc_ms
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            rearm_long = True
                            rearm_short = True
                            stop_long_bi = -1
                            stop_short_bi = -1
                            fresh_event = True
                        else:
                            if sig_valid and exit_ok:
                                last_valid_dec_ts = bc_ms
                            stopped_now = False

                            if exit_mode == "trail_flip" and dir_state != 0 and sig_valid and exit_ok:
                                if dir_state == 1 and z_eff <= -1.00 and px_cur <= hi_x:
                                    if np.isfinite(sig_eff):
                                        eff = max(float(sig_eff), VOL_FLOOR)
                                        dir_state = -1
                                        locked_w = min(W_CAP, VOL_TARGET / eff)
                                        locked_sigma = eff
                                        rearm_long = True
                                        rearm_short = True
                                        stop_long_bi = -1
                                        stop_short_bi = -1
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_event = True
                                elif dir_state == -1 and z_eff >= 1.00 and px_cur >= lo_x:
                                    if np.isfinite(sig_eff):
                                        eff = max(float(sig_eff), VOL_FLOOR)
                                        dir_state = 1
                                        locked_w = min(W_CAP, VOL_TARGET / eff)
                                        locked_sigma = eff
                                        rearm_long = True
                                        rearm_short = True
                                        stop_long_bi = -1
                                        stop_short_bi = -1
                                    else:
                                        dir_state = 0
                                        locked_w = 0.0
                                        locked_sigma = np.nan
                                    fresh_event = True

                            if dir_state != 0 and (not fresh_event) and exit_ok:
                                if dir_state == 1 and px_cur < lo_x:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                                    stopped_now = True
                                    if rearm_on and ((not sig_valid) or z_eff > 0.25):
                                        rearm_long = False
                                        stop_long_bi = bi
                                elif dir_state == -1 and px_cur > hi_x:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                                    stopped_now = True
                                    if rearm_on and ((not sig_valid) or z_eff < -0.25):
                                        rearm_short = False
                                        stop_short_bi = bi

                            if dir_state == 0 and (not stopped_now):
                                if not rearm_long:
                                    if (stop_long_bi >= 0 and (bi - stop_long_bi) >= REARM_BLKS) or (sig_valid and z_eff <= 0.25):
                                        rearm_long = True
                                        stop_long_bi = -1
                                if not rearm_short:
                                    if (stop_short_bi >= 0 and (bi - stop_short_bi) >= REARM_BLKS) or (sig_valid and z_eff >= -0.25):
                                        rearm_short = True
                                        stop_short_bi = -1

                            if dir_state == 0 and (not stopped_now) and sig_valid and exit_ok and np.isfinite(sig_eff):
                                if z_eff >= 1.00 and px_cur >= lo_x and ((not rearm_on) or rearm_long):
                                    eff = max(float(sig_eff), VOL_FLOOR)
                                    dir_state = 1
                                    locked_w = min(W_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    rearm_long = True
                                    stop_long_bi = -1
                                    fresh_event = True
                                elif z_eff <= -1.00 and px_cur <= hi_x and ((not rearm_on) or rearm_short):
                                    eff = max(float(sig_eff), VOL_FLOOR)
                                    dir_state = -1
                                    locked_w = min(W_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    rearm_short = True
                                    stop_short_bi = -1
                                    fresh_event = True

            if dir_state != 0 and (last_valid_dec_ts is None or (bc_ms - last_valid_dec_ts) >= max_hold_ms):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                rearm_long = True
                rearm_short = True
                stop_long_bi = -1
                stop_short_bi = -1
                fresh_event = True

            if dir_state != 0 and (not fresh_event) and np.isfinite(sig_eff) and np.isfinite(locked_sigma):
                eff_now = max(float(sig_eff), VOL_FLOOR)
                if eff_now >= TRIM_MULT * locked_sigma:
                    locked_w = min(locked_w, min(W_CAP, VOL_TARGET / eff_now), locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            w_mat[i, s_i] = float(dir_state) * locked_w

    gross = np.abs(w_mat[:, 0]) + np.abs(w_mat[:, 1])
    over = gross > 1.0
    if np.any(over):
        w_mat[over] = w_mat[over] / gross[over, None]
    if cfg["leg"] == "long_only":
        w_mat = np.where(w_mat > 0.0, w_mat, 0.0)
    elif cfg["leg"] == "short_only":
        w_mat = np.where(w_mat < 0.0, w_mat, 0.0)

    return pd.DataFrame(w_mat, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
