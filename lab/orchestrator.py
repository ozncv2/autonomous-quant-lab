"""Execute one deterministic research step with replaceable external calls."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
import re
import threading

from lab import codex_draft
from lab.agents import AgentCall, run_claude
from lab.briefing_parts import load_results
from lab.config import load_data_config, load_system_config
from lab.context import build_context, build_curation_briefing
from lab.gate import best_result, eligible_result
from lab.gitops import git_commit_push
from lab.harness.holdout import run_holdout
from lab.harness.runner import run_backtest
from lab.memory import MemorySnapshot, load_curation, record_curation, tours_until_curation
from lab.paths import paths_for
from lab.registry import _transition_locked, load_card, load_cards, recover_spec_writes
from lab.schemas import Decision, Event, Outcome, Spec
from lab.state import TRANSITIONS, pick_next, resting_count
from lab.status import INTERRUPTED, open_cycle, write_status
from lab.store import FileLock, append_jsonl, atomic_write_json, read_json, read_jsonl, repair_jsonl_tail
from lab.timeutil import as_utc, to_iso, utcnow


LOCK_REFRESH_SECONDS = 60

SITUATIONS = {
    "draft": "analyst_spec", "needs_clarification": "analyst_answer",
    "gate_failed": "analyst_review", "audit_failed": "analyst_audit_failed",
    "audit_passed": "analyst_promote", "spec_ready": "developer_implement",
    "gate_passed": "auditor_review", "implemented": "harness", "holdout_test": "holdout",
}


@dataclass(frozen=True)
class CycleResult:
    action: str
    hid: str | None = None
    ok: bool = True
    message: str = ""


def _event(root: Path, kind: str, message: str, hid: str | None = None, **extra) -> None:
    config = load_system_config(root)
    paths = paths_for(root)
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        append_jsonl(paths.events, Event(
            ts=extra.pop("ts", utcnow()), type=kind, actor=extra.pop("actor", "orchestrator"),
            hypothesis_id=hid, message=message, **extra,
        ))


def _question(root: Path, hid: str) -> str:
    rows = read_jsonl(paths_for(root).questions_path(hid))
    answered = {row["question_id"] for row in rows if row.get("type") == "answer"}
    questions = [row for row in rows if row.get("type") == "question"
                 and row["question_id"] not in answered]
    if not questions:
        return ""
    row = min(questions, key=lambda item: (as_utc(datetime.fromisoformat(item["ts"])),
                                           item["question_id"]))
    return f"{row['question_id']}: {row['text']}" + "".join(
        f"\n- {option}" for option in row.get("options", [])
    )


# A new-hypothesis draft written by another model; the analyst reviews and submits it.
CODEX_DRAFTS = ("codex_draft_card.json", "codex_spec.json", "codex_decision.json", "codex_notes.md")


def _all_variants_screened(root: Path, hid: str, version: int) -> bool:
    paths = paths_for(root)
    results = load_results(paths, hid, version)
    if not results or any(result.validation is not None for result in results):
        return False
    spec = Spec.model_validate(read_json(paths.spec_path(hid, version)))
    return len({result.variant_id for result in results}) == spec.param_combinations()


def _prompt(root: Path, actor: str, hid: str | None, version: int | None, situation: str) -> str:
    name = situation
    if situation == "analyst_new" and (root / "scratch" / CODEX_DRAFTS[0]).is_file():
        name = "analyst_new_from_draft"
    elif (situation == "analyst_review" and hid is not None and version is not None
          and _all_variants_screened(root, hid, version)):
        name = "analyst_review_screened"
    source = (root / "prompts" / f"{name}.md").read_text(encoding="utf-8")
    values = {
        "hid": hid or "", "version": str(version) if version is not None else "",
        "question": _question(root, hid) if situation == "analyst_answer" else "",
        "context": build_curation_briefing(root) if situation == "analyst_curate" else build_context(root, actor, hid),
    }
    return re.sub(r"\{\{(hid|version|question|context)\}\}", lambda match: values[match[1]], source)


def _postcondition(root: Path, situation: str, hid: str | None, before) -> bool:
    cards = {card.id: card for card in load_cards(root)}
    if situation == "analyst_new":
        return bool(cards.keys() - {card.id for card in before})
    card = cards.get(hid)
    if card is None:
        return False
    if situation == "developer_implement":
        return card.status in {"implemented", "needs_clarification"}
    if situation == "auditor_review":
        return card.status in {"audit_passed", "audit_failed"}
    old = next(item for item in before if item.id == hid)
    return card.status != old.status


def _failure(root: Path, situation: str, hid: str | None, failed: bool, at: datetime) -> None:
    paths = paths_for(root)
    config = load_system_config(root)
    key = f"{situation}|{hid or 'new'}"
    target = paths.state / "failures.json"
    with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
        counts = read_json(target) if target.is_file() else {}
        counts[key] = counts.get(key, 0) + 1 if failed else 0
        count = counts[key]
        if failed and count >= config.agents.max_consecutive_failures:
            reason = f"orchestrator: {count} consecutive failures in {situation}"
            if hid is None:
                atomic_write_json(paths.state / "pause.json", {
                    "until": to_iso(at + timedelta(minutes=config.agents.failure_pause_minutes)),
                    "reason": reason,
                })
            else:
                card = next((card for card in load_cards(root) if card.id == hid), None)
                if card is not None:
                    allowed = TRANSITIONS[card.status]
                    status = "parked" if "parked" in allowed else "spec_ready" if "spec_ready" in allowed else None
                    if status is not None:
                        _transition_locked(root, hid, status, reason, "orchestrator")
            counts[key] = 0
        atomic_write_json(target, counts)


def _recover_interrupted(root: Path, at: datetime) -> None:
    """Close the record of a cycle whose process died (a crash, a kill, a power loss).

    Runs under the orchestrator lock, so an open cycle here cannot belong to a live process.
    It counts as a failed step: a job that keeps killing its process (for example by running out
    of memory) is stopped by the usual consecutive-failure limit instead of repeating forever.
    """
    start = open_cycle(read_jsonl(paths_for(root).events))
    if start is None:
        return
    situation, hid = start.get("message") or "unknown", start.get("hypothesis_id")
    message = (f"{INTERRUPTED}: {situation} started at {start.get('ts')} ended without a result "
               "(the process died or the machine stopped)")
    _event(root, "error", message, hid)
    _failure(root, situation, hid, True, at)
    _event(root, "cycle_end", f"{situation}: interrupted", hid)


def _outcomes(root: Path, hid: str, version: int, started: datetime, previous_ids: set[str]) -> None:
    paths = paths_for(root)
    results = [result for result in load_results(paths, hid, version) if result.result_id not in previous_ids]
    for result in results:
        _event(root, "gate_run", f"{result.result_id}: passed={result.gate.passed}; "
               f"failed checks={', '.join(result.gate.failed) or 'none'}", hid, ref=result.result_id)
    if not results:
        return
    decisions = [item for row in read_jsonl(paths.decisions)
                 if (item := Decision.model_validate(row)).hypothesis_id == hid
                 and item.kind in {"new_hypothesis", "write_spec", "revise", "answer_question"}
                 and item.ts < started]
    if not decisions:
        return
    decision = max(enumerate(decisions), key=lambda pair: (pair[1].ts, pair[0]))[1]
    spec = Spec.model_validate(read_json(paths.spec_path(hid, version)))
    protocol = spec.evidence_protocol
    if protocol is not None:
        eligible = {item.variant_id: item for item in results}
        best = eligible_result(results, protocol) or next(
            (eligible[key] for key in protocol.eligible_variants if key in eligible), None,
        )
        if best is None:
            return
    else:
        best = best_result(results)
    validation = best.validation
    metrics = {
        "validation_sharpe": validation.sharpe if validation is not None else None,
        "validation_net_return": validation.net_return if validation is not None else None,
        "validation_max_drawdown": validation.max_drawdown if validation is not None else None,
        "validation_trades": validation.trades if validation is not None else None,
        "research_sharpe": best.research.sharpe,
        "research_net_return": best.research.net_return,
    }
    actual, hits, unknown, unevaluated = {}, [], [], []
    for prediction in spec.prediction:
        metric = prediction.metric
        if metric not in metrics:
            unknown.append(metric)
            continue
        value = metrics[metric]
        if value is None:
            unevaluated.append(metric)
            continue
        actual[metric] = value
        hits.append(prediction.low <= value <= prediction.high)
    notes = []
    if unevaluated:
        notes.append("Not evaluated: " + ", ".join(unevaluated))
    if unknown:
        notes.append("Unknown metrics: " + ", ".join(unknown))
    outcome = Outcome(
        decision_id=decision.decision_id, ts=utcnow(), result_id=best.result_id, actual=actual,
        prediction_hit=all(hits) if hits and not unevaluated else None,
        note=". ".join(notes),
    )
    with FileLock(paths.lock, stale_seconds=load_system_config(root).loop.lock_stale_seconds):
        append_jsonl(paths.outcomes, outcome)


def _existing_ids(root: Path) -> set[str]:
    paths = paths_for(root)
    ids = {card.id for card in load_cards(root)}
    for path, key in ((paths.decisions, "decision_id"), (paths.lessons, "lesson_id")):
        ids.update(row[key] for row in read_jsonl(path))
    for path in paths.research.glob("H-*/questions.jsonl"):
        ids.update(row["question_id"] for row in read_jsonl(path))
    ids.update(path.stem for path in paths.research.glob("H-*/results/RC-*.json"))
    return ids


def _commit_message(root: Path, situation: str, hid: str | None, ok: bool, message: str,
                    start: datetime, offset: int, previous_ids: set[str], before) -> str:
    events = [event for row in read_jsonl(paths_for(root).events)[offset:]
              if (event := Event.model_validate(row)).ts >= start]
    old = {card.id: card.status for card in before}
    changes = [f"{card.id} {old.get(card.id, 'new')} -> {card.status}" for card in load_cards(root)
               if old.get(card.id) != card.status]
    changes.extend(f"{event.hypothesis_id} {event.message.split(':', 1)[0]}" for event in events
                   if event.type == "status_change")
    changes = list(dict.fromkeys(changes))
    ids = set()
    for event in events:
        ids.update(re.findall(r"\b(?:H-\d{4,}|D-\d{6,}|Q-\d{4,}|L-\d{4,}|RC-\d{4,})\b",
                              f"{event.ref or ''} {event.hypothesis_id or ''} {event.message}"))
    lines = ["Status changes: " + ("; ".join(changes) or "none"),
             "New ids: " + (", ".join(sorted(ids & (_existing_ids(root) - previous_ids))) or "none")]
    gates = [event.message for event in events if event.type == "gate_run"]
    if gates:
        lines.append("Gate: " + "; ".join(gates))
    for event in events:
        if event.type == "agent_end":
            lines.append(f"Agent {event.actor}: cost_usd={event.cost_usd}, duration_s={event.duration_s}")
    if not ok:
        lines.append("Error: " + message)
    title = f"cycle {situation} {hid or 'new'}: {'ok' if ok else 'failed'}"[:72]
    return title + "\n\n" + "\n".join(line.replace("\n", " ")[:1_000] for line in lines[:8]) + "\n"


def _run_locked(root: Path, *, runner: Callable, git: Callable, now: Callable,
                dry_run: bool, drafter: Callable | None = None) -> CycleResult:
    paths = paths_for(root)
    config = load_system_config(root)
    start = as_utc(now())
    if not dry_run:
        with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
            for log in (*paths.state.glob("*.jsonl"), *paths.research.glob("H-*/questions.jsonl")):
                repair_jsonl_tail(log)
            recover_spec_writes(root)
        _recover_interrupted(root, start)
    pause = paths.state / "pause.json"
    if pause.is_file():
        data = read_json(pause)
        until = as_utc(datetime.fromisoformat(data["until"]))
        if start < until:
            return CycleResult("paused", message=f"Until {to_iso(until)}: {data['reason']}")
        if not dry_run:
            pause.unlink()
    before = load_cards(root)
    actor, hid = pick_next(before)
    card = next((card for card in before if card.id == hid), None)
    version = card.current_spec_version if card is not None else None
    situation = SITUATIONS[card.status] if card is not None else "analyst_new"
    if (actor, hid) == ("analyst", None):
        resting = resting_count(before)
        if tours_until_curation(load_curation(paths), resting, config.memory.curate_every_tours) == 0:
            situation = "analyst_curate"
    if actor == "holdout":
        last_day = load_data_config(root).window_end
        if start.date() <= last_day:
            until = datetime.combine(last_day + timedelta(days=1), time.min, tzinfo=UTC)
            reason = f"{hid} ileri sınav döneminin kapanması bekleniyor."
            if not dry_run:
                with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
                    atomic_write_json(pause, {"until": to_iso(until), "reason": reason})
            return CycleResult("paused", hid, message=f"{reason} {to_iso(until)}")
    if dry_run:
        try:
            if actor == "harness":
                prompt = "run_backtest(root, hid)"
            elif actor == "holdout":
                prompt = "run_holdout(root, hid)"
            else:
                prompt = _prompt(root, actor, hid, version, situation)
        except (OSError, ValueError, KeyError) as error:
            return CycleResult("error", hid, False, f"{situation}: {error}")
        return CycleResult(situation, hid, message=prompt)
    offset = len(read_jsonl(paths.events))
    previous_ids = _existing_ids(root)
    memory_before = MemorySnapshot.read(paths) if situation == "analyst_curate" else None
    _event(root, "cycle_start", situation, hid, ts=start)
    ok, message, rate_limited = False, "", False
    action = situation
    preparing = True
    try:
        if actor == "harness":
            preparing = False
            started = as_utc(now())
            _event(root, "harness_run", "Starting backtest", hid, actor="harness")
            outcome = run_backtest(root, hid)
            _outcomes(root, hid, version, started, previous_ids)
            if outcome.exit_code == 0:
                ok, message = True, "Harness completed"
            else:
                # A leak rejection sends the card back to the developer. Counting it as a failed
                # step parks a version that keeps bouncing between developer and harness.
                message = "Leak check rejected the implementation: " + "; ".join(
                    text for texts in outcome.violations.values() for text in texts)[:300]
        elif actor == "holdout":
            preparing = False
            status = run_holdout(root, hid)
            ok, message = True, f"İkinci sınav tamamlandı ({status})"
        else:
            if situation == "analyst_new":
                note = (drafter or codex_draft.make_draft)(root)
                if note:
                    _event(root, "info", note)
            prompt = _prompt(root, actor, hid, version, situation)
            preparing = False
            _event(root, "agent_start", situation, hid, actor=actor)
            result = runner(AgentCall(
                agent=actor, prompt=prompt, model=getattr(config.models, actor),
                effort=getattr(config.models, f"{actor}_effort"),
                allowed_tools=tuple(getattr(config.agents, f"{actor}_tools")),
                # A tool an agent is explicitly allowed is not denied to it by the shared list.
                disallowed_tools=tuple(tool for tool in config.agents.disallowed_tools
                                       if tool not in getattr(config.agents, f"{actor}_tools")),
                # 0 minutes in the configuration means no time limit.
                timeout_s=getattr(config.agents, f"timeout_minutes_{actor}") * 60 or None, cwd=root,
            ))
            _event(root, "agent_end", result.text[:300], hid, actor=actor,
                   cost_usd=result.cost_usd, duration_s=result.duration_s)
            rate_limited = result.rate_limited
            if rate_limited:
                until = result.resume_at or as_utc(now()) + timedelta(minutes=config.agents.rate_limit_pause_minutes)
                message = f"Agent rate/usage limit; resume at {to_iso(until)}"
                with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
                    atomic_write_json(pause, {"until": to_iso(until), "reason": message})
                _event(root, "brake", message, hid)
            elif result.timed_out:
                message = "Agent timed out"
            elif not result.ok or result.exit_code != 0:
                message = f"Agent failed (exit {result.exit_code}): {result.text}"
            elif situation != "analyst_curate" and not _postcondition(root, situation, hid, before):
                message = f"Post-condition failed for {situation}"
            else:
                ok, message = True, result.text
                if situation == "analyst_new":
                    # A used draft must not be offered again to the next new-hypothesis task.
                    for name in CODEX_DRAFTS:
                        draft = root / "scratch" / name
                        if draft.is_file():
                            draft.replace(draft.with_name(f"used_{start:%Y%m%d-%H%M%S}_{name}"))
    except Exception as error:
        message = f"{type(error).__name__}: {error}"
        if preparing:
            action = "error"
    if not rate_limited:
        finished_at = as_utc(now())
        if memory_before is not None:
            with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
                after = MemorySnapshot.read(paths)
                if ok and (error := after.curation_error(memory_before)):
                    ok, message = False, f"Post-condition failed for {situation}: {error}"
                record_curation(paths, memory_before, after, resting, ok, finished_at)
        if not ok:
            _event(root, "error", message, hid)
        _failure(root, situation, hid, not ok, finished_at)
    _event(root, "cycle_end", f"{situation}: {'ok' if ok else 'failed'}; {message[:300]}", hid)
    write_status(root)
    if config.loop.git_commit_each_cycle:
        commit_message = _commit_message(root, situation, hid, ok, message, start, offset, previous_ids, before)
        try:
            git_result = git(root, commit_message)
            if getattr(git_result, "error", ""):
                message += f"; git push: {git_result.error}"
                write_status(root)
        except Exception as error:
            ok = False
            message += f"; git failed: {error}"
            _event(root, "error", f"Git step failed: {error}", hid)
            write_status(root)
    return CycleResult(action, hid, ok, message)


def run_cycle(root: Path, *, runner: Callable = run_claude, git: Callable = git_commit_push,
              now: Callable = utcnow, dry_run: bool = False,
              drafter: Callable | None = None) -> CycleResult:
    from lab.native.settings import refuse_external_provider
    refuse_external_provider(root)
    paths = paths_for(root)
    if paths.stop.exists():
        if not dry_run:
            write_status(root)
        return CycleResult("stopped")
    lock = FileLock(paths.state / "orchestrator.lock", stale_seconds=3 * 3600, timeout=0)
    if dry_run:
        if lock.path.exists() and not lock._is_stale():
            return CycleResult("busy")
        return _run_locked(root, runner=runner, git=git, now=now, dry_run=True)
    try:
        lock.acquire()
    except TimeoutError:
        return CycleResult("busy")
    # A step may run for hours (an agent without a time limit, a slow backtest). Renewing the
    # lock while this process is alive keeps a later tick from starting a second cycle; if the
    # process dies, renewal stops and the lock goes stale as before.
    finished = threading.Event()

    def keep_lock_fresh() -> None:
        while not finished.wait(LOCK_REFRESH_SECONDS):
            lock.refresh()

    threading.Thread(target=keep_lock_fresh, daemon=True).start()
    try:
        return _run_locked(root, runner=runner, git=git, now=now, dry_run=False, drafter=drafter)
    finally:
        finished.set()
        lock.release()
