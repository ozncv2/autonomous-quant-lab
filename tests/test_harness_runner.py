from dataclasses import replace
from pathlib import Path
import shutil

import pandas as pd
import pytest

from lab.cli import main
from lab.data.load import zone_range
from lab.data.manifest import ManifestEntry, append_entry, read_latest
from lab.harness import runner
from lab.harness.leak import static_check
from lab.paths import paths_for
from lab.registry import add_spec, load_card, register_hypothesis, transition
from lab.schemas import Event, ImplementationNote, Parameter, ResultCard, RunRecord
from lab.store import atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow


TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "strategy.example.py"
ZERO = ('TIMEFRAME="1h"\nDATASETS=[]\nSYMBOLS=None\n'
        'def target_weights(ctx, params):\n    return ctx.close * 0\n')
CONSTANT = ('TIMEFRAME="1h"\n'
            'def target_weights(ctx, params):\n    return ctx.close * 0 + params["weight"]\n')
RANDOM = ('import numpy as np\nimport pandas as pd\nTIMEFRAME="1h"\n'
          'def target_weights(ctx, params):\n'
          '    values = np.random.default_rng(123).choice([-0.1, 0.1], size=ctx.close.shape)\n'
          '    return pd.DataFrame(values, index=ctx.index, columns=ctx.symbols)\n')
ORACLE = ('import numpy as np\nimport pandas as pd\nTIMEFRAME="1h"\n'
          'def target_weights(ctx, params):\n    shift = -1\n'
          '    future = np.roll(ctx.close.to_numpy(), shift, axis=0)\n'
          '    return pd.DataFrame(np.sign(future - ctx.close.to_numpy()) * 0.1, '
          'index=ctx.index, columns=ctx.symbols)\n')


def implemented(root, draft, spec, source=ZERO, parameters=None):
    card = register_hypothesis(root, draft)
    spec = spec.model_copy(update={"hypothesis_id": card.id, "parameters": parameters or []})
    add_spec(root, spec)
    paths = paths_for(root)
    (paths.hypothesis_dir(card.id) / "strategy_v1.py").write_text(source, encoding="utf-8")
    atomic_write_json(paths.impl_note_path(card.id, 1), ImplementationNote(
        hypothesis_id=card.id, spec_version=1, created=utcnow(), files=["strategy_v1.py"],
    ))
    transition(root, card.id, "implemented", "Synthetic implementation ready", "developer")
    return card.id


def state_files(root):
    paths = paths_for(root)
    return {str(path.relative_to(root)): path.read_bytes()
            for base in (paths.research, paths.state, paths.data_dir / "runs")
            for path in base.rglob("*") if path.is_file()}


