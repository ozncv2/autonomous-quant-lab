import json
from pathlib import Path
import shutil

import pytest

from lab.native.context import (
    HARD_TURN_PROMPT_BYTES,
    MAX_TURN_PROMPT_BYTES,
    render_output_contract,
    render_task_turns,
)
from lab.native.results import result_schema
from lab.native.tasks import (
    ANALYSIS_EXTRA_CONTRACT_RULES,
    EXPLICIT_SCHEMA_KINDS,
    enqueue,
    queue_for,
)

PROJECT = Path(__file__).resolve().parents[1]


def _load_workflow_budget_validator():
    workflow_path = PROJECT / "workflows" / "native_task.py"
    source = workflow_path.read_text(encoding="utf-8")
    body = source.rsplit("\nawait ", 1)[0]
    namespace = {}
    exec(compile(body, str(workflow_path), "exec"), namespace)
    return namespace["_validate_prompt_budget"]


_validate_prompt_budget = _load_workflow_budget_validator()


@pytest.fixture
def schema_system(tmp_root):
    root = tmp_root
    shutil.copy(PROJECT / "config/native.toml", root / "config/native.toml")
    for directory in (".agents", "workflows", "templates"):
        shutil.copytree(PROJECT / directory, root / directory)
    api = root / "lab/harness/api.py"
    api.parent.mkdir(parents=True)
    shutil.copy(PROJECT / "lab/harness/api.py", api)
    return root


def _compact(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False)


def _split_final_turn(turn: str) -> tuple[str, str]:
    _, body = turn.split("\n\n", 1)
    marker = "\n\nRequired finish JSON output contract for "
    json_part, contract_part = body.split(marker, 1)
    return json_part, "Required finish JSON output contract for " + contract_part


def test_render_output_contract_embeds_exact_compact_schema_without_example_anchors():
    schema = result_schema("idea")
    text = render_output_contract("idea", schema, extra_rules=ANALYSIS_EXTRA_CONTRACT_RULES)
    assert _compact(schema) in text
    assert '"additionalProperties":false' in text
    assert "evidence_protocol" in text
    assert "low <= high" in text
    assert "eligible_variants" in text
    assert "block_days=1" not in text
    assert "family_alpha=0.05" not in text
    assert "research_min=" not in text


def test_enqueue_embeds_same_schema_object_for_single_turn_idea_and_synthesis(schema_system):
    queue = queue_for(schema_system)
    for kind in sorted(EXPLICIT_SCHEMA_KINDS):
        job = enqueue(
            schema_system,
            queue,
            kind=kind,
            lane="analysis-carbon",
            key=f"schema-single:{kind}",
            context={"round_id": "round-000001", "policy_id": "practical_historical_v1"},
            round_id="round-000001",
        )
        assert set(job.payload) == {
            "kind",
            "role",
            "prompt",
            "output_schema",
            "hashes",
            "context",
            "hid",
            "round_id",
            "node_key",
            "source_commit",
        }
        assert "prompt_turns" not in job.payload
        assert _compact(job.payload["output_schema"]) in job.payload["prompt"]
        assert "Additional validation rules enforced after finish:" in job.payload["prompt"]
        assert f"Required finish JSON output contract for {kind}" in job.payload["prompt"]
        _validate_prompt_budget(job.payload)


def test_enqueue_embeds_contract_only_in_final_turn_for_multi_turn_idea_and_synthesis(schema_system):
    queue = queue_for(schema_system)
    big_context = {
        "evidence": {
            "recent_hypotheses": [
                {"id": f"H-{i:04d}", "blob": f"HIST_SENTINEL_{i:02d}_" + ("a" * 3600)}
                for i in range(48)
            ],
            "catalog": "CAT_SENTINEL_" + ("c" * 18000),
        },
        "proposals": [{"rationale": "PROP_SENTINEL_" + ("p" * 20000)}],
        "independent_critiques": [{"summary": "CRIT_SENTINEL_" + ("q" * 10000)}],
        "round_id": "round-000022",
    }
    for kind in sorted(EXPLICIT_SCHEMA_KINDS):
        job = enqueue(
            schema_system,
            queue,
            kind=kind,
            lane="analysis-carbon",
            key=f"schema-multi:{kind}",
            context=big_context,
            round_id="round-000022",
        )
        assert "prompt_turns" in job.payload
        prompt_turns = job.payload["prompt_turns"]
        assert set(prompt_turns) == {"standing", "turns"}
        turns = prompt_turns["turns"]
        assert len(turns) >= 2
        _validate_prompt_budget(job.payload)
        standing_bytes = len(prompt_turns["standing"].encode("utf-8"))
        compact_schema = _compact(job.payload["output_schema"])
        assert compact_schema not in prompt_turns["standing"]
        for index, turn in enumerate(turns, start=1):
            effective = standing_bytes + 2 + len(turn.encode("utf-8")) if index == 1 else len(turn.encode("utf-8"))
            assert effective <= MAX_TURN_PROMPT_BYTES
            assert effective <= HARD_TURN_PROMPT_BYTES
            if index < len(turns):
                assert compact_schema not in turn
                assert "Required finish JSON output contract" not in turn
                _, body = turn.split("\n\n", 1)
                json.loads(body)
            else:
                json_part, contract_part = _split_final_turn(turn)
                json.loads(json_part)
                assert compact_schema in contract_part
                assert "Additional validation rules enforced after finish:" in contract_part
        combined = "\n".join(turns)
        assert "CAT_SENTINEL_" in combined
        assert "PROP_SENTINEL_" in turns[-1]
        assert "CRIT_SENTINEL_" in turns[-1]
        for i in range(48):
            assert f"HIST_SENTINEL_{i:02d}_" in combined


