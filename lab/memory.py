"""Read the latest lesson revisions and track research memory curation."""

from dataclasses import dataclass
from datetime import datetime
import re

from lab.paths import Paths
from lab.schemas import Lesson
from lab.store import atomic_write_json, read_json, read_jsonl
from lab.timeutil import to_iso


def _latest_lessons(rows: list[dict]) -> list[Lesson]:
    """One row per id, newest first. Append order breaks timestamp ties."""
    latest = {}
    for row in reversed(rows):
        if row["lesson_id"] not in latest:
            latest[row["lesson_id"]] = Lesson.model_validate(row)
    return sorted(latest.values(), key=lambda lesson: lesson.ts, reverse=True)


def load_lessons(paths: Paths) -> list[Lesson]:
    return _latest_lessons(read_jsonl(paths.lessons))


@dataclass(frozen=True)
class LessonHistory:
    """Current rows and the original text saved for each replacement link."""

    latest: dict[str, Lesson]
    predecessors: dict[str, dict[str, str | None]]

    @classmethod
    def read(cls, paths: Paths) -> "LessonHistory":
        rows = read_jsonl(paths.lessons)
        latest = {item.lesson_id: item for item in _latest_lessons(rows)}
        active_text: dict[str, str] = {}
        predecessors: dict[str, dict[str, str | None]] = {}
        for row in rows:
            lesson_id = row["lesson_id"]
            if row.get("status", "active") == "active":
                active_text[lesson_id] = row["text"]
            if merged_ids := row.get("supersedes"):
                # Legacy merges only recorded the link on the new lesson.
                originals = predecessors.setdefault(lesson_id, {})
                for old_id in merged_ids:
                    originals.setdefault(old_id, active_text.get(old_id))
            if successor := row.get("retired_by"):
                originals = predecessors.setdefault(successor, {})
                if row.get("status") == "retired" or lesson_id not in originals:
                    originals[lesson_id] = active_text.get(lesson_id, row["text"])
        return cls(latest, predecessors)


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
        missing = set(re.findall(r"L-\d{4,}(?!\d)", self.summary)) - self.active_ids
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
