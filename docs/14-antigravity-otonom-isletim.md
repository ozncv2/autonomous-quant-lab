# Antigravity System B: Autonomous Operation with a Single Controller

Date: November 30, 2026. Branch: `antigravity-native`. Current default: `runtime.execution_mode = "controller"`, `max_active = 1`.

This document is the active installation, research, and maintenance contract for System B. The research objectives in `docs/10-antigravity-native-tasarim.md` remain unchanged. The six App projects, six separate conversations, fixed Carbon/Neon effort receipts, and per-project permission acceptance described in `docs/10`, `docs/11`, and `docs/13` are not startup prerequisites for controller mode. System A remains completely independent with its own clone, data, environment, and state.

## 1. The Revised Installation Path

The earlier path required a separate App project and live UI verification for each lane. Repository code cannot synthesize project, model, or permission APIs that the installed App does not expose. When Conversations API connection variables were absent in the workflow environment, that path stalled at native acceptance even after local Python and data setup had completed.

The revised path registers the single existing standard Gemini conversation as the controller. The fixed Dynamic Workflow supplies its own real `CONVERSATION_ID`; registration requires no Conversations API, token discovery, or additional App projects. Research child workers run under restricted custom profiles. The broker, queue, physical data copy, harness, failure memory, and publishing layer remain intact.

Custom profiles are no longer prohibited on legacy quota grounds: a maintainer response dated November 30, 2026 on issue #1890 confirms that the additional quota consumption change was reverted. This does not mean all quota limits have been lifted or that model execution is unlimited. [Maintainer statement](https://github.com/google-antigravity/antigravity-cli/issues/1890#issuecomment-7270213103)

## 2. Components and Responsibilities

| Component | Responsibility |
|---|---|
| Single standard Gemini controller | Launches fixed native workflows; resolves System B maintenance incidents. |
| `hyblock-research-worker` | Produces analysis, protocol, synthesis, code, or audit outputs over a given package; has no file, terminal, or MCP tools. |
| `hyblock-data-worker` | Researches free data sources using only `search_web` and `read_url_content`; returns a declarative source definition. |
| `hyblock-developer-cli` / `hyblock-auditor-cli` | When `[agy_cli]` flags are enabled, executes exclusively `developer-neon` and `audit-neon` tasks on the official `agy` CLI with only the `finish` tool. |
| Fixed native workflows | Manage genuine native invocations, schema-constrained `finish` returns, task/attempt identity, and delivery flow. |
| Broker / harness | Builds task packages, validates outputs, applies code, ingests data, and runs backtests/holdout evaluations. |
| Single App sidecar / supervisor | Tracks startup acceptance, research dispatch, heartbeats, and maintenance incidents. |
| Six existing spools / lanes | Carry task packages and role separation; they are not separate App projects. |

The six logical names are preserved: `analysis-carbon`, `analysis-neon`, `developer-neon`, `audit-carbon`, `audit-neon`, `data-neon`. In controller mode, these names do not constitute proof that distinct models were used. Two independent analyses or audits execute in fresh child contexts and never see each other's output before initial submission; it is explicitly acknowledged that they may inherit the same Gemini model.

`max_active=1` prevents concurrent research messages and overlapping workflow launches against the single controller. This trades away parallel model throughput without sacrificing dual independent judgment or continuous research. As soon as one job's receipt completes, the next eligible role runs.

