import hashlib
import json
from pathlib import Path

from lab.config import load_gate_profile, load_system_config
from lab.fingerprint import fingerprint
from lab.ids import next_hypothesis_id
from lab.native.contracts import Job
from lab.native.queue import NativeQueue
from lab.native.results import AnalysisResult, AuditResult, DeveloperResult, ReviewResult, result_model
from lab.harness.source_contract import preflight_source
from lab.native.settings import developer_static_retry_enabled, digest, file_hash, runtime_dir, settings, source_identity
from lab.native.tasks import own, remember, schedule_data
from lab.paths import paths_for
from lab.policy import load_evaluation_policy
from lab.records import answer, ask, audit
from lab.registry import add_spec, load_card, load_cards, register_hypothesis, transition
from lab.schemas import ImplementationNote, Spec
from lab.store import append_jsonl, atomic_write_json, atomic_write_text, read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


def artifact(root: Path, job: Job) -> Path:
    if job.payload.get("hid"):
        return paths_for(root).hypothesis_dir(job.payload["hid"]) / "native" / f"{job.task_id}.json"
    if job.payload.get("round_id"):
        return paths_for(root).research / "native_rounds" / job.payload["round_id"] / f"{job.task_id}.json"
    return paths_for(root).state / "native_data" / f"{job.task_id}.json"


def validate_result(root: Path, job: Job, output: dict):
    model = result_model(job.kind).model_validate(output)
    hashes = job.payload["hashes"]
    if hashes["source_hash"] != source_identity(root)["source_hash"]:
        raise ValueError("Framework source changed after dispatch; a fresh task is required")
    if hashes["policy_id"] != load_evaluation_policy(root).policy_id:
        raise ValueError("Evaluation policy changed after dispatch")
    if hashes["workflow_sha256"] != file_hash(root / "workflows/native_task.py"):
        raise ValueError("Workflow changed after dispatch")
    if digest(job.payload["context"]) != hashes["context_sha256"]:
        raise ValueError("Frozen context identity mismatch")
    if isinstance(model, AuditResult):
        if model.candidate_id != hashes.get("candidate_id"):
            raise ValueError("Audit belongs to a different candidate")
        context = job.payload["context"]
        corpus = context.get("source", "") + "\n" + json.dumps(context.get("spec", {}), ensure_ascii=False, sort_keys=True)
        source_lines = context.get("source", "").splitlines()
        for finding in model.findings:
            if finding.category in {"robustness", "theory"}:
                continue
            if finding.severity in {"critical", "major"}:
                if not finding.quote.strip() or finding.quote not in corpus:
                    raise ValueError("A serious audit finding needs a literal quote from the supplied code or spec")
                if finding.line is not None and (finding.line > len(source_lines)
                        or finding.quote.splitlines()[0].strip() not in source_lines[finding.line - 1]):
                    raise ValueError("Audit source line does not match the quoted evidence")
    return model


def _record(root: Path, job: Job, action: str, rationale: str, hid: str | None = None) -> None:
    path = paths_for(root).state / "native_decisions.jsonl"
    if any(row.get("task_id") == job.task_id for row in read_jsonl(path)):
        return
    append_jsonl(path, {"task_id": job.task_id, "ts": to_iso(utcnow()), "hypothesis_id": hid,
                        "action": action, "rationale": rationale, "lane": job.lane,
                        "payload_hash": job.payload_hash, "hashes": job.payload["hashes"]})


def _candidate_checks(root: Path, result: AnalysisResult | ReviewResult) -> None:
    spec = result.spec
    config = load_system_config(root)
    policy = load_evaluation_policy(root)
    if spec.evidence_protocol is None:
        raise ValueError("An executable candidate requires a registered evidence protocol")
    if not any(item.startswith("hb_") for item in spec.data_inputs):
        raise ValueError("Every native production strategy must use a Hyblock input")
    if spec.leverage > policy.max_gross_exposure:
        raise ValueError("Spec exceeds the native gross exposure limit")
    if spec.param_combinations() > config.loop.max_param_combos_per_spec:
        raise ValueError("Spec exceeds the registered parameter search budget")
    if spec.timeframe not in config.harness.timeframes:
        raise ValueError("Unsupported timeframe")
    load_gate_profile(root, spec.gate_profile)
    if isinstance(result, AnalysisResult) and set(result.card.data_inputs) != set(spec.data_inputs):
        raise ValueError("Card and executable spec must declare the same inputs")


