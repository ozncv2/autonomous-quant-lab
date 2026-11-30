import os
from pathlib import Path, PureWindowsPath
import re
import stat
from typing import Iterator, Mapping
from urllib.parse import unquote, urlsplit


_PATH_VARIABLES = {
    "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
    "SYSTEMROOT", "WINDIR", "PYTHONPYCACHEPREFIX", "PYTHONUSERBASE", "PYTHONHOME",
    "PIP_CACHE_DIR", "PIP_CONFIG_FILE", "XDG_CACHE_HOME", "XDG_CONFIG_HOME",
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
    "GIT_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM",
}
_SEARCH_VARIABLES = {"PATH", "PYTHONPATH", "GIT_ALTERNATE_OBJECT_DIRECTORIES"}


def _text(value: str | os.PathLike[str]) -> str:
    raw = os.fspath(value)
    if not isinstance(raw, str) or not raw or "\x00" in raw:
        raise ValueError("Native paths must be nonempty text without NUL bytes")
    return raw


def _decoded(raw: str) -> str:
    current = raw
    for _ in range(8):
        changed = unquote(current)
        if changed == current:
            return current
        current = changed
    if unquote(current) != current:
        raise ValueError("Native paths cannot contain recursively encoded aliases")
    return current


def assert_allowed_path(value: str | os.PathLike[str], label: str = "native path") -> str:
    raw = _text(value)
    for candidate in (raw, _decoded(raw)):
        normalized = candidate.strip().strip("\"'").replace("\\", "/")
        if normalized.casefold().startswith("file:"):
            normalized = normalized[5:]
        if re.search(r"(?:^|/)g[:|]", normalized, re.IGNORECASE):
            raise ValueError(f"{label}: G: drive access is forbidden; no filesystem access was attempted")
        if normalized.startswith("//") and any(part.casefold() == "g$" for part in normalized.split("/")):
            raise ValueError(f"{label}: G: administrative-share access is forbidden; no filesystem access was attempted")
        if normalized.startswith(("//?/", "//./", "/??/")):
            prefix = normalized[4:]
            if not re.match(r"^[a-zA-Z]:/", prefix) and not prefix.casefold().startswith("unc/"):
                raise ValueError(f"{label}: device aliases without a verifiable drive are not supported")
    return raw


def _local_text(raw: str, label: str) -> str:
    value = raw
    if raw.casefold().startswith("file:"):
        parsed = urlsplit(_decoded(raw))
        if parsed.query or parsed.fragment:
            raise ValueError(f"{label}: file paths cannot contain URI queries or fragments")
        if parsed.netloc and parsed.netloc.casefold() != "localhost":
            value = "//" + parsed.netloc + parsed.path
        else:
            value = parsed.path
            if re.match(r"^/[a-zA-Z][:|]", value):
                value = value[1:]
        if re.match(r"^[a-zA-Z]\|", value):
            value = value[0] + ":" + value[2:]
    if value.startswith(("\\\\?\\", "\\\\.\\")):
        value = value[4:]
        if value.casefold().startswith("unc\\"):
            value = "\\\\" + value[4:]
    assert_allowed_path(value, label)
    if os.name != "nt" and (PureWindowsPath(value).drive or value.startswith("\\\\")):
        raise ValueError(f"{label}: Windows drive or UNC paths require a Windows host")
    if os.name == "nt" and PureWindowsPath(value).drive and not PureWindowsPath(value).root:
        raise ValueError(f"{label}: drive-relative paths are not supported")
    return value


def _expand_current_home(raw: str, label: str) -> str:
    if not raw.startswith("~"):
        return raw
    if raw != "~" and not raw.startswith(("~/", "~\\")):
        raise ValueError(f"{label}: named-user home aliases are not supported")
    variable = "USERPROFILE" if os.name == "nt" else "HOME"
    home = os.environ.get(variable)
    if not home:
        raise ValueError(f"{label}: {variable} must be explicit before expanding a home path")
    assert_allowed_path(home, label + " home")
    return home + raw[1:]


def _check_components(path: Path, label: str, strict: bool) -> None:
    for component in reversed((path, *path.parents)):
        assert_allowed_path(component, label)
        try:
            observed = component.lstat()
        except FileNotFoundError:
            if strict:
                raise
            return
        if stat.S_ISLNK(observed.st_mode) or getattr(observed, "st_file_attributes", 0) & 0x400:
            raise ValueError(f"{label}: symlinks or junctions (including reparse points) are forbidden")
        if component != path and not stat.S_ISDIR(observed.st_mode):
            raise NotADirectoryError(f"{label}: path component is not a directory: {component}")


