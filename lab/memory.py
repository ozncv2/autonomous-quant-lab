"""Read the latest lesson revisions and track research memory curation."""

from dataclasses import dataclass
from datetime import datetime
import re

from lab.paths import Paths
from lab.schemas import Lesson
from lab.store import atomic_write_json, read_json, read_jsonl
from lab.timeutil import to_iso


def load_lessons(paths: Paths) -> list[Lesson]:
    """One row per id, newest first. Append order breaks timestamp ties."""
    latest = {}
    for row in reversed(read_jsonl(paths.lessons)):
        if row["lesson_id"] not in latest:
            latest[row["lesson_id"]] = Lesson.model_validate(row)
    return sorted(latest.values(), key=lambda lesson: lesson.ts, reverse=True)


def load_curation(paths: Paths) -> dict:
    return read_json(paths.memory_curation) if paths.memory_curation.is_file() else {}


def tours_until_curation(state: dict, resting: int, interval: int) -> int | None:
    if interval <= 0:
        return None
    return max(0, interval - (resting - state.get("resting_at_last", 0)))


@dataclass(frozen=True)
class MemorySnapshot:
    active_ids: set[str]
    summary: str | None

    @classmethod
    def read(cls, paths: Paths) -> "MemorySnapshot":
        return cls(
            {lesson.lesson_id for lesson in load_lessons(paths) if lesson.status == "active"},
            paths.summary.read_text(encoding="utf-8") if paths.summary.is_file() else None,
        )

    @property
    def words(self) -> int:
        return len((self.summary or "").split())

    def curation_error(self, before: "MemorySnapshot") -> str | None:
        if self.summary is None:
            return "state/summary.md is missing"
        if self.words > 2000:
            return f"summary has {self.words} words (maximum 2000)"
        missing = set(re.findall(r"L-\d{4}(?!\d)", self.summary)) - self.active_ids
        if missing:
            return "summary cites unknown or retired lessons: " + ", ".join(sorted(missing))
        if len(self.active_ids) > len(before.active_ids):
            return "active lesson count increased"
        return None


def record_curation(paths: Paths, before: MemorySnapshot, after: MemorySnapshot,
                    resting: int, ok: bool, at: datetime) -> None:
    """Save a finished attempt while the caller holds the shared state lock."""
    ts = to_iso(at)
    attempt = {
        "ts": ts, "ok": ok, "resting": resting,
        "active_lessons_before": len(before.active_ids), "active_lessons_after": len(after.active_ids),
        "summary_words_before": before.words, "summary_words_after": after.words,
    }
    history = load_curation(paths).get("history", [])
    atomic_write_json(paths.memory_curation, {
        "last_ts": ts, "last_ok": ok, "resting_at_last": resting, "history": [*history[-19:], attempt],
    })
