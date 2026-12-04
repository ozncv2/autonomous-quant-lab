from pathlib import Path

from lab.native.apply import aggregate_audits, blocking_question
from lab.native.context import related_evidence
from lab.harness.source_contract import P4A_CONTRACT_VERSION, p4a_eligibility
from lab.native.settings import developer_static_retry_enabled, digest, file_hash, runtime_dir, settings, verify_backtest_enabled
from lab.schemas import Spec
from lab.native.tasks import hypothesis_context, lookup, node, owned, remember, round_context
from lab.paths import paths_for
from lab.registry import load_card, transition
from lab.store import append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


TERMINAL = {"accepted", "qualified_historical", "rejected", "killed", "parked"}


def _retire(root: Path, hid: str, reason: str) -> None:
    card = load_card(root, hid)
    if card.status in TERMINAL:
        return
    if card.status == "holdout_test":
        transition(root, hid, "rejected", reason, "orchestrator")
    elif card.status == "implemented":
        transition(root, hid, "gate_failed", reason, "orchestrator")
        transition(root, hid, "killed", reason, "orchestrator")
    else:
        transition(root, hid, "parked" if card.status == "gate_passed" else "killed", reason, "orchestrator")
    remember(root, f"retire:{hid}:{card.current_spec_version}:{digest(reason)}", reason, hid=hid,
             category="engineering")


def _failure(root: Path, hid: str, result: dict) -> None:
    key = result["operation_id"]
    remember(root, f"worker:{key}", str(result.get("error") or result.get("violations") or result),
             hid=hid, category="engineering")
    rows = [row for row in read_jsonl(paths_for(root).state / "native_lessons.jsonl")
            if row.get("hypothesis_id") == hid and row.get("key", "").startswith(("worker:", "implementation:"))]
    reason = f"Trusted worker {key[:12]} needs correction: " + str(
        result.get("error") or result.get("violations") or "Measurement failed")
    if len(rows) >= int(settings(root)["runtime"].get("max_implementation_repairs", 3)):
        _retire(root, hid, "Repeated implementation or measurement defects: " + reason)
        return
    card = load_card(root, hid)
    if card.status in {"spec_ready", "implemented"}:
        blocking_question(root, hid, reason, ["Fix implementation", "Revise spec", "Retire this candidate"])
    elif card.status == "holdout_test":
        _retire(root, hid, reason)


def _repair_count(root: Path, hid: str) -> int:
    return sum(
        1 for row in read_jsonl(paths_for(root).state / "native_lessons.jsonl")
        if row.get("hypothesis_id") == hid and row.get("key", "").startswith(("worker:", "implementation:"))
    )


def _resolve_developer_tip(root: Path, queue, hid: str, version: int, root_key: str):
    job = node(root, queue, key=root_key, kind="developer", lane="developer-neon", hid=hid,
               context=hypothesis_context(root, hid, "developer"))
    max_repairs = int(settings(root)["runtime"].get("max_implementation_repairs", 3))
    max_steps = max_repairs + 2
    visited = set()
    for _ in range(max_steps):
        if job.task_id in visited:
            raise ValueError("Developer mechanical repair chain cycle detected")
        visited.add(job.task_id)
        if job.state != "DONE":
            return job, None
        applied = queue.get_apply(job.task_id).receipt
        if (applied.get("outcome") == "implementation_rejected"
                and applied.get("mechanical_retry")
                and not applied.get("repair_exhausted")):
            parent_id = applied.get("parent_task_id")
            if parent_id is not None and parent_id != job.task_id:
                raise ValueError("Developer mechanical repair receipt parent mismatch")
            next_key = f"developer:{hid}:{version}:repair:{job.task_id}:{digest(applied)[:16]}"
            existing = lookup(queue, next_key)
            if existing is None:
                if _repair_count(root, hid) >= max_repairs:
                    return job, applied | {"repair_exhausted": True}
                if not developer_static_retry_enabled(root):
                    return job, applied
            previous_output = queue.get_result(job.task_id)["output"]
            repair_context = hypothesis_context(root, hid, "developer")
            repair_context["previous_implementation_failure"] = {
                "parent_task_id": job.task_id,
                "spec_version": version,
                "source_sha256": applied.get("source_sha256"),
                "spec_sha256": applied.get("spec_sha256"),
                "errors": list(applied.get("errors", [])),
                "previous_source": (previous_output.get("source", "").rstrip() + "\n") if previous_output.get("source") else "",
            }
            job = node(root, queue, key=next_key, kind="developer", lane="developer-neon", hid=hid,
                       context=repair_context)
            continue
        return job, applied
    raise ValueError("Developer mechanical repair chain exceeded bounded depth")


