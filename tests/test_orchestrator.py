from dataclasses import replace
from datetime import timedelta
from pathlib import Path
import subprocess
import time

import pytest

from lab import orchestrator
from lab.agents import AgentResult
from lab.briefing_parts import result_details
from lab.cli import main
from lab.gitops import GitResult, git_commit_push
from lab.harness.runner import BacktestOutcome
from lab.orchestrator import run_cycle
from lab.paths import paths_for
from lab.records import answer, ask, decide
from lab.registry import add_spec, load_card, register_hypothesis, transition
from lab.schemas import Decision, Parameter, Prediction
from lab.store import FileLock, append_jsonl, atomic_write_json, read_json, read_jsonl
from lab.timeutil import to_iso, utcnow


def agent_result(root, **changes):
    return replace(AgentResult(True, 0, False, False, None, "Task complete", 0.25, 1.5,
                               "test-session", root / "stdout.json"), **changes)


def prompts(root):
    directory = root / "prompts"
    directory.mkdir()
    for name in {"analyst_new", *orchestrator.SITUATIONS.values()} - {"harness", "holdout"}:
        (directory / f"{name}.md").write_text(
            f"TASK {name}\nhid={{{{hid}}}} version={{{{version}}}}\n"
            "{{question}}\n{{context}}\n{{unknown}}", encoding="utf-8",
        )


def focus(root, draft, spec, status):
    card = register_hypothesis(root, draft)
    if status != "draft":
        add_spec(root, spec.model_copy(update={"hypothesis_id": card.id}))
    card = load_card(root, card.id).model_copy(update={"status": status})
    paths = paths_for(root)
    atomic_write_json(paths.card_path(card.id), card)
    (paths.hypothesis_dir(card.id) / "strategy_v1.py").write_text("VALUE = 1\n", encoding="utf-8")
    return card.id


def snapshot(root):
    return {str(path.relative_to(root)): path.read_bytes() for path in root.rglob("*") if path.is_file()}


@pytest.fixture(autouse=True)
def no_external_processes(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("These tests must use injected process and git fakes")
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(orchestrator.codex_draft, "make_draft", lambda root: None)


@pytest.mark.parametrize("status,situation,target", [
    (None, "analyst_new", "draft"),
    ("draft", "analyst_spec", "spec_ready"),
    ("needs_clarification", "analyst_answer", "spec_ready"),
    ("gate_failed", "analyst_review", "spec_ready"),
    ("audit_failed", "analyst_audit_failed", "spec_ready"),
    ("audit_passed", "analyst_promote", "holdout_test"),
    ("spec_ready", "developer_implement", "implemented"),
    ("gate_passed", "auditor_review", "audit_passed"),
    ("spec_ready", "developer_implement", "needs_clarification"),
    ("gate_passed", "auditor_review", "audit_failed"),
])
def test_each_agent_situation_success_and_commit_message(tmp_root, draft, spec, status, situation, target):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, status) if status else None
    calls, git_calls = [], []
    def runner(call):
        calls.append(call)
        if status is None:
            register_hypothesis(tmp_root, draft)
        elif target == "spec_ready":
            version = (load_card(tmp_root, hid).current_spec_version or 0) + 1
            add_spec(tmp_root, spec.model_copy(update={"hypothesis_id": hid, "version": version}))
        elif target == "needs_clarification":
            ask(tmp_root, hid, "Which settled price should be used?")
        else:
            transition(tmp_root, hid, target, "Expected task result", call.agent)
        return agent_result(tmp_root)
    result = run_cycle(tmp_root, runner=runner, git=lambda root, msg: git_calls.append((root, msg)))
    assert result.ok and result.action == situation and result.hid == hid
    assert len(calls) == len(git_calls) == 1
    call = calls[0]
    assert f"TASK {situation}" in call.prompt and "# Brifing" in call.prompt
    assert "{{unknown}}" in call.prompt and "{{hid}}" not in call.prompt and "{{version}}" not in call.prompt
    assert call.cwd == tmp_root and call.allowed_tools and call.disallowed_tools
    assert ("WebSearch" in call.allowed_tools) == (call.agent == "analyst")
    assert ("WebSearch" in call.disallowed_tools) == (call.agent != "analyst")
    assert "Bash(git *)" in call.disallowed_tools
    assert call.timeout_s == {"analyst": None, "developer": 5400, "auditor": 1800}[call.agent]
    assert call.model.startswith("claude-") and call.effort == "high"
    message = git_calls[0][1]
    assert message.splitlines()[0] == f"cycle {situation} {hid or 'new'}: ok"
    assert len(message.splitlines()[0]) <= 72
    assert 2 <= len(message.split("\n\n", 1)[1].splitlines()) <= 8
    assert " -> " in message and "cost_usd=0.25" in message and "duration_s=1.5" in message
    paths = paths_for(tmp_root)
    assert paths.status.is_file() and not (paths.state / "orchestrator.lock").exists()
    assert read_json(paths.state / "failures.json")[f"{situation}|{hid or 'new'}"] == 0
    events = read_jsonl(paths.events)
    assert sum(event["type"] == "agent_start" for event in events) == 1
    assert next(event for event in events if event["type"] == "agent_end")["cost_usd"] == 0.25


