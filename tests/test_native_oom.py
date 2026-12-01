from types import SimpleNamespace
from uuid import uuid4

from lab.native import processes
from lab.native.broker import Broker
from lab.native.maintenance import maintenance_claim, maintenance_report, maintenance_status
from lab.native.processes import WorkerPool
from lab.native.settings import runtime_dir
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
