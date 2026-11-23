"""Validated monthly records; the latest record for a dataset/symbol/month wins."""

from datetime import datetime
from pathlib import Path
import threading
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from lab.store import atomic_write_text, read_jsonl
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


def append_entry(path: Path, entry: ManifestEntry) -> None:
    # Preserve the complete log prefix while atomically publishing the new line.
    with _APPEND_LOCK:
        previous = path.read_text(encoding="utf-8") if path.exists() else ""
        atomic_write_text(path, previous + entry.model_dump_json(
            exclude_unset=True,
        ) + "\n")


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
