from pathlib import Path
import shutil

import pytest

from lab import context
from lab.cli import main
from lab.context import build_context
from lab.paths import paths_for
from lab.records import answer, ask, decide, lesson
from lab.registry import add_spec, register_hypothesis
from lab.schemas import GraveyardEntry, ImplementationNote
from lab.store import append_jsonl, atomic_write_json
from lab.timeutil import utcnow


PROJECT = Path(__file__).resolve().parents[1]


def setup_focus(root, draft, spec, result_card):
    card = register_hypothesis(root, draft)
    add_spec(root, spec.model_copy(update={"hypothesis_id": card.id}))
    paths = paths_for(root)
    atomic_write_json(paths.results_dir(card.id) / "RC-0001.json", result_card)
    atomic_write_json(paths.impl_note_path(card.id, 1), ImplementationNote(
        hypothesis_id=card.id, spec_version=1, created=utcnow(), files=["strategy_v1.py"],
        assumptions=["Only settled observations are used."],
    ))
    (paths.hypothesis_dir(card.id) / "strategy_v1.py").write_text("import pandas as pd\nVALUE = 1\n",
                                                                encoding="utf-8")
    shutil.copytree(PROJECT / "templates", root / "templates")
    (root / "config" / "data_catalog.md").write_text("DATA CATALOG\nFunding is settled data.\n", encoding="utf-8")
    return card.id


def test_analyst_briefing_includes_memory_focus_results_and_catalog(
    tmp_root, draft, spec, result_card, run_record,
):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    paths = paths_for(tmp_root)
    paths.notes.write_text("# Notlar\n## Yönergeler\n\n- (boş)\n- Respect funding timing.\n"
                           "  - Preserve this indentation.\n## Onaylar\n- HIDDEN APPROVAL\n", encoding="utf-8")
    paths.summary.write_text("RESEARCH MEMORY", encoding="utf-8")
    lesson(tmp_root, "ACTIVE LESSON", ["family:liquidation"], ["RC-0001"], "multiple_runs")
    retired = lesson(tmp_root, "RETIRED LESSON", ["all"], ["RC-0001"], "single_run")
    lesson(tmp_root, retired.text, retired.scope, retired.evidence_refs, retired.evidence_strength,
           retired.lesson_id, True)
    append_jsonl(paths.graveyard, GraveyardEntry(
        hypothesis_id="H-0007", ts=utcnow(), fingerprint="f", tokens=[], title="GRAVEYARD TITLE",
        cause_of_death="GRAVEYARD CAUSE", reopen_condition="New independent evidence",
    ))
    decide(tmp_root, {"hypothesis_id": hid, "kind": "write_spec", "summary": "LATEST DECISION",
                      "rationale": "A sufficiently detailed explanation.", "model": "test", "prompt_version": "1"})
    append_jsonl(paths.ledger, run_record.model_copy(update={"params": {"threshold": 0.1}}))
    append_jsonl(paths.ledger, run_record.model_copy(update={"run_id": "R-000002", "zone": "validation"}))
    q = ask(tmp_root, hid, "Which settled observation should be used?", ["close", "open"])
    answer(tmp_root, q.question_id, "Use the close")
    atomic_write_json(paths.hypothesis_dir(hid) / "leak_v1.json", {"static": ["LEAK FINDING"]})
    atomic_write_json(paths.hypothesis_dir(hid) / "audit_v1.json", {"summary": "AUDIT FINDING"})
    text = build_context(tmp_root, "analyst", hid)
    assert text.startswith("# Brifing\n\nOluşturulma: ")
    for expected in ("- Respect funding timing.", "  - Preserve this indentation.", "RESEARCH MEMORY",
                     "L-0001 · multiple_runs · family:liquidation · ACTIVE LESSON",
                     "H-0007 · GRAVEYARD TITLE · GRAVEYARD CAUSE", "yeniden açma: New independent evidence",
                     "D-000001", "LATEST DECISION", "RC-0001", "Arş. Sharpe", "Doğ. net", "Maliyet stresi net", "Deflated Sharpe", "## Kayıt alanları",
                     "summary: string (min length 1, max length 200)",
                     '"threshold": 0.1', "LEAK FINDING", "AUDIT FINDING", "DATA CATALOG", "### Kapsama",
                     "| Toplam deneme | 1 |", "| Kapıyı geçen sonuç | 1 |", "research-zone net return"):
        assert expected in text
    assert "RETIRED LESSON" not in text and "HIDDEN APPROVAL" not in text and "- (boş)" not in text
    headings = ["İnsan yönergeleri", "Araştırma hafızası", "Sayaçlar", "Kapı eşikleri", "Aktif dersler",
                "Mezarlık", "Tüm hipotezler", "Son kararlar", "Odak hipotez", "Veri kataloğu"]
    positions = [text.index(f"## {heading}\n") for heading in headings]
    assert positions == sorted(positions)


