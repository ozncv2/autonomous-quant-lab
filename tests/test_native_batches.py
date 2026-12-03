import ast
import asyncio
import json
from pathlib import Path
import time
from uuid import uuid4

import pytest

from lab.native import bootstrap, controller, maintenance
from lab.native.broker import Broker
from lab.native.contracts import BatchReceipt, LANES, TerminalEvidence
from lab.native.queue import ConflictError, NotReadyError
from lab.native.settings import digest, file_hash, lane_dir, llm_parallelism, runtime_dir, source_identity
from lab.policy import load_evaluation_policy
from lab.native.status import render_native_status
from lab.native.tasks import enqueue, queue_for
from lab.paths import paths_for
from lab.store import atomic_write_json, read_json
from test_native_controller import _accept, _bind, controller_root
from test_native_bootstrap import bootstrap_root


def _enable_parallel(root: Path, width: int = 2) -> None:
    path = root / "config/native.toml"
    text = path.read_text(encoding="utf-8")
    if "llm_parallelism =" in text:
        lines = [f"llm_parallelism = {width}" if line.strip().startswith("llm_parallelism =") else line
                 for line in text.splitlines()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        path.write_text(text.replace("[runtime]\n", f"[runtime]\nllm_parallelism = {width}\n", 1), encoding="utf-8")


def _ready_controller(root: Path, width: int = 2):
    _enable_parallel(root, width)
    controller.prepare(root)
    prepared = _bind(root)
    _accept(root, prepared)
    return prepared["challenge"]["conversation_id"]


def _enqueue_pair(root: Path, queue, *, kind="idea", round_id="round-000001", hid=None, candidate_id=None, multi_turn=False):
    lanes = ("audit-carbon", "audit-neon") if kind == "audit" else ("analysis-carbon", "analysis-neon")
    jobs = []
    policy_id = load_evaluation_policy(root).policy_id
    for lane in lanes:
        ctx = {"lane": lane, "round_id": round_id, "hid": hid}
        hashes = {
            "source_hash": source_identity(root)["source_hash"],
            "policy_id": policy_id,
            "context_sha256": digest(ctx),
            "workflow_sha256": file_hash(root / "workflows/native_task.py"),
            "worker_profile_sha256": file_hash(root / ".agents/agents/hyblock-research-worker.md"),
        }
        if candidate_id:
            hashes["candidate_id"] = candidate_id
        payload = {
            "kind": kind,
            "role": "audit" if kind == "audit" else "analysis",
            "prompt": f"Execute {kind} on {lane} safely.",
            "output_schema": {"type": "object", "properties": {"outcome": {"type": "string"}, "rationale": {"type": "string"}},
                              "required": ["outcome", "rationale"], "additionalProperties": False},
            "hashes": hashes,
            "context": ctx,
            "round_id": round_id,
            "hid": hid,
        }
        if multi_turn:
            payload["prompt_turns"] = {
                "standing": f"Standing instructions for {lane} T\u00fcrk\u00e7e \u015f\u0131\u011f.",
                "turns": [
                    f"Part 1/2 for {lane} \u00f6\u011f\u00fc\u00e7.",
                    f"Part 2/2 final for {lane}.",
                ],
            }
        key = f"{kind}:{round_id or hid}:{lane}"
        jobs.append(queue.enqueue(kind, payload, lane, key))
    return jobs


async def _real_parallel(items, fn):
    tasks = [asyncio.create_task(fn(item)) for item in items]
    try:
        return await asyncio.gather(*tasks)
    except BaseException:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise


def _run_workflow(root: Path, agent_fn, args: dict, conversation_id: str, monkeypatch, use_parallel=True):
    monkeypatch.chdir(root)
    logs = []
    phases = []
    source = (root / "workflows/native_task.py").read_text(encoding="utf-8")
    code = compile(source, "native_task.py", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    scope = {
        "args": args,
        "agent": agent_fn,
        "phase": lambda name: phases.append(name),
        "log": lambda *values: logs.append(values),
        "CONVERSATION_ID": conversation_id,
        "WORKSPACES": [str(root)],
    }
    if use_parallel:
        scope["parallel"] = _real_parallel
    asyncio.run(eval(code, scope))
    return logs, phases


def _extract_args(prompt: str) -> dict:
    marker = "args="
    start = prompt.index(marker) + len(marker)
    decoder = json.JSONDecoder()
    value, _ = decoder.raw_decode(prompt, start)
    return value


def test_atomic_batch_claim_rollback_and_single_active_guard(controller_root):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue)
    other = _enqueue_pair(controller_root, queue, round_id="round-000002")
    ctrl = queue.read_controller()
    source_hash = source_identity(controller_root)["source_hash"]
    wf_hash = file_hash(controller_root / "workflows/native_task.py")
    acc_sha = ctrl.metadata["acceptance_sha256"]

    with pytest.raises(ConflictError):
        queue.claim_batch(
            [jobs[0].task_id, other[1].task_id],
            pair_kind="idea",
            group_key="round-000001",
            source_hash=source_hash,
            workflow_sha256=wf_hash,
            acceptance_sha256=acc_sha,
        )
    assert queue.active_batch() is None
    assert queue.get(jobs[0].task_id).state == "READY"
    assert queue.get(other[1].task_id).state == "READY"

    queue.defer(jobs[1].task_id, "FAILED", "unavailable")
    with pytest.raises(NotReadyError):
        queue.claim_batch(
            [jobs[0].task_id, jobs[1].task_id],
            pair_kind="idea",
            group_key="round-000001",
            source_hash=source_hash,
            workflow_sha256=wf_hash,
            acceptance_sha256=acc_sha,
        )
    assert queue.active_batch() is None
    assert queue.get(jobs[0].task_id).state == "READY"

    batch, attempts = queue.claim_batch(
        [other[0].task_id, other[1].task_id],
        pair_kind="idea",
        group_key="round-000002",
        source_hash=source_hash,
        workflow_sha256=wf_hash,
        acceptance_sha256=acc_sha,
    )
    assert batch.state == "RESERVED"
    assert batch.active is True
    assert len(attempts) == 2
    assert queue.ready() == []
    with pytest.raises(NotReadyError):
        queue.claim(jobs[0].task_id)
    with pytest.raises(NotReadyError):
        queue.claim_batch(
            [jobs[0].task_id],
            pair_kind="idea",
            group_key="round-000001",
            source_hash=source_hash,
            workflow_sha256=wf_hash,
            acceptance_sha256=acc_sha,
        )


def test_unsent_reservation_recovers_cleanly_while_post_intent_failure_reconciles(controller_root):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue)
    ctrl = queue.read_controller()
    batch, _ = queue.claim_batch(
        [jobs[0].task_id, jobs[1].task_id],
        pair_kind="idea",
        group_key="round-000001",
        source_hash=source_identity(controller_root)["source_hash"],
        workflow_sha256=file_hash(controller_root / "workflows/native_task.py"),
        acceptance_sha256=ctrl.metadata["acceptance_sha256"],
    )

    transport_calls = []
    broker = Broker(controller_root, transport=lambda conv, prompt: transport_calls.append((conv, prompt)) or {"delivered": True})
    events = broker.collect()
    assert any(item.get("outcome") == "aborted_unsent" for item in events)
    assert queue.get_batch(batch.batch_id).state == "ABORTED_UNSENT"
    assert queue.active_batch() is None
    assert queue.get(jobs[0].task_id).state == "READY"
    assert queue.get(jobs[1].task_id).state == "READY"
    assert not transport_calls

    def fail_transport(conv, prompt):
        transport_calls.append((conv, prompt))
        raise RuntimeError("transport timeout after send")

    broker2 = Broker(controller_root, transport=fail_transport)
    deliveries = broker2.dispatch()
    assert len(transport_calls) == 1
    assert deliveries[0]["outcome"] == "reconciling"
    active = queue.active_batch()
    assert active is not None and active.state == "RECONCILING"
    with pytest.raises(ConflictError):
        queue.abort_batch_unsent(active.batch_id, "must not abort after intent")
    assert broker2.dispatch() == []
    assert len(transport_calls) == 1


