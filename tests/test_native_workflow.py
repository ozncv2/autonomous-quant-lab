import ast
import asyncio
import hashlib
import json
import shutil
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _hash(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def native_lane(tmp_path, monkeypatch):
    lane = tmp_path / "lane"
    (lane / "workflows").mkdir(parents=True)
    for filename in ("native_task.py", "native_smoke.py"):
        shutil.copyfile(PROJECT_ROOT / "workflows" / filename, lane / "workflows" / filename)
    monkeypatch.chdir(lane)
    payload = {
        "prompt": "Ölçüm sonuçlarını verilen şemayla değerlendir. PRIVATE_INPUT",
        "output_schema": {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"], "additionalProperties": False},
        "hashes": {"context": "a" * 64, "policy": "b" * 64},
        "kind": "analysis",
        "role": "analysis-carbon",
    }
    packet = {
        "task_id": "task-1",
        "attempt_id": "attempt-1",
        "lease_token": "private-lease-token",
        "payload_hash": _hash(payload),
        "workflow_sha256": hashlib.sha256((lane / "workflows" / "native_task.py").read_bytes()).hexdigest(),
        "payload": payload,
    }
    relative = "inbox/task-1/attempt-1/task.json"
    _write(lane / relative, packet)
    return lane, relative, packet


def _execute(lane, worker, workflow_args=None, filename="native_task.py"):
    logs = []
    phases = []
    source = (lane / "workflows" / filename).read_text(encoding="utf-8")
    code = compile(source, filename, "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    namespace = {
        "args": workflow_args or {},
        "agent": worker,
        "phase": lambda name: phases.append(name),
        "log": lambda *values: logs.append(values),
        "CONVERSATION_ID": "real-native-conversation",
        "STEP_INDEX": 7,
        "WORKSPACES": [str(lane)],
    }
    asyncio.run(eval(code, namespace))
    return logs, phases


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_native_task_forwards_exact_packet_and_records_terminal_result(native_lane):
    lane, relative, packet = native_lane
    calls = []

    async def worker(prompt, **kwargs):
        calls.append((prompt, kwargs))
        return {"answer": "PRIVATE_OUTPUT"}

    logs, phases = _execute(lane, worker, {"task_file": relative})
    output_dir = lane / "outbox/task-1/attempt-1"
    result = _read(output_dir / "result.json")
    receipt = _read(output_dir / "receipt.json")
    assert calls == [(packet["payload"]["prompt"], {
        "schema": packet["payload"]["output_schema"],
        "role": "Native task-1",
        "type_name": "self",
        "workspace": "inherit",
        "model": "inherit",
    })]
    assert result == {
        "task_id": "task-1", "attempt_id": "attempt-1", "payload_hash": packet["payload_hash"],
        "hashes": packet["payload"]["hashes"], "output": {"answer": "PRIVATE_OUTPUT"},
    }
    assert receipt == {
        "source": "workflow_return", "task_id": "task-1", "attempt_id": "attempt-1",
        "payload_hash": packet["payload_hash"], "terminal_state": "completed",
        "workflow_sha256": packet["workflow_sha256"],
        "metadata": {
            "result_sha256": hashlib.sha256((output_dir / "result.json").read_bytes()).hexdigest(),
            "conversation_id": "real-native-conversation",
        },
    }
    assert phases == ["Native task"]
    assert not (output_dir / "running.lock").exists()
    assert "PRIVATE_INPUT" not in repr(logs)
    assert "PRIVATE_OUTPUT" not in repr(logs)
    assert packet["lease_token"] not in repr(logs)


def test_current_pointer_is_supported_without_parent_trajectory(native_lane):
    lane, relative, packet = native_lane
    _write(lane / "inbox/current.json", {"task_file": relative})

    async def worker(prompt, **kwargs):
        return {"answer": "ok"}

    _execute(lane, worker)
    assert _read(lane / "outbox/task-1/attempt-1/receipt.json")["terminal_state"] == "completed"


def test_missing_pointer_does_not_guess_a_task(native_lane):
    lane, relative, packet = native_lane

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(FileNotFoundError):
        _execute(lane, worker)


@pytest.mark.parametrize("task_file", ["../task.json", "/tmp/task.json", "C:\\secret\\task.json", "inbox/../task.json", "inbox//task-1/attempt-1/task.json"])
def test_path_escape_is_rejected_before_worker(native_lane, task_file):
    lane, relative, packet = native_lane

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match="path_outside_lane"):
        _execute(lane, worker, {"task_file": task_file})
    assert not (lane / "outbox").exists()


def test_symlink_input_is_rejected(native_lane, tmp_path):
    lane, relative, packet = native_lane
    task_file = lane / relative
    moved = tmp_path / "outside.json"
    task_file.rename(moved)
    task_file.symlink_to(moved)

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match="symlink_in_lane_path"):
        _execute(lane, worker, {"task_file": relative})


