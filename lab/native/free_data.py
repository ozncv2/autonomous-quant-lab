from collections.abc import Callable
import csv
from datetime import date, timedelta
import hashlib
import http.client
from io import StringIO
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import socket
import ssl
from typing import Any, Literal, Self
from urllib.parse import parse_qsl, urljoin, urlsplit
from uuid import uuid4

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from lab.config import load_data_config, load_universe
from lab.data.convert import midnight_ms, month_starts, next_month, write_parquet
from lab.data.external import ExternalRelease, catalog
from lab.data.manifest import ManifestEntry, append_entry, file_digest, read_latest
from lab.native.contracts import canonical_json, json_hash
from lab.paths import paths_for
from lab.store import FileLock, atomic_write_json
from lab.timeutil import utcnow


def _is_public(address: str) -> bool:
    parsed = ipaddress.ip_address(address)
    return parsed.is_global and not any((parsed.is_multicast, parsed.is_reserved, parsed.is_loopback,
                                         parsed.is_link_local, parsed.is_unspecified))


def _public_url(url: str):
    parts = urlsplit(url)
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.password is not None or parts.port not in (None, 443) or parts.fragment
            or any(ord(character) < 33 for character in url)):
        raise ValueError("Only public HTTPS URLs without credentials, fragments or custom ports are accepted")
    host = parts.hostname.rstrip(".").lower()
    if not host or host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
        raise ValueError("Local network sources are prohibited")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        address = None
    if address is not None and not _is_public(str(address)):
        raise ValueError("Non-public source addresses are prohibited")
    forbidden = {"key", "token", "api_key", "apikey", "api-key", "password", "secret", "authorization",
                 "auth", "signature", "access_token", "credential", "credentials"}
    if any(name.casefold() in forbidden for name, _ in parse_qsl(parts.query, keep_blank_values=True)):
        raise ValueError("Authenticated source URLs are prohibited")
    return parts


class FreeSource(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    slug: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    url: str = Field(min_length=1, max_length=4096)
    license_name: str = Field(min_length=1, max_length=300)
    license_url: str = Field(min_length=1, max_length=4096)
    availability_note: str = Field(min_length=10, max_length=4000)
    authentication: Literal["none"] = "none"
    cost_usd: Literal[0] = 0
    format: Literal["csv", "json"]
    records_path: list[str | int] = Field(default_factory=list, max_length=8)
    timestamp_column: str = Field(min_length=1, max_length=200)
    timestamp_unit: Literal["s", "ms", "iso8601"]
    value_columns: dict[str, str] = Field(min_length=1, max_length=30)
    symbols: list[str] = Field(min_length=1, max_length=100)
    symbol_column: str | None = Field(default=None, min_length=1, max_length=200)
    global_series: bool = False
    available_timestamp_column: str | None = Field(default=None, min_length=1, max_length=200)
    available_timestamp_unit: Literal["s", "ms", "iso8601"] | None = None
    fixed_lag_ms: int | None = Field(default=None, ge=0, le=31_536_000_000)
    revision_policy: Literal["immutable", "point_in_time"]
    max_bytes: int = Field(default=25_000_000, ge=1, le=100_000_000)

    @field_validator("url", "license_url")
    @classmethod
    def public_url(cls, value: str) -> str:
        _public_url(value)
        return value

    @field_validator("value_columns")
    @classmethod
    def ordered_columns(cls, value: dict[str, str]) -> dict[str, str]:
        return dict(sorted(value.items()))

    @model_validator(mode="after")
    def explicit_mapping(self) -> Self:
        explicit = self.available_timestamp_column is not None
        if explicit == (self.fixed_lag_ms is not None):
            raise ValueError("Choose an explicit availability column or a documented fixed lag")
        if explicit != (self.available_timestamp_unit is not None):
            raise ValueError("An availability column requires its explicit timestamp unit")
        if self.revision_policy == "point_in_time" and not explicit:
            raise ValueError("Revised data requires explicit vintage availability timestamps")
        if any(not re.fullmatch(r"[a-z][a-z0-9_]{0,63}", target) or target in {"ts", "available_ts", "symbol"}
               or not source.strip() for target, source in self.value_columns.items()):
            raise ValueError("Invalid value column mapping")
        if (len(set(self.symbols)) != len(self.symbols)
                or any(not re.fullmatch(r"[0-9A-Z]+USDT", symbol) for symbol in self.symbols)):
            raise ValueError("Declare unique universe symbols without renaming")
        if self.global_series and self.symbol_column is not None:
            raise ValueError("A global series cannot also have a symbol column")
        if not self.global_series and self.symbol_column is None and len(self.symbols) != 1:
            raise ValueError("Multiple symbols require a symbol column or explicit global_series")
        if self.format == "csv" and self.records_path:
            raise ValueError("records_path applies only to JSON")
        if any(type(item) is int and item < 0 for item in self.records_path):
            raise ValueError("JSON record indices must be nonnegative")
        return self


def _public_addresses(host: str) -> list[str]:
    addresses = sorted({result[4][0] for result in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)})
    if not addresses or any(not _is_public(address) for address in addresses):
        raise ValueError("Source DNS resolved to a non-public network address")
    return addresses


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str):
        super().__init__(host, port=443, timeout=30, context=ssl.create_default_context())
        self.address = address

    def connect(self) -> None:
        transport = socket.create_connection((self.address, 443), timeout=self.timeout)
        try:
            self.sock = self._context.wrap_socket(transport, server_hostname=self.host)
        except BaseException:
            transport.close()
            raise


