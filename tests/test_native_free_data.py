from dataclasses import replace
from datetime import date
import hashlib
from importlib import import_module
import json
from pathlib import Path
import socket
from types import SimpleNamespace

import pandas as pd
import pytest
from pydantic import ValidationError

from lab.data.convert import midnight_ms
from lab.data.external import catalog, external_empty, is_external
from lab.data.load import HoldoutAccessError, load
from lab.data.manifest import file_digest, read_latest
from lab.harness.api import on_bars
from lab.native.free_data import FreeSource, _fetch_public, _public_addresses, import_free_source
from lab.paths import paths_for
from lab.store import read_jsonl


def descriptor(**changes):
    return {
        "slug": "public_pressure", "url": "https://data.example.org/history.csv",
        "license_name": "CC0-1.0", "license_url": "https://data.example.org/license",
        "availability_note": "The publisher timestamps each publicly released observation.",
        "format": "csv", "timestamp_column": "observed", "timestamp_unit": "iso8601",
        "available_timestamp_column": "published", "available_timestamp_unit": "iso8601",
        "value_columns": {"pressure": "reading"}, "symbols": ["BTCUSDT"],
        "revision_policy": "point_in_time", **changes,
    }


def csv_body():
    return (
        "observed,published,reading\n"
        "2026-05-30T00:00:00Z,2026-05-30T01:00:00Z,1\n"
        "2026-06-01T00:00:00Z,2026-06-01T01:00:00Z,2\n"
        "2026-06-01T00:00:00Z,2026-07-01T01:00:00Z,9\n"
    ).encode()


def test_import_writes_immutable_release_real_partitions_and_manifest_without_config_edits(data_root):
    paths = paths_for(data_root)
    configs = {path.name: path.read_bytes() for path in (data_root / "config").glob("*.toml")}
    body = csv_body()
    released = import_free_source(data_root, descriptor(), fetch=lambda _: body)
    assert released.dataset.startswith("free_public_pressure_")
    assert is_external(data_root, released.dataset)
    assert released.source_sha256 == hashlib.sha256(body).hexdigest()
    assert Path(released.raw_path).is_relative_to(paths.locked_dir)
    assert Path(released.raw_path).read_bytes() == body
    assert Path(released.descriptor_path).is_relative_to(paths.data_dir)
    assert released.rows == 3
    entries = read_latest(paths.data_dir / "manifest.jsonl")
    assert len(entries) == 3
    for month in ("2026-05", "2026-06", "2026-07"):
        entry = entries[released.dataset, "BTCUSDT", month]
        assert entry.zone_dir == ("locked" if month == "2026-07" else "data")
        assert entry.rows == 1 and entry.source_fingerprint == released.data_release_id
        assert entry.parquet_sha256 == file_digest(Path(entry.path))
    assert configs == {path.name: path.read_bytes() for path in (data_root / "config").glob("*.toml")}


def test_old_observation_released_in_test_stays_locked_and_load_uses_availability(data_root):
    release = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    start = midnight_ms(date(2026, 5, 30))
    boundary = midnight_ms(date(2026, 7, 1))
    opened = load(data_root, release.dataset, ["BTCUSDT"], start, boundary - 1)
    assert opened.pressure.tolist() == [1.0, 2.0]
    with pytest.raises(HoldoutAccessError):
        load(data_root, release.dataset, ["BTCUSDT"], start, boundary)
    tested = load(data_root, release.dataset, ["BTCUSDT"], boundary, boundary + 86_400_000, allow_holdout=True)
    assert tested.pressure.tolist() == [9.0]
    assert tested.ts.iat[0] == midnight_ms(date(2026, 6, 1))
    assert tested.available_ts.iat[0] > boundary
    with pytest.raises(ValueError):
        load(data_root, release.dataset + "@binance", ["BTCUSDT"], start, boundary - 1)
    with pytest.raises(ValueError):
        load(data_root, release.dataset, ["BTCUSDT"], start, boundary - 1, exchange="binance")
    projected = load(data_root, release.dataset, ["BTCUSDT"], start, boundary - 1, columns=["symbol", "pressure"])
    assert list(projected.columns) == ["symbol", "pressure"]


def test_empty_months_remain_explicit_schema_partitions_without_claiming_observations(data_root):
    source = descriptor(global_series=True, symbols=["BTCUSDT", "ETHUSDT"])
    body = b"observed,published,reading\n2026-05-30T00:00:00Z,2026-05-30T01:00:00Z,1\n"
    release = import_free_source(data_root, source, fetch=lambda _: body)
    entries = read_latest(paths_for(data_root).data_dir / "manifest.jsonl")
    assert len(entries) == 6
    assert len(release.quality["empty_months"]) == 4
    assert entries[release.dataset, "BTCUSDT", "2026-07"].rows == 0
    empty = external_empty(data_root, release.dataset)
    assert list(empty.columns) == ["available_ts", "pressure", "ts"] or list(empty.columns) == ["ts", "available_ts", "pressure"]
    assert {column: str(dtype) for column, dtype in empty.dtypes.items()} == release.columns
    boundary = midnight_ms(date(2026, 7, 1))
    assert load(data_root, release.dataset, ["BTCUSDT"], boundary, boundary + 1000, allow_holdout=True).empty


