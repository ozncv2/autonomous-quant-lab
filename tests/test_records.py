from pathlib import Path

from pydantic import ValidationError
import pytest

from lab import records
from lab.cli import main
from lab.paths import paths_for
from lab.registry import add_spec, load_card, register_hypothesis, transition
from lab.schemas import Lesson
from lab.store import append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow


PROJECT = Path(__file__).resolve().parents[1]


def decision_data():
    return read_json(PROJECT / "templates" / "decision.example.json")


def ready(root, draft, spec):
    card = register_hypothesis(root, draft)
    add_spec(root, spec.model_copy(update={"hypothesis_id": card.id}))
    return card.id


def gated(root, draft, spec):
    hid = ready(root, draft, spec)
    transition(root, hid, "implemented", "Implementation ready", "developer")
    transition(root, hid, "gate_passed", "Synthetic gate passed", "harness")
    return hid


def report(severity=None, quote="return weights"):
    return {"summary": "The implementation follows the specified timing contract.",
            "findings": [] if severity is None else [
                {"severity": severity, "line": 12, "quote": quote, "issue": "Timing review"},
            ]}


def snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes()
            for directory in (root / "research", root / "state")
            for path in directory.rglob("*") if path.is_file()}


def test_decide_allocates_and_replaces_supplied_id_and_timestamp(tmp_root, draft):
    register_hypothesis(tmp_root, draft)
    data = {**decision_data(), "decision_id": "ignored", "ts": "ignored"}
    before = utcnow()
    first = records.decide(tmp_root, data)
    second = records.decide(tmp_root, {key: value for key, value in data.items()
                                     if key not in {"decision_id", "ts"}})
    assert (first.decision_id, second.decision_id) == ("D-000001", "D-000002")
    assert before <= first.ts <= utcnow()
    paths = paths_for(tmp_root)
    assert read_jsonl(paths.decisions) == [first.model_dump(mode="json"), second.model_dump(mode="json")]
    assert read_jsonl(paths.events)[-1]["actor"] == "analyst"
    assert read_jsonl(paths.events)[-1]["type"] == "info"


def test_decide_rejects_missing_card_and_invalid_data_without_writes(tmp_root):
    before = snapshot(tmp_root)
    with pytest.raises(records.RecordRejected, match="does not exist"):
        records.decide(tmp_root, decision_data())
    with pytest.raises(ValidationError):
        records.decide(tmp_root, {**decision_data(), "unknown": True})
    assert snapshot(tmp_root) == before
    assert records.decide(tmp_root, {**decision_data(), "hypothesis_id": None}).decision_id == "D-000001"


def test_memory_retrospective_needs_no_card_or_prediction(tmp_root):
    data = decision_data()
    del data["prediction"]
    decision = records.decide(tmp_root, {**data, "kind": "retrospective", "hypothesis_id": None})
    assert decision.hypothesis_id is None and decision.prediction == []


def test_ask_requires_ready_spec_and_transitions_with_same_question_id(tmp_root, draft, spec):
    card = register_hypothesis(tmp_root, draft)
    before = snapshot(tmp_root)
    with pytest.raises(records.RecordRejected, match="spec_ready"):
        records.ask(tmp_root, card.id, "Which timing should be used?")
    assert snapshot(tmp_root) == before
    add_spec(tmp_root, spec)
    question = records.ask(tmp_root, card.id, "Which timing should be used?", ["close", "open"])
    assert question.question_id == "Q-0001" and question.spec_version == 1 and question.blocking
    assert load_card(tmp_root, card.id).status == "needs_clarification"
    paths = paths_for(tmp_root)
    assert read_jsonl(paths.questions_path(card.id)) == [question.model_dump(mode="json")]
    event = read_jsonl(paths.events)[-1]
    assert event["actor"] == "developer" and "developer question Q-0001" in event["message"]


