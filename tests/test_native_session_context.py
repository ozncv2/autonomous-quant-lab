import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).absolute().parents[1] / "scripts/native_context.py"
SPEC = importlib.util.spec_from_file_location("native_session_context_probe", SCRIPT)
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


def _native_environment():
    return {name: "private-test-value-" + name for name in probe.NATIVE_ENVIRONMENT_VARIABLES}


def test_correct_cwd_and_native_variables_allow_only_an_unverified_api_attempt(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    environment = _native_environment()
    report = probe.inspect_context(tmp_path, surface="terminal", environ=environment)
    assert report["ready_for_conversation_api"] is True
    assert report["cwd"]["matches_root"] is True
    assert report["launch_surface"] == {"declared": "terminal", "verified": False}
    assert report["api_connection_attempted"] is False
    assert report["api_connection_verified"] is False
    assert report["native_acceptance_checked"] is False
    assert report["workspace_hint"]["app_project_verified"] is False
    assert report["venv"]["configuration_present"] is False
    assert report["venv"]["python_present"] is False
    output = json.dumps(report)
    assert all(value not in output for value in environment.values())


def test_explicit_cwd_workflow_without_api_variables_is_not_global_api_unavailability(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    report = probe.inspect_context(tmp_path, surface="workflow", environ={})
    assert report["ready_for_conversation_api"] is False
    assert report["cwd"]["matches_root"] is True
    assert report["reason_codes"] == ["native_environment_missing_in_this_process"]
    assert not any(report["environment_presence"].values())
    assert report["launch_surface"]["verified"] is False
    action = next(row for row in report["next_actions"] if row["kind"] == "probe_native_app_context")
    assert "do not establish that the App API is unavailable" in action["instruction"]


@pytest.mark.parametrize("workspace", [r"\\H:\algoritmic_hyblock_antigravity" + "\\", r'["\\H:\algoritmic_hyblock_antigravity\"]'])
def test_bad_workspace_is_a_lexical_hint_and_does_not_touch_its_target(tmp_path, monkeypatch, workspace):
    monkeypatch.chdir(tmp_path)
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        assert "h:" not in str(path).casefold()
        assert "g:" not in str(path).casefold()
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    environment = _native_environment() | {"WORKSPACES": workspace}
    report = probe.inspect_context(tmp_path, surface="workflow", environ=environment)
    assert report["workspace_hint"]["malformed_local_drive_prefix"] is True
    assert report["workspace_hint"]["paths_accessed"] is False
    assert report["ready_for_conversation_api"] is False
    assert workspace not in json.dumps(report)
    recovery = next(row for row in report["next_actions"] if row["kind"] == "repair_app_project_folder")
    assert "Settings > Folders" in recovery["instruction"]
    assert recovery["automatic_repair_performed"] is False


@pytest.mark.parametrize("workspace", [r"H:\algoritmic_hyblock_antigravity", "file:///H:/algoritmic_hyblock_antigravity", r"\\unknown-host\share", r"G:\untouched"])
def test_unrelated_workspace_strings_are_not_resolved_or_claimed_valid(tmp_path, monkeypatch, workspace):
    monkeypatch.chdir(tmp_path)
    observed = []
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        observed.append(str(path))
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    report = probe.inspect_context(tmp_path, environ={"WORKSPACES": workspace})
    assert report["workspace_hint"]["malformed_local_drive_prefix"] is False
    assert report["workspace_hint"]["app_project_verified"] is False
    assert not any("unknown-host" in item or "g:" in item.casefold() or "h:" in item.casefold() for item in observed)


@pytest.mark.parametrize("root", ["G:/untouched", r"G:\untouched", r"\\H:\broken", r"\\unknown-host\share"])
def test_rejected_root_does_not_reach_any_path_io_or_host_audit(monkeypatch, root):
    def forbidden(*args, **kwargs):
        raise AssertionError("Rejected roots must not cause filesystem or registry access")

    monkeypatch.setattr(Path, "lstat", forbidden)
    monkeypatch.setattr(Path, "is_file", forbidden)
    monkeypatch.setattr(probe, "audit_launch_environment", forbidden)
    report = probe.inspect_context(root, environ=_native_environment())
    assert report["reason_codes"] == ["local_path_required"]
    assert report["ready_for_conversation_api"] is False


@pytest.mark.parametrize("surface", ["terminal", "sidecar"])
def test_g_actual_cwd_is_rejected_before_repository_io(tmp_path, monkeypatch, surface):
    monkeypatch.setattr(os, "getcwd", lambda: "G:/untouched")

    def forbidden(*args, **kwargs):
        raise AssertionError("Forbidden CWD must not be inspected")

    monkeypatch.setattr(Path, "lstat", forbidden)
    report = probe.inspect_context(tmp_path, surface=surface, environ=_native_environment())
    assert report["reason_codes"] == ["local_path_required"]
    assert report["host_policy"]["checked"] is False


def test_blocked_host_environment_is_redacted_and_prevents_root_io(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    environment = _native_environment() | {"PYTHONHOME": "G:/private-host-value"}

    def forbidden(*args, **kwargs):
        raise AssertionError("Blocked host policy must be reported before path inspection")

    monkeypatch.setattr(Path, "lstat", forbidden)
    report = probe.inspect_context(tmp_path, environ=environment)
    assert report["reason_codes"] == ["host_policy_required"]
    assert "unsafe_environment_path" in report["host_policy"]["blocking_codes"]
    assert all(value not in json.dumps(report) for value in environment.values())
    assert report["ready_for_conversation_api"] is False


def test_g_path_entries_are_only_a_redacted_warning_and_environment_is_unchanged(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    environment = _native_environment() | {"PATH": "G:/untouched-bin"}
    before = dict(environment)
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        assert "g:" not in str(path).casefold()
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    report = probe.inspect_context(tmp_path, environ=environment)
    assert report["ready_for_conversation_api"] is True
    assert "inherited_path_entry_excluded" in report["host_policy"]["warning_codes"]
    assert environment == before
    assert all(value not in json.dumps(report) for value in environment.values())


def test_declared_surface_and_all_variables_cannot_override_wrong_actual_cwd(tmp_path, monkeypatch):
    root = tmp_path / "b"
    root.mkdir()
    monkeypatch.chdir(tmp_path)
    report = probe.inspect_context(root, surface="terminal", environ=_native_environment())
    assert report["ready_for_conversation_api"] is False
    assert report["reason_codes"] == ["cwd_root_mismatch"]
    assert report["cwd"]["observed"] == str(tmp_path)


def test_allowed_different_terminal_cwd_does_not_imply_app_folder_repair(tmp_path, monkeypatch):
    root = tmp_path / "b"
    root.mkdir()
    monkeypatch.chdir(tmp_path)
    report = probe.inspect_context(root, surface="terminal", environ={})
    assert not any(row["kind"] == "repair_app_project_folder" for row in report["next_actions"])
    retry = next(row for row in report["next_actions"] if row["kind"] == "rerun_with_repository_cwd")
    assert retry["root"] == str(root)
    assert "explicit process Cwd and --root" in retry["instruction"]
    native_probe = next(row for row in report["next_actions"] if row["kind"] == "probe_native_app_context")
    assert "current B project's native terminal" in native_probe["instruction"]


@pytest.mark.parametrize("environment", [{}, _native_environment()])
def test_sidecar_configuration_cwd_is_neutral_and_does_not_trigger_project_repair(tmp_path, monkeypatch, environment):
    root = tmp_path / "b"
    root.mkdir()
    sidecar_directory = tmp_path / "sidecars/native-b"
    sidecar_directory.mkdir(parents=True)
    monkeypatch.chdir(sidecar_directory)
    report = probe.inspect_context(root, surface="sidecar", environ=environment)
    assert report["root"]["allowed"] is True
    assert report["root"]["canonical"] == str(root)
    assert report["cwd"]["allowed"] is True
    assert report["cwd"]["matches_root"] is False
    assert report["cwd"]["repository_match_expected"] is False
    assert report["cwd"]["assessment"] == "different_cwd_expected_for_declared_sidecar"
    assert report["reason_codes"] == []
    assert not any(row["kind"] == "repair_app_project_folder" for row in report["next_actions"])
    assert not any(row["kind"] == "probe_native_app_context" for row in report["next_actions"])
    assert any(row["kind"] == "inspect_sidecar_transport" for row in report["next_actions"])
    assert report["ready_for_conversation_api"] is False
    assert report["api_connection_verified"] is False
    assert report["launch_surface"]["verified"] is False


@pytest.mark.parametrize("value", ["", " ", None])
def test_empty_native_variable_is_not_connection_readiness(tmp_path, monkeypatch, value):
    monkeypatch.chdir(tmp_path)
    environment = _native_environment()
    environment["ANTIGRAVITY_CSRF_TOKEN"] = value
    report = probe.inspect_context(tmp_path, environ=environment)
    assert report["environment_presence"]["ANTIGRAVITY_CSRF_TOKEN"] is False
    assert report["ready_for_conversation_api"] is False


def test_venv_presence_is_reported_without_loading_or_executing_it(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    venv = tmp_path / ".venv"
    python_path = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python_path.parent.mkdir(parents=True)
    python_path.write_text("not executable", encoding="utf-8")
    (venv / "pyvenv.cfg").write_text("home = G:/must-not-be-read", encoding="utf-8")
    report = probe.inspect_context(tmp_path, environ={})
    assert report["venv"] == {"configuration_present": True, "python_present": True, "dependencies_checked": False}


@pytest.mark.skipif(os.name == "nt", reason="A symlink creation privilege is not assumed on Windows")
def test_venv_link_to_g_is_rejected_without_following_it(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".venv").symlink_to("G:/untouched", target_is_directory=True)
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        assert "g:" not in str(path).casefold()
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    report = probe.inspect_context(tmp_path, environ=_native_environment())
    assert report["reason_codes"] == ["local_path_validation_failed"]
    assert report["ready_for_conversation_api"] is False


def test_stdlib_cli_runs_without_site_packages_and_does_not_write_or_expose_values(tmp_path):
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith("ANTIGRAVITY_") and key != "WORKSPACES"}
    environment.update(_native_environment())
    before = dict(environment)
    completed = subprocess.run([sys.executable, "-E", "-S", "-B", str(SCRIPT), "--root", str(tmp_path),
                                "--surface", "sidecar"], cwd=tmp_path, env=environment,
                               capture_output=True, text=True, timeout=30, check=False)
    assert completed.returncode == 0, completed.stderr
    report = json.loads(completed.stdout)
    assert report["ready_for_conversation_api"] is True
    assert report["process_environment_modified"] is False
    assert report["persistent_environment_modified"] is False
    assert list(tmp_path.iterdir()) == []
    assert environment == before
    assert all(value not in completed.stdout for value in _native_environment().values())
