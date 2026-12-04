from dataclasses import replace
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from lab.data import spool
from lab.data.convert import SCHEMAS, empty_frame, midnight_ms
from lab.data.load import load, zone_range
from lab.data.spool import concat_and_sort_hyblock, finalize_hyblock_frame, perturb_numeric_column
from lab.harness.api import on_bars
from lab.native.worker import StrategyGuard, check_hyblock_dependency, preload
from lab.schemas import EvidenceProtocol


def _reference_hyblock(data_root: Path, dataset: str, symbols: list[str], start: int, end: int, exchanges: list[str | None]):
    if len(exchanges) == 1:
        frame = load(data_root, dataset, symbols, start, end, exchange=exchanges[0])
    else:
        frame = pd.concat([load(data_root, dataset, symbols, start, end, exchange=ex) for ex in exchanges], ignore_index=True)
    frame = frame.loc[:, ["symbol", *SCHEMAS[dataset]]]
    strings = {name: "category" for name, dtype in frame.dtypes.items() if isinstance(dtype, pd.StringDtype)}
    frame = frame.astype(strings)
    return frame.sort_values("available_ts", kind="stable", ignore_index=True)


@pytest.mark.parametrize("threshold", [10_000, 2])
@pytest.mark.parametrize("overlapping", [False, True])
def test_streaming_hyblock_load_matches_reference_bit_for_bit(
    data_root: Path, write_month, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    threshold: int, overlapping: bool,
) -> None:
    monkeypatch.setattr(spool, "MMAP_ROW_THRESHOLD", threshold)
    monkeypatch.setattr(spool, "CHUNK_ROWS", 3)

    may = midnight_ms(date(2026, 5, 1))
    june = midnight_ms(date(2026, 6, 1))
    dataset = "hb_liquidation"

    for sym_i, symbol in enumerate(("ETHUSDT", "BTCUSDT")):
        # May: intentionally include ties and (when overlapping) a row with available_ts >= june
        may_rows = empty_frame(dataset).reindex([0, 1, 2]).assign(
            ts=[may + 120_000, may + 60_000, june if overlapping else may + 180_000],
            available_ts=[may + 180_000, may + 120_000, (june + 60_000) if overlapping else (may + 240_000)],
            exchange=["bybit_perp_coin", "binance_perp_stable", "okx_perp_coin"],
            variant=["2", "1", "7"],
            long_liquidation=[1.5 + sym_i, 2.5 + sym_i, np.nan],
            short_liquidation=[0.0, 3.0 + sym_i, 4.0 + sym_i],
            long_count=[1.0, 2.0, 0.0],
            short_count=[0.0, 1.0, 2.0],
        ).astype(SCHEMAS[dataset])
        june_rows = empty_frame(dataset).reindex([0, 1]).assign(
            ts=[june, june + 60_000],
            available_ts=[june + 60_000, june + 120_000],
            exchange=["binance_perp_stable", "bybit_perp_coin"],
            variant=["1", "3"],
            long_liquidation=[10.0 + sym_i, 20.0 + sym_i],
            short_liquidation=[5.0, 6.0],
            long_count=[3.0, 4.0],
            short_count=[1.0, 1.0],
        ).astype(SCHEMAS[dataset])
        write_month(dataset, symbol, "2026-05", may_rows)
        write_month(dataset, symbol, "2026-06", june_rows)

    start, end = may, june + 120_000
    cols = ["symbol", *SCHEMAS[dataset]]
    mmap_dir = tmp_path / "mmap"

    expected = _reference_hyblock(data_root, dataset, ["ETHUSDT", "BTCUSDT"], start, end, [None])
    actual = load(
        data_root, dataset, ["ETHUSDT", "BTCUSDT"], start, end,
        columns=cols, categorical_strings=True, mmap_dir=mmap_dir, order_by="available_ts",
    )
    actual = finalize_hyblock_frame(actual, cols, mmap_dir=mmap_dir, threshold=threshold)
    pd.testing.assert_frame_equal(actual, expected, check_exact=True)

    # Multi-exchange union parity (including one-shot generator streaming & chunked append_frame)
    exchanges = ["bybit_perp_coin", "binance_perp_stable"]
    expected_union = _reference_hyblock(data_root, dataset, ["ETHUSDT", "BTCUSDT"], start, end, exchanges)
    parts_gen = (
        load(
            data_root, dataset, ["ETHUSDT", "BTCUSDT"], start, end,
            exchange=ex, columns=cols, categorical_strings=True, mmap_dir=mmap_dir, order_by="available_ts",
        )
        for ex in exchanges
    )
    actual_union = concat_and_sort_hyblock(parts_gen, cols, mmap_dir=mmap_dir, threshold=threshold)
    pd.testing.assert_frame_equal(actual_union, expected_union, check_exact=True)

    # On POSIX, mmap files are unlinked immediately so no stale temp files remain.
    if spool.os.name != "nt" and mmap_dir.exists():
        assert list(mmap_dir.glob(".hyblock-mmap-*.bin")) == []


