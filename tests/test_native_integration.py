from copy import deepcopy
from datetime import timedelta
from pathlib import Path
import shutil
import time

import numpy as np
import pandas as pd

from lab.config import load_data_config
from lab.data.convert import SCHEMAS, midnight_ms, month_starts, write_parquet
from lab.data.manifest import ManifestEntry, append_entry
from lab.evidence import historical_test_count
from lab.native.broker import Broker
from lab.native.processes import WorkerPool
from lab.native.settings import runtime_dir
from lab.native.tasks import owned
from lab.paths import paths_for
from lab.registry import load_card
from lab.store import read_json, read_jsonl
from lab.timeutil import utcnow
from test_end_to_end import market
from test_native_pipeline import NativeTransport, no_candidate, proposal, system


SOURCE = '''from lab.harness.api import on_bars
TIMEFRAME = "1h"
DATASETS = ["hb_liquidation"]
SYMBOLS = ["BTCUSDT"]
def target_weights(ctx, params):
    liquidations = on_bars(ctx, ctx.hyblock("hb_liquidation"), "long_liquidation")
    return (liquidations.fillna(0) > 2).astype(float) * 0.1
'''


def archived_market(root, brackets):
    market(root, brackets, direction=1)
    config_path = root / "config/data.toml"
    config_path.write_text(config_path.read_text() + '\n[hyblock]\ncoins = { BTC = "BTCUSDT" }\n')
    (root / "config/universe.toml").write_text('selected_on = "2026-11-30"\nsymbols = ["BTCUSDT"]\n')
    config = load_data_config(root)
    times = np.arange(midnight_ms(config.window_start), midnight_ms(config.window_end + timedelta(days=1)), 3600000)
    raw = pd.DataFrame({
        "ts": times, "available_ts": times + 60000, "exchange": "fixture", "variant": "all",
        "long_liquidation": np.resize([1.0, 3.0, 2.0, 4.0], len(times)),
        "short_liquidation": 0.0, "long_count": 1.0, "short_count": 0.0,
    }).astype(SCHEMAS["hb_liquidation"])
    labels = pd.to_datetime(raw.ts, unit="ms", utc=True).dt.strftime("%Y-%m")
    paths = paths_for(root)
    for month in month_starts(config.window_start, config.window_end):
        name = month.strftime("%Y-%m")
        frame = raw.loc[labels == name]
        locked = month >= config.holdout_start
        base = paths.locked_dir if locked else paths.data_dir
        path = base / "parquet/hb_liquidation/BTCUSDT" / f"{name}.parquet"
        write_parquet(frame, path)
        append_entry(paths.data_dir / "manifest.jsonl", ManifestEntry(
            dataset="hb_liquidation", symbol="BTCUSDT", month=name, zone_dir="locked" if locked else "data",
            path=str(path), rows=len(frame), first_ts=int(frame.ts.min()), last_ts=int(frame.ts.max()),
            sources=["synthetic"], missing_days=[], checksum_ok=True, written_at=utcnow(),
        ))


