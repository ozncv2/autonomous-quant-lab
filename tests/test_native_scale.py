from datetime import timedelta
import re

import pytest
from pydantic import ValidationError

from lab.context import _related_lessons
from lab.ids import next_hypothesis_id, next_id
from lab.memory import MemorySnapshot
from lab.native.publish import _allowed
from lab.native import worker
from lab.orchestrator import _commit_message
from lab.paths import paths_for
from lab.registry import load_card, load_cards, register_hypothesis
from lab.schemas import Decision, Event, HypothesisCard, Lesson, Question, ResultCard, RunRecord
from lab.store import append_jsonl, atomic_write_json, read_json
from lab.timeutil import utcnow


@pytest.fixture
def id_contracts(draft, result_card, run_record):
    now = utcnow()
    return {
        "H": (HypothesisCard, "id", 4, draft.model_dump()),
        "RC": (ResultCard, "result_id", 4, result_card.model_dump()),
        "R": (RunRecord, "run_id", 6, run_record.model_dump()),
        "L": (Lesson, "lesson_id", 4, {"ts": now, "text": "Preserve settled evidence.",
                                       "scope": ["general"], "evidence_refs": ["H-10000"],
                                       "evidence_strength": "single_run"}),
        "Q": (Question, "question_id", 4, {"ts": now, "hypothesis_id": "H-10000", "spec_version": 1,
                                           "text": "Which declared source should be used?"}),
        "D": (Decision, "decision_id", 6, {"ts": now, "kind": "new_hypothesis", "summary": "Continue research",
                                           "rationale": "A distinct mechanism has a new falsifiable prediction.",
                                           "model": "native", "prompt_version": "v1"}),
    }


@pytest.mark.parametrize("kind", ["H", "L", "Q", "RC", "R", "D"])
def test_id_contracts_grow_past_display_width_and_reject_malformed_values(id_contracts, kind):
    model, field, width, base = id_contracts[kind]
    for number in (10 ** width, 10 ** (width + 2)):
        value = f"{kind}-{number}"
        assert getattr(model.model_validate({**base, field: value}), field) == value
    for invalid in (f"{kind}--{'1' * width}", f"{kind}-+{'1' * width}", f"{kind}-{'1' * (width - 1)}",
                    f"{kind}-{'1' * width}x", f"../{kind}-{'1' * width}"):
        with pytest.raises(ValidationError):
            model.model_validate({**base, field: invalid})


def test_hypothesis_allocator_registers_and_loads_h10000(tmp_root, draft):
    paths = paths_for(tmp_root)
    (paths.research / "H-9999").mkdir()
    assert next_hypothesis_id(tmp_root) == "H-10000"
    created = register_hypothesis(tmp_root, draft)
    assert created.id == "H-10000"
    assert load_card(tmp_root, created.id).id == "H-10000"
    assert next_hypothesis_id(tmp_root) == "H-10001"


def test_result_and_run_allocators_cross_9999_and_999999(tmp_root, result_card, run_record):
    paths = paths_for(tmp_root)
    previous_result = result_card.model_copy(update={"result_id": "RC-9999", "hypothesis_id": "H-10000"})
    atomic_write_json(paths.results_dir("H-10000") / "RC-9999.json", previous_result)
    assert next_id(tmp_root, "RC") == "RC-10000"
    created_result = ResultCard.model_validate({**previous_result.model_dump(), "result_id": next_id(tmp_root, "RC")})
    atomic_write_json(paths.results_dir("H-10000") / f"{created_result.result_id}.json", created_result)
    assert next_id(tmp_root, "RC") == "RC-10001"
    append_jsonl(paths.ledger, run_record.model_copy(update={"run_id": "R-999999"}))
    assert next_id(tmp_root, "R") == "R-1000000"
    created_run = RunRecord.model_validate({**run_record.model_dump(), "run_id": next_id(tmp_root, "R")})
    append_jsonl(paths.ledger, created_run)
    assert next_id(tmp_root, "R") == "R-1000001"


@pytest.mark.parametrize("kind,previous,next_value", [
    ("L", "L-9999", "L-10000"), ("Q", "Q-9999", "Q-10000"), ("D", "D-999999", "D-1000000"),
])
def test_other_allocators_preserve_unbounded_numbering(tmp_root, id_contracts, kind, previous, next_value):
    paths = paths_for(tmp_root)
    model, field, _, base = id_contracts[kind]
    destination = {"L": paths.lessons, "Q": paths.questions_path("H-10000"), "D": paths.decisions}[kind]
    append_jsonl(destination, model.model_validate({**base, field: previous}))
    assert next_id(tmp_root, kind) == next_value
    assert getattr(model.model_validate({**base, field: next_value}), field) == next_value


