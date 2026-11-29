from datetime import UTC, date, datetime
import json

import pytest

from lab.cli import main
from lab.data.convert import midnight_ms
from lab.data.load import HoldoutAccessError, load, zone_range
from lab.evidence import Exploration, check_holdout_window, record_exploration, selection_trials
from lab.paths import paths_for
from lab.store import read_jsonl


def test_forward_window_keeps_earlier_locked_data_protected(data_root, run_record, monkeypatch):
    settings = data_root / "config" / "data.toml"
    settings.write_text(settings.read_text().replace(
        'holdout_start = "2026-07-01"', 'holdout_start = "2026-07-01"\nevaluation_start = "2026-12-01"',
    ).replace('end = "2026-07-02"', 'end = "2026-12-31"'))
    assert zone_range(data_root, "holdout")[0] == midnight_ms(date(2026, 12, 1))
    july = midnight_ms(date(2026, 7, 1))
    with pytest.raises(HoldoutAccessError):
        load(data_root, "funding", ["BTCUSDT"], july, july)
    approved = datetime(2026, 11, 30, tzinfo=UTC)
    monkeypatch.setattr("lab.evidence.utcnow", lambda: datetime(2027, 1, 1, tzinfo=UTC))
    check_holdout_window(data_root, approved, [run_record])
    with pytest.raises(ValueError, match="önce onaylanmış"):
        check_holdout_window(data_root, datetime(2026, 12, 1, tzinfo=UTC), [])
    used = run_record.model_copy(update={
        "zone": "holdout", "period_start": datetime(2026, 11, 1, tzinfo=UTC),
        "period_end": datetime(2026, 12, 1, tzinfo=UTC),
    })
    with pytest.raises(ValueError, match="önceki holdout"):
        check_holdout_window(data_root, approved, [used])
    universe = data_root / "config" / "universe.toml"
    universe.write_text(universe.read_text().replace("2026-11-16", "2026-12-01"))
    with pytest.raises(ValueError, match="İşlem evreni"):
        check_holdout_window(data_root, approved, [])


def test_selection_counts_formal_arms_once_and_records_exploration(data_root, spec, run_record, monkeypatch, capsys):
    current = run_record.model_copy(update={
        "period_start": datetime(2026, 6, 1, tzinfo=UTC),
        "period_end": datetime(2026, 6, 30, tzinfo=UTC),
    })
    another = current.model_copy(update={"trial_number": 2, "hypothesis_id": "H-0009"})
    paired = current.model_copy(update={"zone": "validation"})
    observed = [current, paired, another]
    assert selection_trials(data_root, spec, observed) == spec.param_combinations() + 1
    monkeypatch.chdir(data_root)
    file = data_root / "scan.json"
    scan = {"scan_id": "range-1", "start": "2026-06-01", "end": "2026-06-22",
            "trials": 5, "description": "Beş filtre denendi"}
    file.write_text(json.dumps(scan))
    assert main(["record-exploration", str(file)]) == 0
    assert main(["record-exploration", str(file)]) == 0
    outside = Exploration.model_validate({**scan, "scan_id": "outside", "start": "2026-08-01", "end": "2026-08-01"})
    record_exploration(data_root, outside)
    assert len(read_jsonl(paths_for(data_root).state / "explorations.jsonl")) == 2
    assert selection_trials(data_root, spec, observed) == spec.param_combinations() + 6
    file.write_text(json.dumps({**scan, "trials": 6}))
    assert main(["record-exploration", str(file)]) == 1
    assert "farklı keşif içeriğiyle" in capsys.readouterr().err