def test_stop_before_send_intent_aborts_unsent(controller_root, monkeypatch):
    _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    _enqueue_pair(controller_root, queue)
    transport_calls = []
    broker = Broker(controller_root, transport=lambda c, p: transport_calls.append((c, p)) or {"delivered": True})

    original_safe_dir = broker._safe_batch_dir

    def write_stop_before_intent(batch_id):
        result = original_safe_dir(batch_id)
        paths_for(controller_root).stop.write_text("STOP", encoding="utf-8")
        return result

    monkeypatch.setattr(broker, "_safe_batch_dir", write_stop_before_intent)
    events = broker.dispatch()
    assert events[0]["outcome"] == "aborted_unsent"
    assert not transport_calls
    assert queue.active_batch() is None


def test_parallel_overlap_reverse_completion_and_canonical_ordinal_apply(controller_root, monkeypatch):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue)
    dispatched_args = []

    def capture_transport(conv, prompt):
        assert conv == cid
        dispatched_args.append(_extract_args(prompt))
        return {"delivered": True}

    broker = Broker(controller_root, transport=capture_transport)
    deliveries = broker.dispatch()
    assert len(deliveries) == 1
    batch_id = deliveries[0]["batch_id"]
    assert len(dispatched_args) == 1
    assert "batch_file" in dispatched_args[0]

    started = set()
    peak_concurrent = 0
    in_flight = 0
    both_started = asyncio.Event()
    release_first = asyncio.Event()
    sibling_finished_midway = False

    async def fake_agent(prompt, **kwargs):
        nonlocal peak_concurrent, in_flight, sibling_finished_midway
        role = kwargs["role"]
        in_flight += 1
        peak_concurrent = max(peak_concurrent, in_flight)
        started.add(role)
        if len(started) == 2:
            both_started.set()
        await asyncio.wait_for(both_started.wait(), timeout=2)
        if role == f"Native {jobs[1].task_id}":
            in_flight -= 1
            release_first.set()
            return {"outcome": "no_candidate", "rationale": "Analysis neon finished first with no executable candidate edge."}
        await asyncio.wait_for(release_first.wait(), timeout=2)
        await asyncio.sleep(0.05)
        members = queue.batch_members(batch_id)
        second_outbox = lane_dir(controller_root, members[1]["lane"]) / "outbox" / members[1]["task_id"] / members[1]["attempt_id"]
        sibling_finished_midway = (second_outbox / "receipt.json").is_file()
        broker.collect()
        assert queue.get(jobs[1].task_id).state == "RESULT_READY"
        assert queue.next_result() is None
        assert queue.active_batch() is not None
        in_flight -= 1
        return {"outcome": "no_candidate", "rationale": "Analysis carbon finished second with no executable candidate edge."}

    _run_workflow(controller_root, fake_agent, dispatched_args[0], cid, monkeypatch)
    assert peak_concurrent == 2
    assert sibling_finished_midway is True

    events = broker.collect()
    assert any(item.get("outcome") == "batch_closed" for item in events)
    assert queue.active_batch() is None
    assert queue.get_batch(batch_id).state == "CLOSED"

    first_ready = queue.next_result()
    assert first_ready is not None and first_ready.task_id == jobs[0].task_id
    queue.mark_applied(first_ready.task_id, {"outcome": "recorded"})
    second_ready = queue.next_result()
    assert second_ready is not None and second_ready.task_id == jobs[1].task_id


