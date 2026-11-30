from types import SimpleNamespace

import pytest

from lab.native import processes
from lab.native.processes import WorkerPool
from lab.paths import paths_for
from lab.store import atomic_write_json, read_json
from test_native_pipeline import system


SYSTEM_POPEN = processes.subprocess.Popen


def fake_process(monkeypatch):
    child = SimpleNamespace(pid=900000, poll=lambda: None)
    def launch(command, *args, **kwargs):
        return child if "lab.native.worker" in command else SYSTEM_POPEN(command, *args, **kwargs)
    monkeypatch.setattr(processes.subprocess, "Popen", launch)
    monkeypatch.setattr(processes, "process_started", lambda pid: 123 if pid == child.pid else None)
    return child


def operation(pool):
    path = next(pool.directory.glob("*/operation.json"))
    return path, read_json(path)


def test_live_child_is_not_declared_failed_after_journal_write_error(system, monkeypatch):
    fake_process(monkeypatch)
    actual = processes.atomic_write_json
    def fail_after_spawn(path, value):
        if path.name == "operation.json" and value.get("state") == "running":
            raise OSError("Synthetic interrupted parent journal write")
        actual(path, value)
    monkeypatch.setattr(processes, "atomic_write_json", fail_after_spawn)
    pool = WorkerPool(system)
    with pytest.raises(OSError, match="journal"):
        pool.request("backtest", "H-0001", {"version": 1})
    path, record = operation(pool)
    assert record["state"] == "launching" and pool.busy()
    assert not (path.parent / "result.json").exists()
    assert pool._live(record, path.parent)


def test_dead_worker_retries_same_operation_instead_of_rejecting_candidate(system, monkeypatch):
    child = fake_process(monkeypatch)
    clock = [1000.0]
    monkeypatch.setattr(processes.time, "time", lambda: clock[0])
    pool = WorkerPool(system)
    pool.request("holdout", "H-0001", {"version": 1})
    path, first = operation(pool)
    child.poll = lambda: 1
    monkeypatch.setattr(processes, "process_started", lambda _: None)
    clock[0] += 31
    pool.reconcile()
    assert read_json(path)["state"] == "retry_wait"
    assert not (path.parent / "result.json").exists()
    clock[0] += 11
    fake_process(monkeypatch)
    pool.request("holdout", "H-0001", {"version": 1})
    after = read_json(path)
    assert after["state"] == "running" and after["attempts"] == 2
    assert after["operation_id"] == first["operation_id"]


def test_retry_budget_applies_to_worker_only_and_preserves_committed_result(system, monkeypatch):
    child = fake_process(monkeypatch)
    pool = WorkerPool(system)
    pool.request("backtest", "H-0001", {"version": 1})
    path, record = operation(pool)
    record.update(attempts=3, launched_at=0)
    atomic_write_json(path, record)
    child.poll = lambda: 1
    monkeypatch.setattr(processes, "process_started", lambda _: None)
    pool.reconcile()
    assert read_json(path)["state"] == "finished"
    assert read_json(path.parent / "result.json")["error_type"] == "WorkerRetriesExhausted"
    result = pool.request("backtest", "H-0001", {"version": 1})
    assert result["exit_code"] == 1


def test_source_policy_split_and_manifest_bind_worker_cache(system, monkeypatch):
    fake_process(monkeypatch)
    pool = WorkerPool(system)
    pool.request("leakcheck", "H-0001", {"version": 1})
    path, record = operation(pool)
    execution = record["identity"]["execution"]
    assert set(execution) == {"source_hash", "policy_id", "split_id", "manifest_sha256"}
    record["state"] = "handled"
    atomic_write_json(path, record)
    atomic_write_json(path.parent / "result.json", {"ok": True})
    pool.children.clear()
    manifest = paths_for(system).data_dir / "manifest.jsonl"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("{}\n")
    assert pool.request("leakcheck", "H-0001", {"version": 1}) is None
    assert len(list(pool.directory.glob("*/operation.json"))) == 2


def test_unknown_spawn_keeps_slot_until_process_registration(system, monkeypatch):
    fake_process(monkeypatch)
    pool = WorkerPool(system)
    pool.request("backtest", "H-0001", {"version": 1})
    path, record = operation(pool)
    record.update(state="launching", launched_at=0)
    record.pop("pid")
    record.pop("started")
    atomic_write_json(path, record)
    pool.children.clear()
    pool.reconcile()
    assert read_json(path)["state"] == "launching" and pool.busy()
    assert not (path.parent / "result.json").exists()
