import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
from pathlib import Path
import re
import stat

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))

from lab.native_disk import assert_allowed_path, resolve_allowed_executable, resolve_allowed_path
from lab.native_host import audit_launch_environment


NATIVE_ENVIRONMENT_VARIABLES = (
    "ANTIGRAVITY_LS_ADDRESS",
    "ANTIGRAVITY_CSRF_TOKEN",
    "ANTIGRAVITY_PROJECT_ID",
    "ANTIGRAVITY_CONVERSATION_ID",
)
SURFACES = ("unknown", "terminal", "workflow", "sidecar")
MALFORMED_LOCAL_DRIVE = re.compile(r"(?<![\w:/\\])[\\/]{2,}[A-Za-z]:[\\/]")


def _local_path(value, label):
    raw = assert_allowed_path(value, label)
    if raw.casefold().startswith("file:") or raw.startswith(("\\\\", "//")):
        raise ValueError("A direct local filesystem path is required")
    if not Path(raw).is_absolute():
        raise ValueError("An absolute local filesystem path is required")
    return raw


def _directory(value, label):
    path = resolve_allowed_path(value, label=label, strict=True)
    if not stat.S_ISDIR(path.lstat().st_mode):
        raise NotADirectoryError(label)
    return path


def _project_recovery(root):
    return {
        "kind": "repair_app_project_folder",
        "root": root,
        "instruction": "Open only the B project's gear icon > Settings > Folders. "
            "Replace the malformed folder using the local Add Folder picker. "
            "Start a new normal conversation in Local mode and rerun this probe there. "
            "Preserve the existing .venv, data copies and state.",
        "documentation": "https://antigravity.google/docs/settings",
        "automatic_repair_performed": False,
        "global_settings_change_required": False,
    }


