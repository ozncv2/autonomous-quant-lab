from datetime import UTC, datetime, timedelta
import os
from pathlib import Path

import pytest

from lab import context
from lab.paths import paths_for
from lab.schemas import Answer, Decision, Event, HypothesisCard, Lesson, Question, ResultCard, RunRecord
from lab.status import render_status, write_status
from lab.store import append_jsonl, atomic_write_json, process_started
from lab.timeutil import to_iso, utcnow


def test_status_renders_empty_root_without_creating_runtime_files(tmp_root: Path) -> None:
    text = render_status(tmp_root)
    assert "Son güncelleme" in text and "BOŞTA (çalışan tur yok)" in text and "Henüz yok." in text
    assert "analyst → yeni hipotez" in text
    assert "Hafıza derlemesi: son henüz yok, sonraki 10 tur sonra" in text
    assert "| Toplam hipotez | 0 |" in text
    assert "## Bilinen eksikler" not in text
    assert list((tmp_root / "research").iterdir()) == []
    assert list((tmp_root / "state").iterdir()) == []


def test_status_displays_completed_run_in_istanbul_time(tmp_root):
    atomic_write_json(paths_for(tmp_root).state / "run.json", {
        "end_ts": "2026-11-22T23:15:00Z", "result": "bitti: 1/1 tur",
    })
    assert "Durum: BOŞTA (son çalışma 2026-11-23 02:15 bitti: bitti: 1/1 tur)" in render_status(tmp_root)


def test_status_displays_active_and_paused_run(tmp_root, monkeypatch):
    state = paths_for(tmp_root).state
    now = datetime(2026, 11, 22, 10, tzinfo=UTC)
    monkeypatch.setattr("lab.status.utcnow", lambda: now)
    pid = os.getpid()
    atomic_write_json(state / "run.json", {
        "pid": pid, "started": process_started(pid), "start_ts": to_iso(now), "tours": 2, "end_ts": None,
    })
    running = "Durum: ÇALIŞIYOR (2 tur, başlangıç 2026-11-22 13:00)"
    assert running in render_status(tmp_root)

    until = now + timedelta(hours=1)
    atomic_write_json(state / "pause.json", {"until": to_iso(until), "reason": "x"})
    assert "Durum: DURAKLADI (çalışma sürüyor, devam 2026-11-22 14:00)" in render_status(tmp_root)

    monkeypatch.setattr("lab.status.utcnow", lambda: until)
    assert running in render_status(tmp_root)

    atomic_write_json(state / "pause.json", {"until": "bad timestamp"})
    assert "Durum: BOŞTA (çalışan tur yok)" in render_status(tmp_root)


def test_status_displays_interrupted_run_when_pid_start_differs(tmp_root):
    pid = os.getpid()
    started = process_started(pid)
    assert started is not None
    atomic_write_json(paths_for(tmp_root).state / "run.json", {
        "pid": pid, "started": started + 1, "start_ts": "2026-11-22T23:15:00Z", "end_ts": None,
    })
    assert "Durum: BOŞTA (son çalışma yarıda kesildi, başlangıç 2026-11-23 02:15)" in render_status(tmp_root)


@pytest.mark.parametrize("record", ["{", '{"end_ts":"bad timestamp","result":"x"}', '{"start_ts":null}'])
def test_status_falls_back_when_run_record_is_invalid(tmp_root, record):
    (paths_for(tmp_root).state / "run.json").write_text(record, encoding="utf-8")
    assert "Durum: BOŞTA (çalışan tur yok)" in render_status(tmp_root)


def test_status_displays_stop_and_writes_atomically(tmp_root: Path) -> None:
    (tmp_root / "STOP").touch()
    target = write_status(tmp_root)
    assert target == tmp_root / "STATUS.md"
    assert "DURDURULDU (STOP dosyası var)" in target.read_text(encoding="utf-8")
    assert not target.with_suffix(".md.tmp").exists()


