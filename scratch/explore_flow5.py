"""Premise check 5 (research zone only): horizon profile of S = z(I) - z(R), F in {24, 72} h.
For every signal day (00:00 UTC) the relative return of forward day k = 1..10 (open to open, 24 h each):
rank IC and rank-weighted spread (gross 1) per forward day. Same signal as before; this only asks how long
the relation lasts, to fix the holding period before a spec is written.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn, vol, tb = rd("close"), rd("open"), rd("volume"), rd("taker_buy_volume")
hours = close.index.to_numpy() // 3_600_000
day_end = hours % 24 == 23


def z(df):
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1, ddof=1), axis=0)


def tt(v):
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    return v.mean() / v.std(ddof=1) * np.sqrt(len(v))


for F in (24, 72):
    V = vol.rolling(F).sum()
    S = (z((2 * tb.rolling(F).sum() - V) / V) - z(close / close.shift(F) - 1))[day_end]
    r = S.rank(axis=1)
    W = r.sub(r.mean(axis=1), axis=0)
    W = W.div(W.abs().sum(axis=1), axis=0).where(S.notna().sum(axis=1) >= 12)
    print(f"\n=========== F={F}h: forward day k (24h, open to open), all signal days")
    cum = 0.0
    for k in range(1, 11):
        f = opn.shift(-1 - 24 * k) / opn.shift(-1 - 24 * (k - 1)) - 1
        f = f.sub(f.mean(axis=1), axis=0)[day_end]
        pnl = (W * f).sum(axis=1, min_count=12).dropna()
        ic = r.corrwith(f.rank(axis=1), axis=1).dropna()
        h = len(pnl) // 2
        cum += pnl.mean() * 1e4
        print(f"  day {k:2d}: rank IC {ic.mean():+.3f} (t {tt(ic):+.2f}) | spread {pnl.mean() * 1e4:+5.1f}bp (t {tt(pnl):+.2f}) halves {pnl.iloc[:h].mean() * 1e4:+.1f}/{pnl.iloc[h:].mean() * 1e4:+.1f} | cumulative {cum:+.1f}bp")
