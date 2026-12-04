import ast
import asyncio
from copy import deepcopy
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest

from lab.native.apply import apply_result, aggregate_audits, validate_result
from lab.native.bootstrap import prepare_workspaces
from lab.native.broker import Broker
from lab.native.contracts import LANES, LaneReceipt
from lab.native.results import ReviewResult
from lab.native.settings import child_environment, controller_enabled, expected_lane, lane_dir, runtime_dir
from lab.native.tasks import enqueue, node, own, owned, queue_for
from lab.paths import paths_for
from lab.registry import add_spec, load_card, register_hypothesis, transition
from lab.schemas import EvidenceProtocol
from lab.store import atomic_write_json, read_json, read_jsonl


PROJECT = Path(__file__).resolve().parents[1]


@pytest.fixture
def system(tmp_root, monkeypatch):
    root = tmp_root
    shutil.copy(PROJECT / "config/native.toml", root / "config/native.toml")
    for directory in (".agents", "workflows", "templates"):
        shutil.copytree(PROJECT / directory, root / directory)
    api = root / "lab/harness/api.py"
    api.parent.mkdir(parents=True)
    shutil.copy(PROJECT / "lab/harness/api.py", api)
    configuration = root / "config/native.toml"
    lines = configuration.read_text().splitlines()
    for index, line in enumerate(lines):
        name = line.partition("=")[0].strip()
        if name == "execution_mode":
            lines[index] = 'execution_mode = "lanes"'
        elif name == "branch":
            lines[index] = 'branch = "antigravity-native"'
        elif name == "max_active":
            lines[index] = "max_active = 2"
        elif name == "llm_parallelism":
            lines[index] = "llm_parallelism = 1"
        elif name == "developer_static_retry":
            lines[index] = "developer_static_retry = false"
        elif name == "verify_backtest_enabled":
            lines[index] = "verify_backtest_enabled = false"
        elif name in {"developer_enabled", "audit_enabled"}:
            lines[index] = name + " = false"
        elif name in {"data_dir", "locked_dir"}:
            lines[index] = name + " = " + json.dumps(str(root / ("data" if name == "data_dir" else "locked")))
    configuration.write_text("\n".join(lines) + "\n")
    subprocess.run(["git", "init", "-b", "antigravity-native"], cwd=root, check=True, capture_output=True)
    prepare_workspaces(root)
    queue = queue_for(root)
    for lane in LANES:
        model, effort = expected_lane(root, lane)
        queue.register_lane(lane, LaneReceipt(conversation_id="test-" + lane, expected_model=model,
                            expected_effort=effort, observed_model=model, observed_effort=effort,
                            custom_agent=False, source="native_metadata", metadata={"test_fixture": True}))
    return root


class Workers:
    def __init__(self, root):
        self.root = root
        self.calls = []
        self.done = set()

    def reconcile(self):
        return None

    def request(self, action, hid, identity):
        key = action + hid + str(identity)
        self.calls.append(action)
        if action == "backtest" and load_card(self.root, hid).status == "implemented":
            transition(self.root, hid, "gate_failed", "Synthetic negative net profit after costs", "harness")
        return {"ok": True, "operation_id": key, "handled": key in self.done}

    def handled(self, key):
        self.done.add(key)

    def status(self):
        return []


