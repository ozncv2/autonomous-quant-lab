"""Validated agent records and their lifecycle rules."""

from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from lab.config import load_system_config
from lab.ids import next_id
from lab.paths import paths_for
from lab.registry import _transition_locked, load_card
from lab.schemas import Answer, Contract, Decision, Event, Lesson, Question
from lab.store import FileLock, append_jsonl, atomic_write_json, read_jsonl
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


def lesson(
    root: Path, text: str | None = None, scope: list[str] | None = None,
    evidence: list[str] | None = None, strength: str | None = None,
    lesson_id: str | None = None, retire: bool = False,
) -> Lesson:
    if retire and lesson_id is None:
        raise ValueError("--retire requires --id")
    fields = {"text": text, "scope": scope, "evidence_refs": evidence, "evidence_strength": strength}
    if not retire and any(value is None for value in fields.values()):
        raise ValueError("--text, --scope, --evidence and --strength are required")
    with _lock(root):
        paths = paths_for(root)
        if lesson_id is not None:
            previous = next((row for row in reversed(read_jsonl(paths.lessons))
                             if row["lesson_id"] == lesson_id), None)
            if previous is None:
                raise RecordRejected(f"Lesson does not exist: {lesson_id}")
            if retire:
                fields = previous
        result = Lesson.model_validate({
            **fields, "lesson_id": lesson_id or next_id(root, "L"), "ts": utcnow(),
            "status": "retired" if retire else "active",
        })
        append_jsonl(paths.lessons, result)
        append_jsonl(paths.events, Event(
            ts=result.ts, type="info", actor="analyst", ref=result.lesson_id,
            message=f"Lesson {result.lesson_id} ({result.status}): {result.text}",
        ))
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
        atomic_write_json(paths_for(root).hypothesis_dir(hid) / f"{name}.json", {
            "verdict": verdict, "created": to_iso(utcnow()), **report.model_dump(mode="json"),
        })
        _transition_locked(root, hid, "audit_passed" if verdict == "pass" else "audit_failed",
                           report.summary, "auditor")
        return f"{hid}-{name}"
