import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from lab.native.settings import child_environment, digest, file_hash, runtime_dir, settings, source_identity
from lab.native_disk import resolve_allowed_executable, resolve_allowed_path
from lab.paths import paths_for
from lab.policy import load_evaluation_policy, split_id
from lab.store import atomic_write_json, process_started, read_json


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
        for key, child in list(self.children.items()):
            if child.poll() is not None:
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
            elif not live and elapsed > 30:
                registered = isinstance(operation.get("pid"), int) or any(
                    (file.parent / name).is_file() for name in ("worker_started.json", "worker.lock"))
                if registered:
                    self._retry_dead(operation, file.parent, "Worker stopped before committing a result")
                elif operation.get("error") != "Waiting for a local worker registration after an ambiguous spawn":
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
                    self._retry_dead(operation, file.parent, operation["error"])

    def busy(self) -> bool:
        return any(read_json(path)["state"] in {"launching", "running", "terminating"}
                   for path in self.directory.glob("*/operation.json"))

    def request(self, action: str, hid: str, identity: dict) -> dict | None:
        if action not in {"leakcheck", "backtest", "holdout"}:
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
        operation.update(state="launching", launched_at=time.time(), attempts=operation.get("attempts", 0) + 1)
        operation.pop("pid", None)
        operation.pop("started", None)
        record = directory / "operation.json"
        output = directory / "result.json"
        atomic_write_json(record, operation)
        try:
            with (directory / "worker.log").open("ab") as log:
                child = subprocess.Popen([sys.executable, "-E", "-s", "-B", "-m", "lab.native.worker", "--root", str(self.root),
                                          "--action", operation["action"], "--hid", operation["hid"], "--output", str(output)],
                                         cwd=self.root, env=env, stdin=subprocess.DEVNULL,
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
                if read_json(path)["state"] in {"launching", "running", "terminating", "retry_wait"}]
