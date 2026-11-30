import ast
import asyncio
import json
import os
from pathlib import Path
import shutil
from types import SimpleNamespace
from uuid import uuid4

import pytest

from lab.native import controller
from lab.native.broker import Broker
from lab.native.contracts import LANES, LaneReceipt
from lab.native.queue import ConflictError, NotReadyError
from lab.native.settings import digest, file_hash, lane_dir, runtime_dir, source_identity
from lab.native.tasks import queue_for
from lab.store import atomic_write_json, read_json
from test_native_bootstrap import bootstrap_root, _bootstrap, native


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def controller_root(bootstrap_root):
    root = bootstrap_root["root"]
    configuration = root / "config/native.toml"
    configuration.write_text(configuration.read_text().replace("[runtime]\n", '[runtime]\nexecution_mode = "controller"\nmax_active = 1\n'))
    shutil.copytree(PROJECT_ROOT / ".agents/agents", root / ".agents/agents")
    shutil.copyfile(PROJECT_ROOT / "scripts/native_hook.py", root / "scripts/native_hook.py")
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True)
    python.write_bytes(b"test-interpreter-placeholder")
    python.chmod(0o755)
    _bootstrap(bootstrap_root)
    controller.prepare(root)
    return root


def _bind(root, conversation=None):
    return controller.bind(root, {"source": "native_workflow_context", "root": str(root),
        "conversation_id": conversation or str(uuid4()), "workflow_sha256": file_hash(root / "workflows/native_start.py")})


def _accept(root, prepared):
    challenge = prepared["challenge"]
    receipt = {"source": "workflow_return", "root": str(root), "conversation_id": challenge["conversation_id"],
        "nonce": challenge["nonce"], "hashes": challenge["hashes"],
        "returns": {name: {"ready": True, "nonce": challenge["nonce"], "profile": name} for name in controller.PROFILES}}
    return controller.accept(root, receipt)


def _job(root, queue, lane=LANES[0], key="controller-job"):
    return queue.enqueue("idea", {"kind": "idea", "prompt": "Return a fixed schema", "role": "analysis",
        "output_schema": {"type": "object", "properties": {"ok": {"const": True}}, "required": ["ok"]},
        "hashes": {"source_hash": source_identity(root)["source_hash"],
                   "workflow_sha256": file_hash(root / "workflows/native_task.py"),
                   "worker_profile_sha256": file_hash(root / ".agents/agents/hyblock-research-worker.md")}}, lane, key)


