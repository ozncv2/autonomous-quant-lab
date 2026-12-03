import asyncio
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path, PurePosixPath, PureWindowsPath


VALID_LANES = {
    "analysis-carbon",
    "analysis-neon",
    "developer-neon",
    "audit-carbon",
    "audit-neon",
    "data-neon",
}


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


def _verify_controller(canonical, workflow_args):
    relative = workflow_args.get("control_file", ".native-runtime/control/controller.json")
    controller = _read_json(_lane_path(canonical, relative))
    runtime_relative = controller.get("runtime_relative", "")
    if (
        controller.get("root") != str(canonical)
        or controller.get("accepted") is not True
        or controller.get("conversation_id") != str(CONVERSATION_ID)
        or controller.get("execution_mode") != "controller"
        or runtime_relative + "/control/controller.json" != relative
    ):
        raise ValueError("unregistered_native_controller")
    return controller, runtime_relative


def _lane_workspace(canonical, lane):
    if lane not in VALID_LANES:
        raise ValueError("invalid_logical_lane")
    workspace = canonical.with_name(canonical.name + "_lanes") / lane
    for path in (workspace, *workspace.parents):
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("native_spool_alias")
    ownership = _read_json(workspace.parent / "native_ownership.json")
    if ownership.get("canonical_root") != str(canonical):
        raise ValueError("native_spool_ownership_mismatch")
    return workspace.resolve()


def _execution_context(workflow_args):
    if not isinstance(workflow_args, dict):
        raise ValueError("invalid_workflow_args")
    canonical = Path.cwd().resolve()
    if "lane" not in workflow_args:
        return canonical, None
    _verify_controller(canonical, workflow_args)
    return _lane_workspace(canonical, workflow_args["lane"]), canonical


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


def _verified_member_evidence(root, relative, task):
    receipt_file = _lane_path(root, relative + "/receipt.json")
    result_file = _lane_path(root, relative + "/result.json")
    terminal = _existing_terminal(root, relative, task)
    if terminal is None:
        return None
    receipt = _read_json(receipt_file)
    if receipt.get("metadata", {}).get("conversation_id") != str(CONVERSATION_ID):
        return None
    receipt_sha = _digest(receipt_file.read_bytes())
    result_sha = _digest(result_file.read_bytes()) if terminal == "completed" else None
    return {
        "terminal_state": terminal,
        "receipt_sha256": receipt_sha,
        "result_sha256": result_sha,
    }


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


def _worker_type(canonical, task):
    if canonical is None:
        return "self"
    worker_type = "hyblock-data-worker" if task["payload"].get("kind") == "data" else "hyblock-research-worker"
    profile = _lane_path(canonical, ".agents/agents/" + worker_type + ".md")
    if _digest(profile.read_bytes()) != task["payload"]["hashes"].get("worker_profile_sha256"):
        raise ValueError("native_worker_profile_identity_mismatch")
    return worker_type