def test_single_child_exception_does_not_cancel_sibling_and_preserves_output(controller_root, monkeypatch):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue)
    prompts = []
    broker = Broker(controller_root, transport=lambda c, p: prompts.append(p) or {"delivered": True})
    deliveries = broker.dispatch()
    batch_id = deliveries[0]["batch_id"]
    args = _extract_args(prompts[0])

    async def failing_first_agent(prompt, **kwargs):
        if kwargs["role"] == f"Native {jobs[0].task_id}":
            raise RuntimeError("transient_native_error")
        await asyncio.sleep(0.05)
        return {"outcome": "no_candidate", "rationale": "Sibling analysis neon completed independently without cancellation."}

    with pytest.raises(RuntimeError, match="native_batch_incomplete"):
        _run_workflow(controller_root, failing_first_agent, args, cid, monkeypatch)

    members = queue.batch_members(batch_id)
    out0 = lane_dir(controller_root, members[0]["lane"]) / "outbox" / members[0]["task_id"] / members[0]["attempt_id"]
    out1 = lane_dir(controller_root, members[1]["lane"]) / "outbox" / members[1]["task_id"] / members[1]["attempt_id"]
    assert (out0 / "error.json").is_file()
    assert not (out0 / "receipt.json").exists()
    assert (out0 / "running.lock").is_file()
    assert (out1 / "result.json").is_file()
    assert (out1 / "receipt.json").is_file()
    assert not (runtime_dir(controller_root) / "batches" / batch_id / "batch_receipt.json").exists()

    broker.collect()
    assert queue.get(jobs[1].task_id).state == "RESULT_READY"
    assert queue.get(jobs[0].task_id).state == "WAITING_NATIVE_TERMINATION"
    assert queue.next_result() is None
    assert queue.active_batch().state == "RECONCILING"
    assert len(prompts) == 2

    broker.collect()
    assert len(prompts) == 2