def test_answer_appends_once_and_does_not_implicitly_change_status(tmp_root, draft, spec):
    hid = ready(tmp_root, draft, spec)
    question = records.ask(tmp_root, hid, "Which settled price should be used?")
    answer = records.answer(tmp_root, question.question_id, "Use the last settled close.", 2)
    assert answer.new_spec_version == 2
    assert load_card(tmp_root, hid).status == "needs_clarification"
    before = snapshot(tmp_root)
    with pytest.raises(records.RecordRejected, match="already answered"):
        records.answer(tmp_root, question.question_id, "Duplicate")
    with pytest.raises(records.RecordRejected, match="does not exist"):
        records.answer(tmp_root, "Q-9999", "Unknown")
    assert snapshot(tmp_root) == before
    assert read_jsonl(paths_for(tmp_root).events)[-1]["actor"] == "analyst"


def test_lesson_full_update_and_retirement_preserve_history(tmp_root, monkeypatch, capsys):
    first = records.lesson(tmp_root, "Respect execution delays.", ["family:trend"], ["RC-0001"],
                           "single_run", title="Delays affect execution")
    path = paths_for(tmp_root).lessons
    original = path.read_bytes()
    revised = records.lesson(tmp_root, "Respect measured delays.", ["family:trend"], ["RC-0002"],
                             "multiple_runs", first.lesson_id)
    replacement = records.lesson(tmp_root, "Use the revised delay model.", ["family:trend"], ["RC-0003"],
                                 "forward", title="Revised delays")
    monkeypatch.chdir(tmp_root)
    before = snapshot(tmp_root)
    assert main(["lesson", "--id", first.lesson_id, "--retire"]) == 2
    reason = capsys.readouterr().err
    assert "--supersedes" in reason and "--retire --by <newer lesson that contradicts or replaces it>" in reason
    assert snapshot(tmp_root) == before
    assert main(["lesson", "--id", first.lesson_id, "--retire", "--by", replacement.lesson_id]) == 0
    assert capsys.readouterr().out.strip() == first.lesson_id
    retired = Lesson.model_validate(read_jsonl(path)[-1])
    assert first.lesson_id == revised.lesson_id == retired.lesson_id == "L-0001"
    assert retired.title == first.title
    assert retired.status == "retired" and path.read_bytes().startswith(original)
    assert retired.retired_by == replacement.lesson_id
    changed = {"ts", "status", "retired_by"}
    assert retired.model_dump(exclude=changed) == revised.model_dump(exclude=changed)
    assert read_jsonl(paths_for(tmp_root).events)[-1]["message"] == "Lesson L-0001 (retired): replaced by L-0002"
    assert len(read_jsonl(path)) == 4
    with pytest.raises(records.RecordRejected, match="does not exist"):
        records.lesson(tmp_root, "Missing lesson", ["all"], ["RC-0001"], "single_run", "L-9999")
    assert records.lesson(tmp_root, "Next lesson", ["all"], ["RC-0002"], "forward", title="Next rule").lesson_id == "L-0003"


@pytest.mark.parametrize("by,reason", [
    ("L-9999", "exist and be active"), ("L-0003", "exist and be active"), ("L-0001", "itself"),
    ("L-0002", "newer"), ("L-0004", "newer"),
])
def test_retirement_rejects_unknown_retired_self_older_and_tied_replacements(tmp_root, by, reason):
    fields = dict(text="Initial rule", scope=["general"], evidence=["RC-0001"], strength="single_run", title="A rule")
    for _ in range(3):
        records.lesson(tmp_root, **fields)
    revised = records.lesson(tmp_root, lesson_id="L-0001", title="Revised rule")
    append_jsonl(paths_for(tmp_root).lessons, revised.model_copy(update={"lesson_id": "L-0004"}))
    newest = records.lesson(tmp_root, **fields)
    records.lesson(tmp_root, lesson_id="L-0003", retire=True, by=newest.lesson_id)
    before = snapshot(tmp_root)
    with pytest.raises(records.RecordRejected, match=reason):
        records.lesson(tmp_root, lesson_id="L-0001", retire=True, by=by)
    assert snapshot(tmp_root) == before


