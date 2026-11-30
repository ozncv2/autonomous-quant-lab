import importlib
import os
from pathlib import Path
import sqlite3

import pytest

from lab.native.contracts import LANES
from lab.native.settings import file_hash, lane_dir, lane_root, runtime_dir, source_identity
from lab.store import FileLock, atomic_write_json, process_started, read_json
from test_native_bootstrap import _ready_lanes, bootstrap_root


native = importlib.import_module("lab.native.bootstrap")


def _snapshot(*directories):
    return {str(path): (path.read_bytes(), path.stat().st_mtime_ns)
            for directory in directories for path in directory.rglob("*")
            if path.is_file() and path.name not in {"queue.sqlite3-wal", "queue.sqlite3-shm"}}


def _change_skill(root):
    path = root / ".agents/skills/ag-native-analysis/SKILL.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nUse the current task evidence.\n", encoding="utf-8")


def _queued_task(queue):
    return queue.enqueue("analysis", {"prompt": "Preserve this task", "output_schema": {},
                                     "role": "analysis", "hashes": {}},
                         "analysis-carbon", "refresh-preservation")


def test_refresh_updates_only_workspaces_and_current_identity_without_archive_access(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    queue = _ready_lanes(root)
    job = _queued_task(queue)
    outbox = lane_dir(root, "analysis-carbon") / "outbox/keep.json"
    atomic_write_json(outbox, {"preserve": True})
    _change_skill(root)
    installation_file = root / "state/native_installation.json"
    before = read_json(installation_file)
    protected = _snapshot(runtime_dir(root), *(bootstrap_root[key] for key in
                          ("source_data", "source_locked", "data_dir", "locked_dir")))
    original_outbox = outbox.read_bytes()
    archives = [bootstrap_root[key] for key in ("source_data", "source_locked", "data_dir", "locked_dir")]

    def no_archive_access(method):
        def checked(path, *args, **kwargs):
            if any(path == archive or path.is_relative_to(archive) for archive in archives):
                raise AssertionError("Workspace refresh accessed an archive")
            return method(path, *args, **kwargs)
        return checked

    with monkeypatch.context() as guard:
        for name in ("open", "stat", "lstat", "iterdir"):
            guard.setattr(Path, name, no_archive_access(getattr(Path, name)))
        result = native.refresh_workspaces(root)
    after = read_json(installation_file)
    assert result["state"] == "workspaces_refreshed"
    assert result["changed"] is True
    assert result["archive_reimported"] is False
    assert result["native_runtime_verified"] is False
    assert after["current_source_identity"] == source_identity(root)
    assert {key: value for key, value in before.items() if key not in {"workspaces", "current_source_identity"}} == {
        key: value for key, value in after.items() if key not in {"workspaces", "current_source_identity"}}
    assert protected == _snapshot(runtime_dir(root), *(bootstrap_root[key] for key in
                                ("source_data", "source_locked", "data_dir", "locked_dir")))
    assert queue.get(job.task_id) == job
    assert outbox.read_bytes() == original_outbox
    for lane in ("analysis-carbon", "analysis-neon"):
        relative = ".agents/skills/ag-native-analysis/SKILL.md"
        assert file_hash(lane_dir(root, lane) / relative) == file_hash(root / relative)


def test_refresh_is_a_write_free_noop_when_current(bootstrap_root):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    _change_skill(root)
    native.refresh_workspaces(root)
    before = _snapshot(root, lane_root(root))
    result = native.refresh_workspaces(root)
    assert result["state"] == "workspaces_current"
    assert result["changed"] is False
    assert _snapshot(root, lane_root(root)) == before


@pytest.mark.parametrize("filename", ["native_task.py", "native_smoke.py"])
def test_refresh_preserves_acceptance_records_and_exposes_stale_script_evidence(bootstrap_root, filename):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    _ready_lanes(root)
    assert native.preflight(root, strict=True)["ready"] is True
    receipts = _snapshot(runtime_dir(root))
    smokes = {lane: (lane_dir(root, lane) / "outbox/native_smoke.json").read_bytes() for lane in LANES}
    workflow = root / "workflows" / filename
    workflow.write_text(workflow.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    native.refresh_workspaces(root)
    report = native.preflight(root, strict=True)
    assert report["ready"] is False
    assert all(not check["ready"] for check in report["checks"]["lanes"].values())
    assert _snapshot(runtime_dir(root)) == receipts
    assert {lane: (lane_dir(root, lane) / "outbox/native_smoke.json").read_bytes() for lane in LANES} == smokes


@pytest.mark.parametrize("activity", ["broker", "attempt", "launching", "running", "terminating", "worker_started", "worker_lock"])
def test_refresh_refuses_live_or_unreconciled_work_without_changes(bootstrap_root, activity):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    queue = _ready_lanes(root)
    _change_skill(root)
    directory = runtime_dir(root)
    if activity == "attempt":
        queue.claim(_queued_task(queue).task_id)
    elif activity == "broker":
        atomic_write_json(directory / "broker.lock", FileLock._record())
    elif activity in {"launching", "running", "terminating"}:
        atomic_write_json(directory / "operations/pending/operation.json", {"state": activity})
    else:
        atomic_write_json(directory / "operations/finished/operation.json", {"state": "finished"})
        name = "worker_started.json" if activity == "worker_started" else "worker.lock"
        atomic_write_json(directory / "operations/finished" / name,
                          {"pid": os.getpid(), "started": process_started(os.getpid()), "ts": "2000-01-01T00:00:00+00:00"})
    before = _snapshot(root, lane_root(root))
    with pytest.raises(ValueError, match="broker|active native attempts|numerical"):
        native.refresh_workspaces(root)
    assert _snapshot(root, lane_root(root)) == before


def test_refresh_observes_committed_active_attempts_in_open_wal(bootstrap_root):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    queue = _ready_lanes(root)
    job = _queued_task(queue)
    _change_skill(root)
    connection = sqlite3.connect(queue.path)
    try:
        connection.execute("SELECT count(*) FROM attempts").fetchone()
        attempt = queue.claim(job.task_id)
        wal = Path(str(queue.path) + "-wal")
        assert wal.is_file() and wal.stat().st_size > 0
        before = _snapshot(root, lane_root(root))
        with pytest.raises(ValueError, match="active native attempts"):
            native.refresh_workspaces(root)
        assert _snapshot(root, lane_root(root)) == before
        assert queue.get_attempt(attempt.attempt_id) == attempt
    finally:
        connection.close()


@pytest.mark.parametrize("damage", ["incomplete", "plan", "checkpoint", "split", "foreign", "shared_clone"])
def test_refresh_rejects_invalid_installation_without_repairing_history(bootstrap_root, damage):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    _change_skill(root)
    installation_file = root / "state/native_installation.json"
    installation = read_json(installation_file)
    if damage == "incomplete":
        installation["copy_complete"] = False
    elif damage == "plan":
        installation["copy_plan_hash"] = "changed"
    elif damage == "checkpoint":
        (runtime_dir(root) / "bootstrap/copied.jsonl").unlink()
    elif damage == "split":
        installation["split_id"] = "changed"
    elif damage == "foreign":
        installation["root"] = str(root / "another-clone")
    else:
        (root / ".git/commondir").write_text("G:/unreadable-original/.git\n", encoding="utf-8")
    atomic_write_json(installation_file, installation)
    before = _snapshot(root, lane_root(root))
    with pytest.raises(ValueError):
        native.refresh_workspaces(root)
    assert _snapshot(root, lane_root(root)) == before


def test_refresh_rejects_forbidden_installed_source_lexically(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    installation_file = root / "state/native_installation.json"
    installation = read_json(installation_file)
    installation["source_data_dir"] = "G:/must-not-be-inspected"
    atomic_write_json(installation_file, installation)
    before = _snapshot(root, lane_root(root))
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        if "G:" in str(path):
            raise AssertionError("Forbidden path reached filesystem access")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    with pytest.raises(ValueError, match="G:"):
        native.refresh_workspaces(root)
    assert _snapshot(root, lane_root(root)) == before


def test_refresh_reports_host_blocker_before_repository_access(bootstrap_root, monkeypatch):
    policy = {"ready": False, "blocking_reasons": ["persistent_lab_override"], "warnings": []}
    monkeypatch.setattr(native, "host_policy", lambda: policy)

    def forbidden(*args, **kwargs):
        raise AssertionError("Repository accessed before host acceptance")

    monkeypatch.setattr(native, "resolve_allowed_path", forbidden)
    report = native.refresh_workspaces(bootstrap_root["root"])
    assert report["state"] == "blocked_host_policy"
    assert report["ready"] is False


def test_refresh_prevalidates_every_lane_before_rewriting_any_lane(bootstrap_root):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    _change_skill(root)
    (lane_dir(root, LANES[-1]) / "unexpected.txt").write_text("preserve", encoding="utf-8")
    before = _snapshot(root, lane_root(root))
    with pytest.raises(ValueError, match="Unexpected files"):
        native.refresh_workspaces(root)
    assert _snapshot(root, lane_root(root)) == before
