"""Premise check (research zone only): do 20-day closing breakouts on 4h bars continue, on BOTH sides,
and does an open-interest build-up inside the range matter?

Fixed before looking: 4h bars, N = 120 bars (20 days). Up event: close > max of the previous 120 closes;
down event: close < min of the previous 120 closes. Trade direction = breakout direction.
Forward return from the next 4h open over h = 30 / 60 / 120 bars (5 / 10 / 20 days), signed.
De-duplicated per (symbol, side, holding period). OI build = oi[t] / oi[t-120] - 1 (contracts),
split at the event-sample median. Compared with the unconditional drift of the same symbols.
Event averages only; no strategy simulation.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
hc, ho, hoi = rd("close"), rd("open"), rd("oi")
H4 = 4 * 3_600_000
is_end = (hc.index.to_numpy() // 3_600_000) % 4 == 3
is_start = (hc.index.to_numpy() // 3_600_000) % 4 == 0
close = hc[is_end].copy()
close.index = close.index - 3 * 3_600_000
opn = ho[is_start].copy()
oi = hoi[is_end].copy()
oi.index = oi.index - 3 * 3_600_000
idx = close.index.intersection(opn.index)
close, opn, oi = close.loc[idx], opn.loc[idx], oi.loc[idx]
syms = list(close.columns)
ts = idx.to_numpy()
n = len(ts)
N = 120
HS = [30, 60, 120]

hi = close.rolling(N, min_periods=N).max().shift(1)
lo = close.rolling(N, min_periods=N).min().shift(1)
up = (close > hi).to_numpy()
dn = (close < lo).to_numpy()
doi = (oi / oi.shift(N) - 1).to_numpy()
O = opn.to_numpy()
week = ts // (7 * 86_400_000)
month = pd.to_datetime(ts, unit="ms").to_period("M").astype(str).to_numpy()
edges = np.linspace(ts[0], ts[-1] + 1, 5)
sub = np.digitize(ts, edges[1:-1])
print("4h bars:", n, "| up-event bars per symbol (mean):", up.sum(axis=0).mean().round(1), "| down:", dn.sum(axis=0).mean().round(1))


def tclu(v, g):
    m = pd.Series(v).groupby(g).mean()
    return m.mean() / m.std(ddof=1) * np.sqrt(len(m)) if len(m) > 2 else np.nan


for h in HS:
    fw = np.full_like(O, np.nan)
    fw[: n - 1 - h] = O[1 + h:] / O[1: n - h] - 1
    fwd = np.full_like(O, np.nan)  # one bar later
    fwd[: n - 2 - h] = O[2 + h:] / O[2: n - h] - 1
    mk = np.nanmean(fw, axis=1)
    uncond = np.nanmean(fw)
    rows = []
    for i, s in enumerate(syms):
        for side, flag in ((1, up[:, i]), (-1, dn[:, i])):
            last, keep = -10**9, []
            for e in np.flatnonzero(flag):
                if e - last >= h:
                    keep.append(e)
                    last = e
            if not keep:
                continue
            k = np.array(keep)
            rows.append(pd.DataFrame({
                "sym": s, "side": side, "t": k, "r": side * fw[k, i] * 1e4, "rx": side * (fw[k, i] - mk[k]) * 1e4,
                "rd": side * fwd[k, i] * 1e4, "doi": doi[k, i], "week": week[k], "month": month[k], "sub": sub[k],
            }))
    E = pd.concat(rows, ignore_index=True).dropna(subset=["r", "rd"])
    print(f"\n================ h={h} bars ({h // 6} days)  events={len(E)} weeks={E.week.nunique()}  unconditional drift {uncond * 1e4:+.0f}bp")
    med = E.doi.median()
    groups = [("all        ", E), ("LONG  (up) ", E[E.side > 0]), ("SHORT (dn) ", E[E.side < 0]),
              (f"OI build > median ({med:+.1%})", E[E.doi > med]), ("OI build <= median", E[E.doi <= med]),
              ("LONG  & OI>med", E[(E.side > 0) & (E.doi > med)]), ("LONG  & OI<=med", E[(E.side > 0) & (E.doi <= med)]),
              ("SHORT & OI>med", E[(E.side < 0) & (E.doi > med)]), ("SHORT & OI<=med", E[(E.side < 0) & (E.doi <= med)])]
    for lab, e in groups:
        if len(e) < 8:
            continue
        mm = e.groupby("month").r.sum()
        print(f"  {lab:28s} n={len(e):4d} signed raw {e.r.mean():+7.0f}bp (t_week {tclu(e.r.to_numpy(), e.week.to_numpy()):+.2f}, med {e.r.median():+6.0f}, hit {float((e.r > 0).mean()):.2f})"
              f" | mkt-rel {e.rx.mean():+6.0f}bp (t {tclu(e.rx.to_numpy(), e.week.to_numpy()):+.2f}) | delayed {e.rd.mean():+7.0f}bp"
              f" | ex-best-month mean {(e.r.sum() - mm.max()) / max(len(e) - int((e.month == mm.idxmax()).sum()), 1):+6.0f}bp | months>0 {int((mm > 0).sum())}/{len(mm)}")
    for side, lab in ((1, "LONG "), (-1, "SHORT")):
        g = E[E.side == side].groupby("sub").r.agg(["mean", "count"])
        print(f"  sub-periods {lab}:", " | ".join(f"{k}: {v['mean']:+.0f}bp ({int(v['count'])})" for k, v in g.iterrows()))
    g = E.groupby("sym").r.agg(["mean", "count"])
    print(f"  symbols with positive mean: {int((g['mean'] > 0).sum())}/{len(g)}; worst {g['mean'].idxmin()} {g['mean'].min():+.0f}bp, best {g['mean'].idxmax()} {g['mean'].max():+.0f}bp")
