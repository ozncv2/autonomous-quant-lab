"""H-0023 v1: four-exchange BTC+ETH open-interest flow net of price, beta-neutral
ETH-vs-BTC pair that only flips when the flow direction changes.

Timing (1d bars, index = bar open, t = bar position):
- O[a,v,t]: last valid hb_open_interest close (variant 'none') assigned to bar t by
  on_bars (first bar whose close >= available_ts); no fill.
- g = ln(O[t]/O[t-3]); G[a,t] = median over exchanges (>= 3 valid); A = mean of G.
- m[t] = mean of ln(C[t]/C[t-3]) over BTC and ETH.
- E[t]: A[t] - a0 - b*m[t], (a0, b) from OLS of A on m over bars t-90..t-1
  (>= 60 joint valid, var(m) > 0). Each E[t] uses only bars before t, so it is
  computed once and never revised.
- q[t], qm[t]: mid-rank of |E[t]| / |m[t]| among valid values of bars t-90..t-1 (>= 60).
- beta[t]: cov(r_ETH, r_BTC)/var(r_BTC) over bars t-89..t (>= 60 pairs), clipped to
  [0.5, 2.0]; the last valid beta is carried when not computable.
- The weight of bar t is decided at t's close; the harness fills it at t+1's open.
"""

import numpy as np
import pandas as pd

from lab.harness.api import StrategyContext, on_bars


TIMEFRAME = "1d"
DATASETS = [
    "hb_open_interest@binance_perp_stable",
    "hb_open_interest@bybit_perp_coin",
    "hb_open_interest@okx_perp_coin",
    "hb_open_interest@deribit_perp_stable",
]
SYMBOLS = None

BTC = "BTCUSDT"
ETH = "ETHUSDT"
EXCHANGES = ("binance_perp_stable", "bybit_perp_coin", "okx_perp_coin", "deribit_perp_stable")
VARIANT = "none"
DIFF = 3              # log-change horizon in bars
MIN_EXCHANGES = 3     # valid exchanges needed for the median G
WIN = 90              # regression / rank window (bars t-90..t-1)
MIN_VALID = 60        # minimum valid values in every window
BETA_WIN = 90         # beta window (bars t-89..t)
BETA_LO, BETA_HI = 0.5, 2.0
LAG_BARS = 7          # gecikmeli arm uses E[t-7], q[t-7]
MISSING_LIMIT = 5     # consecutive missing signal bars that flatten
GROSS = 1.0
ARMS = ("aday", "zayif", "gecikmeli", "fiyat")


def _open_interest(ctx: StrategyContext, n: int) -> dict:
    """O[(symbol, exchange)]: per-bar last valid OI close, NaN where the bar has no row."""
    out = {(s, v): np.full(n, np.nan) for s in (BTC, ETH) for v in EXCHANGES}
    rows = ctx.hyblock("hb_open_interest")
    if rows.empty:
        return out
    sym = rows["symbol"].to_numpy(dtype=object)
    exch = rows["exchange"].to_numpy(dtype=object)
    variant = rows["variant"].to_numpy(dtype=object)
    close = pd.to_numeric(rows["close"], errors="coerce").to_numpy(dtype="float64")
    ok = (variant == VARIANT) & np.isfinite(close) & (close > 0)
    for v in EXCHANGES:
        for s in (BTC, ETH):
            keep = ok & (exch == v) & (sym == s)
            if not keep.any():
                continue
            sub = rows.iloc[np.flatnonzero(keep)].assign(close=close[keep])
            wide = on_bars(ctx, sub, "close", "last")
            if s in wide.columns:
                out[(s, v)] = wide[s].to_numpy(dtype="float64")
    return out


def _log_change(values: np.ndarray, lag: int) -> np.ndarray:
    """ln(x[t]/x[t-lag]) using only the past; NaN if either end is missing."""
    n = len(values)
    out = np.full(n, np.nan)
    valid = np.isfinite(values) & (values > 0)
    logs = np.where(valid, np.log(np.where(valid, values, 1.0)), np.nan)
    if n > lag:
        out[lag:] = logs[lag:] - logs[:-lag]
    return out


def _median_across(columns: list) -> np.ndarray:
    stacked = np.column_stack(columns)
    count = np.isfinite(stacked).sum(axis=1)
    out = np.full(stacked.shape[0], np.nan)
    for t in np.flatnonzero(count >= MIN_EXCHANGES):
        vals = stacked[t][np.isfinite(stacked[t])]
        out[t] = float(np.median(vals))
    return out


def _residual(A: np.ndarray, m: np.ndarray) -> np.ndarray:
    n = len(A)
    E = np.full(n, np.nan)
    for t in range(n):
        if not (np.isfinite(A[t]) and np.isfinite(m[t])):
            continue
        lo = max(0, t - WIN)
        a_w, m_w = A[lo:t], m[lo:t]
        ok = np.isfinite(a_w) & np.isfinite(m_w)
        if ok.sum() < MIN_VALID:
            continue
        a_v, m_v = a_w[ok], m_w[ok]
        a_bar, m_bar = a_v.mean(), m_v.mean()
        var_m = float(((m_v - m_bar) ** 2).mean())
        if not (np.isfinite(var_m) and var_m > 0):
            continue
        b = float(((a_v - a_bar) * (m_v - m_bar)).mean()) / var_m
        a0 = a_bar - b * m_bar
        value = A[t] - a0 - b * m[t]
        if np.isfinite(value):
            E[t] = value
    return E


