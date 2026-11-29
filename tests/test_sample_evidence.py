from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from lab.gate import evaluate
from lab.harness.evidence import DAY_MS, measure_sample
from lab.harness.metrics import daily_returns, zone_metrics
from lab.harness.simulate import simulate
from lab.schemas import EvidenceProtocol, StressMetrics


def test_economic_evidence_is_invariant_to_twenty_identical_legs(bars_factory, brackets, trading, gate_profile):
    dates = np.arange(37)
    bars = bars_factory(100 * np.power(1.02, dates), timeframe="1d")
    weights = pd.DataFrame(np.where(dates % 3 == 0, 0.5, 0.0), index=bars.ctx.index, columns=bars.ctx.symbols)
    single = simulate(bars, weights, brackets, trading, 1.0)

    def split(frame: pd.DataFrame, scale: int) -> pd.DataFrame:
        return pd.DataFrame(np.repeat(frame.to_numpy() / scale, 20, axis=1), index=frame.index)

    replicated = replace(single, X=split(single.X, 20), symbol_returns=split(single.symbol_returns, 1),
                         symbol_cost=split(single.symbol_cost, 20), symbol_fund=split(single.symbol_fund, 20))
    bounds = (0, 36 * DAY_MS - 1)
    protocol = EvidenceProtocol(
        eligible_variants=["p01"], observation="episode", block_days=3,
        research_min=10, validation_min=10, holdout_min=10, family_alpha=0.05,
        rationale="One completely correlated trade event per three-day block.",
    )
    stress = StressMetrics(cost_stress_net_return=0.05, delay_net_return=0.5)
    metrics = [zone_metrics(sim, *bounds) for sim in (single, replicated)]
    assert [m.trades for m in metrics] == [12, 240]
    assert metrics[0].net_return == pytest.approx(metrics[1].net_return)
    assert metrics[0].sharpe == pytest.approx(metrics[1].sharpe)
    assert [evaluate(m, m, stress, gate_profile, "default").passed for m in metrics] == [False, True]

    for sim, m in zip((single, replicated), metrics, strict=True):
        m.sample_evidence = measure_sample(sim, daily_returns(sim, *bounds), bounds, protocol, 2)
    assert metrics[0].sample_evidence == metrics[1].sample_evidence
    assert metrics[0].sample_evidence.observations == 12
    assert [evaluate(m, m, stress, gate_profile, "default", protocol).passed for m in metrics] == [True, True]

    # The same gain supplies insufficient evidence against a much larger recorded search.
    m = metrics[0]
    m.sample_evidence = measure_sample(single, daily_returns(single, *bounds), bounds, protocol, 1000)
    assert evaluate(m, m, stress, gate_profile, "default", protocol).failed == ["validation_block_p_value"]