def _new_candidate(root: Path, queue: NativeQueue, job: Job, result: AnalysisResult) -> str:
    _candidate_checks(root, result)
    journal = queue.get_apply(job.task_id)
    intent = journal.steps.get("candidate_intent")
    expected_fingerprint = fingerprint(result.card)
    if intent is None:
        if any(card.fingerprint == expected_fingerprint for card in load_cards(root)):
            raise ValueError("Exact hypothesis fingerprint already exists; propose a materially different mechanism")
        intent = {"hid": next_hypothesis_id(root), "fingerprint": expected_fingerprint}
        queue.record_apply_step(job.task_id, "candidate_intent", intent)
    hid = intent["hid"]
    target = paths_for(root).card_path(hid)
    if target.is_file():
        if load_card(root, hid).fingerprint != expected_fingerprint:
            raise ValueError("Candidate allocation conflicts with an existing hypothesis")
    else:
        card = register_hypothesis(root, result.card)
        if card.id != hid:
            raise ValueError("Candidate ID allocation changed during application")
    own(root, hid)
    spec = Spec.model_validate(result.spec.model_dump() | {"hypothesis_id": hid, "version": 1,
                                                         "author_model": job.lane})
    add_spec(root, spec)
    queue.record_apply_step(job.task_id, "candidate_registered", {"hid": hid, "version": 1})
    return hid


def blocking_question(root: Path, hid: str, text: str, options: list[str] | None = None,
                      *, task_id: str | None = None) -> None:
    if task_id is not None:
        text = f"{text} [native task {task_id}]"
    card = load_card(root, hid)
    if card.status == "implemented":
        transition(root, hid, "spec_ready", text, "orchestrator")
        card = load_card(root, hid)
    rows = read_jsonl(paths_for(root).questions_path(hid))
    answered = {row["question_id"] for row in rows if row.get("type") == "answer"}
    pending = [row for row in rows if row.get("type") == "question"
               and row.get("spec_version") == card.current_spec_version
               and row["question_id"] not in answered]
    matching = [row for row in pending if row.get("text") == text]
    if matching:
        if card.status == "spec_ready":
            transition(root, hid, "needs_clarification", text, "orchestrator")
        return
    if card.status == "needs_clarification" and not pending:
        transition(root, hid, "spec_ready", "Previous developer questions were already answered", "orchestrator")
        card = load_card(root, hid)
    if card.status == "spec_ready":
        ask(root, hid, text, options)


def _implementation_problem(root: Path, job: Job, hid: str, message: str) -> bool:
    remember(root, f"implementation:{job.task_id}", message, hid=hid, category="engineering")
    repairs = [row for row in read_jsonl(paths_for(root).state / "native_lessons.jsonl")
               if row.get("hypothesis_id") == hid
               and row.get("key", "").startswith(("implementation:", "worker:"))]
    exhausted = len(repairs) >= int(settings(root)["runtime"].get("max_implementation_repairs", 3))
    if exhausted:
        card = load_card(root, hid)
        if card.status in {"spec_ready", "needs_clarification"}:
            transition(root, hid, "killed", "Repeated implementation defects exhausted this candidate's repair budget: " + message,
                       "orchestrator")
    return exhausted


