import numpy as np
import pandas as pd
from pandas.api.types import is_integer_dtype

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_buy_volume@binance_spot",
    "hb_sell_volume@binance_spot",
    "hb_buy_volume@bybit_perp_coin",
    "hb_sell_volume@bybit_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 28_800_000
BASE_RAW_START_MS = 1_703_030_400_000
BASE_MEAN_START_MS = 1_704_326_400_000
BASE_ACTIVE_START_MS = 1_712_707_200_000

W_90 = 270
MIN_VALID_90 = 135
VOL_TARGET = 0.06
VOL_FLOOR = 0.15
W_CAP = 0.175
TRIM_MULT = 1.50

BUCKETS_ALL = (
    "bucket_1",
    "bucket_2",
    "bucket_3",
    "bucket_4",
    "bucket_5",
    "bucket_6",
    "bucket_7",
)
Z_BUCKET = np.array([-3.0, -2.0, -1.0, 0.0, 1.0, 2.0, 3.0], dtype=np.float64)
VENUE_LIVENESS = {
    "binance_spot": {"min_grid": 240, "min_hrs": 6, "min_pos": 180},
    "bybit_perp_coin": {"min_grid": 240, "min_hrs": 4, "min_pos": 48},
}


def _mp(**kw):
    d = {
        "kind": "a_tier",
        "venues": ("binance_spot", "bybit_perp_coin"),
        "min_v": 1,
        "pool": "avg",
        "H": 9,
        "use_med_center": False,
        "t_in": 1.00,
        "t_out": 0.25,
        "delay": 0,
        "shift_h": 4,
        "sign": 1.0,
        "leg": "both",
    }
    d.update(kw)
    return d


PROFILES = {
    "p01": _mp(),
    "p02": _mp(H=15),
    "p03": _mp(H=6),
    "p04": _mp(delay=1),
    "p05": _mp(kind="ret_x_rvol", venues=("klines",), min_v=1),
    "p06": _mp(kind="a_bkt_slope"),
    "p07": _mp(kind="price_ret", venues=("klines",), min_v=1, H=9),
    "p08": _mp(kind="price_ret", venues=("klines",), min_v=1, H=15),
    "p09": _mp(kind="price_ret", venues=("klines",), min_v=1, H=6),
    "p10": _mp(kind="m5_taker", venues=("metrics_5m",), min_v=1, H=9),
    "p11": _mp(kind="m5_taker", venues=("metrics_5m",), min_v=1, H=15),
    "p12": _mp(kind="m5_neg_global", venues=("metrics_5m",), min_v=1, H=9, use_med_center=True),
    "p13": _mp(kind="i_all"),
    "p14": _mp(kind="f_gap_10k"),
    "p15": _mp(kind="buy_rel_tier"),
    "p16": _mp(kind="sell_rel_tier"),
    "p17": _mp(kind="a_tier_no_b7"),
    "p18": _mp(use_med_center=True),
    "p19": _mp(kind="a_tier_orth_iall"),
    "p20": _mp(kind="a_tier_orth_ret"),
    "p21": _mp(kind="a_tier_1h_eqw"),
    "p22": _mp(t_out=0.00),
    "p23": _mp(sign=-1.0),
    "p24": _mp(venues=("binance_spot",), min_v=1),
    "p25": _mp(venues=("bybit_perp_coin",), min_v=1),
    "p26": _mp(min_v=2),
    "p27": _mp(min_v=2, pool="diff_spot_minus_bybit"),
    "p28": _mp(shift_h=0),
    "p29": _mp(leg="long_only"),
    "p30": _mp(leg="short_only"),
}


