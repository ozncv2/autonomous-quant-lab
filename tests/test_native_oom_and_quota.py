import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from lab.native import processes
from lab.native.broker import Broker
from lab.native.maintenance import maintenance_claim, maintenance_report, maintenance_status
from lab.native.processes import WorkerPool
from lab.native.quota_shutdown import evaluate_quota_shutdown
from lab.native.settings import runtime_dir
from lab.paths import paths_for
from lab.store import atomic_write_json, read_json
from test_native_pipeline import system


SYSTEM_POPEN = processes.subprocess.Popen


def _fake_worker(monkeypatch, *, capture=None):
    child = SimpleNamespace(pid=900001, poll=lambda: None)

    def launch(command, *args, **kwargs):
        if "lab.native.worker" in command:
            if capture is not None:
                capture.append((command, kwargs.get("env", {})))
            return child
        return SYSTEM_POPEN(command, *args, **kwargs)

    monkeypatch.setattr(processes.subprocess, "Popen", launch)
    monkeypatch.setattr(processes, "process_started", lambda pid: 456 if pid == child.pid else None)
    return child


def test_linux_worker_launch_uses_cgroup_v2_memory_limit(system, monkeypatch):
    captured = []
    _fake_worker(monkeypatch, capture=captured)
    monkeypatch.setattr(processes, "_cgroup_scope_tools", lambda: ("/usr/bin/systemd-run", "/usr/bin/systemctl"))
    monkeypatch.setattr(processes, "_systemd_env", lambda: {"XDG_RUNTIME_DIR": "/run/user/1000"})

    pool = WorkerPool(system)
    assert pool.request("backtest", "H-0001", {"version": 1}) is None
    assert len(captured) == 1
    command, env = captured[0]
    assert command[:3] == ["/usr/bin/systemd-run", "--user", "--scope"]
    assert f"MemoryMax={12 * 1024**3}" in command
    assert "MemorySwapMax=0" in command
    assert "OOMPolicy=kill" in command
    assert "lab.native.worker" in command
    assert env["XDG_RUNTIME_DIR"] == "/run/user/1000"

    op_file = next(pool.directory.glob("*/operation.json"))
    op = read_json(op_file)
    assert op["cgroup_unit"].startswith("hyblock-worker-")
    assert op["memory_max_bytes"] == 12 * 1024**3


def test_oom_killed_worker_halts_retries_preserves_measurements_and_triggers_maintenance(system, monkeypatch):
    child = _fake_worker(monkeypatch)
    monkeypatch.setattr(processes, "_cgroup_scope_tools", lambda: ("/usr/bin/systemd-run", "/usr/bin/systemctl"))
    monkeypatch.setattr(processes, "_systemd_env", lambda: {"XDG_RUNTIME_DIR": "/run/user/1000"})
    preserved_roots = []
    monkeypatch.setattr(processes, "_preserve_measurements", lambda root: (preserved_roots.append(root) or True))

    pool = WorkerPool(system)
    pool.request("backtest", "H-0001", {"version": 1})
    op_file = next(pool.directory.glob("*/operation.json"))
    unit = read_json(op_file)["cgroup_unit"]

    child.poll = lambda: -9
    monkeypatch.setattr(processes, "process_started", lambda _: None)
    monkeypatch.setattr(
        processes,
        "_detect_cgroup_oom",
        lambda observed_unit, exit_code=None: {
            "oom_killed": True,
            "source": "cgroup_v2_systemd",
            "unit": observed_unit,
            "result": "oom-kill",
            "memory_peak_bytes": 12 * 1024**3,
            "exit_code": 137,
        }
        if observed_unit == unit
        else None,
    )

    pool.reconcile()
    op = read_json(op_file)
    assert op["state"] == "oom_killed"
    assert op["attempts"] == 1
    assert op["measurements_preserved"] is True
    assert preserved_roots == [system]

    result = read_json(op_file.parent / "result.json")
    assert result["ok"] is False
    assert result["error_type"] == "WorkerOOMKilled"
    assert result["oom_killed"] is True
    assert result["measurements_preserved"] is True

    # Must NOT retry under unchanged conditions
    assert pool.request("backtest", "H-0001", {"version": 1}) is None
    assert read_json(op_file)["attempts"] == 1
    assert read_json(op_file)["state"] == "oom_killed"
    assert len(pool.oom_incidents()) == 1

    # Broker tick in controller mode must surface OOM error to Antigravity maintenance
    config = system / "config/native.toml"
    text = config.read_text(encoding="utf-8")
    if 'execution_mode = "lanes"' in text:
        config.write_text(text.replace('execution_mode = "lanes"', 'execution_mode = "controller"'), encoding="utf-8")
    conv_id = str(uuid4())
    atomic_write_json(runtime_dir(system) / "control/controller.json", {
        "version": 1,
        "root": str(system),
        "source": "workflow_return",
        "conversation_id": conv_id,
        "accepted": True,
        "hashes": {"source_hash": "fixture"},
    })
    monkeypatch.setattr("lab.native.controller.readiness", lambda root, strict=True: {
        "ready": True, "errors": [], "conversation_id": conv_id,
    })

    sent = []
    broker = Broker(system, transport=lambda cid, prompt: (sent.append((cid, prompt)) or {"delivered": True}), workers=pool)
    tick_result = broker.tick(dispatch=False, publish=False)
    assert tick_result["state"] == "maintenance_required"
    assert tick_result["maintenance"]["state"] == "delivered"
    assert len(sent) == 1
    assert sent[0][0] == conv_id
    assert "Worker OOM-killed" in sent[0][1]

    incident_id = maintenance_status(system)["incident_id"]
    claimed = maintenance_claim(system, incident_id)
    assert claimed["claim_acquired"] is True
    reported = maintenance_report(system, incident_id, "resolved", evidence={"fix": "reduced memory footprint"})
    assert reported["state"] == "reported"
    assert read_json(op_file)["state"] == "oom_resolved"
    assert pool.oom_incidents() == []


