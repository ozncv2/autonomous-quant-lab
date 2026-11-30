from datetime import UTC, datetime, timedelta
import json
import os
import subprocess
import sys

import pytest

from lab.orchestrator import CycleResult
from lab.paths import paths_for
from lab.run import run_tours
from lab.state import NEXT_ACTOR, is_resting
from lab.store import atomic_write_json, process_started, read_json
from lab.timeutil import to_iso


class Clock:
    def __init__(self):
        self.at = datetime(2026, 11, 22, 10, tzinfo=UTC)
        self.sleeps: list[float] = []

    def now(self):
        return self.at

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.at += timedelta(seconds=seconds)


def test_default_runner_starts_a_fresh_cycle_and_reads_its_result(tmp_root, monkeypatch, capsys):
    calls = []

    def run(command, *, cwd, **kwargs):
        calls.append((command, cwd))
        result = {"action": "analyst_review", "hid": "H-0001", "ok": False, "message": "İlk satır\nikinci satır"}
        return subprocess.CompletedProcess(command, 1, "child output\n" + json.dumps(result) + "\n", "")

    monkeypatch.setattr(subprocess, "run", run)
    assert run_tours(tmp_root, 1, max_cycles=2, commit=lambda root, message: None) == 1
    assert calls == [([sys.executable, "-m", "lab", "cycle", "--json"], tmp_root)] * 2
    lines = capsys.readouterr().out.splitlines()
    # The child's own output is passed through to run.log before each cycle line.
    assert lines[0::2][:2] == ["child output"] * 2
    assert all("analyst_review · H-0001 · başarısız (İlk satır ikinci satır)" in line for line in lines[1:4:2])
    assert len(lines) == 5 and lines[-1] == "RUN STOPPED: döngü sınırı (2), 0/1 tur"


@pytest.mark.parametrize("stdout", ["", "incomplete {", '{"action":"busy"}',
                                    '{"action":"busy","hid":null,"ok":"yes","message":""}'])
def test_default_runner_counts_unreadable_child_result_and_continues(tmp_root, monkeypatch, capsys, stdout):
    responses = iter([
        subprocess.CompletedProcess([], 9, stdout, "child crashed\n"),
        subprocess.CompletedProcess([], 0, '{"action":"stopped","hid":null,"ok":true,"message":""}', ""),
    ])
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: next(responses))
    assert run_tours(tmp_root, 1, max_cycles=2, commit=lambda root, message: None) == 0
    lines = capsys.readouterr().out.splitlines()
    assert "error · — · başarısız" in lines[0] and "JSON" in lines[0]
    assert "çıkış kodu 9" in lines[0] and "child crashed" in lines[0]
    assert "stopped · — · STOP" in lines[1]


def test_run_counts_only_newly_resting_hypotheses(tmp_root, draft, capsys):
    paths = paths_for(tmp_root)
    for hid, status in (("H-0001", "gate_failed"), ("H-0002", "audit_passed"), ("H-0003", "killed")):
        atomic_write_json(paths.card_path(hid), draft.model_copy(update={"id": hid, "status": status}))
    steps = iter([
        ("analyst_new", "H-0004", "draft", True),
        ("analyst_spec", "H-0004", "spec_ready", True),
        ("analyst_review", "H-0001", "parked", False),
        ("analyst_promote", "H-0002", "holdout_test", True),
        ("holdout", "H-0002", "accepted", True),
    ])
    clock = Clock()

    def cycle(root, *, now):
        assert root == tmp_root and now() == clock.at
        action, hid, status, ok = next(steps)
        atomic_write_json(paths.card_path(hid), draft.model_copy(update={"id": hid, "status": status}))
        clock.at += timedelta(seconds=2)
        return CycleResult(action, None if action == "analyst_new" else hid, ok, "a result\nwith two lines")

    assert run_tours(tmp_root, 2, cycle=cycle, now=clock.now, sleep=clock.sleep,
                     commit=lambda root, message: None) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 6
    assert lines[0] == "2026-11-22 13:00:00 · analyst_new · H-0004 · başarılı (a result with two lines) · 2.0 sn"
    assert "analyst_review · H-0001 · başarısız" in lines[2]
    assert "holdout · H-0002 · başarılı" in lines[-2]
    assert lines[-1] == "RUN DONE: 2 tur"
    assert not clock.sleeps


def test_run_records_start_and_finish_and_commits_final_status(tmp_root, draft):
    paths = paths_for(tmp_root)
    record = paths.state / "run.json"
    clock = Clock()
    commits = []

    def cycle(root, *, now):
        pid = os.getpid()
        assert read_json(record) == {
            "pid": pid, "started": process_started(pid), "start_ts": to_iso(now()),
            "tours": 1, "end_ts": None, "result": None,
        }
        atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={"id": "H-0001", "status": "killed"}))
        clock.at += timedelta(seconds=2)
        return CycleResult("analyst_review", "H-0001")

    def commit(root, message):
        commits.append((root, message, paths.status.read_text(encoding="utf-8")))

    assert run_tours(tmp_root, 1, cycle=cycle, now=clock.now, commit=commit) == 0
    finished = read_json(record)
    assert finished["end_ts"] == to_iso(clock.at) and finished["result"] == "bitti: 1/1 tur"
    text = paths.status.read_text(encoding="utf-8")
    assert "BOŞTA (son çalışma " in text
    assert commits == [(tmp_root, "run end: bitti: 1/1 tur", text)]


