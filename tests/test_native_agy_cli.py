from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import time
from uuid import uuid4

import pytest

from lab.native import agy_cli, controller
from lab.native.broker import Broker
from lab.native.contracts import TerminalEvidence
from lab.native.settings import (
    agy_cli_role_config,
    agy_cli_settings,
    file_hash,
    lane_dir,
    runtime_dir,
    source_identity,
)
from lab.native.tasks import queue_for
from lab.paths import paths_for
from lab.registry import load_card, transition
from lab.store import atomic_write_json, read_json
from test_native_bootstrap import bootstrap_root
from test_native_controller import _accept, _bind, controller_root
from test_native_dev_retry import BAD_IMPORT_SOURCE, GOOD_SOURCE, RecordingWorkers
from test_native_pipeline import NativeTransport, no_candidate, proposal, tick

import importlib.util

HOOK_SCRIPT = Path(__file__).resolve().parents[1] / "scripts/native_hook.py"
HOOK_SPEC = importlib.util.spec_from_file_location("native_hook_agy_cli_test", HOOK_SCRIPT)
hook = importlib.util.module_from_spec(HOOK_SPEC)
HOOK_SPEC.loader.exec_module(hook)


def _set_toml_section(root: Path, section: str, values: dict) -> None:
    path = root / "config/native.toml"
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    out = []
    in_section = False
    replaced = False
    rendered = [f"[{section}]"]
    for key, val in values.items():
        if isinstance(val, bool):
            rendered.append(f"{key} = {'true' if val else 'false'}")
        elif isinstance(val, str):
            rendered.append(f"{key} = {json.dumps(val)}")
        else:
            rendered.append(f"{key} = {val}")
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_section:
                in_section = False
            if stripped == f"[{section}]":
                in_section = True
                replaced = True
                out.extend(rendered)
                continue
        if not in_section:
            out.append(line)
    if not replaced:
        out.append("")
        out.extend(rendered)
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def _set_runtime_values(root: Path, updates: dict) -> None:
    path = root / "config/native.toml"
    lines = path.read_text(encoding="utf-8").splitlines()
    out = []
    in_runtime = False
    seen = set()
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            if in_runtime:
                for key, val in updates.items():
                    if key not in seen:
                        formatted = ("true" if val else "false") if isinstance(val, bool) else (json.dumps(val) if isinstance(val, str) else str(val))
                        out.append(f"{key} = {formatted}")
            in_runtime = stripped == "[runtime]"
            out.append(line)
            continue
        if in_runtime and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in updates:
                val = updates[key]
                formatted = ("true" if val else "false") if isinstance(val, bool) else (json.dumps(val) if isinstance(val, str) else str(val))
                out.append(f"{key} = {formatted}")
                seen.add(key)
                continue
        out.append(line)
    if in_runtime:
        for key, val in updates.items():
            if key not in seen:
                formatted = ("true" if val else "false") if isinstance(val, bool) else (json.dumps(val) if isinstance(val, str) else str(val))
                out.append(f"{key} = {formatted}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def _write_fake_agy(directory: Path, script_body: str) -> str:
    py_script = directory / "fake_agy.py"
    py_script.write_text(script_body, encoding="utf-8")
    if os.name == "nt":
        wrapper = directory / "fake_agy.cmd"
        wrapper.write_text(f'@echo off\r\n"{sys.executable}" -E -s -B "{py_script}" %*\r\n', encoding="utf-8")
        return str(wrapper)
    wrapper = directory / "fake_agy"
    wrapper.write_text(f"#!{sys.executable}\n{script_body}", encoding="utf-8")
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(wrapper)


def _setup_controller_system(controller_root: Path, agy_cfg: dict | None = None, runtime_updates: dict | None = None) -> Path:
    root = controller_root
    shutil.copytree(Path(__file__).resolve().parents[1] / "templates", root / "templates", dirs_exist_ok=True)
    api_target = root / "lab/harness/api.py"
    api_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(Path(__file__).resolve().parents[1] / "lab/harness/api.py", api_target)
    agy_src = Path(__file__).resolve().parents[1] / "lab/native/agy_cli.py"
    agy_dst = root / "lab/native/agy_cli.py"
    agy_dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(agy_src, agy_dst)
    if runtime_updates:
        _set_runtime_values(root, runtime_updates)
    if agy_cfg is not None:
        _set_toml_section(root, "agy_cli", agy_cfg)
    _accept(root, _bind(root))
    return root


class SyncCliPool:
    def __init__(self, root: Path, handler):
        self.root = root
        self.handler = handler
        self.calls = []
        self.reconcile_calls = []

    def start(self, job, attempt, role_cfg: dict) -> dict:
        self.calls.append((job.kind, job.lane, job.task_id, attempt.attempt_id, dict(role_cfg)))
        p_sha = agy_cli.profile_sha256(self.root, role_cfg["profile"])
        r_sha = agy_cli.runner_sha256(self.root)
        nonce_sha = hashlib.sha256(f"nonce-{attempt.attempt_id}".encode("utf-8")).hexdigest()
        conv_id = str(uuid4())
        outbox = lane_dir(self.root, job.lane) / "outbox" / job.task_id / attempt.attempt_id
        outbox.mkdir(parents=True, exist_ok=True)
        packet = read_json(lane_dir(self.root, job.lane) / "inbox" / job.task_id / attempt.attempt_id / "task.json")
        outcome = self.handler(job, attempt, role_cfg, packet)
        if outcome.get("write_observation", True):
            obs_model = outcome.get("observed_model", role_cfg["model"])
            obs_attempt = outcome.get("obs_attempt_id", attempt.attempt_id)
            obs_nonce = outcome.get("obs_nonce_sha256", nonce_sha)
            atomic_write_json(
                runtime_dir(self.root) / "control" / "observations" / f"{conv_id}.json",
                {
                    "version": 1,
                    "source": "native_hook",
                    "event": "PreToolUse",
                    "events_seen": ["PreInvocation", "PreToolUse", "SessionStart"],
                    "root": str(self.root),
                    "conversation_id": conv_id,
                    "observed_model": obs_model,
                    "workspace_binding": "exact_repository",
                    "observed_at": "2026-12-04T00:00:00+00:00",
                    "observation_only": True,
                    "model_effort_verified": False,
                    "permissions_verified": False,
                    "cli_attempt_id": obs_attempt,
                    "cli_task_id": job.task_id,
                    "cli_nonce_sha256": obs_nonce,
                    "cli_lane": job.lane,
                },
            )
        if outcome.get("ok"):
            envelope = {
                "task_id": job.task_id,
                "attempt_id": attempt.attempt_id,
                "payload_hash": packet["payload_hash"],
                "hashes": packet["payload"]["hashes"],
                "output": outcome["output"],
            }
            res_sha = agy_cli._atomic_file_with_hash(outbox / "result.json", envelope)
            receipt = {
                "source": "agy_cli",
                "task_id": job.task_id,
                "attempt_id": attempt.attempt_id,
                "payload_hash": packet["payload_hash"],
                "terminal_state": "completed",
                "workflow_sha256": None,
                "metadata": {
                    "backend": "agy_cli",
                    "requested_model": role_cfg["model"],
                    "observed_model": outcome.get("observed_model", role_cfg["model"]),
                    "conversation_id": conv_id,
                    "cli_profile": role_cfg["profile"],
                    "cli_profile_sha256": p_sha,
                    "cli_runner_sha256": r_sha,
                    "nonce_sha256": nonce_sha,
                    "result_sha256": res_sha,
                },
            }
            agy_cli._atomic_file_with_hash(outbox / "receipt.json", receipt)
        elif not outcome.get("no_receipt"):
            receipt = {
                "source": "agy_cli",
                "task_id": job.task_id,
                "attempt_id": attempt.attempt_id,
                "payload_hash": packet["payload_hash"],
                "terminal_state": "failed",
                "workflow_sha256": None,
                "metadata": {
                    "backend": "agy_cli",
                    "requested_model": role_cfg["model"],
                    "observed_model": outcome.get("observed_model", "unreported"),
                    "cli_profile": role_cfg["profile"],
                    "cli_profile_sha256": p_sha,
                    "cli_runner_sha256": r_sha,
                    "nonce_sha256": nonce_sha,
                    "error_class": outcome.get("error_class", "quota"),
                    "error": outcome.get("error", "synthetic cli failure"),
                },
            }
            agy_cli._atomic_file_with_hash(outbox / "receipt.json", receipt)
        return {
            "backend": "agy_cli",
            "pid": os.getpid(),
            "model": role_cfg["model"],
            "profile": role_cfg["profile"],
            "profile_sha256": p_sha,
            "runner_sha256": r_sha,
            "nonce_sha256": nonce_sha,
        }

    def reconcile(self, job, attempt) -> dict | None:
        self.reconcile_calls.append((job.task_id, attempt.attempt_id))
        return None


def test_agy_cli_settings_defaults_and_strict_role_allowlist(native_root):
    cfg = agy_cli_settings(native_root)
    assert cfg["developer_enabled"] is False
    assert cfg["audit_enabled"] is False
    assert cfg["model"] == "claude-opus-5-5-high"
    assert cfg["fallback_to_controller"] is True
    assert cfg["audit_fallback_to_controller"] is True
    assert agy_cli_role_config(native_root, "developer", "developer-neon") is None
    assert agy_cli_role_config(native_root, "audit", "audit-neon") is None

    _set_toml_section(native_root, "agy_cli", {"developer_enabled": True, "audit_enabled": True})
    dev = agy_cli_role_config(native_root, "developer", "developer-neon")
    aud = agy_cli_role_config(native_root, "audit", "audit-neon")
    assert dev["profile"] == "hyblock-developer-cli"
    assert aud["profile"] == "hyblock-auditor-cli"
    for kind, lane in [
        ("idea", "analysis-carbon"),
        ("idea", "analysis-neon"),
        ("critique", "analysis-carbon"),
        ("synthesis", "analysis-carbon"),
        ("review", "analysis-carbon"),
        ("data", "data-neon"),
        ("audit", "audit-carbon"),
        ("developer", "analysis-neon"),
    ]:
        assert agy_cli_role_config(native_root, kind, lane) is None

    _set_toml_section(native_root, "agy_cli", {"developer_profile": "hyblock-research-worker"})
    with pytest.raises(ValueError, match="developer_profile"):
        agy_cli_settings(native_root)

    _set_toml_section(native_root, "agy_cli", {"min_remaining_fraction": 1.5})
    with pytest.raises(ValueError, match="min_remaining_fraction"):
        agy_cli_settings(native_root)


def test_usage_parsing_quota_gate_cooldown_and_auto_return(native_root):
    raw = json.dumps({
        "status": "SUCCESS",
        "command": {
            "data": {
                "groups": [
                    {
                        "name": "Gemini",
                        "buckets": [{"id": "g-5h", "remaining_fraction": 0.9, "reset_time": "2026-12-04T15:00:00Z"}],
                    },
                    {
                        "name": "Claude and GPT models",
                        "buckets": [
                            {"id": "3p-5h", "window": "5h", "remaining_fraction": 0.75, "reset_time": "2026-12-04T15:00:00Z"},
                            {"id": "3p-weekly", "window": "weekly", "remaining_fraction": 1.0, "reset_time": "1970-01-01T00:00:00Z"},
                        ],
                    },
                ]
            }
        },
    })
    parsed = agy_cli.parse_usage_json(raw)
    assert parsed["buckets"]["3p-5h"]["remaining_fraction"] == 0.75
    assert parsed["buckets"]["3p-5h"]["reset_epoch"] is not None
    assert parsed["buckets"]["3p-weekly"]["reset_epoch"] is None

    now = 1_800_000_000.0
    calls = []

    def query_ok(_root):
        calls.append("ok")
        return {"buckets": {
            "3p-5h": {"remaining_fraction": 0.5, "reset_epoch": now + 3600},
            "3p-weekly": {"remaining_fraction": 0.8, "reset_epoch": None},
        }}

    gate1 = agy_cli.quota_gate(native_root, now=now, query_fn=query_ok)
    assert gate1["allow"] is True and len(calls) == 1
    gate2 = agy_cli.quota_gate(native_root, now=now + 10, query_fn=query_ok)
    assert gate2["allow"] is True and len(calls) == 1

    def query_both_low(_root):
        calls.append("low")
        return {"buckets": {
            "3p-5h": {"remaining_fraction": 0.0, "reset_epoch": now + 1000},
            "3p-weekly": {"remaining_fraction": 0.01, "reset_epoch": now + 9000},
        }}

    gate_low = agy_cli.quota_gate(native_root, now=now + 120, query_fn=query_both_low)
    assert gate_low["allow"] is False
    assert gate_low["reason"] == "opus_quota_low"
    assert gate_low["cooldown_until"] == now + 9000

    gate_cached_cd = agy_cli.quota_gate(native_root, now=now + 500, query_fn=lambda _r: pytest.fail("must use cooldown"))
    assert gate_cached_cd["allow"] is False
    assert gate_cached_cd["reason"] == "opus_cooldown_active"

    gate_recovered = agy_cli.quota_gate(native_root, now=now + 9005, query_fn=query_ok)
    assert gate_recovered["allow"] is True
    assert gate_recovered["reason"] == "quota_ok"

    gate_err = agy_cli.quota_gate(native_root, now=now + 9200, query_fn=lambda _r: None)
    assert gate_err["allow"] is True
    assert gate_err["reason"] == "usage_unavailable_proceed"

    until = agy_cli.record_opus_cooldown(native_root, now=now + 9300, query_fn=lambda _r: None)
    assert until == now + 9300 + 1800
    assert agy_cli.quota_gate(native_root, now=now + 9400, query_fn=query_ok)["allow"] is False


def test_execute_agy_task_single_and_multiturn_and_guards(native_root, tmp_path):
    (runtime_dir(native_root) / "tmp").mkdir(parents=True, exist_ok=True)
    dev_schema = {
        "type": "object",
        "properties": {"outcome": {"type": "string"}, "source": {"type": "string"}},
        "required": ["outcome", "source"],
    }
    base_payload = {
        "kind": "developer",
        "prompt": "Implement strategy",
        "output_schema": dev_schema,
        "role": "developer",
        "hashes": {"source_hash": "a" * 64, "workflow_sha256": "b" * 64},
    }

    single_source = GOOD_SOURCE
    single_bin = _write_fake_agy(
        tmp_path,
        f"""
import json, os, sys
line = sys.stdin.readline()
msg = json.loads(line)
assert msg["event"] == "user"
assert os.environ.get("HYBLOCK_OPUS_NONCE") == "test-nonce-1234567890"
print(json.dumps({{"event": "init", "conversation_id": "11111111-1111-4111-8111-111111111111", "init": {{"model": "claude-opus-5-5-high", "agent": "hyblock-developer-cli"}}}}), flush=True)
print(json.dumps({{"event": "step_update", "step_update": {{"step_type": "tool", "tool_name": "finish"}}}}), flush=True)
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "11111111-1111-4111-8111-111111111111", "num_turns": 1, "duration_seconds": 1.2, "structured_output": {{"outcome": "implemented", "source": {json.dumps(single_source)}}}}}}}), flush=True)
""",
    )
    res = agy_cli.execute_agy_task(
        native_root,
        base_payload,
        model="claude-opus-5-5-high",
        profile="hyblock-developer-cli",
        nonce="test-nonce-1234567890",
        timeout_seconds=30,
        agy_bin=single_bin,
    )
    assert res["ok"] is True, res
    assert res["output"] == {"outcome": "implemented", "source": single_source}
    assert res["observed_model"] == "claude-opus-5-5-high"
    assert res["conversation_id"] == "11111111-1111-4111-8111-111111111111"

    mt_dir = tmp_path / "mt"
    mt_dir.mkdir()
    mt_bin = _write_fake_agy(
        mt_dir,
        f"""
import json, sys
print(json.dumps({{"event": "init", "conversation_id": "22222222-2222-4222-8222-222222222222", "init": {{"model": "claude-opus-5-5-high", "agent": "hyblock-developer-cli"}}}}), flush=True)
t1 = json.loads(sys.stdin.readline())
assert "part 1 of 2" in t1["message"]["content"]
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "22222222-2222-4222-8222-222222222222", "num_turns": 1, "structured_output": {{"turn_type": "ack", "received_part": 1, "ready": True, "result": None}}}}}}), flush=True)
t2 = json.loads(sys.stdin.readline())
assert "final part 2 of 2" in t2["message"]["content"]
print(json.dumps({{"event": "result", "result": {{"status": "SUCCESS", "conversation_id": "22222222-2222-4222-8222-222222222222", "num_turns": 2, "structured_output": {{"turn_type": "final", "received_part": None, "ready": None, "result": {{"outcome": "implemented", "source": {json.dumps(single_source)}}}}}}}}}), flush=True)
""",
    )
    mt_payload = {
        **base_payload,
        "prompt_turns": {"standing": "Standing rules", "turns": ["Part one data", "Part two task"]},
    }
    mt_res = agy_cli.execute_agy_task(
        native_root,
        mt_payload,
        model="claude-opus-5-5-high",
        profile="hyblock-developer-cli",
        nonce="test-nonce-1234567890",
        timeout_seconds=30,
        agy_bin=mt_bin,
    )
    assert mt_res["ok"] is True, mt_res
    assert mt_res["output"] == {"outcome": "implemented", "source": single_source}
    assert mt_res["num_turns"] == 2

    bad_ack_dir = tmp_path / "bad_ack"
    bad_ack_dir.mkdir()
    bad_ack_bin = _write_fake_agy(
        bad_ack_dir,
        """
import json, sys
print(json.dumps({"event": "init", "conversation_id": "33333333-3333-4333-8333-333333333333", "init": {"model": "claude-opus-5-5-high", "agent": "hyblock-developer-cli"}}), flush=True)
sys.stdin.readline()
print(json.dumps({"event": "result", "result": {"status": "SUCCESS", "conversation_id": "33333333-3333-4333-8333-333333333333", "num_turns": 1, "structured_output": {"turn_type": "ack", "received_part": 2, "ready": True, "result": None}}}), flush=True)
""",
    )
    bad_ack = agy_cli.execute_agy_task(
        native_root,
        mt_payload,
        model="claude-opus-5-5-high",
        profile="hyblock-developer-cli",
        nonce="test-nonce-1234567890",
        timeout_seconds=30,
        agy_bin=bad_ack_bin,
    )
    assert bad_ack["ok"] is False and bad_ack["error_class"] == "invalid_output"

    wrong_model_dir = tmp_path / "wrong_model"
    wrong_model_dir.mkdir()
    wrong_model_bin = _write_fake_agy(
        wrong_model_dir,
        """
import json, sys
sys.stdin.readline()
print(json.dumps({"event": "init", "conversation_id": "44444444-4444-4444-8444-444444444444", "init": {"model": "gemini-4-neon", "agent": "hyblock-developer-cli"}}), flush=True)
""",
    )
    wrong_model = agy_cli.execute_agy_task(
        native_root,
        base_payload,
        model="claude-opus-5-5-high",
        profile="hyblock-developer-cli",
        nonce="test-nonce-1234567890",
        timeout_seconds=30,
        agy_bin=wrong_model_bin,
    )
    assert wrong_model["ok"] is False and wrong_model["error_class"] == "identity_mismatch"

    bad_tool_dir = tmp_path / "bad_tool"
    bad_tool_dir.mkdir()
    bad_tool_bin = _write_fake_agy(
        bad_tool_dir,
        """
import json, sys
sys.stdin.readline()
print(json.dumps({"event": "init", "conversation_id": "55555555-5555-4555-8555-555555555555", "init": {"model": "claude-opus-5-5-high", "agent": "hyblock-developer-cli"}}), flush=True)
print(json.dumps({"event": "step_update", "step_update": {"step_type": "tool", "tool_name": "run_command"}}), flush=True)
""",
    )
    bad_tool = agy_cli.execute_agy_task(
        native_root,
        base_payload,
        model="claude-opus-5-5-high",
        profile="hyblock-developer-cli",
        nonce="test-nonce-1234567890",
        timeout_seconds=30,
        agy_bin=bad_tool_bin,
    )
    assert bad_tool["ok"] is False and bad_tool["error_class"] == "tool_violation"

    quota_dir = tmp_path / "quota"
    quota_dir.mkdir()
    quota_bin = _write_fake_agy(
        quota_dir,
        """
import json, sys
sys.stdin.readline()
print(json.dumps({"event": "init", "conversation_id": "66666666-6666-4666-8666-666666666666", "init": {"model": "claude-opus-5-5-high", "agent": "hyblock-developer-cli"}}), flush=True)
print(json.dumps({"event": "result", "result": {"status": "ERROR", "error": "429 RESOURCE_EXHAUSTED: 5-hour quota exceeded"}}), flush=True)
""",
    )
    quota_res = agy_cli.execute_agy_task(
        native_root,
        base_payload,
        model="claude-opus-5-5-high",
        profile="hyblock-developer-cli",
        nonce="test-nonce-1234567890",
        timeout_seconds=30,
        agy_bin=quota_bin,
    )
    assert quota_res["ok"] is False and quota_res["error_class"] == "quota"


def test_hook_authorizes_only_bound_cli_session_and_preserves_observed_model(tmp_path, monkeypatch):
    conv = str(uuid4())
    controller_id = str(uuid4())
    nonce = "secret-cli-nonce-0123456789abcdef"
    nonce_sha = hashlib.sha256(nonce.encode("utf-8")).hexdigest()
    control = tmp_path / ".native-runtime/control"
    atomic_write_json(control / "controller.json", {"root": str(tmp_path), "conversation_id": controller_id})
    atomic_write_json(
        control / "cli_sessions/attempt-1.json",
        {
            "version": 1,
            "root": str(tmp_path),
            "task_id": "task-dev-1",
            "attempt_id": "attempt-1",
            "kind": "developer",
            "lane": "developer-neon",
            "model": "claude-opus-5-5-high",
            "profile": "hyblock-developer-cli",
            "nonce_sha256": nonce_sha,
            "state": "running",
        },
    )
    cli_transcript = "C:/Users/Test/.gemini/antigravity-cli/conversations/abc.jsonl"
    app_transcript = "C:/Users/Test/.gemini/antigravity/conversations/abc.jsonl"

    monkeypatch.delenv("HYBLOCK_OPUS_NONCE", raising=False)
    unauth = hook.handle_event(
        tmp_path,
        "PreInvocation",
        {"conversationId": conv, "workspacePaths": [str(tmp_path)], "modelName": "claude-opus-5-5-high", "transcriptPath": cli_transcript},
    )
    assert unauth["terminationBehavior"] == "terminate"

    monkeypatch.setenv("HYBLOCK_OPUS_NONCE", nonce)
    wrong_tx = hook.handle_event(
        tmp_path,
        "PreInvocation",
        {"conversationId": conv, "workspacePaths": [str(tmp_path)], "modelName": "claude-opus-5-5-high", "transcriptPath": app_transcript},
    )
    assert wrong_tx["terminationBehavior"] == "terminate"

    wrong_model = hook.handle_event(
        tmp_path,
        "PreInvocation",
        {"conversationId": conv, "workspacePaths": [str(tmp_path)], "modelName": "claude-sonnet-4", "transcriptPath": cli_transcript},
    )
    assert wrong_model["terminationBehavior"] == "terminate"

    ok_pre = hook.handle_event(
        tmp_path,
        "PreInvocation",
        {"conversationId": conv, "workspacePaths": [str(tmp_path)], "modelName": "claude-opus-5-5-high", "transcriptPath": cli_transcript},
    )
    assert ok_pre == {}

    ok_finish = hook.handle_event(
        tmp_path,
        "PreToolUse",
        {
            "conversationId": conv,
            "workspacePaths": [str(tmp_path)],
            "transcriptPath": cli_transcript,
            "toolCall": {"name": "finish", "args": {"outcome": "implemented"}},
        },
    )
    assert ok_finish == {"decision": "allow"}
    obs = read_json(control / "observations" / f"{conv}.json")
    assert obs["observed_model"] == "claude-opus-5-5-high"
    assert obs["cli_attempt_id"] == "attempt-1"
    assert obs["cli_nonce_sha256"] == nonce_sha
    assert obs["cli_lane"] == "developer-neon"

    for forbidden in ("search_web", "read_url_content", "view_file", "run_command", "write_to_file", "run_workflow"):
        resp = hook.handle_event(
            tmp_path,
            "PreToolUse",
            {
                "conversationId": conv,
                "workspacePaths": [str(tmp_path)],
                "transcriptPath": cli_transcript,
                "toolCall": {"name": forbidden, "args": {}},
            },
        )
        assert resp["decision"] == "deny"


def test_controller_cli_profile_validation_and_tamper_rejection(controller_root):
    root = controller_root
    loaded = controller.cli_profiles(root)
    assert set(loaded) == {"hyblock-developer-cli", "hyblock-auditor-cli"}
    assert loaded["hyblock-developer-cli"]["tools"] == ["finish"]

    dev_path = root / ".agents/agents/hyblock-developer-cli.md"
    original = dev_path.read_text(encoding="utf-8")
    dev_path.write_text(original.replace("  - finish", "  - finish\n  - run_command"), encoding="utf-8")
    with pytest.raises(ValueError, match="CLI capability profile"):
        controller.cli_profiles(root)
    dev_path.write_text(original, encoding="utf-8")

    _set_toml_section(root, "agy_cli", {"developer_enabled": True})
    dev_path.unlink()
    assert not controller.readiness(root, strict=False)["ready"]


def test_developer_opus_happy_path_and_mechanical_retry_chain(controller_root, card_data, spec):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": True, "audit_enabled": False},
        runtime_updates={"developer_static_retry": True, "verify_backtest_enabled": False},
    )
    candidate = proposal(card_data, spec)
    dev_calls = []

    def cli_handler(job, attempt, role_cfg, packet):
        assert job.kind == "developer" and job.lane == "developer-neon"
        dev_calls.append(packet["payload"])
        if len(dev_calls) == 1:
            return {"ok": True, "output": {"outcome": "implemented", "source": BAD_IMPORT_SOURCE}}
        return {"ok": True, "output": {"outcome": "implemented", "source": GOOD_SOURCE}}

    def native_respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Ready for implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest finished."}
        raise AssertionError(f"Unexpected native role: {payload['kind']}")

    pool = SyncCliPool(root, cli_handler)
    transport = NativeTransport(root, native_respond)
    workers = RecordingWorkers(root)
    broker = Broker(
        root,
        transport=transport,
        workers=workers,
        cli_pool=pool,
        quota_query=lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.9, "reset_epoch": None}}},
    )
    tick(broker, 16)

    assert len(dev_calls) == 2
    assert "previous_implementation_failure" in dev_calls[1]["context"]
    assert all(kind != "developer" for kind, _, _ in transport.calls)
    assert any(action == "leakcheck" for action, _, _ in workers.requests)
    assert load_card(root, "H-0001").status == "killed"


