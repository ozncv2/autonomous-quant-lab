"""Premise check (research zone only): does a trade-vs-mark dislocation at a 15m close revert?

dev = trade close / mark close - 1 at the last minute of a 15m bar.
Event: |dev| >= THR. Trade direction = -sign(dev) (perp below mark -> long).
Forward return from the next minute's open (harness fill) over H minutes; also with one 15m bar delay.
Thresholds and horizons were fixed before looking: THR 15/30/50 bps, H 15/60/240/960 minutes.
No strategy simulation: event averages only, de-duplicated per (symbol, holding period).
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
D = dev.to_numpy().astype("float64")
n = len(ts)

# ---- 1) distribution of dev
a = np.abs(D) * 1e4
print("pooled |dev| bps quantiles 50/90/99/99.9/99.99:", np.round(np.nanquantile(a, [0.5, 0.9, 0.99, 0.999, 0.9999]), 2))
print("mean signed dev bps per symbol:", {s: round(float(np.nanmean(D[:, i]) * 1e4), 2) for i, s in enumerate(syms)})
bar_end = (ts // 60_000) % 15 == 14
print("15m closes:", int(bar_end.sum()))
for thr in (10, 15, 20, 30, 50, 100):
    cnt = (a[bar_end] >= thr).sum(axis=0)
    print(f"  |dev|>={thr:3d}bp at 15m closes: total {int(cnt.sum()):6d}  per symbol {dict(zip(syms, cnt.tolist()))}")
x = pd.DataFrame(D[:, :4], columns=syms[:4])
print("autocorr of dev (BTC, ETH, ZEC, SOL) lags 1/5/15/60 min:",
      {s: [round(x[s].autocorr(l), 3) for l in (1, 5, 15, 60)] for s in x.columns})

# ---- 2) event study
HS = [15, 60, 240, 960]
DELAY = 15


def fwd(h, delay):
    out = np.full_like(O, np.nan)
    a0, a1 = 1 + delay, 1 + delay + h
    out[: n - a1] = O[a1:] / O[a0: n - h] - 1
    return out


F = {(h, d): fwd(h, d) for h in HS for d in (0, DELAY)}
day = ts // 86_400_000
month = pd.to_datetime(ts, unit="ms").to_period("M").astype(str).to_numpy()
edges = np.linspace(ts[0], ts[-1] + 1, 5)
sub = np.digitize(ts, edges[1:-1])


def tday(v, d):
    g = pd.Series(v).groupby(d).mean()
    return g.mean() / g.std(ddof=1) * np.sqrt(len(g)) if len(g) > 2 else np.nan


for thr in (15, 30, 50):
    print(f"\n================ THR {thr} bps")
    for h in HS:
        rows = []
        for i, s in enumerate(syms):
            ev = np.flatnonzero(bar_end & (a[:, i] >= thr))
            last = -10**9
            keep = []
            for e in ev:  # de-duplicate: one event per holding period per symbol
                if e - last >= h:
                    keep.append(e)
                    last = e
            keep = np.array(keep, dtype=int)
            if len(keep) == 0:
                continue
            sg = -np.sign(D[keep, i])
            mk = np.nanmean(F[(h, 0)][keep], axis=1)
            mkd = np.nanmean(F[(h, DELAY)][keep], axis=1)
            rows.append(pd.DataFrame({
                "sym": s, "t": keep, "side": sg, "dev": D[keep, i] * 1e4,
                "r": sg * F[(h, 0)][keep, i] * 1e4, "rx": sg * (F[(h, 0)][keep, i] - mk) * 1e4,
                "rd": sg * F[(h, DELAY)][keep, i] * 1e4, "rxd": sg * (F[(h, DELAY)][keep, i] - mkd) * 1e4,
                "day": day[keep], "month": month[keep], "sub": sub[keep],
            }))
        E = pd.concat(rows, ignore_index=True).dropna(subset=["r", "rd"])
        print(f"\n-- H={h}m  n={len(E)} days={E.day.nunique()} long-share={float((E.side > 0).mean()):.2f} median|dev|={E.dev.abs().median():.1f}bp")
        for lab, e in (("all  ", E), ("long ", E[E.side > 0]), ("short", E[E.side < 0])):
            if len(e) < 5:
                continue
            print(f"   {lab} n={len(e):5d} raw {e.r.mean():+7.1f}bp (t_day {tday(e.r.to_numpy(), e.day.to_numpy()):+.2f}, med {e.r.median():+6.1f}, hit {float((e.r > 0).mean()):.2f})"
                  f" | mkt-rel {e.rx.mean():+7.1f}bp (t {tday(e.rx.to_numpy(), e.day.to_numpy()):+.2f})"
                  f" | delayed raw {e.rd.mean():+7.1f}bp (t {tday(e.rd.to_numpy(), e.day.to_numpy()):+.2f}) mkt-rel {e.rxd.mean():+7.1f}bp")
        g = E.groupby("sub").r.agg(["mean", "count"])
        print("   sub-periods raw mean bp (n):", " | ".join(f"{k}: {v['mean']:+.1f} ({int(v['count'])})" for k, v in g.iterrows()))
        mm = E.groupby("month").r.sum()
        print(f"   sum of r {E.r.sum():+.0f}bp; best month {mm.idxmax()} {mm.max():+.0f}bp; ex-best mean {(E.r.sum() - mm.max()) / max(len(E) - int((E.month == mm.idxmax()).sum()), 1):+.1f}bp; months>0 {int((mm > 0).sum())}/{len(mm)}")
        top = E.groupby("sym").r.agg(["mean", "count"]).sort_values("count", ascending=False).head(8)
        print("   top symbols by n:", " | ".join(f"{k} {v['mean']:+.0f}bp ({int(v['count'])})" for k, v in top.iterrows()))