def test_new_lesson_requires_title_and_title_only_requires_existing_id(tmp_root, monkeypatch, capsys):
    monkeypatch.chdir(tmp_root)
    before = snapshot(tmp_root)
    assert main(["lesson", "--text", "Rule", "--scope", "general", "--evidence", "RC-0001",
                 "--strength", "single_run"]) == 2
    assert "--title" in capsys.readouterr().err
    assert main(["lesson", "--id", "L-0001", "--title", "New title"]) == 2
    assert "does not exist" in capsys.readouterr().err
    assert snapshot(tmp_root) == before


@pytest.mark.parametrize("retired", [False, True])
def test_retitle_preserves_latest_lesson_including_status(tmp_root, retired, monkeypatch):
    previous = records.lesson(tmp_root, "Full rule", ["general"], ["H-0001"], "single_run", title="First title")
    if retired:
        newer = records.lesson(tmp_root, "Replacement", ["general"], ["H-0002"], "forward", title="Newer claim")
        previous = records.lesson(tmp_root, lesson_id=previous.lesson_id, retire=True, by=newer.lesson_id)
    path = paths_for(tmp_root).lessons
    original = path.read_bytes()
    monkeypatch.chdir(tmp_root)
    assert main(["lesson", "--id", previous.lesson_id, "--title", "Revised title"]) == 0
    latest = Lesson.model_validate(read_jsonl(path)[-1])
    assert latest.title == "Revised title" and latest.ts > previous.ts
    assert latest.model_dump(exclude={"ts", "title"}) == previous.model_dump(exclude={"ts", "title"})
    assert path.read_bytes().startswith(original)


def test_merge_unions_latest_evidence_and_appends_retirements_and_events(tmp_root, monkeypatch):
    paths = paths_for(tmp_root)
    first = records.lesson(tmp_root, "Original", ["general"], ["RC-0009"], "single_run", title="Original claim")
    first = records.lesson(tmp_root, "First rule", ["general"], ["RC-0001", "RC-0002"], "single_run",
                           first.lesson_id, title="Updated claim")
    second = records.lesson(tmp_root, "Second rule", ["general"], ["RC-0003", "RC-0001"], "single_run",
                            title="Second claim")
    original = {p: p.read_bytes() for p in (paths.lessons, paths.events)}
    monkeypatch.chdir(tmp_root)
    assert main(["lesson", "--title", "Consolidated rule", "--text", "Both claims", "--scope", "general",
                 "--evidence", "RC-0002", "RC-0004", " RC-0002 ", "--strength", "multiple_runs",
                 "--supersedes", first.lesson_id, second.lesson_id]) == 0
    merged, *retired = [Lesson.model_validate(row) for row in read_jsonl(paths.lessons)[-3:]]
    assert merged.status == "active" and merged.supersedes == ["L-0001", "L-0002"]
    assert merged.evidence_refs == ["RC-0002", "RC-0004", "RC-0001", "RC-0003"]
    for old, new, event in zip((first, second), retired, read_jsonl(paths.events)[-2:], strict=True):
        assert new.ts > old.ts and new.status == "retired" and new.retired_by == merged.lesson_id
        changed = {"ts", "status", "retired_by"}
        assert new.model_dump(exclude=changed) == old.model_dump(exclude=changed)
        assert event["type"] == "info" and event["ref"] == old.lesson_id
        assert event["message"] == f"Lesson {old.lesson_id} (retired): superseded by {merged.lesson_id}"
    assert all(p.read_bytes().startswith(data) for p, data in original.items())
    updated = records.lesson(tmp_root, "Combined text", ["general"], merged.evidence_refs,
                             "multiple_runs", merged.lesson_id, title="Updated combined claim")
    assert updated.title == "Updated combined claim" and updated.supersedes == merged.supersedes