def test_answer_prompt_selects_oldest_unanswered_question_and_options(tmp_root, draft, spec):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, "spec_ready")
    first = ask(tmp_root, hid, "This has already been answered?", ["ignore"])
    answer(tmp_root, first.question_id, "Already handled")
    path = paths_for(tmp_root).questions_path(hid)
    row = read_jsonl(path)[0]
    append_jsonl(path, {**row, "question_id": "Q-0003", "ts": to_iso(utcnow()), "text": "Newer question text"})
    append_jsonl(path, {**row, "question_id": "Q-0002", "ts": to_iso(utcnow() - timedelta(minutes=1)),
                        "text": "Oldest open question", "options": ["first choice", "second choice"]})
    result = run_cycle(tmp_root, dry_run=True)
    assert result.action == "analyst_answer"
    assert "Q-0002: Oldest open question\n- first choice\n- second choice" in result.message


def test_three_postcondition_failures_park_card_and_reset_counter(tmp_root, draft, spec):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, "spec_ready")
    git_messages = []
    for count in range(1, 4):
        result = run_cycle(tmp_root, runner=lambda call: agent_result(tmp_root),
                           git=lambda root, msg: git_messages.append(msg))
        assert not result.ok and "Post-condition failed" in result.message
        assert read_json(paths_for(tmp_root).state / "failures.json")[f"developer_implement|{hid}"] == count % 3
    assert load_card(tmp_root, hid).status == "parked"
    assert "spec_ready -> parked" in git_messages[-1]
    assert "cycle developer_implement H-0001: failed" == git_messages[-1].splitlines()[0]
    assert sum(event["type"] == "error" for event in read_jsonl(paths_for(tmp_root).events)) == 3


@pytest.mark.parametrize("status,expected", [("audit_failed", "spec_ready"), ("gate_passed", "parked")])
def test_failure_fallback_obeys_existing_transitions(tmp_root, draft, spec, status, expected):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, status)
    for _ in range(3):
        run_cycle(tmp_root, runner=lambda call: agent_result(tmp_root, ok=False, exit_code=7),
                  git=lambda root, msg: None)
    assert load_card(tmp_root, hid).status == expected


@pytest.mark.parametrize("kind", ["nonzero", "timeout", "exception"])
def test_agent_failures_count_and_lock_is_released(tmp_root, draft, spec, kind):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, "spec_ready")
    def runner(call):
        if kind == "exception":
            raise RuntimeError("synthetic runner crash")
        return agent_result(tmp_root, ok=False, exit_code=9, timed_out=kind == "timeout")
    result = run_cycle(tmp_root, runner=runner, git=lambda root, msg: None)
    assert not result.ok and result.action == "developer_implement"
    assert read_json(paths_for(tmp_root).state / "failures.json")[f"developer_implement|{hid}"] == 1
    assert not (paths_for(tmp_root).state / "orchestrator.lock").exists()