def test_grid_end_to_end_persists_records_returns_and_stress_without_holdout(
    harness_root, draft, spec, gate_profile, monkeypatch, capsys,
):
    root = harness_root
    profile = replace(gate_profile, research_net_return_min=-1.0)
    monkeypatch.setattr(runner, "load_gate_profile", lambda root, name: profile)
    parameters = [Parameter(name="threshold", values=[0.00005, 0.0001]),
                  Parameter(name="leverage_per_symbol", values=[0.1, 0.2])]
    hid = implemented(root, draft, spec, TEMPLATE.read_text(encoding="utf-8"), parameters)
    calls = []
    loader = runner.load
    simulator = runner.simulate
    simulations = []
    def guarded_load(*args, **kwargs):
        calls.append((args, kwargs))
        assert kwargs["allow_holdout"] is False
        assert args[4] < zone_range(root, "holdout")[0]
        return loader(*args, **kwargs)
    def tracked_simulate(*args, **kwargs):
        result = simulator(*args, **kwargs)
        simulations.append((kwargs, result))
        return result
    monkeypatch.setattr(runner, "load", guarded_load)
    monkeypatch.setattr(runner, "simulate", tracked_simulate)
    before = state_files(root)
    assert runner.leakcheck(root, hid).exit_code == 0
    assert state_files(root) == before
    outcome = runner.run_backtest(root, hid)
    assert outcome.exit_code == 0 and outcome.errors == {} and len(outcome.results) == 4
    paths = paths_for(root)
    rows = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
    assert len(rows) == 8 and [row.trial_number for row in rows] == [1, 1, 2, 2, 3, 3, 4, 4]
    assert [row.run_id for row in rows] == [f"R-{i:06d}" for i in range(1, 9)]
    assert [row.variant_id for row in rows] == ["p01", "p01", "p02", "p02", "p03", "p03", "p04", "p04"]
    assert [row.params for row in rows[::2]] == [
        {"threshold": threshold, "leverage_per_symbol": leverage}
        for threshold in [0.00005, 0.0001] for leverage in [0.1, 0.2]
    ]
    assert all(row.status == "ok" and len(row.harness_hash) == len(row.data_snapshot) == 16 for row in rows)
    # Stress runs are measured on the validation zone, so only validation rows carry them.
    assert all((row.stress is None) == (row.zone == "research") for row in rows)
    assert len({row.harness_hash for row in rows}) == len({row.data_snapshot for row in rows}) == 1
    cards = [ResultCard.model_validate(read_json(path)) for path in sorted(paths.results_dir(hid).glob("*.json"))]
    assert len(cards) == 4 and cards[0].deflated_sharpe is None
    assert all(card.deflated_sharpe is not None for card in cards[1:])
    assert [card.trials_at_time for card in cards] == [1, 2, 3, 4]
    bounds = zone_range(root, "validation")
    from lab.harness.metrics import zone_metrics

    # One research simulation and three full-window scenarios per variant.
    assert len(simulations) == 16
    for i, card in enumerate(cards):
        assert card.stress.cost_stress_net_return == pytest.approx(zone_metrics(simulations[i * 4 + 2][1], *bounds).net_return)
        assert card.stress.delay_net_return == pytest.approx(zone_metrics(simulations[i * 4 + 3][1], *bounds).net_return)
        assert rows[i * 2].returns_path == rows[i * 2 + 1].returns_path
        returns = pd.read_parquet(rows[i * 2].returns_path)
        assert list(returns.columns) == ["date", "zone", "ret"] and len(returns) == 69
        assert set(returns.zone) == {"research", "validation"}
        assert returns.date.max() < pd.Timestamp("2026-07-01", tz="UTC")
    assert load_card(root, hid).status == ("gate_passed" if any(card.gate.passed for card in cards) else "gate_failed")
    events = [Event.model_validate(row) for row in read_jsonl(paths.events)]
    assert [event.type for event in events[-2:]] == ["harness_run", "gate_run"]
    assert paths.status.is_file()
    assert {args[1] for args, _ in calls} == {"klines_1m", "mark_1m", "funding"}
    output = capsys.readouterr().out
    assert all(text in output for text in ("p01", "p04", "Sharpe", "gate", "0 screened out"))


@pytest.mark.parametrize("weights,floor", [
    ([0.0], 0.0), ([0.1, 0.2], 0.05),
], ids=["at-threshold", "mixed-grid"])
def test_research_screen_skips_validation_and_stress(
    data_root, draft, spec, gate_profile, bars_factory, brackets, monkeypatch, capsys, weights, floor,
):
    root = data_root
    spec = spec.model_copy(update={"symbols": ["BTCUSDT"]})
    hid = implemented(root, draft, spec, CONSTANT, [Parameter(name="weight", values=weights)])
    path = paths_for(root).data_dir / runner.load_system_config(root).trading.brackets_file
    atomic_write_json(path, {"symbols": [{"symbol": "BTCUSDT", "riskBrackets": brackets["BTCUSDT"]}]})
    research = zone_range(root, "research")
    validation = zone_range(root, "validation")
    bars = bars_factory(list(range(100, 172)), start=research[0])
    profile = replace(gate_profile, research_net_return_min=floor)
    monkeypatch.setattr(runner, "load_gate_profile", lambda root, name: profile)
    monkeypatch.setattr(runner, "_context", lambda root, spec, strategy: (
        bars, ["klines_1m", "mark_1m", "funding"],
    ))
    simulator, zone_metrics = runner.simulate, runner.zone_metrics
    simulation_calls, metric_calls = [], []

    def track_simulate(*args, **kwargs):
        simulation_calls.append(kwargs)
        return simulator(*args, **kwargs)

    def track_metrics(simulation, *bounds):
        metric_calls.append(bounds)
        return zone_metrics(simulation, *bounds)

    monkeypatch.setattr(runner, "simulate", track_simulate)
    monkeypatch.setattr(runner, "zone_metrics", track_metrics)
    outcome = runner.run_backtest(root, hid)
    assert outcome.exit_code == 0 and outcome.errors == {}
    assert len(outcome.results) == len(weights) and load_card(root, hid).status == "gate_failed"

    screened = outcome.results[0]
    assert screened.research.net_return <= floor
    assert screened.validation is screened.stress is screened.deflated_sharpe is None
    assert not screened.gate.passed and screened.gate.failed == ["research_net_return"]
    failed, *skipped = screened.gate.checks
    assert failed.passed is False and failed.threshold == floor and failed.value == screened.research.net_return
    assert len(skipped) == 9 and all(check.passed is None and check.value is None for check in skipped)
    assert screened.run_ids == ["R-000001"] and screened.trials_at_time == 1

    paths = paths_for(root)
    saved = read_json(paths.results_dir(hid) / f"{screened.result_id}.json")
    assert saved.keys().isdisjoint({"validation", "stress", "deflated_sharpe"})
    assert ResultCard.model_validate(saved) == screened
    rows = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
    assert rows[0].zone == "research" and rows[0].stress is None and rows[0].metrics == screened.research
    assert set(pd.read_parquet(rows[0].returns_path).zone) == {"research"}

    if len(weights) == 1:
        assert len(rows) == 1 and simulation_calls == [{}] and metric_calls == [research]
    else:
        measured = outcome.results[1]
        assert measured.research.net_return > floor
        assert measured.validation is not None and measured.stress is not None
        assert measured.run_ids == ["R-000002", "R-000003"] and measured.trials_at_time == 2
        assert [row.zone for row in rows] == ["research", "research", "validation"]
        assert [row.trial_number for row in rows] == [1, 2, 2]
        assert simulation_calls == [
            {}, {}, {}, {"cost_multiplier": profile.cost_stress_multiplier}, {"extra_delay": profile.delay_bars},
        ]
        assert metric_calls == [research, research, validation, validation, validation]
    events = read_jsonl(paths.events)
    assert "1 screened out" in events[-2]["message"]
    assert f"Best variant p{len(weights):02d}" in events[-1]["message"]
    output = capsys.readouterr().out
    assert "| - | - | - | - | FAIL (research screen)" in output and "1 screened out" in output


