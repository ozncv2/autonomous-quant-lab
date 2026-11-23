from datetime import date, timedelta
import json
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

import pandas as pd
import pytest

from lab.config import load_data_config
from lab.data.catalog import DATASETS
from lab.data.convert import KLINE_COLUMNS, midnight_ms
from lab.data.download import NotFound, download, http_fetch, retrying
from lab.data.manifest import read_latest
from lab.paths import paths_for


def archive_url(root: Path, dataset: str, symbol: str, *, month: str = "", day: str = "") -> str:
    spec = DATASETS[dataset]
    path = spec.daily_path if day else spec.monthly_path
    return load_data_config(root).archive_url + "/" + path.format(symbol=symbol, month=month, day=day)


def funding_url(root: Path, start: int, end: int) -> str:
    return load_data_config(root).rest_url + "/fapi/v1/fundingRate?" + urlencode({
        "symbol": "BTCUSDT", "startTime": start, "endTime": end, "limit": 1000,
    })


def entries_for(root: Path):
    return read_latest(paths_for(root).data_dir / "manifest.jsonl")


def test_monthly_trim_locked_skip_and_force(data_root: Path, fake_fetch, candle_row) -> None:
    values = {
        "2026-05": [date(2026, 5, 29), date(2026, 5, 30), date(2026, 5, 31), date(2026, 6, 1)],
        "2026-06": [date(2026, 6, 1), date(2026, 6, 30)],
        "2026-07": [date(2026, 6, 30), date(2026, 7, 1), date(2026, 7, 2), date(2026, 7, 3)],
    }
    for month, days in values.items():
        text = ",".join(KLINE_COLUMNS) + "\n" + "".join(candle_row(midnight_ms(day)) for day in reversed(days))
        if month == "2026-06":
            text += candle_row(midnight_ms(date(2026, 6, 1)), close=100.5)
        fake_fetch.add_zip(archive_url(data_root, "klines_1m", "BTCUSDT", month=month), text)
    result = download(data_root, fake_fetch, datasets=["klines_1m"], symbols=["BTCUSDT"])
    assert result == {"ok": 3, "missing": 0, "skipped": 0, "error": 0}
    entries = entries_for(data_root)
    assert len(entries) == 3
    for (dataset, symbol, month), entry in entries.items():
        assert entry.rows == 2 and entry.checksum_ok and not entry.missing_days
        assert entry.sources == [archive_url(data_root, dataset, symbol, month=month)]
        assert entry.written_at.utcoffset() == timedelta(0)
        frame = pd.read_parquet(entry.path)
        assert frame["ts"].is_monotonic_increasing and not frame["ts"].duplicated().any()
        assert "symbol" not in frame
        if month == "2026-07":
            assert entry.zone_dir == "locked"
            assert Path(entry.path).is_relative_to(paths_for(data_root).locked_dir)
            assert frame["ts"].max() == midnight_ms(date(2026, 7, 2))
        else:
            assert entry.zone_dir == "data"
        if month == "2026-05":
            assert frame["ts"].min() == midnight_ms(date(2026, 5, 30))
        if month == "2026-06":
            assert frame.iloc[0]["close"] == 100.5
    assert not any("/daily/" in url for url in fake_fetch.calls)
    assert list((paths_for(data_root).data_dir / "tmp").iterdir()) == []
    manifest = paths_for(data_root).data_dir / "manifest.jsonl"
    before = manifest.read_bytes()
    call_count = len(fake_fetch.calls)
    assert download(data_root, fake_fetch, datasets=["klines_1m"], symbols=["BTCUSDT"])["skipped"] == 3
    assert len(fake_fetch.calls) == call_count and manifest.read_bytes() == before
    url = archive_url(data_root, "klines_1m", "BTCUSDT", month="2026-05")
    fake_fetch.add_zip(url, candle_row(midnight_ms(date(2026, 5, 30)), close=99.5))
    assert download(data_root, fake_fetch, datasets=["klines_1m"], symbols=["BTCUSDT"], force=True)["ok"] == 3
    assert manifest.read_bytes().startswith(before)
    assert len(manifest.read_text(encoding="utf-8").splitlines()) == 6
    assert entries_for(data_root)[("klines_1m", "BTCUSDT", "2026-05")].rows == 1


