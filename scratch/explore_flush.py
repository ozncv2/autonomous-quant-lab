"""Premise check (research zone only): market-wide flush hours and the universe return that follows.

Flush hour = at least 5 of the symbols have a 1h return <= -3 trailing-7d sigmas (declared before
looking; not swept). Looks at: graded relation with breadth, the OI / taker-flow split (is the
liquidation proxy informative?), the distribution of forward returns, clustering, the mirror case.
No equity curve, no costs, no parameter search.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn, oi, vol, tbv = rd("close"), rd("open"), rd("oi"), rd("volume"), rd("taker_buy_volume")
H = 3_600_000

ret = close / close.shift(1) - 1
zr = ret / ret.rolling(168, min_periods=168).std().shift(1)
doi = oi / oi.shift(1) - 1
valid = zr.notna().sum(axis=1)
ndown = (zr <= -3).sum(axis=1)
nup = (zr >= 3).sum(axis=1)
HS = [1, 4, 12, 24, 48, 72]
fwd = {h: close.shift(-h) / opn.shift(-1) - 1 for h in HS}
mf = {h: fwd[h].mean(axis=1) for h in HS}
mfd = {h: (close.shift(-h - 1) / opn.shift(-2) - 1).mean(axis=1) for h in HS}
day = pd.Series(close.index // 86_400_000, index=close.index)
sub = pd.Series(np.digitize(close.index, np.linspace(close.index.min(), close.index.max() + 1, 5)[1:-1]), index=close.index)
ok = valid >= 16


def tday(x, d):
    g = x.groupby(d).mean().dropna()
    return (g.mean() / g.std(ddof=1) * np.sqrt(len(g)), g.mean()) if len(g) > 2 else (np.nan, np.nan)


def line(mask, label):
    out = [f"{label:28s} hours={int(mask.sum()):4d} days={day[mask].nunique():3d}"]
    for h in (4, 12, 24, 48, 72):
        t, m = tday(mf[h][mask], day[mask])
        out.append(f"h{h}: {mf[h][mask].mean() * 1e4:+6.0f}bp (t {t:+.1f}) dly {mfd[h][mask].mean() * 1e4:+6.0f}")
    print(" | ".join(out))


print("unconditional universe fwd (bps):", {h: round(float(mf[h][ok].mean() * 1e4), 1) for h in HS})
print("\n-- graded by breadth of down shocks in the hour")
for lo, hi in ((0, 0), (1, 2), (3, 4), (5, 9), (10, 14), (15, 20)):
    line(ok & (ndown >= lo) & (ndown <= hi), f"ndown in [{lo},{hi}]")
print("\n-- mirror: breadth of up shocks")
for lo, hi in ((1, 2), (3, 4), (5, 9), (10, 20)):
    line(ok & (nup >= lo) & (nup <= hi), f"nup in [{lo},{hi}]")

flush = ok & (ndown >= 5)
print("\n-- flush hours by sub-period: f24 / f48 universe (bps), hours | unconditional f24")
for sp in range(4):
    m = flush & (sub == sp)
    print(f"  sub{sp}: {mf[24][m].mean() * 1e4:+5.0f} / {mf[48][m].mean() * 1e4:+5.0f}  hours {int(m.sum()):3d} days {day[m].nunique():3d} | {mf[24][ok & (sub == sp)].mean() * 1e4:+4.0f}")

# Liquidation proxy: OI change and taker flow in the flush hour
moi = doi.median(axis=1)
sell = 1 - tbv.sum(axis=1) / vol.sum(axis=1)
sell_sym = (1 - tbv / vol.where(vol > 0)).median(axis=1)
relvol = (vol / vol.rolling(168, min_periods=168).mean().shift(1)).median(axis=1)
print("\nflush-hour medians: median-symbol OI change", round(float(moi[flush].median()), 4),
      "(all hours:", round(float(moi[ok].median()), 5), ") share of flush hours with falling OI:", round(float((moi[flush] < 0).mean()), 3),
      " median taker-sell share", round(float(sell_sym[flush].median()), 3), "(all:", round(float(sell_sym[ok].median()), 3), ")",
      " median rel volume", round(float(relvol[flush].median()), 2))
for name, x in (("OI change", moi), ("taker sell share", sell_sym), ("rel volume", relvol)):
    med = x[flush].median()
    print(f"-- split of flush hours at the median of {name} ({med:.4f})")
    line(flush & (x <= med), "  low half")
    line(flush & (x > med), "  high half")
line(flush & (moi < 0), "flush & OI falling")
line(flush & (moi >= 0), "flush & OI not falling")

print("\n-- distribution of universe forward returns after flush hours (pct)")
for h in (24, 48):
    print(f"  h{h}:", (mf[h][flush].quantile([0, .05, .25, .5, .75, .95, 1]) * 100).round(2).to_dict(),
          " share > 0:", round(float((mf[h][flush] > 0).mean()), 3))
ts = close.index[flush.to_numpy()]
gaps = np.diff(ts) / H
for g in (24, 48):
    ep = 1 + int((gaps > g).sum())
    print(f"episodes if flush hours within {g}h are merged: {ep}; per sub-period first-hours:",
          [int(((sub[flush].to_numpy()[np.r_[True, gaps > g]]) == sp).sum()) for sp in range(4)])
for hold in (24, 48):
    inpos = flush.astype(float).rolling(hold, min_periods=1).max().shift(1).fillna(0)
    print(f"share of hours within {hold}h after a flush hour: {float(inpos[ok].mean()):.3f}")
print("\n-- which instrument rebounds: mean f24 / f48 after flush hours (bps)")
for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
    print(f"  {s}: {fwd[24][s][flush].mean() * 1e4:+5.0f} / {fwd[48][s][flush].mean() * 1e4:+5.0f}")
print("  universe:", f"{mf[24][flush].mean() * 1e4:+5.0f} / {mf[48][flush].mean() * 1e4:+5.0f}")
print("flush hours by UTC hour:", pd.Series((ts % 86_400_000) // H).value_counts().sort_index().to_dict())
