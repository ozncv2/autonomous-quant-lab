"""Daily risk statistics and complete-trade attribution by zone."""

import numpy as np
import pandas as pd

from lab.harness.simulate import SimResult
from lab.schemas import Metrics


def daily_returns(sim: SimResult, start_ms: int, end_ms: int) -> pd.Series:
    times = pd.to_datetime(sim.index, unit="ms", utc=True)
    mask = (sim.index >= start_ms) & (sim.index <= end_ms)
    days = pd.date_range(pd.Timestamp(start_ms, unit="ms", tz="UTC").normalize(),
                         pd.Timestamp(end_ms, unit="ms", tz="UTC").normalize(), freq="D")
    grouped = (1 + sim.r.loc[mask]).groupby(times[mask].normalize()).prod() - 1
    return grouped.reindex(days, fill_value=0.0).rename("ret").rename_axis("date")


def _trade_pnls(sim: SimResult, start_ms: int, end_ms: int) -> np.ndarray:
    x = sim.X.to_numpy()
    previous = np.vstack((np.zeros((1, x.shape[1])), x[:-1]))
    entries = (x != 0) & ((previous == 0) | (np.sign(x) != np.sign(previous)))
    pnl = x * sim.symbol_returns.to_numpy() - sim.symbol_cost.to_numpy() - sim.symbol_fund.to_numpy()
    results = []
    for s in range(x.shape[1]):
        ids = entries[:, s].cumsum()
        # A flat closing interval's cost belongs to the preceding trade. On a
        # flip, split the turnover cost between the old and new position.
        flips = entries[:, s] & (previous[:, s] != 0)
        closing_cost = np.zeros(len(x))
        total = np.abs(previous[:, s]) + np.abs(x[:, s])
        closing_cost[flips] = (sim.symbol_cost.iloc[:, s].to_numpy()[flips]
                               * np.abs(previous[flips, s]) / total[flips])
        values = pnl[:, s] + closing_cost
        totals = np.bincount(ids, weights=values, minlength=int(ids[-1]) + 1)
        np.add.at(totals, ids[flips] - 1, -closing_cost[flips])
        starts = np.flatnonzero(entries[:, s])
        in_zone = (sim.index[starts] >= start_ms) & (sim.index[starts] <= end_ms)
        results.extend(totals[ids[starts[in_zone]]])
    return np.asarray(results, dtype=float)


def zone_metrics(sim: SimResult, start_ms: int, end_ms: int) -> Metrics:
    if sim.liquidated_at is not None and sim.liquidated_at < start_ms:
        return Metrics(net_return=-1.0, sharpe=0.0, max_drawdown=1.0, trades=0, liquidations=1)
    mask = (sim.index >= start_ms) & (sim.index <= end_ms)
    r = sim.r.loc[mask].to_numpy()
    e = np.r_[1.0, np.cumprod(1 + r)]
    net = float(e[-1] - 1)
    d = daily_returns(sim, start_ms, end_ms)
    days = len(d)
    std = float(d.std(ddof=1)) if days >= 2 else 0.0
    mean = float(d.mean())
    downside = float(np.sqrt(np.square(np.minimum(d.to_numpy(), 0)).mean()))
    sharpe = mean / std * np.sqrt(365) if std > 0 else 0.0
    cagr = float(np.expm1(np.log1p(net) * 365 / days)) if net > -1 else -1.0
    pnls = _trade_pnls(sim, start_ms, end_ms)
    losers = pnls[pnls < 0].sum()
    months = (1 + d).groupby(d.index.strftime("%Y-%m")).prod()
    ex_best = float(months.drop(months.idxmax()).prod() - 1) if len(months) >= 2 else None
    return Metrics(
        net_return=net, cagr=cagr, sharpe=float(sharpe),
        sortino=float(mean / downside * np.sqrt(365)) if downside > 0 else None,
        max_drawdown=float(np.max(1 - e / np.maximum.accumulate(e))), trades=len(pnls),
        win_rate=float((pnls > 0).mean()) if len(pnls) else None,
        profit_factor=float(pnls[pnls > 0].sum() / -losers) if losers < 0 else None,
        exposure=float((sim.X.loc[mask].abs().sum(axis=1) > 0).mean()) if len(r) else 0.0,
        turnover=float(sim.turnover.loc[mask].sum() / (days / 365)),
        fees_paid=float(sim.cost.loc[mask].sum()), funding_paid=float(sim.fund.loc[mask].sum()),
        liquidations=int(sim.liquidated_at is not None and start_ms <= sim.liquidated_at <= end_ms),
        ex_best_month_net_return=ex_best,
    )
