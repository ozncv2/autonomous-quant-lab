import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
from pathlib import Path
import subprocess

sys.path.insert(0, str(Path(__file__).absolute().parents[1]))

from lab.native_disk import assert_allowed_path, resolve_allowed_executable, resolve_allowed_path
from lab.native_host import audit_launch_environment, native_process_environment


def inspect_paths(root, args):
    import tomllib

    observed = {}
    configuration = {}
    for name in ("system", "native"):
        file = resolve_allowed_path(root / "config" / (name + ".toml"), label=name + " configuration")
        configuration[name] = tomllib.loads(file.read_text(encoding="utf-8")) if file.is_file() else {}
    receipt_file = resolve_allowed_path(root / "state/native_installation.json", label="native installation")
    receipt = json.loads(receipt_file.read_text(encoding="utf-8")) if receipt_file.is_file() else {}
    if not isinstance(receipt, dict):
        raise ValueError("Native installation must be a JSON object")
    native = configuration["native"]
    paths = dict(configuration["system"].get("paths", {}))
    paths.update(native.get("paths", {}))
    defaults = native.get("bootstrap", {})
    for name in ("data_dir", "locked_dir"):
        value = getattr(args, name, None) or receipt.get(name) or paths.get(name)
        if value is not None:
            paths[name] = value
    for name in ("source_data", "source_locked"):
        key = name + "_dir"
        value = getattr(args, name, None) or receipt.get(key) or defaults.get(key)
        if value is not None:
            paths[key] = value
    paths["runtime_directory"] = native.get("runtime", {}).get("directory", ".native-runtime")
    if args.config_home is not None:
        paths["config_home"] = args.config_home
    for name, value in paths.items():
        assert_allowed_path(value, name)
    for name, value in paths.items():
        observed[name] = str(resolve_allowed_path(value, base=root, label=name))
    environment_file = resolve_allowed_path(root / ".venv/pyvenv.cfg", label="native Python configuration")
    if environment_file.is_file():
        for line in environment_file.read_text(encoding="utf-8").splitlines():
            if "=" not in line:
                continue
            name, value = (part.strip() for part in line.split("=", 1))
            if name in {"home", "executable", "base-executable", "base-prefix", "base-exec-prefix"} and value:
                assert_allowed_path(value, "native Python " + name)
                if name in {"executable", "base-executable"}:
                    resolve_allowed_executable(value, base=root, label="native Python " + name)
                else:
                    resolve_allowed_path(value, base=root, label="native Python " + name)
    return observed


def arguments(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).absolute().parents[1])
    parser.add_argument("--config-home", type=Path)
    parser.add_argument("--policy-only", action="store_true")
    for key in ("source-data", "source-locked", "data-dir", "locked-dir"):
        parser.add_argument("--" + key, type=Path)
    parser.add_argument("--no-copy", action="store_true")
    return parser.parse_args(argv)


def main(argv=None):
    args = arguments(argv)
    policy = audit_launch_environment()
    result = {"ready": False, "local_ready": False, "native_ready": False, "running_observed": False,
              "phase": "host_policy_required", "root": str(args.root), "host_policy": policy,
              "next_actions": [{"kind": "inspect_host_policy", "automatic_environment_changes": False}]}
    try:
        assert_allowed_path(args.root, "native repository")
        if not policy["ready"]:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 2
        root = resolve_allowed_path(args.root, label="native repository")
        resolve_allowed_executable(sys.executable, label="startup Python")
        result["checked_paths"] = inspect_paths(root, args)
    except (OSError, ValueError, TypeError, KeyError, ImportError) as error:
        result["reason"] = str(error)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    if args.policy_only:
        result.update(phase="host_policy_clear", host_policy_clear=True, next_actions=[])
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    native_python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    action = {"kind": "run_local_setup", "cwd": str(root),
              "script": str(root / "scripts" / ("native_bootstrap.ps1" if os.name == "nt" else "native_bootstrap.sh"))}
    result.update(phase="python_environment_required", root=str(root), next_actions=[action])
    try:
        resolve_allowed_executable(native_python, label="native Python")
    except FileNotFoundError:
        result["reason"] = "The repository's native Python environment has not been created"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    except (OSError, ValueError) as error:
        result.update(phase="host_policy_required", reason=str(error))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2
    probe = """
import importlib.metadata
import json
from pathlib import Path
import sys

issues = []
for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if not line.strip():
        continue
    name, expected = line.strip().split("==", 1)
    try:
        actual = importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        actual = None
    if actual != expected:
        issues.append({"package": name, "expected": expected, "observed": actual})
print(json.dumps({"version": list(sys.version_info[:3]), "prefix": str(Path(sys.prefix).resolve()),
                  "base_prefix": str(Path(sys.base_prefix).resolve()), "dependencies": issues}))
"""
    child_env = {key: value for key, value in native_process_environment().items()
                 if key.upper() not in {"PYTHONPATH", "PYTHONHOME"}}
    child_env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        requirements = resolve_allowed_path(root / "requirements-native.txt", label="native dependencies")
        checked = subprocess.run([str(native_python), "-E", "-s", "-B", "-c", probe, str(requirements)],
                                 cwd=root, env=child_env, capture_output=True, text=True, timeout=30, check=False)
        if checked.returncode:
            raise ValueError("The native Python environment could not be inspected: " + checked.stderr[-2000:])
        evidence = json.loads(checked.stdout)
        result["python_environment"] = evidence
        if tuple(evidence["version"]) < (3, 13) or evidence["prefix"] != str((root / ".venv").resolve()) or evidence["prefix"] == evidence["base_prefix"]:
            result["reason"] = "The native environment must be an independent virtual environment with Python 3.13 or newer"
        elif evidence["dependencies"]:
            result["phase"] = "python_dependencies_required"
            result["reason"] = "Pinned native runtime dependencies are missing or have different versions"
        else:
            command = [str(native_python), "-E", "-s", "-B", "-m", "lab", "native", "--root", str(root), "doctor"]
            if args.config_home is not None:
                command.extend(["--config-home", str(resolve_allowed_path(args.config_home, base=root, label="config_home"))])
            return subprocess.run(command, cwd=root, env=child_env, check=False).returncode
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
