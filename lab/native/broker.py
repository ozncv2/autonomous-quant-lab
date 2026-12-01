import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time

from lab.native.apply import apply_result, validate_result
from lab.native.contracts import TerminalEvidence
from lab.native.planner import plan
from lab.native.processes import WorkerPool
from lab.native.queue import ConflictError, QueueError, StaleAttemptError
from lab.native.settings import assert_branch, controller_enabled, file_hash, lane_dir, runtime_dir, settings, source_identity
from lab.native.tasks import queue_for, remember
from lab.native_host import native_process_environment
from lab.paths import paths_for
from lab.store import FileLock, atomic_write_json, process_started, read_json


def read_native_json(path: Path) -> dict:
    if path.is_symlink() or path.stat().st_size > 20_000_000:
        raise ValueError("Invalid native output file")
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("Duplicate JSON field")
            result[key] = value
        return result
    def constant(value):
        raise ValueError("Nonfinite JSON number")
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    except RecursionError:
        raise ValueError("Native output nesting exceeds the supported JSON depth") from None
    if not isinstance(value, dict):
        raise ValueError("Native output must be a JSON object")
    return value


class Broker:
    def __init__(self, root: Path, *, transport=None, workers=None):
        self.root = root.resolve()
        self.queue = queue_for(self.root)
        self.workers = workers or WorkerPool(self.root)
        self.transport = transport or self._send
        self.config = settings(self.root)["runtime"]
        self.last_publish = 0.0

    def _send(self, conversation_id: str, prompt: str) -> dict:
        environment = native_process_environment()
        executable = shutil.which("agentapi", path=environment["PATH"])
        if executable is None:
            raise FileNotFoundError("agentapi is available only inside the native Antigravity App sidecar")
        result = subprocess.run([executable, "send-message", conversation_id, prompt], cwd=self.root,
                                env=environment, capture_output=True, text=True, timeout=30, shell=False)
        if result.returncode:
            raise RuntimeError("Native delivery returned an ambiguous error: " + result.stderr[-2000:])
        return {"delivered": True, "returncode": result.returncode}

    def _recovery(self, job, attempt) -> None:
        if paths_for(self.root).stop.is_file():
            return
        marker = runtime_dir(self.root) / "recovery_requests" / f"{attempt.attempt_id}.json"
        if marker.is_file() and time.time() - read_json(marker)["sent_at"] < 1800:
            return
        relative = f"outbox/{job.task_id}/{attempt.attempt_id}/receipt.json"
        if controller_enabled(self.root):
            relative = str(lane_dir(self.root, job.lane) / relative)
        prompt = (
            "Reconcile this native task using the installed native conversation/task status capability, "
            "without launching another model worker or reading transcripts. Task=" + job.task_id
            + " attempt=" + attempt.attempt_id + " payload_hash=" + job.payload_hash
            + ". A lease or transport timeout does not prove termination. If real native metadata proves "
            "completed, failed, cancelled or not_started, atomically write a TerminalEvidence JSON receipt to "
            + relative + " with source=native_metadata, task_id, attempt_id, payload_hash, terminal_state, "
            "workflow_sha256=" + job.payload["hashes"]["workflow_sha256"]
            + ", and metadata containing the actual observed native evidence and conversation_id. "
            "If still active or unknown, leave the lane occupied. Do not fabricate operator verification. "
            "If a completed result.json exists, include its exact file SHA256 as metadata.result_sha256."
        )
        atomic_write_json(marker, {"sent_at": time.time(), "task_id": job.task_id,
                                   "attempt_id": attempt.attempt_id, "state": "dispatching"})
        try:
            self.transport(attempt.lane_receipt.conversation_id, prompt)
            atomic_write_json(marker, {"sent_at": time.time(), "task_id": job.task_id,
                                       "attempt_id": attempt.attempt_id, "state": "delivered"})
        except (OSError, RuntimeError, subprocess.SubprocessError):
            atomic_write_json(marker, {"sent_at": time.time(), "task_id": job.task_id,
                                       "attempt_id": attempt.attempt_id, "state": "ambiguous"})
            return

    def collect(self) -> list[dict]:
        events = []
        self.queue.reap_expired()
        states = ["DISPATCHED", "RUNNING", "WAITING_NATIVE_TERMINATION", "RESULT_READY"]
        for job in self.queue.list_jobs(states=states, limit=10000):
            if not job.attempt_id:
                continue
            attempt = self.queue.get_attempt(job.attempt_id)
            directory = lane_dir(self.root, job.lane) / "outbox" / job.task_id / job.attempt_id
            receipt_path = directory / "receipt.json"
            result_path = directory / "result.json"
            try:
                workspace = lane_dir(self.root, job.lane)
                for path in (directory, *directory.parents):
                    if path == workspace.parent:
                        break
                    if path.is_symlink():
                        raise ValueError("Native outbox cannot contain symlinks")
                if receipt_path.is_file():
                    evidence = TerminalEvidence.model_validate(read_native_json(receipt_path)).model_dump()
                    if evidence.get("metadata", {}).get("conversation_id") != attempt.lane_receipt.conversation_id:
                        raise ValueError("Native receipt conversation identity mismatch")
                    if evidence.get("terminal_state") == "completed":
                        if not result_path.is_file():
                            raise ValueError("Completed native receipt lacks its result")
                        if evidence.get("metadata", {}).get("result_sha256") != file_hash(result_path):
                            raise ValueError("Native result file hash mismatch")
                        envelope = read_native_json(result_path)
                        if attempt.invalidated:
                            self.queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
                            if attempt.number >= int(self.config.get("max_task_attempts", 3)):
                                self.queue.defer(job.task_id, "FAILED", "Repeated expired native executions")
                            else:
                                self.queue.defer(job.task_id, "WAITING_QUOTA", "Expired execution retired safely",
                                                 time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
                            events.append({"task_id": job.task_id, "outcome": "late_result_retired"})
                            continue
                        self.queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
                        try:
                            validate_result(self.root, job, envelope["output"])
                            self.queue.submit_result(job.task_id, attempt.attempt_id, attempt.lease_token, envelope)
                        except (ValueError, KeyError, QueueError) as error:
                            self.queue.defer(job.task_id, "FAILED", f"Invalid native result: {error}")
                            events.append({"task_id": job.task_id, "outcome": "result_rejected", "error": str(error)})
                    else:
                        self.queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
                        if attempt.number >= int(self.config.get("max_task_attempts", 3)):
                            self.queue.defer(job.task_id, "FAILED", "Native execution failed after bounded retries")
                        else:
                            self.queue.defer(job.task_id, "WAITING_QUOTA", "Native execution ended without a result",
                                             time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
                elif job.state == "WAITING_NATIVE_TERMINATION" or (directory / "error.json").is_file():
                    if job.state != "WAITING_NATIVE_TERMINATION":
                        self.queue.defer(job.task_id, "WAITING_NATIVE_TERMINATION", "Native workflow requires terminal recovery")
                    self._recovery(self.queue.get(job.task_id), attempt)
            except (OSError, ValueError, KeyError, QueueError) as error:
                events.append({"task_id": job.task_id, "outcome": "receipt_rejected", "error": str(error)})
                if self.queue.get(job.task_id).state not in {"DONE", "APPLYING", "FAILED"}:
                    try:
                        self.queue.defer(job.task_id, "FAILED", f"Untrusted terminal receipt: {error}")
                    except QueueError:
                        pass
                if attempt.active:
                    self._recovery(self.queue.get(job.task_id), attempt)
        return events

    def apply_ready(self) -> list[dict]:
        applied = []
        for _ in range(50):
            job = self.queue.next_result()
            if job is None:
                break
            try:
                applied.append(apply_result(self.root, self.queue, job))
            except (ValueError, OSError, KeyError) as error:
                message = f"{type(error).__name__}: {error}"
                remember(self.root, f"application:{job.task_id}", message, hid=job.payload.get("hid"),
                         category="engineering")
                outcome = {"outcome": "application_failed", "task_id": job.task_id, "error": message}
                self.queue.mark_applied(job.task_id, outcome)
                applied.append(outcome)
        return applied

    def dispatch(self) -> list[dict]:
        if controller_enabled(self.root):
            from lab.native.controller import readiness
            from lab.native.maintenance import maintenance_status
            with FileLock(runtime_dir(self.root) / "control/binding.lock", stale_seconds=300, timeout=0):
                if maintenance_status(self.root)["blocks_research"] or not readiness(self.root)["ready"]:
                    return []
                return self._dispatch()
        return self._dispatch()

    def _dispatch(self) -> list[dict]:
        events = []
        for job in self.queue.ready():
            if paths_for(self.root).stop.is_file():
                break
            active = self.queue.status()["active_lanes"]
            if len(active) >= self.queue.max_active:
                break
            if job.lane in active:
                continue
            workspace = lane_dir(self.root, job.lane)
            try:
                workflow = workspace / "workflows/native_task.py"
                if any(path.is_symlink() for path in (workspace, workflow.parent, workflow)):
                    raise ValueError("Pinned lane workflow cannot traverse symlinks")
                if file_hash(workflow) != job.payload["hashes"]["workflow_sha256"]:
                    raise ValueError("Pinned lane workflow must be refreshed before dispatch")
                expected_source = job.payload["hashes"].get("source_hash")
                if expected_source and expected_source != source_identity(self.root)["source_hash"]:
                    raise ValueError("Framework source changed before dispatch; a fresh task is required")
            except (OSError, ValueError, KeyError) as error:
                self.queue.defer(job.task_id, "FAILED", "Lane workflow is unavailable before native dispatch: " + str(error))
                events.append({"task_id": job.task_id, "lane": job.lane,
                               "outcome": "dispatch_rejected", "error": str(error)})
                continue
            attempt = self.queue.claim(job.task_id, lease_seconds=int(self.config.get("lease_seconds", 7200)))
            relative = f"inbox/{job.task_id}/{attempt.attempt_id}/task.json"
            target = workspace / relative
            try:
                if file_hash(workspace / "workflows/native_task.py") != job.payload["hashes"]["workflow_sha256"]:
                    raise ValueError("Lane workflow differs from the pinned task workflow")
                for path in [target, *target.parents]:
                    if path == workspace.parent:
                        break
                    if path.is_symlink():
                        raise ValueError("Native inbox cannot contain symlinks")
                packet = {"task_id": job.task_id, "attempt_id": attempt.attempt_id,
                          "lease_token": attempt.lease_token, "payload_hash": job.payload_hash,
                          "workflow_sha256": job.payload["hashes"]["workflow_sha256"], "payload": job.payload}
                atomic_write_json(target, packet)
                atomic_write_json(workspace / "inbox/current.json", {"task_file": relative})
                prompt = (
                    "Use ag-native-task. Execute the unchanged pinned workflows/native_task.py via the "
                    "installed native run-workflow capability. Read inbox/current.json for task_file. "
                    "This is task " + job.task_id + " attempt " + attempt.attempt_id + ". "
                    "Do not use a custom agent, CLI model, provider API, external helper, trajectory or parent "
                    "history in the worker prompt. Built-in self uses inherited model/workspace. "
                    "Do not summarize the worker output in this conversation; report only task/attempt identifiers. "
                    "If native execution is interrupted, reconcile actual native task metadata before any rerun."
                )
                if controller_enabled(self.root):
                    prompt = (
                        "Use ag-native-task in this registered B controller. Run the unchanged canonical "
                        "workflows/native_task.py with native run_workflow, explicit Cwd=" + json.dumps(str(self.root))
                        + " and args=" + json.dumps({"lane": job.lane, "task_file": relative,
                            "control_file": (runtime_dir(self.root) / "control/controller.json").relative_to(self.root).as_posix()}) + ". "
                        "Task=" + job.task_id + " attempt=" + attempt.attempt_id + ". "
                        "Use the pinned research/data custom profile selected by the script. Do not execute the "
                        "strategy yourself, read peer outputs, include parent history, or ask the user. "
                        "Report only task/attempt IDs; results go directly to the deterministic controller. "
                        "On a native error first reconcile actual native task status and terminal evidence; "
                        "never clear an unknown attempt. Only after terminal reconciliation, claim any queued "
                        "maintenance incident and repair the B runtime with ag-native-maintain."
                    )
                delivery = self.transport(attempt.lane_receipt.conversation_id, prompt)
                atomic_write_json(target.parent / "dispatch.json", {"delivered_at": time.time(), **delivery})
                self.queue.mark_running(job.task_id, attempt.attempt_id, attempt.lease_token)
                events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "lane": job.lane})
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, QueueError) as error:
                self.queue.defer(job.task_id, "WAITING_NATIVE_TERMINATION", f"Ambiguous delivery: {error}")
                events.append({"task_id": job.task_id, "outcome": "waiting_native_termination", "error": str(error)})
        return events

    def tick(self, *, dispatch: bool = True, publish: bool = True) -> dict:
        if not controller_enabled(self.root):
            return self._tick(dispatch=dispatch, publish=publish)
        from lab.native.maintenance import maintenance_status, maintenance_tick
        with FileLock(runtime_dir(self.root) / "control/binding.lock", stale_seconds=300, timeout=0):
            maintenance = maintenance_status(self.root)
            if maintenance["state"] == "claimed":
                result = {"state": "stopped" if paths_for(self.root).stop.is_file() else "maintenance_required",
                          "at": time.time(), "root": str(self.root),
                          "pid": os.getpid(), "started": process_started(os.getpid()),
                          "queue": self.queue.status(), "workers": self.workers.status(), "errors": [],
                          "events": [], "applied": [], "deliveries": [], "publication": None,
                          "maintenance": maintenance}
                atomic_write_json(runtime_dir(self.root) / "service.json", result)
                return result
            result = self._tick(dispatch=dispatch, publish=publish)
        result["maintenance"] = maintenance_tick(self.root, result, transport=self.transport)
        if result["maintenance"]["blocks_research"] and result["state"] != "stopped":
            result["state"] = "maintenance_required"
        from lab.native.quota_shutdown import evaluate_quota_shutdown
        quota_shutdown = evaluate_quota_shutdown(self.root, result)
        if quota_shutdown.get("enabled"):
            result["quota_shutdown"] = quota_shutdown
        atomic_write_json(runtime_dir(self.root) / "service.json", result)
        return result

    def _tick(self, *, dispatch: bool = True, publish: bool = True) -> dict:
        assert_branch(self.root)
        self.workers.reconcile()
        oom_incidents = self.workers.oom_incidents() if hasattr(self.workers, "oom_incidents") else []
        events = self.collect()
        applied = self.apply_ready()
        stopped = paths_for(self.root).stop.is_file()
        controlled = controller_enabled(self.root)
        control = None
        maintenance = None
        if controlled:
            from lab.native.controller import readiness
            from lab.native.maintenance import maintenance_status
            control = readiness(self.root)
            maintenance = maintenance_status(self.root)
        oom_blocked = bool(oom_incidents)
        blocked = oom_blocked or (controlled and (not control["ready"] or maintenance["blocks_research"]))
        errors = [] if stopped or blocked else plan(self.root, self.queue, self.workers)
        if oom_incidents:
            errors = [*errors, *(item.get("error", "Worker OOM-killed") for item in oom_incidents)]
        deliveries = (self._dispatch() if controlled else self.dispatch()) if dispatch and not stopped and not blocked else []
        publication = None
        if publish and self.config.get("publish", True) and time.time() - self.last_publish >= 60:
            from lab.native.publish import publish as publish_evidence
            publication = publish_evidence(self.root)
            self.last_publish = time.time()
        result = {"state": "stopped" if stopped else "running", "at": time.time(),
                  "root": str(self.root), "pid": os.getpid(), "started": process_started(os.getpid()),
                  "queue": self.queue.status(), "workers": self.workers.status(),
                  "events": events, "applied": applied, "deliveries": deliveries,
                  "errors": errors, "publication": publication}
        if oom_incidents:
            result["oom_incidents"] = oom_incidents
        if controlled:
            result.update(native_ready=control["ready"], local_ready=True)
            if blocked and not stopped:
                result["state"] = "maintenance_required"
            if not control["ready"]:
                if not stopped:
                    result["state"] = "waiting_native_acceptance"
                result["errors"] = [*errors, *control["errors"]]
        elif oom_blocked and not stopped:
            result["state"] = "maintenance_required"
        atomic_write_json(runtime_dir(self.root) / "service.json", result)
        return result