The tool list in each custom Markdown profile defines the allowed tools; native workflows support custom `type_name` invocations and schema-validated `finish` returns. At startup, live execution of this combination is verified via one genuine native return per profile on the installed version. [Custom subagents](https://antigravity.google/docs/subagents/) · [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows/)

## 3. Model, Context, and Access Boundaries

The controller is a standard Gemini conversation. The preference is the strongest Gemini/Neon Extra setting available on the account; automate selection only if the installed native surface genuinely supports it. Child workers use `model="inherit"`. The model ID observed by hooks is recorded as an observation; where no separate effort field is exposed, effort remains `unknown/unreported`. Model self-attestation, lane names, or preferred settings are never verification receipts. Missing effort metadata never forces the user through six manual UI model-picker tours.

The toolless research profile uses `tools: []` with empty MCP, skill, and plugin dependencies. Necessary role skill instructions are embedded directly inside the task package. The data profile has only official web tools; data downloading, verification, and adapter application remain inside the deterministic layer. Prohibitions against external Claude/Codex CLIs, third-party model APIs, and falling back to System A remain strictly enforced.

### 3.1 Narrow Official `agy` CLI Exception (`developer-neon` and Serial `audit-neon`)

Because Dynamic Workflow subagents in the installed Antigravity runtime accept only Gemini model classes, a narrow, allowlisted exception via the official Antigravity CLI (`agy`) is defined for strategy coding (`developer-neon`, including mechanical bug fixes) and optional cross-model secondary auditing (`audit-neon`). This capability is controlled by the `[agy_cli]` table in `config/native.toml` and is disabled by default (`developer_enabled = false`, `audit_enabled = false`):

- **Role boundary:** Only `("developer", "developer-neon")` -> `hyblock-developer-cli` and `("audit", "audit-neon")` -> `hyblock-auditor-cli` are allowlisted. All other roles (`idea`, `critique`, `synthesis`, `review`, `data`, `audit-carbon`) remain on the existing Gemini controller workflow.
- **Toollessness and cryptographic hook binding:** CLI profiles expose only the `finish` tool (`commandExecutionPolicy: "off"`, empty MCP/skill/plugin lists). For every CLI attempt, the broker generates a single-use cryptographic nonce (`HYBLOCK_OPUS_NONCE`) and writes a session record at `cli_sessions/<attempt_id>.json`. During `PreInvocation`, `scripts/native_hook.py` allows Opus execution only after verifying the active session, nonce SHA256, `/antigravity-cli/` transcript path, model match, and (on Linux) the `systemd-run --user --scope` cgroup unit; during `PreToolUse`, it denies every tool other than `finish`.
- **Serial cross-model audit:** When `audit_enabled = true`, the two audits execute serially rather than as a parallel native batch (`audit-carbon` via Gemini native, `audit-neon` via Opus CLI). Blinding between the two auditors and full-scope audit rules are preserved; a valid negative Opus audit finding never triggers fallback.
- **Shared quota gate, automatic fallback, and memory protection:** The broker monitors the `Claude and GPT models` buckets (`3p-5h`, `3p-weekly`) from `agy usage --json` via a shared `opus_state.json` cooldown record. If quota is low (proactive) or the CLI returns `quota`/`auth`/`binary_missing`/`oom` (reactive), and fallback is enabled, the task hands off atomically to the Gemini controller (`preferred_backend = "native"`) under the same `task_id`/`payload_hash` without consuming `max_task_attempts`. Once the cooldown expires, new tasks automatically return to Opus. On Linux, the CLI subprocess is bounded by a `systemd-run --user --scope` memory cap (`memory_max_gb = 4`) and a `MemAvailable` floor (`min_available_memory_gb = 2`).
- **Instant rollback:** Setting the `[agy_cli]` flags back to `false` immediately reverts the system to the standard Gemini controller plus parallel 2-Gemini audit batch with no corruption to the queue, results, or memory.

Workspace hooks record native conversation/tool/model observations and restrict tool execution outside the controller. For maintenance, the controller remains subject to normal System B tool policy; explicit platform deny rules are preserved. The shared hook payload supplies `conversationId`, `workspacePaths`, and `modelName`; undocumented parent ID, agent name, or effort fields are never assumed. [Hooks](https://antigravity.google/docs/hooks)

This boundary is not equivalent to six separate Windows sandboxes. Removing file/terminal tools from a worker does not prove that a separate OS user or container exists. Parent conversation history is never passed to children, though automatic `AGENTS`/rule files can enter context — never place raw holdout data, independent responses, or result-leaking includes inside them. The parent never summarizes workflow outputs to relay into subsequent workers. [Rules](https://antigravity.google/docs/rules)

## 4. Starting on an Installed Windows Machine

Preserve existing `.venv`, System B data copies, `native_installation.json`, queue, and checkpoints. When `local_ready=true`, do not repeat setup or archive copying. Update the branch without losing user changes; never hard reset or force-push.

Run from the real System B root with its own venv interpreter:

~~~powershell
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" finalize
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" doctor
~~~

`finalize` prepares System B files, workspace hooks, and the same single supervisor sidecar without recopying the archive. If an active or indeterminate attempt blocks refresh, never bypass it by deleting records; reconcile it safely via maintenance. Workflow, profile, and hook hashes are computed from the actual files on disk; whenever source files change, prior native acceptance does not carry over as valid.

If `run_command` fails to spawn with a broken `\\H:\...` CWD, do not retry it. Use explicit `Cwd="H:\algoritmic_hyblock_antigravity"` on the actual schema of the native workflow tool observed to work. Use supported tools to fix App folder registration if available; never fabricate CLI flags, deep links, or internal JSON schemas.

In the existing standard Gemini conversation, read the built-in `run-workflow` skill; if a controller is already registered, continue in that same conversation. Then execute **`workflows/native_start.py` unchanged as a native Dynamic Workflow**:

~~~text
Cwd: H:\algoritmic_hyblock_antigravity
args: {"root": "H:\\algoritmic_hyblock_antigravity"}
script: exact contents of workflows/native_start.py
~~~

This block illustrates the conceptual inputs; use the exact field names exposed by the installed tool. Never execute the workflow as plain `python workflows/native_start.py`. The script binds the controller using its real `CONVERSATION_ID`, obtains live native smoke/`finish` returns from both registered profiles, and completes acceptance with verified evidence. Never manually populate positive receipt fields.

While waiting on the two native returns, `native_start.py` holds the `.native-start.lock` OS lock. Parallel second starts and overlapping maintenance claims are rejected. File existence alone does not prove an active run; never delete the lock or assume an indeterminate native job has finished in order to restart.

In a different standard conversation, hooks allow only `view_file` reads of designated startup documents. Verbatim execution of the current `native_start.py` requires that the tool-argument structure of a prior genuine native invocation has already been observed and recorded at `<runtime>/control/bootstrap-tool.json` (default `.native-runtime/control/bootstrap-tool.json`). Tool field names are never guessed, and broad terminal/workflow permissions are never opened. Seamless automatic migration to a new conversation is not guaranteed; the existing registered System B conversation is the primary operating path. Never circumvent missing observation by disabling hooks, forging records, or forcibly replacing an active controller.

This flow does not require `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN`, or `ANTIGRAVITY_PROJECT_ID` inside the workflow environment. The sidecar reaches the registered controller through the documented `agentapi send-message` path. The `projectId` requirement for `new-conversation` is not imposed on messaging an existing conversation. [Sidecars](https://antigravity.google/docs/sidecars)

After acceptance, run `preflight --strict` and `status` using the same venv. Verify the supervisor's handoff to the research broker, a fresh research heartbeat bound to the same live process, and the first live task/attempt outcome. Never claim research is running if only config files or a setup heartbeat exist. Completion of the first job never terminates the campaign.

## 5. Genuine Local Setup on a New Machine

Use `-E -S -B scripts/native_doctor.py` with a verified Python interpreter. Do not run `python -m lab` with system Python when packages are missing. Where needed, pass the real source and System B target paths to the platform launcher or `scripts/native_setup.py`. Never create a Windows `H:` path as a relative folder on POSIX.

Initial data copying is physical and hash-verified. Never use hardlinks, symlinks, or continuous sync with System A. Resume from partial copy checkpoints rather than wiping them. Once local readiness completes, proceed to `finalize` and native `native_start.py`.

Never write `LAB_DATA_DIR`, `LAB_LOCKED_DIR`, or any other `LAB_*` variable into Windows User/Machine scopes. Never ignore persistent registry blockers or automatically delete global settings. Inherited `G:` entries in `PATH` are stripped solely inside System B subprocesses without accessing targets, leaving shared `PATH` untouched. Never use `G:` for data, interpreters, caches, or access probes, and never inspect, move, or prune System A's `G:` worktree.

## 6. Maintenance and Self-Healing

User authorization covers System B installation, continuous research, System B bug fixes, required tests, and commits/pushes to the `antigravity-native` branch. Do not ask for blanket re-approval on routine engineering decisions. Resolving research or operational defects does not depend on another ChatGPT conversation.

The supervisor sends maintenance incidents to the same controller. Using `ag-native-maintain` with System B's venv, inspect and claim the exact incident ID:

~~~text
python -E -s -B -m lab native --root <B-root> maintenance status
python -E -s -B -m lab native --root <B-root> maintenance claim <incident_id>
~~~

Begin remediation only when `claim_acquired=true`. Maintenance safely pauses new research dispatch. Never treat an active attempt or indeterminate worker as dead; wait for valid terminal proof/receipts. Never conceal issues by deleting queues, locks, or history. System A, the `G:` drive, `NOTLAR.md`, global environment settings, paid services, and real-money trading remain strictly outside maintenance scope. Never pass raw test data to models; use the deterministic harness.

If the maintenance conversation is interrupted, the claim is never cleared by timeout. Accounting for genuine activity and source changes, up to three spaced continuation reminders are sent to the same controller. A reminder is not a new claim: verify the current owner/incident ID and live native task state, and complete the remaining work under the same claim without opening a second maintenance cycle. Ambiguous deliveries or exhausted retry counts never substitute for terminal proof.

Fix the root cause, run required tests, and commit/push your changes to the authorized branch while preserving user edits. Whenever workflows, profiles, or hooks change, run `finalize` at a safe point and renew real `native_start.py` acceptance. The same sidecar is preserved and no second broker is started; when necessary, an updated idle supervisor exits cleanly so the App restarts it.

Save genuine evidence to a JSON file inside System B and report the incident outcome:

~~~text
python -E -s -B -m lab native --root <B-root> maintenance report <incident_id> --outcome resolved --evidence <evidence.json>
~~~

| Outcome | Meaning |
|---|---|
| `resolved` | Issue fixed; required test and native acceptance evidence recorded. |
| `retryable` | Transient infrastructure, quota, or transport issue; record preserved for controlled retry. |
| `blocked` | Genuine login, explicit platform denial, or out-of-scope authority required; exact blocker recorded. |

Record the real error, fix/commit, test output, and relevant IDs in the evidence file; never report an unexecuted push or unobserved live run as successful. Verify the installed schema via `maintenance --help` and live CLI output without inventing fields. Do not escalate routine code bugs to the user as `blocked`. Never bypass explicit deny rules or scrape credentials. When genuine human action is required, state only the concrete blocker while finishing all reachable work.

## 7. Continuous Research and Accurate Status Reporting

The existing ~3-year Hyblock archive remains central. No new paid Hyblock data is purchased; free supplementary sources are discovered as needed and versioned separately. In every target strategy, a Hyblock input genuinely influences trading decisions.

Train, validation, and test net returns for the same frozen candidate must each be individually positive. Cost/timing/leakage correctness, the 25% maximum drawdown cap, and the 1x gross exposure cap remain enforced. Policy is never changed after inspecting results. Statistical significance and stress statistics never create new hard vetoes, and historical qualification is never represented as a live profitability guarantee.

Failed candidates give way to new ones. `NO_CANDIDATE`, `NEEDS_EVIDENCE`, or an unavailable free source never ends the campaign. Prior failure and trial identities are preserved; the same idea is never reopened merely under a new name. Research continues after deliverable publication until STOP is issued.

Concise status reports separate local setup, native controller acceptance, sidecar registration, live supervisor health, live research health, and the first live task outcome. Model quota, App/host shutdown, or platform faults can interrupt model execution; state persistence, backoff, and maintenance handle recovery. Never describe unit test success as an unobserved Windows/App run.

`native stop` halts new dispatch without assuming any in-flight worker has terminated. `native resume` is applied under user authorization to continue. Maintenance never clears STOP automatically.