def _fetch_public(url: str, max_bytes: int) -> bytes:
    current = url
    for _ in range(6):
        parts = _public_url(current)
        host = parts.hostname.encode("idna").decode("ascii")
        addresses = _public_addresses(host)
        connection = _PinnedHTTPSConnection(host, addresses[0])
        try:
            target = parts.path or "/"
            if parts.query:
                target += "?" + parts.query
            connection.request("GET", target, headers={"Accept-Encoding": "identity", "User-Agent": "Hyblock-Native-FreeData/1"})
            response = connection.getresponse()
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location:
                    raise ValueError("Source returned a redirect without a destination")
                current = urljoin(current, location)
                _public_url(current)
                continue
            if response.status != 200:
                raise ValueError(f"Public source unavailable: HTTP {response.status}")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Compressed transfer bodies are not accepted")
            length = response.getheader("Content-Length")
            if length is not None and int(length) > max_bytes:
                raise ValueError("Source exceeds max_bytes")
            body = response.read(max_bytes + 1)
            if len(body) > max_bytes:
                raise ValueError("Source exceeds max_bytes")
            return body
        finally:
            connection.close()
    raise ValueError("Source exceeded the redirect limit")


def _timestamps(values: pd.Series, unit: str) -> pd.Series:
    if values.isna().any():
        raise ValueError("Missing timestamp values")
    if unit == "iso8601":
        if not values.astype(str).str.contains(r"(?:[zZ]|[+-][0-9]{2}:[0-9]{2})$", regex=True).all():
            raise ValueError("ISO timestamps must include an explicit UTC offset")
        parsed = pd.to_datetime(values, format="ISO8601", utc=True, errors="raise").dt.ceil("ms")
        result = parsed.astype("datetime64[ms, UTC]").astype("int64")
    else:
        numeric = pd.to_numeric(values, errors="raise").astype("float64")
        scaled = numeric * (1000 if unit == "s" else 1)
        if (not scaled.map(math.isfinite).all() or (scaled < 0).any()
                or (scaled >= 2 ** 63).any() or (scaled % 1 != 0).any()):
            raise ValueError("Timestamps must be finite nonnegative integer milliseconds")
        result = scaled.astype("int64")
    if (result < 0).any():
        raise ValueError("Timestamps must be nonnegative")
    return result


