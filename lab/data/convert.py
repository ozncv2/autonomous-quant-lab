"""Typed CSV conversion and atomic monthly Parquet files; timestamps are UTC ms."""

from collections.abc import Iterator
from datetime import UTC, date, datetime, time
from io import StringIO
import os
from pathlib import Path

import pandas as pd


SCHEMAS = {
    "klines_1m": {
        "ts": "int64", "open": "float64", "high": "float64", "low": "float64",
        "close": "float64", "volume": "float64", "quote_volume": "float64",
        "trades": "int64", "taker_buy_volume": "float64", "taker_buy_quote_volume": "float64",
    },
    "mark_1m": {
        "ts": "int64", "open": "float64", "high": "float64", "low": "float64", "close": "float64",
    },
    "funding": {
        "ts": "int64", "funding_interval_hours": "int16", "funding_rate": "float64", "source": "string",
    },
    "metrics_5m": {
        "ts": "int64", "available_ts": "int64", "oi": "float64", "oi_value": "float64",
        "top_account_ls_ratio": "float64", "top_position_ls_ratio": "float64",
        "global_account_ls_ratio": "float64", "taker_buy_sell_ratio": "float64",
    },
    "hb_liq_1m": {
        "ts": "int64", "available_ts": "int64", "long_liq": "float64", "short_liq": "float64",
        "long_liq_n": "float64", "short_liq_n": "float64",
        "long_liq_large": "float64", "short_liq_large": "float64",
    },
    "hb_levels_1m": {
        "ts": "int64", "available_ts": "int64", "long_lvl_count": "float64", "short_lvl_count": "float64",
        "long_lvl_size": "float64", "short_lvl_size": "float64",
    },
    "hb_map_1h": {
        "ts": "int64", "available_ts": "int64", "ref_price": "float64",
        "long_1pct": "float64", "long_2pct": "float64", "long_5pct": "float64",
        "short_1pct": "float64", "short_2pct": "float64", "short_5pct": "float64",
        "long_peak_dist": "float64", "short_peak_dist": "float64", "levels": "int64",
    },
}

KLINE_COLUMNS = [
    "open_time", "open", "high", "low", "close", "volume", "close_time",
    "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore",
]
FUNDING_COLUMNS = ["calc_time", "funding_interval_hours", "last_funding_rate"]
METRICS_COLUMNS = [
    "create_time", "symbol", "sum_open_interest", "sum_open_interest_value",
    "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
    "count_long_short_ratio", "sum_taker_long_short_vol_ratio",
]


def midnight_ms(day: date) -> int:
    return int(datetime.combine(day, time.min, UTC).timestamp()) * 1000


def next_month(day: date) -> date:
    return date(day.year + day.month // 12, day.month % 12 + 1, 1)


def month_starts(start: date, end: date) -> Iterator[date]:
    month = start.replace(day=1)
    while month <= end:
        yield month
        month = next_month(month)


def empty_frame(dataset: str) -> pd.DataFrame:
    return pd.DataFrame({column: pd.Series(dtype=dtype) for column, dtype in SCHEMAS[dataset].items()})


def normalize(dataset: str, frame: pd.DataFrame) -> pd.DataFrame:
    """Keep the last occurrence before stably sorting, including across daily files."""
    return (frame.loc[:, list(SCHEMAS[dataset])].astype(SCHEMAS[dataset])
            .drop_duplicates("ts", keep="last").sort_values("ts", kind="stable")
            .reset_index(drop=True))


def _csv(text: str, columns: list[str]) -> pd.DataFrame:
    text = text.lstrip("\ufeff")
    if not text.strip():
        return pd.DataFrame(columns=columns)
    skip = 0 if text[0].isdigit() else 1
    try:
        frame = pd.read_csv(StringIO(text), header=None, skiprows=skip, dtype=str)
    except pd.errors.EmptyDataError:
        return pd.DataFrame(columns=columns)
    if len(frame.columns) != len(columns):
        raise ValueError(f"Expected {len(columns)} CSV columns, got {len(frame.columns)}")
    frame.columns = columns
    return frame


def parse_klines(text: str) -> pd.DataFrame:
    frame = _csv(text, KLINE_COLUMNS).rename(columns={"open_time": "ts", "count": "trades"})
    return normalize("klines_1m", frame)


def parse_mark(text: str) -> pd.DataFrame:
    frame = _csv(text, KLINE_COLUMNS).rename(columns={"open_time": "ts"})
    return normalize("mark_1m", frame)


def round_minute(values: pd.Series) -> pd.Series:
    return (values.astype("int64") + 30_000) // 60_000 * 60_000


def parse_funding(text: str) -> pd.DataFrame:
    frame = _csv(text, FUNDING_COLUMNS).rename(columns={"last_funding_rate": "funding_rate"})
    frame["ts"] = round_minute(frame["calc_time"])
    frame["source"] = "archive"
    return normalize("funding", frame)


def parse_metrics(text: str) -> pd.DataFrame:
    frame = _csv(text, METRICS_COLUMNS)
    times = pd.to_datetime(frame["create_time"], format="%Y-%m-%d %H:%M:%S", utc=True)
    frame["ts"] = times.astype("datetime64[ms, UTC]").astype("int64")
    frame["available_ts"] = frame["ts"] + 300_000
    frame = frame.rename(columns={
        "sum_open_interest": "oi", "sum_open_interest_value": "oi_value",
        "count_toptrader_long_short_ratio": "top_account_ls_ratio",
        "sum_toptrader_long_short_ratio": "top_position_ls_ratio",
        "count_long_short_ratio": "global_account_ls_ratio",
        "sum_taker_long_short_vol_ratio": "taker_buy_sell_ratio",
    })
    return normalize("metrics_5m", frame)


def write_parquet(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    try:
        frame.to_parquet(temporary, engine="pyarrow", compression="zstd", index=False)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
