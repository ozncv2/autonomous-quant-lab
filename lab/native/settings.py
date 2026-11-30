import hashlib
import json
import os
from pathlib import Path
import subprocess
import tomllib

from lab.native.contracts import LANES


def native_enabled(root: Path) -> bool:
    path = root / "config" / "native.toml"
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        data = tomllib.load(handle)
    return data.get("runtime", {}).get("enabled", True) is True


def settings(root: Path) -> dict:
    with (root / "config" / "native.toml").open("rb") as handle:
        return tomllib.load(handle)


def runtime_dir(root: Path) -> Path:
    value = settings(root).get("runtime", {}).get("directory", ".native-runtime")
    result = (root / value).resolve()
    if not result.is_relative_to(root.resolve()) or result == root.resolve():
        raise ValueError("Native runtime must be a dedicated directory inside the B checkout")
    return result


def _physical_directory(path: Path) -> None:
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
    source = Path(root).expanduser()
    if ".." in source.parts:
        raise ValueError("Native lane source paths cannot contain parent traversal")
    source = source.absolute()
    _physical_directory(source)
    canonical = source.resolve()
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
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def source_identity(root: Path) -> dict[str, str]:
    paths = sorted({*root.glob("lab/**/*.py"), *root.glob("config/*.toml"),
                    *root.glob(".agents/skills/**/SKILL.md"), *root.glob("workflows/*.py"),
                    *(p for p in (root / "AGENTS.md", root / "pyproject.toml") if p.is_file())})
    checksum = digest({p.relative_to(root).as_posix(): file_hash(p) for p in paths})
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return {"source_commit": result.stdout.strip() if result.returncode == 0 else "uncommitted",
            "source_hash": checksum}


def expected_lane(root: Path, lane: str) -> tuple[str, str]:
    if lane not in LANES:
        raise ValueError("Unknown native lane")
    target = settings(root).get("lanes", {}).get(lane, {})
    return target.get("model", "gemini-4-carbon" if "carbon" in lane else "gemini-4-neon"), target.get(
        "effort", "high" if "carbon" in lane else "xhigh")


def assert_branch(root: Path) -> str:
    result = subprocess.run(["git", "branch", "--show-current"], cwd=root, capture_output=True, text=True)
    expected = settings(root).get("runtime", {}).get("branch", "antigravity-native")
    if result.returncode or result.stdout.strip() != expected:
        raise ValueError(f"Native work requires branch {expected}; no writes were authorized")
    return expected


def refuse_external_provider(root: Path) -> None:
    if native_enabled(root):
        raise PermissionError("FORBIDDEN_PROVIDER: this branch uses Antigravity native workflows; run lab native")


def child_environment(root: Path) -> dict[str, str]:
    from lab.paths import paths_for

    paths = paths_for(root)
    allowed = {"PATH", "PATHEXT", "SystemRoot", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR",
               "LANG", "LC_ALL", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA",
               "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"}
    env = {key: value for key, value in os.environ.items() if key in allowed}
    env.update(LAB_DATA_DIR=str(paths.data_dir), LAB_LOCKED_DIR=str(paths.locked_dir),
               PYTHONDONTWRITEBYTECODE="1", PYTHONUNBUFFERED="1")
    env.pop("PYTHONPATH", None)
    return env
