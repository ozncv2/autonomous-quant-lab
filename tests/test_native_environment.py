import json
import os
from pathlib import Path
import sys

import pytest

from lab.config import load_system_config
from lab.native_host import DATA_ENVIRONMENT_VARIABLES, MACHINE_ENVIRONMENT_KEY, USER_ENVIRONMENT_KEY, audit_data_environment, audit_launch_environment, native_process_environment, sanitize_native_path
from lab.paths import paths_for
from lab.store import atomic_write_json


class ReadOnlyRegistry:
    HKEY_CURRENT_USER = "HKCU"
    HKEY_LOCAL_MACHINE = "HKLM"
    KEY_READ = 0x20019
    REG_SZ = 1
    REG_EXPAND_SZ = 2

    def __init__(self, values=None, failures=None):
        self.values = values or {}
        self.failures = failures or {}
        self.calls = []

    def OpenKey(self, hive, key, reserved, access):
        assert reserved == 0 and access == self.KEY_READ
        assert (hive, key) in {(self.HKEY_CURRENT_USER, USER_ENVIRONMENT_KEY),
                               (self.HKEY_LOCAL_MACHINE, MACHINE_ENVIRONMENT_KEY)}
        self.calls.append(("open", hive, key, access))
        failure = self.failures.get((hive, "open"))
        if failure is not None:
            raise failure
        return hive

    def QueryValueEx(self, handle, name):
        assert name in DATA_ENVIRONMENT_VARIABLES
        self.calls.append(("query", handle, name))
        failure = self.failures.get((handle, name))
        if failure is not None:
            raise failure
        if (handle, name) not in self.values:
            raise FileNotFoundError(name)
        return self.values[(handle, name)]

    def CloseKey(self, handle):
        self.calls.append(("close", handle))


def test_environment_audit_inspects_process_user_and_machine_with_read_only_registry(monkeypatch):
    monkeypatch.setenv("LAB_DATA_DIR", "H:/process-data")
    monkeypatch.delenv("LAB_LOCKED_DIR", raising=False)
    monkeypatch.setenv("UNRELATED_SECRET", "must-not-be-output")
    registry = ReadOnlyRegistry({
        ("HKCU", "LAB_DATA_DIR"): ("H:/user-data", 1),
        ("HKLM", "LAB_LOCKED_DIR"): (r"%USERPROFILE%\locked", 2),
    })
    before = dict(os.environ)
    report = audit_data_environment(windows=True, registry=registry)
    assert dict(os.environ) == before
    assert report["complete"] is True
    assert report["persistent_environment_modified"] is False
    assert {(row["scope"], row["variable"]) for row in report["findings"]} == {
        ("process", "LAB_DATA_DIR"), ("user", "LAB_DATA_DIR"), ("machine", "LAB_LOCKED_DIR")}
    assert report["scopes"]["machine"]["values"]["LAB_LOCKED_DIR"]["value"] == r"%USERPROFILE%\locked"
    assert report["scopes"]["machine"]["values"]["LAB_LOCKED_DIR"]["value_type"] == "REG_EXPAND_SZ"
    assert report["scopes"]["user"]["values"]["LAB_LOCKED_DIR"]["status"] == "absent"
    assert "UNRELATED_SECRET" not in json.dumps(report)
    assert "must-not-be-output" not in json.dumps(report)
    assert [call[0] for call in registry.calls] == ["open", "query", "query", "close", "open", "query", "query", "close"]
    assert all(call[3] == registry.KEY_READ for call in registry.calls if call[0] == "open")


def test_missing_registry_key_is_known_absence_not_permission_failure():
    registry = ReadOnlyRegistry(failures={("HKCU", "open"): FileNotFoundError("missing key")})
    report = audit_data_environment(environ={}, windows=True, registry=registry)
    assert report["complete"] is True
    assert report["scopes"]["user"]["key_status"] == "absent"
    assert all(value["status"] == "absent" for value in report["scopes"]["user"]["values"].values())
    assert report["findings"] == []
    assert report["errors"] == []


