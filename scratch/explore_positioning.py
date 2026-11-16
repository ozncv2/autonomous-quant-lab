"""Premise check (research zone only): does cross-sectional retail positioning predict returns?

Builds hourly closes and hourly positioning snapshots, caches them, then evaluates
daily-rebalanced top/bottom-5 baskets for a few pre-declared signals.
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lab.config import load_universe  # noqa: E402
from lab.data.load import load, zone_range  # noqa: E402
CACHE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "scratch"
CACHE.mkdir(parents=True, exist_ok=True)
H = 3_600_000
start, end = zone_range(ROOT, "research")
symbols = list(load_universe(ROOT).symbols)
METRICS = ["oi", "oi_value", "top_account_ls_ratio", "top_position_ls_ratio",
           "global_account_ls_ratio", "taker_buy_sell_ratio"]


def build():
    t0 = time.time()
    idx = pd.Index(np.arange(start // H * H, end // H * H + 1, H, dtype="int64"), name="ts")
    close, opn, qv = {}, {}, {}
    met = {m: {} for m in METRICS}
    for s in symbols:
        k = load(ROOT, "klines_1m", [s], start, end)
        g = k.assign(b=k.ts // H * H).groupby("b")
        close[s] = g.close.last().reindex(idx)
        opn[s] = g.open.first().reindex(idx)
        qv[s] = g.quote_volume.sum().reindex(idx)
        m = load(ROOT, "metrics_5m", [s], start, end).sort_values("available_ts")
        left = pd.DataFrame({"available_ts": idx.to_numpy() + H})  # bar close
        a = pd.merge_asof(left, m[["available_ts", *METRICS]], on="available_ts")
        for name in METRICS:
            met[name][s] = pd.Series(a[name].to_numpy(dtype="float64"), index=idx)
        print(s, round(time.time() - t0, 1), flush=True)
    pd.DataFrame(close).to_parquet(CACHE / "h_close.parquet")
    pd.DataFrame(opn).to_parquet(CACHE / "h_open.parquet")
    pd.DataFrame(qv).to_parquet(CACHE / "h_qv.parquet")
    for name in METRICS:
        pd.DataFrame(met[name]).to_parquet(CACHE / f"h_{name}.parquet")


if not (CACHE / "h_close.parquet").exists():
    build()

close = pd.read_parquet(CACHE / "h_close.parquet")
opn = pd.read_parquet(CACHE / "h_open.parquet")
gl = pd.read_parquet(CACHE / "h_global_account_ls_ratio.parquet")
tp = pd.read_parquet(CACHE / "h_top_position_ls_ratio.parquet")
ta = pd.read_parquet(CACHE / "h_top_account_ls_ratio.parquet")

# Daily decision points: the hourly bar opening 23:00 (closes 00:00 UTC).
day_mask = (close.index % 86_400_000) == 23 * H
lg = np.log(gl.where(gl > 0))
lt = np.log(tp.where(tp > 0))
lta = np.log(ta.where(ta > 0))
print("coverage global ls (share non-nan):", float(lg.notna().mean().mean()))
print("median global_account_ls by symbol:\n", gl.median().round(2).to_string())


def z(x, win=30 * 24):
    return (x - x.rolling(win, min_periods=win // 2).mean()) / x.rolling(win, min_periods=win // 2).std()


# Execution: decision at close of 23:00 bar -> trade at next open (00:00). Daily open-to-open returns.
d_open = opn[(opn.index % 86_400_000) == 0]
fwd = d_open.shift(-1) / d_open - 1          # return of day D (00:00 -> 00:00)
fwd.index = fwd.index - H                     # align to the decision bar (23:00 of D-1)
fwd_delay = d_open.shift(-1).shift(-1) / d_open.shift(-1) - 1
fwd_delay.index = fwd_delay.index - H         # one-day delayed execution

d_close = close[day_mask]
mom7 = d_close / d_close.shift(7) - 1

signals = {
    "A  -z30(log global acct LS)": -z(lg)[day_mask],
    "A7 -z7(log global acct LS)": -z(lg, 7 * 24)[day_mask],
    "B  z30(log topPos - log global)": z(lt - lg)[day_mask],
    "C  -level(log global acct LS)": -lg[day_mask],
    "D  -chg24h(log global acct LS)": -(lg - lg.shift(24))[day_mask],
    "E  -chg72h(log global acct LS)": -(lg - lg.shift(72))[day_mask],
    "M  mom7 (benchmark)": mom7,
    "R  -ret1d (benchmark)": -(d_close / d_close.shift(1) - 1),
}
COST = 0.0007  # per side


def basket(sig, n=5):
    sig = sig.where(fwd.reindex(sig.index).notna() | True)
    rank = sig.rank(axis=1, ascending=False)
    cnt = sig.notna().sum(axis=1)
    longs = (rank <= n).astype(float)
    shorts = (rank > (cnt.values[:, None] - n)).astype(float) * sig.notna()
    w = (longs - shorts) / (2 * n)
    w[cnt < 12] = 0.0
    return w


def report(name, sig):
    w = basket(sig)
    out = []
    for label, f in (("t+0", fwd), ("t+1d", fwd_delay)):
        f = f.reindex(w.index)
        gross = (w * f).sum(axis=1)
        turn = w.diff().abs().sum(axis=1)
        net = gross - turn * COST
        ic = sig.rank(axis=1).corrwith(f.rank(axis=1), axis=1).mean()
        half = len(net) // 2
        sh = lambda r: r.mean() / r.std() * np.sqrt(365) if r.std() > 0 else np.nan
        out.append(f"{label}: IC={ic:+.3f} grossSh={sh(gross):+.2f} netSh={sh(net):+.2f} "
                   f"netSh_h1={sh(net.iloc[:half]):+.2f} netSh_h2={sh(net.iloc[half:]):+.2f} "
                   f"ann_net={net.mean() * 365:+.2%} turn/day={turn.mean():.2f}")
    print(name, "|", " || ".join(out))
    return w


ws = {name: report(name, sig) for name, sig in signals.items()}
# How much of signal A is plain momentum?
a = signals["A  -z30(log global acct LS)"]
print("mean xs rank-corr(A, mom7):", a.rank(axis=1).corrwith(mom7.rank(axis=1), axis=1).mean().round(3))
print("mean xs rank-corr(A, -ret1d):", a.rank(axis=1).corrwith(signals["R  -ret1d (benchmark)"].rank(axis=1), axis=1).mean().round(3))
print("mean xs rank-corr(D, mom7):", signals["D  -chg24h(log global acct LS)"].rank(axis=1).corrwith(mom7.rank(axis=1), axis=1).mean().round(3))