def test_render_task_turns_opens_extra_turn_when_contract_would_exceed_final_budget():
    schema = result_schema("idea")
    contract = render_output_contract("idea", schema, extra_rules=ANALYSIS_EXTRA_CONTRACT_RULES)
    context = {
        "bg_a": "A_" + ("a" * 11_000),
        "bg_b": "B_" + ("b" * 11_000),
        "bg_c": "C_" + ("c" * 9_000),
    }
    without_contract = render_task_turns("idea", context, "Propose.", "Skill.", max_turn_bytes=28_000)
    with_contract = render_task_turns(
        "idea", context, "Propose.", "Skill.", max_turn_bytes=28_000, output_contract=contract
    )
    assert with_contract["mode"] == "multi_turn"
    assert len(with_contract["turns"]) >= len(without_contract["turns"])
    standing_bytes = len(with_contract["standing"].encode("utf-8"))
    for index, turn in enumerate(with_contract["turns"], start=1):
        effective = standing_bytes + 2 + len(turn.encode("utf-8")) if index == 1 else len(turn.encode("utf-8"))
        assert effective <= 28_000
    combined = "\n".join(with_contract["turns"])
    assert "A_" + ("a" * 11_000) in combined
    assert "B_" + ("b" * 11_000) in combined
    assert "C_" + ("c" * 9_000) in combined
    json_part, contract_part = _split_final_turn(with_contract["turns"][-1])
    json.loads(json_part)
    assert _compact(schema) in contract_part


def test_render_task_turns_handles_single_key_boundary_overflow_with_contract():
    schema = result_schema("idea")
    contract = render_output_contract("idea", schema, extra_rules=ANALYSIS_EXTRA_CONTRACT_RULES)
    original = "".join(f"line_{i:04d}_" + ("x" * 70) + "\n" for i in range(130))
    delivery = render_task_turns(
        "idea",
        {"catalog": original},
        "Propose.",
        "Skill.",
        max_turn_bytes=18_000,
        output_contract=contract,
    )
    assert delivery["mode"] == "multi_turn"
    assert len(delivery["turns"]) >= 2
    standing_bytes = len(delivery["standing"].encode("utf-8"))
    pieces = []
    for index, turn in enumerate(delivery["turns"], start=1):
        effective = standing_bytes + 2 + len(turn.encode("utf-8")) if index == 1 else len(turn.encode("utf-8"))
        assert effective <= 18_000
        if index < len(delivery["turns"]):
            _, body = turn.split("\n\n", 1)
            parsed = json.loads(body)
        else:
            json_part, contract_part = _split_final_turn(turn)
            parsed = json.loads(json_part)
            assert _compact(schema) in contract_part
        for key, value in parsed.items():
            if key.startswith("catalog#part"):
                pieces.append((value["part"], value["text"]))
            elif key == "catalog":
                pieces.append((1, value))
    pieces.sort()
    assert "".join(text for _, text in pieces) == original


def test_render_task_turns_rejects_contract_larger_than_budget():
    with pytest.raises(ValueError, match="output_contract_exceeds_turn_budget"):
        render_task_turns(
            "idea",
            {"catalog": "x" * 5000},
            "Propose.",
            "Skill.",
            max_turn_bytes=8_000,
            output_contract="c" * 6_000,
        )


def test_enqueue_preserves_developer_audit_critique_and_review_packets(schema_system):
    queue = queue_for(schema_system)
    cases = [
        ("developer", "developer-neon", {"card": {"id": "H-0001"}, "spec": {"version": 1}}),
        ("audit", "audit-carbon", {"card": {"id": "H-0001"}, "candidate_id": "a" * 64}),
        ("critique", "analysis-carbon", {"round_id": "round-000001", "proposals": []}),
        ("review", "analysis-carbon", {"card": {"id": "H-0001"}, "spec": {"version": 1}}),
    ]
    for kind, lane, ctx in cases:
        job = enqueue(schema_system, queue, kind=kind, lane=lane, key=f"preserve:{kind}", context=ctx)
        assert "Required finish JSON output contract" not in job.payload["prompt"]
        assert "Additional validation rules enforced after finish:" not in job.payload["prompt"]
        assert "prompt_turns" not in job.payload
        assert job.payload["output_schema"] == result_schema(kind)
