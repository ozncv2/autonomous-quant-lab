"""Research zone only: minute cache for the trade-vs-mark basis premise check.

Writes m_open / m_close (trade, float64) and m_dev (trade close / mark close - 1, float32;
NaN where the mark candle is missing). Files end in .tmp so git ignores them.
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
M = 60_000
start, end = zone_range(ROOT, "research")
symbols = list(load_universe(ROOT).symbols)
idx = pd.Index(np.arange(start, end + 1, M, dtype="int64"), name="ts")

t0 = time.time()
opn, cls, dev = {}, {}, {}
for s in symbols:
    k = load(ROOT, "klines_1m", [s], start, end).set_index("ts")
    m = load(ROOT, "mark_1m", [s], start, end).set_index("ts")
    o = k["open"].astype("float64").reindex(idx)
    c = k["close"].astype("float64").reindex(idx)
    mc = m["close"].astype("float64").reindex(idx)
    opn[s], cls[s] = o, c
    dev[s] = (c / mc - 1).astype("float32")
    del k, m
    print(s, round(time.time() - t0, 1), flush=True)

pd.DataFrame(opn).to_parquet(CACHE / "m_open.parquet.tmp")
pd.DataFrame(cls).to_parquet(CACHE / "m_close.parquet.tmp")
pd.DataFrame(dev).to_parquet(CACHE / "m_dev.parquet.tmp")
print("done", round(time.time() - t0, 1))
