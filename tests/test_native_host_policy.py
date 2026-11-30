from copy import deepcopy
import importlib
import json
import os
from pathlib import Path
import subprocess

import pytest

from lab.native.contracts import LaneReceipt
from lab.native_host import audit_launch_environment
from lab.native.settings import runtime_dir
from lab.store import atomic_write_json
from test_native_bootstrap import bootstrap_root


native = importlib.import_module("lab.native.bootstrap")


def _snapshot(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def _blocking_report(scope: str) -> dict:
    report = audit_launch_environment(environ={}, windows=False)
    report["ready"] = False
    if scope == "unknown":
        reason = {"code": "persistent_environment_unreadable", "scope": "machine",
                  "source": "HKEY_LOCAL_MACHINE", "detail": {"code": "permission_denied"}}
        report["complete"] = False
        report["data_environment"]["complete"] = False
        report["data_environment"]["errors"] = [reason]
    else:
        reason = {"code": "persistent_lab_override", "scope": scope,
                  "variable": "LAB_DATA_DIR", "value": "G:/system-a-data"}
        report["data_environment"]["findings"] = [reason]
    report["blocking_reasons"] = [reason]
    return report


@pytest.mark.parametrize("scope", ["user", "machine", "unknown"])
def test_host_blocker_is_reported_before_repository_access(bootstrap_root, monkeypatch, scope):
    root = bootstrap_root["root"]
    before = _snapshot(root)
    report = _blocking_report(scope)
    monkeypatch.setattr(native, "audit_launch_environment", lambda: deepcopy(report))

    def forbidden(*args, **kwargs):
        raise AssertionError("Repository inspection must not begin before the host policy passes")

    monkeypatch.setattr(native, "resolve_allowed_path", forbidden)
    monkeypatch.setattr(native, "assert_branch", forbidden)
    setup = native.bootstrap(root)
    assert setup["state"] == "blocked_host_policy"
    assert setup["host_policy"]["blocking_reasons"] == report["blocking_reasons"]
    assert setup["host_policy"]["persistent_environment_modified"] is False
    for strict in (False, True):
        checked = native.preflight(root, strict=strict)
        assert checked["ready"] is False
        assert checked["phase"] == "host_policy_required"
        assert checked["host_policy"]["data_environment"] == report["data_environment"]
    assert native.doctor(root)["phase"] == "host_policy_required"
    with pytest.raises(ValueError, match="HOST_POLICY_REQUIRED"):
        native.prepare_workspaces(root)
    with pytest.raises(ValueError, match="HOST_POLICY_REQUIRED"):
        native.install_sidecar(root)
    assert _snapshot(root) == before


def test_process_lab_overrides_are_ignored_without_changing_parent_environment(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    monkeypatch.setenv("LAB_DATA_DIR", "G:/system-a-data")
    monkeypatch.setenv("LAB_LOCKED_DIR", "G:/system-a-locked")
    before = dict(os.environ)
    result = native.bootstrap(root)
    assert result["local_ready"] is True
    assert result["data_dir"] == str(bootstrap_root["data_dir"])
    assert result["locked_dir"] == str(bootstrap_root["locked_dir"])
    assert {row["variable"] for row in result["host_policy"]["warnings"]} == {"LAB_DATA_DIR", "LAB_LOCKED_DIR"}
    assert result["host_policy"]["persistent_environment_modified"] is False
    assert dict(os.environ) == before


def test_inherited_g_path_does_not_block_physical_bootstrap_or_inspect_g(bootstrap_root, monkeypatch):
    excluded = [r"G:\OneDrive - Istanbul Universitesi\Belgeler\IDM Computer Solutions\UltraEdit",
                r"G:\Masaüstü\Software\Koplayama dosyalra"]
    monkeypatch.setenv("PATH", os.pathsep.join([excluded[0], os.environ.get("PATH", ""), excluded[1]]))
    before = dict(os.environ)
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        if "g:" in str(path).casefold():
            raise AssertionError("An inherited excluded PATH entry must not be inspected")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    result = native.bootstrap(bootstrap_root["root"])
    assert result["local_ready"] is True
    assert result["copy_complete"] is True
    assert result["host_policy"]["ready"] is True
    warnings = [row for row in result["host_policy"]["warnings"] if row["code"] == "inherited_path_entry_excluded"]
    assert len(warnings) == 2
    assert dict(os.environ) == before
    assert native.preflight(bootstrap_root["root"])["ready"] is True
    assert native.preflight(bootstrap_root["root"], strict=True)["ready"] is False


@pytest.mark.parametrize("argument", ["source_data", "source_locked", "data_dir", "locked_dir"])
def test_explicit_g_archive_path_is_rejected_before_filesystem_or_lock(bootstrap_root, monkeypatch, argument):
    root = bootstrap_root["root"]
    before = _snapshot(root)

    def forbidden(*args, **kwargs):
        raise AssertionError("No filesystem operation is allowed for the rejected path")

    with monkeypatch.context() as context:
        context.setattr(Path, "lstat", forbidden)
        context.setattr(Path, "resolve", forbidden)
        context.setattr(native, "audit_launch_environment", forbidden)
        with pytest.raises(ValueError, match="G:"):
            native.bootstrap(root, **{argument: Path("G:/system-a")})
    assert _snapshot(root) == before


@pytest.mark.parametrize("command", ["bootstrap", "preflight", "doctor", "runtime_status", "prepare_workspaces", "install_sidecar"])
def test_g_repository_is_rejected_before_path_io(monkeypatch, command):
    def forbidden(*args, **kwargs):
        raise AssertionError("A forbidden drive must be rejected lexically")

    monkeypatch.setattr(Path, "lstat", forbidden)
    monkeypatch.setattr(Path, "resolve", forbidden)
    with pytest.raises(ValueError, match="G:"):
        getattr(native, command)(Path("G:/system-a"))


def test_clone_check_rejects_local_worktree_registration_without_reading_its_target(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    directory = root / ".git/worktrees/system-a"
    directory.mkdir(parents=True)
    marker = directory / "gitdir"
    marker.write_text("G:/system-a/.git\n", encoding="utf-8")
    before = _snapshot(root)
    original = Path.read_text

    def guarded_read(path, *args, **kwargs):
        if path == marker:
            raise AssertionError("The external worktree target must not even be inspected")
        return original(path, *args, **kwargs)

    def forbidden(*args, **kwargs):
        raise AssertionError("Clone independence must be checked without invoking Git")

    with monkeypatch.context() as context:
        context.setattr(Path, "read_text", guarded_read)
        context.setattr(subprocess, "run", forbidden)
        with pytest.raises(ValueError, match="external worktree paths were not inspected"):
            native._independent_clone(root)
    assert _snapshot(root) == before


def test_clone_check_reads_only_local_metadata_for_alternate_object_storage(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    marker = root / ".git/objects/info/alternates"
    marker.write_text("G:/system-a/.git/objects\n", encoding="utf-8")

    def forbidden(*args, **kwargs):
        raise AssertionError("Git must not follow the alternate object directory")

    monkeypatch.setattr(subprocess, "run", forbidden)
    with pytest.raises(ValueError, match="object storage"):
        native._independent_clone(root)
    assert marker.read_text(encoding="utf-8") == "G:/system-a/.git/objects\n"


def test_forbidden_receipt_path_does_not_create_bootstrap_state(bootstrap_root):
    root = bootstrap_root["root"]
    atomic_write_json(root / "state/native_installation.json", {"root": str(root), "data_dir": "G:/system-a-data"})
    before = _snapshot(root)
    with pytest.raises(ValueError, match="G:"):
        native.bootstrap(root)
    assert _snapshot(root) == before
    assert not runtime_dir(root).exists()


def test_manifest_path_guard_runs_before_a_g_partition_can_be_inspected(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    native.bootstrap(root)
    manifest = bootstrap_root["data_dir"] / "manifest.jsonl"
    rows = [json.loads(line) for line in manifest.read_text().splitlines()]
    rows[0]["path"] = "G:/system-a-data/partition.parquet"
    manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    original = Path.lstat

    def guarded(path, *args, **kwargs):
        if "g:" in str(path).casefold():
            raise AssertionError("Forbidden partition reached a filesystem operation")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "lstat", guarded)
    with pytest.raises(ValueError, match="G:"):
        native._coverage(root, bootstrap_root["data_dir"], bootstrap_root["locked_dir"])


def test_readiness_workspace_and_sidecar_home_reject_g_before_access(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    registration = LaneReceipt(conversation_id="native-real-analysis-carbon", expected_model="gemini-4-carbon",
        expected_effort="high", observed_model="gemini-4-carbon", observed_effort="high", custom_agent=False,
        source="native_metadata", metadata={"type": "default"})
    value = {"source": "native_metadata", "conversation_id": registration.conversation_id,
             "workspace": "G:/system-a", "workflow_sha256": "0" * 64,
             "checks": {key: True for key in native.READINESS_CHECKS}, "metadata": {"verified": True}}

    def forbidden(*args, **kwargs):
        raise AssertionError("Forbidden receipt/configuration path reached a filesystem operation")

    monkeypatch.setattr(Path, "lstat", forbidden)
    with pytest.raises(ValueError, match="G:"):
        native.validate_readiness(root, "analysis-carbon", value, registration)
    with pytest.raises(ValueError, match="G:"):
        native.doctor(root, config_home=Path("G:/app-config"))
    with pytest.raises(ValueError, match="G:"):
        native.install_sidecar(root, config_home=Path("G:/app-config"))


def test_source_tree_rejects_link_before_descending_into_forbidden_target(bootstrap_root, monkeypatch):
    root = bootstrap_root["root"]
    link = bootstrap_root["source_data"] / "parquet/external"
    link.symlink_to("G:/system-a-data", target_is_directory=True)
    original = Path.iterdir

    def guarded(path):
        if path == link or "g:" in str(path).casefold():
            raise AssertionError("Source traversal followed a forbidden link")
        return original(path)

    monkeypatch.setattr(Path, "iterdir", guarded)
    with pytest.raises(ValueError, match="symlinks|junctions|reparse"):
        native._plan_inputs(root, {"data": bootstrap_root["source_data"], "locked": bootstrap_root["source_locked"]},
                            {"data": bootstrap_root["data_dir"], "locked": bootstrap_root["locked_dir"]})
    assert not (root / "state/native_installation.json").exists()