def test_proactive_quota_fallback_routes_developer_directly_to_gemini_controller(controller_root, card_data, spec):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": True, "audit_enabled": False, "fallback_to_controller": True},
        runtime_updates={"developer_static_retry": False, "verify_backtest_enabled": False},
    )
    candidate = proposal(card_data, spec)

    def native_respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Ready for deterministic implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest finished cleanly."}
        raise AssertionError(payload["kind"])

    pool = SyncCliPool(root, lambda *args: pytest.fail("Opus CLI must not start when proactive quota is low"))
    transport = NativeTransport(root, native_respond)
    broker = Broker(
        root,
        transport=transport,
        workers=RecordingWorkers(root),
        cli_pool=pool,
        quota_query=lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.0, "reset_epoch": time.time() + 3600}}},
    )
    tick(broker, 14)

    assert pool.calls == []
    dev_native = [packet for kind, lane, packet in transport.calls if kind == "developer"]
    assert len(dev_native) == 1
    dev_jobs = [job for job in broker.queue.list_jobs() if job.kind == "developer"]
    assert len(dev_jobs) == 1 and dev_jobs[0].state == "DONE"
    attempt = broker.queue.get_attempt(dev_jobs[0].attempt_id)
    assert attempt.backend == "native"
    assert attempt.attempt_metadata.get("fallback_reason") == "opus_quota_low"


