import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

import pytest


SCRIPT = Path(__file__).absolute().parents[1] / "scripts/native_hook.py"
SPEC = importlib.util.spec_from_file_location("native_workspace_hook", SCRIPT)
hook = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hook)
CONTROLLER = "a826e8f8-7129-4a7b-96f5-cdf3a4b1794b"
WORKER = "4d56cfba-5241-421d-aed9-e674bc17fd1f"


def _payload(root, conversation_id=CONTROLLER, *, tool="run_command", arguments=None, model="gemini-4-neon-xhigh"):
    return {
        "conversationId": conversation_id, "workspacePaths": [str(root)], "modelName": model,
        "toolCall": {"name": tool, "args": {"CommandLine": "echo checked", "Cwd": str(root)} if arguments is None else arguments},
    }


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _bind(repo_root, **changes):
    _write(repo_root / ".native-runtime/control/controller.json", {
        "root": str(repo_root), "conversation_id": CONTROLLER, "verified": False, "state": "pending", **changes,
    })


def _observation(root, conversation_id=CONTROLLER):
    return root / ".native-runtime/control/observations" / (conversation_id + ".json")


def test_metadata_observation_is_redacted_and_does_not_bind_controller(tmp_path):
    payload = _payload(tmp_path)
    secret = "DO-NOT-PERSIST-PRIVATE-CONTEXT"
    payload.update(transcriptPath="G:/" + secret, artifactDirectoryPath=secret,
                   lastUserInput=secret, ANTIGRAVITY_CSRF_TOKEN=secret, unexpected={"token": secret})
    payload["toolCall"]["args"]["CommandLine"] = secret
    assert hook.handle_event(tmp_path, "PreToolUse", payload) == {"decision": "allow"}
    record = json.loads(_observation(tmp_path).read_text())
    assert record["source"] == "native_hook" and record["conversation_id"] == CONTROLLER
    assert record["observed_model"] == "gemini-4-neon-xhigh"
    assert record["model_effort_verified"] is False and record["permissions_verified"] is False
    assert secret not in _observation(tmp_path).read_text()
    assert not (tmp_path / ".native-runtime/control/controller.json").exists()


def test_observation_tracks_native_events_without_inventing_effort_or_custom_identity(tmp_path):
    payload = _payload(tmp_path)
    assert hook.handle_event(tmp_path, "SessionStart", payload) == {}
    assert hook.handle_event(tmp_path, "PreInvocation", payload) == {}
    record = json.loads(_observation(tmp_path).read_text())
    assert record["events_seen"] == ["PreInvocation", "SessionStart"]
    assert not {"effort", "custom_agent", "parentConversationId", "agentName"} & set(record)


def test_pending_controller_is_not_replaced_by_child_observation(tmp_path):
    _bind(tmp_path)
    before = (tmp_path / ".native-runtime/control/controller.json").read_bytes()
    response = hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER, tool="view_file", arguments={"AbsolutePath": str(tmp_path / "AGENTS.md")}))
    assert response["decision"] == "deny"
    assert (tmp_path / ".native-runtime/control/controller.json").read_bytes() == before
    assert json.loads(_observation(tmp_path, WORKER).read_text())["tool_decision"] == "deny"


@pytest.mark.parametrize("tool", ["run_command", "view_file", "write_to_file", "run_workflow", "invoke_subagent", "unknown_tool", "manage_task"])
def test_bound_worker_cannot_access_file_terminal_or_control_tools(tmp_path, tool):
    _bind(tmp_path)
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER, tool=tool))["decision"] == "deny"


@pytest.mark.parametrize("tool,arguments", [("finish", {"answer": "done"}), ("search_web", {"query": "public historical dataset"}),
                                          ("read_url_content", {"Url": "https://example.com/data.csv"})])
def test_worker_finish_and_public_web_still_follow_existing_permissions(tmp_path, tool, arguments):
    _bind(tmp_path)
    response = hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER, tool=tool, arguments=arguments))
    assert response == {"decision": "allow"}
    assert "auto_approve" not in json.dumps(response) and "permissionOverrides" not in response


@pytest.mark.parametrize("url", [
    "http://example.com/data", "file:///G:/secret", "https://localhost/data", "https://LOCALHOST./data",
    "https://example.local/data", "https://intranet/data", "https://127.0.0.1/data", "https://10.0.0.1/data",
    "https://169.254.169.254/latest", "https://[::1]/data", "https://[fe80::1]/data", "https://127.1/data",
    "https://2130706433/data", "https://0177.0.0.1/data", "https://user:password@example.com/data",
    "https://example.com/data?api_key=secret", "https://example.com/data?%74oken=secret", "https://example.com\\@localhost/data",
    " https://example.com/data", "https://example.com:wrong/data", "https://example.com/\ndata",
])
def test_worker_private_or_credential_urls_are_denied_without_network_access(tmp_path, url, monkeypatch):
    import socket
    monkeypatch.setattr(socket, "getaddrinfo", lambda *args, **kwargs: pytest.fail("Hooks must not resolve network hosts"))
    _bind(tmp_path)
    response = hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER, tool="read_url_content", arguments={"Url": url}))
    assert response["decision"] == "deny"


