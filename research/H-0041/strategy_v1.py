import math
import numpy as np
import pandas as pd

TIMEFRAME = "1h"
SYMBOLS = ["BTCUSDT", "ETHUSDT"]
DATASETS = ["hb_bid_ask@binance_spot", "hb_bid_ask_ratio@binance_perp_stable", "metrics_5m"]

HOUR_MS = 3_600_000
BLOCK_MS = 28_800_000
BASE_RAW_START_MS = 1_701_475_200_000
BASE_MEAN_START_MS = 1_702_771_200_000
BASE_ACTIVE_START_MS = 1_710_892_800_000
W90 = 270
MIN_VALID_90 = 135
VOL_TARGET = 0.07
VOL_FLOOR = 0.14
GROSS_CAP = 0.50
BETA_MIN = 0.50
BETA_MAX = 2.00
FLOOR_D = 0.20
OUTAGE_FLATTEN_BLOCKS = 5

BOTH_MKTS = ("binance_spot", "binance_perp_stable")

PROFILES = {
    "p01": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p02": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=15, delay=0, sign=1, shift_h=0, leg="pair"),
    "p03": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=6, delay=0, sign=1, shift_h=0, leg="pair"),
    "p04": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=1, sign=1, shift_h=0, leg="pair"),
    "p05": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=15, delay=1, sign=1, shift_h=0, leg="pair"),
    "p06": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=6, delay=1, sign=1, shift_h=0, leg="pair"),
    "p07": dict(mode="price_only", venues=("klines_1m",), min_venues=1, near=None, outer=None, H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p08": dict(mode="price_only", venues=("klines_1m",), min_venues=1, near=None, outer=None, H=15, delay=0, sign=1, shift_h=0, leg="pair"),
    "p09": dict(mode="price_only", venues=("klines_1m",), min_venues=1, near=None, outer=None, H=6, delay=0, sign=1, shift_h=0, leg="pair"),
    "p10": dict(mode="price_only", venues=("klines_1m",), min_venues=1, near=None, outer=None, H=9, delay=0, sign=-1, shift_h=0, leg="pair"),
    "p11": dict(mode="m5m_taker", venues=("metrics_5m",), min_venues=1, near=None, outer=None, H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p12": dict(mode="m5m_global", venues=("metrics_5m",), min_venues=1, near=None, outer=None, H=9, delay=0, sign=-1, shift_h=0, leg="pair"),
    "p13": dict(mode="hb_single_band", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer=None, H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p14": dict(mode="hb_single_band", venues=BOTH_MKTS, min_venues=1, near=None, outer="depth_5", H=9, delay=0, sign=-1, shift_h=0, leg="pair"),
    "p15": dict(mode="hb_single_band", venues=BOTH_MKTS, min_venues=1, near=None, outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p16": dict(mode="hb_ring_contrarian", venues=("binance_spot",), min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=-1, shift_h=0, leg="pair"),
    "p17": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_quote", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p18": dict(mode="hb_single_band", venues=BOTH_MKTS, min_venues=1, near="depth_quote", outer=None, H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p19": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_10", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p20": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_2", outer="depth_10", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p21": dict(mode="hb_slope", venues=("binance_spot",), min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p22": dict(mode="hb_slope", venues=("binance_perp_stable",), min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p23": dict(mode="hb_spot_minus_perp", venues=BOTH_MKTS, min_venues=2, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p24": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=2, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p25": dict(mode="hb_slope_ret_orth", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p26": dict(mode="hb_slope_sep_std", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="pair"),
    "p27": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=-1, shift_h=0, leg="pair"),
    "p28": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=4, leg="pair"),
    "p29": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="eth_only"),
    "p30": dict(mode="hb_slope", venues=BOTH_MKTS, min_venues=1, near="depth_1", outer="depth_5", H=9, delay=0, sign=1, shift_h=0, leg="btc_only"),
}


def block_cid(ts_arr, shift_ms):
    return (ts_arr - shift_ms - 1) // BLOCK_MS + 1


def exp_smooth_1d(arr, H, start_idx):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    K = 3 * H
    w = np.power(0.5, np.arange(K + 1, dtype=np.float64) / float(H))
    w_tot = float(np.sum(w))
    for i in range(max(0, start_idx), n):
        if not np.isfinite(arr[i]):
            continue
        lo = max(0, i - K)
        seg = arr[lo : i + 1][::-1]
        ww = w[: len(seg)]
        fin = np.isfinite(seg)
        w_val = float(np.sum(ww[fin]))
        if w_val >= 0.50 * w_tot:
            out[i] = float(np.sum(seg[fin] * ww[fin]) / w_val)
    return out


def robust_mad(vals):
    med = float(np.median(vals))
    mad = float(1.4826 * np.median(np.abs(vals - med)))
    return med, mad


def compute_1h_beta(r_eth_dense, r_btc_dense, h_idx):
    lo_b = max(0, h_idx - 1439)
    re_b = r_eth_dense[lo_b : h_idx + 1]
    rb_b = r_btc_dense[lo_b : h_idx + 1]
    ok_b = np.isfinite(re_b) & np.isfinite(rb_b)
    if int(np.sum(ok_b)) < 720:
        return np.nan
    xe = re_b[ok_b] - float(np.mean(re_b[ok_b]))
    xb = rb_b[ok_b] - float(np.mean(rb_b[ok_b]))
    var_b = float(np.mean(xb * xb))
    cov_eb = float(np.mean(xe * xb))
    if not (var_b > 1e-12 and cov_eb > 0.0):
        return np.nan
    return float(np.clip(cov_eb / var_b, BETA_MIN, BETA_MAX))


def compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, u_eth, u_btc):
    ann = math.sqrt(8760.0)
    lo5 = max(0, h_idx - 119)
    lo20 = max(0, h_idx - 479)
    re5, rb5 = r_eth_dense[lo5 : h_idx + 1], r_btc_dense[lo5 : h_idx + 1]
    ok5 = np.isfinite(re5) & np.isfinite(rb5)
    if int(np.sum(ok5)) < 60:
        return np.nan
    s5 = float(np.std(u_eth * re5[ok5] + u_btc * rb5[ok5], ddof=1)) * ann
    re20, rb20 = r_eth_dense[lo20 : h_idx + 1], r_btc_dense[lo20 : h_idx + 1]
    ok20 = np.isfinite(re20) & np.isfinite(rb20)
    if int(np.sum(ok20)) < 240:
        return np.nan
    s20 = float(np.std(u_eth * re20[ok20] + u_btc * rb20[ok20], ddof=1)) * ann
    if not (np.isfinite(s5) and np.isfinite(s20)):
        return np.nan
    return max(s5, s20)


def build_spot_8h(hb, cfg, bar_close, max_close_ms, shift_ms, cid0, n_blocks, raw_start_b, blk_has_close_bar):
    per_sym = {"BTCUSDT": np.full(n_blocks, np.nan, dtype=np.float64), "ETHUSDT": np.full(n_blocks, np.nan, dtype=np.float64)}
    if hb is None or len(hb) == 0:
        return per_sym
    need_vars = [v for v in (cfg["near"], cfg["outer"]) if v is not None]
    n_bars = len(bar_close)
    m_var = hb["variant"].isin(need_vars)
    sub = hb.loc[m_var, ["symbol", "exchange", "variant", "ts", "available_ts", "bid", "ask"]]
    if len(sub) == 0:
        return per_sym
    m_ex = (sub["exchange"] == "binance_spot") & sub["symbol"].isin(["BTCUSDT", "ETHUSDT"]) & (sub["available_ts"] <= max_close_ms)
    sub = sub.loc[m_ex]
    if len(sub) == 0:
        return per_sym
    avail = sub["available_ts"].to_numpy(dtype=np.int64)
    pos = np.searchsorted(bar_close, avail, side="left")
    in_rng = pos < n_bars
    c_row = block_cid(avail, shift_ms)
    c_bar = np.where(in_rng, block_cid(bar_close[np.minimum(pos, n_bars - 1)], shift_ms), -1)
    same_blk = in_rng & (c_bar == c_row)
    sub = sub.loc[same_blk]
    if len(sub) == 0:
        return per_sym
    sub_cid = c_row[same_blk] - cid0

    b_nn = sub["bid"].notna().to_numpy()
    a_nn = sub["ask"].notna().to_numpy()
    b_num = pd.to_numeric(sub["bid"], errors="coerce").to_numpy(dtype=np.float64)
    a_num = pd.to_numeric(sub["ask"], errors="coerce").to_numpy(dtype=np.float64)
    is_corrupt = (b_nn & (~np.isfinite(b_num) | (b_num < 0.0))) | (a_nn & (~np.isfinite(a_num) | (a_num < 0.0)))
    both_nn = b_nn & a_nn
    any_nn = b_nn | a_nn

    sym_arr = sub["symbol"].to_numpy()
    var_arr = sub["variant"].to_numpy()
    ts_arr = sub["ts"].to_numpy(dtype=np.int64)
    av_arr = sub["available_ts"].to_numpy(dtype=np.int64)
    mode = cfg["mode"]

    for sym in ("BTCUSDT", "ETHUSDT"):
        arr_sym = per_sym[sym]
        m_s = sym_arr == sym
        if not np.any(m_s):
            continue
        bad_cnt = np.bincount(sub_cid[m_s & is_corrupt], minlength=n_blocks)

        def extract_band(vname):
            m = m_s & (var_arr == vname) & (~is_corrupt) & any_nn
            if not np.any(m):
                return np.empty(0, np.int64), np.empty(0, np.int64), np.empty(0, np.float64), np.empty(0, np.float64)
            av_v, ts_v, c_v = av_arr[m], ts_arr[m], sub_cid[m]
            bn_ok = both_nn[m]
            b_v = np.where(bn_ok, b_num[m], np.nan)
            a_v = np.where(bn_ok, a_num[m], np.nan)
            order = np.lexsort((ts_v, av_v))
            av_v, c_v, b_v, a_v = av_v[order], c_v[order], b_v[order], a_v[order]
            keep = np.empty(len(av_v), dtype=bool)
            keep[:-1] = av_v[:-1] != av_v[1:]
            keep[-1] = True
            return av_v[keep], c_v[keep], b_v[keep], a_v[keep]

        if mode == "hb_single_band":
            bname = cfg["near"] if cfg["near"] is not None else cfg["outer"]
            av1, c1, b1, a1 = extract_band(bname)
            if len(av1) > 0:
                splits = np.flatnonzero(np.diff(c1)) + 1
                for st, en in zip(np.concatenate(([0], splits)), np.concatenate((splits, [len(c1)]))):
                    bi = int(c1[st])
                    if bi < raw_start_b or not blk_has_close_bar[bi] or bad_cnt[bi] > 0:
                        continue
                    bs, as_ = b1[st:en], a1[st:en]
                    n_tot = len(bs)
                    v_pos = np.isfinite(bs) & np.isfinite(as_) & (bs > 0.0) & (as_ > 0.0)
                    r_raw = np.where(v_pos, (bs - as_) / np.where(v_pos, bs + as_, 1.0), np.nan)
                    v_row = v_pos & (np.abs(r_raw) < 1.0 - 1e-9)
                    n_val = int(np.sum(v_row))
                    if n_val >= 120 and (n_tot - n_val) <= 0.10 * n_tot:
                        vals_min = r_raw[v_row]
                        if float(np.ptp(vals_min)) > 1e-9:
                            arr_sym[bi] = float(np.mean(vals_min))
        else:
            av_n, c_n, b_n, a_n = extract_band(cfg["near"])
            av_o, c_o, b_o, a_o = extract_band(cfg["outer"])
            if len(av_n) > 0 and len(av_o) > 0:
                idx_o = np.searchsorted(av_o, av_n)
                ok_m = (idx_o < len(av_o)) & (av_o[np.minimum(idx_o, len(av_o) - 1)] == av_n)
                cm, bn, an = c_n[ok_m], b_n[ok_m], a_n[ok_m]
                io = idx_o[ok_m]
                bo, ao = b_o[io], a_o[io]
                if len(cm) > 0:
                    splits = np.flatnonzero(np.diff(cm)) + 1
                    for st, en in zip(np.concatenate(([0], splits)), np.concatenate((splits, [len(cm)]))):
                        bi = int(cm[st])
                        if bi < raw_start_b or not blk_has_close_bar[bi] or bad_cnt[bi] > 0:
                            continue
                        bns, ans, bos, aos = bn[st:en], an[st:en], bo[st:en], ao[st:en]
                        n_tot = len(bns)
                        nest_ok = (
                            np.isfinite(bns) & np.isfinite(ans) & np.isfinite(bos) & np.isfinite(aos)
                            & (bns > 0.0) & (ans > 0.0) & (bos > 0.0) & (aos > 0.0)
                            & (bns <= 1.02 * bos) & (ans <= 1.02 * aos)
                        )
                        if mode == "hb_ring_contrarian":
                            rb = np.where(nest_ok, np.maximum(0.0, bos - bns), np.nan)
                            ra = np.where(nest_ok, np.maximum(0.0, aos - ans), np.nan)
                            v_pos = nest_ok & (rb > 0.0) & (ra > 0.0)
                            r_ring = np.where(v_pos, (rb - ra) / np.where(v_pos, rb + ra, 1.0), np.nan)
                            v_row = v_pos & (np.abs(r_ring) < 1.0 - 1e-9)
                            n_val = int(np.sum(v_row))
                            if n_val >= 120 and (n_tot - n_val) <= 0.10 * n_tot:
                                vals_min = r_ring[v_row]
                                if float(np.ptp(vals_min)) > 1e-9:
                                    arr_sym[bi] = float(np.mean(vals_min))
                        else:
                            rn_raw = np.where(nest_ok, (bns - ans) / np.where(nest_ok, bns + ans, 1.0), np.nan)
                            ro_raw = np.where(nest_ok, (bos - aos) / np.where(nest_ok, bos + aos, 1.0), np.nan)
                            v_row = nest_ok & (np.abs(rn_raw) < 1.0 - 1e-9) & (np.abs(ro_raw) < 1.0 - 1e-9)
                            n_val = int(np.sum(v_row))
                            if n_val >= 120 and (n_tot - n_val) <= 0.10 * n_tot:
                                rn_v, ro_v = rn_raw[v_row], ro_raw[v_row]
                                vals_min = (rn_v - ro_v) / (1.0 - rn_v * ro_v)
                                if float(np.ptp(vals_min)) > 1e-9:
                                    arr_sym[bi] = float(np.mean(vals_min))
    return per_sym


def build_perp_8h(hb, cfg, bar_close, max_close_ms, shift_ms, cid0, n_blocks, raw_start_b, blk_has_close_bar):
    per_sym = {"BTCUSDT": np.full(n_blocks, np.nan, dtype=np.float64), "ETHUSDT": np.full(n_blocks, np.nan, dtype=np.float64)}
    if hb is None or len(hb) == 0:
        return per_sym
    need_vars = [v for v in (cfg["near"], cfg["outer"]) if v is not None]
    n_bars = len(bar_close)
    m_var = hb["variant"].isin(need_vars)
    sub = hb.loc[m_var, ["symbol", "exchange", "variant", "ts", "available_ts", "bid_ask_ratio"]]
    if len(sub) == 0:
        return per_sym
    m_ex = (sub["exchange"] == "binance_perp_stable") & sub["symbol"].isin(["BTCUSDT", "ETHUSDT"]) & (sub["available_ts"] <= max_close_ms)
    sub = sub.loc[m_ex]
    if len(sub) == 0:
        return per_sym
    avail = sub["available_ts"].to_numpy(dtype=np.int64)
    pos = np.searchsorted(bar_close, avail, side="left")
    in_rng = pos < n_bars
    c_row = block_cid(avail, shift_ms)
    c_bar = np.where(in_rng, block_cid(bar_close[np.minimum(pos, n_bars - 1)], shift_ms), -1)
    same_blk = in_rng & (c_bar == c_row)
    sub = sub.loc[same_blk]
    if len(sub) == 0:
        return per_sym
    sub_cid = c_row[same_blk] - cid0

    r_nn = sub["bid_ask_ratio"].notna().to_numpy()
    r_num = pd.to_numeric(sub["bid_ask_ratio"], errors="coerce").to_numpy(dtype=np.float64)
    is_corrupt = r_nn & (~np.isfinite(r_num) | (np.abs(r_num) > 1.0001))

    sym_arr = sub["symbol"].to_numpy()
    var_arr = sub["variant"].to_numpy()
    ts_arr = sub["ts"].to_numpy(dtype=np.int64)
    av_arr = sub["available_ts"].to_numpy(dtype=np.int64)
    mode = cfg["mode"]

    for sym in ("BTCUSDT", "ETHUSDT"):
        arr_sym = per_sym[sym]
        m_s = sym_arr == sym
        if not np.any(m_s):
            continue
        bad_cnt = np.bincount(sub_cid[m_s & is_corrupt], minlength=n_blocks)

        def extract_band(vname):
            m = m_s & (var_arr == vname) & (~is_corrupt) & r_nn
            if not np.any(m):
                return np.empty(0, np.int64), np.empty(0, np.int64), np.empty(0, np.float64)
            av_v, ts_v, c_v = av_arr[m], ts_arr[m], sub_cid[m]
            r_v = np.clip(r_num[m], -1.0, 1.0)
            order = np.lexsort((ts_v, av_v))
            av_v, c_v, r_v = av_v[order], c_v[order], r_v[order]
            keep = np.empty(len(av_v), dtype=bool)
            keep[:-1] = av_v[:-1] != av_v[1:]
            keep[-1] = True
            return av_v[keep], c_v[keep], r_v[keep]

        if mode == "hb_single_band":
            bname = cfg["near"] if cfg["near"] is not None else cfg["outer"]
            av1, c1, r1 = extract_band(bname)
            if len(av1) > 0:
                splits = np.flatnonzero(np.diff(c1)) + 1
                for st, en in zip(np.concatenate(([0], splits)), np.concatenate((splits, [len(c1)]))):
                    bi = int(c1[st])
                    if bi < raw_start_b or not blk_has_close_bar[bi] or bad_cnt[bi] > 0:
                        continue
                    rs = r1[st:en]
                    n_tot = len(rs)
                    v_row = np.isfinite(rs) & (np.abs(rs) < 1.0 - 1e-9)
                    n_val = int(np.sum(v_row))
                    if n_val >= 120 and (n_tot - n_val) <= 0.10 * n_tot:
                        vals_min = rs[v_row]
                        if float(np.ptp(vals_min)) > 1e-9:
                            arr_sym[bi] = float(np.mean(vals_min))
        else:
            av_n, c_n, r_n = extract_band(cfg["near"])
            av_o, c_o, r_o = extract_band(cfg["outer"])
            if len(av_n) > 0 and len(av_o) > 0:
                idx_o = np.searchsorted(av_o, av_n)
                ok_m = (idx_o < len(av_o)) & (av_o[np.minimum(idx_o, len(av_o) - 1)] == av_n)
                cm, rn = c_n[ok_m], r_n[ok_m]
                ro = r_o[idx_o[ok_m]]
                if len(cm) > 0:
                    splits = np.flatnonzero(np.diff(cm)) + 1
                    for st, en in zip(np.concatenate(([0], splits)), np.concatenate((splits, [len(cm)]))):
                        bi = int(cm[st])
                        if bi < raw_start_b or not blk_has_close_bar[bi] or bad_cnt[bi] > 0:
                            continue
                        rns, ros = rn[st:en], ro[st:en]
                        n_tot = len(rns)
                        v_row = np.isfinite(rns) & np.isfinite(ros) & (np.abs(rns) < 1.0 - 1e-9) & (np.abs(ros) < 1.0 - 1e-9)
                        n_val = int(np.sum(v_row))
                        if n_val >= 120 and (n_tot - n_val) <= 0.10 * n_tot:
                            rn_v, ro_v = rns[v_row], ros[v_row]
                            vals_min = (rn_v - ro_v) / (1.0 - rn_v * ro_v)
                            if float(np.ptp(vals_min)) > 1e-9:
                                arr_sym[bi] = float(np.mean(vals_min))
    return per_sym


def target_weights(ctx, params):
    profile = params["profile"] if params and "profile" in params else "p01"
    cfg = PROFILES[profile]
    shift_ms = int(cfg["shift_h"]) * HOUR_MS
    raw_start_ms = BASE_RAW_START_MS + shift_ms
    mean_start_ms = BASE_MEAN_START_MS + shift_ms
    active_start_ms = BASE_ACTIVE_START_MS + shift_ms

    idx_ts = ctx.index.to_numpy(dtype=np.int64)
    n_bars = len(idx_ts)
    out = pd.DataFrame(0.0, index=ctx.index, columns=["BTCUSDT", "ETHUSDT"], dtype=np.float64)
    if n_bars == 0 or "BTCUSDT" not in ctx.close.columns or "ETHUSDT" not in ctx.close.columns:
        return out

    bar_close = idx_ts + HOUR_MS
    max_close_ms = int(bar_close[-1])

    c_btc_pres = pd.to_numeric(ctx.close["BTCUSDT"], errors="coerce").to_numpy(dtype=np.float64)
    c_eth_pres = pd.to_numeric(ctx.close["ETHUSDT"], errors="coerce").to_numpy(dtype=np.float64)
    hr0_close = int(bar_close[0])
    n_hrs = int((max_close_ms - hr0_close) // HOUR_MS) + 1
    c_btc_dense = np.full(n_hrs, np.nan, dtype=np.float64)
    c_eth_dense = np.full(n_hrs, np.nan, dtype=np.float64)
    pres_h_idx = (bar_close - hr0_close) // HOUR_MS
    valid_btc = np.isfinite(c_btc_pres) & (c_btc_pres > 0.0)
    valid_eth = np.isfinite(c_eth_pres) & (c_eth_pres > 0.0)
    c_btc_dense[pres_h_idx[valid_btc]] = c_btc_pres[valid_btc]
    c_eth_dense[pres_h_idx[valid_eth]] = c_eth_pres[valid_eth]

    r_btc_dense = np.full(n_hrs, np.nan, dtype=np.float64)
    r_eth_dense = np.full(n_hrs, np.nan, dtype=np.float64)
    ok_rb = np.isfinite(c_btc_dense[1:]) & np.isfinite(c_btc_dense[:-1])
    ok_re = np.isfinite(c_eth_dense[1:]) & np.isfinite(c_eth_dense[:-1])
    r_btc_dense[1:][ok_rb] = np.log(c_btc_dense[1:][ok_rb] / c_btc_dense[:-1][ok_rb])
    r_eth_dense[1:][ok_re] = np.log(c_eth_dense[1:][ok_re] / c_eth_dense[:-1][ok_re])

    cid0 = int(block_cid(bar_close[0], shift_ms))
    cid1 = int(block_cid(max_close_ms, shift_ms))
    n_blocks = cid1 - cid0 + 1
    blk_close_ts = np.arange(cid0, cid1 + 1, dtype=np.int64) * BLOCK_MS + shift_ms
    blk_has_close_bar = np.zeros(n_blocks, dtype=bool)
    is_dec_bar = ((bar_close - shift_ms) % BLOCK_MS == 0)
    dec_cids = block_cid(bar_close[is_dec_bar], shift_ms) - cid0
    blk_has_close_bar[dec_cids] = True

    raw_start_b = int(np.searchsorted(blk_close_ts, raw_start_ms, side="left"))
    mean_start_b = int(np.searchsorted(blk_close_ts, mean_start_ms, side="left"))

    mode = cfg["mode"]
    venues = list(cfg["venues"])
    S_raw = {}
    A_sep = {}

    r_spread_8h = None
    if mode in ("price_only", "hb_slope_ret_orth"):
        r_spread_8h = np.full(n_blocks, np.nan, dtype=np.float64)
        for bi in range(raw_start_b, n_blocks):
            if not blk_has_close_bar[bi]:
                continue
            eh = int((blk_close_ts[bi] - hr0_close) // HOUR_MS)
            sh = eh - 8
            if 0 <= sh and eh < n_hrs:
                hb_prev = compute_1h_beta(r_eth_dense, r_btc_dense, sh)
                cb1, cb0 = c_btc_dense[eh], c_btc_dense[sh]
                ce1, ce0 = c_eth_dense[eh], c_eth_dense[sh]
                if np.isfinite(hb_prev) and np.isfinite(cb1) and np.isfinite(cb0) and np.isfinite(ce1) and np.isfinite(ce0):
                    rb8, re8 = math.log(cb1 / cb0), math.log(ce1 / ce0)
                    if abs(rb8) <= 1.0 and abs(re8) <= 1.0:
                        r_spread_8h[bi] = (re8 - hb_prev * rb8) / (1.0 + hb_prev)

    if mode == "price_only":
        S_raw["klines_1m"] = r_spread_8h.copy()
        floor_s = 0.0005
    elif mode in ("m5m_taker", "m5m_global"):
        m_name = "taker_buy_sell_ratio" if mode == "m5m_taker" else "global_account_ls_ratio"
        df_m = ctx.metric(m_name)
        s_m5 = np.full(n_blocks, np.nan, dtype=np.float64)
        if df_m is not None and len(df_m) > 0 and "BTCUSDT" in df_m.columns and "ETHUSDT" in df_m.columns:
            if not df_m.index.equals(ctx.index):
                df_m = df_m.reindex(ctx.index)
            arr_btc = np.full(n_blocks, np.nan, dtype=np.float64)
            arr_eth = np.full(n_blocks, np.nan, dtype=np.float64)
            bar_cids = block_cid(bar_close, shift_ms) - cid0
            for sym, target_arr in (("BTCUSDT", arr_btc), ("ETHUSDT", arr_eth)):
                raw_ser = df_m[sym]
                not_null = raw_ser.notna().to_numpy()
                vals = pd.to_numeric(raw_ser, errors="coerce").to_numpy(dtype=np.float64)
                is_bad = not_null & (~np.isfinite(vals) | (vals <= 0.0) | (vals > 1000.0))
                bad_cnt = np.bincount(bar_cids[is_bad], minlength=n_blocks)
                ok_v = np.isfinite(vals) & (vals > 0.0) & (vals <= 1000.0)
                ok_cids = bar_cids[ok_v]
                ok_x = np.log(vals[ok_v])
                if len(ok_cids) > 0:
                    splits = np.flatnonzero(np.diff(ok_cids)) + 1
                    for st, en in zip(np.concatenate(([0], splits)), np.concatenate((splits, [len(ok_cids)]))):
                        bi = int(ok_cids[st])
                        if bi < raw_start_b or not blk_has_close_bar[bi] or bad_cnt[bi] > 0:
                            continue
                        sl = ok_x[st:en]
                        if len(sl) >= 4 and len(np.unique(np.round(sl, 10))) >= 3 and float(np.ptp(sl)) > 1e-12:
                            target_arr[bi] = float(np.mean(sl))
            both_ok = np.isfinite(arr_eth) & np.isfinite(arr_btc)
            s_m5[both_ok] = arr_eth[both_ok] - arr_btc[both_ok]
        S_raw["metrics_5m"] = s_m5
        floor_s = 0.005
    else:
        floor_s = 0.015
        if "binance_spot" in venues:
            per_sp = build_spot_8h(ctx.hyblock("hb_bid_ask"), cfg, bar_close, max_close_ms, shift_ms, cid0, n_blocks, raw_start_b, blk_has_close_bar)
            if mode == "hb_slope_sep_std":
                A_sep["binance_spot"] = (per_sp["ETHUSDT"], per_sp["BTCUSDT"])
            s_sp = np.full(n_blocks, np.nan, dtype=np.float64)
            both_ok = np.isfinite(per_sp["ETHUSDT"]) & np.isfinite(per_sp["BTCUSDT"])
            s_sp[both_ok] = per_sp["ETHUSDT"][both_ok] - per_sp["BTCUSDT"][both_ok]
            S_raw["binance_spot"] = s_sp
        if "binance_perp_stable" in venues:
            per_pp = build_perp_8h(ctx.hyblock("hb_bid_ask_ratio"), cfg, bar_close, max_close_ms, shift_ms, cid0, n_blocks, raw_start_b, blk_has_close_bar)
            if mode == "hb_slope_sep_std":
                A_sep["binance_perp_stable"] = (per_pp["ETHUSDT"], per_pp["BTCUSDT"])
            s_pp = np.full(n_blocks, np.nan, dtype=np.float64)
            both_ok = np.isfinite(per_pp["ETHUSDT"]) & np.isfinite(per_pp["BTCUSDT"])
            s_pp[both_ok] = per_pp["ETHUSDT"][both_ok] - per_pp["BTCUSDT"][both_ok]
            S_raw["binance_perp_stable"] = s_pp

    H = int(cfg["H"])
    M_v = {v: exp_smooth_1d(S_raw[v], H, mean_start_b) for v in venues}
    M_r = exp_smooth_1d(r_spread_8h, H, mean_start_b) if mode == "hb_slope_ret_orth" else None
    M_sep = {v: (exp_smooth_1d(A_sep[v][0], H, mean_start_b), exp_smooth_1d(A_sep[v][1], H, mean_start_b)) for v in venues} if mode == "hb_slope_sep_std" else {}

    sig_valid_blk = np.zeros(n_blocks, dtype=bool)
    flat_db_blk = np.zeros(n_blocks, dtype=bool)
    z_c_blk = np.full(n_blocks, np.nan, dtype=np.float64)
    tail_len = max(2 * H, 6)
    min_v = int(cfg["min_venues"])
    delay = int(cfg["delay"])
    sign_m = float(cfg["sign"])

    for bi in range(n_blocks):
        if blk_close_ts[bi] < active_start_ms or not blk_has_close_bar[bi]:
            continue
        eval_c = bi - delay
        if eval_c < W90 - 1:
            continue
        w_lo, w_hi = eval_c - W90 + 1, eval_c + 1
        with_data = []
        live_psi = {}
        for v in venues:
            if mode == "hb_slope_sep_std":
                me, mb = M_sep[v][0][w_lo:w_hi], M_sep[v][1][w_lo:w_hi]
                if not (np.isfinite(me[-1]) and np.isfinite(mb[-1])):
                    continue
                ok_e, ok_b = np.isfinite(me), np.isfinite(mb)
                if int(np.sum(ok_e)) < MIN_VALID_90 or int(np.sum(ok_b)) < MIN_VALID_90:
                    continue
                with_data.append(v)
                tr_e = A_sep[v][0][max(0, eval_c - tail_len + 1) : eval_c + 1]
                tr_b = A_sep[v][1][max(0, eval_c - tail_len + 1) : eval_c + 1]
                tr_ef, tr_bf = tr_e[np.isfinite(tr_e)], tr_b[np.isfinite(tr_b)]
                flat_e = (len(tr_ef) >= 2 and float(np.ptp(tr_ef)) <= 1e-9) or float(np.std(me[ok_e], ddof=1)) <= 1e-6
                flat_b = (len(tr_bf) >= 2 and float(np.ptp(tr_bf)) <= 1e-9) or float(np.std(mb[ok_b], ddof=1)) <= 1e-6
                if flat_e or flat_b:
                    continue
                med_e, mad_e = robust_mad(me[ok_e])
                med_b, mad_b = robust_mad(mb[ok_b])
                pe = np.tanh((me - med_e) / (2.0 * max(mad_e, 0.01)))
                pb = np.tanh((mb - med_b) / (2.0 * max(mad_b, 0.01)))
                live_psi[v] = np.where(ok_e & ok_b, 0.5 * (pe - pb), np.nan)
            else:
                mv = M_v[v][w_lo:w_hi]
                if not np.isfinite(mv[-1]):
                    continue
                ok_v = np.isfinite(mv)
                if int(np.sum(ok_v)) < MIN_VALID_90:
                    continue
                if mode == "hb_slope_ret_orth":
                    mr = M_r[w_lo:w_hi]
                    ok_j = ok_v & np.isfinite(mr)
                    if not (np.isfinite(mr[-1]) and int(np.sum(ok_j)) >= MIN_VALID_90):
                        continue
                with_data.append(v)
                tr = S_raw[v][max(0, eval_c - tail_len + 1) : eval_c + 1]
                tr_f = tr[np.isfinite(tr)]
                if (len(tr_f) >= 2 and float(np.ptp(tr_f)) <= 1e-9) or float(np.std(mv[ok_v], ddof=1)) <= 1e-6:
                    continue
                med_v, mad_v = robust_mad(mv[ok_v])
                psi = np.where(ok_v, np.tanh((mv - med_v) / (2.0 * max(mad_v, floor_s))), np.nan)
                if mode == "hb_slope_ret_orth":
                    med_r, mad_r = robust_mad(mr[ok_j])
                    rho_r = np.where(ok_j, np.tanh((mr - med_r) / (2.0 * max(mad_r, 0.0005))), np.nan)
                    mean_rho = float(np.mean(rho_r[ok_j]))
                    rc = rho_r[ok_j] - mean_rho
                    pc = psi[ok_j] - float(np.mean(psi[ok_j]))
                    vr = float(np.mean(rc * rc))
                    beta_rho = float(np.clip(float(np.mean(pc * rc)) / vr, -1.5, 1.5)) if vr > 1e-8 else 0.0
                    psi = np.where(ok_j, psi - beta_rho * (rho_r - mean_rho), np.nan)
                live_psi[v] = psi

        if len(with_data) < min_v:
            continue
        if len(live_psi) < min_v:
            sig_valid_blk[bi] = True
            flat_db_blk[bi] = True
            continue

        if mode == "hb_spot_minus_perp":
            if "binance_spot" not in live_psi or "binance_perp_stable" not in live_psi:
                continue
            ps, pp = live_psi["binance_spot"], live_psi["binance_perp_stable"]
            d_raw = np.where(np.isfinite(ps) & np.isfinite(pp), sign_m * 0.5 * (ps - pp), np.nan)
        else:
            live_list = [live_psi[v] for v in venues if v in live_psi]
            mat = np.vstack(live_list)
            all_fin = np.all(np.isfinite(mat), axis=0)
            d_raw = np.where(all_fin, sign_m * np.mean(np.where(all_fin, mat, 0.0), axis=0), np.nan)

        ok_d = np.isfinite(d_raw)
        if not ok_d[-1] or int(np.sum(ok_d)) < MIN_VALID_90:
            continue
        sig_valid_blk[bi] = True
        if float(np.std(d_raw[ok_d], ddof=1)) <= 1e-6:
            flat_db_blk[bi] = True
            continue
        med_d, mad_d = robust_mad(d_raw[ok_d])
        z_c_blk[bi] = float((d_raw[-1] - med_d) / max(mad_d, FLOOR_D))

    dir_state = 0
    locked_g = 0.0
    locked_beta = np.nan
    locked_u_eth = 0.0
    locked_u_btc = 0.0
    locked_sigma = np.nan
    last_valid_dec_ts = None
    w_btc_out = np.zeros(n_bars, dtype=np.float64)
    w_eth_out = np.zeros(n_bars, dtype=np.float64)

    for t in range(n_bars):
        b_close = int(bar_close[t])
        h_idx = int(pres_h_idx[t])
        if not (valid_btc[t] and valid_eth[t]):
            dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, 0.0, 0.0, np.nan, None
            continue

        fresh_action = False
        if is_dec_bar[t] and b_close >= active_start_ms:
            bi = int(block_cid(b_close, shift_ms) - cid0)
            if sig_valid_blk[bi]:
                last_valid_dec_ts = b_close
                if flat_db_blk[bi]:
                    dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                    fresh_action = True
                else:
                    zc = float(z_c_blk[bi])
                    want_long, want_short = zc >= 1.00, zc <= -1.00
                    if dir_state == 0 and (want_long or want_short):
                        hb_val = compute_1h_beta(r_eth_dense, r_btc_dense, h_idx)
                        if np.isfinite(hb_val):
                            ue, ub = 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val)
                            sig_new = compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, ue, ub)
                            if np.isfinite(sig_new):
                                eff = max(sig_new, VOL_FLOOR)
                                dir_state, locked_beta, locked_u_eth, locked_u_btc, locked_g, locked_sigma = (1 if want_long else -1), hb_val, ue, ub, min(GROSS_CAP, VOL_TARGET / eff), eff
                                fresh_action = True
                    elif dir_state == 1:
                        if want_short:
                            hb_val = compute_1h_beta(r_eth_dense, r_btc_dense, h_idx)
                            sig_new = compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val)) if np.isfinite(hb_val) else np.nan
                            if np.isfinite(hb_val) and np.isfinite(sig_new):
                                eff = max(sig_new, VOL_FLOOR)
                                dir_state, locked_beta, locked_u_eth, locked_u_btc, locked_g, locked_sigma = -1, hb_val, 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val), min(GROSS_CAP, VOL_TARGET / eff), eff
                            else:
                                dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                            fresh_action = True
                        elif zc <= 0.0:
                            dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                            fresh_action = True
                        else:
                            hb_val = compute_1h_beta(r_eth_dense, r_btc_dense, h_idx)
                            if np.isfinite(hb_val) and abs(hb_val - locked_beta) / locked_beta >= 0.25:
                                ue, ub = 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val)
                                sig_new = compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, ue, ub)
                                if np.isfinite(sig_new):
                                    eff_n = max(sig_new, VOL_FLOOR)
                                    locked_beta, locked_u_eth, locked_u_btc = hb_val, ue, ub
                                    locked_g = min(locked_g, min(GROSS_CAP, VOL_TARGET / eff_n))
                                    locked_sigma = max(locked_sigma, eff_n)
                                    fresh_action = True
                    elif dir_state == -1:
                        if want_long:
                            hb_val = compute_1h_beta(r_eth_dense, r_btc_dense, h_idx)
                            sig_new = compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val)) if np.isfinite(hb_val) else np.nan
                            if np.isfinite(hb_val) and np.isfinite(sig_new):
                                eff = max(sig_new, VOL_FLOOR)
                                dir_state, locked_beta, locked_u_eth, locked_u_btc, locked_g, locked_sigma = 1, hb_val, 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val), min(GROSS_CAP, VOL_TARGET / eff), eff
                            else:
                                dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                            fresh_action = True
                        elif zc >= 0.0:
                            dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
                            fresh_action = True
                        else:
                            hb_val = compute_1h_beta(r_eth_dense, r_btc_dense, h_idx)
                            if np.isfinite(hb_val) and abs(hb_val - locked_beta) / locked_beta >= 0.25:
                                ue, ub = 1.0 / (1.0 + hb_val), -hb_val / (1.0 + hb_val)
                                sig_new = compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, ue, ub)
                                if np.isfinite(sig_new):
                                    eff_n = max(sig_new, VOL_FLOOR)
                                    locked_beta, locked_u_eth, locked_u_btc = hb_val, ue, ub
                                    locked_g = min(locked_g, min(GROSS_CAP, VOL_TARGET / eff_n))
                                    locked_sigma = max(locked_sigma, eff_n)
                                    fresh_action = True

        if dir_state != 0 and (last_valid_dec_ts is None or (b_close - last_valid_dec_ts) // BLOCK_MS >= OUTAGE_FLATTEN_BLOCKS):
            dir_state, locked_g, locked_beta, locked_u_eth, locked_u_btc, locked_sigma = 0, 0.0, np.nan, 0.0, 0.0, np.nan
            fresh_action = True

        if dir_state != 0 and not fresh_action:
            sig_held = compute_spread_sigma_eff(r_eth_dense, r_btc_dense, h_idx, locked_u_eth, locked_u_btc)
            if np.isfinite(sig_held):
                eff_now = max(sig_held, VOL_FLOOR)
                if eff_now >= 1.50 * locked_sigma:
                    locked_g = min(locked_g, min(GROSS_CAP, VOL_TARGET / eff_now), locked_g * (locked_sigma / eff_now))
                    locked_sigma = eff_now

        if dir_state != 0:
            we, wb = dir_state * locked_g * locked_u_eth, dir_state * locked_g * locked_u_btc
            if cfg["leg"] == "eth_only":
                wb = 0.0
            elif cfg["leg"] == "btc_only":
                we = 0.0
            gross = abs(we) + abs(wb)
            if gross > 1.0:
                we /= gross
                wb /= gross
            w_eth_out[t], w_btc_out[t] = we, wb

    out["BTCUSDT"] = w_btc_out
    out["ETHUSDT"] = w_eth_out
    return out
