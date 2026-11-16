from dataclasses import replace

import pytest

from lab.config import GateProfile
from lab.gate import evaluate
from lab.schemas import Metrics, StressMetrics


CHECK_NAMES = [
    "research_net_return", "validation_net_return", "validation_sharpe",
    "sharpe_ratio_val_to_research", "max_drawdown", "trades_total", "trades_validation",
    "cost_stress_net_return", "delay_profit_retained", "ex_best_month_net_return",
]


def test_gate_all_pass(
    research_metrics: Metrics, validation_metrics: Metrics,
    stress_metrics: StressMetrics, gate_profile: GateProfile,
) -> None:
    verdict = evaluate(research_metrics, validation_metrics, stress_metrics, gate_profile, "default")
    assert verdict.passed and verdict.failed == []
    assert verdict.profile == "default"
    assert [check.name for check in verdict.checks] == CHECK_NAMES
    assert all(check.passed for check in verdict.checks)


@pytest.mark.parametrize("name,field,threshold", [
    ("research_net_return", "research_net_return_min", 0.2),
    ("validation_net_return", "validation_net_return_min", 0.123),
    ("validation_sharpe", "validation_sharpe_min", 1.46),
    ("sharpe_ratio_val_to_research", "validation_to_research_sharpe_ratio_min", 0.73),
    ("max_drawdown", "max_drawdown_max", 0.119),
    ("trades_total", "trades_total_min", 121),
    ("trades_validation", "trades_validation_min", 41),
    ("cost_stress_net_return", "cost_stress_net_return_min", 0.08),
    ("delay_profit_retained", "delay_profit_retained_min", 0.66),
    ("ex_best_month_net_return", "ex_best_month_net_return_min", 0.04),
])
def test_each_check_can_fail_on_its_own(
    name: str, field: str, threshold: float,
    research_metrics: Metrics, validation_metrics: Metrics,
    stress_metrics: StressMetrics, gate_profile: GateProfile,
) -> None:
    profile = replace(gate_profile, **{field: threshold})
    verdict = evaluate(research_metrics, validation_metrics, stress_metrics, profile, "stricter")
    assert not verdict.passed
    assert verdict.failed == [name]
    assert [check.name for check in verdict.checks] == CHECK_NAMES


def test_inclusive_threshold_boundaries(
    research_metrics: Metrics, validation_metrics: Metrics,
    stress_metrics: StressMetrics, gate_profile: GateProfile,
) -> None:
    profile = replace(
        gate_profile, validation_sharpe_min=1.45,
        validation_to_research_sharpe_ratio_min=1.45 / 2,
        max_drawdown_max=0.12, trades_total_min=120, trades_validation_min=40,
        delay_profit_retained_min=0.08 / 0.123,
    )
    assert evaluate(research_metrics, validation_metrics, stress_metrics, profile, "boundary").passed


def test_missing_and_undefined_values_fail_all_checks_still_present(
    research_metrics: Metrics, validation_metrics: Metrics,
    stress_metrics: StressMetrics, gate_profile: GateProfile,
) -> None:
    research = research_metrics.model_copy(update={"sharpe": 0})
    validation = validation_metrics.model_copy(update={"net_return": 0, "ex_best_month_net_return": None})
    verdict = evaluate(research, validation, stress_metrics, gate_profile, "default")
    assert verdict.failed == [
        "validation_net_return", "sharpe_ratio_val_to_research", "delay_profit_retained",
        "ex_best_month_net_return",
    ]
    missing = [check.name for check in verdict.checks if check.value is None]
    assert missing == ["sharpe_ratio_val_to_research", "delay_profit_retained", "ex_best_month_net_return"]
    assert [check.name for check in verdict.checks] == CHECK_NAMES