def test_existing_controller_keeps_native_policy_without_new_auto_approval(tmp_path):
    _bind(tmp_path)
    response = hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, tool="write_to_file", arguments={"TargetFile": str(tmp_path / "source.py")}))
    assert response == {"decision": "allow"}


@pytest.mark.parametrize("model", ["claude-opus-5.5", "gpt-5.5", "orchestrator"])
def test_native_non_gemini_preinvocation_stops_without_claiming_success(tmp_path, model):
    response = hook.handle_event(tmp_path, "PreInvocation", _payload(tmp_path, model=model))
    assert response["terminationBehavior"] == "terminate"
    assert response["injectSteps"][0]["errorMessage"]["userMessage"]
    assert json.loads(_observation(tmp_path).read_text())["observed_model"] == model


@pytest.mark.parametrize("model", [None, "", "Gemini 4 Neon", "gemini-4-carbon-high"])
def test_missing_model_is_not_fabricated_and_gemini_metadata_is_preserved(tmp_path, model):
    assert hook.handle_event(tmp_path, "PreInvocation", _payload(tmp_path, model=model)) == {}
    observed = json.loads(_observation(tmp_path).read_text())["observed_model"]
    assert observed == (model or None)


def test_unrelated_or_multifolder_project_does_not_write_or_control_it(tmp_path):
    for paths in [[str(tmp_path / "elsewhere")], [str(tmp_path), "G:/other-system"], ["G:/other-system"]]:
        payload = _payload(tmp_path, model="claude-opus-5.5")
        payload["workspacePaths"] = paths
        assert hook.handle_event(tmp_path, "PreToolUse", payload) == {"decision": "allow"}
        assert hook.handle_event(tmp_path, "PreInvocation", payload) == {}
    assert not (tmp_path / ".native-runtime").exists()


@pytest.mark.parametrize("changes", [
    {"conversationId": "../../outside"}, {"conversationId": ""}, {"workspacePaths": "wrong"},
    {"toolCall": {"name": "run_command", "args": None}}, {"toolCall": {"name": None, "args": {}}},
])
def test_malformed_native_pretool_payload_is_denied(tmp_path, changes):
    payload = _payload(tmp_path) | changes
    response = hook.handle_event(tmp_path, "PreToolUse", payload)
    assert response["decision"] == "deny"
    assert not _observation(tmp_path).exists()


def test_corrupt_or_other_repository_controller_record_never_grants_controller_access(tmp_path):
    _bind(tmp_path, root=str(tmp_path / "another-project"))
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path))["decision"] == "deny"
    _bind(tmp_path, conversation_id="made-up-controller")
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path))["decision"] == "deny"


def test_controller_record_directory_does_not_enable_bootstrap_permissions(tmp_path):
    (tmp_path / ".native-runtime/control/controller.json").mkdir(parents=True)
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER))["decision"] == "deny"


@pytest.mark.parametrize("root", ["G:/untouched", r"G:\untouched", r"\\host\G$\untouched", "file:///G:/untouched"])
def test_forbidden_root_is_rejected_before_any_path_io(monkeypatch, root):
    monkeypatch.setattr(Path, "lstat", lambda *args, **kwargs: pytest.fail("A forbidden root must not be inspected"))
    monkeypatch.setattr(hook, "audit_launch_environment", lambda: pytest.fail("No host scan for an invalid root"))
    assert hook.handle_event(root, "PreToolUse", _payload(root))["decision"] == "deny"


def test_symlinked_control_path_is_not_followed(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (tmp_path / ".native-runtime").mkdir()
    (tmp_path / ".native-runtime/control").symlink_to(outside, target_is_directory=True)
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path))["decision"] == "deny"
    assert list(outside.iterdir()) == []


