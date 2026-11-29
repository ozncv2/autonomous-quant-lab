from datetime import timedelta
from pathlib import Path
import shutil

import pytest

from lab import context
from lab.cli import main
from lab.context import build_context, build_curation_briefing
from lab.paths import paths_for
from lab.records import answer, ask, decide, lesson
from lab.registry import add_spec, register_hypothesis
from lab.schemas import Decision, GraveyardEntry, ImplementationNote, Lesson
from lab.store import append_jsonl, atomic_write_json, read_json
from lab.timeutil import to_iso, utcnow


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
    retired = lesson(tmp_root, "RETIRED LESSON", ["all"], ["RC-0001"], "single_run", title="Retired title")
    active = lesson(tmp_root, "ACTIVE LESSON", ["family:liquidation"], ["RC-0001"], "multiple_runs", title="Active title")
    lesson(tmp_root, lesson_id=retired.lesson_id, retire=True, by=active.lesson_id)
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
                     "L-0002 (← L-0001) · multiple_runs · family:liquidation · ACTIVE LESSON",
                     "H-0007 · GRAVEYARD TITLE · GRAVEYARD CAUSE", "yeniden açma: New independent evidence",
                     "D-000001", "LATEST DECISION", "RC-0001", "Arş. Sharpe", "Doğ. net", "Maliyet stresi net", "Deflated Sharpe", "## Kayıt alanları",
                     "summary: string (min length 1, max length 200)",
                     '"threshold": 0.1', "LEAK FINDING", "AUDIT FINDING", "DATA CATALOG", "### Kapsama",
                     "| Toplam deneme | 1 |", "| Kapıyı geçen sonuç | 1 |", "research-zone net return"):
        assert expected in text
    assert "RETIRED LESSON" not in text and "HIDDEN APPROVAL" not in text and "- (boş)" not in text
    assert (tmp_root / "config" / "data_catalog.md").read_text(encoding="utf-8") in text
    assert "- L-0002 (← L-0001) · multiple_runs · family:liquidation · Active title" in section(text, "Ders dizini")
    headings = ["İnsan yönergeleri", "Araştırma hafızası", "Sayaçlar", "Kapı eşikleri", "Ders dizini",
                "İlgili dersler (tam metin)", "Mezarlık", "Mezarlık dışındaki hipotezler", "Son kararlar",
                "Odak hipotez", "Veri kataloğu"]
    positions = [text.index(f"## {heading}\n") for heading in headings]
    assert positions == sorted(positions)


def test_screened_result_briefing_shows_missing_validation_and_stress(tmp_root, draft, spec, screened_result):
    hid = setup_focus(tmp_root, draft, spec, screened_result)
    text = build_context(tmp_root, "analyst", hid)
    row = next(line for line in text.splitlines() if line.startswith("| RC-0001 |"))
    cells = [cell.strip() for cell in row.split("|")[1:-1]]
    assert cells[5:9] == ["-0.02", "-0.4", "0.12", "80"]
    assert cells[9:] == ["—"] * 18
    assert text.count("Araştırma net getiri eşiğini aşamayan varyantlar için doğrulama hesaplanmadı.") == 1
    assert "research_net_return = -0.02" in text and "validation_net_return = " not in text
    assert '"passed": null' in build_context(tmp_root, "auditor", hid)


def test_analyst_briefing_shows_last_three_families_by_creation(tmp_root, draft):
    paths = paths_for(tmp_root)
    now = utcnow()
    for number, days_ago, family, status in [
        (1, 0, "carry_funding", "killed"), (2, 3, "pairs", "draft"),
        (3, 1, "breakout", "draft"), (4, 2, "trend", "draft"),
    ]:
        hid = f"H-{number:04d}"
        card = draft.model_copy(update={
            "id": hid, "family": family, "status": status,
            "created": now - timedelta(days=days_ago), "updated": now,
        })
        atomic_write_json(paths.card_path(hid), card)
    text = section(build_context(tmp_root, "analyst"), "Mezarlık dışındaki hipotezler")
    assert "Son üç hipotezin ailesi: carry_funding, breakout, trend\n" in text


