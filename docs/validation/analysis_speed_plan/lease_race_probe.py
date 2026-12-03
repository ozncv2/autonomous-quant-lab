"""Offline synthetic queue probe; this is not actual native terminal evidence."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from lab.native.queue import NativeQueue, StaleAttemptError


def main():
    clock = [1000.0]
    with TemporaryDirectory(prefix="hyblock-lease-probe-") as directory:
        root = Path(directory)
        queue = NativeQueue(root / "queue.sqlite3", max_active=1, clock=lambda: clock[0])
        queue.register_lane("analysis-carbon", {
            "conversation_id": "offline-synthetic",
            "expected_model": "fixture-model", "observed_model": "fixture-model",
            "expected_effort": "fixture-effort", "observed_effort": "fixture-effort",
            "custom_agent": False, "source": "operator_verified",
            "metadata": {"purpose": "offline unit fixture, not real native evidence"},
        })
        workflow = "a" * 64
        payload = {"role": "fixture", "prompt": "offline", "output_schema": {"type": "object"},
                   "hashes": {"workflow_sha256": workflow}}
        job = queue.enqueue("idea", payload, "analysis-carbon", "offline-lease-race")
        attempt = queue.claim(job.task_id, lease_seconds=10)
        result = {"task_id": job.task_id, "attempt_id": attempt.attempt_id,
                  "payload_hash": job.payload_hash, "hashes": payload["hashes"],
                  "output": {"fixture": True}}
        evidence = {"source": "workflow_return", "task_id": job.task_id,
                    "attempt_id": attempt.attempt_id, "payload_hash": job.payload_hash,
                    "workflow_sha256": workflow, "terminal_state": "completed",
                    "metadata": {"purpose": "offline unit fixture only"}}
        clock[0] = 1002.0
        (root / "result.json").write_text(json.dumps(result))
        (root / "receipt.json").write_text(json.dumps(evidence))
        clock[0] = 1011.0
        queue.reap_expired()
        expired = queue.get_attempt(attempt.attempt_id)
        assert expired.active and expired.invalidated
        queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
        rejected = False
        try:
            queue.submit_result(job.task_id, attempt.attempt_id, attempt.lease_token, result)
        except StaleAttemptError:
            rejected = True
        assert rejected
        assert (root / "result.json").is_file() and (root / "receipt.json").is_file()
        print(json.dumps({
            "probe": "durable_uncollected_result_does_not_survive_lease_as_accepted_result",
            "fixture_only": True, "production_state_modified": False,
            "source_functions": ["NativeQueue.reap_expired", "NativeQueue.confirm_terminal", "NativeQueue.submit_result"],
            "result_written_before_expiry": True,
            "db_result_unsubmitted_at_expiry": True,
            "attempt_invalidated_after_expiry": expired.invalidated,
            "late_submission_rejected": rejected,
            "raw_files_preserved": True,
            "passed": True,
        }, indent=2))


if __name__ == "__main__":
    main()
