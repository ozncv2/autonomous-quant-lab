"""Premise check 2 (research zone only): market-relative continuation after a 20-day closing breakout
that comes with an open-interest build-up. Same construct as explore_breakout.py (4h bars, N = 120),
one fixed OI rule: oi[t] / oi[t-120] - 1 >= 0.05 (round number next to the event median seen there).
Looks only at robustness of the market-relative event average (sub-periods, sides, best month,
symbols, one-bar delay) and at event frequency. No PnL simulation, no parameter sweep.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
hc, ho, hoi = rd("close"), rd("open"), rd("oi")
hours = hc.index.to_numpy() // 3_600_000
close = hc[hours % 4 == 3].copy()
close.index = close.index - 3 * 3_600_000
opn = ho[hours % 4 == 0].copy()
oi = hoi[hours % 4 == 3].copy()
oi.index = oi.index - 3 * 3_600_000
idx = close.index.intersection(opn.index)
close, opn, oi = close.loc[idx], opn.loc[idx], oi.loc[idx]
syms = list(close.columns)
ts = idx.to_numpy()
n = len(ts)
N, OI_MIN = 120, 0.05

hi = close.rolling(N, min_periods=N).max().shift(1)
lo = close.rolling(N, min_periods=N).min().shift(1)
doi = (oi / oi.shift(N) - 1).to_numpy()
up = (close > hi).to_numpy()
dn = (close < lo).to_numpy()
O = opn.to_numpy()
week = ts // (7 * 86_400_000)
month = pd.to_datetime(ts, unit="ms").to_period("M").astype(str).to_numpy()
edges = np.linspace(ts[0], ts[-1] + 1, 5)
sub = np.digitize(ts, edges[1:-1])
print("share of breakout bars with finite doi:", round(float(np.isfinite(doi[up | dn]).mean()), 3),
      "| share with doi >= 5%:", round(float((doi[up | dn] >= OI_MIN).mean()), 3))


def tclu(v, g):
    m = pd.Series(v).groupby(g).mean()
    return m.mean() / m.std(ddof=1) * np.sqrt(len(m)) if len(m) > 2 else np.nan


for h in (30, 60):
    fw = np.full_like(O, np.nan)
    fw[: n - 1 - h] = O[1 + h:] / O[1: n - h] - 1
    fwd = np.full_like(O, np.nan)
    fwd[: n - 2 - h] = O[2 + h:] / O[2: n - h] - 1
    with np.errstate(all="ignore"):
        mk, mkd = np.nanmean(fw, axis=1), np.nanmean(fwd, axis=1)
    for name, cond in (("OI build >= 5%", doi >= OI_MIN), ("OI build <  5%", doi < OI_MIN)):
        rows = []
        for i, s in enumerate(syms):
            for side, flag in ((1, up[:, i] & cond[:, i]), (-1, dn[:, i] & cond[:, i])):
                last, keep = -10**9, []
                for e in np.flatnonzero(flag):
                    if e - last >= h:
                        keep.append(e)
                        last = e
                if keep:
                    k = np.array(keep)
                    rows.append(pd.DataFrame({
                        "sym": s, "side": side, "t": k, "rx": side * (fw[k, i] - mk[k]) * 1e4,
                        "rxd": side * (fwd[k, i] - mkd[k]) * 1e4, "raw": side * fw[k, i] * 1e4,
                        "week": week[k], "month": month[k], "sub": sub[k]}))
        E = pd.concat(rows, ignore_index=True).dropna(subset=["rx", "rxd"])
        mm = E.groupby("month").rx.sum()
        exb = (E.rx.sum() - mm.max()) / max(len(E) - int((E.month == mm.idxmax()).sum()), 1)
        print(f"\n=== h={h} bars, {name}: n={len(E)} ({len(E) / 22:.1f}/month) weeks={E.week.nunique()} long-share={float((E.side > 0).mean()):.2f}")
        print(f"   mkt-rel signed {E.rx.mean():+.0f}bp (t_week {tclu(E.rx.to_numpy(), E.week.to_numpy()):+.2f}, med {E.rx.median():+.0f}, hit {float((E.rx > 0).mean()):.2f}, sd {E.rx.std():.0f})"
              f" | delayed {E.rxd.mean():+.0f}bp (t {tclu(E.rxd.to_numpy(), E.week.to_numpy()):+.2f}) | ex-best-month ({mm.idxmax()}) mean {exb:+.0f}bp | months>0 {int((mm > 0).sum())}/{len(mm)}")
        for side, lab in ((1, "LONG "), (-1, "SHORT")):
            e = E[E.side == side]
            g = e.groupby("sub").rx.agg(["mean", "count"])
            print(f"   {lab} n={len(e)} mkt-rel {e.rx.mean():+.0f}bp (t {tclu(e.rx.to_numpy(), e.week.to_numpy()):+.2f}) raw {e.raw.mean():+.0f}bp | sub-periods:",
                  " | ".join(f"{k}: {v['mean']:+.0f} ({int(v['count'])})" for k, v in g.iterrows()))
        g = E.groupby("sub").rx.agg(["mean", "count"])
        print("   both sides by sub-period:", " | ".join(f"{k}: {v['mean']:+.0f} ({int(v['count'])})" for k, v in g.iterrows()))
        g = E.groupby("sym").rx.agg(["mean", "count"])
        print(f"   symbols with positive mean {int((g['mean'] > 0).sum())}/{len(g)}:", " ".join(f"{k[:-4]}{v['mean']:+.0f}({int(v['count'])})" for k, v in g.iterrows()))
        big = E.groupby("sym").rx.sum().sort_values()
        print(f"   total {E.rx.sum():+.0f}bp; without best symbol ({big.index[-1]}) mean {(E.rx.sum() - big.iloc[-1]) / (len(E) - int((E.sym == big.index[-1]).sum())):+.0f}bp")
