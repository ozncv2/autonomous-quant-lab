"""Premise check (research zone only): time-series funding extremes, market-hedged.

f8 = funding_rate * 8 / funding_interval_hours (per-8h equivalent) at each settlement.
fx = f8 - cross-sectional median of the latest known f8 of all symbols at that time.
Event: |fx| >= THR at a settlement. Direction: receive funding (long if fx < 0, short if fx > 0),
hedged with the equal-weight universe (symbol minus universe return).
Entry at the hourly open one hour after the settlement (harness timing on 1h bars), hold H hours.
Payoff = signed relative price return + signed relative funding collected inside the holding window.
Thresholds / horizons fixed before looking: THR 5/10/20 bps per 8h, H 24/72 hours.
Event averages only, de-duplicated per (symbol, holding period).
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
H = 3_600_000
opn = pd.read_parquet(C / "h_open.parquet.tmp")
F = pd.read_parquet(C / "funding_rows.parquet.tmp")
F["hts"] = (F.ts // H) * H  # settlement hour (ts is a few ms after the hour)
F["f8"] = F.funding_rate * 8 / F.funding_interval_hours
syms = list(opn.columns)
idx = opn.index

print("intervals:", F.groupby("symbol").funding_interval_hours.agg(lambda x: sorted(x.unique().tolist())).to_dict())
rate = F.pivot_table(index="hts", columns="symbol", values="funding_rate", aggfunc="last").reindex(idx)[syms]
f8 = F.pivot_table(index="hts", columns="symbol", values="f8", aggfunc="last").reindex(idx)[syms]
f8_last = f8.ffill()
med = f8_last.median(axis=1)
fx = f8.sub(med, axis=0)  # only at settlement hours
a = fx.abs() * 1e4
print("pooled |fx| bps/8h quantiles 50/90/99/99.9:", np.round(np.nanquantile(a.to_numpy(), [0.5, 0.9, 0.99, 0.999]), 2))
print("median of cross-sectional median f8 (bps):", round(float(med.median() * 1e4), 2))
for thr in (5, 10, 20, 50):
    neg = (fx * 1e4 <= -thr).sum()
    pos = (fx * 1e4 >= thr).sum()
    print(f"  THR {thr:2d}: neg {int(neg.sum()):5d} pos {int(pos.sum()):5d} | neg by sym {neg[neg > 0].to_dict()} | pos by sym {pos[pos > 0].to_dict()}")

O = opn.to_numpy()
R = rate.fillna(0.0).to_numpy()  # funding paid by longs at that hour
n = len(idx)
ts = idx.to_numpy()
day = ts // 86_400_000
month = pd.to_datetime(ts, unit="ms").to_period("M").astype(str).to_numpy()
edges = np.linspace(ts[0], ts[-1] + 1, 5)
sub = np.digitize(ts, edges[1:-1])
cumR = np.cumsum(R, axis=0)
FX = fx.to_numpy()


def tday(v, d):
    g = pd.Series(v).groupby(d).mean()
    return g.mean() / g.std(ddof=1) * np.sqrt(len(g)) if len(g) > 2 else np.nan


for thr in (5, 10, 20):
    print(f"\n================ THR {thr} bps per 8h (excess over universe median)")
    for h in (24, 72):
        rows = []
        for i, s in enumerate(syms):
            ev = np.flatnonzero(np.abs(FX[:, i]) * 1e4 >= thr)
            last, keep = -10**9, []
            for e in ev:
                if e - last >= h and e + 1 + h < n:
                    keep.append(e)
                    last = e
            if not keep:
                continue
            k = np.array(keep)
            sg = -np.sign(FX[k, i])  # long when funding is negative
            ret = O[k + 1 + h] / O[k + 1] - 1  # (events, symbols)
            mret = np.nanmean(ret, axis=1)
            # funding settlements in hours (k+1, k+1+h]: long pays rate
            fsym = cumR[k + 1 + h, i] - cumR[k + 1, i]
            fmkt = (cumR[k + 1 + h] - cumR[k + 1]).mean(axis=1)
            rows.append(pd.DataFrame({
                "sym": s, "t": k, "side": sg, "fx": FX[k, i] * 1e4,
                "px": sg * (ret[:, i] - mret) * 1e4, "raw": sg * ret[:, i] * 1e4,
                "fund": -sg * (fsym - fmkt) * 1e4, "fund_sym": -sg * fsym * 1e4,
                "day": day[k], "month": month[k], "sub": sub[k],
            }))
        E = pd.concat(rows, ignore_index=True).dropna(subset=["px"])
        E["tot"] = E.px + E.fund
        print(f"\n-- H={h}h n={len(E)} days={E.day.nunique()} long-share={float((E.side > 0).mean()):.2f} median|fx|={E.fx.abs().median():.1f}bp")
        for lab, e in (("all  ", E), ("long ", E[E.side > 0]), ("short", E[E.side < 0])):
            if len(e) < 5:
                continue
            print(f"   {lab} n={len(e):4d} hedged px {e.px.mean():+7.1f}bp (t_day {tday(e.px.to_numpy(), e.day.to_numpy()):+.2f}, med {e.px.median():+6.1f})"
                  f" | rel funding {e.fund.mean():+6.1f}bp (own {e.fund_sym.mean():+6.1f})"
                  f" | total {e.tot.mean():+7.1f}bp (t {tday(e.tot.to_numpy(), e.day.to_numpy()):+.2f}, hit {float((e.tot > 0).mean()):.2f}) | unhedged px {e.raw.mean():+7.1f}bp")
        g = E.groupby("sub").tot.agg(["mean", "count"])
        print("   sub-periods total mean bp (n):", " | ".join(f"{k}: {v['mean']:+.1f} ({int(v['count'])})" for k, v in g.iterrows()))
        mm = E.groupby("month").tot.sum()
        print(f"   sum {E.tot.sum():+.0f}bp; best month {mm.idxmax()} {mm.max():+.0f}bp; ex-best mean {(E.tot.sum() - mm.max()) / max(len(E) - int((E.month == mm.idxmax()).sum()), 1):+.1f}bp; months>0 {int((mm > 0).sum())}/{len(mm)}")
        top = E.groupby("sym").tot.agg(["mean", "count"]).sort_values("count", ascending=False).head(10)
        print("   by symbol:", " | ".join(f"{k} {v['mean']:+.0f}bp ({int(v['count'])})" for k, v in top.iterrows()))
