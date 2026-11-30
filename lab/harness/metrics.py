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


def _closed_pnls_and_entries(sim: SimResult, start_ms: int, end_ms: int) -> tuple[np.ndarray, int, int]:
    """Count entries by entry time, and attribute completed trades to their exit time."""
    liquidated = sim.liquidated_at is not None and sim.liquidated_at <= end_ms
    stop = sim.index.searchsorted(sim.liquidated_at if liquidated else end_ms, side="right")
    in_zone = sim.index[:stop] >= start_ms
    if not in_zone.any():
        return np.empty(0), 0, 0
    x = sim.X.to_numpy()[:stop]
    previous = np.vstack((np.zeros((1, x.shape[1])), x[:-1]))
    changed_side = np.sign(x) != np.sign(previous)
    entries = (x != 0) & changed_side
    exits = (previous != 0) & changed_side
    costs = sim.symbol_cost.to_numpy()[:stop]
    pnl = x * sim.symbol_returns.to_numpy()[:stop] - costs - sim.symbol_fund.to_numpy()[:stop]
    if liquidated:
        pnl[-1] = sim.liquidation_pnl
    results = []
    for s in range(x.shape[1]):
        ids = entries[:, s].cumsum()
        # A flat closing interval's cost belongs to the preceding trade. On a
        # flip, split the turnover cost between the old and new position.
        flips = entries[:, s] & (previous[:, s] != 0)
        closing_cost = np.zeros(len(x))
        total = np.abs(previous[:, s]) + np.abs(x[:, s])
        closing_cost[flips] = (costs[flips, s]
                               * np.abs(previous[flips, s]) / total[flips])
        values = pnl[:, s] + closing_cost
        totals = np.bincount(ids, weights=values, minlength=int(ids[-1]) + 1)
        np.add.at(totals, ids[flips] - 1, -closing_cost[flips])
        # At an exit, the previous bar carries the ID of the position being closed.
        closed_at = np.flatnonzero(exits[:, s] & in_zone)
        results.extend(totals[ids[closed_at - 1]])
        if liquidated and x[-1, s] != 0:
            results.append(totals[ids[-1]])
    return np.asarray(results, dtype=float), int(entries[in_zone].sum()), int(entries[in_zone].any(axis=1).sum())


def zone_metrics(sim: SimResult, start_ms: int, end_ms: int) -> Metrics:
    if sim.liquidated_at is not None and sim.liquidated_at < start_ms:
        return Metrics(net_return=-1.0, sharpe=0.0, max_drawdown=1.0, max_gross_exposure=0.0,
                       trades=0, closed_trades=0, liquidations=1)
    mask = (sim.index >= start_ms) & (sim.index <= end_ms)
    r = sim.r.loc[mask].to_numpy()
    if not np.isfinite(r).all():
        raise ValueError("Nonfinite simulated returns cannot be measured")
    e = np.r_[1.0, np.cumprod(1 + r)]
    if not np.isfinite(e).all():
        raise ValueError("Nonfinite simulated equity cannot be measured")
    net = float(e[-1] - 1)
    d = daily_returns(sim, start_ms, end_ms)
    days = len(d)
    std = float(d.std(ddof=1)) if days >= 2 else 0.0
    mean = float(d.mean())
    downside = float(np.sqrt(np.square(np.minimum(d.to_numpy(), 0)).mean()))
    sharpe = mean / std * np.sqrt(365) if std > 0 else 0.0
    cagr = float(np.expm1(np.log1p(net) * 365 / days)) if net > -1 else -1.0
    pnls, entries, entry_bars = _closed_pnls_and_entries(sim, start_ms, end_ms)
    losers = pnls[pnls < 0].sum()
    month = d.index.strftime("%Y-%m")
    months = (1 + d).groupby(month).prod()
    ex_best = float(months.drop(months.idxmax()).prod() - 1) if len(months) >= 2 else None
    monthly = d.groupby(month).sum()
    monthly_total = monthly.sum()
    best_month_share = float(monthly.max() / monthly_total) if len(monthly) >= 2 and monthly_total > 0 else None

    x = sim.X.to_numpy()
    gross = np.abs(x).sum(axis=1) > 0
    episode_starts = gross & ~np.r_[False, gross[:-1]]
    price_pnls = x[mask] * sim.symbol_returns.to_numpy()[mask]
    symbol_pnls = (price_pnls - sim.symbol_cost.to_numpy()[mask] - sim.symbol_fund.to_numpy()[mask]).sum(axis=0)
    symbol_total = symbol_pnls.sum()
    best_symbol = None
    best_symbol_share = None
    if symbol_total > 0:
        best = int(np.argmax(symbol_pnls))
        best_symbol = str(sim.X.columns[best])
        best_symbol_share = float(symbol_pnls[best] / symbol_total)
    return Metrics(
        net_return=net, cagr=cagr, sharpe=float(sharpe),
        sortino=float(mean / downside * np.sqrt(365)) if downside > 0 else None,
        max_drawdown=float(np.max(1 - e / np.maximum.accumulate(e))), trades=entries, closed_trades=len(pnls),
        max_gross_exposure=float(sim.X.loc[mask].abs().sum(axis=1).max()) if len(r) else 0.0,
        win_rate=float((pnls > 0).mean()) if len(pnls) else None,
        profit_factor=float(pnls[pnls > 0].sum() / -losers) if losers < 0 else None,
        exposure=float((sim.X.loc[mask].abs().sum(axis=1) > 0).mean()) if len(r) else 0.0,
        turnover=float(sim.turnover.loc[mask].sum() / (days / 365)),
        fees_paid=float(sim.cost.loc[mask].sum()), funding_paid=float(sim.fund.loc[mask].sum()),
        liquidations=int(sim.liquidated_at is not None and start_ms <= sim.liquidated_at <= end_ms),
        ex_best_month_net_return=ex_best,
        price_pnl=float(price_pnls.sum()), entry_bars=entry_bars, episodes=int((episode_starts & mask).sum()),
        best_month_share=best_month_share, best_symbol=best_symbol, best_symbol_share=best_symbol_share,
    )
