"""The market-data entry point; locked holdout access always requires permission.

Strategy code must use metrics only from available_ts onward, never from ts.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

import pandas as pd

from lab.config import load_data_config, load_universe
from lab.data.catalog import HYBLOCK_DATASETS, KNOWN_DATASETS, split_dataset
from lab.data.convert import empty_frame, midnight_ms, month_starts
from lab.data.external import external_empty, is_external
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


def load(
    root: Path, dataset: str, symbols: Sequence[str], start_ms: int, end_ms: int,
    *, allow_holdout: bool = False, columns: Sequence[str] | None = None, exchange: str | None = None,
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
        parquet_columns = list(dict.fromkeys(["ts", time_column, *(c for c in projection if c != "symbol")]))
        empty = empty.loc[:, [*parquet_columns, "symbol"]]
    filters = [(time_column, ">=", start_ms), (time_column, "<=", end_ms)]
    if exchange is not None:
        filters.append(("exchange", "==", exchange))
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