def _developer(root: Path, job: Job, result: DeveloperResult) -> dict:
    hid = job.payload["hid"]
    card = load_card(root, hid)
    expected = job.payload["context"]["card"]["current_spec_version"]
    if card.current_spec_version != expected:
        raise ValueError("Developer result is stale for the current spec version")
    if result.outcome == "clarification_required":
        exhausted = _implementation_problem(root, job, hid, "Developer clarification required: " + result.question)
        if not exhausted:
            blocking_question(root, hid, result.question, result.options, task_id=job.task_id)
        return {"outcome": result.outcome, "hid": hid, "repair_exhausted": exhausted}
    if card.status not in {"spec_ready", "needs_clarification"}:
        raise ValueError("Implementation can only be applied before measurement")
    paths = paths_for(root)
    spec_file = paths.spec_path(hid, expected)
    spec = Spec.model_validate(read_json(spec_file))
    errors = preflight_source(root, spec, result.source, require_hyblock=True)
    if errors:
        text = "Implementation needs correction: " + "; ".join(errors)
        exhausted = _implementation_problem(root, job, hid, text)
        retry_mode = developer_static_retry_enabled(root)
        if not exhausted and not retry_mode:
            blocking_question(root, hid, text, ["Correct implementation against the current spec", "Revise ambiguous spec"],
                              task_id=job.task_id)
        return {
            "outcome": "implementation_rejected",
            "hid": hid,
            "version": expected,
            "errors": errors,
            "source_sha256": hashlib.sha256((result.source.rstrip() + "\n").encode("utf-8")).hexdigest(),
            "spec_sha256": file_hash(spec_file),
            "parent_task_id": job.task_id,
            "mechanical_retry": bool(retry_mode and not exhausted),
            "repair_exhausted": exhausted,
        }
    source_path = paths.hypothesis_dir(hid) / f"strategy_v{expected}.py"
    atomic_write_text(source_path, result.source.rstrip() + "\n")
    note = ImplementationNote(hypothesis_id=hid, spec_version=expected, created=utcnow(),
                              files=[source_path.relative_to(root).as_posix()], assumptions=result.assumptions,
                              deviations=result.deviations, data_anomalies=result.data_anomalies,
                              tests=["Pending trusted native leakcheck and historical harness"])
    atomic_write_json(paths.impl_note_path(hid, expected), note)
    return {"outcome": "implemented_source", "hid": hid, "version": expected,
            "source_sha256": file_hash(source_path)}


def _review(root: Path, job: Job, result: ReviewResult) -> dict:
    hid = job.payload["hid"]
    card = load_card(root, hid)
    old = job.payload["context"]["card"]
    if card.current_spec_version != old["current_spec_version"] and result.action != "revise":
        raise ValueError("Review is stale for the current spec")
    if result.action == "revise":
        _candidate_checks(root, result)
        version = (old["current_spec_version"] or 0) + 1
        spec = Spec.model_validate(result.spec.model_dump() | {"hypothesis_id": hid, "version": version,
                                                             "author_model": job.lane})
        add_spec(root, spec)
    elif result.action == "clarify":
        rows = read_jsonl(paths_for(root).questions_path(hid))
        frozen_rows = job.payload["context"].get("questions", [])
        frozen_answers = {row["question_id"] for row in frozen_rows if row.get("type") == "answer"}
        questions = [row for row in frozen_rows if row.get("type") == "question"
                     and row["spec_version"] == card.current_spec_version and row["question_id"] not in frozen_answers]
        if not questions:
            raise ValueError("There is no unanswered developer question in the frozen review context")
        for question in questions:
            previous = [row for row in rows if row.get("type") == "answer" and row["question_id"] == question["question_id"]]
            if previous and any(row.get("text") != result.answer for row in previous):
                raise ValueError("The developer question already has a different answer")
            if not previous:
                answer(root, question["question_id"], result.answer)
        current_rows = read_jsonl(paths_for(root).questions_path(hid))
        current_answers = {row["question_id"] for row in current_rows if row.get("type") == "answer"}
        pending = [row for row in current_rows if row.get("type") == "question"
                   and row["spec_version"] == card.current_spec_version and row["question_id"] not in current_answers]
        if card.status == "needs_clarification" and not pending:
            transition(root, hid, "spec_ready", result.rationale, "analyst")
    elif result.action == "promote":
        if card.status == "audit_passed":
            transition(root, hid, "holdout_test", result.rationale, "analyst")
        elif card.status != "holdout_test":
            raise ValueError("Only a candidate approved by both audits can enter its historical test")
    else:
        target = "killed" if result.action == "kill" else "parked"
        if card.status != target:
            transition(root, hid, target, result.rationale, "analyst")
    return {"outcome": result.action, "hid": hid, "status": load_card(root, hid).status}


