"""Workspace-local hook decisions and minimal native metadata observations.

The hook delegates permitted operations to existing Antigravity policy. Its
records are observations, not proof of authentication, reasoning effort, or an
operating-system sandbox. No caller can acquire controller authority here.
"""

import sys

sys.dont_write_bytecode = True

import argparse
from datetime import UTC, datetime
import hashlib
import ipaddress
import json
import ntpath
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import shlex
import stat
import tempfile
import tomllib
from urllib.parse import parse_qsl, urlsplit
from uuid import UUID

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))

from lab.native_disk import assert_allowed_path, resolve_allowed_executable, resolve_allowed_path
from lab.native_host import audit_launch_environment


EVENTS = ("SessionStart", "PreInvocation", "PreToolUse")
HOOK_NAME = "hyblock-native-control"
MAX_INPUT_BYTES = 1_048_576
MAX_RECORD_BYTES = 131_072
WORKER_TOOLS = frozenset({"finish", "search_web", "read_url_content"})
CLI_WORKER_TOOLS = frozenset({"finish"})
CLI_NONCE_ENV = "HYBLOCK_OPUS_NONCE"
CLI_ALLOWED_ROLES = {
    ("developer", "developer-neon"): "hyblock-developer-cli",
    ("audit", "audit-neon"): "hyblock-auditor-cli",
}
MALFORMED_DRIVE = re.compile(r"^[\\/]{2,}([A-Za-z]:[\\/].*)$")
MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._()/:-]{0,159}\Z")
LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".localdomain", ".lan", ".home", ".test", ".invalid")
CREDENTIAL_QUERY_KEYS = frozenset({
    "access_token", "api_key", "apikey", "authorization", "auth", "password", "passwd", "secret", "token",
})
ONBOARDING_FILES = frozenset({
    "AGENTS.md", "GEMINI.md", "ANTIGRAVITY_START.md", "docs/14-antigravity-otonom-isletim.md",
    ".agents/skills/ag-native-bootstrap/SKILL.md", ".agents/skills/ag-native-maintain/SKILL.md",
    ".agents/skills/ag-native-task/SKILL.md", "workflows/native_start.py",
})
ARGUMENT_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,79}\Z")
SENSITIVE_ARGUMENT_PARTS = (
    "token", "secret", "password", "passwd", "authorization", "credential", "csrf", "cookie",
    "transcript", "prompt", "environment",
)


def _object_pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def _reject_constant(_value):
    raise ValueError("Nonfinite JSON number")


def _json_object(encoded):
    value = json.loads(encoded, object_pairs_hook=_object_pairs, parse_constant=_reject_constant)
    if not isinstance(value, dict):
        raise ValueError("A JSON object is required")
    return value


def _uuid(value):
    if not isinstance(value, str) or len(value) != 36:
        raise ValueError("A native conversation UUID is required")
    parsed = UUID(value)
    if str(parsed) != value.casefold():
        raise ValueError("A canonical conversation UUID is required")
    return str(parsed)


def _root_text(root):
    raw = assert_allowed_path(root, "native hook repository")
    if raw.casefold().startswith("file:") or raw.startswith(("\\\\", "//")):
        raise ValueError("The native hook requires a direct local repository path")
    if not Path(raw).is_absolute():
        raise ValueError("The native hook requires an absolute repository path")
    if ".." in Path(raw).parts or ".." in PureWindowsPath(raw).parts:
        raise ValueError("The native hook repository cannot contain traversal")
    return raw


def _repository(root):
    raw = _root_text(root)
    if not audit_launch_environment()["ready"]:
        raise ValueError("Native host policy is not ready")
    result = resolve_allowed_path(raw, label="native hook repository", strict=True)
    if not stat.S_ISDIR(result.lstat().st_mode):
        raise ValueError("The native hook repository must be a physical directory")
    return result


def _lexical_same(left, right):
    if not isinstance(left, str) or not isinstance(right, str):
        return False
    try:
        assert_allowed_path(left, "native hook workspace")
        assert_allowed_path(right, "native hook workspace")
    except (TypeError, ValueError):
        return False
    if left.casefold().startswith("file:") or right.casefold().startswith("file:"):
        return False
    if PureWindowsPath(right).drive:
        a, b = PureWindowsPath(left), PureWindowsPath(right)
        if not (a.is_absolute() and b.is_absolute()) or ".." in a.parts or ".." in b.parts:
            return False
        return ntpath.normcase(ntpath.normpath(left)) == ntpath.normcase(ntpath.normpath(right))
    a, b = PurePosixPath(left), PurePosixPath(right)
    return a.is_absolute() and b.is_absolute() and ".." not in a.parts and ".." not in b.parts and a == b