@pytest.mark.parametrize("text,tags,error", [
    ("At 0.4 and +0.72 per RC-14.", ["general", "family:trend", "data:funding"],
     "Merge drops numbers: L-0001: 0.44, -0.72; L-0002: 14"),
    ("Over 14 bars at 0.4400, -0,72 and 0.4.", ["general"],
     "Merge drops scope tags: data:funding, family:trend"),
    ("Over 14 bars at 0.4400, -0,72 and 0.4.", ["general", " FAMILY:Trend ", "data:funding"], None),
])
def test_merge_preserves_normalized_numbers_and_scope(tmp_root, text, tags, error):
    first = records.lesson(tmp_root, "L-9012 and H-3031 measured 0,440 and -0.720; repeat 0.44.",
                           ["general", "family:trend"], ["RC-0001"], "single_run", title="Signed thresholds")
    second = records.lesson(tmp_root, "D-987654, Q-0777, R-654321 and RC-8888 give +14.00 bars at 0,40.",
                            ["data:funding"], ["RC-0002"], "single_run", title="Window length")
    fields = dict(text=text, scope=tags, evidence=["RC-0003"], strength="multiple_runs",
                  title="Combined thresholds", supersedes=[first.lesson_id, second.lesson_id])
    if error:
        before = snapshot(tmp_root)
        with pytest.raises(records.RecordRejected) as rejected:
            records.lesson(tmp_root, **fields)
        assert error in str(rejected.value)
        if "numbers" in error:
            assert "300 characters" in str(rejected.value) and "do not merge" in str(rejected.value)
        assert snapshot(tmp_root) == before
    else:
        merged = records.lesson(tmp_root, **fields)
        assert merged.scope == ["data:funding", "family:trend", "general"]
        assert merged.supersedes == [first.lesson_id, second.lesson_id]


def test_retitle_legacy_row_preserves_all_other_fields(tmp_root):
    path = paths_for(tmp_root).lessons
    original = read_json(PROJECT / "templates" / "lesson.example.json")
    append_jsonl(path, original)
    records.lesson(tmp_root, lesson_id=original["lesson_id"], title="Align settled funding with the signal")
    old, new = read_jsonl(path)
    assert old == original and new.pop("title") == "Align settled funding with the signal"
    assert new.pop("ts") != old.pop("ts")
    assert new == old


@pytest.mark.parametrize("ids,extra,reason", [
    (["L-0001", "L-9999"], {}, "exist and be active"),
    (["L-0001", "L-0002"], {}, "exist and be active"),
    (["L-0001", "L-0001"], {}, "duplicate"),
    (["L-0004"], {}, "itself"),
    (["L-0001"], {"lesson_id": "L-0002"}, "only allowed for a new lesson"),
    (["L-0001"], {"lesson_id": "L-0002", "retire": True}, "only allowed for a new lesson"),
    (["L-0001"], {"title": "x"}, "at least 3 characters"),
])
def test_invalid_merge_appends_nothing(tmp_root, ids, extra, reason):
    fields = dict(text="A rule", scope=["general"], evidence=["RC-0001"], strength="single_run", title="First title")
    records.lesson(tmp_root, **fields)
    second = records.lesson(tmp_root, **fields)
    newer = records.lesson(tmp_root, **fields)
    records.lesson(tmp_root, lesson_id=second.lesson_id, retire=True, by=newer.lesson_id)
    before = snapshot(tmp_root)
    with pytest.raises(ValueError, match=reason):
        records.lesson(tmp_root, **{**fields, **extra}, supersedes=ids)
    assert snapshot(tmp_root) == before


