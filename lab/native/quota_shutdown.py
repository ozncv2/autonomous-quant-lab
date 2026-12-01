import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

from lab.native.settings import runtime_dir, settings
from lab.paths import paths_for
from lab.store import atomic_write_json, read_json


ACTIVE_JOB_STATES = ("READY", "DISPATCHED", "RUNNING", "RESULT_READY", "APPLYING", "WAITING_NATIVE_TERMINATION")


def current_boot_id() -> str:
    path = Path("/proc/sys/kernel/random/boot_id")
    if path.is_file():
        try:
            return path.read_text(encoding="utf-8").strip()
        except OSError:
            pass
    return "unknown"


def _send_webhook(url: str, payload: dict) -> dict:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "hyblock-native-quota-shutdown/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return {"sent": True, "status": getattr(response, "status", 200)}
    except (OSError, urllib.error.URLError, ValueError) as error:
        return {"sent": False, "error": type(error).__name__}


def _default_poweroff() -> dict:
    result = subprocess.run(["sudo", "-n", "poweroff"], capture_output=True, text=True, timeout=15, check=False)
    return {"returncode": result.returncode, "stderr": result.stderr.strip()[-500:]}


def _is_quota_blocked(tick_result: dict) -> bool:
    maintenance = tick_result.get("maintenance") or {}
    maintenance_state = maintenance.get("state")
    if maintenance_state == "claimed":
        return False
    queue_info = tick_result.get("queue") or {}
    if queue_info.get("active_lanes"):
        return False
    if tick_result.get("workers"):
        return False
    if maintenance_state == "quota_backoff":
        return True
    counts = queue_info.get("counts") or {}
    waiting_quota = int(counts.get("WAITING_QUOTA", 0) or 0)
    if waiting_quota <= 0:
        return False
    return all(int(counts.get(state, 0) or 0) == 0 for state in ACTIVE_JOB_STATES)


def evaluate_quota_shutdown(
    root: Path,
    tick_result: dict,
    *,
    now: float | None = None,
    platform: str | None = None,
    boot_id: str | None = None,
    poweroff=None,
    notify=None,
) -> dict:
    runtime = settings(root).get("runtime", {})
    enabled = runtime.get("quota_auto_shutdown", False) is True
    after_seconds = max(300, int(runtime.get("quota_shutdown_after_seconds", 21600)))
    webhook_url = str(runtime.get("shutdown_webhook_url", "") or "").strip()
    if not enabled:
        return {"enabled": False, "state": "disabled"}

    if paths_for(root).stop.is_file():
        return {"enabled": True, "state": "suppressed_stop"}

    from lab.native.maintenance import _research_busy
    if _research_busy(root):
        return {"enabled": True, "state": "research_busy"}

    at = time.time() if now is None else float(now)
    observed_boot = current_boot_id() if boot_id is None else boot_id
    watch_file = runtime_dir(root) / "control" / "quota_watch.json"
    record = read_json(watch_file) if watch_file.is_file() else {}
    if not isinstance(record, dict) or record.get("boot_id") != observed_boot:
        record = {"version": 1, "boot_id": observed_boot, "quota_blocked_since": None, "shutdown_triggered": False}

    if not _is_quota_blocked(tick_result):
        if record.get("quota_blocked_since") is not None or not watch_file.is_file():
            record.update(quota_blocked_since=None, last_checked_at=at, shutdown_triggered=False)
            atomic_write_json(watch_file, record)
        return {"enabled": True, "state": "idle", "boot_id": observed_boot}

    since = record.get("quota_blocked_since")
    if not isinstance(since, (int, float)) or isinstance(since, bool):
        since = at
        record["quota_blocked_since"] = since
    elapsed = max(0.0, at - float(since))
    record["last_checked_at"] = at
    atomic_write_json(watch_file, record)

    if record.get("shutdown_triggered") is True:
        return {"enabled": True, "state": "shutdown_already_triggered", "boot_id": observed_boot, "elapsed_seconds": elapsed}

    if elapsed < after_seconds:
        return {
            "enabled": True,
            "state": "quota_countdown",
            "boot_id": observed_boot,
            "quota_blocked_since": since,
            "elapsed_seconds": elapsed,
            "shutdown_after_seconds": after_seconds,
            "remaining_seconds": max(0.0, after_seconds - elapsed),
        }

    effective_platform = sys.platform if platform is None else platform
    if effective_platform != "linux":
        return {"enabled": True, "state": "unsupported_platform", "platform": effective_platform, "elapsed_seconds": elapsed}

    event = {
        "version": 1,
        "root": str(root),
        "boot_id": observed_boot,
        "triggered_at": at,
        "quota_blocked_since": since,
        "elapsed_seconds": elapsed,
        "shutdown_after_seconds": after_seconds,
        "queue": tick_result.get("queue"),
        "maintenance_state": (tick_result.get("maintenance") or {}).get("state"),
        "reason": "Sustained Antigravity quota exhaustion while idle; shutting down VM cleanly",
    }
    notification = None
    if webhook_url:
        notification = (notify or _send_webhook)(webhook_url, event)
        event["notification"] = notification
    record["shutdown_triggered"] = True
    record["shutdown_triggered_at"] = at
    atomic_write_json(watch_file, record)
    atomic_write_json(runtime_dir(root) / "control" / "quota_shutdown_event.json", event)
    outcome = (poweroff or _default_poweroff)()
    event["poweroff"] = outcome
    atomic_write_json(runtime_dir(root) / "control" / "quota_shutdown_event.json", event)
    return {
        "enabled": True,
        "state": "shutdown_triggered",
        "boot_id": observed_boot,
        "elapsed_seconds": elapsed,
        "notification": notification,
        "poweroff": outcome,
    }
