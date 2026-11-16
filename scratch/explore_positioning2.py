"""Robustness of the retail-crowding cross-sectional signal (research zone only).

Daily open-to-open simulation with costs and funding, for neighbouring windows / basket sizes,
plus drawdown, trade episodes, leg and symbol attribution.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab.config import load_universe  # noqa: E402
from lab.data.load import load, zone_range  # noqa: E402

CACHE = Path(sys.argv[1])
H, D = 3_600_000, 86_400_000
start, end = zone_range(ROOT, "research")
symbols = list(load_universe(ROOT).symbols)

opn = pd.read_parquet(CACHE / "h_open.parquet")
close = pd.read_parquet(CACHE / "h_close.parquet")
gl = pd.read_parquet(CACHE / "h_global_account_ls_ratio.parquet")

d_open = opn[(opn.index % D) == 0]                 # index = day open ts
ret = d_open.shift(-1) / d_open - 1                # return of day starting at index
# value known at the close of the previous day (23:55 snapshot available at 00:00)
g_day = gl[(gl.index % D) == 23 * H].copy()
g_day.index = g_day.index + H                      # label by the day it is traded on
lg = np.log(g_day.where(g_day > 0)).reindex(d_open.index)

fund = load(ROOT, "funding", symbols, start, end)
fund["day"] = fund.ts // D * D
fday = fund.groupby(["day", "symbol"]).funding_rate.sum().unstack("symbol").reindex(
    index=d_open.index, columns=symbols).fillna(0.0)

COST = 0.0007


def weights(win, n, buffer, gross=1.0, min_names=12):
    mu = lg.rolling(win, min_periods=win).mean().shift(1)
    sd = lg.rolling(win, min_periods=win).std().shift(1)
    z = (lg - mu) / sd.where(sd > 0)
    z = z.where(ret.notna() | True)
    w = pd.DataFrame(0.0, index=z.index, columns=z.columns)
    prev_long, prev_short = set(), set()
    for t in z.index:
        row = z.loc[t].dropna()
        if len(row) < min_names:
            prev_long, prev_short = set(), set()
            continue
        order = row.sort_values()                 # low z first = least crowded long -> long side
        k = len(order)
        rank_low = {s: i for i, s in enumerate(order.index)}          # 0 = lowest z
        longs = {s for s in prev_long if s in rank_low and rank_low[s] < n + buffer}
        shorts = {s for s in prev_short if s in rank_low and rank_low[s] >= k - n - buffer}
        for s in order.index:
            if len(longs) >= n:
                break
            if s not in longs:
                longs.add(s)
        for s in order.index[::-1]:
            if len(shorts) >= n:
                break
            if s not in shorts:
                shorts.add(s)
        # keep only n per side (buffered names beyond n are dropped worst-first)
        longs = set(sorted(longs, key=lambda s: rank_low[s])[:n])
        shorts = set(sorted(shorts, key=lambda s: -rank_low[s])[:n])
        w.loc[t, list(longs)] = gross / (2 * n)
        w.loc[t, list(shorts)] = -gross / (2 * n)
        prev_long, prev_short = longs, shorts
    return w


def stats(w, delay=0, cost=COST):
    x = w.shift(delay).fillna(0.0)
    turn = x.diff().abs().sum(axis=1)
    turn.iloc[0] = x.iloc[0].abs().sum()
    r = (x * ret).sum(axis=1) - turn * cost - (x * fday).sum(axis=1)
    r = r.iloc[:-1]
    eq = (1 + r).cumprod()
    dd = float((1 - eq / eq.cummax()).max())
    sh = lambda v: v.mean() / v.std() * np.sqrt(365) if v.std() > 0 else np.nan
    half = len(r) // 2
    sign = np.sign(x)
    episodes = int(((sign != 0) & (sign != sign.shift(1).fillna(0))).sum().sum())
    return dict(sharpe=sh(r), h1=sh(r.iloc[:half]), h2=sh(r.iloc[half:]), net=float(eq.iloc[-1] - 1),
                dd=dd, turn=float(turn.mean()), trades=episodes, r=r, x=x)


print("win n buf | sharpe h1 h2 net dd turn trades | delay1 sharpe | cost1.5 sharpe net")
for win in (14, 21, 30, 45, 60):
    for n in (3, 5, 7):
        for buf in (0, 3):
            w = weights(win, n, buf)
            a, b, c = stats(w), stats(w, delay=1), stats(w, cost=COST * 1.5)
            print(f"{win:3d} {n} {buf} | {a['sharpe']:+.2f} {a['h1']:+.2f} {a['h2']:+.2f} {a['net']:+.1%} "
                  f"{a['dd']:.1%} {a['turn']:.2f} {a['trades']:4d} | {b['sharpe']:+.2f} | "
                  f"{c['sharpe']:+.2f} {c['net']:+.1%}")

w = weights(30, 5, 3)
a = stats(w)
r, x = a["r"], a["x"]
print("\n--- detail for win=30 n=5 buf=3 ---")
pnl = (x * ret).iloc[:-1]
print("long-leg gross:", float(pnl.where(x > 0, 0).sum().sum()), "short-leg gross:", float(pnl.where(x < 0, 0).sum().sum()))
print("funding total (positive = paid):", float((x * fday).iloc[:-1].sum().sum()))
print("cost total:", float((x.diff().abs().sum(axis=1) * COST).sum()))
print("per-symbol gross pnl:\n", pnl.sum().sort_values().round(3).to_string())
m = (1 + r).groupby(pd.to_datetime(r.index, unit="ms").strftime("%Y-%m")).prod() - 1
print("monthly net:\n", m.round(3).to_string())
print("positive months:", int((m > 0).sum()), "of", len(m))
# market exposure check: correlation of strategy with equal-weight market
mkt = ret.mean(axis=1).iloc[:-1]
print("corr with EW market:", round(float(np.corrcoef(r, mkt.reindex(r.index).fillna(0))[0, 1]), 3))
# long-only and short-only relative to market
print("mean daily long basket ret - mkt:", float(((x.where(x > 0, 0) * ret).sum(axis=1) * 2 - mkt).mean() * 365))
print("mean daily mkt - short basket ret:", float(((x.where(x < 0, 0) * ret).sum(axis=1) * 2 + mkt).mean() * 365))
