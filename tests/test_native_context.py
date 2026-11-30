from datetime import timedelta

import pytest

from lab.native.context import history, related_evidence
from lab.paths import paths_for
from lab.schemas import Lesson
from lab.store import append_jsonl, atomic_write_json
from lab.timeutil import utcnow


def _cards(root, draft, count):
    paths = paths_for(root)
    for number in range(1, count + 1):
        card = draft.model_copy(update={"id": f"H-{number:04d}", "fingerprint": f"{number:016x}"})
        atomic_write_json(paths.card_path(card.id), card)


def test_history_index_is_bounded_but_coverage_counts_all_registered_hypotheses(native_root, draft):
    _cards(native_root, draft, 325)
    packet = history(native_root)
    assert packet["history_total_count"] == 325
    assert packet["history_index_scope"] == "latest_registered_only"
    assert packet["history_index_limit"] == 300
    assert packet["history_index_omitted_count"] == 25
    assert len(packet["history_index"]) == 300
    assert packet["history_index"][0]["id"] == "H-0026"
    assert packet["history_index"][-1]["id"] == "H-0325"
    assert len(packet["recent_hypotheses"]) == 40
    assert all(row["count"] == 325 for row in packet["coverage"])


def test_history_index_limit_can_be_lowered_without_restricting_local_retrieval(native_root, draft):
    path = native_root / "config/native.toml"
    path.write_text(path.read_text() + '\n[runtime]\nhistory_index_limit = 7\n', encoding="utf-8")
    _cards(native_root, draft, 325)
    assert len(history(native_root)["history_index"]) == 7
    evidence = related_evidence(native_root, [{"card": draft.model_dump(mode="json")}])
    assert len(evidence) == 12
    assert evidence[0]["card"]["id"] == "H-0001"


@pytest.mark.parametrize("value", ["0", "-1", "true", '"300"'])
def test_invalid_history_limit_does_not_silently_expand_the_packet(native_root, value):
    path = native_root / "config/native.toml"
    path.write_text(path.read_text() + '\n[runtime]\nhistory_index_limit = ' + value + '\n', encoding="utf-8")
    with pytest.raises(ValueError, match="positive integer"):
        history(native_root)


def test_related_evidence_limits_results_and_both_lesson_sources_with_exact_hypothesis_scope(native_root, draft, spec, result_card):
    paths = paths_for(native_root)
    hid = "H-10000"
    card = draft.model_copy(update={"id": hid, "current_spec_version": 2})
    atomic_write_json(paths.card_path(hid), card)
    atomic_write_json(paths.spec_path(hid, 2), spec.model_copy(update={"hypothesis_id": hid, "version": 2}))
    for number in range(9984, 10004):
        result = result_card.model_copy(update={"result_id": f"RC-{number:04d}", "hypothesis_id": hid,
                                               "spec_version": 1 if number < 9999 else 2})
        atomic_write_json(paths.results_dir(hid) / f"{result.result_id}.json", result)
    now = utcnow()
    for number in range(25):
        append_jsonl(paths.state / "native_lessons.jsonl", {
            "key": f"native-{number}", "ts": (now + timedelta(seconds=number)).isoformat(),
            "hypothesis_id": hid if number % 2 else None,
            "evidence": [f"research/{hid}/spec_v1.json"], "text": f"Related native observation {number}",
        })
        append_jsonl(paths.lessons, Lesson(
            lesson_id=f"L-{10000 + number}", ts=now - timedelta(seconds=number),
            text=f"Related historical observation {number}", scope=["unrelated_family"],
            evidence_refs=[f"research/{hid}/results/RC-10000.json"], evidence_strength="single_run",
        ))
    append_jsonl(paths.state / "native_lessons.jsonl", {
        "key": "wrong-scope", "ts": (now + timedelta(days=1)).isoformat(),
        "hypothesis_id": "H-100000", "evidence": ["research/H-100000/spec_v1.json"], "text": "Must remain outside H-10000",
    })
    append_jsonl(paths.lessons, Lesson(
        lesson_id="L-20000", ts=now + timedelta(days=1), text="Wrong longer hypothesis identifier.",
        scope=["general"], evidence_refs=["research/H-100000/spec_v1.json"], evidence_strength="single_run",
    ))
    retired = Lesson(lesson_id="L-20001", ts=now, text="This old active entry has been retired.",
                     scope=["general"], evidence_refs=[hid], evidence_strength="single_run")
    append_jsonl(paths.lessons, retired)
    append_jsonl(paths.lessons, retired.model_copy(update={"status": "retired", "ts": now + timedelta(days=1)}))
    evidence = related_evidence(native_root, [{"card": draft.model_dump(mode="json")}])[0]
    assert evidence["card"]["id"] == hid
    assert evidence["result_count"] == 20
    assert evidence["result_scope"] == "all_recorded_spec_versions"
    assert [item["result_id"] for item in evidence["train_validation_results"]] == ["RC-10001", "RC-10002", "RC-10003"]
    assert evidence["lesson_counts"] == {"native": 25, "legacy": 25}
    assert evidence["lesson_count"] == 50
    assert len(evidence["lessons"]) == 20
    assert sum(item["origin"] == "native" for item in evidence["lessons"]) == 10
    assert sum(item["origin"] == "legacy" for item in evidence["lessons"]) == 10
    assert not any(item.get("key") == "wrong-scope" or item.get("lesson_id") in {"L-20000", "L-20001"} for item in evidence["lessons"])