def test_cwd_repair_only_rewrites_existing_malformed_exact_b_root_argument():
    root = r"H:\algoritmic_hyblock_antigravity"
    assert hook.malformed_cwd_overwrite(root, "run_command", {"Cwd": r"\\H:\algoritmic_hyblock_antigravity" + "\\"}) == {"Cwd": root}
    assert hook.malformed_cwd_overwrite(root, "run_command", {"Cwd": "//H:/algoritmic_hyblock_antigravity/"}) == {"Cwd": root}
    for arguments in [{}, {"cwd": r"\\H:\algoritmic_hyblock_antigravity"}, {"Cwd": root}, {"Cwd": r"\\H:\other-project"},
                      {"Cwd": r"\\G:\algoritmic_hyblock_antigravity"}, {"Cwd": r"\\server\share"},
                      {"Cwd": r"\\?\H:\algoritmic_hyblock_antigravity"}, {"Cwd": r"\\H:\x\..\algoritmic_hyblock_antigravity"}]:
        assert hook.malformed_cwd_overwrite(root, "run_command", arguments) is None
    assert hook.malformed_cwd_overwrite(root, "run_workflow", {"Cwd": r"\\H:\algoritmic_hyblock_antigravity"}) is None


def test_installation_uses_absolute_venv_paths_and_preserves_other_hook_denies(tmp_path):
    root = tmp_path / "B checkout"
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    python.parent.mkdir(parents=True)
    python.write_text("test interpreter", encoding="utf-8")
    script = root / "scripts/native_hook.py"
    script.parent.mkdir()
    script.write_bytes(SCRIPT.read_bytes())
    unrelated = {"enabled": True, "PreToolUse": [{"matcher": "run_command", "hooks": [{"command": "existing-explicit-deny"}]}]}
    config = root / ".agents/hooks.json"
    _write(config, {"existing-policy": unrelated})
    first = hook.install_hooks(root)
    encoded = config.read_bytes()
    second = hook.install_hooks(root)
    assert first["changed"] is True and second["changed"] is False and config.read_bytes() == encoded
    result = json.loads(encoded)
    assert result["existing-policy"] == unrelated and set(result) == {"existing-policy", hook.HOOK_NAME}
    own = result[hook.HOOK_NAME]
    assert own["enabled"] is True
    assert own["PreToolUse"][0]["matcher"] == "*"
    command = own["PreToolUse"][0]["hooks"][0]["command"]
    if os.name != "nt":
        assert shlex.split(command) == [str(python), "-E", "-S", "-B", str(script), "--root", str(root), "--event", "PreToolUse"]
    assert first["global_configuration_modified"] is False and first["native_runtime_verified"] is False


def test_installation_rejects_other_interpreters_before_inspecting_them(tmp_path, monkeypatch):
    monkeypatch.setattr(hook, "resolve_allowed_executable", lambda *args, **kwargs: pytest.fail("An unrelated interpreter must not be resolved"))
    with pytest.raises(ValueError, match="checkout's .venv"):
        hook.install_hooks(tmp_path, python_executable="G:/unrelated/python.exe")


@pytest.mark.parametrize("stdin", ['{"conversationId":"one","conversationId":"two"}', "[]", "invalid", '{"invalid":NaN}'])
def test_cli_malformed_input_is_redacted_json_denial(tmp_path, stdin):
    completed = subprocess.run([sys.executable, "-E", "-S", "-B", str(SCRIPT), "--root", str(tmp_path), "--event", "PreToolUse"],
                               input=stdin, text=True, capture_output=True, check=False, cwd=tmp_path)
    assert completed.returncode == 0 and completed.stderr == ""
    assert json.loads(completed.stdout)["decision"] == "deny"
    assert stdin not in completed.stdout
    assert not (tmp_path / ".native-runtime").exists()


def _startup_call(root):
    path = root / "workflows/native_start.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    source = "async def start():\n    pass\n\nawait start()\n"
    path.write_text(source, encoding="utf-8")
    # A synthetic observed layout deliberately uses no assumed script field.
    return {"ObservedNativeSource": source, "ObservedWorkingDirectory": str(root),
            "ObservedArguments": {"root": str(root)}, "Title": "Start native controller"}


def _template(root):
    return root / ".native-runtime/control/bootstrap-tool.json"


@pytest.mark.parametrize("relative", sorted(hook.ONBOARDING_FILES))
def test_new_conversation_can_only_read_existing_exact_onboarding_files(tmp_path, relative):
    _bind(tmp_path)
    path = tmp_path / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("onboarding instructions\n", encoding="utf-8")
    result = hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="view_file", arguments={"AbsolutePath": str(path), "StartLine": 1}))
    assert result == {"decision": "allow"}
    assert json.loads((tmp_path / ".native-runtime/control/controller.json").read_text())["conversation_id"] == CONTROLLER


@pytest.mark.parametrize("target", ["state/native_installation.json", "README.md", "workflows/native_task.py",
                                    ".native-runtime/control/controller.json", "docs/../AGENTS.md", "G:/AGENTS.md"])