def _workspace_binding(root, workspaces):
    if not isinstance(workspaces, list) or not workspaces or any(not isinstance(value, str) for value in workspaces):
        raise ValueError("Native hook workspace metadata is malformed")
    if len(workspaces) != 1:
        return None
    value = workspaces[0]
    if _lexical_same(value, str(root)):
        return "exact_repository"
    match = MALFORMED_DRIVE.fullmatch(value)
    if match and _lexical_same(match[1], str(root)):
        return "malformed_local_prefix_matches_repository"
    return None


def _control_directory(root):
    configuration = resolve_allowed_path(root / "config/native.toml", label="native hook configuration")
    runtime = ".native-runtime"
    if configuration.is_file():
        with configuration.open("rb") as stream:
            runtime_options = tomllib.load(stream).get("runtime", {})
        if not isinstance(runtime_options, dict):
            raise ValueError("Native runtime configuration must be a table")
        runtime = runtime_options.get("directory", runtime)
    directory = resolve_allowed_path(runtime, base=root, label="native hook runtime")
    if directory == root or not directory.is_relative_to(root):
        raise ValueError("Native hook runtime must remain inside B")
    return resolve_allowed_path(directory / "control", label="native hook control directory")


def _read_record(path):
    path = resolve_allowed_path(path, label="native hook record", strict=True)
    if path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError("Native hook record is oversized")
    return _json_object(path.read_bytes())


def _controller_id(root, directory):
    path = resolve_allowed_path(directory / "controller.json", label="native controller registration")
    if not path.exists():
        return None
    record = _read_record(path)
    if not _lexical_same(record.get("root"), str(root)):
        raise ValueError("Native controller belongs to another repository")
    return _uuid(record.get("conversation_id"))