def test_render_task_turns_preserves_all_data_losslessly_across_turns():
    import json
    from lab.native.context import MAX_TURN_PROMPT_BYTES, render_task_turns

    bulky_inventory = [
        {"dataset": f"hb_ds_{i}", "symbol": "BTCUSDT", "zone": "data",
         "months": [f"2024-{m:02d}" for m in range(1, 13)] * 3, "rows": 1000,
         "first_ts": 1, "last_ts": 2, "missing_days": 0}
        for i in range(60)
    ]
    bulky_recent = [
        {"id": f"H-{i:04d}", "title": f"Idea {i}", "status": "killed", "family": "liquidation",
         "direction": "both", "data_inputs": ["hb_liquidation"], "timeframes": ["1h"],
         "signal_components": ["x"], "mechanism": f"MECH_{i:04d}_" + "m" * 2000}
        for i in range(40)
    ]
    bulky_lessons = [
        {"lesson_id": f"L-{i:04d}", "scope": ["general"], "text": f"LESSON_{i:04d}_" + "t" * 400,
         "evidence_strength": "single_run", "evidence_refs": ["x" * 200]}
        for i in range(100)
    ]
    bulky_native_lessons = [
        {"key": f"nl-{i:04d}", "text": f"NATIVE_LESSON_{i:04d}_" + "n" * 600}
        for i in range(40)
    ]
    bulky_related = [
        {"card": {"id": f"H-{9000 + i}", "title": f"Related {i}", "mechanism": f"REL_MECH_{i}_" + "r" * 2500},
         "similarity": 0.75,
         "spec": {"data_inputs": ["hb_liquidation"], "rules": f"REL_SPEC_{i}_" + "s" * 7000},
         "train_validation_results": [{"result_id": f"RC-{i}-{j}", "blob": "v" * 3000} for j in range(3)],
         "lessons": [{"text": f"REL_L_{i}_{j}_" + "l" * 200} for j in range(10)]}
        for i in range(12)
    ]
    context = {
        "evidence": {
            "archive_inventory": bulky_inventory,
            "recent_hypotheses": bulky_recent,
            "lessons_as_historical_evidence_not_policy": bulky_lessons,
            "native_lessons": bulky_native_lessons,
            "split": {"window_start": "2023-11-01", "window_end": "2026-11-15"},
            "catalog": "CATALOG_SENTINEL_" + "c" * 16000,
        },
        "proposals": [{"outcome": "candidate", "rationale": "PROPOSAL_SENTINEL_" + "p" * 24000}],
        "independent_critiques": [{"summary": "CRITIQUE_SENTINEL_" + "q" * 12000}],
        "related_history": bulky_related,
    }
    delivery = render_task_turns("synthesis", context, "Synthesize.", "Skill.")
    assert delivery["mode"] == "multi_turn"
    turns = delivery["turns"]
    assert len(turns) >= 3
    standing_bytes = len(delivery["standing"].encode("utf-8"))
    for index, turn in enumerate(turns, start=1):
        effective = standing_bytes + 2 + len(turn.encode("utf-8")) if index == 1 else len(turn.encode("utf-8"))
        assert effective <= MAX_TURN_PROMPT_BYTES
        _, body = turn.split("\n\n", 1)
        json.loads(body)
    combined = "\n".join(turns)
    assert "PROPOSAL_SENTINEL_" in turns[-1]
    assert "CRITIQUE_SENTINEL_" in turns[-1]
    assert "CATALOG_SENTINEL_" in combined
    for i in range(40):
        assert f"MECH_{i:04d}_" in combined
        assert f"NATIVE_LESSON_{i:04d}_" in combined
    for i in range(100):
        assert f"LESSON_{i:04d}_" in combined
    for i in range(12):
        assert f"REL_MECH_{i}_" in combined
        assert f"REL_SPEC_{i}_" in combined
        assert f"RC-{i}-2" in combined
        assert f"REL_L_{i}_9_" in combined


def test_render_task_turns_splits_oversized_multibyte_string_losslessly():
    import json
    from lab.native.context import MAX_TURN_PROMPT_BYTES, render_task_turns

    original = "".join(f"satir_{i:04d}_ğüşıöçİ_" + ("x" * 180) + "\n" for i in range(1100))
    assert len(original.encode("utf-8")) > 200_000
    delivery = render_task_turns("audit", {"card": {"id": "H-0001"}, "source": original}, "Audit.", "Skill.")
    assert delivery["mode"] == "multi_turn"
    standing_bytes = len(delivery["standing"].encode("utf-8"))
    pieces = []
    for index, turn in enumerate(delivery["turns"], start=1):
        effective = standing_bytes + 2 + len(turn.encode("utf-8")) if index == 1 else len(turn.encode("utf-8"))
        assert effective <= MAX_TURN_PROMPT_BYTES
        _, body = turn.split("\n\n", 1)
        parsed = json.loads(body)
        for key, value in parsed.items():
            if key.startswith("source#part"):
                pieces.append((value["part"], value["text"]))
    pieces.sort()
    reconstructed = "".join(text for _, text in pieces)
    assert reconstructed == original


def test_render_task_turns_uses_single_turn_when_within_budget():
    from lab.native.context import render_task_turns

    delivery = render_task_turns("idea", {"round_id": "round-000001", "policy_id": "p1"}, "Propose.", "Skill.")
    assert delivery["mode"] == "single"
    assert len(delivery["turns"]) == 1
    assert delivery["prompt"] == delivery["turns"][0]