def _parse(source: FreeSource, body: bytes) -> pd.DataFrame:
    text = body.decode("utf-8-sig")
    if source.format == "csv":
        header = next(csv.reader(StringIO(text)), [])
        if not header or len(set(header)) != len(header):
            raise ValueError("CSV requires unique named columns")
        raw = pd.read_csv(StringIO(text), dtype=str, keep_default_na=False)
    else:
        def invalid_constant(value):
            raise ValueError(f"Nonfinite JSON constant: {value}")
        records = json.loads(text, parse_constant=invalid_constant)
        for key in source.records_path:
            if isinstance(records, dict) and isinstance(key, str) or isinstance(records, list) and type(key) is int:
                records = records[key]
            else:
                raise ValueError("records_path does not identify a JSON array")
        if not isinstance(records, list) or any(not isinstance(record, dict) for record in records):
            raise ValueError("JSON source must contain an array of record objects")
        raw = pd.DataFrame(records)
    required = {source.timestamp_column, *source.value_columns.values()}
    required.update(column for column in (source.symbol_column, source.available_timestamp_column) if column is not None)
    if required - set(raw.columns):
        raise ValueError("Source is missing declared columns: " + ", ".join(sorted(required - set(raw.columns))))
    frame = pd.DataFrame({"ts": _timestamps(raw[source.timestamp_column], source.timestamp_unit)})
    if source.available_timestamp_column is not None:
        frame["available_ts"] = _timestamps(raw[source.available_timestamp_column], source.available_timestamp_unit)
    else:
        if (frame["ts"] > 2 ** 63 - 1 - source.fixed_lag_ms).any():
            raise ValueError("Availability timestamp overflow")
        frame["available_ts"] = frame["ts"] + source.fixed_lag_ms
    if (frame["available_ts"] < frame["ts"]).any():
        raise ValueError("Availability cannot precede the observation timestamp")
    for target, column in source.value_columns.items():
        values = pd.to_numeric(raw[column], errors="raise").astype("float64")
        if not values.map(math.isfinite).all():
            raise ValueError("External value columns must be finite numeric values")
        frame[target] = values
    if source.symbol_column is not None:
        symbols = raw[source.symbol_column].astype("string")
        if symbols.isna().any() or not symbols.isin(source.symbols).all():
            raise ValueError("Source contains undeclared or renamed symbols")
        frame["symbol"] = symbols
    else:
        frame = pd.concat([frame.assign(symbol=symbol) for symbol in source.symbols], ignore_index=True)
        frame["symbol"] = frame["symbol"].astype("string")
    if frame.empty:
        raise ValueError("Source has no observations")
    frame = frame.drop_duplicates().reset_index(drop=True)
    if frame.duplicated(["symbol", "ts", "available_ts"]).any():
        raise ValueError("Source has conflicting values for the same observation and availability")
    return frame.sort_values(["symbol", "available_ts", "ts"], kind="stable", ignore_index=True)


def _within(base: Path, path: Path) -> Path:
    if not path.resolve().is_relative_to(base.resolve()):
        raise ValueError("External dataset path escapes its configured data root")
    return path


