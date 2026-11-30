import importlib
from contextlib import contextmanager
import json
import os
import sqlite3
import subprocess
from uuid import uuid4

import pytest

from lab.native.maintenance import maintenance_claim, maintenance_report, maintenance_status, maintenance_tick
from lab.native.settings import runtime_dir, source_identity
from lab.paths import paths_for
from lab.store import FileLock, atomic_write_json, process_started, read_json
from test_native_bootstrap import _bootstrap, bootstrap_root
from test_native_broker import native_transport


module = importlib.import_module("lab.native.maintenance")
PROBLEM = {"state": "waiting_native_acceptance", "local_ready": True, "native_ready": False,
           "errors": ["The configured native workflow has not returned its acceptance schema"]}


@pytest.fixture
def maintenance_root(bootstrap_root):
    root = bootstrap_root["root"]
    atomic_write_json(runtime_dir(root) / "control/controller.json", {
        "version": 1, "root": str(root), "source": "native_workflow_context",
        "conversation_id": str(uuid4()), "accepted": False,
        "hashes": {"source_hash": "previous-revision", "profiles": {"worker": "previous-profile"}},
    })
    return root


def state(root):
    return read_json(runtime_dir(root) / "control/maintenance.json")


def delivered(root, now=0):
    return maintenance_tick(root, PROBLEM, now=now, transport=lambda *_: {"delivered": True})


def active_attempt(root):
    database = runtime_dir(root) / "queue.sqlite3"
    with sqlite3.connect(database) as connection:
        connection.execute("CREATE TABLE IF NOT EXISTS attempts (active INTEGER)")
        connection.execute("INSERT INTO attempts VALUES (1)")
    return database


def test_missing_controller_waits_without_inventing_a_conversation(bootstrap_root):
    root = bootstrap_root["root"]
    calls = []
    result = maintenance_tick(root, PROBLEM, transport=lambda *args: calls.append(args), now=0)
    assert result["state"] == "waiting_controller_registration"
    assert result["blocks_research"] is True
    assert calls == []
    assert state(root)["active"]["deliveries"] == 0


def test_status_and_stop_do_not_create_runtime_or_send(bootstrap_root):
    root = bootstrap_root["root"]
    assert not runtime_dir(root).exists()
    assert maintenance_status(root)["state"] == "idle"
    assert not runtime_dir(root).exists()
    paths_for(root).stop.write_text("operator pause", encoding="utf-8")
    calls = []
    result = maintenance_tick(root, PROBLEM, now=0, transport=lambda *args: calls.append(args))
    assert result["state"] == "suppressed_stop"
    assert calls == []
    assert not runtime_dir(root).exists()


@pytest.mark.parametrize("observed", [
    {"state": "running"},
    {"state": "research_handoff", "native_ready": True},
    {"phase": "running", "native_ready": True, "running_observed": True},
])
def test_healthy_observation_does_not_generate_a_model_job(maintenance_root, observed):
    calls = []
    result = maintenance_tick(maintenance_root, observed, now=0, transport=lambda *args: calls.append(args))
    assert result["state"] == "healthy"
    assert result["maintenance_active"] is False
    assert calls == []
    assert not (runtime_dir(maintenance_root) / "control/maintenance.json").exists()


def test_native_ready_without_research_observation_is_not_claimed_healthy(maintenance_root):
    result = maintenance_tick(maintenance_root, {"native_ready": True, "state": "app_start_required"},
                              now=0, transport=lambda *_: {"delivered": True})
    assert result["state"] == "delivered"
    assert result["native_acceptance_verified"] is False


def test_persisted_dispatch_intent_and_same_incident_survive_restart(maintenance_root):
    root = maintenance_root
    calls = []

    def transport(conversation, prompt):
        active = state(root)["active"]
        assert active["state"] == "dispatching"
        assert active["conversation_id"] == conversation
        assert active["deliveries"] == 1
        assert "maintenance claim " + active["incident_id"] in prompt
        assert "maintenance report " + active["incident_id"] in prompt
        assert "docs/14-antigravity-otonom-isletim.md" in prompt
        calls.append(conversation)
        return {"delivered": True}

    first = maintenance_tick(root, PROBLEM, now=0, transport=transport)
    second = maintenance_tick(root, PROBLEM | {"heartbeat": 999, "pid": 42}, now=20, transport=transport)
    assert first["state"] == "delivered"
    assert first["incident_id"] == second["incident_id"]
    assert second["state"] == "cooldown"
    assert len(calls) == 1
    assert maintenance_status(root)["state"] == "delivered"
    assert maintenance_status(root)["blocks_research"] is True


