from datetime import date
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import pytest

from lab.data.catalog import DATASETS
from lab.data.convert import (
    FUNDING_COLUMNS, KLINE_COLUMNS, METRICS_COLUMNS, SCHEMAS, midnight_ms, write_parquet,
)


SAMPLES = {
    "klines_1m": (KLINE_COLUMNS, "1701388800000,37716.90,37734.60,37711,37729,184.741,1701388859999,6969186.79070,2115,127.350,4804046.46900,0\n"),
    "mark_1m": (KLINE_COLUMNS, "1701388800000,37716.80000000,37734.60000000,37712.87574113,37729.10000000,0,1701388859999,0,60,0,0,0\n"),
    "funding": (FUNDING_COLUMNS, "1790812800001,8,0.00007981\n"),
    "metrics_5m": (METRICS_COLUMNS, "2023-12-01 00:05:00,BTCUSDT,82589.78300000,3111932397.36733770,0.95605376,1.19815332,0.92929449,0.45724250\n"),
}


@pytest.mark.parametrize("dataset", DATASETS)
@pytest.mark.parametrize("header", [False, True])
def test_parsers_exact_columns_and_types(dataset: str, header: bool) -> None:
    columns, row = SAMPLES[dataset]
    text = (",".join(columns) + "\n" if header else "") + row
    frame = DATASETS[dataset].parse(text)
    assert list(frame.columns) == list(SCHEMAS[dataset])
    assert {column: str(dtype) for column, dtype in frame.dtypes.items()} == SCHEMAS[dataset]
    assert len(frame) == 1 and "symbol" not in frame.columns
    if dataset == "klines_1m":
        assert frame.iloc[0]["trades"] == 2115
        assert frame.iloc[0]["quote_volume"] == pytest.approx(6969186.79070)
    elif dataset == "mark_1m":
        assert frame.iloc[0]["close"] == pytest.approx(37729.1)
    elif dataset == "funding":
        assert frame.iloc[0]["source"] == "archive"
    else:
        assert frame.iloc[0]["ts"] == midnight_ms(date(2023, 12, 1)) + 300_000
        assert frame.iloc[0]["available_ts"] == frame.iloc[0]["ts"] + 300_000
        assert frame.iloc[0]["taker_buy_sell_ratio"] == pytest.approx(0.45724250)


def test_funding_rounds_jitter_to_nearest_minute() -> None:
    frame = DATASETS["funding"].parse("1790812800001,8,0.1\n1790841629999,8,0.2\n1790841630000,4,0.3\n")
    assert frame["ts"].tolist() == [1790812800000, 1790841600000, 1790841660000]


@pytest.mark.parametrize("dataset", DATASETS)
def test_duplicate_timestamps_keep_last(dataset: str) -> None:
    _, row = SAMPLES[dataset]
    parts = row.strip().split(",")
    value_column = {"klines_1m": "open", "mark_1m": "open", "funding": "funding_rate", "metrics_5m": "oi"}[dataset]
    index = 2 if dataset in {"funding", "metrics_5m"} else 1
    parts[index] = "123.456"
    frame = DATASETS[dataset].parse(row + ",".join(parts) + "\n")
    assert len(frame) == 1
    assert frame.iloc[0][value_column] == pytest.approx(123.456)


@pytest.mark.parametrize("dataset", DATASETS)
@pytest.mark.parametrize("header_only", [False, True])
def test_empty_csv_keeps_schema(dataset: str, header_only: bool) -> None:
    text = ",".join(SAMPLES[dataset][0]) + "\n" if header_only else ""
    frame = DATASETS[dataset].parse(text)
    assert frame.empty
    assert {column: str(dtype) for column, dtype in frame.dtypes.items()} == SCHEMAS[dataset]


def test_parquet_is_typed_compressed_and_replaced_atomically(tmp_path: Path) -> None:
    path = tmp_path / "months" / "2026-01.parquet"
    frame = DATASETS["klines_1m"].parse(SAMPLES["klines_1m"][1])
    write_parquet(frame, path)
    pd.testing.assert_frame_equal(pd.read_parquet(path), frame)
    metadata = pq.ParquetFile(path).metadata
    assert metadata.row_group(0).column(0).compression == "ZSTD"
    assert not path.with_suffix(".parquet.tmp").exists()