def _immutable_bytes(path: Path, body: bytes) -> None:
    if path.exists():
        if path.read_bytes() != body:
            raise ValueError("Immutable source artifact already exists with different content")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f".{uuid4().hex}.tmp")
    try:
        with temporary.open("xb") as handle:
            handle.write(body)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def import_free_source(root: Path, descriptor: FreeSource | dict[str, Any],
                       *, fetch: Callable[[str], bytes] | None = None) -> ExternalRelease:
    source = FreeSource.model_validate(descriptor.model_dump() if isinstance(descriptor, FreeSource) else descriptor)
    known = set(load_universe(root).symbols)
    if set(source.symbols) - known:
        raise ValueError("External data may only target the fixed universe")
    config = load_data_config(root)
    paths = paths_for(root)
    if (paths.data_dir.is_relative_to(paths.locked_dir) or paths.locked_dir.is_relative_to(paths.data_dir)):
        raise ValueError("Open and locked data roots must be separate")
    body = _fetch_public(source.url, source.max_bytes) if fetch is None else fetch(source.url)
    if not isinstance(body, bytes) or not body or len(body) > source.max_bytes:
        raise ValueError("Source must provide nonempty bytes within max_bytes")
    raw_frame = _parse(source, body)
    start, end = midnight_ms(config.window_start), midnight_ms(config.window_end + timedelta(days=1))
    frame = raw_frame.loc[raw_frame["available_ts"].between(start, end - 1)].copy()
    if frame.empty:
        raise ValueError("Source has no observations available within the configured archive window")
    source_hash = hashlib.sha256(body).hexdigest()
    description = source.model_dump(mode="json")
    descriptor_hash = json_hash(description)
    identity = json_hash({"format": 1, "source_sha256": source_hash, "descriptor_sha256": descriptor_hash,
                          "window_start": str(config.window_start), "window_end": str(config.window_end),
                          "holdout_start": str(config.holdout_start)})
    dataset = f"free_{source.slug}_{identity[:24]}"
    columns = {"ts": "int64", "available_ts": "int64", **dict.fromkeys(source.value_columns, "float64")}
    registry_dir = _within(paths.data_dir, paths.data_dir / "external")
    raw_path = _within(paths.locked_dir, paths.locked_dir / "external" / "raw" / f"{source_hash}.{source.format}")
    descriptor_path = _within(paths.data_dir, registry_dir / "releases" / dataset / "source.json")
    with FileLock(registry_dir / "catalog.lock", stale_seconds=3600, timeout=30):
        existing = catalog(root)
        _immutable_bytes(raw_path, body)
        _immutable_bytes(descriptor_path, (canonical_json(description) + "\n").encode("utf-8"))
        manifest_path = paths.data_dir / "manifest.jsonl"
        entries = read_latest(manifest_path)
        partitions = {}
        empty_months = []
        for symbol in source.symbols:
            for month in month_starts(config.window_start, config.window_end):
                month_name = f"{month:%Y-%m}"
                locked = month >= config.holdout_start
                base = paths.locked_dir if locked else paths.data_dir
                path = _within(base, base / "parquet" / dataset / symbol / f"{month_name}.parquet")
                lower, upper = midnight_ms(month), midnight_ms(next_month(month))
                monthly = frame.loc[(frame["symbol"] == symbol) & frame["available_ts"].between(lower, upper - 1), list(columns)]
                monthly = monthly.astype(columns).reset_index(drop=True)
                key = (dataset, symbol, month_name)
                if path.exists():
                    try:
                        pd.testing.assert_frame_equal(pd.read_parquet(path), monthly, check_exact=True)
                    except AssertionError as error:
                        raise ValueError("Immutable external partition changed") from error
                else:
                    if key in entries:
                        raise ValueError("Registered immutable external partition is missing")
                    write_parquet(monthly, path)
                digest = file_digest(path)
                partitions[f"{symbol}/{month_name}"] = digest
                if monthly.empty:
                    empty_months.append(f"{symbol}/{month_name}")
                if key in entries:
                    entry = entries[key]
                    if (entry.parquet_sha256 != digest or entry.zone_dir != ("locked" if locked else "data")
                            or entry.source_fingerprint != identity):
                        raise ValueError("Immutable external manifest does not match the source release")
                    continue
                present = set(monthly["available_ts"] // 86_400_000)
                first_day = max(lower, start) // 86_400_000
                last_day = min(upper, end) // 86_400_000
                missing = [(date(1970, 1, 1) + timedelta(days=day)).isoformat()
                           for day in range(first_day, last_day) if day not in present]
                append_entry(manifest_path, ManifestEntry(
                    dataset=dataset, symbol=symbol, month=month_name, zone_dir="locked" if locked else "data",
                    path=str(path), rows=len(monthly), first_ts=int(monthly["ts"].min()) if len(monthly) else None,
                    last_ts=int(monthly["ts"].max()) if len(monthly) else None, sources=[source.url], missing_days=missing,
                    checksum_ok=True, written_at=utcnow(), source_fingerprint=identity, parquet_sha256=digest,
                ))
        release = ExternalRelease(
            dataset=dataset, data_release_id=identity, source_sha256=source_hash, descriptor_sha256=descriptor_hash,
            descriptor=description, columns=columns, symbols=source.symbols, raw_path=str(raw_path),
            descriptor_path=str(descriptor_path), partitions=partitions, rows=len(frame),
            quality={"partition_clock": "available_ts", "empty_months": empty_months,
                     "rows_outside_window": len(raw_frame) - len(frame),
                     "first_available_ts": int(frame["available_ts"].min()),
                     "last_available_ts": int(frame["available_ts"].max()),
                     "raw_storage": "locked", "revision_policy": source.revision_policy},
        )
        record = release.model_dump(mode="json")
        prior = next((item for item in existing if item["dataset"] == dataset), None)
        if prior is not None and canonical_json(prior) != canonical_json(record):
            raise ValueError("Immutable release metadata changed")
        release_path = _within(paths.data_dir, descriptor_path.with_name("release.json"))
        _immutable_bytes(release_path, (canonical_json(record) + "\n").encode("utf-8"))
        if prior is None:
            atomic_write_json(registry_dir / "catalog.json", {"version": 1, "releases": [*existing, record]})
        return release