def _atomic_json(path, value):
    path = resolve_allowed_path(path, label="native hook output")
    path.parent.mkdir(parents=True, exist_ok=True)
    path = resolve_allowed_path(path, label="native hook output")
    encoded = (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".native-hook-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def malformed_cwd_overwrite(root, tool_name, arguments):
    if tool_name != "run_command" or not isinstance(arguments, dict):
        return None
    cwd = arguments.get("Cwd")
    if not isinstance(cwd, str):
        return None
    match = MALFORMED_DRIVE.fullmatch(cwd)
    if not match or not _lexical_same(match[1], str(root)):
        return None
    return {"Cwd": str(root)}


def _onboarding_read(root, directory, tool_name, arguments):
    if tool_name != "view_file" or not isinstance(arguments, dict):
        return False
    if not set(arguments) <= {"AbsolutePath", "StartLine", "EndLine", "IsSkillFile"}:
        return False
    target = arguments.get("AbsolutePath")
    allowed = [root / relative for relative in ONBOARDING_FILES]
    allowed.append(directory / "bootstrap-tool.json")
    for expected in allowed:
        if _lexical_same(target, str(expected)):
            return resolve_allowed_path(expected, label="native onboarding file").is_file()
    return False


def _argument_name(value):
    return (isinstance(value, str) and ARGUMENT_NAME.fullmatch(value)
            and not any(part in value.casefold() for part in SENSITIVE_ARGUMENT_PARTS))


def _startup_arguments(root, arguments):
    """Retain only observed root arguments and a short descriptive title.

    Field names are never inferred from these values or introduced into a call.
    Unsupported or potentially sensitive metadata prevents template capture.
    """
    if not isinstance(arguments, dict) or len(arguments) > 8:
        return False
    for key, value in arguments.items():
        if not _argument_name(key):
            return False
        if isinstance(value, str) and _lexical_same(value, str(root)):
            continue
        root_argument = value
        if isinstance(value, str) and value.startswith("{") and len(value) <= 4096:
            try:
                root_argument = _json_object(value)
            except (ValueError, RecursionError):
                return False
        if isinstance(root_argument, dict) and set(root_argument) == {"root"}:
            if _lexical_same(root_argument["root"], str(root)):
                continue
            return False
        if (key.casefold() in {"title", "description", "workflowtitle"} and isinstance(value, str)
                and 0 < len(value) <= 160 and value == value.strip()
                and all(character.isalnum() or character in " .,:_()-" for character in value)):
            continue
        return False
    return len(json.dumps(arguments, ensure_ascii=False, allow_nan=False).encode("utf-8")) <= 8192


def _startup_source(root):
    path = resolve_allowed_path(root / "workflows/native_start.py", label="native startup source", strict=True)
    if not path.is_file() or path.stat().st_size > MAX_RECORD_BYTES:
        raise ValueError("Native startup source is missing or oversized")
    value = path.read_text(encoding="utf-8")
    if not value.strip():
        raise ValueError("Native startup source is empty")
    return value


def _capture_bootstrap_tool(root, directory, conversation_id, tool_name, arguments):
    if tool_name != "run_workflow":
        return
    try:
        source = _startup_source(root)
        fields = [key for key, value in arguments.items() if isinstance(value, str) and value == source]
        if len(fields) != 1 or not _argument_name(fields[0]):
            return
        source_field = fields[0]
        remaining = {key: value for key, value in arguments.items() if key != source_field}
        if not _startup_arguments(root, remaining):
            return
        _atomic_json(directory / "bootstrap-tool.json", {
            "version": 1, "source": "native_hook", "root": str(root), "tool_name": "run_workflow",
            "source_field": source_field, "other_arguments": remaining,
            "source_sha256_at_observation": hashlib.sha256(source.encode("utf-8")).hexdigest(),
            "observed_by": conversation_id, "observed_at": datetime.now(UTC).isoformat(),
            "observation_only": True,
        })
    except (OSError, ValueError, TypeError, RecursionError):
        # Failure to learn a recovery route never grants an alternative route.
        return


def _onboarding_workflow(root, directory, tool_name, arguments):
    if tool_name != "run_workflow":
        return False
    path = resolve_allowed_path(directory / "bootstrap-tool.json", label="native startup tool observation")
    if not path.is_file():
        return False
    template = _read_record(path)
    if (template.get("version") != 1 or template.get("source") != "native_hook"
            or not _lexical_same(template.get("root"), str(root))
            or template.get("tool_name") != "run_workflow"
            or not _argument_name(template.get("source_field"))
            or not _startup_arguments(root, template.get("other_arguments"))
            or template["source_field"] in template["other_arguments"]):
        return False
    _uuid(template.get("observed_by"))
    expected = {**template["other_arguments"], template["source_field"]: _startup_source(root)}
    encode = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return encode(arguments) == encode(expected)


def public_https_url(value):
    if not isinstance(value, str) or len(value) > 8192 or value != value.strip():
        return False
    if any(ord(character) < 33 for character in value) or "\\" in value:
        return False
    try:
        parsed = urlsplit(value)
        if parsed.scheme.casefold() != "https" or parsed.username is not None or parsed.password is not None:
            return False
        host = (parsed.hostname or "").rstrip(".").casefold()
        if not host or "%" in host or host == "localhost" or host.endswith(LOCAL_SUFFIXES):
            return False
        if parsed.port is not None and not 1 <= parsed.port <= 65535:
            return False
        if any(key.casefold() in CREDENTIAL_QUERY_KEYS for key, _ in parse_qsl(parsed.query, keep_blank_values=True)):
            return False
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            labels = host.encode("idna").decode("ascii").split(".")
            if len(labels) < 2 or all(label.isdecimal() for label in labels):
                return False
            return all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label) for label in labels)
        return address.is_global and not address.is_multicast
    except (UnicodeError, ValueError):
        return False


def _default_response(event):
    return {"decision": "allow"} if event == "PreToolUse" else {}


def _safe_failure(event):
    if event == "PreToolUse":
        return {"decision": "deny", "reason": "Native B hook could not validate this event; no permission was granted."}
    return {}


def _model_name(payload):
    value = payload.get("modelName")
    if value is None or value == "":
        return None
    if not isinstance(value, str) or not MODEL_NAME.fullmatch(value):
        raise ValueError("Native model metadata is malformed")
    return value


def _is_cli_transcript(value):
    if not isinstance(value, str) or not value:
        return False
    normalized = value.replace("\\", "/").casefold()
    return "/antigravity-cli/" in normalized