def test_developer_briefing_excludes_research_feedback(tmp_root, draft, spec, result_card, run_record):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    paths = paths_for(tmp_root)
    atomic_write_json(paths.results_dir(hid) / "RC-0001.json",
                      result_card.model_copy(update={"variant_id": "RESULT_SENTINEL"}))
    append_jsonl(paths.ledger, run_record.model_copy(update={"params": {"value": "LEDGER_SENTINEL"}}))
    decide(tmp_root, {"hypothesis_id": hid, "kind": "write_spec", "summary": "DECISION_SENTINEL",
                      "rationale": "A sufficiently detailed explanation.", "model": "test", "prompt_version": "1"})
    lesson(tmp_root, "LESSON_SENTINEL", ["all"], ["RC-0001"], "single_run", title="Sentinel title")
    gate = tmp_root / "config" / "gate.toml"
    gate.write_text(gate.read_text(encoding="utf-8").replace("validation_sharpe_min = 1.0",
                                                                           "validation_sharpe_min = 54321.09876"),
                    encoding="utf-8")
    ask(tmp_root, hid, "Which settled observation should be used?")
    answer(tmp_root, "Q-0001", "Use the close")
    atomic_write_json(paths.hypothesis_dir(hid) / "leak_v1.json", {"static": ["FIX THIS LEAK"]})
    text = build_context(tmp_root, "developer", hid)
    assert (tmp_root / "config" / "data_catalog.md").read_text(encoding="utf-8") in text
    for forbidden in ("RESULT_SENTINEL", "LEDGER_SENTINEL", "DECISION_SENTINEL", "LESSON_SENTINEL",
                      "54321.09876", "## Kapı eşikleri", "## Sonuçlar", "RC-0001"):
        assert forbidden not in text
    for expected in (hid, spec.signal, "Q-0001", "Use the close", "FIX THIS LEAK", "DATA CATALOG",
                     "## Strateji sözleşmesi", "```python", "def target_weights"):
        assert expected in text


def test_auditor_gets_numbered_full_source_and_only_gate_feedback(tmp_root, draft, spec, result_card):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    text = build_context(tmp_root, "auditor", hid)
    assert (tmp_root / "config" / "data_catalog.md").read_text(encoding="utf-8") in text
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


def test_analyst_coverage_counts_all_datasets(tmp_root, draft):
    paths = paths_for(tmp_root)
    for hid, inputs in (("H-0001", ["klines_1m", "hb_liquidation"]), ("H-0002", ["hb_liquidation"])):
        atomic_write_json(paths.card_path(hid), draft.model_copy(update={
            "id": hid, "family": "trend", "data_inputs": inputs,
        }))

    hypotheses = section(build_context(tmp_root, "analyst"), "Mezarlık dışındaki hipotezler")
    assert "bir hipotez birden çok veri seti kullanıyorsa her birinde sayılır." in hypotheses
    assert "| Aile | hb_liquidation | klines_1m |\n|---|---|---|\n| trend | 2 | 1 |" in hypotheses


