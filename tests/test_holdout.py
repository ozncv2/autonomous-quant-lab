import pytest

from lab.config import load_holdout_thresholds
from lab.harness import holdout
from lab.paths import paths_for
from lab.registry import add_spec, load_card, register_hypothesis
from lab.schemas import Metrics
from lab.store import append_jsonl, atomic_write_json, read_jsonl


@pytest.mark.parametrize("net,drawdown,sharpe,passed", [
    (0.01, 0.25, -10.0, True),
    (0.0, 0.10, 10.0, False),
    (-0.01, 0.10, 10.0, False),
    (0.01, 0.250001, 10.0, False),
])
def test_verdict_uses_strict_net_return_and_inclusive_drawdown_only(tmp_root, net, drawdown, sharpe, passed):
    metrics = Metrics(net_return=net, max_drawdown=drawdown, sharpe=sharpe, trades=1)
    assert holdout._passes(metrics, load_holdout_thresholds(tmp_root)) is passed


def test_variant_choice_uses_highest_validation_sharpe_among_gate_passes(result_card):
    better = result_card.model_copy(update={
        "variant_id": "p02", "validation": result_card.validation.model_copy(update={"sharpe": 2.0}),
    })
    failed = result_card.model_copy(update={
        "variant_id": "p03", "validation": result_card.validation.model_copy(update={"sharpe": 5.0}),
        "gate": result_card.gate.model_copy(update={"passed": False}),
    })
    assert holdout._select_variant([result_card, failed, better]) == better
    with pytest.raises(ValueError, match="kapıyı geçen sonuç yok"):
        holdout._select_variant([failed])


def test_published_result_is_recovered_if_ledger_write_fails(data_root, draft, spec, result_card, run_record, monkeypatch):
    paths = paths_for(data_root)
    hid = register_hypothesis(data_root, draft).id
    card = add_spec(data_root, spec)
    atomic_write_json(paths.card_path(hid), card.model_copy(update={"status": "holdout_test"}))
    atomic_write_json(paths.results_dir(hid) / f"{result_card.result_id}.json", result_card)
    validation = run_record.model_copy(update={"run_id": "R-000002", "zone": "validation"})
    append_jsonl(paths.ledger, validation)
    row = validation.model_copy(update={"run_id": "R-000003", "zone": "holdout"})
    original_append = holdout._append_record

    def interrupt(path, record):
        assert path == paths.ledger
        raise OSError("ledger write interrupted")

    monkeypatch.setattr(holdout, "_measure", lambda *args: (row, ["klines_1m"]))
    monkeypatch.setattr(holdout, "_append_record", interrupt)
    with pytest.raises(OSError, match="ledger write interrupted"):
        holdout.run_holdout(data_root, hid)
    assert load_card(data_root, hid).status == "holdout_test"
    assert (paths.hypothesis_dir(hid) / "holdout_v1.json").exists()
    assert [item["zone"] for item in read_jsonl(paths.ledger)] == ["validation"]

    def no_measure(*args):
        pytest.fail("An already published result must be recovered without measuring again")

    monkeypatch.setattr(holdout, "_measure", no_measure)
    monkeypatch.setattr(holdout, "_append_record", original_append)
    assert holdout.run_holdout(data_root, hid) == "accepted"
    assert [item["zone"] for item in read_jsonl(paths.ledger)] == ["validation", "holdout"]
    assert (paths.hypothesis_dir(hid) / "demoya_hazir.md").is_file()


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
