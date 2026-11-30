from datetime import UTC, datetime
from concurrent.futures import ThreadPoolExecutor
import importlib
import json
import os
from pathlib import Path
import sys
import threading

import pytest
from pydantic import ValidationError

from lab.native import cli, startup
from lab.native.contracts import LANES, LaneReceipt
from lab.native.settings import lane_dir, runtime_dir
from lab.paths import paths_for
from lab.store import FileLock, atomic_write_json, process_started, read_json
from test_native_bootstrap import bootstrap_root, _bootstrap, _ready_lanes


native = importlib.import_module("lab.native.bootstrap")
broker_module = importlib.import_module("lab.native.broker")


@pytest.fixture
def installed(bootstrap_root):
    _bootstrap(bootstrap_root)
    return bootstrap_root


@pytest.fixture
def native_python(installed, monkeypatch):
    root = installed["root"]
    executable = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    executable.parent.mkdir(parents=True)
    executable.write_text("test interpreter", encoding="utf-8")
    monkeypatch.setattr(sys, "executable", str(executable))
    monkeypatch.setattr(sys, "prefix", str(root / ".venv"))
    return executable


def _no_models(*args, **kwargs):
    raise AssertionError("No model or research broker call is allowed before genuine native acceptance")


def _transport_available(monkeypatch):
    monkeypatch.setattr(startup.shutil, "which", lambda *args, **kwargs: sys.executable)


def test_finalize_prepares_one_guarded_sidecar_without_resetting_completed_installation(installed, native_python, monkeypatch):
    root = installed["root"]
    home = root / "app-config"
    receipt = read_json(root / "state/native_installation.json")
    preserved = [root / "state/native_installation.json", runtime_dir(root) / "bootstrap/inputs.json",
                 runtime_dir(root) / "bootstrap/copied.jsonl", *installed["data_dir"].rglob("*.parquet"),
                 *installed["locked_dir"].rglob("*.parquet")]
    before = {path: path.read_bytes() for path in preserved}
    atomic_write_json(home / "config.json", {"theme": "dark", "sidecars": {"other-system": {"enabled": True}}})
    monkeypatch.setattr(broker_module, "run", _no_models)
    monkeypatch.setattr(native, "bootstrap", _no_models)
    first = startup.finalize(root, config_home=home)
    second = startup.finalize(root, config_home=home)
    assert first["state"] == second["state"] == "finalization_prepared"
    assert first["local_ready"] is True and first["native_ready"] is False
    assert first["running_observed"] is False
    assert first["archive_recopy_performed"] is False
    assert first["sidecar"]["id"] == second["sidecar"]["id"]
    sidecar = read_json(Path(first["sidecar"]["sidecar_file"]))
    assert sidecar["args"][-1] == "supervise"
    assert sidecar["command"] == str(native_python)
    config = read_json(home / "config.json")
    assert set(config["sidecars"]) == {"other-system", first["sidecar"]["id"]}
    assert config["theme"] == "dark" and config["sidecars"]["other-system"] == {"enabled": True}
    assert {path: path.read_bytes() for path in preserved} == before
    assert read_json(root / "state/native_installation.json") == receipt
    assert not (runtime_dir(root) / "service.json").exists()


def test_finalize_refreshes_instructions_without_reimporting_or_replacing_archive_provenance(installed, native_python):
    root = installed["root"]
    original = read_json(root / "state/native_installation.json")
    source = root / ".agents/skills/ag-native-analysis/SKILL.md"
    source.write_text(source.read_text(encoding="utf-8") + "\nNew valid instruction.\n", encoding="utf-8")
    result = startup.finalize(root, config_home=root / "app-config")
    updated = read_json(root / "state/native_installation.json")
    assert result["workspaces"]["changed"] is True
    assert updated["current_source_identity"] != original["current_source_identity"]
    assert {k: v for k, v in updated.items() if k not in {"workspaces", "current_source_identity"}} == {
        k: v for k, v in original.items() if k not in {"workspaces", "current_source_identity"}}
    assert (lane_dir(root, "analysis-carbon") / ".agents/skills/ag-native-analysis/SKILL.md").read_bytes() == source.read_bytes()
    assert result["archive_recopy_performed"] is False


def test_finalize_requires_this_checkouts_venv_before_writing_config(installed):
    root = installed["root"]
    with pytest.raises((ValueError, FileNotFoundError)):
        startup.finalize(root, config_home=root / "app-config")
    assert not (root / "app-config").exists()
    assert not (runtime_dir(root) / "startup").exists()


