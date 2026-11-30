import os
from pathlib import Path
import stat
import subprocess
from types import SimpleNamespace

import pytest

from lab.native_disk import assert_allowed_environment, assert_allowed_path, resolve_allowed_executable, resolve_allowed_path, walk_allowed_files
from lab.native.settings import assert_branch, child_environment, file_hash, lane_root, native_enabled, runtime_dir, settings, source_identity


FORBIDDEN = [
    "G:/private", "g:\\private", "G:relative", "g:",
    "\\\\?\\G:\\private", "\\\\.\\g:\\private", "\\??\\G:\\private",
    "file:///G:/private", "FILE:///g%3a/private", "file:///G|/private",
    "file://localhost/G:/private", "file://G:/private", "file:g:relative",
    "file:///%2547%253A/private", "\\\\localhost\\G$\\private",
    "\\\\127.0.0.1\\g$\\private", "\\\\?\\UNC\\localhost\\G$\\private",
    "file://localhost/G$/private", "file://host/g$/private",
]


def _fail_io(*args, **kwargs):
    raise AssertionError("Forbidden disk validation attempted filesystem access")


@pytest.mark.parametrize("value", FORBIDDEN)
def test_forbidden_aliases_are_rejected_before_any_filesystem_access(value, monkeypatch):
    for name in ("exists", "stat", "lstat", "resolve", "open", "read_text", "iterdir"):
        monkeypatch.setattr(Path, name, _fail_io)
    for operation in (assert_allowed_path, resolve_allowed_path, resolve_allowed_executable,
                      lambda path: list(walk_allowed_files(path))):
        with pytest.raises(ValueError, match="G:"):
            operation(value)


@pytest.mark.parametrize("value", ["H:/native", "h:\\native", "file:///H:/native", "/tmp/native", "relative/native"])
def test_allowed_path_lexical_validation_never_probes_disks(value, monkeypatch):
    monkeypatch.setattr(Path, "lstat", _fail_io)
    monkeypatch.setattr(Path, "resolve", _fail_io)
    assert assert_allowed_path(value) == value


@pytest.mark.parametrize("operation", [native_enabled, settings, runtime_dir, lane_root, source_identity, assert_branch, child_environment, file_hash])
def test_native_entrypoints_reject_g_checkout_before_io(operation, monkeypatch):
    for name in ("exists", "stat", "lstat", "resolve", "open", "read_text", "glob"):
        monkeypatch.setattr(Path, name, _fail_io)
    monkeypatch.setattr(subprocess, "run", _fail_io)
    with pytest.raises(ValueError, match="G:"):
        operation(Path("G:/private"))


def test_forbidden_relative_base_is_rejected_before_io(monkeypatch):
    monkeypatch.setattr(Path, "lstat", _fail_io)
    with pytest.raises(ValueError, match="G:"):
        resolve_allowed_path("archive", base="G:/private")


def test_allowed_resolution_does_not_follow_directory_symlink(tmp_path, monkeypatch):
    link = tmp_path / "archive"
    link.symlink_to("G:/private", target_is_directory=True)
    monkeypatch.setattr(Path, "resolve", _fail_io)
    with pytest.raises(ValueError, match="symlinks or junctions"):
        resolve_allowed_path(link / "secret.parquet")


def test_file_walk_rejects_link_before_descending(tmp_path, monkeypatch):
    (tmp_path / "allowed.parquet").write_text("safe", encoding="utf-8")
    link = tmp_path / "external"
    link.symlink_to("G:/private", target_is_directory=True)
    original = Path.iterdir
    visited = []
    def observe(path):
        visited.append(path)
        assert path != link
        return original(path)
    monkeypatch.setattr(Path, "iterdir", observe)
    with pytest.raises(ValueError, match="symlinks or junctions"):
        list(walk_allowed_files(tmp_path))
    assert visited == [tmp_path]


def test_windows_reparse_directory_is_rejected_without_following(tmp_path, monkeypatch):
    link = tmp_path / "junction"
    link.mkdir()
    original = Path.lstat
    def observe(path):
        if path == link:
            return SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_file_attributes=0x400)
        assert not path.is_relative_to(link)
        return original(path)
    monkeypatch.setattr(Path, "lstat", observe)
    with pytest.raises(ValueError, match="reparse points"):
        resolve_allowed_path(link / "secret.parquet")