def plan_candidate(root: Path, queue, workers, hid: str) -> None:
    card = load_card(root, hid)
    version = card.current_spec_version
    status = card.status
    if status in TERMINAL:
        if status == "qualified_historical":
            from lab.native.publish import package_candidate
            package_candidate(root, hid)
        remember(root, f"terminal:{hid}:{version}", f"Candidate finished with status {status}; research continues.",
                 hid=hid, category="outcome")
        return
    if status == "spec_ready":
        questions = read_jsonl(paths_for(root).questions_path(hid))
        key = f"developer:{hid}:{version}:{digest(questions)}"
        job, applied = _resolve_developer_tip(root, queue, hid, version, key)
        if job.state == "FAILED":
            _retire(root, hid, "Developer could not deliver a valid implementation after bounded retries")
        elif job.state == "DONE":
            if applied.get("repair_exhausted"):
                _retire(root, hid, "Repeated native implementation defects exhausted the repair budget")
            elif applied.get("outcome") == "implemented_source":
                use_verify = False
                spec_path = paths_for(root).spec_path(hid, version)
                strategy_path = paths_for(root).hypothesis_dir(hid) / f"strategy_v{version}.py"
                if verify_backtest_enabled(root) and spec_path.is_file() and strategy_path.is_file():
                    spec_obj = Spec.model_validate(read_json(spec_path))
                    use_verify, _ = p4a_eligibility(root, spec_obj, strategy_path.read_text(encoding="utf-8"))
                if use_verify:
                    identity = {
                        "version": version,
                        "developer_task": job.task_id,
                        "source_sha256": applied["source_sha256"],
                        "spec_sha256": file_hash(spec_path),
                        "p4a_contract": P4A_CONTRACT_VERSION,
                    }
                    result = workers.request("verify_backtest", hid, identity)
                    if result and not result["handled"]:
                        if not result.get("ok"):
                            _failure(root, hid, result)
                        elif load_card(root, hid).status == "spec_ready":
                            _failure(root, hid, result | {"error": "Worker returned without the required lifecycle transition"})
                        workers.handled(result["operation_id"])
                else:
                    identity = {"version": version, "developer_task": job.task_id,
                                "source_sha256": applied["source_sha256"]}
                    result = workers.request("leakcheck", hid, identity)
                    if result and not result["handled"]:
                        if result.get("ok"):
                            if load_card(root, hid).status == "spec_ready":
                                transition(root, hid, "implemented", "Trusted native leakcheck passed", "developer")
                        else:
                            _failure(root, hid, result)
                        workers.handled(result["operation_id"])
            elif load_card(root, hid).status == "spec_ready":
                blocking_question(root, hid, "Native developer application needs correction: " + str(applied), task_id=job.task_id)
        return
    if status in {"implemented", "holdout_test"}:
        path = paths_for(root).hypothesis_dir(hid) / f"strategy_v{version}.py"
        identity = {"version": version, "source_sha256": file_hash(path),
                    "spec_sha256": file_hash(paths_for(root).spec_path(hid, version))}
        action = "backtest" if status == "implemented" else "holdout"
        result = workers.request(action, hid, identity)
        if result and not result["handled"]:
            if not result.get("ok"):
                _failure(root, hid, result)
            elif load_card(root, hid).status == status:
                _failure(root, hid, result | {"error": "Worker returned without the required lifecycle transition"})
            workers.handled(result["operation_id"])
        return
    if status == "gate_passed":
        context = hypothesis_context(root, hid, "audit")
        jobs = [node(root, queue, key=f"audit:{hid}:{version}:{context['candidate_id']}:{lane}",
                     kind="audit", lane=lane, hid=hid, context=context)
                for lane in ("audit-carbon", "audit-neon")]
        infra_markers = ("quota", "cli execution failed", "cli launch error", "oom", "timeout")
        real_failures = [
            job for job in jobs
            if job.state == "FAILED"
            and not any(marker in (job.reason or "").casefold() for marker in infra_markers)
        ]
        if real_failures:
            _retire(root, hid, "Independent audit delivery failed after bounded retries")
        elif all(job.state == "DONE" for job in jobs):
            aggregate_audits(root, hid, jobs, queue)
        return
    if status in {"draft", "gate_failed", "audit_failed", "needs_clarification", "audit_passed"}:
        context = hypothesis_context(root, hid, "review")
        evidence = {key: context.get(key) for key in ("questions", "results", "audit", "native_lessons")}
        job = node(root, queue, key=f"review:{hid}:{version}:{status}:{digest(evidence)}",
                   kind="review", lane="analysis-carbon", hid=hid, context=context)
        if job.state == "FAILED" or job.state == "DONE" and queue.get_apply(job.task_id).receipt.get("outcome") == "application_failed":
            _retire(root, hid, "Candidate review could not resolve its concrete execution defects")
        elif job.state == "DONE":
            current = load_card(root, hid)
            if current.status == status and current.current_spec_version == version:
                _retire(root, hid, "An already applied review cannot advance this unchanged evidence; choose a new candidate")


