import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).absolute().parent))

import native_doctor
from lab.native_disk import assert_allowed_environment, path_entries, resolve_allowed_executable, resolve_allowed_path
from lab.native_host import native_process_environment


def setup_environment(root, paths):
    allowed = {"PATH", "PATHEXT", "SYSTEMROOT", "WINDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
               "LANG", "LC_ALL", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
               "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"}
    effective = native_process_environment()
    env = {key: value for key, value in effective.items() if key.upper() in allowed}
    safe_path = []
    for entry in path_entries(effective["PATH"]):
        if entry:
            try:
                safe_path.append(str(resolve_allowed_path(entry.strip('"'), base=root, label="setup PATH")))
            except (OSError, ValueError):
                continue
    env["PATH"] = os.pathsep.join(safe_path)
    for key, value in tuple(env.items()):
        if key.upper() in {"SYSTEMROOT", "WINDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                           "SSL_CERT_FILE", "SSL_CERT_DIR", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"}:
            resolve_allowed_path(value, label="setup " + key)
    runtime = resolve_allowed_path(paths["runtime_directory"], base=root, label="setup runtime")
    if runtime == root or not runtime.is_relative_to(root):
        raise ValueError("Native runtime must be a dedicated directory inside the B checkout")
    directories = [runtime / name for name in ("tmp", "cache/pip", "cache/python", "cache/userbase")]
    for directory in directories:
        resolve_allowed_path(directory, label="setup temporary directory")
    env.update(TEMP=str(directories[0]), TMP=str(directories[0]), TMPDIR=str(directories[0]),
               PIP_CACHE_DIR=str(directories[1]), PYTHONPYCACHEPREFIX=str(directories[2]),
               PYTHONUSERBASE=str(directories[3]), XDG_CACHE_HOME=str(runtime / "cache"),
               PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1",
               PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", PYTHONUNBUFFERED="1")
    assert_allowed_environment(env, label="setup environment")
    return env, directories


def main(argv=None):
    arguments = list(sys.argv[1:] if argv is None else argv)
    args = native_doctor.arguments(arguments)
    if sys.version_info < (3, 13):
        print("Native setup requires Python 3.13 or newer", file=sys.stderr)
        return 2
    result = native_doctor.main([*arguments, "--policy-only"])
    if result or args.policy_only:
        return result
    try:
        root = resolve_allowed_path(args.root, label="native repository")
        paths = native_doctor.inspect_paths(root, args)
        env, directories = setup_environment(root, paths)
        venv = resolve_allowed_path(root / ".venv", label="native Python environment")
        python = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        try:
            resolve_allowed_executable(python, label="native Python")
            create = False
        except FileNotFoundError:
            create = True
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

        def run(*command, check=True, quiet=False):
            return subprocess.run(list(command), cwd=root, env=env, check=check,
                                  stdout=subprocess.DEVNULL if quiet else None,
                                  stderr=subprocess.DEVNULL if quiet else None)

        if create:
            run(sys.executable, "-E", "-s", "-B", "-m", "venv", str(venv))
        native_doctor.inspect_paths(root, args)
        resolve_allowed_executable(python, label="native Python")
        command = (str(python), "-E", "-s", "-B")
        run(*command, "-c", "import sys; sys.exit(int(sys.version_info < (3, 13)))")
        if run(*command, "-m", "pip", "--version", check=False, quiet=True).returncode:
            run(*command, "-m", "ensurepip", "--upgrade")
        requirements = resolve_allowed_path(root / "requirements-native.txt", label="native dependencies")
        run(*command, "-m", "pip", "install", "-r", str(requirements))
        run(*command, "-m", "pip", "install", "--no-deps", "-e", str(root))
        bootstrap = [*command, "-m", "lab", "native", "--root", str(root), "bootstrap"]
        for name in ("source_data", "source_locked", "data_dir", "locked_dir"):
            value = getattr(args, name)
            if value is not None:
                bootstrap.extend(["--" + name.replace("_", "-"), str(value)])
        if args.no_copy:
            bootstrap.append("--no-copy")
        return run(*bootstrap, check=False).returncode
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print("Native setup did not complete: " + str(error), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