@pytest.mark.parametrize("scope,hive", [("user", "HKCU"), ("machine", "HKLM")])
def test_registry_permission_failure_stays_unknown(scope, hive):
    registry = ReadOnlyRegistry(failures={(hive, "open"): PermissionError("private unrelated diagnostic")})
    report = audit_data_environment(environ={}, windows=True, registry=registry)
    assert report["complete"] is False
    assert report["scopes"][scope]["status"] == "error"
    assert all(value["status"] == "unknown" for value in report["scopes"][scope]["values"].values())
    assert report["errors"][0]["code"] == "permission_denied"
    assert report["errors"][0]["scope"] == scope
    assert "private unrelated diagnostic" not in json.dumps(report)


def test_partial_registry_value_failure_preserves_other_observed_findings():
    registry = ReadOnlyRegistry({("HKCU", "LAB_DATA_DIR"): ("H:/existing", 1)},
                                {("HKCU", "LAB_LOCKED_DIR"): OSError("read failed")})
    report = audit_data_environment(environ={}, windows=True, registry=registry)
    assert report["complete"] is False
    assert report["scopes"]["user"]["status"] == "partial"
    assert report["scopes"]["user"]["values"]["LAB_LOCKED_DIR"]["status"] == "unknown"
    assert report["findings"][0]["value"] == "H:/existing"
    assert report["errors"][0]["variable"] == "LAB_LOCKED_DIR"


def test_unsupported_registry_value_is_unknown_without_dumping_binary_data():
    registry = ReadOnlyRegistry({("HKLM", "LAB_DATA_DIR"): (b"private-binary-value", 3)})
    report = audit_data_environment(environ={}, windows=True, registry=registry)
    assert report["complete"] is False
    assert report["scopes"]["machine"]["values"]["LAB_DATA_DIR"]["status"] == "unknown"
    assert report["errors"][0]["code"] == "unsupported_value_type"
    assert "private-binary-value" not in json.dumps(report)


def test_unavailable_windows_registry_is_not_reported_as_absent(monkeypatch):
    monkeypatch.setitem(sys.modules, "winreg", None)
    report = audit_data_environment(environ={}, windows=True)
    assert report["complete"] is False
    assert all(report["scopes"][scope]["status"] == "error" for scope in ("user", "machine"))
    assert {error["operation"] for error in report["errors"]} == {"load_registry"}


def test_non_windows_host_does_not_access_registry_and_filters_environment():
    report = audit_data_environment(environ={"LAB_DATA_DIR": "", "SECRET": "hidden"}, windows=False,
                                    registry=object())
    assert report["complete"] is True
    assert report["scopes"]["user"]["status"] == "not_applicable"
    assert report["scopes"]["machine"]["status"] == "not_applicable"
    assert report["scopes"]["process"]["values"]["LAB_DATA_DIR"] == {"status": "present", "value": ""}
    assert "hidden" not in json.dumps(report)


def _native_configuration(root: Path, data: Path, locked: Path, *, enabled=True):
    (root / "config/native.toml").write_text(
        "[runtime]\nenabled = " + str(enabled).lower() + "\n[paths]\ndata_dir = " + json.dumps(str(data))
        + "\nlocked_dir = " + json.dumps(str(locked)) + "\n", encoding="utf-8")


def test_native_first_bootstrap_uses_config_and_ignores_inherited_environment(tmp_root, monkeypatch):
    native_data, native_locked = tmp_root / "b-data", tmp_root / "b-locked"
    _native_configuration(tmp_root, native_data, native_locked)
    monkeypatch.setenv("LAB_DATA_DIR", str(tmp_root / "a-data"))
    monkeypatch.setenv("LAB_LOCKED_DIR", str(tmp_root / "a-locked"))
    before = dict(os.environ)
    paths = paths_for(tmp_root)
    assert paths.data_dir == native_data
    assert paths.locked_dir == native_locked
    assert not (tmp_root / "state/native_installation.json").exists()
    assert dict(os.environ) == before


