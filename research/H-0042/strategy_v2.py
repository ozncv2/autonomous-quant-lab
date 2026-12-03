import math
import numpy as np
import pandas as pd

TIMEFRAME = "1h"

DATASETS = [
    "hb_buy_volume@binance_spot",
    "hb_sell_volume@binance_spot",
    "hb_volume_delta@bybit_perp_coin",
    "hb_bid_ask@binance_spot",
    "metrics_5m",
]

SYMBOLS = ["BTCUSDT", "ETHUSDT"]

BAR_MS = 3_600_000
BLOCK_MS = 14_400_000
RAW_START_MS = 1_703_030_400_000
ACTIVE_START_MS = 1_709_251_200_000
ALL_BUCKETS = (
    "bucket_1",
    "bucket_2",
    "bucket_3",
    "bucket_4",
    "bucket_5",
    "bucket_6",
    "bucket_7",
)
LARGE_BUCKETS = ("bucket_4", "bucket_5", "bucket_6", "bucket_7")
ANN_FACTOR_1H = math.sqrt(8760.0)
W_60 = 360
MIN_W60 = 180
VOL_TGT = 0.06
VOL_FLR = 0.15
W_CAP = 0.175
TRIM_MULT = 1.50
FLOOR_STAGE2 = 0.05
OUTAGE_FLATTEN_BLOCKS = 10

