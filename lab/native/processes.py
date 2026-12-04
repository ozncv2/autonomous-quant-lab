import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from lab.native.settings import child_environment, digest, file_hash, runtime_dir, settings, source_identity
from lab.native_disk import resolve_allowed_executable, resolve_allowed_path
from lab.paths import paths_for
from lab.policy import load_evaluation_policy, split_id
from lab.store import atomic_write_json, process_started, read_json


def _systemd_env() -> dict[str, str]:
    env: dict[str, str] = {}
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if not runtime and hasattr(os, "getuid"):
        candidate = f"/run/user/{os.getuid()}"
        if Path(candidate).is_dir():
            runtime = candidate
    if runtime:
        env["XDG_RUNTIME_DIR"] = runtime
        bus = Path(runtime) / "bus"
        if bus.exists() and "DBUS_SESSION_BUS_ADDRESS" not in os.environ:
            env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"
    return env


def _cgroup_scope_tools() -> tuple[str, str] | None:
    if sys.platform != "linux":
        return None
    systemd_run = shutil.which("systemd-run")
    systemctl = shutil.which("systemctl")
    if not systemd_run or not systemctl:
        return None
    runtime = _systemd_env().get("XDG_RUNTIME_DIR")
    if not runtime or not (Path(runtime) / "systemd" / "private").exists():
        return None
    return systemd_run, systemctl


def _memory_limits(root: Path) -> tuple[int, int]:
    runtime = settings(root).get("runtime", {})
    mem_gb = float(runtime.get("worker_memory_max_gb", 12))
    if mem_gb <= 0:
        return 0, 0
    swap_gb = max(0.0, float(runtime.get("worker_memory_swap_max_gb", 0)))
    return int(mem_gb * 1024**3), int(swap_gb * 1024**3)