def test_analyst_truncates_in_prescribed_order_and_preserves_required_sections(
    tmp_root, draft, spec, result_card, monkeypatch,
):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    paths = paths_for(tmp_root)
    paths.notes.write_text("## Yönergeler\n\n- Keep this guidance.\n", encoding="utf-8")
    paths.summary.write_text("SUMMARY " + " ".join(f"L-{number:04d}" for number in range(1, 41))
                             + "\n" + "s" * 13_000, encoding="utf-8")
    for number in range(1, 41):
        lesson(tmp_root, f"lesson {number:02d} " + "x" * 285, ["family:liquidation"], ["RC-0001"],
               "multiple_runs", title=f"Claim {number:02d}")
    title = "A long historical title about settled funding and price movement across several markets"
    for number in range(1, 61):
        append_jsonl(paths.graveyard, GraveyardEntry(
            hypothesis_id=f"H-{number + 9000:04d}", ts=utcnow(), fingerprint="f", tokens=["family:trend"],
            title=title, cause_of_death="cause " + "c" * 80, reopen_condition="r" * 150,
        ))
    atomic_write_json(paths.card_path("H-9001"), draft.model_copy(update={
        "id": "H-9001", "status": "killed", "family": "trend",
    }))
    for number in range(15):
        decide(tmp_root, {"hypothesis_id": hid, "kind": "write_spec", "summary": f"decision {number:02d} " + "d" * 180,
                          "rationale": "A sufficiently detailed explanation.", "model": "test", "prompt_version": "1"})
    full = briefing = context.build_analyst_briefing(tmp_root, hid)
    assert not full.cuts
    hypothesis_title = "Mezarlık dışındaki hipotezler"
    hypotheses = section(full.text, hypothesis_title)
    assert "### Kapsama" in hypotheses and "| trend | 1 |" in hypotheses
    assert "H-9001" not in hypotheses and "Öldürülen fikirler Mezarlık bölümünde." in hypotheses
    graveyard = section(full.text, "Mezarlık")
    assert graveyard.count("- H-") == 15
    assert f"H-9060 · {title} · cause" in graveyard
    assert "- trend (45): " in graveyard and f"H-9001 {title[:69]}…" in graveyard
    assert graveyard.splitlines()[-1].startswith(f"- {context.MARKER} 45 eski kaydın")
    assert section(full.text, "Son kararlar").count("- D-") == 15
    assert section(full.text, "Ders dizini").count("- L-") == 40
    related = section(full.text, "İlgili dersler (tam metin)")
    assert related.count("- L-") == 15 and related.endswith(f"- {context.MARKER} 25 ilgili ders gösterilmedi.")
    assert "lesson 40" in related and "lesson 25" not in related

    cuts = []
    for cut, heading in (
        ("Kapsama", hypothesis_title), ("Mezarlık başlıkları", "Mezarlık"),
        ("Son kararlar", "Son kararlar"),
    ):
        limit = len(briefing.text) - 1
        monkeypatch.setattr(context, "MAX_CONTEXT", limit)
        briefing = context.build_analyst_briefing(tmp_root, hid)
        cuts.append(cut)
        assert briefing.cuts == tuple(cuts)
        assert len(briefing.text) <= limit
        assert section(briefing.text, heading).splitlines()[-1].startswith(f"- {context.MARKER}")

    monkeypatch.setattr(context, "MAX_CONTEXT", 1)
    text = build_context(tmp_root, "analyst", hid)
    assert len(text) > context.MAX_CONTEXT
    assert "### Kapsama" not in text
    graveyard = section(text, "Mezarlık")
    assert graveyard.count("- H-") == 15
    assert all(f"H-{number:04d}" in graveyard for number in range(9001, 9061))
    assert f"H-9001 {title[:39]}…" in graveyard and "45 başlık 40 karaktere" in graveyard
    assert section(text, "Son kararlar").count("- D-") == 8
    assert "7 karar gösterilmedi." in section(text, "Son kararlar")
    assert section(text, "Ders dizini") == section(full.text, "Ders dizini")
    for title in ("İnsan yönergeleri", "Araştırma hafızası", "Sayaçlar", "Kapı eşikleri",
                  "Odak hipotez", "Veri kataloğu", "Kayıt alanları"):
        assert section(text, title) == section(full.text, title)


