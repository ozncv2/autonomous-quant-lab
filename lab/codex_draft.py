"""Have Codex draft a new hypothesis, so the analyst only reviews and submits it.

Drafting is the most expensive part of the analyst's work. Codex runs on its own accounts, so a
draft costs nothing against the Claude usage limit. Any failure here leaves no draft, and the
analyst then writes the hypothesis itself as before.
"""

from collections.abc import Callable
import json
import os
from pathlib import Path
import re
import subprocess
from uuid import uuid4

from lab.config import load_system_config
from lab.context import build_context
from lab.timeutil import utcnow


FILES = {"card": "codex_draft_card.json", "spec": "codex_spec.json",
         "decision": "codex_decision.json", "notes": "codex_notes.md"}


def _blocks(text: str) -> dict[str, str]:
    found = {}
    for language, label, body in re.findall(r"```(\w+)[ \t]*(\w*)\r?\n(.*?)```", text, re.S):
        key = label or ("notes" if language == "markdown" else "")
        if key in FILES and key not in found:
            found[key] = body.strip() + "\n"
    return found


def make_draft(root: Path, *, run: Callable = subprocess.run) -> str | None:
    """Write the draft files into scratch/. Returns a note for the event log, or None if not tried."""
    config = load_system_config(root).codex
    scratch = root / "scratch"
    if not config.draft_new_hypothesis or (scratch / FILES["card"]).is_file():
        return None
    script = Path(os.path.expandvars(os.path.expanduser(config.route_script)))
    if not script.is_file():
        return f"Codex draft skipped: {script} not found"
    task = root / ".codex-tasks" / f"draft-{utcnow():%Y%m%d-%H%M%S}-{uuid4().hex[:6]}"
    try:
        task.mkdir(parents=True)
        (task / "briefing.md").write_text(build_context(root, "analyst"), encoding="utf-8")
        plan = task / "plan.md"
        template = (root / "prompts" / "codex_draft_new.md").read_text(encoding="utf-8")
        plan.write_text(template.replace("{{briefing}}", (task / "briefing.md").relative_to(root).as_posix()),
                        encoding="utf-8")
        done = run(
            ["pwsh", "-NoProfile", "-File", str(script), "run", "-PlanFile", str(plan),
             "-WorkDir", str(root), "-Kind", "research", "-Model", config.model, "-Effort", config.effort],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=config.timeout_minutes * 60,
        )
        line = next((row for row in reversed(done.stdout.splitlines()) if row.startswith("RESULT_JSON:")), None)
        if line is None:
            return f"Codex draft failed: no result (exit {done.returncode})"
        result = json.loads(line.removeprefix("RESULT_JSON:"))
        if result.get("exitCode") != 0:
            return f"Codex draft unavailable: {result.get('status')} (exit {result.get('exitCode')})"
        blocks = _blocks(Path(result["lastMessage"]).read_text(encoding="utf-8"))
        missing = [key for key in ("card", "spec", "decision") if key not in blocks]
        if missing:
            return f"Codex draft unusable: missing {', '.join(missing)}"
        for key in ("card", "spec", "decision"):
            if not isinstance(json.loads(blocks[key]), dict):
                return f"Codex draft unusable: {key} is not a JSON object"
        scratch.mkdir(exist_ok=True)
        for key, body in blocks.items():
            (scratch / FILES[key]).write_text(body, encoding="utf-8", newline="\n")
        return f"Codex draft ready ({config.model}/{config.effort}, account {result.get('account')})"
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        return f"Codex draft failed: {type(error).__name__}: {error}"[:300]
