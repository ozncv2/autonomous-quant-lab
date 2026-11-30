import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from lab.native import cli as native_cli
from lab.native_host import audit_launch_environment, native_process_environment


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCTOR_SCRIPT = PROJECT_ROOT / "scripts/native_doctor.py"


def _snapshot(root):
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in root.rglob("*") if path.is_file()}


@pytest.fixture
def launchers(monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    modules = {}
    for name in ("native_doctor", "native_setup"):
        specification = importlib.util.spec_from_file_location(name, PROJECT_ROOT / "scripts" / (name + ".py"))
        module = importlib.util.module_from_spec(specification)
        monkeypatch.setitem(sys.modules, name, module)
        specification.loader.exec_module(module)
        modules[name] = module
    monkeypatch.setattr(modules["native_doctor"], "audit_launch_environment",
                        lambda: audit_launch_environment(environ={}, windows=False))
    return modules["native_doctor"], modules["native_setup"]


@pytest.mark.skipif(os.name == "nt", reason="Real standalone execution is POSIX-only; Windows registry calls are mocked in other tests")
def test_stdlib_policy_only_checks_paths_without_creating_an_environment(native_root, monkeypatch):
    monkeypatch.setenv("LAB_DATA_DIR", "G:/unused-process-data")
    monkeypatch.setenv("LAB_LOCKED_DIR", "G:/unused-process-locked")
    before_environment = dict(os.environ)
    before = _snapshot(native_root)
    env = {"PATH": os.environ.get("PATH", ""), "LAB_DATA_DIR": os.environ["LAB_DATA_DIR"],
           "LAB_LOCKED_DIR": os.environ["LAB_LOCKED_DIR"]}
    result = subprocess.run([sys.executable, "-E", "-S", "-B", str(DOCTOR_SCRIPT),
                             "--root", str(native_root), "--policy-only"],
                            cwd=native_root.parent, env=env, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr + result.stdout
    report = json.loads(result.stdout)
    assert report["phase"] == "host_policy_clear"
    assert report["host_policy_clear"] is True
    assert report["ready"] is False
    assert report["local_ready"] is False
    assert report["native_ready"] is False
    assert report["running_observed"] is False
    assert report["checked_paths"]["data_dir"] == str(native_root / "market")
    assert report["checked_paths"]["locked_dir"] == str(native_root / "locked")
    assert len(report["host_policy"]["warnings"]) == 2
    assert dict(os.environ) == before_environment
    assert _snapshot(native_root) == before
    assert not (native_root / ".venv").exists()
    assert not (native_root / ".native-runtime").exists()


@pytest.mark.parametrize("argument,value", [
    ("--root", "G:/old-checkout"),
    ("--config-home", "G:/Antigravity/config"),
    ("--data-dir", "G:/native-data"),
    ("--locked-dir", "G:/native-locked"),
    ("--source-data", "G:/old-data"),
])
def test_doctor_rejects_forbidden_launch_paths_before_starting_a_subprocess(native_root, launchers, monkeypatch, capsys, argument, value):
    doctor, _ = launchers

    def forbidden(*args, **kwargs):
        raise AssertionError("No subprocess may start for a forbidden path")

    monkeypatch.setattr(doctor.subprocess, "run", forbidden)
    before = _snapshot(native_root)
    arguments = ["--root", str(native_root), "--policy-only", argument, value]
    assert doctor.main(arguments) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["phase"] == "host_policy_required"
    assert "G: drive" in report["reason"]
    assert report["ready"] is False
    assert _snapshot(native_root) == before
    assert not (native_root / ".venv").exists()
    assert not (native_root / ".native-runtime").exists()


def test_doctor_rejects_forbidden_native_config_path_before_setup(native_root, launchers, monkeypatch, capsys):
    doctor, _ = launchers
    configuration = native_root / "config/native.toml"
    configuration.write_text(configuration.read_text().replace('data_dir = "market"', 'data_dir = "G:/old-market"'))

    def forbidden(*args, **kwargs):
        raise AssertionError("Configuration must be checked before subprocess execution")

    monkeypatch.setattr(doctor.subprocess, "run", forbidden)
    before = _snapshot(native_root)
    assert doctor.main(["--root", str(native_root), "--policy-only"]) == 2
    report = json.loads(capsys.readouterr().out)
    assert "data_dir" in report["reason"]
    assert "G: drive" in report["reason"]
    assert _snapshot(native_root) == before


@pytest.mark.parametrize("field", ["home", "executable", "base-executable", "base-prefix", "base-exec-prefix"])
def test_doctor_rejects_venv_configuration_pointing_to_forbidden_drive(native_root, launchers, monkeypatch, capsys, field):
    doctor, _ = launchers
    configuration = native_root / ".venv/pyvenv.cfg"
    configuration.parent.mkdir()
    configuration.write_text(field + " = G:/previous-python\n")

    def forbidden(*args, **kwargs):
        raise AssertionError("A forbidden venv must not be executed")

    monkeypatch.setattr(doctor.subprocess, "run", forbidden)
    before = _snapshot(native_root)
    assert doctor.main(["--root", str(native_root)]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["phase"] == "host_policy_required"
    assert "native Python " + field in report["reason"]
    assert "G: drive" in report["reason"]
    assert _snapshot(native_root) == before
    assert not (native_root / ".native-runtime").exists()


@pytest.mark.parametrize("arguments", [
    ["register-lane", "analysis-carbon", "--receipt", "G:/lane-receipt.json"],
    ["import-free", "G:/source-descriptor.json"],
])
def test_cli_rejects_forbidden_receipt_or_descriptor_before_git_and_json_reads(native_root, monkeypatch, capsys, arguments):
    def forbidden(*args, **kwargs):
        raise AssertionError("Forbidden CLI inputs must be rejected before Git, JSON or queue access")

    monkeypatch.setattr(native_cli, "assert_branch", forbidden)
    monkeypatch.setattr(native_cli, "read_json", forbidden)
    monkeypatch.setattr(native_cli, "queue_for", forbidden)
    before = _snapshot(native_root)
    assert native_cli.main(["--root", str(native_root), *arguments]) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["ok"] is False
    assert "G: drive" in report["error"]
    assert _snapshot(native_root) == before


@pytest.mark.parametrize("blocker", ["persistent_environment", "forbidden_data_path"])
def test_setup_stops_before_mkdir_or_subprocess_when_policy_is_blocked(native_root, launchers, monkeypatch, capsys, blocker):
    doctor, setup = launchers
    arguments = ["--root", str(native_root)]
    if blocker == "persistent_environment":
        monkeypatch.setattr(doctor, "audit_launch_environment", lambda: {
            "ready": False, "complete": False, "blocking_reasons": [{"code": "persistent_environment_unreadable"}]})
    else:
        arguments.extend(["--data-dir", "G:/old-data"])
    before = _snapshot(native_root)

    def forbidden(*args, **kwargs):
        raise AssertionError("Setup must not mutate or launch anything until policy passes")

    monkeypatch.setattr(setup, "setup_environment", forbidden)
    monkeypatch.setattr(Path, "mkdir", forbidden)
    monkeypatch.setattr(setup.subprocess, "run", forbidden)
    assert setup.main(arguments) == 2
    report = json.loads(capsys.readouterr().out)
    assert report["phase"] == "host_policy_required"
    assert report["ready"] is False
    assert _snapshot(native_root) == before


def test_setup_policy_only_never_creates_runtime_even_when_policy_passes(native_root, launchers, monkeypatch, capsys):
    _, setup = launchers

    def forbidden(*args, **kwargs):
        raise AssertionError("Policy-only mode cannot prepare or launch setup")

    monkeypatch.setattr(setup, "setup_environment", forbidden)
    monkeypatch.setattr(setup.subprocess, "run", forbidden)
    before = _snapshot(native_root)
    assert setup.main(["--root", str(native_root), "--policy-only"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["phase"] == "host_policy_clear"
    assert report["ready"] is False
    assert _snapshot(native_root) == before
    assert not (native_root / ".venv").exists()
    assert not (native_root / ".native-runtime").exists()


def test_setup_child_environment_is_local_without_mutating_parent_environment(native_root, launchers, monkeypatch):
    _, setup = launchers
    parent = {"PATH": str(native_root / "tools"), "HOME": str(native_root / "home"),
              "LAB_DATA_DIR": "G:/ignored-parent-data", "LAB_LOCKED_DIR": "G:/ignored-parent-locked",
              "PYTHONPATH": "inherited-module-path", "GIT_DIR": "inherited-repository", "OPENAI_API_KEY": "test-secret"}
    monkeypatch.setattr(os, "environ", parent)
    before = dict(parent)
    files = _snapshot(native_root)
    environment, directories = setup.setup_environment(native_root, {"runtime_directory": str(native_root / ".native-runtime")})
    assert parent == before
    assert _snapshot(native_root) == files
    assert all(not path.exists() for path in directories)
    assert "LAB_DATA_DIR" not in environment and "LAB_LOCKED_DIR" not in environment
    assert "GIT_DIR" not in environment and "PYTHONPATH" not in environment
    assert "OPENAI_API_KEY" not in environment
    assert all(Path(environment[name]).is_relative_to(native_root) for name in
               ("TEMP", "TMP", "TMPDIR", "PIP_CACHE_DIR", "PYTHONPYCACHEPREFIX", "PYTHONUSERBASE"))


@pytest.mark.parametrize("policy_only", [False, True])
def test_reported_inherited_path_entries_do_not_block_local_doctor(native_root, policy_only):
    parent = dict(os.environ)
    inherited = os.pathsep.join([r"G:\OneDrive - Istanbul Universitesi\Belgeler\IDM Computer Solutions\UltraEdit",
                                native_process_environment(environ=parent)["PATH"], r"G:\Masaüstü\Software\Koplayama dosyalra"])
    env = {**parent, "PATH": inherited}
    command = [sys.executable, "-E", "-S", "-B", str(DOCTOR_SCRIPT), "--root", str(native_root)]
    if policy_only:
        command.append("--policy-only")
    result = subprocess.run(command, cwd=native_root.parent, env=env, capture_output=True, text=True)
    report = json.loads(result.stdout)
    assert result.returncode == (0 if policy_only else 2), result.stderr + result.stdout
    assert report["phase"] == ("host_policy_clear" if policy_only else "python_environment_required")
    assert report["host_policy"]["ready"] is True
    exclusions = report["host_policy"]["path_environment"]["path_sanitization"]["excluded_entries"]
    assert sum("G:" in entry["value"] for entry in exclusions) == 2
    assert dict(os.environ) == parent
    assert not (native_root / ".venv").exists()
    assert not (native_root / ".native-runtime").exists()


@pytest.mark.skipif(os.name == "nt", reason="The Bash launcher is for Linux/macOS")
def test_real_bash_launcher_sanitizes_path_before_python_lookup(native_root):
    parent = dict(os.environ)
    bash = shutil.which("bash")
    assert bash
    inherited = os.pathsep.join([r"G:\OneDrive - Istanbul Universitesi\Belgeler\IDM Computer Solutions\UltraEdit",
                                native_process_environment(environ=parent)["PATH"], r"G:\Masaüstü\Software\Koplayama dosyalra"])
    result = subprocess.run([bash, str(PROJECT_ROOT / "scripts/native_bootstrap.sh"),
                             "--root", str(native_root), "--policy-only"], cwd=native_root.parent,
                            env={**parent, "PATH": inherited, "NATIVE_PYTHON": sys.executable},
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert report["phase"] == "host_policy_clear"
    assert report["host_policy"]["path_environment"]["path_sanitization"]["excluded_entries"] == []
    assert report["checked_paths"]["data_dir"] == str(native_root / "market")
    assert dict(os.environ) == parent
    assert not (native_root / ".venv").exists()
    assert not (native_root / ".native-runtime").exists()
