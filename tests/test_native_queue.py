from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import hashlib
import json
from threading import Barrier

import pytest
from pydantic import ValidationError

from lab.native.contracts import LANES, LaneReceipt, json_hash
from lab.native.queue import (
    ConflictError, NativeQueue, NotReadyError, StaleAttemptError, UnverifiedLaneError,
)


@pytest.fixture
def clock():
    return [1_800_000_000.0]


@pytest.fixture
def queue(tmp_path, clock):
    instance = NativeQueue(tmp_path / "runtime" / "jobs.sqlite3", clock=lambda: clock[0])
    for lane in LANES:
        instance.register_lane(lane, receipt(lane))
    return instance


def receipt(lane, **changes):
    model, effort = ("Carbon", "High") if lane.endswith("carbon") else ("Neon", "Extra")
    return {
        "conversation_id": f"conversation-{lane}", "expected_model": model,
        "expected_effort": effort, "observed_model": model, "observed_effort": effort,
        "custom_agent": False, "source": "native_metadata", **changes,
    }


def payload(**changes):
    return {
        "prompt": "Sızıntı olmadan araştır.", "role": "analyst",
        "output_schema": {"type": "object"},
        "hashes": {"source_commit": "source-1", "context": "context-1", "policy": "policy-1",
                   "workflow_sha256": "a" * 64},
        "expected_state": "draft", **changes,
    }


def enqueue(queue, key="draft-1", lane="analysis-carbon"):
    return queue.enqueue("analyst_new", payload(), lane, key)


def result(job, attempt, **output):
    return {"task_id": job.task_id, "attempt_id": attempt.attempt_id,
            "payload_hash": job.payload_hash, "hashes": job.payload["hashes"],
            "output": {"verdict": "ready", **output}}


def terminal(job, attempt, **changes):
    return {"source": "workflow_return", "task_id": job.task_id,
            "attempt_id": attempt.attempt_id, "payload_hash": job.payload_hash,
            "terminal_state": "completed", "workflow_sha256": "a" * 64, **changes}


def submit(queue, job, attempt, envelope=None):
    return queue.submit_result(job.task_id, attempt.attempt_id, attempt.lease_token,
                               envelope or result(job, attempt))


def complete(queue, job, attempt):
    submit(queue, job, attempt)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt))


def test_enqueue_is_immutable_deduplicated_and_canonically_hashed(queue):
    job = enqueue(queue)
    encoded = json.dumps(payload(), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    assert job.payload_hash == hashlib.sha256(encoded.encode()).hexdigest()
    assert enqueue(queue).task_id == job.task_id
    changed = payload(prompt="Farklı görev")
    with pytest.raises(ConflictError):
        queue.enqueue("analyst_new", changed, job.lane, job.dedupe_key)
    with pytest.raises(ConflictError):
        enqueue(queue, lane="analysis-neon")
    job.payload["hashes"]["policy"] = "changed-after-enqueue"
    assert queue.get(job.task_id).payload["hashes"]["policy"] == "policy-1"
    assert queue.status()["total"] == 1


def test_dedupe_key_recovers_an_explicit_task_id_without_requiring_it_again(queue):
    first = queue.enqueue("analyst_new", payload(), "analysis-carbon", "named", task_id="task-named")
    second = queue.enqueue("analyst_new", payload(), "analysis-carbon", "named")
    assert first.task_id == second.task_id == "task-named"
    with pytest.raises(ConflictError):
        queue.enqueue("analyst_new", payload(), "analysis-carbon", "named", task_id="task-other")


@pytest.mark.parametrize("task_id", ["../outside", "a/b", "a\\b", ".", "", "/tmp/escape", "a..b"])
def test_unsafe_task_ids_are_rejected(queue, task_id):
    with pytest.raises(ValidationError):
        queue.enqueue("analyst_new", payload(), "analysis-carbon", "unsafe", task_id=task_id)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), {1: "not-a-json-key"}, {"not-json"}])
