from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pandas as pd
import pytest

from lab.config import load_gate_profile, load_holdout_thresholds
from lab.evidence import check_holdout_window, historical_test_count
from lab.gate import evaluate
from lab.harness import candidate, holdout, runner
from lab.harness.metrics import zone_metrics
from lab.harness.simulate import simulate
from lab.paths import paths_for
from lab.policy import EvaluationPolicy, load_evaluation_policy
from lab.records import audit
from lab.registry import SpecRejected, add_spec, load_card, register_hypothesis, transition
from lab.schemas import EvidenceProtocol, ImplementationNote, Metrics, Parameter, ResultCard, RunRecord, StressMetrics
from lab.store import atomic_write_json, read_json, read_jsonl
from lab.timeutil import utcnow
from test_end_to_end import market, STRATEGY


HISTORICAL = EvaluationPolicy("retrospective_archive", "practical_historical_v1", 0.25, 1.0)


def protocol():
    return EvidenceProtocol(
        eligible_variants=["p01"], observation="episode", block_days=30,
        research_min=100000, validation_min=100000, holdout_min=100000,
        family_alpha=1e-12, rationale="Sparse historical blocks are warnings for this practical policy.",
    )


def positive(**changes):
    return Metrics(net_return=0.01, sharpe=0.1, max_drawdown=0.1,
                   max_gross_exposure=0.9, trades=1).model_copy(update=changes)


@pytest.fixture
def native_candidate(data_root, native_root, draft, spec, brackets):
    root = data_root
    paths = paths_for(root)
    initialized = False

    def create(direction=1, weight=0.27, *, prepare_only=False, weights=None):
        nonlocal initialized
        if not initialized:
            market(root, brackets, direction)
            (root / "config" / "universe.toml").write_text(
                'selected_on = "2026-11-30"\nsymbols = ["BTCUSDT"]\n', encoding="utf-8",
            )
            initialized = True
        card = register_hypothesis(root, draft.model_copy(update={
            "novelty_note": "A separately registered synthetic fixture checks repeated historical evaluation.",
        }))
        current = spec.model_copy(update={
            "hypothesis_id": card.id, "symbols": ["BTCUSDT"], "data_inputs": ["klines_1m"],
            "leverage": 1.0, "parameters": [Parameter(name="weight", values=weights or [weight])],
            "evidence_protocol": protocol(),
        })
        add_spec(root, current)
        strategy = paths.hypothesis_dir(card.id) / "strategy_v1.py"
        strategy.write_text(STRATEGY, encoding="utf-8")
        atomic_write_json(paths.impl_note_path(card.id, 1), ImplementationNote(
            hypothesis_id=card.id, spec_version=1, created=utcnow(),
            files=[str(strategy.relative_to(root))], tests=["Synthetic fixture"],
        ))
        transition(root, card.id, "implemented", "Synthetic implementation", "developer")
        if prepare_only:
            return root, card.id
        result = runner.run_backtest(root, card.id)
        assert result.exit_code == 0 and load_card(root, card.id).status == "gate_passed"
        assert result.results[0].gate.warnings
        audit(root, card.id, "pass", {"summary": "The deterministic causal implementation is consistent.", "findings": []})
        transition(root, card.id, "holdout_test", "Historical test after frozen audit", "analyst")
        return root, card.id

    return create


def test_policy_is_opt_in_and_invalid_config_fails(tmp_root):
    assert not load_evaluation_policy(tmp_root).historical
    settings = tmp_root / "config" / "native.toml"
    settings.write_text('[evaluation]\nmode = "retrospective_archive"\n')
    with pytest.raises(ValueError, match="evaluation must define"):
        load_evaluation_policy(tmp_root)


def test_native_spec_requires_protocol_and_respects_gross_limit(native_root, draft, spec):
    register_hypothesis(native_root, draft)
    with pytest.raises(SpecRejected, match="evidence protocol"):
        add_spec(native_root, spec)
    with pytest.raises(SpecRejected, match="gross exposure"):
        add_spec(native_root, spec.model_copy(update={"evidence_protocol": protocol(), "leverage": 1.01}))


