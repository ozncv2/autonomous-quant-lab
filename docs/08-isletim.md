# 8. Operations

All commands are executed from the repository root (`autonomous-quant-lab`; historically `H:\github\algoritmic_hyblock` in the legacy Windows System A setup) using the virtual environment's Python interpreter.

## Launching Tours

To start N tours in the background inside a hidden window:

```powershell
scripts\run_tours.cmd 5
```

Because the process is spawned via WMI, it continues running even if the launching terminal or application closes. Logs append to `H:\algoritmic_hyblock_data\logs\run.log`, starting with `RUN START: pid …, N tur` and ending with `RUN DONE: N tur`. Each cycle appends one summary line (step, hypothesis, outcome, duration).

To run in the foreground or execute a single step:

```powershell
.\.venv\Scripts\python -m lab run --tours 5
```

```powershell
.\.venv\Scripts\python -m lab cycle
```

`lab run` executes steps until the requested number of hypotheses reach a terminal state (killed, rejected, or accepted). Each cycle executes in a separate Python subprocess. The system never waits for quota resets—tours begin immediately when launched.

## Stopping

Creating a file named `STOP` in the repository root halts execution cleanly before the next cycle (`RUN STOPPED: STOP dosyası var`). Delete `STOP` before restarting. Any interrupted cycle is automatically closed out on the subsequent run.

## Pauses and Recovery

- **Quota exhaustion:** If an agent hits a rate/quota ceiling, the loop pauses until the quota reset timestamp (or 30 minutes if unknown) and resumes automatically (`state/pause.json`).
- **Consecutive failures:** If the same step fails 3 times in a row (`state/failures.json`), a new-hypothesis failure pauses the loop for 60 minutes, whereas a hypothesis-specific failure moves that hypothesis to `parked` or back to `spec_ready` so the loop can continue with other work.
- **Partial writes:** On startup, the loop checks for truncated records under the state lock. Raw bytes from an incomplete line are preserved in a sibling `*.interrupted-*.tail` file. An interrupted spec registration completes the spec, card, and single `spec_added` event before continuing.
- **Locking:** If another process holds the state lock, a new run waits. If the lock-holding PID is no longer alive, the lock is immediately treated as stale.

## Reading Status

- `STATUS.md`: status headline, counters, next queued task, gate-passing and demo-ready candidates, recent decisions, and active warnings. Regenerated on every cycle, on run exit, and via `python -m lab status`. The status headline takes one of the following literal forms:

  | Emitted Status Line | Meaning |
  |---|---|
  | `ÇALIŞIYOR (N tur, başlangıç …)` | Running: `lab run` process is alive |
  | `DURAKLADI (çalışma sürüyor, devam …)` | Paused: process is alive, waiting on quota or retry backoff |
  | `BOŞTA (son çalışma … bitti: …)` | Idle: no active tour; reports how the last run finished |
  | `BOŞTA (son çalışma yarıda kesildi, …)` | Idle (aborted): prior process exited without writing a completion record (crash/shutdown) |
  | `DURDURULDU (STOP dosyası var)` | Stopped: `STOP` sentinel file exists in the repository root |

  State determination reads `state/run.json`, where `lab run` records its PID on start and exit outcome on finish (excluded from Git). If the status reads running (`ÇALIŞIYOR`) while the last update timestamp is more than one hour old, the process may be hung.
- `state/events.jsonl`: complete event stream; `error` and `brake` entries flag operational issues.
- `state/decisions.jsonl` and `state/summary.md`: latest Analyst decisions and overall research direction.
- `git log --oneline -20`: every cycle produces a commit (`cycle <step> <H-id>: ok`).
- `EKSIKLER.md`: count and details of open system limitations.

The checklist for answering status queries is defined in `CLAUDE.md`.

## Quota Measurement

The owner monitors only 5-hour and weekly quota percentages; dollar costs and raw token counts are not reported.

- **Claude:** Usage breakdown from the desktop application (5-hour, weekly, and per-model weekly).
- **Codex:**

```powershell
& "$HOME\.claude\skills\delegate\scripts\route.ps1" status
```

Measure before and after a tour; if a quota window resets mid-tour, the delta is skewed and should be noted in the report. `hesap1` is the owner's personal Codex account and is skipped whenever its 5-hour utilization reaches 80%. This cap must not be modified.

## Data Commands

```powershell
.\.venv\Scripts\python -m lab data download
```

```powershell
.\.venv\Scripts\python -m lab data check
```

```powershell
.\.venv\Scripts\python -m lab data hyblock-fetch
```

```powershell
.\.venv\Scripts\python -m lab data hyblock-import
```

```powershell
.\.venv\Scripts\python -m lab data hyblock-verify
```

See the root [`README.md`](../README.md) and [03-veri.md](03-veri.md) for details.

## Hypothesis and Backtest Commands

```powershell
.\.venv\Scripts\python -m lab next
```

```powershell
.\.venv\Scripts\python -m lab leakcheck H-0001
```

```powershell
.\.venv\Scripts\python -m lab backtest H-0001
```

`backtest` never reads locked holdout data. Run `python -m lab --help` for the full command list.

## Tests

```powershell
.\.venv\Scripts\python -m pytest
```

The full suite takes a few minutes (555 tests as of 2026-11-29). Never modify `lab/` code while a tour is running; stop execution first with `STOP`.

## Invariant Rules

- `config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md`, and `NOTLAR.md` are human-owned.
- Locked holdout data (`H:/algoritmic_hyblock_locked`) is read solely by the second-exam module; agents and exploratory scripts never access it.
- The legacy System A workspace operates strictly on the `H:` SSD; no files, data, caches, or temporary outputs are ever read from or written to the `G:` HDD.
- Purchased data is never trimmed, aggregated, or dropped without explicit owner approval.
- Committing and pushing to remote after each cycle is permitted in this project.