PROFILES = {
    "p01": ("i_spot", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p02": ("i_spot", 84, 6, 0.75, 0, 0, True, "normal", "both"),
    "p03": ("i_spot", 42, 6, 0.75, 0, 0, True, "normal", "both"),
    "p04": ("pure_don", 60, 6, 0.00, 0, 0, True, "pure", "both"),
    "p05": ("pure_don", 84, 6, 0.00, 0, 0, True, "pure", "both"),
    "p06": ("pure_don", 42, 6, 0.00, 0, 0, True, "pure", "both"),
    "p07": ("m5m_taker", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p08": ("m5m_taker", 84, 6, 0.75, 0, 0, True, "normal", "both"),
    "p09": ("m5m_taker", 42, 6, 0.75, 0, 0, True, "normal", "both"),
    "p10": ("i_spot", 60, 6, 0.25, 0, 0, True, "normal", "both"),
    "p11": ("i_spot", 60, 6, 0.50, 0, 0, True, "normal", "both"),
    "p12": ("i_spot", 60, 6, 0.75, 0, 0, False, "normal", "both"),
    "p13": ("i_spot", 60, 6, 0.75, 0, 0, True, "reject_comp", "both"),
    "p14": ("i_spot", 60, 6, 0.75, 0, 0, True, "invert", "both"),
    "p15": ("i_spot", 60, 6, 0.75, 1, 0, True, "normal", "both"),
    "p16": ("i_spot_orth", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p17": ("ret24h", 60, 1, 0.75, 0, 0, True, "normal", "both"),
    "p18": ("ret24h", 60, 1, 0.75, 1, 0, True, "normal", "both"),
    "p19": ("i_large", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p20": ("f_spot", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p21": ("d_bybit", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p22": ("spot_bybit_2of2", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p23": ("p_fd", 60, 6, 0.75, 0, 0, True, "normal", "both"),
    "p24": ("lambda_spot", 60, 6, 0.75, 0, 0, False, "hi_only", "both"),
    "p25": ("lambda_spot", 60, 6, 0.75, 0, 0, False, "lo_only", "both"),
    "p26": ("i_spot", 60, 18, 0.75, 0, 0, True, "normal", "both"),
    "p27": ("i_spot", 60, 6, 0.75, 0, 1, True, "normal", "both"),
    "p28": ("flow_osc", 60, 6, 1.00, 0, 0, True, "normal", "both"),
    "p29": ("i_spot", 60, 6, 0.75, 0, 0, True, "normal", "long"),
    "p30": ("i_spot", 60, 6, 0.75, 0, 0, True, "normal", "short"),
}


def _align_same_block(avail_ts, present_1h_close_ms, present_1h_cid, min_cid, block_has_close_bar):
    n_1h = len(present_1h_close_ms)
    n_blk = len(block_has_close_bar)
    max_close = present_1h_close_ms[-1]
    in_bounds = (avail_ts > 0) & (avail_ts <= max_close)
    row_cid = (avail_ts - 1) // BLOCK_MS + 1
    pos = np.searchsorted(present_1h_close_ms, avail_ts, side="left")
    pos_safe = np.minimum(pos, n_1h - 1)
    bidx = row_cid - min_cid
    bidx_safe = np.clip(bidx, 0, n_blk - 1)
    matched = (
        in_bounds
        & (pos < n_1h)
        & (present_1h_cid[pos_safe] == row_cid)
        & (bidx >= 0)
        & (bidx < n_blk)
        & block_has_close_bar[bidx_safe]
    )
    return matched, bidx_safe


def _build_spot_volume_minutes(df_vol, sym, val_col, p1h_close, p1h_cid, min_cid, blk_has_close):
    n_blk = len(blk_has_close)
    corrupt_blk = np.zeros(n_blk, dtype=bool)
    empty = pd.DataFrame(
        {
            "bidx": np.empty(0, dtype=np.int64),
            "available_ts": np.empty(0, dtype=np.int64),
            "all_v": np.empty(0, dtype=np.float64),
            "large_v": np.empty(0, dtype=np.float64),
            "small_v": np.empty(0, dtype=np.float64),
        }
    )
    if df_vol is None or len(df_vol) == 0:
        return empty, corrupt_blk
    sub = df_vol[
        (df_vol["symbol"] == sym)
        & (df_vol["exchange"] == "binance_spot")
        & (df_vol["variant"].isin(ALL_BUCKETS))
    ]
    if len(sub) == 0:
        return empty, corrupt_blk
    avail = sub["available_ts"].to_numpy(dtype=np.int64)
    matched, bidx = _align_same_block(avail, p1h_close, p1h_cid, min_cid, blk_has_close)
    if not np.any(matched):
        return empty, corrupt_blk
    sub = sub.iloc[np.flatnonzero(matched)]
    bidx = bidx[matched]
    raw_s = sub[val_col]
    non_null = raw_s.notna().to_numpy()
    num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64)
    bad = non_null & ((~np.isfinite(num)) | (num < 0.0))
    if np.any(bad):
        corrupt_blk[np.unique(bidx[bad])] = True
    good = non_null & (~bad)
    if not np.any(good):
        return empty, corrupt_blk
    g = pd.DataFrame(
        {
            "bidx": bidx[good],
            "available_ts": sub["available_ts"].to_numpy(dtype=np.int64)[good],
            "ts": sub["ts"].to_numpy(dtype=np.int64)[good],
            "variant": sub["variant"].to_numpy()[good],
            "val": num[good],
        }
    )
    g = g.sort_values(["available_ts", "ts"], kind="mergesort")
    g = g.drop_duplicates(subset=["variant", "available_ts"], keep="last")
    is_large = g["variant"].isin(LARGE_BUCKETS).to_numpy()
    g["all_v"] = g["val"]
    g["large_v"] = np.where(is_large, g["val"], 0.0)
    g["small_v"] = np.where(~is_large, g["val"], 0.0)
    agg = g.groupby(["bidx", "available_ts"], as_index=False)[["all_v", "large_v", "small_v"]].sum()
    return agg, corrupt_blk


def _build_bybit_delta_minutes(df_vd, sym, p1h_close, p1h_cid, min_cid, blk_has_close):
    n_blk = len(blk_has_close)
    corrupt_blk = np.zeros(n_blk, dtype=bool)
    empty = pd.DataFrame(
        {
            "bidx": np.empty(0, dtype=np.int64),
            "available_ts": np.empty(0, dtype=np.int64),
            "d_m": np.empty(0, dtype=np.float64),
        }
    )
    if df_vd is None or len(df_vd) == 0:
        return empty, corrupt_blk
    sub = df_vd[
        (df_vd["symbol"] == sym)
        & (df_vd["exchange"] == "bybit_perp_coin")
        & (df_vd["variant"].isin(ALL_BUCKETS))
    ]
    if len(sub) == 0:
        return empty, corrupt_blk
    avail = sub["available_ts"].to_numpy(dtype=np.int64)
    matched, bidx = _align_same_block(avail, p1h_close, p1h_cid, min_cid, blk_has_close)
    if not np.any(matched):
        return empty, corrupt_blk
    sub = sub.iloc[np.flatnonzero(matched)]
    bidx = bidx[matched]
    raw_s = sub["volume_delta"]
    non_null = raw_s.notna().to_numpy()
    num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64)
    bad = non_null & (~np.isfinite(num))
    if np.any(bad):
        corrupt_blk[np.unique(bidx[bad])] = True
    good = non_null & (~bad)
    if not np.any(good):
        return empty, corrupt_blk
    g = pd.DataFrame(
        {
            "bidx": bidx[good],
            "available_ts": sub["available_ts"].to_numpy(dtype=np.int64)[good],
            "ts": sub["ts"].to_numpy(dtype=np.int64)[good],
            "variant": sub["variant"].to_numpy()[good],
            "val": num[good],
        }
    )
    g = g.sort_values(["available_ts", "ts"], kind="mergesort")
    g = g.drop_duplicates(subset=["variant", "available_ts"], keep="last")
    agg = g.groupby(["bidx", "available_ts"], as_index=False)[["val"]].sum().rename(columns={"val": "d_m"})
    return agg, corrupt_blk


def _build_spot_depth_minutes(df_ba, sym, p1h_close, p1h_cid, min_cid, blk_has_close):
    n_blk = len(blk_has_close)
    corrupt_blk = np.zeros(n_blk, dtype=bool)
    soft_bad_blk = np.zeros(n_blk, dtype=bool)
    empty = pd.DataFrame(
        {
            "bidx": np.empty(0, dtype=np.int64),
            "available_ts": np.empty(0, dtype=np.int64),
            "bid": np.empty(0, dtype=np.float64),
            "ask": np.empty(0, dtype=np.float64),
        }
    )
    if df_ba is None or len(df_ba) == 0:
        return empty, corrupt_blk, soft_bad_blk
    sub = df_ba[
        (df_ba["symbol"] == sym)
        & (df_ba["exchange"] == "binance_spot")
        & (df_ba["variant"] == "depth_1")
    ]
    if len(sub) == 0:
        return empty, corrupt_blk, soft_bad_blk
    avail = sub["available_ts"].to_numpy(dtype=np.int64)
    matched, bidx = _align_same_block(avail, p1h_close, p1h_cid, min_cid, blk_has_close)
    if not np.any(matched):
        return empty, corrupt_blk, soft_bad_blk
    sub = sub.iloc[np.flatnonzero(matched)]
    bidx = bidx[matched]
    b_raw = sub["bid"]
    a_raw = sub["ask"]
    b_nn = b_raw.notna().to_numpy()
    a_nn = a_raw.notna().to_numpy()
    b_num = pd.to_numeric(b_raw, errors="coerce").to_numpy(dtype=np.float64)
    a_num = pd.to_numeric(a_raw, errors="coerce").to_numpy(dtype=np.float64)
    bad = (b_nn & ((~np.isfinite(b_num)) | (b_num < 0.0))) | (a_nn & ((~np.isfinite(a_num)) | (a_num < 0.0)))
    if np.any(bad):
        corrupt_blk[np.unique(bidx[bad])] = True
    keep = (b_nn | a_nn) & (~bad)
    if not np.any(keep):
        return empty, corrupt_blk, soft_bad_blk
    g = pd.DataFrame(
        {
            "bidx": bidx[keep],
            "available_ts": sub["available_ts"].to_numpy(dtype=np.int64)[keep],
            "ts": sub["ts"].to_numpy(dtype=np.int64)[keep],
            "bid": b_num[keep],
            "ask": a_num[keep],
        }
    )
    g = g.sort_values(["available_ts", "ts"], kind="mergesort")
    g = g.drop_duplicates(subset=["available_ts"], keep="last")
    b_arr = g["bid"].to_numpy()
    a_arr = g["ask"].to_numpy()
    valid2 = np.isfinite(b_arr) & np.isfinite(a_arr) & (b_arr > 0.0) & (a_arr > 0.0)
    g_bidx = g["bidx"].to_numpy(dtype=np.int64)
    tot_cnt = np.bincount(g_bidx, minlength=n_blk)
    val_cnt = np.bincount(g_bidx[valid2], minlength=n_blk)
    soft_bad_blk = (tot_cnt > 0) & ((tot_cnt - val_cnt) > 0.10 * np.maximum(tot_cnt, 1))
    return g.loc[valid2, ["bidx", "available_ts", "bid", "ask"]].reset_index(drop=True), corrupt_blk, soft_bad_blk


def _compute_spot_series(spot_kind, sym, p1h_close, p1h_cid, min_cid, blk_has_close, ctx, cache):
    n_blk = len(blk_has_close)
    x_cal = np.full(n_blk, np.nan, dtype=np.float64)
    if "hb_buy" not in cache:
        cache["hb_buy"] = ctx.hyblock("hb_buy_volume")
        cache["hb_sell"] = ctx.hyblock("hb_sell_volume")
    b_min, b_cor = _build_spot_volume_minutes(
        cache["hb_buy"], sym, "buy_volume", p1h_close, p1h_cid, min_cid, blk_has_close
    )
    s_min, s_cor = _build_spot_volume_minutes(
        cache["hb_sell"], sym, "sell_volume", p1h_close, p1h_cid, min_cid, blk_has_close
    )
    vol_cor = b_cor | s_cor
    pos_b = np.bincount(b_min.loc[b_min["all_v"] > 0.0, "bidx"].to_numpy(dtype=np.int64), minlength=n_blk)
    pos_s = np.bincount(s_min.loc[s_min["all_v"] > 0.0, "bidx"].to_numpy(dtype=np.int64), minlength=n_blk)
    m_vol = b_min.merge(s_min, on=["bidx", "available_ts"], how="inner", suffixes=("_b", "_s"))
    m_vol = m_vol[(m_vol["all_v_b"] > 0.0) & (m_vol["all_v_s"] > 0.0)].reset_index(drop=True)
    g_com = np.bincount(m_vol["bidx"].to_numpy(dtype=np.int64), minlength=n_blk)
    vol_ok = (
        blk_has_close
        & (~vol_cor)
        & (pos_b >= 120)
        & (pos_s >= 120)
        & (g_com >= 120)
        & (np.abs(pos_b - pos_s) <= 0.15 * np.maximum(pos_b, pos_s))
    )
    if spot_kind in ("i_spot", "i_large", "f_spot"):
        for bi, grp in m_vol.groupby("bidx", sort=False):
            b_idx = int(bi)
            if (not vol_ok[b_idx]) or len(grp) < 120:
                continue
            if spot_kind == "i_spot":
                bv = grp["all_v_b"].to_numpy()
                sv = grp["all_v_s"].to_numpy()
                i_min = (bv - sv) / (bv + sv)
                if float(np.ptp(i_min)) <= 1e-9:
                    continue
                x_cal[b_idx] = float(np.sum(bv - sv) / np.sum(bv + sv))
            elif spot_kind == "i_large":
                bl = grp["large_v_b"].to_numpy()
                sl = grp["large_v_s"].to_numpy()
                act = (bl + sl) > 0.0
                if int(np.sum(act)) < 2:
                    continue
                i_l = (bl[act] - sl[act]) / (bl[act] + sl[act])
                if float(np.ptp(i_l)) <= 1e-9:
                    continue
                x_cal[b_idx] = float(np.sum(bl[act] - sl[act]) / np.sum(bl[act] + sl[act]))
            else:
                bl = grp["large_v_b"].to_numpy()
                sl = grp["large_v_s"].to_numpy()
                bs = grp["small_v_b"].to_numpy()
                ss = grp["small_v_s"].to_numpy()
                act_l = (bl + sl) > 0.0
                act_s = (bs + ss) > 0.0
                if int(np.sum(act_l)) < 2 or int(np.sum(act_s)) < 2:
                    continue
                i_l = (bl[act_l] - sl[act_l]) / (bl[act_l] + sl[act_l])
                i_s = (bs[act_s] - ss[act_s]) / (bs[act_s] + ss[act_s])
                if float(np.ptp(i_l)) <= 1e-9 or float(np.ptp(i_s)) <= 1e-9:
                    continue
                val_l = float(np.sum(bl[act_l] - sl[act_l]) / np.sum(bl[act_l] + sl[act_l]))
                val_s = float(np.sum(bs[act_s] - ss[act_s]) / np.sum(bs[act_s] + ss[act_s]))
                x_cal[b_idx] = val_l - val_s
        return x_cal
    if "hb_ba" not in cache:
        cache["hb_ba"] = ctx.hyblock("hb_bid_ask")
    ba_min, ba_cor, ba_soft = _build_spot_depth_minutes(
        cache["hb_ba"], sym, p1h_close, p1h_cid, min_cid, blk_has_close
    )
    ba_ok = blk_has_close & (~ba_cor) & (~ba_soft)
    mj = m_vol.merge(ba_min, on=["bidx", "available_ts"], how="inner")
    for bi, grp in mj.groupby("bidx", sort=False):
        b_idx = int(bi)
        if (not vol_ok[b_idx]) or (not ba_ok[b_idx]) or len(grp) < 120:
            continue
        bv = grp["all_v_b"].to_numpy()
        sv = grp["all_v_s"].to_numpy()
        tot_v = bv + sv
        tot_d = grp["bid"].to_numpy() + grp["ask"].to_numpy()
        ref_d = float(np.median(tot_d))
        ref_v = float(np.median(tot_v))
        if ref_d <= 1e-30 or float(np.ptp(tot_d)) <= 1e-12 * ref_d:
            continue
        if ref_v <= 1e-30 or float(np.ptp(tot_v)) <= 1e-12 * ref_v:
            continue
        if spot_kind == "lambda_spot":
            x_cal[b_idx] = math.log(float(np.sum(tot_v) / np.sum(tot_d)))
        else:
            i_min = (bv - sv) / tot_v
            if float(np.ptp(i_min)) <= 1e-9:
                continue
            x_cal[b_idx] = float(np.sum(bv - sv) / np.sum(tot_d))
    return x_cal


def _compute_bybit_series(sym, p1h_close, p1h_cid, min_cid, blk_has_close, ctx, cache):
    n_blk = len(blk_has_close)
    x_cal = np.full(n_blk, np.nan, dtype=np.float64)
    if "hb_vd" not in cache:
        cache["hb_vd"] = ctx.hyblock("hb_volume_delta")
    vd_min, vd_cor = _build_bybit_delta_minutes(
        cache["hb_vd"], sym, p1h_close, p1h_cid, min_cid, blk_has_close
    )
    for bi, grp in vd_min.groupby("bidx", sort=False):
        b_idx = int(bi)
        if (not blk_has_close[b_idx]) or vd_cor[b_idx]:
            continue
        dm = grp["d_m"].to_numpy()
        dm_nz = dm[np.abs(dm) > 0.0]
        if len(dm_nz) < 48:
            continue
        med_abs = float(np.median(np.abs(dm_nz)))
        if med_abs <= 1e-30 or float(np.ptp(dm_nz)) <= 1e-12 * med_abs:
            continue
        x_cal[b_idx] = float(np.mean(np.tanh(dm_nz / (2.0 * 1.4826 * med_abs))))
    return x_cal


def _compute_m5m_series(sym, p1h_bidx, blk_has_close, ctx, cache):
    n_blk = len(blk_has_close)
    x_cal = np.full(n_blk, np.nan, dtype=np.float64)
    if "m5m" not in cache:
        cache["m5m"] = ctx.metric("taker_buy_sell_ratio")
    df_m = cache["m5m"]
    if df_m is None or len(df_m) == 0 or sym not in df_m.columns:
        return x_cal
    raw_s = df_m[sym].reindex(ctx.index)
    nn = raw_s.notna().to_numpy()
    num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64)
    bad = nn & ((~np.isfinite(num)) | (num <= 0.0) | (num > 1000.0))
    m_cor = np.zeros(n_blk, dtype=bool)
    if np.any(bad):
        m_cor[np.unique(p1h_bidx[bad])] = True
    good = nn & (~bad)
    if not np.any(good):
        return x_cal
    good_bidx = p1h_bidx[good].astype(np.int64, copy=False)
    cnt_b = np.bincount(good_bidx, minlength=n_blk)
    sum_b = np.bincount(good_bidx, weights=np.log(num[good]), minlength=n_blk)
    ok = blk_has_close & (~m_cor) & (cnt_b >= 2)
    x_cal[ok] = sum_b[ok] / cnt_b[ok]
    return x_cal


def _stage2_from_phi(phi_ext, l_flow, zero_anch):
    min_l = int(math.ceil(0.50 * l_flow))
    if l_flow == 1:
        m_60 = phi_ext.copy()
    else:
        fin = np.isfinite(phi_ext)
        fin_i = fin.astype(np.int64)
        vals = np.where(fin, phi_ext, 0.0)
        cnt = np.zeros(W_60, dtype=np.int64)
        acc = np.zeros(W_60, dtype=np.float64)
        for k in range(l_flow):
            cnt += fin_i[k : k + W_60]
            acc += vals[k : k + W_60]
        ok = fin[l_flow - 1 :] & (cnt >= min_l)
        m_60 = np.full(W_60, np.nan, dtype=np.float64)
        m_60[ok] = acc[ok] / cnt[ok]
    m_cur = m_60[-1]
    m_valid = m_60[np.isfinite(m_60)]
    if (not np.isfinite(m_cur)) or len(m_valid) < MIN_W60:
        return False, False, np.nan
    if float(np.std(m_valid, ddof=1)) <= 1e-6:
        return True, True, np.nan
    if zero_anch:
        rms_m = math.sqrt(float(np.mean(m_valid * m_valid)))
        z_val = float(m_cur / max(rms_m, FLOOR_STAGE2))
    else:
        med_m = float(np.median(m_valid))
        mad_m = 1.4826 * float(np.median(np.abs(m_valid - med_m)))
        z_val = float((m_cur - med_m) / max(mad_m, FLOOR_STAGE2))
    return True, False, z_val


def _eval_single_pass_w60(x_cal, r4h_cal, gate_b, mode, l_flow, zero_anch):
    if gate_b < W_60 - 1 + (l_flow - 1):
        return False, False, np.nan
    if not np.isfinite(x_cal[gate_b]):
        return False, False, np.nan
    s60 = gate_b - W_60 + 1
    sext = s60 - (l_flow - 1)
    raw_60 = x_cal[s60 : gate_b + 1]
    raw_ext = x_cal[sext : gate_b + 1]
    if mode == "i_spot_orth":
        r_60 = r4h_cal[s60 : gate_b + 1]
        r_ext = r4h_cal[sext : gate_b + 1]
        if not np.isfinite(r4h_cal[gate_b]):
            return False, False, np.nan
        j_mask = np.isfinite(raw_60) & np.isfinite(r_60)
        if int(np.sum(j_mask)) < MIN_W60:
            return False, False, np.nan
        raw_60_f = raw_60[j_mask]
        r_60_f = r_60[j_mask]
    else:
        raw_60_f = raw_60[np.isfinite(raw_60)]
        if len(raw_60_f) < MIN_W60:
            return False, False, np.nan
    med_abs = float(np.median(np.abs(raw_60_f)))
    if med_abs <= 1e-30:
        return True, True, np.nan
    tol = 1e-12 * med_abs
    tail_len = max(l_flow, 6)
    tr_sl = x_cal[max(0, gate_b - tail_len + 1) : gate_b + 1]
    tr_f = tr_sl[np.isfinite(tr_sl)]
    tail_flat = (len(tr_f) >= 2) and (float(np.ptp(tr_f)) <= tol)
    if mode == "m5m_taker" and len(tr_f) >= 6:
        if len(np.unique(np.round(tr_f, 12))) < 3:
            tail_flat = True
    std_raw = float(np.std(raw_60_f, ddof=1))
    if zero_anch:
        if std_raw <= tol or tail_flat:
            return True, True, np.nan
        sc_zero = 1.4826 * med_abs
        phi_ext = np.tanh(raw_ext / (2.0 * sc_zero))
    else:
        med_raw = float(np.median(raw_60_f))
        mad_raw = float(np.median(np.abs(raw_60_f - med_raw)))
        if std_raw <= tol or mad_raw <= tol or tail_flat:
            return True, True, np.nan
        phi_ext = np.tanh((raw_ext - med_raw) / (2.0 * 1.4826 * mad_raw))
    if mode == "i_spot_orth":
        med_abs_r = float(np.median(np.abs(r_60_f)))
        if med_abs_r <= 1e-30:
            return True, True, np.nan
        phi_r_ext = np.tanh(r_ext / (2.0 * 1.4826 * med_abs_r))
        px_60 = phi_ext[l_flow - 1 :][j_mask]
        pr_60 = phi_r_ext[l_flow - 1 :][j_mask]
        var_r = float(np.var(pr_60, ddof=1))
        if var_r <= 1e-9:
            return True, True, np.nan
        cov_xr = float(np.cov(px_60, pr_60, ddof=1)[0, 1])
        beta_r = max(-1.5, min(1.5, cov_xr / var_r))
        phi_ext = phi_ext - beta_r * phi_r_ext
    return _stage2_from_phi(phi_ext, l_flow, zero_anch)


def _eval_2of2_w60(x1_cal, x2_cal, gate_b, l_flow):
    if gate_b < W_60 - 1 + (l_flow - 1):
        return False, False, np.nan
    if (not np.isfinite(x1_cal[gate_b])) or (not np.isfinite(x2_cal[gate_b])):
        return False, False, np.nan
    s60 = gate_b - W_60 + 1
    sext = s60 - (l_flow - 1)
    r1_60 = x1_cal[s60 : gate_b + 1]
    r2_60 = x2_cal[s60 : gate_b + 1]
    j_mask = np.isfinite(r1_60) & np.isfinite(r2_60)
    if int(np.sum(j_mask)) < MIN_W60:
        return False, False, np.nan
    phis = []
    tail_len = max(l_flow, 6)
    for x_arr, r_60 in ((x1_cal, r1_60), (x2_cal, r2_60)):
        rf = r_60[np.isfinite(r_60)]
        if len(rf) < MIN_W60:
            return False, False, np.nan
        med_abs = float(np.median(np.abs(rf)))
        if med_abs <= 1e-30:
            return True, True, np.nan
        tol = 1e-12 * med_abs
        tr_sl = x_arr[max(0, gate_b - tail_len + 1) : gate_b + 1]
        tr_f = tr_sl[np.isfinite(tr_sl)]
        if float(np.std(rf, ddof=1)) <= tol or (len(tr_f) >= 2 and float(np.ptp(tr_f)) <= tol):
            return True, True, np.nan
        phis.append(np.tanh(x_arr[sext : gate_b + 1] / (2.0 * 1.4826 * med_abs)))
    phi_pool = np.where(np.isfinite(phis[0]) & np.isfinite(phis[1]), 0.5 * (phis[0] + phis[1]), np.nan)
    return _stage2_from_phi(phi_pool, l_flow, True)


def target_weights(ctx, params):
    prof_name = params["profile"] if params and "profile" in params else "p01"
    mode, n_entry, l_flow, theta, pre_shift, delay_blocks, zero_anch, gate_rule, side_mode = PROFILES[prof_name]
    n_exit = n_entry // 2
    min_ent = int(math.ceil(0.75 * n_entry))
    min_ext = int(math.ceil(0.75 * n_exit))
    bar_ts_ms = np.asarray(ctx.index, dtype=np.int64)
    n_bars = len(bar_ts_ms)
    if n_bars == 0:
        return pd.DataFrame(0.0, index=ctx.index, columns=list(SYMBOLS), dtype=np.float64)
    bar_close_ms = bar_ts_ms + BAR_MS
    h_ids = bar_close_ms // BAR_MS
    min_hid = int(h_ids[0])
    max_hid = int(h_ids[-1])
    n_cal_1h = max_hid - min_hid + 1
    h_pos = (h_ids - min_hid).astype(np.int64)
    p1h_cid = (bar_close_ms - 1) // BLOCK_MS + 1
    min_cid = int(p1h_cid[0])
    max_cid = int(p1h_cid[-1])
    n_cal_4h = max_cid - min_cid + 1
    p1h_bidx = (p1h_cid - min_cid).astype(np.int64)
    cal_4h_close_ms = (min_cid + np.arange(n_cal_4h, dtype=np.int64)) * BLOCK_MS
    is_4h_close = (bar_close_ms % BLOCK_MS) == 0
    blk_has_close = np.zeros(n_cal_4h, dtype=bool)
    blk_has_close[p1h_bidx[is_4h_close]] = True

    out = pd.DataFrame(0.0, index=ctx.index, columns=list(SYMBOLS), dtype=np.float64)
    cache = {}
    for sym in SYMBOLS:
        close_arr = ctx.close[sym].to_numpy(dtype=np.float64)
        valid_px = np.isfinite(close_arr) & (close_arr > 0.0)
        px_1h = np.full(n_cal_1h, np.nan, dtype=np.float64)
        px_1h[h_pos[valid_px]] = close_arr[valid_px]
        close_4h = np.full(n_cal_4h, np.nan, dtype=np.float64)
        valid_4h = valid_px & is_4h_close
        close_4h[p1h_bidx[valid_4h]] = close_arr[valid_4h]

        r1h = np.full(n_cal_1h, np.nan, dtype=np.float64)
        if n_cal_1h > 1:
            p1_1h = px_1h[1:]
            p0_1h = px_1h[:-1]
            ok_1h = np.isfinite(p1_1h) & np.isfinite(p0_1h) & (p1_1h > 0.0) & (p0_1h > 0.0)
            if np.any(ok_1h):
                lr_1h = np.log(p1_1h[ok_1h] / p0_1h[ok_1h])
                lr_1h_ok = np.abs(lr_1h) <= 1.0
                idx_1h = np.flatnonzero(ok_1h) + 1
                r1h[idx_1h[lr_1h_ok]] = lr_1h[lr_1h_ok]

        sig_eff_1h = np.full(n_cal_1h, np.nan, dtype=np.float64)
        if n_cal_1h > 480:
            s_r1h = pd.Series(r1h)
            std_2d = s_r1h.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64)
            std_20d = s_r1h.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64)
            ok_h = np.zeros(n_cal_1h, dtype=bool)
            ok_h[480:] = np.isfinite(std_2d[480:]) & np.isfinite(std_20d[480:])
            sig_eff_1h[ok_h] = np.maximum(std_2d[ok_h] * ANN_FACTOR_1H, std_20d[ok_h] * ANN_FACTOR_1H)

        r4h_cal = np.full(n_cal_4h, np.nan, dtype=np.float64)
        if n_cal_4h > 1:
            p1_4h = close_4h[1:]
            p0_4h = close_4h[:-1]
            ok_4h = np.isfinite(p1_4h) & np.isfinite(p0_4h) & (p1_4h > 0.0) & (p0_4h > 0.0)
            if np.any(ok_4h):
                lr_4h = np.log(p1_4h[ok_4h] / p0_4h[ok_4h])
                lr_4h_ok = np.abs(lr_4h) <= 1.0
                idx_4h = np.flatnonzero(ok_4h) + 1
                r4h_cal[idx_4h[lr_4h_ok]] = lr_4h[lr_4h_ok]

        x_cal = np.full(n_cal_4h, np.nan, dtype=np.float64)
        x2_cal = None
        if mode in ("i_spot", "i_spot_orth", "flow_osc"):
            x_cal = _compute_spot_series("i_spot", sym, bar_close_ms, p1h_cid, min_cid, blk_has_close, ctx, cache)
        elif mode in ("i_large", "f_spot", "p_fd", "lambda_spot"):
            x_cal = _compute_spot_series(mode, sym, bar_close_ms, p1h_cid, min_cid, blk_has_close, ctx, cache)
        elif mode == "d_bybit":
            x_cal = _compute_bybit_series(sym, bar_close_ms, p1h_cid, min_cid, blk_has_close, ctx, cache)
        elif mode == "spot_bybit_2of2":
            x_cal = _compute_spot_series("i_spot", sym, bar_close_ms, p1h_cid, min_cid, blk_has_close, ctx, cache)
            x2_cal = _compute_bybit_series(sym, bar_close_ms, p1h_cid, min_cid, blk_has_close, ctx, cache)
            x2_cal[cal_4h_close_ms < RAW_START_MS] = np.nan
        elif mode == "m5m_taker":
            x_cal = _compute_m5m_series(sym, p1h_bidx, blk_has_close, ctx, cache)
        elif mode == "ret24h":
            if n_cal_4h > 6:
                p1_24 = close_4h[6:]
                p0_24 = close_4h[:-6]
                ok_24 = np.isfinite(p1_24) & np.isfinite(p0_24) & (p1_24 > 0.0) & (p0_24 > 0.0)
                if np.any(ok_24):
                    lr_24 = np.log(p1_24[ok_24] / p0_24[ok_24])
                    lr_24_ok = np.abs(lr_24) <= 1.0
                    idx_24 = np.flatnonzero(ok_24) + 6
                    x_cal[idx_24[lr_24_ok]] = lr_24[lr_24_ok]
        x_cal[cal_4h_close_ms < RAW_START_MS] = np.nan

        w_out = np.zeros(n_bars, dtype=np.float64)
        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        for bi in range(n_bars):
            px_now = float(close_arr[bi])
            ts_close = int(bar_close_ms[bi])
            hp = int(h_pos[bi])
            if (not np.isfinite(px_now)) or px_now <= 0.0:
                dir_state = 0
                locked_w = 0.0
                locked_sigma = np.nan
                last_valid_dec_ts = None
                w_out[bi] = 0.0
                continue
            action_taken = False
            gap_flushed = False
            if dir_state != 0:
                if (last_valid_dec_ts is None) or ((ts_close - last_valid_dec_ts) // BLOCK_MS >= OUTAGE_FLATTEN_BLOCKS):
                    dir_state = 0
                    locked_w = 0.0
                    locked_sigma = np.nan
                    action_taken = True
                    gap_flushed = True
            if ts_close >= ACTIVE_START_MS and is_4h_close[bi]:
                b = int(p1h_bidx[bi])
                eval_b = b - delay_blocks
                gate_b = eval_b - pre_shift
                px_eval = float(close_4h[eval_b]) if eval_b >= 0 else np.nan
                sigma_eff = float(sig_eff_1h[hp])
                entry_ch_ok = False
                exit_ch_ok = False
                hi_entry = np.nan
                lo_entry = np.nan
                hi_exit = np.nan
                lo_exit = np.nan
                break_up = False
                break_dn = False
                price_flat = False
                if eval_b >= n_entry:
                    pe = close_4h[eval_b - n_entry : eval_b]
                    pe_f = pe[np.isfinite(pe)]
                    if len(pe_f) >= 2:
                        med_p = float(np.median(pe_f))
                        price_flat = (med_p <= 1e-30) or (float(np.ptp(pe_f)) <= 1e-12 * med_p)
                    if mode != "flow_osc" and len(pe_f) >= min_ent:
                        entry_ch_ok = True
                        hi_entry = float(np.max(pe_f))
                        lo_entry = float(np.min(pe_f))
                        if np.isfinite(px_eval):
                            break_up = px_eval > hi_entry
                            break_dn = px_eval < lo_entry
                    if mode != "flow_osc":
                        px_sl = close_4h[eval_b - n_exit : eval_b]
                        px_f = px_sl[np.isfinite(px_sl)]
                        if len(px_f) >= min_ext:
                            exit_ch_ok = True
                            hi_exit = float(np.max(px_f))
                            lo_exit = float(np.min(px_f))
                if mode == "pure_don":
                    flow_valid = True
                    feed_flat = False
                    z_val = 0.0
                elif mode == "spot_bybit_2of2":
                    flow_valid, feed_flat, z_val = _eval_2of2_w60(x_cal, x2_cal, gate_b, l_flow)
                else:
                    flow_valid, feed_flat, z_val = _eval_single_pass_w60(x_cal, r4h_cal, gate_b, mode, l_flow, zero_anch)
                if mode == "flow_osc":
                    sig_valid = bool(flow_valid and np.isfinite(px_eval))
                else:
                    sig_valid = bool(flow_valid and entry_ch_ok and exit_ch_ok and np.isfinite(px_eval))
                flat_db = False
                if sig_valid:
                    last_valid_dec_ts = ts_close
                    flat_db = bool(price_flat or feed_flat)
                if gate_rule == "pure":
                    long_gate_ok = True
                    short_gate_ok = True
                elif gate_rule == "reject_comp":
                    long_gate_ok = sig_valid and (not flat_db) and (z_val < theta)
                    short_gate_ok = sig_valid and (not flat_db) and (z_val > -theta)
                elif gate_rule == "invert":
                    long_gate_ok = sig_valid and (not flat_db) and (z_val <= -theta)
                    short_gate_ok = sig_valid and (not flat_db) and (z_val >= theta)
                elif gate_rule == "hi_only":
                    long_gate_ok = sig_valid and (not flat_db) and (z_val >= theta)
                    short_gate_ok = sig_valid and (not flat_db) and (z_val >= theta)
                elif gate_rule == "lo_only":
                    long_gate_ok = sig_valid and (not flat_db) and (z_val <= -theta)
                    short_gate_ok = sig_valid and (not flat_db) and (z_val <= -theta)
                else:
                    long_gate_ok = sig_valid and (not flat_db) and (z_val >= theta)
                    short_gate_ok = sig_valid and (not flat_db) and (z_val <= -theta)
                if side_mode == "long":
                    short_gate_ok = False
                elif side_mode == "short":
                    long_gate_ok = False
                if gap_flushed:
                    pass
                elif sig_valid and flat_db:
                    if dir_state != 0:
                        dir_state = 0
                        locked_w = 0.0
                        locked_sigma = np.nan
                        action_taken = True
                elif mode == "flow_osc":
                    if sig_valid and (not flat_db):
                        if dir_state == 0:
                            if long_gate_ok and np.isfinite(sigma_eff):
                                eff = max(sigma_eff, VOL_FLR)
                                dir_state = 1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                action_taken = True
                            elif short_gate_ok and np.isfinite(sigma_eff):
                                eff = max(sigma_eff, VOL_FLR)
                                dir_state = -1
                                locked_w = min(W_CAP, VOL_TGT / eff)
                                locked_sigma = eff
                                action_taken = True
                        elif dir_state == 1:
                            if short_gate_ok:
                                if np.isfinite(sigma_eff):
                                    eff = max(sigma_eff, VOL_FLR)
                                    dir_state = -1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    action_taken = True
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    action_taken = True
                            elif z_val <= 0.0:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                action_taken = True
                        elif dir_state == -1:
                            if long_gate_ok:
                                if np.isfinite(sigma_eff):
                                    eff = max(sigma_eff, VOL_FLR)
                                    dir_state = 1
                                    locked_w = min(W_CAP, VOL_TGT / eff)
                                    locked_sigma = eff
                                    action_taken = True
                                else:
                                    dir_state = 0
                                    locked_w = 0.0
                                    locked_sigma = np.nan
                                    action_taken = True
                            elif z_val >= 0.0:
                                dir_state = 0
                                locked_w = 0.0
                                locked_sigma = np.nan
                                action_taken = True
                else:
                    if dir_state == 1 and exit_ch_ok and np.isfinite(px_eval) and (px_eval < lo_exit):
                        if sig_valid and (not flat_db) and entry_ch_ok and break_dn and short_gate_ok and np.isfinite(sigma_eff):
                            eff = max(sigma_eff, VOL_FLR)
                            dir_state = -1
                            locked_w = min(W_CAP, VOL_TGT / eff)
                            locked_sigma = eff
                            action_taken = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            action_taken = True
                    elif dir_state == -1 and exit_ch_ok and np.isfinite(px_eval) and (px_eval > hi_exit):
                        if sig_valid and (not flat_db) and entry_ch_ok and break_up and long_gate_ok and np.isfinite(sigma_eff):
                            eff = max(sigma_eff, VOL_FLR)
                            dir_state = 1
                            locked_w = min(W_CAP, VOL_TGT / eff)
                            locked_sigma = eff
                            action_taken = True
                        else:
                            dir_state = 0
                            locked_w = 0.0
                            locked_sigma = np.nan
                            action_taken = True
                    elif dir_state == 0 and sig_valid and (not flat_db) and entry_ch_ok and np.isfinite(px_eval) and np.isfinite(sigma_eff):
                        if break_up and long_gate_ok:
                            eff = max(sigma_eff, VOL_FLR)
                            dir_state = 1
                            locked_w = min(W_CAP, VOL_TGT / eff)
                            locked_sigma = eff
                            action_taken = True
                        elif break_dn and short_gate_ok:
                            eff = max(sigma_eff, VOL_FLR)
                            dir_state = -1
                            locked_w = min(W_CAP, VOL_TGT / eff)
                            locked_sigma = eff
                            action_taken = True
            if (dir_state != 0) and (not action_taken):
                sigma_eff = float(sig_eff_1h[hp])
                if np.isfinite(sigma_eff):
                    eff_now = max(sigma_eff, VOL_FLR)
                    if eff_now >= TRIM_MULT * locked_sigma:
                        locked_w = min(locked_w, min(W_CAP, VOL_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                        locked_sigma = eff_now
            w_out[bi] = float(dir_state) * locked_w if dir_state != 0 else 0.0
        out[sym] = w_out

    gross = out["BTCUSDT"].abs() + out["ETHUSDT"].abs()
    over = gross > 1.0
    if bool(over.any()):
        scale = 1.0 / gross[over]
        out.loc[over, "BTCUSDT"] = out.loc[over, "BTCUSDT"] * scale
        out.loc[over, "ETHUSDT"] = out.loc[over, "ETHUSDT"] * scale
    return out.fillna(0.0)
