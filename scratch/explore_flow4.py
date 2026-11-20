"""Premise check 4 (research zone only): portfolio-construction facts for S = z(I) - z(R), F in {24, 72} h.
  - does scaling the period spread by the trailing cross-sectional dispersion (known in advance) close the gap
    between the rank IC (t about 4) and the spread in return space (t about 1.5)?
  - turnover of the 3-day overlapping book (average of the last three daily rank-weight vectors), weights only.
Same signal and windows as before; nothing is tuned here.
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
disp = dret.std(axis=1, ddof=1).rolling(30, min_periods=20).mean()  # trailing mean cross-sectional sd of daily returns
print("trailing dispersion (daily cross-sectional sd): median", round(float(disp.median()), 4), "p10", round(float(disp.quantile(0.1)), 4), "p90", round(float(disp.quantile(0.9)), 4))
f72 = (opn.shift(-73) / opn.shift(-1) - 1)
f72 = f72.sub(f72.mean(axis=1), axis=0)[day_end]

for F in (24, 72):
    V = vol.rolling(F).sum()
    S = (z((2 * tb.rolling(F).sum() - V) / V) - z(close / close.shift(F) - 1))[day_end]
    r = S.rank(axis=1)
    W = r.sub(r.mean(axis=1), axis=0)
    W = W.div(W.abs().sum(axis=1), axis=0).where(S.notna().sum(axis=1) >= 12)
    print(f"\n=========== F={F}h, forward 72h, rank weights gross 1")
    for ph in range(3):
        sel = S.index[ph::3]
        pnl = (W.loc[sel] * f72.loc[sel]).sum(axis=1, min_count=12).dropna()
        d = disp.reindex(pnl.index)
        ok = d.notna()
        pn = (pnl[ok] * (disp.median() / d[ok]))
        q = len(pn) // 4
        print(f"  phase {ph}: raw {pnl[ok].mean() * 1e4:+.1f}bp t {tt(pnl[ok]):+.2f} | dispersion-scaled {pn.mean() * 1e4:+.1f}bp sd {pn.std() * 1e4:.0f} t {tt(pn):+.2f}"
              f" quarters {' '.join(f'{pn.iloc[i * q:(i + 1) * q].mean() * 1e4:+.0f}' for i in range(4))} | corr(|pnl|, disp) {np.corrcoef(pnl[ok].abs(), d[ok])[0, 1]:+.2f}")
    B = (W + W.shift(1) + W.shift(2)) / 3
    tov1 = (W - W.shift(1)).abs().sum(axis=1).iloc[5:].mean()
    tovB = (B - B.shift(1)).abs().sum(axis=1).iloc[5:].mean()
    print(f"  daily rank-weight change (single book) {tov1:.2f}; overlapping 3-day book: gross {B.abs().sum(axis=1).mean():.2f}, daily turnover {tovB:.2f} -> cost {tovB * 7:.1f}bp/day per unit of single-book gross")