def test_status_counts_open_gaps(tmp_root: Path) -> None:
    (tmp_root / "EKSIKLER.md").write_text(
        "# Bilinen eksikler\n- [ ] Open\n- [x] Closed\n- [ ] Also open\n  - [ ] Indented\n",
        encoding="utf-8",
    )
    assert "## Bilinen eksikler\n\n2 açık madde · [EKSIKLER.md](EKSIKLER.md)" in render_status(tmp_root)


@pytest.mark.parametrize("ok,expected", [(True, "ok"), (False, "başarısız")])
def test_status_reports_curation_in_istanbul_time_and_tours_remaining(tmp_root, draft, ok, expected):
    paths = paths_for(tmp_root)
    for n, status in enumerate(("killed", "parked", "accepted", "draft"), 1):
        hid = f"H-{n:04d}"
        atomic_write_json(paths.card_path(hid), draft.model_copy(update={"id": hid, "status": status}))
    atomic_write_json(paths.memory_curation, {
        "last_ts": "2026-11-22T23:15:00Z", "last_ok": ok, "resting_at_last": 1, "history": [],
    })
    text = render_status(tmp_root)
    assert f"Hafıza derlemesi: son 2026-11-23 02:15 İstanbul ({expected}), sonraki 8 tur sonra" in text
    assert "sahipsiz ders" not in text


def test_status_checks_briefing_cuts_without_focus_and_with_latest_card(tmp_root, draft, monkeypatch):
    paths = paths_for(tmp_root)
    now = utcnow()
    atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={"id": "H-0001", "updated": now}))
    atomic_write_json(paths.card_path("H-0002"), draft.model_copy(update={
        "id": "H-0002", "updated": now - timedelta(minutes=1),
    }))
    assert "Analist brifingi kısaltıldı" not in render_status(tmp_root)
    monkeypatch.setattr(context, "MAX_CONTEXT", 1)
    text = render_status(tmp_root)
    assert "Analist brifingi kısaltıldı (odaksız) · Kapsama" in text
    assert "Analist brifingi kısaltıldı (H-0001) · Kapsama" in text
    assert "Analist brifingi kısaltıldı (H-0002)" not in text


def test_status_counts_and_formats_fixture_data(
    tmp_root: Path, draft: HypothesisCard, run_record: RunRecord, result_card: ResultCard,
) -> None:
    paths = paths_for(tmp_root)
    atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={"id": "H-0001"}))
    atomic_write_json(paths.card_path("H-0002"), draft.model_copy(update={"id": "H-0002", "status": "gate_passed"}))
    append_jsonl(paths.ledger, run_record)
    append_jsonl(paths.ledger, run_record.model_copy(update={"run_id": "R-000002", "zone": "holdout"}))
    atomic_write_json(paths.results_dir("H-0001") / "RC-0001.json", result_card)
    failed = result_card.model_copy(update={
        "result_id": "RC-0002", "gate": result_card.gate.model_copy(update={"passed": False}),
    })
    atomic_write_json(paths.results_dir("H-0001") / "RC-0002.json", failed)
    lesson = Lesson(
        lesson_id="L-0001", ts=utcnow(), text="Funding timestamp alignment matters.",
        scope=["general"], evidence_refs=["RC-0001"], evidence_strength="single_run",
    )
    append_jsonl(paths.lessons, lesson)
    append_jsonl(paths.lessons, lesson.model_copy(update={"lesson_id": "L-0002"}))
    append_jsonl(paths.lessons, lesson.model_copy(update={"status": "retired"}))
    text = render_status(tmp_root)
    for row in (
        "| Toplam hipotez | 2 |", "| Toplam deneme (ledger satırı) | 2 |",
        "| Kilitli veri bakışı | 1 |", "| Kapıyı geçen sonuç | 1 |", "| Aktif ders | 1 |",
    ):
        assert row in text
    assert "auditor → H-0002" in text
    assert "| RC-0001 | H-0001 | 1,45 | %12,3 | %12,0 | 120 |" in text
    assert "RC-0002" not in text


