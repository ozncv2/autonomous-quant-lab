import hashlib
import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath


def _canonical_bytes(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _digest(value):
    return hashlib.sha256(value).hexdigest()


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("nonfinite_json_number")


def _read_json(path):
    with path.open("r", encoding="utf-8") as stream:
        return json.load(
            stream, object_pairs_hook=_unique_object, parse_constant=_reject_constant
        )


def _lane_path(root, value):
    if not isinstance(value, str) or not value or "\x00" in value:
        raise ValueError("invalid_relative_path")
    normalized = value.replace("\\", "/")
    parts = normalized.split("/")
    if (
        PurePosixPath(normalized).is_absolute()
        or PureWindowsPath(value).drive
        or any(part in ("", ".", "..") for part in parts)
    ):
        raise ValueError("path_outside_lane")
    path = root
    for part in parts:
        path = path / part
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("symlink_in_lane_path")
    path.resolve().relative_to(root)
    return path


def _identity(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", value):
        raise ValueError("invalid_task_identity")
    return value


def _hex_digest(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("invalid_sha256")
    return value


def _execution_context(workflow_args):
    if not isinstance(workflow_args, dict):
        raise ValueError("invalid_workflow_args")
    canonical = Path.cwd().resolve()
    if "lane" not in workflow_args:
        return canonical, None
    lane = workflow_args["lane"]
    if lane not in {"analysis-carbon", "analysis-neon", "developer-neon", "audit-carbon", "audit-neon", "data-neon"}:
        raise ValueError("invalid_logical_lane")
    relative = workflow_args.get("control_file", ".native-runtime/control/controller.json")
    controller = _read_json(_lane_path(canonical, relative))
    if (controller.get("root") != str(canonical) or controller.get("accepted") is not True
            or controller.get("conversation_id") != str(CONVERSATION_ID)
            or controller.get("execution_mode") != "controller"
            or controller.get("runtime_relative", "") + "/control/controller.json" != relative):
        raise ValueError("unregistered_native_controller")
    workspace = canonical.with_name(canonical.name + "_lanes") / lane
    for path in (workspace, *workspace.parents):
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("native_spool_alias")
    ownership = _read_json(workspace.parent / "native_ownership.json")
    if ownership.get("canonical_root") != str(canonical):
        raise ValueError("native_spool_ownership_mismatch")
    return workspace.resolve(), canonical


def _atomic_json(root, relative, value):
    path = _lane_path(root, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path = _lane_path(root, relative)
    encoded = _canonical_bytes(value) + b"\n"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".native-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(str(temporary), str(path))
        temporary = None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
    return _digest(encoded)


MAX_SINGLE_TURN_BYTES = 175_000


def _validate_prompt_budget(payload):
    prompt_turns = payload.get("prompt_turns")
    if prompt_turns is None:
        if len(payload["prompt"].encode("utf-8")) > MAX_SINGLE_TURN_BYTES:
            raise ValueError("prompt_exceeds_native_limit")
        return None
    if not isinstance(prompt_turns, dict) or set(prompt_turns) != {"standing", "turns"}:
        raise ValueError("invalid_prompt_turns")
    standing = prompt_turns["standing"]
    turns = prompt_turns["turns"]
    if not isinstance(standing, str) or not standing.strip():
        raise ValueError("missing_standing_prompt")
    if not isinstance(turns, list) or len(turns) < 2 or any(not isinstance(item, str) or not item.strip() for item in turns):
        raise ValueError("invalid_turn_sequence")
    standing_bytes = len(standing.encode("utf-8"))
    for index, chunk in enumerate(turns, start=1):
        chunk_bytes = len(chunk.encode("utf-8"))
        effective = standing_bytes + 2 + chunk_bytes if index == 1 else chunk_bytes
        if effective > MAX_SINGLE_TURN_BYTES:
            raise ValueError("prompt_turn_exceeds_native_limit")
    return prompt_turns


def _packet(root, workflow_args):
    if not isinstance(workflow_args, dict):
        raise ValueError("invalid_workflow_args")
    task_file = workflow_args.get("task_file")
    if task_file is None:
        pointer = _read_json(_lane_path(root, "inbox/current.json"))
        if not isinstance(pointer, dict) or set(pointer) != {"task_file"}:
            raise ValueError("invalid_current_pointer")
        task_file = pointer["task_file"]
    path = _lane_path(root, task_file)
    relative = path.relative_to(root)
    if len(relative.parts) != 4 or relative.parts[0] != "inbox" or relative.parts[3] != "task.json":
        raise ValueError("invalid_task_path")
    task = _read_json(path)
    required = {"task_id", "attempt_id", "lease_token", "payload_hash", "workflow_sha256", "payload"}
    if not isinstance(task, dict) or set(task) != required:
        raise ValueError("invalid_task_envelope")
    task_id = _identity(task["task_id"])
    attempt_id = _identity(task["attempt_id"])
    if (task_id, attempt_id) != relative.parts[1:3]:
        raise ValueError("task_path_identity_mismatch")
    if not isinstance(task["lease_token"], str) or not task["lease_token"]:
        raise ValueError("missing_lease_token")
    payload = task["payload"]
    if not isinstance(payload, dict):
        raise ValueError("invalid_payload")
    if _digest(_canonical_bytes(payload)) != _hex_digest(task["payload_hash"]):
        raise ValueError("payload_hash_mismatch")
    workflow_file = _lane_path(root, "workflows/native_task.py")
    if _digest(workflow_file.read_bytes()) != _hex_digest(task["workflow_sha256"]):
        raise ValueError("workflow_hash_mismatch")
    if not isinstance(payload.get("prompt"), str) or not payload["prompt"].strip():
        raise ValueError("missing_task_prompt")
    if not isinstance(payload.get("output_schema"), dict) or not payload["output_schema"]:
        raise ValueError("missing_output_schema")
    if not isinstance(payload.get("hashes"), dict) or any(
        not isinstance(key, str) or not isinstance(value, str)
        for key, value in payload["hashes"].items()
    ):
        raise ValueError("missing_artifact_hashes")
    if not isinstance(payload.get("role"), str) or not payload["role"].strip():
        raise ValueError("missing_task_role")
    _validate_prompt_budget(payload)
    return task


def _receipt(task, terminal_state, metadata):
    return {
        "source": "workflow_return",
        "task_id": task["task_id"],
        "attempt_id": task["attempt_id"],
        "payload_hash": task["payload_hash"],
        "terminal_state": terminal_state,
        "workflow_sha256": task["workflow_sha256"],
        "metadata": metadata,
    }


def _existing_terminal(root, relative, task):
    receipt_file = _lane_path(root, relative + "/receipt.json")
    result_file = _lane_path(root, relative + "/result.json")
    if not receipt_file.exists():
        if result_file.exists():
            raise RuntimeError("partial_output_requires_native_recovery")
        return None
    receipt = _read_json(receipt_file)
    expected = _receipt(task, receipt.get("terminal_state"), receipt.get("metadata"))
    if receipt != expected or receipt["terminal_state"] not in ("completed", "failed"):
        raise RuntimeError("unverified_existing_receipt")
    if not isinstance(receipt["metadata"], dict):
        raise RuntimeError("invalid_receipt_metadata")
    if receipt["terminal_state"] == "completed":
        result = _read_json(result_file)
        if (
            not isinstance(result, dict)
            or set(result) != {"task_id", "attempt_id", "payload_hash", "hashes", "output"}
            or result["task_id"] != task["task_id"]
            or result["attempt_id"] != task["attempt_id"]
            or result["payload_hash"] != task["payload_hash"]
            or result["hashes"] != task["payload"]["hashes"]
            or receipt["metadata"].get("result_sha256") != _digest(result_file.read_bytes())
        ):
            raise RuntimeError("existing_result_integrity_mismatch")
    return receipt["terminal_state"]


def _inline_schema(schema):
    def has_refs(node):
        if isinstance(node, list):
            return any(has_refs(item) for item in node)
        if not isinstance(node, dict):
            return False
        return any(key in {"$ref", "$defs", "definitions"} or has_refs(value) for key, value in node.items())

    if not has_refs(schema):
        return schema

    def resolve_pointer(reference):
        if not isinstance(reference, str) or not reference.startswith("#/"):
            raise ValueError("unsupported_schema_ref")
        target = schema
        for part in reference[2:].split("/"):
            key = part.replace("~1", "/").replace("~0", "~")
            if isinstance(target, dict) and key in target:
                target = target[key]
            elif isinstance(target, list) and key.isdigit() and int(key) < len(target):
                target = target[int(key)]
            else:
                raise ValueError("missing_schema_ref")
        return target

    def walk(node, seen):
        if isinstance(node, list):
            return [walk(item, seen) for item in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            reference = node["$ref"]
            if reference in seen:
                raise ValueError("cyclic_schema_ref")
            resolved = walk(resolve_pointer(reference), seen | {reference})
            extras = {key: walk(value, seen) for key, value in node.items() if key != "$ref"}
            if isinstance(resolved, dict) and extras:
                return {**resolved, **extras}
            return resolved
        return {key: walk(value, seen) for key, value in node.items() if key not in {"$defs", "definitions"}}

    return walk(schema, frozenset())


async def _run_native_task():
    workflow_args = globals().get("args", {})
    root, canonical = _execution_context(workflow_args)
    task = _packet(root, workflow_args)
    worker_type = "self"
    if canonical is not None:
        worker_type = "hyblock-data-worker" if task["payload"].get("kind") == "data" else "hyblock-research-worker"
        profile = _lane_path(canonical, ".agents/agents/" + worker_type + ".md")
        if _digest(profile.read_bytes()) != task["payload"]["hashes"].get("worker_profile_sha256"):
            raise ValueError("native_worker_profile_identity_mismatch")
    relative = "outbox/{}/{}".format(task["task_id"], task["attempt_id"])
    terminal = _existing_terminal(root, relative, task)
    if terminal is not None:
        log("native_task_replayed", task["task_id"], task["attempt_id"], task["payload_hash"], terminal)
        return
    directory = _lane_path(root, relative)
    directory.mkdir(parents=True, exist_ok=True)
    lock = _lane_path(root, relative + "/running.lock")
    try:
        descriptor = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        raise RuntimeError("native_attempt_unresolved") from None
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(_canonical_bytes({"task_id": task["task_id"], "attempt_id": task["attempt_id"]}))
        stream.flush()
        os.fsync(stream.fileno())
    worker_started = False
    worker_returned = False
    terminal_recorded = False
    try:
        terminal = _existing_terminal(root, relative, task)
        if terminal is not None:
            terminal_recorded = True
            log("native_task_replayed", task["task_id"], task["attempt_id"], task["payload_hash"], terminal)
            return
        phase("Native task")
        log("native_task_started", task["task_id"], task["attempt_id"], task["payload_hash"])
        worker_started = True
        schema = _inline_schema(task["payload"]["output_schema"])
        prompt_turns = task["payload"].get("prompt_turns")
        if prompt_turns is None:
            output = await agent(
                task["payload"]["prompt"],
                schema=schema,
                role="Native " + task["task_id"],
                type_name=worker_type,
                workspace="inherit",
                model="inherit",
            )
        else:
            turns = prompt_turns["turns"]
            worker = agent(
                prompt_turns["standing"],
                role="Native " + task["task_id"],
                type_name=worker_type,
                workspace="inherit",
                model="inherit",
            )
            try:
                for index, chunk in enumerate(turns[:-1], start=1):
                    ack_schema = {
                        "type": "object",
                        "properties": {
                            "received_part": {"type": "integer", "const": index},
                            "ready": {"type": "boolean", "const": True},
                        },
                        "required": ["received_part", "ready"],
                        "additionalProperties": False,
                    }
                    ack = await worker(chunk, ack_schema)
                    if ack != {"received_part": index, "ready": True}:
                        raise ValueError("native_turn_ack_mismatch")
                output = await worker(turns[-1], schema)
            finally:
                del worker
        worker_returned = True
        if not isinstance(output, dict):
            raise ValueError("native_output_must_be_object")
        result = {
            "task_id": task["task_id"],
            "attempt_id": task["attempt_id"],
            "payload_hash": task["payload_hash"],
            "hashes": task["payload"]["hashes"],
            "output": output,
        }
        result_sha256 = _atomic_json(root, relative + "/result.json", result)
        metadata = {"result_sha256": result_sha256, "conversation_id": str(CONVERSATION_ID)}
        _atomic_json(root, relative + "/receipt.json", _receipt(task, "completed", metadata))
        terminal_recorded = True
        log("native_task_completed", task["task_id"], task["attempt_id"], result_sha256)
        del output, result
    except BaseException as error:
        error_record = {
            "source": "workflow_error",
            "task_id": task["task_id"],
            "attempt_id": task["attempt_id"],
            "payload_hash": task["payload_hash"],
            "error_type": type(error).__name__,
            "native_return_observed": worker_returned,
        }
        try:
            _atomic_json(root, relative + "/error.json", error_record)
            if worker_returned and not terminal_recorded:
                metadata = {"error_type": type(error).__name__, "conversation_id": str(CONVERSATION_ID)}
                _atomic_json(root, relative + "/receipt.json", _receipt(task, "failed", metadata))
                terminal_recorded = True
        except BaseException:
            pass
        raise RuntimeError("native_task_incomplete:{}:{}".format(task["task_id"], task["attempt_id"])) from None
    finally:
        if terminal_recorded or not worker_started:
            try:
                lock.unlink()
            except FileNotFoundError:
                pass


await _run_native_task()
