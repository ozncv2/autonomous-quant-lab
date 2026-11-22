"""UTC aligned bars and features available at each bar's close."""

from dataclasses import dataclass
import re

import numpy as np
import pandas as pd

from lab.harness.api import HYBLOCK_FIELDS, METRIC_NAMES, StrategyContext


TIMEFRAMES = ("1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d")
PRICE_AGG = {"open": "first", "high": "max", "low": "min", "close": "last"}
VOLUMES = ("volume", "quote_volume", "taker_buy_volume", "taker_buy_quote_volume", "trades")


@dataclass(frozen=True)
class Bars:
    ctx: StrategyContext
    mark_low: pd.DataFrame
    mark_high: pd.DataFrame
    funding: pd.DataFrame


def period_ms(timeframe: str) -> int:
    match = re.fullmatch(r"([1-9]\d*)(m|h|d)", timeframe)
    if match is None:
        raise ValueError(f"Invalid timeframe: {timeframe}")
    return int(match[1]) * {"m": 60_000, "h": 3_600_000, "d": 86_400_000}[match[2]]


def _resample(frame, index, symbols, period, *, trade):
    aggregation = {**PRICE_AGG, **({name: "sum" for name in VOLUMES} if trade else {})}
    if frame.empty:
        return {name: pd.DataFrame(0.0 if name in VOLUMES else np.nan,
                                  index=index, columns=symbols) for name in aggregation}
    frame = frame.sort_values("ts", kind="stable").assign(ts=lambda x: x.ts // period * period)
    grouped = frame.groupby(["ts", "symbol"], sort=True).agg(aggregation)
    result = {}
    for name in aggregation:
        wide = grouped[name].unstack("symbol").reindex(index=index, columns=list(symbols))
        if name in VOLUMES:
            wide = wide.fillna(0.0)
        result[name] = wide.astype("float64").rename_axis(columns=None)
    return result


def _flow_sum(
    frame: pd.DataFrame, index: pd.Index, symbols: tuple[str, ...], period: int, names: tuple[str, ...],
) -> dict[str, pd.DataFrame]:
    """Sum each bar's minutes; nulls count as zero, and a bar without any source row stays NaN.

    Hyblock writes a row with empty values for a minute in which nothing happened, so an all-null
    bar is a quiet bar; a real archive gap has no rows at all and stays NaN.
    """
    grouped = (frame.assign(ts=frame["ts"] // period * period)
               .groupby(["ts", "symbol"])[list(names)].sum(min_count=0))
    return {
        name: (grouped[name].unstack("symbol").reindex(index=index, columns=list(symbols))
               .astype("float64").rename_axis(columns=None))
        for name in names
    }


def _asof(frame, index, symbols, closes, key, names, *, exact):
    result = {name: pd.DataFrame(np.nan, index=index, columns=symbols) for name in names}
    left = pd.DataFrame({key: closes.to_numpy()})
    for symbol in symbols:
        right = (frame.loc[frame.symbol == symbol, [key, *names]]
                 .sort_values(key, kind="stable").drop_duplicates(key, keep="last"))
        if right.empty:
            continue
        aligned = pd.merge_asof(left, right, on=key, allow_exact_matches=exact)
        for name in names:
            result[name][symbol] = aligned[name].to_numpy(dtype="float64")
    return result


def build_bars(
    data: dict[str, pd.DataFrame], symbols: tuple[str, ...], timeframe: str,
    start_ms: int, end_ms: int, funding_signal: bool = True,
) -> Bars:
    """Build bars. Funding in `data` is always settled; it reaches the strategy only if `funding_signal`."""
    period = period_ms(timeframe)
    index = pd.Index(np.arange(start_ms // period * period, end_ms // period * period + 1,
                               period, dtype="int64"), name="ts")
    closes = pd.Series(index.to_numpy() + period, index=index, name="bar_close_ts")
    trade = _resample(data["klines_1m"], index, symbols, period, trade=True)
    mark = _resample(data["mark_1m"], index, symbols, period, trade=False)
    extras = {}
    if "funding" in data and funding_signal:
        funding = _asof(data["funding"], index, symbols, closes, "ts",
                        ("funding_rate", "funding_interval_hours"), exact=False)
        extras.update({"_" + name: frame for name, frame in funding.items()})
    if "metrics_5m" in data:
        extras["_metrics"] = _asof(data["metrics_5m"], index, symbols, closes,
                                  "available_ts", METRIC_NAMES, exact=True)
    hyblock = {}
    for dataset, names in HYBLOCK_FIELDS.items():
        if dataset not in data:
            continue
        columns = tuple(name.removeprefix("hb_") for name in names)
        if dataset == "hb_map_1h":
            aligned = _asof(data[dataset], index, symbols, closes, "available_ts", columns, exact=True)
        else:
            aligned = _flow_sum(data[dataset], index, symbols, period, columns)
        hyblock.update({f"hb_{name}": frame for name, frame in aligned.items()})
    if hyblock:
        extras["_hyblock"] = hyblock
    ctx = StrategyContext(
        symbols=symbols, timeframe=timeframe, period_ms=period, index=index,
        bar_close_ts=closes, **trade, mark_close=mark["close"].fillna(trade["close"]), **extras,
    )
    funding = data.get("funding", pd.DataFrame(columns=["ts", "symbol", "funding_rate"]))
    return Bars(ctx, mark["low"], mark["high"], funding.copy(deep=True))
