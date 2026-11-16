"""Pure acceptance checks using human-owned thresholds."""

import operator
from typing import Literal

from lab.config import GateProfile
from lab.schemas import GateCheck, GateVerdict, Metrics, StressMetrics


def evaluate(
    research: Metrics,
    validation: Metrics,
    stress: StressMetrics,
    profile: GateProfile,
    profile_name: str,
) -> GateVerdict:
    sharpe_ratio = validation.sharpe / research.sharpe if research.sharpe > 0 else None
    retained = stress.delay_net_return / validation.net_return if validation.net_return > 0 else None
    values: list[tuple[str, float | None, Literal[">", ">=", "<="], float]] = [
        ("research_net_return", research.net_return, ">", profile.research_net_return_min),
        ("validation_net_return", validation.net_return, ">", profile.validation_net_return_min),
        ("validation_sharpe", validation.sharpe, ">=", profile.validation_sharpe_min),
        ("sharpe_ratio_val_to_research", sharpe_ratio, ">=", profile.validation_to_research_sharpe_ratio_min),
        ("max_drawdown", max(research.max_drawdown, validation.max_drawdown), "<=", profile.max_drawdown_max),
        ("trades_total", research.trades + validation.trades, ">=", profile.trades_total_min),
        ("trades_validation", validation.trades, ">=", profile.trades_validation_min),
        ("cost_stress_net_return", stress.cost_stress_net_return, ">", profile.cost_stress_net_return_min),
        ("delay_profit_retained", retained, ">=", profile.delay_profit_retained_min),
        ("ex_best_month_net_return", validation.ex_best_month_net_return, ">", profile.ex_best_month_net_return_min),
    ]
    comparisons = {">": operator.gt, ">=": operator.ge, "<=": operator.le}
    checks = [
        GateCheck(
            name=name, value=value, threshold=threshold, op=op,
            passed=value is not None and comparisons[op](value, threshold),
        )
        for name, value, op, threshold in values
    ]
    failed = [check.name for check in checks if not check.passed]
    return GateVerdict(profile=profile_name, passed=not failed, checks=checks, failed=failed)