def test_non_json_payloads_cannot_enter_queue(queue, bad):
    with pytest.raises((ValueError, TypeError)):
        queue.enqueue("analyst_new", payload(extra=bad), "analysis-carbon", "bad-json")
    assert queue.status()["total"] == 0


def test_lane_registration_records_provenance_and_blocks_self_reported(queue):
    lane = "analysis-carbon"
    queue.register_lane(lane, receipt(lane, source="self_reported"))
    job = enqueue(queue)
    assert queue.read_lane(lane).source == "self_reported"
    assert len(queue.list_lanes()) == 6
    assert queue.ready() == []
    with pytest.raises(UnverifiedLaneError):
        queue.claim(job.task_id)
    queue.register_lane(lane, receipt(lane, source="operator_verified"))
    assert queue.claim(job.task_id).lane_receipt.source == "operator_verified"


def test_registration_rejects_model_effort_custom_and_conversation_aliasing(queue):
    with pytest.raises(ValidationError):
        LaneReceipt.model_validate(receipt("analysis-carbon", observed_model="Neon"))
    with pytest.raises(ValidationError):
        LaneReceipt.model_validate(receipt("analysis-carbon", observed_effort="Low"))
    with pytest.raises(ValidationError):
        LaneReceipt.model_validate(receipt("analysis-carbon", custom_agent=True))
    with pytest.raises(ConflictError):
        queue.register_lane("analysis-neon", receipt("analysis-neon", conversation_id="conversation-analysis-carbon"))
    job = enqueue(queue)
    queue.claim(job.task_id)
    with pytest.raises(ConflictError):
        queue.register_lane(job.lane, receipt(job.lane, conversation_id="another-conversation"))


def test_ready_is_fifo_and_one_waiting_task_does_not_block_other_work(queue, clock):
    waiting = enqueue(queue, "waiting")
    first = enqueue(queue, "first", "analysis-neon")
    second = enqueue(queue, "second", "developer-neon")
    queue.defer(waiting.task_id, "WAITING_QUOTA", "Quota", clock[0] + 100)
    assert [job.task_id for job in queue.ready()] == [first.task_id, second.task_id]
    clock[0] += 101
    assert queue.ready()[0].task_id == waiting.task_id


def test_same_lane_and_global_concurrency_are_enforced(queue):
    first = enqueue(queue, "first")
    same_lane = enqueue(queue, "same-lane")
    other = enqueue(queue, "other", "analysis-neon")
    extra = enqueue(queue, "extra", "developer-neon")
    queue.claim(first.task_id)
    with pytest.raises(NotReadyError, match="occupied"):
        queue.claim(same_lane.task_id)
    queue.claim(other.task_id)
    with pytest.raises(NotReadyError, match="limit"):
        queue.claim(extra.task_id)
    assert queue.ready() == []


def test_two_controllers_cannot_claim_the_same_native_lane(queue, clock):
    jobs = [enqueue(queue, "race-1"), enqueue(queue, "race-2")]
    barrier = Barrier(2)

    def claim(job):
        worker_queue = NativeQueue(queue.path, clock=lambda: clock[0])
        barrier.wait()
        try:
            return worker_queue.claim(job.task_id).attempt_id
        except NotReadyError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        claims = list(pool.map(claim, jobs))
    assert sum(claim is not None for claim in claims) == 1
    assert len(queue.status()["active_lanes"]) == 1


def test_expired_lease_never_releases_lane_and_late_result_is_rejected(queue, clock):
    job = enqueue(queue)
    next_job = enqueue(queue, "next")
    attempt = queue.claim(job.task_id, lease_seconds=10)
    queue.mark_running(job.task_id, attempt.attempt_id, attempt.lease_token)
    clock[0] += 11
    assert queue.reap_expired()[0].state == "WAITING_NATIVE_TERMINATION"
    with pytest.raises(NotReadyError):
        queue.claim(next_job.task_id)
    with pytest.raises(StaleAttemptError):
        submit(queue, job, attempt)
    with pytest.raises(StaleAttemptError):
        queue.heartbeat(job.task_id, attempt.attempt_id, attempt.lease_token)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt))
    assert queue.get(job.task_id).state == "READY"
    replacement = queue.claim(job.task_id)
    assert replacement.number == 2 and replacement.attempt_id != attempt.attempt_id
    with pytest.raises(StaleAttemptError):
        submit(queue, job, attempt)