def test_analyst_lesson_index_and_general_limit_use_latest_records(tmp_root):
    paths = paths_for(tmp_root)
    paths.summary.write_text("s" * 20_000 + "\n- L-0001: cited past the load cap\n", encoding="utf-8")
    example = Lesson(
        lesson_id="L-0001", ts=utcnow(), text="Evidence-backed rule.", scope=["general"],
        evidence_refs=["H-0001"], evidence_strength="single_run",
    )
    for number in range(1, 155):
        append_jsonl(paths.lessons, example.model_copy(update={"lesson_id": f"L-{number:04d}"}))
    append_jsonl(paths.lessons, example.model_copy(update={"lesson_id": "L-0002", "status": "retired"}))
    long_text = "Updated\nrule| " + "a" * 100
    append_jsonl(paths.lessons, example.model_copy(update={"lesson_id": "L-0003", "text": long_text}))

    briefing = context.build_analyst_briefing(tmp_root)
    summary = section(briefing.text, "Araştırma hafızası")
    assert len(summary) <= 20_000 and summary.splitlines()[-1].startswith(f"- {context.MARKER}")
    index = section(briefing.text, "Ders dizini").splitlines()
    assert "lesson-show L-NNNN ..." in index[0] and "--scope family:<aile>" in index[0]
    assert "←" in index[0] and "özgün metnini" in index[0]
    title = long_text[:90].replace("\n", " ").replace("|", "\\|") + "…"
    assert index[1] == f"- L-0003 · single_run · general · {title}"
    assert index[2].startswith("- L-0154") and len(index[1:-1]) == 150
    assert index[-1] == f"- {context.MARKER} 3 ders gösterilmedi."
    assert "Ders dizini" in briefing.cuts and "Sahipsiz dersler" not in briefing.text
    related = section(briefing.text, "İlgili dersler (tam metin)")
    assert related.count("- L-") == 10 and related.endswith(f"- {context.MARKER} 143 genel ders gösterilmedi.")
    assert "L-0002" not in related


def test_related_lessons_use_hypothesis_any_result_version_family_and_each_input(tmp_root, draft, spec, result_card):
    hid = setup_focus(tmp_root, draft, spec, result_card)
    paths = paths_for(tmp_root)
    atomic_write_json(paths.results_dir(hid) / "RC-0023.json", result_card.model_copy(update={
        "result_id": "RC-0023", "spec_version": 2,
    }))
    for title, tags, refs in [
        ("Hypothesis", ["family:pairs"], [hid]),
        ("Other version", ["family:pairs"], ["RC-0023"]),
        ("Record path", ["family:pairs"], [f"research/{hid}/results/RC-0023.json"]),
        ("Family", [f"family:{draft.family}"], ["RC-8888"]),
        ("Data", [f"data:{draft.data_inputs[-1]}"], ["RC-8888"]),
        ("Unrelated", ["family:pairs"], ["RC-00230"]),
        ("General", ["general"], ["RC-8888"]),
    ]:
        lesson(tmp_root, f"{title} full claim", tags, refs, "single_run", title=title)
    text = build_context(tmp_root, "analyst", hid)
    related = section(text, "İlgili dersler (tam metin)")
    assert [line.split(" · ")[-1] for line in related.splitlines()] == [
        "Data full claim", "Family full claim", "Record path full claim", "Other version full claim",
        "Hypothesis full claim",
    ]
    assert "Unrelated full claim" not in text and "General full claim" not in text
    unfocused = build_context(tmp_root, "analyst")
    assert section(unfocused, "İlgili dersler (tam metin)").split(" · ")[-1] == "General full claim"
    assert "Family full claim" not in unfocused and "Unrelated full claim" not in unfocused
    card = read_json(paths.card_path(hid))
    del card["id"]
    atomic_write_json(paths.card_path(hid), card)
    assert section(build_context(tmp_root, "analyst", hid), "İlgili dersler (tam metin)") == related