def test_validation_price_change_preserves_every_persisted_research_metric(
    data_root, draft, spec, brackets, monkeypatch,
):
    boundary, _ = zone_range(data_root, "validation")
    hour = 3_600_000
    source = (
        'TIMEFRAME="1h"\nSYMBOLS=["BTCUSDT"]\n'
        'def target_weights(ctx, params):\n'
        '    weights = ctx.close * 0.0\n'
        f'    weights.loc[(ctx.index >= {boundary - 2 * hour}) & (ctx.index <= {boundary})] = 0.5\n'
        '    return weights\n'
    )
    research, validation = [], []
    for name, future_price in (("up", 120.0), ("down", 80.0)):
        root = data_root / name
        shutil.copytree(data_root / "config", root / "config")
        local_market = root / "market"
        monkeypatch.setenv("LAB_DATA_DIR", str(local_market))
        atomic_write_json(local_market / "meta/brackets_2026-11-16.json", {
            "symbols": [{"symbol": "BTCUSDT", "riskBrackets": brackets["BTCUSDT"]}],
        })
        # Last research interval is long from 100 to 101. Only subsequent validation opens differ.
        for month, offset, opens in (("2026-05", -2, [100.0, 100.0]),
                                     ("2026-06", 0, [101.0, future_price, future_price])):
            times = [boundary + (offset + i) * hour for i in range(len(opens))]
            frame = pd.DataFrame({"ts": times, **{field: opens for field in ("open", "low", "high", "close")},
                                  **{field: 1.0 for field in ("volume", "quote_volume", "taker_buy_volume",
                                                              "taker_buy_quote_volume")}, "trades": 1})
            path = local_market / "parquet/klines_1m/BTCUSDT" / f"{month}.parquet"
            path.parent.mkdir(parents=True, exist_ok=True)
            frame.to_parquet(path, index=False)
            append_entry(local_market / "manifest.jsonl", ManifestEntry(
                dataset="klines_1m", symbol="BTCUSDT", month=month, zone_dir="data", path=str(path),
                rows=len(frame), first_ts=times[0], last_ts=times[-1], checksum_ok=True,
                missing_days=[], sources=["synthetic"], written_at=utcnow(),
            ))
        hid = implemented(root, draft, spec, source)
        outcome = runner.run_backtest(root, hid)
        assert outcome.exit_code == 0 and not outcome.errors
        paths = paths_for(root)
        card = read_json(paths.results_dir(hid) / "RC-0001.json")
        rows = read_jsonl(paths.ledger)
        assert rows[0]["metrics"] == card["research"] and rows[1]["metrics"] == card["validation"]
        research.append(card["research"])
        validation.append(card["validation"])

    assert research[0] == research[1]
    assert research[0]["trades"] == 1 and research[0]["closed_trades"] == 0
    assert research[0]["win_rate"] is research[0]["profit_factor"] is None
    assert [metrics["closed_trades"] for metrics in validation] == [1, 1]
    assert [metrics["win_rate"] for metrics in validation] == [1.0, 0.0]