def _workflow(root, filename, agent, args, conversation):
    scope = {"agent": agent, "args": args, "CONVERSATION_ID": conversation,
             "WORKSPACES": [str(root)], "phase": lambda *values: None, "log": lambda *values: None}
    code = compile((root / "workflows" / filename).read_text(), filename, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    asyncio.run(eval(code, scope))


def test_offline_preparation_does_not_claim_native_acceptance(controller_root):
    root = controller_root
    assert native.preflight(root)["ready"]
    before = set(root.rglob("*"))
    assert not native.preflight(root, strict=True)["ready"]
    assert set(root.rglob("*")) == before
    assert not (runtime_dir(root) / "control/controller.json").exists()


def test_native_start_binds_one_real_controller_and_preserves_archives(controller_root):
    root = controller_root
    installation = read_json(root / "state/native_installation.json")
    frozen = file_hash(runtime_dir(root) / "bootstrap/copied.jsonl")
    prepared = _bind(root)
    assert not native.preflight(root, strict=True)["ready"]
    result = _accept(root, prepared)
    assert result["state"] == "controller_accepted"
    assert native.preflight(root, strict=True)["ready"]
    registered = queue_for(root).read_controller()
    assert registered.conversation_id == prepared["challenge"]["conversation_id"]
    assert registered.observed_effort == "unreported"
    assert registered.metadata["os_sandbox_verified"] is False
    assert registered.metadata["exact_model_effort_verified"] is False
    assert read_json(root / "state/native_installation.json") == installation
    assert file_hash(runtime_dir(root) / "bootstrap/copied.jsonl") == frozen
    assert {row.conversation_id for row in queue_for(root).list_lanes().values()} == {registered.conversation_id}


def test_already_accepted_start_is_idempotent(controller_root):
    prepared = _bind(controller_root)
    _accept(controller_root, prepared)
    result = _bind(controller_root, prepared["challenge"]["conversation_id"])
    assert result["state"] == "already_accepted"


@pytest.mark.parametrize("damage", ["missing", "changed"])
def test_start_repairs_missing_acceptance_instead_of_skipping_probe(controller_root, damage):
    root = controller_root
    prepared = _bind(root)
    _accept(root, prepared)
    target = runtime_dir(root) / "control/acceptance.json"
    if damage == "missing":
        target.unlink()
    else:
        value = read_json(target)
        value["returns"] = {}
        atomic_write_json(target, value)
    assert not controller.readiness(root)["ready"]
    restarted = _bind(root, prepared["challenge"]["conversation_id"])
    assert restarted["state"] == "native_probe_required"
    _accept(root, restarted)
    assert controller.readiness(root)["ready"]


@pytest.mark.parametrize("mutation", ["nonce", "conversation", "profile", "source", "workflow"])
def test_acceptance_requires_actual_matching_workflow_returns(controller_root, mutation):
    root = controller_root
    prepared = _bind(root)
    challenge = prepared["challenge"]
    receipt = {"source": "workflow_return", "root": str(root), "conversation_id": challenge["conversation_id"],
        "nonce": challenge["nonce"], "hashes": challenge["hashes"],
        "returns": {name: {"ready": True, "nonce": challenge["nonce"], "profile": name} for name in controller.PROFILES}}
    if mutation == "nonce":
        receipt["nonce"] = "invented"
    elif mutation == "conversation":
        receipt["conversation_id"] = str(uuid4())
    elif mutation == "profile":
        receipt["returns"].pop("hyblock-data-worker")
    elif mutation == "source":
        receipt["source"] = "operator_verified"
    else:
        (root / "workflows/native_start.py").write_text("changed\n")
    with pytest.raises(ValueError):
        controller.accept(root, receipt)
    assert queue_for(root).read_controller() is None
    assert not native.preflight(root, strict=True)["ready"]


def test_profile_tool_escalation_is_rejected_before_any_model_call(controller_root):
    root = controller_root
    path = root / ".agents/agents/hyblock-research-worker.md"
    path.write_text(path.read_text().replace("tools: []", "tools:\n  - run_command"))
    with pytest.raises(ValueError, match="capability profile"):
        _bind(root)


def test_profile_instruction_change_invalidates_existing_acceptance(controller_root):
    root = controller_root
    _accept(root, _bind(root))
    path = root / ".agents/agents/hyblock-research-worker.md"
    path.write_text(path.read_text() + "\nDifferent instruction.\n")
    assert not controller.readiness(root)["ready"]


def test_single_controller_serializes_all_logical_roles(controller_root):
    root = controller_root
    _accept(root, _bind(root))
    queue = queue_for(root)
    first = _job(root, queue)
    second = _job(root, queue, LANES[1], "second-controller-job")
    assert len(queue.ready()) == 2
    attempt = queue.claim(first.task_id)
    assert attempt.lane_receipt.identity_policy == "controller_inherit"
    with pytest.raises(NotReadyError, match="concurrency"):
        queue.claim(second.task_id)
    with pytest.raises(ValueError, match="active"):
        _bind(root)
    queue.max_active = 2
    with pytest.raises(ConflictError, match="concurrent"):
        queue.ready()


def test_controller_receipt_cannot_masquerade_as_exact_model_evidence(controller_root):
    value = _accept(controller_root, _bind(controller_root))["controller"]
    receipt = controller._registration(value).model_dump()
    receipt["identity_policy"] = "exact"
    with pytest.raises(ValueError, match="exact model"):
        LaneReceipt.model_validate(receipt)


def test_native_model_observation_does_not_invent_effort(controller_root):
    root = controller_root
    conversation = str(uuid4())
    atomic_write_json(runtime_dir(root) / "control/observations" / (conversation + ".json"), {
        "source": "native_hook", "root": str(root), "conversation_id": conversation, "observed_model": "gemini-4-neon"})
    result = _accept(root, _bind(root, conversation))
    assert result["controller"]["observed_model"] == "gemini-4-neon"
    assert result["controller"]["observed_effort"] == "unreported"


def test_non_gemini_observation_blocks_registration(controller_root):
    root = controller_root
    conversation = str(uuid4())
    atomic_write_json(runtime_dir(root) / "control/observations" / (conversation + ".json"), {
        "source": "native_hook", "root": str(root), "conversation_id": conversation, "observed_model": "claude-opus"})
    with pytest.raises(ValueError, match="Gemini"):
        _bind(root, conversation)


def test_native_start_script_uses_workflow_id_without_api_environment(controller_root, monkeypatch):
    root = controller_root
    conversation = str(uuid4())
    monkeypatch.chdir(root)
    for name in ("ANTIGRAVITY_LS_ADDRESS", "ANTIGRAVITY_CSRF_TOKEN", "ANTIGRAVITY_PROJECT_ID"):
        monkeypatch.delenv(name, raising=False)
    calls = []

    def cli_call(argv, **kwargs):
        assert kwargs["cwd"] == root and kwargs["shell"] is False
        request = json.loads(kwargs["input"])
        response = (controller.bind if argv[-1] == "bind" else controller.accept)(root, request)
        return SimpleNamespace(returncode=0, stdout=json.dumps(response))

    async def worker(prompt, **kwargs):
        calls.append(kwargs["type_name"])
        assert kwargs["model"] == "inherit" and kwargs["workspace"] == "inherit"
        return {key: value["const"] for key, value in kwargs["schema"]["properties"].items()}

    monkeypatch.setattr("subprocess.run", cli_call)
    _workflow(root, "native_start.py", worker, {"root": str(root)}, conversation)
    assert calls == list(controller.PROFILES)
    assert native.preflight(root, strict=True)["ready"]


def test_native_task_uses_fixed_custom_profile_and_actual_controller_receipt(controller_root, monkeypatch):
    root = controller_root
    accepted = _accept(root, _bind(root))["controller"]
    broker = Broker(root, transport=lambda *args: {"delivered": True})
    job = _job(root, broker.queue)
    delivery = broker.dispatch()[0]
    attempt_id = delivery["attempt_id"]
    calls = []

    async def worker(prompt, **kwargs):
        calls.append(kwargs["type_name"])
        return {"ok": True}

    monkeypatch.chdir(root)
    _workflow(root, "native_task.py", worker,
              {"lane": job.lane, "task_file": f"inbox/{job.task_id}/{attempt_id}/task.json"}, accepted["conversation_id"])
    assert calls == ["hyblock-research-worker"]
    result_dir = lane_dir(root, job.lane) / f"outbox/{job.task_id}/{attempt_id}"
    receipt = read_json(result_dir / "receipt.json")
    assert receipt["metadata"]["conversation_id"] == accepted["conversation_id"]
    assert receipt["metadata"]["result_sha256"] == file_hash(result_dir / "result.json")
    assert not (root / "outbox").exists()


def test_stop_prevents_binding_or_model_probe(controller_root):
    (controller_root / "STOP").write_text("user stop\n")
    with pytest.raises(ValueError, match="STOP"):
        _bind(controller_root)


def test_stop_between_native_probes_prevents_next_call_and_acceptance(controller_root, monkeypatch):
    root = controller_root
    conversation = str(uuid4())
    monkeypatch.chdir(root)
    calls = []

    def cli_call(argv, **kwargs):
        request = json.loads(kwargs["input"])
        assert argv[-1] == "bind"
        return SimpleNamespace(returncode=0, stdout=json.dumps(controller.bind(root, request)))

    async def worker(prompt, **kwargs):
        calls.append(kwargs["type_name"])
        (root / "STOP").write_text("user stop\n")
        return {key: value["const"] for key, value in kwargs["schema"]["properties"].items()}

    monkeypatch.setattr("subprocess.run", cli_call)
    with pytest.raises(RuntimeError, match="STOP_is_active"):
        _workflow(root, "native_start.py", worker, {"root": str(root)}, conversation)
    assert calls == [next(iter(controller.PROFILES))]
    assert queue_for(root).read_controller() is None


def test_stop_prevents_accepting_a_previously_started_probe(controller_root):
    prepared = _bind(controller_root)
    (controller_root / "STOP").write_text("user stop\n")
    with pytest.raises(ValueError, match="STOP"):
        _accept(controller_root, prepared)
    assert queue_for(controller_root).read_controller() is None


def test_startup_lock_covers_both_native_profile_calls(controller_root, monkeypatch):
    root = controller_root
    conversation = str(uuid4())
    monkeypatch.chdir(root)
    definitions = ast.parse((root / "workflows/native_start.py").read_text())
    definitions.body.pop()
    scope = {}
    exec(compile(definitions, "native_start.py", "exec"), scope)
    calls = []

    def cli_call(argv, **kwargs):
        request = json.loads(kwargs["input"])
        response = (controller.bind if argv[-1] == "bind" else controller.accept)(root, request)
        return SimpleNamespace(returncode=0, stdout=json.dumps(response))

    async def worker(prompt, **kwargs):
        with pytest.raises(RuntimeError, match="native_start_already_running"):
            with scope["_startup_lock"](root):
                pytest.fail("A simultaneous native workflow must not replace the active challenge")
        calls.append(kwargs["type_name"])
        return {key: value["const"] for key, value in kwargs["schema"]["properties"].items()}

    monkeypatch.setattr("subprocess.run", cli_call)
    _workflow(root, "native_start.py", worker, {"root": str(root)}, conversation)
    assert calls == list(controller.PROFILES)
    with scope["_startup_lock"](root):
        assert controller.readiness(root)["ready"]


def test_stop_prevents_dispatch_and_native_recovery_without_clearing_attempt(controller_root):
    root = controller_root
    _accept(root, _bind(root))
    broker = Broker(root, transport=lambda *args: pytest.fail("STOP must prevent native model messages"))
    job = _job(root, broker.queue)
    (root / "STOP").write_text("user stop\n")
    assert broker.dispatch() == []
    attempt = broker.queue.claim(job.task_id)
    broker._recovery(job, attempt)
    assert broker.queue.get_attempt(attempt.attempt_id).active
    assert not (runtime_dir(root) / f"recovery_requests/{attempt.attempt_id}.json").exists()


@pytest.mark.parametrize("claimed", [False, True])
def test_stop_takes_precedence_over_maintenance_and_missing_acceptance(controller_root, claimed):
    from lab.native import startup
    from lab.native.maintenance import maintenance_claim, maintenance_tick
    root = controller_root
    _accept(root, _bind(root))
    incident = maintenance_tick(root, {"state": "retrying", "error": "repair needed"},
                                transport=lambda *args: {"delivered": True})
    if claimed:
        assert maintenance_claim(root, incident["incident_id"])["claim_acquired"]
    (runtime_dir(root) / "control/acceptance.json").unlink()
    (root / "STOP").write_text("user stop\n")
    broker = Broker(root, transport=lambda *args: pytest.fail("STOP must prevent maintenance delivery"))
    assert broker.tick(publish=False)["state"] == "stopped"
    assert startup.supervise(root, once=True)["state"] == "paused"


def test_explicit_resume_allows_acceptance_repair_without_dispatching_unverified_work(controller_root):
    from lab.native.cli import execute, parser
    root = controller_root
    (root / "STOP").write_text("user stop\n")
    result = execute(root, parser().parse_args(["resume"]))
    assert result["state"] == "native_setup_required"
    assert not (root / "STOP").exists()
    assert not result["preflight"]["ready"]
    assert not queue_for(root).ready()


def test_recovery_uses_absolute_spool_and_backs_off_ambiguous_delivery(controller_root):
    root = controller_root
    _accept(root, _bind(root))
    calls = []

    def unavailable(conversation, prompt):
        calls.append(prompt)
        raise TimeoutError("ambiguous")

    broker = Broker(root, transport=unavailable)
    job = _job(root, broker.queue)
    attempt = broker.queue.claim(job.task_id)
    broker._recovery(job, attempt)
    broker._recovery(job, attempt)
    assert len(calls) == 1
    assert str(lane_dir(root, job.lane) / f"outbox/{job.task_id}/{attempt.attempt_id}/receipt.json") in calls[0]
    marker = read_json(runtime_dir(root) / f"recovery_requests/{attempt.attempt_id}.json")
    assert marker["state"] == "ambiguous"
    assert broker.queue.get_attempt(attempt.attempt_id).active


def test_claimed_maintenance_prevents_result_application_and_publication(controller_root, monkeypatch):
    from lab.native.maintenance import maintenance_claim, maintenance_tick
    root = controller_root
    _accept(root, _bind(root))
    incident = maintenance_tick(root, {"state": "retrying", "error": "bug"}, transport=lambda *args: {"delivered": True})
    assert maintenance_claim(root, incident["incident_id"])["claim_acquired"]
    broker = Broker(root, transport=lambda *args: pytest.fail("must not dispatch"))
    monkeypatch.setattr(broker, "collect", lambda: pytest.fail("must not collect during claimed repair"))
    monkeypatch.setattr(broker, "apply_ready", lambda: pytest.fail("must not apply during claimed repair"))
    result = broker.tick()
    assert result["state"] == "maintenance_required"
    assert result["applied"] == [] and result["publication"] is None


def test_only_owned_idle_stale_supervisor_is_restarted(controller_root, monkeypatch):
    root = controller_root
    snapshot = {"startup": {"process_verified": True, "record": {"pid": os.getpid() + 99999, "code_hash": "old"}},
        "service_observation": {"broker_process_verified": False}, "queue": {"active_lanes": {}}}
    monkeypatch.setattr(native, "runtime_status", lambda _root: snapshot)
    calls = []
    monkeypatch.setattr(controller.os, "kill", lambda *args: calls.append(args))
    assert controller.refresh_supervisor(root)["restart_requested"]
    assert len(calls) == 1
    snapshot["queue"]["active_lanes"] = {LANES[0]: "active"}
    assert not controller.refresh_supervisor(root)["restart_requested"]
    snapshot["queue"]["active_lanes"] = {}
    snapshot["startup"]["process_verified"] = False
    assert not controller.refresh_supervisor(root)["restart_requested"]
    assert len(calls) == 1