def test_cancelled_error_propagates_and_does_not_fabricate_terminal_receipt(controller_root, monkeypatch):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue)
    prompts = []
    broker = Broker(controller_root, transport=lambda c, p: prompts.append(p) or {"delivered": True})
    deliveries = broker.dispatch()
    batch_id = deliveries[0]["batch_id"]
    args = _extract_args(prompts[0])

    async def cancelling_agent(prompt, **kwargs):
        if kwargs["role"] == f"Native {jobs[0].task_id}":
            raise asyncio.CancelledError()
        await asyncio.sleep(5)
        return {"outcome": "no_candidate", "rationale": "Unreachable sibling analysis result after cancellation."}

    with pytest.raises(asyncio.CancelledError):
        _run_workflow(controller_root, cancelling_agent, args, cid, monkeypatch)

    members = queue.batch_members(batch_id)
    out0 = lane_dir(controller_root, members[0]["lane"]) / "outbox" / members[0]["task_id"] / members[0]["attempt_id"]
    assert read_json(out0 / "error.json")["cancelled_observed"] is True
    assert not (out0 / "receipt.json").exists()
    assert (out0 / "running.lock").is_file()
    assert not (runtime_dir(controller_root) / "batches" / batch_id / "batch_receipt.json").exists()


def test_open_batch_with_zero_active_children_blocks_all_busy_readers(controller_root, monkeypatch):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue)
    prompts = []
    broker = Broker(controller_root, transport=lambda c, p: prompts.append(p) or {"delivered": True})
    deliveries = broker.dispatch()
    batch_id = deliveries[0]["batch_id"]
    args = _extract_args(prompts[0])

    async def ok_agent(prompt, **kwargs):
        lane = "analysis-carbon" if kwargs["role"] == f"Native {jobs[0].task_id}" else "analysis-neon"
        return {"outcome": "no_candidate", "rationale": f"Independent analysis completed cleanly for {lane}."}

    _run_workflow(controller_root, ok_agent, args, cid, monkeypatch)
    batch_receipt_path = runtime_dir(controller_root) / "batches" / batch_id / "batch_receipt.json"
    saved_receipt = read_json(batch_receipt_path)
    batch_receipt_path.unlink()

    events = broker.collect()
    assert any(item.get("outcome") == "batch_missing_final_receipt" for item in events)
    assert queue.status()["active_lanes"] == {}
    assert queue.status()["active_batch"]["batch_id"] == batch_id
    assert queue.status()["controller_busy"] is True
    assert (runtime_dir(controller_root) / "batches" / batch_id / "recovered_manifest.json").is_file()
    assert read_json(runtime_dir(controller_root) / "batches" / batch_id / "recovered_manifest.json")["source"] == "broker_reconstruction"

    rstatus = bootstrap.runtime_status(controller_root)
    assert rstatus["queue"]["active_lanes"] == {}
    assert rstatus["queue"]["active_batch"]["batch_id"] == batch_id
    assert rstatus["queue"]["controller_busy"] is True
    with pytest.raises(ValueError, match="open native batches"):
        bootstrap._assert_idle(controller_root)
    assert maintenance._research_busy(controller_root) is True
    with pytest.raises(ValueError, match="open native batches"):
        _bind(controller_root)
    with pytest.raises(ConflictError):
        queue.register_controller(queue.read_controller().model_copy(update={"conversation_id": str(uuid4())}))
    assert controller.refresh_supervisor(controller_root)["restart_requested"] is False
    assert batch_id in render_native_status(controller_root)

    tampered = dict(saved_receipt)
    tampered["invocation_nonce"] = "wrong-nonce"
    atomic_write_json(batch_receipt_path, tampered)
    rej = broker.collect()
    assert any(item.get("outcome") == "batch_receipt_rejected" for item in rej)
    assert queue.active_batch() is not None

    reconciled = dict(saved_receipt)
    reconciled["source"] = "native_metadata"
    atomic_write_json(batch_receipt_path, reconciled)
    closed = broker.collect()
    assert any(item.get("outcome") == "batch_closed" for item in closed)
    assert queue.active_batch() is None
    assert maintenance._research_busy(controller_root) is False
    bootstrap._assert_idle(controller_root)
    assert queue.close_batch(batch_id, reconciled).state == "CLOSED"
    with pytest.raises(ConflictError):
        queue.close_batch(batch_id, {**reconciled, "metadata": {"conversation_id": cid, "other": 1}})


