"""Pure acceptance checks using human-owned thresholds."""

import operator
from typing import Literal

from lab.config import GateProfile
from lab.schemas import GateCheck, GateVerdict, Metrics, ResultCard, StressMetrics


def evaluate(
    research: Metrics,
    validation: Metrics | None,
    stress: StressMetrics | None,
    profile: GateProfile,
    profile_name: str,
) -> GateVerdict:
    definitions: list[tuple[str, Literal[">", ">=", "<="], float]] = [
        ("research_net_return", ">", profile.research_net_return_min),
        ("validation_net_return", ">", profile.validation_net_return_min),
        ("validation_sharpe", ">=", profile.validation_sharpe_min),
        ("sharpe_ratio_val_to_research", ">=", profile.validation_to_research_sharpe_ratio_min),
        ("max_drawdown", "<=", profile.max_drawdown_max),
        ("trades_total", ">=", profile.trades_total_min),
        ("trades_validation", ">=", profile.trades_validation_min),
        ("cost_stress_net_return", ">", profile.cost_stress_net_return_min),
        ("delay_profit_retained", ">=", profile.delay_profit_retained_min),
        ("ex_best_month_net_return", ">", profile.ex_best_month_net_return_min),
    ]
    values: dict[str, float | None] = {"research_net_return": research.net_return}
    if validation is not None and stress is not None:
        sharpe_ratio = validation.sharpe / research.sharpe if research.sharpe > 0 else None
        retained = stress.delay_net_return / validation.net_return if validation.net_return > 0 else None
        values.update(
            validation_net_return=validation.net_return,
            validation_sharpe=validation.sharpe,
            sharpe_ratio_val_to_research=sharpe_ratio,
            max_drawdown=max(research.max_drawdown, validation.max_drawdown),
            trades_total=research.trades + validation.trades,
            trades_validation=validation.trades,
            cost_stress_net_return=stress.cost_stress_net_return,
            delay_profit_retained=retained,
            ex_best_month_net_return=validation.ex_best_month_net_return,
        )
    elif validation is not None or stress is not None or research.net_return > profile.research_net_return_min:
        raise ValueError("Validation and stress metrics are required after the research screen")

    comparisons = {">": operator.gt, ">=": operator.ge, "<=": operator.le}
    checks = []
    for name, op, threshold in definitions:
        value = values.get(name)
        passed = None
        if name in values:
            passed = value is not None and comparisons[op](value, threshold)
        checks.append(GateCheck(name=name, value=value, threshold=threshold, op=op, passed=passed))
    failed = [check.name for check in checks if check.passed is False]
    return GateVerdict(profile=profile_name, passed=not failed, checks=checks, failed=failed)


def best_result(results: list[ResultCard]) -> ResultCard:
    return max(results, key=lambda result: (
        result.validation is not None, (result.validation or result.research).sharpe,
    ))