@pytest.mark.parametrize("field,value", [
    ("root", "/another-checkout"),
    ("conversation_id", "inferred-conversation"),
    ("source", "operator_guess"),
    ("hashes", {}),
])
def test_invalid_controller_registration_cannot_receive_a_message(maintenance_root, field, value):
    path = runtime_dir(maintenance_root) / "control/controller.json"
    record = read_json(path)
    record[field] = value
    atomic_write_json(path, record)
    calls = []
    with pytest.raises(ValueError):
        maintenance_tick(maintenance_root, PROBLEM, now=0, transport=lambda *args: calls.append(args))
    assert calls == []


def test_missing_transport_waits_without_spending_delivery_budget(maintenance_root):
    result = maintenance_tick(maintenance_root, PROBLEM | {"agentapi_available": False}, now=0)
    assert result["state"] == "waiting_native_transport"
    assert state(maintenance_root)["active"]["deliveries"] == 0


def test_ambiguous_deliveries_have_bounded_backoff_and_no_secret_error_record(maintenance_root):
    calls = []

    def transport(*args):
        calls.append(args)
        raise subprocess.TimeoutExpired("native-command-with-secret", 30)

    first = maintenance_tick(maintenance_root, PROBLEM, now=0, transport=transport)
    assert first["state"] == "ambiguous"
    assert maintenance_tick(maintenance_root, PROBLEM, now=299, transport=transport)["state"] == "cooldown"
    assert maintenance_tick(maintenance_root, PROBLEM, now=300, transport=transport)["state"] == "ambiguous"
    assert maintenance_tick(maintenance_root, PROBLEM, now=899, transport=transport)["state"] == "cooldown"
    assert maintenance_tick(maintenance_root, PROBLEM, now=900, transport=transport)["state"] == "ambiguous"
    assert maintenance_tick(maintenance_root, PROBLEM, now=2100, transport=transport)["state"] == "delivery_reconciliation_required"
    assert len(calls) == 3
    active = state(maintenance_root)["active"]
    assert active["incident_id"] == first["incident_id"]
    assert active["delivery_error_type"] == "TimeoutExpired"
    assert "secret" not in json.dumps(state(maintenance_root))


def test_claim_is_idempotent_and_only_reminded_after_a_long_wait(maintenance_root):
    root = maintenance_root
    result = delivered(root)
    first = maintenance_claim(root, result["incident_id"], now=10)
    assert first["claim_acquired"] is True
    assert first["source_identity_before"] == source_identity(root)
    assert maintenance_claim(root, result["incident_id"], now=11)["claim_acquired"] is False
    calls = []
    later = maintenance_tick(root, PROBLEM, now=10**9, transport=lambda *args: calls.append(args))
    assert later["state"] == "claim_continuation_delivered"
    assert later["blocks_research"] is True
    assert len(calls) == 1
    assert state(root)["active"]["deliveries"] == 1
    assert state(root)["active"]["state"] == "claimed"
    assert state(root)["active"]["claimed_at"] == 10
    assert maintenance_claim(root, result["incident_id"], now=10**9 + 1)["claim_acquired"] is False


def test_native_claim_during_transport_return_is_not_overwritten(maintenance_root):
    def transport(*_):
        assert maintenance_claim(maintenance_root, state(maintenance_root)["active"]["incident_id"], now=1)["claim_acquired"]
        return {"delivered": True}

    result = maintenance_tick(maintenance_root, PROBLEM, now=0, transport=transport)
    assert result["state"] == "claimed"
    assert state(maintenance_root)["active"]["claimed_at"] == 1