def test_lease_expiry_race_retires_disk_only_child_while_preserving_db_accepted_sibling(controller_root, monkeypatch):
    cid = _ready_controller(controller_root, 2)
    now = [1_700_000_000.0]
    queue = queue_for(controller_root)
    queue.clock = lambda: now[0]
    jobs = _enqueue_pair(controller_root, queue)
    prompts = []
    broker = Broker(controller_root, transport=lambda c, p: prompts.append(p) or {"delivered": True})
    broker.queue = queue
    deliveries = broker.dispatch()
    batch_id = deliveries[0]["batch_id"]
    args = _extract_args(prompts[0])

    async def slow_second_agent(prompt, **kwargs):
        if kwargs["role"] == f"Native {jobs[0].task_id}":
            return {"outcome": "no_candidate", "rationale": "Analysis carbon accepted early before sibling lease expiry."}
        await asyncio.sleep(0.05)
        broker.collect()
        assert queue.get(jobs[0].task_id).state == "RESULT_READY"
        now[0] += 100_000.0
        return {"outcome": "no_candidate", "rationale": "Analysis neon finished on disk after lease expiration."}

    _run_workflow(controller_root, slow_second_agent, args, cid, monkeypatch)
    events = broker.collect()
    assert any(item.get("outcome") == "late_result_retired" and item.get("task_id") == jobs[1].task_id for item in events)
    assert queue.get(jobs[0].task_id).state == "RESULT_READY"
    assert queue.get(jobs[1].task_id).state == "WAITING_QUOTA"
    members = queue.batch_members(batch_id)
    out1 = lane_dir(controller_root, members[1]["lane"]) / "outbox" / members[1]["task_id"] / members[1]["attempt_id"]
    assert (out1 / "result.json").is_file()
    assert (out1 / "receipt.json").is_file()
    assert queue.active_batch() is None


def test_multi_turn_unicode_batch_and_width_one_fallback(controller_root, monkeypatch):
    cid = _ready_controller(controller_root, 2)
    queue = queue_for(controller_root)
    jobs = _enqueue_pair(controller_root, queue, multi_turn=True)
    prompts = []
    broker = Broker(controller_root, transport=lambda c, p: prompts.append(p) or {"delivered": True})
    deliveries = broker.dispatch()
    args = _extract_args(prompts[0])

    seen_prompts = {}

    def multi_turn_agent(standing, **kwargs):
        role = kwargs["role"]
        seen_prompts[role] = [standing]

        async def turn(chunk, schema):
            seen_prompts[role].append(chunk)
            if "received_part" in schema.get("properties", {}):
                return {"received_part": schema["properties"]["received_part"]["const"], "ready": True}
            lane = "analysis-carbon" if role == f"Native {jobs[0].task_id}" else "analysis-neon"
            return {"outcome": "no_candidate", "rationale": f"Unicode T\u00fcrk\u00e7e \u00e7\u011f\u0131\u00f6\u015f\u00fc multi-turn output for {lane}."}

        return turn

    _run_workflow(controller_root, multi_turn_agent, args, cid, monkeypatch)
    broker.collect()
    assert queue.active_batch() is None
    assert len(seen_prompts) == 2
    assert all("T\u00fcrk\u00e7e" in parts[0] and len(parts) == 3 for parts in seen_prompts.values())

    _enable_parallel(controller_root, 1)
    assert llm_parallelism(controller_root) == 1
    controller.prepare(controller_root)
    prep2 = _bind(controller_root, cid)
    _accept(controller_root, prep2)
    _enqueue_pair(controller_root, queue, round_id="round-000002")
    serial_prompts = []
    broker_serial = Broker(controller_root, transport=lambda c, p: serial_prompts.append(p) or {"delivered": True})
    serial_deliveries = broker_serial.dispatch()
    assert len(serial_deliveries) == 1
    assert "task_id" in serial_deliveries[0]
    assert "batch_file" not in serial_prompts[0]
