from collections.abc import Mapping
import os
from typing import Any


DATA_ENVIRONMENT_VARIABLES = ("LAB_DATA_DIR", "LAB_LOCKED_DIR")
USER_ENVIRONMENT_KEY = "Environment"
MACHINE_ENVIRONMENT_KEY = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"
PATH_ENVIRONMENT_VARIABLES = frozenset({
    "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "SYSTEMROOT", "WINDIR",
    "PYTHONPYCACHEPREFIX", "PYTHONUSERBASE", "PYTHONHOME", "PIP_CACHE_DIR", "PIP_CONFIG_FILE",
    "XDG_CACHE_HOME", "XDG_CONFIG_HOME",
})
SEARCH_ENVIRONMENT_VARIABLES = frozenset({"PATH", "PYTHONPATH"})
GIT_CONTEXT_VARIABLES = frozenset({
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_INDEX_FILE", "GIT_CONFIG", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_PARAMETERS",
    "GIT_CONFIG_COUNT", "GIT_EXEC_PATH", "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM",
})


def _scope(source: str, status: str = "ok") -> dict[str, Any]:
    return {"status": status, "source": source,
            "values": {name: {"status": "unknown"} for name in DATA_ENVIRONMENT_VARIABLES}, "errors": []}


def _error(operation: str, error: BaseException, variable: str | None = None) -> dict[str, Any]:
    code = "permission_denied" if isinstance(error, PermissionError) or getattr(error, "winerror", None) == 5 else "read_failed"
    result = {"operation": operation, "code": code, "error_type": type(error).__name__}
    if variable is not None:
        result["variable"] = variable
    winerror = getattr(error, "winerror", None)
    if isinstance(winerror, int):
        result["winerror"] = winerror
    return result


def _absent(error: BaseException) -> bool:
    return isinstance(error, FileNotFoundError) or getattr(error, "winerror", None) in (2, 3)


def _registry_scope(registry: Any, hive: Any, key: str, source: str) -> dict[str, Any]:
    report = _scope(source)
    try:
        handle = registry.OpenKey(hive, key, 0, registry.KEY_READ)
    except OSError as error:
        if _absent(error):
            report["values"] = {name: {"status": "absent"} for name in DATA_ENVIRONMENT_VARIABLES}
            report["key_status"] = "absent"
        else:
            report["status"] = "error"
            report["errors"].append(_error("open_key", error))
        return report
    try:
        for name in DATA_ENVIRONMENT_VARIABLES:
            try:
                value, kind = registry.QueryValueEx(handle, name)
                if kind not in (registry.REG_SZ, registry.REG_EXPAND_SZ) or not isinstance(value, str):
                    report["errors"].append({"operation": "read_value", "variable": name, "code": "unsupported_value_type"})
                    continue
                report["values"][name] = {"status": "present", "value": value,
                    "value_type": "REG_EXPAND_SZ" if kind == registry.REG_EXPAND_SZ else "REG_SZ"}
            except OSError as error:
                if _absent(error):
                    report["values"][name] = {"status": "absent"}
                else:
                    report["errors"].append(_error("read_value", error, name))
    finally:
        try:
            registry.CloseKey(handle)
        except OSError as error:
            report["errors"].append(_error("close_key", error))
    if report["errors"]:
        report["status"] = "partial" if any(value["status"] != "unknown" for value in report["values"].values()) else "error"
    return report


def audit_data_environment(*, environ: Mapping[str, str] | None = None,
                           windows: bool | None = None, registry: Any = None) -> dict[str, Any]:
    values = os.environ if environ is None else environ
    scopes = {"process": _scope("os.environ"),
              "user": _scope(r"HKEY_CURRENT_USER\Environment"),
              "machine": _scope("HKEY_LOCAL_MACHINE\\" + MACHINE_ENVIRONMENT_KEY)}
    for name in DATA_ENVIRONMENT_VARIABLES:
        scopes["process"]["values"][name] = {"status": "present", "value": values[name]} if name in values else {"status": "absent"}
    is_windows = windows if windows is not None else os.name == "nt"
    if is_windows:
        if registry is None:
            try:
                import winreg
                registry = winreg
            except ImportError as error:
                for scope in ("user", "machine"):
                    scopes[scope]["status"] = "error"
                    scopes[scope]["errors"].append(_error("load_registry", error))
        if registry is not None:
            scopes["user"] = _registry_scope(registry, registry.HKEY_CURRENT_USER, USER_ENVIRONMENT_KEY, scopes["user"]["source"])
            scopes["machine"] = _registry_scope(registry, registry.HKEY_LOCAL_MACHINE, MACHINE_ENVIRONMENT_KEY, scopes["machine"]["source"])
    else:
        for scope in ("user", "machine"):
            scopes[scope]["status"] = "not_applicable"
            scopes[scope]["values"] = {}
    findings = [{"scope": scope, "source": report["source"], "variable": name, **value}
                for scope, report in scopes.items() for name, value in report["values"].items()
                if value["status"] == "present"]
    errors = [{"scope": scope, "source": report["source"], **error}
              for scope, report in scopes.items() for error in report["errors"]]
    return {"complete": not errors, "variables": list(DATA_ENVIRONMENT_VARIABLES), "scopes": scopes,
            "findings": findings, "errors": errors, "persistent_environment_modified": False}


def audit_launch_environment(*, environ: Mapping[str, str] | None = None,
                             windows: bool | None = None, registry: Any = None) -> dict[str, Any]:
    from lab.native_disk import assert_allowed_path, path_entries

    values = os.environ if environ is None else environ
    data = audit_data_environment(environ=values, windows=windows, registry=registry)
    path_findings, path_errors, checked, git_overrides = [], [], [], []
    for name, value in values.items():
        upper = name.upper()
        if upper in GIT_CONTEXT_VARIABLES:
            git_overrides.append({"code": "git_context_override", "variable": name, "source": "os.environ"})
        if upper not in PATH_ENVIRONMENT_VARIABLES | SEARCH_ENVIRONMENT_VARIABLES:
            continue
        checked.append(name)
        if not isinstance(value, str):
            path_errors.append({"code": "invalid_environment_value", "variable": name, "source": "os.environ"})
            continue
        for entry in path_entries(value) if upper in SEARCH_ENVIRONMENT_VARIABLES else [value]:
            if not entry:
                continue
            try:
                assert_allowed_path(entry, "launch environment " + name)
            except ValueError as error:
                path_findings.append({"code": "unsafe_environment_path", "variable": name, "value": entry,
                                      "source": "os.environ", "reason": str(error)})
    blocking = [{"code": "persistent_lab_override", **finding} for finding in data["findings"]
                if finding["scope"] in {"user", "machine"}]
    blocking.extend({"code": "persistent_environment_unreadable", "scope": error["scope"],
                     "source": error["source"], "detail": error} for error in data["errors"])
    blocking.extend(path_findings)
    blocking.extend(path_errors)
    blocking.extend(git_overrides)
    warnings = [{"code": "inherited_lab_override_ignored", **finding} for finding in data["findings"]
                if finding["scope"] == "process"]
    return {"ready": not blocking, "complete": data["complete"] and not path_errors,
            "data_environment": data, "path_environment": {"checked_variables": sorted(checked),
                "findings": path_findings, "errors": path_errors},
            "git_environment": {"overrides": git_overrides}, "blocking_reasons": blocking,
            "warnings": warnings, "persistent_environment_modified": False}
