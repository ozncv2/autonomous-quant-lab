from dataclasses import FrozenInstanceError
from pathlib import Path

from pydantic import ValidationError
import pytest

from lab.config import load_gate_profile, load_system_config
from lab.fingerprint import find_similar
from lab.ids import next_hypothesis_id, next_id
from lab.paths import paths_for
from lab.registry import (
    RegistrationRejected, SpecRejected, add_spec, load_card, load_cards, load_graveyard,
    register_hypothesis, transition,
)
from lab.schemas import HypothesisCard, HypothesisStatus, Parameter, Spec
from lab.store import append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for folder in ("research", "state")
        for path in (root / folder).rglob("*")
        if path.is_file()
    }


def test_register_assigns_sequential_ids(tmp_root: Path, draft: HypothesisCard) -> None:
    before = utcnow()
    first = register_hypothesis(tmp_root, draft)
    second = register_hypothesis(tmp_root, draft.model_copy(update={
        "novelty_note": "The second experiment isolates a different funding settlement window and liquidity rule.",
    }))
    assert (first.id, second.id) == ("H-0001", "H-0002")
    assert first.fingerprint and len(first.fingerprint) == 16
    assert first.created == first.updated
    assert before <= first.created <= utcnow()
    assert first.status == "draft" and first.revision_count == 0
    assert first.current_spec_version is None
    assert draft.id is None
    assert load_card(tmp_root, "H-0001") == first
    assert len(load_cards(tmp_root)) == 2
    assert [event["type"] for event in read_jsonl(paths_for(tmp_root).events)] == ["registered", "registered"]


def test_duplicate_rejection_writes_nothing(tmp_root: Path, draft: HypothesisCard) -> None:
    register_hypothesis(tmp_root, draft)
    before = _snapshot(tmp_root)
    with pytest.raises(RegistrationRejected, match=r"H-0001.*1\.000.*novelty_note"):
        register_hypothesis(tmp_root, draft)
    assert _snapshot(tmp_root) == before
    assert next_hypothesis_id(tmp_root) == "H-0002"


def test_duplicate_with_novelty_is_accepted(tmp_root: Path, draft: HypothesisCard) -> None:
    register_hypothesis(tmp_root, draft)
    card = register_hypothesis(tmp_root, draft.model_copy(update={"novelty_note": "x" * 40}))
    assert card.id == "H-0002"
    assert card.similar_to[0].id == "H-0001"
    assert card.similar_to[0].similarity == 1


def test_register_resets_supplied_lifecycle_fields(tmp_root: Path, draft: HypothesisCard) -> None:
    card = register_hypothesis(tmp_root, draft.model_copy(update={
        "id": "H-9999", "status": "accepted", "revision_count": 9, "current_spec_version": 10,
    }))
    assert card.id == "H-0001" and card.status == "draft"
    assert card.revision_count == 0 and card.current_spec_version is None


