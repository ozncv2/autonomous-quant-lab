"""Validated monthly records; the latest record for a dataset/symbol/month wins."""

from datetime import datetime
import hashlib
from pathlib import Path
import threading
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from lab.store import FileLock, append_jsonl_many, read_jsonl
from lab.timeutil import as_utc


class ManifestEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset: str
    symbol: str
    month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    zone_dir: Literal["data", "locked"]
    path: str
    rows: int = Field(ge=0)
    first_ts: int | None
    last_ts: int | None
    sources: list[str]
    missing_days: list[str]
    checksum_ok: bool
    written_at: datetime
    source_fingerprint: str | None = None
    parquet_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    empty_snapshots: dict[str, int] = Field(default_factory=dict)

    @field_validator("written_at")
    @classmethod
    def utc_timestamp(cls, value: datetime) -> datetime:
        return as_utc(value)


_APPEND_LOCK = threading.Lock()


def read_latest(path: Path) -> dict[tuple[str, str, str], ManifestEntry]:
    entries = {}
    for record in read_jsonl(path):
        entry = ManifestEntry.model_validate(record)
        entries[(entry.dataset, entry.symbol, entry.month)] = entry
    return entries


def file_digest(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def append_entry(path: Path, entry: ManifestEntry) -> None:
    if entry.parquet_sha256 is None and Path(entry.path).is_file():
        entry = entry.model_copy(update={"parquet_sha256": file_digest(Path(entry.path))})
    with _APPEND_LOCK, FileLock(path.with_suffix(".lock"), stale_seconds=3600):
        append_jsonl_many(path, [entry.model_dump(mode="json", exclude_unset=True)])


def seal_manifest(root: Path) -> int:
    """Commit byte digests for imported months that predate content-addressed runs."""
    from lab.paths import paths_for

    paths = paths_for(root)
    manifest = paths.data_dir / "manifest.jsonl"
    if not manifest.is_file():
        raise ValueError(f"Veri manifesti bulunamadı: {manifest}")
    entries = read_latest(manifest)
    changes = {}
    for key, entry in entries.items():
        if entry.parquet_sha256 is None:
            base = paths.locked_dir if entry.zone_dir == "locked" else paths.data_dir
            path = base / "parquet" / entry.dataset / entry.symbol / f"{entry.month}.parquet"
            changes[key] = entry.model_copy(update={"parquet_sha256": file_digest(path)})
    if changes:
        with _APPEND_LOCK, FileLock(manifest.with_suffix(".lock"), stale_seconds=3600):
            current = read_latest(manifest)
            if any(current.get(key) != entries[key] for key in changes):
                raise ValueError("Mühürleme sırasında veri manifesti değişti, yeniden deneyin.")
            append_jsonl_many(manifest, [
                entry.model_dump(mode="json", exclude_unset=True) for entry in changes.values()
            ])
    return len(changes)


def print_summary(root: Path) -> None:
    from lab.paths import paths_for

    entries = read_latest(paths_for(root).data_dir / "manifest.jsonl")
    print("dataset symbol months rows data locked")
    if not entries:
        print("Henüz veri yok.")
        return
    totals = {}
    for entry in entries.values():
        counts = totals.setdefault((entry.dataset, entry.symbol), {"months": 0, "rows": 0, "data": 0, "locked": 0})
        counts["months"] += 1
        counts["rows"] += entry.rows
        counts[entry.zone_dir] += 1
    for (dataset, symbol), counts in sorted(totals.items()):
        print(f"{dataset} {symbol} {counts['months']} {counts['rows']} {counts['data']} {counts['locked']}")