def test_nonfinite_profit_is_not_a_persistable_historical_measurement(run_record):
    data = run_record.model_dump(mode="json")
    data["evaluation_mode"] = "retrospective_archive"
    data["metrics"]["net_return"] = float("inf")
    data["metrics"]["max_gross_exposure"] = 1.0
    with pytest.raises(ValueError):
        RunRecord.model_validate(data)


def test_practical_gate_keeps_weak_evidence_as_warnings(native_root):
    metric = positive()
    stress = StressMetrics(cost_stress_net_return=-0.5, delay_net_return=-0.25)
    profile = load_gate_profile(native_root)
    verdict = evaluate(metric, metric, stress, profile, "default", protocol(),
                       policy=load_evaluation_policy(native_root), combined=metric)
    assert verdict.passed and not verdict.failed
    assert {"validation_sharpe", "validation_observations", "validation_block_p_value",
            "cost_stress_net_return", "delay_profit_retained"} <= set(verdict.warnings)
    assert all(check.severity == "warning" for check in verdict.checks if not check.passed)
    legacy = evaluate(metric, metric, stress, profile, "default", protocol())
    assert not legacy.passed


@pytest.mark.parametrize("zone,field,value", [
    ("research", "net_return", 0), ("validation", "net_return", -0.1),
    ("research", "max_drawdown", 0.26), ("validation", "max_gross_exposure", 1.01),
    ("combined", "max_drawdown", 0.3), ("research", "net_return", float("nan")),
])
def test_practical_gate_still_enforces_profit_and_risk(native_root, zone, field, value):
    parts = {name: positive() for name in ("research", "validation", "combined")}
    parts[zone] = parts[zone].model_copy(update={field: value})
    verdict = evaluate(parts["research"], parts["validation"], None, load_gate_profile(native_root),
                       "default", protocol(), policy=HISTORICAL, combined=parts["combined"])
    assert not verdict.passed and verdict.failed


def test_missing_combined_risk_is_not_a_pass(native_root):
    metric = positive()
    result = evaluate(metric, metric, None, load_gate_profile(native_root), "default", protocol(), policy=HISTORICAL)
    assert not result.passed and "combined_max_drawdown" in result.failed


def test_full_equity_drawdown_keeps_state_across_splits(bars_factory, trading, brackets, tmp_root):
    bars = bars_factory([100, 100, 200, 150, 120, 160, 170, 180])
    weights = pd.DataFrame(1.0, index=bars.ctx.index, columns=bars.ctx.symbols)
    sim = simulate(bars, weights, brackets, replace(trading, taker_fee=0, slippage_bps=0), 1.0)
    index = bars.ctx.index
    research = zone_metrics(sim, index[0], index[2])
    validation = zone_metrics(sim, index[3], index[4])
    test = zone_metrics(sim, index[5], index[-1])
    combined = zone_metrics(sim, index[0], index[-1])
    assert all(part.net_return > 0 and part.max_drawdown <= 0.25 for part in (research, validation, test))
    assert combined.max_drawdown == pytest.approx(0.4)
    assert not holdout._passes(test, load_holdout_thresholds(tmp_root), protocol(), policy=HISTORICAL,
                               research=research, validation=validation, combined=combined)


def test_historical_window_allows_late_design_and_previously_used_dates(data_root, native_root, run_record, monkeypatch):
    now = datetime(2026, 11, 30, tzinfo=UTC)
    monkeypatch.setattr("lab.evidence.utcnow", lambda: now)
    used = run_record.model_copy(update={
        "zone": "holdout", "period_start": datetime(2026, 7, 1, tzinfo=UTC),
        "period_end": datetime(2026, 7, 2, tzinfo=UTC),
    })
    check_holdout_window(data_root, now, [used])
    with pytest.raises(ValueError, match="gelecekte"):
        check_holdout_window(data_root, now + timedelta(seconds=1), [used])