async def _run_child(root, canonical, task, *, lane=None, ordinal=None, isolate_error=False):
    worker_type = _worker_type(canonical, task)
    relative = "outbox/{}/{}".format(task["task_id"], task["attempt_id"])
    terminal = _existing_terminal(root, relative, task)
    if terminal is not None:
        log("native_task_replayed", task["task_id"], task["attempt_id"], task["payload_hash"], terminal)
        evidence = _verified_member_evidence(root, relative, task)
        return {
            "ordinal": ordinal,
            "task_id": task["task_id"],
            "attempt_id": task["attempt_id"],
            "lane": lane,
            "payload_hash": task["payload_hash"],
            "terminal_state": terminal,
            "native_return_observed": True,
            "receipt_sha256": evidence["receipt_sha256"] if evidence else None,
            "result_sha256": evidence["result_sha256"] if evidence else None,
        }
    directory = _lane_path(root, relative)
    directory.mkdir(parents=True, exist_ok=True)
    lock = _lane_path(root, relative + "/running.lock")
    try:
        descriptor = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        if isolate_error:
            return {
                "ordinal": ordinal,
                "task_id": task["task_id"],
                "attempt_id": task["attempt_id"],
                "lane": lane,
                "payload_hash": task["payload_hash"],
                "terminal_state": None,
                "native_return_observed": False,
                "error_type": "RuntimeError",
                "receipt_sha256": None,
                "result_sha256": None,
            }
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
            evidence = _verified_member_evidence(root, relative, task)
            return {
                "ordinal": ordinal,
                "task_id": task["task_id"],
                "attempt_id": task["attempt_id"],
                "lane": lane,
                "payload_hash": task["payload_hash"],
                "terminal_state": terminal,
                "native_return_observed": True,
                "receipt_sha256": evidence["receipt_sha256"] if evidence else None,
                "result_sha256": evidence["result_sha256"] if evidence else None,
            }
        if not isolate_error:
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
        receipt_sha256 = _atomic_json(root, relative + "/receipt.json", _receipt(task, "completed", metadata))
        terminal_recorded = True
        log("native_task_completed", task["task_id"], task["attempt_id"], result_sha256)
        del output, result
        return {
            "ordinal": ordinal,
            "task_id": task["task_id"],
            "attempt_id": task["attempt_id"],
            "lane": lane,
            "payload_hash": task["payload_hash"],
            "terminal_state": "completed",
            "native_return_observed": True,
            "receipt_sha256": receipt_sha256,
            "result_sha256": result_sha256,
        }
    except (asyncio.CancelledError, KeyboardInterrupt, SystemExit) as error:
        error_record = {
            "source": "workflow_error",
            "task_id": task["task_id"],
            "attempt_id": task["attempt_id"],
            "payload_hash": task["payload_hash"],
            "error_type": type(error).__name__,
            "native_return_observed": worker_returned,
            "cancelled_observed": isinstance(error, asyncio.CancelledError),
        }
        try:
            _atomic_json(root, relative + "/error.json", error_record)
        except Exception:
            pass
        if isinstance(error, asyncio.CancelledError):
            raise asyncio.CancelledError("native_task_incomplete:{}:{}".format(task["task_id"], task["attempt_id"])) from None
        raise
    except Exception as error:
        error_record = {
            "source": "workflow_error",
            "task_id": task["task_id"],
            "attempt_id": task["attempt_id"],
            "payload_hash": task["payload_hash"],
            "error_type": type(error).__name__,
            "native_return_observed": worker_returned,
        }
        receipt_sha256 = None
        try:
            _atomic_json(root, relative + "/error.json", error_record)
            if worker_returned and not terminal_recorded:
                metadata = {"error_type": type(error).__name__, "conversation_id": str(CONVERSATION_ID)}
                receipt_sha256 = _atomic_json(root, relative + "/receipt.json", _receipt(task, "failed", metadata))
                terminal_recorded = True
        except Exception:
            pass
        if isolate_error:
            return {
                "ordinal": ordinal,
                "task_id": task["task_id"],
                "attempt_id": task["attempt_id"],
                "lane": lane,
                "payload_hash": task["payload_hash"],
                "terminal_state": "failed" if terminal_recorded else None,
                "native_return_observed": worker_returned,
                "error_type": type(error).__name__,
                "receipt_sha256": receipt_sha256,
                "result_sha256": None,
            }
        raise RuntimeError("native_task_incomplete:{}:{}".format(task["task_id"], task["attempt_id"])) from None
    finally:
        if terminal_recorded or not worker_started:
            try:
                lock.unlink()
            except FileNotFoundError:
                pass