def test_cards_keep_numeric_order_after_h9999(tmp_root, draft):
    paths = paths_for(tmp_root)
    for hid in ("H-10001", "H-9999", "H-10000", "H-0100"):
        atomic_write_json(paths.card_path(hid), draft.model_copy(update={"id": hid}))
    assert [card.id for card in load_cards(tmp_root)] == ["H-0100", "H-9999", "H-10000", "H-10001"]


def test_extended_ids_remain_visible_in_lesson_links_and_curation(tmp_root, draft):
    paths = paths_for(tmp_root)
    card = draft.model_copy(update={"id": "H-10000"})
    atomic_write_json(paths.results_dir(card.id) / "RC-10000.json", {})
    common = {"ts": utcnow(), "text": "A specific observation linked to the selected evidence.",
              "scope": ["unrelated"], "evidence_strength": "single_run"}
    lessons = [
        Lesson(**common, lesson_id="L-10000", evidence_refs=["research/H-10000/spec_v1.json"]),
        Lesson(**common, lesson_id="L-10001", evidence_refs=["research/H-9999/results/RC-10000.json"]),
        Lesson(**common, lesson_id="L-10002", evidence_refs=["H-10001"]),
    ]
    assert [item.lesson_id for item in _related_lessons(paths, card.id, card, lessons)] == ["L-10000", "L-10001"]
    before = MemorySnapshot({"L-10000"}, "Use L-10000.")
    assert before.curation_error(before) is None
    invalid = MemorySnapshot({"L-10000"}, "Use L-10001.")
    assert "L-10001" in invalid.curation_error(before)


def test_commit_summary_keeps_full_extended_identifiers(tmp_root, draft):
    paths = paths_for(tmp_root)
    atomic_write_json(paths.card_path("H-10000"), draft.model_copy(update={"id": "H-10000"}))
    atomic_write_json(paths.results_dir("H-10000") / "RC-10000.json", {})
    append_jsonl(paths.decisions, {"decision_id": "D-1000000"})
    append_jsonl(paths.lessons, {"lesson_id": "L-10000"})
    append_jsonl(paths.questions_path("H-10000"), {"question_id": "Q-10000"})
    identifiers = ["H-10000", "RC-10000", "D-1000000", "L-10000", "Q-10000"]
    now = utcnow()
    append_jsonl(paths.events, Event(ts=now, type="info", actor="orchestrator", message="Linked " + " ".join(identifiers)))
    message = _commit_message(tmp_root, "native", "H-10000", True, "", now - timedelta(seconds=1), 0, set(), [])
    new_ids = next(line for line in message.splitlines() if line.startswith("New ids:"))
    assert all(identifier in new_ids for identifier in identifiers)


def test_native_worker_dispatch_accepts_h10000_and_rejects_invalid_ids(tmp_root, tmp_path, monkeypatch):
    calls = []

    def execute(root, action, hid):
        calls.append((root, action, hid))
        return {"ok": True, "exit_code": 0, "action": action, "hid": hid}

    monkeypatch.setattr(worker, "execute", execute)
    output = tmp_path / "large-id-worker" / "result.json"
    arguments = ["--root", str(tmp_root), "--action", "leakcheck", "--output", str(output)]
    assert worker.main([*arguments, "--hid", "H-10000"]) == 0
    assert calls == [(tmp_root.resolve(), "leakcheck", "H-10000")]
    assert read_json(output)["hid"] == "H-10000"
    assert worker.main([*arguments, "--hid", "H--10000"]) == 4
    assert len(calls) == 1


@pytest.mark.parametrize("relative", [
    "research/H-10000/card.json", "research/H-10000/results/RC-10000.json",
    "research/H-100000/native/task-1.json", "products/H-10000/" + "a" * 64 + "/package.json",
])
def test_native_publication_accepts_extended_hypothesis_and_result_paths(relative):
    assert _allowed(relative)


@pytest.mark.parametrize("relative", [
    "research/H--10000/card.json", "research/H-100/card.json", "research/H-10000/results/RC--10000.json",
    "research/H-10000/results/RC-100.json", "products/H--10000/" + "a" * 64 + "/package.json",
])
def test_native_publication_rejects_negative_or_short_identifiers(relative):
    assert not _allowed(relative)


def test_exported_schema_patterns_accept_extended_ids():
    from pathlib import Path

    folder = Path(__file__).resolve().parents[1] / "schemas"
    fields = {"hypothesis_card": ("id", "H-10000"), "spec": ("hypothesis_id", "H-10000"),
              "lesson": ("lesson_id", "L-10000"), "question": ("question_id", "Q-10000"),
              "result_card": ("result_id", "RC-10000"), "run_record": ("run_id", "R-1000000"),
              "decision": ("decision_id", "D-1000000")}
    for name, (field, value) in fields.items():
        definition = read_json(folder / f"{name}.schema.json")["properties"][field]
        pattern = definition.get("pattern") or next(item["pattern"] for item in definition["anyOf"] if "pattern" in item)
        assert re.fullmatch(pattern, value)