def test_status_open_questions_decisions_and_warnings(tmp_root: Path, run_record: RunRecord) -> None:
    paths = paths_for(tmp_root)
    old = utcnow() - timedelta(hours=4)
    question = Question(
        question_id="Q-0001", ts=old, hypothesis_id="H-0001", spec_version=1,
        text="Which settled funding timestamp should be used?",
    )
    append_jsonl(paths.questions_path("H-0001"), question)
    append_jsonl(paths.questions_path("H-0001"), Answer(
        question_id="Q-0001", ts=old, text="Use only the settled payment.",
    ))
    append_jsonl(paths.questions_path("H-0001"), question.model_copy(update={
        "question_id": "Q-0002", "text": "x" * 150,
    }))
    append_jsonl(paths.events, Event(
        ts=old, type="harness_run", actor="harness", hypothesis_id="H-0001",
        message="The harness crashed before returning metrics.",
    ))
    append_jsonl(paths.ledger, run_record.model_copy(update={"status": "crash", "metrics": None}))
    append_jsonl(paths.decisions, Decision(
        decision_id="D-000001", ts=old, hypothesis_id="H-0001", kind="revise",
        summary="Clarify the funding timestamp.", rationale="A settled payment must precede signal evaluation.",
        model="fixture-model", prompt_version="v1",
    ))
    text = render_status(tmp_root)
    assert "Q-0001" not in text
    assert f"Q-0002 · H-0001 v1 · {'x' * 120}\n" in text
    assert "x" * 121 not in text
    assert "D-000001" in text and "harness · harness_run · H-0001" in text
    assert "Son olay 3 saatten eski" in text
    assert "Son 20 denemenin 1'i çöktü" in text


def test_status_uses_only_last_twenty_runs_for_crash_warning(tmp_root: Path, run_record: RunRecord) -> None:
    paths = paths_for(tmp_root)
    append_jsonl(paths.ledger, run_record.model_copy(update={"status": "crash", "metrics": None}))
    for number in range(2, 22):
        append_jsonl(paths.ledger, run_record.model_copy(update={"run_id": f"R-{number:06d}"}))
    assert "çöktü" not in render_status(tmp_root)


def test_status_limits_and_orders_recent_records(tmp_root: Path, draft: HypothesisCard, result_card: ResultCard) -> None:
    paths = paths_for(tmp_root)
    now = utcnow()
    for number in range(1, 13):
        hid = f"H-{number:04d}"
        atomic_write_json(paths.card_path(hid), draft.model_copy(update={"id": hid}))
        atomic_write_json(paths.results_dir(hid) / f"RC-{number:04d}.json", result_card.model_copy(update={
            "hypothesis_id": hid, "result_id": f"RC-{number:04d}",
            "created": now + timedelta(seconds=number),
        }))
        append_jsonl(paths.decisions, Decision(
            decision_id=f"D-{number:06d}", ts=now + timedelta(seconds=number), kind="retrospective",
            summary=f"Decision {number}", rationale="Review the funding research evidence.",
            model="fixture-model", prompt_version="v1",
        ))
    for number in range(1, 18):
        append_jsonl(paths.events, Event(
            ts=now + timedelta(seconds=number), type="info", actor="cli", message=f"Event {number}",
        ))
    text = render_status(tmp_root)
    assert "H-0010, … |" in text
    assert "RC-0001" not in text and "RC-0002" not in text
    assert text.index("RC-0012") < text.index("RC-0011")
    assert "D-000001" not in text and "D-000002" not in text
    assert text.index("D-000012") < text.index("D-000011")
    assert "· Event 1\n" not in text and "· Event 2\n" not in text
    assert text.index("· Event 17\n") < text.index("· Event 16\n")
