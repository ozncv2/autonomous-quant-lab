"""Bars for open data, built once per data version and reused across processes.

Only market bars are saved. Strategy code, weights and check verdicts never enter the cache,
so every leak check and every simulation still runs on each call.
"""

from dataclasses import fields
from datetime import UTC, datetime
import hashlib
from io import BytesIO
import json
import marshal
import os
from pathlib import Path
import sys
from uuid import uuid4
from zipfile import BadZipFile

import numpy as np
import pandas as pd
import pyarrow as pa

from lab.config import load_universe
from lab.data.catalog import KNOWN_DATASETS
from lab.data.convert import SCHEMAS, empty_frame, month_starts, next_month
from lab.data.load import load, zone_range
from lab.data.manifest import read_latest
from lab.harness.api import HYBLOCK_FIELDS, HYBLOCK_NAMES, METRIC_NAMES, StrategyContext
from lab.harness import bars as builder
from lab.harness.bars import Bars, period_ms
from lab.paths import paths_for


# Least recently used archives are deleted once the cache folder grows beyond this.
MAX_CACHE_BYTES = 8 * 2**30
_UNREADABLE = (OSError, ValueError, KeyError, TypeError, EOFError, BadZipFile)
_UNWRITABLE = (OSError, ValueError, TypeError, OverflowError, MemoryError, pa.ArrowException)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _source_id():
    lab = Path(__file__).resolve().parents[1]
    return _digest({p.relative_to(lab).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in lab.rglob("*.py")})


def _bytecode_id(*functions):
    return hashlib.sha256(marshal.dumps(tuple(fn.__code__ for fn in functions))).hexdigest()


# A long-lived orchestrator can keep old functions after new source is deployed.
_IMPORTED_SOURCE = _source_id()
_IMPORTED_FUNCTIONS = _bytecode_id(load, empty_frame, month_starts, next_month,
                                  builder.build_bars, builder._resample, builder._flow_sum, builder._asof, period_ms)


def _row_major(frame):
    """Whether a strategy's private copy of the frame is stored in memory row by row.

    numpy adds the numbers of a row in a different order for row-wise and column-wise storage,
    which changes the last bits of row sums. A restored frame therefore has to use the storage
    its freshly built original has, not only the same values.
    """
    return bool(frame.iloc[:8].copy(deep=True).to_numpy().flags.c_contiguous)


def _store(path, bars) -> bool:
    ctx = bars.ctx
    funding = bars.funding.to_parquet(engine="pyarrow", index=None)
    restored = pd.read_parquet(BytesIO(funding), engine="pyarrow")
    if not (bars.funding.equals(restored) and bars.funding.index.identical(restored.index)
            and bars.funding.columns.identical(restored.columns)):
        return False  # Preserve legacy settlement schemas that cannot round-trip.
    frames = {f.name: getattr(ctx, f.name) for f in fields(ctx)
              if isinstance(getattr(ctx, f.name), pd.DataFrame)}
    frames.update(ctx._metrics or {})
    frames.update(ctx._hyblock or {})
    frames.update(mark_low=bars.mark_low, mark_high=bars.mark_high)
    arrays = {name: frame.to_numpy() for name, frame in frames.items()}
    arrays.update(key=np.array([path.parent.name, path.stem]), index=ctx.index.to_numpy(),
                  funding=np.frombuffer(funding, dtype=np.uint8),
                  row_major=np.array([name for name, frame in frames.items() if _row_major(frame)],
                                     dtype=str))
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix("." + uuid4().hex + ".tmp")
    try:
        with temporary.open("xb") as handle:
            np.savez(handle, **arrays)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return True