def test_reactive_quota_fallback_preserves_attempt_budget_and_is_restart_idempotent(controller_root, card_data, spec):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": True, "audit_enabled": False, "fallback_to_controller": True},
        runtime_updates={"developer_static_retry": False, "verify_backtest_enabled": False},
    )
    candidate = proposal(card_data, spec)

    def native_respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Ready for deterministic implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic backtest finished cleanly."}
        raise AssertionError(payload["kind"])

    pool = SyncCliPool(root, lambda *args: {"ok": False, "error_class": "quota", "error": "429 quota exhausted"})
    transport = NativeTransport(root, native_respond)
    workers = RecordingWorkers(root)
    healthy_quota = lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.9, "reset_epoch": None}}}
    broker = Broker(root, transport=transport, workers=workers, cli_pool=pool, quota_query=healthy_quota)

    dev_job = None
    for _ in range(15):
        broker.collect()
        broker.apply_ready()
        devs = [j for j in broker.queue.list_jobs() if j.kind == "developer"]
        if devs and devs[0].state == "READY" and broker.queue.get_job_routing(devs[0].task_id)["fallback_count"] == 1:
            dev_job = devs[0]
            break
        broker.tick(publish=False, dispatch=False)
        broker.dispatch()

    assert dev_job is not None
    assert len(pool.calls) == 1
    assert broker.queue.non_quota_attempt_count(dev_job.task_id) == 0
    routing = broker.queue.get_job_routing(dev_job.task_id)
    assert routing["preferred_backend"] == "native"
    assert routing["fallback_count"] == 1

    restarted_pool = SyncCliPool(root, lambda *args: pytest.fail("Restarted broker must not re-launch Opus after fallback"))
    restarted_broker = Broker(root, transport=transport, workers=workers, cli_pool=restarted_pool, quota_query=healthy_quota)
    tick(restarted_broker, 6)

    assert restarted_pool.calls == []
    final_dev = restarted_broker.queue.get(dev_job.task_id)
    assert final_dev.state == "DONE"
    final_attempt = restarted_broker.queue.get_attempt(final_dev.attempt_id)
    assert final_attempt.backend == "native"
    assert final_attempt.number == 2
    assert restarted_broker.queue.non_quota_attempt_count(dev_job.task_id) == 1


