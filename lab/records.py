"""Validated agent records and their lifecycle rules."""

from datetime import UTC, datetime
from pathlib import Path
import re
from typing import Any, Literal

from pydantic import Field

from lab.config import load_system_config
from lab.ids import next_id
from lab.memory import load_lessons
from lab.paths import paths_for
from lab.registry import _transition_locked, load_card
from lab.schemas import Answer, Contract, Decision, Event, Lesson, Question
from lab.store import FileLock, append_jsonl, append_jsonl_many, atomic_write_json, read_jsonl
from lab.timeutil import to_iso, utcnow


class RecordRejected(ValueError):
    pass


class AuditFinding(Contract):
    severity: Literal["critical", "major", "minor"]
    line: int | None
    quote: str
    issue: str


class AuditReport(Contract):
    summary: str = Field(min_length=20)
    findings: list[AuditFinding]


def _lock(root: Path) -> FileLock:
    return FileLock(paths_for(root).lock,
                    stale_seconds=load_system_config(root).loop.lock_stale_seconds)


def _card(root: Path, hid: str, status: str | None = None):
    try:
        card = load_card(root, hid)
    except FileNotFoundError as error:
        raise RecordRejected(f"Hypothesis does not exist: {hid}") from error
    if status is not None and card.status != status:
        raise RecordRejected(f"{hid} must be {status} (current status: {card.status})")
    return card


def decide(root: Path, data: dict[str, Any]) -> Decision:
    with _lock(root):
        decision = Decision.model_validate({
            **data, "decision_id": next_id(root, "D"), "ts": utcnow(),
        })
        if decision.hypothesis_id is not None:
            _card(root, decision.hypothesis_id)
        paths = paths_for(root)
        append_jsonl(paths.decisions, decision)
        append_jsonl(paths.events, Event(
            ts=decision.ts, type="info", actor="analyst",
            hypothesis_id=decision.hypothesis_id, ref=decision.decision_id,
            message=f"Decision {decision.decision_id}: {decision.summary}",
        ))
        return decision


def ask(root: Path, hid: str, text: str, options: list[str] | None = None) -> Question:
    with _lock(root):
        card = _card(root, hid, "spec_ready")
        if card.current_spec_version is None:
            raise RecordRejected(f"{hid} has no current spec version")
        question = Question(
            question_id=next_id(root, "Q"), ts=utcnow(), hypothesis_id=hid,
            spec_version=card.current_spec_version, text=text, options=options or [], blocking=True,
        )
        paths = paths_for(root)
        append_jsonl(paths.questions_path(hid), question)
        append_jsonl(paths.events, Event(
            ts=question.ts, type="info", actor="developer", hypothesis_id=hid,
            ref=question.question_id, message=f"Question {question.question_id}: {question.text}",
        ))
        _transition_locked(root, hid, "needs_clarification",
                           f"developer question {question.question_id}", "developer")
        return question


def answer(root: Path, qid: str, text: str, new_spec_version: int | None = None) -> Answer:
    with _lock(root):
        paths = paths_for(root)
        for path in sorted(paths.research.glob("H-*/questions.jsonl")):
            rows = read_jsonl(path)
            question = next((Question.model_validate(row) for row in rows
                             if row.get("type") == "question" and row["question_id"] == qid), None)
            if question is None:
                continue
            if any(row.get("type") == "answer" and row["question_id"] == qid for row in rows):
                raise RecordRejected(f"Question already answered: {qid}")
            result = Answer(question_id=qid, ts=utcnow(), text=text,
                            new_spec_version=new_spec_version)
            append_jsonl(path, result)
            append_jsonl(paths.events, Event(
                ts=result.ts, type="info", actor="analyst", hypothesis_id=question.hypothesis_id,
                ref=qid, message=f"Answered {qid}: {result.text}",
            ))
            return result
        raise RecordRejected(f"Question does not exist: {qid}")


def _superseded_lessons(new_id: str, ids: list[str], latest: dict[str, Lesson]) -> list[Lesson]:
    if len(set(ids)) != len(ids):
        raise RecordRejected("--supersedes contains a duplicate lesson id")
    if new_id in ids:
        raise RecordRejected("A lesson cannot supersede itself")
    replaced = []
    for lesson_id in ids:
        item = latest.get(lesson_id)
        if item is None or item.status != "active":
            raise RecordRejected(f"Superseded lesson must exist and be active: {lesson_id}")
        replaced.append(item)
    return replaced


def _lesson_numbers(text: str) -> list[str]:
    text = re.sub(r"\b(?:L|H|D|Q|R|RC)-\d+\b", " ", text)
    numbers = []
    for token in re.findall(r"-?\d+(?:[.,]\d+)?", text):
        number = token.replace(",", ".")
        if "." in number:
            number = number.rstrip("0").rstrip(".")
        numbers.append(number)
    return list(dict.fromkeys(numbers))


def _check_merge(merged: Lesson, sources: list[Lesson]) -> None:
    numbers = set(_lesson_numbers(merged.text))
    dropped = []
    for item in sources:
        missing = [number for number in _lesson_numbers(item.text) if number not in numbers]
        if missing:
            dropped.append(f"{item.lesson_id}: {', '.join(missing)}")
    errors = []
    if dropped:
        errors.append("Merge drops numbers: " + "; ".join(dropped)
                      + ". Keep them in the text, or do not merge if they do not fit in 300 characters.")
    missing_tags = {tag for item in sources for tag in item.scope}.difference(merged.scope)
    if missing_tags:
        errors.append("Merge drops scope tags: " + ", ".join(sorted(missing_tags)))
    if errors:
        raise RecordRejected(" ".join(errors))


