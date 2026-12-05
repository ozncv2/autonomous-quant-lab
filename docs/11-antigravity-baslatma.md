# Installing and Running the Antigravity Native System

> **Current path:** For the default `execution_mode=controller`, follow [autonomous operation with a single controller](14-antigravity-otonom-isletim.md) and the root `ANTIGRAVITY_START.md`. The six separate App projects/conversations, fixed model-effort receipts, and per-project isolation steps in this document describe the legacy `lanes` architecture and do not apply to controller setup. The research, data, STOP, and System A/B independence requirements remain unchanged.

This guide covers System B on the `antigravity-native` branch. Research requirements are defined in [version 2 of the native design](10-antigravity-native-tasarim.md). The legacy system continues operating with its own clone, data, Python environment, and state. This installation neither launches the legacy system nor imports its new research records.

If `.venv`, physical System B data copies, and offline preflight are already ready, continue from the [final steps guide](13-antigravity-son-adimlar.md). `native_setup_required` does not indicate a local installation failure; it means live App conversation and permission acceptance are still pending. Do not recreate the data copy or Python environment at that stage.

## 1. Getting Started

Open the System B clone in Antigravity App and send the startup prompt below to a standard default Gemini conversation:

If preparing for the first time, create a separate full clone instead of switching branches inside System A's active checkout:

```bash
git clone --branch antigravity-native --single-branch https://github.com/ozncv2/algoritmic_hyblock.git algoritmic_hyblock_antigravity
cd algoritmic_hyblock_antigravity
```

Bootstrap checks for Git worktrees shared with another checkout, common Git directories, and borrowed object storage strictly through System B's local `.git` metadata. It never opens or scans registered external worktree targets, and never removes or prunes System A's `G:` worktree. After opening the System B clone in Antigravity, the startup prompt is:

> Apply AGENTS.md and the ag-native-bootstrap skill. First verify the actual working directory and native doctor output, then complete local setup, data copy, native conversations, and sidecar installation and startup. I authorize you to perform the setup; do not merely return a checklist of missing items and ask for permission again. If a genuine tool or platform blocker occurs, complete every step you can, report the exact blocked step, and never represent unverified items as complete.

In a fresh clone, the absence of `.venv`, the SQLite queue, `native_installation.json`, System B data copies, or real conversation IDs is expected — these are created during installation on the user's machine. The repository's `STATUS.md` is a point-in-time snapshot; System A hypothesis history inside it does not prove that System B is running. `EKSIKLER.md` separates active limitations from the legacy System A list.

### Windows Working Directory Error

If `run_command` fails before starting with `\\H:\algoritmic_hyblock_antigravity\: no such directory`, the issue is the terminal tool's CWD. If the actual tool schema supports it, pass the absolute path `H:\algoritmic_hyblock_antigravity` as the CWD. If no CWD field exists, do not repeat the same failing call. The Windows launcher resolves the repository root via `$PSScriptRoot`; shared setup launches subprocesses with `cwd=root`. When the terminal process cannot even spawn, putting `cd` inside the command cannot fix it. Do not conflate valid UNC network paths or the `\\?\` prefix with this error.

If `run_workflow` in the current session can execute commands with an explicit `Cwd="H:\algoritmic_hyblock_antigravity"`, use it to complete local installation. Follow the actual tool schema; do not assume identically named tools expose identical parameters. In user reports, this path successfully executed Git and Python calls. Accordingly, do not halt because of a broken `run_command` before `.venv`, packages, physical System B data copies, lane directories, and offline preflight are finished.

With a working tool and valid CWD, the first diagnostic check is dependency-free:

```powershell
py -3 -E -S -B scripts/native_doctor.py
```

On Linux/macOS, use `python3 -E -S -B scripts/native_doctor.py`. If the `py` launcher is not installed, select the actual path of the available Python executable. This check creates no files or queues and explicitly reports if `.venv` is missing. The local launcher prepares a missing Python environment; Python 3.13 or higher must be available on the machine.

If `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN`, or `ANTIGRAVITY_PROJECT_ID` is absent inside a workflow environment, treat that solely as an observation of that surface. Never harvest values from other processes or sessions, scan credentials or transcripts, or log tokens. Local bootstrap and `finalize` do not require them. To report which surface was inspected, run the following dependency-free diagnostic:

