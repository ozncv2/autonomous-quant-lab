import json

import pytest

from lab.data.manifest import file_digest, read_latest, seal_manifest
from lab.harness import candidate, holdout, runner
from lab.paths import paths_for
from lab.registry import load_card
from lab.store import atomic_write_json, read_json, read_jsonl
from test_end_to_end import HID, holdout_rows, promoted


@pytest.mark.parametrize("changed", ["strategy", "spec", "config", "brackets", "params",
                                     "legacy", "audit", "open_data", "locked_data"])
def test_changed_candidate_stops_before_market_load(promoted, monkeypatch, changed):
    root = promoted()
    paths = paths_for(root)
    directory = paths.hypothesis_dir(HID)
    if changed == "strategy":
        path = directory / "strategy_v1.py"
        path.write_text(path.read_text().replace('params["weight"]', '(params["weight"] / 2)'))
    elif changed == "spec":
        path = paths.spec_path(HID, 1)
        spec = read_json(path)
        spec["entry_rules"].append("Yeni bir koşul.")
        atomic_write_json(path, spec)
    elif changed == "config":
        path = root / "config" / "system.toml"
        text = path.read_text()
        line = next(x for x in text.splitlines() if x.startswith("taker_fee ="))
        path.write_text(text.replace(line, "taker_fee = 0.01"))
    elif changed == "brackets":
        path = paths.data_dir / runner.load_system_config(root).trading.brackets_file
        brackets = read_json(path)
        brackets["symbols"][0]["riskBrackets"][0]["maxOpenPosLeverage"] = 3
        atomic_write_json(path, brackets)
    elif changed in ("legacy", "params"):
        rows = read_jsonl(paths.ledger)
        row = next(row for row in rows if row["zone"] == "validation")
        if changed == "legacy":
            del row["candidate_id"]
        else:
            row["params"]["weight"] *= 0.5
        paths.ledger.write_text("".join(json.dumps(item) + "\n" for item in rows))
    elif changed == "audit":
        path = directory / "audit_v1.json"
        report = read_json(path)
        del report["approved"]
        atomic_write_json(path, report)
    else:
        base = paths.data_dir if changed == "open_data" else paths.locked_dir
        path = next((base / "parquet").rglob("*.parquet"))
        with path.open("ab") as stream:
            stream.write(b"x")

    monkeypatch.setattr(runner, "load", lambda *_a, **_kw: pytest.fail("Fiyatlar okundu"))
    if changed == "strategy":
        original = candidate._observed_digest

        def no_locked_digest(path, stamp):
            assert not path.is_relative_to(paths.locked_dir), "Onay kontrolünden önce kilitli baytlar okundu"
            return original(path, stamp)

        monkeypatch.setattr(candidate, "_observed_digest", no_locked_digest)
    with pytest.raises(ValueError, match="aday|Aday|mühürlü|denetim"):
        holdout.run_holdout(root, HID)
    assert not holdout_rows(root) and not (directory / "holdout_v1.json").exists()


def test_published_result_is_recovered_if_ledger_write_fails(promoted, monkeypatch):
    root = promoted()
    paths = paths_for(root)
    original = holdout._append_record

    def interrupt(path, record):
        assert path == paths.ledger
        raise OSError("ledger write interrupted")

    monkeypatch.setattr(holdout, "_append_record", interrupt)
    with pytest.raises(OSError, match="ledger write interrupted"):
        holdout.run_holdout(root, HID)
    assert load_card(root, HID).status == "holdout_test"
    assert (paths.hypothesis_dir(HID) / "holdout_v1.json").exists() and not holdout_rows(root)
    monkeypatch.setattr(holdout, "_append_record", original)
    monkeypatch.setattr(holdout, "_measure", lambda *_: pytest.fail("A second holdout look"))
    assert holdout.run_holdout(root, HID) == "accepted"
    assert len(holdout_rows(root)) == 1 and (paths.hypothesis_dir(HID) / "demoya_hazir.md").is_file()


def test_later_locked_files_complete_original_candidate(promoted):
    root = promoted()
    paths = paths_for(root)
    spec, _, source = runner._inputs(root, HID, allowed=("holdout_test",))
    row = next(item for item in read_jsonl(paths.ledger) if item["zone"] == "validation")
    args = (root, spec, source, row["symbols"], row["datasets"], row["timeframe"])
    manifest = paths.data_dir / "manifest.jsonl"
    original = manifest.read_bytes()
    entries = list(read_latest(manifest).values())
    locked = paths.locked_dir / "parquet"
    future = locked.rename(paths.locked_dir / "future")
    manifest.write_text("".join(item.model_dump_json() + "\n" for item in entries if item.zone_dir != "locked"))
    before = candidate.freeze(*args)
    assert before.locked_partitions == {}
    future.rename(locked)
    manifest.write_bytes(original)
    full = candidate.freeze(*args, frozen_locked=before.locked_partitions)
    assert full.identity == before.identity and full.release_id != before.release_id
    assert full.locked_partitions


def test_sealing_legacy_manifest_is_repeatable(promoted):
    root = promoted()
    path = paths_for(root).data_dir / "manifest.jsonl"
    entries = list(read_latest(path).values())
    path.write_text("".join(item.model_dump_json(exclude={"parquet_sha256"}) + "\n" for item in entries))
    assert seal_manifest(root) == len(entries)
    sealed = path.read_bytes()
    assert seal_manifest(root) == 0 and path.read_bytes() == sealed
    for item in read_latest(path).values():
        from pathlib import Path

        assert item.parquet_sha256 == file_digest(Path(item.path))
