"""Premise check 2 for the basis idea (research zone only): the one pattern left from explore_basis.py.

Perp trade close below the mark close at a 15m bar close by >= THR (dev <= -THR): market-relative return of
that symbol (symbol minus equal-weight universe) from the next minute's open over 60 / 240 minutes.
Mirror: dev >= +THR (signed so that convergence is positive). THR 30 and 50 bps, as fixed in the first script.
Asks only whether the long-side relative rebound is stable: days, sub-periods, best month / best day, symbols,
one-bar (15 min) delay. De-duplicated per (symbol, holding period). No PnL simulation.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
opn = pd.read_parquet(C / "m_open.parquet.tmp")
dev = pd.read_parquet(C / "m_dev.parquet.tmp")
ts = opn.index.to_numpy()
syms = list(opn.columns)
O = opn.to_numpy()
D = dev.to_numpy().astype("float64") * 1e4
n = len(ts)
bar_end = (ts // 60_000) % 15 == 14
day = ts // 86_400_000
month = pd.to_datetime(ts, unit="ms").to_period("M").astype(str).to_numpy()
edges = np.linspace(ts[0], ts[-1] + 1, 5)
sub = np.digitize(ts, edges[1:-1])


def fwd(h, delay):
    out = np.full_like(O, np.nan)
    a0, a1 = 1 + delay, 1 + delay + h
    out[: n - a1] = O[a1:] / O[a0: n - h] - 1
    return out


def tday(v, d):
    g = pd.Series(v).groupby(d).mean()
    return g.mean() / g.std(ddof=1) * np.sqrt(len(g)) if len(g) > 2 else np.nan


for h in (60, 240):
    F0, F1 = fwd(h, 0), fwd(h, 15)
    with np.errstate(all="ignore"):
        M0, M1 = np.nanmean(F0, axis=1), np.nanmean(F1, axis=1)
    for thr in (30, 50):
        for side, lab in ((1, "PERP BELOW MARK (long)"), (-1, "MIRROR perp above mark (short)")):
            rows = []
            for i, s in enumerate(syms):
                flag = bar_end & ((D[:, i] <= -thr) if side == 1 else (D[:, i] >= thr))
                last, keep = -10**9, []
                for e in np.flatnonzero(flag):
                    if e - last >= h:
                        keep.append(e)
                        last = e
                if keep:
                    k = np.array(keep)
                    rows.append(pd.DataFrame({"sym": s, "rx": side * (F0[k, i] - M0[k]) * 1e4, "rxd": side * (F1[k, i] - M1[k]) * 1e4,
                                              "raw": side * F0[k, i] * 1e4, "mk": M0[k] * 1e4, "day": day[k], "month": month[k], "sub": sub[k], "t": k}))
            E = pd.concat(rows, ignore_index=True).dropna(subset=["rx", "rxd"])
            mm = E.groupby("month").rx.sum()
            dd = E.groupby("day").rx.sum()
            exm = (E.rx.sum() - mm.max()) / max(len(E) - int((E.month == mm.idxmax()).sum()), 1)
            exd = (E.rx.sum() - dd.nlargest(3).sum()) / max(len(E) - int(E.day.isin(dd.nlargest(3).index).sum()), 1)
            per_bar = E.groupby("t").size()
            g = E.groupby("sub").rx.agg(["mean", "count"])
            sy = E.groupby("sym").rx.agg(["mean", "count"])
            print(f"\n=== H={h}m THR={thr}bp {lab}: n={len(E)} days={E.day.nunique()} months={E.month.nunique()} distinct bars={len(per_bar)} (max symbols in one bar {int(per_bar.max())})")
            print(f"   mkt-rel mean {E.rx.mean():+.0f}bp median {E.rx.median():+.0f} hit {float((E.rx > 0).mean()):.2f} sd {E.rx.std():.0f} t_day {tday(E.rx.to_numpy(), E.day.to_numpy()):+.2f}"
                  f" | delayed 15m {E.rxd.mean():+.0f}bp (median {E.rxd.median():+.0f}) | raw {E.raw.mean():+.0f}bp | market after event {E.mk.mean():+.0f}bp")
            print(f"   sub-periods: {' | '.join(f'{k}: {v['mean']:+.0f} ({int(v['count'])})' for k, v in g.iterrows())} | ex-best-month ({mm.idxmax()}) {exm:+.0f}bp | ex-3-best-days {exd:+.0f}bp | months>0 {int((mm > 0).sum())}/{len(mm)} | days>0 {int((dd > 0).sum())}/{len(dd)}")
            print(f"   symbols>0 {int((sy['mean'] > 0).sum())}/{len(sy)}: {' '.join(f'{k[:-4]}{v['mean']:+.0f}({int(v['count'])})' for k, v in sy.sort_values('count', ascending=False).iterrows())}")
