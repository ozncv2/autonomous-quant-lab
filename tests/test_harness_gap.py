"""A price move inside a data gap must reach the portfolio return."""

import numpy as np
import pandas as pd

from lab.harness import simulate as sim_module


class _Ctx:
    def __init__(self, opens: list[float], closes: list[float]) -> None:
        index = pd.Index(np.arange(len(opens), dtype="int64") * 60_000, name="ts")
        self.index = index
        self.symbols = ("AAAUSDT",)
        self.open = pd.DataFrame({"AAAUSDT": opens}, index=index, dtype="float64")
        self.close = pd.DataFrame({"AAAUSDT": closes}, index=index, dtype="float64")
        self.low = self.open
        self.high = self.open
        self.bar_close_ts = pd.Series(index.to_numpy() + 60_000, index=index)


class _Bars:
    def __init__(self, ctx: _Ctx) -> None:
        self.ctx = ctx
        self.funding = pd.DataFrame({"symbol": pd.Series(dtype="string"),
                                     "ts": pd.Series(dtype="int64"),
                                     "funding_rate": pd.Series(dtype="float64")})
        self.mark_low = ctx.open * np.nan
        self.mark_high = ctx.open * np.nan


class _Trading:
    initial_capital_usdt = 10_000.0
    taker_fee = 0.0
    slippage_bps = 0.0
    liquidation_fee = 0.005


def test_move_during_missing_bars_is_booked() -> None:
    # 100 -> (gap) -> 110: a constant long of 1x must earn +10% overall.
    opens = [100.0, 100.0, np.nan, np.nan, 110.0, 110.0]
    ctx = _Ctx(opens, opens)
    brackets = {"AAAUSDT": [{"bracketNotionalCap": 1e12, "maxOpenPosLeverage": 100,
                             "bracketMaintenanceMarginRate": 0.004, "cumFastMaintenanceAmount": 0}]}
    weights = pd.DataFrame({"AAAUSDT": 1.0}, index=ctx.index)
    result = sim_module.simulate(_Bars(ctx), weights, brackets, _Trading(), leverage=1.0)
    assert np.isclose(result.equity.iloc[-1], 1.10)