def _detect_cgroup_oom(unit: str, exit_code: int | None = None) -> dict | None:
    if sys.platform != "linux" or not unit:
        return None
    systemctl = shutil.which("systemctl")
    if not systemctl:
        return None
    env = {**os.environ, **_systemd_env()}
    try:
        checked = subprocess.run(
            [systemctl, "--user", "show", unit, "-p", "Result", "-p", "ActiveState", "-p", "SubState", "-p", "MemoryPeak"],
            env=env, capture_output=True, text=True, timeout=10, check=False, shell=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    props: dict[str, str] = {}
    for line in checked.stdout.splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            props[key.strip()] = value.strip()
    if props.get("Result") != "oom-kill":
        return None
    peak_raw = props.get("MemoryPeak", "")
    peak = int(peak_raw) if peak_raw.isdigit() else None
    try:
        subprocess.run([systemctl, "--user", "reset-failed", unit], env=env,
                       capture_output=True, text=True, timeout=10, check=False, shell=False)
    except (OSError, subprocess.SubprocessError):
        pass
    return {
        "oom_killed": True,
        "source": "cgroup_v2_systemd",
        "unit": unit,
        "result": "oom-kill",
        "memory_peak_bytes": peak,
        "exit_code": exit_code if exit_code is not None else 137,
    }


def _preserve_measurements(root: Path) -> bool:
    try:
        from lab.harness.runner import recover_measurement_writes
        recover_measurement_writes(root)
        return True
    except Exception:
        return False


def _read_worker_phase(directory: Path) -> dict | None:
    path = directory / "worker_phase.json"
    if not path.is_file():
        return None
    try:
        data = read_json(path)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _is_strategy_memory_defect(operation: dict, phase: dict | None, limit_bytes: int | None) -> bool:
    if operation.get("action") not in {"leakcheck", "backtest", "verify_backtest"}:
        return False
    if not isinstance(phase, dict) or phase.get("phase") != "strategy_execution":
        return False
    if phase.get("action") not in {None, operation.get("action")}:
        return False
    if phase.get("hid") not in {None, operation.get("hid")}:
        return False
    if not isinstance(limit_bytes, int) or isinstance(limit_bytes, bool) or limit_bytes <= 0:
        return False
    baseline = phase.get("baseline_rss_anon_bytes")
    if not isinstance(baseline, int) or isinstance(baseline, bool) or baseline < 0:
        return False
    return baseline < int(limit_bytes * 0.5)


def resolve_oom_operations(root: Path, incident_id: str | None = None) -> int:
    directory = runtime_dir(root) / "operations"
    if not directory.is_dir():
        return 0
    resolved = 0
    for path in directory.glob("*/operation.json"):
        operation = read_json(path)
        if operation.get("state") == "oom_killed":
            operation["state"] = "oom_resolved"
            operation["oom_resolved_at"] = time.time()
            if incident_id:
                operation["resolved_by_incident"] = incident_id
            atomic_write_json(path, operation)
            resolved += 1
    return resolved


class WorkerPool:
    def __init__(self, root: Path):
        self.root = root
        self.directory = runtime_dir(root) / "operations"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.children: dict[str, subprocess.Popen] = {}

    def _process(self, operation: dict, directory: Path) -> dict | None:
        records = [operation]
        child = self.children.get(operation.get("operation_id"))
        if child is not None and child.poll() is None:
            records.append({"pid": child.pid, "started": process_started(child.pid)})
        for name in ("worker_started.json", "worker.lock"):
            path = directory / name
            if path.is_file():
                records.append(read_json(path))
        for data in records:
            pid = data.get("pid")
            if not isinstance(pid, int):
                continue
            started = process_started(pid)
            if started is not None and started == data.get("started"):
                if os.name != "nt":
                    try:
                        if Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] == "Z":
                            continue
                    except (OSError, IndexError):
                        pass
                return data
        return None

    def _live(self, operation: dict, directory: Path) -> bool:
        return self._process(operation, directory) is not None

    def _detect_oom(self, operation: dict, exit_code: int | None = None) -> dict | None:
        unit = operation.get("cgroup_unit")
        if not isinstance(unit, str) or not unit:
            return None
        detected = _detect_cgroup_oom(unit, exit_code=exit_code)
        if detected is None:
            return None
        if operation.get("memory_max_bytes") is not None:
            detected["memory_max_bytes"] = operation["memory_max_bytes"]
        if operation.get("memory_swap_max_bytes") is not None:
            detected["memory_swap_max_bytes"] = operation["memory_swap_max_bytes"]
        return detected

    def _handle_oom(self, operation: dict, directory: Path, oom: dict) -> None:
        preserved = _preserve_measurements(self.root)
        limit_bytes = oom.get("memory_max_bytes") or operation.get("memory_max_bytes")
        peak_bytes = oom.get("memory_peak_bytes")
        phase = _read_worker_phase(directory)
        strategy_defect = _is_strategy_memory_defect(operation, phase, limit_bytes)
        details = []
        if isinstance(limit_bytes, int) and limit_bytes > 0:
            details.append(f"limit={limit_bytes / (1024**3):.2f}GiB")
        if isinstance(peak_bytes, int) and peak_bytes > 0:
            details.append(f"peak={peak_bytes / (1024**3):.2f}GiB")
        if strategy_defect:
            baseline_bytes = phase["baseline_rss_anon_bytes"]
            details.append(f"pre_call_anon={baseline_bytes / (1024**3):.2f}GiB")
            if isinstance(phase.get("call_count"), int):
                details.append(f"calls={phase['call_count']}")
            suffix = f" ({', '.join(details)})" if details else ""
            message = (
                f"Strategy exceeded worker memory limit during {operation['action']} for {operation['hid']}"
                f" inside strategy_execution{suffix}; completed measurements preserved. "
                "Refactor large Hyblock table ingestion (e.g., hb_liquidation) to process rows in bounded chunks "
                "(2M-4M rows), read categorical .cat.codes / compact dtypes directly, and release intermediate arrays "
                "instead of holding many full-length 64-bit copies simultaneously"
            )
            output = directory / "result.json"
            if not output.is_file():
                atomic_write_json(output, {
                    "ok": False,
                    "root": str(self.root),
                    "action": operation["action"],
                    "hid": operation["hid"],
                    "exit_code": oom.get("exit_code", 137),
                    "error_type": "StrategyMemoryLimitExceeded",
                    "oom_killed": True,
                    "oom_scope": "strategy_execution",
                    "oom": oom,
                    "worker_phase": phase,
                    "measurements_preserved": preserved,
                    "error": message,
                })
            operation["state"] = "finished"
            operation["oom"] = oom
            operation["oom_scope"] = "strategy_execution"
            operation["worker_phase"] = phase
            operation["measurements_preserved"] = preserved
            operation["error"] = message
            operation["oom_at"] = time.time()
            atomic_write_json(directory / "operation.json", operation)
            return
        suffix = f" ({', '.join(details)})" if details else ""
        message = (
            f"Worker OOM-killed by Linux cgroup v2 during {operation['action']} for {operation['hid']}"
            f"{suffix}; halted without blind retries, completed measurements preserved, maintenance required"
        )
        output = directory / "result.json"
        if not output.is_file():
            atomic_write_json(output, {
                "ok": False,
                "root": str(self.root),
                "action": operation["action"],
                "hid": operation["hid"],
                "exit_code": oom.get("exit_code", 137),
                "error_type": "WorkerOOMKilled",
                "oom_killed": True,
                "oom": oom,
                "worker_phase": phase,
                "measurements_preserved": preserved,
                "error": message,
            })
        operation["state"] = "oom_killed"
        operation["oom"] = oom
        if phase is not None:
            operation["worker_phase"] = phase
        operation["measurements_preserved"] = preserved
        operation["error"] = message
        operation["oom_at"] = time.time()
        atomic_write_json(directory / "operation.json", operation)

    def _retry_dead(self, operation: dict, directory: Path, error: str) -> None:
        operation["error"] = error
        maximum = int(settings(self.root)["runtime"].get("max_task_attempts", 3))
        if operation.get("attempts", 1) < maximum:
            operation.update(state="retry_wait", retry_after=time.time() + 10)
        else:
            output = directory / "result.json"
            if not output.is_file():
                atomic_write_json(output, {"ok": False, "root": str(self.root), "action": operation["action"],
                                          "hid": operation["hid"], "exit_code": 1,
                                          "error_type": "WorkerRetriesExhausted", "error": error})
            operation["state"] = "finished"
        atomic_write_json(directory / "operation.json", operation)

    def reconcile(self) -> None:
        exited_codes: dict[str, int] = {}
        for key, child in list(self.children.items()):
            code = child.poll()
            if code is not None:
                exited_codes[key] = code
                self.children.pop(key)
        timeout = int(settings(self.root)["runtime"].get("harness_timeout_seconds", 43200))
        for file in self.directory.glob("*/operation.json"):
            operation = read_json(file)
            if operation["state"] not in {"launching", "running"}:
                continue
            output = file.parent / "result.json"
            live = self._live(operation, file.parent)
            if output.is_file() and not live:
                operation["state"] = "finished"
                atomic_write_json(file, operation)
                continue
            elapsed = time.time() - operation["launched_at"]
            if live and elapsed > timeout:
                process = self._process(operation, file.parent)
                os.kill(process["pid"], signal.SIGTERM)
                operation["state"] = "terminating"
                operation["error"] = "Harness exceeded its time budget"
                atomic_write_json(file, operation)
            elif not live:
                registered = isinstance(operation.get("pid"), int) or any(
                    (file.parent / name).is_file() for name in ("worker_started.json", "worker.lock"))
                if registered:
                    oom = self._detect_oom(operation, exited_codes.get(operation.get("operation_id")))
                    if oom is not None and oom.get("oom_killed") is True:
                        self._handle_oom(operation, file.parent, oom)
                        continue
                    if elapsed > 30:
                        self._retry_dead(operation, file.parent, "Worker stopped before committing a result")
                elif elapsed > 30 and operation.get("error") != "Waiting for a local worker registration after an ambiguous spawn":
                    operation["error"] = "Waiting for a local worker registration after an ambiguous spawn"
                    atomic_write_json(file, operation)
        for file in self.directory.glob("*/operation.json"):
            operation = read_json(file)
            if operation["state"] == "terminating" and not self._live(operation, file.parent):
                output = file.parent / "result.json"
                if output.is_file():
                    operation["state"] = "finished"
                    atomic_write_json(file, operation)
                else:
                    oom = self._detect_oom(operation, exited_codes.get(operation.get("operation_id")))
                    if oom is not None and oom.get("oom_killed") is True:
                        self._handle_oom(operation, file.parent, oom)
                    else:
                        self._retry_dead(operation, file.parent, operation["error"])

    def busy(self) -> bool:
        return any(read_json(path)["state"] in {"launching", "running", "terminating"}
                   for path in self.directory.glob("*/operation.json"))

    def oom_incidents(self) -> list[dict]:
        return [read_json(path) for path in sorted(self.directory.glob("*/operation.json"))
                if read_json(path).get("state") == "oom_killed"]

    def resolve_oom_incidents(self, incident_id: str | None = None) -> int:
        return resolve_oom_operations(self.root, incident_id=incident_id)

    def request(self, action: str, hid: str, identity: dict) -> dict | None:
        if action not in {"leakcheck", "backtest", "verify_backtest", "holdout"}:
            raise ValueError("Unsupported trusted worker action")
        manifest = paths_for(self.root).data_dir / "manifest.jsonl"
        bound = identity | {"execution": {"source_hash": source_identity(self.root)["source_hash"],
                 "policy_id": load_evaluation_policy(self.root).policy_id, "split_id": split_id(self.root),
                 "manifest_sha256": file_hash(manifest) if manifest.is_file() else "missing"}}
        key = digest({"action": action, "hid": hid, "identity": bound})
        directory = self.directory / key
        record = directory / "operation.json"
        output = directory / "result.json"
        if record.is_file():
            operation = read_json(record)
            if operation["state"] in {"oom_killed", "oom_resolved"}:
                return None
            if operation["state"] in {"finished", "handled"} and output.is_file():
                return read_json(output) | {"operation_id": key, "handled": operation["state"] == "handled"}
            if operation["state"] == "retry_wait" and operation["retry_after"] <= time.time() and not self.busy():
                self._launch(directory, operation)
            return None
        if self.busy():
            return None
        directory.mkdir(parents=True, exist_ok=True)
        operation = {"operation_id": key, "hid": hid, "action": action, "identity": bound, "attempts": 0}
        self._launch(directory, operation)
        return None

    def _launch(self, directory: Path, operation: dict) -> None:
        env = child_environment(self.root)
        resolve_allowed_executable(sys.executable, label="native worker Python")
        for key in ("TEMP", "TMP", "TMPDIR", "PIP_CACHE_DIR", "PYTHONPYCACHEPREFIX", "PYTHONUSERBASE", "XDG_CACHE_HOME"):
            resolve_allowed_path(env[key], label="native worker " + key).mkdir(parents=True, exist_ok=True)
        attempt = operation.get("attempts", 0) + 1
        operation.update(state="launching", launched_at=time.time(), attempts=attempt)
        for field in ("pid", "started", "cgroup_unit", "memory_max_bytes", "memory_swap_max_bytes", "oom", "oom_scope", "worker_phase"):
            operation.pop(field, None)
        phase_file = directory / "worker_phase.json"
        if phase_file.is_file():
            try:
                phase_file.unlink()
            except OSError:
                pass
        record = directory / "operation.json"
        output = directory / "result.json"
        worker_argv = [sys.executable, "-E", "-s", "-B", "-m", "lab.native.worker", "--root", str(self.root),
                       "--action", operation["action"], "--hid", operation["hid"], "--output", str(output)]
        command = worker_argv
        launch_env = env
        mem_bytes, swap_bytes = _memory_limits(self.root)
        tools = _cgroup_scope_tools() if mem_bytes > 0 else None
        if tools is not None:
            unit = f"hyblock-worker-{operation['operation_id'][:12]}-a{attempt}.scope"
            command = [
                tools[0], "--user", "--scope", f"--unit={unit}",
                "-p", f"MemoryMax={mem_bytes}",
                "-p", f"MemorySwapMax={swap_bytes}",
                "-p", "OOMPolicy=kill",
                "--",
                *worker_argv,
            ]
            operation["cgroup_unit"] = unit
            operation["memory_max_bytes"] = mem_bytes
            operation["memory_swap_max_bytes"] = swap_bytes
            launch_env = {**env, **_systemd_env()}
        atomic_write_json(record, operation)
        try:
            with (directory / "worker.log").open("ab") as log:
                child = subprocess.Popen(command, cwd=self.root, env=launch_env, stdin=subprocess.DEVNULL,
                                         stdout=log, stderr=subprocess.STDOUT, shell=False)
        except OSError as error:
            operation.update(state="finished", error=str(error))
            atomic_write_json(record, operation)
            atomic_write_json(output, {"ok": False, "root": str(self.root), "action": operation["action"],
                                       "hid": operation["hid"], "exit_code": 1,
                                       "error_type": type(error).__name__, "error": str(error)})
            return
        self.children[operation["operation_id"]] = child
        operation.update(state="running", pid=child.pid, started=process_started(child.pid))
        atomic_write_json(record, operation)

    def handled(self, operation_id: str) -> None:
        path = self.directory / operation_id / "operation.json"
        operation = read_json(path)
        operation["state"] = "handled"
        atomic_write_json(path, operation)

    def status(self) -> list[dict]:
        return [read_json(path) for path in self.directory.glob("*/operation.json")
                if read_json(path)["state"] in {"launching", "running", "terminating", "retry_wait", "oom_killed"}]