def test_briefings_mark_merged_and_replaced_lessons_once(tmp_root, draft):
    hid = register_hypothesis(tmp_root, draft).id
    fields = dict(scope=["general"], evidence=[hid], strength="multiple_runs")
    first = lesson(tmp_root, "First text", **fields, title="First claim")
    second = lesson(tmp_root, "Second text", **fields, title="Second claim")
    old = lesson(tmp_root, "Contradicted text", **fields, title="Older claim")
    merged = lesson(tmp_root, "Combined text", **fields, title="Combined claim",
                    supersedes=[second.lesson_id, first.lesson_id])
    lesson(tmp_root, lesson_id=old.lesson_id, retire=True, by=merged.lesson_id)
    prefix = "- L-0004 (← L-0002, L-0001, L-0003) · multiple_runs · general · "
    for focus in (None, hid):
        briefing = build_context(tmp_root, "analyst", focus)
        assert prefix + "Combined claim" in section(briefing, "Ders dizini")
        assert section(briefing, "İlgili dersler (tam metin)") == prefix + "Combined text"
    assert prefix + "Combined text" in section(build_curation_briefing(tmp_root), "Aktif dersler (tam metin)")


def test_curation_briefing_keeps_full_memory_catalogue_and_decisions_since_last_attempt(tmp_root, draft):
    paths = paths_for(tmp_root)
    now = utcnow()
    summary = "Özet " * 5000 + "son satır\n"
    paths.summary.write_text(summary, encoding="utf-8")
    paths.notes.write_text("## Yönergeler\n- Guidance here.\n", encoding="utf-8")
    atomic_write_json(paths.card_path("H-0001"), draft.model_copy(update={"id": "H-0001", "status": "parked"}))
    example = Lesson(lesson_id="L-0001", ts=now, scope=["general"], text="Legacy retired text",
                     evidence_refs=["RC-0001"], evidence_strength="single_run", status="retired")
    append_jsonl(paths.lessons, example)
    for n in range(2, 154):
        append_jsonl(paths.lessons, example.model_copy(update={
            "lesson_id": f"L-{n:04d}", "status": "active", "text": f"Full text {n:03d} " + "x" * 240,
            "title": f"Title {n}", "supersedes": ["L-0001"] if n == 2 else [],
        }))
    for n in range(35):
        append_jsonl(paths.decisions, Decision(
            decision_id=f"D-{n:06d}", ts=now + timedelta(seconds=n), kind="retrospective",
            summary=f"Decision {n:02d} " + "d" * 180, rationale="A sufficiently detailed explanation.",
            model="fixture", prompt_version="1",
        ))
    first = build_curation_briefing(tmp_root)
    assert summary in first and "- Guidance here." in first
    active = section(first, "Aktif dersler (tam metin)")
    assert active.count("- L-") == 152 and context.MARKER not in active
    assert all(f"Full text {n:03d} " + "x" * 240 in active for n in range(2, 154))
    assert "supersedes: L-0001" in active and "evidence_refs: RC-0001" in active and "title: Title 2" in active
    assert section(first, "Emekli dersler") == "- L-0001 · Legacy retired text"
    assert section(first, "Son derlemeden beri kararlar").count("- D-") == 30
    assert "Decision 04" not in first and "Decision 05 " + "d" * 180 in first
    assert "Aktif ders: 152" in first and "Özet sözcük sayısı: 5002" in first
    assert "Son derlemeden beri tamamlanan tur: 1" in first
    analyst = build_context(tmp_root, "analyst")
    catalog = (tmp_root / "config" / "data_catalog.md").read_text(encoding="utf-8")
    assert catalog in first and catalog in analyst
    for title in ("İnsan yönergeleri", "Sayaçlar", "Mezarlık dışındaki hipotezler"):
        assert section(first, title) == section(analyst, title)
    atomic_write_json(paths.memory_curation, {"last_ts": to_iso(now + timedelta(seconds=1)), "resting_at_last": 1})
    updated = build_curation_briefing(tmp_root)
    decisions = section(updated, "Son derlemeden beri kararlar")
    assert decisions.count("- D-") == 33 and "Decision 01" not in decisions
    assert "Decision 02 " + "d" * 180 in decisions and "Son derlemeden beri tamamlanan tur: 0" in updated
