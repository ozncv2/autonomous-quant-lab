import hashlib
import json
import os
from pathlib import Path
import re
import tomllib

from lab.native.contracts import LANES
from lab.native_disk import assert_allowed_environment, assert_allowed_path, path_entries, resolve_allowed_path, walk_allowed_files
from lab.native_host import native_process_environment


def native_enabled(root: Path) -> bool:
    root = resolve_allowed_path(root, label="native checkout")
    path = resolve_allowed_path(root / "config" / "native.toml", label="native configuration")
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    return data.get("runtime", {}).get("enabled", True) is True


def settings(root: Path) -> dict:
    root = resolve_allowed_path(root, label="native checkout")
    with resolve_allowed_path(root / "config" / "native.toml", label="native configuration").open("rb") as handle:
        return tomllib.load(handle)


def controller_enabled(root: Path) -> bool:
    mode = settings(root).get("runtime", {}).get("execution_mode", "lanes")
    if mode not in {"lanes", "controller"}:
        raise ValueError("Unknown native execution mode")
    return mode == "controller"


def llm_parallelism(root: Path) -> int:
    value = settings(root).get("runtime", {}).get("llm_parallelism", 1)
    if type(value) is not int or value < 1 or value > 2:
        raise ValueError("runtime.llm_parallelism must be an integer between 1 and 2")
    return value


def developer_static_retry_enabled(root: Path) -> bool:
    value = settings(root).get("runtime", {}).get("developer_static_retry", False)
    if type(value) is not bool:
        raise ValueError("runtime.developer_static_retry must be a boolean")
    return value


def verify_backtest_enabled(root: Path) -> bool:
    value = settings(root).get("runtime", {}).get("verify_backtest_enabled", False)
    if type(value) is not bool:
        raise ValueError("runtime.verify_backtest_enabled must be a boolean")
    return value


def agy_cli_settings(root: Path) -> dict:
    raw = settings(root).get("agy_cli", {})
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise ValueError("agy_cli configuration must be a table")
    defaults = {
        "developer_enabled": False,
        "audit_enabled": False,
        "model": "claude-opus-5-5-high",
        "developer_profile": "hyblock-developer-cli",
        "audit_profile": "hyblock-auditor-cli",
        "fallback_to_controller": True,
        "audit_fallback_to_controller": True,
        "proactive_quota_check": True,
        "min_remaining_fraction": 0.02,
        "usage_cache_seconds": 60,
        "usage_timeout_seconds": 10,
        "quota_backoff_seconds": 1800,
        "timeout_seconds": 1800,
        "memory_max_gb": 4,
        "memory_swap_max_gb": 0,
        "min_available_memory_gb": 2,
    }
    merged = {**defaults, **raw}
    for key in (
        "developer_enabled",
        "audit_enabled",
        "fallback_to_controller",
        "audit_fallback_to_controller",
        "proactive_quota_check",
    ):
        if type(merged[key]) is not bool:
            raise ValueError(f"agy_cli.{key} must be a boolean")
    for key in ("model", "developer_profile", "audit_profile"):
        value = merged[key]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"agy_cli.{key} must be a non-empty string")
    if merged["developer_profile"] != "hyblock-developer-cli":
        raise ValueError("agy_cli.developer_profile must be hyblock-developer-cli")
    if merged["audit_profile"] != "hyblock-auditor-cli":
        raise ValueError("agy_cli.audit_profile must be hyblock-auditor-cli")
    fraction = merged["min_remaining_fraction"]
    if isinstance(fraction, bool) or not isinstance(fraction, (int, float)) or not (0.0 <= float(fraction) < 1.0):
        raise ValueError("agy_cli.min_remaining_fraction must be between 0.0 and 1.0")
    merged["min_remaining_fraction"] = float(fraction)
    for key in ("usage_cache_seconds", "usage_timeout_seconds", "quota_backoff_seconds", "timeout_seconds"):
        value = merged[key]
        if type(value) is not int or value < 1:
            raise ValueError(f"agy_cli.{key} must be a positive integer")
    for key in ("memory_max_gb", "memory_swap_max_gb", "min_available_memory_gb"):
        value = merged[key]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or float(value) < 0:
            raise ValueError(f"agy_cli.{key} must be a non-negative number")
        merged[key] = float(value)
    return merged


