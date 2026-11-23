from datetime import timedelta

import pytest

from lab.context import MARKER, MAX_CONTEXT, build_analyst_briefing
from lab.fingerprint import find_similar, fingerprint, similarity_tokens
from lab.paths import paths_for
from lab.registry import load_cards, load_graveyard
from lab.schemas import Decision, GraveyardEntry, Lesson
from lab.status import render_status


FAMILIES = ("carry_funding", "trend", "mean_reversion", "breakout", "volatility", "positioning")
RULE_TEXT = (
    "At each bar close, compare the latest settled observation with its trailing history. "
    "Attribute results to independent events and repeat the accounting with higher costs. "
    "Record when signal timing, exposure or market coverage changes the conclusion."
)
SPEC_DETAIL = (
    "Warm up on closed observations and evaluate the signal only after the reference window is complete. "
    "Distinguish missing settlements from legitimate zero values and skip a signal if its inputs are stale. "
    "Use the next bar's open for fills and keep all costs in the return calculation. "
    "Score the two windows independently and compare trade counts with the pre-registered prediction. "
    "Flag variations in the test universe before interpreting changes in net returns or drawdown. "
)


def _write_records(path, records):
    path.write_text("".join(record.model_dump_json() + "\n" for record in records), encoding="utf-8")


def _write_record(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(record.model_dump_json(), encoding="utf-8")


def _focus_results(paths, hid, variants, spec, result_card, run_record, ledger):
    _write_record(paths.spec_path(hid, 1), spec.model_copy(update={
        "hypothesis_id": hid,
        "notes_for_developer": [f"Check {number:02d}. {SPEC_DETAIL}" for number in range(4 * variants)],
    }))
    gate = result_card.gate.model_copy(update={
        "passed": False, "checks": [check.model_copy(update={"passed": False}) for check in result_card.gate.checks],
        "failed": [check.name for check in result_card.gate.checks],
    })
    for number in range(1, variants + 1):
        variant = f"p{number:02d}"
        result_id = f"RC-{len(ledger) // 2 + 1:04d}"
        run_ids = []
        for zone in ("research", "validation"):
            trial = len(ledger) + 1
            run_id = f"R-{trial:06d}"
            run_ids.append(run_id)
            ledger.append(run_record.model_copy(update={
                "run_id": run_id, "hypothesis_id": hid, "variant_id": variant, "zone": zone,
                "params": {"hold_bars": number * 3, "funding_z": 1.5}, "trial_number": trial,
            }))
        _write_record(paths.results_dir(hid) / f"{result_id}.json", result_card.model_copy(update={
            "result_id": result_id, "hypothesis_id": hid, "variant_id": variant,
            "run_ids": run_ids, "gate": gate, "trials_at_time": len(ledger),
        }))


def _section(text, heading):
    return text.split(f"## {heading}\n\n", 1)[1].split("\n## ", 1)[0].rstrip()


@pytest.mark.parametrize("size,titled", [(16, True), (60, True), (100, True), (200, True), (100, False), (200, False)])
def test_analyst_memory_at_scale(tmp_root, draft, spec, result_card, run_record, size, titled):
    paths = paths_for(tmp_root)
    at = draft.created
    killed_count = size * 85 // 100
    graves, decisions, ledger = [], [], []
    shared_lessons = 8
    lessons = [Lesson(
        lesson_id=f"L-{number:04d}", ts=at, text=f"Shared rule {number}. {RULE_TEXT}",
        scope=["general"], evidence_refs=["R-000001"], evidence_strength="multiple_runs",
    ) for number in range(1, shared_lessons + 1)]
    for number in range(1, size + 1):
        hid = f"H-{number:04d}"
        killed = number <= killed_count
        focused = number >= size - 1
        updated = at + timedelta(seconds=number)
        card = draft.model_copy(update={
            "id": hid, "updated": updated, "status": "killed" if killed else "gate_failed",
            "family": FAMILIES[(number - 1) % len(FAMILIES)],
            "title": f"Idea {number:04d}: Response to delayed funding settlements across instruments in thin markets",
            "current_spec_version": 1 if focused else None,
        })
        _write_record(paths.card_path(hid), card)
        if killed:
            graves.append(GraveyardEntry(
                hypothesis_id=hid, ts=updated, fingerprint=fingerprint(card), tokens=similarity_tokens(card),
                title=card.title,
                cause_of_death="Returns after costs did not survive validation. Most of the gross gains came from a "
                               "small set of funding events whose contribution disappeared in other months.",
                reopen_condition="Independent evidence of broader participation across instruments and enough "
                                 "settled observations to measure the signal during different market conditions.",
            ))
        for position in (0, 1):
            index = 2 * number - 1 + position
            lessons.append(Lesson(
                lesson_id=f"L-{index + shared_lessons:04d}", ts=updated, text=f"Observation {index:04d}. {RULE_TEXT}",
                title=f"Costs affect rule {index:04d}" if titled else None,
                scope=[f"family:{card.family}", "general"], evidence_refs=[hid], evidence_strength="multiple_runs",
            ))
            decisions.append(Decision(
                decision_id=f"D-{index:06d}", ts=updated, hypothesis_id=hid, kind="kill" if killed else "revise",
                summary=f"Decision {index:04d}. Check the timing of settled observations and whether results persist "
                        "after accounting for costs and measuring independent events in both windows.",
                rationale="Funding rewards were too concentrated in a small set of market events.",
                model="fixture-model", prompt_version="1",
            ))
        if focused:
            variants = 3 if number == size - 1 else 8
            _focus_results(paths, hid, variants, spec, result_card, run_record, ledger)
    for path, records in ((paths.graveyard, graves), (paths.lessons, lessons),
                          (paths.decisions, decisions), (paths.ledger, ledger)):
        _write_records(path, records)

    summary = (
        "# Araştırma özeti\n\n"
        + "".join(f"- Review {number}: {RULE_TEXT}\n" for number in range(52))
        + "\n## Kurallar (önceki sonuçlardan)\n\n"
        "- L-0001: Use settled observations.\n- L-0003: Compare net returns after costs.\n"
        "\n## Açık sorular\n\n- Does the effect persist across instruments?\n"
    )
    paths.summary.write_text(summary, encoding="utf-8")

    lengths = []
    for hid in (None, f"H-{size - 1:04d}", f"H-{size:04d}"):
        briefing = build_analyst_briefing(tmp_root, hid)
        text = briefing.text
        lengths.append(len(text))
        lesson_list = _section(text, "Ders dizini")
        if len(text) > MAX_CONTEXT:
            # Legacy 90-character labels and the full focus can outlast every allowed cut.
            assert not titled and hid == f"H-{size:04d}"
            assert briefing.cuts == ("Ders dizini", "Kapsama", "Mezarlık başlıkları", "Son kararlar")
            assert len(text) - len(lesson_list) <= MAX_CONTEXT
        assert (tmp_root / "config" / "data_catalog.md").read_text(encoding="utf-8") in text
        assert "## Kurallar (önceki sonuçlardan)" in text and summary in text
        graveyard = _section(text, "Mezarlık")
        hypotheses = _section(text, "Mezarlık dışındaki hipotezler")
        for grave in graves:
            assert grave.hypothesis_id in graveyard
            assert grave.hypothesis_id not in hypotheses
        decision_list = _section(text, "Son kararlar")
        shown_lessons = lesson_list.count("- L-")
        shown_decisions = decision_list.count("- D-")
        assert shown_lessons == min(150, len(lessons))
        assert _section(text, "İlgili dersler (tam metin)").count("- L-") <= (15 if hid else 10)
        assert shown_decisions >= 8
        for shortened, section in (
            (shown_lessons < len(lessons), lesson_list), (shown_decisions < len(decisions), decision_list),
            (killed_count > 15, graveyard), ("### Kapsama" not in hypotheses, hypotheses),
        ):
            if shortened:
                assert section.splitlines()[-1].startswith(f"- {MARKER}")
    print(f"N={size}: {lengths[0]} / {lengths[1]} / {lengths[2]} chars (no focus / 3 variants / 8 variants)")

    if size == 200:
        report = render_status(tmp_root)
        assert "| Toplam hipotez | 200 |" in report
        assert "| Mezarlıktaki fikir | 170 |" in report
        assert "sahipsiz ders" not in report and "## Bilinen eksikler" not in report
        assert "Hafıza derlemesi: son henüz yok, sonraki 0 tur sonra" in report
        assert "Ders dizini" in _section(report, "Uyarılar")
        matches = find_similar(draft, load_cards(tmp_root), load_graveyard(tmp_root), threshold=0.6)
        assert len(matches) == size
        assert {match.source for match in matches} == {"registry", "graveyard"}