def test_executable_link_target_is_checked_before_target_stat(tmp_path, monkeypatch):
    executable = tmp_path / "python"
    executable.symlink_to("G:/python.exe")
    original = Path.lstat
    observed = []
    def record(path):
        assert_allowed_path(path)
        observed.append(path)
        return original(path)
    monkeypatch.setattr(Path, "lstat", record)
    with pytest.raises(ValueError, match="G:"):
        resolve_allowed_executable(executable)
    assert executable in observed
    assert not any(str(path).startswith("G:") for path in observed)


def test_safe_venv_executable_link_resolves_without_general_path_following(tmp_path, monkeypatch):
    target = tmp_path / "python-real"
    target.write_text("executable fixture", encoding="utf-8")
    directory = tmp_path / "venv/bin"
    directory.mkdir(parents=True)
    executable = directory / "python"
    executable.symlink_to("../../python-real")
    monkeypatch.setattr(Path, "resolve", _fail_io)
    assert resolve_allowed_executable(executable) == target


@pytest.mark.parametrize("variable", ["TEMP", "TMP", "TMPDIR", "PIP_CACHE_DIR", "PYTHONPYCACHEPREFIX", "PYTHONUSERBASE", "HOME", "GIT_DIR"])
def test_forbidden_environment_paths_are_checked_lexically(variable, monkeypatch):
    monkeypatch.setattr(Path, "lstat", _fail_io)
    with pytest.raises(ValueError, match="G:"):
        assert_allowed_environment({variable: "G:/private"})


@pytest.mark.parametrize("value", ["H:\\Python;G:\\Tools", "/usr/bin:G:/tools", "H:\\Python;\\\\?\\G:\\Tools"])
def test_forbidden_path_search_entries_are_checked_before_io(value, monkeypatch):
    monkeypatch.setattr(Path, "lstat", _fail_io)
    with pytest.raises(ValueError, match="G:"):
        assert_allowed_environment({"PATH": value})


def test_child_environment_uses_b_temp_and_ignores_legacy_data_paths(native_root, monkeypatch):
    for variable in ("TEMP", "TMP", "TMPDIR", "PYTHONPYCACHEPREFIX", "PIP_CACHE_DIR", "PYTHONUSERBASE",
                     "LAB_DATA_DIR", "LAB_LOCKED_DIR", "LAB_UNKNOWN"):
        monkeypatch.setenv(variable, "G:/legacy-private")
    monkeypatch.setenv("PATH", str(native_root) + os.pathsep + "G:/legacy-bin")
    original = dict(os.environ)
    child = child_environment(native_root)
    assert not any(key.startswith("LAB_") for key in child)
    assert child["PATH"] == str(native_root)
    directory = native_root / ".native-runtime"
    for key in ("TEMP", "TMP", "TMPDIR"):
        assert child[key] == str(directory / "tmp")
    assert child["PIP_CACHE_DIR"] == str(directory / "cache/pip")
    assert child["PYTHONPYCACHEPREFIX"] == str(directory / "cache/python")
    assert dict(os.environ) == original
    assert not directory.exists()


def test_git_identity_ignores_inherited_git_and_local_include_paths(native_root, monkeypatch):
    git = native_root / ".git"
    (git / "refs/heads").mkdir(parents=True)
    (git / "HEAD").write_text("ref: refs/heads/antigravity-native\n", encoding="utf-8")
    (git / "refs/heads/antigravity-native").write_text("a" * 40 + "\n", encoding="utf-8")
    (git / "config").write_text('[include]\npath = G:/private/gitconfig\n', encoding="utf-8")
    monkeypatch.setenv("GIT_DIR", "G:/private/git")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "G:/private/config")
    monkeypatch.setattr(subprocess, "run", _fail_io)
    assert assert_branch(native_root) == "antigravity-native"
    assert source_identity(native_root)["source_commit"] == "a" * 40


def test_source_identity_rejects_linked_source_before_directory_scan(native_root):
    (native_root / "lab").symlink_to("G:/private", target_is_directory=True)
    with pytest.raises(ValueError, match="symlinks or junctions"):
        source_identity(native_root)