@pytest.mark.parametrize("dataset", ["klines_1m", "mark_1m", "metrics_5m"])
def test_daily_fallback_and_missing_days(data_root: Path, fake_fetch, candle_row, dataset: str) -> None:
    url = archive_url(data_root, dataset, "BTCUSDT", day="2026-05-30")
    text = ("2026-05-30 00:00:00,BTCUSDT,1,100,1,1,1,1\n" if dataset == "metrics_5m"
            else candle_row(midnight_ms(date(2026, 5, 30))))
    fake_fetch.add_zip(url, text)
    totals = download(data_root, fake_fetch, datasets=[dataset], symbols=["BTCUSDT"])
    assert totals["error"] == 0 and totals["missing"] == 3
    entries = entries_for(data_root)
    entry = entries[(dataset, "BTCUSDT", "2026-05")]
    assert entry.rows == 1 and entry.missing_days == ["2026-05-31"]
    assert entry.sources == [url]
    assert len(entries[(dataset, "BTCUSDT", "2026-06")].missing_days) == 30
    assert len(entries[(dataset, "BTCUSDT", "2026-07")].missing_days) == 2
    assert entries[(dataset, "BTCUSDT", "2026-07")].rows == 0
    assert not any("2026-05-29" in value or "2026-07-03" in value for value in fake_fetch.calls)
    if dataset == "metrics_5m":
        assert not any("/monthly/" in value for value in fake_fetch.calls)


def test_checksum_mismatch_is_retried_and_kept(data_root: Path, fake_fetch, candle_row, caplog) -> None:
    url = archive_url(data_root, "klines_1m", "BTCUSDT", month="2026-05")
    fake_fetch.add_zip(url, candle_row(midnight_ms(date(2026, 5, 30))))
    fake_fetch.files[url + ".CHECKSUM"] = ("0" * 64 + "  " + url.rsplit("/", 1)[-1]).encode()
    totals = download(data_root, fake_fetch, datasets=["klines_1m"], symbols=["BTCUSDT"])
    assert totals["error"] == 0
    entry = entries_for(data_root)[("klines_1m", "BTCUSDT", "2026-05")]
    assert entry.rows == 1 and not entry.checksum_ok
    assert fake_fetch.calls.count(url) == 2
    assert "Checksum mismatch after retry" in caplog.text
    assert list((paths_for(data_root).data_dir / "tmp").iterdir()) == []


def test_checksum_retry_can_recover(data_root: Path, fake_fetch, candle_row) -> None:
    url = archive_url(data_root, "klines_1m", "BTCUSDT", month="2026-05")
    fake_fetch.add_zip(url, candle_row(midnight_ms(date(2026, 5, 30))))
    count = 0

    def fetch(value: str) -> bytes:
        nonlocal count
        if value == url + ".CHECKSUM":
            count += 1
            if count == 1:
                return ("0" * 64 + "  " + url.rsplit("/", 1)[-1]).encode()
        return fake_fetch(value)

    download(data_root, fetch, datasets=["klines_1m"], symbols=["BTCUSDT"])
    assert count == 2 and entries_for(data_root)[("klines_1m", "BTCUSDT", "2026-05")].checksum_ok


def test_missing_checksum_is_an_error_not_daily_fallback(data_root: Path, fake_fetch, candle_row) -> None:
    url = archive_url(data_root, "klines_1m", "BTCUSDT", month="2026-05")
    fake_fetch.add_zip(url, candle_row(midnight_ms(date(2026, 5, 30))))
    del fake_fetch.files[url + ".CHECKSUM"]
    totals = download(data_root, fake_fetch, datasets=["klines_1m"], symbols=["BTCUSDT"])
    assert totals["error"] == 1
    assert not any("/daily/" in value and "2026-05" in value for value in fake_fetch.calls)


