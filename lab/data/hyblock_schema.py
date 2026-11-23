"""Source columns and availability rules for the Hyblock archive."""

from dataclasses import dataclass


MINUTE_MS = 60_000
HOUR_MS = 3_600_000


@dataclass(frozen=True)
class HyblockSpec:
    dataset: str
    columns: dict[str, tuple[str, str]]
    snapshot: bool = False

    @property
    def time_column(self) -> str:
        return "timestamp" if self.snapshot else "openDate"

    @property
    def availability_ms(self) -> int:
        return HOUR_MS if self.snapshot else MINUTE_MS

    @property
    def csv_dtypes(self) -> dict[str, str]:
        return {self.time_column: "int64", **{src: dtype for src, (_, dtype) in self.columns.items()}}

    @property
    def schema(self) -> dict[str, str]:
        return {"ts": "int64", "available_ts": "int64", "exchange": "string", "variant": "string",
                **dict(self.columns.values())}


HYBLOCK_ENDPOINTS = {
    "liquidation": HyblockSpec("hb_liquidation", {
        "longLiquidation": ("long_liquidation", "float64"),
        "shortLiquidation": ("short_liquidation", "float64"),
        "longCount": ("long_count", "float64"),
        "shortCount": ("short_count", "float64"),
    }),
    "liqLevelsCount": HyblockSpec("hb_liq_levels_count", {
        "longLiqLevelCount": ("long_liq_level_count", "float64"),
        "shortLiqLevelCount": ("short_liq_level_count", "float64"),
        "liqLevelCountDelta": ("liq_level_count_delta", "float64"),
    }),
    "liqLevelsSize": HyblockSpec("hb_liq_levels_size", {
        "longLiqLevelSize": ("long_liq_level_size", "float64"),
        "shortLiqLevelSize": ("short_liq_level_size", "float64"),
        "liqLevelSizeDelta": ("liq_level_size_delta", "float64"),
    }),
    "liquidationLevels": HyblockSpec("hb_liquidation_levels", {
        "creationDate": ("creation_ts", "Int64"),
        "price": ("price", "float64"),
        "size": ("size", "float64"),
        "side": ("side", "string"),
        "leverage": ("leverage", "string"),
        "openDuration": ("open_duration", "float64"),
    }, snapshot=True),
    "liquidationHeatmap": HyblockSpec("hb_liquidation_heatmap", {
        "startingPrice": ("starting_price", "float64"),
        "endingPrice": ("ending_price", "float64"),
        "side": ("side", "string"),
        "size": ("size", "float64"),
    }, snapshot=True),
    "openInterest": HyblockSpec("hb_open_interest", {
        "open": ("open", "float64"),
        "high": ("high", "float64"),
        "low": ("low", "float64"),
        "close": ("close", "float64"),
    }),
    "openInterestDelta": HyblockSpec("hb_open_interest_delta", {
        "openInterestDelta": ("open_interest_delta", "float64"),
    }),
}
