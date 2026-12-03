import copy
from pathlib import Path

import pytest

from lab.harness import runner
from lab.harness.source_contract import P4A_CONTRACT_VERSION, p4a_eligibility
from lab.native import worker
from lab.native.broker import Broker
from lab.native.settings import verify_backtest_enabled
from lab.paths import paths_for
from lab.registry import add_spec, load_card, register_hypothesis, transition
from lab.schemas import EvidenceProtocol, ImplementationNote, ResultCard, RunRecord, Spec
from lab.store import atomic_write_json, atomic_write_text, read_json, read_jsonl
from lab.timeutil import utcnow
from datetime import timedelta
import numpy as np
import pandas as pd
from lab.config import load_data_config
from lab.data.convert import SCHEMAS, midnight_ms, month_starts, write_parquet
from lab.data.manifest import ManifestEntry, append_entry, file_digest
from test_end_to_end import market
from test_native_integration import SOURCE


def archived_market(root: Path, brackets):
    market(root, brackets, direction=1)
    config_path = root / 'config/data.toml'
    raw_toml = config_path.read_text(encoding='utf-8')
    raw_toml = raw_toml.replace('coins = { BTC = "BTCUSDT", ETH = "ETHUSDT" }', 'coins = { BTC = "BTCUSDT" }')
    if '[hyblock]' not in raw_toml:
        raw_toml = raw_toml + '\n[hyblock]\ncoins = { BTC = "BTCUSDT" }\n'
    config_path.write_text(raw_toml, encoding='utf-8')
    (root / 'config/universe.toml').write_text('selected_on = "2026-11-30"\nsymbols = ["BTCUSDT"]\n', encoding='utf-8')
    config = load_data_config(root)
    times = np.arange(midnight_ms(config.window_start), midnight_ms(config.window_end + timedelta(days=1)), 3600000)
    raw = pd.DataFrame({
        'ts': times, 'available_ts': times + 60000, 'exchange': 'fixture', 'variant': 'all',
        'long_liquidation': np.resize([1.0, 3.0, 2.0, 4.0], len(times)),
        'short_liquidation': np.resize([0.5, 1.0, 0.5, 1.0], len(times)),
        'long_count': 1.0,
        'short_count': 0.0,
    }).astype(SCHEMAS['hb_liquidation'])
    labels = pd.to_datetime(raw.ts, unit='ms', utc=True).dt.strftime('%Y-%m')
    paths = paths_for(root)
    for month in month_starts(config.window_start, config.window_end):
        name = month.strftime('%Y-%m')
        frame = raw.loc[labels == name]
        locked = month >= config.holdout_start
        base = paths.locked_dir if locked else paths.data_dir
        path = base / 'parquet/hb_liquidation/BTCUSDT' / f'{name}.parquet'
        write_parquet(frame, path)
        append_entry(paths.data_dir / 'manifest.jsonl', ManifestEntry(
            dataset='hb_liquidation', symbol='BTCUSDT', month=name, zone_dir='locked' if locked else 'data',
            path=str(path), rows=len(frame), first_ts=int(frame.ts.min()), last_ts=int(frame.ts.max()),
            sources=['synthetic'], missing_days=[], checksum_ok=True, parquet_sha256=file_digest(path), written_at=utcnow(),
        ))
from test_native_pipeline import NativeTransport, no_candidate, proposal, system, tick


DET_SOURCE = (
    'import math\n'
    'import numpy as np\n'
    'import pandas as pd\n'
    'from lab.harness.api import on_bars\n'
    'TIMEFRAME = "1h"\n'
    'DATASETS = ["hb_liquidation"]\n'
    'SYMBOLS = ["BTCUSDT"]\n'
    'ANN = math.sqrt(8760.0)\n'
    'TAGS = frozenset({"p01", "p02"})\n'
    'ANCHOR = int(pd.Timestamp("2025-01-01", tz="UTC").value // 1000000)\n'
    'def target_weights(ctx, params):\n'
    '    liq = on_bars(ctx, ctx.hyblock("hb_liquidation"), "long_liquidation")\n'
    '    return (liq.fillna(0) > params["threshold"]).astype(float) * 0.1\n'
)

