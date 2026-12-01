from datetime import UTC, datetime
import os
from pathlib import Path
import shutil
import sys
import threading
import time

from lab.native.contracts import LANES
from lab.native.settings import controller_enabled, expected_lane, file_hash, lane_dir, runtime_dir, settings, source_identity
from lab.native_disk import resolve_allowed_executable, resolve_allowed_path
from lab.native_host import native_process_environment
from lab.paths import paths_for
from lab.store import FileLock, atomic_write_json, process_started, read_json


NATIVE_CONTEXT_KEYS = (
    "ANTIGRAVITY_LS_ADDRESS", "ANTIGRAVITY_CSRF_TOKEN", "ANTIGRAVITY_PROJECT_ID",
    "ANTIGRAVITY_CONVERSATION_ID", "ANTIGRAVITY_EXECUTABLE_DATA_DIR",
)


def _directory(root: Path) -> Path:
    return resolve_allowed_path(runtime_dir(root) / "startup", label="native startup directory")


def startup_status(root: Path) -> dict:
    directory = _directory(root)
    result = {"record": None, "process_verified": False, "heartbeat_fresh": False,
              "observed": False, "errors": []}
    try:
        status_file = resolve_allowed_path(directory / "status.json", label="native startup status")
        if not status_file.is_file():
            return result
        record = read_json(status_file)
        if not isinstance(record, dict) or record.get("root") != str(root):
            raise ValueError("Startup status belongs to another checkout or format")
        result["record"] = record
        timestamp = record.get("at")
        if isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool):
            result["heartbeat_fresh"] = 0 <= datetime.now(UTC).timestamp() - timestamp <= 90
        lock_file = resolve_allowed_path(directory / "supervisor.lock", label="native supervisor lock")
        if lock_file.is_file():
            lock = read_json(lock_file)
            pid, started = lock.get("pid"), lock.get("started")
            result["process_verified"] = (
                isinstance(pid, int) and not isinstance(pid, bool)
                and isinstance(started, int) and not isinstance(started, bool) and started > 0
                and pid == record.get("pid") and started == record.get("started")
                and process_started(pid) == started
            )
        result["observed"] = result["process_verified"] and result["heartbeat_fresh"]
    except (OSError, ValueError, TypeError, AttributeError) as error:
        result["errors"].append("Native startup evidence could not be inspected: " + str(error))
    return result


def _native_environment(root: Path) -> dict:
    expected = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    resolve_allowed_executable(expected, label="native startup Python")
    resolve_allowed_executable(sys.executable, label="active startup Python")
    valid = (sys.version_info >= (3, 13) and sys.prefix != sys.base_prefix
             and resolve_allowed_path(sys.prefix, label="active Python prefix") == root / ".venv"
             and Path(sys.executable).absolute() == expected.absolute())
    if not valid:
        raise ValueError("Run finalize with this checkout's .venv Python; do not recreate the existing environment")
    return {"path": str(expected), "verified": True}


