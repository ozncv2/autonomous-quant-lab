import importlib
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from lab.native.broker import Broker


PROJECT_ROOT = Path(__file__).resolve().parents[1]
broker_module = importlib.import_module("lab.native.broker")
bootstrap_module = importlib.import_module("lab.native.bootstrap")


@pytest.fixture
def native_transport(tmp_path, monkeypatch):
    if os.name == "nt":
        pytest.skip("Real executable fixture is POSIX; Windows path semantics are tested separately")
    tools = tmp_path / "app-injected-tools"
    tools.mkdir()
    executable = tools / "agentapi"
    executable.write_text("#!" + sys.executable + "\n"
        "import json, os, pathlib, sys\n"
        "pathlib.Path(os.environ['NATIVE_TEST_RECORD']).write_text(json.dumps({"
        "'arguments': sys.argv[1:], 'path': os.environ['PATH'],"
        "'project': os.environ.get('ANTIGRAVITY_PROJECT_ID'),"
        "'token_present': 'ANTIGRAVITY_CSRF_TOKEN' in os.environ,"
        "'lab_present': any(key.startswith('LAB_') for key in os.environ)}))\n", encoding="utf-8")
    executable.chmod(0o755)
    record = tmp_path / "native-delivery.json"
    inherited = os.pathsep.join([r"G:\OneDrive - Istanbul Universitesi\Belgeler\IDM Computer Solutions\UltraEdit",
                                str(tools), r"G:\Masaüstü\Software\Koplayama dosyalra"])
    monkeypatch.setenv("PATH", inherited)
    monkeypatch.setenv("LAB_DATA_DIR", "G:/ignored-old-data")
    monkeypatch.setenv("ANTIGRAVITY_PROJECT_ID", "native-project-fixture")
    monkeypatch.setenv("ANTIGRAVITY_CSRF_TOKEN", "fixture-secret-not-printed")
    monkeypatch.setenv("NATIVE_TEST_RECORD", str(record))
    return tools, record, inherited


def test_direct_native_delivery_filters_search_and_child_environment_without_parent_changes(tmp_path, native_transport, monkeypatch):
    tools, record, inherited = native_transport
    before = dict(os.environ)
    original = os.access

    def guarded(path, *args, **kwargs):
        if "g:" in os.fsdecode(path).casefold():
            raise AssertionError("Native executable discovery must never inspect an excluded G entry")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(os, "access", guarded)
    broker = object.__new__(Broker)
    broker.root = tmp_path
    assert broker._send("conversation-fixture", "native-task") == {"delivered": True, "returncode": 0}
    observed = json.loads(record.read_text())
    assert observed == {"arguments": ["send-message", "conversation-fixture", "native-task"],
                        "path": str(tools), "project": "native-project-fixture", "token_present": True, "lab_present": False}
    assert os.environ["PATH"] == inherited
    assert dict(os.environ) == before


def test_sidecar_launcher_filters_own_process_and_preserves_native_capability(tmp_path, native_transport):
    tools, record, inherited = native_transport
    before = dict(os.environ)
    probe = """
import json, os, runpy, subprocess, sys
loaded = runpy.run_path(sys.argv[1], run_name='native_sidecar_probe')
subprocess.run(['agentapi', '--help'], check=True)
print(json.dumps({'path': os.environ['PATH'], 'lab_present': 'LAB_DATA_DIR' in os.environ,
                  'host_ready': loaded['NATIVE_HOST_POLICY']['ready'],
                  'warning_codes': [entry['code'] for entry in loaded['NATIVE_HOST_POLICY']['warnings']]}))
"""
    result = subprocess.run([sys.executable, "-E", "-s", "-B", "-c", probe,
                             str(PROJECT_ROOT / "scripts/native_broker.py")],
                            cwd=tmp_path, env=dict(os.environ), capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
    observed = json.loads(result.stdout)
    assert observed["path"] == str(tools)
    assert observed["host_ready"] is True
    assert observed["lab_present"] is False
    assert observed["warning_codes"].count("inherited_path_entry_excluded") == 2
    delivery = json.loads(record.read_text())
    assert delivery["token_present"] is True
    assert delivery["project"] == "native-project-fixture"
    assert os.environ["PATH"] == inherited
    assert dict(os.environ) == before


def test_missing_native_transport_reports_capability_gap_without_searching_g(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", "G:/unrelated-tools")
    monkeypatch.setattr(bootstrap_module, "preflight", lambda root, strict: {"ready": True})

    def forbidden(*args, **kwargs):
        raise AssertionError("An empty effective PATH must not probe the forbidden inherited directory")

    monkeypatch.setattr(os, "access", forbidden)
    result = broker_module.run(tmp_path, once=True)
    assert result["state"] == "blocked_native_transport"
    assert "agentapi is absent" in result["error"]
    assert os.environ["PATH"] == "G:/unrelated-tools"
