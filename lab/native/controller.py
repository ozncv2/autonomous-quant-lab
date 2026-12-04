from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import secrets
import signal
import sqlite3
import time
from uuid import UUID

from lab.native.contracts import LaneReceipt
from lab.native.settings import agy_cli_settings, controller_enabled, digest, file_hash, runtime_dir, settings, source_identity
from lab.native_disk import resolve_allowed_path
from lab.store import FileLock, atomic_write_json, read_json


PROFILES = {
    "hyblock-research-worker": [],
    "hyblock-data-worker": ["search_web", "read_url_content"],
}
CLI_PROFILES = {
    "hyblock-developer-cli": ["finish"],
    "hyblock-auditor-cli": ["finish"],
}


def directory(root: Path) -> Path:
    return resolve_allowed_path(runtime_dir(root) / "control", label="native controller directory")


def _file(root: Path, name: str) -> Path:
    return resolve_allowed_path(directory(root) / name, label="native controller record")


def profiles(root: Path) -> dict:
    result = {}
    for name, tools in PROFILES.items():
        path = resolve_allowed_path(root / ".agents/agents" / (name + ".md"), label="native worker profile")
        content = path.read_text(encoding="utf-8")
        pieces = content.split("---", 2)
        if len(pieces) != 3 or pieces[0].strip() or not pieces[2].strip():
            raise ValueError("Invalid native worker profile: " + name)
        lines = [line.rstrip() for line in pieces[1].strip().splitlines()]
        expected = ["name: " + name]
        if len(lines) < 3 or not lines[1].startswith("description: "):
            raise ValueError("Native worker profile requires its description")
        expected.append(lines[1])
        expected += ["tools:", *("  - " + tool for tool in tools)] if tools else ["tools: []"]
        expected += ["mainAgent: false", "subagent: true", "model: inherit", 'commandExecutionPolicy: "off"',
                     "mcpServers: []", "skills: []", "plugins: []"]
        if lines != expected:
            raise ValueError("Native worker capability profile changed: " + name)
        result[name] = {"sha256": file_hash(path), "tools": tools, "path": str(path)}
    return result


def cli_profiles(root: Path) -> dict:
    cfg = agy_cli_settings(root)
    required = set()
    if cfg["developer_enabled"]:
        required.add(cfg["developer_profile"])
    if cfg["audit_enabled"]:
        required.add(cfg["audit_profile"])
    result = {}
    for name, tools in CLI_PROFILES.items():
        path = resolve_allowed_path(root / ".agents/agents" / (name + ".md"), label="native cli profile")
        if not path.is_file():
            if name in required:
                raise ValueError("Missing required native CLI profile: " + name)
            continue
        content = path.read_text(encoding="utf-8")
        pieces = content.split("---", 2)
        if len(pieces) != 3 or pieces[0].strip() or not pieces[2].strip():
            raise ValueError("Invalid native CLI profile: " + name)
        lines = [line.rstrip() for line in pieces[1].strip().splitlines()]
        expected = ["name: " + name]
        if len(lines) < 3 or not lines[1].startswith("description: "):
            raise ValueError("Native CLI profile requires its description")
        expected.append(lines[1])
        expected += ["tools:", *("  - " + tool for tool in tools)] if tools else ["tools: []"]
        expected += ["mainAgent: true", "subagent: false", "model: inherit", 'commandExecutionPolicy: "off"',
                     "mcpServers: []", "skills: []", "plugins: []"]
        if lines != expected:
            raise ValueError("Native CLI capability profile changed: " + name)
        result[name] = {"sha256": file_hash(path), "tools": tools, "path": str(path)}
    return result


def identity(root: Path, *, require_hooks: bool = True) -> dict:
    all_profiles = {name: row["sha256"] for name, row in profiles(root).items()}
    for name, row in cli_profiles(root).items():
        all_profiles[name] = row["sha256"]
    value = {"source_hash": source_identity(root)["source_hash"],
             "start_workflow_sha256": file_hash(root / "workflows/native_start.py"),
             "task_workflow_sha256": file_hash(root / "workflows/native_task.py"),
             "hook_sha256": file_hash(root / "scripts/native_hook.py"),
             "profiles": all_profiles}
    if require_hooks:
        hook_file = resolve_allowed_path(root / ".agents/hooks.json", label="native hook configuration")
        hook = read_json(hook_file).get("hyblock-native-control", {})
        if hook.get("enabled") is not True or any(not hook.get(event) for event in ("SessionStart", "PreInvocation", "PreToolUse")):
            raise ValueError("Finalize the enabled B workspace hooks before native acceptance")
        value["hooks_config_sha256"] = file_hash(hook_file)
    return value


