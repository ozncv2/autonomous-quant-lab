"""The market-data entry point; locked holdout access always requires permission.

Strategy code must use metrics only from available_ts onward, never from ts.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Literal

import pandas as pd

from lab.config import load_data_config, load_universe
from lab.data.catalog import KNOWN_DATASETS
from lab.data.convert import empty_frame, midnight_ms, month_starts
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
        "holdout": (config.holdout_start, config.window_end),
        "all_open": (config.window_start, config.validation_end),
    }
    if zone not in ranges:
        raise ValueError(f"Unknown zone: {zone}")
    start, end = ranges[zone]
    return midnight_ms(start), midnight_ms(end + timedelta(days=1)) - 1


def load(
    root: Path, dataset: str, symbols: Sequence[str], start_ms: int, end_ms: int,
    *, allow_holdout: bool = False,
) -> pd.DataFrame:
    """Read overlapping months and inclusive ts bounds, sorted by (symbol, ts).

    Missing files are skipped. The holdout guard applies even if no file exists.
    """
    if dataset not in KNOWN_DATASETS:
        raise ValueError(f"Unknown dataset: {dataset}")
    universe = load_universe(root)
    unknown = set(symbols) - set(universe.symbols)
    if unknown:
        raise ValueError(f"Unknown symbols: {', '.join(sorted(unknown))}")
    if start_ms > end_ms:
        raise ValueError("start_ms must be <= end_ms")
    holdout_start_ms = zone_range(root, "holdout")[0]
    if end_ms >= holdout_start_ms and not allow_holdout:
        raise HoldoutAccessError("Holdout data requires allow_holdout=True")
    config = load_data_config(root)
    paths = paths_for(root)
    start = datetime.fromtimestamp(start_ms / 1000, UTC).date()
    end = datetime.fromtimestamp(end_ms / 1000, UTC).date()
    frames = []
    empty = empty_frame(dataset)
    empty["symbol"] = pd.Series(dtype="string")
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
                frame = pd.read_parquet(path, engine="pyarrow", filters=[
                    ("ts", ">=", start_ms), ("ts", "<=", end_ms),
                ])
                frame["symbol"] = pd.Series(symbol, index=frame.index, dtype="string")
                # Legacy schemas can depend on concat order, e.g. categorical dictionaries.
                if ordered:
                    ordered = frame.columns.identical(empty.columns) and frame.dtypes.equals(schema)
                if ordered and not frame.empty:
                    times = frame["ts"]
                    ordered = times.is_monotonic_increasing and (
                        last_ts is None or last_ts <= times.iat[0])
                    last_ts = times.iat[-1]
                frames.append((symbol, frame))
    if not frames:
        return empty
    if ordered:
        frames.sort(key=lambda item: item[0])
    combined = pd.concat([frame for _, frame in frames], ignore_index=True)
    if ordered:
        return combined
    return combined.sort_values(["symbol", "ts"], kind="stable", ignore_index=True)