def _restore(path, symbols, timeframe, datasets, signal):
    with np.load(path, allow_pickle=False) as archive:
        if archive["key"].tolist() != [path.parent.name, path.stem]:
            raise ValueError("Cache key does not match the archive")
        index = pd.Index(archive["index"], name="ts")
        period = period_ms(timeframe)
        row_major = set(archive["row_major"].tolist())
        values = {}
        for name in archive.files:
            if name not in ("key", "index", "funding", "row_major"):
                # Without a copy the frame keeps the saved row-by-row storage; a copy made by
                # pandas is stored column by column. See _row_major. Frames that build_bars
                # fills one column at a time (as-of features) come back as a single block:
                # ctx.copy() hands strategies the same storage either way, and the simulator
                # does not read them.
                values[name] = pd.DataFrame(archive[name], index=index, columns=symbols,
                                            copy=name not in row_major)
        funding = pd.read_parquet(BytesIO(archive["funding"].tobytes()), engine="pyarrow")
        low, high = values.pop("mark_low"), values.pop("mark_high")
        if "metrics_5m" in datasets:
            values["_metrics"] = {name: values.pop(name) for name in METRIC_NAMES}
        hyblock = {name: values.pop(name) for name in HYBLOCK_NAMES if name in values}
        selected = {name: hyblock[name] for dataset in datasets for name in HYBLOCK_FIELDS.get(dataset, ())
                    if name in hyblock}
        if selected:
            values["_hyblock"] = selected
        if signal and not {"_funding_rate", "_funding_interval_hours"} <= values.keys():
            raise ValueError("Incomplete funding features")
        closes = pd.Series(index.to_numpy() + period, index=index, name="bar_close_ts")
        ctx = StrategyContext(symbols, timeframe, period, index, closes, **values)
        return Bars(ctx, low, high, funding)


def _prune(directory, keep):
    """Delete the least recently used archives while the cache is over its size limit."""
    others = []
    for path in directory.glob("*/*.npz"):
        if path != keep:
            info = path.stat()
            others.append((info.st_mtime_ns, info.st_size, path))
    total = keep.stat().st_size
    for _, size, path in sorted(others, key=lambda item: item[0], reverse=True):
        total += size
        if total > MAX_CACHE_BYTES:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                continue  # Another process is reading it; it goes on a later pass.
            total -= size
    for folder in directory.iterdir():
        if folder != keep.parent:
            try:
                folder.rmdir()  # Only succeeds when the folder is empty.
            except OSError:
                pass


def cached_bars(root, directory, datasets, symbols, timeframe, start, end, signal, build):
    # Validate before touching the market directory, including on a cache hit.
    if (end >= zone_range(root, "holdout")[0] or start > end or not set(datasets) <= KNOWN_DATASETS
            or not set(symbols) <= set(load_universe(root).symbols)):
        return build()  # The normal loader raises its original validation error.
    market = paths_for(root).data_dir
    bounds = [datetime.fromtimestamp(t / 1000, UTC).date() for t in (start, end)]
    months = [f"{month:%Y-%m}" for month in month_starts(*bounds)]
    keys = [(ds, sym, month) for ds in datasets for sym in symbols for month in months]
    try:
        latest = read_latest(market / "manifest.jsonl")
    except (ValueError, OSError):
        return build()
    entries = [latest[key] for key in keys if key in latest]
    if any(entry.zone_dir != "data" for entry in entries):
        return build()
    selected = [entry.model_dump(mode="json") for entry in entries]
    if _source_id() != _IMPORTED_SOURCE:
        return build()
    code = [_IMPORTED_SOURCE, _IMPORTED_FUNCTIONS, _bytecode_id(build),
            builder.PRICE_AGG, builder.VOLUMES, METRIC_NAMES, HYBLOCK_FIELDS, SCHEMAS]
    version = [sys.version, sys.byteorder, pd.__version__, np.__version__, pa.__version__,
               pd.StringDtype().storage, str(pd.Index(["symbol"]).dtype),
               pd.options.compute.use_numba, pd.options.compute.use_bottleneck,
               pd.options.compute.use_numexpr]
    namespace = directory / _digest([symbols, timeframe, start, end, datasets, signal,
                                     selected, code, version])
    parquet = market / "parquet"

    def stamps():
        # Size and modification time identify a month's content without reading 2 GB again.
        # A replaced file gets a new time; missing files are represented by absence.
        found = {}
        for ds, sym, month in keys:
            relative = f"{ds}/{sym}/{month}.parquet"
            try:
                info = (parquet / relative).stat()
            except FileNotFoundError:
                continue
            found[relative] = [info.st_size, info.st_mtime_ns]
        return found

    try:
        before = stamps()
    except OSError:
        return build()
    entry = namespace / (_digest(before) + ".npz")
    if entry.is_file():
        try:
            bars = _restore(entry, symbols, timeframe, datasets, signal)
        except _UNREADABLE:
            pass  # A damaged archive is rebuilt and replaced below.
        else:
            try:
                os.utime(entry)  # Marks the archive as recently used for _prune.
            except OSError:
                pass
            return bars
    bars = build()
    try:
        # A month replaced while the build was reading is not saved under the old stamps.
        if stamps() == before and _store(entry, bars):
            _prune(directory, entry)
    except _UNWRITABLE:
        pass  # Unrepresentable settlement data or an unavailable cache still yields the bars.
    return bars
