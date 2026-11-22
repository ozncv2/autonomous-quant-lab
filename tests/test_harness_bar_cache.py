from dataclasses import fields
import os
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from lab.data.convert import empty_frame, write_parquet
from lab.data.load import load, zone_range
from lab.data.manifest import ManifestEntry, append_entry
from lab.harness import bar_cache, runner
from lab.harness.api import HYBLOCK_FIELDS
from lab.harness.bars import build_bars
from lab.paths import paths_for
from lab.timeutil import utcnow


SYMBOLS = ("BTCUSDT", "ETHUSDT")


def context(root, timeframe="1h", datasets=("metrics_5m",)):
    strategy = SimpleNamespace(TIMEFRAME=timeframe, DATASETS=list(datasets), SYMBOLS=None)
    return runner._context(root, SimpleNamespace(symbols=None), strategy)[0]


def archives(root):
    return sorted((paths_for(root).data_dir / "cache" / "bars").glob("*/*.npz"))


def frames(bars, ctx=None):
    ctx = bars.ctx if ctx is None else ctx
    found = {field.name: getattr(ctx, field.name) for field in fields(ctx)
             if isinstance(getattr(ctx, field.name), pd.DataFrame)}
    found.update({"metric." + name: frame for name, frame in (ctx._metrics or {}).items()})
    found.update(ctx._hyblock or {})
    return found


def assert_same_values(left, right):
    assert left.keys() == right.keys()
    for name in left:
        pd.testing.assert_frame_equal(left[name], right[name], check_exact=True)


def assert_same_memory_order(left, right):
    # Row sums add in a different order for row-wise and column-wise storage.
    for name in left:
        a, b = left[name].to_numpy(), right[name].to_numpy()
        assert a.flags.c_contiguous == b.flags.c_contiguous, name
        assert np.array_equal(np.nansum(a, axis=1).view("int64"), np.nansum(b, axis=1).view("int64")), name


def no_load(*args, **kwargs):
    pytest.fail("Bars must come from the cache without reading market data")


@pytest.mark.parametrize("datasets", [(), ("metrics_5m",), ("funding", "metrics_5m")])
def test_cached_bars_equal_fresh_bars_in_values_and_memory_order(harness_root, monkeypatch, datasets):
    fresh = context(harness_root, datasets=datasets)
    assert len(archives(harness_root)) == 1
    monkeypatch.setattr(runner, "load", no_load)
    cached = context(harness_root, datasets=datasets)
    assert len(archives(harness_root)) == 1

    assert_same_values(frames(fresh), frames(cached))
    for name in ("mark_low", "mark_high", "funding"):
        pd.testing.assert_frame_equal(getattr(fresh, name), getattr(cached, name), check_exact=True)
    assert fresh.ctx.index.equals(cached.ctx.index) and fresh.ctx.index.name == cached.ctx.index.name
    pd.testing.assert_series_equal(fresh.ctx.bar_close_ts, cached.ctx.bar_close_ts, check_exact=True)
    assert (fresh.ctx.symbols, fresh.ctx.timeframe, fresh.ctx.period_ms) == (
        cached.ctx.symbols, cached.ctx.timeframe, cached.ctx.period_ms)

    # What the simulator reads directly, and what a strategy receives as its private copy.
    direct = ("open", "high", "low", "close", "mark_close")
    assert_same_memory_order({name: getattr(fresh.ctx, name) for name in direct},
                             {name: getattr(cached.ctx, name) for name in direct})
    assert_same_memory_order({"low": fresh.mark_low, "high": fresh.mark_high},
                             {"low": cached.mark_low, "high": cached.mark_high})
    stop = len(fresh.ctx.index) * 2 // 3
    for cut in (None, stop):
        assert_same_memory_order(frames(fresh, fresh.ctx.copy(cut)), frames(cached, cached.ctx.copy(cut)))


def test_a_replaced_month_is_rebuilt(harness_root):
    first = context(harness_root)
    path = paths_for(harness_root).data_dir / "parquet" / "klines_1m" / "BTCUSDT" / "2026-05.parquet"
    month = pd.read_parquet(path)
    month["close"] = month["close"] * 1.5
    write_parquet(month, path)

    second = context(harness_root)
    start, end = zone_range(harness_root, "all_open")
    datasets = ["klines_1m", "mark_1m", "funding", "metrics_5m"]
    data = {name: load(harness_root, name, SYMBOLS, start, end) for name in datasets}
    expected = build_bars(data, SYMBOLS, "1h", start, end, funding_signal=False)
    assert_same_values(frames(expected), frames(second))
    assert not first.ctx.close.equals(second.ctx.close)
    assert len(archives(harness_root)) == 2


