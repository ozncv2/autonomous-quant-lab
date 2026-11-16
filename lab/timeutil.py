"""Timezone-aware timestamp helpers."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo


def as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware")
    return dt.astimezone(UTC)


def utcnow() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def to_iso(dt: datetime) -> str:
    return as_utc(dt).isoformat().replace("+00:00", "Z")


def to_istanbul(dt: datetime) -> datetime:
    return as_utc(dt).astimezone(ZoneInfo("Europe/Istanbul"))
