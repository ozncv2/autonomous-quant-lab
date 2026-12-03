"""The market-data entry point; locked holdout access always requires permission.

Strategy code must use metrics only from available_ts onward, never from ts.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd

from lab.config import load_data_config, load_universe
from lab.data.catalog import HYBLOCK_DATASETS, KNOWN_DATASETS, split_dataset
from lab.data.convert import empty_frame, midnight_ms, month_starts
from lab.data.external import external_empty, is_external
from lab.data.spool import ColumnarBuilder
from lab.paths import paths_for


class HoldoutAccessError(PermissionError):
    """A requested range includes locked holdout data without explicit access."""


def zone_range(
    root: Path, zone: Literal["research", "validation", "holdout", "all_open"],
) -> tuple[int, int]:
    """Inclusive UTC [start_ms, end_ms]; all_open combines research and validation."""
    config = load_data_config(root)
    ranges = {
        "research": (config.window_start, config.research_end),
        "validation": (config.research_end + timedelta(days=1), config.validation_end),
        "holdout": (config.evaluation_start or config.holdout_start, config.window_end),
        "all_open": (config.window_start, config.validation_end),
    }
    if zone not in ranges:
        raise ValueError(f"Unknown zone: {zone}")
    start, end = ranges[zone]
    return midnight_ms(start), midnight_ms(end + timedelta(days=1)) - 1


def _load_streaming(
    paths, config, dataset: str, symbols: Sequence[str], start, end,
    *, allow_holdout: bool, time_column: str, empty: pd.DataFrame,
    projection: list[str] | None, parquet_columns: list[str] | None,
    filters: list[tuple], mmap_dir: Path | None, order_by: Literal["symbol_time", "available_ts"],
) -> pd.DataFrame:
    target_cols = list(projection) if projection is not None else list(empty.columns)
    extra_cols = ["symbol", time_column]
    if order_by == "available_ts" and "available_ts" in empty.columns:
        extra_cols.append("available_ts")
    builder_cols = list(dict.fromkeys([*target_cols, *extra_cols]))
    builder_schema = {col: empty[col].dtype for col in builder_cols}
    cat_cols = {col for col, dtype in builder_schema.items()
                if isinstance(dtype, (pd.StringDtype, pd.CategoricalDtype))}
    sorted_symbols = sorted(dict.fromkeys(symbols))

    with ColumnarBuilder(builder_schema, categorical_columns=cat_cols, mmap_dir=mmap_dir) as builder:
        if order_by == "available_ts" and "available_ts" in builder_schema:
            last_ts_by_sym: dict[str, int] = {}
            prev_max_avail: int | None = None
            needs_global_sort = False
            for month in month_starts(start, end):
                locked = month >= config.holdout_start
                if locked and not allow_holdout:
                    continue
                base = paths.locked_dir if locked else paths.data_dir
                month_parts: list[dict[str, object]] = []
                month_lengths: list[int] = []
                for symbol in sorted_symbols:
                    path = base / "parquet" / dataset / symbol / f"{month:%Y-%m}.parquet"
                    if not path.is_file():
                        continue
                    frame = pd.read_parquet(path, engine="pyarrow", columns=parquet_columns, filters=filters)
                    if frame.empty:
                        continue
                    times = frame[time_column]
                    if not times.is_monotonic_increasing:
                        frame = frame.sort_values(time_column, kind="stable", ignore_index=True)
                        times = frame[time_column]
                    first_ts, last_ts = int(times.iat[0]), int(times.iat[-1])
                    prev_sym_ts = last_ts_by_sym.get(symbol)
                    if prev_sym_ts is not None and first_ts < prev_sym_ts:
                        needs_global_sort = True
                    last_ts_by_sym[symbol] = last_ts if prev_sym_ts is None else max(prev_sym_ts, last_ts)
                    count = len(frame)
                    part = {
                        col: (builder.encode_constant_categorical(col, symbol, count) if col == "symbol"
                              else builder.extract_column(col, frame[col]))
                        for col in builder_cols
                    }
                    del frame
                    month_parts.append(part)
                    month_lengths.append(count)
                if not month_parts:
                    continue
                if len(month_parts) == 1:
                    month_arrays = month_parts[0]
                    month_len = month_lengths[0]
                else:
                    month_arrays = {}
                    for col in builder_cols:
                        if builder._kinds[col] == "masked":
                            month_arrays[col] = (
                                np.concatenate([p[col][0] for p in month_parts]),
                                np.concatenate([p[col][1] for p in month_parts]),
                            )
                        else:
                            month_arrays[col] = np.concatenate([p[col] for p in month_parts])
                    month_len = sum(month_lengths)
                del month_parts
                m_avail = month_arrays["available_ts"]
                if month_len > 1 and not bool(np.all(m_avail[:-1] <= m_avail[1:])):
                    m_order = np.argsort(m_avail, kind="mergesort")
                    for col in builder_cols:
                        item = month_arrays.pop(col)
                        if builder._kinds[col] == "masked":
                            month_arrays[col] = (item[0][m_order], item[1][m_order])
                        else:
                            month_arrays[col] = item[m_order]
                        del item
                    del m_order
                    m_avail = month_arrays["available_ts"]
                m_min, m_max = int(m_avail[0]), int(m_avail[-1])
                if prev_max_avail is not None and m_min <= prev_max_avail:
                    needs_global_sort = True
                prev_max_avail = m_max if prev_max_avail is None else max(prev_max_avail, m_max)
                builder.append_arrays(month_arrays, month_len)
                del month_arrays
            order = builder.compute_order(["available_ts", "symbol", time_column]) if needs_global_sort else None
        else:
            ordered = True
            for symbol in sorted_symbols:
                last_ts = None
                for month in month_starts(start, end):
                    locked = month >= config.holdout_start
                    if locked and not allow_holdout:
                        continue
                    base = paths.locked_dir if locked else paths.data_dir
                    path = base / "parquet" / dataset / symbol / f"{month:%Y-%m}.parquet"
                    if not path.is_file():
                        continue
                    frame = pd.read_parquet(path, engine="pyarrow", columns=parquet_columns, filters=filters)
                    if frame.empty:
                        continue
                    if ordered:
                        times = frame[time_column]
                        ordered = times.is_monotonic_increasing and (last_ts is None or last_ts <= times.iat[0])
                        last_ts = times.iat[-1]
                    builder.append_frame(frame, constants={"symbol": symbol})
                    del frame
            order = None if ordered else builder.compute_order(["symbol", time_column])
        result = builder.finalize(order=order)
    return result if builder_cols == target_cols else result.loc[:, target_cols]


def load(
    root: Path, dataset: str, symbols: Sequence[str], start_ms: int, end_ms: int,
    *, allow_holdout: bool = False, columns: Sequence[str] | None = None, exchange: str | None = None,
    categorical_strings: bool = False, mmap_dir: Path | None = None,
    order_by: Literal["symbol_time", "available_ts"] = "symbol_time",
) -> pd.DataFrame:
    """Read overlapping months and inclusive ts bounds, sorted by (symbol, ts).

    Missing files are skipped. The holdout guard applies even if no file exists.
    A column projection can include the synthetic symbol column.
    """
    dataset, selector = split_dataset(dataset)
    external = dataset not in KNOWN_DATASETS and is_external(root, dataset)
    if dataset not in KNOWN_DATASETS and not external:
        raise ValueError(f"Unknown dataset: {dataset}")
    if exchange is not None and (dataset not in HYBLOCK_DATASETS or selector not in (None, exchange)):
        raise ValueError(f"Invalid exchange filter for {dataset}")
    exchange = exchange if exchange is not None else selector
    universe = load_universe(root)
    unknown = set(symbols) - set(universe.symbols)
    if unknown:
        raise ValueError(f"Unknown symbols: {', '.join(sorted(unknown))}")
    if start_ms > end_ms:
        raise ValueError("start_ms must be <= end_ms")
    config = load_data_config(root)
    holdout_start_ms = midnight_ms(config.holdout_start)
    if end_ms >= holdout_start_ms and not allow_holdout:
        raise HoldoutAccessError("Holdout data requires allow_holdout=True")
    paths = paths_for(root)
    start = datetime.fromtimestamp(start_ms / 1000, UTC).date()
    end = datetime.fromtimestamp(end_ms / 1000, UTC).date()
    frames = []
    time_column = "available_ts" if external else "ts"
    empty = external_empty(root, dataset) if external else empty_frame(dataset)
    empty["symbol"] = pd.Series(dtype="string")
    projection = list(columns) if columns is not None else None
    parquet_columns = None
    if projection is not None:
        required = ["ts", time_column]
        if order_by == "available_ts" and "available_ts" in empty.columns:
            required.append("available_ts")
        parquet_columns = list(dict.fromkeys([*required, *(c for c in projection if c != "symbol")]))
        empty = empty.loc[:, [*parquet_columns, "symbol"]]
    filters = [(time_column, ">=", start_ms), (time_column, "<=", end_ms)]
    if exchange is not None:
        filters.append(("exchange", "==", exchange))
    if categorical_strings:
        return _load_streaming(
            paths, config, dataset, symbols, start, end,
            allow_holdout=allow_holdout, time_column=time_column, empty=empty,
            projection=projection, parquet_columns=parquet_columns, filters=filters,
            mmap_dir=mmap_dir, order_by=order_by,
        )
    schema = empty.dtypes
    ordered = True
    for symbol in dict.fromkeys(symbols):
        last_ts = None
        for month in month_starts(start, end):
            locked = month >= config.holdout_start
            if locked and not allow_holdout:
                continue
            base = paths.locked_dir if locked else paths.data_dir
            path = base / "parquet" / dataset / symbol / f"{month:%Y-%m}.parquet"
            if path.is_file():
                frame = pd.read_parquet(path, engine="pyarrow", columns=parquet_columns, filters=filters)
                frame["symbol"] = pd.Series(symbol, index=frame.index, dtype="string")
                # Legacy schemas can depend on concat order, e.g. categorical dictionaries.
                if ordered:
                    ordered = frame.columns.identical(empty.columns) and frame.dtypes.equals(schema)
                if ordered and not frame.empty:
                    times = frame[time_column]
                    ordered = times.is_monotonic_increasing and (
                        last_ts is None or last_ts <= times.iat[0])
                    last_ts = times.iat[-1]
                frames.append((symbol, frame))
    if not frames:
        return empty if projection is None else empty.loc[:, projection]
    if ordered:
        frames.sort(key=lambda item: item[0])
    combined = pd.concat([frame for _, frame in frames], ignore_index=True)
    if not ordered:
        combined = combined.sort_values(["symbol", time_column], kind="stable", ignore_index=True)
    return combined if projection is None else combined.loc[:, projection]