def _index_to_utc_ms(idx):
    if len(idx) == 0:
        return np.empty(0, dtype=np.int64)
    if is_integer_dtype(idx.dtype):
        return idx.to_numpy(dtype=np.int64)
    dt = pd.to_datetime(idx, utc=True)
    epoch = pd.Timestamp("1970-01-01", tz="UTC")
    return ((dt - epoch) // pd.Timedelta(milliseconds=1)).to_numpy(dtype=np.int64)


def _factorize_map(series, allowed_tuple):
    codes, uniques = pd.factorize(series, sort=False)
    lut = np.full(len(uniques), -1, dtype=np.int16)
    allow_map = {str(v): i for i, v in enumerate(allowed_tuple)}
    for i, u in enumerate(uniques):
        if pd.notna(u):
            s = str(u).strip()
            if s in allow_map:
                lut[i] = allow_map[s]
    out = np.full(len(codes), -1, dtype=np.int16)
    ok = codes >= 0
    out[ok] = lut[codes[ok]]
    return out


def _dedup_keep_last_3key(key_u, av, ts):
    n = len(key_u)
    if n <= 1:
        return np.arange(n, dtype=np.int64)
    dk = key_u[1:] - key_u[:-1]
    da = av[1:] - av[:-1]
    dt = ts[1:] - ts[:-1]
    ordered = bool(np.all((dk > 0) | ((dk == 0) & ((da > 0) | ((da == 0) & (dt >= 0))))))
    order = np.arange(n, dtype=np.int64) if ordered else np.lexsort((ts, av, key_u))
    ku_s = key_u[order]
    av_s = av[order]
    keep = np.empty(n, dtype=np.bool_)
    keep[:-1] = (ku_s[:-1] != ku_s[1:]) | (av_s[:-1] != av_s[1:])
    keep[-1] = True
    return order[keep]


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


def _parse_vol_table(df, venues, val_col, bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_has_close, shift_ms):
    n_ex = len(venues)
    corrupt_blk = np.zeros((2, n_ex, n_blk), dtype=np.bool_)
    empty = (
        np.empty(0, dtype=np.int16),
        np.empty(0, dtype=np.int16),
        np.empty(0, dtype=np.int16),
        np.empty(0, dtype=np.int64),
        np.empty(0, dtype=np.int16),
        np.empty(0, dtype=np.int64),
        np.empty(0, dtype=np.float64),
        corrupt_blk,
    )
    if df is None or len(df) == 0 or len(bar_close_ms) == 0 or n_blk == 0:
        return empty
    sym_c = _factorize_map(df["symbol"], SYMBOLS)
    ex_c = _factorize_map(df["exchange"], venues)
    var_c = _factorize_map(df["variant"], BUCKETS_ALL)
    m0 = (sym_c >= 0) & (ex_c >= 0) & (var_c >= 0)
    if not np.any(m0):
        return empty
    if np.all(m0):
        av_s = df["available_ts"]
        ts_s = df["ts"]
        raw_s = df[val_col]
    else:
        idx0 = np.flatnonzero(m0)
        sym_c = sym_c[m0]
        ex_c = ex_c[m0]
        var_c = var_c[m0]
        av_s = df["available_ts"].iloc[idx0]
        ts_s = df["ts"].iloc[idx0]
        raw_s = df[val_col].iloc[idx0]
    av = pd.to_numeric(av_s, errors="coerce").to_numpy(dtype=np.float64)
    ts = pd.to_numeric(ts_s, errors="coerce").to_numpy(dtype=np.float64)
    non_null = raw_s.notna().to_numpy(dtype=np.bool_)
    val_num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64)
    max_close_ms = float(bar_close_ms[-1])
    t_ok = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av >= ts) & (av <= max_close_ms)
    if not np.any(t_ok):
        return empty
    sym_c = sym_c[t_ok]
    ex_c = ex_c[t_ok]
    var_c = var_c[t_ok]
    av_i = av[t_ok].astype(np.int64)
    ts_i = ts[t_ok].astype(np.int64)
    non_null = non_null[t_ok]
    val_num = val_num[t_ok]
    pos = np.searchsorted(bar_close_ms, av_i, side="left")
    cid_av = (av_i - shift_ms - 1) // BLOCK_MS + 1
    b_idx = cid_av - block_cid0
    pos_safe = np.minimum(pos, len(bar_close_ms) - 1)
    b_safe = np.clip(b_idx, 0, n_blk - 1)
    in_blk = (pos < len(bar_close_ms)) & (b_idx >= 0) & (b_idx < n_blk)
    in_blk &= (cid_bars[pos_safe] == cid_av) & block_has_close[b_safe]
    if not np.any(in_blk):
        return empty
    sym_c = sym_c[in_blk]
    ex_c = ex_c[in_blk]
    var_c = var_c[in_blk]
    av_i = av_i[in_blk]
    ts_i = ts_i[in_blk]
    b_idx = b_idx[in_blk]
    pos = pos[in_blk]
    non_null = non_null[in_blk]
    val_num = val_num[in_blk]
    corrupt_row = non_null & ((~np.isfinite(val_num)) | (val_num < 0.0))
    if np.any(corrupt_row):
        corrupt_blk[sym_c[corrupt_row], ex_c[corrupt_row], b_idx[corrupt_row]] = True
    key_u = (sym_c.astype(np.int16) * n_ex + ex_c.astype(np.int16)) * 8 + var_c.astype(np.int16)
    keep_idx = _dedup_keep_last_3key(key_u, av_i, ts_i)
    sym_c = sym_c[keep_idx]
    ex_c = ex_c[keep_idx]
    var_c = var_c[keep_idx]
    b_idx = b_idx[keep_idx]
    pos = pos[keep_idx]
    av_i = av_i[keep_idx]
    val_num = val_num[keep_idx]
    h_sub = ((bar_close_ms[pos] - block_start_ms[b_idx]) // BAR_MS - 1).astype(np.int16)
    v_clean = np.where(np.isfinite(val_num), val_num, 0.0)
    return sym_c, ex_c, var_c, b_idx, h_sub, av_i, v_clean, corrupt_blk


def _ingest_hb_vol_pair(buy_df, sell_df, venues, bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_close_ms, block_has_close, shift_ms, raw_start_ms, kind):
    raw_out = {v: {s: np.full(n_blk, np.nan, dtype=np.float64) for s in SYMBOLS} for v in venues}
    iall_out = {v: {s: np.full(n_blk, np.nan, dtype=np.float64) for s in SYMBOLS} for v in venues}
    fb_out = {v: {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS} for v in venues}
    fs_out = {v: {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS} for v in venues}
    b_sym, b_ex, b_var, b_blk, b_hr, b_av, b_val, b_cor = _parse_vol_table(
        buy_df, venues, "buy_volume", bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_has_close, shift_ms
    )
    s_sym, s_ex, s_var, s_blk, s_hr, s_av, s_val, s_cor = _parse_vol_table(
        sell_df, venues, "sell_volume", bar_close_ms, cid_bars, block_cid0, n_blk, block_start_ms, block_has_close, shift_ms
    )
    for s_i, sym in enumerate(SYMBOLS):
        for e_i, ven in enumerate(venues):
            mb = (b_sym == s_i) & (b_ex == e_i)
            ms = (s_sym == s_i) & (s_ex == e_i)
            if not (np.any(mb) and np.any(ms)):
                continue
            bb, hb, avb, varb, vb = b_blk[mb], b_hr[mb], b_av[mb], b_var[mb], b_val[mb]
            bs, hs, avs, vars_, vs = s_blk[ms], s_hr[ms], s_av[ms], s_var[ms], s_val[ms]
            ord_b = np.argsort(avb, kind="mergesort")
            avb_s, bb_s, hb_s, vb_s = avb[ord_b], bb[ord_b], hb[ord_b], vb[ord_b]
            chg_b = np.empty(len(avb_s), dtype=np.bool_)
            chg_b[0] = True
            chg_b[1:] = avb_s[1:] != avb_s[:-1]
            st_b = np.flatnonzero(chg_b)
            u_av_b = avb_s[st_b]
            u_bb = bb_s[st_b]
            u_hb = hb_s[st_b]
            tot_b_min = np.add.reduceat(vb_s, st_b)

            ord_s = np.argsort(avs, kind="mergesort")
            avs_s, vs_s = avs[ord_s], vs[ord_s]
            chg_s = np.empty(len(avs_s), dtype=np.bool_)
            chg_s[0] = True
            chg_s[1:] = avs_s[1:] != avs_s[:-1]
            st_s = np.flatnonzero(chg_s)
            u_av_s = avs_s[st_s]
            tot_s_min = np.add.reduceat(vs_s, st_s)

            common_av, idx_cb, idx_cs = np.intersect1d(u_av_b, u_av_s, assume_unique=True, return_indices=True)
            if len(common_av) == 0:
                continue
            b_cm = u_bb[idx_cb]
            h_cm = u_hb[idx_cb]
            tb_cm = tot_b_min[idx_cb]
            ts_cm = tot_s_min[idx_cs]
            grid_cm_cnt = np.bincount(b_cm, minlength=n_blk)

            bh_cm = b_cm * 8 + h_cm.astype(np.int64)
            pos_b_1h = np.bincount(bh_cm[tb_cm > 0.0], minlength=n_blk * 8).reshape(n_blk, 8)
            pos_s_1h = np.bincount(bh_cm[ts_cm > 0.0], minlength=n_blk * 8).reshape(n_blk, 8)
            h_live = (pos_b_1h > 0) & (pos_s_1h > 0)
            n_h_live = np.sum(h_live, axis=1)
            in_hl = h_live[b_cm, h_cm]
            if not np.any(in_hl):
                continue
            live_av = common_av[in_hl]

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

            loc_b = np.searchsorted(live_av, avb)
            ok_b = (loc_b < len(live_av)) & (live_av[np.minimum(loc_b, len(live_av) - 1)] == avb)
            loc_s = np.searchsorted(live_av, avs)
            ok_s = (loc_s < len(live_av)) & (live_av[np.minimum(loc_s, len(live_av) - 1)] == avs)
            B_bk = np.bincount(bb[ok_b] * 7 + varb[ok_b].astype(np.int64), weights=vb[ok_b], minlength=n_blk * 7).reshape(n_blk, 7)
            S_bk = np.bincount(bs[ok_s] * 7 + vars_[ok_s].astype(np.int64), weights=vs[ok_s], minlength=n_blk * 7).reshape(n_blk, 7)
            B_tot = np.sum(B_bk, axis=1)
            S_tot = np.sum(S_bk, axis=1)

            v_cfg = VENUE_LIVENESS[ven]
            good = (
                block_has_close
                & (~b_cor[s_i, e_i])
                & (~s_cor[s_i, e_i])
                & (grid_cm_cnt >= v_cfg["min_grid"])
                & (n_h_live >= v_cfg["min_hrs"])
                & (pos_b_blk >= v_cfg["min_pos"])
                & (pos_s_blk >= v_cfg["min_pos"])
                & (B_tot > 0.0)
                & (S_tot > 0.0)
                & (block_close_ms >= raw_start_ms)
            )
            tot_all = B_tot + S_tot
            iall_out[ven][sym][good] = (B_tot[good] - S_tot[good]) / tot_all[good]

            if kind in ("a_tier", "a_tier_orth_iall", "a_tier_orth_ret"):
                db = (B_bk[good] @ Z_BUCKET) / B_tot[good]
                ds = (S_bk[good] @ Z_BUCKET) / S_tot[good]
                raw_out[ven][sym][good] = db - ds
            elif kind == "i_all":
                raw_out[ven][sym][good] = iall_out[ven][sym][good]
            elif kind == "f_gap_10k":
                b_l = np.sum(B_bk[:, 3:7], axis=1)
                s_l = np.sum(S_bk[:, 3:7], axis=1)
                b_s = np.sum(B_bk[:, 0:3], axis=1)
                s_s = np.sum(S_bk[:, 0:3], axis=1)
                gf = good & ((b_l + s_l) > 0.0) & ((b_s + s_s) > 0.0)
                raw_out[ven][sym][gf] = (b_l[gf] - s_l[gf]) / (b_l[gf] + s_l[gf]) - (b_s[gf] - s_s[gf]) / (b_s[gf] + s_s[gf])
            elif kind == "buy_rel_tier":
                db = (B_bk[good] @ Z_BUCKET) / B_tot[good]
                dp = ((B_bk[good] + S_bk[good]) @ Z_BUCKET) / tot_all[good]
                raw_out[ven][sym][good] = db - dp
            elif kind == "sell_rel_tier":
                ds = (S_bk[good] @ Z_BUCKET) / S_tot[good]
                dp = ((B_bk[good] + S_bk[good]) @ Z_BUCKET) / tot_all[good]
                raw_out[ven][sym][good] = -(ds - dp)
            elif kind == "a_tier_no_b7":
                b6 = np.sum(B_bk[:, 0:6], axis=1)
                s6 = np.sum(S_bk[:, 0:6], axis=1)
                g6 = good & (b6 > 0.0) & (s6 > 0.0)
                db6 = (B_bk[g6, 0:6] @ Z_BUCKET[0:6]) / b6[g6]
                ds6 = (S_bk[g6, 0:6] @ Z_BUCKET[0:6]) / s6[g6]
                raw_out[ven][sym][g6] = db6 - ds6
            elif kind == "a_bkt_slope":
                t_bk = B_bk + S_bk
                act = t_bk > 0.0
                n_act = np.sum(act, axis=1)
                ik = np.where(act, (B_bk - S_bk) / np.where(act, t_bk, 1.0), 0.0)
                z_bar = np.where(n_act > 0, (act.astype(np.float64) @ Z_BUCKET) / np.maximum(n_act, 1), 0.0)
                dz = np.where(act, Z_BUCKET[None, :] - z_bar[:, None], 0.0)
                den = np.sum(dz * dz, axis=1)
                num = np.sum(dz * ik, axis=1)
                gs = good & (n_act >= 3) & (den > 1e-12)
                raw_out[ven][sym][gs] = num[gs] / den[gs]
            elif kind == "a_tier_1h_eqw":
                B_bhk = np.bincount(
                    (bb[ok_b] * 8 + hb[ok_b].astype(np.int64)) * 7 + varb[ok_b].astype(np.int64),
                    weights=vb[ok_b],
                    minlength=n_blk * 56,
                ).reshape(n_blk, 8, 7)
                S_bhk = np.bincount(
                    (bs[ok_s] * 8 + hs[ok_s].astype(np.int64)) * 7 + vars_[ok_s].astype(np.int64),
                    weights=vs[ok_s],
                    minlength=n_blk * 56,
                ).reshape(n_blk, 8, 7)
                B_bh = np.sum(B_bhk, axis=2)
                S_bh = np.sum(S_bhk, axis=2)
                v_bh = h_live & (B_bh > 0.0) & (S_bh > 0.0)
                db_1h = np.where(v_bh, (B_bhk @ Z_BUCKET) / np.where(v_bh, B_bh, 1.0), 0.0)
                ds_1h = np.where(v_bh, (S_bhk @ Z_BUCKET) / np.where(v_bh, S_bh, 1.0), 0.0)
                a_1h = np.where(v_bh, db_1h - ds_1h, 0.0)
                cnt_1h = np.sum(v_bh, axis=1)
                g1h = good & (cnt_1h >= v_cfg["min_hrs"])
                raw_out[ven][sym][g1h] = np.sum(a_1h[g1h], axis=1) / cnt_1h[g1h]
    return raw_out, iall_out, fb_out, fs_out


def _ingest_metrics_5m(ctx, close_index, h_idx_bars, n_hrs, h0_ms, cid_bars, block_cid0, n_blk, block_close_ms, block_has_close, raw_start_ms, kind):
    col_name = "taker_buy_sell_ratio" if kind == "m5_taker" else "global_account_ls_ratio"
    raw_out = {"metrics_5m": {s: np.full(n_blk, np.nan, dtype=np.float64) for s in SYMBOLS}}
    frz_out = {"metrics_5m": {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS}}
    raw_df = ctx.metric(col_name)
    if raw_df is None or len(raw_df) == 0 or len(close_index) == 0:
        return raw_out, frz_out
    m5 = raw_df.reindex(close_index)
    b_bars = cid_bars - block_cid0
    in_b = (b_bars >= 0) & (b_bars < n_blk)
    for sym in SYMBOLS:
        if sym not in m5.columns:
            continue
        s_raw = m5[sym]
        non_null = s_raw.notna().to_numpy(dtype=np.bool_)
        v_num = pd.to_numeric(s_raw, errors="coerce").to_numpy(dtype=np.float64)
        corrupt_row = in_b & non_null & ((~np.isfinite(v_num)) | (v_num < 0.0))
        corrupt_blk = np.zeros(n_blk, dtype=np.bool_)
        if np.any(corrupt_row):
            corrupt_blk[b_bars[corrupt_row]] = True
        v_ok = in_b & np.isfinite(v_num) & (v_num > 0.0) & (v_num <= 1000.0)
        tr = np.full(len(v_num), np.nan, dtype=np.float64)
        if kind == "m5_taker":
            tr[v_ok] = np.log(v_num[v_ok])
        else:
            tr[v_ok] = -100.0 * v_num[v_ok] / (1.0 + v_num[v_ok])
        cnt = np.bincount(b_bars[v_ok], minlength=n_blk)
        sm = np.bincount(b_bars[v_ok], weights=tr[v_ok], minlength=n_blk)
        good = block_has_close & (~corrupt_blk) & (cnt >= 4) & (block_close_ms >= raw_start_ms)
        raw_out["metrics_5m"][sym][good] = sm[good] / cnt[good]
        tr_dense = np.full(n_hrs, np.nan, dtype=np.float64)
        tr_dense[h_idx_bars] = tr
        for b in np.flatnonzero(good):
            hi_c = int((block_close_ms[b] - BAR_MS - h0_ms) // BAR_MS)
            if 0 <= hi_c < n_hrs:
                sl32 = tr_dense[max(0, hi_c - 31):hi_c + 1]
                fin32 = sl32[np.isfinite(sl32)]
                if len(fin32) >= 12 and len(np.unique(np.round(fin32, 10))) < 3:
                    frz_out["metrics_5m"][sym][b] = True
    return raw_out, frz_out


def _price_flat_24h(px_dense, hi_c):
    sl = px_dense[max(0, hi_c - 23):hi_c + 1]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if hi_c >= 23 and len(fin) < 2:
        return True
    if len(fin) < 2:
        return False
    med_p = float(np.median(fin))
    return (med_p <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * med_p)


def _consec_flat_2(raw_arr, flat_arr, eval_c):
    s0 = max(0, eval_c - 3)
    sl_r = raw_arr[s0:eval_c + 1]
    sl_f = flat_arr[s0:eval_c + 1]
    consec = 0
    for j in range(len(sl_r) - 1, -1, -1):
        if np.isfinite(sl_r[j]):
            if sl_f[j]:
                consec += 1
            else:
                break
    return consec >= 2


def _tail4_flat(raw_arr, eval_c, scale_ref):
    s0 = max(0, eval_c - 3)
    sl = raw_arr[s0:eval_c + 1]
    fin = sl[np.isfinite(sl)]
    return (len(fin) >= 3) and (float(np.ptp(fin)) <= 1e-12 * max(scale_ref, 1e-30))


def _eval_block_signal(sym, eval_c, cfg, raw_dict, iall_dict, fb_dict, fs_dict, m5_frz, r8_dict, rv_dict, rv_frz, block_close_ms, mean_start_ms):
    H = cfg["H"]
    w0 = eval_c - (W_90 - 1)
    we0 = w0 - 3 * H
    if eval_c < 0 or w0 < 0 or we0 < 0:
        return False, False, np.nan
    sl_ext = slice(we0, eval_c + 1)
    rel_w0 = w0 - we0
    bc_ext = block_close_ms[sl_ext]
    kind = cfg["kind"]

    if kind == "ret_x_rvol":
        r_ext = r8_dict[sym][sl_ext]
        rv_ext = rv_dict[sym][sl_ext]
        rvf_ext = rv_frz[sym][sl_ext]
        fin_r = np.isfinite(r_ext)
        wd_rv = np.isfinite(rv_ext) | rvf_ext
        wd_raw = fin_r & wd_rv
        wd_m = _ema_valid_mask(wd_raw, H, bc_ext, mean_start_ms)[rel_w0:]
        if (not wd_raw[-1]) or int(np.sum(wd_raw[rel_w0:])) < MIN_VALID_90 or (not wd_m[-1]) or int(np.sum(wd_m)) < MIN_VALID_90:
            return False, False, np.nan
        fin_j = fin_r & np.isfinite(rv_ext)
        if rvf_ext[-1] or (not fin_j[-1]) or int(np.sum(fin_j[rel_w0:])) < MIN_VALID_90:
            return True, True, np.nan
        r_cm = r_ext[rel_w0:][fin_j[rel_w0:]]
        rv_cm = rv_ext[rel_w0:][fin_j[rel_w0:]]
        med_abs_r = float(np.median(np.abs(r_cm)))
        sd_r = float(np.std(r_cm, ddof=1))
        med_rv = float(np.median(rv_cm))
        mad_rv = float(np.median(np.abs(rv_cm - med_rv)))
        sd_rv = float(np.std(rv_cm, ddof=1))
        ref_rv = max(abs(med_rv), 1.4826 * mad_rv, sd_rv)
        if (med_abs_r <= 1e-30) or (sd_r <= 1e-12 * med_abs_r) or (ref_rv <= 1e-30) or (sd_rv <= 1e-12 * ref_rv):
            return True, True, np.nan
        if _tail4_flat(r8_dict[sym], eval_c, med_abs_r) or _tail4_flat(rv_dict[sym], eval_c, ref_rv):
            return True, True, np.nan
        sc_r = max(1.4826 * med_abs_r, 0.5 * sd_r)
        sc_rv = max(1.4826 * mad_rv, 0.5 * sd_rv)
        phi_r = np.tanh(r_ext / (2.0 * sc_r))
        z_rv = np.clip((rv_ext - med_rv) / sc_rv, -3.0, 3.0)
        w_rv = 1.0 / (1.0 + np.exp(-2.5 * (z_rv - 1.00)))
        q_ext = np.where(fin_j, phi_r * w_rv, np.nan)
        m_90 = _ema_clip_free(q_ext, H, bc_ext, mean_start_ms)[rel_w0:]
        cm_m = np.isfinite(m_90)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_VALID_90:
            return False, False, np.nan
        m_cm = m_90[cm_m]
        rms_m = float(np.sqrt(np.mean(m_cm * m_cm)))
        if float(np.std(m_cm, ddof=1)) <= 1e-12 * max(rms_m, 1e-30):
            return True, True, np.nan
        return True, False, cfg["sign"] * float(m_90[-1]) / max(rms_m, 0.04)

    venues = cfg["venues"]
    min_v = cfg["min_v"]
    need_iall = kind == "a_tier_orth_iall"
    need_ret = kind == "a_tier_orth_ret"
    if need_ret:
        r_ext_all = r8_dict[sym][sl_ext]
        r_ema_ok = _ema_valid_mask(np.isfinite(r_ext_all), H, bc_ext, mean_start_ms)[rel_w0:]
    else:
        r_ext_all = None
        r_ema_ok = None

    def _subsets(cands):
        if len(cands) < min_v:
            return []
        if len(cands) == 2 and min_v == 1:
            return [cands, [cands[0]], [cands[1]]]
        return [cands]

    wd_cands = []
    for v in venues:
        rv_ext = raw_dict[v][sym][sl_ext]
        fin_ext = np.isfinite(rv_ext)
        if need_iall:
            fin_ext = fin_ext & np.isfinite(iall_dict[v][sym][sl_ext])
        if fin_ext[-1] and int(np.sum(fin_ext[rel_w0:])) >= MIN_VALID_90:
            wd_cands.append(v)

    wd_ok = False
    for sub in _subsets(wd_cands):
        cm_raw = np.ones(W_90, dtype=np.bool_)
        cm_m = np.ones(W_90, dtype=np.bool_)
        for v in sub:
            f_ext = np.isfinite(raw_dict[v][sym][sl_ext])
            if need_iall:
                f_ext = f_ext & np.isfinite(iall_dict[v][sym][sl_ext])
            cm_raw &= f_ext[rel_w0:]
            cm_m &= _ema_valid_mask(f_ext, H, bc_ext, mean_start_ms)[rel_w0:]
        if need_ret:
            cm_raw &= np.isfinite(r_ext_all[rel_w0:])
            cm_m &= r_ema_ok
        if cm_raw[-1] and int(np.sum(cm_raw)) >= MIN_VALID_90 and cm_m[-1] and int(np.sum(cm_m)) >= MIN_VALID_90:
            wd_ok = True
            break
    if not wd_ok:
        return False, False, np.nan

    lv_cands = []
    for v in wd_cands:
        if v in fb_dict:
            if _consec_flat_2(raw_dict[v][sym], fb_dict[v][sym], eval_c):
                continue
            if _consec_flat_2(raw_dict[v][sym], fs_dict[v][sym], eval_c):
                continue
        elif v == "metrics_5m":
            if m5_frz[sym][eval_c]:
                continue
        lv_cands.append(v)

    for sub in _subsets(lv_cands):
        cm_raw = np.ones(W_90, dtype=np.bool_)
        for v in sub:
            cm_raw &= np.isfinite(raw_dict[v][sym][w0:eval_c + 1])
            if need_iall:
                cm_raw &= np.isfinite(iall_dict[v][sym][w0:eval_c + 1])
        if need_ret:
            cm_raw &= np.isfinite(r_ext_all[rel_w0:])
        if (not cm_raw[-1]) or int(np.sum(cm_raw)) < MIN_VALID_90:
            continue

        m_list = []
        sub_valid = True
        for v in sub:
            rv_ext = raw_dict[v][sym][sl_ext].copy()
            rv_cm = rv_ext[rel_w0:][cm_raw]
            if cfg["use_med_center"]:
                med_v = float(np.median(rv_cm))
                mad_v = float(np.median(np.abs(rv_cm - med_v)))
                sd_v = float(np.std(rv_cm, ddof=1))
                ref_v = max(abs(med_v), 1.4826 * mad_v, sd_v)
            else:
                med_v = 0.0
                mad_v = float(np.median(np.abs(rv_cm)))
                sd_v = float(np.std(rv_cm, ddof=1))
                ref_v = mad_v
            if (ref_v <= 1e-30) or (sd_v <= 1e-12 * ref_v) or _tail4_flat(raw_dict[v][sym], eval_c, ref_v):
                sub_valid = False
                break
            if need_iall:
                iv_ext = iall_dict[v][sym][sl_ext]
                iv_cm = iv_ext[rel_w0:][cm_raw]
                med_abs_i = float(np.median(np.abs(iv_cm)))
                sd_i = float(np.std(iv_cm, ddof=1))
                if (med_abs_i <= 1e-30) or (sd_i <= 1e-12 * med_abs_i):
                    sub_valid = False
                    break
                sc_i = max(1.4826 * med_abs_i, 0.5 * sd_i)
                ui_ext = np.tanh(iv_ext / (2.0 * sc_i))
                ui_cm = ui_ext[rel_w0:][cm_raw]
                ui_c = ui_cm - float(np.mean(ui_cm))
                var_u = float(np.dot(ui_c, ui_c))
                beta_i = (float(np.dot(rv_cm - float(np.mean(rv_cm)), ui_c)) / var_u) if var_u > 1e-24 else 0.0
                rv_ext = rv_ext - beta_i * ui_ext
                rv_cm = rv_ext[rel_w0:][cm_raw]
                med_v = 0.0
                mad_v = float(np.median(np.abs(rv_cm)))
                sd_v = float(np.std(rv_cm, ddof=1))
                if (max(mad_v, sd_v) <= 1e-30) or (sd_v <= 1e-12 * max(mad_v, sd_v)):
                    sub_valid = False
                    break
            sc_v = max(1.4826 * mad_v, 0.5 * sd_v)
            phi_ext = np.tanh((rv_ext - med_v) / (2.0 * sc_v))
            m_ext = _ema_clip_free(phi_ext, H, bc_ext, mean_start_ms)
            m_list.append(m_ext[rel_w0:])
        if not sub_valid:
            continue

        cm_m = np.ones(W_90, dtype=np.bool_)
        for m_90 in m_list:
            cm_m &= np.isfinite(m_90)
        if need_ret:
            r_cm = r_ext_all[rel_w0:][cm_raw]
            sc_r = max(1.4826 * float(np.median(np.abs(r_cm))), 0.5 * float(np.std(r_cm, ddof=1)))
            if sc_r > 1e-30:
                phi_r_ext = np.tanh(r_ext_all / (2.0 * sc_r))
                mr_90 = _ema_clip_free(phi_r_ext, H, bc_ext, mean_start_ms)[rel_w0:]
            else:
                mr_90 = np.zeros(W_90, dtype=np.float64)
            cm_m &= np.isfinite(mr_90)
        if (not cm_m[-1]) or int(np.sum(cm_m)) < MIN_VALID_90:
            continue

        if cfg["pool"] == "diff_spot_minus_bybit":
            d_raw = 0.5 * (m_list[0] - m_list[1])
        else:
            d_raw = np.mean(np.vstack(m_list), axis=0)

        if need_ret:
            mr_cm = mr_90[cm_m]
            mr_c = mr_cm - float(np.mean(mr_cm))
            var_r = float(np.dot(mr_c, mr_c))
            d_cm0 = d_raw[cm_m]
            beta_r = (float(np.dot(d_cm0 - float(np.mean(d_cm0)), mr_c)) / var_r) if var_r > 1e-24 else 0.0
            d_raw = d_raw - beta_r * mr_90

        d_cm = d_raw[cm_m]
        rms_d = float(np.sqrt(np.mean(d_cm * d_cm)))
        if float(np.std(d_cm, ddof=1)) <= 1e-12 * max(rms_d, 1e-30):
            continue
        floor_d = 0.06 / np.sqrt(float(H) / 9.0)
        z_m = cfg["sign"] * float(d_raw[-1]) / max(rms_d, floor_d)
        return True, False, z_m

    return True, True, np.nan


def target_weights(ctx, params=None):
    raw_p = (params or {}).get("profile")
    prof = "p01" if raw_p is None else str(raw_p)
    if prof not in PROFILES:
        raise ValueError(f"Unknown profile: {prof}")
    cfg = PROFILES[prof]
    if ctx.close is None or len(ctx.close) == 0:
        idx = ctx.index if ctx.close is None else ctx.close.index
        return pd.DataFrame(0.0, index=idx, columns=SYMBOLS, dtype=np.float64)
    close_df = ctx.close[SYMBOLS]
    weights = pd.DataFrame(0.0, index=close_df.index, columns=SYMBOLS, dtype=np.float64)
    if len(close_df) == 0:
        return weights

    bar_open_ms = _index_to_utc_ms(close_df.index)
    bar_close_ms = bar_open_ms + BAR_MS
    n_bars = len(bar_open_ms)
    h0_ms = int(bar_open_ms[0])
    h_idx_bars = ((bar_open_ms - h0_ms) // BAR_MS).astype(np.int64)
    n_hrs = int(h_idx_bars[-1]) + 1

    shift_ms = int(cfg["shift_h"]) * BAR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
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
    sigma_eff_bars = {}
    r8_dict = {}
    rv_dict = {}
    rv_frz = {}
    ann_sqrt = float(np.sqrt(8760.0))
    for sym in SYMBOLS:
        raw_px = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        px_clean = np.where(np.isfinite(raw_px) & (raw_px > 0.0), raw_px, np.nan)
        pd_arr = np.full(n_hrs, np.nan, dtype=np.float64)
        pd_arr[h_idx_bars] = px_clean
        px_dense[sym] = pd_arr

        r1 = np.full(n_hrs, np.nan, dtype=np.float64)
        if n_hrs > 1:
            ok_pair = np.isfinite(pd_arr[1:]) & np.isfinite(pd_arr[:-1])
            lr = np.full(n_hrs - 1, np.nan, dtype=np.float64)
            lr[ok_pair] = np.log(pd_arr[1:][ok_pair] / pd_arr[:-1][ok_pair])
            lr[np.abs(lr) > 1.0] = np.nan
            r1[1:] = lr
        s_r1 = pd.Series(r1)
        sig2 = s_r1.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ann_sqrt
        sig20 = s_r1.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann_sqrt
        sig_eff = np.where(np.isfinite(sig2) & np.isfinite(sig20), np.maximum(sig2, sig20), np.nan)
        sigma_eff_bars[sym] = sig_eff[h_idx_bars]

        r8 = np.full(n_blk, np.nan, dtype=np.float64)
        rv24 = np.full(n_blk, np.nan, dtype=np.float64)
        rvf = np.zeros(n_blk, dtype=np.bool_)
        for b in np.flatnonzero(block_has_close & (block_close_ms >= raw_start_ms)):
            hi_c = int((block_close_ms[b] - BAR_MS - h0_ms) // BAR_MS)
            hi_p = hi_c - 8
            if 0 <= hi_p and hi_c < n_hrs and np.isfinite(pd_arr[hi_c]) and np.isfinite(pd_arr[hi_p]):
                val8 = float(np.log(pd_arr[hi_c] / pd_arr[hi_p]))
                if abs(val8) <= 1.0:
                    r8[b] = val8
            if cfg["kind"] == "ret_x_rvol" and 0 <= hi_c < n_hrs:
                sl24 = r1[max(0, hi_c - 23):hi_c + 1]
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

    raw_dict = {}
    iall_dict = {}
    fb_dict = {}
    fs_dict = {}
    m5_frz = {s: np.zeros(n_blk, dtype=np.bool_) for s in SYMBOLS}
    if cfg["venues"][0] in ("binance_spot", "bybit_perp_coin"):
        buy_df = ctx.hyblock("hb_buy_volume")
        sell_df = ctx.hyblock("hb_sell_volume")
        raw_dict, iall_dict, fb_dict, fs_dict = _ingest_hb_vol_pair(
            buy_df,
            sell_df,
            cfg["venues"],
            bar_close_ms,
            cid_bars,
            block_cid0,
            n_blk,
            block_start_ms,
            block_close_ms,
            block_has_close,
            shift_ms,
            raw_start_ms,
            cfg["kind"],
        )
    elif cfg["venues"][0] == "metrics_5m":
        raw_dict, m5_frz_map = _ingest_metrics_5m(
            ctx,
            close_df.index,
            h_idx_bars,
            n_hrs,
            h0_ms,
            cid_bars,
            block_cid0,
            n_blk,
            block_close_ms,
            block_has_close,
            raw_start_ms,
            cfg["kind"],
        )
        m5_frz = m5_frz_map["metrics_5m"]
    else:
        raw_dict = {"klines": r8_dict}

    w_mat = np.zeros((n_bars, 2), dtype=np.float64)
    max_hold_ms = (5 + int(cfg["delay"])) * BLOCK_MS
    t_in = float(cfg["t_in"])
    t_out = float(cfg["t_out"])
    delay_blk = int(cfg["delay"])

    for s_i, sym in enumerate(SYMBOLS):
        px_bars = pd.to_numeric(close_df[sym], errors="coerce").to_numpy(dtype=np.float64)
        sig_bars = sigma_eff_bars[sym]
        pd_arr = px_dense[sym]
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None

        for i in range(n_bars):
            px_now = px_bars[i]
            bc_ms = int(bar_close_ms[i])
            hi_now = int(h_idx_bars[i])

            if not (np.isfinite(px_now) and px_now > 0.0):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                w_mat[i, s_i] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0 and (last_valid_dec_ts is None or (bc_ms - last_valid_dec_ts) > max_hold_ms):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                flushed_outage = True

            fresh_event = flushed_outage
            sig_eff = sig_bars[i]

            if is_blk_close[i] and bc_ms >= active_start_ms and (not flushed_outage):
                if _price_flat_24h(pd_arr, hi_now):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    last_valid_dec_ts = None
                    fresh_event = True
                else:
                    bi = int(cid_bars[i] - block_cid0)
                    eval_c = bi - delay_blk
                    sig_valid, flat_db, z_m = _eval_block_signal(
                        sym,
                        eval_c,
                        cfg,
                        raw_dict,
                        iall_dict,
                        fb_dict,
                        fs_dict,
                        m5_frz,
                        r8_dict,
                        rv_dict,
                        rv_frz,
                        block_close_ms,
                        mean_start_ms,
                    )
                    if sig_valid:
                        last_valid_dec_ts = bc_ms
                        if flat_db:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            fresh_event = True
                        else:
                            if dir_state == 1:
                                if z_m <= -t_in:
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
                                elif z_m <= t_out:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                            elif dir_state == -1:
                                if z_m >= t_in:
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
                                elif z_m >= -t_out:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    fresh_event = True
                            else:
                                if z_m >= t_in and np.isfinite(sig_eff):
                                    eff = max(float(sig_eff), VOL_FLOOR)
                                    dir_state = 1
                                    locked_w = min(W_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    fresh_event = True
                                elif z_m <= -t_in and np.isfinite(sig_eff):
                                    eff = max(float(sig_eff), VOL_FLOOR)
                                    dir_state = -1
                                    locked_w = min(W_CAP, VOL_TARGET / eff)
                                    locked_sigma = eff
                                    fresh_event = True

            if dir_state != 0 and (last_valid_dec_ts is None or (bc_ms - last_valid_dec_ts) >= max_hold_ms):
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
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

    weights.iloc[:, 0] = w_mat[:, 0]
    weights.iloc[:, 1] = w_mat[:, 1]
    return weights
