"""Premise check (research zone only): cross-sectional funding carry.

Daily at 00:00 UTC: f3 = mean daily funding paid by longs over the settlements of the last 72h.
Question: is the funding spread across symbols large and persistent, and is it erased (or helped)
by the price return that follows? Quintile means and rank IC, by sub-period. No cost model, no
parameter sweep: relation only.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
D = 86_400_000
opn = pd.read_parquet(C / "h_open.parquet.tmp")
F = pd.read_parquet(C / "funding_rows.parquet.tmp")

d_open = opn[(opn.index % D) == 0]
days = d_open.index
# daily funding sum per symbol: settlements with ts in [day, day + 1d)
F["day"] = F.ts // D * D
fday = F.pivot_table(index="day", columns="symbol", values="funding_rate", aggfunc="sum").reindex(days)[d_open.columns]
print("mean daily funding by symbol (bps/day):\n", (fday.mean() * 1e4).round(2).to_string())
print("share of settlements with |rate| == 0.0001:", float((F.funding_rate.round(8) == 0.0001).mean()))

# signal known at day open: mean daily funding of the previous 3 full days
f3 = fday.rolling(3, min_periods=3).mean().shift(1).where(d_open.notna())
HS = [1, 3, 7]
fp = {h: d_open.shift(-h) / d_open - 1 for h in HS}                      # price, open to open
ff = {h: fday.rolling(h, min_periods=h).sum().shift(-(h - 1)) for h in HS}  # funding paid by longs over the hold

valid = f3.notna().sum(axis=1) >= 16
f3 = f3[valid]
print("days used:", len(f3))
rank = f3.rank(axis=1, method="first")
n = f3.notna().sum(axis=1)
q = np.ceil(rank.div(n, axis=0) * 5).clip(1, 5)

print("\nx-sectional dispersion of f3 (bps/day): mean of row std =", round(float(f3.std(axis=1).mean() * 1e4), 2),
      " Q5-Q1 spread median =", round(float((f3.where(q == 5).mean(axis=1) - f3.where(q == 1).mean(axis=1)).median() * 1e4), 2),
      " mean =", round(float((f3.where(q == 5).mean(axis=1) - f3.where(q == 1).mean(axis=1)).mean() * 1e4), 2))
# persistence of the signal rank
print("rank autocorr of f3 at 1d/3d/7d:",
      [round(float(f3.rank(axis=1).corrwith(f3.shift(k).rank(axis=1), axis=1).mean()), 3) for k in (1, 3, 7)])

edges = np.linspace(f3.index.min(), f3.index.max() + 1, 5)
sub = pd.Series(np.digitize(f3.index, edges[1:-1]), index=f3.index)

for h in HS:
    p, f = fp[h].reindex(f3.index), ff[h].reindex(f3.index)
    print(f"\n--- horizon {h}d: quintile means in bps (Q1 = lowest funding)")
    print("  signal f3   :", [round(float(f3.where(q == k).mean(axis=1).mean() * 1e4), 2) for k in range(1, 6)])
    print("  fwd price   :", [round(float(p.where(q == k).mean(axis=1).mean() * 1e4), 1) for k in range(1, 6)])
    print("  fwd funding :", [round(float(f.where(q == k).mean(axis=1).mean() * 1e4), 2) for k in range(1, 6)])
    ls_price = p.where(q == 1).mean(axis=1) - p.where(q == 5).mean(axis=1)
    ls_fund = f.where(q == 5).mean(axis=1) - f.where(q == 1).mean(axis=1)
    tot = ls_price + ls_fund
    ic = (-f3).rank(axis=1).corrwith(p.rank(axis=1), axis=1)
    print(f"  long Q1 / short Q5: price {ls_price.mean() * 1e4:+.1f}bp + funding {ls_fund.mean() * 1e4:+.1f}bp "
          f"= {tot.mean() * 1e4:+.1f}bp per {h}d; std {tot.std() * 1e4:.0f}bp; "
          f"t(non-overlap approx)={tot.mean() / tot.std() * np.sqrt(len(tot.dropna()) / h):+.2f}; mean IC(-f3, price)={ic.mean():+.3f}")
    for sp in range(4):
        m = sub == sp
        print(f"    sub{sp}: price {ls_price[m].mean() * 1e4:+7.1f}  funding {ls_fund[m].mean() * 1e4:+6.1f}  "
              f"total {tot[m].mean() * 1e4:+7.1f}  IC {ic[m].mean():+.3f}  days {int(m.sum())}")