def _rank(values: np.ndarray) -> np.ndarray:
    """q[t] = (#less + #equal/2) / n over valid |values| of bars t-90..t-1 (n >= 60)."""
    x = np.abs(values)
    n = len(x)
    q = np.full(n, np.nan)
    for t in range(n):
        if not np.isfinite(x[t]):
            continue
        hist = x[max(0, t - WIN):t]
        hist = hist[np.isfinite(hist)]
        if len(hist) < MIN_VALID:
            continue
        less = int((hist < x[t]).sum())
        equal = int((hist == x[t]).sum())
        q[t] = (less + 0.5 * equal) / len(hist)
    return q


def _beta(c_btc: np.ndarray, c_eth: np.ndarray) -> np.ndarray:
    """Clipped ETH-on-BTC beta, carrying the last valid value; NaN before the first."""
    n = len(c_btc)

    def simple_returns(c):
        r = np.full(n, np.nan)
        valid = np.isfinite(c) & (c > 0)
        both = valid[1:] & valid[:-1]
        r[1:] = np.where(both, c[1:] / np.where(both, c[:-1], 1.0) - 1.0, np.nan)
        return r

    r_b, r_e = simple_returns(c_btc), simple_returns(c_eth)
    out = np.full(n, np.nan)
    last = np.nan
    for t in range(n):
        lo = max(0, t - BETA_WIN + 1)
        rb, re = r_b[lo:t + 1], r_e[lo:t + 1]
        ok = np.isfinite(rb) & np.isfinite(re)
        if ok.sum() >= MIN_VALID:
            rb_v, re_v = rb[ok], re[ok]
            var_b = float(((rb_v - rb_v.mean()) ** 2).mean())
            if np.isfinite(var_b) and var_b > 0:
                cov = float(((re_v - re_v.mean()) * (rb_v - rb_v.mean())).mean())
                beta = cov / var_b
                if np.isfinite(beta):
                    last = float(np.clip(beta, BETA_LO, BETA_HI))
        out[t] = last
    return out


def _lagged(values: np.ndarray, lag: int) -> np.ndarray:
    out = np.full(len(values), np.nan)
    if len(values) > lag:
        out[lag:] = values[:-lag]
    return out


def target_weights(ctx: StrategyContext, params: dict) -> pd.DataFrame:
    kol = params["kol"]
    if kol not in ARMS:
        raise ValueError(f"Unknown kol: {kol}")
    n = len(ctx.index)

    c_btc = pd.to_numeric(ctx.close[BTC], errors="coerce").to_numpy(dtype="float64")
    c_eth = pd.to_numeric(ctx.close[ETH], errors="coerce").to_numpy(dtype="float64")

    oi = _open_interest(ctx, n)
    G = {s: _median_across([_log_change(oi[(s, v)], DIFF) for v in EXCHANGES]) for s in (BTC, ETH)}
    A = (G[BTC] + G[ETH]) / 2.0
    m = (_log_change(c_btc, DIFF) + _log_change(c_eth, DIFF)) / 2.0
    E = _residual(A, m)
    q = _rank(E)
    qm = _rank(m)
    beta = _beta(c_btc, c_eth)

    if kol in ("aday", "zayif"):
        x_ser, r_ser = E, q
    elif kol == "gecikmeli":
        x_ser, r_ser = _lagged(E, LAG_BARS), _lagged(q, LAG_BARS)
    else:
        x_ser, r_ser = m, qm

    w_btc = np.zeros(n)
    w_eth = np.zeros(n)
    s = 0
    B = np.nan
    missing = 0
    for t in range(n):
        # (1) invalid leg price: flat at this close
        if not (np.isfinite(c_btc[t]) and c_btc[t] > 0 and np.isfinite(c_eth[t]) and c_eth[t] > 0):
            s = 0
            continue
        # (2)-(3) signal update
        x, r = x_ser[t], r_ser[t]
        if not (np.isfinite(x) and np.isfinite(r)):
            missing += 1
            if missing >= MISSING_LIMIT:
                s = 0
            new = s
        else:
            missing = 0
            cond = (r < 0.5) if kol == "zayif" else (r >= 0.5)
            new = int(np.sign(x)) if (cond and x != 0) else s
        # (4) direction change freezes the current beta
        if new != s:
            if np.isfinite(beta[t]):
                s = new
                B = beta[t]
        # (5) targets
        if s != 0:
            w_eth[t] = s * GROSS / (1.0 + B)
            w_btc[t] = -s * GROSS * B / (1.0 + B)

    out = pd.DataFrame(0.0, index=ctx.index, columns=list(ctx.symbols), dtype="float64")
    out[BTC] = w_btc
    out[ETH] = w_eth
    return out