def test_native_receipt_paths_override_config_without_environment_mutation(tmp_root, monkeypatch):
    _native_configuration(tmp_root, tmp_root / "config-data", tmp_root / "config-locked")
    data, locked = tmp_root / "installed-data", tmp_root / "installed-locked"
    atomic_write_json(tmp_root / "state/native_installation.json", {
        "root": str(tmp_root), "data_dir": str(data), "locked_dir": str(locked)})
    monkeypatch.setenv("LAB_DATA_DIR", str(tmp_root / "a-data"))
    monkeypatch.setenv("LAB_LOCKED_DIR", str(tmp_root / "a-locked"))
    before = dict(os.environ)
    paths = paths_for(tmp_root)
    assert paths.data_dir == data
    assert paths.locked_dir == locked
    assert dict(os.environ) == before


@pytest.mark.parametrize("content", ["", '[runtime]\nenabled = true\n'])
def test_enabled_native_without_explicit_paths_falls_back_to_legacy_config_not_environment(tmp_root, monkeypatch, content):
    (tmp_root / "config/native.toml").write_text(content)
    monkeypatch.setenv("LAB_DATA_DIR", "unrelated-inherited-data")
    monkeypatch.setenv("LAB_LOCKED_DIR", "unrelated-inherited-locked")
    defaults = load_system_config(tmp_root).paths
    paths = paths_for(tmp_root)
    assert paths.config.data_dir == defaults.data_dir
    assert paths.config.locked_dir == defaults.locked_dir


@pytest.mark.parametrize("native_present", [False, True])
def test_legacy_or_disabled_native_preserves_environment_precedence(tmp_root, monkeypatch, native_present):
    if native_present:
        _native_configuration(tmp_root, tmp_root / "b-data", tmp_root / "b-locked", enabled=False)
    atomic_write_json(tmp_root / "state/native_installation.json", {
        "root": str(tmp_root), "data_dir": str(tmp_root / "old-native-data"), "locked_dir": str(tmp_root / "old-native-locked")})
    data, locked = tmp_root / "legacy-data", tmp_root / "legacy-locked"
    monkeypatch.setenv("LAB_DATA_DIR", str(data))
    monkeypatch.setenv("LAB_LOCKED_DIR", str(locked))
    paths = paths_for(tmp_root)
    assert paths.data_dir == data
    assert paths.locked_dir == locked


def test_invalid_native_receipt_does_not_fall_back_to_inherited_environment(tmp_root, monkeypatch):
    _native_configuration(tmp_root, tmp_root / "b-data", tmp_root / "b-locked")
    atomic_write_json(tmp_root / "state/native_installation.json", {
        "root": str(tmp_root.parent / "other-clone"), "data_dir": str(tmp_root / "other-data")})
    monkeypatch.setenv("LAB_DATA_DIR", "would-hide-receipt-error")
    with pytest.raises(ValueError, match="another checkout"):
        paths_for(tmp_root)


def test_launch_policy_warns_for_ignored_process_lab_without_blocking():
    values = {"LAB_DATA_DIR": "G:/inherited-but-unused", "LAB_LOCKED_DIR": "H:/inherited-locked", "PATH": "C:/Python;H:/tools"}
    report = audit_launch_environment(environ=values, windows=True, registry=ReadOnlyRegistry())
    assert report["ready"] is True
    assert report["complete"] is True
    assert len(report["warnings"]) == 2
    assert all(item["code"] == "inherited_lab_override_ignored" for item in report["warnings"])
    assert report["blocking_reasons"] == []


@pytest.mark.parametrize("scope,hive", [("user", "HKCU"), ("machine", "HKLM")])
def test_launch_policy_blocks_persistent_lab_values_even_on_allowed_drive(scope, hive):
    registry = ReadOnlyRegistry({(hive, "LAB_DATA_DIR"): ("H:/old-system-data", 1)})
    report = audit_launch_environment(environ={}, windows=True, registry=registry)
    assert report["ready"] is False
    assert report["complete"] is True
    assert report["blocking_reasons"][0]["code"] == "persistent_lab_override"
    assert report["blocking_reasons"][0]["scope"] == scope


