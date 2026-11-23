from dataclasses import FrozenInstanceError, replace

import numpy as np
import pandas as pd
import pytest

from lab.data.convert import empty_frame
from lab.harness.api import METRIC_NAMES, on_bars
from lab.harness.bars import build_bars


def minute_data(minutes):
    ts = np.asarray(minutes, dtype="int64") * 60_000
    prices = 100 + np.asarray(minutes, dtype=float)
    trade = pd.DataFrame({"ts": ts, "symbol": "BTCUSDT", "open": prices, "high": prices + 2,
                          "low": prices - 1, "close": prices + 1, "volume": 2.0,
                          "quote_volume": 200.0, "trades": 3, "taker_buy_volume": 1.0,
                          "taker_buy_quote_volume": 100.0})
    return {"klines_1m": trade, "mark_1m": trade[["ts", "symbol", "open", "high", "low", "close"]]}


@pytest.mark.parametrize("timeframe,period", [("5m", 300_000), ("1h", 3_600_000)])
def test_resample_ohlcv_regular_grid(timeframe, period):
    data = minute_data([0, 1, 2, 3, 4, 120])
    bars = build_bars(data, ("BTCUSDT", "ETHUSDT"), timeframe, 0, 7_200_000)
    ctx = bars.ctx
    assert ctx.index.tolist() == list(range(0, 7_200_001, period))
    assert ctx.index.name == "ts" and ctx.index.dtype == "int64"
    assert ctx.open.iloc[0, 0] == 100 and ctx.close.iloc[0, 0] == 105
    assert ctx.high.iloc[0, 0] == 106 and ctx.low.iloc[0, 0] == 99
    assert ctx.volume.iloc[0, 0] == 10 and ctx.trades.iloc[0, 0] == 15
    assert ctx.quote_volume.iloc[0, 0] == 1000
    assert np.isnan(ctx.open.iloc[1, 0]) and ctx.volume.iloc[1, 0] == 0
    assert ctx.open.ETHUSDT.isna().all() and (ctx.volume.ETHUSDT == 0).all()
    assert all(dtype == "float64" for dtype in ctx.trades.dtypes)


def test_empty_data_grid_mark_fallback_and_optional_datasets():
    data = minute_data([0, 1])
    data["mark_1m"] = empty_frame("mark_1m").assign(symbol=pd.Series(dtype=str))
    ctx = build_bars(data, ("BTCUSDT",), "5m", 0, 600_000).ctx
    pd.testing.assert_frame_equal(ctx.mark_close, ctx.close)
    assert len(ctx.index) == 3
    with pytest.raises(AttributeError, match="funding"):
        _ = ctx.funding_rate
    with pytest.raises(AttributeError, match="funding"):
        _ = ctx.funding_interval_hours
    with pytest.raises(AttributeError, match="metrics_5m"):
        ctx.metric("oi")
    with pytest.raises(AttributeError, match="hb_liquidation"):
        ctx.hyblock("hb_liquidation")
    with pytest.raises(FrozenInstanceError):
        ctx.period_ms = 1


def test_features_use_settlement_and_available_timestamp_boundaries():
    data = minute_data([0, 5, 10, 15])
    data["funding"] = pd.DataFrame({"ts": [300_000, 600_000], "symbol": "BTCUSDT",
                                     "funding_rate": [0.01, 0.02], "funding_interval_hours": [8, 4]})
    data["metrics_5m"] = pd.DataFrame({"ts": [0, 300_000], "available_ts": [300_000, 600_001],
                                        "symbol": "BTCUSDT", **{name: [1.0, 2.0] for name in METRIC_NAMES}})
    ctx = build_bars(data, ("BTCUSDT", "ETHUSDT"), "5m", 0, 900_000).ctx
    assert np.isnan(ctx.funding_rate.iloc[0, 0])
    assert ctx.funding_rate.BTCUSDT.tolist()[1:] == [0.01, 0.02, 0.02]
    assert ctx.funding_interval_hours.BTCUSDT.tolist()[1:] == [8, 4, 4]
    assert ctx.metric("oi").BTCUSDT.tolist() == [1, 1, 2, 2]
    assert ctx.metric("oi").ETHUSDT.isna().all()
    copy = ctx.copy(2)
    copy.close.iloc[0, 0] = -1
    copy.funding_rate.iloc[1, 0] = -1
    copy.metric("oi").iloc[0, 0] = -1
    assert ctx.close.iloc[0, 0] != -1 and ctx.funding_rate.iloc[1, 0] == 0.01
    assert ctx.metric("oi").iloc[0, 0] == 1 and len(copy.index) == 2
    with pytest.raises(ValueError, match="Unknown metric"):
        ctx.metric("future")


