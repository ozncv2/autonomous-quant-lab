# Antigravity Native Implementation Verification

This record covers the implementation deliverables on the `antigravity-native` branch dated November 30, 2026. The current architecture uses a single native Gemini controller; the operating contract is in [docs/14](14-antigravity-otonom-isletim.md) and the continuation prompt is in [ANTIGRAVITY_START.md](../ANTIGRAVITY_START.md). The earlier release sections below are historical records; six-App-project acceptance is not required under the current default. This document does not claim live market profitability or live Windows/App execution observed inside the development environment.

## Current Deliverable: Single Controller, Native Start, and Autonomous Maintenance

In the user's `fe29d55` Windows report, local setup and the App supervisor were running, but research had not yet started because manual acceptance of six separate conversations was pending. The new default registers the single existing standard Gemini conversation via the real `CONVERSATION_ID` from the fixed `workflows/native_start.py` workflow. Conversations API environment variables, six App projects, and manual model/effort receipts are no longer required. Two restricted custom profiles are accepted via live native schema-constrained returns; missing effort metadata or Windows sandbox evidence is never fabricated.

The broker, persistent queue, independent role packages, physical System B archive, numerical harness, failure memory, and deliverable/publishing pipeline are preserved. `max_active=1` prevents overlapping dispatches to the single controller. Independent dual-context analysis and dual-context audit are preserved; logical Carbon/Neon lane names do not constitute proof that distinct models were used.

On Python **3.13.5** (Linux), the full suite passed with **1,234 tests** — including **649 native tests** — with zero failures, errors, or skips in **236.29 seconds**. **169 cases** were added on top of the previous 1,065-test deliverable. Command:

~~~bash
.venv/bin/python -E -s -B -m pytest -o addopts='' -q
~~~

| Area | Verified Behavior |
|---|---|
| End-to-end research flow | Both legacy `lanes` and new `controller` modes on a synthetic archive: real leakcheck/backtest/holdout subprocesses, two independent audit attempts, single historical test, `qualified_historical` deliverable, and continuation into a new research round. |
| Real registration contract | Fixed native workflow's own conversation ID, schema-validated returns from both profiles, challenge/profile/workflow hashes, and re-verification on missing or invalid acceptance. Native model replies are test fixtures. |
| Concurrency and STOP | Single active research job; OS lock spanning the entire startup call; suppression of new probes, tasks, recovery, and maintenance messages under STOP; STOP precedence in status reporting. |
| Maintenance continuity | Persistent incidents and claims, idempotent dispatch intent, controlled backoff, bounded continuation reminders to the same controller, real terminal reporting, and fresh health observation; indeterminate attempts never deleted. |
| Data and process protection | Preservation of installation provenance and checkpoints across maintenance; no recopying of existing System B data; letting the App restart only a verified-idle outdated supervisor. |
| Hooks and reattachment | Observed native identities, explicit tool allowlists, System B workspace boundary, narrow allowlist for verbatim execution of the fixed startup script using an observed real tool-argument structure; controller registration protected against hook hijacking. |

Verified research source hash: `311d1a1973171890aabba908a5d5006be1a5f374b97e757d26a8e6eef8a58052`. YAML headers for three updated skills and two custom profiles, AST/parse checks for 28 Python files, Python 3.8 syntax compatibility for native workflows, TOML validation, and `git diff --check` are all clean.

Neither the user's Windows/App account nor the live Hyblock archive is attached to this development environment. Live native `finish`, hook execution, `agentapi` delivery, fresh research heartbeats, and the first live research outcome form the acceptance stage completed by Antigravity on the user's machine. Passing code/unit tests are never presented as a substitute for live observation. [Current startup and maintenance contract](14-antigravity-otonom-isletim.md).

## Prior Continuation from Installed Local Setup — `fe29d55`

The user's post-`394cd65` Windows report recorded `.venv`, 4,443 physical file copies, three-split coverage across 24 datasets, six external lane directories, and `local_ready=true` from offline preflight. That was an observation on the user's host, not a Windows test repeated in this development environment. The remaining gap was real App conversations, model/effort, permission/smoke acceptance, and live native transport.

Previously, `install-sidecar` opened only after strict acceptance, leaving no supervisor to bridge a completed local installation to App acceptance. `native finalize` now verifies the existing venv and installation, updates required lane files via `refresh-workspaces`, and writes the `supervise` command under the same single sidecar identity without recopying the physical archive. Immutable plans, checkpoints, initial provenance, data, queue, outbox, and real receipts are preserved. Live broker/worker processes or unresolved attempts block refresh, including active jobs in SQLite's committed WAL.

