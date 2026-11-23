"""Run research cycles until the requested number of hypotheses can rest."""

from collections.abc import Callable
from datetime import datetime, timedelta
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from lab.orchestrator import CycleResult
from lab.paths import paths_for
from lab.registry import load_cards
from lab.schemas import HypothesisStatus
from lab.state import is_resting
from lab.store import read_json
from lab.timeutil import as_utc, to_istanbul, utcnow


WAIT_SECONDS = 30


# Console events that end the process without a Python exception (Windows).
CONSOLE_EVENTS = {2: "konsol penceresi kapatıldı", 5: "oturum kapatıldı", 6: "sistem kapanıyor"}
_console_handler = None


def console_event_message(event: int) -> str | None:
    reason = CONSOLE_EVENTS.get(event)
    return None if reason is None else f"RUN KILLED: {reason}"


def report_console_close(echo: Callable[..., None] = print) -> bool:
    """Log the reason before Windows ends the run with its console; returns whether it was installed."""
    global _console_handler
    if os.name != "nt":
        return False

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_uint)
    def handler(event):
        message = console_event_message(event)
        if message is not None:
            echo(message, flush=True)
        return False  # let the default handling go on

    _console_handler = handler  # the callback must outlive this call
    return bool(ctypes.windll.kernel32.SetConsoleCtrlHandler(handler, True))


def _statuses(root: Path) -> dict[str, HypothesisStatus]:
    return {card.id: card.status for card in load_cards(root) if card.id is not None}


def _resume_after(path: Path) -> datetime | None:
    try:
        data = read_json(path)
    except FileNotFoundError:
        return None
    return as_utc(datetime.fromisoformat(data["until"])) + timedelta(seconds=WAIT_SECONDS)


def _cycle_process(root: Path) -> CycleResult:
    try:
        child = subprocess.run([sys.executable, "-m", "lab", "cycle", "--json"], cwd=root,
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as error:
        return CycleResult("error", ok=False, message=f"lab cycle başlatılamadı: {error}")

    lines = child.stdout.splitlines()
    for index in range(len(lines) - 1, -1, -1):
        try:
            data = json.loads(lines[index])
        except (ValueError, RecursionError):
            continue
        match data:
            case {"action": str() as action, "hid": (str() | None) as hid,
                  "ok": bool() as ok, "message": str() as message}:
                # The child's other output (such as the harness variant table) still goes to run.log.
                for line in lines[:index] + lines[index + 1:]:
                    print(line, flush=True)
                return CycleResult(action, hid, ok, message)

    message = f"lab cycle geçerli bir JSON sonucu vermedi (çıkış kodu {child.returncode})"
    if child.stderr.strip():
        message += ": " + child.stderr.strip().splitlines()[-1]
    return CycleResult("error", ok=False, message=message)


def run_tours(
    root: Path, tours: int, *, max_cycles: int | None = None,
    sleep: Callable[[float], None] = time.sleep, now: Callable[[], datetime] = utcnow,
    cycle: Callable[..., CycleResult] | None = None,
) -> int:
    if tours < 1:
        raise ValueError("--tours en az 1 olmalı")
    if max_cycles is None:
        max_cycles = 12 * tours + tours // 10 + 1
    if max_cycles < 0:
        raise ValueError("--max-cycles negatif olamaz")

    paths = paths_for(root)
    completed: set[str] = set()
    cycles = 0
    while len(completed) < tours and cycles < max_cycles:
        if paths.stop.exists():
            break
        at = now()
        resume = _resume_after(paths.state / "pause.json")
        if resume is not None and at < resume:
            print(f"{to_istanbul(at):%Y-%m-%d %H:%M:%S} · paused · "
                  f"Devam zamanı {to_istanbul(resume):%Y-%m-%d %H:%M:%S}", flush=True)
            while not paths.stop.exists() and (delay := (resume - now()).total_seconds()) > 0:
                sleep(min(WAIT_SECONDS, delay))
            continue

        before = _statuses(root)
        started = now()
        result = _cycle_process(root) if cycle is None else cycle(root, now=now)
        duration = (now() - started).total_seconds()
        hid = result.hid
        outcome = {"busy": "kilit dolu", "paused": "duraklatıldı", "stopped": "STOP"}.get(result.action)
        if outcome is None:
            outcome = "başarılı" if result.ok else "başarısız"
            cycles += 1
            after = _statuses(root)
            completed.update(card_id for card_id, status in after.items()
                             if status != before.get(card_id) and is_resting(status))
            if hid is None and result.action == "analyst_new":
                hid = ", ".join(sorted(after.keys() - before.keys())) or None

        if result.message:
            outcome += f" ({' '.join(result.message.splitlines())})"
        print(f"{to_istanbul(started):%Y-%m-%d %H:%M:%S} · {result.action} · "
              f"{hid or '—'} · {outcome} · {duration:.1f} sn", flush=True)

        if result.action == "stopped":
            break
        if result.action == "busy" and not paths.stop.exists():
            sleep(WAIT_SECONDS)

    if len(completed) >= tours:
        print(f"RUN DONE: {len(completed)} tur", flush=True)
        return 0
    if cycles >= max_cycles:
        print(f"RUN STOPPED: döngü sınırı ({max_cycles}), {len(completed)}/{tours} tur", flush=True)
        return 1
    print(f"RUN STOPPED: STOP dosyası var ({paths.stop})", flush=True)
    return 0