def test_audit_opus_serial_cross_model_negative_verdict_and_partial_fallback(controller_root, card_data, spec, monkeypatch):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": False, "audit_enabled": True, "audit_fallback_to_controller": True},
        runtime_updates={"llm_parallelism": 1, "developer_static_retry": False, "verify_backtest_enabled": False},
    )
    candidate_id = "a" * 64
    monkeypatch.setattr("lab.harness.holdout.candidate_for_audit", lambda *_: {"candidate_id": candidate_id})
    candidate = proposal(card_data, spec)
    healthy_quota = lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.9, "reset_epoch": None}}}

    class GatePassWorkers(RecordingWorkers):
        def request(self, action, hid, identity):
            self.requests.append((action, hid, dict(identity)))
            key = f"{action}:{hid}:{identity}"
            if action == "backtest" and load_card(self.root, hid).status == "implemented":
                transition(self.root, hid, "gate_passed", "Synthetic gate pass", "harness")
            return {"ok": True, "operation_id": key, "handled": key in self.done}

    audit_native_calls = []

    def native_respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Ready for deterministic implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "audit":
            audit_native_calls.append(payload["hashes"]["candidate_id"])
            return {
                "candidate_id": payload["hashes"]["candidate_id"],
                "summary": "Gemini audit verified clean execution and no leakage defects.",
                "findings": [],
                "warnings": [],
            }
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "engineering", "rationale": "Retire after negative Opus audit."}
        raise AssertionError(payload["kind"])

    cli_audits = []

    def cli_audit_fail(job, attempt, role_cfg, packet):
        assert job.kind == "audit" and job.lane == "audit-neon"
        cid = packet["payload"]["hashes"]["candidate_id"]
        cli_audits.append(cid)
        return {
            "ok": True,
            "output": {
                "candidate_id": cid,
                "summary": "Opus audit detected a critical leakage issue in feature timing.",
                "findings": [
                    {
                        "category": "leakage",
                        "severity": "critical",
                        "line": 6,
                        "quote": 'ctx.hyblock("hb_liquidation")',
                        "issue": "Opus found concrete future-looking leakage defect.",
                    }
                ],
                "warnings": [],
            },
        }

    pool = SyncCliPool(root, cli_audit_fail)
    transport = NativeTransport(root, native_respond)
    broker = Broker(root, transport=transport, workers=GatePassWorkers(root), cli_pool=pool, quota_query=healthy_quota)
    tick(broker, 18)

    assert len(cli_audits) == 1
    assert len(audit_native_calls) == 1
    assert load_card(root, "H-0001").status == "killed"
    audit_neon_jobs = [j for j in broker.queue.list_jobs() if j.kind == "audit" and j.lane == "audit-neon"]
    assert len(audit_neon_jobs) == 1
    assert broker.queue.get_job_routing(audit_neon_jobs[0].task_id)["fallback_count"] == 0