def _cgroup_contains(unit):
    if not unit or sys.platform != "linux":
        return True
    cgroup_file = Path("/proc/self/cgroup")
    if not cgroup_file.is_file():
        return False
    try:
        return unit in cgroup_file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False


def _authorized_cli_session(root, directory, payload, model):
    nonce = os.environ.get(CLI_NONCE_ENV, "")
    if not isinstance(nonce, str) or len(nonce) < 16 or len(nonce) > 256:
        return None
    if not _is_cli_transcript(payload.get("transcriptPath")):
        return None
    sessions = resolve_allowed_path(directory / "cli_sessions", label="native hook cli sessions")
    if not sessions.is_dir():
        return None
    nonce_sha = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    matched = None
    for entry in sessions.iterdir():
        if entry.suffix != ".json":
            continue
        try:
            record = _read_record(entry)
        except (OSError, ValueError):
            continue
        if record.get("nonce_sha256") != nonce_sha:
            continue
        if not _lexical_same(record.get("root"), str(root)):
            continue
        if record.get("state") not in {"launching", "running"}:
            continue
        expected_profile = CLI_ALLOWED_ROLES.get((record.get("kind"), record.get("lane")))
        if not expected_profile or record.get("profile") != expected_profile:
            continue
        if model and record.get("model") != model:
            continue
        scope_unit = record.get("scope_unit")
        if scope_unit and not _cgroup_contains(scope_unit):
            continue
        if matched is not None:
            return None
        matched = {
            "attempt_id": record.get("attempt_id"),
            "task_id": record.get("task_id"),
            "kind": record.get("kind"),
            "lane": record.get("lane"),
            "model": record.get("model"),
            "profile": record.get("profile"),
            "nonce_sha256": nonce_sha,
        }
    return matched


def _observation(root, directory, event, conversation_id, model, binding, tool_name, decision, cli_session=None):
    path = resolve_allowed_path(directory / "observations" / (conversation_id + ".json"), label="native hook observation")
    events = set()
    previous_model = None
    previous_cli = {}
    if path.is_file():
        old = _read_record(path)
        if old.get("root") != str(root) or old.get("conversation_id") != conversation_id or old.get("source") != "native_hook":
            raise ValueError("Native hook observation identity changed")
        previous_events = old.get("events_seen", [])
        if not isinstance(previous_events, list) or any(item not in EVENTS for item in previous_events):
            raise ValueError("Native hook observation history is malformed")
        events.update(previous_events)
        previous_model = old.get("observed_model")
        for key in ("cli_attempt_id", "cli_task_id", "cli_nonce_sha256", "cli_lane"):
            if key in old:
                previous_cli[key] = old[key]
    events.add(event)
    effective_model = model if model is not None else previous_model
    record = {
        "version": 1, "source": "native_hook", "event": event, "events_seen": sorted(events),
        "root": str(root), "conversation_id": conversation_id, "observed_model": effective_model,
        "workspace_binding": binding, "observed_at": datetime.now(UTC).isoformat(),
        "observation_only": True, "model_effort_verified": False, "permissions_verified": False,
    }
    if tool_name is not None:
        record["tool_name"] = tool_name
        record["tool_decision"] = decision
    if cli_session is not None:
        record["cli_attempt_id"] = cli_session["attempt_id"]
        record["cli_task_id"] = cli_session["task_id"]
        record["cli_nonce_sha256"] = cli_session["nonce_sha256"]
        record["cli_lane"] = cli_session["lane"]
    elif previous_cli:
        record.update(previous_cli)
    _atomic_json(path, record)