LEAKY_SOURCE = (
    'import pandas as pd\n'
    'from lab.harness.api import on_bars\n'
    'TIMEFRAME = "1h"\n'
    'DATASETS = ["hb_liquidation"]\n'
    'SYMBOLS = ["BTCUSDT"]\n'
    'def target_weights(ctx, params):\n'
    '    liq = on_bars(ctx, ctx.hyblock("hb_liquidation"), "long_liquidation")\n'
    '    future_peak = float(ctx.close.to_numpy().max())\n'
    '    return (liq.fillna(0) > 0).astype(float) * (ctx.close / (future_peak + 1.0)) * 0.1\n'
)


def _enable_p4a(root: Path, value: bool = True) -> None:
    path = root / "config/native.toml"
    text = path.read_text(encoding="utf-8")
    flag = "true" if value else "false"
    if "verify_backtest_enabled =" in text:
        lines = [f"verify_backtest_enabled = {flag}" if line.strip().startswith("verify_backtest_enabled =") else line
                 for line in text.splitlines()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        path.write_text(text.replace("[runtime]\n", f"[runtime]\nverify_backtest_enabled = {flag}\n", 1), encoding="utf-8")


def _prepare_candidate(root: Path, draft, spec: Spec, source: str) -> str:
    card = register_hypothesis(root, draft)
    hid = card.id
    protocol = EvidenceProtocol(
        observation="exposure_block",
        block_days=5,
        research_min=20,
        validation_min=10,
        holdout_min=10,
        family_alpha=0.05,
        eligible_variants=["p01", "p02"],
        rationale="Deterministic P4A equivalence test evidence protocol.",
    )
    reg_spec = Spec.model_validate(spec.model_dump() | {
        "hypothesis_id": hid,
        "version": 1,
        "data_inputs": ["hb_liquidation"],
        "symbols": ["BTCUSDT"],
        "timeframe": "1h",
        "leverage": 1.0,
        "parameters": [{"name": "threshold", "values": [1.0, 2.0]}],
        "evidence_protocol": protocol.model_dump(),
    })
    add_spec(root, reg_spec)
    paths = paths_for(root)
    src_path = paths.hypothesis_dir(hid) / "strategy_v1.py"
    atomic_write_text(src_path, source)
    note = ImplementationNote(
        hypothesis_id=hid,
        spec_version=1,
        created=utcnow(),
        files=[src_path.relative_to(root).as_posix()],
        assumptions=[],
        deviations=[],
        data_anomalies=[],
        tests=["P4A test fixture"],
    )
    atomic_write_json(paths.impl_note_path(hid, 1), note)
    return hid


@pytest.mark.parametrize("bad_source", [
    'import numpy as np\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\nSIGN = float(np.random.choice([-1.0, 1.0]))\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0 * SIGN\n',
    'from numpy.random import default_rng\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\nSIGN = float(pd.Series([-1.0, 1.0]).sample(n=1).iloc[0])\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0 * SIGN\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    s = pd.Series([0.0, 1.0]).sample(n=1).iloc[0]\n    return ctx.close * 0.0 * s\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\nCOUNTER = 0\ndef target_weights(ctx, params):\n    global COUNTER\n    COUNTER += 1\n    ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\nSTATE = []\ndef target_weights(ctx, params):\n    STATE.append(1)\n    ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef target_weights(ctx, params, cache=[]):\n    ctx.hyblock("hb_liquidation")\n    return ctx.close * 0.0\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    s = set(["a", "b"])\n    for x in s:\n        pass\n    return ctx.close * 0.0\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    t = pd.Timestamp.now()\n    return ctx.close * 0.0\n',
    'import pandas as pd\nTIMEFRAME = "1h"\nDATASETS = ["hb_liquidation"]\nSYMBOLS = ["BTCUSDT"]\ndef target_weights(ctx, params):\n    ctx.hyblock("hb_liquidation")\n    h = hash("abc")\n    return ctx.close * 0.0\n',
])
def test_p4a_eligibility_rejects_all_nondeterministic_and_stateful_patterns(system, spec, bad_source):
    test_spec = Spec.model_validate(spec.model_dump() | {"data_inputs": ["hb_liquidation"]})
    eligible, reasons = p4a_eligibility(system, test_spec, bad_source, historical=True)
    assert eligible is False
    assert reasons


def test_p4a_eligibility_accepts_deterministic_source_with_pure_math_and_timestamp(system, spec):
    test_spec = Spec.model_validate(spec.model_dump() | {"data_inputs": ["hb_liquidation"]})
    eligible, reasons = p4a_eligibility(system, test_spec, DET_SOURCE, historical=True)
    assert eligible is True, reasons


def test_verify_and_backtest_matches_legacy_two_step_and_preserves_call_order(tmp_path, system, brackets, draft, spec, monkeypatch):
    import shutil
    root_a = tmp_path / "repo_legacy"
    root_b = tmp_path / "repo_p4a"
    shutil.copytree(system, root_a)
    shutil.copytree(system, root_b)
    for root in (root_a, root_b):
        cfg = root / "config/native.toml"
        text = cfg.read_text(encoding="utf-8")
        lines = []
        for line in text.splitlines():
            name = line.partition("=")[0].strip()
            if name == "data_dir":
                lines.append(f'data_dir = "{root / "data"}"')
            elif name == "locked_dir":
                lines.append(f'locked_dir = "{root / "locked"}"')
            else:
                lines.append(line)
        cfg.write_text("\n".join(lines) + "\n", encoding="utf-8")
        archived_market(root, brackets)

    hid_a = _prepare_candidate(root_a, draft, spec, DET_SOURCE)
    hid_b = _prepare_candidate(root_b, draft, spec, DET_SOURCE)

    with pytest.raises(ValueError, match="must be in status implemented"):
        runner.run_backtest(root_a, hid_a)

    calls_a = []
    calls_b = []
    orig_import = runner._import_strategy

    def wrap_import(tracker):
        def _wrapped(path, source=None):
            mod = orig_import(path, source)
            orig_tw = mod.target_weights
            def counted(ctx, params):
                tracker.append((len(ctx.index), params.get("threshold")))
                return orig_tw(ctx, params)
            mod.target_weights = counted
            return mod
        return _wrapped

    monkeypatch.setattr(runner, "_import_strategy", wrap_import(calls_a))
    leak_a = worker.execute(root_a, "leakcheck", hid_a)
    assert leak_a["ok"] is True
    assert load_card(root_a, hid_a).status == "spec_ready"
    transition(root_a, hid_a, "implemented", "Trusted native leakcheck passed", "developer")
    bt_a = worker.execute(root_a, "backtest", hid_a)
    assert bt_a["ok"] is True

    monkeypatch.setattr(runner, "_import_strategy", wrap_import(calls_b))
    p4a = worker.execute(root_b, "verify_backtest", hid_b)
    assert p4a["ok"] is True

    assert load_card(root_a, hid_a).status == load_card(root_b, hid_b).status
    res_a = sorted(
        (ResultCard.model_validate(read_json(p)) for p in paths_for(root_a).results_dir(hid_a).glob("RC-*.json")),
        key=lambda r: r.variant_id,
    )
    res_b = sorted(
        (ResultCard.model_validate(read_json(p)) for p in paths_for(root_b).results_dir(hid_b).glob("RC-*.json")),
        key=lambda r: r.variant_id,
    )
    assert len(res_a) == len(res_b) == 2
    for item_a, item_b in zip(res_a, res_b, strict=True):
        assert item_a.variant_id == item_b.variant_id
        assert item_a.candidate_id == item_b.candidate_id
        assert item_a.research == item_b.research
        assert item_a.validation == item_b.validation
        assert item_a.combined == item_b.combined
        assert item_a.stress == item_b.stress
        assert item_a.gate == item_b.gate

    assert len(calls_b) < len(calls_a)
    assert len(calls_b) >= 16


def test_verify_and_backtest_violation_keeps_spec_ready_and_writes_leak_file(system, brackets, draft, spec):
    archived_market(system, brackets)
    hid = _prepare_candidate(system, draft, spec, LEAKY_SOURCE)
    out = worker.execute(system, "verify_backtest", hid)
    assert out["ok"] is False
    assert out["exit_code"] == 2
    assert len(out["violations"]["truncation"]) == 10
    assert load_card(system, hid).status == "spec_ready"
    assert (paths_for(system).hypothesis_dir(hid) / "leak_v1.json").is_file()
    assert not read_jsonl(paths_for(system).ledger)


def test_verify_backtest_refuses_ineligible_source_in_worker_and_planner_falls_back(system, card_data, spec):
    _enable_p4a(system, True)
    ineligible_source = (
        'import numpy as np\n'
        'import pandas as pd\n'
        'TIMEFRAME = "1h"\n'
        'DATASETS = ["hb_liquidation"]\n'
        'SYMBOLS = ["BTCUSDT"]\n'
        'def target_weights(ctx, params):\n'
        '    rows = ctx.hyblock("hb_liquidation")\n'
        '    _ = np.random.default_rng(0)\n'
        '    return ctx.close * 0.0\n'
    )
    candidate = proposal(card_data, spec)
    seen_actions = []

    class RecordingWorkers:
        def __init__(self, root):
            self.root = root
            self.done = set()

        def reconcile(self):
            return None

        def request(self, action, hid, identity):
            seen_actions.append(action)
            key = f"{action}:{hid}:{identity}"
            if action == "backtest" and load_card(self.root, hid).status == "implemented":
                transition(self.root, hid, "gate_failed", "Done.", "harness")
            return {"ok": True, "operation_id": key, "handled": key in self.done}

        def handled(self, key):
            self.done.add(key)

        def status(self):
            return []

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Candidate spec is valid and ready for deterministic implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": ineligible_source}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest review finished cleanly."}
        raise AssertionError(payload["kind"])

    broker = Broker(system, transport=NativeTransport(system, respond), workers=RecordingWorkers(system))
    tick(broker, 14)
    assert "leakcheck" in seen_actions
    assert "verify_backtest" not in seen_actions

    with pytest.raises(ValueError, match="not eligible"):
        worker.execute(system, "verify_backtest", "H-0001")


