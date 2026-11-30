"""Run one headless agent task and retain its complete process output."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path, PurePath
import re
import shutil
import signal
import subprocess
import time

from lab.config import load_system_config
from lab.paths import paths_for
from lab.timeutil import as_utc


@dataclass(frozen=True)
class AgentCall:
    agent: str
    prompt: str
    model: str
    effort: str
    allowed_tools: tuple[str, ...]
    disallowed_tools: tuple[str, ...]
    timeout_s: int | None  # None: wait for the agent without a time limit
    cwd: Path


@dataclass(frozen=True)
class AgentResult:
    ok: bool
    exit_code: int | None
    timed_out: bool
    rate_limited: bool
    resume_at: datetime | None
    text: str
    cost_usd: float | None
    duration_s: float
    session_id: str | None
    raw_stdout_path: Path


def _resume_at(text: str) -> datetime | None:
    for match in re.finditer(
        r"\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:[Zz]|[+-]\d{2}:\d{2})?", text,
    ):
        try:
            value = datetime.fromisoformat(match.group().upper())
            return as_utc(value if value.tzinfo is not None else value.astimezone())
        except ValueError:
            continue
    match = re.search(r"\bresets\s+(1[0-2]|0?[1-9])\s*(am|pm)\b", text, re.IGNORECASE)
    if match:
        local = datetime.now().astimezone()
        hour = int(match[1]) % 12 + (12 if match[2].lower() == "pm" else 0)
        reset = local.replace(hour=hour, minute=0, second=0, microsecond=0)
        if reset <= local:
            reset += timedelta(days=1)
        return reset.astimezone(UTC)
    return None


def _kill_tree(process: subprocess.Popen) -> None:
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
        finally:
            if process.poll() is None:
                process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _locked_read_rule(directory: PurePath) -> str:
    path = directory.as_posix()
    if directory.drive.endswith(":"):
        path = directory.drive[0].lower() + path[2:]
    return f"Read(//{path.strip('/')}/**)"


def run_claude(
    call: AgentCall, *, claude_exe: str | Path | Sequence[str] | None = None,
) -> AgentResult:
    """The executable override accepts a command prefix for offline process tests."""
    from lab.native.settings import refuse_external_provider
    refuse_external_provider(call.cwd)
    config = load_system_config(call.cwd)
    if claude_exe is None:
        claude_exe = shutil.which(config.agents.claude_command)
        if claude_exe is None:
            raise FileNotFoundError(f"Agent executable not found: {config.agents.claude_command}")
    paths = paths_for(call.cwd)
    command = ([str(claude_exe)] if isinstance(claude_exe, (str, Path)) else list(claude_exe))
    command.extend([
        "-p", "--agent", call.agent, "--model", call.model, "--effort", call.effort,
        "--output-format", "json", "--permission-mode", config.agents.permission_mode,
        "--allowedTools", *call.allowed_tools, "--disallowedTools", *call.disallowed_tools,
        _locked_read_rule(paths.locked_dir),
    ])
    # Every model request re-reads the tool and skill definitions the process loaded. An agent
    # gets only the built-in tools its role uses, no skills, and no MCP servers; what each tool
    # may touch is still decided by the allow and deny lists above.
    tools = ["Bash", "Edit", "Glob", "Grep", "Read", "Write"]
    if call.agent == "analyst":
        tools.extend(["Agent", "ToolSearch", "WebFetch", "WebSearch"])
    command.extend(["--tools", ",".join(tools), "--disable-slash-commands", "--strict-mcp-config"])
    # Headless agents must not inherit the human's interactive output style (for example
    # "Explanatory", which adds insight blocks to every report and wastes tokens).
    agent_settings = Path(call.cwd) / "config" / "agent_settings.json"
    if agent_settings.is_file():
        command.extend(["--settings", str(agent_settings)])
    run_dir = paths.data_dir / "agent_runs"
    run_dir.mkdir(parents=True, exist_ok=True)
    stem = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ") + f"-{call.agent}"
    stdout_path = run_dir / f"{stem}.json"
    stderr_path = run_dir / f"{stem}.stderr.txt"
    options = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {
        "start_new_session": True,
    }
    started = time.monotonic()
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, cwd=call.cwd,
                               env={**os.environ, "LAB_AGENT_TASK": "1"}, **options)
    timed_out = False
    try:
        stdout, stderr = process.communicate(call.prompt.encode("utf-8"), timeout=call.timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_tree(process)
        stdout, stderr = process.communicate(timeout=10)
    duration = time.monotonic() - started
    stdout_path.write_bytes(stdout)
    stderr_path.write_bytes(stderr)
    output = stdout.decode("utf-8", errors="replace")
    errors = stderr.decode("utf-8", errors="replace")
    payload = None
    for line in reversed(output.splitlines()):
        if line.startswith("{") and '"type"' in line:
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict):
                payload = value
                break
    if payload is None:
        payload = {"is_error": True, "result": "Agent did not return a JSON result"}
    is_error = bool(payload.get("is_error", False))
    text = str(payload.get("result") or "")
    error_text = f"{text}\n{errors}"
    rate_limited = payload.get("api_error_status") == 429 or (
        is_error and any(term in error_text.lower()
                         for term in ("rate limit", "usage limit", "limit reached", "overloaded"))
    )
    return AgentResult(
        ok=process.returncode == 0 and not is_error and not timed_out,
        exit_code=process.returncode, timed_out=timed_out, rate_limited=rate_limited,
        resume_at=_resume_at(error_text) if rate_limited else None, text=text,
        cost_usd=payload.get("total_cost_usd"), duration_s=duration,
        session_id=payload.get("session_id"), raw_stdout_path=stdout_path,
    )