def test_new_hypothesis_failures_pause_and_expired_pause_is_removed(tmp_root):
    prompts(tmp_root)
    at = utcnow()
    for _ in range(3):
        run_cycle(tmp_root, runner=lambda call: agent_result(tmp_root), git=lambda root, msg: None, now=lambda: at)
    pause = paths_for(tmp_root).state / "pause.json"
    data = read_json(pause)
    assert data["until"] == to_iso(at + timedelta(minutes=60))
    assert run_cycle(tmp_root, now=lambda: at + timedelta(minutes=59)).action == "paused"
    run_cycle(tmp_root, runner=lambda call: agent_result(tmp_root), git=lambda root, msg: None,
              now=lambda: at + timedelta(minutes=60))
    assert not pause.exists()


@pytest.mark.parametrize("explicit_reset", [True, False])
def test_rate_limit_pauses_without_counting_failure_and_blocks_later_cycle(tmp_root, explicit_reset):
    prompts(tmp_root)
    at = utcnow()
    paths = paths_for(tmp_root)
    atomic_write_json(paths.state / "failures.json", {"analyst_new|new": 2})
    resume = at + timedelta(hours=2) if explicit_reset else None
    result = run_cycle(tmp_root, runner=lambda call: agent_result(
        tmp_root, ok=False, rate_limited=True, resume_at=resume, text="Usage limit reached",
    ), git=lambda root, msg: None, now=lambda: at)
    assert not result.ok
    assert read_json(paths.state / "pause.json")["until"] == to_iso(resume or at + timedelta(minutes=30))
    assert read_json(paths.state / "failures.json") == {"analyst_new|new": 2}
    events = read_jsonl(paths.events)
    assert any(event["type"] == "brake" for event in events)
    assert not any(event["type"] == "error" for event in events)
    before = snapshot(tmp_root)
    assert run_cycle(tmp_root, now=lambda: at + timedelta(minutes=1)).action == "paused"
    assert snapshot(tmp_root) == before


def test_stop_and_busy_do_not_run_agents_or_git(tmp_root):
    paths = paths_for(tmp_root)
    paths.stop.write_text("", encoding="utf-8")
    assert run_cycle(tmp_root).action == "stopped"
    assert paths.status.is_file()
    paths.stop.unlink()
    with FileLock(paths.state / "orchestrator.lock", stale_seconds=3 * 3600):
        started = time.monotonic()
        assert run_cycle(tmp_root).action == "busy"
        assert time.monotonic() - started < 0.5
    with FileLock(paths.lock, stale_seconds=60, timeout=0):
        with pytest.raises(TimeoutError):
            FileLock(paths.lock, stale_seconds=60, timeout=0).acquire()


@pytest.mark.parametrize("stop,expired", [(False, False), (True, False), (False, True)])
def test_dry_run_changes_no_files_even_with_stop_or_expired_pause(tmp_root, stop, expired):
    prompts(tmp_root)
    paths = paths_for(tmp_root)
    if stop:
        paths.stop.touch()
    if expired:
        atomic_write_json(paths.state / "pause.json", {"until": to_iso(utcnow() - timedelta(minutes=1)),
                                                       "reason": "expired"})
    before = snapshot(tmp_root)
    result = run_cycle(tmp_root, dry_run=True)
    assert result.action == ("stopped" if stop else "analyst_new")
    if not stop:
        assert "TASK analyst_new" in result.message and "# Brifing" in result.message
    assert snapshot(tmp_root) == before


def test_missing_prompt_is_reported_without_dry_run_mutation_and_with_real_cycle_event(tmp_root):
    before = snapshot(tmp_root)
    result = run_cycle(tmp_root, dry_run=True)
    assert result.action == "error" and not result.ok and "analyst_new.md" in result.message
    assert snapshot(tmp_root) == before
    result = run_cycle(tmp_root, runner=lambda call: pytest.fail("No prompt"), git=lambda root, msg: None)
    assert result.action == "error" and not result.ok
    assert any(event["type"] == "error" and "analyst_new.md" in event["message"]
               for event in read_jsonl(paths_for(tmp_root).events))