def test_funding_rest_paging_and_previous_month_interval(data_root: Path, fake_fetch) -> None:
    may_url = archive_url(data_root, "funding", "BTCUSDT", month="2026-05")
    fake_fetch.add_zip(may_url, f"calc_time,funding_interval_hours,last_funding_rate\n{midnight_ms(date(2026, 5, 31)) + 5},4,0.0001\n")
    start = midnight_ms(date(2026, 6, 1))
    end = midnight_ms(date(2026, 7, 1)) - 1
    page = [
        {"symbol": "BTCUSDT", "fundingTime": str(start + index * 1_800_000 + 7), "fundingRate": "0.0002", "markPrice": "100"}
        for index in range(1000)
    ]
    last = int(page[-1]["fundingTime"])
    second = [
        {"symbol": "BTCUSDT", "fundingTime": last + hours * 3_600_000, "fundingRate": "0.0003", "markPrice": "100"}
        for hours in (4, 12)
    ]
    first_url = funding_url(data_root, start, end)
    second_url = funding_url(data_root, last + 1, end)
    july_url = funding_url(data_root, midnight_ms(date(2026, 7, 1)), midnight_ms(date(2026, 7, 3)) - 1)
    fake_fetch.files[first_url] = json.dumps(page).encode()
    fake_fetch.files[second_url] = json.dumps(second).encode()
    fake_fetch.files[july_url] = b"[]"
    totals = download(data_root, fake_fetch, datasets=["funding"], symbols=["BTCUSDT"])
    assert totals == {"ok": 2, "missing": 1, "skipped": 0, "error": 0}
    entry = entries_for(data_root)[("funding", "BTCUSDT", "2026-06")]
    assert entry.sources == [first_url, second_url] and not entry.missing_days
    frame = pd.read_parquet(entry.path)
    assert len(frame) == 1002 and set(frame["source"]) == {"rest"}
    assert frame.iloc[0]["funding_interval_hours"] == 4
    assert frame["funding_interval_hours"].tail(2).tolist() == [4, 8]
    assert frame["ts"].iloc[0] == start and (frame["ts"] % 60_000).eq(0).all()
    assert not any("/daily/fundingRate/" in value for value in fake_fetch.calls)


def test_first_rest_month_defaults_to_eight_hours(data_root: Path, fake_fetch) -> None:
    for month, start_day, stop_day in [("2026-05", date(2026, 5, 30), date(2026, 6, 1)),
                                       ("2026-06", date(2026, 6, 1), date(2026, 7, 1)),
                                       ("2026-07", date(2026, 7, 1), date(2026, 7, 3))]:
        rows = [{"fundingTime": midnight_ms(start_day) + hours * 3_600_000, "fundingRate": "0.001"}
                for hours in (0, 4)] if month == "2026-05" else []
        fake_fetch.files[funding_url(data_root, midnight_ms(start_day), midnight_ms(stop_day) - 1)] = json.dumps(rows).encode()
    assert download(data_root, fake_fetch, datasets=["funding"], symbols=["BTCUSDT"])["error"] == 0
    frame = pd.read_parquet(entries_for(data_root)[("funding", "BTCUSDT", "2026-05")].path)
    assert frame["funding_interval_hours"].tolist() == [8, 4]


def test_one_failed_job_does_not_stop_others(data_root: Path, fake_fetch, candle_row, capsys) -> None:
    fake_fetch.add_zip(archive_url(data_root, "klines_1m", "BTCUSDT", month="2026-05"), "1701388800000,bad,1,1,1,1,1,1,1,1,1,0\n")
    fake_fetch.add_zip(archive_url(data_root, "klines_1m", "ETHUSDT", month="2026-05"), candle_row(midnight_ms(date(2026, 5, 30))))
    totals = download(data_root, fake_fetch, datasets=["klines_1m"])
    assert totals == {"ok": 1, "missing": 4, "skipped": 0, "error": 1}
    assert len(entries_for(data_root)) == 5
    assert ("klines_1m", "ETHUSDT", "2026-05") in entries_for(data_root)
    assert "error klines_1m BTCUSDT 2026-05" in capsys.readouterr().out
    assert list((paths_for(data_root).data_dir / "tmp").iterdir()) == []


