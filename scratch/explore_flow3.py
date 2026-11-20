"""Premise check 3 (research zone only): why is the rank IC of S = z(I) - z(R) strong (t about 4) while the
rank-weighted spread in return space is weak? Same signal, same windows (F in {24, 72} h, forward 72 h).
  - rank IC per phase of the 3-day grid and per quarter
  - spread with inverse-volatility weights (rank weight / trailing 30-day sigma of the symbol's relative return)
No new signal forms.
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


dclose = close[day_end]
dret = dclose / dclose.shift(1) - 1
drel = dret.sub(dret.mean(axis=1), axis=0)
sig_rel = drel.rolling(30, min_periods=20).std()  # known at the day's close
f72 = (opn.shift(-73) / opn.shift(-1) - 1)
f72 = f72.sub(f72.mean(axis=1), axis=0)[day_end]

for F in (24, 72):
    V = vol.rolling(F).sum()
    S = (z((2 * tb.rolling(F).sum() - V) / V) - z(close / close.shift(F) - 1))[day_end]
    print(f"\n=========== F={F}h, forward 72h")
    for ph in range(3):
        sel = S.index[ph::3]
        ics, pnl_raw, pnl_iv = [], [], []
        for t in sel:
            s, f, sg = S.loc[t], f72.loc[t], sig_rel.loc[t]
            ok = s.notna() & f.notna() & sg.notna() & (sg > 0)
            if ok.sum() < 12:
                continue
            s, f, sg = s[ok], f[ok], sg[ok]
            ics.append(s.rank().corr(f.rank()))
            w = s.rank() - s.rank().mean()
            pnl_raw.append(float((w / w.abs().sum() * f).sum()))
            wi = w / sg
            wi = wi - wi.mean()
            pnl_iv.append(float((wi / wi.abs().sum() * f).sum()))
        ics, pnl_raw, pnl_iv = map(np.array, (ics, pnl_raw, pnl_iv))
        q = len(ics) // 4
        print(f"  phase {ph}: n={len(ics)} rank IC {ics.mean():+.3f} (t {tt(ics):+.2f}) quarters {' '.join(f'{ics[i * q:(i + 1) * q].mean():+.3f}' for i in range(4))}"
              f" | rank-weighted {pnl_raw.mean() * 1e4:+.1f}bp (t {tt(pnl_raw):+.2f})"
              f" | inverse-vol rank-weighted {pnl_iv.mean() * 1e4:+.1f}bp sd {pnl_iv.std() * 1e4:.0f} (t {tt(pnl_iv):+.2f}) quarters {' '.join(f'{pnl_iv[i * q:(i + 1) * q].mean() * 1e4:+.0f}' for i in range(4))}")
