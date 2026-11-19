"""Research-zone only: build an hourly cache (trade bars, OI at bar close, funding rows).

Cache files end in .tmp so git ignores them. Mirrors the harness alignment:
a metric row is visible at a bar close when available_ts <= bar close.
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

CACHE = ROOT / "scratch"
H = 3_600_000
start, end = zone_range(ROOT, "research")
symbols = list(load_universe(ROOT).symbols)
idx = pd.Index(np.arange(start // H * H, end // H * H + 1, H, dtype="int64"), name="ts")

t0 = time.time()
out = {k: {} for k in ("open", "high", "low", "close", "volume", "quote_volume", "taker_buy_volume", "oi", "oi_value")}
fund = []
for s in symbols:
    k = load(ROOT, "klines_1m", [s], start, end)
    g = k.assign(b=k.ts // H * H).groupby("b")
    out["open"][s] = g.open.first().reindex(idx)
    out["high"][s] = g.high.max().reindex(idx)
    out["low"][s] = g.low.min().reindex(idx)
    out["close"][s] = g.close.last().reindex(idx)
    out["volume"][s] = g.volume.sum().reindex(idx)
    out["quote_volume"][s] = g.quote_volume.sum().reindex(idx)
    out["taker_buy_volume"][s] = g.taker_buy_volume.sum().reindex(idx)
    del k, g
    m = load(ROOT, "metrics_5m", [s], start, end).sort_values("available_ts").drop_duplicates("available_ts", keep="last")
    left = pd.DataFrame({"available_ts": idx.to_numpy() + H})
    a = pd.merge_asof(left, m[["available_ts", "oi", "oi_value"]], on="available_ts")
    out["oi"][s] = pd.Series(a["oi"].to_numpy(dtype="float64"), index=idx)
    out["oi_value"][s] = pd.Series(a["oi_value"].to_numpy(dtype="float64"), index=idx)
    f = load(ROOT, "funding", [s], start, end)
    fund.append(f[["ts", "symbol", "funding_rate", "funding_interval_hours"]])
    print(s, round(time.time() - t0, 1), flush=True)

for name, d in out.items():
    pd.DataFrame(d).to_parquet(CACHE / f"h_{name}.parquet.tmp")
pd.concat(fund, ignore_index=True).astype({"symbol": "object"}).to_parquet(CACHE / "funding_rows.parquet.tmp")
print("done", round(time.time() - t0, 1))