@pytest.mark.parametrize("variants", [
    ("screened", "screened"), ("screened", "evaluated"), ("screened",),
], ids=["all-screened", "mixed", "incomplete"])
def test_screened_review_requires_all_variants_of_current_version(
    tmp_root, draft, spec, result_card, screened_result, variants,
):
    prompts(tmp_root)
    prompt_path = Path(__file__).resolve().parents[1] / "prompts" / "analyst_review_screened.md"
    (tmp_root / "prompts" / prompt_path.name).write_bytes(prompt_path.read_bytes())
    hid = focus(tmp_root, draft, spec, "gate_failed")
    add_spec(tmp_root, spec.model_copy(update={
        "hypothesis_id": hid, "version": 2, "parameters": [Parameter(name="choice", values=[1, 2])],
    }))
    transition(tmp_root, hid, "implemented", "Ready for synthetic review", "developer")
    transition(tmp_root, hid, "gate_failed", "Synthetic gate failure", "harness")
    paths = paths_for(tmp_root)
    atomic_write_json(paths.results_dir(hid) / "RC-0001.json", result_card)
    for index, variant in enumerate(variants, start=1):
        result = screened_result if variant == "screened" else result_card
        rid = f"RC-{index + 1:04d}"
        atomic_write_json(paths.results_dir(hid) / f"{rid}.json", result.model_copy(update={
            "spec_version": 2, "variant_id": f"p{index:02d}", "result_id": rid,
        }))
    task = run_cycle(tmp_root, dry_run=True)
    assert task.ok and task.action == "analyst_review"
    if variants != ("screened", "screened"):
        assert task.message.startswith("TASK analyst_review\n")
        return
    assert task.message.startswith(f"Task: every variant of {hid} (spec version 2)")
    assert "leave validation unexamined" in task.message

    def reviewer(call):
        assert call.prompt.startswith(f"Task: every variant of {hid} (spec version 2)")
        transition(tmp_root, hid, "killed", "No research edge after costs", "analyst")
        return agent_result(tmp_root)

    task = run_cycle(tmp_root, runner=reviewer, git=lambda root, msg: None)
    assert task.ok and task.action == "analyst_review" and load_card(tmp_root, hid).status == "killed"


@pytest.mark.parametrize("hit,unknown_only", [(True, False), (False, False), (None, True)])
def test_harness_writes_outcome_using_best_new_variant_and_eligible_decision(
    tmp_root, draft, spec, result_card, screened_result, monkeypatch, hit, unknown_only,
):
    at = utcnow()
    predictions = [Prediction(metric="unknown_metric", low=0, high=1)]
    if not unknown_only:
        predictions.extend([
            Prediction(metric="validation_sharpe", low=1 if hit else 9, high=3 if hit else 10),
            Prediction(metric="validation_net_return", low=0.1, high=0.2),
            Prediction(metric="validation_max_drawdown", low=0.1, high=0.1),
            Prediction(metric="validation_trades", low=40, high=40),
            Prediction(metric="research_sharpe", low=2, high=2),
            Prediction(metric="research_net_return", low=0.2, high=0.2),
        ])
    hid = focus(tmp_root, draft, spec.model_copy(update={"prediction": predictions}), "implemented")
    paths = paths_for(tmp_root)
    for number, ts, kind in ((1, at - timedelta(seconds=1), "write_spec"),
                             (2, at + timedelta(seconds=1), "revise"),
                             (3, at - timedelta(milliseconds=500), "retrospective")):
        append_jsonl(paths.decisions, Decision(
            decision_id=f"D-{number:06d}", ts=ts, hypothesis_id=hid, kind=kind,
            summary="Decision before or after run", rationale="A sufficiently detailed explanation.",
            model="test", prompt_version="1",
        ))
    # Old results with a higher Sharpe must not be attributed to this run.
    atomic_write_json(paths.results_dir(hid) / "RC-0001.json", result_card.model_copy(update={
        "validation": result_card.validation.model_copy(update={"sharpe": 100}),
    }))
    calls, git_calls = [], []
    def backtest(root, actual_hid):
        calls.append((root, actual_hid))
        for rid, sharpe in (("RC-0002", 0.1), ("RC-0003", 2.0)):
            atomic_write_json(paths.results_dir(hid) / f"{rid}.json", result_card.model_copy(update={
                "result_id": rid, "validation": result_card.validation.model_copy(update={"sharpe": sharpe}),
            }))
        atomic_write_json(paths.results_dir(hid) / "RC-0004.json", screened_result.model_copy(update={
            "result_id": "RC-0004", "research": screened_result.research.model_copy(update={"sharpe": 5}),
        }))
        transition(root, actual_hid, "gate_passed", "Passing result RC-0003", "harness")
        return BacktestOutcome(0)
    monkeypatch.setattr(orchestrator, "run_backtest", backtest)
    result = run_cycle(tmp_root, runner=lambda call: pytest.fail("Harness must run in-process"),
                       git=lambda root, msg: git_calls.append(msg), now=lambda: at)
    assert result.ok and result.action == "harness" and calls == [(tmp_root, hid)]
    outcome = read_jsonl(paths.outcomes)[0]
    assert outcome["result_id"] == "RC-0003" and outcome["decision_id"] == "D-000001"
    assert outcome["prediction_hit"] is hit and "unknown_metric" in outcome["note"]
    assert outcome["actual"] == ({} if unknown_only else {
        "validation_sharpe": 2.0, "validation_net_return": 0.123, "validation_max_drawdown": 0.1,
        "validation_trades": 40.0, "research_sharpe": 2.0, "research_net_return": 0.2,
    })
    assert "RC-0002" in git_calls[0] and "RC-0003" in git_calls[0] and "Gate:" in git_calls[0]