def test_identical_import_is_idempotent_and_revision_creates_new_dataset(data_root):
    first = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    paths = paths_for(data_root)
    original_hashes = {entry.path: file_digest(Path(entry.path)) for entry in read_latest(paths.data_dir / "manifest.jsonl").values()}
    again = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    assert first == again and len(catalog(data_root)) == 1
    assert len(read_jsonl(paths.data_dir / "manifest.jsonl")) == 3
    revised = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body().replace(b",9\n", b",10\n"))
    assert revised.dataset != first.dataset and revised.data_release_id != first.data_release_id
    assert len(catalog(data_root)) == 2
    assert all(file_digest(Path(path)) == digest for path, digest in original_hashes.items())


def test_tampered_partition_is_never_overwritten_by_reimport(data_root):
    release = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    entry = read_latest(paths_for(data_root).data_dir / "manifest.jsonl")[release.dataset, "BTCUSDT", "2026-06"]
    path = Path(entry.path)
    modified = pd.read_parquet(path)
    modified["pressure"] = 77
    modified.to_parquet(path, index=False)
    tampered = path.read_bytes()
    with pytest.raises(ValueError, match="partition changed"):
        import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    assert path.read_bytes() == tampered


def test_missing_immutable_partition_is_not_silently_recreated(data_root):
    release = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    entry = read_latest(paths_for(data_root).data_dir / "manifest.jsonl")[release.dataset, "BTCUSDT", "2026-06"]
    Path(entry.path).unlink()
    with pytest.raises(ValueError, match="partition is missing"):
        import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    assert not Path(entry.path).exists()


def test_json_fixed_lag_and_explicit_symbol_column(data_root):
    source = descriptor(format="json", records_path=["payload", "observations"],
                        timestamp_unit="s", available_timestamp_column=None, available_timestamp_unit=None,
                        fixed_lag_ms=60_000, revision_policy="immutable", symbol_column="market",
                        symbols=["BTCUSDT", "ETHUSDT"])
    observed = midnight_ms(date(2026, 6, 1)) // 1000
    body = json.dumps({"payload": {"observations": [
        {"observed": observed, "reading": 2.5, "market": "BTCUSDT"},
        {"observed": observed, "reading": -1.0, "market": "ETHUSDT"},
    ]}}).encode()
    release = import_free_source(data_root, source, fetch=lambda _: body)
    loaded = load(data_root, release.dataset, source["symbols"], observed * 1000, observed * 1000 + 60_000)
    assert loaded.pressure.tolist() == [2.5, -1.0]
    assert (loaded.available_ts - loaded.ts).tolist() == [60_000, 60_000]


@pytest.mark.parametrize("url", [
    "http://data.example.org/x", "https://user:secret@data.example.org/x", "https://127.0.0.1/x",
    "https://169.254.169.254/latest/meta-data", "https://192.168.1.1/x", "https://localhost/x",
    "https://host.internal/x", "https://[::1]/x", "https://224.0.0.1/x",
    "https://data.example.org:444/x", "https://data.example.org/x?api_key=secret",
])
def test_private_or_authenticated_source_descriptors_are_rejected(url):
    with pytest.raises(ValidationError):
        FreeSource.model_validate(descriptor(url=url))


@pytest.mark.parametrize("change", [
    {"cost_usd": 1}, {"authentication": "api_key"}, {"python_adapter": "import os"},
    {"available_timestamp_column": None, "available_timestamp_unit": None},
    {"fixed_lag_ms": 1}, {"available_timestamp_unit": None},
    {"available_timestamp_column": None, "available_timestamp_unit": None, "fixed_lag_ms": 1},
    {"value_columns": {"available_ts": "reading"}}, {"slug": "../escape"},
    {"symbols": ["BTCUSDT", "ETHUSDT"]}, {"symbols": ["../../escape"]},
])
def test_nonfree_ambiguous_or_executable_descriptors_are_rejected(change):
    with pytest.raises(ValidationError):
        FreeSource.model_validate(descriptor(**change))


def test_oversized_body_and_universe_expansion_are_rejected_before_publication(data_root):
    with pytest.raises(ValueError, match="max_bytes"):
        import_free_source(data_root, descriptor(max_bytes=10), fetch=lambda _: csv_body())
    with pytest.raises(ValueError, match="fixed universe"):
        import_free_source(data_root, descriptor(symbols=["UNKNOWNUSDT"]), fetch=lambda _: csv_body())
    assert catalog(data_root) == []


@pytest.mark.parametrize("body", [
    b"observed,published,reading\n2026-06-01T00:00:00,2026-06-01T01:00:00Z,1\n",
    b"observed,published,reading\n2026-06-01T00:00:00Z,2026-05-31T23:00:00Z,1\n",
    b"observed,published,reading\n2026-06-01T00:00:00Z,2026-06-01T01:00:00Z,NaN\n",
    b"observed,published,reading\n2026-06-01T00:00:00Z,2026-06-01T01:00:00Z,inf\n",
    b"wrong,columns\n1,2\n",
])
def test_bad_times_nonfinite_values_and_wrong_columns_do_not_publish(data_root, body):
    with pytest.raises(ValueError):
        import_free_source(data_root, descriptor(), fetch=lambda _: body)
    assert catalog(data_root) == []