def test_audit_partial_fallback_preserves_completed_carbon_and_completes_neon_on_gemini(controller_root, card_data, spec, monkeypatch):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": False, "audit_enabled": True, "audit_fallback_to_controller": True},
        runtime_updates={"llm_parallelism": 1, "developer_static_retry": False, "verify_backtest_enabled": False},
    )
    candidate_id = "b" * 64
    monkeypatch.setattr("lab.harness.holdout.candidate_for_audit", lambda *_: {"candidate_id": candidate_id})
    candidate = proposal(card_data, spec)
    healthy_quota = lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.9, "reset_epoch": None}}}

    class GatePassWorkers(RecordingWorkers):
        def request(self, action, hid, identity):
            self.requests.append((action, hid, dict(identity)))
            key = f"{action}:{hid}:{identity}"
            if action == "backtest" and load_card(self.root, hid).status == "implemented":
                transition(self.root, hid, "gate_passed", "Synthetic gate pass", "harness")
            return {"ok": True, "operation_id": key, "handled": key in self.done}

    audit_lanes_native = []

    def native_respond(payload):
        if payload["kind"] in {"idea", "synthesis"}:
            return candidate if payload["round_id"] == "round-000001" else no_candidate(payload)
        if payload["kind"] == "critique":
            return {"summary": "Ready for deterministic implementation.", "recommendation": "ready", "concerns": []}
        if payload["kind"] == "developer":
            return {"outcome": "implemented", "source": GOOD_SOURCE}
        if payload["kind"] == "audit":
            audit_lanes_native.append(payload["hashes"]["candidate_id"])
            return {
                "candidate_id": payload["hashes"]["candidate_id"],
                "summary": "Gemini audit verified clean execution and no leakage defects.",
                "findings": [],
                "warnings": [],
            }
        if payload["kind"] == "review":
            return {"action": "kill", "reason_category": "profitability", "rationale": "Synthetic test completed after audit."}
        raise AssertionError(payload["kind"])

    pool = SyncCliPool(root, lambda *a: {"ok": False, "error_class": "quota", "error": "429 quota exceeded"})
    transport = NativeTransport(root, native_respond)
    broker = Broker(root, transport=transport, workers=GatePassWorkers(root), cli_pool=pool, quota_query=healthy_quota)
    tick(broker, 22)

    assert len(pool.calls) == 1
    assert pool.calls[0][0] == "audit" and pool.calls[0][1] == "audit-neon"
    assert len(audit_lanes_native) == 2
    audit_jobs = {j.lane: j for j in broker.queue.list_jobs() if j.kind == "audit"}
    assert audit_jobs["audit-carbon"].state == "DONE"
    assert audit_jobs["audit-neon"].state == "DONE"
    assert broker.queue.get_job_routing(audit_jobs["audit-carbon"].task_id)["fallback_count"] == 0
    assert broker.queue.get_job_routing(audit_jobs["audit-neon"].task_id)["fallback_count"] == 1
    assert broker.queue.get_attempt(audit_jobs["audit-neon"].attempt_id).backend == "native"


