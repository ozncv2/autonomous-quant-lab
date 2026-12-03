import hashlib
import pytest

from lab.harness.source_contract import preflight_source
from lab.native.apply import apply_result
from lab.native.broker import Broker
from lab.native.context import render_task_turns
from lab.native.settings import developer_static_retry_enabled, file_hash, settings
from lab.native.tasks import owned, queue_for
from lab.paths import paths_for
from lab.records import answer, ask
from lab.registry import add_spec, load_card, transition
from lab.schemas import Spec
from lab.store import read_json, read_jsonl
from test_native_pipeline import NativeTransport, no_candidate, proposal, system, tick


GOOD_SOURCE = (
    'import pandas as pd\n'
    'TIMEFRAME = "1h"\n'
    'DATASETS = ["hb_liquidation"]\n'
    'SYMBOLS = ["BTCUSDT"]\n'
    'def target_weights(ctx, params):\n'
    '    rows = ctx.hyblock("hb_liquidation")\n'
    '    return ctx.close * 0.0\n'
)

BAD_IMPORT_SOURCE = (
    'import numpy.polynomial\n'
    'TIMEFRAME = "1h"\n'
    'DATASETS = ["hb_liquidation"]\n'
    'SYMBOLS = ["BTCUSDT"]\n'
    'def target_weights(ctx, params):\n'
    '    rows = ctx.hyblock("hb_liquidation")\n'
    '    return ctx.close * 0.0\n'
)

BAD_SYNTAX_SOURCE = (
    'TIMEFRAME = "1h"\n'
    'DATASETS = ["hb_liquidation"]\n'
    'SYMBOLS = ["BTCUSDT"]\n'
    'def broken(:\n'
    '    pass\n'
)

MISSING_HYBLOCK_DATASET_SOURCE = (
    'import pandas as pd\n'
    'TIMEFRAME = "1h"\n'
    'DATASETS = ["funding"]\n'
    'SYMBOLS = ["BTCUSDT"]\n'
    'def target_weights(ctx, params):\n'
    '    rows = ctx.hyblock("hb_liquidation")\n'
    '    return ctx.close * 0.0\n'
)


