"""Dataset names and Binance archive formats and paths.

Metrics must only be used at or after available_ts (ts + five minutes). Binance's
period-label convention reportedly changed around 2026-06-25; this delay avoids
look-ahead regardless of whether create_time labels the start or end of a period.
"""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd

from lab.data.convert import parse_funding, parse_klines, parse_mark, parse_metrics
from lab.data.hyblock_schema import HYBLOCK_ENDPOINTS


@dataclass(frozen=True)
class DatasetSpec:
    name: str
    monthly_path: str | None
    daily_path: str | None
    rest_fallback: bool
    parse: Callable[[str], pd.DataFrame]


DATASETS = {
    "klines_1m": DatasetSpec(
        "klines_1m", "monthly/klines/{symbol}/1m/{symbol}-1m-{month}.zip",
        "daily/klines/{symbol}/1m/{symbol}-1m-{day}.zip", False, parse_klines,
    ),
    "mark_1m": DatasetSpec(
        "mark_1m", "monthly/markPriceKlines/{symbol}/1m/{symbol}-1m-{month}.zip",
        "daily/markPriceKlines/{symbol}/1m/{symbol}-1m-{day}.zip", False, parse_mark,
    ),
    "funding": DatasetSpec(
        "funding", "monthly/fundingRate/{symbol}/{symbol}-fundingRate-{month}.zip",
        None, True, parse_funding,
    ),
    "metrics_5m": DatasetSpec(
        "metrics_5m", None, "daily/metrics/{symbol}/{symbol}-metrics-{day}.zip",
        False, parse_metrics,
    ),
}

HYBLOCK_DATASETS = frozenset(spec.dataset for spec in HYBLOCK_ENDPOINTS.values())
KNOWN_DATASETS = frozenset(DATASETS) | HYBLOCK_DATASETS


def split_dataset(entry: str) -> tuple[str, str | None]:
    dataset, separator, exchange = entry.partition("@")
    if separator and (dataset not in HYBLOCK_DATASETS or not exchange.strip() or "@" in exchange):
        raise ValueError(f"Invalid dataset selector: {entry}")
    return dataset, exchange if separator else None
