import csv
from datetime import date, timedelta
import gzip
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lab.data.catalog import DATASETS
from lab.data.convert import SCHEMAS, midnight_ms
from lab.data.hyblock import import_hyblock
from lab.data.load import HoldoutAccessError, load
from lab.data.manifest import read_latest
from lab.paths import paths_for


EXCHANGE = "binance_perp_stable"
SYMBOL = "BTCUSDT"
MINUTE = 60_000
HOUR = 3_600_000
HEADERS = {
    "liquidation": "openDate,longLiquidation,shortLiquidation,longCount,shortCount",
    "liqLevelsCount": "openDate,longLiqLevelCount,shortLiqLevelCount,liqLevelCountDelta",
    "liqLevelsSize": "openDate,longLiqLevelSize,shortLiqLevelSize,liqLevelSizeDelta",
    "liquidationLevels": "timestamp,creationDate,price,size,side,leverage,openDuration",
}


@pytest.fixture
def archive(data_root: Path) -> Path:
    path = data_root / "hyblock-source"
    config = data_root / "config" / "data.toml"
    text = config.read_text(encoding="utf-8").replace(
        '"metrics_5m"]', '"metrics_5m", "hb_liq_1m", "hb_levels_1m", "hb_map_1h"]',
    )
    config.write_text(text + f'\n[hyblock]\nsource_dir = "{path.as_posix()}"\nexchange = "{EXCHANGE}"\n'
                      f'coins = {{ BTC = "{SYMBOL}" }}\n', encoding="utf-8")
    return path