def test_developer_briefing_excludes_research_feedback(tmp_root, draft, spec, result_card, run_record):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    paths = paths_for(tmp_root)
    atomic_write_json(paths.results_dir(hid) / "RC-0001.json",
                      result_card.model_copy(update={"variant_id": "RESULT_SENTINEL"}))
    append_jsonl(paths.ledger, run_record.model_copy(update={"params": {"value": "LEDGER_SENTINEL"}}))
    decide(tmp_root, {"hypothesis_id": hid, "kind": "write_spec", "summary": "DECISION_SENTINEL",
                      "rationale": "A sufficiently detailed explanation.", "model": "test", "prompt_version": "1"})
    lesson(tmp_root, "LESSON_SENTINEL", ["all"], ["RC-0001"], "single_run")
    gate = tmp_root / "config" / "gate.toml"
    gate.write_text(gate.read_text(encoding="utf-8").replace("validation_sharpe_min = 1.0",
                                                                           "validation_sharpe_min = 54321.09876"),
                    encoding="utf-8")
    ask(tmp_root, hid, "Which settled observation should be used?")
    answer(tmp_root, "Q-0001", "Use the close")
    atomic_write_json(paths.hypothesis_dir(hid) / "leak_v1.json", {"static": ["FIX THIS LEAK"]})
    text = build_context(tmp_root, "developer", hid)
    for forbidden in ("RESULT_SENTINEL", "LEDGER_SENTINEL", "DECISION_SENTINEL", "LESSON_SENTINEL",
                      "54321.09876", "## Kapı eşikleri", "## Sonuçlar", "RC-0001"):
        assert forbidden not in text
    for expected in (hid, spec.signal, "Q-0001", "Use the close", "FIX THIS LEAK", "DATA CATALOG",
                     "## Strateji sözleşmesi", "```python", "def target_weights"):
        assert expected in text


def test_auditor_gets_numbered_full_source_and_only_gate_feedback(tmp_root, draft, spec, result_card):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    text = build_context(tmp_root, "auditor", hid)
    assert "1: import pandas as pd\n2: VALUE = 1" in text
    assert "Only settled observations are used." in text and '"passed": true' in text
    assert '"checks": [' in text and "DATA CATALOG" in text and "## Strateji sözleşmesi" in text
    for forbidden in ('"research":', '"validation":', '"trials_at_time":', '"deflated_sharpe":',
                      '"cagr":', "## Kapı eşikleri", "## Örnek strateji"):
        assert forbidden not in text


def test_missing_optional_files_and_required_hypothesis(tmp_root, monkeypatch, capsys):
    (tmp_root / "config" / "data_catalog.md").unlink(missing_ok=True)
    text = build_context(tmp_root, "analyst")
    assert "## Veri kataloğu\n\nKatalog dosyası yok." in text
    assert "## Araştırma hafızası" not in text and "## Odak hipotez" not in text
    for actor in ("developer", "auditor", "unknown"):
        with pytest.raises(ValueError):
            build_context(tmp_root, actor)
    monkeypatch.chdir(tmp_root)
    assert main(["context", "analyst"]) == 0
    assert "# Brifing" in capsys.readouterr().out
    assert main(["context", "developer"]) == 1


def section(text, title):
    return text.split(f"## {title}\n\n", 1)[1].split("\n## ", 1)[0].rstrip("\n")


@pytest.mark.parametrize("stage", ["coverage", "graveyard", "decisions", "lessons", "summary"])
def test_analyst_truncates_in_prescribed_order_without_dropping_focus_or_catalog(
    tmp_root, draft, spec, result_card, monkeypatch, stage,
):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    paths = paths_for(tmp_root)
    paths.summary.write_text("SUMMARY " + "s" * 22_000, encoding="utf-8")
    for number in range(1, 41):
        lesson(tmp_root, f"lesson {number:02d} " + "x" * 285, ["family:liquidation"], ["RC-0001"], "multiple_runs")
    for number in range(1, 61):
        append_jsonl(paths.graveyard, GraveyardEntry(
            hypothesis_id=f"H-{number + 9000:04d}", ts=utcnow(), fingerprint="f", tokens=[],
            title=f"grave {number:02d}", cause_of_death="cause " + "c" * 80, reopen_condition="r" * 150,
        ))
    for number in range(15):
        decide(tmp_root, {"hypothesis_id": hid, "kind": "write_spec", "summary": f"decision {number:02d} " + "d" * 180,
                          "rationale": "A sufficiently detailed explanation.", "model": "test", "prompt_version": "1"})
    with monkeypatch.context() as scoped:
        scoped.setattr(context, "MAX_CONTEXT", 1_000_000)
        full = build_context(tmp_root, "analyst", hid)
    coverage = len(section(full, "Tüm hipotezler").split("### Kapsama", 1)[1]) + len("### Kapsama") + 2

    def removed(title, keep):
        lines = section(full, title).splitlines()
        return sum(len(line) + 1 for line in lines[keep:]) - len(f"- {context.MARKER}\n")

    stages = ["coverage", "graveyard", "decisions", "lessons", "summary"]
    deltas = [coverage, removed("Mezarlık", 20), removed("Son kararlar", 5), removed("Aktif dersler", 15)]
    index = stages.index(stage)
    original_catalog = (tmp_root / "config" / "data_catalog.md").read_text(encoding="utf-8")
    limit = 80_000  # room for the 20,000-character summary on top of the other sections
    monkeypatch.setattr(context, "MAX_CONTEXT", limit)
    padding = (limit - len(full) + sum(deltas[:index]) + (10 if index == 0 else 100)
               + len(original_catalog) - len("DATA CATALOG\n"))
    catalog = "DATA CATALOG\n" + "z" * max(0, padding)
    (tmp_root / "config" / "data_catalog.md").write_text(catalog, encoding="utf-8")
    text = build_context(tmp_root, "analyst", hid)
    assert len(text) <= limit
    assert "### Kapsama" not in text
    assert section(text, "Mezarlık").count("- H-") == (60 if index == 0 else 20)
    assert section(text, "Son kararlar").count("- D-") == (15 if index < 2 else 5)
    assert section(text, "Aktif dersler").count("- L-") == (40 if index < 3 else 15)
    assert (len(section(text, "Araştırma hafızası")) < 20_000) == (index == 4)
    assert context.MARKER in text
    assert section(text, "Odak hipotez") == section(full, "Odak hipotez")
    assert catalog in text