The supervisor installs only after offline readiness; the research broker's existing strict gate remains intact. While acceptance is incomplete, it launches no model jobs, numerical workers, or new tasks, writing its own status to `.native-runtime/startup/status.json`. Once real acceptance and App `agentapi` transport succeed, it hands off to `broker.run`, which re-checks strict acceptance. STOP is honored and no second broker starts. Null/false templates in the acceptance plan cannot validate as real records.

Root path, PID, and process start identity were added to the research heartbeat. `running_observed=true` requires matching identity across the heartbeat, broker lock, and live process, preventing a new lock from claiming a stale fresh-looking heartbeat left by an earlier process. Setup heartbeats cannot substitute for this proof.

`scripts/native_context.py` provides standard-library read-only diagnostics for CWD, host policy, and native variable presence/absence without printing token values. Missing variables inside a workflow do not prove absence of App APIs globally, and a sidecar starting in the config directory is normal. The script never repairs or validates projects, models, permissions, or API connectivity. Without documented App project management APIs, CLI flags, deep links, and internal config schemas are never guessed. Windows file/terminal boundaries and native smoke are verified on one lane first; failing settings are not copied to six lanes. [Sidecars contract](https://antigravity.google/docs/sidecars) · [App Projects](https://antigravity.google/docs/projects/) · [Windows Sandbox limits](https://antigravity.google/docs/sandbox/)

On Python **3.13.5** (Linux), the full suite passed with **1,065 tests** — **480 native tests** — with zero failures, errors, or skips in **222.75 seconds** (+65 cases over the prior release). An additional 26 tests passed for the context probe. Verified behaviors included automatic handoff of a live waiting supervisor once valid-format acceptance records arrive (with no second install command), re-blocking if strict acceptance is revoked during handoff, STOP, second-process rejection, data/checkpoint preservation, and mismatched heartbeat identity. Acceptance records and native transport in tests are controlled fixtures, not real App observations.

Verified research source identity: `75ed03bf23844aadfc528dd148f2d0467b6cdda196a9bde9c418957fd3b14f01`. Parse checks across ten modified Python files and bootstrap skill validation are clean. Live Windows App project/model/permission acceptance, live `agentapi` dispatch, and extended live operation were not executed in this environment; these boundaries were neither removed nor filled in via `operator_verified`.

## Prior Fix for Unnecessary Windows `PATH` Blocker — `394cd65`

The user's real installation report showed that `adf13f9` halted the entire bootstrap because of two unrelated `G:` entries in the inherited `PATH`. That was an overly rigid policy enforcement: an entry appearing in `PATH` does not require accessing that location. Because prior unit tests asserted that overly strict rejection, passing tests failed to catch the real installation issue.

A shared `native_process_environment` helper now strips `G:` entries solely from System B subprocess `PATH` copies without probing the filesystem. Doctor emits an `inherited_path_entry_excluded` warning while leaving User/Machine `PATH` untouched. Explicit `G:` source/target/interpreter paths and persistent User/Machine `LAB` entries remain rejected. The PowerShell launcher restores its temporary process `PATH` inside a `finally` block; the Bash launcher prepares only its own process environment. Doctor, setup, numerical workers, and publishing subprocesses share the same selection logic. Git and native `agentapi` launch via explicit executable paths resolved from the sanitized search path.

Install-time `PATH` is not written into the sidecar definition. At every startup, the broker sanitizes the App's live `PATH`, preserving the authorized `agentapi` directory and native `ANTIGRAVITY_*` connection environment. Direct `lab native run` uses the same clean environment. Missing live native transport is reported as a distinct capability state rather than disguised as local data setup success.

The bootstrap skill and continuation prompt complete all local setup through explicit-`Cwd` `run_workflow` as observed working in the user's report. Neither a broken `\\H:\...` terminal CWD nor absent conversation API vars inside the workflow blocks venv creation, packages, physical data copy, lane directories, or offline preflight. Real native API/UI access is verified afterward; if unavailable, existing checkpoints are preserved and only the project-path reopen step is reported without fabricating identity or permission receipts.

On Python **3.13.5** (Linux), the full suite passed: **1,000 tests passed**, **415 native tests**, zero failures, errors, or skips in **165.29 seconds** (+**22 cases**). Verified that physical archive copy reaches `local_ready=true` even with two live `G:` `PATH` entries present, that the real Bash launcher sanitizes before interpreter resolution, that a real POSIX broker subprocess preserves native context with a mock `agentapi`, and that scoped Git publishing operates cleanly. Parent environments remain untouched and `G:` targets are never accessed. Native permission/model acceptance requirements were not relaxed.

Verified source identity: `dbf208c1a73ef839c9533b9f119e1f4ed9e474a7a93ddd5638fd43b369791bf7`. Bootstrap skill validation, Bash syntax, Python parse checks on changed files, and `git diff --check` are clean. Neither the PowerShell script nor the live Windows/Antigravity App ran in this environment; Windows `PATH` sanitization logic was exercised with controlled tests. This record does not replace live conversation creation, model/effort, App permission, or live heartbeat acceptance.

## Prior Environment and Disk Isolation Fix — `adf13f9`

Even prior to initial bootstrap, System B never reads process-level `LAB_DATA_DIR` or `LAB_LOCKED_DIR`; data paths are selected exclusively from its own config and immutable installation record. Environment precedence for legacy System A / shared core remains preserved. Only those two variables are inspected read-only across process and Windows User/Machine scopes. Persistent entries or incomplete registry reads yield `host_policy_required`; no User/Machine variable is ever created, deleted, or modified.

`G:` paths are rejected prior to access across native sources/targets, runtime, receipts, manifests, interpreters, and relevant subprocess entry points. Physical directory checks never follow symlinks or junctions; a POSIX venv's terminal interpreter symlink is supported with target verification. System B's clone check reads only its own `.git` metadata without visiting external worktree targets. Local Git config redirections are inspected before publishing subprocesses spawn. System A's reported `G:` worktree was never read, moved, deleted, or pruned.

Both platform launchers share `scripts/native_setup.py`. The initial `-E -S -B` policy check precedes venv creation, pip, and data copying. Workers and sidecars launch with `-E -s -B`, with temp/cache directories inside System B's runtime area. Subprocess environments are built in a separate dict without mutating the parent environment. The bootstrap skill and operations docs were updated accordingly.

On Python **3.13.5** (Linux), the full suite was rerun: **978 tests passed**, **393 native tests**, zero failures, errors, or skips in **193.90 seconds** (+**139 regression cases** over the previous 839-test deliverable). Windows registry access errors, persistent entries, `G:` aliases, junctions/symlinks, venv redirection, external worktree metadata, CLI inputs, worker outputs, and publish redirections were verified via controlled fixtures/mocks without accessing any real `G:` drive. Standard research/backtest/holdout and scoped Git publishing also passed in the full suite.

Verified source identity: `3c85e19988b18b661f79b98a5f8b64f98940d299c92437fee4750d5f9a737d06`. Bootstrap skill frontmatter validation, Bash syntax, and `git diff --check` are clean. Neither the Windows PowerShell script nor the live Antigravity App ran in this environment. These application-level checks are not an OS-wide sandbox guarantee; live model/effort and file/terminal permission acceptance must be verified on the user's host installation.

## Prior Initial Setup Fix — `037aed1`

The user's real Antigravity report showed that initial setup did not start and the terminal tool failed on the `\\H:\...` working directory. Absence of `.venv`, data copies, and conversation records is expected on a fresh install. In addition, the following genuine defects in the initial deliverable were fixed:

| Finding | Fix |
|---|---|
| Worker workspaces lived inside the canonical Git tree, allowing Antigravity to discover parent-repo instructions. | Moved lanes to sibling directories `<clone_name>_lanes/<lane>`. Added rejection of parent Git trees, symlinks/junctions, and unmanaged locations; left legacy files untouched. |
| `native status` created a queue database on a fresh clone. | Added read-only status inspection that creates no missing runtime or SQLite files. |
| Failed offline preflight could still return a zero exit code from the bootstrap CLI. | Returned `blocked_local_setup` with exit code 2; local readiness and native operation are reported separately. |
| Initial diagnostics depended on importing `lab` when `.venv`/packages were missing. | Added standard-library-only `scripts/native_doctor.py`, handing off to the application doctor once a real venv and pinned packages exist. |
| Post-backtest `STATUS.md` was overwritten by the legacy System A orchestrator report. | Native renderer now uses System B ownership records and live PID/start/heartbeat observation; System A history is not counted as System B output. |
| Legacy gap lists and startup text conflated fresh-install steps with missing code. | Documented the native equivalent for each of the eight legacy items without marking real research limits as resolved; added CWD recovery and authorized setup continuation to the bootstrap skill. |

On Python **3.13.5** (Linux), the full suite was rerun: **839 tests passed** with zero errors and zero failures (**254** native system tests) in **130.94 seconds**. Bootstrap skill frontmatter validation, Bash syntax, and `git diff --check` are clean on the same source.

Source identity of this earlier deliverable: `a4c8da4b7fadd719f6d388b5a5b96f4e26aba222bff47203ade304cae3c54713`.

New tests exercise dependency-free diagnostics under real `-I -S -B`, missing packages in a real empty venv, external workspace boundaries, and native status separation. Windows junction checks are simulated in tests and are not claimed to have run on Windows PowerShell or a real Antigravity App. App project permissions and model/effort verification remain genuine acceptance steps on the user's host; `operator_verified` never conceals missing metadata.

## Local Test Results of the Initial Deliverable — `0f6e598`

On Python **3.13.5** (Linux), the full test suite ran: **816 tests passed**, zero errors, zero failures (**231** native system tests; the remainder are regression tests of the shared core) in 178.06 seconds.

```bash
python -m pytest -o addopts='' -q
```

Verified source identity (`lab.native.settings.source_identity`): `8d2b6388ad572471d9ddb42cbfb795e06fe6e7a4c2d2c5095072c541582765be`.

## Verified Behaviors

| Area | Evidence |
|---|---|
| Success flow | Real Python leakcheck, backtest, and holdout subprocesses on synthetic Hyblock data; two independent audit submissions; net-positive metrics across all three splits; `qualified_historical`; immutable deliverable package; continuation into the next research round |
| Native workflow contract | Execution of the registered script with top-level `await`; controlled mocks of native functions and model outputs; validation of task, output, hashes, paths, and terminal receipts |
| Continuous research | New work launched after unprofitable candidates, `NO_CANDIDATE`, malformed model output, repeated syntax/static errors, and critique loops; STOP halts new dispatch |
| Interruption and retry | SQLite queue and apply journal; recovery from partial ledger/result writes; bounded retry of dead Python workers; no duplicate exposure on the same historical test; slot retention for indeterminate native workers |
| Practical acceptance | Separate net positivity in train, validation, and test; 25% max drawdown (including combined monitoring series) and 1x gross exposure caps; Sharpe, sample size, p-value, and stress checks kept as warnings |
| Hyblock and data timing | Strategy Hyblock declaration and observed signal impact; look-ahead leakage checks; ingestion and versioning of free CSV/JSON sources with genuine `available_ts` |
| Independent installation | Full separate clone check; physical archive copy and hash verification; source file preservation; copy checkpoints; isolated data/runtime; six filtered lanes |
| Publishing | Commits restricted to scientific records and deliverable files; publishing outside `antigravity-native` rejected; no force push; research continues across network errors |
| Long campaigns | `H-10000` and `R-1000000` boundary transitions; full-history duplication/similarity lookup; size-bounded evidence packages and retrieval of relevant prior lessons |

Frontmatter validation for all eight skills, Bash syntax checks, Python compilation checks, and `git diff --check` completed cleanly. Runtime dependencies are pinned in `requirements-native.txt` and test dependencies in `requirements-native-dev.txt`.

## Verification Scope Reserved for Live Installation in the Initial Deliverable (Historical)

The user's real three-year Hyblock archive, Antigravity App account, and native conversation tools were not connected in this environment. Model quality, subscription quota, live model/effort inheritance, native permissions, and continuous operation inside the App were not measured. The Windows PowerShell launcher was not executed on Linux.

`ag-native-bootstrap` completes the six standard conversations and permission/smoke evidence inside the live App. In the initial deliverable, sidecar installation required strict acceptance; the current `finalize` flow can prepare the setup supervisor upfront, though the research broker still dispatches no model tasks until `preflight --strict` passes. Missing capabilities or unverified terminal states are never recorded as success, and no external model provider is substituted.

Getting started: [ANTIGRAVITY_START.md](../ANTIGRAVITY_START.md). Details: [native startup guide](11-antigravity-baslatma.md).