def test_funding_is_settled_even_when_the_strategy_does_not_declare_it(harness_root, draft, spec, monkeypatch):
    hid = implemented(harness_root, draft, spec, ZERO)  # ZERO declares DATASETS=[]
    built = []
    builder = runner.build_bars
    def tracked(*args, **kwargs):
        built.append(builder(*args, **kwargs))
        return built[-1]
    monkeypatch.setattr(runner, "build_bars", tracked)
    assert runner.leakcheck(harness_root, hid).exit_code == 0
    assert not built[0].funding.empty
    with pytest.raises(AttributeError, match="funding_rate requires"):
        built[0].ctx.funding_rate


@pytest.mark.parametrize("source,expected", [(ZERO, "zero"), (RANDOM, "random"), (ORACLE, "oracle")])
def test_known_bad_strategies_end_to_end(harness_root, draft, spec, source, expected):
    root = harness_root
    assert static_check(source) == []
    hid = implemented(root, draft, spec, source)
    outcome = runner.run_backtest(root, hid)
    paths = paths_for(root)
    if expected == "oracle":
        assert outcome.exit_code == 2 and outcome.violations["truncation"]
        assert load_card(root, hid).status == "spec_ready"
        assert read_jsonl(paths.ledger) == []
        assert list(paths.results_dir(hid).glob("*.json")) == []
        assert read_json(paths.hypothesis_dir(hid) / "leak_v1.json")["truncation"]
    else:
        assert outcome.exit_code == 0 and outcome.errors == {}
        assert load_card(root, hid).status == "gate_failed"
        assert not outcome.results[0].gate.passed
        if expected == "zero":
            result = outcome.results[0]
            assert result.research.trades == 0 and result.validation is None
            assert result.gate.failed == ["research_net_return"]


def test_static_failure_cli_and_read_only_leakcheck(data_root, draft, spec, monkeypatch, capsys):
    root = data_root
    hid = implemented(root, draft, spec, ZERO + "import os\n")
    monkeypatch.chdir(root)
    def no_load(*args, **kwargs):
        pytest.fail("Static rejection must happen before data loading")
    monkeypatch.setattr(runner, "load", no_load)
    before = state_files(root)
    assert main(["leakcheck", hid]) == 2
    assert state_files(root) == before and load_card(root, hid).status == "implemented"
    assert main(["backtest", hid]) == 2
    paths = paths_for(root)
    assert load_card(root, hid).status == "spec_ready" and read_jsonl(paths.ledger) == []
    report = read_json(paths.hypothesis_dir(hid) / "leak_v1.json")
    assert report["static"] and report["truncation"] == []
    events = [Event.model_validate(row) for row in read_jsonl(paths.events)]
    assert events[-1].type == "harness_run" and "static check failed:" in events[-1].message
    assert "Import is not allowed" in capsys.readouterr().out


def test_leakcheck_oracle_is_read_only(harness_root, draft, spec):
    hid = implemented(harness_root, draft, spec, ORACLE)
    before = state_files(harness_root)
    outcome = runner.leakcheck(harness_root, hid)
    assert outcome.exit_code == 2 and outcome.violations["truncation"]
    assert state_files(harness_root) == before


def test_leak_checks_run_again_on_cached_bars(harness_root, draft, spec, monkeypatch):
    hid = implemented(harness_root, draft, spec, ZERO)
    assert runner.leakcheck(harness_root, hid).exit_code == 0  # builds and saves the bars
    path = paths_for(harness_root).hypothesis_dir(hid) / "strategy_v1.py"
    path.write_text(ORACLE + "DATASETS=[]\nSYMBOLS=None\n", encoding="utf-8")
    def no_load(*args, **kwargs):
        pytest.fail("The second check must take its bars from the cache")
    monkeypatch.setattr(runner, "load", no_load)
    outcome = runner.leakcheck(harness_root, hid)
    assert outcome.exit_code == 2 and outcome.violations["truncation"]