def test_add_spec_updates_card_and_persists_roundtrip(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    card = add_spec(tmp_root, spec)
    assert card.status == "spec_ready"
    assert card.current_spec_version == 1 and card.revision_count == 0
    paths = paths_for(tmp_root)
    stored = Spec.model_validate(read_json(paths.spec_path("H-0001", 1)))
    # The registry stamps the time; the author's guess is not kept.
    assert stored.model_copy(update={"created": spec.created}) == spec
    assert stored.created == card.updated and stored.created != spec.created
    assert read_jsonl(paths.events)[-1]["type"] == "spec_added"
    assert add_spec(tmp_root, spec) == card
    assert sum(event["type"] == "spec_added" for event in read_jsonl(paths.events)) == 1


def test_add_spec_enforces_version_order(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    with pytest.raises(SpecRejected, match="Expected spec version 1"):
        add_spec(tmp_root, spec.model_copy(update={"version": 2}))
    add_spec(tmp_root, spec)
    transition(tmp_root, "H-0001", "needs_clarification", "Clarify funding timing", "developer")
    with pytest.raises(SpecRejected, match="Expected spec version 2"):
        add_spec(tmp_root, spec)
    card = add_spec(tmp_root, spec.model_copy(update={"version": 2}))
    assert card.current_spec_version == 2 and card.revision_count == 1


def test_add_spec_enforces_revision_limit(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    limit = load_system_config(tmp_root).loop.max_revisions_per_hypothesis
    for version in range(1, limit + 2):
        card = add_spec(tmp_root, spec.model_copy(update={"version": version}))
        assert card.revision_count == version - 1
        transition(tmp_root, "H-0001", "needs_clarification", "Clarify next revision", "developer")
    before = _snapshot(tmp_root)
    with pytest.raises(SpecRejected, match="revision limit reached"):
        add_spec(tmp_root, spec.model_copy(update={"version": limit + 2}))
    assert _snapshot(tmp_root) == before


def test_add_spec_enforces_leverage(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    with pytest.raises(SpecRejected, match="Leverage exceeds limit"):
        add_spec(tmp_root, spec.model_copy(update={"leverage": 100.1}))
    assert add_spec(tmp_root, spec.model_copy(update={"leverage": 100})).status == "spec_ready"


def test_add_spec_enforces_parameter_limit(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    parameters = [Parameter(name="a", values=list(range(6))), Parameter(name="b", values=list(range(6)))]
    with pytest.raises(SpecRejected, match="Parameter combinations exceed limit"):
        add_spec(tmp_root, spec.model_copy(update={"parameters": parameters}))
    parameters[0] = Parameter(name="a", values=list(range(5)))
    assert add_spec(tmp_root, spec.model_copy(update={"parameters": parameters})).status == "spec_ready"


def test_add_spec_never_overwrites_existing_file(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    path = paths_for(tmp_root).spec_path("H-0001", 1)
    atomic_write_json(path, {"immutable": True})
    before = _snapshot(tmp_root)
    with pytest.raises(SpecRejected, match="immutable"):
        add_spec(tmp_root, spec)
    assert _snapshot(tmp_root) == before


def test_add_spec_requires_existing_gate_profile(tmp_root: Path, draft: HypothesisCard, spec: Spec) -> None:
    register_hypothesis(tmp_root, draft)
    with pytest.raises(SpecRejected, match="Unknown gate profile"):
        add_spec(tmp_root, spec.model_copy(update={"gate_profile": "missing"}))


def test_add_spec_requires_existing_card(tmp_root: Path, spec: Spec) -> None:
    with pytest.raises(SpecRejected, match="Hypothesis does not exist"):
        add_spec(tmp_root, spec)


@pytest.mark.parametrize("status", ["draft", "needs_clarification", "gate_failed", "audit_failed"])
def test_add_spec_accepts_only_documented_edit_states(
    tmp_root: Path, draft: HypothesisCard, spec: Spec, status: HypothesisStatus,
) -> None:
    card = register_hypothesis(tmp_root, draft)
    atomic_write_json(paths_for(tmp_root).card_path("H-0001"), card.model_copy(update={"status": status}))
    assert add_spec(tmp_root, spec).status == "spec_ready"


def test_kill_writes_searchable_graveyard_entry(tmp_root: Path, draft: HypothesisCard) -> None:
    register_hypothesis(tmp_root, draft)
    reason = "Funding edge disappeared under realistic cost stress"
    card = transition(tmp_root, "H-0001", "killed", reason, "analyst")
    graveyard = load_graveyard(tmp_root)
    assert card.status == "killed" and len(graveyard) == 1
    assert graveyard[0].cause_of_death == reason
    refs = find_similar(draft, [], graveyard, 0.6)
    assert refs[0].id == "H-0001" and refs[0].source == "graveyard"
    assert read_jsonl(paths_for(tmp_root).events)[-1]["message"] == f"draft -> killed: {reason}"


def test_invalid_kill_reason_does_not_partially_update(tmp_root: Path, draft: HypothesisCard) -> None:
    register_hypothesis(tmp_root, draft)
    before = _snapshot(tmp_root)
    with pytest.raises(ValidationError):
        transition(tmp_root, "H-0001", "killed", "short", "cli")
    assert _snapshot(tmp_root) == before


def test_ids_scan_maximum_across_records_without_reserving(tmp_root: Path) -> None:
    paths = paths_for(tmp_root)
    (paths.research / "H-0008").mkdir()
    (paths.research / "H-invalid").mkdir()
    assert next_hypothesis_id(tmp_root) == "H-0009"
    for kind in ("D", "R", "Q", "L", "RC"):
        assert next_id(tmp_root, kind) == f"{kind}-{'000001' if kind in {'D', 'R'} else '0001'}"
    append_jsonl(paths.decisions, {"decision_id": "D-000012"})
    append_jsonl(paths.decisions, {"decision_id": "D-000002"})
    append_jsonl(paths.ledger, {"run_id": "R-000019"})
    append_jsonl(paths.lessons, {"lesson_id": "L-0020"})
    append_jsonl(paths.questions_path("H-0001"), {"question_id": "Q-0004", "type": "question"})
    append_jsonl(paths.questions_path("H-0008"), {"question_id": "Q-0009", "type": "answer"})
    atomic_write_json(paths.results_dir("H-0008") / "RC-0017.json", {})
    for kind, expected in {"D": "D-000013", "R": "R-000020", "L": "L-0021", "Q": "Q-0010", "RC": "RC-0018"}.items():
        assert next_id(tmp_root, kind) == expected
        assert next_id(tmp_root, kind) == expected
    assert not paths.lock.exists()
    with pytest.raises(ValueError, match="Unknown ID kind"):
        next_id(tmp_root, "unknown")


def test_config_is_frozen_and_reports_missing_keys(tmp_root: Path) -> None:
    config = load_system_config(tmp_root)
    assert config.loop.max_revisions_per_hypothesis == 10
    assert load_gate_profile(tmp_root).forward_duration_days == 14
    with pytest.raises(FrozenInstanceError):
        config.loop.max_revisions_per_hypothesis = 8
    with pytest.raises(KeyError, match="Unknown gate profile: missing"):
        load_gate_profile(tmp_root, "missing")
    path = tmp_root / "config" / "system.toml"
    path.write_text(path.read_text(encoding="utf-8").replace('analyst_effort = "high"\n', ""), encoding="utf-8")
    with pytest.raises(ValueError, match=r"models\.analyst_effort"):
        load_system_config(tmp_root)
