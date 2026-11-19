"""Premise check (research zone only): after a sharp 1h move, does the open-interest change
over the same hour separate reversal from continuation?

Pre-declared design (no sweep): shock = |1h return| >= 3 trailing-7d sigmas; events split into
terciles of the same-hour OI change (contracts); forward returns from the next bar's open.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn, oi, vol, tbv = rd("close"), rd("open"), rd("oi"), rd("volume"), rd("taker_buy_volume")

ret = close / close.shift(1) - 1
sig = ret.rolling(168, min_periods=168).std().shift(1)
zr = ret / sig
doi = oi / oi.shift(1) - 1
relvol = vol / vol.rolling(168, min_periods=168).mean().shift(1)
sellshare = 1 - tbv / vol.where(vol > 0)

HS = [1, 4, 12, 24, 48]
fwd = {h: close.shift(-h) / opn.shift(-1) - 1 for h in HS}
fwd_d = {h: close.shift(-h - 1) / opn.shift(-2) - 1 for h in HS}  # entry one bar later, same hold
day = pd.Series(close.index // 86_400_000, index=close.index)

print("bars:", len(close), "symbols:", close.shape[1])
print("oi coverage:", float(oi.notna().mean().mean()), " doi==0 share:", float((doi == 0).mean().mean()))
print("unconditional mean fwd (bps):", {h: round(float(fwd[h].stack().mean()) * 1e4, 1) for h in HS})


def long_frame():
    parts = []
    for s in close.columns:
        d = pd.DataFrame({"zr": zr[s], "doi": doi[s], "relvol": relvol[s], "sell": sellshare[s], "ret": ret[s]})
        for h in HS:
            d[f"f{h}"] = fwd[h][s]
            d[f"d{h}"] = fwd_d[h][s]
            d[f"x{h}"] = fwd[h][s] - fwd[h]["BTCUSDT"]
        d["sym"] = s
        d["day"] = day
        d["ts"] = d.index
        parts.append(d.dropna(subset=["zr", "doi"]))
    return pd.concat(parts, ignore_index=True)


L = long_frame()
edges = np.linspace(L.ts.min(), L.ts.max() + 1, 5)
L["sub"] = np.digitize(L.ts, edges[1:-1])


def tstat_by_day(x, d):
    g = x.groupby(d).mean()
    return g.mean() / g.std(ddof=1) * np.sqrt(len(g)) if len(g) > 2 else np.nan


def table(ev, label):
    print(f"\n=== {label}: n={len(ev)} distinct hours={ev.ts.nunique()} distinct days={ev.day.nunique()} "
          f"median |ret|={ev.ret.abs().median():.3%}")
    q = ev.doi.quantile([1 / 3, 2 / 3]).to_numpy()
    print("doi tercile edges:", np.round(q, 4), " mean relvol:", round(ev.relvol.mean(), 2))
    ev = ev.assign(terc=np.digitize(ev.doi, q))
    for t, name in ((0, "OI falls most"), (1, "OI middle"), (2, "OI rises most")):
        e = ev[ev.terc == t]
        row = [f"{name:14s} n={len(e):4d} doi_med={e.doi.median():+.3%}"]
        for h in HS:
            row.append(f"h{h}: {e[f'f{h}'].mean() * 1e4:+6.0f}bp t={tstat_by_day(e[f'f{h}'], e.day):+.1f} "
                       f"dly {e[f'd{h}'].mean() * 1e4:+5.0f} xBTC {e[f'x{h}'].mean() * 1e4:+5.0f}")
        print(" | ".join(row))
    print("-- by sub-period (mean f24 bps / n), terciles low|mid|high:")
    for sp in range(4):
        e = ev[ev["sub"] == sp]
        print(f"  sub{sp}: " + " | ".join(
            f"{e[e.terc == t].f24.mean() * 1e4:+6.0f}/{(e.terc == t).sum():3d}" for t in range(3)),
            "  f4:", " | ".join(f"{e[e.terc == t].f4.mean() * 1e4:+6.0f}" for t in range(3)))
    return ev


down = table(L[L.zr <= -3], "DOWN shocks (zr <= -3)")
up = table(L[L.zr >= 3], "UP shocks (zr >= +3)")

# Rank relation across the whole event set (not only extremes): Spearman(doi, fwd) per direction.
for name, ev in (("down", down), ("up", up)):
    print(name, "spearman(doi, f4/f12/f24):",
          [round(ev[["doi", f"f{h}"]].corr(method="spearman").iloc[0, 1], 3) for h in (4, 12, 24)])
# Clustering: how many events per hour (market-wide flushes)?
print("down events per hour distribution:", down.groupby("ts").size().describe().round(2).to_dict())
print("events per symbol (down):", down.groupby("sym").size().to_dict())