@pytest.mark.parametrize("body,expected", [
    ("return ctx.close * 0 + 100", "exceeds spec.leverage"),
    ("raise RuntimeError('synthetic crash')", "full context raised RuntimeError"),
])
def test_invalid_weights_and_crashes_go_back_to_developer_without_trials(
    harness_root, draft, spec, body, expected,
):
    source = 'TIMEFRAME="1h"\ndef target_weights(ctx, params):\n    ' + body + '\n'
    hid = implemented(harness_root, draft, spec, source)
    outcome = runner.run_backtest(harness_root, hid)
    assert outcome.exit_code == 2 and expected in outcome.violations["runtime"][0]
    assert read_jsonl(paths_for(harness_root).ledger) == []
    assert load_card(harness_root, hid).status == "spec_ready"
    report = read_json(paths_for(harness_root).hypothesis_dir(hid) / "leak_v1.json")
    assert expected in report["runtime"][0]


def test_leakcheck_runs_in_spec_ready_and_reports_crashes(harness_root, draft, spec):
    source = 'TIMEFRAME="1h"\ndef target_weights(ctx, params):\n    raise RuntimeError("boom")\n'
    hid = implemented(harness_root, draft, spec, source)
    transition(harness_root, hid, "spec_ready", "test: back to developer", "cli")
    before = state_files(harness_root)
    outcome = runner.leakcheck(harness_root, hid)
    assert outcome.exit_code == 2
    assert "full context raised RuntimeError: boom" in outcome.violations["runtime"][0]
    assert state_files(harness_root) == before


def test_backtest_still_requires_implemented(harness_root, draft, spec):
    hid = implemented(harness_root, draft, spec, ZERO)
    transition(harness_root, hid, "spec_ready", "test: back to developer", "cli")
    with pytest.raises(ValueError, match="must be in status implemented"):
        runner.run_backtest(harness_root, hid)


def test_every_grid_variant_gets_truncation_checks(harness_root, draft, spec, monkeypatch):
    hid = implemented(harness_root, draft, spec, ZERO, [Parameter(name="p", values=[1, 2, 3])])
    calls = []
    def check(strategy, ctx, params, fractions):
        calls.append(params["p"])
        return []
    monkeypatch.setattr(runner, "truncation_check", check)
    assert runner.leakcheck(harness_root, hid).exit_code == 0
    assert calls == [1, 2, 3] and read_jsonl(paths_for(harness_root).ledger) == []


def test_cli_rejects_wrong_status_or_mismatched_implementation(data_root, draft, spec, monkeypatch, capsys):
    monkeypatch.chdir(data_root)
    card = register_hypothesis(data_root, draft)
    assert main(["backtest", card.id]) == 1
    assert main(["leakcheck", card.id]) == 1
    add_spec(data_root, spec.model_copy(update={"hypothesis_id": card.id, "parameters": []}))
    paths = paths_for(data_root)
    atomic_write_json(paths.impl_note_path(card.id, 1), ImplementationNote(
        hypothesis_id=card.id, spec_version=2, created=utcnow(), files=["strategy_v1.py"],
    ))
    transition(data_root, card.id, "implemented", "Synthetic implementation ready", "developer")
    assert main(["backtest", card.id]) == 1
    assert "does not match" in capsys.readouterr().err


def test_data_snapshot_uses_latest_selected_open_months(harness_root):
    paths = paths_for(harness_root)
    manifest = paths.data_dir / "manifest.jsonl"
    first = runner.data_snapshot(harness_root, ["klines_1m"], ["BTCUSDT"])
    with_holdout = runner.data_snapshot(harness_root, ["klines_1m"], ["BTCUSDT"], allow_holdout=True)
    latest = read_latest(manifest)
    locked = latest[("klines_1m", "BTCUSDT", "2026-07")]
    append_entry(manifest, locked.model_copy(update={"rows": 9999}))
    unused = latest[("mark_1m", "BTCUSDT", "2026-05")]
    append_entry(manifest, unused.model_copy(update={"rows": 9999}))
    assert runner.data_snapshot(harness_root, ["klines_1m"], ["BTCUSDT"]) == first
    assert runner.data_snapshot(harness_root, ["klines_1m"], ["BTCUSDT"], allow_holdout=True) != with_holdout
    used = latest[("klines_1m", "BTCUSDT", "2026-05")]
    append_entry(manifest, used.model_copy(update={"rows": used.rows + 1}))
    assert runner.data_snapshot(harness_root, ["klines_1m"], ["BTCUSDT"]) != first
