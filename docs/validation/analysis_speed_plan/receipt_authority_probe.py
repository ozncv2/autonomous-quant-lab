"""Offline fixture: existing workflow receipts are authoritative before outer return.

This uses the unmodified workflow and NativeQueue. The model response and native
logging callback are synthetic; it is not proof of actual App execution.
"""
import argparse
import ast
import asyncio
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    sys.path.insert(0, str(repo))
    from lab.native.queue import NativeQueue

    source = (repo / "workflows/native_task.py").read_text(encoding="utf-8")
    workflow_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()
    observed = {}
    with TemporaryDirectory(prefix="hyblock-receipt-probe-") as directory:
        root = Path(directory)
        (root / "workflows").mkdir()
        shutil.copyfile(repo / "workflows/native_task.py", root / "workflows/native_task.py")
        queue = NativeQueue(root / "queue.sqlite3", max_active=1, clock=lambda: 1000.0)
        queue.register_controller({
            "conversation_id": "offline-fixture",
            "expected_model": "inherit", "observed_model": "fixture-only",
            "expected_effort": "inherit", "observed_effort": "unknown",
            "custom_agent": False, "source": "workflow_return",
            "identity_policy": "controller_inherit",
            "metadata": {"execution_mode": "controller", "acceptance_sha256": "a" * 64,
                         "purpose": "offline fixture, not real native evidence"},
        })
        payload = {"role": "fixture", "prompt": "offline", "output_schema": {"type": "object"},
                   "hashes": {"workflow_sha256": workflow_hash}}
        job = queue.enqueue("idea", payload, "analysis-carbon", "offline-receipt-authority")
        attempt = queue.claim(job.task_id, lease_seconds=100)
        relative = f"inbox/{job.task_id}/{attempt.attempt_id}/task.json"
        packet = {"task_id": job.task_id, "attempt_id": attempt.attempt_id,
                  "lease_token": attempt.lease_token, "payload_hash": job.payload_hash,
                  "workflow_sha256": workflow_hash, "payload": payload}
        path = root / relative
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(packet), encoding="utf-8")
        output_dir = root / "outbox" / job.task_id / attempt.attempt_id

        async def model_fixture(*_args, **_kwargs):
            return {"fixture": True}

        def log_fixture(*values):
            if values[0] != "native_task_completed":
                return
            # This callback executes inside _run_native_task, after receipt write
            # and before its finally/lock cleanup. No native final-return API.
            receipt = json.loads((output_dir / "receipt.json").read_text())
            result_bytes = (output_dir / "result.json").read_bytes()
            assert receipt["metadata"]["conversation_id"] == "offline-fixture"
            assert receipt["metadata"]["result_sha256"] == hashlib.sha256(result_bytes).hexdigest()
            observed["receipt_exists_before_outer_return"] = True
            observed["running_lock_still_exists"] = (output_dir / "running.lock").is_file()
            queue.confirm_terminal(job.task_id, attempt.attempt_id, receipt)
            queue.submit_result(job.task_id, attempt.attempt_id, attempt.lease_token, json.loads(result_bytes))
            observed["attempt_inactive_before_outer_return"] = not queue.get_attempt(attempt.attempt_id).active
            observed["result_ready_before_outer_return"] = queue.get(job.task_id).state == "RESULT_READY"

        scope = {"args": {"task_file": relative}, "agent": model_fixture,
                 "phase": lambda *_: None, "log": log_fixture,
                 "CONVERSATION_ID": "offline-fixture"}
        previous = Path.cwd()
        try:
            os.chdir(root)
            code = compile(source, "native_task.py", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
            asyncio.run(eval(code, scope))
        finally:
            os.chdir(previous)
        observed["running_lock_removed_after_return"] = not (output_dir / "running.lock").exists()
        assert observed and all(observed.values())
    print(json.dumps({"probe": "receipt_authority_precedes_outer_workflow_return",
                      "fixture_only": True, "production_state_modified": False,
                      "native_app_execution": False,
                      "source_functions": ["_run_native_task", "NativeQueue.confirm_terminal", "NativeQueue.submit_result"],
                      "workflow_sha256": workflow_hash, **observed, "passed": True}, indent=2))


if __name__ == "__main__":
    main()
