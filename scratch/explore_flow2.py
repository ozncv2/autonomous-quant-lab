"""Premise check 2 (research zone only): robustness of the one relation found in explore_flow.py.

Signal S = z(I) - z(R): taker-flow imbalance in excess of the same-window price move (cross-sectional z-scores).
The first script showed rank IC of -S with later relative returns of -0.07/-0.08 (t about -4), i.e. S predicts
positively: the opposite of the absorption hypothesis written there. This script only checks whether that
relation is stable; it does not search for a better form. Fixed: formation F in {24, 72} h, forward 72 h.
  a) rank-weighted dollar-neutral spread (gross 1) instead of top5-bottom5; quarters, best month, phase of the grid
  b) forward day 1 / 2 / 3 separately, and entry delayed by 4 h and 24 h
  c) symbol contributions; without BTC; I measured against the symbol's own trailing 30-day mean
  d) weight turnover -> cost estimate at 7 bps per unit traded
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn, vol, tb = rd("close"), rd("open"), rd("volume"), rd("taker_buy_volume")
hours = close.index.to_numpy() // 3_600_000
day_end = hours % 24 == 23
syms = list(close.columns)


def z(df):
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1, ddof=1), axis=0)


def rank_w(sig):  # dollar-neutral rank weights, gross 1; needs >= 12 valid symbols
    r = sig.rank(axis=1)
    cnt = sig.notna().sum(axis=1)
    w = r.sub(r.mean(axis=1), axis=0)
    w = w.div(w.abs().sum(axis=1), axis=0)
    return w.where(cnt >= 12, np.nan)


def rel_fwd(start, hold):  # relative return from open[t+1+start] over `hold` hours
    f = opn.shift(-1 - start - hold) / opn.shift(-1 - start) - 1
    return f


def tt(v):
    v = v[np.isfinite(v)]
    return v.mean() / v.std(ddof=1) * np.sqrt(len(v))


def line(pnl, label, per_year):
    v = pnl.dropna()
    q = len(v) // 4
    months = pd.to_datetime(v.index, unit="ms").to_period("M").astype(str)
    mm = v.groupby(months).sum()
    print(f"  {label:44s} n={len(v)} mean {v.mean() * 1e4:+6.1f}bp sd {v.std() * 1e4:4.0f} t {tt(v.to_numpy()):+.2f} gross-Sharpe {v.mean() / v.std() * np.sqrt(per_year):+.2f}"
          f" | quarters {' '.join(f'{v.iloc[i * q:(i + 1) * q].mean() * 1e4:+.0f}' for i in range(4))}"
          f" | months>0 {int((mm > 0).sum())}/{len(mm)} | ex-best-month mean {(v.sum() - mm.max()) / (len(v) - int((months == mm.idxmax()).sum())) * 1e4:+.1f}bp")


for F in (24, 72):
    V = vol.rolling(F).sum()
    I = (2 * tb.rolling(F).sum() - V) / V
    R = close / close.shift(F) - 1
    S = (z(I) - z(R))[day_end]
    I_own = I - I.rolling(720, min_periods=360).mean().shift(F)
    S_own = (z(I_own) - z(R))[day_end]
    S_noBTC = (z(I.drop(columns="BTCUSDT")) - z(R.drop(columns="BTCUSDT")))[day_end]
    print(f"\n=========== formation F={F}h, hold 72h, rank-weighted, gross 1 (0.5 long / 0.5 short)")
    f72 = rel_fwd(0, 72)[day_end]
    W = rank_w(S)
    for ph in range(3):
        sel = S.index[ph::3]
        pnl = (W.loc[sel] * f72.loc[sel]).sum(axis=1, min_count=12)
        line(pnl, f"a) phase {ph}", 122)
    sel = S.index[::3]
    for d in range(3):
        fd = rel_fwd(24 * d, 24)[day_end]
        line((W.loc[sel] * fd.loc[sel]).sum(axis=1, min_count=12), f"b) forward day {d + 1} only (phase 0)", 122)
    for delay in (4, 24):
        fd = rel_fwd(delay, 72)[day_end]
        line((W.loc[sel] * fd.loc[sel]).sum(axis=1, min_count=12), f"b) entry delayed {delay}h, hold 72h", 122)
    line((rank_w(S_own).loc[sel] * f72.loc[sel]).sum(axis=1, min_count=12), "c) I minus own trailing 30d mean", 122)
    line((rank_w(S_noBTC).loc[sel] * f72.drop(columns="BTCUSDT").loc[sel]).sum(axis=1, min_count=12), "c) without BTC", 122)
    line((rank_w(z(I)[day_end]).loc[sel] * f72.loc[sel]).sum(axis=1, min_count=12), "c) flow part only  z(I)", 122)
    line((rank_w(-z(R)[day_end]).loc[sel] * f72.loc[sel]).sum(axis=1, min_count=12), "c) price part only -z(R)", 122)
    contrib = (W.loc[sel] * f72.loc[sel]).sum()
    tot = contrib.sum()
    print("  c) symbol contributions (share of total):", " ".join(f"{k[:-4]}{v / tot:+.2f}" for k, v in contrib.sort_values(ascending=False).items()))
    print(f"     positive symbols {int((contrib > 0).sum())}/{len(contrib)}; total without best symbol {(tot - contrib.max()) / tot:.2f} of total")
    Wp = W.loc[sel]
    tov = (Wp - Wp.shift(1)).abs().sum(axis=1).iloc[1:]
    pnl0 = (W.loc[sel] * f72.loc[sel]).sum(axis=1, min_count=12)
    print(f"  d) weight turnover per rebalance {tov.mean():.2f} of gross 1 -> cost {tov.mean() * 7:.1f}bp per 72h vs gross mean {pnl0.mean() * 1e4:+.1f}bp; mean |S| {S.abs().mean().mean():.2f}")
