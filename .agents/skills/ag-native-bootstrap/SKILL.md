---
name: ag-native-bootstrap
description: Start or recover Antigravity System B from an existing installation using a single Gemini controller, pinned native startup workflow, custom workers, and a single App sidecar. Use when the user says start, finish setup, or continue, or when native acceptance is missing.
---

# Bootstrap Native System B

Read `AGENTS.md` and `docs/14-antigravity-otonom-isletim.md`. Exercise the user's standing authority for startup and System B maintenance; do not ask again for general permission on routine steps. In default controller mode, do not create six App projects, six model/effort receipts, or a Conversations API setup; do not carry over legacy `docs/10`, `docs/11`, or `docs/13` procedures.

## Determine Actual State

Run the dependency-free `scripts/native_doctor.py` with a verified Python interpreter using `-E -S -B`. Once the environment is ready, run `lab native doctor` and `status` with System B's own `.venv` Python. Do not treat System A history in `STATUS.md` as live System B output, nor legacy `EKSIKLER.md` items as new setup blockers.

If the terminal fails to start due to a `\\H:\...` CWD, do not repeat the failing call. Use `run_workflow` with explicit `Cwd="H:\algoritmic_hyblock_antigravity"` when supported by its real schema; `cd` inside a process that fails to launch does not resolve it. Do not blindly rewrite valid UNC/long-path prefixes. Follow the built-in `run-workflow` skill and the observed tool schema without inventing parameters or APIs.

Never search for interpreters or files on `G:`. Use an authorized absolute Python/Git path or System B's subprocess `PATH` sanitization. Never alter User/Machine `PATH` or `LAB_*` settings. Never treat persistent data-variable or registry blockers as clean, and never delete global settings. Maintain source, alias, temp, and cache boundaries; never inspect or prune System A's `G:` worktree.

## Preserve and Prepare Installation

If `local_ready=true`, do not repeat setup, `.venv` creation, or archive copying. When genuinely missing, pass real source and System B targets to `scripts/native_setup.py` or the platform launcher. Never let Windows `H:` defaults turn into relative directories on POSIX. Preserve physical copies and checkpoints; never use hardlinks/symlinks or continuous sync with System A.

In the prepared System B root, run using its own `.venv` interpreter:

~~~text
python -E -s -B -m lab native --root <actual-B-root> finalize
~~~

`finalize` prepares System B files, workspace hooks, and the single App sidecar without recopying the archive. The six spools hold logical role inputs rather than App projects. If an active or indeterminate attempt blocks refresh, never delete locks or receipts; transition to safe maintenance via `ag-native-maintain`. Never manually populate null/false acceptance fields with positive values.

## Bind the Controller via Real Native Workflow

In the existing standard Gemini conversation, execute `workflows/native_start.py` unchanged as a native Dynamic Workflow. If a controller is already registered, continue in that same conversation. Set explicit CWD to the real System B root and pass `args={"root":"<actual-B-root>"}`. Never run the script via plain Python, dynamic `exec` wrappers, or an external SDK.

In another conversation, do not mistake the hook's narrow bootstrap exception for general maintenance authority. Read only permitted directive/bootstrap files; if a prior real tool observation is recorded, pass the current `native_start.py` content with that exact observed argument structure. Never fabricate a schema or `bootstrap-tool.json` observation, disable the hook, or manually edit the controller record. Do not promise seamless cross-conversation migration across App versions or without prior observation; the standard path is continuing in the registered conversation.

The pinned script registers the controller with the real `CONVERSATION_ID`, exercises both registered custom profiles via real native calls, and feeds their `finish` outputs into the acceptance flow. Let real hook/model observations and real source hashes be recorded directly. Never write receipts in place of the script or fabricate hash/effort verification. Missing API connection variables inside the workflow do not block this path; never search for or copy tokens.

Research uses `hyblock-research-worker` and web discovery uses `hyblock-data-worker`. Never create arbitrary profiles or call `define_subagent`. Never grant file, terminal, MCP, or inter-agent tools to the research profile; the data profile permits only the supported web tools. Resolve missing native capabilities as a maintenance incident; never forge acceptance.

Children run with `model="inherit"`. Prefer the strongest available Gemini/Neon Extra setting solely via genuinely supported native capabilities. Record the observed model and leave unobserved effort unreported. Never treat lane names as model proof or ask for six UI verifications. Never bypass an explicit platform deny decision.

## Verify Live Research

Verify acceptance via `preflight --strict`, `doctor`, and `status`. After acceptance, the single supervisor transitions into the same broker loop; never launch a second broker. Starting the sidecar from the config directory is normal; interpreter and repository paths must be absolute. The App-provided `agentapi` delivers messages to the registered controller; delivery success alone does not prove task completion.

Observe a fresh research heartbeat, broker identity, and the first real task/attempt result. Setup heartbeats, config files, and offline tests are not proof of live research. Do not close the campaign after the first task; failed hypotheses trigger new candidates, and passing packages continue into further research.

If a fault occurs, claim it with `ag-native-maintain`, fix it within System B, run required tests, commit/push, and continue from the same installation. Never abandon a technical fault by handing a to-do list back to the user. Report only a concrete external blocker if genuine sign-in, an explicit access denial, or authority outside System B is required. Never claim uninterrupted model execution when the App/host is closed or quota is exhausted.

Never lift `STOP` automatically. If the user explicitly authorizes resumption, verify real state and use `resume`. Lease timeouts are not terminal proof; never re-dispatch a task that already holds a valid receipt.