def apply_result(root: Path, queue: NativeQueue, job: Job) -> dict:
    journal = queue.begin_apply(job.task_id)
    if journal.state == "DONE":
        return journal.receipt
    model = validate_result(root, job, queue.get_result(job.task_id)["output"])
    target = artifact(root, job)
    if not target.is_file():
        atomic_write_json(target, {"task_id": job.task_id, "kind": job.kind, "lane": job.lane,
                                  "payload_hash": job.payload_hash, "hashes": job.payload["hashes"],
                                  "output": model.model_dump(mode="json")})
    outcome = {"outcome": "recorded", "task_id": job.task_id}
    if job.kind == "synthesis":
        if model.outcome == "candidate":
            outcome = {"outcome": "candidate", "hid": _new_candidate(root, queue, job, model)}
        else:
            outcome = {"outcome": model.outcome, "rationale": model.rationale}
        schedule_data(root, queue, model.data_requests, job.task_id)
    elif job.kind == "developer":
        outcome = _developer(root, job, model)
    elif job.kind == "review":
        outcome = _review(root, job, model)
        schedule_data(root, queue, model.data_requests, job.task_id)
    elif job.kind == "data":
        if model.outcome == "source":
            from lab.native.free_data import import_free_source
            release = import_free_source(root, model.source)
            outcome = {"outcome": "imported", "dataset": release.dataset,
                       "data_release_id": release.data_release_id}
        else:
            outcome = {"outcome": "unavailable", "rationale": model.rationale}
        remember(root, job.task_id, json.dumps(outcome, ensure_ascii=False), category="free_data",
                 evidence=[str(target.relative_to(root))])
    for index, text in enumerate(getattr(model, "lessons", [])):
        remember(root, f"{job.task_id}:{index}", text, hid=job.payload.get("hid"),
                 evidence=[str(target.relative_to(root))])
    _record(root, job, outcome["outcome"], getattr(model, "rationale", getattr(model, "summary", "Structured native task completed")),
            outcome.get("hid", job.payload.get("hid")))
    queue.mark_applied(job.task_id, outcome)
    return outcome


def aggregate_audits(root: Path, hid: str, jobs: list[Job], queue: NativeQueue) -> dict:
    card = load_card(root, hid)
    if card.status in {"audit_passed", "audit_failed"}:
        return {"status": card.status}
    reports = [AuditResult.model_validate(queue.get_result(job.task_id)["output"]) for job in jobs]
    from lab.harness.holdout import candidate_for_audit
    candidate = candidate_for_audit(root, hid, card.current_spec_version)["candidate_id"]
    if len(reports) != 2 or any(report.candidate_id != candidate for report in reports):
        raise ValueError("Both independent audits must bind the same current candidate")
    findings = []
    warnings = []
    for job, report in zip(jobs, reports, strict=True):
        warnings.extend(report.warnings)
        for finding in report.findings:
            severity = "minor" if finding.category in {"robustness", "theory"} else finding.severity
            findings.append({"severity": severity, "line": finding.line, "quote": finding.quote,
                             "issue": f"[{job.lane}/{finding.category}] {finding.issue}"})
    fail = any(item["severity"] in {"critical", "major"} for item in findings)
    summary = "Independent native audits: " + " | ".join(report.summary for report in reports)
    if warnings:
        summary += " Diagnostics: " + "; ".join(warnings)
    audit(root, hid, "fail" if fail else "pass", {"summary": summary, "findings": findings})
    return {"status": load_card(root, hid).status, "candidate_id": candidate}