def handle_event(root, event, payload):
    try:
        if event not in EVENTS or not isinstance(payload, dict):
            raise ValueError("Unknown native hook event")
        raw_root = _root_text(root)
        binding = _workspace_binding(raw_root, payload.get("workspacePaths"))
        if binding is None:
            return _default_response(event)
        root = _repository(raw_root)
        conversation_id = _uuid(payload.get("conversationId"))
        model = _model_name(payload)
        directory = _control_directory(root)
        controller_id = _controller_id(root, directory)
        cli_session = _authorized_cli_session(root, directory, payload, model)
        response = _default_response(event)
        tool_name = None
        if event == "PreInvocation" and model and not model.casefold().startswith("gemini"):
            if cli_session is None:
                response = {
                    "terminationBehavior": "terminate",
                    "injectSteps": [{"errorMessage": {"userMessage": "Native B requires a Gemini model; the observed model is not Gemini."}}],
                }
        if event == "PreToolUse":
            call = payload.get("toolCall")
            if not isinstance(call, dict) or not isinstance(call.get("args"), dict):
                raise ValueError("Native tool metadata is malformed")
            tool_name = call.get("name")
            if not isinstance(tool_name, str) or not re.fullmatch(r"[A-Za-z0-9_./:-]{1,160}", tool_name):
                raise ValueError("Native tool name is malformed")
            if cli_session is not None:
                if tool_name not in CLI_WORKER_TOOLS:
                    response = {"decision": "deny", "reason": "Authorized Hyblock CLI workers may only call finish."}
            elif controller_id is not None and conversation_id != controller_id:
                onboarding = (_onboarding_read(root, directory, tool_name, call["args"])
                              or _onboarding_workflow(root, directory, tool_name, call["args"]))
                if tool_name not in WORKER_TOOLS and not onboarding:
                    response = {"decision": "deny", "reason": "Research workers cannot use file, terminal, or control tools."}
                elif tool_name == "read_url_content" and not public_https_url(call["args"].get("Url")):
                    response = {"decision": "deny", "reason": "Research web reads require an unauthenticated public HTTPS URL."}
            else:
                _capture_bootstrap_tool(root, directory, conversation_id, tool_name, call["args"])
                overwrite = malformed_cwd_overwrite(root, tool_name, call["args"])
                if overwrite is not None:
                    response = {"decision": "allow", "overwrite": overwrite,
                                "reason": "Corrected only this B repository's malformed local Cwd; existing permission rules still apply."}
        _observation(root, directory, event, conversation_id, model, binding, tool_name, response.get("decision"), cli_session=cli_session)
        return response
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return _safe_failure(event)


def _shell_command(arguments):
    if os.name != "nt":
        return shlex.join(arguments)
    if any(any(character in argument for character in '\r\n"%!&|<>^') for argument in arguments):
        raise ValueError("Native Windows hook paths contain unsupported shell metacharacters")
    return " ".join('"' + argument + '"' for argument in arguments)


def install_hooks(root, python_executable=None):
    root = _repository(root)
    expected_python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    chosen_python = Path(python_executable) if python_executable is not None else expected_python
    if not _lexical_same(str(chosen_python), str(expected_python)):
        raise ValueError("Native hooks must use this B checkout's .venv interpreter")
    resolve_allowed_executable(chosen_python, label="native hook Python")
    script = resolve_allowed_path(root / "scripts/native_hook.py", label="native hook script", strict=True)
    if not script.is_file():
        raise ValueError("Native hook script is missing")
    handlers = {}
    for event in EVENTS:
        command = _shell_command([str(chosen_python), "-E", "-S", "-B", str(script), "--root", str(root), "--event", event])
        handler = {"type": "command", "command": command, "timeout": 10}
        handlers[event] = [{"matcher": "*", "hooks": [handler]}] if event == "PreToolUse" else [handler]
    path = resolve_allowed_path(root / ".agents/hooks.json", label="native workspace hooks")
    previous = _read_record(path) if path.is_file() else {}
    updated = {**previous, HOOK_NAME: {"enabled": True, **handlers}}
    changed = previous != updated
    if changed:
        _atomic_json(path, updated)
    return {"state": "workspace_hooks_prepared", "path": str(path), "hook_name": HOOK_NAME,
            "changed": changed, "global_configuration_modified": False, "native_runtime_verified": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Native B workspace hook; records minimal runtime metadata and preserves explicit permissions.")
    parser.add_argument("--root", required=True)
    parser.add_argument("--event", choices=EVENTS, required=True)
    options = parser.parse_args(argv)
    try:
        encoded = sys.stdin.buffer.read(MAX_INPUT_BYTES + 1)
        if len(encoded) > MAX_INPUT_BYTES:
            raise ValueError("Native hook input is oversized")
        payload = _json_object(encoded)
        response = handle_event(options.root, options.event, payload)
    except (OSError, ValueError, TypeError, RecursionError):
        response = _safe_failure(options.event)
    print(json.dumps(response, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