class NativeTransport:
    def __init__(self, root, responder):
        self.root = root
        self.responder = responder
        self.calls = []

    def __call__(self, conversation_id, prompt):
        controlled = controller_enabled(self.root)
        if controlled:
            queue = queue_for(self.root)
            assert queue.read_controller().conversation_id == conversation_id
            jobs = queue.list_jobs(states=["DISPATCHED"])
            assert len(jobs) == 1
            lane = jobs[0].lane
            assert queue.get_attempt(jobs[0].attempt_id).lane_receipt.conversation_id == conversation_id
        else:
            lane = conversation_id.removeprefix("test-")
        workspace = lane_dir(self.root, lane)
        relative = read_json(workspace / "inbox/current.json")["task_file"]
        packet = read_json(workspace / relative)
        self.calls.append((packet["payload"]["kind"], lane, packet))
        async def agent(worker_prompt, **kwargs):
            assert worker_prompt == packet["payload"]["prompt"]
            expected = ("hyblock-data-worker" if packet["payload"]["kind"] == "data" else "hyblock-research-worker") if controlled else "self"
            assert kwargs["type_name"] == expected and kwargs["model"] == "inherit"
            assert kwargs["workspace"] == "inherit"
            return deepcopy(self.responder(packet["payload"]))
        execution_root = self.root if controlled else workspace
        code = compile((execution_root / "workflows/native_task.py").read_text(), "native_task.py", "exec",
                       flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
        scope = {"agent": agent, "phase": lambda *_: None, "log": lambda *_: None,
                 "args": {"task_file": relative, **({"lane": lane} if controlled else {})},
                 "CONVERSATION_ID": conversation_id}
        cwd = Path.cwd()
        try:
            os.chdir(execution_root)
            asyncio.run(eval(code, scope))
        finally:
            os.chdir(cwd)
        return {"delivered": True}


def no_candidate(payload):
    if payload["kind"] == "critique":
        return {"summary": "The two proposed mechanisms do not yet define an executable signal.",
                "concerns": [], "recommendation": "no_candidate"}
    return {"outcome": "no_candidate", "rationale": "These particular proposals lack executable economic mechanisms.",
            "lessons": ["Choose a different Hyblock mechanism in the next research round."]}


def proposal(card_data, spec):
    current = spec.model_copy(update={"data_inputs": ["hb_liquidation"], "leverage": 0.5,
        "timeframe": "1h", "symbols": ["BTCUSDT"], "evidence_protocol": EvidenceProtocol(
            eligible_variants=["p01"], observation="episode", block_days=7, research_min=1,
            validation_min=1, holdout_min=1, family_alpha=0.05,
            rationale="This protocol fixes eligible variants before historical measurement.")})
    card = deepcopy(card_data)
    card.update(data_inputs=["hb_liquidation"], timeframes=["1h"])
    return {"outcome": "candidate", "rationale": "The specified Hyblock signal can be implemented without future observations.",
            "card": card, "spec": current.model_dump(mode="json"), "evidence": [
                {"kind": "assumption", "claim": "The mechanism is a hypothesis to measure.", "reference": "new hypothesis"}]}


def tick(broker, count=1):
    for _ in range(count):
        broker.tick(publish=False)


def test_no_candidate_continues_and_real_workflow_roundtrip_is_idempotent(system):
    transport = NativeTransport(system, no_candidate)
    broker = Broker(system, transport=transport, workers=Workers(system))
    tick(broker, 9)
    rounds = read_jsonl(paths_for(system).state / "native_rounds.jsonl")
    assert len(rounds) >= 2
    assert all(row["outcome"] == "no_candidate" for row in rounds)
    assert {kind for kind, _, _ in transport.calls} == {"idea", "critique", "synthesis"}
    first = broker.queue.list_jobs(states=["DONE"])[0]
    before = read_jsonl(paths_for(system).state / "native_decisions.jsonl")
    assert apply_result(system, broker.queue, first)["outcome"] == "recorded"
    assert before == read_jsonl(paths_for(system).state / "native_decisions.jsonl")
    assert not owned(system)["hypotheses"]


def test_candidate_failure_returns_to_new_research(system, card_data, spec):
    candidate = proposal(card_data, spec)
    source = ('import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\n'
              'def target_weights(ctx, params):\n    rows = ctx.hyblock("hb_liquidation")\n'
              '    return ctx.close * 0.0\n')
    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            if payload["round_id"] != "round-000001":
                return no_candidate(payload)
            return candidate
        if payload["kind"] == "critique":
            return {"summary": "The candidate is fully specified and ready for an implementation check.",
                    "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": source}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability",
                    "rationale": "The synthetic measurement showed negative net profit after explicit costs."}
        raise AssertionError(payload["kind"])
    workers = Workers(system)
    broker = Broker(system, transport=NativeTransport(system, respond), workers=workers)
    tick(broker, 13)
    assert owned(system)["hypotheses"] == ["H-0001"]
    assert load_card(system, "H-0001").status == "killed"
    assert {"leakcheck", "backtest"} <= set(workers.calls)
    assert len(read_jsonl(paths_for(system).state / "native_rounds.jsonl")) >= 2
    assert (paths_for(system).research / "H-0001/native").is_dir()


