from pathlib import Path

from lab.config import load_system_config


ROOT = Path(__file__).resolve().parents[1]


def test_the_analyst_cannot_run_code_or_backtests():
    tools = load_system_config(ROOT).agents.analyst_tools
    commands = [tool for tool in tools if tool.startswith("Bash(")]
    # Only record-keeping lab subcommands: no scripts, no backtest, leak check, data or cycle.
    assert commands and all(tool.startswith("Bash(.venv/Scripts/python -m lab ") for tool in commands)
    allowed = {tool.split()[3] for tool in commands}
    assert allowed == {"validate", "similar", "register", "add-spec", "answer", "decide", "lesson", "lesson-show",
                       "transition"}
    assert not any(name in tool for tool in tools for name in ("scratch/*)", "scratch/**", "research/**"))
    writes = [tool for tool in tools if tool.startswith(("Write(", "Edit("))]
    assert all(tool.endswith(("scratch/*.json)", "state/summary.md)")) for tool in writes)


def test_every_agent_that_writes_files_has_an_edit_rule():
    # Claude Code grants file writes through Edit(...) rules; a Write(...) rule alone is denied.
    agents = load_system_config(ROOT).agents
    for name in ("analyst", "developer", "auditor"):
        tools = getattr(agents, f"{name}_tools")
        writes = {tool[len("Write("):] for tool in tools if tool.startswith("Write(")}
        edits = {tool[len("Edit("):] for tool in tools if tool.startswith("Edit(")}
        assert writes <= edits, (name, writes - edits)


def test_every_agent_is_denied_holdout_records():
    agents = load_system_config(ROOT).agents
    protected = {
        "Read(research/*/holdout_v*.json)", "Read(research/*/demoya_hazir.md)",
        "Read(STATUS.md)", "Read(state/ledger.jsonl)",
    }
    assert protected <= set(agents.disallowed_tools)
    for name in ("analyst", "developer", "auditor"):
        assert protected.isdisjoint(getattr(agents, f"{name}_tools"))