def test_historical_pipeline_qualifies_without_statistical_veto_and_reuses_result(native_candidate, monkeypatch):
    root, hid = native_candidate()
    paths = paths_for(root)
    assert holdout.run_holdout(root, hid) == "qualified_historical"
    saved = read_json(paths.hypothesis_dir(hid) / "holdout_v1.json")
    assert saved["evaluation_mode"] == "retrospective_archive"
    assert saved["gate_policy"] == "practical_historical_v1"
    assert saved["test_exposure_count"] == historical_test_count(root) == 1
    assert all(saved[name] for name in ("policy_id", "protocol_id", "split_id", "market_release_id"))
    assert {"test_observations", "test_block_p_value"} <= set(saved["warnings"])
    assert all(saved["evaluation_metrics"][zone]["net_return"] > 0 for zone in ("research", "validation", "combined"))
    report = paths.hypothesis_dir(hid) / "qualified_historical.md"
    assert report.is_file() and "historical_only" in report.read_text()
    assert not (paths.hypothesis_dir(hid) / "demoya_hazir.md").exists()
    monkeypatch.setattr(holdout, "_measure", lambda *_: pytest.fail("Repeated historical look"))
    assert holdout.run_holdout(root, hid) == "qualified_historical"
    rows = [row for row in read_jsonl(paths.ledger) if row["zone"] == "holdout"]
    assert len(rows) == 1
    exposures = read_jsonl(paths.state / "test_exposures.jsonl")
    assert [row["status"] for row in exposures] == ["started", "completed"]


def test_another_candidate_can_use_same_historical_test(native_candidate):
    root, first = native_candidate()
    assert holdout.run_holdout(root, first) == "qualified_historical"
    root, second = native_candidate(weight=0.2)
    assert holdout.run_holdout(root, second) == "qualified_historical"
    assert historical_test_count(root) == 2


def test_negative_test_is_rejected_even_with_positive_train_and_validation(native_candidate):
    root, hid = native_candidate(direction=-1)
    assert holdout.run_holdout(root, hid) == "rejected"
    saved = read_json(paths_for(root).hypothesis_dir(hid) / "holdout_v1.json")
    assert saved["metrics"]["net_return"] < 0 and saved["verdict"] == "fail"
    assert historical_test_count(root) == 1


def test_historical_result_recovers_after_ledger_interruption(native_candidate, monkeypatch):
    root, hid = native_candidate()
    original = holdout._append_record

    def interrupt(path, row):
        assert path == paths_for(root).ledger
        raise OSError("Interrupted ledger")

    monkeypatch.setattr(holdout, "_append_record", interrupt)
    with pytest.raises(OSError, match="Interrupted ledger"):
        holdout.run_holdout(root, hid)
    assert (paths_for(root).hypothesis_dir(hid) / "holdout_v1.json").is_file()
    monkeypatch.setattr(holdout, "_append_record", original)
    monkeypatch.setattr(holdout, "_measure", lambda *_: pytest.fail("Recovery repeated the test"))
    assert holdout.run_holdout(root, hid) == "qualified_historical"
    assert historical_test_count(root) == 1


def test_policy_change_after_audit_invalidates_candidate(native_candidate, monkeypatch):
    root, hid = native_candidate()
    settings = root / "config" / "native.toml"
    settings.write_text(settings.read_text().replace("max_drawdown = 0.25", "max_drawdown = 0.2"))
    monkeypatch.setattr(holdout, "_measure", lambda *_: pytest.fail("Mismatched candidate was measured"))
    with pytest.raises(ValueError, match="kimliği"):
        holdout.run_holdout(root, hid)
    assert historical_test_count(root) == 0


def test_cached_result_rejects_changed_market_bytes(native_candidate, monkeypatch):
    root, hid = native_candidate()
    assert holdout.run_holdout(root, hid) == "qualified_historical"
    path = next((paths_for(root).locked_dir / "parquet").rglob("*.parquet"))
    with path.open("ab") as handle:
        handle.write(b"changed")
    monkeypatch.setattr(holdout, "_measure", lambda *_: pytest.fail("A cached result was measured again"))
    with pytest.raises(ValueError, match="mühürlü"):
        holdout.run_holdout(root, hid)
    assert historical_test_count(root) == 1


@pytest.mark.parametrize("part", ["research", "combined"])
def test_historical_research_and_combined_risk_are_bound_to_ledger(native_candidate, part):
    root, hid = native_candidate()
    paths = paths_for(root)
    result = ResultCard.model_validate(read_json(next(paths.results_dir(hid).glob("RC-*.json"))))
    rows = [RunRecord.model_validate(row) for row in read_jsonl(paths.ledger)]
    assert candidate.validation_run(result, rows)
    tampered = result.model_copy(update={part: getattr(result, part).model_copy(update={"net_return": 999.0})})
    with pytest.raises(ValueError, match="birleşik risk"):
        candidate.validation_run(tampered, rows)


