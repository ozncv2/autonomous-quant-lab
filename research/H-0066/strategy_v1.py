import math
import numpy as np
import pandas as pd

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
LEVERAGE = 1.0
DATASETS = [
    "hb_bid_ask@binance_spot",
    "hb_bid_ask@binance_perp_stable",
    "hb_bid_ask@bybit_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLK_MS = 28_800_000
CHUNK_ROWS = 2_000_000
W_90 = 270
MIN_W90 = 135
W_180 = 540
MIN_W180 = 270

BASE_RAW_MS = 1_700_956_800_000
BASE_MEAN_MS = 1_703_116_800_000
BASE_ACTIVE_MS = 1_715_299_200_000
BASE_RV_RAW_MS = 1_698_883_200_000
BASE_RV_MEAN_MS = 1_699_488_000_000

BIN2_VENUES = ("binance_spot", "binance_perp_stable")
BOOK3_VENUES = ("binance_spot", "binance_perp_stable", "bybit_perp_coin")
MIN_VALID_MIN = {"binance_spot": 120, "binance_perp_stable": 120, "bybit_perp_coin": 48}

FLOOR_V = 0.005
FLOOR_R = 0.002
FLOOR_MU = 0.005
FLOOR_VP = 0.001
FLOOR_RES = 0.25
FLOOR_Z = 0.15
FLOOR_Z_RET = 0.05
FLOOR_Z_RVOL = 0.04
W_CAP = 0.175
VOL_TGT = 0.06
VOL_FLR = 0.15


def _cfg(
    src="hb",
    venues=("binance_spot", "binance_perp_stable"),
    pool_mode="bal50",
    min_v=1,
    band="depth_1",
    form="ratio",
    mode="stock",
    h_fast=9,
    h_slow=9,
    orth_mode="lin",
    sgn=1.0,
    th_in=1.00,
    th_out=0.00,
    delay_b=0,
    shift_h=4,
    leg_mode="both",
):
    return {
        "src": src,
        "venues": venues,
        "pool_mode": pool_mode,
        "min_v": min_v,
        "band": band,
        "form": form,
        "mode": mode,
        "h_fast": h_fast,
        "h_slow": h_slow,
        "orth_mode": orth_mode,
        "sgn": sgn,
        "th_in": th_in,
        "th_out": th_out,
        "delay_b": delay_b,
        "shift_h": shift_h,
        "leg_mode": leg_mode,
    }


def _profiles():
    bin2 = ("binance_spot", "binance_perp_stable")
    book3 = ("binance_spot", "binance_perp_stable", "bybit_perp_coin")
    return {
        "p01": _cfg(),
        "p02": _cfg(h_fast=6, h_slow=6),
        "p03": _cfg(h_fast=15, h_slow=15),
        "p04": _cfg(delay_b=1),
        "p05": _cfg(src="kl_ret", orth_mode="none", sgn=1.0, h_fast=9, h_slow=9),
        "p06": _cfg(src="kl_ret", orth_mode="none", sgn=-1.0, h_fast=9, h_slow=9),
        "p07": _cfg(src="kl_macd", orth_mode="none", sgn=1.0, h_fast=6, h_slow=24),
        "p08": _cfg(src="kl_rvol", orth_mode="none", sgn=1.0, h_fast=6, h_slow=6),
        "p09": _cfg(src="m5_taker", orth_mode="none", sgn=1.0, h_fast=9, h_slow=9),
        "p10": _cfg(src="m5_global", orth_mode="none", sgn=1.0, h_fast=9, h_slow=9),
        "p11": _cfg(orth_mode="none", sgn=1.0),
        "p12": _cfg(orth_mode="none", sgn=-1.0),
        "p13": _cfg(orth_mode="cubic"),
        "p14": _cfg(orth_mode="vol_int"),
        "p15": _cfg(mode="bp", h_fast=6, h_slow=24, orth_mode="bp_2var"),
        "p16": _cfg(pool_mode="spot_minus_perp", min_v=2),
        "p17": _cfg(band="depth_2"),
        "p18": _cfg(band="depth_5"),
        "p19": _cfg(band="ring_1_5"),
        "p20": _cfg(form="log_ratio"),
        "p21": _cfg(form="delta_usd"),
        "p22": _cfg(sgn=-1.0),
        "p23": _cfg(venues=("binance_spot",), pool_mode="eq", min_v=1),
        "p24": _cfg(venues=("binance_perp_stable",), pool_mode="eq", min_v=1),
        "p25": _cfg(venues=bin2, pool_mode="bal50", min_v=2),
        "p26": _cfg(venues=book3, pool_mode="bal50", min_v=1),
        "p27": _cfg(venues=("bybit_perp_coin",), pool_mode="eq", min_v=1),
        "p28": _cfg(shift_h=0),
        "p29": _cfg(leg_mode="long_only"),
        "p30": _cfg(leg_mode="short_only"),
    }


def _index_to_ms(idx):
    if idx is None or len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if np.issubdtype(idx.dtype, np.integer):
        return np.asarray(idx, dtype=np.int64)
    dti = pd.DatetimeIndex(idx)
    if dti.isna().any():
        raise ValueError("close index contains NaT")
    if dti.tz is not None:
        dti = dti.tz_convert("UTC").tz_localize(None)
    return ((dti - pd.Timestamp("1970-01-01")) // pd.Timedelta("1ms")).to_numpy(dtype=np.int64)


def _map_str_lut(series, lut):
    codes, uniques = pd.factorize(series, sort=False)
    mapped = np.full(max(len(uniques), 1), -1, dtype=np.int16)
    for i in range(len(uniques)):
        u = uniques[i]
        if pd.notna(u):
            k = str(u).strip().lower()
            if k in lut:
                mapped[i] = lut[k]
    out = np.full(len(codes), -1, dtype=np.int16)
    ok = codes >= 0
    if ok.any():
        out[ok] = mapped[codes[ok]]
    return out


def _cat_spec(series, lut):
    if isinstance(series.dtype, pd.CategoricalDtype):
        codes = series.cat.codes.to_numpy(copy=False)
        cats = series.cat.categories
        mp = np.full(max(len(cats), 1), -1, dtype=np.int16)
        for i in range(len(cats)):
            k = str(cats[i]).strip().lower()
            if k in lut:
                mp[i] = lut[k]
        return ("cat", codes, mp)
    return ("raw", series, None)


def _chunk_codes(spec, lut, st, en):
    kind, data, mp = spec
    if kind == "cat":
        c = np.asarray(data[st:en]).astype(np.int64)
        out = np.full(len(c), -1, dtype=np.int16)
        ok = c >= 0
        if ok.any():
            out[ok] = mp[c[ok]]
        return out
    return _map_str_lut(data.iloc[st:en], lut)


def _num_take(arr, st, en, sel):
    x = arr[st:en][sel]
    if x.dtype.kind in ("i", "u", "f"):
        vals = x.astype(np.float64)
        nn = ~np.isnan(vals)
        return vals, nn
    nn = np.asarray(pd.notna(x), dtype=bool)
    vals = pd.to_numeric(pd.Series(x), errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    return vals, nn


def _to_float_and_corrupt(series, min_val=0.0):
    nn = series.notna().to_numpy(dtype=bool)
    vals = pd.to_numeric(series, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    bad = nn & (~np.isfinite(vals) | (vals < min_val))
    return vals, nn, bad


def _dedup_2key_last(b, av, ts, *arrs):
    n = len(b)
    if n <= 1:
        return (b, av, ts) + arrs
    mono = (
        (b[:-1] < b[1:])
        | ((b[:-1] == b[1:]) & (av[:-1] < av[1:]))
        | ((b[:-1] == b[1:]) & (av[:-1] == av[1:]) & (ts[:-1] <= ts[1:]))
    ).all()
    if not mono:
        ord_i = np.lexsort((ts, av, b))
        b = b[ord_i]
        av = av[ord_i]
        ts = ts[ord_i]
        arrs = tuple(a[ord_i] for a in arrs)
    keep = np.empty(n, dtype=bool)
    keep[-1] = True
    keep[:-1] = (b[:-1] != b[1:]) | (av[:-1] != av[1:])
    return (b[keep], av[keep], ts[keep]) + tuple(a[keep] for a in arrs)


def _freeze_scan_4blk(raw_arr, intra_flat, block1_intra=True):
    n = len(raw_arr)
    frz = np.zeros(n, dtype=bool)
    fin = np.isfinite(raw_arr)
    for b in range(n):
        if not fin[b]:
            continue
        if intra_flat[b]:
            if block1_intra:
                frz[b] = True
                continue
            i0 = max(0, b - 3)
            prev_f = np.flatnonzero(fin[i0:b])
            if len(prev_f) > 0 and intra_flat[i0 + int(prev_f[-1])]:
                frz[b] = True
                continue
        i0 = max(0, b - 3)
        sl = raw_arr[i0 : b + 1]
        fm = fin[i0 : b + 1]
        if int(fm.sum()) >= 3:
            sl_f = sl[fm]
            med_abs = float(np.median(np.abs(sl_f)))
            if float(np.ptp(sl_f)) <= 1e-12 * max(med_abs, 1.0):
                frz[b] = True
    return frz


def _winsor_scale(x, floor_v, zero_anchored=True):
    n = len(x)
    if n < 2:
        return floor_v
    if zero_anchored:
        mad = 1.4826 * float(np.median(np.abs(x)))
    else:
        med = float(np.median(x))
        mad = 1.4826 * float(np.median(np.abs(x - med)))
    q05, q95 = np.quantile(x, [0.05, 0.95])
    xw = np.clip(x, q05, q95)
    sd = float(np.std(xw, ddof=1)) if n > 1 else 0.0
    return max(mad, 0.5 * sd, floor_v)


def _ema_weights(h, klen):
    j = np.arange(klen, dtype=np.float64)
    w = np.power(0.5, j / float(h))
    return w / float(w.sum())


def _ema_on_mask(x_ext, mask_ext, w_rev, blk_close_w90, mean_start_ms):
    klen = len(w_rev)
    m_f = mask_ext.astype(np.float64)
    x_z = np.where(mask_ext, x_ext, 0.0)
    den = np.convolve(m_f, w_rev, mode="valid")
    num = np.convolve(x_z, w_rev, mode="valid")
    cur_ok = mask_ext[klen - 1 :] & (den >= 0.50) & (blk_close_w90 >= mean_start_ms)
    out = np.full(len(den), np.nan, dtype=np.float64)
    out[cur_ok] = num[cur_ok] / den[cur_ok]
    return out, cur_ok


def _ema_reach(mask_ext, wf_rev, ws_rev, blk_close_w90, mean_start_ms):
    klen = len(ws_rev)
    m_f = mask_ext.astype(np.float64)
    df = np.convolve(m_f, wf_rev, mode="valid")
    ds = np.convolve(m_f, ws_rev, mode="valid")
    return mask_ext[klen - 1 :] & (df >= 0.50) & (ds >= 0.50) & (blk_close_w90 >= mean_start_ms)


def _ols_2var_resid(y, x1, x2, cm_m, clip_b=2.0):
    yc = y - float(np.mean(y[cm_m]))
    a1 = x1 - float(np.mean(x1[cm_m]))
    a2 = x2 - float(np.mean(x2[cm_m]))
    v1 = a1[cm_m]
    v2 = a2[cm_m]
    vy = yc[cm_m]
    n = float(len(vy))
    s11 = float(np.dot(v1, v1))
    s22 = float(np.dot(v2, v2))
    s12 = float(np.dot(v1, v2))
    sy1 = float(np.dot(v1, vy))
    sy2 = float(np.dot(v2, vy))
    if s11 / n <= 1e-6:
        return None
    det = s11 * s22 - s12 * s12
    if (s22 / n <= 1e-6) or (det <= 1e-6 * s11 * s22):
        b1 = float(np.clip(sy1 / s11, -clip_b, clip_b))
        return yc - b1 * a1
    b1 = float(np.clip((s22 * sy1 - s12 * sy2) / det, -clip_b, clip_b))
    b2 = float(np.clip((s11 * sy2 - s12 * sy1) / det, -clip_b, clip_b))
    return yc - b1 * a1 - b2 * a2


def _build_dense_1h(close_df, bar_close_ms):
    t0 = int(bar_close_ms[0])
    t1 = int(bar_close_ms[-1])
    n_h = int((t1 - t0) // BAR_MS) + 1
    h_idx = ((bar_close_ms - t0) // BAR_MS).astype(np.int64)
    px_1h = {}
    r_1h = {}
    sig_eff = {}
    ann = math.sqrt(8760.0)
    for sym in SYMBOLS:
        grid = np.full(n_h, np.nan, dtype=np.float64)
        lr = np.full(n_h, np.nan, dtype=np.float64)
        s_out = np.full(n_h, np.nan, dtype=np.float64)
        if sym in close_df.columns:
            raw = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
            valid_p = np.isfinite(raw) & (raw > 0.0)
            grid[h_idx[valid_p]] = raw[valid_p]
            both = np.isfinite(grid[1:]) & np.isfinite(grid[:-1])
            tmp = np.zeros(n_h - 1, dtype=np.float64)
            tmp[both] = np.log(grid[1:][both] / grid[:-1][both])
            ok_r = both & (np.abs(tmp) <= 1.0)
            lr[1:][ok_r] = tmp[ok_r]
            f_m = np.isfinite(lr).astype(np.int64)
            lz = np.where(np.isfinite(lr), lr, 0.0)
            c_n = np.concatenate(([0], np.cumsum(f_m)))
            c_1 = np.concatenate(([0.0], np.cumsum(lz)))
            c_2 = np.concatenate(([0.0], np.cumsum(lz * lz)))
            idx_hi = np.arange(n_h) + 1
            vols = {}
            for win, min_n, key in ((48, 24, "s2"), (480, 240, "s20")):
                idx_lo = np.maximum(0, idx_hi - win)
                cnt = c_n[idx_hi] - c_n[idx_lo]
                s1 = c_1[idx_hi] - c_1[idx_lo]
                s2 = c_2[idx_hi] - c_2[idx_lo]
                ok_w = cnt >= min_n
                var = np.full(n_h, np.nan, dtype=np.float64)
                num_v = s2[ok_w] - (s1[ok_w] * s1[ok_w]) / cnt[ok_w]
                var[ok_w] = np.maximum(num_v / np.maximum(cnt[ok_w] - 1, 1), 0.0)
                vols[key] = np.sqrt(var) * ann
            ok_s = np.isfinite(vols["s2"]) & np.isfinite(vols["s20"])
            s_out[ok_s] = np.maximum(vols["s2"][ok_s], vols["s20"][ok_s])
        px_1h[sym] = grid
        r_1h[sym] = lr
        sig_eff[sym] = s_out
    return t0, n_h, h_idx, px_1h, r_1h, sig_eff


def _price_flat_24h(px_grid, hi):
    lo = max(0, hi - 23)
    sl = px_grid[lo : hi + 1]
    fin = sl[np.isfinite(sl)]
    if hi >= 23 and len(fin) < 2:
        return True
    if len(fin) < 2:
        return False
    med = float(np.median(fin))
    return (med <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * med)


def _ingest_hb_bid_ask(ctx, cfg, bar_close_ms, cid0, n_blk, blk_has_close, blk_close_ms, raw_start_ms):
    venues = cfg["venues"]
    band = cfg["band"]
    form = cfg["form"]
    is_ring = band == "ring_1_5"
    if is_ring:
        need_vars = {"depth_1": 0, "depth_5": 1}
    else:
        need_vars = {band: 0}
    sym_lut = {}
    for i, s in enumerate(SYMBOLS):
        sym_lut[s.lower()] = i
    ex_lut = {}
    for i, v in enumerate(venues):
        ex_lut[v.lower()] = i
    nv = len(venues)
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    max_close_ms = int(bar_close_ms[-1])
    grid_origin_ms = int(blk_close_ms[0]) - BLK_MS
    n_bc = len(bar_close_ms)

    rows = ctx.hyblock("hb_bid_ask")
    n_rows = 0 if rows is None else len(rows)

    corrupt_blk = np.zeros((2, nv, n_blk), dtype=bool)
    buckets = [[[] for _ in range(nv)] for _ in range(2)]

    if n_rows > 0:
        for req_col in ("symbol", "exchange", "variant", "ts", "available_ts", "bid", "ask"):
            if req_col not in rows.columns:
                raise ValueError("Missing required hb_bid_ask column: " + req_col)
        var_spec = _cat_spec(rows["variant"], need_vars)
        sym_spec = _cat_spec(rows["symbol"], sym_lut)
        ex_spec = _cat_spec(rows["exchange"], ex_lut)
        av_arr = rows["available_ts"].to_numpy()
        ts_arr = rows["ts"].to_numpy()
        bid_arr = rows["bid"].to_numpy()
        ask_arr = rows["ask"].to_numpy()
        for st in range(0, n_rows, CHUNK_ROWS):
            en = min(st + CHUNK_ROWS, n_rows)
            vc = _chunk_codes(var_spec, need_vars, st, en)
            m_v = vc >= 0
            if not m_v.any():
                continue
            sc = _chunk_codes(sym_spec, sym_lut, st, en)
            ec = _chunk_codes(ex_spec, ex_lut, st, en)
            m = m_v & (sc >= 0) & (ec >= 0)
            if not m.any():
                continue
            sel = np.flatnonzero(m)
            av, _ = _num_take(av_arr, st, en, sel)
            ts, _ = _num_take(ts_arr, st, en, sel)
            ok_t = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= float(max_close_ms)) & (av >= ts)
            if not ok_t.any():
                continue
            sel = sel[ok_t]
            av_i = av[ok_t].astype(np.int64)
            ts_i = ts[ok_t].astype(np.int64)
            del av, ts
            pos = np.searchsorted(bar_close_ms, av_i, side="left")
            ok_p = pos < n_bc
            if not ok_p.any():
                continue
            sel = sel[ok_p]
            pos = pos[ok_p]
            av_i = av_i[ok_p]
            ts_i = ts_i[ok_p]
            b_av = (av_i - shift_ms - 1) // BLK_MS + 1 - cid0
            b_bar = (bar_close_ms[pos] - shift_ms - 1) // BLK_MS + 1 - cid0
            ok_b = (b_av == b_bar) & (b_av >= 0) & (b_av < n_blk)
            if ok_b.any():
                b_cl = np.clip(b_av, 0, n_blk - 1)
                ok_b &= blk_has_close[b_cl] & (blk_close_ms[b_cl] >= raw_start_ms)
            if not ok_b.any():
                continue
            sel_b = sel[ok_b]
            bid_v, bid_nn = _num_take(bid_arr, st, en, sel_b)
            ask_v, ask_nn = _num_take(ask_arr, st, en, sel_b)
            bid_bad = bid_nn & (~np.isfinite(bid_v) | (bid_v < 0.0))
            ask_bad = ask_nn & (~np.isfinite(ask_v) | (ask_v < 0.0))
            b_ok = b_av[ok_b].astype(np.int32)
            av_ok = av_i[ok_b]
            ts_ok = ts_i[ok_b]
            sc_ok = sc[sel_b]
            ec_ok = ec[sel_b]
            vc_ok = vc[sel_b]
            bad_row = bid_bad | ask_bad
            if bad_row.any():
                corrupt_blk[sc_ok[bad_row], ec_ok[bad_row], b_ok[bad_row]] = True
            for s_idx in range(2):
                for e_idx in range(nv):
                    se = (sc_ok == s_idx) & (ec_ok == e_idx)
                    if se.any():
                        buckets[s_idx][e_idx].append(
                            (b_ok[se], av_ok[se], ts_ok[se], vc_ok[se], bid_v[se], ask_v[se])
                        )
            del sel, sel_b, bid_v, ask_v, bid_nn, ask_nn, bid_bad, ask_bad, bad_row, vc, sc, ec, m, m_v
        del av_arr, ts_arr, bid_arr, ask_arr, var_spec, sym_spec, ex_spec
    del rows

    clean_r = np.full((2, nv, n_blk), np.nan, dtype=np.float64)
    blk_frz = np.zeros((2, nv, n_blk), dtype=bool)
    raw_tot = np.full((2, nv, n_blk), np.nan, dtype=np.float64)

    for s_idx in range(2):
        for e_idx in range(nv):
            v_name = venues[e_idx]
            min_m = MIN_VALID_MIN[v_name]
            parts = buckets[s_idx][e_idx]
            buckets[s_idx][e_idx] = []
            if not parts:
                continue
            b_all = np.concatenate([p[0] for p in parts])
            av_all = np.concatenate([p[1] for p in parts])
            ts_all = np.concatenate([p[2] for p in parts])
            vc_all = np.concatenate([p[3] for p in parts])
            bid_all = np.concatenate([p[4] for p in parts])
            ask_all = np.concatenate([p[5] for p in parts])
            del parts

            raw_arr = np.full(n_blk, np.nan, dtype=np.float64)
            intra_flat = np.zeros(n_blk, dtype=bool)

            if not is_ring:
                b_d, av_d, ts_d, bid_d, ask_d = _dedup_2key_last(b_all, av_all, ts_all, bid_all, ask_all)
                del b_all, av_all, ts_all, vc_all, bid_all, ask_all
                non_blank = np.isfinite(bid_d) | np.isfinite(ask_d)
                b_nb = b_d[non_blank]
                bid_nb = bid_d[non_blank]
                ask_nb = ask_d[non_blank]
                valid_2s = np.isfinite(bid_nb) & np.isfinite(ask_nb) & (bid_nb > 0.0) & (ask_nb > 0.0)
                if len(b_nb) > 0:
                    uniq_b, start_i, cnt_nb = np.unique(b_nb, return_index=True, return_counts=True)
                    for idx_u in range(len(uniq_b)):
                        b_val = int(uniq_b[idx_u])
                        if corrupt_blk[s_idx, e_idx, b_val]:
                            continue
                        st = int(start_i[idx_u])
                        en = st + int(cnt_nb[idx_u])
                        vm = valid_2s[st:en]
                        n_val = int(vm.sum())
                        if n_val < min_m:
                            continue
                        if (int(cnt_nb[idx_u]) - n_val) > 0.10 * int(cnt_nb[idx_u]):
                            continue
                        bv = bid_nb[st:en][vm]
                        av_v = ask_nb[st:en][vm]
                        if form == "log_ratio":
                            stat_m = np.log(bv / av_v)
                        elif form == "delta_usd":
                            stat_m = bv - av_v
                            raw_tot[s_idx, e_idx, b_val] = float(np.median(bv + av_v))
                        else:
                            stat_m = (bv - av_v) / (bv + av_v)
                        raw_arr[b_val] = float(np.median(stat_m))
                        med_abs_m = float(np.median(np.abs(stat_m)))
                        intra_flat[b_val] = (n_val >= 12) and (float(np.ptp(stat_m)) <= 1e-12 * max(med_abs_m, 1.0))
            else:
                m0 = vc_all == 0
                m1 = vc_all == 1
                b0, av0, _, bid0, ask0 = _dedup_2key_last(b_all[m0], av_all[m0], ts_all[m0], bid_all[m0], ask_all[m0])
                b1, av1, _, bid1, ask1 = _dedup_2key_last(b_all[m1], av_all[m1], ts_all[m1], bid_all[m1], ask_all[m1])
                del b_all, av_all, ts_all, vc_all, bid_all, ask_all
                nb0 = np.isfinite(bid0) | np.isfinite(ask0)
                nb1 = np.isfinite(bid1) | np.isfinite(ask1)
                k0 = (b0[nb0].astype(np.int64) << 40) | (av0[nb0].astype(np.int64) - grid_origin_ms)
                k1 = (b1[nb1].astype(np.int64) << 40) | (av1[nb1].astype(np.int64) - grid_origin_ms)
                _, i0_m, i1_m = np.intersect1d(k0, k1, assume_unique=True, return_indices=True)
                if len(i0_m) > 0:
                    b_j = b0[nb0][i0_m]
                    bn = bid0[nb0][i0_m]
                    an = ask0[nb0][i0_m]
                    bf = bid1[nb1][i1_m]
                    af = ask1[nb1][i1_m]
                    ok_j = (
                        np.isfinite(bn) & np.isfinite(an) & np.isfinite(bf) & np.isfinite(af)
                        & (bn > 0.0) & (an > 0.0) & (bf >= 0.98 * bn) & (af >= 0.98 * an)
                    )
                    bo = np.maximum(bf - bn, 0.0)
                    ao = np.maximum(af - an, 0.0)
                    ok_j &= (bo > 0.0) & (ao > 0.0)
                    tot_nb = (
                        np.bincount(b0[nb0], minlength=n_blk)
                        + np.bincount(b1[nb1], minlength=n_blk)
                        - np.bincount(b_j, minlength=n_blk)
                    )
                    uniq_b, start_i, cnt_j = np.unique(b_j, return_index=True, return_counts=True)
                    for idx_u in range(len(uniq_b)):
                        b_val = int(uniq_b[idx_u])
                        if corrupt_blk[s_idx, e_idx, b_val]:
                            continue
                        st = int(start_i[idx_u])
                        en = st + int(cnt_j[idx_u])
                        vm = ok_j[st:en]
                        n_val = int(vm.sum())
                        if n_val < min_m:
                            continue
                        denom_nb = int(tot_nb[b_val])
                        if denom_nb <= 0 or (denom_nb - n_val) > 0.10 * denom_nb:
                            continue
                        bov = bo[st:en][vm]
                        aov = ao[st:en][vm]
                        stat_m = (bov - aov) / (bov + aov)
                        raw_arr[b_val] = float(np.median(stat_m))
                        med_abs_m = float(np.median(np.abs(stat_m)))
                        intra_flat[b_val] = (n_val >= 12) and (float(np.ptp(stat_m)) <= 1e-12 * max(med_abs_m, 1.0))

            frz_v = _freeze_scan_4blk(raw_arr, intra_flat, block1_intra=True)
            blk_frz[s_idx, e_idx] = frz_v
            clean_r[s_idx, e_idx] = np.where(frz_v, np.nan, raw_arr)

    return clean_r, blk_frz, raw_tot


def _ingest_m5_8h(ctx, close_df, metric_name, negate_pct, bar_close_ms, cid0, n_blk, blk_has_close, blk_close_ms, raw_start_ms, shift_ms):
    raw_df = ctx.metric(metric_name)
    clean_m = np.full((2, 1, n_blk), np.nan, dtype=np.float64)
    frz_m = np.zeros((2, 1, n_blk), dtype=bool)
    if raw_df is None or len(raw_df) == 0:
        return clean_m, frz_m
    b_bar = (bar_close_ms - shift_ms - 1) // BLK_MS + 1 - cid0
    uniq_b, start_i, cnt_b = np.unique(b_bar, return_index=True, return_counts=True)
    t0 = int(bar_close_ms[0])
    n_h = int((int(bar_close_ms[-1]) - t0) // BAR_MS) + 1
    h_idx = ((bar_close_ms - t0) // BAR_MS).astype(np.int64)

    for s_idx, sym in enumerate(SYMBOLS):
        if sym not in raw_df.columns:
            continue
        ser = raw_df[sym].reindex(close_df.index)
        vals, nn, bad = _to_float_and_corrupt(ser, 0.0)
        raw_arr = np.full(n_blk, np.nan, dtype=np.float64)
        intra_flat = np.zeros(n_blk, dtype=bool)
        v_1h = np.full(n_h, np.nan, dtype=np.float64)
        ok_v = np.isfinite(vals) & (vals > 0.0) & (vals <= 1000.0)
        v_1h[h_idx[ok_v]] = vals[ok_v]

        for idx_u in range(len(uniq_b)):
            b_int = int(uniq_b[idx_u])
            if b_int < 0 or b_int >= n_blk or (not blk_has_close[b_int]) or blk_close_ms[b_int] < raw_start_ms:
                continue
            st = int(start_i[idx_u])
            en = st + int(cnt_b[idx_u])
            if bad[st:en].any():
                continue
            n_nb = int(nn[st:en].sum())
            if n_nb == 0:
                continue
            vm = ok_v[st:en]
            n_val = int(vm.sum())
            if n_val < 2 or (n_nb - n_val) > 0.10 * n_nb:
                continue
            arr = vals[st:en][vm]
            tr = (-100.0 * arr / (1.0 + arr)) if negate_pct else np.log(arr)
            raw_arr[b_int] = float(np.median(tr))
            hi_end = int((int(blk_close_ms[b_int]) - t0) // BAR_MS)
            w32 = v_1h[max(0, hi_end - 31) : hi_end + 1]
            f32 = w32[np.isfinite(w32)]
            stale_32h = (len(f32) >= 8) and (len(np.unique(f32)) < 3)
            med_abs_tr = float(np.median(np.abs(tr)))
            intra_flat[b_int] = stale_32h or ((n_val >= 4) and (float(np.ptp(tr)) <= 1e-12 * max(med_abs_tr, 1.0)))

        frz_v = _freeze_scan_4blk(raw_arr, intra_flat, block1_intra=False)
        frz_m[s_idx, 0] = frz_v
        clean_m[s_idx, 0] = np.where(frz_v, np.nan, raw_arr)
    return clean_m, frz_m


def _subset_list(venues, min_v):
    nv = len(venues)
    if nv == 1:
        return [(0,)]
    if nv == 2:
        subs = [(0, 1), (0,), (1,)]
    else:
        subs = [(0, 1, 2), (0, 1), (0, 2), (1, 2), (0,), (1,), (2,)]
    return [s for s in subs if len(s) >= min_v]


def _pool_weights(venues, sub, pool_mode):
    names = [venues[i] for i in sub]
    if pool_mode == "spot_minus_perp":
        if "binance_spot" not in names or len(names) < 2:
            return None
        n_p = len(names) - 1
        return np.array([0.5 if nm == "binance_spot" else -0.5 / n_p for nm in names], dtype=np.float64)
    if pool_mode == "bal50" and "binance_spot" in names and len(names) >= 2:
        n_p = len(names) - 1
        return np.array([0.5 if nm == "binance_spot" else 0.5 / n_p for nm in names], dtype=np.float64)
    return np.full(len(names), 1.0 / len(names), dtype=np.float64)


def _eval_block(
    eval_b, cfg, clean_r, blk_frz, raw_tot, ln_px_blk, r_8h, rv_24h, rv_frz, blk_close_ms, mean_start_ms, rv_mean_ms
):
    src = cfg["src"]
    h_fast = cfg["h_fast"]
    h_slow = cfg["h_slow"]

    if src == "kl_rvol":
        klen_rv = 3 * h_fast + 1
        w0_rv = eval_b - (W_180 - 1)
        we0_rv = w0_rv - (klen_rv - 1)
        if eval_b < 0 or w0_rv < 0 or we0_rv < 0:
            return False, False, np.nan
        r_ext = r_8h[we0_rv : eval_b + 1]
        rv_ext = rv_24h[we0_rv : eval_b + 1]
        rf_ext = rv_frz[we0_rv : eval_b + 1]
        wf_rev = _ema_weights(h_fast, klen_rv)[::-1]
        bc_w180 = blk_close_ms[w0_rv : eval_b + 1]
        hd = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rf_ext)
        hd_ok = _ema_reach(hd, wf_rev, wf_rev, bc_w180, rv_mean_ms)
        if not hd_ok[-1] or int(hd_ok.sum()) < MIN_W180:
            return False, False, np.nan
        lv = np.isfinite(r_ext) & np.isfinite(rv_ext) & (~rf_ext)
        lv_ok = _ema_reach(lv, wf_rev, wf_rev, bc_w180, rv_mean_ms)
        if not lv_ok[-1] or int(lv_ok.sum()) < MIN_W180:
            return True, True, np.nan
        rv_w = rv_ext[klen_rv - 1 :][lv_ok]
        r_w = r_ext[klen_rv - 1 :][lv_ok]
        if float(np.std(rv_w, ddof=1)) <= 1e-9 or float(np.std(r_w, ddof=1)) <= 1e-9:
            return True, True, np.nan
        med_rv = float(np.median(rv_w))
        sc_rv = _winsor_scale(rv_w, 0.02, zero_anchored=False)
        z_rv = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.0)))
        sc_r = _winsor_scale(r_w, FLOOR_R, zero_anchored=True)
        q_ext = np.tanh(r_ext / (2.0 * sc_r)) * w_rv
        m_rv, m_ok = _ema_on_mask(q_ext, lv, wf_rev, bc_w180, rv_mean_ms)
        if not m_ok[-1] or int(m_ok.sum()) < MIN_W180:
            return True, True, np.nan
        mv = m_rv[m_ok]
        if float(np.std(mv, ddof=1)) <= 1e-9:
            return True, True, np.nan
        rms_m = float(np.sqrt(np.mean(mv * mv)))
        z_eff = cfg["sgn"] * float(m_rv[-1]) / max(rms_m, FLOOR_Z_RVOL)
        return True, False, z_eff

    klen = 3 * h_slow + 1
    w0 = eval_b - (W_90 - 1)
    we0 = w0 - (klen - 1)
    if eval_b < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan

    wf_rev = _ema_weights(h_fast, klen)[::-1]
    ws_rev = _ema_weights(h_slow, klen)[::-1]
    bc_w90 = blk_close_ms[w0 : eval_b + 1]

    if src == "kl_ret":
        r_ext = r_8h[we0 : eval_b + 1]
        m_ext = np.isfinite(r_ext)
        ok_w = _ema_reach(m_ext, wf_rev, wf_rev, bc_w90, mean_start_ms)
        if not ok_w[-1] or int(ok_w.sum()) < MIN_W90:
            return False, False, np.nan
        r_w = r_ext[klen - 1 :][m_ext[klen - 1 :]]
        if len(r_w) < MIN_W90 or float(np.std(r_w, ddof=1)) <= 1e-9:
            return True, True, np.nan
        sc_r = _winsor_scale(r_w, FLOOR_R, zero_anchored=True)
        u_ext = np.tanh(r_ext / (2.0 * sc_r))
        m_v, m_ok = _ema_on_mask(u_ext, m_ext, wf_rev, bc_w90, mean_start_ms)
        if not m_ok[-1] or int(m_ok.sum()) < MIN_W90:
            return True, True, np.nan
        mv = m_v[m_ok]
        if float(np.std(mv, ddof=1)) <= 1e-9:
            return True, True, np.nan
        z_eff = cfg["sgn"] * float(m_v[-1]) / max(float(np.sqrt(np.mean(mv * mv))), FLOOR_Z_RET)
        return True, False, z_eff

    if src == "kl_macd":
        p_ext = ln_px_blk[we0 : eval_b + 1]
        m_ext = np.isfinite(p_ext)
        ok_w = _ema_reach(m_ext, wf_rev, ws_rev, bc_w90, mean_start_ms)
        if not ok_w[-1] or int(ok_w.sum()) < MIN_W90:
            return False, False, np.nan
        ef, ok_f = _ema_on_mask(p_ext, m_ext, wf_rev, bc_w90, mean_start_ms)
        es, ok_s = _ema_on_mask(p_ext, m_ext, ws_rev, bc_w90, mean_start_ms)
        cm = ok_f & ok_s
        if not cm[-1] or int(cm.sum()) < MIN_W90:
            return True, True, np.nan
        vp = ef - es
        vp_c = vp[cm]
        if float(np.std(vp_c, ddof=1)) <= 1e-9:
            return True, True, np.nan
        sc_p = _winsor_scale(vp_c, FLOOR_VP, zero_anchored=True)
        u_p = 3.0 * np.tanh(vp / (3.0 * sc_p))
        up_c = u_p[cm]
        z_eff = cfg["sgn"] * float(u_p[-1]) / max(float(np.sqrt(np.mean(up_c * up_c))), FLOOR_Z_RET)
        return True, False, z_eff

    if src in ("m5_taker", "m5_global"):
        x_ext = clean_r[0, we0 : eval_b + 1]
        f_ext = blk_frz[0, we0 : eval_b + 1]
        hd = np.isfinite(x_ext) | f_ext
        hd_ok = _ema_reach(hd, wf_rev, wf_rev, bc_w90, mean_start_ms)
        if not hd_ok[-1] or int(hd_ok.sum()) < MIN_W90:
            return False, False, np.nan
        cm_r = np.isfinite(x_ext) & (~f_ext)
        cm_m = _ema_reach(cm_r, wf_rev, wf_rev, bc_w90, mean_start_ms)
        if not cm_m[-1] or int(cm_m.sum()) < MIN_W90:
            return True, True, np.nan
        if src == "m5_taker":
            x_w = x_ext[klen - 1 :][cm_r[klen - 1 :]]
            if len(x_w) < MIN_W90 or float(np.std(x_w, ddof=1)) <= 1e-9:
                return True, True, np.nan
            sc_x = _winsor_scale(x_w, FLOOR_V, zero_anchored=True)
            u_ext = np.tanh(x_ext / (2.0 * sc_x))
            m_v, _ = _ema_on_mask(u_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
            mv = m_v[cm_m]
            if float(np.std(mv, ddof=1)) <= 1e-9:
                return True, True, np.nan
            z_eff = cfg["sgn"] * float(m_v[-1]) / max(float(np.sqrt(np.mean(mv * mv))), FLOOR_Z_RET)
            return True, False, z_eff
        m_y, _ = _ema_on_mask(x_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
        med_y = float(np.median(m_y[cm_m]))
        y_c = m_y - med_y
        if float(np.std(y_c[cm_m], ddof=1)) <= 1e-9:
            return True, True, np.nan
        sc_y = _winsor_scale(y_c[cm_m], 0.05, zero_anchored=True)
        u_y = 3.0 * np.tanh(y_c / (3.0 * sc_y))
        uy_d = u_y - float(np.mean(u_y[cm_m]))
        uc = uy_d[cm_m]
        if float(np.std(uc, ddof=1)) <= 1e-6:
            return True, True, np.nan
        z_eff = cfg["sgn"] * float(uy_d[-1]) / max(float(np.sqrt(np.mean(uc * uc))), FLOOR_Z)
        return True, False, z_eff

    venues = cfg["venues"]
    min_v = cfg["min_v"]
    pool_mode = cfg["pool_mode"]
    orth = cfg["orth_mode"]
    is_bp = cfg["mode"] == "bp"
    subs = _subset_list(venues, min_v)

    r_ext = r_8h[we0 : eval_b + 1]
    p_ext = ln_px_blk[we0 : eval_b + 1]
    rv_ext = rv_24h[we0 : eval_b + 1]
    rf_ext = rv_frz[we0 : eval_b + 1]

    if orth == "none":
        px_hd_ext = np.ones(len(r_ext), dtype=bool)
        px_lv_ext = np.ones(len(r_ext), dtype=bool)
    elif orth in ("lin", "cubic"):
        px_hd_ext = np.isfinite(r_ext)
        px_lv_ext = np.isfinite(r_ext)
    elif orth == "vol_int":
        px_hd_ext = np.isfinite(r_ext) & (np.isfinite(rv_ext) | rf_ext)
        px_lv_ext = np.isfinite(r_ext) & np.isfinite(rv_ext) & (~rf_ext)
    else:
        px_hd_ext = np.isfinite(p_ext) & np.isfinite(r_ext)
        px_lv_ext = np.isfinite(p_ext) & np.isfinite(r_ext)

    wd_ok = False
    for sub in subs:
        if _pool_weights(venues, sub, pool_mode) is None:
            continue
        cm_hd = px_hd_ext.copy()
        for vi in sub:
            cm_hd &= np.isfinite(clean_r[vi, we0 : eval_b + 1]) | blk_frz[vi, we0 : eval_b + 1]
        reach_hd = _ema_reach(cm_hd, wf_rev, ws_rev, bc_w90, mean_start_ms)
        if reach_hd[-1] and int(reach_hd.sum()) >= MIN_W90:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan

    for sub in subs:
        w_vec = _pool_weights(venues, sub, pool_mode)
        if w_vec is None:
            continue
        cm_r = px_lv_ext.copy()
        for vi in sub:
            cm_r &= np.isfinite(clean_r[vi, we0 : eval_b + 1]) & (~blk_frz[vi, we0 : eval_b + 1])
        cm_m = _ema_reach(cm_r, wf_rev, ws_rev, bc_w90, mean_start_ms)
        if not cm_m[-1] or int(cm_m.sum()) < MIN_W90:
            continue

        u_x = None
        ux_d = None
        denom_x = 0.0
        x2_raw = None
        u_p = None
        u_acc = None

        if orth in ("lin", "cubic", "vol_int"):
            r_w = r_ext[klen - 1 :][cm_r[klen - 1 :]]
            if len(r_w) < MIN_W90 or float(np.std(r_w, ddof=1)) <= 1e-9:
                continue
            sc_r = _winsor_scale(r_w, FLOOR_R, zero_anchored=True)
            u_r_ext = np.tanh(r_ext / (2.0 * sc_r))
            m_u, _ = _ema_on_mask(u_r_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
            med_x = float(np.median(m_u[cm_m]))
            x_c = m_u - med_x
            if float(np.std(x_c[cm_m], ddof=1)) <= 1e-9:
                continue
            sc_x = _winsor_scale(x_c[cm_m], FLOOR_MU, zero_anchored=True)
            u_x = 3.0 * np.tanh(x_c / (3.0 * sc_x))
            ux_d = u_x - float(np.mean(u_x[cm_m]))
            denom_x = float(np.dot(ux_d[cm_m], ux_d[cm_m]))
            if denom_x / float(int(cm_m.sum())) <= 1e-6:
                continue
            if orth == "cubic":
                x2_raw = u_x * np.abs(u_x)
            elif orth == "vol_int":
                m_rv, _ = _ema_on_mask(rv_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
                rv_c = m_rv[cm_m]
                if float(np.std(rv_c, ddof=1)) <= 1e-9:
                    continue
                med_rv = float(np.median(rv_c))
                sc_rv = _winsor_scale(rv_c - med_rv, 0.02, zero_anchored=True)
                z_rv = np.clip((m_rv - med_rv) / sc_rv, -3.0, 3.0)
                x2_raw = u_x * z_rv
        elif orth == "bp_2var":
            ef_p, _ = _ema_on_mask(p_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
            es_p, _ = _ema_on_mask(p_ext, cm_r, ws_rev, bc_w90, mean_start_ms)
            vp = ef_p - es_p
            if float(np.std(vp[cm_m], ddof=1)) <= 1e-9:
                continue
            sc_p = _winsor_scale(vp[cm_m], FLOOR_VP, zero_anchored=True)
            u_p = 3.0 * np.tanh(vp / (3.0 * sc_p))
            ef_r, _ = _ema_on_mask(r_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
            es_r, _ = _ema_on_mask(r_ext, cm_r, ws_rev, bc_w90, mean_start_ms)
            vacc = ef_r - es_r
            if float(np.std(vacc[cm_m], ddof=1)) <= 1e-9:
                continue
            sc_a = _winsor_scale(vacc[cm_m], FLOOR_VP, zero_anchored=True)
            u_acc = 3.0 * np.tanh(vacc / (3.0 * sc_a))

        z_list = []
        sub_ok = True
        for vi in sub:
            x_ext = clean_r[vi, we0 : eval_b + 1]
            if cfg["form"] == "delta_usd":
                tot_w90 = raw_tot[vi, w0 : eval_b + 1][cm_r[klen - 1 :]]
                tot_w90 = tot_w90[np.isfinite(tot_w90)]
                if len(tot_w90) < MIN_W90:
                    sub_ok = False
                    break
                med_tot = float(np.median(tot_w90))
                if med_tot <= 1e-30:
                    sub_ok = False
                    break
                x_ext = x_ext / med_tot

            if cfg["form"] in ("log_ratio", "delta_usd"):
                xr_w = x_ext[klen - 1 :][cm_r[klen - 1 :]]
                if len(xr_w) < MIN_W90 or float(np.std(xr_w, ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                med_xr = float(np.median(xr_w))
                sc_xr = _winsor_scale(xr_w - med_xr, FLOOR_V, zero_anchored=True)
                x_ext = med_xr + 4.0 * sc_xr * np.tanh((x_ext - med_xr) / (4.0 * sc_xr))

            if is_bp:
                ef_x, _ = _ema_on_mask(x_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
                es_x, _ = _ema_on_mask(x_ext, cm_r, ws_rev, bc_w90, mean_start_ms)
                v_sig = ef_x - es_x
                if float(np.std(v_sig[cm_m], ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                sc_y = _winsor_scale(v_sig[cm_m], FLOOR_V, zero_anchored=True)
                u_y = 3.0 * np.tanh(v_sig / (3.0 * sc_y))
                e_v = _ols_2var_resid(u_y, u_p, u_acc, cm_m, clip_b=2.0)
                if e_v is None:
                    sub_ok = False
                    break
            else:
                m_y, _ = _ema_on_mask(x_ext, cm_r, wf_rev, bc_w90, mean_start_ms)
                med_y = float(np.median(m_y[cm_m]))
                y_c = m_y - med_y
                if float(np.std(y_c[cm_m], ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                sc_y = _winsor_scale(y_c[cm_m], FLOOR_V, zero_anchored=True)
                u_y = 3.0 * np.tanh(y_c / (3.0 * sc_y))
                uy_d = u_y - float(np.mean(u_y[cm_m]))
                if orth == "none":
                    e_v = uy_d
                elif orth == "lin":
                    b_ols = float(np.clip(float(np.dot(uy_d[cm_m], ux_d[cm_m])) / denom_x, -2.0, 2.0))
                    e_v = uy_d - b_ols * ux_d
                else:
                    e_v = _ols_2var_resid(uy_d, u_x, x2_raw, cm_m, clip_b=2.0)
                    if e_v is None:
                        sub_ok = False
                        break

            if orth == "none":
                z_v = e_v
            else:
                ec = e_v[cm_m]
                if float(np.std(ec, ddof=1)) <= 1e-9:
                    sub_ok = False
                    break
                sc_e = _winsor_scale(ec, FLOOR_RES, zero_anchored=True)
                z_v = 3.0 * np.tanh(e_v / (3.0 * sc_e))
            z_list.append(z_v)

        if not sub_ok:
            continue

        z_mat = np.vstack(z_list)
        mu_z = np.tensordot(w_vec, z_mat, axes=(0, 0))
        mu_c = mu_z[cm_m]
        if float(np.std(mu_c, ddof=1)) <= 1e-6:
            continue
        rms_mu = float(np.sqrt(np.mean(mu_c * mu_c)))
        z_eff = cfg["sgn"] * float(mu_z[-1]) / max(rms_mu, FLOOR_Z)
        return True, False, z_eff

    return True, True, np.nan


def target_weights(ctx, params=None):
    profiles = _profiles()
    if params is None:
        prof = "p01"
    else:
        raw_p = params.get("profile", "p01")
        prof = "p01" if raw_p is None else str(raw_p)
    if prof not in profiles:
        raise ValueError("Unknown profile: " + prof)
    cfg = profiles[prof]

    close_df = ctx.close
    if close_df is None or len(close_df) == 0:
        idx = pd.Index([]) if close_df is None else close_df.index
        return pd.DataFrame(0.0, index=idx, columns=SYMBOLS, dtype=np.float64)

    bar_open_ms = _index_to_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_close_ms)
    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_MS + shift_ms
    mean_start_ms = BASE_MEAN_MS + shift_ms
    active_start_ms = BASE_ACTIVE_MS + shift_ms
    rv_raw_ms = BASE_RV_RAW_MS + shift_ms
    rv_mean_ms = BASE_RV_MEAN_MS + shift_ms

    cid_bars = (bar_close_ms - shift_ms - 1) // BLK_MS + 1
    cid0 = int(cid_bars[0])
    n_blk = int(cid_bars[-1]) - cid0 + 1
    blk_close_ms = (cid0 + np.arange(n_blk, dtype=np.int64)) * BLK_MS + shift_ms
    close_bar_pos = np.full(n_blk, -1, dtype=np.int64)
    is_blk_close = (bar_close_ms - shift_ms) % BLK_MS == 0
    bc_idx = np.flatnonzero(is_blk_close)
    b_of_bc = (bar_close_ms[bc_idx] - shift_ms - 1) // BLK_MS + 1 - cid0
    close_bar_pos[b_of_bc] = bc_idx
    blk_has_close = close_bar_pos >= 0

    t0, n_h, h_idx, px_1h, r_1h, sig_eff = _build_dense_1h(close_df, bar_close_ms)

    need_rv = (cfg["src"] == "kl_rvol") or (cfg["orth_mode"] == "vol_int")
    r_min_ms = rv_raw_ms if cfg["src"] == "kl_rvol" else raw_start_ms
    ln_px_blk = np.full((2, n_blk), np.nan, dtype=np.float64)
    r_8h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_24h = np.full((2, n_blk), np.nan, dtype=np.float64)
    rv_frz = np.zeros((2, n_blk), dtype=bool)
    for s_idx, sym in enumerate(SYMBOLS):
        p_g = px_1h[sym]
        r_g = r_1h[sym]
        for b in range(n_blk):
            if not blk_has_close[b]:
                continue
            hi = int((int(blk_close_ms[b]) - t0) // BAR_MS)
            if 0 <= hi < n_h and np.isfinite(p_g[hi]):
                if blk_close_ms[b] >= raw_start_ms:
                    ln_px_blk[s_idx, b] = math.log(p_g[hi])
                hi_prev = hi - 8
                if hi_prev >= 0 and np.isfinite(p_g[hi_prev]):
                    lr8 = math.log(p_g[hi] / p_g[hi_prev])
                    if abs(lr8) <= 1.0 and blk_close_ms[b] >= r_min_ms:
                        r_8h[s_idx, b] = lr8
            if need_rv and blk_close_ms[b] >= r_min_ms and 0 <= hi < n_h:
                sl_r = r_g[max(0, hi - 23) : hi + 1]
                fr = sl_r[np.isfinite(sl_r)]
                if len(fr) >= 12:
                    msq = float(np.mean(fr * fr))
                    if msq <= 1e-24:
                        rv_frz[s_idx, b] = True
                    else:
                        rv_24h[s_idx, b] = 0.5 * math.log(msq)

    clean_r = None
    blk_frz = None
    raw_tot = None
    if cfg["src"] == "hb":
        clean_r, blk_frz, raw_tot = _ingest_hb_bid_ask(
            ctx, cfg, bar_close_ms, cid0, n_blk, blk_has_close, blk_close_ms, raw_start_ms
        )
    elif cfg["src"] == "m5_taker":
        clean_r, blk_frz = _ingest_m5_8h(
            ctx, close_df, "taker_buy_sell_ratio", False, bar_close_ms, cid0, n_blk, blk_has_close, blk_close_ms, raw_start_ms, shift_ms
        )
    elif cfg["src"] == "m5_global":
        clean_r, blk_frz = _ingest_m5_8h(
            ctx, close_df, "global_account_ls_ratio", True, bar_close_ms, cid0, n_blk, blk_has_close, blk_close_ms, raw_start_ms, shift_ms
        )

    out_w = np.zeros((n_bars, 2), dtype=np.float64)
    max_hold_ms = (5 + int(cfg["delay_b"])) * BLK_MS
    delay_b = int(cfg["delay_b"])

    for s_idx, sym in enumerate(SYMBOLS):
        p_g = px_1h[sym]
        se_g = sig_eff[sym]
        cr_s = clean_r[s_idx] if clean_r is not None else None
        bf_s = blk_frz[s_idx] if blk_frz is not None else None
        rt_s = raw_tot[s_idx] if raw_tot is not None else None

        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_ts = None

        for i in range(n_bars):
            ts_now = int(bar_close_ms[i])
            hi = int(h_idx[i])
            px_now = p_g[hi]

            if not np.isfinite(px_now) or px_now <= 0.0:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_ts = None
                out_w[i, s_idx] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0:
                if last_valid_ts is None or (ts_now - last_valid_ts) > max_hold_ms:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_ts = None
                    flushed_outage = True

            fresh_action = flushed_outage

            if is_blk_close[i] and ts_now >= active_start_ms:
                pf_24 = _price_flat_24h(p_g, hi)
                if pf_24:
                    if dir_state != 0:
                        fresh_action = True
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_ts = None
                elif not flushed_outage:
                    b_cur = int(cid_bars[i]) - cid0
                    eval_b = b_cur - delay_b
                    sig_v, flat_db, z_eff = _eval_block(
                        eval_b, cfg, cr_s, bf_s, rt_s, ln_px_blk[s_idx], r_8h[s_idx], rv_24h[s_idx], rv_frz[s_idx], blk_close_ms, mean_start_ms, rv_mean_ms
                    )
                    if sig_v and flat_db:
                        if dir_state != 0:
                            fresh_action = True
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        last_valid_ts = ts_now
                    elif sig_v and np.isfinite(z_eff):
                        last_valid_ts = ts_now
                        sv = se_g[hi]
                        long_trig = z_eff >= cfg["th_in"]
                        short_trig = z_eff <= -cfg["th_in"]

                        if dir_state == 0:
                            if long_trig and np.isfinite(sv):
                                eff = max(float(sv), VOL_FLR)
                                dir_state = 1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                fresh_action = True
                            elif short_trig and np.isfinite(sv):
                                eff = max(float(sv), VOL_FLR)
                                dir_state = -1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                fresh_action = True
                        elif dir_state == 1:
                            if short_trig:
                                if np.isfinite(sv):
                                    eff = max(float(sv), VOL_FLR)
                                    dir_state = -1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                fresh_action = True
                            elif z_eff <= cfg["th_out"]:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_action = True
                        elif dir_state == -1:
                            if long_trig:
                                if np.isfinite(sv):
                                    eff = max(float(sv), VOL_FLR)
                                    dir_state = 1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                fresh_action = True
                            elif z_eff >= -cfg["th_out"]:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                fresh_action = True

            if dir_state != 0:
                if last_valid_ts is None or (ts_now - last_valid_ts) >= max_hold_ms:
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_ts = None
                    fresh_action = True

            if dir_state != 0 and not fresh_action:
                sv = se_g[hi]
                if np.isfinite(sv):
                    eff_now = max(float(sv), VOL_FLR)
                    if eff_now >= 1.50 * locked_sigma:
                        locked_w = min(locked_w, min(W_CAP, VOL_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now

            out_w[i, s_idx] = float(dir_state) * locked_w

    gross = np.abs(out_w[:, 0]) + np.abs(out_w[:, 1])
    over = gross > 1.0
    if over.any():
        out_w[over] = out_w[over] / gross[over, None]

    if cfg["leg_mode"] == "long_only":
        out_w = np.maximum(out_w, 0.0)
    elif cfg["leg_mode"] == "short_only":
        out_w = np.minimum(out_w, 0.0)

    return pd.DataFrame(out_w, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
