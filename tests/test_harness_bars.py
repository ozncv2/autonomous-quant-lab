from dataclasses import FrozenInstanceError

import numpy as np
import pandas as pd
import pytest

from lab.data.convert import empty_frame
from lab.harness.api import HYBLOCK_FIELDS, METRIC_NAMES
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
    with pytest.raises(AttributeError, match="hb_liq_1m"):
        ctx.hyblock("hb_long_liq")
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


@pytest.mark.parametrize("dataset,feature", [("hb_liq_1m", "long_liq"), ("hb_levels_1m", "long_lvl_count")])
def test_hyblock_flows_sum_by_bar_and_preserve_missing_values(dataset, feature):
    data = minute_data([0, 5, 10, 15, 20])
    frame = empty_frame(dataset).reindex(range(6)).assign(
        ts=[0, 60_000, 240_000, 300_000, 600_000, 1_200_000], symbol="BTCUSDT",
    )
    frame["available_ts"] = frame["ts"] + 60_000
    frame[feature] = [2.0, np.nan, 5.0, 6.0, np.nan, 0.0]
    data[dataset] = frame
    ctx = build_bars(data, ("BTCUSDT", "ETHUSDT"), "5m", 0, 1_200_000).ctx
    assert set(ctx._hyblock) == set(HYBLOCK_FIELDS[dataset])
    feature = f"hb_{feature}"
    # A bar whose rows are all null is quiet (0); a bar without any row stays NaN.
    np.testing.assert_equal(ctx.hyblock(feature).BTCUSDT.to_numpy(), [7.0, 6.0, 0.0, np.nan, 0.0])
    assert ctx.hyblock(feature).ETHUSDT.isna().all()
    other = ctx.hyblock(HYBLOCK_FIELDS[dataset][1])
    np.testing.assert_equal(other.BTCUSDT.to_numpy(), [0.0, 0.0, 0.0, np.nan, 0.0])
    assert other.ETHUSDT.isna().all()


def test_hyblock_map_asof_and_context_copy():
    data = minute_data([58, 59, 60])
    data["hb_map_1h"] = empty_frame("hb_map_1h").reindex([0]).assign(
        ts=0, available_ts=3_600_000, long_1pct=11.0, levels=1, symbol="BTCUSDT",
    )
    ctx = build_bars(data, ("BTCUSDT", "ETHUSDT"), "1m", 58 * 60_000, 3_600_000).ctx
    assert set(ctx._hyblock) == set(HYBLOCK_FIELDS["hb_map_1h"])
    feature = ctx.hyblock("hb_long_1pct")
    np.testing.assert_equal(feature.BTCUSDT.to_numpy(), [np.nan, 11.0, 11.0])
    assert feature.ETHUSDT.isna().all()
    with pytest.raises(ValueError, match="Unknown hyblock feature: hb_future"):
        ctx.hyblock("hb_future")
    with pytest.raises(AttributeError) as error:
        ctx.hyblock("hb_long_liq")
    assert str(error.value) == 'hyblock("hb_long_liq") requires DATASETS = ["hb_liq_1m"]'
    clone = ctx.copy(2)
    pd.testing.assert_frame_equal(clone.hyblock("hb_long_1pct"), feature.iloc[:2])
    clone.hyblock("hb_long_1pct").iloc[1, 0] = -1.0
    assert feature.iloc[1, 0] == 11.0