@pytest.mark.parametrize("mutation, error", [
    ("payload", "payload_hash_mismatch"),
    ("workflow", "workflow_hash_mismatch"),
    ("identity", "task_path_identity_mismatch"),
])
def test_tampered_task_is_rejected_before_worker(native_lane, mutation, error):
    lane, relative, packet = native_lane
    if mutation == "payload":
        packet["payload"]["prompt"] += " changed"
    elif mutation == "workflow":
        packet["workflow_sha256"] = "0" * 64
    else:
        packet["attempt_id"] = "different-attempt"
    _write(lane / relative, packet)

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match=error):
        _execute(lane, worker, {"task_file": relative})


def test_duplicate_json_keys_are_rejected(native_lane):
    lane, relative, packet = native_lane
    path = lane / relative
    path.write_text(path.read_text(encoding="utf-8").replace('"task_id": "task-1"', '"task_id": "task-1", "task_id": "task-1"'), encoding="utf-8")

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match="duplicate_json_key"):
        _execute(lane, worker, {"task_file": relative})


def test_completed_attempt_replay_does_not_call_model(native_lane):
    lane, relative, packet = native_lane
    calls = []

    async def worker(*args, **kwargs):
        calls.append(True)
        return {"answer": "ok"}

    _execute(lane, worker, {"task_file": relative})
    logs, phases = _execute(lane, worker, {"task_file": relative})
    assert calls == [True]
    assert phases == []
    assert logs[0][0] == "native_task_replayed"


def test_modified_completed_result_does_not_get_reused_or_rerun(native_lane):
    lane, relative, packet = native_lane

    async def worker(*args, **kwargs):
        return {"answer": "ok"}

    _execute(lane, worker, {"task_file": relative})
    result_file = lane / "outbox/task-1/attempt-1/result.json"
    result = _read(result_file)
    result["output"]["answer"] = "modified"
    _write(result_file, result)

    async def forbidden(*args, **kwargs):
        pytest.fail("worker must not restart")

    with pytest.raises(RuntimeError, match="existing_result_integrity_mismatch"):
        _execute(lane, forbidden, {"task_file": relative})


def test_partial_output_requires_native_recovery(native_lane):
    lane, relative, packet = native_lane
    _write(lane / "outbox/task-1/attempt-1/result.json", {"partial": True})

    async def worker(*args, **kwargs):
        pytest.fail("worker must not restart")

    with pytest.raises(RuntimeError, match="partial_output_requires_native_recovery"):
        _execute(lane, worker, {"task_file": relative})
    assert not (lane / "outbox/task-1/attempt-1/receipt.json").exists()


@pytest.mark.parametrize("exception", [TimeoutError("PRIVATE_NATIVE_ERROR"), asyncio.CancelledError("PRIVATE_NATIVE_ERROR")])
def test_interrupted_native_await_does_not_fabricate_terminal_receipt(native_lane, exception):
    lane, relative, packet = native_lane
    calls = []

    async def worker(*args, **kwargs):
        calls.append(True)
        raise exception

    expected = asyncio.CancelledError if isinstance(exception, asyncio.CancelledError) else RuntimeError
    with pytest.raises(expected, match="native_task_incomplete") as caught:
        _execute(lane, worker, {"task_file": relative})
    output_dir = lane / "outbox/task-1/attempt-1"
    assert "PRIVATE_NATIVE_ERROR" not in str(caught.value)
    assert not (output_dir / "receipt.json").exists()
    assert not (output_dir / "result.json").exists()
    assert (output_dir / "running.lock").exists()
    error = _read(output_dir / "error.json")
    assert error["source"] == "workflow_error"
    assert error["native_return_observed"] is False
    assert "PRIVATE_NATIVE_ERROR" not in repr(error)
    with pytest.raises(RuntimeError, match="native_attempt_unresolved"):
        _execute(lane, worker, {"task_file": relative})
    assert calls == [True]


