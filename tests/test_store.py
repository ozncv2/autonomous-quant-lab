from datetime import timedelta
import json
import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from lab import store
from lab.schemas import Event
from lab.store import (
    FileLock, append_jsonl, atomic_write_json, atomic_write_text, process_started, read_json, read_jsonl,
)
from lab.timeutil import to_iso, utcnow


def test_atomic_write_replaces_content(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "document.txt"
    atomic_write_text(path, "first\n")
    atomic_write_text(path, "ikinci: İstanbul\n")
    assert path.read_bytes() == "ikinci: İstanbul\n".encode("utf-8")
    assert not path.with_suffix(".txt.tmp").exists()


def test_atomic_write_retries_permission_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    replace = os.replace
    attempts = 0

    def busy_then_replace(source: Path, target: Path) -> None:
        nonlocal attempts
        attempts += 1
        if attempts <= 2:
            raise PermissionError("file is busy")
        replace(source, target)

    sleep = Mock()
    monkeypatch.setattr(store.os, "replace", busy_then_replace)
    monkeypatch.setattr(store.time, "sleep", sleep)
    path = tmp_path / "document.txt"
    atomic_write_text(path, "complete")
    assert attempts == 3
    assert sleep.call_count == 2
    sleep.assert_called_with(0.2)
    assert path.read_text(encoding="utf-8") == "complete"


def test_atomic_write_stops_after_ten_retries(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    replace = Mock(side_effect=PermissionError("file is busy"))
    monkeypatch.setattr(store.os, "replace", replace)
    monkeypatch.setattr(store.time, "sleep", Mock())
    path = tmp_path / "document.txt"
    path.write_text("original", encoding="utf-8")
    with pytest.raises(PermissionError):
        atomic_write_text(path, "replacement")
    assert replace.call_count == 11
    assert path.read_text(encoding="utf-8") == "original"


def test_json_writers_support_models_and_utf8(tmp_path: Path) -> None:
    event = Event(ts=utcnow(), type="info", actor="cli", message="İstanbul")
    path = tmp_path / "event.json"
    atomic_write_json(path, event)
    assert read_json(path) == event.model_dump(mode="json")
    assert "İstanbul" in path.read_text(encoding="utf-8")
    assert b'\n  "ts":' in path.read_bytes()
    assert read_json(path)["ts"].endswith("Z")
    append_jsonl(tmp_path / "events.jsonl", event)
    assert read_jsonl(tmp_path / "events.jsonl") == [event.model_dump(mode="json")]


def test_append_jsonl_preserves_earlier_bytes(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "log.jsonl"
    append_jsonl(path, {"text": "ilk"})
    before = path.read_bytes()
    append_jsonl(path, {"text": "İstanbul"})
    after = path.read_bytes()
    assert len(after) > len(before)
    assert after.startswith(before)
    assert after == '{"text":"ilk"}\n{"text":"İstanbul"}\n'.encode("utf-8")
    assert read_jsonl(path) == [{"text": "ilk"}, {"text": "İstanbul"}]


def test_read_jsonl_missing_and_blank_lines(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    assert read_jsonl(path) == []
    path.write_text('\n{"a":1}\n  \n{"b":2}\n', encoding="utf-8")
    assert read_jsonl(path) == [{"a": 1}, {"b": 2}]


def test_read_jsonl_corrupt_middle_line(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    path.write_text('{"a":1}\n{broken\n{"b":2}\n', encoding="utf-8")
    with pytest.raises(ValueError, match=r"log.jsonl.*line 2"):
        read_jsonl(path)


def test_read_jsonl_corrupt_last_line(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    path.write_text('{"a":1}\n{"unfinished":', encoding="utf-8")
    with pytest.warns(UserWarning, match=r"log.jsonl.*line 2"):
        assert read_jsonl(path) == [{"a": 1}]


def test_file_lock_blocks_until_release(tmp_path: Path) -> None:
    path = tmp_path / "state" / ".lock"
    with FileLock(path, stale_seconds=60):
        metadata = json.loads(path.read_text(encoding="utf-8"))
        assert metadata["pid"] == os.getpid()
        assert metadata["ts"].endswith("Z")
        with pytest.raises(TimeoutError):
            with FileLock(path, stale_seconds=60, timeout=0.02):
                pytest.fail("A second lock must not acquire the held file")
    assert not path.exists()
    with FileLock(path, stale_seconds=60, timeout=0.02):
        assert path.exists()
    assert not path.exists()


def test_file_lock_removes_stale_lock(tmp_path: Path) -> None:
    path = tmp_path / ".lock"
    atomic_write_json(path, {"pid": -1, "ts": to_iso(utcnow() - timedelta(hours=1))})
    with FileLock(path, stale_seconds=60):
        assert read_json(path)["pid"] == os.getpid()
    assert not path.exists()


def test_file_lock_releases_on_exception(tmp_path: Path) -> None:
    path = tmp_path / ".lock"
    with pytest.raises(RuntimeError):
        with FileLock(path, stale_seconds=60):
            raise RuntimeError("operation failed")
    assert not path.exists()


def test_refresh_renews_a_held_lock_and_does_nothing_after_release(tmp_path):
    lock = FileLock(tmp_path / "x.lock", stale_seconds=60)
    lock.acquire()
    old = "2000-01-01T00:00:00Z"
    lock.path.write_text(json.dumps({"pid": 1, "ts": old}), encoding="utf-8")
    assert lock._is_stale()
    lock.refresh()
    assert not lock._is_stale() and json.loads(lock.path.read_text(encoding="utf-8"))["ts"] != old
    lock.release()
    lock.refresh()
    assert not lock.path.exists()


def test_a_lock_whose_holder_died_is_stale_at_once(tmp_path):
    path = tmp_path / ".lock"
    # A fresh timestamp, but the process no longer exists (a crash or a power loss).
    atomic_write_json(path, {"pid": 2**31 - 2, "ts": to_iso(utcnow())})
    lock = FileLock(path, stale_seconds=3 * 3600, timeout=0)
    assert lock.holder_alive() is False and lock._is_stale()
    lock.acquire()
    assert read_json(path)["pid"] == os.getpid()
    lock.release()


def test_a_reused_process_id_does_not_keep_a_dead_lock(tmp_path):
    path = tmp_path / ".lock"
    # This process is alive, but it is not the one that took the lock: the start times differ.
    started = process_started(os.getpid())
    atomic_write_json(path, {"pid": os.getpid(), "started": started + 1, "ts": to_iso(utcnow())})
    assert FileLock(path, stale_seconds=3 * 3600).holder_alive() is False


def test_a_live_holder_keeps_its_lock_and_records_its_start_time(tmp_path):
    path = tmp_path / ".lock"
    with FileLock(path, stale_seconds=3 * 3600):
        record = read_json(path)
        assert record["started"] == process_started(os.getpid())
        other = FileLock(path, stale_seconds=3 * 3600, timeout=0)
        assert other.holder_alive() is True and not other._is_stale()
        with pytest.raises(TimeoutError):
            other.acquire()


def test_process_started_reports_missing_processes():
    assert process_started(os.getpid())
    assert process_started(2**31 - 2) is None and process_started(0) is None