def agy_cli_role_config(root: Path, kind: str, lane: str) -> dict | None:
    cfg = agy_cli_settings(root)
    if kind == "developer" and lane == "developer-neon" and cfg["developer_enabled"]:
        return {
            **cfg,
            "kind": kind,
            "lane": lane,
            "profile": cfg["developer_profile"],
            "fallback": cfg["fallback_to_controller"],
        }
    if kind == "audit" and lane == "audit-neon" and cfg["audit_enabled"]:
        return {
            **cfg,
            "kind": kind,
            "lane": lane,
            "profile": cfg["audit_profile"],
            "fallback": cfg["audit_fallback_to_controller"],
        }
    return None


def runtime_dir(root: Path) -> Path:
    root = resolve_allowed_path(root, label="native checkout")
    value = settings(root).get("runtime", {}).get("directory", ".native-runtime")
    result = resolve_allowed_path(value, base=root, label="native runtime")
    if not result.is_relative_to(root) or result == root:
        raise ValueError("Native runtime must be a dedicated directory inside the B checkout")
    return result


def _physical_directory(path: Path) -> None:
    resolve_allowed_path(path, label="native lane")
    for component in (path, *path.parents):
        if component.is_symlink() or component.is_junction():
            raise ValueError("Native lane paths cannot traverse symlinks or junctions")
        if component.exists() and not component.is_dir():
            raise ValueError("Native lane paths must contain only directories")


def _outside_git(path: Path) -> None:
    _physical_directory(path)
    for component in (path, *path.parents):
        marker = component / ".git"
        if marker.exists() or marker.is_symlink() or marker.is_junction():
            raise ValueError("Native lane workspaces must be outside every Git repository to prevent inherited customizations")


def lane_root(root: Path) -> Path:
    canonical = resolve_allowed_path(root, label="native lane source")
    _physical_directory(canonical)
    if not canonical.name:
        raise ValueError("Native checkout requires a dedicated named directory")
    destination = canonical.with_name(canonical.name + "_lanes")
    _outside_git(destination)
    return destination


def lane_dir(root: Path, lane: str) -> Path:
    if lane not in LANES:
        raise ValueError("Unknown native lane")
    workspace = lane_root(root) / lane
    _outside_git(workspace)
    return workspace


def file_hash(path: Path) -> str:
    with resolve_allowed_path(path, label="native hash input", strict=True).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def _git_identity(root: Path) -> tuple[str, str]:
    storage = resolve_allowed_path(root / ".git", label="native Git storage")
    head = resolve_allowed_path(storage / "HEAD", label="native Git HEAD")
    if not head.is_file():
        return "", "uncommitted"
    value = head.read_text(encoding="utf-8").strip()
    if re.fullmatch(r"[a-fA-F0-9]{40}|[a-fA-F0-9]{64}", value):
        return "", value.lower()
    if not value.startswith("ref: refs/heads/"):
        raise ValueError("Native Git HEAD must name a local branch")
    reference = value[5:]
    if ("\\" in reference or any(part in {"", ".", ".."} for part in reference.split("/"))
            or not re.fullmatch(r"refs/heads/[A-Za-z0-9._/-]+", reference)):
        raise ValueError("Native Git HEAD contains an unsafe reference")
    branch = reference[len("refs/heads/"):]
    loose = resolve_allowed_path(storage / reference, label="native Git branch")
    commit = "uncommitted"
    if loose.is_file():
        commit = loose.read_text(encoding="utf-8").strip()
    else:
        packed = resolve_allowed_path(storage / "packed-refs", label="native Git packed refs")
        if packed.is_file():
            for line in packed.read_text(encoding="utf-8").splitlines():
                fields = line.split()
                if len(fields) == 2 and fields[1] == reference:
                    commit = fields[0]
                    break
    if commit != "uncommitted" and not re.fullmatch(r"[a-fA-F0-9]{40}|[a-fA-F0-9]{64}", commit):
        raise ValueError("Native Git branch has an invalid commit identity")
    return branch, commit.lower()