def test_audit_select_batch_pair_skips_batch_when_opus_enabled_and_restores_on_rollback(controller_root):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": False, "audit_enabled": True},
        runtime_updates={"llm_parallelism": 2},
    )
    queue = queue_for(root)
    hashes = {
        "source_hash": source_identity(root)["source_hash"],
        "workflow_sha256": file_hash(root / "workflows/native_task.py"),
        "worker_profile_sha256": file_hash(root / ".agents/agents/hyblock-research-worker.md"),
        "candidate_id": "cand-123",
    }
    base_payload = {
        "kind": "audit",
        "hid": "H-0001",
        "prompt": "Audit strategy",
        "role": "audit",
        "output_schema": {"type": "object"},
        "hashes": hashes,
    }
    j1 = queue.enqueue("audit", base_payload, "audit-carbon", "aud-1")
    j2 = queue.enqueue("audit", base_payload, "audit-neon", "aud-2")
    healthy = lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.8, "reset_epoch": None}}}
    broker = Broker(root, transport=lambda *a: {"delivered": True}, quota_query=healthy)

    assert broker._select_batch_pair([j1, j2]) is None

    _set_toml_section(root, "agy_cli", {"developer_enabled": False, "audit_enabled": False})
    pair = broker._select_batch_pair([j1, j2])
    assert pair is not None and pair[0] == "audit" and [j.lane for j in pair[2]] == ["audit-carbon", "audit-neon"]