def test_nonfinite_output_records_known_terminal_failure(native_lane):
    lane, relative, packet = native_lane
    calls = []

    async def worker(*args, **kwargs):
        calls.append(True)
        return {"answer": float("nan")}

    with pytest.raises(RuntimeError, match="native_task_incomplete"):
        _execute(lane, worker, {"task_file": relative})
    output_dir = lane / "outbox/task-1/attempt-1"
    assert _read(output_dir / "receipt.json")["terminal_state"] == "failed"
    assert not (output_dir / "running.lock").exists()
    _execute(lane, worker, {"task_file": relative})
    assert calls == [True]


def test_output_symlink_is_rejected_before_native_work(native_lane, tmp_path):
    lane, relative, packet = native_lane
    outside = tmp_path / "outside"
    outside.mkdir()
    (lane / "outbox").symlink_to(outside, target_is_directory=True)

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match="symlink_in_lane_path"):
        _execute(lane, worker, {"task_file": relative})
    assert list(outside.iterdir()) == []


def test_native_smoke_proves_only_workflow_return(native_lane):
    lane, relative, packet = native_lane
    calls = []

    async def worker(prompt, **kwargs):
        calls.append(kwargs)
        return {"ready": True, "nonce": kwargs["schema"]["properties"]["nonce"]["const"]}

    logs, phases = _execute(lane, worker, filename="native_smoke.py")
    receipt = _read(lane / "outbox/native_smoke.json")
    assert receipt["source"] == "workflow_return"
    assert receipt["terminal_state"] == "completed"
    assert receipt["conversation_id"] == "real-native-conversation"
    assert receipt["model_verified"] is False
    assert receipt["permissions_verified"] is False
    assert calls[0]["type_name"] == "self"
    assert calls[0]["model"] == "inherit"
    assert phases == ["Native smoke"]
    assert len(logs) == 1


def test_native_task_inlines_local_schema_refs_for_finish_tool(native_lane):
    lane, relative, packet = native_lane
    packet["payload"]["output_schema"] = {
        "$defs": {
            "Item": {
                "type": "object",
                "properties": {"label": {"type": "string"}},
                "required": ["label"],
                "additionalProperties": False,
            }
        },
        "type": "object",
        "properties": {"item": {"$ref": "#/$defs/Item"}},
        "required": ["item"],
        "additionalProperties": False,
    }
    packet["payload_hash"] = _hash(packet["payload"])
    _write(lane / relative, packet)
    seen_schemas = []

    async def worker(prompt, **kwargs):
        seen_schemas.append(kwargs["schema"])
        return {"item": {"label": "ok"}}

    _execute(lane, worker, {"task_file": relative})
    assert len(seen_schemas) == 1
    assert "$defs" not in seen_schemas[0]
    assert "$ref" not in json.dumps(seen_schemas[0])
    assert seen_schemas[0]["properties"]["item"]["properties"]["label"] == {"type": "string"}


def test_native_cli_emit_falls_back_to_ascii_json_on_restricted_console(monkeypatch):
    import io
    from lab.native import cli

    class Cp1254Stdout:
        def __init__(self):
            self.buffer = io.StringIO()

        def write(self, text):
            text.encode("cp1254")
            return self.buffer.write(text)

        def flush(self):
            return None

    fake = Cp1254Stdout()
    monkeypatch.setattr(cli.sys, "stdout", fake)
    cli._emit({"text": "minus \u2212 sign"})
    assert json.loads(fake.buffer.getvalue()) == {"text": "minus \u2212 sign"}


