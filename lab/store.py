"""Atomic documents, append-only logs, and a simple exclusive file lock."""

from collections.abc import Iterable
from datetime import datetime
import json
import os
from pathlib import Path
import threading
import time
from typing import Any
import warnings

from pydantic import BaseModel

from lab.timeutil import as_utc, to_iso, utcnow


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    for attempt in range(11):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if attempt == 10:
                raise
            time.sleep(0.2)


def _record(record: BaseModel | dict[str, Any]) -> dict[str, Any]:
    return record.model_dump(mode="json") if isinstance(record, BaseModel) else record


def atomic_write_json(path: Path, model_or_dict: BaseModel | dict[str, Any]) -> None:
    text = json.dumps(_record(model_or_dict), ensure_ascii=False, indent=2) + "\n"
    atomic_write_text(path, text)


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected a JSON object")
    return value


def append_jsonl(path: Path, record: BaseModel | dict[str, Any]) -> None:
    append_jsonl_many(path, [record])


def append_jsonl_many(path: Path, records: Iterable[BaseModel | dict[str, Any]]) -> None:
    lines = "".join(json.dumps(_record(row), ensure_ascii=False, separators=(",", ":")) + "\n"
                    for row in records)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(lines)
        handle.flush()
        os.fsync(handle.fileno())


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    records = []
    for number, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            if not isinstance(record, dict):
                raise ValueError("expected a JSON object")
        except ValueError as error:
            message = f"{path}: invalid JSONL at line {number}: {error}"
            if number == len(lines):
                warnings.warn(message, UserWarning, stacklevel=2)
                continue
            raise ValueError(message) from error
        records.append(record)
    return records


def process_started(pid: int) -> int | None:
    """Start time of a running process (an opaque, comparable number), or None if it is not running.

    Process ids are reused, so a lock compares the start time it recorded with the start time of
    whatever process has that id now. On Windows os.kill(pid, 0) would terminate the process, so
    the Win32 API is queried instead.
    """
    if pid <= 0:
        return None
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            # Access denied means the process exists but belongs to someone else.
            return 0 if ctypes.get_last_error() == 5 else None
        try:
            code = wintypes.DWORD()
            if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:
                return None  # 259 = STILL_ACTIVE
            times = [wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(handle, *(ctypes.byref(t) for t in times)):
                return 0
            return (times[0].dwHighDateTime << 32) | times[0].dwLowDateTime
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None
    except PermissionError:
        return 0
    try:
        return int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19])
    except (OSError, IndexError, ValueError):
        return 0


class FileLock:
    def __init__(self, path: Path, stale_seconds: int, timeout: float = 10.0) -> None:
        self.path = path
        self.stale_seconds = stale_seconds
        self.timeout = timeout
        self._acquired = False
        self._guard = threading.Lock()

    @staticmethod
    def _record() -> dict[str, Any]:
        return {"pid": os.getpid(), "started": process_started(os.getpid()), "ts": to_iso(utcnow())}

    def holder_alive(self) -> bool | None:
        """Whether the process recorded in the lock still runs; None when the lock cannot tell."""
        try:
            record = read_json(self.path)
            pid = int(record["pid"])
        except (OSError, ValueError, KeyError, TypeError):
            return None
        started = process_started(pid)
        if started is None:
            return False
        recorded = record.get("started")
        if isinstance(recorded, int) and recorded and started and recorded != started:
            return False  # The id now belongs to a different process.
        return True

    def _is_stale(self) -> bool:
        # A lock whose holder has died is stale at once; a crash or a power loss must not block
        # the loop for hours. Otherwise the timestamp decides, as for a holder that hangs.
        if self.holder_alive() is False:
            return True
        try:
            record = read_json(self.path)
            timestamp = as_utc(datetime.fromisoformat(record["ts"]))
            return (utcnow() - timestamp).total_seconds() > self.stale_seconds
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def acquire(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + self.timeout
        removed_stale = False
        while True:
            try:
                descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if not removed_stale and self._is_stale():
                    try:
                        self.path.unlink()
                    except FileNotFoundError:
                        pass
                    removed_stale = True
                    continue
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"Timed out waiting for lock: {self.path}")
                time.sleep(min(0.1, remaining))
                continue
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
                    json.dump(self._record(), handle)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
            except BaseException:
                self.path.unlink(missing_ok=True)
                raise
            self._acquired = True
            return

    def refresh(self) -> None:
        """Renew the timestamp of a held lock, so a long-running holder is not taken for a dead one."""
        with self._guard:
            if self._acquired:
                self.path.write_text(json.dumps(self._record()) + "\n", encoding="utf-8", newline="\n")

    def release(self) -> None:
        with self._guard:
            if self._acquired:
                self.path.unlink(missing_ok=True)
                self._acquired = False

    def __enter__(self) -> "FileLock":
        self.acquire()
        return self

    def __exit__(self, *_: object) -> None:
        self.release()
