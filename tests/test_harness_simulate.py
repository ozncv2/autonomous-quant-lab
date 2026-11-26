from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from lab.harness.metrics import zone_metrics
from lab.harness.simulate import InvalidWeights, simulate


def weights(bars, values):
    return pd.DataFrame(np.asarray(values).reshape(len(bars.ctx.index), -1),
                        index=bars.ctx.index, columns=bars.ctx.symbols)


def test_next_open_known_return_and_entry_cost(bars_factory, brackets, trading):
    bars = bars_factory([90, 100, 110, 121], close=[90, 100, 110, 133.1])
    free = replace(trading, taker_fee=0, slippage_bps=0)
    sim = simulate(bars, weights(bars, [1, 1, 1, 1]), brackets, free, 1)
    assert sim.X.BTCUSDT.tolist() == [0, 1, 1, 1]
    assert sim.equity.iloc[-1] - 1 == pytest.approx(133.1 / 100 - 1)
    paid = simulate(bars, weights(bars, [1, 1, 1, 1]), brackets, trading, 1)
    rate = trading.taker_fee + trading.slippage_bps / 10000
    assert paid.cost.sum() == pytest.approx(rate)
    assert paid.equity.iloc[-1] == pytest.approx((1.1 - rate) * 1.1 * 1.1)
    assert len(paid.equity) == len(sim.index) + 1
    assert paid.equity.index[-1] == bars.ctx.bar_close_ts.iloc[-1]


def test_funding_settlement_intervals_and_sign(bars_factory, brackets, trading):
    period = 3_600_000
    bars = bars_factory([100] * 4, funding=[(-1, "BTCUSDT", 1), (period, "BTCUSDT", 0.01),
                                            (2 * period - 1, "BTCUSDT", 0.02),
                                            (4 * period, "BTCUSDT", 1)])
    free = replace(trading, taker_fee=0, slippage_bps=0)
    long = simulate(bars, weights(bars, [1] * 4), brackets, free, 1)
    short = simulate(bars, weights(bars, [-1] * 4), brackets, free, 1)
    # X = [0, 1, 1, 1]: the settlement at `period` coincides with the entry at bar 1 and is paid by
    # the flat position before it; the one inside bar 1 is paid by the new position.
    assert long.fund.tolist() == pytest.approx([0, 0.02, 0, 0])
    assert long.r.sum() == pytest.approx(-0.02) and short.r.sum() == pytest.approx(0.02)


def test_funding_at_bar_open_is_paid_by_position_held_before_the_trade(bars_factory, brackets, trading):
    period = 3_600_000
    free = replace(trading, taker_fee=0, slippage_bps=0)
    events = [(0, "BTCUSDT", 0.5), (2 * period, "BTCUSDT", 0.01)]
    bars = bars_factory([100] * 4, funding=events)
    # Exit at 2*period: X = [0, 1, 0, 0]; the position held until 2*period pays that settlement.
    exit_at = simulate(bars, weights(bars, [1, 0, 0, 0]), brackets, free, 1)
    assert exit_at.X.BTCUSDT.tolist() == [0, 1, 0, 0]
    assert exit_at.fund.tolist() == pytest.approx([0, 0.01, 0, 0])
    # Entry at 2*period: X = [0, 0, 1, 1]; the new position does not pay it.
    enter_at = simulate(bars, weights(bars, [0, 1, 1, 1]), brackets, free, 1)
    assert enter_at.X.BTCUSDT.tolist() == [0, 0, 1, 1]
    assert enter_at.fund.tolist() == pytest.approx([0, 0, 0, 0])
    # A settlement at the first bar open (ts 0) is paid by nobody and must not wrap to the last bar.
    always = simulate(bars, weights(bars, [1] * 4), brackets, free, 1)
    assert always.fund.tolist() == pytest.approx([0, 0.01, 0, 0])


def test_turnover_cost_stress_and_extra_delay(bars_factory, brackets, trading):
    bars = bars_factory([100] * 5)
    W = weights(bars, [1, -1, 0.5, 0, 0])
    sim = simulate(bars, W, brackets, trading, 1)
    rate = trading.taker_fee + trading.slippage_bps / 10000
    assert sim.turnover.tolist() == [0, 1, 2, 1.5, 0.5]
    np.testing.assert_allclose(sim.cost, sim.turnover * rate)
    stress = simulate(bars, W, brackets, trading, 1, cost_multiplier=1.5)
    np.testing.assert_allclose(stress.cost, sim.cost * 1.5)
    delayed = simulate(bars, W, brackets, trading, 1, extra_delay=1)
    assert delayed.X.BTCUSDT.tolist() == [0, 0, 1, -1, 0.5]


