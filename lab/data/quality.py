"""Offline quality reports; this audit is allowed to inspect locked month files."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from lab.config import load_data_config, load_universe
from lab.data.catalog import HYBLOCK_DATASETS
from lab.data.convert import empty_frame, midnight_ms, month_starts
from lab.data.manifest import ManifestEntry, read_latest
from lab.paths import paths_for
from lab.store import atomic_write_json, atomic_write_text
from lab.timeutil import to_iso, utcnow


ROW_COVERAGE_STEPS = {"metrics_5m": 300_000, "hb_liq_1m": 60_000, "hb_levels_1m": 60_000, "hb_map_1h": 3_600_000}


def _iso(timestamp: int) -> str:
    return to_iso(datetime.fromtimestamp(timestamp / 1000, UTC))


def _coverage(
    frame: pd.DataFrame, start_ms: int, end_ms: int, step: int,
) -> tuple[int, int, list[dict[str, Any]]]:
    times = np.sort(frame.loc[frame["ts"].between(start_ms, end_ms), "ts"].unique())
    first = max(start_ms, int(times[0])) if len(times) else start_ms
    expected = (end_ms - first) // step + 1
    gaps = []
    if len(times):
        for index in np.flatnonzero(np.diff(times) > step):
            gaps.append((int(times[index]) + step, int(times[index + 1]) - step))
        if int(times[-1]) + step <= end_ms:
            gaps.append((int(times[-1]) + step, first + (expected - 1) * step))
    elif expected:
        gaps.append((first, first + (expected - 1) * step))
    largest = [
        {"start": _iso(start), "end": _iso(end), "minutes": (end - start) // 60_000 + 1}
        for start, end in sorted(gaps, key=lambda gap: (-(gap[1] - gap[0]), gap[0]))[:10]
    ]
    return int(expected), max(0, int(expected) - len(times)), largest


def _stats(
    dataset: str, frame: pd.DataFrame, entries: list[ManifestEntry],
    months_present: int, months_expected: int, start_ms: int, end_ms: int,
) -> dict[str, Any]:
    times = frame["ts"]
    result = {
        "rows": len(frame),
        "first_ts": int(times.min()) if len(frame) else None,
        "last_ts": int(times.max()) if len(frame) else None,
        "duplicate_ts": int(times.duplicated().sum()),
        "non_monotonic": int(times.diff().lt(0).sum()),
        "months_present": months_present,
        "months_expected": months_expected,
        "missing_days": sorted({day for entry in entries for day in entry.missing_days}),
        "checksum_failures": sum(not entry.checksum_ok for entry in entries),
    }
    ordered = frame.sort_values("ts", kind="stable").reset_index(drop=True)
    if dataset in {"klines_1m", "mark_1m"}:
        expected, missing, gaps = _coverage(ordered, start_ms, end_ms, 60_000)
        bad = ((ordered["high"] < ordered[["open", "close"]].max(axis=1))
               | (ordered["low"] > ordered[["open", "close"]].min(axis=1))
               | (ordered["low"] <= 0))
        returns = ordered["close"].pct_change(fill_method=None).abs()
        returns = returns.where(ordered["ts"].diff().eq(60_000)).replace([np.inf, -np.inf], np.nan)
        maximum_index = returns.idxmax() if returns.notna().any() else None
        result.update(
            expected_rows=expected, missing_minutes=missing, largest_gaps=gaps,
            bad_ohlc=int(bad.sum()),
            max_abs_1m_return=float(returns.loc[maximum_index]) if maximum_index is not None else None,
            max_abs_1m_return_ts=_iso(int(ordered.loc[maximum_index, "ts"])) if maximum_index is not None else None,
        )
        if dataset == "klines_1m":
            result["zero_volume_minutes"] = int(ordered["volume"].eq(0).sum())
    elif dataset == "funding":
        spacing = ordered["ts"].diff()
        previous_interval = ordered["funding_interval_hours"].shift() * 3_600_000
        result.update(
            interval_counts={str(int(hours)): int(count) for hours, count in
                             ordered["funding_interval_hours"].value_counts().sort_index().items()},
            irregular_spacing=int((spacing - previous_interval).abs().gt(300_000).sum()),
            abs_rate_over_0_3pct=int(ordered["funding_rate"].abs().gt(0.003).sum()),
        )
    elif dataset in ROW_COVERAGE_STEPS:
        expected, missing, _ = _coverage(ordered, start_ms, end_ms, ROW_COVERAGE_STEPS[dataset])
        result.update(expected_rows=expected, missing_rows=missing)
        if dataset in HYBLOCK_DATASETS:
            result["null_rows"] = int(frame.drop(columns=["ts", "available_ts"]).isna().all(axis=1).sum())
    return result


def _number(value: int | float, decimals: int = 0) -> str:
    return f"{value:,.{decimals}f}".translate(str.maketrans(",.", ".,"))


def _markdown(report: dict[str, Any]) -> str:
    checked = datetime.fromisoformat(report["checked_at"].replace("Z", "+00:00"))
    window = report["window"]
    lines = [
        "# Veri kalitesi", "",
        f"Son kontrol: {checked:%Y-%m-%d %H:%M} UTC · Pencere: {window['start']} – {window['end']} · Sembol: {len(report['symbols'])}",
        "", "| Veri seti | Sembol | Satır | Eksik (%) | En büyük boşluk | Not |",
        "|---|---|---|---|---|---|",
    ]
    note_fields = {
        "bad_ohlc": "hatalı OHLC", "checksum_failures": "checksum hatası",
        "duplicate_ts": "yinelenen zaman", "non_monotonic": "sırasız zaman",
        "zero_volume_minutes": "sıfır hacim", "irregular_spacing": "düzensiz fonlama",
        "abs_rate_over_0_3pct": "yüksek fonlama oranı", "null_rows": "boş satır",
    }
    for dataset, symbols in report["datasets"].items():
        for symbol, stats in symbols.items():
            expected = stats.get("expected_rows", 0)
            missing = stats.get("missing_minutes", stats.get("missing_rows", 0))
            percent = _number(missing / expected * 100, 2) if expected else "—"
            gaps = stats.get("largest_gaps", [])
            largest = f"{_number(gaps[0]['minutes'])} dk" if gaps else "—"
            notes = [f"{label}: {_number(stats[key])}" for key, label in note_fields.items() if stats.get(key)]
            if stats["missing_days"]:
                notes.append(f"eksik gün: {_number(len(stats['missing_days']))}")
            if stats["months_present"] < stats["months_expected"]:
                notes.append(f"eksik ay: {_number(stats['months_expected'] - stats['months_present'])}")
            cross = report["cross_checks"].get(symbol, {}).get("mark_vs_trade_close_over_2pct", 0)
            if dataset == "mark_1m" and cross:
                notes.append(f"mark/işlem farkı > %2: {_number(cross)}")
            lines.append(f"| {dataset} | {symbol} | {_number(stats['rows'])} | {percent} | {largest} | {'; '.join(notes)} |")
    return "\n".join(lines) + "\n"


def run_checks(root: Path) -> dict[str, Any]:
    config = load_data_config(root)
    universe = load_universe(root)
    hyblock_symbols = set(config.hyblock_coins.values())
    paths = paths_for(root)
    entries = read_latest(paths.data_dir / "manifest.jsonl")
    months = list(month_starts(config.window_start, config.window_end))
    start_ms = midnight_ms(config.window_start)
    end_ms = midnight_ms(config.window_end + timedelta(days=1)) - 1
    report = {
        "checked_at": to_iso(utcnow()),
        "window": {"start": config.window_start.isoformat(), "end": config.window_end.isoformat()},
        "symbols": list(universe.symbols),
        "datasets": {dataset: {} for dataset in config.datasets},
        "cross_checks": {},
    }
    for symbol in universe.symbols:
        closes = {}
        for dataset in config.datasets:
            if dataset in HYBLOCK_DATASETS and symbol not in hyblock_symbols:
                continue
            frames = []
            for month in months:
                base = paths.locked_dir if month >= config.holdout_start else paths.data_dir
                path = base / "parquet" / dataset / symbol / f"{month:%Y-%m}.parquet"
                if path.is_file():
                    frames.append(pd.read_parquet(path, engine="pyarrow"))
            present = len(frames)
            frame = pd.concat(frames, ignore_index=True) if frames else empty_frame(dataset)
            matching = [entries[(dataset, symbol, f"{month:%Y-%m}")] for month in months
                        if (dataset, symbol, f"{month:%Y-%m}") in entries]
            report["datasets"][dataset][symbol] = _stats(
                dataset, frame, matching, present, len(months), start_ms, end_ms,
            )
            if dataset in {"klines_1m", "mark_1m"}:
                closes[dataset] = frame[["ts", "close"]].drop_duplicates("ts", keep="last")
        if {"klines_1m", "mark_1m"} <= closes.keys():
            joined = closes["klines_1m"].merge(closes["mark_1m"], on="ts", suffixes=("_trade", "_mark"))
            report["cross_checks"][symbol] = {
                "mark_vs_trade_close_over_2pct": int((joined["close_mark"] / joined["close_trade"] - 1).abs().gt(0.02).sum()),
            }
    atomic_write_json(paths.data_dir / "quality" / "report.json", report)
    atomic_write_text(paths.data_quality_report, _markdown(report))
    return report