def test_launch_policy_blocks_unknown_registry_without_treating_it_as_an_empty_scope():
    registry = ReadOnlyRegistry(failures={("HKLM", "open"): PermissionError("denied")})
    report = audit_launch_environment(environ={}, windows=True, registry=registry)
    assert report["ready"] is False
    assert report["complete"] is False
    assert report["blocking_reasons"][0]["code"] == "persistent_environment_unreadable"


@pytest.mark.parametrize("variable,value", [
    ("TEMP", r"G:\temporary"),
    ("PIP_CACHE_DIR", "G:/pip-cache"),
    ("PIP_CONFIG_FILE", "G:/pip.ini"),
    ("PYTHONPYCACHEPREFIX", "G:/python-cache"),
    ("PYTHONUSERBASE", "G:/python-user"),
    ("HOME", "G:/home"),
    ("USERPROFILE", "G:/user"),
    ("LOCALAPPDATA", "G:/local"),
    ("APPDATA", "G:/app-data"),
])
def test_launch_policy_detects_forbidden_environment_paths_without_filesystem_access(monkeypatch, variable, value):
    def forbidden(*args, **kwargs):
        raise AssertionError("The environment audit must not touch the filesystem")

    monkeypatch.setattr(Path, "lstat", forbidden)
    monkeypatch.setattr(Path, "stat", forbidden)
    values = {variable: value, "UNRELATED_SECRET": "invisible"}
    report = audit_launch_environment(environ=values, windows=False)
    assert report["ready"] is False
    assert report["path_environment"]["findings"][0]["variable"] == variable
    assert "invisible" not in json.dumps(report)


def test_reported_windows_path_entries_are_excluded_locally_without_global_changes(monkeypatch):
    forbidden = [r"G:\OneDrive - Istanbul Universitesi\Belgeler\IDM Computer Solutions\UltraEdit",
                 r"G:\Masaüstü\Software\Koplayama dosyalra"]
    allowed = [r"C:\Users\Oznc\AppData\Local\Antigravity\agentapi", r"C:\Windows\System32",
               r"C:\Users\Oznc\AppData\Local\Programs\Python\Python313", r"H:\tools"]
    values = {"PATH": ";".join([allowed[0], forbidden[0], *allowed[1:3], forbidden[1], allowed[3]]),
              "LAB_DATA_DIR": "G:/inherited-unused", "LAB_LOCKED_DIR": "H:/inherited-unused",
              "ANTIGRAVITY_LS_ADDRESS": "localhost:1234", "ANTIGRAVITY_CSRF_TOKEN": "private-csrf-token",
              "ANTIGRAVITY_PROJECT_ID": "private-project-id"}
    original = dict(values)

    def no_filesystem(*args, **kwargs):
        raise AssertionError("PATH filtering must not probe any filesystem path")

    monkeypatch.setattr(Path, "lstat", no_filesystem)
    monkeypatch.setattr(Path, "stat", no_filesystem)
    monkeypatch.setattr(Path, "resolve", no_filesystem)
    effective = native_process_environment(environ=values, windows=True)
    report = audit_launch_environment(environ=values, windows=True, registry=ReadOnlyRegistry())
    assert values == original
    assert effective["PATH"] == ";".join(allowed)
    assert all(name not in effective for name in DATA_ENVIRONMENT_VARIABLES)
    assert all(effective[name] == values[name] for name in values if name.startswith("ANTIGRAVITY_"))
    assert report["ready"] is True and report["blocking_reasons"] == []
    excluded = report["path_environment"]["path_sanitization"]
    assert excluded["changed"] is True and excluded["kept_entries"] == 4
    assert excluded["parent_environment_modified"] is False
    assert [item["value"] for item in excluded["excluded_entries"]] == forbidden
    assert all(item in report["warnings"] for item in excluded["excluded_entries"])
    assert "private-csrf-token" not in json.dumps(report)
    assert "private-project-id" not in json.dumps(report)
    assert all(path not in json.dumps(report) for path in allowed)


