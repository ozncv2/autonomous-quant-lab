"""Premise check (research zone only): after a market-wide flush hour, do the symbols that fell MORE than
their beta implies recover relative to the others (beta-neutral cross-sectional reversal)?

Fixed before looking:
  flush bar (as in H-0002): >= 5 symbols with 1h return <= -3 trailing-168h sigmas; mirror: >= 5 symbols >= +3 sigmas.
  beta_s: trailing 720h OLS beta of the symbol's 1h return on the equal-weight universe return (known at t).
  shock residual e_s = sum over the last 6 bars (incl. the event bar) of r_s - beta_s * r_mkt.
  forward residual f_s(H) = (symbol return - beta_s * universe return) from the next open over H = 24 / 72 hours.
  reversal trade = long low e, short high e. Events de-duplicated: one per H hours.
Baseline: the same statistics on all other days at 00:00 UTC (no event in the previous 24 h).
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn = rd("close"), rd("open")
ret = close / close.shift(1) - 1
mkt = ret.mean(axis=1)
sig = ret.rolling(168, min_periods=168).std().shift(1)
zr = ret / sig
valid = zr.notna().sum(axis=1)
flush = ((zr <= -3).sum(axis=1) >= 5) & (valid >= 16)
pump = ((zr >= 3).sum(axis=1) >= 5) & (valid >= 16)
cov = ret.rolling(720, min_periods=360).cov(mkt)
beta = cov.div(mkt.rolling(720, min_periods=360).var(), axis=0)
resid = ret - beta.shift(1).mul(mkt, axis=0)
e6 = resid.rolling(6, min_periods=6).sum()
ts = close.index.to_numpy()
n = len(ts)
O = opn.to_numpy()
B = beta.to_numpy()
E = e6.to_numpy()
month = pd.to_datetime(ts, unit="ms").to_period("M").astype(str).to_numpy()
print("flush bars", int(flush.sum()), "pump bars", int(pump.sum()), "| median beta by symbol min/max", round(float(beta.median().min()), 2), round(float(beta.median().max()), 2))


def tt(v):
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    return v.mean() / v.std(ddof=1) * np.sqrt(len(v)) if len(v) > 2 else np.nan


def study(bars, H, label):
    last, keep = -10**9, []
    for b in bars:
        if b - last >= H and b + 1 + H < n:
            keep.append(b)
            last = b
    ics, sp, raw_sp, mk, mo = [], [], [], [], []
    for b in keep:
        r = O[b + 1 + H] / O[b + 1] - 1
        m = np.nanmean(r)
        f = r - B[b] * m
        ok = np.isfinite(E[b]) & np.isfinite(f)
        if ok.sum() < 12:
            continue
        e, ff, rr = pd.Series(E[b][ok]), pd.Series(f[ok]), pd.Series(r[ok])
        ics.append(-e.rank().corr(ff.rank()))
        order = np.argsort(e.to_numpy())
        sp.append(ff.to_numpy()[order[:5]].mean() - ff.to_numpy()[order[-5:]].mean())
        raw_sp.append(rr.to_numpy()[order[:5]].mean() - rr.to_numpy()[order[-5:]].mean())
        mk.append(m)
        mo.append(month[b])
    ics, sp, raw_sp, mk = map(np.array, (ics, sp, raw_sp, mk))
    q = max(len(sp) // 4, 1)
    mm = pd.Series(sp).groupby(np.array(mo)).sum()
    exb = (sp.sum() - mm.max()) / max(len(sp) - int((np.array(mo) == mm.idxmax()).sum()), 1)
    print(f"  {label:30s} H={H:2d}h n={len(sp):3d} reversal rank IC {ics.mean():+.3f} (t {tt(ics):+.2f}) | residual losers5-winners5 {sp.mean() * 1e4:+6.0f}bp (t {tt(sp):+.2f}, med {np.median(sp) * 1e4:+.0f}, hit {np.mean(sp > 0):.2f}, sd {sp.std() * 1e4:.0f})"
          f" | dollar-neutral raw {raw_sp.mean() * 1e4:+6.0f}bp (t {tt(raw_sp):+.2f}) | quarters {' '.join(f'{sp[i * q:(i + 1) * q].mean() * 1e4:+.0f}' for i in range(4))}"
          f" | ex-best-month {exb * 1e4:+.0f}bp | months>0 {int((mm > 0).sum())}/{len(mm)} | corr(spread, mkt fwd) {np.corrcoef(sp, mk)[0, 1]:+.2f}")


fb, pb = np.flatnonzero(flush.to_numpy()), np.flatnonzero(pump.to_numpy())
ev = flush.to_numpy() | pump.to_numpy()
recent = pd.Series(ev).rolling(24, min_periods=1).max().to_numpy() > 0
base = np.flatnonzero(((ts // 3_600_000) % 24 == 23) & ~recent)
for H in (24, 72):
    print()
    study(fb, H, "FLUSH (market-wide down)")
    study(pb, H, "MIRROR (market-wide up)")
    study(base, H, "BASELINE (ordinary days)")
