"""The strategy contract. Each invocation receives its own copies of the data."""

from dataclasses import dataclass, fields

import pandas as pd

from lab.data.catalog import HYBLOCK_DATASETS

METRIC_NAMES = (
    "oi", "oi_value", "top_account_ls_ratio", "top_position_ls_ratio",
    "global_account_ls_ratio", "taker_buy_sell_ratio",
)


def _available_rows(frame: pd.DataFrame, closes: pd.Series) -> pd.DataFrame:
    count = 0 if closes.empty else frame["available_ts"].searchsorted(closes.iat[-1], side="right")
    return frame.iloc[:count]


@dataclass(frozen=True)
class StrategyContext:
    symbols: tuple[str, ...]
    timeframe: str
    period_ms: int
    index: pd.Index
    bar_close_ts: pd.Series
    open: pd.DataFrame
    high: pd.DataFrame
    low: pd.DataFrame
    close: pd.DataFrame
    volume: pd.DataFrame
    quote_volume: pd.DataFrame
    taker_buy_volume: pd.DataFrame
    taker_buy_quote_volume: pd.DataFrame
    trades: pd.DataFrame
    mark_close: pd.DataFrame
    _funding_rate: pd.DataFrame | None = None
    _funding_interval_hours: pd.DataFrame | None = None
    _metrics: dict[str, pd.DataFrame] | None = None
    _hyblock: dict[str, pd.DataFrame] | None = None
    _external: dict[str, pd.DataFrame] | None = None

    @property
    def funding_rate(self) -> pd.DataFrame:
        if self._funding_rate is None:
            raise AttributeError('funding_rate requires DATASETS = ["funding"]')
        return self._funding_rate

    @property
    def funding_interval_hours(self) -> pd.DataFrame:
        if self._funding_interval_hours is None:
            raise AttributeError('funding_interval_hours requires DATASETS = ["funding"]')
        return self._funding_interval_hours

    def metric(self, name: str) -> pd.DataFrame:
        if self._metrics is None:
            raise AttributeError('metric() requires DATASETS = ["metrics_5m"]')
        if name not in METRIC_NAMES:
            raise ValueError(f"Unknown metric: {name}")
        return self._metrics[name]

    def hyblock(self, dataset: str) -> pd.DataFrame:
        """Return the declared dataset's raw rows available by the final bar close."""
        if dataset not in HYBLOCK_DATASETS:
            raise ValueError(f"Unknown hyblock dataset: {dataset}")
        if self._hyblock is None or dataset not in self._hyblock:
            raise AttributeError(f'hyblock("{dataset}") requires DATASETS = ["{dataset}"]')
        return _available_rows(self._hyblock[dataset], self.bar_close_ts)

    def extra(self, dataset: str) -> pd.DataFrame:
        if self._external is None or dataset not in self._external:
            raise AttributeError(f'extra("{dataset}") requires a registered DATASETS entry')
        return _available_rows(self._external[dataset], self.bar_close_ts)

    def copy(self, stop: int | None = None) -> "StrategyContext":
        """Copy all frames, optionally keeping only bars before stop (exclusive)."""
        values = {}
        for field in fields(self):
            value = getattr(self, field.name)
            if isinstance(value, (pd.DataFrame, pd.Series)):
                value = value.iloc[:stop].copy(deep=True)
            elif isinstance(value, pd.Index):
                value = value[:stop].copy(deep=True)
            elif field.name in {"_hyblock", "_external"} and value is not None:
                closes = self.bar_close_ts.iloc[:stop]
                value = {name: _available_rows(frame, closes).copy(deep=field.name == "_external")
                         for name, frame in value.items()}
            elif isinstance(value, dict):
                value = {name: frame.iloc[:stop].copy(deep=True) for name, frame in value.items()}
            values[field.name] = value
        return StrategyContext(**values)


def on_bars(ctx: StrategyContext, rows: pd.DataFrame, column: str, how: str = "sum") -> pd.DataFrame:
    """Reduce rows by symbol and the first bar close at or after their availability."""
    if how not in {"sum", "last", "first", "max", "min", "mean", "count"}:
        raise ValueError(f"Unknown bar aggregation: {how}")
    if how in {"first", "last"} and not rows["available_ts"].is_monotonic_increasing:
        rows = rows.sort_values("available_ts", kind="stable")
    bars = ctx.bar_close_ts.to_numpy().searchsorted(rows["available_ts"].to_numpy(), side="left")
    present = bars < len(ctx.index)
    if not present.any():
        return pd.DataFrame(float("nan"), index=ctx.index, columns=ctx.symbols, dtype="float64")
    values = rows[column].iloc[present]
    grouped = values.groupby([bars[present], rows["symbol"].array[present]], sort=False, observed=True).agg(how)
    wide = grouped.unstack().reindex(index=range(len(ctx.index)), columns=list(ctx.symbols)).astype("float64")
    wide.index = ctx.index
    return wide
