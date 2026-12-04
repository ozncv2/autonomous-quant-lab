import json
from pathlib import Path
import re
import shutil

import numpy as np
import pandas as pd
import pytest

from lab.harness.api import StrategyContext, on_bars
from lab.harness.source_contract import p4a_eligibility
from lab.native.context import focus
from lab.native.planner import plan_round
from lab.native.settings import settings
from lab.native.tasks import enqueue, queue_for
from lab.paths import paths_for
from lab.schemas import HypothesisCard, Spec
from lab.store import atomic_write_json

PROJECT = Path(__file__).resolve().parents[1]


def _load_workflow_budget_validator():
    workflow_path = PROJECT / "workflows" / "native_task.py"
    source = workflow_path.read_text(encoding="utf-8")
    body = source.rsplit("\nawait ", 1)[0]
    namespace = {}
    exec(compile(body, str(workflow_path), "exec"), namespace)
    return namespace["_validate_prompt_budget"]


_validate_prompt_budget = _load_workflow_budget_validator()


def _extract_readme_chunk_helper():
    text = (PROJECT / "templates" / "strategy.example.README.md").read_text(encoding="utf-8")
    blocks = re.findall(r"```python\n(.*?)\n```", text, flags=re.DOTALL)
    matching = [b for b in blocks if "def chunked_hyblock_on_bars(" in b]
    assert len(matching) == 1
    code = matching[0]
    ns = {}
    exec(compile(code, "strategy.example.README.md", "exec"), ns)
    return code, ns["chunked_hyblock_on_bars"]


def _make_card(hid: str, status: str = "spec_ready") -> HypothesisCard:
    return HypothesisCard(
        id=hid,
        title=f"Synthetic Hyblock strategy {hid}",
        created="2026-12-04T00:00:00Z",
        updated="2026-12-04T00:00:00Z",
        status=status,
        family="open_interest",
        mechanism="Synthetic multi-venue Hyblock open interest divergence mechanism for deterministic contract verification.",
        universe="BTCUSDT and ETHUSDT perpetual futures",
        timeframes=["1h"],
        data_inputs=["hb_open_interest"],
        direction="both",
        signal_components=["hb_open_interest_delta"],
        entry_logic=["Enter on causal bar close threshold"],
        exit_logic=["Exit flat on sign reversal"],
        mode="explore",
        current_spec_version=1,
    )


def _make_spec(hid: str) -> Spec:
    return Spec.model_validate(
        {
            "hypothesis_id": hid,
            "version": 1,
            "created": "2026-12-04T00:00:00Z",
            "author_model": "analysis-carbon",
            "summary": "Synthetic Hyblock open interest strategy specification for contract and P4A testing.",
            "universe": "BTCUSDT and ETHUSDT perpetual futures",
            "symbols": ["BTCUSDT", "ETHUSDT"],
            "timeframe": "1h",
            "extra_timeframes": [],
            "data_inputs": ["hb_open_interest"],
            "signal": "Causal open interest delta signal on BTCUSDT and ETHUSDT.",
            "pseudocode": "Return bounded weights from causal hb_open_interest change.",
            "entry_rules": ["Enter long or short on causal bar close"],
            "exit_rules": ["Exit flat on neutral signal"],
            "position_sizing": "Equal risk weight bounded to 1.0x",
            "leverage": 1.0,
            "parameters": [{"name": "profile", "values": ["p01"]}],
            "prediction": [{"metric": "research_net_return", "low": -0.05, "high": 0.15, "note": "Synthetic range"}],
            "kill_criteria": ["Negative research net return"],
            "gate_profile": "default",
            "evidence_protocol": {
                "eligible_variants": ["p01"],
                "block_days": 15,
                "observation": "exposure_block",
                "research_min": 30,
                "validation_min": 15,
                "holdout_min": 10,
                "family_alpha": 0.05,
                "rationale": "Synthetic evidence protocol for unit verification.",
            },
        }
    )


