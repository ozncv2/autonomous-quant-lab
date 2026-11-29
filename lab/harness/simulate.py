"""Vectorized cross-margin simulation with next-open execution."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import is_complex_dtype, is_integer_dtype, is_numeric_dtype

from lab.config import TradingConfig
from lab.harness.bars import Bars
from lab.store import read_json


class InvalidWeights(ValueError):
    """The strategy output violates the target-weight contract."""


@dataclass(frozen=True)
class SimResult:
    index: pd.Index
    X: pd.DataFrame
    r: pd.Series
    cost: pd.Series
    fund: pd.Series
    equity: pd.Series
    liquidated_at: int | None
    nan_weights: int
    clipped_cells: int
    # Per-symbol attribution is retained for complete-trade metrics.
    symbol_returns: pd.DataFrame
    symbol_cost: pd.DataFrame
    symbol_fund: pd.DataFrame
    turnover: pd.Series
    # Net contribution per symbol on the forced exit bar, in units of pre-bar equity.
    liquidation_pnl: np.ndarray | None = None


def align_weights(weights: pd.DataFrame, index: pd.Index, symbols) -> tuple[pd.DataFrame, int]:
    if not isinstance(weights, pd.DataFrame):
        raise InvalidWeights("target_weights must return a DataFrame")
    if not weights.index.is_unique or not weights.columns.is_unique:
        raise InvalidWeights("Weight index and columns must be unique")
    if len(weights.index) and not is_integer_dtype(weights.index.dtype):
        raise InvalidWeights("Weight index must contain int64 bar open times")
    if not weights.index.isin(index).all() or not weights.columns.isin(symbols).all():
        raise InvalidWeights("Weight index/columns must be subsets of context bars/symbols")
    if any(not is_numeric_dtype(dtype) or is_complex_dtype(dtype)
           for dtype in weights.dtypes):
        raise InvalidWeights("Weights must be real numbers")
    nan_count = int(weights.isna().to_numpy().sum())
    aligned = weights.reindex(index=index, columns=list(symbols), fill_value=0).fillna(0)
    return aligned.astype("float64"), nan_count


def load_brackets(path: Path, symbols) -> dict[str, list[dict]]:
    entries = {entry["symbol"]: sorted(entry["riskBrackets"], key=lambda b: b["bracketNotionalCap"])
               for entry in read_json(path)["symbols"]}
    for symbol in symbols:
        if not entries.get(symbol):
            raise ValueError(f"No maintenance brackets for {symbol}")
    return {symbol: entries[symbol] for symbol in symbols}


def _bracket_values(notional, brackets, name):
    caps = np.array([row["bracketNotionalCap"] for row in brackets], dtype=float)
    positions = np.minimum(np.searchsorted(caps, notional, side="right"), len(caps) - 1)
    return np.array([row[name] for row in brackets], dtype=float)[positions]


def simulate(
    bars: Bars, weights: pd.DataFrame, brackets: dict[str, list[dict]], trading: TradingConfig,
    leverage: float, *, cost_multiplier: float = 1.0, extra_delay: int = 0,
) -> SimResult:
    ctx = bars.ctx
    W, nan_count = align_weights(weights, ctx.index, ctx.symbols)
    values = W.to_numpy()
    if not np.isfinite(values).all():
        raise InvalidWeights("Weights contain infinite values")
    if (np.abs(values).sum(axis=1) > leverage + 1e-9).any():
        raise InvalidWeights(f"Account leverage exceeds spec.leverage={leverage}")
    if extra_delay < 0 or int(extra_delay) != extra_delay:
        raise ValueError("extra_delay must be a nonnegative integer")
    X = W.shift(1 + extra_delay, fill_value=0.0).mask(ctx.open.isna()).ffill().fillna(0.0)
    x = X.to_numpy(copy=True)
    capital = trading.initial_capital_usdt
    clipped = 0
    for s, symbol in enumerate(ctx.symbols):
        # Deliberate simplification: leverage caps use initial, not running capital.
        limit = _bracket_values(np.abs(x[:, s]) * capital, brackets[symbol], "maxOpenPosLeverage")
        clipped += int((np.abs(x[:, s]) > limit).sum())
        x[:, s] = np.clip(x[:, s], -limit, limit)

    opens = ctx.open.to_numpy()
    # Valuation carries the last known price across missing bars, so a move that happens
    # during a data gap is booked on the first interval after the gap instead of being lost.
    # Trading at a missing bar is still impossible (see the mask on X above).
    valued_opens = ctx.open.ffill().to_numpy()
    last_close = ctx.close.ffill().to_numpy()[-1:]
    next_prices = np.vstack((valued_opens[1:], np.where(np.isnan(last_close), valued_opens[-1:], last_close)))
    with np.errstate(divide="ignore", invalid="ignore"):
        R = np.nan_to_num(next_prices / valued_opens - 1, nan=0.0)
    delta = np.diff(x, axis=0, prepend=np.zeros((1, len(ctx.symbols))))
    abs_delta = np.abs(delta)
    fee_rate = (trading.taker_fee + trading.slippage_bps / 10_000) * cost_multiplier
    symbol_cost = abs_delta * fee_rate
    cost = symbol_cost.sum(axis=1)
    symbol_fund = np.zeros_like(x)
    times = ctx.index.to_numpy()
    final_close = int(ctx.bar_close_ts.iloc[-1])
    # A settlement at time T is paid by the position held at T, i.e. before any trade executed at a bar open equal to T.
    for s, symbol in enumerate(ctx.symbols):
        events = bars.funding.loc[(bars.funding.symbol == symbol)
                                  & (bars.funding.ts > times[0])
                                  & (bars.funding.ts < final_close)]
        if events.empty:
            continue
        intervals = np.searchsorted(times, events.ts.to_numpy(), side="left") - 1
        np.add.at(symbol_fund[:, s], intervals, x[intervals, s] * events.funding_rate.to_numpy())
    fund = symbol_fund.sum(axis=1)
    r = (x * R).sum(axis=1) - cost - fund
    with np.errstate(over="ignore", invalid="ignore"):
        before = np.r_[1.0, np.cumprod(1.0 + r)[:-1]]

    low = bars.mark_low.fillna(ctx.low).to_numpy()
    high = bars.mark_high.fillna(ctx.high).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        adv = np.nan_to_num(np.where(x > 0, low / opens - 1,
                                     np.where(x < 0, high / opens - 1, 0.0)), nan=0.0)
    worst = before * (1 + (x * adv).sum(axis=1) - cost)
    maintenance = np.zeros(len(times))
    for s, symbol in enumerate(ctx.symbols):
        notional = np.abs(x[:, s]) * before * capital * (1 + adv[:, s])
        mmr = _bracket_values(notional, brackets[symbol], "bracketMaintenanceMarginRate")
        cum = _bracket_values(notional, brackets[symbol], "cumFastMaintenanceAmount")
        maintenance += np.maximum(notional * mmr - cum, 0.0) / capital
    hits = np.flatnonzero(worst <= maintenance)
    liquidated_at = None
    liquidation_pnl = None
    if len(hits):
        k = int(hits[0])
        liquidated_at = int(times[k])
        remaining = max(worst[k] - trading.liquidation_fee * np.abs(x[k]).sum() * before[k], 0.0)
        r[k] = remaining / before[k] - 1 if before[k] > 0 else -1.0
        liquidation_pnl = x[k] * adv[k] - symbol_cost[k] - trading.liquidation_fee * np.abs(x[k])
        # Apply the account's zero-equity floor across losing legs in proportion to loss.
        if remaining == 0 and liquidation_pnl.sum() < -1.0:
            losses = np.maximum(-liquidation_pnl, 0.0)
            liquidation_pnl += (-1.0 - liquidation_pnl.sum()) * losses / losses.sum()
        x[k + 1:] = 0.0
        r[k + 1:] = 0.0
        cost[k + 1:] = fund[k + 1:] = 0.0
        symbol_cost[k + 1:] = symbol_fund[k + 1:] = abs_delta[k + 1:] = 0.0
    equity_index = pd.Index(np.r_[times, final_close], name="ts")
    def frame(array):
        return pd.DataFrame(array, index=ctx.index, columns=ctx.symbols)
    def series(array, name):
        return pd.Series(array, index=ctx.index, name=name)
    return SimResult(
        index=ctx.index, X=frame(x), r=series(r, "ret"), cost=series(cost, "cost"),
        fund=series(fund, "fund"),
        equity=pd.Series(np.r_[1.0, np.cumprod(1 + r)], index=equity_index, name="equity"),
        liquidated_at=liquidated_at, nan_weights=nan_count, clipped_cells=clipped,
        symbol_returns=frame(R), symbol_cost=frame(symbol_cost), symbol_fund=frame(symbol_fund),
        turnover=series(abs_delta.sum(axis=1), "turnover"), liquidation_pnl=liquidation_pnl,
    )
