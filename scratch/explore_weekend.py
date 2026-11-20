"""Premise check (research zone only): does the weekend move reverse when weekday liquidity returns?

Weekend return w = open(Sun 22:00 UTC) / open(Fri 22:00 UTC) - 1 (CME closed, ETF desks closed).
Forward return f_H = open(Sun 22:00 + H) / open(Sun 22:00) - 1 for H = 24h, 48h, 120h.
Hypothesis fixed before looking: reversal (slope < 0, fade = -sign(w) * f > 0).
Mirror check: the same statistics for a mid-week pseudo-weekend (Tue 22:00 -> Thu 22:00).
Event averages / regressions only.
"""
from pathlib import Path

import numpy as np
import pandas as pd

C = Path(__file__).resolve().parent
H = 3_600_000
opn = pd.read_parquet(C / "h_open.parquet.tmp")
idx = opn.index.to_numpy()
t = pd.to_datetime(idx, unit="ms", utc=True)
syms = list(opn.columns)
O = opn.to_numpy()
n = len(idx)
HS = [24, 48, 120]


def study(dow_end, label):
    # anchor = hour 22:00 on weekday dow_end (Mon=0 .. Sun=6); window start = 48h earlier
    anchors = np.flatnonzero((t.dayofweek == dow_end) & (t.hour == 22))
    anchors = anchors[(anchors >= 48) & (anchors + max(HS) < n)]
    w = O[anchors] / O[anchors - 48] - 1
    f = {h: O[anchors + h] / O[anchors] - 1 for h in HS}
    half = len(anchors) // 2
    print(f"\n######## {label}: {len(anchors)} windows")
    names = {"BTC": w[:, syms.index("BTCUSDT")], "ETH": w[:, syms.index("ETHUSDT")], "EW-universe": np.nanmean(w, axis=1)}
    for nm, wv in names.items():
        for h in HS:
            fv = f[h][:, syms.index(nm + "USDT")] if nm != "EW-universe" else np.nanmean(f[h], axis=1)
            ok = np.isfinite(wv) & np.isfinite(fv)
            x, y = wv[ok], fv[ok]
            b = np.cov(x, y)[0, 1] / np.var(x, ddof=1)
            r = np.corrcoef(x, y)[0, 1]
            fade = -np.sign(x) * y
            big = np.abs(x) >= np.median(np.abs(x))
            tt = lambda v: v.mean() / v.std(ddof=1) * np.sqrt(len(v))
            h1, h2 = fade[: half], fade[half:]
            print(f"  {nm:11s} H={h:3d}h slope {b:+.3f} corr {r:+.3f} | fade all {fade.mean() * 1e4:+6.1f}bp t={tt(fade):+.2f} hit {np.mean(fade > 0):.2f}"
                  f" | fade |w|>=median(|w|={np.median(np.abs(x)) * 100:.2f}%) {fade[big].mean() * 1e4:+6.1f}bp t={tt(fade[big]):+.2f} n={int(big.sum())}"
                  f" | halves {h1.mean() * 1e4:+.0f}/{h2.mean() * 1e4:+.0f}bp | fade after up {fade[x > 0].mean() * 1e4:+.0f}bp (n={int((x > 0).sum())}) after down {fade[x < 0].mean() * 1e4:+.0f}bp (n={int((x < 0).sum())})"
                  f" | uncond fwd {y.mean() * 1e4:+.0f}bp")
    # cross-sectional (market-relative) version
    wr = w - np.nanmean(w, axis=1, keepdims=True)
    for h in HS:
        fr = f[h] - np.nanmean(f[h], axis=1, keepdims=True)
        ics = []
        ls = []
        for i in range(len(anchors)):
            ok = np.isfinite(wr[i]) & np.isfinite(fr[i])
            if ok.sum() < 10:
                continue
            ics.append(pd.Series(wr[i][ok]).rank().corr(pd.Series(fr[i][ok]).rank()))
            order = np.argsort(wr[i][ok])
            y = fr[i][ok][order]
            ls.append(y[:5].mean() - y[-5:].mean())  # weekend losers minus weekend winners
        ics, ls = np.array(ics), np.array(ls)
        print(f"  cross-section H={h:3d}h mean rank IC {ics.mean():+.3f} (t {ics.mean() / ics.std(ddof=1) * np.sqrt(len(ics)):+.2f})"
              f" | losers5-winners5 {ls.mean() * 1e4:+6.1f}bp (t {ls.mean() / ls.std(ddof=1) * np.sqrt(len(ls)):+.2f}), halves {ls[: len(ls) // 2].mean() * 1e4:+.0f}/{ls[len(ls) // 2:].mean() * 1e4:+.0f}bp")


study(6, "WEEKEND  Fri 22:00 -> Sun 22:00, forward from Sun 22:00")
study(3, "MIRROR   Tue 22:00 -> Thu 22:00, forward from Thu 22:00")
study(1, "MIRROR 2 Sun 22:00 -> Tue 22:00, forward from Tue 22:00")
