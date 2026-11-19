"""Premise check (research zone only): is the rebound after sharp 1h moves more than market drift?

A) idiosyncratic shocks: symbol 1h return minus equal-weight universe return, >= 3 trailing-7d sigmas
   of that spread. Forward spread return (symbol minus universe) from the next open. Both directions,
   plus a split by the same-hour OI change.
B) market-wide flush hours (>= 5 symbols with raw zr <= -3): forward equal-weight universe return,
   compared with the unconditional mean.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
rd = lambda n: pd.read_parquet(C / f"h_{n}.parquet.tmp")
close, opn, oi = rd("close"), rd("open"), rd("oi")

ret = close / close.shift(1) - 1
mkt = ret.mean(axis=1)
idio = ret.sub(mkt, axis=0)
zi = idio / idio.rolling(168, min_periods=168).std().shift(1)
zr = ret / ret.rolling(168, min_periods=168).std().shift(1)
doi = oi / oi.shift(1) - 1
doi_x = doi.sub(doi.median(axis=1), axis=0)

HS = [1, 4, 12, 24, 48]
fwd = {h: close.shift(-h) / opn.shift(-1) - 1 for h in HS}
fwd_d = {h: close.shift(-h - 1) / opn.shift(-2) - 1 for h in HS}
fx = {h: fwd[h].sub(fwd[h].mean(axis=1), axis=0) for h in HS}
fxd = {h: fwd_d[h].sub(fwd_d[h].mean(axis=1), axis=0) for h in HS}
day = pd.Series(close.index // 86_400_000, index=close.index)

parts = []
for s in close.columns:
    d = pd.DataFrame({"zi": zi[s], "zr": zr[s], "doi": doi[s], "doix": doi_x[s], "idio": idio[s]})
    for h in HS:
        d[f"x{h}"] = fx[h][s]
        d[f"xd{h}"] = fxd[h][s]
        d[f"f{h}"] = fwd[h][s]
    d["sym"], d["day"], d["ts"] = s, day, d.index
    parts.append(d.dropna(subset=["zi"]))
L = pd.concat(parts, ignore_index=True)
edges = np.linspace(L.ts.min(), L.ts.max() + 1, 5)
L["sub"] = np.digitize(L.ts, edges[1:-1])


def tday(x, d):
    g = x.groupby(d).mean()
    return g.mean() / g.std(ddof=1) * np.sqrt(len(g)), g.mean()


def show(ev, label):
    print(f"\n=== {label}: n={len(ev)} hours={ev.ts.nunique()} days={ev.day.nunique()} median |idio|={ev.idio.abs().median():.3%}")
    for h in HS:
        t, m = tday(ev[f"x{h}"], ev.day)
        td, md = tday(ev[f"xd{h}"], ev.day)
        print(f"  h{h:2d}: spread mean {ev[f'x{h}'].mean() * 1e4:+6.1f}bp  day-avg {m * 1e4:+6.1f}bp t={t:+.2f} | "
              f"delayed {ev[f'xd{h}'].mean() * 1e4:+6.1f}bp day-avg {md * 1e4:+6.1f} t={td:+.2f} | "
              f"hit {float((ev[f'x{h}'] > 0).mean()):.3f} | raw {ev[f'f{h}'].mean() * 1e4:+6.1f}bp")
    print("  by sub-period x12 / x24 (bps, n):", " | ".join(
        f"{ev[ev['sub'] == sp].x12.mean() * 1e4:+5.0f}/{ev[ev['sub'] == sp].x24.mean() * 1e4:+5.0f} ({(ev['sub'] == sp).sum()})"
        for sp in range(4)))
    e = ev.dropna(subset=["doix"])
    q = e.doix.quantile([1 / 3, 2 / 3]).to_numpy()
    terc = np.digitize(e.doix, q)
    print("  by relative OI change tercile (low|mid|high), x12 / x24:", " | ".join(
        f"{e[terc == t].x12.mean() * 1e4:+5.0f}/{e[terc == t].x24.mean() * 1e4:+5.0f}" for t in range(3)),
        " edges", np.round(q, 4))
    print("  per symbol x24 (bps):", {k: round(v * 1e4) for k, v in ev.groupby("sym").x24.mean().items()})


show(L[L.zi <= -3], "A) idio DOWN shocks (zi <= -3): long symbol / short universe")
show(L[L.zi >= 3], "A) idio UP shocks (zi >= +3): spread return of symbol minus universe (negative = reversal)")
# Graded relation across the whole distribution of zi, not only the tails
bins = [-np.inf, -4, -3, -2, -1, 1, 2, 3, 4, np.inf]
L["zb"] = pd.cut(L.zi, bins)
print("\nGraded: mean x4 / x12 / x24 (bps) and n by zi bucket")
print((L.groupby("zb", observed=True)[["x4", "x12", "x24"]].mean() * 1e4).round(1).assign(n=L.groupby("zb", observed=True).size()).to_string())

# B) market-wide flush hours
nshock = (zr <= -3).sum(axis=1)
flush = nshock >= 5
mf = {h: fwd[h].mean(axis=1) for h in HS}
print(f"\n=== B) market-wide flush hours (>=5 symbols zr<=-3): hours={int(flush.sum())} days={day[flush].nunique()}")
for h in HS:
    t, m = tday(mf[h][flush].dropna(), day[flush])
    print(f"  h{h:2d}: universe fwd mean {mf[h][flush].mean() * 1e4:+6.1f}bp day-avg {m * 1e4:+6.1f} t={t:+.2f} | unconditional {mf[h].mean() * 1e4:+5.1f}bp")
sub = pd.Series(np.digitize(close.index, np.linspace(close.index.min(), close.index.max() + 1, 5)[1:-1]), index=close.index)
print("  by sub-period universe f24 after flush (bps, hours) vs unconditional:", " | ".join(
    f"{mf[24][flush & (sub == sp)].mean() * 1e4:+5.0f} ({int((flush & (sub == sp)).sum())}) vs {mf[24][sub == sp].mean() * 1e4:+4.0f}"
    for sp in range(4)))