@pytest.mark.parametrize("verdict,severity,quote", [
    ("fail", None, ""), ("fail", "minor", "code"), ("fail", "major", " "),
    ("fail", "critical", ""), ("pass", "critical", "code"), ("pass", "major", "code"),
])
def test_audit_rule_rejections_are_exit_two_and_write_nothing(
    tmp_root, draft, spec, verdict, severity, quote, monkeypatch,
):
    hid = gated(tmp_root, draft, spec)
    atomic_write_json(tmp_root / "findings.json", report(severity, quote))
    monkeypatch.chdir(tmp_root)
    before = snapshot(tmp_root)
    assert main(["audit", hid, "--verdict", verdict, "--findings-file", "findings.json"]) == 2
    assert snapshot(tmp_root) == before


@pytest.mark.parametrize("verdict,severity", [("pass", None), ("pass", "minor"), ("fail", "major"),
                                              ("fail", "critical")])
def test_audit_persists_report_and_transitions(tmp_root, draft, spec, verdict, severity, monkeypatch):
    from lab.harness import holdout

    hid = gated(tmp_root, draft, spec)
    data = report(severity)
    approval = {"candidate_id": "a" * 64, "result_id": "RC-0001"}
    monkeypatch.setattr(holdout, "candidate_for_audit", lambda *_: approval)
    assert records.audit(tmp_root, hid, verdict, data) == f"{hid}-audit_v1"
    saved = read_json(paths_for(tmp_root).hypothesis_dir(hid) / "audit_v1.json")
    assert saved["summary"] == data["summary"] and saved["verdict"] == verdict
    assert set(saved) == {"verdict", "created", "summary", "findings"} | ({"approved"} if verdict == "pass" else set())
    if verdict == "pass":
        assert saved["approved"] == approval
    assert load_card(tmp_root, hid).status == ("audit_passed" if verdict == "pass" else "audit_failed")
    assert read_jsonl(paths_for(tmp_root).events)[-1]["actor"] == "auditor"
    with pytest.raises(records.RecordRejected, match="gate_passed"):
        records.audit(tmp_root, hid, verdict, data)


def test_audit_requires_a_measured_candidate(tmp_root, draft, spec):
    hid = gated(tmp_root, draft, spec)
    with pytest.raises(ValueError, match="önceden kayıtlı aday"):
        records.audit(tmp_root, hid, "pass", report())
    assert load_card(tmp_root, hid).status == "gate_passed"


def test_audit_schema_forbids_extra_fields_and_short_summary(tmp_root):
    with pytest.raises(ValidationError):
        records.audit(tmp_root, "H-0001", "pass", {**report(), "extra": True})
    with pytest.raises(ValidationError):
        records.audit(tmp_root, "H-0001", "pass", {**report(), "summary": "short"})


def test_record_cli_commands_print_ids_and_validate_arguments(tmp_root, draft, spec, monkeypatch, capsys):
    hid = ready(tmp_root, draft, spec)
    atomic_write_json(tmp_root / "decision.json", decision_data())
    monkeypatch.chdir(tmp_root)
    assert main(["decide", "decision.json"]) == 0
    assert capsys.readouterr().out.strip() == "D-000001"
    assert main(["ask", hid, "--text", "Which settled price should be used?", "--option", "close",
                 "--option", "open"]) == 0
    assert capsys.readouterr().out.strip() == "Q-0001"
    assert main(["answer", "Q-0001", "--text", "Use the close", "--new-spec-version", "2"]) == 0
    assert capsys.readouterr().out.strip() == "Q-0001"
    assert main(["lesson", "--title", "Delays matter", "--text", "Respect delays", "--scope", "all", "family:trend",
                 "--evidence", "RC-0001", "RC-0002", "--strength", "multiple_runs"]) == 0
    assert capsys.readouterr().out.strip() == "L-0001"
    assert main(["ask", hid, "--text", "Which price?"]) == 2
    assert main(["answer", "Q-0001", "--text", ""]) == 2
    assert main(["answer", "Q-9999", "--text", "valid", "--new-spec-version", "bad"]) == 1