def test_outcome_leaves_validation_predictions_unevaluated(tmp_root, draft, spec, screened_result):
    predictions = [
        Prediction(metric="validation_sharpe", low=-10, high=10),
        Prediction(metric="research_sharpe", low=-1, high=1),
    ]
    hid = focus(tmp_root, draft, spec.model_copy(update={"prediction": predictions}), "gate_failed")
    paths = paths_for(tmp_root)
    decision = decide(tmp_root, {
        "hypothesis_id": hid, "kind": "write_spec", "summary": "Synthetic prediction",
        "rationale": "A sufficiently detailed explanation.", "model": "test", "prompt_version": "1",
    })
    first = screened_result.model_copy(update={
        "research": screened_result.research.model_copy(update={"sharpe": -2.0}),
    })
    best = screened_result.model_copy(update={"result_id": "RC-0002", "variant_id": "p02"})
    for result in (first, best):
        atomic_write_json(paths.results_dir(hid) / f"{result.result_id}.json", result)
    orchestrator._outcomes(tmp_root, hid, 1, decision.ts + timedelta(seconds=1), set())
    outcome, = read_jsonl(paths.outcomes)
    assert outcome["result_id"] == best.result_id
    assert outcome["actual"] == {"research_sharpe": best.research.sharpe}
    assert outcome["prediction_hit"] is None
    assert outcome["note"] == "Not evaluated: validation_sharpe"
    text = result_details(paths, hid, 1)
    assert "en yüksek araştırma Sharpe'lı varyant" in text
    assert "validation_sharpe: tahmin -10 – 10, gerçekleşen — (değerlendirilmedi)" in text


def test_harness_exception_counts_failure_and_fallback_respects_leak_rejection(
    tmp_root, draft, spec, monkeypatch,
):
    hid = focus(tmp_root, draft, spec, "implemented")
    def crash(root, actual_hid):
        raise RuntimeError("harness crashed")
    monkeypatch.setattr(orchestrator, "run_backtest", crash)
    for _ in range(3):
        result = run_cycle(tmp_root, git=lambda root, msg: None)
        assert not result.ok and "harness crashed" in result.message
    assert load_card(tmp_root, hid).status == "spec_ready"


def test_git_can_be_disabled(tmp_root, draft):
    prompts(tmp_root)
    system = tmp_root / "config" / "system.toml"
    system.write_text(system.read_text(encoding="utf-8").replace("git_commit_each_cycle = true",
                                                                "git_commit_each_cycle = false"), encoding="utf-8")
    def runner(call):
        register_hypothesis(tmp_root, draft)
        return agent_result(tmp_root)
    assert run_cycle(tmp_root, runner=runner,
                     git=lambda *args: pytest.fail("Git disabled")).ok