def test_hyblock_filters_by_close_and_context_copy_isolates_rows():
    ctx = build_bars(minute_data([0, 1, 2]), ("BTCUSDT", "ETHUSDT"), "1m", 0, 120_000).ctx
    rows = pd.DataFrame({
        "symbol": ["BTCUSDT", "BTCUSDT", "ETHUSDT", "BTCUSDT"],
        "available_ts": [60_000, 120_000, 120_001, 180_001],
        "price": [3.0, 6.0, 9.0, 12.0],
    })
    ctx = replace(ctx, _hyblock={"hb_liquidation_levels": rows})
    visible = ctx.hyblock("hb_liquidation_levels")
    pd.testing.assert_frame_equal(visible, rows.iloc[:3])
    with pytest.raises(ValueError, match="Unknown hyblock dataset: hb_future"):
        ctx.hyblock("hb_future")
    with pytest.raises(AttributeError) as error:
        ctx.hyblock("hb_liquidation")
    assert str(error.value) == 'hyblock("hb_liquidation") requires DATASETS = ["hb_liquidation"]'
    assert ctx.copy(0).hyblock("hb_liquidation_levels").empty
    clone = ctx.copy(2)
    clone_rows = clone.hyblock("hb_liquidation_levels")
    pd.testing.assert_frame_equal(clone_rows, visible.iloc[:2])
    assert np.shares_memory(clone_rows.price.to_numpy(), visible.price.to_numpy())
    clone_rows.loc[1, "price"] = -1.0
    assert clone_rows.price.iloc[1] == -1.0 and visible.price.iloc[1] == 6.0


@pytest.mark.parametrize(("how", "first", "second"), [
    ("sum", 17, 0), ("last", 5, np.nan), ("first", 10, np.nan),
    ("max", 10, np.nan), ("min", 2, np.nan), ("mean", 17 / 3, np.nan), ("count", 3, 0),
])
def test_on_bars_uses_availability_and_observed_rows(how, first, second):
    symbols = ("BTCUSDT", "ETHUSDT", "SOLUSDT")
    ctx = build_bars(minute_data([0]), symbols, "5m", 0, 900_000).ctx
    rows = pd.DataFrame({
        "symbol": pd.Categorical(["BTCUSDT"] * 5 + ["ETHUSDT", "BTCUSDT"]),
        "available_ts": [299_999, 300_000, 300_000, 300_000, 300_001, 1_200_000, 1_200_001],
        "long_liquidation": [10.0, np.nan, 2.0, 5.0, np.nan, 4.0, 99.0],
    })
    result = on_bars(ctx, rows, "long_liquidation", how=how)
    expected = pd.DataFrame({
        "BTCUSDT": [first, second, np.nan, np.nan],
        "ETHUSDT": [np.nan, np.nan, np.nan, 1 if how == "count" else 4],
        "SOLUSDT": np.nan,
    }, index=ctx.index, dtype="float64")
    pd.testing.assert_frame_equal(result, expected)
    assert on_bars(ctx, rows.iloc[-1:], "long_liquidation", how).isna().all().all()
    if how in {"first", "last"}:
        unordered = rows.iloc[[4, 1, 2, 3, 0, 5, 6]]
        pd.testing.assert_frame_equal(on_bars(ctx, unordered, "long_liquidation", how), expected)