def test_dns_mixed_public_and_internal_is_rejected_before_connection(monkeypatch):
    def resolve(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 443))
                for address in ("8.8.8.8", "10.0.0.1")]
    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    with pytest.raises(ValueError, match="non-public"):
        _public_addresses("data.example.org")


def test_redirect_to_internal_is_rejected_and_connection_uses_validated_ip(monkeypatch):
    module = import_module("lab.native.free_data")
    connected = []
    monkeypatch.setattr(module, "_public_addresses", lambda _: ["8.8.8.8"])

    class Response:
        status = 302

        def getheader(self, name, default=None):
            return "https://127.0.0.1/admin" if name == "Location" else default

    class Connection:
        def __init__(self, host, address):
            connected.append((host, address))

        def request(self, *args, **kwargs):
            assert "Authorization" not in kwargs["headers"]

        def getresponse(self):
            return Response()

        def close(self):
            pass

    monkeypatch.setattr(module, "_PinnedHTTPSConnection", Connection)
    with pytest.raises(ValueError, match="Non-public"):
        _fetch_public("https://data.example.org/history.csv", 1000)
    assert connected == [("data.example.org", "8.8.8.8")]


def test_failed_catalog_publication_recovers_without_rewriting_partitions(data_root, monkeypatch):
    module = import_module("lab.native.free_data")
    write = module.atomic_write_json

    def interrupt(path, data):
        if path.name == "catalog.json":
            raise OSError("Interrupted publication")
        return write(path, data)

    with monkeypatch.context() as patch:
        patch.setattr(module, "atomic_write_json", interrupt)
        with pytest.raises(OSError):
            import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    assert catalog(data_root) == []
    path = paths_for(data_root).data_dir / "manifest.jsonl"
    old = path.read_bytes()
    recovered = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    assert is_external(data_root, recovered.dataset)
    assert path.read_bytes() == old


def test_extra_is_a_real_strategy_input_and_prefix_copy_cuts_availability(bars_factory):
    ctx = bars_factory([10, 10, 10]).ctx
    name = "free_pressure_" + "a" * 24
    rows = pd.DataFrame({"ts": [0, 0, 0], "available_ts": ctx.bar_close_ts.to_numpy(),
                         "pressure": [1.0, 2.0, 3.0], "symbol": "BTCUSDT"})
    ctx = replace(ctx, _external={name: rows})
    weights = on_bars(ctx, ctx.extra(name), "pressure", "last")
    assert weights["BTCUSDT"].tolist() == [1.0, 2.0, 3.0]
    prefix = ctx.copy(1)
    assert prefix.extra(name).pressure.tolist() == [1.0]
    prefix._external[name].loc[:, "pressure"] = 90.0
    assert ctx.extra(name).pressure.tolist() == [1.0, 2.0, 3.0]
    assert ctx.copy(0).extra(name).empty
    with pytest.raises(AttributeError):
        ctx.extra("unregistered")


def test_external_loader_returns_typed_empty_for_unpopulated_symbol(data_root):
    release = import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    start = midnight_ms(date(2026, 6, 1))
    frame = load(data_root, release.dataset, ["ETHUSDT"], start, start + 86_400_000)
    assert frame.empty and str(frame["available_ts"].dtype) == "int64"
    assert str(frame["pressure"].dtype) == "float64" and str(frame["symbol"].dtype) == "string"


def test_ingested_values_reach_the_actual_runner_context_and_change_signal(harness_root, spec):
    from lab.harness import runner

    release = import_free_source(harness_root, descriptor(), fetch=lambda _: csv_body())
    strategy = SimpleNamespace(TIMEFRAME="1h", DATASETS=[release.dataset], SYMBOLS=["BTCUSDT"])
    bars, datasets = runner._context(harness_root, spec, strategy)
    assert release.dataset in datasets
    assert bars.ctx.extra(release.dataset).pressure.tolist() == [1.0, 2.0]
    signal = on_bars(bars.ctx, bars.ctx.extra(release.dataset), "pressure", "last").fillna(0)
    assert signal["BTCUSDT"].sum() == 3.0
    assert not signal.equals(bars.ctx.close * 0)
    locked_bars, _ = runner._context(harness_root, spec, strategy, allow_holdout=True)
    assert locked_bars.ctx.extra(release.dataset).pressure.tolist() == [1.0, 2.0, 9.0]


def test_external_registry_symlink_cannot_escape_the_configured_root(data_root, tmp_path):
    paths = paths_for(data_root)
    paths.data_dir.mkdir(parents=True, exist_ok=True)
    outside = tmp_path / "outside-data"
    outside.mkdir()
    (paths.data_dir / "external").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError, match="escapes"):
        import_free_source(data_root, descriptor(), fetch=lambda _: csv_body())
    assert list(outside.iterdir()) == []