def test_missing_manifest_file_is_redownloaded(data_root: Path, fake_fetch) -> None:
    download(data_root, fake_fetch, datasets=["mark_1m"], symbols=["BTCUSDT"])
    entry = entries_for(data_root)[("mark_1m", "BTCUSDT", "2026-06")]
    Path(entry.path).unlink()
    totals = download(data_root, fake_fetch, datasets=["mark_1m"], symbols=["BTCUSDT"])
    assert totals["skipped"] == 2 and totals["missing"] == 1


def test_default_download_only_selects_binance_datasets(data_root: Path, fake_fetch, candle_row) -> None:
    path = data_root / "config" / "data.toml"
    text = path.read_text(encoding="utf-8").replace(
        '"mark_1m", "funding", "metrics_5m"', '"hb_liquidation", "hb_liquidation_levels", "hb_open_interest_delta"',
    )
    path.write_text(text, encoding="utf-8")
    fake_fetch.add_zip(archive_url(data_root, "klines_1m", "BTCUSDT", month="2026-05"),
                       candle_row(midnight_ms(date(2026, 5, 30))))
    assert download(data_root, fake_fetch, symbols=["BTCUSDT"]) == {"ok": 1, "missing": 2, "skipped": 0, "error": 0}
    assert {dataset for dataset, _, _ in entries_for(data_root)} == {"klines_1m"}
    with pytest.raises(ValueError, match="Unknown dataset in download selection"):
        download(data_root, fake_fetch, datasets=["hb_liquidation"])


@pytest.mark.parametrize("kwargs", [{"datasets": ["unknown"]}, {"symbols": ["ZECUSDT"]}])
def test_invalid_download_selection(data_root: Path, fake_fetch, kwargs) -> None:
    with pytest.raises(ValueError, match="Unknown"):
        download(data_root, fake_fetch, **kwargs)
    assert fake_fetch.calls == []


def test_retry_backoff_and_no_404_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    sleep = Mock()
    monkeypatch.setattr("lab.data.download.time.sleep", sleep)
    fetch = Mock(side_effect=[URLError("offline"), OSError("offline"), RuntimeError("offline"), b"ok"])
    assert retrying(fetch, 3)("url") == b"ok"
    assert [call.args[0] for call in sleep.call_args_list] == [1, 2, 4]
    missing = Mock(side_effect=NotFound("url"))
    with pytest.raises(NotFound):
        retrying(missing, 3)("url")
    assert missing.call_count == 1
    failed = Mock(side_effect=URLError("offline"))
    with pytest.raises(URLError):
        retrying(failed, 1)("url")
    assert failed.call_count == 2


def test_http_fetch_headers_timeout_and_404(monkeypatch: pytest.MonkeyPatch) -> None:
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = b"payload"
    open_url = Mock(return_value=response)
    monkeypatch.setattr("lab.data.download.urlopen", open_url)
    assert http_fetch(17)("https://archive.invalid/file") == b"payload"
    request = open_url.call_args.args[0]
    assert request.get_header("User-agent") == "lab-data/0.1"
    assert open_url.call_args.kwargs == {"timeout": 17}
    open_url.side_effect = HTTPError(request.full_url, 404, "missing", {}, None)
    with pytest.raises(NotFound):
        http_fetch(17)(request.full_url)
    open_url.side_effect = HTTPError(request.full_url, 500, "failure", {}, None)
    with pytest.raises(HTTPError):
        http_fetch(17)(request.full_url)