def test_terminal_evidence_cannot_rescue_an_expired_attempt(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id, lease_seconds=10)
    clock[0] += 11
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt))
    with pytest.raises(StaleAttemptError):
        submit(queue, job, attempt)
    assert queue.get(job.task_id).state == "READY"


def test_heartbeat_extends_only_a_current_lease(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id, lease_seconds=10)
    clock[0] += 9
    updated = queue.heartbeat(job.task_id, attempt.attempt_id, attempt.lease_token, lease_seconds=20)
    clock[0] += 2
    assert queue.reap_expired() == []
    assert updated.lease_until == clock[0] + 18
    with pytest.raises(StaleAttemptError):
        queue.heartbeat(job.task_id, attempt.attempt_id, "wrong-token")


def test_duplicate_delivery_is_idempotent_but_conflicting_output_is_rejected(queue):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    assert submit(queue, job, attempt).state == "RESULT_READY"
    assert submit(queue, job, attempt).state == "RESULT_READY"
    with pytest.raises(ConflictError):
        submit(queue, job, attempt, result(job, attempt, verdict="different"))
    assert queue.get_result(job.task_id)["output"] == {"verdict": "ready"}
    assert queue.status()["active_lanes"][job.lane] == attempt.attempt_id
    assert queue.next_result() is None
    with pytest.raises(NotReadyError):
        queue.begin_apply(job.task_id)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt))
    queue.mark_applied(job.task_id, {"domain": "written-once"})
    assert submit(queue, job, attempt).state == "DONE"


@pytest.mark.parametrize("field", ["payload_hash", "hashes", "task_id", "attempt_id"])
def test_result_must_match_frozen_task_and_hashes_atomically(queue, field):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    envelope = deepcopy(result(job, attempt))
    envelope[field] = {"context": "different"} if field == "hashes" else ("b" * 64)
    with pytest.raises(ConflictError):
        submit(queue, job, attempt, envelope)
    assert queue.get(job.task_id).state == "DISPATCHED"
    with pytest.raises(NotReadyError):
        queue.get_result(job.task_id)


def test_native_terminal_receipt_is_bound_and_cannot_be_self_reported(queue):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    with pytest.raises(ValidationError):
        queue.confirm_terminal(job.task_id, attempt.attempt_id, "self_reported")
    with pytest.raises(ValidationError):
        queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, source="self_reported"))
    with pytest.raises(ConflictError):
        queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, workflow_sha256="b" * 64))
    with pytest.raises(ConflictError):
        queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, payload_hash="b" * 64))
    assert queue.status()["active_lanes"] == {job.lane: attempt.attempt_id}


def test_completed_receipt_can_arrive_before_result_and_duplicate_is_idempotent(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    evidence = terminal(job, attempt)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, evidence)
    clock[0] += 600
    assert submit(queue, job, attempt).state == "RESULT_READY"
    assert queue.next_result().task_id == job.task_id
    with pytest.raises(ConflictError):
        queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, terminal_state="failed"))


def test_cancel_keeps_lane_occupied_until_native_termination_and_rejects_output(queue):
    job = enqueue(queue)
    other = enqueue(queue, "other")
    attempt = queue.claim(job.task_id)
    assert queue.cancel(job.task_id).state == "WAITING_NATIVE_TERMINATION"
    with pytest.raises(NotReadyError):
        queue.claim(other.task_id)
    with pytest.raises(StaleAttemptError):
        submit(queue, job, attempt)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, terminal_state="cancelled"))
    assert queue.get(job.task_id).state == "FAILED"
    assert queue.claim(other.task_id).task_id == other.task_id