def test_planner_routes_eligible_source_to_verify_backtest_when_enabled(system, card_data, spec):
    _enable_p4a(system, True)
    candidate = proposal(card_data, spec)
    seen_actions = []

    class RecordingWorkers:
        def __init__(self, root):
            self.root = root
            self.done = set()

        def reconcile(self):
            return None

        def request(self, action, hid, identity):
            seen_actions.append((action, identity))
            key = f"{action}:{hid}:{identity}"
            if action == "verify_backtest" and load_card(self.root, hid).status == "spec_ready":
                transition(self.root, hid, "implemented", "Trusted native leakcheck passed", "developer")
                transition(self.root, hid, "gate_failed", "Synthetic backtest finished", "harness")
            return {"ok": True, "operation_id": key, "handled": key in self.done}

        def handled(self, key):
            self.done.add(key)

        def status(self):
            return []

    def respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Candidate spec is valid and ready for deterministic implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": DET_SOURCE}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest review finished cleanly."}
        raise AssertionError(payload["kind"])

    broker = Broker(system, transport=NativeTransport(system, respond), workers=RecordingWorkers(system))
    tick(broker, 14)
    assert any(action == "verify_backtest" and ident.get("p4a_contract") == P4A_CONTRACT_VERSION for action, ident in seen_actions)
    assert not any(action == "leakcheck" for action, _ in seen_actions)