def test_finalize_does_not_install_sidecar_for_damaged_copy(installed, native_python):
    root = installed["root"]
    next(installed["locked_dir"].rglob("*.parquet")).write_bytes(b"damaged")
    result = startup.finalize(root, config_home=root / "app-config")
    assert result["state"] == "blocked_local_preflight"
    assert result["local_ready"] is False
    assert not (root / "app-config").exists()


def test_generated_plan_is_incomplete_guidance_and_cannot_verify_any_lane(installed, native_python):
    root = installed["root"]
    result = startup.finalize(root, config_home=root / "app-config")
    plan = read_json(Path(result["acceptance_plan"]))
    assert plan["templates_are_evidence"] is False and plan["creates_conversations"] is False
    assert set(plan["lanes"]) == set(LANES)
    for lane in LANES:
        item = plan["lanes"][lane]
        assert item["ready"] is False
        assert all(value is False for value in item["isolation_template"]["checks"].values())
        with pytest.raises(ValidationError):
            LaneReceipt.model_validate(item["registration_template"])
        with pytest.raises(ValueError):
            native.validate_readiness(root, lane, item["isolation_template"])
    assert not (runtime_dir(root) / "readiness").exists()


def test_supervisor_waits_without_native_calls_or_research_side_effects(installed, monkeypatch):
    root = installed["root"]
    monkeypatch.setattr(broker_module, "run", _no_models)
    _transport_available(monkeypatch)
    monkeypatch.setenv("ANTIGRAVITY_CSRF_TOKEN", "must-not-appear-in-reports")
    result = startup.supervise(root, once=True)
    assert result["state"] == "waiting_native_acceptance"
    assert result["local_ready"] is True and result["native_ready"] is False
    assert result["agentapi_available"] is True
    assert result["conversation_api_connection_verified"] is False
    assert "must-not-appear-in-reports" not in json.dumps(result)
    assert not (runtime_dir(root) / "service.json").exists()
    assert not (runtime_dir(root) / "operations").exists()
    assert not (runtime_dir(root) / "readiness").exists()


def test_supervisor_reports_missing_transport_after_real_acceptance(installed, monkeypatch):
    root = installed["root"]
    _ready_lanes(root)
    monkeypatch.setenv("PATH", "G:/forbidden-tools")
    monkeypatch.setattr(broker_module, "run", _no_models)
    def no_access(*args, **kwargs):
        raise AssertionError("The forbidden inherited path must not be searched")
    monkeypatch.setattr(os, "access", no_access)
    result = startup.supervise(root, once=True)
    assert result["state"] == "waiting_native_transport"
    assert result["native_ready"] is True and result["running_observed"] is False
    assert os.environ["PATH"] == "G:/forbidden-tools"


def test_supervisor_hands_off_only_when_all_real_acceptance_checks_pass(installed, monkeypatch):
    root = installed["root"]
    _ready_lanes(root)
    _transport_available(monkeypatch)
    calls = []
    def run(actual, *, once):
        calls.append((actual, once))
        assert native.preflight(actual, strict=True)["ready"] is True
        assert startup.startup_status(actual)["observed"] is True
        return {"state": "broker-test-double"}
    monkeypatch.setattr(broker_module, "run", run)
    result = startup.supervise(root, once=True)
    assert calls == [(root, True)]
    assert result["state"] == "research_handoff"
    assert result["running_observed"] is False
    assert native.runtime_status(root)["service_verified_running"] is False


def test_running_supervisor_resumes_automatically_when_acceptance_arrives(installed, monkeypatch):
    root = installed["root"]
    _transport_available(monkeypatch)
    monkeypatch.setattr(startup, "settings", lambda root: {"runtime": {"startup_poll_seconds": 2}})
    waiting = threading.Event()
    inspect = startup._readiness
    def observed(actual):
        report = inspect(actual)
        if report["state"] == "waiting_native_acceptance":
            waiting.set()
        return report
    class TestShutdown(Exception):
        pass
    calls = []
    def run(actual, *, once):
        assert native.preflight(actual, strict=True)["ready"] is True
        calls.append((actual, once))
        raise TestShutdown()
    monkeypatch.setattr(startup, "_readiness", observed)
    monkeypatch.setattr(broker_module, "run", run)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(startup.supervise, root)
        assert waiting.wait(10)
        assert calls == []
        _ready_lanes(root)
        with pytest.raises(TestShutdown):
            future.result(timeout=10)
    assert calls == [(root, False)]
    assert not (runtime_dir(root) / "startup/supervisor.lock").exists()


