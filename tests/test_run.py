from datetime import UTC, datetime, timedelta

import pytest

from lab.orchestrator import CycleResult
from lab.paths import paths_for
from lab.run import run_tours
from lab.state import NEXT_ACTOR, is_resting
from lab.store import atomic_write_json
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

    assert run_tours(tmp_root, 2, cycle=cycle, now=clock.now, sleep=clock.sleep) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 6
    assert lines[0] == "2026-11-22 13:00:00 · analyst_new · H-0004 · başarılı (a result with two lines) · 2.0 sn"
    assert "analyst_review · H-0001 · başarısız" in lines[2]
    assert "holdout · H-0002 · başarılı" in lines[-2]
    assert lines[-1] == "RUN DONE: 2 tur"
    assert not clock.sleeps


def test_run_stops_before_cycle_when_stop_exists(tmp_root, capsys):
    paths_for(tmp_root).stop.touch()

    def cycle(*args, **kwargs):
        pytest.fail("STOP must prevent a cycle")

    assert run_tours(tmp_root, 1, cycle=cycle) == 0
    assert capsys.readouterr().out.startswith("RUN STOPPED: STOP dosyası var")


def test_run_waits_through_pause_and_grace_period(tmp_root, draft, capsys):
    paths = paths_for(tmp_root)
    clock = Clock()
    until = clock.at + timedelta(seconds=45)
    atomic_write_json(paths.state / "pause.json", {"until": to_iso(until), "reason": "usage limit"})

    def cycle(root, *, now):
        assert now() == until + timedelta(seconds=30)
        atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={"id": "H-0001", "status": "killed"}))
        return CycleResult("analyst_review", "H-0001")

    assert run_tours(tmp_root, 1, max_cycles=1, cycle=cycle, now=clock.now, sleep=clock.sleep) == 0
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

    assert run_tours(tmp_root, 1, cycle=cycle, now=clock.now, sleep=sleep) == 0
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

    assert run_tours(tmp_root, 1, max_cycles=1, cycle=cycle, now=clock.now, sleep=clock.sleep) == 0
    assert clock.sleeps == [30]
    assert " · busy · — · kilit dolu · " in capsys.readouterr().out


@pytest.mark.parametrize("tours,limit,expected", [(2, 2, 2), (2, None, 25), (10, None, 122)])
def test_run_stops_at_cycle_cap(tmp_root, capsys, tours, limit, expected):
    calls = []

    def cycle(root, *, now):
        calls.append(now())
        return CycleResult("analyst_curate")

    assert run_tours(tmp_root, tours, max_cycles=limit, cycle=cycle) == 1
    assert len(calls) == expected
    assert capsys.readouterr().out.splitlines()[-1] == f"RUN STOPPED: döngü sınırı ({expected}), 0/{tours} tur"


def test_resting_statuses_share_the_cycle_definition():
    assert {status for status in NEXT_ACTOR if is_resting(status)} == {"parked", "killed", "rejected", "accepted"}


def test_console_events_that_end_the_run_are_named():
    from lab.run import console_event_message

    assert console_event_message(2) == "RUN KILLED: konsol penceresi kapatıldı"
    assert console_event_message(6) == "RUN KILLED: sistem kapanıyor"
    assert console_event_message(0) is None  # Ctrl+C is reported by the command itself