def test_verify_backtest_crash_recovery_resumes_from_implemented(system, brackets, draft, spec, monkeypatch):
    archived_market(system, brackets)
    hid = _prepare_candidate(system, draft, spec, DET_SOURCE)
    real_record = runner._record_variant
    recorded = []

    def crash_on_second(*args, **kwargs):
        if len(recorded) == 1:
            raise RuntimeError("simulated worker crash mid-backtest")
        result = real_record(*args, **kwargs)
        recorded.append(result)
        return result

    monkeypatch.setattr(runner, "_record_variant", crash_on_second)
    with pytest.raises(RuntimeError, match="simulated worker crash"):
        worker.execute(system, "verify_backtest", hid)
    assert load_card(system, hid).status == "implemented"
    assert len(list(paths_for(system).results_dir(hid).glob("RC-*.json"))) == 1

    monkeypatch.setattr(runner, "_record_variant", real_record)
    resumed = worker.execute(system, "verify_backtest", hid)
    assert resumed["ok"] is True
    assert load_card(system, hid).status in {"gate_passed", "gate_failed"}
    assert len(list(paths_for(system).results_dir(hid).glob("RC-*.json"))) == 2


def test_invalid_verify_backtest_setting_raises(system):
    path = system / "config/native.toml"
    lines = [line for line in path.read_text(encoding="utf-8").splitlines()
             if not line.strip().startswith("verify_backtest_enabled =")]
    path.write_text("\n".join(lines).replace("[runtime]\n", '[runtime]\nverify_backtest_enabled = "yes"\n', 1) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="verify_backtest_enabled"):
        verify_backtest_enabled(system)
