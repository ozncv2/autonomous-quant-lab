import json
from types import SimpleNamespace

from lab import codex_draft
from lab.gitops import GitResult
from lab.orchestrator import run_cycle
from lab.paths import paths_for
from lab.store import read_jsonl


REPLY = """Idea in two sentences.

```json card
{"title": "T"}
```

```json spec
{"hypothesis_id": "H-NEW"}
```

```json decision
{"kind": "new_hypothesis"}
```

```markdown notes
Why now.
```
"""


def setup(root, reply=REPLY, exit_code=0, result_extra: dict | None = None):
    script = root / "codex-route.ps1"
    script.write_text("", encoding="utf-8")
    config = (root / "config" / "system.toml")
    text = config.read_text(encoding="utf-8")
    start = text.index('route_script = "')
    end = text.index("\n", start)
    config.write_text(text[:start] + f'route_script = "{script.as_posix()}"' + text[end:], encoding="utf-8")
    (root / "prompts").mkdir(exist_ok=True)
    (root / "prompts" / "codex_draft_new.md").write_text(
        "PLAN | {{analyst_rules}} | {{example}} | {{unknown}} | {{briefing}}", encoding="utf-8")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        message = root / "last-message.md"
        message.write_text(reply, encoding="utf-8")
        result = {"status": "ok" if exit_code == 0 else "all_full", "exitCode": exit_code,
                  "account": "hesap1", "lastMessage": str(message),
                  "provider": "codex", "model": "gpt-6.2-astra", "effort": "max"}
        result.update(result_extra or {})
        return SimpleNamespace(returncode=exit_code, stdout="log\nRESULT_JSON: " + json.dumps(result) + "\n")
    return calls, run


def test_a_draft_is_written_from_the_codex_reply(tmp_root):
    calls, run = setup(tmp_root)
    note = codex_draft.make_draft(tmp_root, run=run)
    assert note.startswith("Codex draft ready") and "hesap1" in note
    assert "gpt-6.2-astra/max" in note
    scratch = tmp_root / "scratch"
    assert json.loads((scratch / "codex_draft_card.json").read_text(encoding="utf-8")) == {"title": "T"}
    assert json.loads((scratch / "codex_spec.json").read_text(encoding="utf-8"))["author_model"] == "gpt-6.2-astra"
    assert json.loads((scratch / "codex_decision.json").read_text(encoding="utf-8"))["model"] == "gpt-6.2-astra"
    assert (scratch / "codex_notes.md").read_text(encoding="utf-8") == "Why now.\n"
    command = calls[0]
    assert command[command.index("-Kind") + 1] == "research" and command[command.index("-Model") + 1] == "astra"
    plan = (tmp_root / ".codex-tasks").glob("draft-*/plan.md")
    text = next(plan).read_text(encoding="utf-8")
    # One self-contained message: the briefing is inlined, so Codex has nothing to look up.
    assert text.startswith("PLAN | (not available) | (not available) | {{unknown}} | # Brifing")
    assert "## Kayıt alanları" in text and not list((tmp_root / ".codex-tasks").glob("draft-*/briefing.md"))
    # An existing draft is not replaced.
    assert codex_draft.make_draft(tmp_root, run=run) is None and len(calls) == 1


def test_a_fallback_draft_is_labelled_with_the_model_that_wrote_it(tmp_root):
    reply = REPLY.replace('"hypothesis_id": "H-NEW"', '"hypothesis_id": "H-NEW", "author_model": "astra"')
    reply = reply.replace('"kind": "new_hypothesis"', '"kind": "new_hypothesis", "model": "astra"')
    _, run = setup(tmp_root, reply=reply,
                   result_extra={"provider": "antigravity", "model": "gemini-4-neon-xhigh"})
    note = codex_draft.make_draft(tmp_root, run=run)
    assert "antigravity account hesap1" in note and "fallback from astra" in note
    scratch = tmp_root / "scratch"
    assert json.loads((scratch / "codex_spec.json").read_text(encoding="utf-8"))["author_model"] == "gemini-4-neon-xhigh"
    assert json.loads((scratch / "codex_decision.json").read_text(encoding="utf-8"))["model"] == "gemini-4-neon-xhigh"


def test_no_draft_when_codex_is_unavailable_or_the_reply_is_incomplete(tmp_root):
    _, run = setup(tmp_root, exit_code=3)
    assert "unavailable" in codex_draft.make_draft(tmp_root, run=run)
    _, run = setup(tmp_root, reply="```json card\n{}\n```")
    assert "missing spec, decision" in codex_draft.make_draft(tmp_root, run=run)
    assert not (tmp_root / "scratch" / "codex_draft_card.json").exists()


def test_the_cycle_asks_for_a_draft_only_for_a_new_hypothesis(tmp_root, draft):
    from tests.test_orchestrator import agent_result, prompts
    from lab.registry import register_hypothesis
    prompts(tmp_root)
    asked = []

    def runner(call):
        register_hypothesis(tmp_root, draft)
        return agent_result(tmp_root)

    def drafter(root):
        asked.append(root)
        return "Codex draft ready (test)"

    git = lambda root, message: GitResult(committed=True, pushed=True)
    assert run_cycle(tmp_root, runner=runner, git=git, drafter=drafter).action == "analyst_new"
    assert asked == [tmp_root]
    events = read_jsonl(paths_for(tmp_root).events)
    assert any(event["type"] == "info" and event["message"] == "Codex draft ready (test)" for event in events)