def test_audit_quota_fallback_preserves_completed_carbon_and_respects_no_fallback_flag(controller_root):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": False, "audit_enabled": True, "audit_fallback_to_controller": False},
        runtime_updates={"llm_parallelism": 1},
    )
    queue = queue_for(root)
    hashes = {
        "source_hash": source_identity(root)["source_hash"],
        "workflow_sha256": file_hash(root / "workflows/native_task.py"),
        "worker_profile_sha256": file_hash(root / ".agents/agents/hyblock-research-worker.md"),
        "candidate_id": "cand-999",
    }
    payload = {
        "kind": "audit",
        "hid": "H-0001",
        "prompt": "Audit strategy",
        "role": "audit",
        "output_schema": {"type": "object"},
        "hashes": hashes,
    }
    job = queue.enqueue("audit", payload, "audit-neon", "aud-neon-only")
    pool = SyncCliPool(root, lambda *a: {"ok": False, "error_class": "quota", "error": "429 quota exceeded"})
    broker = Broker(
        root,
        transport=lambda *a: pytest.fail("audit_fallback_to_controller=False must not dispatch to Gemini"),
        cli_pool=pool,
        quota_query=lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.9, "reset_epoch": None}}},
    )
    broker.dispatch()
    events = broker.collect()
    assert any(e.get("outcome") == "cli_waiting_quota" for e in events)
    reloaded = queue.get(job.task_id)
    assert reloaded.state == "WAITING_QUOTA"
    assert queue.get_job_routing(job.task_id)["fallback_count"] == 0