@pytest.fixture
def write_csv(archive: Path):
    def write(endpoint, variant, month, rows, *, label="a", exchange=EXCHANGE):
        directory = archive / "likidasyon" / "tablolar" / endpoint / "BTC" / exchange / variant / month
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{rows[0][0]}_{label}.csv.gz"
        with gzip.open(path, "wt", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(HEADERS[endpoint].split(","))
            writer.writerows(rows)
        return path

    return write


def manifest_path(root: Path) -> Path:
    return paths_for(root).data_dir / "manifest.jsonl"


def test_liq_import_sums_buckets_clips_months_and_routes_holdout(data_root, archive, write_csv):
    start = midnight_ms(date(2026, 5, 30))
    june = midnight_ms(date(2026, 6, 30))
    july = midnight_ms(date(2026, 7, 1))
    last = midnight_ms(date(2026, 7, 3)) - MINUTE
    may_ts = start // 1000
    bucket1 = write_csv("liquidation", "1", "2026-05", [
        (midnight_ms(date(2026, 5, 29)) // 1000, 99, 98, 97, 96),
        (may_ts, 99, 98, 97, 96), (midnight_ms(date(2026, 5, 31)) // 1000, None, None, None, None),
    ])
    write_csv("liquidation", "1", "2026-05", [(may_ts, 10, None, 2, None), (may_ts + 60, 0, 1, None, 1)], label="b")
    bucket5 = write_csv("liquidation", "5", "2026-05", [
        (may_ts, 100_000, 200_000, None, 3), (may_ts + 120, None, 300_000, 4, None),
    ])
    write_csv("liquidation", "7", "2026-05", [(may_ts, 9_000_000, 9_000_000, 100, 100)], exchange="other")
    write_csv("liquidation", "1", "2026-04", [(midnight_ms(date(2026, 4, 30)) // 1000, 1, 2, 3, 4)])
    write_csv("liquidation", "1", "2026-06", [(june // 1000, 1, 2, 3, 4)])
    write_csv("liquidation", "1", "2026-07", [
        (july // 1000, 1, 2, 3, 4), (last // 1000, 1, 2, 3, 4), ((last + MINUTE) // 1000, 1, 2, 3, 4),
    ])

    args = {"datasets": ["hb_liq_1m"], "symbols": [SYMBOL], "workers": 2}
    result = import_hyblock(data_root, **args)
    assert result == {"ok": 2, "missing": 1, "skipped": 0, "error": 0}
    manifest = manifest_path(data_root)
    entries = read_latest(manifest)
    may, open_month, locked = [entries["hb_liq_1m", SYMBOL, f"2026-{m:02}"] for m in (5, 6, 7)]
    assert len(entries) == 3
    assert may.sources == [path.parent.relative_to(archive).as_posix() for path in (bucket1, bucket5)]
    assert may.rows == 4 and may.first_ts == start and may.last_ts == midnight_ms(date(2026, 5, 31))
    assert may.checksum_ok and may.written_at.utcoffset() == timedelta(0) and may.missing_days == []
    paths = paths_for(data_root)
    assert open_month.zone_dir == "data" and Path(open_month.path).is_relative_to(paths.data_dir)
    assert open_month.missing_days == [f"2026-06-{day:02}" for day in range(1, 30)]
    assert locked.zone_dir == "locked" and Path(locked.path).is_relative_to(paths.locked_dir)
    assert locked.rows == 2 and locked.last_ts == last and locked.missing_days == []
    with pytest.raises(HoldoutAccessError):
        load(data_root, "hb_liq_1m", [SYMBOL], july, last)
    assert load(data_root, "hb_liq_1m", [SYMBOL], july, last, allow_holdout=True).ts.tolist() == [july, last]

    frame = pd.read_parquet(may.path)
    expected = pd.DataFrame({
        "ts": [start, start + MINUTE, start + 2 * MINUTE, may.last_ts],
        "available_ts": [start + MINUTE, start + 2 * MINUTE, start + 3 * MINUTE, may.last_ts + MINUTE],
        "long_liq": [100_010.0, 0.0, np.nan, np.nan], "short_liq": [200_000.0, 1.0, 300_000.0, np.nan],
        "long_liq_n": [2.0, np.nan, 4.0, np.nan], "short_liq_n": [3.0, 1.0, np.nan, np.nan],
        "long_liq_large": [100_000.0, np.nan, np.nan, np.nan],
        "short_liq_large": [200_000.0, np.nan, 300_000.0, np.nan],
    })
    pd.testing.assert_frame_equal(frame, expected)

    before = manifest.read_bytes()
    write_csv("liquidation", "1", "2026-05", [(may_ts, 20, None, 2, None)], label="b")
    assert import_hyblock(data_root, **args) == {"ok": 0, "missing": 0, "skipped": 3, "error": 0}
    assert manifest.read_bytes() == before
    assert pd.read_parquet(may.path).long_liq.iat[0] == 100_010
    assert import_hyblock(data_root, **args, force=True) == result
    assert manifest.read_bytes().startswith(before)
    assert len(manifest.read_text(encoding="utf-8").splitlines()) == 6
    assert pd.read_parquet(may.path).long_liq.iat[0] == 100_020


def test_levels_import_outer_joins_and_preserves_nulls(data_root, write_csv):
    config = data_root / "config" / "data.toml"
    text = config.read_text(encoding="utf-8").replace(', "hb_liq_1m"', '').replace(', "hb_map_1h"', '')
    config.write_text(text, encoding="utf-8")
    start = midnight_ms(date(2026, 5, 30))
    ts = start // 1000
    write_csv("liqLevelsCount", "none", "2026-05", [(ts, 3, None, 9), (ts + 60, None, 0, 8)])
    write_csv("liqLevelsSize", "none", "2026-05", [(ts, 100, 200, 7), (ts + 120, None, 2, 6)])

    totals = import_hyblock(data_root)
    assert totals == {"ok": 0, "missing": 3, "skipped": 0, "error": 0}
    entries = read_latest(manifest_path(data_root))
    may = entries["hb_levels_1m", SYMBOL, "2026-05"]
    assert may.missing_days == ["2026-05-31"]
    assert entries["hb_levels_1m", SYMBOL, "2026-06"].sources == []
    pd.testing.assert_frame_equal(pd.read_parquet(may.path), pd.DataFrame({
        "ts": [start, start + MINUTE, start + 2 * MINUTE],
        "available_ts": [start + MINUTE, start + 2 * MINUTE, start + 3 * MINUTE],
        "long_lvl_count": [3.0, np.nan, np.nan], "short_lvl_count": [np.nan, 0.0, np.nan],
        "long_lvl_size": [100.0, np.nan, np.nan], "short_lvl_size": [200.0, np.nan, 2.0],
    }))


def test_map_import_uses_previous_close_and_keeps_last_whole_snapshot(data_root, write_csv, write_month, candle_row):
    start = midnight_ms(date(2026, 7, 1))
    variant = "all_leverage_all_positions"
    may = midnight_ms(date(2026, 5, 30)) // 1000
    write_csv("liquidationLevels", variant, "2026-05", [(may, may - 1800, 99, 1, "long", "low", 1800)])

    def level(hour, price, size, side):
        ts = (start + hour * HOUR) // 1000
        return ts, ts - 1800, price, size, side, "medium", 1800

    write_csv("liquidationLevels", variant, "2026-07", [level(0, 99.5, 1_000, "long"), level(1, 198, 5, "long")])
    snapshot = [level(0, price, size, side) for price, size, side in (
        (99, 10, "long"), (98, 20, "long"), (95, 30, "long"), (90, 50, "long"),
        (89, 1_000, "long"), (100, 1_000, "long"), (101, 1_000, "long"),
        (101, 1, "short"), (102, 2, "short"), (105, 3, "short"), (109, 20, "short"),
        (111, 1_000, "short"), (98, 1_000, "short"), (100.5, None, "short"),
    )]
    write_csv("liquidationLevels", variant, "2026-07", snapshot + [level(2, 299, 1, "long")], label="b")
    parse = DATASETS["klines_1m"].parse
    write_month("klines_1m", SYMBOL, "2026-06", parse(candle_row(start - MINUTE, close=100)))
    write_month("klines_1m", SYMBOL, "2026-07", parse(candle_row(start, close=200) + candle_row(start + 2 * HOUR, close=300)))

    assert import_hyblock(data_root, datasets=["hb_map_1h"]) == {"ok": 0, "missing": 3, "skipped": 0, "error": 0}
    entries = read_latest(manifest_path(data_root))
    without_klines = pd.read_parquet(entries["hb_map_1h", SYMBOL, "2026-05"].path)
    assert without_klines.ts.tolist() == [may * 1000] and without_klines.levels.tolist() == [1]
    assert without_klines.loc[0, "ref_price":"short_peak_dist"].isna().all()
    entry = entries["hb_map_1h", SYMBOL, "2026-07"]
    frame = pd.read_parquet(entry.path)
    assert frame.dtypes.astype(str).to_dict() == SCHEMAS["hb_map_1h"]
    assert frame.ts.tolist() == [start, start + HOUR, start + 2 * HOUR]
    assert (frame.available_ts == frame.ts + HOUR).all()
    assert frame.levels.tolist() == [len(snapshot), 1, 1]
    assert frame.ref_price.iloc[:2].tolist() == [100.0, 200.0]
    assert frame.loc[0, ["long_1pct", "long_2pct", "long_5pct"]].tolist() == [10.0, 30.0, 60.0]
    assert frame.loc[0, ["short_1pct", "short_2pct", "short_5pct"]].tolist() == [1.0, 3.0, 6.0]
    assert frame.loc[0, ["long_peak_dist", "short_peak_dist"]].tolist() == pytest.approx([0.1, 0.09])
    assert frame.loc[1, ["long_1pct", "short_1pct", "short_2pct", "short_5pct"]].tolist() == [5.0, 0.0, 0.0, 0.0]
    assert np.isnan(frame.short_peak_dist.iat[1])
    assert frame.loc[2, "ref_price":"short_peak_dist"].isna().all()


def test_import_reports_missing_expected_archive_folders(data_root, archive):
    with pytest.raises(FileNotFoundError, match="likidasyon.*tablolar"):
        import_hyblock(data_root, datasets=["hb_liq_1m"])
    (archive / "likidasyon" / "tablolar").mkdir(parents=True)
    with pytest.raises(FileNotFoundError, match="liquidation.*BTC.*binance_perp_stable"):
        import_hyblock(data_root, datasets=["hb_liq_1m"])
