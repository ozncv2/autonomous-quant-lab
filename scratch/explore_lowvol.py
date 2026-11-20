"""Premise check (research zone only): do the high-volatility (lottery-like) symbols underperform the
low-volatility ones after adjusting for beta?

One configuration, fixed before looking: every Monday 00:00 UTC rank symbols by trailing 30-day volatility of
daily returns; low group = 7 lowest, high group = 7 highest (needs >= 16 symbols with 30 daily returns).
beta = trailing 60-day beta of daily returns on the equal-weight universe.
Weekly spread, two versions:  dollar-neutral  = mean(low) - mean(high)
                               beta-neutral    = mean(low) / beta_low - mean(high) / beta_high   (Frazzini-Pedersen legs)
Reports the weekly series only (mean, t, quarters, months, worst weeks, correlation with the market).
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn = rd("close"), rd("open")
hours = close.index.to_numpy() // 3_600_000
dclose = close[hours % 24 == 23]
dopen = opn[hours % 24 == 0]
dret = dclose / dclose.shift(1) - 1
mkt = dret.mean(axis=1)
vol = dret.rolling(30, min_periods=30).std()
beta = dret.rolling(60, min_periods=45).cov(mkt).div(mkt.rolling(60, min_periods=45).var(), axis=0)
dts = pd.to_datetime(dclose.index, unit="ms", utc=True)
# daily bar labelled by 23:00 hour of day D closes at 00:00 of D+1; Monday 00:00 decision = Sunday's bar
sun = np.flatnonzero(dts.dayofweek == 6)
oi = dopen.index.to_numpy()
rows = []
for a, b in zip(sun[:-1], sun[1:]):
    v, bt = vol.iloc[a], beta.iloc[a]
    ok = v.notna() & bt.notna()
    if ok.sum() < 16:
        continue
    t0, t1 = dclose.index[a] + 3_600_000, dclose.index[b] + 3_600_000  # Monday 00:00 opens
    if t0 not in dopen.index or t1 not in dopen.index:
        continue
    r = dopen.loc[t1] / dopen.loc[t0] - 1
    order = v[ok].sort_values().index
    lo, hi = list(order[:7]), list(order[-7:])
    bl, bh = bt[lo].mean(), bt[hi].mean()
    rows.append({"ts": t0, "dn": r[lo].mean() - r[hi].mean(), "bn": r[lo].mean() / bl - r[hi].mean() / bh,
                 "mkt": r.mean(), "bl": bl, "bh": bh, "lo": " ".join(s[:-4] for s in lo), "hi": " ".join(s[:-4] for s in hi)})
W = pd.DataFrame(rows).set_index("ts")
months = pd.to_datetime(W.index, unit="ms").to_period("M").astype(str)
print("weeks:", len(W), "| mean beta low/high groups:", round(W.bl.mean(), 2), round(W.bh.mean(), 2))
for c, lab in (("dn", "dollar-neutral low - high"), ("bn", "beta-neutral   low/bL - high/bH")):
    v = W[c]
    q = len(v) // 4
    mm = v.groupby(months).sum()
    eq = (1 + v * 0.5).cumprod()
    print(f"  {lab:34s} mean {v.mean() * 1e4:+6.0f}bp/week sd {v.std() * 1e4:.0f} t {v.mean() / v.std() * np.sqrt(len(v)):+.2f} annual Sharpe {v.mean() / v.std() * np.sqrt(52):+.2f}"
          f" | quarters {' '.join(f'{v.iloc[i * q:(i + 1) * q].mean() * 1e4:+.0f}' for i in range(4))} | months>0 {int((mm > 0).sum())}/{len(mm)}"
          f" | ex-best-month mean {(v.sum() - mm.max()) / (len(v) - int((months == mm.idxmax()).sum())) * 1e4:+.0f}bp | worst weeks {' '.join(f'{x * 1e4:+.0f}' for x in v.nsmallest(3))}"
          f" | corr with mkt {v.corr(W.mkt):+.2f} | hit {float((v > 0).mean()):.2f} | max DD at half size {float((1 - eq / eq.cummax()).max()):.2%}")
chg = [len(set(a.split()) ^ set(b.split())) / 2 for a, b in zip(W.lo.iloc[:-1], W.lo.iloc[1:])]
chh = [len(set(a.split()) ^ set(b.split())) / 2 for a, b in zip(W.hi.iloc[:-1], W.hi.iloc[1:])]
print("  mean membership changes per week: low", round(float(np.mean(chg)), 2), "high", round(float(np.mean(chh)), 2))
print("  most frequent low:", pd.Series(" ".join(W.lo).split()).value_counts().head(8).to_dict())
print("  most frequent high:", pd.Series(" ".join(W.hi).split()).value_counts().head(8).to_dict())