def test_cli_crash_oom_reconcile_and_low_memory_deferral(controller_root, monkeypatch):
    root = _setup_controller_system(
        controller_root,
        agy_cfg={"developer_enabled": True, "audit_enabled": False, "fallback_to_controller": True},
        runtime_updates={"llm_parallelism": 1},
    )
    queue = queue_for(root)
    hashes = {
        "source_hash": source_identity(root)["source_hash"],
        "workflow_sha256": file_hash(root / "workflows/native_task.py"),
        "worker_profile_sha256": file_hash(root / ".agents/agents/hyblock-research-worker.md"),
    }
    payload = {
        "kind": "developer",
        "hid": "H-0001",
        "prompt": "Code strategy",
        "role": "developer",
        "output_schema": {"type": "object"},
        "hashes": hashes,
    }
    job = queue.enqueue("developer", payload, "developer-neon", "dev-mem")
    healthy = lambda _r: {"buckets": {"3p-5h": {"remaining_fraction": 0.9, "reset_epoch": None}}}

    monkeypatch.setattr("lab.native.broker.has_memory_headroom", lambda _r: (False, 0.8))
    broker = Broker(root, transport=lambda *a: pytest.fail("must not dispatch"), quota_query=healthy)
    ev = broker.dispatch()
    assert any(item.get("outcome") == "deferred_low_memory" for item in ev)
    assert queue.get(job.task_id).state == "READY"

    monkeypatch.setattr("lab.native.broker.has_memory_headroom", lambda _r: (True, 10.0))
    real_pool = agy_cli.CliPool(root)
    attempt = queue.claim(
        job.task_id,
        lease_seconds=300,
        backend="agy_cli",
        attempt_metadata={
            "backend": "agy_cli",
            "model": "claude-opus-5-5-high",
            "profile": "hyblock-developer-cli",
            "profile_sha256": agy_cli.profile_sha256(root, "hyblock-developer-cli"),
            "runner_sha256": agy_cli.runner_sha256(root),
        },
    )
    atomic_write_json(
        agy_cli.session_path(root, attempt.attempt_id),
        {
            "version": 1,
            "root": str(root),
            "task_id": job.task_id,
            "attempt_id": attempt.attempt_id,
            "kind": "developer",
            "lane": "developer-neon",
            "model": "claude-opus-5-5-high",
            "profile": "hyblock-developer-cli",
            "profile_sha256": agy_cli.profile_sha256(root, "hyblock-developer-cli"),
            "runner_sha256": agy_cli.runner_sha256(root),
            "nonce_sha256": "f" * 64,
            "scope_unit": "hyblock-agy-dead.scope",
            "state": "running",
            "pid": 999999999,
            "started": 12345,
            "created_at": time.time() - 10,
            "timeout_seconds": 300,
        },
    )
    monkeypatch.setattr(agy_cli, "_detect_cgroup_oom", lambda unit: {"oom_killed": True, "unit": unit})
    broker_oom = Broker(
        root,
        transport=lambda *a: pytest.fail("CLI reconcile must never send controller _recovery"),
        cli_pool=real_pool,
        quota_query=healthy,
    )
    events = broker_oom.collect()
    assert any(item.get("outcome") == "cli_fallback_to_native" and item.get("error_class") == "oom" for item in events)
    assert queue.get(job.task_id).state == "READY"
    assert queue.get_job_routing(job.task_id)["preferred_backend"] == "native"
    assert not (runtime_dir(root) / f"recovery_requests/{attempt.attempt_id}.json").exists()
