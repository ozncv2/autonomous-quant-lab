"""The strategy contract. Each invocation receives its own copies of the data."""

from dataclasses import dataclass, fields

import pandas as pd


METRIC_NAMES = (
    "oi", "oi_value", "top_account_ls_ratio", "top_position_ls_ratio",
    "global_account_ls_ratio", "taker_buy_sell_ratio",
)
HYBLOCK_FIELDS = {
    "hb_liq_1m": ("hb_long_liq", "hb_short_liq", "hb_long_liq_n", "hb_short_liq_n",
                  "hb_long_liq_large", "hb_short_liq_large"),
    "hb_levels_1m": ("hb_long_lvl_count", "hb_short_lvl_count", "hb_long_lvl_size", "hb_short_lvl_size"),
    "hb_map_1h": ("hb_long_1pct", "hb_long_2pct", "hb_long_5pct",
                  "hb_short_1pct", "hb_short_2pct", "hb_short_5pct", "hb_long_peak_dist", "hb_short_peak_dist"),
}
HYBLOCK_NAMES = tuple(name for names in HYBLOCK_FIELDS.values() for name in names)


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

    def hyblock(self, name: str) -> pd.DataFrame:
        if name not in HYBLOCK_NAMES:
            raise ValueError(f"Unknown hyblock feature: {name}")
        if self._hyblock is None or name not in self._hyblock:
            dataset = next(dataset for dataset, names in HYBLOCK_FIELDS.items() if name in names)
            raise AttributeError(f'hyblock("{name}") requires DATASETS = ["{dataset}"]')
        return self._hyblock[name]

    def copy(self, stop: int | None = None) -> "StrategyContext":
        """Copy all frames, optionally keeping only bars before stop (exclusive)."""
        values = {}
        for field in fields(self):
            value = getattr(self, field.name)
            if isinstance(value, (pd.DataFrame, pd.Series)):
                value = value.iloc[:stop].copy(deep=True)
            elif isinstance(value, pd.Index):
                value = value[:stop].copy(deep=True)
            elif isinstance(value, dict):
                value = {name: frame.iloc[:stop].copy(deep=True) for name, frame in value.items()}
            values[field.name] = value
        return StrategyContext(**values)
