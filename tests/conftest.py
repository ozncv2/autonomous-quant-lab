from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
import shutil
from typing import Any
from uuid import uuid4

import pytest

from lab.config import GateProfile, load_gate_profile
from lab.gate import evaluate
from lab.schemas import HypothesisCard, Metrics, ResultCard, RunRecord, Spec, StressMetrics
from lab.store import read_json


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def tmp_path() -> Iterator[Path]:
    # Python 3.13 mode-0700 temp directories exclude the Windows sandbox token.
    parent = PROJECT_ROOT / ".pytest_cache" / "tmp"
    parent.mkdir(parents=True, exist_ok=True)
    path = parent / uuid4().hex
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


@pytest.fixture
def tmp_root(tmp_path: Path) -> Path:
    shutil.copytree(PROJECT_ROOT / "config", tmp_path / "config")
    (tmp_path / "research").mkdir()
    (tmp_path / "state").mkdir()
    return tmp_path


@pytest.fixture
def card_data() -> dict[str, Any]:
    return read_json(PROJECT_ROOT / "templates" / "hypothesis_card.example.json")


@pytest.fixture
def draft(card_data: dict[str, Any]) -> HypothesisCard:
    return HypothesisCard.model_validate(card_data)


@pytest.fixture
def spec() -> Spec:
    return Spec.model_validate(read_json(PROJECT_ROOT / "templates" / "spec.example.json"))


@pytest.fixture
def gate_profile(tmp_root: Path) -> GateProfile:
    return load_gate_profile(tmp_root)


@pytest.fixture
def research_metrics() -> Metrics:
    return Metrics(net_return=0.2, sharpe=2.0, max_drawdown=0.12, trades=80)


@pytest.fixture
def validation_metrics() -> Metrics:
    return Metrics(
        net_return=0.123, sharpe=1.45, max_drawdown=0.1, trades=40,
        ex_best_month_net_return=0.04,
    )


@pytest.fixture
def stress_metrics() -> StressMetrics:
    return StressMetrics(cost_stress_net_return=0.08, delay_net_return=0.08)


@pytest.fixture
def run_record(research_metrics: Metrics) -> RunRecord:
    return RunRecord(
        run_id="R-000001", ts=datetime(2026, 11, 16, 12, tzinfo=UTC),
        hypothesis_id="H-0001", spec_version=1, variant_id="p01", zone="research",
        symbols=["BTCUSDT"], timeframe="1h",
        period_start=datetime(2025, 1, 1, tzinfo=UTC),
        period_end=datetime(2026, 1, 1, tzinfo=UTC),
        harness_hash="fixture-harness", data_snapshot="fixture-data-v1", status="ok",
        metrics=research_metrics, trial_number=1,
    )


@pytest.fixture
def result_card(
    research_metrics: Metrics, validation_metrics: Metrics,
    stress_metrics: StressMetrics, gate_profile: GateProfile,
) -> ResultCard:
    return ResultCard(
        result_id="RC-0001", created=datetime(2026, 11, 16, 12, tzinfo=UTC),
        hypothesis_id="H-0001", spec_version=1, variant_id="p01",
        run_ids=["R-000001", "R-000002"], research=research_metrics,
        validation=validation_metrics, stress=stress_metrics,
        gate=evaluate(research_metrics, validation_metrics, stress_metrics, gate_profile, "default"),
        trials_at_time=2,
    )
