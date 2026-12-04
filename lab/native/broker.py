import json
import os
from pathlib import Path
import shutil
import subprocess
import threading
import time

from lab.native.agy_cli import (
    CliPool,
    FALLBACK_ELIGIBLE_ERRORS,
    has_memory_headroom,
    profile_sha256,
    quota_gate,
    record_opus_cooldown,
    runner_sha256,
)
from lab.native.apply import apply_result, validate_result
from lab.native.contracts import BatchReceipt, TerminalEvidence
from lab.native.planner import plan
from lab.native.processes import WorkerPool
from lab.native.queue import ConflictError, QueueError, StaleAttemptError
from lab.native.settings import (
    agy_cli_role_config,
    assert_branch,
    controller_enabled,
    file_hash,
    lane_dir,
    llm_parallelism,
    runtime_dir,
    settings,
    source_identity,
)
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
    def __init__(self, root: Path, *, transport=None, workers=None, cli_pool=None, quota_query=None):
        self.root = root.resolve()
        self.queue = queue_for(self.root)
        self.workers = workers or WorkerPool(self.root)
        self.transport = transport or self._send
        self.cli_pool = cli_pool or CliPool(self.root)
        self.quota_query = quota_query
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

    def _batch_recovery(self, batch) -> None:
        if paths_for(self.root).stop.is_file():
            return
        marker = runtime_dir(self.root) / "recovery_requests" / f"{batch.batch_id}.json"
        if marker.is_file() and time.time() - read_json(marker)["sent_at"] < 1800:
            return
        batch_dir = runtime_dir(self.root) / "batches" / batch.batch_id
        receipt_target = str(batch_dir / "batch_receipt.json")
        members = self.queue.batch_members(batch.batch_id)
        member_summary = ", ".join(
            f"(ordinal={m['ordinal']}, lane={m['lane']}, task={m['task_id']}, attempt={m['attempt_id']}, payload_hash={m['payload_hash']})"
            for m in members
        )
        prompt = (
            "Reconcile this native parallel batch using the installed native conversation/task status capability, "
            "without launching another model worker or reading transcripts. Batch=" + batch.batch_id
            + " manifest_hash=" + batch.manifest_hash + " invocation_nonce=" + batch.invocation_nonce
            + " members=[" + member_summary + "]. "
            "A lease or transport timeout does not prove termination. First reconcile any unresolved member receipts "
            "in their lane outbox directories using source=native_metadata. Only when real native metadata proves "
            "every member is terminal (and for not_started, proves the original pending invocation cannot start later), "
            "atomically write a BatchReceipt JSON with version=1, source=native_metadata, matching batch_id, manifest_hash, "
            "controller_id, source_hash, workflow_sha256, invocation_nonce, and exact member receipt/result SHA256 hashes to "
            + receipt_target + ". If still active or unknown, leave the batch open and do not fabricate verification."
        )
        atomic_write_json(marker, {"sent_at": time.time(), "batch_id": batch.batch_id, "state": "dispatching"})
        try:
            self.transport(batch.controller_id, prompt)
            atomic_write_json(marker, {"sent_at": time.time(), "batch_id": batch.batch_id, "state": "delivered"})
        except (OSError, RuntimeError, subprocess.SubprocessError):
            atomic_write_json(marker, {"sent_at": time.time(), "batch_id": batch.batch_id, "state": "ambiguous"})
            return

    def _safe_batch_dir(self, batch_id: str) -> Path:
        base = runtime_dir(self.root)
        target = base / "batches" / batch_id
        for path in (target, target.parent):
            if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
                raise ValueError("Native batch directory cannot contain symlinks")
        return target

    def _collect_active_batch(self, events: list[dict]) -> None:
        batch = self.queue.active_batch()
        if batch is None:
            return
        if batch.state == "RESERVED":
            self.queue.abort_batch_unsent(batch.batch_id, "Recovered unsent batch reservation before send intent")
            events.append({"batch_id": batch.batch_id, "outcome": "aborted_unsent"})
            return
        try:
            batch_dir = self._safe_batch_dir(batch.batch_id)
            receipt_path = batch_dir / "batch_receipt.json"
            if receipt_path.is_file():
                raw = read_native_json(receipt_path)
                evidence = BatchReceipt.model_validate(raw)
                if evidence.metadata.get("conversation_id") not in (None, batch.controller_id):
                    raise ValueError("Batch receipt conversation identity mismatch")
                if evidence.source == "workflow_return" and evidence.metadata.get("conversation_id") != batch.controller_id:
                    raise ValueError("Workflow batch receipt lacks controller conversation identity")
                for member in evidence.members:
                    outbox = lane_dir(self.root, member.lane) / "outbox" / member.task_id / member.attempt_id
                    child_receipt = outbox / "receipt.json"
                    if not child_receipt.is_file() or file_hash(child_receipt) != member.receipt_sha256:
                        raise ValueError("Batch member receipt file hash mismatch")
                    if member.terminal_state == "completed":
                        child_result = outbox / "result.json"
                        if not child_result.is_file() or file_hash(child_result) != member.result_sha256:
                            raise ValueError("Batch member result file hash mismatch")
                self.queue.close_batch(batch.batch_id, evidence)
                events.append({"batch_id": batch.batch_id, "outcome": "batch_closed"})
                return
        except (OSError, ValueError, KeyError, QueueError) as error:
            self.queue.mark_batch_reconciling(batch.batch_id, f"Untrusted batch receipt: {error}")
            events.append({"batch_id": batch.batch_id, "outcome": "batch_receipt_rejected", "error": str(error)})
            self._batch_recovery(self.queue.get_batch(batch.batch_id))
            return

        members = self.queue.batch_members(batch.batch_id)
        attempts = [self.queue.get_attempt(item["attempt_id"]) for item in members]
        all_terminal = bool(attempts) and all((not item.active) and (item.terminal_evidence is not None) for item in attempts)
        any_needs_recovery = False
        for item in members:
            job = self.queue.get(item["task_id"])
            error_file = lane_dir(self.root, item["lane"]) / "outbox" / item["task_id"] / item["attempt_id"] / "error.json"
            if job.state == "WAITING_NATIVE_TERMINATION" or error_file.is_file():
                any_needs_recovery = True
                break
        if all_terminal:
            batch_dir = self._safe_batch_dir(batch.batch_id)
            recovered = {
                "version": 1,
                "source": "broker_reconstruction",
                "batch_id": batch.batch_id,
                "manifest_hash": batch.manifest_hash,
                "controller_id": batch.controller_id,
                "invocation_nonce": batch.invocation_nonce,
                "reconstructed_at": time.time(),
                "members": [
                    {
                        "ordinal": item["ordinal"],
                        "task_id": item["task_id"],
                        "attempt_id": item["attempt_id"],
                        "lane": item["lane"],
                        "terminal_state": attempt.terminal_evidence.terminal_state if attempt.terminal_evidence else None,
                    }
                    for item, attempt in zip(members, attempts, strict=True)
                ],
            }
            atomic_write_json(batch_dir / "recovered_manifest.json", recovered)
            self.queue.mark_batch_reconciling(batch.batch_id, "All batch members terminated without final batch_receipt.json")
            events.append({"batch_id": batch.batch_id, "outcome": "batch_missing_final_receipt"})
            self._batch_recovery(self.queue.get_batch(batch.batch_id))
        elif any_needs_recovery or batch.state == "RECONCILING":
            if batch.state != "RECONCILING":
                self.queue.mark_batch_reconciling(batch.batch_id, "Batch member requires native terminal reconciliation")
            self._batch_recovery(self.queue.get_batch(batch.batch_id))

    def _verify_cli_observation(self, attempt, evidence: dict) -> None:
        meta = evidence.get("metadata") or {}
        expected_model = attempt.attempt_metadata.get("model")
        observed_model = meta.get("observed_model")
        if expected_model and observed_model != expected_model:
            raise ValueError("CLI receipt observed model mismatch")
        conv_id = meta.get("conversation_id")
        if not isinstance(conv_id, str) or not conv_id:
            raise ValueError("Completed CLI receipt lacks conversation_id")
        obs_path = runtime_dir(self.root) / "control" / "observations" / f"{conv_id}.json"
        if obs_path.is_file():
            obs = read_json(obs_path)
            if obs.get("source") != "native_hook" or obs.get("conversation_id") != conv_id:
                raise ValueError("CLI hook observation identity mismatch")
            if expected_model and obs.get("observed_model") != expected_model:
                raise ValueError("CLI hook observed model does not match expected model")
            if obs.get("cli_attempt_id") != attempt.attempt_id:
                raise ValueError("CLI hook observation belongs to another attempt")
            nonce_sha = meta.get("nonce_sha256")
            if nonce_sha and obs.get("cli_nonce_sha256") != nonce_sha:
                raise ValueError("CLI hook observation nonce mismatch")

    def _collect_cli_attempt(self, job, attempt, directory: Path, receipt_path: Path, result_path: Path, events: list[dict]) -> None:
        self.cli_pool.reconcile(job, attempt)
        if not receipt_path.is_file():
            return
        evidence = TerminalEvidence.model_validate(read_native_json(receipt_path)).model_dump()
        if evidence["source"] != "agy_cli":
            raise ValueError("CLI attempt requires agy_cli terminal evidence")
        if evidence["terminal_state"] == "completed":
            self._verify_cli_observation(attempt, evidence)
            if not result_path.is_file():
                raise ValueError("Completed CLI receipt lacks its result")
            if evidence.get("metadata", {}).get("result_sha256") != file_hash(result_path):
                raise ValueError("CLI result file hash mismatch")
            envelope = read_native_json(result_path)
            if attempt.invalidated:
                self.queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
                if self.queue.non_quota_attempt_count(job.task_id) >= int(self.config.get("max_task_attempts", 3)):
                    self.queue.defer(job.task_id, "FAILED", "Repeated expired CLI executions")
                else:
                    self.queue.defer(job.task_id, "WAITING_QUOTA", "Expired CLI execution retired safely",
                                     time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
                events.append({"task_id": job.task_id, "outcome": "late_result_retired"})
                return
            self.queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
            try:
                validate_result(self.root, job, envelope["output"])
                self.queue.submit_result(job.task_id, attempt.attempt_id, attempt.lease_token, envelope)
            except (ValueError, KeyError, QueueError) as error:
                self.queue.defer(job.task_id, "FAILED", f"Invalid CLI result: {error}")
                events.append({"task_id": job.task_id, "outcome": "result_rejected", "error": str(error)})
            return
        meta = evidence.get("metadata") or {}
        error_class = str(meta.get("error_class") or "transport")
        if error_class == "quota":
            record_opus_cooldown(self.root, query_fn=self.quota_query, reason="opus_quota_exhausted")
        role_cfg = agy_cli_role_config(self.root, job.kind, job.lane)
        routing = self.queue.get_job_routing(job.task_id)
        fallback_allowed = (role_cfg["fallback"] if role_cfg else True) and routing["fallback_count"] == 0
        if error_class in FALLBACK_ELIGIBLE_ERRORS and fallback_allowed:
            self.queue.record_backend_fallback(
                job.task_id,
                attempt.attempt_id,
                evidence,
                f"Opus CLI {error_class}; falling back to Gemini controller",
            )
            events.append({
                "task_id": job.task_id,
                "attempt_id": attempt.attempt_id,
                "outcome": "cli_fallback_to_native",
                "error_class": error_class,
            })
            return
        self.queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
        if error_class == "quota":
            state_data = quota_gate(self.root, query_fn=self.quota_query)
            retry_at = state_data.get("cooldown_until") or (time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
            self.queue.defer(job.task_id, "WAITING_QUOTA", "Opus CLI quota exhausted without fallback", retry_at)
            events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "outcome": "cli_waiting_quota"})
            return
        if self.queue.non_quota_attempt_count(job.task_id) >= int(self.config.get("max_task_attempts", 3)):
            self.queue.defer(job.task_id, "FAILED", f"CLI execution failed after bounded retries ({error_class})")
        else:
            self.queue.defer(job.task_id, "WAITING_QUOTA", f"CLI execution ended without a result ({error_class})",
                             time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
        events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "outcome": "cli_failed", "error_class": error_class})

    def collect(self) -> list[dict]:
        events = []
        self.queue.reap_expired()
        early_batch = self.queue.active_batch()
        if early_batch is not None and early_batch.state == "RESERVED":
            self.queue.abort_batch_unsent(early_batch.batch_id, "Recovered unsent batch reservation before send intent")
            events.append({"batch_id": early_batch.batch_id, "outcome": "aborted_unsent"})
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
                if attempt.backend == "agy_cli":
                    self._collect_cli_attempt(job, attempt, directory, receipt_path, result_path, events)
                    continue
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
                            if self.queue.non_quota_attempt_count(job.task_id) >= int(self.config.get("max_task_attempts", 3)):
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
                        if self.queue.non_quota_attempt_count(job.task_id) >= int(self.config.get("max_task_attempts", 3)):
                            self.queue.defer(job.task_id, "FAILED", "Native execution failed after bounded retries")
                        else:
                            self.queue.defer(job.task_id, "WAITING_QUOTA", "Native execution ended without a result",
                                             time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
                elif job.state == "WAITING_NATIVE_TERMINATION" or (directory / "error.json").is_file():
                    if job.state != "WAITING_NATIVE_TERMINATION":
                        self.queue.defer(job.task_id, "WAITING_NATIVE_TERMINATION", "Native workflow requires terminal recovery")
                    member_batch = self.queue.batch_for_attempt(attempt.attempt_id)
                    if member_batch is not None and member_batch.active:
                        if member_batch.state in ("SEND_INTENT", "INFLIGHT"):
                            self.queue.mark_batch_reconciling(member_batch.batch_id, "Batch member requires native terminal recovery")
                    else:
                        self._recovery(self.queue.get(job.task_id), attempt)
            except (OSError, ValueError, KeyError, QueueError) as error:
                events.append({"task_id": job.task_id, "outcome": "receipt_rejected", "error": str(error)})
                if self.queue.get(job.task_id).state not in {"DONE", "APPLYING", "FAILED"}:
                    try:
                        self.queue.defer(job.task_id, "FAILED", f"Untrusted terminal receipt: {error}")
                    except QueueError:
                        pass
                if attempt.active and attempt.backend != "agy_cli":
                    member_batch = self.queue.batch_for_attempt(attempt.attempt_id)
                    if member_batch is not None and member_batch.active:
                        if member_batch.state in ("SEND_INTENT", "INFLIGHT"):
                            self.queue.mark_batch_reconciling(member_batch.batch_id, f"Batch member receipt rejected: {error}")
                    else:
                        self._recovery(self.queue.get(job.task_id), attempt)
        self._collect_active_batch(events)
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

    def _select_batch_pair(self, ready_jobs: list) -> tuple[str, str, list] | None:
        if not controller_enabled(self.root) or llm_parallelism(self.root) < 2 or len(ready_jobs) < 2:
            return None
        first = ready_jobs[0]
        if first.kind in {"idea", "critique"}:
            partners = {"analysis-carbon": "analysis-neon", "analysis-neon": "analysis-carbon"}
            other_lane = partners.get(first.lane)
            round_id = first.payload.get("round_id")
            if other_lane and round_id:
                for candidate in ready_jobs[1:]:
                    if (candidate.kind == first.kind and candidate.lane == other_lane
                            and candidate.payload.get("round_id") == round_id):
                        pair = sorted([first, candidate], key=lambda item: 0 if item.lane == "analysis-carbon" else 1)
                        return first.kind, round_id, pair
        elif first.kind == "audit":
            partners = {"audit-carbon": "audit-neon", "audit-neon": "audit-carbon"}
            other_lane = partners.get(first.lane)
            hid = first.payload.get("hid")
            cid = first.payload.get("hashes", {}).get("candidate_id")
            if other_lane and hid and cid:
                for candidate in ready_jobs[1:]:
                    if (candidate.kind == "audit" and candidate.lane == other_lane
                            and candidate.payload.get("hid") == hid
                            and candidate.payload.get("hashes", {}).get("candidate_id") == cid):
                        pair = sorted([first, candidate], key=lambda item: 0 if item.lane == "audit-carbon" else 1)
                        neon_job = pair[1]
                        if agy_cli_role_config(self.root, "audit", "audit-neon") is not None:
                            routing = self.queue.get_job_routing(neon_job.task_id)
                            if routing["preferred_backend"] != "native":
                                gate = quota_gate(self.root, query_fn=self.quota_query)
                                if gate["allow"]:
                                    return None
                        return "audit", f"{hid}:{cid}", pair
        return None

    def _dispatch_batch(self, pair_kind: str, group_key: str, jobs: list) -> list[dict]:
        events = []
        current_source = source_identity(self.root)["source_hash"]
        canonical_workflow = file_hash(self.root / "workflows/native_task.py")
        rejected = False
        for job in jobs:
            workspace = lane_dir(self.root, job.lane)
            try:
                workflow = workspace / "workflows/native_task.py"
                if any(path.is_symlink() for path in (workspace, workflow.parent, workflow)):
                    raise ValueError("Pinned lane workflow cannot traverse symlinks")
                if file_hash(workflow) != job.payload["hashes"]["workflow_sha256"] or canonical_workflow != job.payload["hashes"]["workflow_sha256"]:
                    raise ValueError("Pinned lane workflow must be refreshed before dispatch")
                expected_source = job.payload["hashes"].get("source_hash")
                if expected_source and expected_source != current_source:
                    raise ValueError("Framework source changed before dispatch; a fresh task is required")
            except (OSError, ValueError, KeyError) as error:
                self.queue.defer(job.task_id, "FAILED", "Lane workflow is unavailable before native dispatch: " + str(error))
                events.append({"task_id": job.task_id, "lane": job.lane,
                               "outcome": "dispatch_rejected", "error": str(error)})
                rejected = True
        if rejected or paths_for(self.root).stop.is_file():
            return events
        controller = self.queue.read_controller()
        if controller is None:
            return events
        acceptance_sha = controller.metadata["acceptance_sha256"]
        batch, attempts = self.queue.claim_batch(
            [job.task_id for job in jobs],
            pair_kind=pair_kind,
            group_key=group_key,
            source_hash=current_source,
            workflow_sha256=canonical_workflow,
            acceptance_sha256=acceptance_sha,
            lease_seconds=int(self.config.get("lease_seconds", 7200)),
            max_batch=llm_parallelism(self.root),
        )
        sent_intent = False
        try:
            for job, attempt in zip(jobs, attempts, strict=True):
                workspace = lane_dir(self.root, job.lane)
                if file_hash(workspace / "workflows/native_task.py") != job.payload["hashes"]["workflow_sha256"]:
                    raise ValueError("Lane workflow differs from the pinned task workflow")
                relative = f"inbox/{job.task_id}/{attempt.attempt_id}/task.json"
                target = workspace / relative
                for path in [target, *target.parents]:
                    if path == workspace.parent:
                        break
                    if path.is_symlink():
                        raise ValueError("Native inbox cannot contain symlinks")
                packet = {
                    "task_id": job.task_id,
                    "attempt_id": attempt.attempt_id,
                    "lease_token": attempt.lease_token,
                    "payload_hash": job.payload_hash,
                    "workflow_sha256": job.payload["hashes"]["workflow_sha256"],
                    "payload": job.payload,
                }
                atomic_write_json(target, packet)
            batch_dir = self._safe_batch_dir(batch.batch_id)
            manifest_path = batch_dir / "manifest.json"
            atomic_write_json(manifest_path, batch.manifest)
            if paths_for(self.root).stop.is_file():
                self.queue.abort_batch_unsent(batch.batch_id, "STOP appeared before batch send intent")
                events.append({"batch_id": batch.batch_id, "outcome": "aborted_unsent"})
                return events
            self.queue.mark_batch_send_intent(batch.batch_id)
            sent_intent = True
            batch_rel = manifest_path.relative_to(self.root).as_posix()
            control_rel = (runtime_dir(self.root) / "control/controller.json").relative_to(self.root).as_posix()
            member_desc = ", ".join(f"{j.lane}:{j.task_id}/{a.attempt_id}" for j, a in zip(jobs, attempts, strict=True))
            prompt = (
                "Use ag-native-task in this registered B controller. Run the unchanged canonical "
                "workflows/native_task.py with native run_workflow, explicit Cwd=" + json.dumps(str(self.root))
                + " and args=" + json.dumps({"batch_file": batch_rel, "control_file": control_rel}) + ". "
                "Batch=" + batch.batch_id + " members=[" + member_desc + "]. "
                "The script runs both independent workers in parallel using their pinned research/data custom profiles "
                "with separate clean contexts and writes per-child results/receipts followed by final batch_receipt.json. "
                "Do not execute strategies yourself, mix peer outputs, include parent history, or ask the user. "
                "Report only batch/task/attempt IDs; results go directly to the deterministic controller. "
                "On a native error first reconcile actual native task status and terminal evidence; never clear an unknown batch."
            )
            delivery = self.transport(batch.controller_id, prompt)
            atomic_write_json(batch_dir / "dispatch.json", {"delivered_at": time.time(), **delivery})
            self.queue.mark_batch_inflight(batch.batch_id)
            events.append({
                "batch_id": batch.batch_id,
                "pair_kind": pair_kind,
                "group_key": group_key,
                "members": [{"task_id": j.task_id, "attempt_id": a.attempt_id, "lane": j.lane} for j, a in zip(jobs, attempts, strict=True)],
            })
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, QueueError) as error:
            if not sent_intent:
                self.queue.abort_batch_unsent(batch.batch_id, f"Aborted unsent batch before send intent: {error}")
                events.append({"batch_id": batch.batch_id, "outcome": "aborted_unsent", "error": str(error)})
            else:
                self.queue.mark_batch_reconciling(batch.batch_id, f"Ambiguous batch delivery: {error}")
                for job in jobs:
                    if self.queue.get(job.task_id).state not in {"DONE", "APPLYING", "FAILED", "WAITING_NATIVE_TERMINATION"}:
                        try:
                            self.queue.defer(job.task_id, "WAITING_NATIVE_TERMINATION", f"Ambiguous batch delivery: {error}")
                        except QueueError:
                            pass
                events.append({"batch_id": batch.batch_id, "outcome": "reconciling", "error": str(error)})
        return events

    def _dispatch(self) -> list[dict]:
        events = []
        if paths_for(self.root).stop.is_file() or self.queue.active_batch() is not None:
            return events
        ready_jobs = self.queue.ready()
        if not ready_jobs:
            return events
        pair = self._select_batch_pair(ready_jobs)
        if pair is not None:
            return self._dispatch_batch(*pair)
        for job in ready_jobs:
            if paths_for(self.root).stop.is_file():
                break
            active = self.queue.status()["active_lanes"]
            if len(active) >= self.queue.max_active:
                break
            if job.lane in active:
                continue
            workspace = lane_dir(self.root, job.lane)
            role_cfg = agy_cli_role_config(self.root, job.kind, job.lane) if controller_enabled(self.root) else None
            routing = self.queue.get_job_routing(job.task_id)
            use_cli = role_cfg is not None and routing["preferred_backend"] != "native"
            fallback_reason = None
            if use_cli:
                headroom_ok, avail_gb = has_memory_headroom(self.root)
                if not headroom_ok:
                    events.append({"task_id": job.task_id, "lane": job.lane, "outcome": "deferred_low_memory", "available_gb": avail_gb})
                    continue
                gate = quota_gate(self.root, query_fn=self.quota_query)
                if not gate["allow"]:
                    if role_cfg["fallback"]:
                        use_cli = False
                        fallback_reason = gate["reason"]
                    else:
                        self.queue.defer(job.task_id, "WAITING_QUOTA", "Opus CLI quota cooldown active", gate.get("cooldown_until"))
                        events.append({"task_id": job.task_id, "lane": job.lane, "outcome": "cli_waiting_quota", "reason": gate["reason"]})
                        continue
            if use_cli:
                try:
                    expected_source = job.payload["hashes"].get("source_hash")
                    if expected_source and expected_source != source_identity(self.root)["source_hash"]:
                        raise ValueError("Framework source changed before dispatch; a fresh task is required")
                    p_sha = profile_sha256(self.root, role_cfg["profile"])
                    r_sha = runner_sha256(self.root)
                except (OSError, ValueError, KeyError) as error:
                    self.queue.defer(job.task_id, "FAILED", "CLI runner or profile is unavailable before dispatch: " + str(error))
                    events.append({"task_id": job.task_id, "lane": job.lane, "outcome": "dispatch_rejected", "error": str(error)})
                    continue
                attempt = self.queue.claim(
                    job.task_id,
                    lease_seconds=int(self.config.get("lease_seconds", 7200)),
                    backend="agy_cli",
                    attempt_metadata={
                        "backend": "agy_cli",
                        "model": role_cfg["model"],
                        "profile": role_cfg["profile"],
                        "profile_sha256": p_sha,
                        "runner_sha256": r_sha,
                    },
                )
                relative = f"inbox/{job.task_id}/{attempt.attempt_id}/task.json"
                target = workspace / relative
                try:
                    for path in [target, *target.parents]:
                        if path == workspace.parent:
                            break
                        if path.is_symlink():
                            raise ValueError("Native inbox cannot contain symlinks")
                    packet = {
                        "task_id": job.task_id,
                        "attempt_id": attempt.attempt_id,
                        "lease_token": attempt.lease_token,
                        "payload_hash": job.payload_hash,
                        "workflow_sha256": job.payload["hashes"]["workflow_sha256"],
                        "payload": job.payload,
                    }
                    atomic_write_json(target, packet)
                    delivery = self.cli_pool.start(job, attempt, role_cfg)
                    atomic_write_json(target.parent / "dispatch.json", {"delivered_at": time.time(), **delivery})
                    self.queue.mark_running(job.task_id, attempt.attempt_id, attempt.lease_token)
                    events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "lane": job.lane, "backend": "agy_cli"})
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, QueueError) as error:
                    fail_evidence = {
                        "source": "agy_cli",
                        "task_id": job.task_id,
                        "attempt_id": attempt.attempt_id,
                        "payload_hash": job.payload_hash,
                        "terminal_state": "failed",
                        "workflow_sha256": None,
                        "metadata": {
                            "backend": "agy_cli",
                            "requested_model": role_cfg["model"],
                            "observed_model": "unreported",
                            "cli_profile": role_cfg["profile"],
                            "cli_profile_sha256": p_sha,
                            "cli_runner_sha256": r_sha,
                            "error_class": "binary_missing" if isinstance(error, FileNotFoundError) else "transport",
                            "error": str(error)[:2000],
                        },
                    }
                    if role_cfg["fallback"] and routing["fallback_count"] == 0:
                        self.queue.record_backend_fallback(
                            job.task_id,
                            attempt.attempt_id,
                            fail_evidence,
                            f"Opus CLI launch error; falling back to Gemini controller: {error}",
                        )
                        events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "outcome": "cli_fallback_to_native", "error": str(error)})
                    else:
                        self.queue.confirm_terminal(job.task_id, attempt.attempt_id, fail_evidence)
                        self.queue.defer(job.task_id, "WAITING_QUOTA", f"CLI launch error: {error}",
                                         time.time() + int(self.config.get("quota_backoff_seconds", 1800)))
                        events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "outcome": "cli_launch_failed", "error": str(error)})
                continue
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
            attempt_meta = {"backend": "native"}
            if fallback_reason:
                attempt_meta["fallback_reason"] = fallback_reason
            elif routing["fallback_count"] > 0:
                attempt_meta["fallback_reason"] = "opus_reactive_fallback"
            attempt = self.queue.claim(
                job.task_id,
                lease_seconds=int(self.config.get("lease_seconds", 7200)),
                backend="native",
                attempt_metadata=attempt_meta,
            )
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
                dispatch_record = {"delivered_at": time.time(), **delivery}
                if attempt_meta.get("fallback_reason"):
                    dispatch_record["fallback_reason"] = attempt_meta["fallback_reason"]
                atomic_write_json(target.parent / "dispatch.json", dispatch_record)
                self.queue.mark_running(job.task_id, attempt.attempt_id, attempt.lease_token)
                events.append({"task_id": job.task_id, "attempt_id": attempt.attempt_id, "lane": job.lane, "backend": "native"})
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
