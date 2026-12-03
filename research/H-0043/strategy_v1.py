import math
import numpy as np
import pandas as pd

SYMBOLS = ["BTCUSDT", "ETHUSDT"]
TIMEFRAME = "1h"
LEVERAGE = 1.0
DATASETS = [
    "hb_buy_volume@binance_spot",
    "hb_sell_volume@binance_spot",
    "hb_volume_delta@bybit_perp_coin",
    "metrics_5m",
]

BAR_MS = 3_600_000
BLOCK_MS = 14_400_000
RAW_START_MS = 1_703_030_400_000
ACTIVE_START_MS = 1_709_251_200_000
W60 = 360
MIN_W60 = 180
VOL_TGT = 0.06
VOL_FLR = 0.15
W_CAP = 0.175
TRIM_RATIO = 1.50
REARM_Z = 0.25
ALL_BUCKETS = (
    "bucket_1",
    "bucket_2",
    "bucket_3",
    "bucket_4",
    "bucket_5",
    "bucket_6",
    "bucket_7",
)
LARGE_BUCKETS = (
    "bucket_4",
    "bucket_5",
    "bucket_6",
    "bucket_7",
)

PROFILES = {
    "p01": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p02": dict(sig="spot_i_all", n_exit=42, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p03": dict(sig="spot_i_all", n_exit=21, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p04": dict(sig="kl_ret_4h", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p05": dict(sig="kl_ret_4h", n_exit=42, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p06": dict(sig="kl_ret_4h", n_exit=21, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p07": dict(sig="m5_taker", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p08": dict(sig="m5_taker", n_exit=42, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p09": dict(sig="m5_taker", n_exit=21, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p10": dict(sig="pure_donchian", n_exit=30, l_flow=6, theta=0.00, exit_mode="trail_only", opp_mode="none", use_rearm=False, center="none", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=60),
    "p11": dict(sig="kl_ret_24h", n_exit=30, l_flow=1, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p12": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="zero_exit_osc", opp_mode="flip", use_rearm=False, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p13": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="opp_reversal_only", opp_mode="flip", use_rearm=False, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p14": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="flip", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p15": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="flat", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p16": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=False, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p17": dict(sig="spot_orth", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p18": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="median", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p19": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=-1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p20": dict(sig="spot_e_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p21": dict(sig="spot_p_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p22": dict(sig="bybit_d", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p23": dict(sig="spot_bybit", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p24": dict(sig="spot_f_gap", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p25": dict(sig="spot_i_all", n_exit=30, l_flow=12, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=0, n_entry=0),
    "p26": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=1, leg=0, inside_n=0, n_entry=0),
    "p27": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=2, leg=0, inside_n=0, n_entry=0),
    "p28": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=1, inside_n=0, n_entry=0),
    "p29": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=-1, inside_n=0, n_entry=0),
    "p30": dict(sig="spot_i_all", n_exit=30, l_flow=6, theta=1.00, exit_mode="trail_only", opp_mode="none", use_rearm=True, center="zero", sign=1.0, delay=0, leg=0, inside_n=60, n_entry=0),
}


def _index_open_ms(idx):
    if isinstance(idx, pd.DatetimeIndex):
        if idx.tz is not None:
            idx = idx.tz_convert("UTC").tz_localize(None)
        return idx.to_numpy(dtype="datetime64[ms]").astype(np.int64)
    return np.asarray(idx, dtype=np.int64)


def _empty_aligned():
    return pd.DataFrame(
        {
            "b_idx": np.empty(0, dtype=np.int64),
            "available_ts": np.empty(0, dtype=np.int64),
            "ts": np.empty(0, dtype=np.int64),
            "variant": pd.Series(dtype="object"),
            "val": np.empty(0, dtype=np.float64),
        }
    )


def _compute_dense_1h_sigma(close_ms, close_vals):
    h0 = int(close_ms[0])
    n_h = int((close_ms[-1] - h0) // BAR_MS) + 1
    h_pos = ((close_ms - h0) // BAR_MS).astype(np.int64)
    px = np.full(n_h, np.nan, dtype=np.float64)
    ok = np.isfinite(close_vals) & (close_vals > 0.0)
    px[h_pos[ok]] = close_vals[ok]
    r = np.full(n_h, np.nan, dtype=np.float64)
    adj = np.isfinite(px[1:]) & np.isfinite(px[:-1]) & (px[1:] > 0.0) & (px[:-1] > 0.0)
    if np.any(adj):
        rv = np.log(px[1:][adj] / px[:-1][adj])
        r_tail = r[1:]
        r_tail[adj] = np.where(np.abs(rv) <= 1.0, rv, np.nan)
    s = pd.Series(r)
    ann = math.sqrt(8760.0)
    s2 = s.rolling(48, min_periods=24).std(ddof=1).to_numpy(dtype=np.float64) * ann
    s20 = s.rolling(480, min_periods=240).std(ddof=1).to_numpy(dtype=np.float64) * ann
    eff = np.where(np.isfinite(s2) & np.isfinite(s20), np.maximum(s2, s20), np.nan)
    return eff[h_pos]


def _align_same_block(df, sym, exch, variants, val_col, close_ms, c0, n_b, has_close, allow_neg):
    if df is None or len(df) == 0:
        return _empty_aligned(), np.zeros(n_b, dtype=np.int64)
    m = ((df["symbol"] == sym) & (df["exchange"] == exch) & (df["variant"].isin(variants))).to_numpy(dtype=bool, na_value=False)
    if not np.any(m):
        return _empty_aligned(), np.zeros(n_b, dtype=np.int64)
    sub = df.loc[m, ["ts", "available_ts", "variant", val_col]]
    av = pd.to_numeric(sub["available_ts"], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    ts = pd.to_numeric(sub["ts"], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    max_c = float(close_ms[-1])
    t_ok = np.isfinite(av) & np.isfinite(ts) & (av > 0.0) & (av <= max_c)
    if not np.any(t_ok):
        return _empty_aligned(), np.zeros(n_b, dtype=np.int64)
    idx_t = np.flatnonzero(t_ok)
    av_i = av[idx_t].astype(np.int64)
    ts_i = ts[idx_t].astype(np.int64)
    pos = np.searchsorted(close_ms, av_i, side="left")
    n_c = len(close_ms)
    pos_safe = np.minimum(pos, n_c - 1)
    cid_r = (av_i - 1) // BLOCK_MS + 1
    cid_b = (close_ms[pos_safe] - 1) // BLOCK_MS + 1
    b_idx = cid_r - c0
    b_safe = np.clip(b_idx, 0, n_b - 1)
    in_b = (pos < n_c) & (cid_r == cid_b) & (b_idx >= 0) & (b_idx < n_b) & has_close[b_safe]
    if not np.any(in_b):
        return _empty_aligned(), np.zeros(n_b, dtype=np.int64)
    keep_i = idx_t[in_b]
    b_keep = b_idx[in_b].astype(np.int64)
    av_keep = av_i[in_b]
    ts_keep = ts_i[in_b]
    raw_s = sub[val_col].iloc[keep_i]
    non_null = raw_s.notna().to_numpy(dtype=bool, na_value=False)
    num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    bad = non_null & ((~np.isfinite(num)) | (False if allow_neg else (num < 0.0)))
    corrupt = np.bincount(b_keep[bad], minlength=n_b).astype(np.int64)
    good = non_null & (~bad)
    if not np.any(good):
        return _empty_aligned(), corrupt
    g = pd.DataFrame(
        {
            "b_idx": b_keep[good].astype(np.int64),
            "available_ts": av_keep[good].astype(np.int64),
            "ts": ts_keep[good].astype(np.int64),
            "variant": sub["variant"].iloc[keep_i[good]].to_numpy(),
            "val": num[good].astype(np.float64),
        }
    )
    g = g.sort_values(["available_ts", "ts"], kind="mergesort")
    g = g.drop_duplicates(subset=["variant", "available_ts"], keep="last")
    return g, corrupt


def _build_spot_series(buy_df, sell_df, sym, need_sub, close_ms, c0, n_b, has_close, block_close_ms):
    keys = ("spot_i_all", "spot_e_all", "spot_p_all", "spot_f_gap")
    out = {k: np.full(n_b, np.nan, dtype=np.float64) for k in keys}
    frz = {k: np.zeros(n_b, dtype=bool) for k in keys}
    b_sub, b_cor = _align_same_block(buy_df, sym, "binance_spot", ALL_BUCKETS, "buy_volume", close_ms, c0, n_b, has_close, False)
    s_sub, s_cor = _align_same_block(sell_df, sym, "binance_spot", ALL_BUCKETS, "sell_volume", close_ms, c0, n_b, has_close, False)
    if len(b_sub) == 0 or len(s_sub) == 0:
        return out, frz
    if need_sub:
        b_lg = b_sub["variant"].isin(LARGE_BUCKETS).to_numpy(dtype=bool, na_value=False)
        b_v = b_sub["val"].to_numpy(dtype=np.float64)
        b_sub["bl"] = np.where(b_lg, b_v, 0.0)
        b_sub["bs"] = np.where(~b_lg, b_v, 0.0)
        bm = b_sub.groupby(["b_idx", "available_ts"], as_index=False, sort=False).agg(ba=("val", "sum"), bl=("bl", "sum"), bs=("bs", "sum"))
        s_lg = s_sub["variant"].isin(LARGE_BUCKETS).to_numpy(dtype=bool, na_value=False)
        s_v = s_sub["val"].to_numpy(dtype=np.float64)
        s_sub["sl"] = np.where(s_lg, s_v, 0.0)
        s_sub["ss"] = np.where(~s_lg, s_v, 0.0)
        sm = s_sub.groupby(["b_idx", "available_ts"], as_index=False, sort=False).agg(sa=("val", "sum"), sl=("sl", "sum"), ss=("ss", "sum"))
    else:
        bm = b_sub.groupby(["b_idx", "available_ts"], as_index=False, sort=False).agg(ba=("val", "sum"))
        sm = s_sub.groupby(["b_idx", "available_ts"], as_index=False, sort=False).agg(sa=("val", "sum"))
    pos_b = np.bincount(bm.loc[bm["ba"] > 0.0, "b_idx"].to_numpy(dtype=np.int64), minlength=n_b).astype(np.int64)
    pos_s = np.bincount(sm.loc[sm["sa"] > 0.0, "b_idx"].to_numpy(dtype=np.int64), minlength=n_b).astype(np.int64)
    m_vol = bm.merge(sm, on=["b_idx", "available_ts"], how="inner")
    m_vol = m_vol[(m_vol["ba"] > 0.0) & (m_vol["sa"] > 0.0)]
    if len(m_vol) == 0:
        return out, frz
    for b_id, grp in m_vol.groupby("b_idx", sort=False):
        b = int(b_id)
        if block_close_ms[b] < RAW_START_MS or (not has_close[b]) or b_cor[b] > 0 or s_cor[b] > 0:
            continue
        pb, ps, gc = int(pos_b[b]), int(pos_s[b]), len(grp)
        if pb < 120 or ps < 120 or gc < 120 or abs(pb - ps) > 0.15 * max(pb, ps):
            continue
        bc = grp["ba"].to_numpy(dtype=np.float64)
        sc = grp["sa"].to_numpy(dtype=np.float64)
        dm = bc - sc
        tot = bc + sc
        imin = dm / tot
        if float(np.ptp(imin)) <= 1e-9:
            for k in keys:
                frz[k][b] = True
            continue
        out["spot_i_all"][b] = float(np.sum(dm) / np.sum(tot))
        nz = np.abs(dm) > 0.0
        n_nz = int(np.sum(nz))
        if n_nz >= 120:
            d_nz = dm[nz]
            med_d = float(np.median(np.abs(d_nz)))
            if med_d <= 1e-30 or float(np.ptp(d_nz)) <= 1e-12 * med_d:
                frz["spot_e_all"][b] = True
            else:
                out["spot_e_all"][b] = float(np.sum(d_nz) / np.sum(np.abs(d_nz)))
            npos = int(np.sum(d_nz > 0.0))
            nneg = n_nz - npos
            out["spot_p_all"][b] = float((npos - nneg) / n_nz)
        if need_sub:
            bl = grp["bl"].to_numpy(dtype=np.float64)
            sl = grp["sl"].to_numpy(dtype=np.float64)
            bs = grp["bs"].to_numpy(dtype=np.float64)
            ss = grp["ss"].to_numpy(dtype=np.float64)
            ml = (bl + sl) > 0.0
            ms = (bs + ss) > 0.0
            if int(np.sum(ml)) >= 30 and int(np.sum(ms)) >= 120:
                il_m = (bl[ml] - sl[ml]) / (bl[ml] + sl[ml])
                is_m = (bs[ms] - ss[ms]) / (bs[ms] + ss[ms])
                if float(np.ptp(il_m)) <= 1e-9 or float(np.ptp(is_m)) <= 1e-9:
                    frz["spot_f_gap"][b] = True
                else:
                    il = float(np.sum(bl[ml] - sl[ml]) / np.sum(bl[ml] + sl[ml]))
                    ism = float(np.sum(bs[ms] - ss[ms]) / np.sum(bs[ms] + ss[ms]))
                    out["spot_f_gap"][b] = il - ism
    return out, frz


def _build_bybit_delta(vd_df, sym, close_ms, c0, n_b, has_close, block_close_ms):
    arr = np.full(n_b, np.nan, dtype=np.float64)
    frz = np.zeros(n_b, dtype=bool)
    sub, cor = _align_same_block(vd_df, sym, "bybit_perp_coin", ALL_BUCKETS, "volume_delta", close_ms, c0, n_b, has_close, True)
    if len(sub) == 0:
        return arr, frz
    mins = sub.groupby(["b_idx", "available_ts"], as_index=False, sort=False).agg(val=("val", "sum"))
    for b_id, grp in mins.groupby("b_idx", sort=False):
        b = int(b_id)
        if block_close_ms[b] < RAW_START_MS or (not has_close[b]) or cor[b] > 0:
            continue
        dm = grp["val"].to_numpy(dtype=np.float64)
        dm_nz = dm[np.abs(dm) > 0.0]
        if len(dm_nz) < 48:
            continue
        med_abs = float(np.median(np.abs(dm_nz)))
        if med_abs <= 1e-30 or float(np.ptp(dm_nz)) <= 1e-12 * med_abs:
            frz[b] = True
            continue
        arr[b] = float(np.mean(np.tanh(dm_nz / (2.0 * 1.4826 * med_abs))))
    return arr, frz


def _build_m5_taker(m5_df, sym, idx, close_ms, c0, n_b, has_close, block_close_ms):
    arr = np.full(n_b, np.nan, dtype=np.float64)
    frz = np.zeros(n_b, dtype=bool)
    if m5_df is None or len(m5_df) == 0 or sym not in m5_df.columns:
        return arr, frz
    raw_s = m5_df[sym].reindex(idx)
    non_null = raw_s.notna().to_numpy(dtype=bool, na_value=False)
    num = pd.to_numeric(raw_s, errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
    bad = non_null & ((~np.isfinite(num)) | (num <= 0.0) | (num > 1000.0))
    b_idx = ((close_ms - 1) // BLOCK_MS + 1 - c0).astype(np.int64)
    cor = np.bincount(b_idx[bad], minlength=n_b).astype(np.int64)
    good = non_null & (~bad)
    if not np.any(good):
        return arr, frz
    g_b = b_idx[good].astype(np.int64)
    cnt_b = np.bincount(g_b, minlength=n_b).astype(np.int64)
    sum_b = np.bincount(g_b, weights=np.log(num[good]), minlength=n_b)
    ok = has_close & (block_close_ms >= RAW_START_MS) & (cor == 0) & (cnt_b >= 2)
    arr[ok] = sum_b[ok] / cnt_b[ok]
    return arr, frz


def _stage1_phi(raw, frz, eval_b, l_flow, center, is_m5=False):
    w0 = eval_b - W60 + 1
    we0 = w0 - (l_flow - 1)
    if eval_b < 0 or eval_b >= len(raw) or we0 < 0:
        return False, False, None
    if frz[eval_b]:
        return True, True, None
    if not np.isfinite(raw[eval_b]):
        return False, False, None
    r60 = raw[w0 : eval_b + 1]
    fin = r60[np.isfinite(r60)]
    if len(fin) < MIN_W60:
        return False, False, None
    med_abs = float(np.median(np.abs(fin)))
    tail_len = max(l_flow, 6)
    tr = raw[max(0, eval_b - tail_len + 1) : eval_b + 1]
    tr_f = tr[np.isfinite(tr)]
    m5_stuck = is_m5 and (len(tr_f) >= 6) and (len(np.unique(np.round(tr_f, 12))) < 3)
    if center == "zero":
        if med_abs <= 1e-30:
            return True, True, None
        tol = 1e-12 * med_abs
        if float(np.std(fin, ddof=1)) <= tol or (len(tr_f) >= 2 and float(np.ptp(tr_f)) <= tol) or m5_stuck:
            return True, True, None
        phi = np.tanh(raw[we0 : eval_b + 1] / (2.0 * 1.4826 * med_abs))
    else:
        med = float(np.median(fin))
        mad = float(np.median(np.abs(fin - med)))
        ref = max(mad, med_abs)
        if mad <= 1e-30 or ref <= 1e-30:
            return True, True, None
        tol = 1e-12 * ref
        if float(np.std(fin, ddof=1)) <= tol or (len(tr_f) >= 2 and float(np.ptp(tr_f)) <= tol) or m5_stuck:
            return True, True, None
        phi = np.tanh((raw[we0 : eval_b + 1] - med) / (2.0 * 1.4826 * mad))
    return True, False, phi


def _stage2_z(phi, l_flow, sign_mult, center):
    if l_flow == 1:
        m60 = phi
    else:
        fin = np.isfinite(phi)
        val = np.where(fin, phi, 0.0)
        c_cnt = np.empty(len(phi) + 1, dtype=np.int64)
        c_cnt[0] = 0
        np.cumsum(fin, out=c_cnt[1:])
        c_sum = np.empty(len(phi) + 1, dtype=np.float64)
        c_sum[0] = 0.0
        np.cumsum(val, out=c_sum[1:])
        win_cnt = c_cnt[l_flow:] - c_cnt[:-l_flow]
        win_sum = c_sum[l_flow:] - c_sum[:-l_flow]
        cur_fin = fin[l_flow - 1 :]
        min_v = int(math.ceil(0.50 * l_flow))
        ok_m = cur_fin & (win_cnt >= min_v)
        m60 = np.where(ok_m, win_sum / np.maximum(win_cnt, 1), np.nan)
    if not np.isfinite(m60[-1]):
        return False, False, np.nan
    mf = m60[np.isfinite(m60)]
    if len(mf) < MIN_W60:
        return False, False, np.nan
    if float(np.std(mf, ddof=1)) <= 1e-6:
        return True, True, 0.0
    if center == "median":
        med_m = float(np.median(mf))
        mad_m = 1.4826 * float(np.median(np.abs(mf - med_m)))
        return True, False, float(sign_mult * (float(m60[-1]) - med_m) / max(mad_m, 0.05))
    rms = math.sqrt(float(np.mean(mf * mf)))
    return True, False, float(sign_mult * float(m60[-1]) / max(rms, 0.05))


def _eval_spot_orth(raw_s, frz_s, raw_r, frz_r, eval_b, l_flow, sign_mult):
    w0 = eval_b - W60 + 1
    we0 = w0 - (l_flow - 1)
    if eval_b < 0 or eval_b >= len(raw_s) or we0 < 0:
        return False, False, np.nan
    if frz_s[eval_b] or frz_r[eval_b]:
        return True, True, 0.0
    if (not np.isfinite(raw_s[eval_b])) or (not np.isfinite(raw_r[eval_b])):
        return False, False, np.nan
    s60 = raw_s[w0 : eval_b + 1]
    r60 = raw_r[w0 : eval_b + 1]
    jm = np.isfinite(s60) & np.isfinite(r60)
    if int(np.sum(jm)) < MIN_W60:
        return False, False, np.nan
    sf, rf = s60[jm], r60[jm]
    med_s, med_r = float(np.median(np.abs(sf))), float(np.median(np.abs(rf)))
    if med_s <= 1e-30 or med_r <= 1e-30:
        return True, True, 0.0
    tol_s, tol_r = 1e-12 * med_s, 1e-12 * med_r
    tail_len = max(l_flow, 6)
    trs = raw_s[max(0, eval_b - tail_len + 1) : eval_b + 1]
    trr = raw_r[max(0, eval_b - tail_len + 1) : eval_b + 1]
    trsf, trrf = trs[np.isfinite(trs)], trr[np.isfinite(trr)]
    if float(np.std(sf, ddof=1)) <= tol_s or (len(trsf) >= 2 and float(np.ptp(trsf)) <= tol_s):
        return True, True, 0.0
    if float(np.std(rf, ddof=1)) <= tol_r or (len(trrf) >= 2 and float(np.ptp(trrf)) <= tol_r):
        return True, True, 0.0
    phi_s = np.tanh(raw_s[we0 : eval_b + 1] / (2.0 * 1.4826 * med_s))
    phi_r = np.tanh(raw_r[we0 : eval_b + 1] / (2.0 * 1.4826 * med_r))
    ps = phi_s[l_flow - 1 :][jm]
    pr = phi_r[l_flow - 1 :][jm]
    var_r = float(np.var(pr, ddof=1))
    if var_r <= 1e-9:
        return True, True, 0.0
    cov_sr = float(np.cov(ps, pr, ddof=1)[0, 1])
    beta_r = float(np.clip(cov_sr / var_r, -1.5, 1.5))
    phi_o = np.where(np.isfinite(phi_s) & np.isfinite(phi_r), phi_s - beta_r * phi_r, np.nan)
    return _stage2_z(phi_o, l_flow, sign_mult, "zero")


def _eval_flow(cfg, raw_map, frz_map, eval_b):
    sig_k = cfg["sig"]
    lf, ctr, sgn = cfg["l_flow"], cfg["center"], cfg["sign"]
    if sig_k == "spot_orth":
        return _eval_spot_orth(raw_map["spot_i_all"], frz_map["spot_i_all"], raw_map["kl_ret_4h"], frz_map["kl_ret_4h"], eval_b, lf, sgn)
    if sig_k == "spot_bybit":
        ok1, f1, p1 = _stage1_phi(raw_map["spot_i_all"], frz_map["spot_i_all"], eval_b, lf, "zero")
        ok2, f2, p2 = _stage1_phi(raw_map["bybit_d"], frz_map["bybit_d"], eval_b, lf, "zero")
        if (ok1 and f1) or (ok2 and f2):
            return True, True, 0.0
        if (not ok1) or (not ok2):
            return False, False, np.nan
        if int(np.sum(np.isfinite(p1[lf - 1 :]) & np.isfinite(p2[lf - 1 :]))) < MIN_W60:
            return False, False, np.nan
        phi_p = np.where(np.isfinite(p1) & np.isfinite(p2), 0.5 * (p1 + p2), np.nan)
        return _stage2_z(phi_p, lf, sgn, "zero")
    ok, flt, phi = _stage1_phi(raw_map[sig_k], frz_map[sig_k], eval_b, lf, ctr, is_m5=(sig_k == "m5_taker"))
    if (not ok) or flt:
        return ok, flt, 0.0 if flt else np.nan
    return _stage2_z(phi, lf, sgn, ctr)


def _prior_channel_and_flat(px_4h, eval_b, n_win):
    if n_win <= 0 or eval_b < n_win or eval_b > len(px_4h):
        return False, np.nan, np.nan, False
    sl = px_4h[eval_b - n_win : eval_b]
    fin = sl[np.isfinite(sl) & (sl > 0.0)]
    if len(fin) < int(math.ceil(0.75 * n_win)):
        return False, np.nan, np.nan, False
    med_p = float(np.median(fin))
    px_flat = (med_p <= 1e-30) or (float(np.ptp(fin)) <= 1e-12 * med_p)
    return True, float(np.min(fin)), float(np.max(fin)), px_flat


def target_weights(ctx, params):
    cfg = PROFILES[str((params or {}).get("profile", "p01"))]
    idx = ctx.index
    n_t = len(idx)
    weights = pd.DataFrame(0.0, index=idx, columns=SYMBOLS, dtype=np.float64)
    if n_t == 0:
        return weights
    open_ms = _index_open_ms(idx)
    close_ms = open_ms + BAR_MS
    c0 = int((close_ms[0] - 1) // BLOCK_MS + 1)
    c1 = int((close_ms[-1] - 1) // BLOCK_MS + 1)
    n_b = c1 - c0 + 1
    block_close_ms = (c0 + np.arange(n_b, dtype=np.int64)) * BLOCK_MS

    sig_k = cfg["sig"]
    need_spot = sig_k in {"spot_i_all", "spot_e_all", "spot_p_all", "spot_f_gap", "spot_orth", "spot_bybit"}
    need_sub = sig_k == "spot_f_gap"
    need_bybit = sig_k in {"bybit_d", "spot_bybit"}
    need_m5 = sig_k == "m5_taker"
    buy_df = ctx.hyblock("hb_buy_volume") if need_spot else None
    sell_df = ctx.hyblock("hb_sell_volume") if need_spot else None
    vd_df = ctx.hyblock("hb_volume_delta") if need_bybit else None
    m5_df = ctx.metric("taker_buy_sell_ratio") if need_m5 else None

    use_px_exit = cfg["exit_mode"] == "trail_only"
    max_hold_ms = (7 + int(math.ceil(0.50 * cfg["l_flow"])) + cfg["delay"]) * BLOCK_MS

    for sym in SYMBOLS:
        if sym not in ctx.close.columns:
            continue
        c_vals = pd.to_numeric(ctx.close[sym], errors="coerce").to_numpy(dtype=np.float64, na_value=np.nan)
        sigma_1h = _compute_dense_1h_sigma(close_ms, c_vals)
        has_close = np.zeros(n_b, dtype=bool)
        px_4h = np.full(n_b, np.nan, dtype=np.float64)
        for t in range(n_t):
            if close_ms[t] % BLOCK_MS == 0:
                b = int((close_ms[t] - 1) // BLOCK_MS + 1 - c0)
                has_close[b] = True
                if np.isfinite(c_vals[t]) and c_vals[t] > 0.0:
                    px_4h[b] = c_vals[t]
        r_4h = np.full(n_b, np.nan, dtype=np.float64)
        r_24h = np.full(n_b, np.nan, dtype=np.float64)
        frz_r4 = np.zeros(n_b, dtype=bool)
        frz_r24 = np.zeros(n_b, dtype=bool)
        for b in range(1, n_b):
            if block_close_ms[b] >= RAW_START_MS and np.isfinite(px_4h[b]):
                if np.isfinite(px_4h[b - 1]):
                    rv4 = math.log(px_4h[b] / px_4h[b - 1])
                    if abs(rv4) <= 1.0:
                        r_4h[b] = rv4
                if b >= 6 and np.isfinite(px_4h[b - 6]):
                    rv24 = math.log(px_4h[b] / px_4h[b - 6])
                    if abs(rv24) <= 1.0:
                        r_24h[b] = rv24

        raw_map = {"kl_ret_4h": r_4h, "kl_ret_24h": r_24h}
        frz_map = {"kl_ret_4h": frz_r4, "kl_ret_24h": frz_r24}
        if need_spot:
            s_out, s_frz = _build_spot_series(buy_df, sell_df, sym, need_sub, close_ms, c0, n_b, has_close, block_close_ms)
            raw_map.update(s_out)
            frz_map.update(s_frz)
        if need_bybit:
            raw_map["bybit_d"], frz_map["bybit_d"] = _build_bybit_delta(vd_df, sym, close_ms, c0, n_b, has_close, block_close_ms)
        if need_m5:
            raw_map["m5_taker"], frz_map["m5_taker"] = _build_m5_taker(m5_df, sym, idx, close_ms, c0, n_b, has_close, block_close_ms)

        dir_state = 0
        locked_w = 0.0
        locked_sigma = np.nan
        last_valid_dec_ts = None
        rearm_long = True
        rearm_short = True
        stop_long_b = -1
        stop_short_b = -1
        w_out = np.zeros(n_t, dtype=np.float64)

        for t in range(n_t):
            cm = int(close_ms[t])
            px_t = float(c_vals[t])
            sig_t = float(sigma_1h[t])

            if (not np.isfinite(px_t)) or px_t <= 0.0:
                dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                rearm_long, rearm_short, stop_long_b, stop_short_b = True, True, -1, -1
                w_out[t] = 0.0
                continue

            flushed_outage = False
            if dir_state != 0:
                if last_valid_dec_ts is None or (cm - last_valid_dec_ts) > max_hold_ms:
                    dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                    rearm_long, rearm_short, stop_long_b, stop_short_b = True, True, -1, -1
                    flushed_outage = True
            acted = flushed_outage

            if (not flushed_outage) and (cm % BLOCK_MS == 0) and (cm >= ACTIVE_START_MS):
                b = int((cm - 1) // BLOCK_MS + 1 - c0)
                eval_b = b - cfg["delay"]
                px_eval = float(px_4h[eval_b]) if (0 <= eval_b < n_b) else np.nan
                px_ok = np.isfinite(px_eval) and px_eval > 0.0
                ex_ok, lo_ex, hi_ex, px_flat = _prior_channel_and_flat(px_4h, eval_b, cfg["n_exit"])
                in_ok, lo_in, hi_in, _ = _prior_channel_and_flat(px_4h, eval_b, cfg["inside_n"]) if cfg["inside_n"] > 0 else (True, -np.inf, np.inf, False)

                if sig_k == "pure_donchian":
                    en_ok, lo_en, hi_en, en_flat = _prior_channel_and_flat(px_4h, eval_b, cfg["n_entry"])
                    f_ok = px_ok and en_ok and ex_ok
                    f_flat = f_ok and (en_flat or px_flat)
                    z_val = 0.0
                    sig_valid = f_ok
                else:
                    f_ok, f_flat, z_val = _eval_flow(cfg, raw_map, frz_map, eval_b)
                    sig_valid = f_ok and px_ok and (ex_ok if use_px_exit else True) and (in_ok if cfg["inside_n"] > 0 else True)

                any_flat = (f_ok and f_flat) or (px_ok and ex_ok and px_flat)
                if any_flat:
                    if dir_state != 0:
                        acted = True
                    dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                    rearm_long, rearm_short, stop_long_b, stop_short_b = True, True, -1, -1
                else:
                    if sig_valid:
                        last_valid_dec_ts = cm
                    if dir_state == 0 and sig_valid and sig_k != "pure_donchian":
                        if (not rearm_long) and ((z_val <= REARM_Z) or (stop_long_b >= 0 and (b - stop_long_b) >= cfg["l_flow"])):
                            rearm_long, stop_long_b = True, -1
                        if (not rearm_short) and ((z_val >= -REARM_Z) or (stop_short_b >= 0 and (b - stop_short_b) >= cfg["l_flow"])):
                            rearm_short, stop_short_b = True, -1

                    if sig_k == "pure_donchian":
                        long_imp = sig_valid and (px_eval > hi_en)
                        short_imp = sig_valid and (px_eval < lo_en)
                        long_trig, short_trig = long_imp, short_imp
                    else:
                        th = cfg["theta"]
                        long_imp = sig_valid and (z_val >= th)
                        short_imp = sig_valid and (z_val <= -th)
                        long_stop_ok = (px_eval >= lo_ex) if use_px_exit else True
                        short_stop_ok = (px_eval <= hi_ex) if use_px_exit else True
                        long_in_ok = (px_eval <= hi_in) if cfg["inside_n"] > 0 else True
                        short_in_ok = (px_eval >= lo_in) if cfg["inside_n"] > 0 else True
                        long_trig = long_imp and long_stop_ok and long_in_ok
                        short_trig = short_imp and short_stop_ok and short_in_ok

                    px_stop_l = use_px_exit and ex_ok and px_ok and (px_eval < lo_ex)
                    px_stop_s = use_px_exit and ex_ok and px_ok and (px_eval > hi_ex)
                    fl_ex_l = (cfg["exit_mode"] == "zero_exit_osc") and sig_valid and (z_val <= 0.0)
                    fl_ex_s = (cfg["exit_mode"] == "zero_exit_osc") and sig_valid and (z_val >= 0.0)
                    opp_flip_l = (cfg["opp_mode"] == "flip" and short_trig) or (sig_k == "pure_donchian" and short_trig)
                    opp_flip_s = (cfg["opp_mode"] == "flip" and long_trig) or (sig_k == "pure_donchian" and long_trig)
                    opp_flat_l = (cfg["opp_mode"] in ("flip", "flat")) and short_imp
                    opp_flat_s = (cfg["opp_mode"] in ("flip", "flat")) and long_imp

                    if dir_state == 1:
                        if opp_flip_l:
                            acted = True
                            if np.isfinite(sig_t):
                                eff = max(sig_t, VOL_FLR)
                                dir_state, locked_w, locked_sigma = -1, min(W_CAP, VOL_TGT / eff), eff
                            else:
                                dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                        elif px_stop_l or opp_flat_l or fl_ex_l:
                            acted = True
                            dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            if px_stop_l and cfg["use_rearm"] and ((not sig_valid) or (z_val > REARM_Z)):
                                rearm_long, stop_long_b = False, b
                            if not sig_valid:
                                last_valid_dec_ts = None
                    elif dir_state == -1:
                        if opp_flip_s:
                            acted = True
                            if np.isfinite(sig_t):
                                eff = max(sig_t, VOL_FLR)
                                dir_state, locked_w, locked_sigma = 1, min(W_CAP, VOL_TGT / eff), eff
                            else:
                                dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                        elif px_stop_s or opp_flat_s or fl_ex_s:
                            acted = True
                            dir_state, locked_w, locked_sigma = 0, 0.0, np.nan
                            if px_stop_s and cfg["use_rearm"] and ((not sig_valid) or (z_val < -REARM_Z)):
                                rearm_short, stop_short_b = False, b
                            if not sig_valid:
                                last_valid_dec_ts = None
                    else:
                        if np.isfinite(sig_t):
                            if long_trig and ((not cfg["use_rearm"]) or rearm_long):
                                acted = True
                                eff = max(sig_t, VOL_FLR)
                                dir_state, locked_w, locked_sigma = 1, min(W_CAP, VOL_TGT / eff), eff
                            elif short_trig and ((not cfg["use_rearm"]) or rearm_short):
                                acted = True
                                eff = max(sig_t, VOL_FLR)
                                dir_state, locked_w, locked_sigma = -1, min(W_CAP, VOL_TGT / eff), eff

            if dir_state != 0:
                if last_valid_dec_ts is None or (cm - last_valid_dec_ts) >= max_hold_ms:
                    dir_state, locked_w, locked_sigma, last_valid_dec_ts = 0, 0.0, np.nan, None
                    rearm_long, rearm_short, stop_long_b, stop_short_b = True, True, -1, -1
                    acted = True

            if (not acted) and (dir_state != 0) and np.isfinite(sig_t) and np.isfinite(locked_sigma):
                eff_now = max(sig_t, VOL_FLR)
                if eff_now >= TRIM_RATIO * locked_sigma:
                    locked_w = min(locked_w, min(W_CAP, VOL_TGT / eff_now), locked_w * (locked_sigma / eff_now))
                    locked_sigma = eff_now

            w_sym = float(dir_state * locked_w)
            if cfg["leg"] == 1 and dir_state != 1:
                w_sym = 0.0
            elif cfg["leg"] == -1 and dir_state != -1:
                w_sym = 0.0
            w_out[t] = w_sym
        weights[sym] = w_out

    gross = weights.abs().sum(axis=1)
    over = gross > 1.0
    if bool(over.any()):
        weights.loc[over] = weights.loc[over].div(gross.loc[over], axis=0)
    return weights.fillna(0.0)
