from datetime import UTC, datetime
import json
from pathlib import Path

from pydantic import ValidationError
import pytest

from lab.cli import main
from lab.data.manifest import ManifestEntry, append_entry, print_summary, read_latest
from lab.data.snapshot import snapshot_exchange_info
from lab.paths import paths_for
from lab.store import read_json


def entry(root: Path, **changes) -> ManifestEntry:
    values = {
        "dataset": "funding", "symbol": "BTCUSDT", "month": "2026-05", "zone_dir": "data",
        "path": str(root / "month.parquet"), "rows": 2, "first_ts": 1, "last_ts": 2,
        "sources": [], "missing_days": [], "checksum_ok": True,
        "written_at": datetime(2026, 11, 16, 12, tzinfo=UTC),
    }
    return ManifestEntry(**(values | changes))


def test_manifest_latest_wins_and_summary_counts(data_root: Path, capsys) -> None:
    path = paths_for(data_root).data_dir / "manifest.jsonl"
    append_entry(path, entry(data_root))
    append_entry(path, entry(data_root, rows=3))
    append_entry(path, entry(data_root, month="2026-07", zone_dir="locked", rows=4))
    assert len(read_latest(path)) == 2
    print_summary(data_root)
    assert "funding BTCUSDT 2 7 1 1" in capsys.readouterr().out


def test_manifest_rejects_extra_and_naive_timestamp(data_root: Path) -> None:
    with pytest.raises(ValidationError):
        entry(data_root, unexpected=1)
    with pytest.raises(ValidationError, match="timezone-aware"):
        entry(data_root, written_at=datetime(2026, 11, 16, 12))


def test_snapshot_keeps_complete_universe_entries(data_root: Path, fake_fetch, monkeypatch: pytest.MonkeyPatch) -> None:
    now = datetime(2026, 11, 16, 21, 40, tzinfo=UTC)
    monkeypatch.setattr("lab.data.snapshot.utcnow", lambda: now)
    kept = {"symbol": "BTCUSDT", "onboardDate": 1, "filters": [{"filterType": "PRICE_FILTER", "tickSize": "0.1"}], "underlyingType": "COIN"}
    fake_fetch.files["https://rest.invalid/fapi/v1/exchangeInfo"] = json.dumps({
        "symbols": [kept, {"symbol": "UNKNOWNUSDT"}, {"symbol": "ETHUSDT", "extra": "preserved"}],
        "unrelated": 1,
    }).encode()
    path = snapshot_exchange_info(data_root, fake_fetch)
    assert path == paths_for(data_root).data_dir / "meta" / "exchange_info_2026-11-16.json"
    assert read_json(path) == {"fetched_at": "2026-11-16T21:40:00Z", "symbols": [kept, {"symbol": "ETHUSDT", "extra": "preserved"}]}
    assert not path.with_suffix(".json.tmp").exists()


def test_cli_empty_summary_and_check(data_root: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr("lab.cli.repo_root", lambda: data_root)
    assert main(["data", "summary"]) == 0
    assert "Henüz veri yok." in capsys.readouterr().out
    assert not paths_for(data_root).data_dir.exists()
    assert main(["data", "check"]) == 0
    assert str(paths_for(data_root).data_quality_report) in capsys.readouterr().out
    assert paths_for(data_root).data_quality_report.is_file()


def test_cli_download_exit_status_and_flags(data_root: Path, fake_fetch, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("lab.cli.repo_root", lambda: data_root)
    monkeypatch.setattr("lab.data.download.http_fetch", lambda timeout: fake_fetch)
    received = {}

    def download(root, fetch, **kwargs):
        received.update(root=root, fetch=fetch, **kwargs)
        return {"error": 1}

    monkeypatch.setattr("lab.data.download.download", download)
    assert main(["data", "download", "--datasets", "klines_1m", "funding", "--symbols", "BTCUSDT", "--force"]) == 1
    assert received == {"root": data_root, "fetch": fake_fetch, "datasets": ["klines_1m", "funding"], "symbols": ["BTCUSDT"], "force": True}
    monkeypatch.setattr("lab.data.download.download", lambda *args, **kwargs: {"error": 0})
    assert main(["data", "download"]) == 0


def test_cli_hyblock_import_exit_status_and_flags(data_root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("lab.cli.repo_root", lambda: data_root)
    received = {}

    def import_hyblock(root, **kwargs):
        received.update(root=root, **kwargs)
        return {"error": 1 if kwargs["force"] else 0}

    monkeypatch.setattr("lab.data.hyblock.import_hyblock", import_hyblock)
    assert main(["data", "hyblock-import", "--datasets", "hb_liquidation", "--symbols", "BTCUSDT", "--force", "--workers", "2"]) == 1
    assert received == {"root": data_root, "datasets": ["hb_liquidation"], "symbols": ["BTCUSDT"], "force": True, "workers": 2}
    assert main(["data", "hyblock-import"]) == 0
    assert received == {"root": data_root, "datasets": None, "symbols": None, "force": False, "workers": 4}


@pytest.mark.parametrize("exit_code", [0, 1])
def test_cli_hyblock_fetch_and_verify_exit_status(data_root, monkeypatch, exit_code):
    monkeypatch.setattr("lab.cli.repo_root", lambda: data_root)
    calls = []

    def fetch(root):
        calls.append(("fetch", root))
        return {"failed": exit_code}

    def verify(root):
        calls.append(("verify", root))
        return exit_code

    monkeypatch.setattr("lab.data.hyblock_fetch.fetch_hyblock", fetch)
    monkeypatch.setattr("lab.data.hyblock_verify.verify_hyblock", verify)
    assert main(["data", "hyblock-fetch"]) == exit_code
    assert main(["data", "hyblock-verify"]) == exit_code
    assert calls == [("fetch", data_root), ("verify", data_root)]


def test_cli_snapshot_uses_injected_fetch(data_root: Path, fake_fetch, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    monkeypatch.setattr("lab.cli.repo_root", lambda: data_root)
    monkeypatch.setattr("lab.data.download.http_fetch", lambda timeout: fake_fetch)
    fake_fetch.files["https://rest.invalid/fapi/v1/exchangeInfo"] = b'{"symbols": []}'
    assert main(["data", "snapshot"]) == 0
    assert "exchange_info_" in capsys.readouterr().out
    assert len(list((paths_for(data_root).data_dir / "meta").glob("*.json"))) == 1


@pytest.mark.parametrize("args", [["data"], ["data", "unknown"], ["data", "download", "--datasets"], ["data", "summary", "--force"]])
def test_cli_data_usage_errors(data_root: Path, monkeypatch: pytest.MonkeyPatch, args) -> None:
    monkeypatch.setattr("lab.cli.repo_root", lambda: data_root)
    assert main(args) == 1
