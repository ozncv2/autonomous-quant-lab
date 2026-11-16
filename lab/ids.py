"""Compute the next IDs; callers hold the shared state lock when allocating."""

from collections.abc import Iterable
from pathlib import Path
import re

from lab.paths import paths_for
from lab.store import read_jsonl


def _next(kind: str, width: int, values: Iterable[str]) -> str:
    numbers = [
        int(match.group(1))
        for value in values
        if (match := re.fullmatch(rf"{kind}-(\d+)", value))
    ]
    return f"{kind}-{max(numbers, default=0) + 1:0{width}d}"


def next_hypothesis_id(root: Path) -> str:
    paths = paths_for(root)
    return _next("H", 4, (path.name for path in paths.research.glob("H-*") if path.is_dir()))


def next_id(root: Path, kind: str) -> str:
    paths = paths_for(root)
    if kind == "D":
        return _next(kind, 6, (row["decision_id"] for row in read_jsonl(paths.decisions)))
    if kind == "R":
        return _next(kind, 6, (row["run_id"] for row in read_jsonl(paths.ledger)))
    if kind == "L":
        return _next(kind, 4, (row["lesson_id"] for row in read_jsonl(paths.lessons)))
    if kind == "Q":
        return _next(kind, 4, (
            row["question_id"]
            for path in paths.research.glob("*/questions.jsonl")
            for row in read_jsonl(path)
        ))
    if kind == "RC":
        return _next(kind, 4, (path.stem for path in paths.research.glob("*/results/RC-*.json")))
    raise ValueError(f"Unknown ID kind: {kind}; expected D, R, Q, L, or RC")