@pytest.mark.parametrize("invalid_source", [
    'import os\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\n'
    'def target_weights(ctx, params):\n    rows = ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0\n',
    'TIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef broken(:\n    pass\n',
])
def test_repeated_static_rejections_are_bounded_and_research_continues(system, card_data, spec, invalid_source):
    candidate = proposal(card_data, spec)

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "The supplied spec is sufficient for a deterministic implementation attempt.",
                    "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": invalid_source}
        if payload["kind"] == "review":
            return {"action": "clarify", "reason_category": "engineering",
                    "answer": "Remove the forbidden import and implement valid Python against the current spec.",
                    "rationale": "The implementation must satisfy the existing static constraints without changing the signal."}
        raise AssertionError(payload["kind"])

    transport = NativeTransport(system, respond)
    broker = Broker(system, transport=transport, workers=Workers(system))
    tick(broker, 18)
    assert load_card(system, "H-0001").status == "killed"
    assert sum(kind == "developer" for kind, _, _ in transport.calls) == 3
    lessons = read_jsonl(paths_for(system).state / "native_lessons.jsonl")
    assert sum(row.get("key", "").startswith("implementation:") for row in lessons) == 3
    questions = [row for row in read_jsonl(paths_for(system).questions_path("H-0001")) if row.get("type") == "question"]
    assert len({row["question_id"] for row in questions}) == 2
    assert len(read_jsonl(paths_for(system).state / "native_rounds.jsonl")) >= 2
    assert not broker.queue.list_jobs(states=["APPLYING"])


def test_schema_rejection_is_bounded_and_next_round_starts(system):
    transport = NativeTransport(system, lambda _: {"invented": "invalid"})
    broker = Broker(system, transport=transport, workers=Workers(system))
    tick(broker, 5)
    assert read_jsonl(paths_for(system).state / "native_rounds.jsonl")[0]["outcome"] == "proposal_delivery_failed"
    assert any(packet["payload"]["round_id"] == "round-000002" for _, _, packet in transport.calls)
    assert broker.queue.status()["counts"]["FAILED"] == 6


def test_wrong_conversation_receipt_keeps_native_lane_occupied(system):
    broker = Broker(system, transport=NativeTransport(system, no_candidate), workers=Workers(system))
    tick(broker)
    job = broker.queue.list_jobs(states=["RUNNING"])[0]
    path = lane_dir(system, job.lane) / "outbox" / job.task_id / job.attempt_id / "receipt.json"
    receipt = read_json(path)
    receipt["metadata"]["conversation_id"] = "another-conversation"
    atomic_write_json(path, receipt)
    broker.transport = lambda *_: {"delivered": True}
    events = broker.collect()
    assert any(row["outcome"] == "receipt_rejected" for row in events)
    assert broker.queue.get(job.task_id).state == "WAITING_NATIVE_TERMINATION"
    assert job.lane in broker.queue.status()["active_lanes"]


@pytest.mark.parametrize("metadata", [None, [], "invalid", 7])
def test_malformed_receipt_metadata_is_lane_local_and_other_result_is_collected(system, metadata):
    broker = Broker(system, transport=NativeTransport(system, no_candidate), workers=Workers(system))
    tick(broker)
    jobs = broker.queue.list_jobs(states=["RUNNING"])
    bad, healthy = jobs
    path = lane_dir(system, bad.lane) / "outbox" / bad.task_id / bad.attempt_id / "receipt.json"
    receipt = read_json(path)
    receipt["metadata"] = metadata
    atomic_write_json(path, receipt)
    broker.transport = lambda *_: {"delivered": True}
    events = broker.collect()
    assert any(item["task_id"] == bad.task_id and item["outcome"] == "receipt_rejected" for item in events)
    assert broker.queue.get(bad.task_id).state == "WAITING_NATIVE_TERMINATION"
    assert broker.queue.get(healthy.task_id).state == "RESULT_READY"
    assert bad.lane in broker.queue.status()["active_lanes"]


def test_outbox_directory_symlink_is_rejected_before_receipt_read(system):
    broker = Broker(system, transport=NativeTransport(system, no_candidate), workers=Workers(system))
    tick(broker)
    job = broker.queue.list_jobs(states=["RUNNING"])[0]
    directory = lane_dir(system, job.lane) / "outbox" / job.task_id / job.attempt_id
    moved = system / "unexpected-receipt-directory"
    directory.rename(moved)
    directory.symlink_to(moved, target_is_directory=True)
    broker.transport = lambda *_: {"delivered": True}
    events = broker.collect()
    assert any(item["task_id"] == job.task_id and item["outcome"] == "receipt_rejected" for item in events)
    assert broker.queue.get(job.task_id).state == "WAITING_NATIVE_TERMINATION"


def test_missing_one_lane_workflow_does_not_block_other_ready_lanes(system):
    queue = queue_for(system)
    failed = enqueue(system, queue, kind="idea", lane="analysis-carbon", key="missing-workflow", context={})
    healthy = enqueue(system, queue, kind="idea", lane="analysis-neon", key="healthy-workflow", context={})
    (lane_dir(system, "analysis-carbon") / "workflows/native_task.py").unlink()
    transport = NativeTransport(system, no_candidate)
    broker = Broker(system, transport=transport, workers=Workers(system))
    events = broker.dispatch()
    assert queue.get(failed.task_id).state == "FAILED"
    assert queue.get(healthy.task_id).state == "RUNNING"
    assert [lane for _, lane, _ in transport.calls] == ["analysis-neon"]
    assert any(item.get("outcome") == "dispatch_rejected" for item in events)
    assert "analysis-carbon" not in queue.status()["active_lanes"]


