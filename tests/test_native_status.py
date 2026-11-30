from pathlib import Path
import os

from lab.paths import paths_for
from lab.status import render_status, write_status
from lab.store import FileLock, append_jsonl, atomic_write_json, process_started
from lab.timeutil import to_iso, utcnow


def _snapshot(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


def test_native_status_is_read_only_and_ignores_active_legacy_run(native_root):
    paths = paths_for(native_root)
    atomic_write_json(paths.state / "run.json", {
        "pid": os.getpid(), "started": process_started(os.getpid()),
        "start_ts": to_iso(utcnow()), "tours": 26, "end_ts": None,
    })
    (native_root / "EKSIKLER.md").write_text("- [ ] Old gap\n" * 8, encoding="utf-8")
    before = _snapshot(native_root)
    report = render_status(native_root)
    assert "Durum: KURULUM BEKLİYOR" in report
    assert "Durum: ÇALIŞIYOR" not in report
    assert "8 açık madde" not in report
    assert "| B sistemine ait hipotez | 0 |" in report
    assert not (native_root / ".native-runtime").exists()
    assert _snapshot(native_root) == before


def test_native_status_separates_owned_research_from_imported_history(native_root, draft, run_record):
    paths = paths_for(native_root)
    atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={
        "id": "H-0001", "status": "accepted",
    }))
    atomic_write_json(paths.card_path("H-0002"), draft.model_copy(update={
        "id": "H-0002", "status": "qualified_historical",
    }))
    atomic_write_json(paths.state / "native_ownership.json", {
        "system_id": "antigravity-native", "hypotheses": ["H-0002"],
    })
    append_jsonl(paths.ledger, run_record)
    append_jsonl(paths.ledger, run_record.model_copy(update={
        "run_id": "R-000002", "hypothesis_id": "H-0002",
    }))
    append_jsonl(paths.state / "native_rounds.jsonl", {"round_id": "round-000001", "outcome": "candidate"})
    append_jsonl(paths.state / "native_decisions.jsonl", {
        "ts": to_iso(utcnow()), "hypothesis_id": "H-0002", "action": "promote", "rationale": "Native decision",
    })
    append_jsonl(paths.state / "test_exposures.jsonl", {
        "hypothesis_id": "H-0001", "exposure_id": "old",
    })
    for stage in ("started", "completed"):
        append_jsonl(paths.state / "test_exposures.jsonl", {
            "hypothesis_id": "H-0002", "exposure_id": "new", "status": stage,
        })
    report = render_status(native_root)
    assert "| B sistemine ait hipotez | 1 |" in report
    assert "| Devralınan tarihsel hipotez | 1 |" in report
    assert "| B ölçüm kaydı (ledger satırı) | 1 |" in report
    assert "| Tamamlanan native araştırma turu | 1 |" in report
    assert "| B tarihsel test adayı | 1 |" in report
    assert "| qualified_historical aday | 1 |" in report
    assert "| qualified_historical | 1 | H-0002 |" in report
    assert "H-0001" not in report
    assert "Native decision" in report


def test_native_status_requires_live_broker_and_current_heartbeat(native_root):
    directory = native_root / ".native-runtime"
    atomic_write_json(paths_for(native_root).state / "native_installation.json", {})
    atomic_write_json(directory / "service.json", {"state": "running", "at": utcnow().timestamp()})
    assert "Durum: CANLI SERVİS DOĞRULANMADI" in render_status(native_root)
    with FileLock(directory / "broker.lock", stale_seconds=300):
        assert "Durum: CANLI SERVİS DOĞRULANMADI" in render_status(native_root)
        identity = {"root": str(native_root), "pid": os.getpid(), "started": process_started(os.getpid())}
        atomic_write_json(directory / "service.json", {**identity, "state": "running", "at": utcnow().timestamp()})
        assert "Durum: KONTROL SERVİSİ ÇALIŞIYOR" in render_status(native_root)
        atomic_write_json(directory / "service.json", {**identity, "state": "running", "at": utcnow().timestamp() - 3600})
        assert "Durum: CANLI SERVİS DOĞRULANMADI" in render_status(native_root)
        atomic_write_json(directory / "service.json", {**identity, "state": "running", "at": utcnow().timestamp()})
        paths_for(native_root).stop.touch()
        assert "Durum: DURDURULDU" in render_status(native_root)


def test_native_write_status_keeps_native_identity_and_reports_missing_owned_card(native_root):
    atomic_write_json(paths_for(native_root).state / "native_ownership.json", {
        "system_id": "antigravity-native", "hypotheses": ["H-0099"],
    })
    target = write_status(native_root)
    report = target.read_text(encoding="utf-8")
    assert target == native_root / "STATUS.md"
    assert report.startswith("# Antigravity native sistem durumu")
    assert "kartı bulunamayan kimlikler: H-0099" in report
    assert not (native_root / ".native-runtime").exists()
    assert "analyst → yeni hipotez" not in report