def _validate_batch_manifest(canonical, runtime_relative, batch_file):
    path = _lane_path(canonical, batch_file)
    relative = path.relative_to(canonical)
    runtime_parts = tuple(PurePosixPath(runtime_relative).parts)
    if (
        len(relative.parts) != len(runtime_parts) + 3
        or relative.parts[:len(runtime_parts)] != runtime_parts
        or relative.parts[len(runtime_parts)] != "batches"
        or relative.parts[-1] != "manifest.json"
    ):
        raise ValueError("invalid_batch_manifest_path")
    batch_id_dir = _identity(relative.parts[-2])
    manifest = _read_json(path)
    required = {
        "version", "batch_id", "controller_id", "acceptance_sha256",
        "source_hash", "workflow_sha256", "invocation_nonce",
        "pair_kind", "group_key", "members",
    }
    if not isinstance(manifest, dict) or set(manifest) != required:
        raise ValueError("invalid_batch_manifest")
    if manifest["version"] != 1:
        raise ValueError("unsupported_batch_manifest_version")
    batch_id = _identity(manifest["batch_id"])
    if batch_id != batch_id_dir:
        raise ValueError("batch_path_identity_mismatch")
    if manifest["controller_id"] != str(CONVERSATION_ID):
        raise ValueError("batch_controller_mismatch")
    _hex_digest(manifest["acceptance_sha256"])
    _hex_digest(manifest["source_hash"])
    workflow_sha = _hex_digest(manifest["workflow_sha256"])
    canonical_workflow = _lane_path(canonical, "workflows/native_task.py")
    if _digest(canonical_workflow.read_bytes()) != workflow_sha:
        raise ValueError("batch_workflow_hash_mismatch")
    if not isinstance(manifest["invocation_nonce"], str) or not manifest["invocation_nonce"]:
        raise ValueError("missing_batch_nonce")
    if manifest["pair_kind"] not in {"idea", "critique", "audit"}:
        raise ValueError("invalid_batch_pair_kind")
    if not isinstance(manifest["group_key"], str) or not manifest["group_key"]:
        raise ValueError("missing_batch_group_key")
    members = manifest["members"]
    if not isinstance(members, list) or not (1 <= len(members) <= 2):
        raise ValueError("invalid_batch_member_count")
    seen_lanes, seen_tasks, seen_attempts = set(), set(), set()
    prepared = []
    for index, item in enumerate(members):
        if not isinstance(item, dict) or set(item) != {
            "ordinal", "task_id", "attempt_id", "lane", "task_file",
            "payload_hash", "workflow_sha256", "worker_profile_sha256",
        }:
            raise ValueError("invalid_batch_member")
        if item["ordinal"] != index:
            raise ValueError("invalid_batch_ordinal")
        task_id = _identity(item["task_id"])
        attempt_id = _identity(item["attempt_id"])
        lane = item["lane"]
        if lane in seen_lanes or task_id in seen_tasks or attempt_id in seen_attempts:
            raise ValueError("duplicate_batch_member_identity")
        seen_lanes.add(lane)
        seen_tasks.add(task_id)
        seen_attempts.add(attempt_id)
        workspace = _lane_workspace(canonical, lane)
        task = _packet(workspace, {"task_file": item["task_file"]})
        if (
            task["task_id"] != task_id
            or task["attempt_id"] != attempt_id
            or task["payload_hash"] != _hex_digest(item["payload_hash"])
            or task["workflow_sha256"] != workflow_sha
            or item["workflow_sha256"] != workflow_sha
            or task["payload"]["hashes"].get("worker_profile_sha256") != _hex_digest(item["worker_profile_sha256"])
        ):
            raise ValueError("batch_member_packet_mismatch")
        _worker_type(canonical, task)
        prepared.append({
            "ordinal": index,
            "lane": lane,
            "workspace": workspace,
            "task": task,
            "relative_outbox": "outbox/{}/{}".format(task_id, attempt_id),
        })
    manifest_hash = _digest(_canonical_bytes(manifest))
    batch_dir_rel = relative.parent.as_posix()
    return manifest, manifest_hash, batch_dir_rel, prepared


