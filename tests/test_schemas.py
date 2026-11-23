from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from lab.schemas import HypothesisCard, Lesson, MODEL_REGISTRY, Parameter, Prediction, ResultCard, RunRecord, Spec, normalize_tokens
from lab.store import atomic_write_json, read_json
from lab.timeutil import to_iso, to_istanbul, utcnow


TEMPLATES = Path(__file__).resolve().parents[1] / "templates"


@pytest.mark.parametrize("name", [
    "hypothesis_card", "spec", "implementation_note", "decision", "question", "lesson",
])
def test_every_template_validates(name: str) -> None:
    model = MODEL_REGISTRY[name].model_validate(read_json(TEMPLATES / f"{name}.example.json"))
    assert MODEL_REGISTRY[name].model_validate(model.model_dump(mode="json")) == model


def test_extra_fields_are_rejected(card_data: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="extra_forbidden"):
        HypothesisCard.model_validate({**card_data, "unexpected": True})


def test_legacy_lesson_and_merge_fields() -> None:
    data = read_json(TEMPLATES / "lesson.example.json")
    legacy = Lesson.model_validate(data)
    assert legacy.title is None and legacy.supersedes == [] and legacy.retired_by is None
    assert Lesson.model_validate({**data, "title": "x" * 90, "supersedes": ["L-0002"]}).supersedes == ["L-0002"]
    assert Lesson.model_validate({**data, "retired_by": "L-0002"}).retired_by == "L-0002"
    assert read_json(TEMPLATES.parent / "schemas" / "lesson.schema.json") == Lesson.model_json_schema()
    for invalid in ({"title": "no"}, {"title": "x" * 91}, {"supersedes": ["L-02"]}, {"retired_by": "L-02"}):
        with pytest.raises(ValidationError):
            Lesson.model_validate({**data, **invalid})


def test_legacy_forward_status_loads_as_holdout(card_data: dict[str, Any]) -> None:
    legacy = {**card_data, "status": "forward_test"}
    card = HypothesisCard.model_validate(legacy)
    assert card.status == card.model_dump(mode="json")["status"] == "holdout_test"
    assert legacy["status"] == "forward_test"


@pytest.mark.parametrize("field", ["created", "updated"])
def test_naive_datetimes_are_rejected(card_data: dict[str, Any], field: str) -> None:
    with pytest.raises(ValidationError, match="timezone-aware"):
        HypothesisCard.model_validate({**card_data, field: "2026-11-16T12:00:00"})


def test_datetimes_are_converted_to_utc(card_data: dict[str, Any]) -> None:
    card = HypothesisCard.model_validate({**card_data, "created": "2026-11-16T15:00:00+03:00"})
    assert card.created == datetime(2026, 11, 16, 12, tzinfo=UTC)
    assert card.model_dump(mode="json")["created"] == "2026-11-16T12:00:00Z"


def test_token_normalization(card_data: dict[str, Any]) -> None:
    values = ["OI Delta", "oi-delta", " ema ", "", "   "]
    assert normalize_tokens(values) == ["ema", "oi_delta"]
    card = HypothesisCard.model_validate({**card_data, "signal_components": values})
    assert card.signal_components == ["ema", "oi_delta"]
    with pytest.raises(ValidationError):
        HypothesisCard.model_validate({**card_data, "data_inputs": [" "]})


def test_invalid_timeframe_is_rejected(card_data: dict[str, Any], spec: Spec) -> None:
    with pytest.raises(ValidationError):
        HypothesisCard.model_validate({**card_data, "timeframes": ["60"]})
    data = spec.model_dump(mode="json")
    with pytest.raises(ValidationError):
        Spec.model_validate({**data, "timeframe": "60"})
    with pytest.raises(ValidationError):
        Spec.model_validate({**data, "extra_timeframes": ["60"]})


def test_prediction_requires_ordered_bounds() -> None:
    with pytest.raises(ValidationError, match="low must be <= high"):
        Prediction(metric="validation_sharpe", low=2, high=1)
    assert Prediction(metric="validation_sharpe", low=1, high=1).low == 1


def test_successful_run_requires_metrics(run_record: RunRecord) -> None:
    data = run_record.model_dump(mode="json")
    data["metrics"] = None
    with pytest.raises(ValidationError, match="metrics are required"):
        RunRecord.model_validate(data)
    assert RunRecord.model_validate({**data, "status": "crash"}).metrics is None


def test_load_legacy_result_card_with_measured_validation_after_a_research_loss(tmp_path) -> None:
    legacy = {
        "result_id": "RC-0001", "created": "2026-11-16T12:00:00Z",
        "hypothesis_id": "H-0001", "spec_version": 1, "variant_id": "p01",
        "run_ids": ["R-000001", "R-000002"],
        "research": {"net_return": -0.1, "sharpe": -1.0, "max_drawdown": 0.2, "trades": 80},
        "validation": {"net_return": 0.1, "sharpe": 1.2, "max_drawdown": 0.1, "trades": 40},
        "stress": {"cost_stress_net_return": 0.05, "delay_net_return": 0.07},
        "gate": {
            "profile": "default", "passed": False, "failed": ["research_net_return"],
            "checks": [
                {"name": "research_net_return", "value": -0.1, "threshold": 0.0, "op": ">", "passed": False},
                {"name": "validation_sharpe", "value": 1.2, "threshold": 1.0, "op": ">=", "passed": True},
            ],
        },
        "deflated_sharpe": 0.9, "trials_at_time": 2,
    }
    path = tmp_path / "RC-0001.json"
    atomic_write_json(path, legacy)
    result = ResultCard.model_validate(read_json(path))
    assert result.model_dump(mode="json", exclude_unset=True) == legacy


def test_spec_properties_and_uppercase_symbols(spec: Spec) -> None:
    assert spec.spec_id == "H-0001-v1"
    assert spec.param_combinations() == 9
    assert spec.model_copy(update={"parameters": []}).param_combinations() == 1
    data = {**spec.model_dump(mode="json"), "symbols": ["btcusdt", " ethusdt "]}
    assert Spec.model_validate(data).symbols == ["BTCUSDT", "ETHUSDT"]


def test_duplicate_parameters_are_rejected(spec: Spec) -> None:
    with pytest.raises(ValidationError, match="values must be unique"):
        Parameter(name="lookback", values=[1, 1])
    with pytest.raises(ValidationError, match="names must be unique"):
        Spec.model_validate({
            **spec.model_dump(mode="json"),
            "parameters": [{"name": "lookback", "values": [1]}, {"name": "lookback", "values": [2]}],
        })


def test_timestamp_helpers() -> None:
    now = utcnow()
    assert now.tzinfo == UTC and now.microsecond == 0
    assert to_iso(now).endswith("Z")
    assert to_istanbul(datetime(2026, 11, 16, 12, tzinfo=UTC)).hour == 15
    with pytest.raises(ValueError, match="timezone-aware"):
        to_iso(datetime(2026, 11, 16))