def run(root: Path, *, once: bool = False) -> dict:
    from lab.native.bootstrap import preflight
    checks = preflight(root, strict=True)
    if not checks["ready"]:
        return {"state": "blocked_bootstrap", "preflight": checks}
    if shutil.which("agentapi", path=native_process_environment()["PATH"]) is None:
        return {"state": "blocked_native_transport", "error": "Run the installed App sidecar; agentapi is absent"}
    broker = Broker(root)
    lock = FileLock(runtime_dir(root) / "broker.lock", stale_seconds=300, timeout=0)
    with lock:
        stopped = threading.Event()
        def renew():
            while not stopped.wait(30):
                lock.refresh()
        heartbeat = threading.Thread(target=renew, daemon=True)
        heartbeat.start()
        try:
            while True:
                try:
                    result = broker.tick()
                except Exception as error:
                    result = {"state": "retrying", "error": f"{type(error).__name__}: {error}", "at": time.time(),
                              "root": str(root), "pid": os.getpid(), "started": process_started(os.getpid())}
                    atomic_write_json(runtime_dir(root) / "service.json", result)
                    if controller_enabled(root):
                        from lab.native.maintenance import maintenance_tick
                        result["maintenance"] = maintenance_tick(root, result, transport=broker.transport)
                if once:
                    return result
                if controller_enabled(root) and result.get("maintenance", {}).get("blocks_research"):
                    from lab.native.maintenance import _research_busy
                    if not _research_busy(root):
                        return {**result, "state": "stopped" if paths_for(root).stop.is_file() else "maintenance_required"}
                time.sleep(max(1, int(broker.config.get("poll_seconds", 10))))
        finally:
            stopped.set()
            heartbeat.join(timeout=2)