def test_streaming_load_preserves_nullable_int64_and_na_strings_under_mmap(
    data_root: Path, write_month, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(spool, "MMAP_ROW_THRESHOLD", 1)
    monkeypatch.setattr(spool, "CHUNK_ROWS", 2)

    june = midnight_ms(date(2026, 6, 1))
    dataset = "hb_liquidation_levels"
    rows = empty_frame(dataset).reindex([0, 1, 2]).assign(
        ts=[june, june + 3_600_000, june + 7_200_000],
        available_ts=[june + 3_600_000, june + 7_200_000, june + 10_800_000],
        exchange=["binance_perp_stable", "binance_perp_stable", "binance_perp_stable"],
        variant=["all", pd.NA, "all"],
        creation_ts=pd.array([june - 60_000, pd.NA, june], dtype="Int64"),
        price=[100.0, 101.0, 102.0],
        size=[5.0, 6.0, 7.0],
        side=["long", "short", pd.NA],
        leverage=["high", "med", "low"],
        open_duration=[10.0, np.nan, 30.0],
    ).astype(SCHEMAS[dataset])
    write_month(dataset, "BTCUSDT", "2026-06", rows)

    cols = ["symbol", *SCHEMAS[dataset]]
    expected = _reference_hyblock(data_root, dataset, ["BTCUSDT"], june, june + 10_800_000, [None])
    actual = load(
        data_root, dataset, ["BTCUSDT"], june, june + 10_800_000,
        columns=cols, categorical_strings=True, mmap_dir=tmp_path / "mmap", order_by="available_ts",
    )
    pd.testing.assert_frame_equal(actual, expected, check_exact=True)
    assert str(actual["creation_ts"].dtype) == "Int64"
    assert pd.isna(actual["creation_ts"].iloc[1])


@pytest.mark.parametrize("threshold", [10_000, 2])
@pytest.mark.parametrize("perturbation", ["zero", "reverse"])
def test_perturb_numeric_column_matches_exact_reference(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, threshold: int, perturbation: str,
) -> None:
    monkeypatch.setattr(spool, "CHUNK_ROWS", 3)
    mmap_dir = tmp_path / "perturb"

    for values in (
        np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0], dtype=np.float64),
        np.array([np.nan, 1.0, np.nan, 2.0, 3.0, np.inf, 4.0, np.nan], dtype=np.float64),
    ):
        series = pd.Series(values, name="v")
        expected = values.copy()
        finite = np.isfinite(expected)
        expected[finite] = 0.0 if perturbation == "zero" else expected[finite][::-1]

        perturbed, altered = perturb_numeric_column(series, perturbation, mmap_dir=mmap_dir, threshold=threshold)
        assert altered is True and perturbed is not None
        np.testing.assert_array_equal(perturbed.to_numpy(), expected)
        # All-finite zero perturbation must use a 0-stride broadcast view (8 bytes, not N*8).
        if perturbation == "zero" and np.isfinite(values).all():
            assert perturbed.to_numpy().strides == (0,)

    all_nan = pd.Series([np.nan, np.inf], name="v")
    perturbed, altered = perturb_numeric_column(all_nan, perturbation, mmap_dir=mmap_dir, threshold=threshold)
    assert altered is False and perturbed is None


def test_mmap_hyblock_works_inside_strategy_guard_and_dependency_check(
    data_root: Path, spec, bars_factory, write_month, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(spool, "MMAP_ROW_THRESHOLD", 1)
    start = zone_range(data_root, "research")[0]
    bars = bars_factory([100, 101, 102, 103], start=start)
    dataset = "hb_liquidation"
    rows = empty_frame(dataset).reindex([0, 1, 2, 3]).assign(
        ts=bars.ctx.index.to_numpy(),
        available_ts=bars.ctx.bar_close_ts.to_numpy(),
        exchange=["binance_perp_stable"] * 4,
        variant=["1"] * 4,
        long_liquidation=[1.0, 3.0, 2.0, 4.0],
        short_liquidation=[0.0, 0.0, 0.0, 0.0],
        long_count=[1.0, 1.0, 1.0, 1.0],
        short_count=[0.0, 0.0, 0.0, 0.0],
    ).astype(SCHEMAS[dataset])
    month = pd.Timestamp(start, unit="ms", tz="UTC").strftime("%Y-%m")
    write_month(dataset, "BTCUSDT", month, rows)

    cols = ["symbol", *SCHEMAS[dataset]]
    loaded = load(
        data_root, dataset, ["BTCUSDT"], start, int(bars.ctx.index[-1]),
        columns=cols, categorical_strings=True, mmap_dir=tmp_path / "mmap", order_by="available_ts",
    )
    ctx = replace(bars.ctx, _hyblock={dataset: loaded})
    evidence = EvidenceProtocol(
        eligible_variants=["p01"], observation="episode", block_days=1,
        research_min=1, validation_min=1, holdout_min=1, family_alpha=0.05,
        rationale="Verify mmap-backed Hyblock under StrategyGuard and dependency perturbation.",
    )
    spec = spec.model_copy(update={"data_inputs": [dataset], "evidence_protocol": evidence})

    preload("from lab.harness.api import on_bars\n")
    guard = StrategyGuard()

    def dependent(context, params):
        with guard.scope():
            raw = context.hyblock(dataset)
            values = on_bars(context, raw, "long_liquidation")
            return (values > 2).astype(float) * 0.1

    def reverse_only(context, params):
        with guard.scope():
            raw = context.hyblock(dataset)
            # Zeroing makes all sums 0, identical to <= 1.5 check unless we compare first vs last
            vals = on_bars(context, raw, "long_liquidation")
            return (vals.fillna(0.0).diff().fillna(0.0) > 0).astype(float) * 0.1

    assert not check_hyblock_dependency(data_root, spec, SimpleNamespace(target_weights=dependent), ctx, [("p01", {})])
    assert not check_hyblock_dependency(data_root, spec, SimpleNamespace(target_weights=reverse_only), ctx, [("p01", {})])
    # Original mmap-backed data must remain untouched.
    assert loaded["long_liquidation"].tolist() == [1.0, 3.0, 2.0, 4.0]