def test_run_stops_before_cycle_when_stop_exists(tmp_root, capsys):
    paths = paths_for(tmp_root)
    paths.stop.touch()

    def cycle(*args, **kwargs):
        pytest.fail("STOP must prevent a cycle")

    assert run_tours(tmp_root, 1, cycle=cycle, commit=lambda root, message: None) == 0
    assert capsys.readouterr().out.startswith("RUN STOPPED: STOP dosyası var")
    assert read_json(paths.state / "run.json")["result"] == "STOP: 0/1 tur"
    assert "Durum: DURDURULDU (STOP dosyası var)" in paths.status.read_text(encoding="utf-8")


def test_run_keeps_exit_code_when_end_commit_fails(tmp_root, capsys):
    def commit(root, message):
        raise RuntimeError("git failed")

    assert run_tours(tmp_root, 1, max_cycles=0, commit=commit) == 1
    assert "RUN END COMMIT FAILED: git failed" in capsys.readouterr().out


@pytest.mark.parametrize("status_fails", [False, True])
def test_run_records_cycle_exception_and_reraises(tmp_root, monkeypatch, status_fails):
    def cycle(root, *, now):
        raise RuntimeError("cycle failed")

    def write_status(root):
        raise OSError("status failed")

    if status_fails:
        monkeypatch.setattr("lab.run.write_status", write_status)

    with pytest.raises(RuntimeError, match="cycle failed"):
        run_tours(tmp_root, 1, cycle=cycle, commit=lambda root, message: None)
    record = read_json(paths_for(tmp_root).state / "run.json")
    assert record["end_ts"] and record["result"] == "hata: RuntimeError"


def test_run_waits_through_pause_and_grace_period(tmp_root, draft, capsys):
    paths = paths_for(tmp_root)
    clock = Clock()
    until = clock.at + timedelta(seconds=45)
    atomic_write_json(paths.state / "pause.json", {"until": to_iso(until), "reason": "usage limit"})

    def cycle(root, *, now):
        assert now() == until + timedelta(seconds=30)
        atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={"id": "H-0001", "status": "killed"}))
        return CycleResult("analyst_review", "H-0001")

    assert run_tours(tmp_root, 1, max_cycles=1, cycle=cycle, now=clock.now, sleep=clock.sleep,
                     commit=lambda root, message: None) == 0
    assert clock.sleeps == [30, 30, 15]
    assert capsys.readouterr().out.splitlines()[-1] == "RUN DONE: 1 tur"


def test_run_checks_stop_during_pause(tmp_root, capsys):
    paths = paths_for(tmp_root)
    clock = Clock()
    until = clock.at + timedelta(hours=1)
    atomic_write_json(paths.state / "pause.json", {"until": to_iso(until), "reason": "failure pause"})

    def sleep(seconds):
        clock.sleep(seconds)
        paths.stop.touch()

    def cycle(*args, **kwargs):
        pytest.fail("No cycle should start during a pause")

    assert run_tours(tmp_root, 1, cycle=cycle, now=clock.now, sleep=sleep,
                     commit=lambda root, message: None) == 0
    assert clock.sleeps == [30]
    assert capsys.readouterr().out.splitlines()[-1].startswith("RUN STOPPED: STOP dosyası var")


def test_run_retries_busy_cycle_without_using_cap(tmp_root, draft, capsys):
    paths = paths_for(tmp_root)
    clock = Clock()
    results = iter([CycleResult("busy"), CycleResult("analyst_review", "H-0001")])

    def cycle(root, *, now):
        result = next(results)
        if result.hid is not None:
            atomic_write_json(paths.card_path(result.hid), draft.model_copy(update={
                "id": result.hid, "status": "killed",
            }))
        return result

    assert run_tours(tmp_root, 1, max_cycles=1, cycle=cycle, now=clock.now, sleep=clock.sleep,
                     commit=lambda root, message: None) == 0
    assert clock.sleeps == [30]
    assert " · busy · — · kilit dolu · " in capsys.readouterr().out


@pytest.mark.parametrize("tours,limit,expected", [(2, 2, 2), (2, None, 25), (10, None, 122)])
def test_run_stops_at_cycle_cap(tmp_root, capsys, tours, limit, expected):
    calls = []

    def cycle(root, *, now):
        calls.append(now())
        return CycleResult("analyst_curate")

    assert run_tours(tmp_root, tours, max_cycles=limit, cycle=cycle, commit=lambda root, message: None) == 1
    assert len(calls) == expected
    assert capsys.readouterr().out.splitlines()[-1] == f"RUN STOPPED: döngü sınırı ({expected}), 0/{tours} tur"
    assert read_json(paths_for(tmp_root).state / "run.json")["result"] == f"döngü sınırı: 0/{tours} tur"


def test_resting_statuses_share_the_cycle_definition():
    assert {status for status in NEXT_ACTOR if is_resting(status)} == {
        "parked", "killed", "rejected", "accepted", "qualified_historical",
    }


def test_console_events_that_end_the_run_are_named():
    from lab.run import console_event_message

    assert console_event_message(2) == "RUN KILLED: konsol penceresi kapatıldı"
    assert console_event_message(6) == "RUN KILLED: sistem kapanıyor"
    assert console_event_message(0) is None  # Ctrl+C is reported by the command itself
