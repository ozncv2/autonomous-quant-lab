from dataclasses import replace
from datetime import UTC, datetime
import json
from pathlib import PureWindowsPath
import sys

import pytest

from lab.agents import AgentCall, _locked_read_rule, run_claude
from lab.config import load_system_config
from lab.paths import paths_for


def call(root, timeout=10):
    return AgentCall("analyst", "Türkçe prompt: İstanbul", "test-model", "high", ("Read",),
                     ("WebFetch",), timeout, root)


def executable(root, payload, *, stderr="", exit_code=0, sleep=False):
    path = root / "fake_claude.py"
    path.write_text(
        "import json, sys, time\n"
        "prompt = sys.stdin.buffer.read().decode('utf-8')\n"
        "print('[claude-code:unrecognized_model]', flush=True)\n"
        f"print({stderr!r}, file=sys.stderr, flush=True)\n"
        + ("time.sleep(30)\n" if sleep else "")
        + f"payload = {payload!r}\n"
        "payload['stdin'] = prompt\n"
        "payload['args'] = sys.argv[1:]\n"
        "print(json.dumps(payload, ensure_ascii=False), flush=True)\n"
        f"sys.exit({exit_code})\n", encoding="utf-8",
    )
    return (sys.executable, "-X", "utf8", str(path))


def test_runner_parses_last_json_ignores_warnings_and_passes_prompt_via_stdin(data_root):
    command = executable(data_root, {"type": "result", "is_error": False, "result": "Tamam İstanbul",
                                     "total_cost_usd": 0.12, "session_id": "session-1"},
                         stderr="[claude-code:unrecognized_model]")
    result = run_claude(call(data_root), claude_exe=command)
    assert result.ok and result.exit_code == 0 and not result.timed_out and not result.rate_limited
    assert result.text == "Tamam İstanbul" and result.cost_usd == 0.12 and result.session_id == "session-1"
    assert result.duration_s > 0 and result.resume_at is None
    assert result.raw_stdout_path.parent == paths_for(data_root).data_dir / "agent_runs"
    output = result.raw_stdout_path.read_text(encoding="utf-8")
    saved = json.loads(output.splitlines()[-1])
    assert saved["stdin"] == call(data_root).prompt and call(data_root).prompt not in saved["args"]
    assert saved["args"] == ["-p", "--agent", "analyst", "--model", "test-model", "--effort", "high",
                             "--output-format", "json", "--permission-mode", "dontAsk",
                             "--allowedTools", "Read", "--disallowedTools", "WebFetch",
                             _locked_read_rule(paths_for(data_root).locked_dir),
                             "--tools", "Bash,Edit,Glob,Grep,Read,Write,Agent,ToolSearch,WebFetch,WebSearch",
                             "--disable-slash-commands", "--strict-mcp-config",
                             "--settings", str(data_root / "config" / "agent_settings.json")]
    assert result.raw_stdout_path.with_suffix(".stderr.txt").read_text().strip().startswith("[claude-code:")


def test_locked_read_rule_normalizes_windows_drive():
    assert _locked_read_rule(PureWindowsPath("G:/synthetic_locked")) == "Read(//g/synthetic_locked/**)"


@pytest.mark.parametrize("role", ["analyst", "developer", "auditor"])
def test_command_denies_configured_locked_path_and_holdout_records(data_root, monkeypatch, role):
    locked = data_root / "another locked folder"
    monkeypatch.setenv("LAB_LOCKED_DIR", str(locked))
    agents = load_system_config(data_root).agents
    allowed = tuple(getattr(agents, f"{role}_tools"))
    denied = tuple(tool for tool in agents.disallowed_tools if tool not in allowed)
    command = executable(data_root, {"type": "result", "is_error": False, "result": "ok"})
    result = run_claude(replace(call(data_root), agent=role, allowed_tools=allowed, disallowed_tools=denied),
                        claude_exe=command)
    args = json.loads(result.raw_stdout_path.read_text(encoding="utf-8").splitlines()[-1])["args"]
    rules = args[args.index("--disallowedTools") + 1:args.index("--tools")]
    assert set(rules) >= {
        _locked_read_rule(locked), "Read(research/*/holdout_v*.json)", "Read(research/*/demoya_hazir.md)",
        "Read(STATUS.md)", "Read(state/ledger.jsonl)",
    }


def test_agent_settings_flag_is_omitted_without_the_file(data_root):
    (data_root / "config" / "agent_settings.json").unlink()
    command = executable(data_root, {"type": "result", "is_error": False, "result": "ok"})
    result = run_claude(call(data_root), claude_exe=command)
    saved = json.loads(result.raw_stdout_path.read_text(encoding="utf-8").splitlines()[-1])
    assert "--settings" not in saved["args"]


@pytest.mark.parametrize("is_error,exit_code", [(True, 0), (False, 7), (True, 7)])
def test_agent_error_and_nonzero_exit_are_unsuccessful(data_root, is_error, exit_code):
    command = executable(data_root, {"type": "result", "is_error": is_error, "result": "Task failed"},
                         exit_code=exit_code)
    result = run_claude(call(data_root), claude_exe=command)
    assert not result.ok and result.exit_code == exit_code and not result.rate_limited


@pytest.mark.parametrize("payload,stderr", [
    ({"api_error_status": 429, "is_error": False, "result": "Reset 2027-01-02T03:04:05Z"}, ""),
    ({"is_error": True, "result": "Usage LIMIT reached; resets 4pm"}, ""),
    ({"is_error": True, "result": "Error"}, "Overloaded until 2027-01-02T03:04:05+00:00"),
    ({"is_error": True, "result": "rate limit reached"}, ""),
])
def test_rate_limits_and_best_effort_reset_time(data_root, payload, stderr):
    command = executable(data_root, {"type": "result", **payload}, stderr=stderr)
    result = run_claude(call(data_root), claude_exe=command)
    assert result.rate_limited
    text = payload["result"] + stderr
    if "2027-01-02" in text:
        assert result.resume_at == datetime(2027, 1, 2, 3, 4, 5, tzinfo=UTC)
    elif "4pm" in text:
        assert result.resume_at.tzinfo == UTC
        assert result.resume_at > datetime.now(UTC)
        assert result.resume_at.astimezone().hour == 16
    else:
        assert result.resume_at is None


def test_timeout_kills_process_and_saves_partial_output(data_root):
    command = executable(data_root, {"type": "result", "is_error": False}, sleep=True)
    result = run_claude(call(data_root, 1), claude_exe=command)
    assert result.timed_out and not result.ok and result.exit_code != 0
    assert result.duration_s < 15
    assert "unrecognized_model" in result.raw_stdout_path.read_text(encoding="utf-8")
    assert result.raw_stdout_path.with_suffix(".stderr.txt").is_file()


def test_missing_json_is_an_agent_error(data_root):
    script = data_root / "no_json.py"
    script.write_text("print('just a warning')\n", encoding="utf-8")
    result = run_claude(replace(call(data_root), agent="developer"),
                        claude_exe=(sys.executable, str(script)))
    assert not result.ok and result.exit_code == 0 and "JSON" in result.text
