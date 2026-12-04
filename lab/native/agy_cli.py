import argparse
from datetime import UTC, datetime
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from lab.native.contracts import canonical_json
from lab.native.processes import _cgroup_scope_tools, _detect_cgroup_oom, _systemd_env
from lab.native.results import result_model
from lab.native.settings import (
    agy_cli_settings,
    child_environment,
    file_hash,
    lane_dir,
    runtime_dir,
)
from lab.native_disk import resolve_allowed_executable, resolve_allowed_path
from lab.native_host import native_process_environment
from lab.store import atomic_write_json, process_started, read_json


NONCE_ENV_VAR = "HYBLOCK_OPUS_NONCE"
ALLOWED_CLI_ROLES = {
    ("developer", "developer-neon"): "hyblock-developer-cli",
    ("audit", "audit-neon"): "hyblock-auditor-cli",
}
QUOTA_ERROR_MARKERS = (
    "quota",
    "rate limit",
    "rate_limit",
    "resource_exhausted",
    "too many requests",
    "429",
    "five hour",
    "5-hour",
    "weekly limit",
    "capacity",
    "overloaded",
)
AUTH_ERROR_MARKERS = (
    "authentication required",
    "not signed in",
    "not logged in",
    "unauthenticated",
    "invalid credentials",
    "login required",
)
FALLBACK_ELIGIBLE_ERRORS = frozenset({"quota", "auth", "binary_missing", "oom"})


def runner_sha256(root: Path) -> str:
    return file_hash(root / "lab/native/agy_cli.py")


def profile_sha256(root: Path, profile: str) -> str:
    return file_hash(root / ".agents/agents" / f"{profile}.md")


def sessions_dir(root: Path) -> Path:
    return resolve_allowed_path(runtime_dir(root) / "control" / "cli_sessions", label="native cli sessions")


def session_path(root: Path, attempt_id: str) -> Path:
    return resolve_allowed_path(sessions_dir(root) / f"{attempt_id}.json", label="native cli session")


def opus_state_path(root: Path) -> Path:
    return resolve_allowed_path(runtime_dir(root) / "control" / "opus_state.json", label="native opus state")


def load_opus_state(root: Path) -> dict:
    path = opus_state_path(root)
    if not path.is_file():
        return {"version": 1, "cooldown_until": None, "cooldown_reason": None, "last_checked_at": None, "last_quota": None}
    try:
        value = read_json(path)
        if isinstance(value, dict) and value.get("version") == 1:
            return value
    except (OSError, ValueError):
        pass
    return {"version": 1, "cooldown_until": None, "cooldown_reason": None, "last_checked_at": None, "last_quota": None}


def save_opus_state(root: Path, value: dict) -> None:
    path = opus_state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_json(path, value)


def find_agy_binary(explicit: str | None = None) -> str:
    if explicit:
        resolved = resolve_allowed_executable(explicit, label="official agy binary")
        return str(resolved)
    effective = native_process_environment()
    hit = shutil.which("agy", path=effective.get("PATH", ""))
    if hit:
        return str(resolve_allowed_executable(hit, label="official agy binary"))
    candidates = []
    if os.name == "nt":
        local_app = effective.get("LOCALAPPDATA") or os.environ.get("LOCALAPPDATA", "")
        if local_app:
            candidates.append(Path(local_app) / "agy" / "bin" / "agy.EXE")
    else:
        home = effective.get("HOME") or os.environ.get("HOME", "")
        if home:
            candidates.append(Path(home) / ".local" / "bin" / "agy")
        candidates.append(Path("/usr/local/bin/agy"))
    for candidate in candidates:
        try:
            resolved = resolve_allowed_executable(candidate, label="official agy binary")
            if resolved.is_file():
                return str(resolved)
        except (OSError, ValueError):
            continue
    raise FileNotFoundError("Official agy CLI binary was not found")


def _parse_iso_epoch(value: str | None) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        epoch = parsed.timestamp()
        if not math.isfinite(epoch) or epoch <= 86400:
            return None
        return epoch
    except ValueError:
        return None