def acceptance_plan(root: Path, strict: dict) -> dict:
    if controller_enabled(root):
        return {"version": 2, "root": str(root), "kind": "native_controller_startup",
                "native_ready": strict["ready"], "creates_conversations": False,
                "native_script": "workflows/native_start.py", "cwd": str(root), "args": {"root": str(root)},
                "workflow_sha256": file_hash(root / "workflows/native_start.py"),
                "separate_app_projects_required": False, "conversation_api_environment_required": False,
                "instructions": [
                    "Use the existing normal Gemini B conversation; preserve all local installation and archive files.",
                    "Run the pinned native_start.py through native run_workflow with the explicit B Cwd and args.root.",
                    "The workflow binds its actual conversation UUID and checks both custom worker profiles through finish.",
                    "Do not create operator receipts, six projects, fabricated model metadata or another sidecar.",
                    "Continue through the first real research delivery; diagnose and repair locally with ag-native-maintain.",
                ], "errors": strict["errors"]}
    from lab.native.bootstrap import READINESS_CHECKS
    lanes = {}
    for lane in LANES:
        model, effort = expected_lane(root, lane)
        observed = strict["checks"]["lanes"].get(lane, {})
        lanes[lane] = {
            "workspace": str(lane_dir(root, lane)), "model": model, "effort": effort,
            "ready": observed.get("ready") is True, "errors": observed.get("errors", []),
            "registration_template": {
                "conversation_id": None, "expected_model": model, "expected_effort": effort,
                "observed_model": None, "observed_effort": None, "custom_agent": False,
                "source": None, "metadata": {},
            },
            "isolation_template": {
                "source": None, "conversation_id": None, "workspace": str(lane_dir(root, lane)),
                "workflow_sha256": file_hash(root / "workflows/native_task.py"),
                "checks": {name: False for name in READINESS_CHECKS}, "metadata": {},
            },
            "smoke": {"script": "workflows/native_smoke.py", "launcher": "native run_workflow",
                      "expected_sha256": file_hash(root / "workflows/native_smoke.py")},
        }
    return {
        "version": 1, "root": str(root), "kind": "unverified_setup_plan",
        "native_ready": strict["ready"], "creates_conversations": False,
        "templates_are_evidence": False, "first_acceptance_lane": "analysis-carbon",
        "lanes": lanes,
        "instructions": [
            "Keep the completed local environment, independent archive, queue and copy checkpoints.",
            "Read docs/13-antigravity-son-adimlar.md; finish only the missing native acceptance steps.",
            "First verify one isolated App project with real file and terminal access checks and native smoke.",
            "Use actual installed native conversation tools or App UI; no undocumented project or model API.",
            "Fill receipt fields only from actual native metadata or completed operator verification.",
            "These null/false templates cannot register or verify a lane and must never be treated as evidence.",
            "Register verified normal conversations and isolation receipts using the existing native CLI.",
            "The App supervisor waits without model calls and hands off only after strict preflight passes.",
        ],
    }


def finalize(root: Path, config_home: Path | None = None) -> dict:
    from lab.native.bootstrap import host_policy, install_sidecar, preflight, refresh_workspaces, runtime_status
    root = resolve_allowed_path(root, label="native repository")
    policy = host_policy()
    if not policy["ready"]:
        return {"state": "blocked_host_policy", "host_policy": policy, "local_ready": False,
                "native_ready": False, "running_observed": False}
    environment = _native_environment(root)
    receipt_path = resolve_allowed_path(root / "state/native_installation.json", label="native installation receipt")
    if not receipt_path.is_file():
        return {"state": "blocked_local_setup", "local_ready": False, "native_ready": False,
                "running_observed": False, "error": "Complete local setup once before finalize"}
    installation = read_json(receipt_path)
    offline = preflight(root)
    needs_refresh = (
        installation.get("current_source_identity", {}).get("source_hash") != source_identity(root)["source_hash"]
        or any(not item.get("ready") for item in offline["checks"].get("lanes", {}).values())
    )
    refreshed = refresh_workspaces(root) if needs_refresh else {"changed": False}
    controller_setup = None
    if controller_enabled(root):
        from lab.native.controller import prepare
        controller_setup = prepare(root)
    offline = preflight(root)
    if not offline["ready"]:
        return {"state": "blocked_local_preflight", "local_ready": False, "native_ready": False,
                "running_observed": False, "preflight": offline, "workspaces": refreshed}
    strict = preflight(root, strict=True)
    directory = _directory(root)
    plan_file = resolve_allowed_path(directory / "acceptance-plan.json", label="native acceptance plan")
    atomic_write_json(plan_file, acceptance_plan(root, strict))
    sidecar = install_sidecar(root, config_home=config_home, supervised=True)
    status = runtime_status(root)
    return {
        "state": "finalization_prepared", "local_ready": True, "native_ready": strict["ready"],
        "running_observed": status["service_verified_running"], "python_environment": environment,
        "workspaces": refreshed, "sidecar": sidecar, "startup": startup_status(root),
        "controller_setup": controller_setup,
        "acceptance_plan": str(plan_file), "strict_preflight": strict,
        "archive_recopy_performed": False, "persistent_environment_modified": False,
        "next_action": "Observe the registered App sidecar and complete only missing real native acceptance",
    }