def test_native_task_executes_multi_turn_persistent_worker_and_records_receipt(native_lane):
    lane, relative, packet = native_lane
    packet["payload"]["prompt"] = "STANDING_PRIVATE"
    packet["payload"]["prompt_turns"] = {
        "standing": "STANDING_PRIVATE",
        "turns": [
            "PART_1_PRIVATE_PAYLOAD",
            "PART_2_PRIVATE_PAYLOAD",
            "FINAL_PART_3_PRIVATE_PAYLOAD",
        ],
    }
    packet["payload_hash"] = _hash(packet["payload"])
    _write(lane / relative, packet)

    init_calls = []
    turn_calls = []

    class PersistentAgent:
        def __call__(self, standing, **kwargs):
            init_calls.append((standing, kwargs))

            async def run_turn(prompt, schema):
                turn_calls.append((prompt, schema))
                if len(turn_calls) < 3:
                    return {"received_part": len(turn_calls), "ready": True}
                return {"answer": "MULTI_TURN_PRIVATE_OUTPUT"}

            return run_turn

    logs, phases = _execute(lane, PersistentAgent(), {"task_file": relative})
    output_dir = lane / "outbox/task-1/attempt-1"
    result = _read(output_dir / "result.json")
    receipt = _read(output_dir / "receipt.json")
    assert init_calls == [("STANDING_PRIVATE", {
        "role": "Native task-1",
        "type_name": "self",
        "workspace": "inherit",
        "model": "inherit",
    })]
    assert [prompt for prompt, _ in turn_calls] == [
        "PART_1_PRIVATE_PAYLOAD",
        "PART_2_PRIVATE_PAYLOAD",
        "FINAL_PART_3_PRIVATE_PAYLOAD",
    ]
    assert turn_calls[0][1]["properties"]["received_part"]["const"] == 1
    assert turn_calls[1][1]["properties"]["received_part"]["const"] == 2
    assert turn_calls[2][1] == packet["payload"]["output_schema"]
    assert result["output"] == {"answer": "MULTI_TURN_PRIVATE_OUTPUT"}
    assert receipt["terminal_state"] == "completed"
    assert phases == ["Native task"]
    assert not (output_dir / "running.lock").exists()
    assert "PRIVATE" not in repr(logs)


def test_native_task_rejects_oversized_prompt_before_worker(native_lane):
    lane, relative, packet = native_lane
    packet["payload"]["prompt"] = "x" * 180_000
    packet["payload_hash"] = _hash(packet["payload"])
    _write(lane / relative, packet)

    async def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match="prompt_exceeds_native_limit"):
        _execute(lane, worker, {"task_file": relative})
    assert not (lane / "outbox").exists()


def test_native_task_rejects_oversized_multi_turn_first_turn_before_worker(native_lane):
    lane, relative, packet = native_lane
    packet["payload"]["prompt"] = "standing"
    packet["payload"]["prompt_turns"] = {
        "standing": "s" * 10_000,
        "turns": ["a" * 170_000, "b" * 100],
    }
    packet["payload_hash"] = _hash(packet["payload"])
    _write(lane / relative, packet)

    def worker(*args, **kwargs):
        pytest.fail("worker must not start")

    with pytest.raises(ValueError, match="prompt_turn_exceeds_native_limit"):
        _execute(lane, worker, {"task_file": relative})
    assert not (lane / "outbox").exists()


def test_native_task_fails_when_multi_turn_ack_mismatches(native_lane):
    lane, relative, packet = native_lane
    packet["payload"]["prompt"] = "standing"
    packet["payload"]["prompt_turns"] = {
        "standing": "standing",
        "turns": ["part1", "part2"],
    }
    packet["payload_hash"] = _hash(packet["payload"])
    _write(lane / relative, packet)

    calls = []

    class BadAckAgent:
        def __call__(self, standing, **kwargs):
            async def run_turn(prompt, schema):
                calls.append(prompt)
                return {"received_part": 99, "ready": False}

            return run_turn

    with pytest.raises(RuntimeError, match="native_task_incomplete"):
        _execute(lane, BadAckAgent(), {"task_file": relative})
    assert calls == ["part1"]
    assert not (lane / "outbox/task-1/attempt-1/receipt.json").exists()