def parse_usage_json(raw_text: str) -> dict:
    payload = json.loads(raw_text)
    if not isinstance(payload, dict) or payload.get("status") != "SUCCESS":
        raise ValueError("agy usage did not return SUCCESS")
    data = payload.get("command", {}).get("data", {})
    groups = data.get("groups")
    if not isinstance(groups, list):
        raise ValueError("agy usage payload lacks quota groups")
    buckets = {}
    for group in groups:
        if not isinstance(group, dict):
            continue
        name = str(group.get("name", "")).casefold()
        if "claude" not in name:
            continue
        for bucket in group.get("buckets", []):
            if not isinstance(bucket, dict):
                continue
            bid = str(bucket.get("id") or bucket.get("window") or "")
            frac = bucket.get("remaining_fraction")
            if isinstance(frac, bool) or not isinstance(frac, (int, float)) or not math.isfinite(frac):
                continue
            buckets[bid] = {
                "id": bid,
                "window": bucket.get("window"),
                "remaining_fraction": float(frac),
                "reset_time": bucket.get("reset_time"),
                "reset_epoch": _parse_iso_epoch(bucket.get("reset_time")),
            }
    if not buckets:
        raise ValueError("Claude quota group not found in agy usage output")
    return {"buckets": buckets}


def query_claude_quota(root: Path, *, agy_bin: str | None = None, timeout_seconds: int | None = None) -> dict | None:
    cfg = agy_cli_settings(root)
    timeout = timeout_seconds if timeout_seconds is not None else int(cfg["usage_timeout_seconds"])
    try:
        binary = find_agy_binary(agy_bin)
        env = child_environment(root)
        bin_dir = str(Path(binary).parent)
        env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "") if env.get("PATH") else bin_dir
        result = subprocess.run(
            [binary, "usage", "--json"],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            shell=False,
        )
        if result.returncode != 0 or not result.stdout.strip():
            return None
        return parse_usage_json(result.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def _compute_cooldown_until(quota: dict | None, threshold: float, now: float, backoff_seconds: int) -> tuple[bool, float | None]:
    if not isinstance(quota, dict):
        return False, None
    buckets = quota.get("buckets", {})
    if not isinstance(buckets, dict) or not buckets:
        return False, None
    blocked_resets = []
    blocked = False
    for bucket in buckets.values():
        if not isinstance(bucket, dict):
            continue
        frac = bucket.get("remaining_fraction")
        if isinstance(frac, (int, float)) and not isinstance(frac, bool) and frac <= threshold:
            blocked = True
            reset_epoch = bucket.get("reset_epoch")
            if isinstance(reset_epoch, (int, float)) and reset_epoch > now:
                blocked_resets.append(float(reset_epoch))
    if not blocked:
        return False, None
    if blocked_resets:
        return True, max(blocked_resets)
    return True, now + float(backoff_seconds)


def quota_gate(root: Path, *, now: float | None = None, query_fn=None) -> dict:
    cfg = agy_cli_settings(root)
    current = time.time() if now is None else float(now)
    state = load_opus_state(root)
    cooldown = state.get("cooldown_until")
    if isinstance(cooldown, (int, float)) and not isinstance(cooldown, bool) and cooldown > current:
        return {"allow": False, "reason": "opus_cooldown_active", "cooldown_until": float(cooldown)}
    if not cfg["proactive_quota_check"]:
        return {"allow": True, "reason": "proactive_check_disabled", "cooldown_until": None}
    last_checked = state.get("last_checked_at")
    quota = state.get("last_quota")
    cache_fresh = (
        isinstance(last_checked, (int, float))
        and not isinstance(last_checked, bool)
        and (current - float(last_checked)) < cfg["usage_cache_seconds"]
        and isinstance(quota, dict)
    )
    if not cache_fresh:
        loader = query_fn or query_claude_quota
        fresh = loader(root)
        state["last_checked_at"] = current
        if fresh is not None:
            state["last_quota"] = fresh
            quota = fresh
        else:
            save_opus_state(root, state)
            return {"allow": True, "reason": "usage_unavailable_proceed", "cooldown_until": None}
    blocked, until = _compute_cooldown_until(
        quota, cfg["min_remaining_fraction"], current, cfg["quota_backoff_seconds"]
    )
    if blocked:
        state["cooldown_until"] = until
        state["cooldown_reason"] = "opus_quota_low"
        save_opus_state(root, state)
        return {"allow": False, "reason": "opus_quota_low", "cooldown_until": until, "quota": quota}
    if state.get("cooldown_until") is not None:
        state["cooldown_until"] = None
        state["cooldown_reason"] = None
    save_opus_state(root, state)
    return {"allow": True, "reason": "quota_ok", "cooldown_until": None, "quota": quota}


def record_opus_cooldown(root: Path, *, now: float | None = None, query_fn=None, reason: str = "opus_quota_exhausted") -> float:
    cfg = agy_cli_settings(root)
    current = time.time() if now is None else float(now)
    state = load_opus_state(root)
    loader = query_fn or query_claude_quota
    fresh = loader(root)
    until = current + float(cfg["quota_backoff_seconds"])
    if fresh is not None:
        state["last_checked_at"] = current
        state["last_quota"] = fresh
        blocked, computed = _compute_cooldown_until(
            fresh, cfg["min_remaining_fraction"], current, cfg["quota_backoff_seconds"]
        )
        if blocked and computed is not None:
            until = max(until, computed) if computed <= current else computed
    state["cooldown_until"] = until
    state["cooldown_reason"] = reason
    save_opus_state(root, state)
    return until


def available_memory_gb() -> float | None:
    if sys.platform != "linux":
        return None
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    try:
        for line in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("MemAvailable:"):
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    return int(parts[1]) / (1024.0 * 1024.0)
    except OSError:
        return None
    return None


def has_memory_headroom(root: Path) -> tuple[bool, float | None]:
    cfg = agy_cli_settings(root)
    minimum = cfg["min_available_memory_gb"]
    avail = available_memory_gb()
    if minimum <= 0 or avail is None:
        return True, avail
    return avail >= minimum, avail


def classify_cli_error(message: str, *, exit_code: int | None = None, timed_out: bool = False, oom_killed: bool = False) -> str:
    if oom_killed or exit_code == 137:
        return "oom"
    if timed_out:
        return "timeout"
    lowered = (message or "").casefold()
    if any(marker in lowered for marker in QUOTA_ERROR_MARKERS):
        return "quota"
    if any(marker in lowered for marker in AUTH_ERROR_MARKERS):
        return "auth"
    if "not found" in lowered and "agy" in lowered:
        return "binary_missing"
    return "transport"


def build_turn_envelope_schema(final_schema: dict) -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["turn_type", "received_part", "ready", "result"],
        "properties": {
            "turn_type": {"type": "string", "enum": ["ack", "final"]},
            "received_part": {"type": ["integer", "null"]},
            "ready": {"type": ["boolean", "null"]},
            "result": {"anyOf": [{"type": "null"}, final_schema]},
        },
    }