def test_supervisor_checks_host_policy_before_writing_runtime_state(installed, monkeypatch):
    root = installed["root"]
    monkeypatch.setattr(native, "host_policy", lambda: {"ready": False, "blocking_reasons": ["fixture"]})
    monkeypatch.setattr(broker_module, "run", _no_models)
    assert startup.supervise(root, once=True)["state"] == "blocked_host_policy"
    assert not (runtime_dir(root) / "startup").exists()


def test_broker_rechecks_strict_acceptance_when_it_changes_during_handoff(installed, monkeypatch):
    root = installed["root"]
    _ready_lanes(root)
    _transport_available(monkeypatch)
    inspect = startup._readiness
    def revoke(actual):
        observed = inspect(actual)
        assert observed["state"] == "research_handoff"
        (runtime_dir(actual) / "readiness/analysis-carbon.json").unlink()
        return observed
    monkeypatch.setattr(startup, "_readiness", revoke)
    monkeypatch.setattr(broker_module, "Broker", _no_models)
    result = startup.supervise(root, once=True)
    assert result["broker"]["state"] == "blocked_bootstrap"
    assert not (runtime_dir(root) / "service.json").exists()


def test_supervisor_respects_stop_before_broker_handoff(installed, monkeypatch):
    root = installed["root"]
    _ready_lanes(root)
    _transport_available(monkeypatch)
    paths_for(root).stop.write_text("user stop", encoding="utf-8")
    monkeypatch.setattr(broker_module, "run", _no_models)
    result = startup.supervise(root, once=True)
    assert result["state"] == "paused"
    assert paths_for(root).stop.read_text(encoding="utf-8") == "user stop"


def test_duplicate_supervisor_and_existing_broker_do_not_start_more_workers(installed, monkeypatch):
    root = installed["root"]
    _ready_lanes(root)
    _transport_available(monkeypatch)
    monkeypatch.setattr(broker_module, "run", _no_models)
    with FileLock(runtime_dir(root) / "startup/supervisor.lock", stale_seconds=300):
        assert startup.supervise(root, once=True)["state"] == "supervisor_already_registered"
    with FileLock(runtime_dir(root) / "broker.lock", stale_seconds=300):
        assert startup.supervise(root, once=True)["state"] == "observing_existing_broker"


def test_setup_heartbeat_is_never_research_running_evidence(installed, native_python):
    root = installed["root"]
    home = root / "app-config"
    startup.finalize(root, config_home=home)
    directory = runtime_dir(root) / "startup"
    with FileLock(directory / "supervisor.lock", stale_seconds=300):
        record = {"root": str(root), "pid": os.getpid(), "started": process_started(os.getpid()),
                  "at": datetime.now(UTC).timestamp(), "state": "waiting_native_acceptance"}
        atomic_write_json(directory / "status.json", record)
        observed = native.doctor(root, config_home=home)
        assert observed["sidecar_configured"] is True
        assert observed["supervisor_running_observed"] is True
        assert observed["running_observed"] is False and observed["native_ready"] is False
        assert observed["phase"] == "native_setup_required"
        assert [item["kind"] for item in observed["next_actions"]] == ["complete_native_acceptance"]
        record["started"] += 1
        atomic_write_json(directory / "status.json", record)
        assert startup.startup_status(root)["observed"] is False


@pytest.mark.parametrize("field,value", [("pid", -1), ("started", -1), ("root", "/different-checkout")])
def test_new_broker_lock_cannot_claim_another_process_fresh_heartbeat(installed, field, value):
    root = installed["root"]
    with FileLock(runtime_dir(root) / "broker.lock", stale_seconds=300):
        heartbeat = {"state": "running", "at": datetime.now(UTC).timestamp(), "root": str(root),
                     "pid": os.getpid(), "started": process_started(os.getpid())}
        heartbeat[field] = value
        atomic_write_json(runtime_dir(root) / "service.json", heartbeat)
        status = native.runtime_status(root)
        assert status["service_observation"]["broker_process_verified"] is True
        assert status["service_observation"]["heartbeat_fresh"] is True
        assert status["service_verified_running"] is False


def test_finalize_cli_reports_prepared_waiting_state_without_claiming_ready(installed, native_python, capsys):
    root = installed["root"]
    result = cli.main(["--root", str(root), "finalize", "--config-home", str(root / "app-config")])
    assert result == 0
    report = json.loads(capsys.readouterr().out)
    assert report["state"] == "finalization_prepared"
    assert report["native_ready"] is False and report["running_observed"] is False