def prepare(root: Path) -> dict:
    from lab.native.bootstrap import _assert_idle
    root = resolve_allowed_path(root, label="native controller root")
    if not controller_enabled(root):
        return {"enabled": False}
    if settings(root)["runtime"].get("max_active") != 1:
        raise ValueError("Single-controller execution requires max_active=1")
    _assert_idle(root)
    configured = profiles(root)
    path = resolve_allowed_path(root / "scripts/native_hook.py", label="native hook source")
    spec = importlib.util.spec_from_file_location("hyblock_native_hook", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    installed = module.install_hooks(root, python_executable=python)
    directory(root).mkdir(parents=True, exist_ok=True)
    return {"enabled": True, "profiles": configured, "hooks": installed}


def _uuid(value: str) -> str:
    if not isinstance(value, str) or str(UUID(value)) != value.lower():
        raise ValueError("Native controller requires its actual conversation UUID")
    return value


def observation(root: Path, conversation_id: str) -> dict:
    path = _file(root, "observations/" + _uuid(conversation_id) + ".json")
    if not path.is_file():
        return {"observed_model": "unreported", "observed_effort": "unreported"}
    value = read_json(path)
    if (value.get("source") != "native_hook" or value.get("root") != str(root)
            or value.get("conversation_id") != conversation_id):
        raise ValueError("Native hook observation belongs to another controller")
    model = value.get("observed_model") or "unreported"
    if model != "unreported" and not model.casefold().startswith("gemini"):
        raise ValueError("The native controller must use a Gemini model")
    return {"observed_model": model, "observed_effort": "unreported"}


def _registration(value: dict) -> LaneReceipt:
    return LaneReceipt(
        conversation_id=value["conversation_id"], expected_model="inherit", expected_effort="inherit",
        observed_model=value.get("observed_model", "unreported"), observed_effort="unreported",
        custom_agent=False, source="workflow_return", identity_policy="controller_inherit",
        metadata={"execution_mode": "controller", "acceptance_sha256": digest(value),
                  "root": value["root"], "hashes": value["hashes"],
                  "exact_model_effort_verified": False, "os_sandbox_verified": False,
                  "worker_boundary": "explicit_tool_allowlists"},
    )


def _validate_probe(root: Path, current: dict, receipt: dict, hashes: dict) -> None:
    challenge = read_json(_file(root, "challenge.json"))
    if (receipt.get("source") != "workflow_return" or receipt.get("root") != str(root)
            or receipt.get("conversation_id") != current.get("conversation_id")
            or receipt.get("conversation_id") != challenge.get("conversation_id")
            or challenge.get("root") != str(root) or not isinstance(challenge.get("nonce"), str)
            or len(challenge["nonce"]) != 64 or receipt.get("nonce") != challenge["nonce"]
            or receipt.get("hashes") != challenge.get("hashes") or hashes != challenge.get("hashes")):
        raise ValueError("Native controller acceptance identity mismatch")
    expected = {name: {"ready": True, "nonce": challenge["nonce"], "profile": name} for name in PROFILES}
    if receipt.get("returns") != expected:
        raise ValueError("Both configured native worker profiles must actually return the startup schema")


def bind(root: Path, request: dict) -> dict:
    from lab.native.bootstrap import _assert_idle, preflight
    from lab.native.tasks import queue_for
    root = resolve_allowed_path(root, label="native controller root")
    if not controller_enabled(root):
        raise ValueError("Enable controller execution before native startup")
    from lab.paths import paths_for
    if paths_for(root).stop.is_file():
        raise ValueError("STOP is active; preserve the user's pause until an explicit resume")
    conversation = _uuid(request.get("conversation_id"))
    if request.get("source") != "native_workflow_context" or request.get("root") != str(root):
        raise ValueError("Bind only the actual native workflow context in this B checkout")
    hashes = identity(root)
    if request.get("workflow_sha256") != hashes["start_workflow_sha256"]:
        raise ValueError("Native startup script identity mismatch")
    ready = preflight(root)
    if not ready["ready"]:
        raise ValueError("Complete local finalization before native start: " + "; ".join(ready["errors"]))
    with FileLock(_file(root, "binding.lock"), stale_seconds=300, timeout=0):
        if paths_for(root).stop.is_file():
            raise ValueError("STOP is active; preserve the user's pause until an explicit resume")
        _assert_idle(root)
        target = _file(root, "controller.json")
        old = read_json(target) if target.is_file() else None
        if (old and old.get("accepted") is True and old.get("conversation_id") == conversation
                and old.get("hashes") == hashes and old.get("root") == str(root)
                and old.get("source") == "workflow_return" and old.get("execution_mode") == "controller"
                and old.get("runtime_relative") == runtime_dir(root).relative_to(root).as_posix()):
            try:
                receipt = read_json(_file(root, "acceptance.json"))
                _validate_probe(root, old, receipt, hashes)
                reusable = old.get("probe_sha256") == digest(receipt)
            except (OSError, ValueError, TypeError, KeyError):
                reusable = False
            if reusable:
                queue_for(root).register_controller(_registration(old))
                return {"state": "already_accepted", "controller": old,
                        "supervisor_refresh": refresh_supervisor(root)}
        if old and old.get("conversation_id") != conversation:
            from lab.native.bootstrap import runtime_status
            if runtime_status(root)["service_observation"]["broker_process_verified"]:
                raise ValueError("Drain the current controller before binding another native conversation")
        value = {"version": 1, "source": "native_workflow_context", "root": str(root),
                 "execution_mode": "controller", "runtime_relative": runtime_dir(root).relative_to(root).as_posix(),
                 "conversation_id": conversation, "hashes": hashes, "accepted": False,
                 "bound_at": time.time(), **observation(root, conversation)}
        atomic_write_json(target, value)
        challenge = {"version": 1, "root": str(root), "conversation_id": conversation,
                     "nonce": secrets.token_hex(32), "hashes": hashes, "issued_at": time.time()}
        atomic_write_json(_file(root, "challenge.json"), challenge)
        return {"state": "native_probe_required", "challenge": challenge,
                "profiles": list(PROFILES), "worker_boundary": "explicit_tool_allowlists"}


def accept(root: Path, receipt: dict) -> dict:
    from lab.native.bootstrap import _assert_idle
    from lab.native.tasks import queue_for
    from lab.paths import paths_for
    root = resolve_allowed_path(root, label="native controller root")
    with FileLock(_file(root, "binding.lock"), stale_seconds=300, timeout=0):
        if paths_for(root).stop.is_file():
            raise ValueError("STOP is active; preserve the user's pause until an explicit resume")
        _assert_idle(root)
        current = read_json(_file(root, "controller.json"))
        _validate_probe(root, current, receipt, identity(root))
        value = {**current, **observation(root, current["conversation_id"]), "accepted": True,
                 "accepted_at": time.time(), "source": "workflow_return", "probe_sha256": digest(receipt),
                 "worker_boundary": "explicit_tool_allowlists", "exact_effort_verified": False,
                 "os_sandbox_verified": False}
        atomic_write_json(_file(root, "acceptance.json"), receipt)
        atomic_write_json(_file(root, "controller.json"), value)
        queue_for(root).register_controller(_registration(value))
    restart = refresh_supervisor(root)
    return {"state": "controller_accepted", "controller": value, "supervisor_refresh": restart,
            "research_started": False}


def readiness(root: Path, *, strict: bool = True) -> dict:
    value = {"ready": False, "mode": "controller", "errors": [], "model_selection": "inherit",
             "exact_effort_verified": False, "os_sandbox_verified": False}
    try:
        if settings(root)["runtime"].get("max_active") != 1:
            raise ValueError("Single-controller dispatch requires max_active=1")
        value["profiles"] = profiles(root)
        value["cli_profiles"] = cli_profiles(root)
        if strict:
            current = read_json(_file(root, "controller.json"))
            receipt = read_json(_file(root, "acceptance.json"))
            if (current.get("root") != str(root) or current.get("source") != "workflow_return"
                    or current.get("execution_mode") != "controller"
                    or current.get("runtime_relative") != runtime_dir(root).relative_to(root).as_posix()
                    or current.get("accepted") is not True or current.get("hashes") != identity(root)
                    or current.get("probe_sha256") != digest(receipt)
                    or receipt.get("conversation_id") != current.get("conversation_id")):
                raise ValueError("Run the pinned native_start.py workflow in the current B controller")
            _uuid(current["conversation_id"])
            _validate_probe(root, current, receipt, identity(root))
            database = resolve_allowed_path(runtime_dir(root) / "queue.sqlite3", label="native controller queue")
            with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as connection:
                row = connection.execute("SELECT receipt FROM controller WHERE singleton=1").fetchone()
            registration = LaneReceipt.model_validate_json(row[0]) if row else None
            if registration != _registration(current):
                raise ValueError("Native controller queue registration does not match its accepted workflow")
            observed = observation(root, current["conversation_id"])
            value.update(conversation_id=current["conversation_id"], observed_model=observed["observed_model"],
                         observed_effort="unreported", worker_boundary="explicit_tool_allowlists")
        value["ready"] = True
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as error:
        value["errors"].append(str(error))
    return value


def refresh_supervisor(root: Path) -> dict:
    from lab.native.bootstrap import runtime_status
    status = runtime_status(root)
    startup = status["startup"]
    record = startup.get("record") or {}
    if (not startup.get("process_verified") or status["service_observation"]["broker_process_verified"]
            or status["queue"]["active_lanes"] or status["queue"].get("active_batch")
            or status["queue"].get("controller_busy") or record.get("pid") == os.getpid()
            or record.get("code_hash") == source_identity(root)["source_hash"]):
        return {"restart_requested": False}
    os.kill(record["pid"], signal.SIGTERM)
    return {"restart_requested": True, "reason": "App restarts its own idle stale supervisor"}