@pytest.fixture
def perf_system(tmp_root):
    root = tmp_root
    shutil.copy(PROJECT / "config/native.toml", root / "config/native.toml")
    for directory in (".agents", "workflows", "templates"):
        shutil.copytree(PROJECT / directory, root / directory)
    api = root / "lab/harness/api.py"
    api.parent.mkdir(parents=True)
    shutil.copy(PROJECT / "lab/harness/api.py", api)
    return root


def _write_owned_hypothesis(root: Path, hid: str, status: str = "spec_ready") -> None:
    p = paths_for(root)
    hdir = p.hypothesis_dir(hid)
    hdir.mkdir(parents=True, exist_ok=True)
    atomic_write_json(hdir / "card.json", _make_card(hid, status=status).model_dump(mode="json"))
    atomic_write_json(p.spec_path(hid, 1), _make_spec(hid).model_dump(mode="json"))
    own_path = p.state / "native_ownership.json"
    if own_path.is_file():
        own = json.loads(own_path.read_text(encoding="utf-8"))
    else:
        own = {"version": 1, "hypotheses": []}
    if hid not in own["hypotheses"]:
        own["hypotheses"].append(hid)
    atomic_write_json(own_path, own)


def test_enqueued_developer_packet_contains_p4a_and_vectorized_contract_within_budget(perf_system):
    _write_owned_hypothesis(perf_system, "H-0001", status="spec_ready")
    ctx = focus(perf_system, "H-0001", developer=True)
    assert "p4a_eligibility" in ctx["strategy_contract"] or "P4A" in ctx["strategy_contract"]
    assert "chunked_hyblock_on_bars" in ctx["strategy_contract"]
    queue = queue_for(perf_system)
    job = enqueue(
        perf_system,
        queue,
        kind="developer",
        lane="developer-neon",
        key="dev:H-0001:v1",
        hid="H-0001",
        context=ctx,
    )
    prompt = job.payload["prompt"]
    assert "p4a_eligibility" in prompt
    assert "PROFILES = _make_profiles()" in prompt
    assert "codes >= 0" in prompt
    assert "chunked_hyblock_on_bars" in prompt
    assert "np.unique(flat[::-1]" in prompt
    _validate_prompt_budget(job.payload)