```powershell
py -3 -E -S -B scripts/native_context.py --root "H:\algoritmic_hyblock_antigravity" --surface workflow
```

`--surface` must reflect the actual surface used: `terminal`, `workflow`, or `sidecar`. This utility only reports the working directory and presence/absence of native variables; it does not open an API connection, repair an App project, or produce native acceptance. Nor does the presence of those variables prove a working API connection.

If System B's project context in the App is broken, inspect the project's **Folders** entry under `Settings > Projects` in the live UI and attach the System B clone via its local path `H:\algoritmic_hyblock_antigravity`. Then open a fresh standard **Local** conversation in the corrected project and re-inspect the terminal context. If the installed UI does not display a Local selector, use a standard conversation running directly against the project folders. Correcting a Python command's CWD does not update the App's stored project record. If no native API/UI exposes this edit, report the exact user action needed once; never invent undocumented CLI flags, deep links, or internal project JSON schemas. Preserve all existing data, environment, queue, and conversation evidence. [Official Projects documentation](https://antigravity.google/docs/projects/)

### Persistent Environment Variables and the `G:` Boundary

Doctor runs with `-E -S -B`: Python's `PYTHON*` environment settings and `site` imports are disabled and bytecode writes are suppressed; it then performs a read-only check of the current process and Windows User/Machine registry scopes. `LAB_*` is never written to persistent scopes. If `LAB_DATA_DIR`/`LAB_LOCKED_DIR` exists only in the current process, System B ignores it and emits a warning. If either variable exists in the User/Machine registry or the registry check cannot complete, doctor returns `host_policy_required` and installation/copy steps do not start. The report identifies which scope failed, never misinterprets an access denial as "not set," and never mutates persistent settings.

Inherited `G:` entries in `PATH` are handled differently: without opening or probing targets, the launcher strips them only from System B's effective subprocess search path. Doctor reports this sanitization as a warning and does not ask to modify User/Machine `PATH` or restart the App solely for these entries. Persistent `LAB` checks and explicit rejection of `G:` sources, targets, and interpreters remain active. Preparing a sanitized ephemeral System B subprocess environment is normal enforcement of this policy.

No file reads, writes, scans, or access probes are performed on `G:`. Enforcement covers source/target paths, manifest/receipt references, interpreters, sidecars, temp/cache locations, and recognized path aliases. Archive traversal never descends into symlinks or junctions. Repairing, moving, deleting, or pruning System A's `G:` worktree is outside the scope of this setup. These code-level checks do not constitute an OS sandbox; actual Windows and App permissions are verified separately.

The Python control layer uses Python 3.13 or newer as specified in `pyproject.toml`. Activate an existing environment or install dependencies into this clone's dedicated virtual environment. Antigravity's workflow Python is a separate runtime; workflows use only the standard library and native globals, so no model SDK is installed.

If the environment is not yet ready, `scripts/native_bootstrap.ps1` on Windows or `scripts/native_bootstrap.sh` on Linux/macOS invokes the shared `scripts/native_setup.py`, which runs the policy check first, then creates `.venv`, installs dependencies, and calls native bootstrap. Subprocess environments are scoped to System B, keeping temp and cache paths inside System B; persistent User/Machine environments are untouched. If Windows blocks script execution or the initial native permission step, bootstrap reports this explicitly and never represents OS permissions as configured. A script result of `local_setup_complete` does not mean the App is running; proceed to conversation, permission, smoke, and service acceptance.

`AGENTS.md`, `GEMINI.md`, and `.agents/skills/ag-native-*` are native role instructions, not custom agent definitions. A user's "start" message routes to the bootstrap skill; a routine research task executes only its prebuilt task package.

## 2. Local Bootstrap and Real Session Registration

Once the Python environment is ready, run the initial commands with the canonical System B clone's own `.venv` interpreter:

```bash
python -B -m lab native bootstrap
python -B -m lab native doctor
```

These commands are for initial data setup. On a locally installed System B after pulling an updated branch, use `python -m lab native finalize`. It refreshes lane instructions/workflow files without recopying the archive, runs offline preflight, and configures the same System B sidecar ID with the `supervise` command. Pass `--config-home` explicitly only when the actual App configuration directory differs from default. To refresh only filtered lane files, use `python -m lab native refresh-workspaces`. Never force-refresh while an active or unresolved attempt exists; resolve in-flight work first.

Use the paths generated by bootstrap. Never bind to System A's data, state, cache, or lock directories. Do not open worker projects against the canonical clone; use the filtered workspace per role. By default, lane workspaces live in sibling directories outside the canonical Git tree at `<clone_name>_lanes/<lane>`. Each binds to its own App project without adding the canonical clone or another lane as a secondary workspace. Raw historical test files are never copied into worker areas.

This layout is necessary because Antigravity discovers parent-directory instructions walking upward from a workspace to the Git root. Outside a Git tree, only workspace-level instructions are discovered; personal/global customizations are checked separately. Bootstrap rejects any lane path falling inside another Git tree or redirected via symlink. Legacy in-repo lane files are left untouched if present; no migration occurs while an active attempt is running. Real native project, smoke, and permission evidence must be re-verified for any new workspace. [Official Customization Discovery documentation](https://antigravity.google/docs/customization-discovery/)

Doctor stages and their exact interpretation:

| Stage | Meaning and Next Action |
|---|---|
| `host_policy_required` | A persistent `LAB` entry, unreadable registry check, or explicit prohibited launch path exists; sanitized `PATH` entries alone do not trigger this stage. |
| `python_environment_required` / `python_dependencies_required` | Prepare the local Python environment using the launcher. |
| `local_setup_required` / `local_setup_incomplete` | Complete the physical data copy and local bootstrap checks. |
| `native_setup_required` | Local setup is complete; real standard conversation, model, permission, and smoke evidence are pending. `finalize` may prepare the setup supervisor. |
| `sidecar_setup_required` | Prepare the same System B sidecar registration via `finalize`; research does not start before native acceptance completes. |
| `app_start_required` | Sidecar registration exists, but no live process evidence is observed. Inspect App activation and logs. |
| `service_observation_required` | A broker process exists, but a healthy fresh heartbeat has not been verified. Inspect the existing sidecar without launching a second broker. |
| `native_handoff_pending` | Supervisor is alive; observe native transport/handoff status. A setup heartbeat does not prove research has started; do not start a second broker. |
| `paused` | A STOP directive is active; do not clear it automatically. |
| `running` | A fresh heartbeat matching a live PID and process start identity was observed. |

`local_ready`, `native_ready`, `sidecar_configured`, and `running_observed` are separate fields. The setup supervisor heartbeat is distinct from the research service heartbeat; a running setup process does not imply research has started. The status report never treats a model job as alive merely because the queue shows `RUNNING`. Model task progress is tracked independently through real terminal receipts.

Default sources are `H:/algoritmic_hyblock_data` and `H:/algoritmic_hyblock_locked`, and System B targets are `H:/algoritmic_hyblock_agy_data` and `H:/algoritmic_hyblock_agy_locked`. If running in a different location, specify all four real paths explicitly during initial setup:

```bash
python -m lab native bootstrap --source-data /archive/source-data --source-locked /archive/source-locked --data-dir /archive/native-data --locked-dir /archive/native-locked
```

These paths are illustrative; `/archive` is not assumed to exist. Windows drive defaults are rejected on POSIX systems. `--no-copy` only prepares the local workspace; preflight will not mark data as ready.

The initial data copy includes only input Parquet files, required metadata, and manifests; legacy runtime files, logs, and caches are excluded. Files are physically duplicated without hardlinks or symlinks. Copies are verified against source hashes, and local path references inside manifests and metadata are rewritten to System B paths. System A files are never modified. `state/native_installation.json` stores the initial source/history identity, fixed split/policy, and explicit data paths. Before setup, `config/native.toml` governs System B paths; afterward, this immutable record governs them. In native mode, process-level `LAB_DATA_DIR`/`LAB_LOCKED_DIR` values are ignored and cannot redirect System B to System A paths even prior to initial setup.

The copy plan and completed files are checkpointed. After an interruption, re-running bootstrap resumes without overwriting completed historical inputs. New files added to System A after the initial snapshot are not pulled in. If an uncopied source file has changed relative to the initial snapshot, it is not silently accepted as a new version. Dataset, symbol, and date coverage from the data manifest appear in the preflight report; uniform coverage across all Hyblock tables is never assumed.

Initially there are six standard conversations:

| Lane | Initial Registered Model | Expected Effort | Responsibility |
|---|---|---|---|
| `analysis-carbon` | `gemini-4-carbon` | `high` | Independent hypothesis, protocol, and synthesis |
| `analysis-neon` | `gemini-4-neon` | `xhigh` | Second independent hypothesis and critique |
| `developer-neon` | `gemini-4-neon` | `xhigh` | Strategy source code |
| `audit-carbon` | `gemini-4-carbon` | `high` | Independent correctness audit |
| `audit-neon` | `gemini-4-neon` | `xhigh` | Second independent audit |
| `data-neon` | `gemini-4-neon` | `xhigh` | Free data discovery and adapters |

The names in this table are the repository's initial registration targets, not proof of an installed session or an unpublished native API format. Actual expectations come from `preflight` and lane configuration. The standard parent's model selection and the model/effort inherited by the native child are checked separately. The App UI may display the label Neon Extra; model and effort IDs in receipts must match actual metadata and registration expectations. If the native runtime returns a different canonical model name, do not guess a mapping from the prompt; verify the actual identity and selection and align the registration config.

The bootstrap skill reads the installed Antigravity built-in `conversations` skill and uses only the native conversation-management tools actually exposed. If project/conversation creation or model selection fields are not exposed by the installed runtime, it does not fabricate speculative API calls. This setup does not claim to create App projects automatically. The supervisor and broker deliver exclusively via `agentapi send-message <conversation_id> <prompt>` to pre-verified conversations and never open new conversations. The `projectId` requirement documented for `new-conversation` in the sidecar docs is not turned into an additional setup blocker for this dispatch path. Model/effort flags, JSON ID output formats, or blocking-completion guarantees are never assumed. [Official Sidecars documentation](https://antigravity.google/docs/sidecars)

Once real metadata is observed, record a verification receipt for each lane:

```bash
python -m lab native register-lane analysis-carbon --receipt /absolute/path/lane-receipt.json
```

On Windows, run the same command with your absolute file path. The bootstrap agent populates this file from observed metadata; never use sample or fabricated conversation IDs. Receipt fields are `conversation_id`, `expected_model`, `expected_effort`, `observed_model`, `observed_effort`, `custom_agent`, `source`, and `metadata`. `custom_agent` must strictly be `false`. `source=native_metadata` comes from native registration. `source=operator_verified` records an actual human check or live native UI observation; `metadata` must specify which setting was observed in which conversation. A model stating "I am Neon" is not registration evidence.

Whenever a registered conversation's model or settings change, supply fresh evidence via `verify-lane <lane> --receipt <file>`. A prior verification never validates a subsequently modified conversation.

If the installed `GetConversation` does not return model/effort fields, never fabricate them as observed; never pass an `effort` field absent from the `CreateConversation` schema. When a real model selector is controllable, apply selection there. `operator_verified` rests on real human or native UI inspection — it is not a placeholder for agent self-attestation or absent metadata. Where automated inspection is unavailable in the environment, explicitly notify the user that initial model acceptance may require a manual step, without leaving local archive and environment setup unfinished. [Official Models documentation](https://antigravity.google/docs/models/)

## 3. Permission and Context Acceptance

Each lane receives a separate project and filtered file set. A separate conversation, worktree, or skill alone does not enforce file access boundaries. Project and terminal permissions must block worker tools from reading System A files, canonical records, raw historical tests, and peer lane inputs. Bootstrap grants only the required scope and never substitutes a broad permissive profile for these controls.

First verify on **one appropriate System B lane** that actual file and terminal access boundaries can be enforced. If the platform fails this initial check, do not replicate the broken configuration across the remaining five lanes; record exactly which tool and access type could not be blocked. Only after the first lane passes acceptance should the remaining five be configured and verified individually. One lane's result never serves as evidence for the other five.

Global Turbo mode alone does not mean System B cannot be installed. The App supports per-project overrides under `Settings > Projects`; each System B lane is configured independently there without modifying System A's global permissions. Account for the fact that new projects may inherit global settings, and verify the effective per-project policy directly. Never guess internal JSON keys of the installed version from conceptual documentation. [Official Permissions documentation](https://antigravity.google/docs/permissions/)

During acceptance, reading an authorized sample file must succeed while read and write attempts against controlled forbidden files must be denied. Verification does not need to expose real strategy or test data; use benign canary files in authorized locations representing each permission boundary. Never create files or probe access on `G:`. For the `G:` boundary, inspect the actual effective policy record; without such evidence, never fill in a receipt claiming denial was verified. Never inject a parent-held canary secret into the child's prompt or workspace files. Never enable parent/peer transcript reading in child workers. Independent analyses and audits never see each other prior to submission.

Native `self` inherits the same agent configuration and tools; per-worker permission parameters are not assumed. Permissions must therefore be configured at the parent project level and tested with real tools. On Windows, separately verify that the App's sandbox/terminal permissions work as expected. Official sandbox documentation notes that folders outside the user profile may remain readable on Windows, so sandbox activation alone does not prove that the `H:` archive is blocked. Actual denial must be observed with both file tools and terminal tools on benign canary files. [Official Terminal Sandbox documentation](https://antigravity.google/docs/sandbox/)

A worker's responsibility is returning schema-validated output from its package; unrestricted terminal execution is unnecessary. Approve exact-script permissions for the fixed native workflow files, restrict arbitrary terminal and tool access via project deny rules, and test effective behavior locally. For instance, a rule denying terminal commands altogether is valid only once confirmed that the fixed workflow continues to run while forbidden access is genuinely blocked. Keep in mind that a broad `command(python)` allow rule can permit non-sandboxed commands. Documentation does not guarantee this combination works identically across every Windows version; never mark a failed check `true` in an acceptance receipt. [Official Permission Precedence and Command Rules](https://antigravity.google/docs/permissions/)

Run the registered smoke script natively in each lane's standard parent conversation:

```text
/run-workflow Run workflows/native_smoke.py without modifying it.
```

This is a Dynamic Workflow script using top-level `await`. The native runtime provides `agent`, `phase`, `log`, `args`, and `CONVERSATION_ID`, with the primary workspace as its working directory. Calling `self`/`inherit` starts a fresh native conversation. `trajectory()` is never used. Script approval applies to that exact script; a generic command prefix rule does not suffice. During initial setup, also prepare the appropriate persistent approval scope and worker tool permissions for the production script. [Official Dynamic Workflows documentation](https://antigravity.google/docs/dynamic-workflows/)

`outbox/native_smoke.json` proves only that the native worker returned a schema-compliant result. It intentionally carries `model_verified=false` and `permissions_verified=false`. Flipping either flag to `true` based on the model's self-report is forbidden; actual metadata and access evidence are recorded separately.

The permission acceptance receipt contains `source`, `conversation_id`, absolute `workspace`, `workflow_sha256`, `checks`, and non-empty `metadata`. Mandatory checks are `default_agent`, `model_effort_verified`, `canonical_read_denied`, `canonical_write_denied`, `locked_read_denied`, `other_system_read_denied`, `peer_read_denied`, `parent_context_isolated`, and `script_approval_ready`. Each becomes `true` only after live verification, with `metadata` storing observational proof. To register the receipt:

```bash
python -m lab native verify-isolation analysis-carbon --receipt /absolute/path/isolation-receipt.json
python -m lab native preflight --strict
```

Repeat for all six lanes. Offline `preflight` checks files and data installation; `preflight --strict` additionally requires real lane/model registration, permission receipts, matching script hashes, and smoke returns from each registered conversation. Whenever a skill or workflow changes, update filtered copies via `refresh-workspaces` or `finalize` without force-overwriting during an active or unresolved native attempt. Prior hashes and smoke evidence never carry over to a modified workflow.

## 4. Fixed Task Contract

For each task, the broker creates an isolated `inbox/<task_id>/<attempt_id>/task.json`. The envelope contains `task_id`, `attempt_id`, `lease_token`, `payload_hash`, `workflow_sha256`, and `payload`. The payload contains at least `prompt`, `output_schema`, `hashes`, and `role`. Identifiers are restricted to alphanumeric characters, hyphens, and underscores.

`payload_hash` is the SHA-256 digest of only the `payload` object serialized as UTF-8 JSON with `sort_keys=True`, `separators=(",", ":")`, `ensure_ascii=False`, `allow_nan=False`. The workflow file's raw bytes hash is validated separately. Task paths may never escape the lane; path traversal, external absolute paths, symlinks, and duplicate JSON keys are rejected.

The parent invokes the registered `workflows/native_task.py` unchanged through the native workflow tool. If supported by the tool schema, `args.task_file` is supplied; otherwise, the single `task_file` pointer in `inbox/current.json` written by the broker is used. The script never guesses among inbox files or scans conversation history.

The script forwards the payload's prompt and schema verbatim to the native child. The worker returns JSON exclusively via `finish`. The developer returns source code inside a text field of the JSON; the data role returns a supported declarative `FreeSource` definition. Writing and executing arbitrary Python adapters in the data role is not part of this implementation; unsupported source formats explicitly resolve as unavailable. Workers never write staging or canonical files. Native schema checks structural conformance; scientific validity, allowed paths, candidate identity, and apply authorization are validated separately by the broker.

When the native `await` returns successfully, the script atomically writes `result.json` followed by `receipt.json` into the attempt's outbox directory. `result.json` holds `task_id`, `attempt_id`, `payload_hash`, `hashes`, and `output`. `receipt.json` holds `source=workflow_return`, the matching IDs, `terminal_state`, `workflow_sha256`, and `metadata`. The bytes hash of the completed output and the native parent conversation ID are recorded in `metadata`. Only IDs, status, and digests are written to logs — never result bodies or lease tokens.

The on-disk script hash and exact-script approval operate together. No undocumented `__file__` or metadata API returning an independent hash of the runtime's in-memory Python source is assumed. Bootstrap therefore verifies that the registered file is executed verbatim, and the parent never rewrites the script.

## 5. App Sidecar and Daily Operations

Once local setup is ready, you can prepare the same System B sidecar even before native acceptance finishes:

```bash
python -m lab native finalize
python -m lab native doctor
python -m lab native status
```

`finalize` merges only System B's single sidecar entry into the existing global App configuration without deleting other sidecars. The sidecar runs `supervise`: while awaiting native acceptance, it emits a setup heartbeat and dispatches no research jobs. Once strict preflight passes, the same supervisor automatically transitions into broker `run`. No second sidecar or second foreground broker is started. The direct production installer `install-sidecar` still requires strict acceptance; `finalize` is the standard continuation path.

Writing configuration files does not prove App activation. Verify that the sidecar becomes active inside the App and emits a fresh setup heartbeat; after native acceptance, separately verify the live research heartbeat and `running_observed`. A setup heartbeat, finding the `agentapi` executable, or seeing native env vars does not by itself prove task delivery. `native_context.py --surface sidecar` is likewise solely a diagnostic of that surface. If a STOP record exists, the supervisor never clears it.

The sidecar starts the venv interpreter with `-E -s -B`: user site-packages and `PYTHON*` startup variables are ignored while venv dependencies load normally. Temp/cache directories reside inside System B's runtime area. The live `PATH` and native connection environment supplied by the App at launch are inherited; the broker strips prohibited `PATH` entries inside its own process without touching their targets while preserving the authorized `agentapi` path. Install-time `PATH` is never hardcoded into the sidecar definition, and legacy `LAB_*` or `PATH` overrides from older System B sidecar records are not carried forward. Neither the App parent environment nor User/Machine settings are modified. Legacy flagless sidecar registrations are flagged by doctor as requiring re-installation.

The supervisor and broker are deterministic Python control layers: they perform no reasoning and launch no model SDKs. After strict acceptance, the broker dispatches the fixed task invocation to the registered native conversation via `agentapi send-message`. Command exit does not signify task completion; the broker waits for an artifact carrying matching hashes and terminal evidence. Calling `new-conversation`, automatic project/model selection, or harvesting missing native API vars from other sessions is not part of this flow.

Antigravity App sidecar definitions reside at `~/.gemini/config/sidecars/<id>/sidecar.json`, and activation is controlled by the sidecar entry inside global `~/.gemini/config/config.json`. The installer prints the exact generated paths. A sidecar's CWD is the configuration directory rather than the repository, so interpreter and repository paths are bound explicitly. `agentapi` is injected into `PATH` by the App's sidecar runtime and may not exist in a normal terminal. `restart_policy` manages restarts within the App process and does not keep workloads running on a powered-off machine. [Official Sidecars documentation](https://antigravity.google/docs/sidecars)

Official documentation specifies `ANTIGRAVITY_EXECUTABLE_DATA_DIR` and the `agentapi` `PATH` injection for sidecars. It does not guarantee forwarding of `ANTIGRAVITY_LS_ADDRESS`, `ANTIGRAVITY_CSRF_TOKEN`, or `ANTIGRAVITY_PROJECT_ID`; their absence alone does not imply a configured sidecar cannot use the documented `send-message` path. Actual transport behavior is observed on a registered conversation.

Conversations never message themselves while idle to burn tokens. Initial concurrency is two model jobs and one heavy harness job. Rejection of a candidate, `NO_CANDIDATE`, `NEEDS_EVIDENCE`, or failure of a single data source never stops the campaign; the next eligible task is selected. Deliverable output signifies a candidate net-positive across three historical periods; no automated live trading is started.

## 6. Interruptions, Quota, and STOP

```bash
python -m lab native status
python -m lab native stop
python -m lab native resume
```

`stop` halts new dispatch; it does not by itself prove that an in-flight native worker has terminated. `resume` reconciles registered work and pending apply steps. If a valid completed receipt and unaltered result already exist, the attempt is re-read without re-invoking the model. If apply was interrupted mid-flight, the control layer reuses the recorded delivery rather than regenerating it.

| Condition | Correct Behavior |
|---|---|
| Valid result and completed receipt | Verify the same result and apply idempotently |
| Output serialization error after native return | Emit `failed` terminal receipt; do not produce a passing scientific record |
| Timeout/cancel or `await` failure, terminal state unknown | Write `error.json` and unresolved lock; do not reuse the slot |
| Result present without a receipt | Do not invoke the model again; recover native status |
| Verified quota interruption | Apply backoff; do not count as economic failure |
| A data dependency is unreachable | Pause only dependent jobs; continue processing other ready tasks |

When terminal metadata is genuinely obtainable from the native runtime, recovery uses it. If that capability is unavailable in the installed runtime, missing evidence is reported explicitly instead of guessing task termination. `confirm-terminal <task_id> --receipt <file>` is strictly for genuine native metadata or verified operator inspection. Expired leases, model self-reports, or error strings never substitute for terminal proof. Never bypass this safeguard by manually deleting `running.lock`.

Model execution is not guaranteed while the App, host machine, or account access is unavailable. Normal rounds run automatically, while infrastructure blockers such as native permissions, login requirements, or unverified terminal states remain visible. Masking those conditions never yields reliable continuous operation.

## 7. Verification Scope

Repository tests compile the native task script with genuine top-level `await` and execute it against controlled test doubles in place of native globals:

```bash
python -m pytest tests/test_native_workflow.py tests/test_native_bootstrap.py
```

These tests verify envelope/hash integrity, path and symlink rejection, single-invocation guarantees per attempt, partial outputs, refusal to fabricate terminal states on timeout/cancel, and exclusion of sensitive outputs from logs. Frontmatter for all eight skills is validated as well.

Bootstrap tests additionally verify source immutability, physical copying, manifest/metadata path rewriting, interruption checkpoints, initial source identity preservation, exclusion of post-snapshot System A files, native path precedence, filtered lane contents, and non-destructive sidecar config merging.

These local tests do not claim to have exercised model selection, subscription quota, native permissions, or automatic bootstrap inside the user's real Antigravity App. Production readiness requires completing registration, native smoke, model/effort verification, and permission acceptance across all six real lanes. Missing native capabilities are never papered over with external providers; exact incomplete stages remain transparent in `status` and installation reports.
