from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from lab.harness.metrics import daily_returns, zone_metrics
from lab.harness.simulate import simulate


def test_metrics_known_daily_returns_and_best_month(bars_factory, brackets, trading):
    start = int(pd.Timestamp("2026-01-30", tz="UTC").timestamp() * 1000)
    bars = bars_factory([100] * 4, start=start, timeframe="1d")
    W = pd.DataFrame(0.0, index=bars.ctx.index, columns=bars.ctx.symbols)
    sim = simulate(bars, W, brackets, trading, 1)
    returns = np.array([0.1, -0.2, 0.05, 0.05])
    sim = replace(sim, r=pd.Series(returns, index=sim.index))
    end = int(bars.ctx.bar_close_ts.iloc[-1]) - 1
    metrics = zone_metrics(sim, start, end)
    d = daily_returns(sim, start, end)
    np.testing.assert_allclose(d, returns)
    net = np.prod(1 + returns) - 1
    assert metrics.net_return == pytest.approx(net)
    assert metrics.sharpe == pytest.approx(returns.mean() / returns.std(ddof=1) * np.sqrt(365))
    assert metrics.sortino == pytest.approx(returns.mean() / 0.1 * np.sqrt(365))
    assert metrics.max_drawdown == pytest.approx(0.2)
    assert metrics.cagr == pytest.approx((1 + net) ** (365 / 4) - 1)
    assert metrics.ex_best_month_net_return == pytest.approx(1.1 * 0.8 - 1)
    assert metrics.trades == 0 and metrics.win_rate is metrics.profit_factor is None


def test_zero_daily_variance_missing_calendar_days_and_single_month(bars_factory, brackets, trading):
    bars = bars_factory([100] * 2, timeframe="1d")
    sim = simulate(bars, pd.DataFrame(0, index=bars.ctx.index, columns=bars.ctx.symbols), brackets, trading, 1)
    metrics = zone_metrics(sim, 0, 4 * 86_400_000 - 1)
    d = daily_returns(sim, 0, 4 * 86_400_000 - 1)
    assert len(d) == 4 and (d == 0).all()
    assert metrics.sharpe == metrics.cagr == metrics.max_drawdown == 0
    assert metrics.sortino is metrics.ex_best_month_net_return is None
    assert metrics.exposure == metrics.turnover == 0
    assert metrics.best_month_share is None and metrics.best_symbol is None and metrics.episodes == 0


def test_entry_bars_and_episodes(bars_factory, brackets, trading):
    bars = bars_factory([[100, 100]] * 6, timeframe="1d")
    W = pd.DataFrame({"BTCUSDT": [1, 1, 0, 0, 0, 0], "ETHUSDT": [-1, -1, 0, 0, 1, 0]},
                     index=bars.ctx.index, dtype=float)
    sim = simulate(bars, W, brackets, trading, 2)
    end = int(bars.ctx.bar_close_ts.iloc[-1]) - 1
    m = zone_metrics(sim, 0, end)
    # X BTC = [0,1,1,0,0,0], ETH = [0,-1,-1,0,0,1]: basket at bar 1 counts once, ETH alone at bar 5.
    assert m.trades == 3 and m.entry_bars == 2 and m.episodes == 2

    bars5 = bars_factory([[100, 100]] * 5, timeframe="1d")
    W = pd.DataFrame({"BTCUSDT": [1, 1, 1, 0, 0], "ETHUSDT": [0, 1, 1, 0, 0]},
                     index=bars5.ctx.index, dtype=float)
    sim = simulate(bars5, W, brackets, trading, 2)
    m = zone_metrics(sim, 0, int(bars5.ctx.bar_close_ts.iloc[-1]) - 1)
    # ETH opens while BTC is still held: two entry bars, one episode.
    assert m.entry_bars == 2 and m.episodes == 1

    bars4 = bars_factory([100] * 4, timeframe="1d")
    flip = pd.DataFrame({"BTCUSDT": [1, -1, 0, 0]}, index=bars4.ctx.index, dtype=float)
    m = zone_metrics(simulate(bars4, flip, brackets, trading, 1), 0, int(bars4.ctx.bar_close_ts.iloc[-1]) - 1)
    # X = [0, 1, -1, 0]: the flip is a new trade and entry bar but not a new episode.
    assert m.trades == 2 and m.entry_bars == 2 and m.episodes == 1


def test_price_pnl_and_best_symbol_share(bars_factory, brackets, trading):
    free = replace(trading, taker_fee=0, slippage_bps=0)
    bars = bars_factory([[100, 100], [100, 100], [110, 95], [110, 95]], timeframe="1d")
    W = pd.DataFrame({"BTCUSDT": [0.5] * 4, "ETHUSDT": [-0.5] * 4}, index=bars.ctx.index, dtype=float)
    sim = simulate(bars, W, brackets, free, 1)
    m = zone_metrics(sim, 0, int(bars.ctx.bar_close_ts.iloc[-1]) - 1)
    # BTC: 0.5 * 10% = 0.05; ETH: -0.5 * -5% = 0.025.
    assert m.price_pnl == pytest.approx(0.075)
    assert m.best_symbol == "BTCUSDT" and m.best_symbol_share == pytest.approx(0.05 / 0.075)