def test_quota_auto_shutdown_disabled_by_default(system):
    tick = {"queue": {"counts": {"WAITING_QUOTA": 1}, "active_lanes": {}}, "workers": []}
    result = evaluate_quota_shutdown(system, tick, now=1000, platform="linux", boot_id="boot-1")
    assert result == {"enabled": False, "state": "disabled"}
    assert not (runtime_dir(system) / "control/quota_watch.json").exists()


def test_quota_auto_shutdown_countdown_boot_reset_and_trigger(system):
    config = system / "config/native.toml"
    text = config.read_text(encoding="utf-8")
    text = text.replace("quota_auto_shutdown = false", "quota_auto_shutdown = true")
    text = text.replace("quota_shutdown_after_seconds = 21600", 'quota_shutdown_after_seconds = 3600\nshutdown_webhook_url = "https://example.invalid/hook"')
    config.write_text(text, encoding="utf-8")

    tick_quota = {
        "queue": {"counts": {"WAITING_QUOTA": 1, "READY": 0, "DISPATCHED": 0, "RUNNING": 0}, "active_lanes": {}},
        "workers": [],
        "maintenance": {"state": "healthy"},
    }
    notified = []
    powered_off = []

    first = evaluate_quota_shutdown(
        system, tick_quota, now=1000, platform="linux", boot_id="boot-1",
        notify=lambda url, payload: (notified.append((url, payload)) or {"sent": True}),
        poweroff=lambda: (powered_off.append(True) or {"returncode": 0}),
    )
    assert first["state"] == "quota_countdown"
    assert powered_off == []

    # Active lane resets countdown
    tick_active = {
        "queue": {"counts": {"WAITING_QUOTA": 1}, "active_lanes": {"analysis-carbon": "att-1"}},
        "workers": [],
    }
    idle = evaluate_quota_shutdown(system, tick_active, now=2000, platform="linux", boot_id="boot-1")
    assert idle["state"] == "idle"

    # Restart countdown at t=3000
    assert evaluate_quota_shutdown(system, tick_quota, now=3000, platform="linux", boot_id="boot-1")["state"] == "quota_countdown"
    # Boot ID change resets countdown so a freshly started VM never shuts down immediately
    assert evaluate_quota_shutdown(system, tick_quota, now=9000, platform="linux", boot_id="boot-2")["state"] == "quota_countdown"
    assert powered_off == []

    # After 3600s under same boot_id on Linux, notify + poweroff trigger once
    triggered = evaluate_quota_shutdown(
        system, tick_quota, now=12600, platform="linux", boot_id="boot-2",
        notify=lambda url, payload: (notified.append((url, payload)) or {"sent": True}),
        poweroff=lambda: (powered_off.append(True) or {"returncode": 0}),
    )
    assert triggered["state"] == "shutdown_triggered"
    assert len(notified) == 1
    assert notified[0][0] == "https://example.invalid/hook"
    assert powered_off == [True]
    event = read_json(runtime_dir(system) / "control/quota_shutdown_event.json")
    assert event["boot_id"] == "boot-2"
    assert event["elapsed_seconds"] == pytest.approx(3600.0)

    # Subsequent tick does not double-trigger
    again = evaluate_quota_shutdown(
        system, tick_quota, now=12610, platform="linux", boot_id="boot-2",
        poweroff=lambda: (powered_off.append(True) or {"returncode": 0}),
    )
    assert again["state"] == "shutdown_already_triggered"
    assert powered_off == [True]

    # STOP file suppresses shutdown
    paths_for(system).stop.write_text("pause\n", encoding="utf-8")
    suppressed = evaluate_quota_shutdown(system, tick_quota, now=20000, platform="linux", boot_id="boot-3")
    assert suppressed["state"] == "suppressed_stop"
