from math import sqrt

import numpy as np
import pandas as pd
import pytest

from lab.harness.dsr import deflated_sharpe


def ledger_rows(run_record, count):
    # Alternating daily SR values keep trial variance positive and comparable.
    return [run_record.model_copy(update={
        "trial_number": i + 1, "zone": "validation",
        "metrics": run_record.metrics.model_copy(update={"sharpe": (-0.05 if i % 2 else 0.05) * sqrt(365)}),
    }) for i in range(count)]


def test_dsr_minimum_trials_days_and_zero_variance(run_record):
    series = pd.Series(np.random.default_rng(5).normal(0, 0.01, 90))
    assert deflated_sharpe(series, ledger_rows(run_record, 1)) is None
    assert deflated_sharpe(series[:29], ledger_rows(run_record, 2)) is None
    assert deflated_sharpe(pd.Series([0.0] * 90), ledger_rows(run_record, 2)) is None


def test_dsr_increases_with_sharpe_and_decreases_with_trials(run_record):
    daily = pd.Series(np.random.default_rng(5).normal(0, 0.01, 90))
    low = deflated_sharpe(daily, ledger_rows(run_record, 2))
    higher = deflated_sharpe(daily + 0.001, ledger_rows(run_record, 2))
    more = deflated_sharpe(daily, ledger_rows(run_record, 50))
    assert 0 <= more < low < higher <= 1


def test_dsr_distinct_trials_and_annualized_conversion(run_record):
    daily = pd.Series(np.random.default_rng(5).normal(0.0001, 0.01, 90))
    rows = ledger_rows(run_record, 4)
    expected = deflated_sharpe(daily, rows)
    duplicated = rows + [row.model_copy(update={"zone": "research"}) for row in rows] + rows
    assert deflated_sharpe(daily, duplicated) == pytest.approx(expected)


def test_dsr_counts_research_only_trial_without_a_validation_sharpe(run_record):
    daily = pd.Series(np.random.default_rng(5).normal(0.0001, 0.01, 90))
    rows = ledger_rows(run_record, 2)
    with_screened = rows + [run_record.model_copy(update={"trial_number": 3})]
    assert deflated_sharpe(None, with_screened) is None
    assert deflated_sharpe(daily, with_screened) < deflated_sharpe(daily, rows)
