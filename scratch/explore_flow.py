"""Premise check (research zone only): cross-sectional taker-flow imbalance vs later relative returns.

Fixed before looking. Sampled once a day at 00:00 UTC (non-overlapping days), 20 symbols.
  I  = (2 * taker_buy_volume - volume) / volume summed over the last F hours   (taker imbalance)
  R  = close / close[F hours ago] - 1                                           (same-window return)
  D  = z(R) - z(I)   cross-sectional z-scores (price did better than the aggressive flow implies)
Hypothesis: D > 0 means hidden passive buying (absorption of taker selling) -> relative outperformance.
Forward relative return (symbol minus universe mean) from the next hourly open over 24h / 72h.
F in {24, 72}. Reports rank IC, top5-bottom5 spread and sub-period stability. No strategy simulation.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn, vol, tb = rd("close"), rd("open"), rd("volume"), rd("taker_buy_volume")
hours = close.index.to_numpy() // 3_600_000
day_end = hours % 24 == 23  # bar 23:00-24:00 closes at 00:00 UTC


def z(df):
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1, ddof=1), axis=0)


def stats(sig, fwd, label):
    ics, ls, tov, prev = [], [], [], None
    for t in sig.index:
        s, f = sig.loc[t], fwd.loc[t]
        ok = s.notna() & f.notna()
        if ok.sum() < 12:
            continue
        s, f = s[ok], f[ok]
        ics.append(s.rank().corr(f.rank()))
        order = s.sort_values().index
        ls.append(f[order[-5:]].mean() - f[order[:5]].mean())
        cur = set(order[-5:]) | {"-" + x for x in order[:5]}
        if prev is not None:
            tov.append(1 - len(cur & prev) / 10)
        prev = cur
    ics, ls = np.array(ics), np.array(ls)
    q = len(ls) // 4
    t = lambda v: v.mean() / v.std(ddof=1) * np.sqrt(len(v))
    print(f"  {label:34s} n={len(ics)} IC {ics.mean():+.3f} (t {t(ics):+.2f}) | top5-bot5 {ls.mean() * 1e4:+6.1f}bp (t {t(ls):+.2f}, sd {ls.std() * 1e4:.0f})"
          f" | quarters {' '.join(f'{ls[i * q:(i + 1) * q].mean() * 1e4:+.0f}' for i in range(4))} | basket turnover/day {np.mean(tov):.2f}")


for F in (24, 72):
    I = (2 * tb.rolling(F).sum() - vol.rolling(F).sum()) / vol.rolling(F).sum()
    R = close / close.shift(F) - 1
    zi, zr = z(I[day_end]), z(R[day_end])
    D = zr - zi
    print(f"\n=== formation F={F}h | mean cross-sectional corr(zR, zI): {zr.corrwith(zi, axis=1).mean():+.2f} | mean I {float(np.nanmean(I.to_numpy())):+.4f}, cross-sectional sd of I {float(I[day_end].std(axis=1).mean()):.4f}")
    for Hh in (24, 72):
        f = opn.shift(-1 - Hh) / opn.shift(-1) - 1
        f = f.sub(f.mean(axis=1), axis=0)[day_end]
        if Hh == 72:  # non-overlapping: every third day
            sel = f.index[::3]
            f, zi2, zr2, D2 = f.loc[sel], zi.loc[sel], zr.loc[sel], D.loc[sel]
        else:
            zi2, zr2, D2 = zi, zr, D
        print(f" forward {Hh}h:")
        stats(zi2, f, "I  taker imbalance")
        stats(zr2, f, "R  past relative return")
        stats(D2, f, "D  = zR - zI (absorption)")
