"""Have Codex draft a new hypothesis, so the analyst only reviews and submits it.

Drafting is the most expensive part of the analyst's work. Codex runs on its own accounts, so a
draft costs nothing against the Claude usage limit. Any failure here leaves no draft, and the
analyst then writes the hypothesis itself as before.

Codex pays for every new token that enters its context, and it explores when it has to look
things up. The task is therefore one self-contained message: rules, contract, example, data
quality and briefing are inlined, so there is nothing left to read in the repository.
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
from lab.paths import paths_for
from lab.timeutil import utcnow


FILES = {"card": "codex_draft_card.json", "spec": "codex_spec.json",
         "decision": "codex_decision.json", "notes": "codex_notes.md"}
# Set by the registry, never written in a draft.
REGISTRY_FIELDS = ("id", "created", "updated", "status", "fingerprint", "similar_to",
                   "revision_count", "current_spec_version")


def _blocks(text: str) -> dict[str, str]:
    found = {}
    for language, label, body in re.findall(r"```(\w+)[ \t]*(\w*)\r?\n(.*?)```", text, re.S):
        key = label or ("notes" if language == "markdown" else "")
        if key in FILES and key not in found:
            found[key] = body.strip() + "\n"
    return found


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip() if path.is_file() else "(not available)"


def _example(root: Path, hid: str) -> str:
    """One accepted card and spec, compact and shaped like a draft."""
    paths = paths_for(root)
    card_path, spec_path = paths.card_path(hid), paths.spec_path(hid, 1)
    if not (card_path.is_file() and spec_path.is_file()):
        return "(not available)"
    card = {key: value for key, value in json.loads(card_path.read_text(encoding="utf-8")).items()
            if key not in REGISTRY_FIELDS}
    spec = {key: value for key, value in json.loads(spec_path.read_text(encoding="utf-8")).items()
            if key != "created"}
    spec["hypothesis_id"] = "H-NEW"
    compact = {"ensure_ascii": False, "separators": (",", ":")}
    return f"Card:\n{json.dumps(card, **compact)}\n\nSpec:\n{json.dumps(spec, **compact)}"


def build_task(root: Path) -> str:
    """The whole drafting task as one message."""
    config = load_system_config(root).codex
    values = {
        "author_model": config.model,
        "analyst_rules": _text(root / ".claude" / "agents" / "analyst.md"),
        "strategy_contract": _text(root / "templates" / "strategy.example.README.md"),
        "example": _example(root, config.example_hypothesis),
        "data_quality": _text(paths_for(root).state / "data_quality.md"),
        "briefing": build_context(root, "analyst"),
    }
    template = (root / "prompts" / "codex_draft_new.md").read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda match: values.get(match[1], match[0]), template)


def make_draft(root: Path, *, run: Callable = subprocess.run) -> str | None:
    """Write the draft files into scratch/. Returns a note for the event log, or None if not tried."""
    from lab.native.settings import refuse_external_provider
    refuse_external_provider(root)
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
        plan = task / "plan.md"
        plan.write_text(build_task(root), encoding="utf-8")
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
        documents = {}
        for key in ("card", "spec", "decision"):
            document = json.loads(blocks[key])
            if not isinstance(document, dict):
                return f"Codex draft unusable: {key} is not a JSON object"
            documents[key] = document
        actual_model = result.get("model")
        if actual_model:
            for key, field in (("spec", "author_model"), ("decision", "model")):
                document = documents[key]
                document[field] = actual_model
                blocks[key] = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
        scratch.mkdir(exist_ok=True)
        for key, body in blocks.items():
            (scratch / FILES[key]).write_text(body, encoding="utf-8", newline="\n")
        model = actual_model or config.model
        effort = result.get("effort") or config.effort
        provider = result.get("provider") or "codex"
        note = f"Codex draft ready ({model}/{effort}, {provider} account {result.get('account')})"
        if actual_model and config.model not in actual_model:
            note += f"; fallback from {config.model}"
        return note
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        return f"Codex draft failed: {type(error).__name__}: {error}"[:300]
