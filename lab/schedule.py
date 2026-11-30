"""Generate Windows task wrappers and print registration commands."""

from pathlib import Path
import subprocess

from lab.paths import paths_for


def print_schedule(root: Path) -> None:
    root = root.resolve()
    scripts = root / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    log_dir = str(paths_for(root).data_dir) + "\\logs"
    for name, minutes in (("cycle", 5), ("status", 60)):
        script = scripts / f"run_{name}.cmd"
        batch_root = str(root).replace("%", "%%")
        batch_logs = str(log_dir).replace("%", "%%")
        content = (
            '@echo off\n'
            f'cd /d "{batch_root}" || exit /b 1\n'
            f'if not exist "{batch_logs}" mkdir "{batch_logs}"\n'
            f'"{batch_root}\\.venv\\Scripts\\python.exe" -m lab {name} '
            f'>> "{batch_logs}\\{name}.log" 2>&1\n'
        )
        script.write_bytes(content.replace("\n", "\r\n").encode("utf-8"))
        print(subprocess.list2cmdline([
            "schtasks", "/Create", "/TN", f"lab-{name}", "/SC", "MINUTE", "/MO", str(minutes),
            "/TR", f'"{script}"', "/F",
        ]))
