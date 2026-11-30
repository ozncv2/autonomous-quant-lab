import hashlib
from contextlib import contextmanager
import json
import os
from pathlib import Path, PureWindowsPath
import re
import subprocess


@contextmanager
def _startup_lock(root):
    path = root / ".native-start.lock"
    if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
        raise ValueError("native_start_lock_alias")
    with path.open("a+b") as handle:
        if path.stat().st_size == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError("native_start_already_running") from None
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _safe_root(value):
    raw = str(value)
    if re.search(r"(?:^|[/\\])g[:|]|[/\\]g\$", raw, re.IGNORECASE):
        raise ValueError("forbidden_native_root")
    if os.name != "nt" and PureWindowsPath(raw).drive:
        raise ValueError("windows_root_on_non_windows_host")
    root = Path(raw)
    if not root.is_absolute():
        raise ValueError("native_root_must_be_absolute")
    for path in (root, *root.parents):
        if path.is_symlink() or (hasattr(path, "is_junction") and path.is_junction()):
            raise ValueError("native_root_alias")
    return root.resolve()


def _call(root, action, request):
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    result = subprocess.run(
        [str(python), "-E", "-s", "-B", "-m", "lab", "native", "--root", str(root), "control", action],
        input=json.dumps(request, ensure_ascii=False, allow_nan=False), capture_output=True,
        text=True, encoding="utf-8", cwd=root, timeout=600, shell=False,
    )
    try:
        value = json.loads(result.stdout)
    except ValueError:
        raise RuntimeError("native_control_" + action + "_invalid_response") from None
    if result.returncode:
        raise RuntimeError("native_control_" + action + "_failed: " + str(value.get("error", value.get("state"))))
    return value


async def _start():
    if not callable(globals().get("agent")) or not globals().get("CONVERSATION_ID"):
        raise RuntimeError("run_with_native_dynamic_workflow")
    values = globals().get("args", {})
    root = _safe_root(values.get("root", Path.cwd()))
    if root != _safe_root(Path.cwd()):
        raise ValueError("run_workflow_with_explicit_B_Cwd")
    source = root / "workflows/native_start.py"
    if source.is_symlink() or source.parent.is_symlink():
        raise ValueError("native_start_script_alias")
    conversation = str(CONVERSATION_ID)
    with _startup_lock(root):
        await _run_start(root, source, conversation)


async def _run_start(root, source, conversation):
    phase("Bind native controller")
    prepared = _call(root, "bind", {
        "source": "native_workflow_context", "root": str(root), "conversation_id": conversation,
        "workflow_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
    })
    if prepared["state"] == "already_accepted":
        log("native_controller_already_accepted", conversation)
        return
    challenge = prepared["challenge"]
    returned = {}
    phase("Verify native worker profiles")
    for profile in prepared["profiles"]:
        if (root / "STOP").is_file():
            raise RuntimeError("STOP_is_active")
        expected = {"ready": True, "nonce": challenge["nonce"], "profile": profile}
        output = await agent(
            "Return exactly " + json.dumps(expected) + " using the workflow finish tool. "
            "This is a capability check. Do not search the web, access files, run commands or ask questions.",
            schema={"type": "object", "properties": {key: {"const": value} for key, value in expected.items()},
                    "required": list(expected), "additionalProperties": False},
            role="Native startup " + profile,
            type_name=profile,
            workspace="inherit",
            model="inherit",
        )
        if output != expected:
            raise RuntimeError("native_worker_probe_mismatch")
        returned[profile] = output
    phase("Accept native controller")
    accepted = _call(root, "accept", {
        "source": "workflow_return", "root": str(root), "conversation_id": conversation,
        "nonce": challenge["nonce"], "hashes": challenge["hashes"], "returns": returned,
    })
    log("native_controller_accepted", conversation, accepted["state"])
    del returned, challenge


await _start()
