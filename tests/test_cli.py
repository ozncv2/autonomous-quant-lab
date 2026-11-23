from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

import pytest

from lab.cli import main
from lab.paths import paths_for
from lab.records import lesson
from lab.schemas import HypothesisCard, Question
from lab.store import append_jsonl, atomic_write_json, read_json
from lab.timeutil import utcnow


PROJECT_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def cli_root(tmp_root: Path) -> Path:
    shutil.copytree(PROJECT_ROOT / "lab", tmp_root / "lab", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(PROJECT_ROOT / "templates", tmp_root / "templates")
    return tmp_root


def _run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "lab", *args], cwd=root,
        capture_output=True, text=True, encoding="utf-8", timeout=30,
    )


def test_cli_validate_success_and_failure(cli_root: Path, card_data: dict[str, Any]) -> None:
    success = _run(cli_root, "validate", "templates/hypothesis_card.example.json")
    assert success.returncode == 0 and success.stdout.startswith("OK ")
    path = cli_root / "bad.json"
    atomic_write_json(path, {**card_data, "unexpected": 1})
    failure = _run(cli_root, "validate", str(path), "--type", "hypothesis_card")
    assert failure.returncode == 1 and "extra_forbidden" in failure.stderr


def test_cli_register_duplicate_and_illegal_transition(cli_root: Path) -> None:
    first = _run(cli_root, "register", "templates/hypothesis_card.example.json")
    assert first.returncode == 0 and first.stdout.strip() == "H-0001"
    duplicate = _run(cli_root, "register", "templates/hypothesis_card.example.json")
    assert duplicate.returncode == 2 and "novelty_note" in duplicate.stderr
    illegal = _run(cli_root, "transition", "H-0001", "gate_passed", "--reason", "Not ready")
    assert illegal.returncode == 2 and "Illegal transition" in illegal.stderr


@pytest.mark.parametrize("status", ["accepted", "rejected"])
def test_cli_terminal_holdout_verdict_is_code_only(tmp_root, draft, monkeypatch, capsys, status):
    card_path = paths_for(tmp_root).card_path("H-0001")
    atomic_write_json(card_path, draft.model_copy(update={"id": "H-0001", "status": "holdout_test"}))
    monkeypatch.chdir(tmp_root)
    assert main(["transition", "H-0001", status, "--reason", "Manual verdict", "--actor", "analyst"]) == 2
    assert "yalnızca kapı belirler" in capsys.readouterr().err
    assert read_json(card_path)["status"] == "holdout_test"


@pytest.mark.parametrize("path", [
    "state/ledger.jsonl", "STATUS.md", "research/H-0001/holdout_v1.json",
    "research/H-0001/demoya_hazir.md.tmp", "locked/example.json",
])
def test_cli_agent_input_cannot_read_holdout_records(data_root, monkeypatch, capsys, path):
    monkeypatch.chdir(data_root)
    monkeypatch.setenv("LAB_AGENT_TASK", "1")
    assert main(["validate", path, "--type", "run_record"]) == 1
    assert "Bu dosya ajanlara kapalı" in capsys.readouterr().err


def test_cli_empty_next_status_and_schema_export(cli_root: Path) -> None:
    assert _run(cli_root, "next").stdout.strip() == "analyst -"
    exported = _run(cli_root, "export-schemas")
    assert exported.returncode == 0 and len(exported.stdout.splitlines()) == 12
    schemas = list((cli_root / "schemas").glob("*.schema.json"))
    assert len(schemas) == 12
    assert all(read_json(path)["type"] == "object" for path in schemas)
    status = _run(cli_root, "status")
    assert status.returncode == 0
    assert "Son güncelleme" in (cli_root / "STATUS.md").read_text(encoding="utf-8")
    assert list((cli_root / "research").iterdir()) == []
    assert list((cli_root / "state").iterdir()) == []