def _existing_batch_receipt(canonical, batch_dir_rel, manifest, manifest_hash, prepared):
    receipt_path = _lane_path(canonical, batch_dir_rel + "/batch_receipt.json")
    if not receipt_path.exists():
        return False
    receipt = _read_json(receipt_path)
    if (
        not isinstance(receipt, dict)
        or receipt.get("version") != 1
        or receipt.get("source") != "workflow_return"
        or receipt.get("batch_id") != manifest["batch_id"]
        or receipt.get("manifest_hash") != manifest_hash
        or receipt.get("controller_id") != manifest["controller_id"]
        or receipt.get("source_hash") != manifest["source_hash"]
        or receipt.get("workflow_sha256") != manifest["workflow_sha256"]
        or receipt.get("invocation_nonce") != manifest["invocation_nonce"]
        or not isinstance(receipt.get("members"), list)
        or len(receipt["members"]) != len(prepared)
    ):
        raise RuntimeError("unverified_existing_batch_receipt")
    for item, rec in zip(prepared, receipt["members"]):
        evidence = _verified_member_evidence(item["workspace"], item["relative_outbox"], item["task"])
        if (
            evidence is None
            or rec.get("ordinal") != item["ordinal"]
            or rec.get("task_id") != item["task"]["task_id"]
            or rec.get("attempt_id") != item["task"]["attempt_id"]
            or rec.get("lane") != item["lane"]
            or rec.get("payload_hash") != item["task"]["payload_hash"]
            or rec.get("terminal_state") != evidence["terminal_state"]
            or rec.get("receipt_sha256") != evidence["receipt_sha256"]
            or rec.get("result_sha256") != evidence["result_sha256"]
        ):
            raise RuntimeError("existing_batch_member_integrity_mismatch")
    return True


async def _run_native_batch(canonical, workflow_args):
    _, runtime_relative = _verify_controller(canonical, workflow_args)
    manifest, manifest_hash, batch_dir_rel, prepared = _validate_batch_manifest(
        canonical, runtime_relative, workflow_args["batch_file"]
    )
    if _existing_batch_receipt(canonical, batch_dir_rel, manifest, manifest_hash, prepared):
        log("native_batch_replayed", manifest["batch_id"], manifest_hash)
        return
    phase("Native batch")
    log("native_batch_started", manifest["batch_id"], manifest_hash, len(prepared))

    async def _run_member(item):
        return await _run_child(
            item["workspace"],
            canonical,
            item["task"],
            lane=item["lane"],
            ordinal=item["ordinal"],
            isolate_error=True,
        )

    parallel_fn = globals().get("parallel")
    if parallel_fn is not None:
        await parallel_fn(prepared, _run_member)
    else:
        await asyncio.gather(*(_run_member(item) for item in prepared))

    member_receipts = []
    for item in prepared:
        evidence = _verified_member_evidence(item["workspace"], item["relative_outbox"], item["task"])
        if evidence is None:
            log("native_batch_incomplete", manifest["batch_id"], item["task"]["task_id"], item["task"]["attempt_id"])
            raise RuntimeError("native_batch_incomplete:" + manifest["batch_id"])
        member_receipts.append({
            "ordinal": item["ordinal"],
            "task_id": item["task"]["task_id"],
            "attempt_id": item["task"]["attempt_id"],
            "lane": item["lane"],
            "payload_hash": item["task"]["payload_hash"],
            "terminal_state": evidence["terminal_state"],
            "receipt_sha256": evidence["receipt_sha256"],
            "result_sha256": evidence["result_sha256"],
        })
    batch_receipt = {
        "version": 1,
        "source": "workflow_return",
        "batch_id": manifest["batch_id"],
        "manifest_hash": manifest_hash,
        "controller_id": manifest["controller_id"],
        "source_hash": manifest["source_hash"],
        "workflow_sha256": manifest["workflow_sha256"],
        "invocation_nonce": manifest["invocation_nonce"],
        "members": member_receipts,
        "metadata": {
            "conversation_id": str(CONVERSATION_ID),
            "member_count": len(member_receipts),
            "pair_kind": manifest["pair_kind"],
            "group_key": manifest["group_key"],
        },
    }
    _atomic_json(canonical, batch_dir_rel + "/batch_receipt.json", batch_receipt)


async def _run_native_task():
    workflow_args = globals().get("args", {})
    if not isinstance(workflow_args, dict):
        raise ValueError("invalid_workflow_args")
    if "batch_file" in workflow_args:
        await _run_native_batch(Path.cwd().resolve(), workflow_args)
        return
    root, canonical = _execution_context(workflow_args)
    task = _packet(root, workflow_args)
    await _run_child(root, canonical, task, lane=workflow_args.get("lane"), isolate_error=False)


await _run_native_task()