def test_onboarding_does_not_allow_arbitrary_file_reads(tmp_path, target):
    _bind(tmp_path)
    result = hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="view_file", arguments={"AbsolutePath": str(tmp_path / target)}))
    assert result["decision"] == "deny"


@pytest.mark.parametrize("bound", [False, True])
def test_observed_startup_layout_enables_only_same_native_workflow_for_new_conversation(tmp_path, bound):
    arguments = _startup_call(tmp_path)
    if bound:
        _bind(tmp_path)
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, tool="run_workflow", arguments=arguments)) == {"decision": "allow"}
    captured = json.loads(_template(tmp_path).read_text())
    assert captured["source_field"] == "ObservedNativeSource"
    assert captured["other_arguments"] == {key: value for key, value in arguments.items() if key != "ObservedNativeSource"}
    assert arguments["ObservedNativeSource"] not in _template(tmp_path).read_text()
    _bind(tmp_path)
    before = _template(tmp_path).read_bytes()
    result = hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER, tool="run_workflow", arguments=arguments))
    assert result == {"decision": "allow"}
    assert _template(tmp_path).read_bytes() == before
    assert json.loads((tmp_path / ".native-runtime/control/controller.json").read_text())["conversation_id"] == CONTROLLER
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="view_file", arguments={"AbsolutePath": str(_template(tmp_path))})) == {"decision": "allow"}


@pytest.mark.parametrize("mutation", ["source", "source_field", "directory", "root", "title", "extra"])
def test_unregistered_workflow_must_match_observed_layout_and_values(tmp_path, mutation):
    arguments = _startup_call(tmp_path)
    _bind(tmp_path)
    hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, tool="run_workflow", arguments=arguments))
    altered = json.loads(json.dumps(arguments))
    if mutation == "source":
        altered["ObservedNativeSource"] += "print('another operation')\n"
    elif mutation == "source_field":
        altered["InventedCodeField"] = altered.pop("ObservedNativeSource")
    elif mutation == "directory":
        altered["ObservedWorkingDirectory"] = str(tmp_path.parent)
    elif mutation == "root":
        altered["ObservedArguments"]["root"] = str(tmp_path.parent)
    elif mutation == "title":
        altered["Title"] = "Different task"
    else:
        altered["ExtraCode"] = "arbitrary code"
    result = hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, WORKER, tool="run_workflow", arguments=altered))
    assert result["decision"] == "deny"


def test_startup_template_reuses_observed_field_only_with_current_canonical_source(tmp_path):
    arguments = _startup_call(tmp_path)
    _bind(tmp_path)
    hook.handle_event(tmp_path, "PreToolUse", _payload(tmp_path, tool="run_workflow", arguments=arguments))
    changed = arguments["ObservedNativeSource"] + "# updated canonical startup\n"
    (tmp_path / "workflows/native_start.py").write_text(changed, encoding="utf-8")
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="run_workflow", arguments=arguments))["decision"] == "deny"
    arguments["ObservedNativeSource"] = changed
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="run_workflow", arguments=arguments)) == {"decision": "allow"}


def test_unknown_caller_cannot_learn_its_own_workflow_layout(tmp_path):
    arguments = _startup_call(tmp_path)
    _bind(tmp_path)
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="run_workflow", arguments=arguments))["decision"] == "deny"
    assert not _template(tmp_path).exists()


@pytest.mark.parametrize("addition", [{"accessToken": "private-token"}, {"Environment": {"KEY": "private"}},
                                      {"UnknownMetadata": "private"}, {"Title": "secret\nmultiline"}])
def test_startup_template_does_not_persist_unknown_or_sensitive_metadata(tmp_path, addition):
    arguments = _startup_call(tmp_path) | addition
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, tool="run_workflow", arguments=arguments)) == {"decision": "allow"}
    assert not _template(tmp_path).exists()


def test_source_in_write_tool_cannot_be_captured_as_startup_workflow(tmp_path):
    arguments = _startup_call(tmp_path)
    assert hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, tool="write_to_file", arguments=arguments)) == {"decision": "allow"}
    assert not _template(tmp_path).exists()


def test_onboarding_symlink_cannot_expose_another_file(tmp_path):
    _bind(tmp_path)
    (tmp_path / "private.txt").write_text("secret", encoding="utf-8")
    (tmp_path / "AGENTS.md").symlink_to(tmp_path / "private.txt")
    result = hook.handle_event(tmp_path, "PreToolUse", _payload(
        tmp_path, WORKER, tool="view_file", arguments={"AbsolutePath": str(tmp_path / "AGENTS.md")}))
    assert result["decision"] == "deny"