def test_lesson_show_selects_latest_rows_without_writes(tmp_root, monkeypatch, capsys):
    first = lesson(tmp_root, "Old full text", ["family:trend"], ["RC-0001"], "single_run", title="Old title")
    lesson(tmp_root, "Second full text", ["data:funding"], ["RC-0002"], "single_run", title="Funding claim")
    lesson(tmp_root, "Third full text", ["family:pairs"], ["RC-0003"], "single_run", title="Pairs claim")
    merged = lesson(tmp_root, "Merged full text", ["family:trend"], ["H-0001"], "multiple_runs",
                    title="Trend claim", supersedes=[first.lesson_id])
    state = paths_for(tmp_root).state
    original = {p: p.read_bytes() for p in state.iterdir()}
    monkeypatch.chdir(tmp_root)

    assert main(["lesson-show", merged.lesson_id, first.lesson_id, "L-9999"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("L-0004\nstatus: active\nstrength: multiple_runs\nscope: family:trend\n"
                          "evidence: H-0001, RC-0001\ntitle: Trend claim\ntext: Merged full text\nsupersedes: L-0001")
    assert "L-0001\nstatus: retired" in out and "Old full text" in out and "Unknown lesson id: L-9999" in out

    assert main(["lesson-show", "L-0004", "--scope", "family:trend", "data:funding"]) == 0
    out = capsys.readouterr().out
    assert out.count("Merged full text") == 1 and "Second full text" in out
    assert "Old full text" not in out and "Third full text" not in out
    assert main(["lesson-show", "--all"]) == 0
    out = capsys.readouterr().out
    assert all(text in out for text in ("Merged full text", "Second full text", "Third full text"))
    assert "Old full text" not in out
    assert main(["lesson-show", "L-9999"]) == 1
    assert "Unknown lesson id: L-9999" in capsys.readouterr().out
    assert main(["lesson-show", "--scope", "family:unknown"]) == 1
    assert {p: p.read_bytes() for p in state.iterdir()} == original


def test_cli_add_spec_similar_transition_and_new_id(cli_root: Path) -> None:
    assert _run(cli_root, "register", "templates/hypothesis_card.example.json").returncode == 0
    assert _run(cli_root, "new-id", "H").stdout.strip() == "H-0002"
    similar = _run(cli_root, "similar", "templates/hypothesis_card.example.json")
    assert similar.returncode == 0 and similar.stdout.strip() == "H-0001 registry 1.000"
    added = _run(cli_root, "add-spec", "templates/spec.example.json")
    assert added.returncode == 0 and added.stdout.strip() == "H-0001-v1 spec_ready"
    assert _run(cli_root, "add-spec", "templates/spec.example.json").returncode == 2
    changed = _run(cli_root, "transition", "H-0001", "implemented", "--reason", "Implementation ready")
    assert changed.returncode == 0 and changed.stdout.strip() == "H-0001 implemented"
    assert _run(cli_root, "next").stdout.strip() == "harness H-0001"


def test_cli_validates_question_and_answer_lines(cli_root: Path) -> None:
    path = cli_root / "research" / "H-0001" / "questions.jsonl"
    append_jsonl(path, Question(
        question_id="Q-0001", ts=utcnow(), hypothesis_id="H-0001", spec_version=1,
        text="Which settled funding timestamp is available?",
    ))
    append_jsonl(path, {"type": "answer", "question_id": "Q-0001", "ts": "2026-11-16T12:00:00Z", "text": "Use the last settled payment."})
    assert _run(cli_root, "validate", str(path)).returncode == 0
    with path.open("a", encoding="utf-8") as handle:
        handle.write('{"partial":')
    failed = _run(cli_root, "validate", str(path))
    assert failed.returncode == 1 and "line 3" in failed.stderr


@pytest.mark.parametrize("args", [[], ["unknown"], ["new-id", "invalid"], ["validate"], ["next", "--unknown"]])
def test_cli_usage_errors_exit_one(cli_root: Path, args: list[str]) -> None:
    result = _run(cli_root, *args)
    assert result.returncode == 1 and result.stderr


def test_cli_finds_root_from_nested_working_directory(cli_root: Path) -> None:
    shutil.copytree(cli_root / "lab", cli_root / "research" / "lab")
    result = _run(cli_root / "research", "next")
    assert result.returncode == 0 and result.stdout.strip() == "analyst -"


def test_cli_unrecognized_filename_requires_explicit_type(cli_root: Path, draft: HypothesisCard) -> None:
    atomic_write_json(cli_root / "draft.json", draft)
    assert _run(cli_root, "validate", "draft.json").returncode == 1
    assert _run(cli_root, "validate", "draft.json", "--type", "hypothesis_card").returncode == 0