def test_failed_attempt_is_kept_and_retry_is_one_scientific_candidate(native_candidate, monkeypatch):
    root, hid = native_candidate()
    original = holdout._measure

    def fail(*_):
        raise OSError("Interrupted measurement")

    monkeypatch.setattr(holdout, "_measure", fail)
    with pytest.raises(OSError, match="Interrupted measurement"):
        holdout.run_holdout(root, hid)
    assert historical_test_count(root) == 1
    monkeypatch.setattr(holdout, "_measure", original)
    assert holdout.run_holdout(root, hid) == "qualified_historical"
    records = read_jsonl(paths_for(root).state / "test_exposures.jsonl")
    assert [(row["attempt"], row["status"]) for row in records] == [
        (1, "started"), (1, "failed"), (2, "started"), (2, "completed"),
    ]
    assert historical_test_count(root) == 1


def test_backtest_recovers_results_after_domain_transition_interrupt(native_candidate, monkeypatch):
    root, hid = native_candidate(prepare_only=True)
    original = runner.transition

    def interrupt(*args, **kwargs):
        if args[2] == "gate_passed":
            raise OSError("Transition interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(runner, "transition", interrupt)
    with pytest.raises(OSError, match="Transition interrupted"):
        runner.run_backtest(root, hid)
    monkeypatch.setattr(runner, "transition", original)
    monkeypatch.setattr(runner, "simulate", lambda *_a, **_kw: pytest.fail("Recovered results were simulated again"))
    result = runner.recover_backtest(root, hid)
    assert result.exit_code == 0 and load_card(root, hid).status == "gate_passed"
    rows = read_jsonl(paths_for(root).ledger)
    assert len(rows) == 2 and len({row["trial_number"] for row in rows}) == 1


def test_native_measurement_journal_recovers_partial_ledger_without_remeasurement(native_candidate, monkeypatch):
    root, hid = native_candidate(prepare_only=True)
    paths = paths_for(root)
    original = runner.append_jsonl

    def interrupt(path, row):
        original(path, row)
        if path == paths.ledger:
            raise OSError("Partial ledger write")

    monkeypatch.setattr(runner, "append_jsonl", interrupt)
    with pytest.raises(OSError, match="Partial ledger write"):
        runner.run_backtest(root, hid)
    assert len(read_jsonl(paths.ledger)) == 1
    assert list(paths.hypothesis_dir(hid).glob(".native-measurement-*.pending.json"))
    monkeypatch.setattr(runner, "append_jsonl", original)
    monkeypatch.setattr(runner, "simulate", lambda *_a, **_kw: pytest.fail("A journaled candidate was measured again"))
    assert runner.recover_backtest(root, hid).exit_code == 0
    assert load_card(root, hid).status == "gate_passed"
    assert len(read_jsonl(paths.ledger)) == 2
    assert not list(paths.hypothesis_dir(hid).glob(".native-measurement-*.pending.json"))


def test_partial_grid_does_not_repeat_completed_variant(native_candidate, monkeypatch):
    root, hid = native_candidate(prepare_only=True, weights=[0.27, 0.2])
    original = runner._record_variant

    def interrupt(*args, **kwargs):
        if args[2] == "p02":
            raise OSError("Second variant interrupted")
        return original(*args, **kwargs)

    monkeypatch.setattr(runner, "_record_variant", interrupt)
    with pytest.raises(OSError, match="Second variant interrupted"):
        runner.run_backtest(root, hid)
    monkeypatch.setattr(runner, "_record_variant", original)
    calls = []
    simulate = runner.simulate

    def count(*args, **kwargs):
        calls.append(1)
        return simulate(*args, **kwargs)

    monkeypatch.setattr(runner, "simulate", count)
    assert runner.run_backtest(root, hid).exit_code == 0
    assert len(calls) == 4
    rows = read_jsonl(paths_for(root).ledger)
    assert len(rows) == 4 and len({row["trial_number"] for row in rows}) == 2