def test_best_month_share(bars_factory, brackets, trading):
    start = int(pd.Timestamp("2026-01-30", tz="UTC").timestamp() * 1000)
    bars = bars_factory([100] * 4, start=start, timeframe="1d")
    sim = simulate(bars, pd.DataFrame(0.0, index=bars.ctx.index, columns=bars.ctx.symbols), brackets, trading, 1)
    end = int(bars.ctx.bar_close_ts.iloc[-1]) - 1
    sim = replace(sim, r=pd.Series([0.1, 0.02, 0.05, -0.01], index=sim.index))
    # January 0.12, February 0.04, total 0.16.
    assert zone_metrics(sim, start, end).best_month_share == pytest.approx(0.75)
    # These returns sum to exactly zero after the daily compounding calculation.
    sim = replace(sim, r=pd.Series([0.125, -0.25, 0.0625, 0.0625], index=sim.index))
    assert zone_metrics(sim, start, end).best_month_share is None


def test_trade_entries_full_pnl_and_zone_boundary(bars_factory, brackets, trading):
    bars = bars_factory([100] * 8, timeframe="1d")
    W = pd.DataFrame([1, 2, -1, -1, 0, 1, 0, 0], index=bars.ctx.index, columns=bars.ctx.symbols)
    sim = simulate(bars, W, brackets, replace(trading, taker_fee=0, slippage_bps=0), 2)
    # Executed path: flat, long, resized long, short, short, flat, long, flat.
    symbol_returns = pd.DataFrame([0, 0.1, -0.01, -0.02, 0.03, 0, 0.05, 0],
                                   index=sim.index, columns=sim.X.columns)
    sim = replace(sim, symbol_returns=symbol_returns,
                  r=(sim.X * symbol_returns).sum(axis=1))
    metrics = zone_metrics(sim, 0, 8 * 86_400_000 - 1)
    assert metrics.trades == 3 and metrics.win_rate == pytest.approx(2 / 3)
    assert metrics.profit_factor == pytest.approx((0.08 + 0.05) / 0.01)
    assert metrics.exposure == pytest.approx(5 / 8)
    assert metrics.turnover == pytest.approx(8 / (8 / 365))
    # The open trade contributes to mark-to-market return, with no realized outcome yet.
    first_zone = zone_metrics(sim, sim.index[1], sim.index[1])
    assert first_zone.trades == 1 and first_zone.closed_trades == 0
    assert first_zone.net_return == pytest.approx(0.1)
    assert first_zone.win_rate is first_zone.profit_factor is None
    assert zone_metrics(sim, sim.index[2], sim.index[2]).trades == 0
    # A flip closes the carried-in long and starts a short. A flat exit only closes.
    flip = zone_metrics(sim, sim.index[3], sim.index[3])
    assert flip.trades == flip.closed_trades == 1 and flip.win_rate == 1
    exit_zone = zone_metrics(sim, sim.index[5], sim.index[5])
    assert exit_zone.trades == 0 and exit_zone.closed_trades == 1 and exit_zone.win_rate == 0


def test_exit_and_flip_costs_are_attributed_to_their_trades(bars_factory, brackets, trading):
    bars = bars_factory([100] * 5)
    W = pd.DataFrame([1, -1, 0, 0, 0], index=bars.ctx.index, columns=bars.ctx.symbols)
    paid = replace(trading, taker_fee=0.01, slippage_bps=0)
    sim = simulate(bars, W, brackets, paid, 1)
    # Each trade earns 0.015 gross but pays 0.02 for entry and exit.
    R = pd.DataFrame([0, 0.015, -0.015, 0, 0], index=sim.index, columns=sim.X.columns)
    sim = replace(sim, symbol_returns=R)
    metrics = zone_metrics(sim, 0, sim.equity.index[-1] - 1)
    assert metrics.trades == 2 and metrics.win_rate == 0 and metrics.profit_factor == 0
    assert metrics.fees_paid == pytest.approx(0.04)
    flipped = zone_metrics(sim, sim.index[2], sim.index[2])
    assert flipped.closed_trades == 1 and flipped.win_rate == flipped.profit_factor == 0


def test_liquidation_closes_trades_at_the_adverse_mark_and_charges_the_fee(bars_factory, brackets, trading):
    # Both legs enter on bar 1. Only BTC crosses the maintenance threshold on bar 2;
    # the liquidation fee turns ETH's small price gain into a losing trade too.
    bars = bars_factory([[100, 100], [100, 100], [100, 100.2], [110, 110]],
                        mark_low=[[100, 100], [100, 100], [95, 100.2], [110, 110]])
    weights = pd.DataFrame([[20, 0.5]] * 4, index=bars.ctx.index, columns=bars.ctx.symbols)
    sim = simulate(bars, weights, brackets, trading, 21)
    assert sim.liquidated_at == sim.index[2]
    earlier = zone_metrics(sim, sim.index[0], sim.index[1])
    assert earlier.closed_trades == 0 and earlier.win_rate is None
    hit = zone_metrics(sim, sim.index[2], sim.index[2])
    assert hit.trades == 0 and hit.closed_trades == 2 and hit.win_rate == hit.profit_factor == 0
    assert sim.liquidation_pnl.sum() == pytest.approx(sim.r.iloc[2])
    assert zone_metrics(sim, sim.index[0], sim.index[-1]).closed_trades == 2


def test_zone_after_liquidation_and_zero_cagr(bars_factory, brackets, trading):
    bars = bars_factory([100] * 5, mark_low=[100, 97, 100, 100, 100])
    sim = simulate(bars, pd.DataFrame(50, index=bars.ctx.index, columns=bars.ctx.symbols),
                   brackets, trading, 50)
    during = zone_metrics(sim, 0, sim.index[2])
    assert during.cagr == -1 and during.max_drawdown == 1
    after = zone_metrics(sim, sim.index[2], sim.equity.index[-1] - 1)
    assert after.net_return == -1 and after.sharpe == 0 and after.max_drawdown == 1
    assert after.trades == 0 and after.liquidations == 1
    assert after.fees_paid == after.funding_paid == 0
    assert after.cagr is after.exposure is after.turnover is None
