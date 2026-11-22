from datetime import date
from pathlib import Path

import pandas as pd

from lab.data.catalog import DATASETS
from lab.data.convert import empty_frame, midnight_ms
from lab.data.manifest import ManifestEntry, append_entry
from lab.data.quality import run_checks
from lab.paths import paths_for
from lab.store import read_json
from lab.timeutil import utcnow


def test_quality_gaps_ohlc_funding_metrics_and_turkish_report(data_root: Path, candle_row, write_month) -> None:
    start = midnight_ms(date(2026, 7, 1))
    text = "".join(candle_row(start + index * 60_000,
                              high=99 if index == 50 else (111 if index == 2879 else 101),
                              close=110 if index == 2879 else 100,
                              volume=0 if index in {10, 11} else 1)
                   for index in range(2880) if index not in range(30, 40))
    trade = DATASETS["klines_1m"].parse(text)
    trade_path = write_month("klines_1m", "BTCUSDT", "2026-07", trade)
    mark = trade[["ts", "open", "high", "low", "close"]].copy()
    mark.loc[0, "close"] = 103
    mark["high"] = mark[["open", "close"]].max(axis=1) + 1
    write_month("mark_1m", "BTCUSDT", "2026-07", mark)
    funding = DATASETS["funding"].parse("".join(
        f"{start + hours * 3_600_000 + 5},{interval},{rate}\n"
        for hours, interval, rate in [(0, 8, 0.0001), (8, 4, 0.004), (12, 4, -0.004), (20, 8, 0.001)]
    ))
    write_month("funding", "BTCUSDT", "2026-07", funding)
    metrics = DATASETS["metrics_5m"].parse("".join(
        f"2026-07-02 23:{minute}:00,BTCUSDT,1,100,1,1,1,1\n" for minute in (40, 50, 55)
    ))
    write_month("metrics_5m", "BTCUSDT", "2026-07", metrics)
    append_entry(paths_for(data_root).data_dir / "manifest.jsonl", ManifestEntry(
        dataset="klines_1m", symbol="BTCUSDT", month="2026-07", zone_dir="locked", path=str(trade_path),
        rows=len(trade), first_ts=int(trade["ts"].min()), last_ts=int(trade["ts"].max()), sources=[],
        missing_days=["2026-07-01"], checksum_ok=False, written_at=utcnow(),
    ))
    report = run_checks(data_root)
    stats = report["datasets"]["klines_1m"]["BTCUSDT"]
    assert stats["rows"] == 2870 and stats["expected_rows"] == 2880 and stats["missing_minutes"] == 10
    assert stats["largest_gaps"] == [{"start": "2026-07-01T00:30:00Z", "end": "2026-07-01T00:39:00Z", "minutes": 10}]
    assert stats["bad_ohlc"] == 1 and stats["zero_volume_minutes"] == 2
    assert stats["duplicate_ts"] == 0 and stats["non_monotonic"] == 0
    assert stats["months_present"] == 1 and stats["months_expected"] == 3
    assert stats["checksum_failures"] == 1 and stats["missing_days"] == ["2026-07-01"]
    assert round(stats["max_abs_1m_return"], 4) == 0.1
    assert stats["max_abs_1m_return_ts"] == "2026-07-02T23:59:00Z"
    assert report["cross_checks"]["BTCUSDT"]["mark_vs_trade_close_over_2pct"] == 1
    funding_stats = report["datasets"]["funding"]["BTCUSDT"]
    assert funding_stats["interval_counts"] == {"4": 2, "8": 2}
    assert funding_stats["irregular_spacing"] == 1 and funding_stats["abs_rate_over_0_3pct"] == 2
    metric_stats = report["datasets"]["metrics_5m"]["BTCUSDT"]
    assert metric_stats["expected_rows"] == 4 and metric_stats["missing_rows"] == 1
    assert read_json(paths_for(data_root).data_dir / "quality" / "report.json") == report
    markdown = paths_for(data_root).data_quality_report.read_text(encoding="utf-8")
    assert markdown.startswith("# Veri kalitesi\n")
    assert "UTC · Pencere: 2026-05-30 – 2026-07-02 · Sembol: 2" in markdown
    assert "| klines_1m | BTCUSDT | 2.870 | 0,35 | 10 dk |" in markdown
    assert "hatalı OHLC: 1" in markdown and "checksum hatası: 1" in markdown and "eksik gün: 1" in markdown


def test_quality_detects_duplicates_order_and_trailing_gap(data_root: Path, candle_row, write_month) -> None:
    end = midnight_ms(date(2026, 7, 3))
    frame = DATASETS["mark_1m"].parse(candle_row(end - 4 * 60_000) + candle_row(end - 3 * 60_000))
    damaged = pd.concat([frame.iloc[[1]], frame.iloc[[0]], frame.iloc[[0]]], ignore_index=True)
    write_month("mark_1m", "ETHUSDT", "2026-07", damaged)
    stats = run_checks(data_root)["datasets"]["mark_1m"]["ETHUSDT"]
    assert stats["duplicate_ts"] == 1 and stats["non_monotonic"] == 1
    assert stats["expected_rows"] == 4 and stats["missing_minutes"] == 2
    assert stats["largest_gaps"][0] == {"start": "2026-07-02T23:58:00Z", "end": "2026-07-02T23:59:00Z", "minutes": 2}


def test_quality_without_data_writes_all_dataset_symbol_rows(data_root: Path) -> None:
    report = run_checks(data_root)
    assert len(report["datasets"]) == 4
    assert all(len(symbols) == 2 for symbols in report["datasets"].values())
    stats = report["datasets"]["klines_1m"]["BTCUSDT"]
    assert stats["rows"] == 0 and stats["months_present"] == 0
    assert stats["missing_minutes"] == stats["expected_rows"] == 34 * 1440
    assert "| klines_1m | BTCUSDT | 0 | 100,00 |" in paths_for(data_root).data_quality_report.read_text(encoding="utf-8")


def test_quality_reports_hyblock_cadence_and_null_rows_for_configured_symbols(data_root: Path, write_month) -> None:
    config = data_root / "config" / "data.toml"
    text = config.read_text(encoding="utf-8").replace(
        '"metrics_5m"]', '"metrics_5m", "hb_liq_1m", "hb_levels_1m", "hb_map_1h"]',
    )
    config.write_text(text + '\n[hyblock]\ncoins = { BTC = "BTCUSDT" }\n', encoding="utf-8")
    end = midnight_ms(date(2026, 7, 3))
    for dataset, step, column in (
        ("hb_liq_1m", 60_000, "long_liq"),
        ("hb_levels_1m", 60_000, "long_lvl_count"),
        ("hb_map_1h", 3_600_000, "long_1pct"),
    ):
        frame = empty_frame(dataset).reindex([0, 1]).assign(
            ts=[end - 4 * step, end - 2 * step], available_ts=[end - 3 * step, end - step],
        )
        frame[column] = [float("nan"), 0.0]
        if dataset == "hb_map_1h":
            frame["levels"] = 5
        write_month(dataset, "BTCUSDT", "2026-07", frame)

    report = run_checks(data_root)
    for dataset in ("hb_liq_1m", "hb_levels_1m", "hb_map_1h"):
        assert set(report["datasets"][dataset]) == {"BTCUSDT"}
        stats = report["datasets"][dataset]["BTCUSDT"]
        assert stats["expected_rows"] == 4 and stats["missing_rows"] == 2
        assert stats["null_rows"] == (0 if dataset == "hb_map_1h" else 1)
    markdown = paths_for(data_root).data_quality_report.read_text(encoding="utf-8")
    assert markdown.count("boş satır: 1") == 2