def test_push_failure_does_not_fail_cycle(tmp_root, draft):
    prompts(tmp_root)
    def runner(call):
        register_hypothesis(tmp_root, draft)
        return agent_result(tmp_root)
    result = run_cycle(tmp_root, runner=runner,
                       git=lambda root, message: GitResult(True, error="push rejected"))
    assert result.ok and "git push: push rejected" in result.message


def test_commit_message_lists_created_ids_without_counting_references(tmp_root, draft):
    prompts(tmp_root)
    messages = []
    def runner(call):
        card = register_hypothesis(tmp_root, draft)
        decide(tmp_root, {"hypothesis_id": card.id, "kind": "new_hypothesis",
                          "summary": "Compare later with RC-9999", "rationale": "A sufficiently detailed explanation.",
                          "model": "test", "prompt_version": "1"})
        return agent_result(tmp_root)
    result = run_cycle(tmp_root, runner=runner, git=lambda root, msg: messages.append(msg))
    assert result.ok and "New ids: D-000001, H-0001\n" in messages[0]


def test_harness_leak_rejection_counts_as_a_failed_step_without_prediction_outcome(tmp_root, draft, spec, monkeypatch):
    hid = focus(tmp_root, draft, spec, "implemented")
    def backtest(root, actual_hid):
        transition(root, actual_hid, "spec_ready", "static check failed", "harness")
        return BacktestOutcome(2)
    monkeypatch.setattr(orchestrator, "run_backtest", backtest)
    result = run_cycle(tmp_root, git=lambda root, msg: None)
    assert not result.ok and result.action == "harness" and "Leak check rejected" in result.message
    paths = paths_for(tmp_root)
    assert read_jsonl(paths.outcomes) == [] and load_card(tmp_root, hid).status == "spec_ready"
    assert read_json(paths.state / "failures.json")[f"harness|{hid}"] == 1


@pytest.mark.parametrize("staged,push_enabled,push_ok", [(False, True, True), (True, False, True),
                                                         (True, True, True), (True, True, False)])
def test_git_boundary_uses_safe_commands_and_reports_push_failure(
    tmp_root, staged, push_enabled, push_ok,
):
    if not push_enabled:
        system = tmp_root / "config" / "system.toml"
        system.write_text(system.read_text(encoding="utf-8").replace("git_push_each_cycle = true",
                                                                    "git_push_each_cycle = false"), encoding="utf-8")
    calls = []
    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        code = int(staged) if args[1] == "diff" else (1 if args[1] == "push" and not push_ok else 0)
        return subprocess.CompletedProcess(args, code, "", "push rejected" if code and args[1] == "push" else "")
    result = git_commit_push(tmp_root, "cycle analyst_new new: ok\n\nStatus changes: none\nNew ids: H-0001\n",
                              run=fake_run)
    assert result.committed is staged
    assert result.pushed == (staged and push_enabled and push_ok)
    assert [args for args, _ in calls[:2]] == [["git", "add", "-A"], ["git", "diff", "--cached", "--quiet"]]
    if staged:
        assert calls[2][0] == ["git", "commit", "-F", "-"] and calls[2][1]["input"].startswith("cycle ")
    if staged and push_enabled:
        assert calls[-1][0] == ["git", "push", "origin", "HEAD"]
        if not push_ok:
            assert result.error and read_jsonl(paths_for(tmp_root).events)[-1]["type"] == "error"