def test_stale_framework_result_never_registers_candidate(system, card_data, spec):
    queue = queue_for(system)
    enqueue(system, queue, kind="synthesis", lane="analysis-carbon", key="stale", context={}, round_id="test-round")
    broker = Broker(system, transport=NativeTransport(system, lambda _: proposal(card_data, spec)), workers=Workers(system))
    broker.dispatch()
    source = system / "lab/harness/api.py"
    source.write_text(source.read_text() + "\nNATIVE_TEST_CHANGE = True\n")
    broker.collect()
    assert queue.list_jobs()[0].state == "FAILED"
    assert not owned(system)["hypotheses"]


def test_stop_collects_results_without_spawning_more_work(system):
    transport = NativeTransport(system, no_candidate)
    broker = Broker(system, transport=transport, workers=Workers(system))
    tick(broker)
    paths_for(system).stop.write_text("stop\n")
    count = len(transport.calls)
    report = broker.tick(publish=False)
    assert report["state"] == "stopped"
    assert len(transport.calls) == count
    assert broker.queue.status()["counts"]["DONE"] == 2


def test_statistics_cannot_be_review_veto():
    for category in ("theory", "robustness"):
        with pytest.raises(ValueError, match="cannot veto"):
            ReviewResult(action="kill", reason_category=category,
                         rationale="Only the statistical sample is smaller than a theoretical threshold.")