def render_single_prompt(prompt: str, schema: dict) -> str:
    compact = json.dumps(schema, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return (
        prompt.rstrip()
        + "\n\nOutput contract: call the finish tool exactly once with a JSON object matching this exact JSON Schema:\n"
        + compact
        + "\nDo not call any tool other than finish."
    )


def render_turn_prompts(prompt_turns: dict, envelope_schema: dict) -> list[str]:
    standing = prompt_turns["standing"].rstrip()
    turns = prompt_turns["turns"]
    compact = json.dumps(envelope_schema, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    rendered = []
    total = len(turns)
    for index, chunk in enumerate(turns, start=1):
        prefix = (standing + "\n\n") if index == 1 else ""
        if index < total:
            instruction = (
                f"\n\nDelivery control (part {index} of {total}): acknowledge receipt without solving yet. "
                f"Call the finish tool with exact JSON: "
                f'{{"turn_type":"ack","received_part":{index},"ready":true,"result":null}} '
                f"matching schema:\n{compact}"
            )
        else:
            instruction = (
                f"\n\nDelivery control (final part {index} of {total}): now produce the final output. "
                f"Call the finish tool with turn_type=\"final\", received_part=null, ready=null, "
                f"and result matching the target contract inside this exact envelope schema:\n{compact}"
            )
        rendered.append(prefix + chunk.rstrip() + instruction)
    return rendered


def _atomic_file_with_hash(path: Path, value: dict) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (canonical_json(value) + "\n").encode("utf-8")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, prefix=".native-cli-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return hashlib.sha256(encoded).hexdigest()


def _parse_stream_event(line: str) -> dict | None:
    stripped = line.strip()
    if not stripped:
        return None
    try:
        parsed = json.loads(stripped)
        return parsed if isinstance(parsed, dict) else None
    except ValueError:
        return None


def _check_event_guard(ev: dict, expected_model: str, expected_profile: str, state: dict) -> str | None:
    kind = ev.get("event")
    if kind == "init":
        init = ev.get("init") or {}
        state["conversation_id"] = ev.get("conversation_id") or state.get("conversation_id")
        state["observed_model"] = init.get("model")
        state["observed_agent"] = init.get("agent")
        if state["observed_model"] != expected_model:
            return f"identity_mismatch: expected model {expected_model}, observed {state['observed_model']}"
        if state["observed_agent"] != expected_profile:
            return f"identity_mismatch: expected agent {expected_profile}, observed {state['observed_agent']}"
    elif kind == "step_update":
        step = ev.get("step_update") or {}
        if step.get("conversation_id") and not state.get("conversation_id"):
            state["conversation_id"] = step["conversation_id"]
        if step.get("step_type") == "tool":
            tool_name = step.get("tool_name") or (step.get("tool_info") or {}).get("name")
            if tool_name and tool_name != "finish":
                return f"tool_violation: forbidden tool {tool_name}"
    return None


def execute_agy_task(
    root: Path,
    payload: dict,
    *,
    model: str,
    profile: str,
    nonce: str,
    timeout_seconds: int,
    agy_bin: str | None = None,
) -> dict:
    binary = find_agy_binary(agy_bin)
    env = child_environment(root)
    bin_dir = str(Path(binary).parent)
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "") if env.get("PATH") else bin_dir
    env[NONCE_ENV_VAR] = nonce
    output_schema = payload["output_schema"]
    prompt_turns = payload.get("prompt_turns")
    state = {
        "conversation_id": None,
        "observed_model": None,
        "observed_agent": None,
        "usage": None,
        "duration_seconds": None,
        "num_turns": 0,
    }
    schema_dir = Path(tempfile.mkdtemp(prefix="agy-schema-", dir=str(runtime_dir(root) / "tmp")))
    try:
        if prompt_turns is None:
            schema_file = schema_dir / "schema.json"
            schema_file.write_text(canonical_json(output_schema), encoding="utf-8")
            prompt_text = render_single_prompt(payload["prompt"], output_schema)
            cmd = [
                binary,
                "--input-format", "stream-json",
                "--output-format", "stream-json",
                "--model", model,
                "--agent", profile,
                "--json-schema", str(schema_file),
                "--disable-slash-commands",
                "--print-timeout", f"{int(timeout_seconds)}s",
            ]
            turns_to_send = [prompt_text]
            multi_turn = False
        else:
            envelope_schema = build_turn_envelope_schema(output_schema)
            schema_file = schema_dir / "envelope_schema.json"
            schema_file.write_text(canonical_json(envelope_schema), encoding="utf-8")
            cmd = [
                binary,
                "--input-format", "stream-json",
                "--output-format", "stream-json",
                "--model", model,
                "--agent", profile,
                "--json-schema", str(schema_file),
                "--disable-slash-commands",
                "--print-timeout", f"{int(timeout_seconds)}s",
            ]
            turns_to_send = render_turn_prompts(prompt_turns, envelope_schema)
            multi_turn = True

        proc = subprocess.Popen(
            cmd,
            cwd=root,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            shell=False,
        )
        deadline = time.time() + float(timeout_seconds) + 30.0
        final_result = None
        violation = None
        try:
            total = len(turns_to_send)
            for idx, turn_text in enumerate(turns_to_send, start=1):
                if time.time() > deadline:
                    proc.kill()
                    return {"ok": False, "error_class": "timeout", "error": "agy CLI turn exceeded timeout", **state}
                proc.stdin.write(json.dumps({"event": "user", "message": {"content": turn_text}}, ensure_ascii=False) + "\n")
                proc.stdin.flush()
                if idx == total:
                    proc.stdin.close()
                turn_result = None
                for raw_line in proc.stdout:
                    ev = _parse_stream_event(raw_line)
                    if ev is None:
                        continue
                    guard = _check_event_guard(ev, model, profile, state)
                    if guard is not None:
                        violation = guard
                        proc.kill()
                        break
                    if ev.get("event") == "result":
                        turn_result = ev.get("result") or {}
                        if turn_result.get("conversation_id"):
                            state["conversation_id"] = turn_result["conversation_id"]
                        state["usage"] = turn_result.get("usage")
                        state["duration_seconds"] = turn_result.get("duration_seconds")
                        state["num_turns"] = turn_result.get("num_turns", state["num_turns"])
                        break
                if violation is not None:
                    break
                if turn_result is None:
                    break
                if turn_result.get("status") != "SUCCESS":
                    err_text = str(turn_result.get("error") or turn_result.get("status") or "CLI returned non-success")
                    proc.kill()
                    return {
                        "ok": False,
                        "error_class": classify_cli_error(err_text),
                        "error": err_text,
                        **state,
                    }
                structured = turn_result.get("structured_output")
                if not isinstance(structured, dict):
                    proc.kill()
                    return {
                        "ok": False,
                        "error_class": "invalid_output",
                        "error": "agy CLI returned SUCCESS without structured_output",
                        **state,
                    }
                if multi_turn and idx < total:
                    expected_ack = {"turn_type": "ack", "received_part": idx, "ready": True, "result": None}
                    if structured != expected_ack:
                        proc.kill()
                        return {
                            "ok": False,
                            "error_class": "invalid_output",
                            "error": f"Multi-turn ACK mismatch at part {idx}",
                            **state,
                        }
                else:
                    final_result = structured
            try:
                remaining = max(1.0, deadline - time.time())
                rc = proc.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
                return {"ok": False, "error_class": "timeout", "error": "agy CLI process did not exit before timeout", **state}
            stderr_text = proc.stderr.read() if proc.stderr else ""
        finally:
            try:
                if proc.stdin and not proc.stdin.closed:
                    proc.stdin.close()
            except OSError:
                pass
            if proc.poll() is None:
                proc.kill()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass

        if violation is not None:
            err_cls = violation.split(":", 1)[0]
            return {"ok": False, "error_class": err_cls, "error": violation, **state}
        if rc != 0:
            err_msg = stderr_text.strip()[-2000:] or f"agy CLI exited with code {rc}"
            return {"ok": False, "error_class": classify_cli_error(err_msg, exit_code=rc), "error": err_msg, **state}
        if not isinstance(final_result, dict):
            return {"ok": False, "error_class": "invalid_output", "error": "agy CLI finished without final structured_output", **state}
        if multi_turn:
            if (
                final_result.get("turn_type") != "final"
                or final_result.get("received_part") is not None
                or final_result.get("ready") is not None
                or not isinstance(final_result.get("result"), dict)
            ):
                return {"ok": False, "error_class": "invalid_output", "error": "Multi-turn final envelope was invalid", **state}
            output = final_result["result"]
        else:
            output = final_result
        if state["observed_model"] != model or state["observed_agent"] != profile:
            return {"ok": False, "error_class": "identity_mismatch", "error": "Missing verified init model/agent event", **state}
        if not state["conversation_id"]:
            return {"ok": False, "error_class": "identity_mismatch", "error": "Missing conversation_id from agy CLI", **state}
        try:
            result_model(payload["kind"]).model_validate(output)
        except Exception as error:
            return {"ok": False, "error_class": "invalid_output", "error": f"Schema validation failed: {error}", **state}
        return {"ok": True, "output": output, **state}
    finally:
        shutil.rmtree(schema_dir, ignore_errors=True)


def run_cli_attempt(
    root: Path,
    *,
    lane: str,
    task_id: str,
    attempt_id: str,
    nonce: str,
    agy_bin: str | None = None,
) -> dict:
    root = resolve_allowed_path(root, label="native cli root")
    workspace = lane_dir(root, lane)
    task_file = workspace / "inbox" / task_id / attempt_id / "task.json"
    packet = read_json(task_file)
    payload = packet["payload"]
    kind = payload["kind"]
    expected_profile = ALLOWED_CLI_ROLES.get((kind, lane))
    if expected_profile is None:
        raise ValueError("Unauthorized CLI role/lane")
    sess_file = session_path(root, attempt_id)
    sess = read_json(sess_file)
    if (
        sess.get("task_id") != task_id
        or sess.get("attempt_id") != attempt_id
        or sess.get("kind") != kind
        or sess.get("lane") != lane
        or sess.get("profile") != expected_profile
        or sess.get("nonce_sha256") != hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    ):
        raise ValueError("CLI session identity mismatch")
    model = sess["model"]
    p_sha = sess["profile_sha256"]
    r_sha = sess["runner_sha256"]
    if profile_sha256(root, expected_profile) != p_sha or runner_sha256(root) != r_sha:
        raise ValueError("CLI profile or runner hash changed before execution")
    sess["state"] = "running"
    sess["runner_pid"] = os.getpid()
    sess["runner_started"] = process_started(os.getpid())
    atomic_write_json(sess_file, sess)
    outbox_dir = workspace / "outbox" / task_id / attempt_id
    outbox_dir.mkdir(parents=True, exist_ok=True)
    cfg = agy_cli_settings(root)
    try:
        outcome = execute_agy_task(
            root,
            payload,
            model=model,
            profile=expected_profile,
            nonce=nonce,
            timeout_seconds=cfg["timeout_seconds"],
            agy_bin=agy_bin,
        )
    except FileNotFoundError as error:
        outcome = {"ok": False, "error_class": "binary_missing", "error": str(error), "conversation_id": None, "observed_model": None}
    except Exception as error:
        outcome = {
            "ok": False,
            "error_class": classify_cli_error(str(error)),
            "error": f"{type(error).__name__}: {error}",
            "conversation_id": None,
            "observed_model": None,
        }
    common_meta = {
        "backend": "agy_cli",
        "requested_model": model,
        "observed_model": outcome.get("observed_model") or "unreported",
        "cli_profile": expected_profile,
        "cli_profile_sha256": p_sha,
        "cli_runner_sha256": r_sha,
        "nonce_sha256": sess["nonce_sha256"],
        "scope_unit": sess.get("scope_unit"),
        "usage": outcome.get("usage"),
        "duration_seconds": outcome.get("duration_seconds"),
        "num_turns": outcome.get("num_turns"),
    }
    if outcome.get("conversation_id"):
        common_meta["conversation_id"] = outcome["conversation_id"]
    if outcome.get("ok"):
        result_envelope = {
            "task_id": task_id,
            "attempt_id": attempt_id,
            "payload_hash": packet["payload_hash"],
            "hashes": payload["hashes"],
            "output": outcome["output"],
        }
        res_sha = _atomic_file_with_hash(outbox_dir / "result.json", result_envelope)
        receipt = {
            "source": "agy_cli",
            "task_id": task_id,
            "attempt_id": attempt_id,
            "payload_hash": packet["payload_hash"],
            "terminal_state": "completed",
            "workflow_sha256": None,
            "metadata": {**common_meta, "result_sha256": res_sha},
        }
        _atomic_file_with_hash(outbox_dir / "receipt.json", receipt)
        sess.update(state="terminated", terminal_state="completed", conversation_id=outcome["conversation_id"], finished_at=time.time())
        atomic_write_json(sess_file, sess)
        return receipt
    receipt = {
        "source": "agy_cli",
        "task_id": task_id,
        "attempt_id": attempt_id,
        "payload_hash": packet["payload_hash"],
        "terminal_state": "failed",
        "workflow_sha256": None,
        "metadata": {
            **common_meta,
            "error_class": outcome.get("error_class", "transport"),
            "error": str(outcome.get("error", "agy CLI execution failed"))[:2000],
        },
    }
    _atomic_file_with_hash(outbox_dir / "receipt.json", receipt)
    sess.update(
        state="terminated",
        terminal_state="failed",
        error_class=outcome.get("error_class", "transport"),
        conversation_id=outcome.get("conversation_id"),
        finished_at=time.time(),
    )
    atomic_write_json(sess_file, sess)
    return receipt


class CliPool:
    def __init__(self, root: Path, *, agy_bin: str | None = None):
        self.root = resolve_allowed_path(root, label="native cli pool root")
        self.agy_bin = agy_bin

    def start(self, job, attempt, role_cfg: dict) -> dict:
        profile = role_cfg["profile"]
        model = role_cfg["model"]
        nonce = secrets.token_hex(32)
        nonce_sha = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
        p_sha = profile_sha256(self.root, profile)
        r_sha = runner_sha256(self.root)
        scope_tools = _cgroup_scope_tools()
        scope_unit = f"hyblock-agy-{attempt.attempt_id}.scope" if scope_tools is not None else None
        sess_file = session_path(self.root, attempt.attempt_id)
        sess_file.parent.mkdir(parents=True, exist_ok=True)
        (runtime_dir(self.root) / "tmp").mkdir(parents=True, exist_ok=True)
        sess = {
            "version": 1,
            "root": str(self.root),
            "task_id": job.task_id,
            "attempt_id": attempt.attempt_id,
            "kind": job.kind,
            "lane": job.lane,
            "model": model,
            "profile": profile,
            "profile_sha256": p_sha,
            "runner_sha256": r_sha,
            "nonce_sha256": nonce_sha,
            "scope_unit": scope_unit,
            "state": "launching",
            "created_at": time.time(),
            "timeout_seconds": int(role_cfg["timeout_seconds"]),
        }
        atomic_write_json(sess_file, sess)
        env = child_environment(self.root)
        if scope_tools is not None:
            env.update(_systemd_env())
        env[NONCE_ENV_VAR] = nonce
        base_cmd = [
            sys.executable,
            "-E",
            "-s",
            "-B",
            "-m",
            "lab.native.agy_cli",
            "run",
            "--root", str(self.root),
            "--lane", job.lane,
            "--task-id", job.task_id,
            "--attempt-id", attempt.attempt_id,
        ]
        if self.agy_bin:
            base_cmd.extend(["--agy-bin", self.agy_bin])
        if scope_tools is not None:
            systemd_run, _ = scope_tools
            mem_bytes = int(role_cfg["memory_max_gb"] * 1024**3)
            swap_bytes = int(role_cfg["memory_swap_max_gb"] * 1024**3)
            cmd = [systemd_run, "--user", "--scope", f"--unit={scope_unit}"]
            if mem_bytes > 0:
                cmd.extend(["-p", f"MemoryMax={mem_bytes}", "-p", f"MemorySwapMax={swap_bytes}", "-p", "OOMPolicy=kill"])
            cmd.extend(["--", *base_cmd])
        else:
            cmd = base_cmd
        log_dir = lane_dir(self.root, job.lane) / "outbox" / job.task_id / attempt.attempt_id
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = (log_dir / "cli_runner.log").open("ab")
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=self.root,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log_file,
                stderr=log_file,
                start_new_session=(os.name != "nt"),
                shell=False,
            )
        finally:
            log_file.close()
        sess["pid"] = proc.pid
        sess["started"] = process_started(proc.pid)
        atomic_write_json(sess_file, sess)
        return {
            "backend": "agy_cli",
            "pid": proc.pid,
            "started": sess["started"],
            "scope_unit": scope_unit,
            "model": model,
            "profile": profile,
            "profile_sha256": p_sha,
            "runner_sha256": r_sha,
            "nonce_sha256": nonce_sha,
        }

    def reconcile(self, job, attempt) -> dict | None:
        outbox_dir = lane_dir(self.root, job.lane) / "outbox" / job.task_id / attempt.attempt_id
        receipt_path = outbox_dir / "receipt.json"
        if receipt_path.is_file():
            return None
        sess_file = session_path(self.root, attempt.attempt_id)
        if not sess_file.is_file():
            return None
        sess = read_json(sess_file)
        if sess.get("state") == "terminated" and receipt_path.is_file():
            return None
        pid = sess.get("pid")
        started = sess.get("started")
        alive = False
        if isinstance(pid, int) and pid > 0:
            actual = process_started(pid)
            if actual is not None and not (isinstance(started, int) and started > 0 and actual > 0 and actual != started):
                alive = True
        created = float(sess.get("created_at") or 0.0)
        timeout = float(sess.get("timeout_seconds") or agy_cli_settings(self.root)["timeout_seconds"]) + 60.0
        timed_out = False
        if alive and created > 0 and (time.time() - created) > timeout:
            timed_out = True
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
            alive = False
        if alive:
            return None
        if receipt_path.is_file():
            return None
        oom_info = _detect_cgroup_oom(sess.get("scope_unit") or "")
        oom = bool(oom_info and oom_info.get("oom_killed"))
        error_class = "oom" if oom else ("timeout" if timed_out else "process_crash")
        error_msg = (
            "CLI runner exceeded cgroup memory limit"
            if oom
            else ("CLI runner exceeded execution timeout" if timed_out else "CLI runner exited without writing terminal receipt")
        )
        receipt = {
            "source": "agy_cli",
            "task_id": job.task_id,
            "attempt_id": attempt.attempt_id,
            "payload_hash": job.payload_hash,
            "terminal_state": "failed",
            "workflow_sha256": None,
            "metadata": {
                "backend": "agy_cli",
                "requested_model": sess.get("model", "unknown"),
                "observed_model": "unreported",
                "cli_profile": sess.get("profile", ""),
                "cli_profile_sha256": sess.get("profile_sha256", ""),
                "cli_runner_sha256": sess.get("runner_sha256", ""),
                "nonce_sha256": sess.get("nonce_sha256", ""),
                "scope_unit": sess.get("scope_unit"),
                "error_class": error_class,
                "error": error_msg,
                "reconciled_by_broker": True,
                "oom": oom,
                "oom_details": oom_info,
            },
        }
        _atomic_file_with_hash(receipt_path, receipt)
        sess.update(state="terminated", terminal_state="failed", error_class=error_class, finished_at=time.time())
        atomic_write_json(sess_file, sess)
        return receipt


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Official agy CLI runner for authorized Hyblock B roles.")
    sub = parser.add_subparsers(dest="command", required=True)
    run_cmd = sub.add_parser("run")
    run_cmd.add_argument("--root", required=True)
    run_cmd.add_argument("--lane", required=True)
    run_cmd.add_argument("--task-id", required=True)
    run_cmd.add_argument("--attempt-id", required=True)
    run_cmd.add_argument("--agy-bin", default=None)
    options = parser.parse_args(argv)
    if options.command == "run":
        nonce = os.environ.get(NONCE_ENV_VAR, "")
        if not nonce:
            raise SystemExit(2)
        run_cli_attempt(
            Path(options.root),
            lane=options.lane,
            task_id=options.task_id,
            attempt_id=options.attempt_id,
            nonce=nonce,
            agy_bin=options.agy_bin,
        )
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