def _close_round(root: Path, campaign: dict, outcome: dict) -> None:
    path = paths_for(root).state / "native_rounds.jsonl"
    if not any(row.get("round_id") == campaign["round_id"] for row in read_jsonl(path)):
        append_jsonl(path, {"round_id": campaign["round_id"], "ts": to_iso(utcnow()), **outcome})
    remember(root, campaign["round_id"], f"Research round outcome: {outcome}", category="research_round")
    campaign["closed"] = True
    campaign["outcome"] = outcome
    atomic_write_json(runtime_dir(root) / "campaign.json", campaign)


def plan_round(root: Path, queue) -> None:
    active = [hid for hid in owned(root)["hypotheses"] if load_card(root, hid).status not in TERMINAL]
    path = runtime_dir(root) / "campaign.json"
    campaign = read_json(path) if path.is_file() else None
    if campaign is None or campaign.get("closed"):
        if len(active) >= int(settings(root)["runtime"].get("max_pending_hypotheses", 2)):
            return
        rows = read_jsonl(paths_for(root).state / "native_rounds.jsonl")
        number = len(rows) + 1
        round_id = f"round-{number:06d}"
        campaign = {"round_id": round_id, "closed": False, "context": round_context(root, round_id)}
        atomic_write_json(path, campaign)
    round_id = campaign["round_id"]
    kwargs = {"round_id": round_id}
    drafts = [node(root, queue, key=f"{round_id}:idea:{lane}", kind="idea", lane=lane,
                   context=campaign["context"], **kwargs) for lane in ("analysis-carbon", "analysis-neon")]
    if any(job.state == "FAILED" for job in drafts):
        _close_round(root, campaign, {"outcome": "proposal_delivery_failed"})
        return
    if not all(job.state == "DONE" for job in drafts):
        return
    proposals = [queue.get_result(job.task_id)["output"] for job in drafts]
    review_context = {"evidence": campaign["context"], "proposals": proposals,
                      "related_history": related_evidence(root, proposals)}
    critics = [node(root, queue, key=f"{round_id}:critique:{lane}", kind="critique", lane=lane,
                    context=review_context, **kwargs) for lane in ("analysis-carbon", "analysis-neon")]
    if any(job.state == "FAILED" for job in critics):
        _close_round(root, campaign, {"outcome": "critique_delivery_failed"})
        return
    if not all(job.state == "DONE" for job in critics):
        return
    context = review_context | {"independent_critiques": [queue.get_result(job.task_id)["output"] for job in critics]}
    synthesis = node(root, queue, key=f"{round_id}:synthesis", kind="synthesis", lane="analysis-carbon",
                     context=context, **kwargs)
    if synthesis.state == "FAILED":
        _close_round(root, campaign, {"outcome": "synthesis_delivery_failed"})
    elif synthesis.state == "DONE":
        _close_round(root, campaign, queue.get_apply(synthesis.task_id).receipt)


def plan(root: Path, queue, workers) -> list[dict]:
    errors = []
    for hid in owned(root)["hypotheses"]:
        try:
            plan_candidate(root, queue, workers, hid)
        except (ValueError, OSError, KeyError) as error:
            reason = f"{type(error).__name__}: {error}"
            errors.append({"hid": hid, "error": reason})
            remember(root, f"planner:{hid}:{digest(reason)}", reason, hid=hid, category="engineering")
            _retire(root, hid, "Candidate could not continue safely: " + reason)
    plan_round(root, queue)
    return errors