def test_claim_uses_the_same_binding_lock_as_research_dispatch(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    with FileLock(runtime_dir(root) / "control/binding.lock", stale_seconds=300, timeout=0):
        with pytest.raises(TimeoutError):
            maintenance_claim(root, incident, now=1)
    assert state(root)["active"]["state"] == "delivered"
    assert maintenance_claim(root, incident, now=2)["claim_acquired"] is True


def test_unknown_active_native_attempt_blocks_send_and_claim_without_reset(maintenance_root):
    root = maintenance_root
    database = active_attempt(root)
    before = database.read_bytes()
    calls = []
    result = maintenance_tick(root, PROBLEM, now=0, transport=lambda *args: calls.append(args))
    assert result["state"] == "waiting_research_idle"
    assert calls == []
    assert database.read_bytes() == before
    with sqlite3.connect(database) as connection:
        connection.execute("UPDATE attempts SET active=0")
    incident = delivered(root, now=1)["incident_id"]
    with sqlite3.connect(database) as connection:
        connection.execute("UPDATE attempts SET active=1")
    assert maintenance_claim(root, incident, now=2)["claim_acquired"] is False
    with sqlite3.connect(database) as connection:
        assert connection.execute("SELECT active FROM attempts").fetchone()[0] == 1


@pytest.mark.parametrize("record_name,record", [
    ("operation.json", {"state": "running"}),
    ("operation.json", {"state": "launching"}),
    ("worker_started.json", {"pid": os.getpid(), "started": process_started(os.getpid())}),
    ("worker.lock", {"pid": os.getpid(), "started": process_started(os.getpid())}),
])
def test_live_or_ambiguous_numerical_worker_blocks_maintenance(maintenance_root, record_name, record):
    root = maintenance_root
    path = runtime_dir(root) / "operations/operation-fixture" / record_name
    atomic_write_json(path, record)
    before = path.read_bytes()
    calls = []
    result = maintenance_tick(root, PROBLEM, now=0, transport=lambda *args: calls.append(args))
    assert result["state"] == "waiting_research_idle"
    assert calls == []
    assert path.read_bytes() == before


def test_quota_observation_backs_off_without_a_repair_model_call(maintenance_root):
    calls = []
    result = maintenance_tick(maintenance_root, PROBLEM | {"errors": ["429 native quota exhausted"]},
                              now=0, transport=lambda *args: calls.append(args))
    assert result["state"] == "quota_backoff"
    assert calls == []
    assert state(maintenance_root)["active"]["deliveries"] == 0
    assert maintenance_tick(maintenance_root, PROBLEM, now=299, transport=lambda *args: calls.append(args))["state"] == "cooldown"
    assert calls == []


def test_quota_cooldown_does_not_slide_forever_and_allows_a_real_retry(maintenance_root):
    root = maintenance_root
    quota = {"state": "retrying", "error": "429 native quota exhausted"}
    calls = []
    first = maintenance_tick(root, quota, now=0, transport=lambda *args: calls.append(args))
    repeated = maintenance_tick(root, quota, now=200, transport=lambda *args: calls.append(args))
    assert repeated["next_attempt_at"] == first["next_attempt_at"] == 300
    observed = {"state": "research_handoff", "native_ready": True}
    before = maintenance_tick(root, observed, now=299, transport=lambda *args: calls.append(args))
    assert before["state"] == "quota_backoff"
    assert before["blocks_research"] is True
    ready = maintenance_tick(root, observed, now=300, transport=lambda *args: calls.append(args))
    assert ready["state"] == "healthy"
    assert ready["blocks_research"] is False
    assert state(root)["history"][-1]["close_reason"] == "quota_retry_due"
    assert calls == []


def test_reported_resolution_requires_fresh_health_and_preserves_history(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    reported = maintenance_report(root, incident, "resolved", evidence={"checked": "real native workflow return"}, now=2)
    assert reported["state"] == "reported"
    assert reported["native_acceptance_verified"] is False
    assert reported["blocks_research"] is True
    assert reported["requires_fresh_health"] is True
    assert maintenance_tick(root, PROBLEM, now=3, transport=lambda *_: {"delivered": True})["state"] == "verification_pending"
    healthy = maintenance_tick(root, {"state": "research_handoff", "native_ready": True}, now=4)
    assert healthy["state"] == "healthy"
    assert healthy["blocks_research"] is False
    assert state(root)["active"] is None
    assert state(root)["history"][-1]["incident_id"] == incident


def test_healthy_observation_does_not_release_a_still_claimed_maintainer(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    result = maintenance_tick(root, {"state": "running"}, now=2)
    assert result["state"] == "awaiting_terminal_report"
    assert result["blocks_research"] is True
    assert state(root)["active"]["state"] == "claimed"


def test_strict_readiness_cannot_close_an_unclaimed_runtime_error(maintenance_root):
    root = maintenance_root
    problem = {"state": "retrying", "error": "planner failed before any work"}
    calls = []
    first = maintenance_tick(root, problem, now=0, transport=lambda *args: calls.append(args))
    observed = {"state": "research_handoff", "native_ready": True}
    later = maintenance_tick(root, observed, now=100, transport=lambda *args: calls.append(args))
    assert later["state"] == "cooldown"
    assert later["incident_id"] == first["incident_id"]
    assert later["blocks_research"] is True
    retry = maintenance_tick(root, observed, now=300, transport=lambda *args: calls.append(args))
    assert retry["state"] == "delivered"
    assert retry["incident_id"] == first["incident_id"]
    assert len(calls) == 2
    assert state(root)["history"] == []


def test_spontaneous_startup_recovery_closes_only_an_undelivered_startup_incident(maintenance_root):
    root = maintenance_root
    record_file = runtime_dir(root) / "control/controller.json"
    record = read_json(record_file)
    atomic_write_json(record_file, record | {"bound_at": 1000, "accepted": False})
    calls = []
    result = maintenance_tick(root, PROBLEM, now=1001, transport=lambda *args: calls.append(args))
    assert result["state"] == "waiting_startup"
    assert calls == []
    assert state(root)["active"]["deliveries"] == 0
    result = maintenance_tick(root, {"state": "research_handoff", "native_ready": True}, now=1002)
    assert result["state"] == "healthy"
    assert state(root)["history"][-1]["close_reason"] == "observed_healthy"


def test_stalled_native_probe_can_receive_repair_after_the_startup_grace(maintenance_root):
    root = maintenance_root
    record_file = runtime_dir(root) / "control/controller.json"
    atomic_write_json(record_file, read_json(record_file) | {"bound_at": 1000, "accepted": False})
    calls = []
    result = maintenance_tick(root, PROBLEM, now=1599, transport=lambda *args: calls.append(args))
    assert result["state"] == "waiting_startup"
    assert calls == []
    result = maintenance_tick(root, PROBLEM, now=1600, transport=lambda *args: calls.append(args))
    assert result["state"] == "delivered"
    assert len(calls) == 1
    assert "actual installed native workflow/task status" in calls[0][1]
    assert "while that execution is active or unknown" in calls[0][1]


def test_retryable_terminal_report_allows_a_new_claim_but_old_messages_are_stale(maintenance_root):
    root = maintenance_root
    first = delivered(root)
    maintenance_claim(root, first["incident_id"], now=1)
    maintenance_report(root, first["incident_id"], "retryable", evidence={"native_terminal": "failed"}, now=2)
    second = delivered(root, now=302)
    assert second["incident_id"] != first["incident_id"]
    assert maintenance_claim(root, first["incident_id"], now=303) == {"state": "stale_incident", "claim_acquired": False}
    assert maintenance_claim(root, second["incident_id"], now=304)["claim_acquired"] is True


def test_blocked_terminal_report_is_not_repeated_for_identical_evidence(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    maintenance_report(root, incident, "blocked", evidence={"native_terminal": "permission unavailable"}, now=2)
    calls = []
    result = maintenance_tick(root, PROBLEM, now=10**9, transport=lambda *args: calls.append(args))
    assert result["state"] == "reported_blocked"
    assert calls == []


def test_stop_prevents_a_queued_message_from_claiming_or_redelivering(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    paths_for(root).stop.write_text("operator pause", encoding="utf-8")
    before = state(root)
    assert maintenance_claim(root, incident, now=1)["claim_acquired"] is False
    calls = []
    assert maintenance_tick(root, PROBLEM, now=10**9, transport=lambda *args: calls.append(args))["state"] == "suppressed_stop"
    assert state(root) == before
    assert calls == []


def test_archive_provenance_cannot_be_replaced_during_repair(bootstrap_root, maintenance_root):
    root = maintenance_root
    _bootstrap(bootstrap_root)
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    receipt = root / "state/native_installation.json"
    original = read_json(receipt)
    atomic_write_json(receipt, original | {"copy_plan_hash": "replacement-source-snapshot"})
    with pytest.raises(ValueError, match="Protected archive"):
        maintenance_report(root, incident, "resolved", evidence={"tests": "passed"}, now=2)
    assert state(root)["active"]["state"] == "claimed"
    atomic_write_json(receipt, original)
    checkpoint = runtime_dir(root) / "bootstrap/copied.jsonl"
    with checkpoint.open("a", encoding="utf-8") as handle:
        handle.write("{}\n")
    with pytest.raises(ValueError, match="Protected archive"):
        maintenance_report(root, incident, "resolved", evidence={"tests": "passed"}, now=3)


def test_source_code_can_change_with_before_after_identity_and_preserved_provenance(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    before = state(root)["active"]["source_identity_before"]
    path = root / "workflows/native_task.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    maintenance_report(root, incident, "resolved", evidence={"tests": {"exit_code": 0}}, now=2)
    active = state(root)["active"]
    assert active["source_identity_before"] == before
    assert active["source_identity_after"] == source_identity(root)
    assert active["source_identity_after"] != before


@pytest.mark.parametrize("outcome,evidence", [
    ("success", {"checks": True}), ("resolved", None), ("resolved", {}), ("resolved", {"invalid": float("nan")}),
])
def test_terminal_report_requires_explicit_structured_evidence(maintenance_root, outcome, evidence):
    incident = delivered(maintenance_root)["incident_id"]
    maintenance_claim(maintenance_root, incident, now=1)
    with pytest.raises(ValueError):
        maintenance_report(maintenance_root, incident, outcome, evidence=evidence, now=2)
    assert state(maintenance_root)["active"]["state"] == "claimed"


def test_native_transport_preserves_app_context_and_filters_g_without_mutating_parent(maintenance_root, native_transport, monkeypatch):
    tools, record, inherited = native_transport
    before = dict(os.environ)
    original = os.access

    def guarded(path, *args, **kwargs):
        if "g:" in os.fsdecode(path).casefold():
            raise AssertionError("Maintenance must not search G entries")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, "access", guarded)
    result = maintenance_tick(maintenance_root, PROBLEM | {"agentapi_available": True}, now=0)
    assert result["state"] == "delivered"
    observed = read_json(record)
    controller = read_json(runtime_dir(maintenance_root) / "control/controller.json")
    assert observed["arguments"][:2] == ["send-message", controller["conversation_id"]]
    assert observed["path"] == str(tools)
    assert observed["project"] == "native-project-fixture"
    assert observed["token_present"] is True
    assert observed["lab_present"] is False
    assert os.environ["PATH"] == inherited
    assert dict(os.environ) == before
    assert "fixture-secret" not in json.dumps(state(maintenance_root))


def test_concurrent_maintenance_tick_keeps_existing_incident_without_send(maintenance_root):
    root = maintenance_root
    delivered(root)
    before = state(root)
    calls = []
    with FileLock(runtime_dir(root) / "control/maintenance.lock", stale_seconds=300, timeout=0):
        result = maintenance_tick(root, PROBLEM, now=10**9, transport=lambda *args: calls.append(args))
    assert result["state"] == "maintenance_busy"
    assert result["blocks_research"] is True
    assert state(root) == before
    assert calls == []


def test_claim_reminders_persist_intent_preserve_owner_and_stop_at_three(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    original = state(root)["active"]
    calls = []

    def transport(conversation, prompt):
        active = state(root)["active"]
        progress = active["claim_reconciliation"]
        assert active["state"] == "claimed" and active["conversation_id"] == conversation
        assert active["protected_before"] == original["protected_before"]
        assert active["source_identity_before"] == original["source_identity_before"]
        assert active["claimed_at"] == original["claimed_at"]
        assert progress["last_delivery"]["state"] == "dispatching"
        assert progress["deliveries"] == len(calls) + 1
        assert "not a new claim" in prompt and "native maintenance report " + incident in prompt
        calls.append(conversation)
        return {"delivered": True}

    assert maintenance_tick(root, PROBLEM, now=3600, transport=transport)["state"] == "awaiting_terminal_report"
    for timestamp in (3601, 7201, 14401):
        assert maintenance_tick(root, PROBLEM, now=timestamp, transport=transport)["state"] == "claim_continuation_delivered"
    blocked = maintenance_tick(root, PROBLEM, now=28801, transport=transport)
    assert blocked["state"] == "claim_reconciliation_required" and blocked["blocks_research"] is True
    assert len(calls) == 3 and set(calls) == {original["conversation_id"]}
    assert state(root)["active"]["state"] == "claimed" and state(root)["history"] == []


def test_claim_progress_or_busy_observation_delays_continuation(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    source = root / "workflows/native_task.py"
    source.write_text(source.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    calls = []
    transport = lambda *args: calls.append(args)
    assert maintenance_tick(root, PROBLEM, now=3500, transport=transport)["state"] == "awaiting_terminal_report"
    assert maintenance_tick(root, PROBLEM | {"controller_busy": True}, now=7000, transport=transport)["state"] == "awaiting_terminal_report"
    assert maintenance_tick(root, PROBLEM, now=10599, transport=transport)["state"] == "awaiting_terminal_report"
    assert calls == []
    assert maintenance_tick(root, PROBLEM, now=10600, transport=transport)["state"] == "claim_continuation_delivered"
    assert len(calls) == 1


def test_claim_continuation_timeout_does_not_expose_errors_or_release_claim(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)

    def transport(*_):
        raise subprocess.TimeoutExpired("private-token-command", 30)

    result = maintenance_tick(root, PROBLEM, now=3601, transport=transport)
    assert result["state"] == "claim_continuation_ambiguous" and result["blocks_research"] is True
    assert state(root)["active"]["claim_reconciliation"]["last_delivery"]["error_type"] == "TimeoutExpired"
    assert "private-token" not in json.dumps(state(root))
    assert maintenance_tick(root, PROBLEM, now=3602, transport=transport)["state"] == "awaiting_terminal_report"


def test_claim_continuation_preserves_a_real_report_arriving_during_send(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)

    def transport(*_):
        maintenance_report(root, incident, "retryable", evidence={"native_terminal": "failed"}, now=3602)
        return {"delivered": True}

    assert maintenance_tick(root, PROBLEM, now=3601, transport=transport)["state"] == "reported"
    assert state(root)["active"]["report"]["outcome"] == "retryable"


def test_claim_owner_change_never_redirects_existing_repair(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    controller_file = runtime_dir(root) / "control/controller.json"
    atomic_write_json(controller_file, read_json(controller_file) | {"conversation_id": str(uuid4())})
    calls = []
    result = maintenance_tick(root, PROBLEM, now=3601, transport=lambda *args: calls.append(args))
    assert result["state"] == "claim_owner_reconciliation_required" and calls == []
    assert state(root)["active"]["state"] == "claimed"


def test_stop_after_claim_reminder_intent_prevents_transport(maintenance_root, monkeypatch):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    original = module._claim_continuation_prompt

    def stop_then_prompt(*args):
        paths_for(root).stop.write_text("operator pause", encoding="utf-8")
        return original(*args)

    monkeypatch.setattr(module, "_claim_continuation_prompt", stop_then_prompt)
    calls = []
    result = maintenance_tick(root, PROBLEM, now=3601, transport=lambda *args: calls.append(args))
    assert result["state"] == "claim_continuation_suppressed_stop" and calls == []
    assert state(root)["active"]["state"] == "claimed"
    assert state(root)["active"]["claim_reconciliation"]["deliveries"] == 0


@contextmanager
def _held_startup_lock(root):
    path = root / ".native-start.lock"
    path.write_bytes(b"0")
    with path.open("r+b") as handle:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def test_live_startup_lock_prevents_claim_but_failed_acceptance_alone_does_not(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    assert read_json(runtime_dir(root) / "control/controller.json")["accepted"] is False
    with _held_startup_lock(root):
        result = maintenance_claim(root, incident, now=1)
        assert result["state"] == "waiting_startup_native_reconciliation" and result["claim_acquired"] is False
        assert state(root)["active"]["state"] == "delivered"
    assert (root / ".native-start.lock").read_bytes() == b"0"
    assert maintenance_claim(root, incident, now=2)["claim_acquired"] is True


def test_live_startup_or_research_work_prevents_claim_reminders(maintenance_root):
    root = maintenance_root
    incident = delivered(root)["incident_id"]
    maintenance_claim(root, incident, now=1)
    calls = []
    with _held_startup_lock(root):
        result = maintenance_tick(root, PROBLEM, now=3601, transport=lambda *args: calls.append(args))
        assert result["state"] == "awaiting_terminal_report"
    database = active_attempt(root)
    before = database.read_bytes()
    assert maintenance_tick(root, PROBLEM, now=7201, transport=lambda *args: calls.append(args))["state"] == "awaiting_terminal_report"
    assert database.read_bytes() == before and calls == []