def test_nan_open_defers_trade_and_preserves_existing_position(bars_factory, brackets, trading):
    bars = bars_factory([np.nan, np.nan, 100, np.nan, 100])
    sim = simulate(bars, weights(bars, [1, 1, -1, -1, 0]), brackets, trading, 1)
    assert sim.X.BTCUSDT.tolist() == [0, 0, 1, 1, -1]
    assert np.isfinite(sim.r).all()


def test_missing_weights_nan_count_and_invalid_outputs(bars_factory, brackets, trading):
    bars = bars_factory([[100, 100]] * 4)
    W = pd.DataFrame({"BTCUSDT": [1.0, np.nan]}, index=bars.ctx.index[:2])
    sim = simulate(bars, W, brackets, trading, 1)
    assert sim.nan_weights == 1 and sim.X.ETHUSDT.sum() == 0
    assert sim.X.BTCUSDT.tolist() == [0, 1, 0, 0]
    nullable = simulate(bars, W.astype("Float64"), brackets, trading, 1)
    assert nullable.nan_weights == 1
    pd.testing.assert_frame_equal(sim.X, nullable.X)
    for invalid in (weights(bars, [[1, 1]] * 4), weights(bars, [[np.inf, 0]] * 4),
                    W.rename(columns={"BTCUSDT": "UNKNOWN"}), W.set_axis([1, 2]),
                    pd.concat([W, W]), W.astype(str), [1, 2]):
        with pytest.raises(InvalidWeights):
            simulate(bars, invalid, brackets, trading, 1)


def test_bracket_clips_at_initial_capital_and_caps_are_exclusive(bars_factory, brackets, trading):
    bars = bars_factory([100] * 3)
    sim = simulate(bars, weights(bars, [120] * 3), brackets, trading, 150)
    assert sim.X.BTCUSDT.tolist() == [0, 75, 75] and sim.clipped_cells == 2
    first = {**brackets["BTCUSDT"][0], "bracketNotionalCap": 10_000, "maxOpenPosLeverage": 2}
    second = {**first, "bracketNotionalFloor": 10_000, "bracketNotionalCap": 20_000,
              "maxOpenPosLeverage": 0.5}
    tiers = {"BTCUSDT": [first, second]}
    sim = simulate(bars, weights(bars, [1] * 3), tiers, trading, 2)
    assert sim.X.BTCUSDT.tolist() == [0, 0.5, 0.5]


@pytest.mark.parametrize("leverage,liquidated", [(50, True), (2, False)])
def test_account_liquidation_on_adverse_mark_move(bars_factory, brackets, trading, leverage, liquidated):
    bars = bars_factory([100] * 5, mark_low=[100, 97, 100, 100, 100])
    sim = simulate(bars, weights(bars, [leverage] * 5), brackets, trading, leverage)
    assert (sim.liquidated_at is not None) == liquidated
    metrics = zone_metrics(sim, 0, bars.ctx.bar_close_ts.iloc[-1] - 1)
    assert metrics.liquidations == int(liquidated)
    if liquidated:
        assert sim.liquidated_at == bars.ctx.index[1]
        assert sim.equity.iloc[-1] == 0
        assert (sim.r.iloc[2:] == 0).all() and (sim.X.iloc[2:] == 0).all().all()
        assert sim.cost.iloc[2:].sum() == sim.fund.iloc[2:].sum() == 0


def test_cross_margin_short_and_maintenance_cumulative_amount(bars_factory, brackets, trading):
    bars = bars_factory([[100, 100]] * 4, mark_high=[[100, 100], [103, 103], [100, 100], [100, 100]])
    free = replace(trading, taker_fee=0, slippage_bps=0)
    sim = simulate(bars, weights(bars, [[-25, -25]] * 4), brackets, free, 50)
    assert sim.liquidated_at == bars.ctx.index[1]
    # Equity can remain positive at the maintenance threshold; cum is in USDT.
    one = bars_factory([100] * 3, mark_low=[100, 99, 100])
    tiers = {"BTCUSDT": [{**brackets["BTCUSDT"][0], "bracketMaintenanceMarginRate": 0.02}]}
    hit = simulate(one, weights(one, [50] * 3), tiers, free, 50)
    assert hit.liquidated_at is not None
    tiers["BTCUSDT"][0]["cumFastMaintenanceAmount"] = 10_000
    safe = simulate(one, weights(one, [50] * 3), tiers, free, 50)
    assert safe.liquidated_at is None