def test_runner_uses_hyblock_datasets_and_restores_cached_features(data_root, write_month, monkeypatch):
    _, end = zone_range(data_root, "all_open")
    last_bar = end + 1 - 3_600_000
    liq = empty_frame("hb_liq_1m").reindex([0]).assign(ts=last_bar, available_ts=last_bar + 60_000, long_liq=10.0)
    hourly = empty_frame("hb_map_1h").reindex([0]).assign(
        ts=last_bar, available_ts=end + 1, long_1pct=20.0, ref_price=100.0, levels=5,
    )
    liq_path = write_month("hb_liq_1m", "BTCUSDT", "2026-06", liq)
    write_month("hb_map_1h", "BTCUSDT", "2026-06", hourly)
    append_entry(paths_for(data_root).data_dir / "manifest.jsonl", ManifestEntry(
        dataset="hb_liq_1m", symbol="BTCUSDT", month="2026-06", zone_dir="data", path=str(liq_path),
        rows=1, first_ts=last_bar, last_ts=last_bar, sources=[], missing_days=[], checksum_ok=True, written_at=utcnow(),
    ))
    assert runner.data_snapshot(data_root, ["hb_liq_1m"], SYMBOLS) != runner.data_snapshot(data_root, [], SYMBOLS)
    datasets = tuple(HYBLOCK_FIELDS)
    fresh = context(data_root, datasets=datasets)
    assert fresh.ctx.hyblock("hb_long_liq").BTCUSDT.loc[last_bar] == 10.0
    assert fresh.ctx.hyblock("hb_long_1pct").BTCUSDT.loc[last_bar] == 20.0
    assert fresh.ctx.hyblock("hb_long_lvl_count").isna().all().all()

    (archive,) = archives(data_root)
    monkeypatch.setattr(runner, "load", no_load)
    cached = context(data_root, datasets=datasets)
    assert_same_values(frames(fresh), frames(cached))
    assert_same_memory_order(frames(fresh, fresh.ctx.copy()), frames(cached, cached.ctx.copy()))
    restored = bar_cache._restore(archive, SYMBOLS, "1h", ["hb_liq_1m"], False)
    assert set(restored.ctx._hyblock) == set(HYBLOCK_FIELDS["hb_liq_1m"])


def test_a_damaged_archive_is_rebuilt_and_replaced(harness_root, monkeypatch):
    fresh = context(harness_root)
    (archive,) = archives(harness_root)
    archive.write_bytes(archive.read_bytes()[:100])
    rebuilt = context(harness_root)
    assert_same_values(frames(fresh), frames(rebuilt))
    monkeypatch.setattr(runner, "load", no_load)
    assert_same_values(frames(fresh), frames(context(harness_root)))
    assert archives(harness_root) == [archive]


def test_ranges_that_reach_the_holdout_are_never_cached(harness_root):
    start = zone_range(harness_root, "all_open")[0]
    holdout = zone_range(harness_root, "holdout")[0]
    directory = paths_for(harness_root).data_dir / "cache" / "bars"
    calls = []
    def build():
        calls.append(1)
        return "built"
    result = bar_cache.cached_bars(harness_root, directory, ["klines_1m"], SYMBOLS, "1h",
                                   start, holdout, False, build)
    assert result == "built" and calls == [1] and not directory.exists()


def test_least_recently_used_archives_are_removed_over_the_size_limit(harness_root, monkeypatch):
    context(harness_root, "1h")
    (hourly,) = archives(harness_root)
    context(harness_root, "4h")
    (four_hourly,) = [path for path in archives(harness_root) if path != hourly]
    os.utime(hourly, ns=(1_000_000_000, 1_000_000_000))
    os.utime(four_hourly, ns=(2_000_000_000, 2_000_000_000))
    context(harness_root, "1h")  # a hit marks the hourly archive as recently used
    monkeypatch.setattr(bar_cache, "MAX_CACHE_BYTES", hourly.stat().st_size + four_hourly.stat().st_size)
    context(harness_root, "1d")
    remaining = archives(harness_root)
    assert hourly in remaining and four_hourly not in remaining and len(remaining) == 2
    assert not four_hourly.parent.exists()
