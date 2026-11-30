import sys

sys.dont_write_bytecode = True

import argparse
import json
import os
from pathlib import Path
import subprocess


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--config-home", type=Path)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    native_python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    action = {"kind": "run_local_setup", "cwd": str(root),
              "script": str(root / "scripts" / ("native_bootstrap.ps1" if os.name == "nt" else "native_bootstrap.sh"))}
    result = {"ready": False, "local_ready": False, "native_ready": False, "running_observed": False,
              "phase": "python_environment_required", "root": str(root), "next_actions": [action]}
    if not native_python.is_file():
        result["reason"] = "The repository's native Python environment has not been created"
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
    try:
        checked = subprocess.run([str(native_python), "-B", "-c", probe, str(root / "requirements-native.txt")],
                                 cwd=root, capture_output=True, text=True, timeout=30, check=False)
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
            command = [str(native_python), "-B", "-m", "lab", "native", "--root", str(root), "doctor"]
            if args.config_home is not None:
                command.extend(["--config-home", str(args.config_home.resolve())])
            return subprocess.run(command, cwd=root, check=False).returncode
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result["reason"] = str(error)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