def _readiness(root: Path) -> dict:
    from lab.native.bootstrap import preflight, runtime_status
    offline = preflight(root)
    strict = preflight(root, strict=True) if offline["ready"] else None
    environment = native_process_environment()
    executable = shutil.which("agentapi", path=environment["PATH"])
    if executable is not None:
        resolve_allowed_executable(executable, label="native App transport")
    status = runtime_status(root)
    if paths_for(root).stop.is_file():
        state = "paused"
    elif not offline["ready"]:
        state = "waiting_local_preflight"
    elif not strict["ready"]:
        state = "waiting_native_acceptance"
    elif executable is None:
        state = "waiting_native_transport"
    elif status["service_observation"]["broker_process_verified"]:
        state = "observing_existing_broker"
    else:
        state = "research_handoff"
    return {
        "state": state, "root": str(root), "local_ready": offline["ready"],
        "native_ready": bool(strict and strict["ready"]),
        "agentapi_available": executable is not None,
        "native_context_present": {key: bool(os.environ.get(key)) for key in NATIVE_CONTEXT_KEYS},
        "conversation_api_connection_verified": False,
        "running_observed": status["service_verified_running"],
        "errors": offline["errors"] if strict is None else strict["errors"],
        "pending_lanes": {lane: item for lane, item in (strict or offline)["checks"].get("lanes", {}).items()
                          if not item.get("ready")},
    }


def supervise(root: Path, *, once: bool = False) -> dict:
    from lab.native.bootstrap import host_policy
    root = resolve_allowed_path(root, label="native repository")
    policy = host_policy()
    if not policy["ready"]:
        return {"state": "blocked_host_policy", "host_policy": policy,
                "local_ready": False, "native_ready": False, "running_observed": False}
    directory = _directory(root)
    status_file = resolve_allowed_path(directory / "status.json", label="native startup status")
    lock_file = resolve_allowed_path(directory / "supervisor.lock", label="native supervisor lock")
    if lock_file.is_file() and FileLock(lock_file, stale_seconds=300, timeout=0).holder_alive() is not False:
        return {"state": "supervisor_already_registered", "startup": startup_status(root)}
    lock = FileLock(lock_file, stale_seconds=300, timeout=0)
    stopped = threading.Event()
    guard = threading.Lock()
    current = {"state": "inspecting_native_setup", "root": str(root)}
    code_hash = source_identity(root)["source_hash"]

    def record() -> None:
        with guard:
            atomic_write_json(status_file, {**current, "code_hash": code_hash, "at": time.time(), "pid": os.getpid(),
                                           "started": process_started(os.getpid())})

    def heartbeat() -> None:
        while not stopped.wait(15):
            lock.refresh()
            record()

    with lock:
        thread = threading.Thread(target=heartbeat, daemon=True)
        record()
        thread.start()
        try:
            while True:
                observed = _readiness(root)
                if controller_enabled(root):
                    from lab.native.maintenance import maintenance_tick
                    from lab.native.quota_shutdown import evaluate_quota_shutdown
                    observed["maintenance"] = maintenance_tick(root, observed)
                    if observed["maintenance"].get("blocks_research") and observed["state"] != "paused":
                        observed["state"] = "maintenance_required"
                    quota_shutdown = evaluate_quota_shutdown(root, observed)
                    if quota_shutdown.get("enabled"):
                        observed["quota_shutdown"] = quota_shutdown
                with guard:
                    current = observed
                record()
                if (source_identity(root)["source_hash"] != code_hash
                        and not observed.get("running_observed") and not once):
                    from lab.native.bootstrap import runtime_status
                    if not runtime_status(root)["queue"]["active_lanes"]:
                        return {**observed, "state": "restart_required"}
                if observed["state"] == "research_handoff":
                    from lab.native.broker import run
                    result = run(root, once=once)
                    if once:
                        return {**observed, "broker": result}
                elif once:
                    return observed
                stopped.wait(max(2, min(60, int(settings(root)["runtime"].get("startup_poll_seconds", 15)))))
        finally:
            stopped.set()
            thread.join(timeout=2)
