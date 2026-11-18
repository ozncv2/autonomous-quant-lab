"""Atomic documents, append-only logs, and a simple exclusive file lock."""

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
    line = json.dumps(_record(record), ensure_ascii=False, separators=(",", ":"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(line + "\n")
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


class FileLock:
    def __init__(self, path: Path, stale_seconds: int, timeout: float = 10.0) -> None:
        self.path = path
        self.stale_seconds = stale_seconds
        self.timeout = timeout
        self._acquired = False
        self._guard = threading.Lock()

    def _is_stale(self) -> bool:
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
                    json.dump({"pid": os.getpid(), "ts": to_iso(utcnow())}, handle)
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
                self.path.write_text(json.dumps({"pid": os.getpid(), "ts": to_iso(utcnow())}) + "\n",
                                     encoding="utf-8", newline="\n")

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
