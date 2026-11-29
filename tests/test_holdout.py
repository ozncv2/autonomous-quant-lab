import pytest

from lab.config import load_holdout_thresholds
from lab.harness import holdout
from lab.paths import paths_for
from lab.schemas import EvidenceProtocol, Metrics, SampleEvidence


@pytest.mark.parametrize("net,drawdown,sharpe,passed", [
    (0.01, 0.25, -10.0, True),
    (0.0, 0.10, 10.0, False),
    (-0.01, 0.10, 10.0, False),
    (float("nan"), 0.10, 10.0, False),
    (0.01, 0.250001, 10.0, False),
])
def test_verdict_uses_strict_net_return_and_inclusive_drawdown_only(tmp_root, net, drawdown, sharpe, passed):
    metrics = Metrics(net_return=net, max_drawdown=drawdown, sharpe=sharpe, trades=1)
    assert holdout._passes(metrics, load_holdout_thresholds(tmp_root)) is passed


def test_variant_choice_honors_registered_order_and_excludes_higher_sharpe_control(result_card, spec):
    better = result_card.model_copy(update={
        "variant_id": "p02", "validation": result_card.validation.model_copy(update={"sharpe": 2.0}),
    })
    failed = result_card.model_copy(update={
        "variant_id": "p03", "validation": result_card.validation.model_copy(update={"sharpe": 5.0}),
        "gate": result_card.gate.model_copy(update={"passed": False}),
    })
    protocol = EvidenceProtocol(
        eligible_variants=["p03", "p01"], observation="episode", block_days=2,
        research_min=8, validation_min=8, holdout_min=8, family_alpha=0.05,
        rationale="Keep the control and the main variant separate.",
    )
    registered = spec.model_copy(update={"evidence_protocol": protocol})
    assert holdout._select_variant([better, failed, result_card], registered) == result_card
    with pytest.raises(ValueError, match="kapıyı geçen aday yok"):
        holdout._select_variant([failed, better], registered)
    with pytest.raises(ValueError, match="önceden kayıtlı"):
        holdout._select_variant([result_card], spec)


def test_positive_holdout_is_insufficient_without_economic_evidence(tmp_root):
    protocol = EvidenceProtocol(
        eligible_variants=["p01"], observation="episode", block_days=2,
        research_min=8, validation_min=8, holdout_min=8, family_alpha=0.05,
        rationale="The holding horizon spans two calendar days.",
    )
    evidence = SampleEvidence(observations=1, active_blocks=1, positive_blocks=1,
                              p_value=0.5, selection_trials=1)
    metrics = Metrics(net_return=0.1, max_drawdown=0.01, sharpe=5.0, trades=120, sample_evidence=evidence)
    assert not holdout._passes(metrics, load_holdout_thresholds(tmp_root), protocol)


def test_coverage_requires_locked_months_only_for_pairs_with_open_data(data_root, monkeypatch):
    from datetime import date
    from types import SimpleNamespace

    paths = paths_for(data_root)
    monkeypatch.setattr(holdout, "month_starts", lambda start, end: [date(2026, 7, 1)])
    core = ("klines_1m", "mark_1m", "funding")
    manifest = {(dataset, symbol, "2026-07"): SimpleNamespace(zone_dir="locked")
                for dataset in core for symbol in ("BTCUSDT", "DOGEUSDT")}
    manifest[("hb_liquidation", "BTCUSDT", "2026-01")] = SimpleNamespace(zone_dir="data")
    manifest[("hb_liquidation", "BTCUSDT", "2026-07")] = SimpleNamespace(zone_dir="locked")
    monkeypatch.setattr(holdout, "read_latest", lambda path: manifest)
    for (dataset, symbol, month), entry in manifest.items():
        if entry.zone_dir == "locked":
            target = paths.locked_dir / "parquet" / dataset / symbol / f"{month}.parquet"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch()
    datasets, symbols = {*core, "hb_liquidation@binance_perp_stable"}, {"BTCUSDT", "DOGEUSDT"}

    holdout._check_coverage(data_root, datasets, symbols)  # DOGE never had Hyblock data

    del manifest[("hb_liquidation", "BTCUSDT", "2026-07")]
    with pytest.raises(ValueError, match="hb_liquidation/BTCUSDT/2026-07"):
        holdout._check_coverage(data_root, datasets, symbols)
    del manifest[("funding", "DOGEUSDT", "2026-07")]
    with pytest.raises(ValueError, match="funding/DOGEUSDT/2026-07"):
        holdout._check_coverage(data_root, datasets, symbols)