def test_readme_vectorized_chunk_reference_matches_on_bars_edge_cases():
    _, chunked_fn = _extract_readme_chunk_helper()
    bar_ms = 3_600_000
    index = pd.Index([1_700_000_000_000 + i * bar_ms for i in range(5)], dtype="int64")
    closes = pd.Series(index.to_numpy() + bar_ms, index=index, dtype="int64")
    empty = pd.DataFrame(1.0, index=index, columns=["BTCUSDT", "ETHUSDT"], dtype="float64")
    ctx = StrategyContext(
        symbols=("BTCUSDT", "ETHUSDT"),
        timeframe="1h",
        period_ms=bar_ms,
        index=index,
        bar_close_ts=closes,
        open=empty,
        high=empty,
        low=empty,
        close=empty,
        volume=empty,
        quote_volume=empty,
        taker_buy_volume=empty,
        taker_buy_quote_volume=empty,
        trades=empty,
        mark_close=empty,
    )
    b0_close = int(closes.iloc[0])
    b1_close = int(closes.iloc[1])
    b2_close = int(closes.iloc[2])
    b3_close = int(closes.iloc[3])
    b4_close = int(closes.iloc[4])
    sym_cat = pd.Categorical(
        [
            "BTCUSDT",
            "BTCUSDT",
            None,
            "ETHUSDT",
            "ETHUSDT",
            "ETHUSDT",
            "BTCUSDT",
            "BTCUSDT",
            "BTCUSDT",
            "ETHUSDT",
            "BTCUSDT",
            "ETHUSDT",
        ],
        categories=["BTCUSDT", "ETHUSDT"],
    )
    rows = pd.DataFrame(
        {
            "symbol": sym_cat,
            "available_ts": np.array(
                [
                    b0_close - 60_000,
                    b0_close,
                    b0_close,
                    b1_close - 120_000,
                    b1_close - 120_000,
                    b1_close,
                    b2_close - 300_000,
                    b2_close - 120_000,
                    b2_close - 60_000,
                    b3_close,
                    b4_close + 60_000,
                    b4_close - 60_000,
                ],
                dtype=np.int64,
            ),
            "value": np.array(
                [
                    100.0,
                    np.nan,
                    999.0,
                    10.0,
                    20.0,
                    30.0,
                    5.0,
                    7.0,
                    np.nan,
                    np.nan,
                    777.0,
                    42.0,
                ],
                dtype=np.float64,
            ),
        }
    )
    assert (rows["symbol"].cat.codes.to_numpy() == -1).any()
    for how in ("last", "sum"):
        expected = on_bars(ctx, rows, "value", how=how)
        actual = chunked_fn(ctx, rows, "value", how=how, chunk_rows=3)
        pd.testing.assert_frame_equal(actual, expected, check_exact=False, rtol=0.0, atol=1e-12)
    last_df = chunked_fn(ctx, rows, "value", how="last", chunk_rows=3)
    assert last_df.loc[index[0], "BTCUSDT"] == 100.0
    assert pd.isna(last_df.loc[index[0], "ETHUSDT"])
    assert last_df.loc[index[1], "ETHUSDT"] == 30.0
    assert last_df.loc[index[2], "BTCUSDT"] == 7.0
    assert pd.isna(last_df.loc[index[3], "ETHUSDT"])
    assert pd.isna(last_df.loc[index[4], "BTCUSDT"])
    assert last_df.loc[index[4], "ETHUSDT"] == 42.0


def test_readme_reference_strategy_is_p4a_eligible():
    helper_code, _ = _extract_readme_chunk_helper()
    strategy_src = (
        helper_code
        + """


TIMEFRAME = "1h"
DATASETS = ["hb_open_interest"]
SYMBOLS = ["BTCUSDT", "ETHUSDT"]


def _profiles():
    return {"p01": {"scale": 0.25}}


def target_weights(ctx, params=None):
    profiles = _profiles()
    name = "p01" if not params else str(params.get("profile", "p01"))
    scale = profiles[name]["scale"]
    rows = ctx.hyblock("hb_open_interest")
    oi = chunked_hyblock_on_bars(ctx, rows, "close", how="last")
    sig = np.sign(oi.diff().fillna(0.0)) * scale
    return sig.clip(-0.5, 0.5)
"""
    )
    spec = _make_spec("H-9999")
    eligible, reasons = p4a_eligibility(PROJECT, spec, strategy_src)
    assert eligible is True, reasons


def test_max_pending_hypotheses_is_three_and_gates_plan_round(perf_system):
    assert settings(PROJECT)["runtime"]["max_pending_hypotheses"] == 3
    assert settings(perf_system)["runtime"]["max_pending_hypotheses"] == 3
    queue = queue_for(perf_system)
    _write_owned_hypothesis(perf_system, "H-0001", status="spec_ready")
    _write_owned_hypothesis(perf_system, "H-0002", status="implemented")
    plan_round(perf_system, queue)
    campaign_path = perf_system / ".native-runtime" / "campaign.json"
    assert campaign_path.is_file()
    campaign = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert campaign["round_id"] == "round-000001"
    assert campaign["closed"] is False
    assert queue.status()["total"] == 2
    campaign["closed"] = True
    atomic_write_json(campaign_path, campaign)
    _write_owned_hypothesis(perf_system, "H-0003", status="gate_passed")
    plan_round(perf_system, queue)
    after = json.loads(campaign_path.read_text(encoding="utf-8"))
    assert after["round_id"] == "round-000001"
    assert after["closed"] is True
    assert queue.status()["total"] == 2