def resolve_allowed_path(value: str | os.PathLike[str], base: str | os.PathLike[str] | None = None,
                         label: str = "native path", strict: bool = False) -> Path:
    raw = assert_allowed_path(value, label)
    raw_base = assert_allowed_path(base, label + " base") if base is not None else None
    local = _local_text(_expand_current_home(raw, label), label)
    path = Path(local)
    if ".." in path.parts or ".." in PureWindowsPath(local).parts:
        raise ValueError(f"{label}: parent traversal is forbidden")
    if not path.is_absolute():
        origin = raw_base if raw_base is not None else assert_allowed_path(os.getcwd(), label + " cwd")
        parent = resolve_allowed_path(origin, label=label + " base", strict=strict)
        path = parent / path
    assert_allowed_path(path, label)
    _check_components(path, label, strict)
    return path


def walk_allowed_files(base: str | os.PathLike[str], label: str = "native files") -> Iterator[Path]:
    directory = resolve_allowed_path(base, label=label, strict=True)
    pending = [directory]
    while pending:
        path = resolve_allowed_path(pending.pop(), label=label, strict=True)
        observed = path.lstat()
        if stat.S_ISDIR(observed.st_mode):
            entries = sorted(path.iterdir(), key=lambda item: item.name, reverse=True)
            for entry in entries:
                resolve_allowed_path(entry, label=label, strict=True)
            pending.extend(entries)
        elif stat.S_ISREG(observed.st_mode):
            yield path
        else:
            raise ValueError(f"{label}: only physical directories and regular files are supported")


def resolve_allowed_executable(value: str | os.PathLike[str], base: str | os.PathLike[str] | None = None,
                               label: str = "native executable") -> Path:
    raw = assert_allowed_path(value, label)
    raw_base = assert_allowed_path(base, label + " base") if base is not None else None
    candidate = Path(_local_text(_expand_current_home(raw, label), label))
    if ".." in candidate.parts:
        raise ValueError(f"{label}: parent traversal is forbidden")
    if not candidate.is_absolute():
        origin = raw_base if raw_base is not None else assert_allowed_path(os.getcwd(), label + " cwd")
        candidate = resolve_allowed_path(origin, label=label + " base", strict=True) / candidate
    seen = set()
    for _ in range(16):
        assert_allowed_path(candidate, label)
        parent = resolve_allowed_path(candidate.parent, label=label + " parent", strict=True)
        candidate = parent / candidate.name
        if candidate in seen:
            raise ValueError(f"{label}: executable symlink cycle is forbidden")
        seen.add(candidate)
        observed = candidate.lstat()
        if stat.S_ISLNK(observed.st_mode):
            target = assert_allowed_path(os.readlink(candidate), label + " symlink target")
            local = _local_text(target, label + " symlink target")
            next_path = Path(local)
            if not next_path.is_absolute():
                next_path = parent / next_path
            candidate = Path(os.path.normpath(str(next_path)))
            continue
        if getattr(observed, "st_file_attributes", 0) & 0x400 or not stat.S_ISREG(observed.st_mode):
            raise ValueError(f"{label}: a physical executable file is required")
        return candidate
    raise ValueError(f"{label}: executable symlink chain is too long")


def path_entries(value: str) -> list[str]:
    if ";" in value or os.pathsep == ";":
        return value.split(";")
    parts = value.split(":")
    entries = []
    index = 0
    while index < len(parts):
        item = parts[index]
        if index + 1 < len(parts) and re.search(r"(?:^|[/\\])[a-zA-Z]$", item):
            item += ":" + parts[index + 1]
            index += 1
        entries.append(item)
        index += 1
    return entries


def assert_allowed_environment(environ: Mapping[str, str], label: str = "native environment") -> None:
    for key, value in environ.items():
        upper = key.upper()
        if not value:
            continue
        if upper in _PATH_VARIABLES:
            assert_allowed_path(value, label + " " + key)
        elif upper in _SEARCH_VARIABLES:
            for entry in path_entries(value):
                if entry:
                    assert_allowed_path(entry, label + " " + key)