def source_identity(root: Path) -> dict[str, str]:
    root = resolve_allowed_path(root, label="native checkout")
    paths = set()
    for name in ("lab", "config", ".agents/skills", ".agents/agents", "workflows", "scripts"):
        directory = resolve_allowed_path(root / name, label="native source directory")
        if not directory.is_dir():
            continue
        for path in walk_allowed_files(directory, label="native source"):
            if ((name == "lab" and path.suffix == ".py")
                    or (name == "config" and path.parent == directory and path.suffix == ".toml")
                    or (name == ".agents/skills" and path.name == "SKILL.md")
                    or (name == ".agents/agents" and path.suffix == ".md")
                    or (name == "scripts" and path.name.startswith("native_") and path.suffix in {".py", ".ps1", ".sh"})
                    or (name == "workflows" and path.parent == directory and path.suffix == ".py")):
                paths.add(path)
    for name in ("AGENTS.md", "GEMINI.md", "pyproject.toml"):
        path = resolve_allowed_path(root / name, label="native source")
        if path.is_file():
            paths.add(path)
    paths = sorted(paths)
    checksum = digest({p.relative_to(root).as_posix(): file_hash(p) for p in paths})
    return {"source_commit": _git_identity(root)[1], "source_hash": checksum}


def expected_lane(root: Path, lane: str) -> tuple[str, str]:
    if lane not in LANES:
        raise ValueError("Unknown native lane")
    target = settings(root).get("lanes", {}).get(lane, {})
    return target.get("model", "gemini-4-carbon" if "carbon" in lane else "gemini-4-neon"), target.get(
        "effort", "high" if "carbon" in lane else "xhigh")


def assert_branch(root: Path) -> str:
    root = resolve_allowed_path(root, label="native checkout")
    branch, _ = _git_identity(root)
    expected = settings(root).get("runtime", {}).get("branch", "antigravity-native")
    if branch != expected:
        raise ValueError(f"Native work requires branch {expected}; no writes were authorized")
    return expected


def refuse_external_provider(root: Path) -> None:
    if native_enabled(root):
        raise PermissionError("FORBIDDEN_PROVIDER: this branch uses Antigravity native workflows; run lab native")


def child_environment(root: Path) -> dict[str, str]:
    root = resolve_allowed_path(root, label="native checkout")
    directory = runtime_dir(root)
    allowed = {"PATHEXT", "SystemRoot", "SYSTEMROOT", "WINDIR",
               "LANG", "LC_ALL", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA",
               "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"}
    effective = native_process_environment()
    env = {key: value for key, value in effective.items() if key in allowed}
    safe_path = []
    for entry in path_entries(effective["PATH"]):
        if not entry:
            continue
        try:
            safe_path.append(str(resolve_allowed_path(entry.strip('"'), base=root, label="native child PATH")))
        except (OSError, ValueError):
            continue
    env["PATH"] = os.pathsep.join(safe_path)
    for key in ("HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA"):
        if key in env:
            try:
                resolve_allowed_path(env[key], label="native child " + key)
            except (OSError, ValueError):
                env[key] = str(directory / "home" / key.lower())
    temp = str(directory / "tmp")
    cache = directory / "cache"
    env.update(TEMP=temp, TMP=temp, TMPDIR=temp, PYTHONPYCACHEPREFIX=str(cache / "python"),
               PIP_CACHE_DIR=str(cache / "pip"), PYTHONUSERBASE=str(cache / "userbase"),
               XDG_CACHE_HOME=str(cache), PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1", PYTHONNOUSERSITE="1")
    assert_allowed_environment(env)
    return env