def enable_retry(root, value=True):
    path = root / "config/native.toml"
    text = path.read_text(encoding="utf-8")
    flag = "true" if value else "false"
    if "developer_static_retry =" in text:
        lines = [f"developer_static_retry = {flag}" if line.strip().startswith("developer_static_retry =") else line
                 for line in text.splitlines()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        path.write_text(text.replace("[runtime]\n", f"[runtime]\ndeveloper_static_retry = {flag}\n", 1), encoding="utf-8")


class RecordingWorkers:
    def __init__(self, root):
        self.root = root
        self.requests = []
        self.done = set()

    def reconcile(self):
        return None

    def request(self, action, hid, identity):
        self.requests.append((action, hid, dict(identity)))
        key = f"{action}:{hid}:{identity}"
        if action == "backtest" and load_card(self.root, hid).status == "implemented":
            transition(self.root, hid, "gate_failed", "Synthetic backtest finish", "harness")
        return {"ok": True, "operation_id": key, "handled": key in self.done}

    def handled(self, key):
        self.done.add(key)

    def status(self):
        return []


def test_preflight_catches_unsupported_import_and_missing_hyblock_dataset(system, spec):
    bad_spec = Spec.model_validate(spec.model_dump() | {"data_inputs": ["hb_liquidation"]})
    import_errors = preflight_source(system, bad_spec, BAD_IMPORT_SOURCE, require_hyblock=True)
    assert any("Unsupported numerical import: numpy.polynomial" in item for item in import_errors)
    hb_errors = preflight_source(system, bad_spec, MISSING_HYBLOCK_DATASET_SOURCE, require_hyblock=True)
    assert any("Hyblock dataset" in item for item in hb_errors)
    assert preflight_source(system, bad_spec, GOOD_SOURCE, require_hyblock=True) == []


def test_mechanical_retry_one_reject_then_success_binds_tip_to_leakcheck(system, card_data, spec):
    enable_retry(system, True)
    candidate = proposal(card_data, spec)
    dev_payloads = []

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Ready for deterministic build.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            dev_payloads.append(payload)
            if len(dev_payloads) == 1:
                return {"outcome": "implemented", "source": BAD_IMPORT_SOURCE}
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Finished synthetic run."}
        raise AssertionError(payload["kind"])

    workers = RecordingWorkers(system)
    transport = NativeTransport(system, respond)
    broker = Broker(system, transport=transport, workers=workers)
    tick(broker, 16)

    assert len(dev_payloads) == 2
    assert "previous_implementation_failure" not in dev_payloads[0]["context"]
    failure = dev_payloads[1]["context"]["previous_implementation_failure"]
    assert failure["previous_source"] == BAD_IMPORT_SOURCE
    assert any("numpy.polynomial" in item for item in failure["errors"])
    assert failure["source_sha256"] == hashlib.sha256(BAD_IMPORT_SOURCE.encode("utf-8")).hexdigest()

    dev_jobs = [job for job in broker.queue.list_jobs(states=["DONE"]) if job.kind == "developer"]
    assert len(dev_jobs) == 2
    assert failure["parent_task_id"] == dev_jobs[0].task_id
    tip = dev_jobs[1]
    assert not any(row.get("type") == "question" for row in read_jsonl(paths_for(system).questions_path("H-0001")))

    leak_requests = [item for item in workers.requests if item[0] == "leakcheck"]
    assert len(leak_requests) == 1
    _, hid, identity = leak_requests[0]
    assert hid == "H-0001"
    assert identity["developer_task"] == tip.task_id
    assert identity["source_sha256"] == file_hash(paths_for(system).hypothesis_dir("H-0001") / "strategy_v1.py")


def test_mechanical_retry_two_rejects_then_third_success_and_restart_idempotency(system, card_data, spec):
    enable_retry(system, True)
    candidate = proposal(card_data, spec)
    dev_calls = []

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "The supplied spec is clear and ready for deterministic build.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            dev_calls.append(payload)
            if len(dev_calls) == 1:
                return {"outcome": "implemented", "source": BAD_IMPORT_SOURCE}
            if len(dev_calls) == 2:
                return {"outcome": "implemented", "source": MISSING_HYBLOCK_DATASET_SOURCE}
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest review finished cleanly for test."}
        raise AssertionError(payload["kind"])

    workers = RecordingWorkers(system)
    broker1 = Broker(system, transport=NativeTransport(system, respond), workers=workers)
    tick(broker1, 8)
    broker2 = Broker(system, transport=NativeTransport(system, respond), workers=workers)
    tick(broker2, 12)

    assert len(dev_calls) == 3
    dev_jobs = [job for job in broker2.queue.list_jobs(states=["DONE"]) if job.kind == "developer"]
    assert len(dev_jobs) == 3
    assert dev_calls[2]["context"]["previous_implementation_failure"]["parent_task_id"] == dev_jobs[1].task_id
    leak_requests = [item for item in workers.requests if item[0] == "leakcheck"]
    assert len(leak_requests) == 1
    assert leak_requests[0][2]["developer_task"] == dev_jobs[2].task_id


def test_mechanical_retry_exhausts_budget_without_extra_child_and_continues_research(system, card_data, spec):
    enable_retry(system, True)
    candidate = proposal(card_data, spec)
    dev_count = 0

    def respond(payload):
        nonlocal dev_count
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "The supplied spec is clear and ready for deterministic build.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            dev_count += 1
            return {"outcome": "implemented", "source": BAD_SYNTAX_SOURCE}
        raise AssertionError(payload["kind"])

    workers = RecordingWorkers(system)
    broker = Broker(system, transport=NativeTransport(system, respond), workers=workers)
    tick(broker, 16)

    assert dev_count == 3
    assert load_card(system, "H-0001").status == "killed"
    assert not workers.requests
    assert len(read_jsonl(paths_for(system).state / "native_rounds.jsonl")) >= 2


def test_clarification_required_still_routes_to_review_when_retry_enabled(system, card_data, spec):
    enable_retry(system, True)
    candidate = proposal(card_data, spec)
    seen_kinds = []

    def respond(payload):
        seen_kinds.append(payload["kind"])
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "The supplied spec is clear and ready for deterministic build.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            if seen_kinds.count("developer") == 1:
                return {"outcome": "clarification_required", "question": "Which threshold applies?", "options": ["A", "B"]}
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "review":
            if payload["context"]["card"]["status"] == "needs_clarification":
                return {"action": "clarify", "reason_category": "engineering", "rationale": "Threshold option A is selected for the current spec.", "answer": "Use option A."}
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest review finished cleanly for test."}
        raise AssertionError(payload["kind"])

    workers = RecordingWorkers(system)
    broker = Broker(system, transport=NativeTransport(system, respond), workers=workers)
    tick(broker, 16)

    assert "review" in seen_kinds
    rows = read_jsonl(paths_for(system).questions_path("H-0001"))
    assert any(row.get("type") == "question" for row in rows)
    assert any(row.get("type") == "answer" for row in rows)
    assert any(action == "leakcheck" for action, _, _ in workers.requests)


def test_spec_version_change_starts_fresh_developer_chain(system, card_data, spec):
    enable_retry(system, True)
    candidate = proposal(card_data, spec)
    phase = {"version": 1}

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "The supplied spec is clear and ready for deterministic build.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            if payload["context"]["card"]["current_spec_version"] == 1:
                return {"outcome": "implemented", "source": BAD_IMPORT_SOURCE}
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest review finished cleanly for test."}
        raise AssertionError(payload["kind"])

    workers = RecordingWorkers(system)
    broker = Broker(system, transport=NativeTransport(system, respond), workers=workers)
    tick(broker, 6)
    first_dev = [job for job in broker.queue.list_jobs() if job.kind == "developer"]
    assert len(first_dev) >= 1

    ask(system, "H-0001", "Revise spec to version 2")
    v1_spec = read_json(paths_for(system).spec_path("H-0001", 1))
    add_spec(system, Spec.model_validate(v1_spec | {"version": 2}))
    phase["version"] = 2
    tick(broker, 10)

    leak_requests = [item for item in workers.requests if item[0] == "leakcheck"]
    assert len(leak_requests) == 1
    assert leak_requests[0][2]["version"] == 2
    tip = broker.queue.get(leak_requests[0][2]["developer_task"])
    assert "previous_implementation_failure" not in tip.payload["context"]


def test_previous_implementation_failure_stays_in_final_multi_turn_chunk():
    context = {
        "catalog": "x" * 20_000,
        "card": {"id": "H-0001"},
        "spec": {"version": 1},
        "previous_implementation_failure": {
            "parent_task_id": "task-abc",
            "errors": ["Unsupported numerical import: numpy.polynomial"],
            "previous_source": BAD_IMPORT_SOURCE,
        },
    }
    rendered = render_task_turns("developer", context, "Implement.", "Skill.", max_turn_bytes=12_000)
    assert rendered["mode"] == "multi_turn"
    assert "previous_implementation_failure" in rendered["turns"][-1]
    assert "numpy.polynomial" in rendered["turns"][-1]


def test_invalid_developer_static_retry_setting_raises(system):
    path = system / "config/native.toml"
    lines = [line for line in path.read_text(encoding="utf-8").splitlines()
             if not line.strip().startswith("developer_static_retry =")]
    path.write_text("\n".join(lines).replace("[runtime]\n", '[runtime]\ndeveloper_static_retry = "yes"\n', 1) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="developer_static_retry"):
        developer_static_retry_enabled(system)