def test_real_native_workers_qualify_package_and_continue_without_retesting(system, data_root, card_data, spec, brackets):
    root = system
    assert root == data_root
    shutil.copytree(Path(__file__).resolve().parents[1] / "lab", root / "lab", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    archived_market(root, brackets)
    candidate = proposal(card_data, spec.model_copy(update={
        "parameters": [], "summary": "Closed-bar Hyblock liquidation threshold in a synthetic rising market.",
        "signal": "Use the last available long liquidation amount; active when it is above two.",
        "pseudocode": "On closed hourly bars align published Hyblock liquidations and target 0.1 when amount > 2, else zero.",
        "entry_rules": ["Enter long at the next open after the available liquidation amount exceeds two."],
        "exit_rules": ["Return to zero at the next open when the amount is at most two."],
        "position_sizing": "Target gross exposure is 0.1 with no borrowing.",
        "stop_loss": "Exit only on the registered signal reversal; enforce the portfolio drawdown limit.",
        "kill_criteria": ["Reject if any historical split has nonpositive net profit or breaches the risk limits."],
        "notes_for_developer": ["Only use available_ts-aligned observations through ctx.hyblock and on_bars."],
    }))
    candidate["card"].update(
        title="Hyblock liquidation threshold integration fixture", direction="long", family="liquidation",
        mechanism="Published liquidation amounts causally select long exposure in the deterministic rising market fixture.",
        signal_components=["hyblock_liquidation_threshold"], entry_logic=["liquidation_above_two"],
        exit_logic=["liquidation_below_threshold"], tags=["hyblock", "synthetic"],
    )

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return deepcopy(candidate) if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "The archived Hyblock input and fixed executable threshold are specified.",
                    "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": SOURCE}
        if payload["kind"] == "audit":
            assert not payload["context"].get("audit")
            return {"candidate_id": payload["context"]["candidate_id"],
                    "summary": "The frozen source matches the closed-bar Hyblock specification and measured risk bounds.",
                    "findings": [], "warnings": ["Historical statistical confidence remains a warning."]}
        if payload["kind"] == "review":
            assert payload["context"]["card"]["status"] == "audit_passed", payload["context"]
            return {"action": "promote", "reason_category": "profitability",
                    "rationale": "Both independent audits approved this exact measured candidate for the historical test."}
        raise AssertionError(payload["kind"])

    transport = NativeTransport(root, respond)
    pool = WorkerPool(root)
    broker = Broker(root, transport=transport, workers=pool)
    paths = paths_for(root)
    deadline = time.monotonic() + 120
    try:
        while time.monotonic() < deadline:
            result = broker.tick(publish=False)
            assert not result["errors"], result
            for output in pool.directory.glob("*/result.json"):
                report = read_json(output)
                assert report["ok"], report
            products = list((root / "products/H-0001").glob("*/package.json"))
            if products and not pool.status():
                break
            if paths.card_path("H-0001").is_file():
                status = load_card(root, "H-0001").status
                assert status not in {"rejected", "killed", "parked", "gate_failed", "audit_failed"}, {
                    "status": status, "operations": [read_json(p) for p in pool.directory.glob("*/result.json")],
                }
            time.sleep(0.05)
        assert len(products) == 1, {"workers": pool.status(), "jobs": broker.queue.status(),
                                    "lessons": read_jsonl(paths.state / "native_lessons.jsonl")}
        assert load_card(root, "H-0001").status == "qualified_historical"
        assert owned(root)["hypotheses"] == ["H-0001"]
        product = products[0].parent
        metrics = read_json(product / "metrics.json")
        assert set(metrics) == {"research", "validation", "test", "combined"}
        for zone in metrics.values():
            assert zone["net_return"] > 0
            assert zone["max_drawdown"] <= 0.25 and zone["max_gross_exposure"] <= 1.0
        audits = [read_json(path) for path in (product / "audits").glob("*.json")]
        assert len(audits) == 2
        assert {row["lane"] for row in audits} == {"audit-carbon", "audit-neon"}
        identity = read_json(product / "package.json")["candidate_id"]
        assert all(row["output"]["candidate_id"] == identity for row in audits)
        assert "historical_only" in (product / "historical_only.md").read_text()
        records = read_jsonl(paths.ledger)
        exams = [row for row in records if row["zone"] == "holdout"]
        assert len(exams) == 1 and exams[0]["candidate_id"] == identity
        assert historical_test_count(root) == 1
        exposure_before = read_jsonl(paths.state / "test_exposures.jsonl")
        assert [row["status"] for row in exposure_before] == ["started", "completed"]
        operations = [read_json(path) for path in pool.directory.glob("*/operation.json")]
        assert {row["action"] for row in operations} == {"leakcheck", "backtest", "holdout"}
        assert len(operations) == 3 and all(row["attempts"] == 1 for row in operations)
        assert all(read_json(pool.directory / row["operation_id"] / "result.json")["ok"] for row in operations)
        operation = next(row for row in operations if row["action"] == "holdout")
        cached = pool.request("holdout", "H-0001", operation["identity"])
        assert cached and cached["ok"] and cached["operation_id"] == operation["operation_id"]
        call_count = len(transport.calls)
        for _ in range(8):
            assert not broker.tick(publish=False)["errors"]
        assert any(kind == "idea" and packet["payload"]["round_id"] != "round-000001"
                   for kind, _, packet in transport.calls[call_count:])
        assert read_jsonl(paths.ledger) == records
        assert read_jsonl(paths.state / "test_exposures.jsonl") == exposure_before
        assert historical_test_count(root) == 1
        assert len(list((runtime_dir(root) / "operations").glob("*/operation.json"))) == 3
    finally:
        for child in pool.children.values():
            if child.poll() is None:
                child.terminate()
            child.wait(timeout=10)