def lesson(
    root: Path, text: str | None = None, scope: list[str] | None = None,
    evidence: list[str] | None = None, strength: str | None = None,
    lesson_id: str | None = None, retire: bool = False, *,
    title: str | None = None, supersedes: list[str] | None = None, by: str | None = None,
) -> Lesson:
    if supersedes is not None and lesson_id is not None:
        raise RecordRejected("--supersedes is only allowed for a new lesson")
    if retire and by is None:
        raise RecordRejected("Retire only by merging with --supersedes or using "
                             "--retire --by <newer lesson that contradicts or replaces it>")
    if retire and lesson_id is None:
        raise RecordRejected("--retire requires --id")
    if by is not None and not retire:
        raise RecordRejected("--by requires --retire")
    if lesson_id is None and title is None:
        raise RecordRejected("--title is required for a new lesson")
    if retire and title is not None:
        raise ValueError("--retire and --title must be separate updates")
    fields = {"text": text, "scope": scope, "evidence_refs": evidence, "evidence_strength": strength}
    title_only = lesson_id is not None and title is not None and all(v is None for v in fields.values())
    if not (retire or title_only) and any(value is None for value in fields.values()):
        raise ValueError("--text, --scope, --evidence and --strength are required")
    with _lock(root):
        paths = paths_for(root)
        latest = {item.lesson_id: item for item in load_lessons(paths)} if lesson_id or supersedes else {}
        values: dict[str, Any] = {"supersedes": []}
        if lesson_id is not None:
            if lesson_id not in latest:
                raise RecordRejected(f"Lesson does not exist: {lesson_id}")
            values = latest[lesson_id].model_dump(exclude_unset=True)
        if retire:
            if by == lesson_id:
                raise RecordRejected("A lesson cannot replace itself")
            replacement = latest.get(by)
            if replacement is None or replacement.status != "active":
                raise RecordRejected(f"Replacement lesson must exist and be active: {by}")
            if replacement.ts <= latest[lesson_id].ts:
                raise RecordRejected(f"Replacement {by} must be newer than the latest row of {lesson_id}")
            values.update(status="retired", retired_by=by)
        elif not title_only:
            values.update(fields, status="active")
            values.pop("retired_by", None)
        if title is not None:
            values["title"] = title

        new_id = lesson_id or next_id(root, "L")
        replaced = _superseded_lessons(new_id, supersedes or [], latest)
        if replaced:
            inherited = [ref for item in replaced for ref in item.evidence_refs]
            values.update(supersedes=supersedes, evidence_refs=(evidence or []) + inherited)

        ts = datetime.now(UTC)
        result = Lesson.model_validate({**values, "lesson_id": new_id, "ts": ts})
        if replaced:
            _check_merge(result, replaced)
            result.evidence_refs = list(dict.fromkeys(result.evidence_refs))
        retired = [item.model_copy(update={"ts": ts, "status": "retired", "retired_by": new_id}) for item in replaced]
        events = [Event(
            ts=ts, type="info", actor="analyst", ref=result.lesson_id,
            message=f"Lesson {result.lesson_id} ({result.status}): " + (f"replaced by {by}" if retire else result.text),
        )]
        events.extend(Event(ts=ts, type="info", actor="analyst", ref=item.lesson_id,
                            message=f"Lesson {item.lesson_id} (retired): superseded by {new_id}")
                      for item in retired)
        rows = [item.model_dump(mode="json", exclude_unset=True) for item in [result, *retired]]
        append_jsonl_many(paths.lessons, rows)
        append_jsonl_many(paths.events, events)
        return result


def audit(root: Path, hid: str, verdict: str, data: dict[str, Any]) -> str:
    report = AuditReport.model_validate(data)
    if verdict not in {"pass", "fail"}:
        raise ValueError("Audit verdict must be pass or fail")
    serious = [finding for finding in report.findings if finding.severity in {"critical", "major"}]
    if verdict == "fail" and (not serious or any(not finding.quote for finding in serious)):
        raise RecordRejected("A failed audit requires major or critical findings with nonempty quotes")
    if verdict == "pass" and serious:
        raise RecordRejected("An audit with major or critical findings cannot pass")
    with _lock(root):
        card = _card(root, hid, "gate_passed")
        if card.current_spec_version is None:
            raise RecordRejected(f"{hid} has no current spec version")
        name = f"audit_v{card.current_spec_version}"
        binding = {}
        if verdict == "pass":
            from lab.harness.holdout import candidate_for_audit

            binding["approved"] = candidate_for_audit(root, hid, card.current_spec_version)
        atomic_write_json(paths_for(root).hypothesis_dir(hid) / f"{name}.json", {
            "verdict": verdict, "created": to_iso(utcnow()), **binding, **report.model_dump(mode="json"),
        })
        _transition_locked(root, hid, "audit_passed" if verdict == "pass" else "audit_failed",
                           report.summary, "auditor")
        return f"{hid}-{name}"