def inspect_context(root, *, surface="unknown", environ=None):
    if surface not in SURFACES:
        raise ValueError("Unknown launch surface")
    values = os.environ if environ is None else environ
    presence = {name: isinstance(values.get(name), str) and bool(values[name].strip())
                for name in NATIVE_ENVIRONMENT_VARIABLES}
    workspace = values.get("WORKSPACES")
    malformed = isinstance(workspace, str) and bool(MALFORMED_LOCAL_DRIVE.search(workspace))
    report = {
        "schema": "antigravity_native_context_v1",
        "read_only": True,
        "launch_surface": {"declared": surface, "verified": False},
        "root": {"requested": os.fspath(root), "canonical": None, "allowed": False},
        "cwd": {"source": "os.getcwd", "observed": None, "allowed": False, "matches_root": False,
                "repository_match_expected": surface != "sidecar", "assessment": "not_checked"},
        "workspace_hint": {"source": "process_environment.WORKSPACES", "present": workspace is not None,
                           "malformed_local_drive_prefix": malformed, "scope": "lexical_hint_only",
                           "paths_accessed": False, "app_project_verified": False},
        "environment_presence": presence,
        "presence_definition": "nonempty value in this process only; values are never reported",
        "host_policy": {"checked": False, "ready": False},
        "venv": {"configuration_present": None, "python_present": None, "dependencies_checked": False},
        "ready_for_conversation_api": False,
        "readiness_scope": "local_prerequisites_for_an_api_attempt_only",
        "api_connection_attempted": False,
        "api_connection_verified": False,
        "native_acceptance_checked": False,
        "process_environment_modified": False,
        "persistent_environment_modified": False,
        "reason_codes": [],
        "next_actions": [],
    }
    try:
        requested = _local_path(root, "native repository")
        observed_cwd = os.getcwd()
        report["cwd"]["observed"] = observed_cwd
        _local_path(observed_cwd, "actual process cwd")
    except (OSError, ValueError, TypeError) as error:
        report["reason_codes"].append("local_path_required")
        report["path_error_type"] = type(error).__name__
        report["next_actions"].append(_project_recovery(None))
        return report
    policy = audit_launch_environment(environ=values)
    report["host_policy"] = {
        "checked": True, "ready": policy["ready"], "complete": policy["complete"],
        "blocking_codes": sorted({row["code"] for row in policy["blocking_reasons"]}),
        "warning_codes": sorted({row["code"] for row in policy["warnings"]}),
    }
    if not policy["ready"]:
        report["reason_codes"].append("host_policy_required")
        report["next_actions"].append({"kind": "inspect_host_policy",
            "instruction": "Run native_doctor.py for the exact host-policy finding. Do not change global settings automatically."})
        return report
    try:
        root_path = _directory(requested, "native repository")
        report["root"].update(canonical=str(root_path), allowed=True)
        cwd_path = _directory(observed_cwd, "actual process cwd")
        report["cwd"].update(allowed=True, matches_root=cwd_path == root_path)
        report["cwd"]["assessment"] = (
            "matches_repository" if cwd_path == root_path else
            "different_cwd_expected_for_declared_sidecar" if surface == "sidecar" else
            "repository_mismatch"
        )
        config_path = resolve_allowed_path(root_path / ".venv/pyvenv.cfg", label="native Python configuration")
        report["venv"]["configuration_present"] = config_path.is_file()
        python_path = root_path / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        try:
            resolve_allowed_executable(python_path, label="native Python")
            report["venv"]["python_present"] = True
        except FileNotFoundError:
            report["venv"]["python_present"] = False
    except (OSError, ValueError) as error:
        report["reason_codes"].append("local_path_validation_failed")
        report["path_error_type"] = type(error).__name__
        report["next_actions"].append({"kind": "inspect_local_paths",
            "instruction": "Check the requested B checkout and its Python environment with native_doctor.py; preserve existing data and state."})
        return report
    if surface == "sidecar":
        report["next_actions"].append({
            "kind": "inspect_sidecar_transport",
            "instruction": "App-managed sidecars normally start in their sidecar configuration directory. "
                "A different CWD is not evidence of a broken App project. The declared surface does not verify "
                "App ownership or native transport; inspect the App-managed sidecar status and its actual agentapi capability. "
                "These terminal API variable checks do not determine sidecar transport availability.",
            "documentation": "https://antigravity.google/docs/sidecars",
        })
    if malformed:
        report["reason_codes"].append("malformed_workspace_hint")
        report["next_actions"].append(_project_recovery(str(root_path)))
    elif not report["cwd"]["matches_root"] and surface != "sidecar":
        report["reason_codes"].append("cwd_root_mismatch")
        report["next_actions"].append({
            "kind": "rerun_with_repository_cwd",
            "root": str(root_path),
            "instruction": "Rerun this probe with the verified B checkout as the explicit process Cwd and --root. "
                "A different allowed CWD alone does not establish that the App project's folder configuration is broken.",
        })
    if not all(presence.values()) and surface != "sidecar":
        report["reason_codes"].append("native_environment_missing_in_this_process")
        report["next_actions"].append({
            "kind": "probe_native_app_context",
            "instruction": "Rerun this probe from the current B project's native terminal. "
                "Missing variables in a workflow or another process do not establish that the App API is unavailable. "
                "Use the installed conversations skill for an actual supported API check; never copy another session's credentials.",
        })
    if not all(report["venv"][key] for key in ("configuration_present", "python_present")):
        report["next_actions"].append({"kind": "inspect_python_environment",
            "instruction": "Run native_doctor.py to determine the existing setup stage before any setup action."})
    report["ready_for_conversation_api"] = bool(
        all(presence.values()) and report["cwd"]["matches_root"] and not malformed
    )
    if report["ready_for_conversation_api"]:
        report["next_actions"].append({"kind": "verify_conversation_api",
            "instruction": "Use the installed conversations skill and current process context for a read-only API check. "
                "Environment presence does not verify a connection, project identity, model, effort or permissions."})
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only native App process-context probe; does not repair App settings.")
    parser.add_argument("--root", default=str(Path(__file__).absolute().parents[1]))
    parser.add_argument("--surface", choices=SURFACES, default="unknown",
                        help="Declared launch source only; not verified evidence of a native App context.")
    args = parser.parse_args(argv)
    result = inspect_context(args.root, surface=args.surface)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ready_for_conversation_api"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
