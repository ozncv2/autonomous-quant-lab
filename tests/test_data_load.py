from datetime import date, timedelta
from importlib import import_module
from pathlib import Path

import pandas as pd
import pytest

from lab.data.catalog import DATASETS
from lab.data.convert import SCHEMAS, empty_frame, midnight_ms
from lab.data.load import HoldoutAccessError, load, zone_range
from lab.paths import paths_for


@pytest.mark.parametrize(("zone", "start", "stop"), [
    ("research", date(2026, 5, 30), date(2026, 6, 1)),
    ("validation", date(2026, 6, 1), date(2026, 7, 1)),
    ("holdout", date(2026, 7, 1), date(2026, 7, 3)),
    ("all_open", date(2026, 5, 30), date(2026, 7, 1)),
])
def test_zone_inclusive_boundaries(data_root: Path, zone: str, start: date, stop: date) -> None:
    assert zone_range(data_root, zone) == (midnight_ms(start), midnight_ms(stop) - 1)


def test_loader_sorts_symbols_times_and_reads_only_overlapping_months(
    data_root: Path, candle_row, write_month, monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = midnight_ms(date(2026, 6, 1))
    expected_paths = set()
    for symbol in ("ETHUSDT", "BTCUSDT"):
        for month, ts in (("2026-05", first - 60_000), ("2026-06", first), ("2026-07", midnight_ms(date(2026, 7, 1)))):
            frame = DATASETS["klines_1m"].parse(candle_row(ts + 60_000) + candle_row(ts))
            path = write_month("klines_1m", symbol, month, frame.iloc[::-1])
            if month == "2026-06":
                expected_paths.add(path)
    opened = []
    read_parquet = pd.read_parquet

    def read(path, **kwargs):
        opened.append(path)
        return read_parquet(path, **kwargs)

    monkeypatch.setattr(import_module("lab.data.load").pd, "read_parquet", read)
    frame = load(data_root, "klines_1m", ["ETHUSDT", "BTCUSDT"], first, first + 60_000)
    assert list(zip(frame["symbol"], frame["ts"])) == [
        ("BTCUSDT", first), ("BTCUSDT", first + 60_000),
        ("ETHUSDT", first), ("ETHUSDT", first + 60_000),
    ]
    assert set(opened) == expected_paths and len(opened) == 2
    assert str(frame["symbol"].dtype) == "string"
    sliced = load(data_root, "klines_1m", ["BTCUSDT"], first + 1, first + 60_000)
    assert sliced["ts"].tolist() == [first + 60_000]


def test_hyblock_exchange_filter_and_projection_are_pushed_to_parquet(data_root, write_month, monkeypatch):
    start = midnight_ms(date(2026, 6, 1))
    name = "hb_open_interest_delta"
    frame = empty_frame(name).reindex([0, 1]).assign(
        ts=start, available_ts=start + 60_000, exchange=["bybit", "binance"], variant="none",
        open_interest_delta=[0.5, -1.0],
    ).astype(SCHEMAS[name])
    write_month(name, "BTCUSDT", "2026-06", frame)
    read_parquet = pd.read_parquet

    def read(path, **kwargs):
        assert kwargs["columns"] == ["ts", "open_interest_delta"]
        assert ("exchange", "==", "bybit") in kwargs["filters"]
        return read_parquet(path, **kwargs)

    monkeypatch.setattr(pd, "read_parquet", read)
    result = load(data_root, name + "@bybit", ["BTCUSDT"], start, start, columns=["symbol", "open_interest_delta"])
    assert list(result) == ["symbol", "open_interest_delta"]
    assert result.to_dict("records") == [{"symbol": "BTCUSDT", "open_interest_delta": 0.5}]


def test_ordered_months_skip_the_sort_and_give_the_same_frame(
    data_root: Path, candle_row, write_month, monkeypatch: pytest.MonkeyPatch,
) -> None:
    first = midnight_ms(date(2026, 6, 1))
    parts = []
    for s, symbol in enumerate(("ETHUSDT", "BTCUSDT")):
        for month, ts in (("2026-05", first - 120_000), ("2026-06", first)):
            part = DATASETS["klines_1m"].parse(candle_row(ts, close=s + 1) + candle_row(ts + 60_000, close=s + 2))
            write_month("klines_1m", symbol, month, part)
            part["symbol"] = pd.Series(symbol, index=part.index, dtype="string")
            parts.append(part)
    expected = (pd.concat(parts, ignore_index=True).sort_values(["symbol", "ts"], kind="stable")
                .reset_index(drop=True))
    with monkeypatch.context() as patched:
        def no_sort(*args, **kwargs):
            pytest.fail("Months that are already in order must not be sorted again")
        patched.setattr(pd.DataFrame, "sort_values", no_sort)
        result = load(data_root, "klines_1m", ["ETHUSDT", "BTCUSDT", "ETHUSDT"],
                      first - 120_000, first + 60_000)
    assert result["symbol"].tolist() == ["BTCUSDT"] * 4 + ["ETHUSDT"] * 4
    pd.testing.assert_frame_equal(result, expected, check_exact=True)


def test_months_that_overlap_are_still_sorted(data_root: Path, candle_row, write_month) -> None:
    first = midnight_ms(date(2026, 6, 1))
    may = DATASETS["klines_1m"].parse(candle_row(first - 60_000) + candle_row(first + 60_000, close=7))
    june = DATASETS["klines_1m"].parse(candle_row(first, close=8) + candle_row(first + 60_000, close=9))
    write_month("klines_1m", "BTCUSDT", "2026-05", may)
    write_month("klines_1m", "BTCUSDT", "2026-06", june)
    frame = load(data_root, "klines_1m", ["BTCUSDT"], first - 60_000, first + 60_000)
    assert frame["ts"].tolist() == [first - 60_000, first, first + 60_000, first + 60_000]
    assert frame["close"].tolist() == [100, 8, 7, 9]  # equal times keep the order of the months


def test_holdout_rejected_even_when_locked_directory_is_missing(data_root: Path) -> None:
    boundary = midnight_ms(date(2026, 7, 1))
    assert not paths_for(data_root).locked_dir.exists()
    with pytest.raises(HoldoutAccessError, match="allow_holdout=True"):
        load(data_root, "mark_1m", ["BTCUSDT"], boundary - 1, boundary)
    assert load(data_root, "mark_1m", ["BTCUSDT"], boundary - 1, boundary - 1).empty
    with pytest.raises(HoldoutAccessError):
        load(data_root, "mark_1m", [], boundary, boundary)


def test_allow_holdout_loads_locked_files(data_root: Path, candle_row, write_month) -> None:
    boundary = midnight_ms(date(2026, 7, 1))
    write_month("mark_1m", "BTCUSDT", "2026-06", DATASETS["mark_1m"].parse(candle_row(boundary - 60_000)))
    write_month("mark_1m", "BTCUSDT", "2026-07", DATASETS["mark_1m"].parse(candle_row(boundary)))
    result = load(data_root, "mark_1m", ["BTCUSDT"], boundary - 60_000, boundary, allow_holdout=True)
    assert result["ts"].tolist() == [boundary - 60_000, boundary]
    assert result["symbol"].tolist() == ["BTCUSDT", "BTCUSDT"]


def test_empty_load_has_typed_columns_and_does_not_create_directories(data_root: Path) -> None:
    frame = load(data_root, "funding", ["BTCUSDT"], *zone_range(data_root, "research"))
    assert frame.empty and list(frame) == ["ts", "funding_interval_hours", "funding_rate", "source", "symbol"]
    assert str(frame["ts"].dtype) == "int64" and str(frame["symbol"].dtype) == "string"
    assert not paths_for(data_root).data_dir.exists()


@pytest.mark.parametrize(("dataset", "symbols", "start", "end"), [
    ("unknown", ["BTCUSDT"], 0, 1), ("funding", ["UNKNOWNUSDT"], 0, 1),
    ("funding", ["BTCUSDT"], 2, 1),
])
def test_invalid_load_arguments(data_root: Path, dataset, symbols, start, end) -> None:
    with pytest.raises(ValueError):
        load(data_root, dataset, symbols, start, end)


def test_unknown_zone(data_root: Path) -> None:
    with pytest.raises(ValueError, match="Unknown zone"):
        zone_range(data_root, "unknown")