def test_quota_during_execution_waits_for_termination_then_defers_only_that_task(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    waiting = queue.defer(job.task_id, "WAITING_QUOTA", "Rate limited", clock[0] + 60)
    assert waiting.state == "WAITING_NATIVE_TERMINATION"
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, terminal_state="failed"))
    assert queue.get(job.task_id).state == "WAITING_QUOTA"
    assert queue.ready() == []
    clock[0] += 61
    assert queue.ready()[0].task_id == job.task_id


def test_unconfirmed_result_survives_lease_expiry_but_does_not_free_lane(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    submit(queue, job, attempt)
    clock[0] += 600
    queue.reap_expired()
    assert queue.get(job.task_id).state == "RESULT_READY"
    assert queue.status()["active_lanes"] == {job.lane: attempt.attempt_id}
    assert queue.next_result() is None
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt))
    assert queue.next_result().task_id == job.task_id


def test_native_failure_invalidates_even_a_submitted_result(queue):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    submit(queue, job, attempt)
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt, terminal_state="failed"))
    assert queue.next_result() is None
    assert queue.get(job.task_id).state == "READY"
    with pytest.raises(StaleAttemptError):
        submit(queue, job, attempt)


def test_rejecting_an_unapplied_result_preserves_lane_lock_until_terminal(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    submit(queue, job, attempt)
    assert queue.reject_result(job.task_id, "Role contract is invalid").state == "WAITING_NATIVE_TERMINATION"
    clock[0] += 600
    queue.reap_expired()
    assert queue.get_attempt(attempt.attempt_id).invalidated
    assert queue.status()["active_lanes"] == {job.lane: attempt.attempt_id}
    queue.confirm_terminal(job.task_id, attempt.attempt_id, terminal(job, attempt))
    assert queue.get(job.task_id).state == "FAILED"
    assert queue.next_result() is None
    with pytest.raises(StaleAttemptError):
        submit(queue, job, attempt)


def test_apply_in_progress_cannot_be_cancelled_or_discarded(queue):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    complete(queue, job, attempt)
    queue.begin_apply(job.task_id)
    with pytest.raises(ConflictError):
        queue.cancel(job.task_id)
    with pytest.raises(ConflictError):
        queue.defer(job.task_id, "READY", "Retry")
    assert queue.next_result().state == "APPLYING"


def test_restart_reapplies_durable_result_and_journal_without_new_attempt(queue, clock):
    job = enqueue(queue)
    attempt = queue.claim(job.task_id)
    complete(queue, job, attempt)
    initial = queue.begin_apply(job.task_id)
    queue.record_apply_step(job.task_id, "spec", {"id": "H-0001-v1", "hash": "spec-hash"})
    restarted = NativeQueue(queue.path, clock=lambda: clock[0])
    recovered = restarted.next_result()
    assert recovered.task_id == job.task_id and recovered.state == "APPLYING"
    assert restarted.get_result(job.task_id) == result(job, attempt)
    assert restarted.begin_apply(job.task_id).result_hash == initial.result_hash
    assert restarted.get_apply(job.task_id).steps == {"spec": {"id": "H-0001-v1", "hash": "spec-hash"}}
    restarted.record_apply_step(job.task_id, "spec", {"hash": "spec-hash", "id": "H-0001-v1"})
    with pytest.raises(ConflictError):
        restarted.record_apply_step(job.task_id, "spec", {"hash": "different"})
    assert restarted.mark_applied(job.task_id, {"transition": "spec_ready"}).state == "DONE"
    assert restarted.mark_applied(job.task_id, {"transition": "spec_ready"}).state == "DONE"
    with pytest.raises(ConflictError):
        restarted.mark_applied(job.task_id, {"transition": "different"})
    assert restarted.next_result() is None
    assert restarted.get_attempt(attempt.attempt_id).number == 1
    assert restarted.status()["counts"]["DONE"] == 1
    assert restarted.get_apply(job.task_id).result_hash == json_hash(result(job, attempt))
