"""The cycle's small, replaceable git boundary."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import subprocess

from lab.config import load_system_config
from lab.paths import paths_for
from lab.schemas import Event
from lab.store import FileLock, append_jsonl
from lab.timeutil import utcnow


@dataclass(frozen=True)
class GitResult:
    committed: bool
    pushed: bool = False
    error: str = ""


def git_commit_push(root: Path, message: str, *, run: Callable = subprocess.run) -> GitResult:
    def command(*args: str, input: str | None = None):
        return run(["git", *args], cwd=root, input=input, capture_output=True,
                   text=True, encoding="utf-8")

    def checked(*args: str, input: str | None = None):
        result = command(*args, input=input)
        if result.returncode:
            raise RuntimeError(f"git {' '.join(args)}: {result.stderr.strip()}")
        return result

    checked("add", "-A")
    staged = command("diff", "--cached", "--quiet")
    if staged.returncode == 0:
        return GitResult(committed=False)
    if staged.returncode != 1:
        raise RuntimeError(f"git diff --cached --quiet: {staged.stderr.strip()}")
    checked("commit", "-F", "-", input=message)
    config = load_system_config(root)
    if not config.loop.git_push_each_cycle:
        return GitResult(committed=True)
    try:
        checked("push", "origin", "HEAD")
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        paths = paths_for(root)
        with FileLock(paths.lock, stale_seconds=config.loop.lock_stale_seconds):
            append_jsonl(paths.events, Event(ts=utcnow(), type="error", actor="orchestrator",
                                           message=f"Git push failed: {error}"))
        return GitResult(committed=True, error=str(error))
    return GitResult(committed=True, pushed=True)