def test_schedule_generates_crlf_wrappers_and_prints_only_commands(data_root, capsys, monkeypatch):
    with monkeypatch.context() as scoped:
        scoped.chdir(data_root)
        assert main(["schedule", "print"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    for name, minutes in (("cycle", 5), ("status", 60)):
        line = next(line for line in lines if f"lab-{name}" in line)
        assert "schtasks /Create" in line and f"/MO {minutes}" in line and f"run_{name}.cmd" in line
        content = (data_root / "scripts" / f"run_{name}.cmd").read_bytes()
        assert b"\r\n" in content and b"\n" not in content.replace(b"\r\n", b"")
        text = content.decode("utf-8")
        assert f'cd /d "{data_root}"' in text
        assert f'"{data_root}\\.venv\\Scripts\\python.exe" -m lab {name}' in text
        assert f'{paths_for(data_root).data_dir}\\logs\\{name}.log' in text and '2>&1' in text


def test_an_interrupted_cycle_is_recorded_counted_and_shown(tmp_root, draft, spec, monkeypatch):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, "implemented")
    paths = paths_for(tmp_root)
    # A cycle that died mid-run: its start event, and the lock of a process that no longer exists.
    started = to_iso(utcnow() - timedelta(minutes=5))
    append_jsonl(paths.events, {"ts": started, "type": "cycle_start", "actor": "orchestrator",
                                "hypothesis_id": hid, "message": "harness"})
    atomic_write_json(paths.state / "orchestrator.lock", {"pid": 2**31 - 2, "ts": to_iso(utcnow())})
    from lab.status import render_status
    text = render_status(tmp_root)
    assert "Döngü kilidi ölü bir sürece ait" in text and "Son döngü yarıda kaldı: harness" in text

    monkeypatch.setattr(orchestrator, "run_backtest", lambda root, hypothesis: BacktestOutcome(exit_code=0))
    result = run_cycle(tmp_root, git=lambda root, message: GitResult(committed=True, pushed=True))
    assert result.action == "harness" and result.ok
    events = read_jsonl(paths.events)
    order = [(event["type"], event["message"]) for event in events]
    recovered = [event for event in events if event["type"] == "error"
                 and event["message"].startswith(orchestrator.INTERRUPTED)]
    assert len(recovered) == 1 and started in recovered[0]["message"]
    closed = order.index(("cycle_end", "harness: interrupted"))
    assert order[closed - 1][0] == "error" and order[closed + 1] == ("cycle_start", "harness")
    assert read_json(paths.state / "failures.json")[f"harness|{hid}"] == 0  # reset by the later success
    text = render_status(tmp_root)
    assert "Son 24 saatte 1 döngü yarıda kesildi" in text and "Son döngü yarıda kaldı" not in text
    assert not (paths.state / "orchestrator.lock").exists()


def test_three_interruptions_of_the_same_job_stop_it(tmp_root, draft, spec):
    prompts(tmp_root)
    hid = focus(tmp_root, draft, spec, "implemented")
    paths = paths_for(tmp_root)
    for _ in range(3):
        append_jsonl(paths.events, {"ts": to_iso(utcnow()), "type": "cycle_start", "actor": "orchestrator",
                                    "hypothesis_id": hid, "message": "harness"})
        orchestrator._recover_interrupted(tmp_root, utcnow())
    # An implemented card cannot be parked; it goes back to the developer, as for other failures.
    assert load_card(tmp_root, hid).status == "spec_ready"
    assert len([e for e in read_jsonl(paths.events) if e["type"] == "cycle_end"]) == 3


def test_a_codex_draft_switches_the_new_hypothesis_task_and_is_used_once(tmp_root, draft, spec):
    prompts(tmp_root)
    (tmp_root / "prompts" / "analyst_new_from_draft.md").write_text("FROM DRAFT\n{{context}}", encoding="utf-8")
    scratch = tmp_root / "scratch"
    scratch.mkdir(exist_ok=True)
    (scratch / "codex_draft_card.json").write_text("{}", encoding="utf-8")
    (scratch / "codex_spec.json").write_text("{}", encoding="utf-8")
    calls = []

    def runner(call):
        calls.append(call)
        register_hypothesis(tmp_root, draft)
        return agent_result(tmp_root)

    assert run_cycle(tmp_root, runner=runner, git=lambda root, msg: None).ok
    assert calls[0].prompt.startswith("FROM DRAFT")
    assert not (scratch / "codex_draft_card.json").exists() and not (scratch / "codex_spec.json").exists()
    assert len(list(scratch.glob("used_*_codex_draft_card.json"))) == 1
    assert "TASK analyst_new" in orchestrator._prompt(tmp_root, "analyst", None, None, "analyst_new")