@pytest.mark.parametrize("entry", [
    "G:/tools", "g:relative-tools", r"\\?\G:\tools", r"\\.\G:\tools", "file:///G:/tools",
    "file:///G%3A/tools", r"\\localhost\G$\tools", "", ".", "tools", "H:relative-tools", "H:/tools/../other",
])
def test_native_path_excludes_unsafe_entries_lexically_and_preserves_safe_order(monkeypatch, entry):
    def no_filesystem(*args, **kwargs):
        raise AssertionError("An excluded inherited PATH entry must never be probed")

    monkeypatch.setattr(Path, "lstat", no_filesystem)
    monkeypatch.setattr(Path, "stat", no_filesystem)
    monkeypatch.setattr(Path, "resolve", no_filesystem)
    effective, findings = sanitize_native_path("C:/App/agentapi;" + entry + ";H:/tools", windows=True)
    assert effective == "C:/App/agentapi;H:/tools"
    assert len(findings) == 1 and findings[0]["value"] == entry
    assert findings[0]["code"] == "inherited_path_entry_excluded"


def test_posix_native_environment_filters_drive_entries_and_empty_lookup_paths():
    original = {"PATH": "/app/agentapi:G:/old-tools:/usr/bin::.:relative:/opt/tools",
                "ANTIGRAVITY_CSRF_TOKEN": "secret", "LAB_CUSTOM": "legacy-value"}
    effective = native_process_environment(environ=original, windows=False)
    assert effective == {"PATH": "/app/agentapi:/usr/bin:/opt/tools", "ANTIGRAVITY_CSRF_TOKEN": "secret"}
    assert original["PATH"] == "/app/agentapi:G:/old-tools:/usr/bin::.:relative:/opt/tools"


def test_windows_native_environment_accepts_case_insensitive_path_name_without_copying_duplicates():
    original = {"Path": '"C:\\Program Files\\Antigravity\\bin";G:\\old-tools;H:\\tools',
                "lab_data_dir": "G:/unused", "ANTIGRAVITY_PROJECT_ID": "project"}
    effective = native_process_environment(environ=original, windows=True)
    assert effective == {"PATH": r"C:\Program Files\Antigravity\bin;H:\tools", "ANTIGRAVITY_PROJECT_ID": "project"}
    assert "Path" in original and "lab_data_dir" in original


@pytest.mark.parametrize("name", ["GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"])
def test_launch_policy_blocks_git_repository_overrides_without_exposing_values(name):
    report = audit_launch_environment(environ={name: "H:/unrelated-private-repository"}, windows=False)
    assert report["ready"] is False
    assert report["git_environment"]["overrides"] == [{"code": "git_context_override", "variable": name, "source": "os.environ"}]
    assert "unrelated-private-repository" not in json.dumps(report)


def test_forbidden_repository_root_is_rejected_before_configuration_or_filesystem_reads(monkeypatch):
    import lab.paths as module

    def forbidden(*args, **kwargs):
        raise AssertionError("Forbidden root must be rejected before any read")

    monkeypatch.setattr(module, "load_system_config", forbidden)
    monkeypatch.setattr(Path, "lstat", forbidden)
    with pytest.raises(ValueError, match="G: drive"):
        paths_for(Path("G:/old-clone"))


def test_native_configured_data_path_cannot_reach_forbidden_drive(tmp_root):
    _native_configuration(tmp_root, Path("G:/old-data"), tmp_root / "b-locked")
    paths = paths_for(tmp_root)
    assert paths.native is True
    with pytest.raises(ValueError, match="G: drive"):
        paths.data_dir


def test_symlinked_configuration_is_rejected_before_following_it(tmp_root):
    system = tmp_root / "config/system.toml"
    system.unlink()
    system.symlink_to("G:/external-system.toml")
    with pytest.raises(ValueError, match="symlinks|reparse"):
        paths_for(tmp_root)
