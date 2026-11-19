"""Premise check (research zone only): does the post-flush rebound depend on the trend regime?

Flush hour as before (>= 5 symbols with 1h return <= -3 trailing-7d sigmas). Regime at the flush
hour: BTC close above/below its 30-day (720h) mean, and sign of the 30-day equal-weight universe
return. Same split for the mirror case (>= 5 symbols with +3 sigma). Relation only, no costs.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn = rd("close"), rd("open")

ret = close / close.shift(1) - 1
zr = ret / ret.rolling(168, min_periods=168).std().shift(1)
ok = zr.notna().sum(axis=1) >= 16
flush = ok & ((zr <= -3).sum(axis=1) >= 5)
rip = ok & ((zr >= 3).sum(axis=1) >= 5)
HS = (12, 24, 48)
mf = {h: (close.shift(-h) / opn.shift(-1) - 1).mean(axis=1) for h in HS}
day = pd.Series(close.index // 86_400_000, index=close.index)

btc = close["BTCUSDT"]
up_btc = btc > btc.rolling(720, min_periods=720).mean()
have = btc.rolling(720, min_periods=720).mean().notna()
uni30 = ret.mean(axis=1).rolling(720, min_periods=720).sum()
up_uni = uni30 > 0


def tday(x, d):
    g = x.groupby(d).mean().dropna()
    return g.mean() / g.std(ddof=1) * np.sqrt(len(g)) if len(g) > 2 else np.nan


def line(mask, label):
    out = [f"{label:34s} hours={int(mask.sum()):4d} days={day[mask].nunique():3d}"]
    for h in HS:
        out.append(f"h{h}: {mf[h][mask].mean() * 1e4:+6.0f}bp (t {tday(mf[h][mask], day[mask]):+.1f}, >0 {float((mf[h][mask] > 0).mean()):.2f})")
    print(" | ".join(out))


print("share of hours with BTC above 30d mean:", round(float(up_btc[have].mean()), 3),
      " universe 30d return > 0:", round(float(up_uni[have].mean()), 3))
for name, reg in (("BTC > 30d mean", up_btc), ("universe 30d ret > 0", up_uni)):
    print(f"\n-- regime: {name}")
    line(have & reg, "all hours, regime up")
    line(have & ~reg, "all hours, regime down")
    line(have & flush & reg, "FLUSH, regime up")
    line(have & flush & ~reg, "FLUSH, regime down")
    line(have & rip & reg, "UP-shock hours, regime up")
    line(have & rip & ~reg, "UP-shock hours, regime down")

# Longest stretch below the 30d mean, to see how much 'bear' the research zone holds at all
below = (~up_btc[have]).astype(int)
runs = below.groupby((below != below.shift()).cumsum()).sum()
print("\nlongest runs of BTC below its 30d mean (hours):", sorted(runs.tolist(), reverse=True)[:5])
m = close.mean(axis=1)
print("universe 30d return at flush hours, quantiles:", uni30[have & flush].quantile([0, .25, .5, .75, 1]).round(3).to_dict())