def test_model_subprocess_environment_excludes_provider_credentials(system, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-test-key")
    monkeypatch.setenv("OPENAI_API_KEY", "not-a-real-test-key")
    monkeypatch.setenv("HYBLOCK_API_KEY", "not-a-real-test-key")
    monkeypatch.setenv("LAB_DATA_DIR", "inherited-old-data")
    monkeypatch.setenv("LAB_LOCKED_DIR", "inherited-old-locked")
    monkeypatch.setenv("GIT_DIR", "inherited-other-repository")
    monkeypatch.setenv("PYTHONPATH", "inherited-other-python")
    env = child_environment(system)
    assert "PATH" in env
    assert "LAB_DATA_DIR" not in env and "LAB_LOCKED_DIR" not in env
    assert "GIT_DIR" not in env and "PYTHONPATH" not in env
    assert all(Path(env[key]) == runtime_dir(system) / "tmp" for key in ("TEMP", "TMP", "TMPDIR"))
    assert not any("KEY" in key for key in env)


def test_legacy_provider_and_paid_hyblock_calls_fail_before_execution(system):
    from lab.codex_draft import make_draft
    from lab.data.hyblock_fetch import fetch_hyblock
    from lab.orchestrator import run_cycle
    for function in (make_draft, run_cycle, fetch_hyblock):
        with pytest.raises(PermissionError):
            function(system)


def test_both_audits_share_candidate_without_peer_reports_and_theory_is_warning(system, draft, spec, monkeypatch):
    card = register_hypothesis(system, draft)
    current = proposal(draft.model_dump(mode="json"), spec)["spec"]
    from lab.schemas import Spec
    add_spec(system, Spec.model_validate(current | {"hypothesis_id": card.id}))
    transition(system, card.id, "implemented", "Synthetic implementation ready", "developer")
    transition(system, card.id, "gate_passed", "Synthetic profitable measurement", "harness")
    own(system, card.id)
    candidate_id = "a" * 64
    monkeypatch.setattr("lab.harness.holdout.candidate_for_audit", lambda *_: {"candidate_id": candidate_id})
    from lab.native.tasks import hypothesis_context
    context = hypothesis_context(system, card.id, "audit")
    assert "audit" not in context
    queue = queue_for(system)
    jobs = [enqueue(system, queue, kind="audit", lane=lane, key=lane, context=context, hid=card.id)
            for lane in ("audit-carbon", "audit-neon")]
    output = {"candidate_id": candidate_id, "summary": "No implementation defect was found in the frozen candidate.",
              "findings": [{"category": "theory", "severity": "major", "quote": "", "line": None,
                            "issue": "The statistical sample is weak and should be reported as uncertainty."}]}
    broker = Broker(system, transport=NativeTransport(system, lambda _: output), workers=Workers(system))
    broker.dispatch()
    broker.collect()
    broker.apply_ready()
    aggregate_audits(system, card.id, jobs, queue)
    assert load_card(system, card.id).status == "audit_passed"
    saved = read_json(paths_for(system).hypothesis_dir(card.id) / "audit_v1.json")
    assert all(item["severity"] == "minor" for item in saved["findings"])


def test_audit_quote_and_candidate_must_match_frozen_evidence(system):
    queue = queue_for(system)
    candidate_id = "b" * 64
    context = {"candidate_id": candidate_id, "source": "x = 1\n", "spec": {}}
    job = enqueue(system, queue, kind="audit", lane="audit-carbon", key="audit-evidence", context=context)
    for output in (
        {"candidate_id": "c" * 64, "summary": "The audit deliberately identifies a different candidate."},
        {"candidate_id": candidate_id, "summary": "This finding must not pass without literal source evidence.",
         "findings": [{"category": "correctness", "severity": "major", "quote": "nonexistent",
                       "line": 1, "issue": "A claimed critical defect has no source evidence."}]},
    ):
        with pytest.raises(ValueError):
            validate_result(system, job, output)


def test_result_schemas_inline_local_refs_for_all_native_task_kinds():
    from lab.native.results import dereference_json_schema, result_schema

    for kind in ("idea", "critique", "synthesis", "developer", "audit", "review", "data"):
        schema = result_schema(kind)
        encoded = json.dumps(schema)
        assert '"$defs"' not in encoded
        assert '"$ref"' not in encoded
        assert schema["type"] == "object"
    assert "properties" in result_schema("idea")["properties"]["card"]["anyOf"][0]
    assert "properties" in result_schema("data")["properties"]["source"]["anyOf"][0]
    with pytest.raises(ValueError, match="Cyclic"):
        dereference_json_schema({"$defs": {"A": {"$ref": "#/$defs/A"}}, "$ref": "#/$defs/A"})
    with pytest.raises(ValueError, match="local JSON pointer"):
        dereference_json_schema({"$ref": "https://example.com/schema.json"})


def test_node_does_not_burn_attempt_budget_on_pre_dispatch_source_refresh(system):
    queue = queue_for(system)
    first = node(system, queue, key="round-000009:idea:analysis-carbon", kind="idea",
                 lane="analysis-carbon", context={"round_id": "round-000009"})
    queue.defer(first.task_id, "FAILED",
                "Lane workflow is unavailable before native dispatch: Framework source changed before dispatch; a fresh task is required")
    second = node(system, queue, key="round-000009:idea:analysis-carbon", kind="idea",
                  lane="analysis-carbon", context={"round_id": "round-000009"})
    assert second.task_id != first.task_id
    assert second.dedupe_key == "round-000009:idea:analysis-carbon:repair:1"
    assert "previous_task_failure" not in second.payload["context"]
    queue.defer(second.task_id, "FAILED",
                "Lane workflow is unavailable before native dispatch: Pinned lane workflow must be refreshed before dispatch")
    third = node(system, queue, key="round-000009:idea:analysis-carbon", kind="idea",
                 lane="analysis-carbon", context={"round_id": "round-000009"})
    assert third.dedupe_key == "round-000009:idea:analysis-carbon:repair:2"
    queue.defer(third.task_id, "FAILED", "Invalid native result: validation error")
    fourth = node(system, queue, key="round-000009:idea:analysis-carbon", kind="idea",
                  lane="analysis-carbon", context={"round_id": "round-000009"})
    assert fourth.dedupe_key == "round-000009:idea:analysis-carbon:repair:3"
    assert fourth.payload["context"]["previous_task_failure"]["task_id"] == third.task_id


def test_enqueue_emits_multi_turn_payload_for_oversized_context(system):
    queue = queue_for(system)
    big_context = {
        "evidence": {
            "recent_hypotheses": [{"id": f"H-{i:04d}", "blob": f"ITEM_{i}_" + "a" * 3500} for i in range(45)],
            "catalog": "c" * 16000,
        },
        "proposals": [{"rationale": "PROP_SENTINEL_" + "p" * 20000}],
        "independent_critiques": [{"summary": "CRIT_SENTINEL_" + "q" * 10000}],
    }
    job = enqueue(system, queue, kind="synthesis", lane="analysis-carbon",
                  key="round-000010:synthesis", context=big_context, round_id="round-000010")
    assert "prompt_turns" in job.payload
    turns = job.payload["prompt_turns"]["turns"]
    assert len(turns) >= 2
    assert "PROP_SENTINEL_" in turns[-1]
    assert "CRIT_SENTINEL_" in turns[-1]
    joined = "\n".join(turns)
    for i in range(45):
        assert f"ITEM_{i}_" in joined
