# Hyblock Analysis Acceleration — Post-Critique, Evidence-Backed Development Plan

**Version:** 3 · **Date:** December 3, 2026 (Europe/Istanbul)  
**Status:** Reviewed engineering design. Optimizations have not yet been implemented; live acceptance has not been conducted.  
**Target:** `antigravity-native` · **Delivery:** Existing separate documentation PR.  
**Review baseline:** Initial test evidence [f7157b7f42cd3993ba3ecf67f291fd1e94653300](https://github.com/ozncv2/algoritmic_hyblock/tree/f7157b7f42cd3993ba3ecf67f291fd1e94653300). V3 re-verification [03bbe077928292a195b669bb5a84f874ff32739d](https://github.com/ozncv2/algoritmic_hyblock/tree/03bbe077928292a195b669bb5a84f874ff32739d): all 185 source/config/workflow/skill/test files in the manifest are unchanged; research evidence has advanced.  
**Evidence and critique record:** [17-analiz-hizlandirma-kanit-ve-elestiri.md](17-analiz-hizlandirma-kanit-ve-elestiri.md). That record separates executed baseline tests from acceptance tests for unbuilt features.

## 1. Final Scope Decision

The objective is to reduce waiting time and unnecessary rework on the same 2 vCPU / 16 GB VM while preserving the existing research system's quality, data, and memory boundaries. V3 aligns normal P1 closure with the current receipt trust model and re-opens P4A as a scoped conditional development item. A proven narrow counterexample is not treated as a permanent ban on every optimization option.

**Initial development:** accurately measure existing records (P0A); parallelize existing independent agent pairs under today's receipt trust model (P1); route purely mechanical source errors directly back to the developer through the existing task mechanism (P5). No additional external controller-idle API or acknowledgement is required for normal batches. Integration testing on the real App will still verify join/receipt handling, sibling fault isolation, and interruption/recovery; this is not a discovery gate for a non-existent external API.

**Conditional development — P4A:** Consolidating scientific checks to run once in full before backtesting for deterministically scoped strategy sources is back in the plan (§9). Unsupported sources remain on the existing two-check path; no new idea is eliminated. Merely banning the `numpy.random` name does not fulfill this eligibility contract. Scope/identity binding, remaining check→simulation ordering, candidate freeze, and failure/recovery equivalence are demonstrated during implementation acceptance; mandatory double full replay is not imposed on every new strategy.

**Excluded from production in this release:** unconditionally enabling P4A across arbitrary Python sources; sharing strategy weights across calls (P4B); arbitrary `prepare_features` caching. The counterexamples refute universal determinism claims; they do not prove quality degradation in past strategies or that every P4A design is flawed.

**Additional research groups (P6):** the technical design is completed below, but extra admission remains disabled in production until its scientific quality and full-context conditions are resolved. The user's quality requirement is not reduced merely to preserving records or test names. Existing warning-only policy will not be silently converted into new rejection thresholds. An unresolved scientific safeguard is never treated as satisfied by a prose explanation.

### Preserved Invariants

- Existing controller, sidecar, SQLite queue, six lanes, and single heavy measurement worker are preserved. VM compute, disk, swap, or external compute capacity is not expanded.
- Model/effort policy, full prompt fields, existing context scope, hypothesis cards, lessons, failed outputs, and repair history are preserved. Unobserved model metadata is never fabricated.
- Variants, ablation/placebo arms, Hyblock dependency checks, five truncation cuts, and two independent audits are preserved. P1/P5 do not alter their run counts. P4A may remove the repeated check phase only within the scope passing §9 acceptance; no remaining scientific test is dropped. No additional LLM audit layer is introduced.
- Data/split/cost/holdout boundaries and candidate identities are preserved throughout transitions. Unmeasured results, estimated durations, or mocked native receipts do not count as real success.
- Raw data, ledger/trial/exposure records, receipts, sources, lessons, or checkpoints are never deleted. Cache eviction applies exclusively to reproducible cache artifacts.
- System A, the `G:` drive, and `NOTLAR.md` are strictly out of modification scope.
- Token quota is not the parallelism boundary. Actual platform capability, lossless full-context delivery, resource budgets, and quality constraints are the governing limits.

## 2. Baseline Data and Evidence Boundary

The values below represent the baseline report provided by the user from the VM. Because raw `queue.sqlite3`, operation files, and cgroup dumps are not present in this review environment, these figures are not labeled as independent VM measurements. The report is preserved and will be made reproducible over the exact same window and IDs by P0A.

| Metric in VM Report | Value | Notes |
|---|---:|---|
| Observation window | 32.65 hours | Exact UTC start/end timestamps to be bound in report |
| Reported LLM-active duration | 28.49 hours / ~87.3% | True model generation vs. slot occupancy not yet separated |
| Local worker | 9.58 hours / ~29.3% | Not synonymous with CPU consumption |
| LLM + worker overlap | 6.77 hours / ~20.7% | Not double-counted in union calculation |
| Worker-only | 2.81 hours / ~8.6% | Consistent with 9.58 − 6.77 |
| Both idle | 1.34 hours / ~4.1% | Cannot be attributed entirely to publish latency |
| leakcheck | 18 runs; 260.8 minutes | Mean 14.49 minutes |
| backtest | 16 runs; 296.2 minutes | Mean 18.51 minutes |
| holdout | 7 runs; 17.8 minutes | Mean 2.54 minutes |
| cgroup / OOM | 42/42 workers 12 GiB, swap 0; H-0037 OOM | User/VM report; live limit not observed here |

The phase sum is 574.8 minutes = 9.58 hours. Leakcheck accounts for 45.37% of this total; this is neither removable work nor an end-to-end speedup figure. The 18 + 16 + 7 = 41 phase runs diverge from the 42-worker count. Retries, OOMs, or window boundary effects are plausible hypotheses, but no explanation is adopted until reconciled against raw logs. The duration union sums to 32.64 hours; the 36-second difference from 32.65 hours is consistent with rounding and is not allocated to fabricated intervals.

Core constraints verified directly from source code: queue uniqueness on active lane/task, single-controller admission, single heavy worker, fixed full task packets, and two separate `_checks` runs. The broker does not re-parse full `DONE` history on every tick; it filters on active states. Accordingly, DB content deduplication is not added as an urgent acceleration task. The current hook contains no function named `_has_active_attempt`.

## 3. Speedup Accounting and Success Metrics

If a round's two ideation durations are `I1`/`I2`, its two blind critiques are `C1`/`C2`, and synthesis is `S`, then the serial portion is `I1+I2+C1+C2+S`, whereas safe parallel pairs take `max(I1,I2)+max(C1,C2)+S+batch overhead`. The gain is `min(I1,I2)+min(C1,C2)` minus batch overhead. The same logic holds for audit pairs. Artificially stalling a ready task merely to wait for a partner degrades gain; pair-wait cost is therefore reported separately.

No overall speedup multiplier is claimed until this formula is populated from real logs. An 87% LLM occupancy figure does not mean total analysis automatically runs twice as fast: synthesis, dependencies, data preparation, recovery, and publishing remain serial components. Because P1 may shift the bottleneck onto the worker, P0 is re-evaluated afterward.

The figures `1%–2%`, `1.3x`, and `1.5–1.7x` cited in recent counter-evaluations are not measured outcomes. Over 32.65 hours, `1.5x` requires 10.88 hours and `1.7x` requires 13.44 hours of net wall-time reduction. Total leakcheck time is 4.35 hours, not all of which is removable, and its overlap with LLM execution is unknown. These figures may be tested as targets, not cited as expected or guaranteed savings. Starting development does not require pre-measuring total aggregate speedup; production enablement and reported gains remain gated on real acceptance and measurement.

For `V` variants, `K` cuts, and `P` variants passing the research filter, the current check+measurement invocation count is `2×V×(K+2)+V+P`, with dependency interventions running separately. For `V=30`, `K=5`, `P=0..30`, this yields 450–480 `target_weights` calls. For conditional P4A, 240–270 calls is arithmetically attainable; only the duplicated check phase is removed within the scope passing acceptance. These call counts are not measured wall-times (which include dependency interventions and I/O); P1/P5 and unsupported sources on the two-check path preserve existing invocation counts.

If the single heavy worker's actual service time per candidate is `W` minutes, the ideal upper bound is `1440/W` candidates/day; interruptions, technical errors, audits/holdouts, and queueing lower this ceiling. Acceptance metrics are: fully measured candidates/day, end-to-end `p50`/`p95` latency, identical data/result coverage, peak resource usage, rework rate, non-duplicate ideas, and closed terminal candidates. New `H` records or higher model call volume do not by themselves constitute speed success.

## 4. Work Packages and Actual Execution Order

Package numbers preserve comparability with the initial plan; the table below reflects actual execution order.

| Order | Package | Exact Scope / Entry Gate |
|---|---|---|
| 1 | P0A | Read-only baseline measurement of existing records; missing data marked `unknown` |
| 2 | P1 design/integration | Extend existing native await + receipt contract to batches; no extra idle API gate |
| 2 | P5 | Bounded successor developer chain strictly for apply-stage mechanical rejections |
| 3 | P1 | Existing distinct-lane pairs with join/receipt, fault isolation, and recovery acceptance; single batch/controller |
| As needed | P0B | Missing internal phase timings; single identity-safe rollout |
| Conditional development | P4A | Supported deterministic scope, remaining full checks/freeze, and lifecycle equivalence; unsupported sources stay on legacy path |
| If measured | P4C | Small stage handoff optimization on the two-check path outside P4A |
| If measured | P2 / narrow P3 | Strictly equivalent data/engine transformation; net time and memory acceptance |
| Conditional design | P6 | P1 + capacity + full feedback + scientific quality gate; disabled by default |
| Last, if needed | P7 | Decoupling inside the same sidecar only if publish is proven a critical bottleneck |
| Out of production | Unconditional P4A / P4B / arbitrary `prepare` API | No blanket approval across arbitrary sources and no weight sharing |

Packages may be developed independently; rollouts touching the same source/identity boundary are coordinated within a single safe window. One package awaiting live acceptance does not block unrelated work. This sequencing requires no new services, hardware expansion, or paid data/models.

## 5. P0 — Accurate Baseline Measurement First

### Actual Limits of Existing Records

- The `attempts` table in `queue.py` stores `created_at` and the latest `updated_at`, with no full state-transition log. `updated_at` changes across heartbeat/terminal/result operations and cannot be treated directly as model start or finish time.
- `TerminalEvidence` does not carry a mandatory completion timestamp. A result file's timestamp is not equivalent to model generation duration.
- `processes._launch` overwrites `launched_at` and `attempts` on the same operation record; `worker_started.json` is rewritten on each retry. Durations of earlier failed attempts may not be recoverable from these files alone.
- `worker.main` does not write a mandatory `finished_at` field into results. `processes.reconcile` may mark status `finished` afterward; observation time differs from actual process exit time.
- `broker.collect` reads only `DISPATCHED`/`RUNNING`/`WAITING_NATIVE_TERMINATION`/`RESULT_READY` tasks; it does not re-parse all `DONE` history every 10 seconds. DB deduplication is therefore not an urgent speed item.

### Implementation

1. Produce a read-only snapshot/report from existing System B records over the specified `[t0,t1)` window. Open SQLite using `mode=ro` or capture a consistent image via the SQLite backup API; never copy an active WAL file standalone. Do not open the runtime DB via the `NativeQueue` constructor, which performs schema/WAL mutations.
2. Preserve provenance for both start and end timestamps on every interval: operation/attempt ID, action, hypothesis, attempt number, UTC bounds, source file/field, and confidence level. Use true turn timing from native logs/runtime when available; otherwise explicitly label it `dispatch-to-terminal occupancy`. File `mtime` is an explicitly tagged estimate only; Git checkout `mtime` is never used.
3. Keep multiple attempts of the same job separate; report task count, process-launch count, logical operation count, and successful completion count distinctly. Duplicate receipts must not multiply an attempt. History overwritten during retries remains `unknown`.
4. Clip intervals to the observation window; flag negative or inverted timestamps as errors; classify open intervals as `right_censored` up to observation time. Never treat `unknown` intervals as zero or idle time.
5. Compute separate unions for LLM and worker intervals, their intersection, LLM-only, worker-only, and observed idle gaps. Summing concurrent durations is not wall time. Where unknown intervals exist, report idle time as upper/lower bounds or `unknown`.
6. For worker memory metrics, report actual cgroup `memory.current/peak`, `memory.stat` (`anon`/`file`/`file_mapped`), and `memory.events` (`oom`/`oom_kill`) alongside RSS, recording their exact source. A `MemoryMax` config entry alone is not proof of an enforced limit. Persistent mmap page cache is not exempt from cgroup accounting.
7. Daily throughput metrics must cover fully measured/audited candidates, terminal outcomes, non-duplicate idea generation, technical rework, and candidate lifecycle latency—not merely new `H` registrations. Profitability and historical test pass rates do not substitute for speed metrics.

P0A is purely a reporting/inspection tool; it never mutates canonical registry, lessons, ledger, exposure, candidate, or source identities. It writes outputs outside Git-tracked identity paths and performs read-only JSON/SQLite parsing without executing strategy code.

### P0B: Truly Missing Measurements

If internal data-read/prepare/check/simulation timings cannot be extracted from existing logs, add them as P0B in a single planned code release. Changes to `runner.py` or `worker.py` alter `_engine_id()`; changes to `broker.py`/`queue.py` alter `source_hash` even when the engine is unchanged. Never silently exclude telemetry code from identity hashes.

New event records must be append-only and idempotent by attempt/phase/sequence, never appending on every poll tick. Record monotonic clock values for process-local durations alongside UTC timestamps and process-start IDs for cross-process alignment. Clock anomalies or missing events must surface as measurement errors without altering any research decision. Engine modifications may be batched into one safe rollout window, while acceptance for each distinct capability remains reported separately.

P0 files: new read-only reporting script; as needed, `queue.py`, `broker.py`, `processes.py`, `worker.py`, `runner.py`, `status.py`, and workflow events. Acceptance: fixture covering overlapping interval unions, retry overwrites, missing finishes, crashes, clock anomalies, and OOM attempts; research metrics remain identical for identical inputs.

**Additional measurement rule:** Worker wall time is not CPU time. Claiming a CPU bottleneck requires separate process/cgroup CPU accounting. P0A executes as read-only reporting without altering the source repository or controller identity; if a newly packaged script is deployed under `scripts/native_*` inside `source_identity` scope, it requires P0B's safe identity transition.

## 6. P1 — Safe Native Parallelism for Existing Independent Pairs

### 6.1 Scope and Preserved Boundaries

The initial release executes only existing independent pairs—`idea-carbon + idea-neon`, the two blind `critique` tasks for the same proposal, and the `audit-carbon + audit-neon` pair for the same frozen candidate—within a single canonical `workflows/native_task.py` invocation. Additional research groups, multiple slots on the same lane, two concurrent developers, and multiple local workers remain out of scope for this deliverable. The six lanes, single controller, single sidecar, single heavy worker, identical profile/model policy, and full prompt/multi-turn transfer scope are preserved.

`runtime.max_active=1` remains the controller's outer research-invocation reservation. The new `llm_parallelism=2` governs the number of distinct-lane children inside that single reservation. Existing `UNIQUE active_lane` and `UNIQUE active_task` indices remain intact. This separation is never implemented by silently bypassing the legacy `claim()` counter.

### 6.2 Verified Gaps in Existing Code

- `queue.py:237–269` and `broker.py:189–199` currently use active attempt count as the global cap; claiming two members inside one batch requires a dedicated transaction.
- `native_task.py:367–384` wraps every `BaseException` into `RuntimeError`. Placing it inside `parallel()` unmodified would break cancellation propagation and sibling isolation.
- `broker.collect` (`112–139`) verifies the normal `workflow_return` receipt and calls `confirm_terminal`, after which `queue.confirm_terminal` marks the attempt inactive. The native workflow may still be performing log/lock cleanup after writing its receipt (`361–390`). Today's normal path does not separately poll an external App final/idle API; P1 does not add a stricter external closure gate.
- `broker._recovery` (`62–91`) sends a real native task-status reconciliation prompt to the registered controller when an interruption or ambiguity leaves no receipt. This fault path is not conflated with normal success; no APIs are invented.
- `scripts/native_hook.py` contains no `_has_active_attempt`. `handle_event` (`378–421`) enforces worker tool boundaries continuously based on controller identity; tying or relaxing it based on active attempt count would be wrong.
- Hook events consist exclusively of `SessionStart`, `PreInvocation`, and `PreToolUse` (`34`). The design cannot assume any completion or `PostToolUse` callback exists.
- Beyond `maintenance._research_busy` and `bootstrap._assert_idle`, **`bootstrap.runtime_status`, `controller.refresh_supervisor`, and the restart decision in `startup.run`** also infer idleness solely from `active_lanes`/active attempts. If those readers are missed, maintenance or restart could trigger while a batch remains unclosed after all children reach terminal state.

### 6.3 Identity and Reservation

Two additive tables suffice: `dispatch_batches` and `batch_members`. Batch identity is bound to controller/acceptance identity, source/workflow hashes, a single-use invocation nonce, ordered member task/attempt/payload hashes, and manifest version. Identity fields are immutable; status, timing, and observation fields are stored separately. A partial unique index enforces at most one `active=1` batch per controller.

Under shared binding/dispatch ownership, controller acceptance, `STOP`/maintenance gates, and source gates are verified first. Then `claim_batch()` executes inside `BEGIN IMMEDIATE` to atomically enforce queue membership, absence of active/ambiguous reservations or legacy attempts, `READY` state, distinct lanes, matching round/proposal or candidate identity, independence, and a maximum of two members before taking all claims. If any member fails eligibility, none is claimed. File-based control gates are not treated as part of the SQL transaction. Legacy `claim()` cannot bypass an active batch, and an active legacy attempt blocks a batch claim. Non-controller legacy behavior remains unchanged.

Each member receives its explicit existing `inbox/<task>/<attempt>/task.json` path; `current.json` is never authoritative for batch member selection. The canonical workflow validates all manifest/payload/profile/path identities before launching any child. No result or receipt from another task, attempt, or batch may be reused.

`SEND_INTENT` is persisted prior to transport. Any timeout or crash after intent is an **ambiguous delivery** and is never auto-resent. A reservation with no recorded intent may close as `ABORTED_UNSENT` under the same dispatcher lock and transaction only once all transport paths are verified to execute strictly post-intent; this local reservation abort is never recorded as a native terminal receipt. Once intent exists, neither a missing `dispatch.json` nor a "task not found" observation proves non-delivery.

### 6.4 Child Execution and Error Handling

The existing single-task execution body is refactored into an internal helper such as `_run_child` within the same file. Each child uses an isolated `agent(...)` invocation, separate schema, and the full frozen prompt / multi-turn ACK sequence. Neither peer responses nor parent history are passed across children. Upon full return, `result.json` is atomically written, immediately followed by the existing per-child `receipt.json` bound to full identity and result hash. A completed sibling is never held purely in memory waiting for its partner.

Routine child exceptions may be captured into a result envelope that does not propagate out of `parallel()`, **but catching an exception does not prove the native child has terminated**. Only when `await agent` genuinely returns may terminal evidence be recorded under existing `workflow_return` semantics. Deterministic preflight failure prior to launch is explicitly recorded as never started. If an error or timeout occurs mid-await without observed termination, error diagnostics are saved while the attempt and lane remain ambiguous.

`asyncio.CancelledError` is caught separately, a best-effort cancellation/error observation is recorded, and the error is **re-raised**. `KeyboardInterrupt` and `SystemExit` are likewise never swallowed as normal child errors. Every layer—including the inner legacy `except BaseException: raise RuntimeError`—must obey this rule; wrapping only the outermost handler is insufficient. Recording a cancellation request is not `cancelled` terminal proof. `running.lock` is removed only under existing definite terminal or pre-start conditions, never merely because ambiguity has lasted some duration.

Results are collected and verified durably as soon as they arrive, while canonical apply strictly follows the fixed ordinal order in the manifest. Because existing `next_result` only orders already-ready results, a single writer does not by itself guarantee canonical order. While a predecessor member remains `unknown`, an accepted successor waits intact without deletion. Progression occurs only once the predecessor is applied or receives an explicit `failed`/retired disposition backed by real terminal evidence. The existing apply journal enforces exactly-once application. Downstream dependent stages never open until all required pair results are applied. In this initial release, no two canonical developer writers race on the same card or spec. Completion order cannot alter round/candidate identity or which proposal binds to which critique.

### 6.5 Normal Closure: Extending the Existing Receipt Trust Model to Batches

**A final `batch_receipt.json` aggregating verified real terminal states for all children is sufficient to close a normal batch.** Today's single-task system likewise does not wait until the outer workflow process has completely exited before writing its receipt. The extra external final/idle gate introduced in V2 needlessly strengthened the existing trust model and has been removed. Neither the claimed 154/155 success ratio nor the 10-second polling interval is used as a correctness proof; the basis is directly the authority the current codebase already grants to receipts.

Normal sequence:

1. After genuine native return, each child immediately and atomically persists its own result and receipt, finishes its lock/`finally` cleanup, and returns to the join. A successful sibling's output is preserved independently of its partner's fate.
2. Once `parallel()` joins, the wrapper verifies genuine terminal states, manifest/nonce/controller/source/task/attempt identities, and full receipt/result hashes for every member. Returning an exception envelope does not establish that native `await` returned; if any member is `unknown`, no normal-closure seal is written.
3. When all members are definitively terminal, `batch_receipt.json` is written atomically as the **workflow's final persistent act**. No subsequent native `await`, dispatch, research-state mutation, or stateful cleanup occurs afterward. OS/Python process-exit atomicity with file writes is not required; the current trust model is preserved.
4. After validating the batch receipt and all members, the broker closes the batch inside a transaction. No separate App API, `PostToolUse` hook, parent model acknowledgement, or controller-idle document is required on the normal path. Individual child receipts alone do not release the batch reservation.

`conversation_api_connection_verified=false` does not block normal P1 closure. Live acceptance tests real parallel invocation on the current App, normal join/receipt closure, sibling fault isolation, and controlled interruption/recovery integration; it does not depend on discovering an undocumented API. Missing receipts, pending deliveries, and `unknown` children remain within the existing real recovery boundary (§6.6); neither timeout nor lease expiry constitutes terminal evidence.

#### Batch States

| State | Meaning | New Outer Dispatch / Maintenance / Restart |
|---|---|---|
| `RESERVED` | Transaction committed; no send intent yet | Blocked; only proven unsent reservation abort allowed |
| `SEND_INTENT` | Transport may have occurred | Blocked; no automatic resend |
| `INFLIGHT` | Children/normal wrapper active or final receipt not yet collected | Blocked; child results may be collected durably |
| `RECONCILING` | Missing/corrupt final receipt, `unknown` child, or pending invocation ambiguity | Blocked; existing native status reconciliation |
| `CLOSED` | Valid final batch receipt or explicitly sourced real recovery evidence with all members verified | Allowed if all other existing gates pass |
| `ABORTED_UNSENT` | Reservation deterministically cancelled before send intent | New attempt allowed while preserving trace |

State names are indicative; no new `Job` states need to be invented. Child task/attempt contracts continue through the existing state machine. The closure transaction checks member terminal states and manifest/evidence matching before clearing the batch `active` bit; reprocessing `CLOSED` is a no-op, while conflicting evidence is rejected. No separate `AWAITING_NATIVE_CLOSE` state is introduced on the normal success path.

### 6.6 Recovery Path for Missing Seals and Ambiguous Dispatches

`broker.collect` collects batch members via existing child validation; when legacy `confirm_terminal` marks a child inactive, **the batch remains active**. Rather than sending separate recovery prompts per batch child, a batch variant of `_recovery` is used: same registered controller, single backoff marker, complete batch/member/nonce/hash identities, querying real native status without reading transcripts or peer outputs. Neither a new research worker nor a second controller is created.

- All children terminal, batch seal missing: a deterministic **recovered manifest** may be constructed from hashed child evidence, explicitly tagged as broker reconstruction rather than an authentic workflow receipt. Because the final receipt is missing, the interrupted wrapper / pending delivery is reconciled via real native recovery. A reconstructed manifest is never accepted on its own as an original workflow receipt, and this extra reconciliation is not imposed on the valid final-receipt path.
- One child result verified and accepted in DB (`RESULT_READY`/`APPLYING`/`DONE`), sibling ambiguous: the accepted result is preserved and never re-queried from the model. On-disk output alone is not an accepted result. If lease expiry triggers existing reaping and marks an uncollected attempt `invalidated`, raw result/receipt files remain preserved, a retired/stale reason is logged, and existing bounded retry applies only to that affected member. Late-result acceptance authority is not expanded in this refactor. Neither retry nor slot reuse occurs without genuine terminal status.
- Terminal `completed`, result missing: delivery is incomplete; success is never fabricated. Missing results follow existing fault/repair policy without losing the sibling's output.
- Real native `failed/cancelled`: existing retry budget and backoff apply; only the failed child receives a new attempt. The successful sibling remains preserved under the same group lineage, and the new attempt never collides with the closed prior batch.
- `not_started` may be acted upon only when **it has also been genuinely reconciled that the original dispatch message / pending invocation cannot start later**. Absence from a task list alone is insufficient; late-arriving stale delivery races are explicitly tested in acceptance.
- Native state is active/`unknown`, or reconciliation capability is unavailable: the batch remains open, the controller stays busy, and source/config/binary mutations plus new dispatches remain blocked; supervised native reconciliation is required via the existing incident flow. Operators are never asked to randomly delete locks, and strategies are never auto-marked failed.

`STOP` halts new research, recovery transport, and maintenance dispatches; read-only/local durable receipt collection continues under existing rules. `STOP` does not render active jobs terminal. Once `STOP` is lifted, accepted source and controller identities are re-verified.

### 6.7 Change Map and Unified Busy Contract

| Location | Required Change |
|---|---|
| `queue.py` | New batch/member tables and transactions; checks across claim/ready/reap/confirm/status/`register_controller`/`register_lane`; `active_task`/`active_lane` preserved |
| `contracts.py` | Versioned batch manifest / final receipt and fault recovery evidence contracts; legacy payload/receipt hashes preserved |
| `broker.py` | Pair selection, send intent, single dispatch, batch collect/recovery/close; decouple child terminal state from controller reservation |
| `lab/native/cli.py` | Batch reconcile validation only if required by existing recovery integration; no extra acknowledgement command for normal success |
| `workflows/native_task.py` | `_run_child`, normal-error envelope, true cancellation propagation, per-child durable output, completed-child cleanup, and final batch receipt; isolated task paths |
| `tasks.py`, `settings.py`, `config/native.toml` | New batch option, type/bounds validation, preservation of full packet/prompt; source identity transition |
| `bootstrap.runtime_status/_assert_idle` | Include active/ambiguous batch state in read-only busy views and finalize guards |
| `maintenance._research_busy` and claim/tick/continuation | Treat an open batch as busy even with zero active children; keep real recovery distinct from mutating maintenance claims |
| `controller.readiness/prepare/bind/accept/refresh_supervisor` | Preserve batch reservation across acceptance, controller re-binding, and supervisor refresh |
| `startup.run` restart decision | Do not exit as stale supervisor solely because `active_lanes` is empty |
| `status.py`, existing service/status JSON | Report active children and open batch/closure pending separately; never treat missing/corrupt DB as idle for busy checks |
| `scripts/native_hook.py` | Preserve continuous worker deny boundary; never relax batch permissions. Assume no new completion event; if needed, add validation for the supported canonical batch-call schema |
| `.agents/skills/ag-native-task/SKILL.md`, `docs/14...` | Document the proven native invocation/recovery contract; cover source/skill updates in the same finalize/acceptance pass |

`active_lanes` remains backward-compatible; new `active_batch` and `controller_busy` views are added. **Busy = active legacy/child attempt OR open/ambiguous batch OR existing startup/maintenance reservation.** A single shared helper or identical read-only query contract is used across all readers above; legacy fields are never spoofed with fake lanes.

### 6.8 Acceptance and Fault-Injection Matrix

| Scenario | Expected Evidence / Invariant |
|---|---|
| Two concurrent brokers claim the same pair | Single batch and two unique attempts; zero partial claims |
| One of two members is not `READY` or its lane is occupied during selection | Entire transaction rolls back |
| Crash after claim, before `SEND_INTENT` | Not treated as sent; deterministic unsent closure leaves audit trail |
| Crash after intent before call, or mid-transport | Ambiguous; zero duplicate native launches |
| Stale dispatch arrives late | No new attempt opens until retired/pending invocation is genuinely closed |
| Normal pair; one child finishes first | First full output persisted immediately; zero peer/parent leakage; second answer preserved |
| One routine `Exception`, sibling succeeds | Sibling is not cancelled; error is never conflated with terminal proof |
| Parent cancel/timeout, `KeyboardInterrupt`, or `SystemExit` | Cancellation is not swallowed; ambiguous child's slot stays locked |
| Crash after successful return during result write, receipt write, or join seal | Distinct failure points; idempotent recovery from durable evidence, zero fabricated success |
| Child active bits are `0`, valid final batch receipt not yet present | Dispatch, maintenance claim, finalize, bind, and supervisor restart remain blocked |
| Valid final batch receipt collected; no external idle API | Normal batch closes once all member/identity/hash checks pass |
| Workflow termination after final receipt | Zero subsequent native awaits, dispatches, or stateful cleanup |
| Stale receipt or mismatched result hash/controller/source/nonce | Rejected; never transferred across batches or attempts |
| Recovery prompt across multiple ticks/restarts | Single batch marker/backoff; DB-accepted child is never re-run |
| During and after `STOP` | `STOP` preserved; zero new dispatches; prior outputs/attempts retained |
| Multi-turn payload at Unicode boundaries | Identical full content, ACK, and schema; isolated context per child |
| Width-1/legacy jobs and serial mode with new tables present | Legacy behavior and legacy hashes preserved |

Full coverage across existing `test_native_queue/broker/controller/workflow/hook/pipeline/integration/maintenance/startup/status` suites plus new batch fault tests is required. Live acceptance must demonstrate real temporal overlap between two tasks, two distinct child contexts, identical model/profile constraints, normal closure, and at least one controlled interruption/recovery cycle. Offline fixtures can verify current receipt authority but do not substitute for live App batch integration.

#### 6.8.1 Mandatory Details Added During Independent Critique

- Lock acquisition order must be identical across all writers: existing binding/dispatch ownership → file-based `STOP`/acceptance/maintenance/source checks → SQLite reservation → manifest → required admission re-check → durable `SEND_INTENT` → transport. SQLite transactions do not make filesystem operations atomic. Observing `STOP` pre-intent yields unsent abort; post-intent ambiguity never authorizes resending.
- Every child receives root, lane, task, and ordinal via explicit immutable arguments. Child context is never selected via global argument mutation or `chdir`; file outputs and multi-turn ACK streams cannot interleave.
- The boundary between on-disk completed output and DB-accepted output must be explicitly tested: result/receipt write → collect interruption → lease expiry → restart. Existing invalidation is preserved; raw output is never deleted; an accepted sibling is never re-run. Merely reordering collect/reap is not a fix because `confirm_terminal` and `submit_result` perform reaping internally.
- Reversed completion order must yield identical canonical apply order and lineage. A mid-apply crash must not trigger double application, and downstream stages cannot open by skipping an `unknown` predecessor.
- If routine normal batches require operator intervention, P1 fails speed acceptance. A verified final batch receipt handles normal closure; absence of an external idle API is not a blocker. Recovery is reserved for missing-receipt, `unknown`, and pending-delivery failures, under which slots never self-release.

## 7. P2 — Strictly Equivalent Raw Hyblock Cache (If Measured)

**Priority:** Do not implement unless P0 proves read/decode/sort overhead materially impacts the critical path. Given the user's OOM report, memory acceptance is a hard entry gate; disk caching is not assumed to yield free RAM savings.

**Files:** `lab/harness/runner.py::_attach_hyblock/_context`, `lab/data/load.py`, `lab/data/spool.py`; a new `lab/harness/hyblock_cache.py` or equivalent small data module. Persistence and manifest design follow existing `bar_cache.py`.

### Storage Contract

1. Initial scope covers exclusively the open research+validation region. The `allow_holdout=True` path must never use this cache; locked data must never leak into shared cache directories or model packets.
2. Persist the exact raw table produced by the loader: zero row dropping, subsampling, date truncation, rounding, float downcasting, or pre-computed economic aggregation.
3. Cache key: format/loader version, source Parquet content hashes, dataset, open-region ID, symbol order, exchange selectors, time range, column list, schema/dtypes, and relevant runtime versions. Any source file change must miss old cache entries.
4. `Int64`/NA masks, categorical dictionaries, `float64` values, column and row order, duplicate rows, and tie ordering on equal `available_ts` must be preserved bit-for-bit. Format selection is justified by round-trip equality; the Arrow label alone is not proof of equivalence.
5. Enforce single-writer locking, temporary staging files, manifest/checksum, flush, and atomic rename. Never read a directory lacking its completion seal. Quarantine corrupt entries and fall back to the existing loader; never modify source data.
6. Restrict cache storage to System B's authorized data directory. Disk ceiling is derived from actual free space minus a reserved headroom margin; no additional disk allocation is requested. Under insufficient disk space, the cache runs disabled/bypassed.
7. Eviction operates exclusively on reproducible, unreferenced cache artifacts. Preserve active-reader pinning, manifest integrity, and platform file-deletion semantics. Parquet archives, evidence, lessons, returns, and checkpoints are strictly exempt from eviction.
8. Preserve `candidate.verify_files/confirm_reads` and source manifest checks. Fast mmap open time must not be misrepresented as eliminating all data-read or hashing overhead.

### Filtering Sub-task

Where the active exchange set is provably determined across all candidate and control arms (as in H-0037), filter that exact row set during Parquet read. Evaluate replacing multiple `exchange == ...` scans with a single `exchange in (...)` scan. Enable only if source row ordering and deduplication semantics match bit-for-bit. Active inputs are determined by validating the frozen spec and full strategy rather than LLM inference, without imposing blind mandates on all strategies. Legacy frozen candidates' `DATASETS` lists are never edited in place.

**Acceptance:** Cache miss, warm hit, and cache-disabled paths produce identical DataFrame contents, dtypes, and ordering. Source modification, truncated cache files, missing mask files, disk exhaustion, and restarts produce safe fallback. Cold/warm timings, bytes read, and peak memory are reported separately under the same worker/cgroup limits.

**Tests:** `test_data_load.py`, `test_data_spool.py`, `test_harness_bar_cache.py`, `test_candidate.py`, plus new `test_hyblock_cache.py` specifically exercising tied timestamps across distinct exchanges, nullable integers, categorical ordering, overlapping months, and open/locked isolation.

**Cgroup boundary:** Resident mmap-backed file pages and page cache count toward `memory.max`, nor is it assumed an entire file becomes resident at once. Evaluate `memory.current/peak`, `anon`/`file`/`file_mapped`, page faults, I/O, and OOM counters alongside RSS. Source hashing and cache build/verification overhead are included in net gain accounting. The cache must never hand writable shared pandas blocks to readers; mutable buffer sharing across independent strategy calls or dependency interventions is prohibited. The existing H-0037 v3 sorting improvement is not double-counted as newly developed gain.

## 8. P3 — Narrow Engine-Managed Deterministic Preparation Only

**Proactive resource gate (P2 and P3):** Peak memory across cache build and hit paths is measured inside the existing 12 GiB worker cap alongside all other live buffers and reserved headroom. Unsupported inputs or inputs that cannot prove budget compliance fall back to the standard path prior to heavy cache allocation; cache footprint cannot grow unbounded. OOM is never used as fallback control flow. Temporary cuts and interventions are prepared sequentially, freeing completed cache/buffer scopes before proceeding. Dropping variants or cuts is never an acceptable memory mitigation. Until this gate is measured, the fast path remains closed.

Adding a free-form `prepare_features(ctx)` API to all new strategies and running full replay verification per distinct source is excluded from the initial package. A new hook, access observer, immutable result contract, variant/cut/perturbation keying, fallback handling, and developer contract represent too large a surface area.

If P0 confirms repeated identical engine-side preparation overhead, an initial P3 may be narrowed as follows:

1. Target exclusively an **engine-owned** deterministic transformation outside strategy code—for example, a specific loader normalization step preserving source ordering and dtype semantics. Never cache outputs of arbitrary target code or user-provided prepare functions.
2. Bind keys strictly to operation version, exact content identity, dtypes/nulls/categories/ordering, open-data bounds, symbols, and selectors. Object identity or config names alone are insufficient.
3. Never pass shared mutable objects to Python strategies. Today's frozen `StrategyContext` does not automatically render underlying pandas blocks immutable, and `_hyblock` copies may be shallow. New caches stay inside private engine objects; cache hit sharing is disabled whenever a strategy could mutate or perturb cached state.
4. Each cut and research context is constructed strictly from its own authorized raw rows. Never bypass truncation checks by slicing a pre-prepared full-series artifact. Dependency `baseline`/`zero`/`reverse` runs each maintain separate data and preparation scopes from the original run.
5. Regression and adversarial fixture verification runs per helper/engine version, avoiding the tax of two full scientific evaluations on every new strategy.
6. Unknown or unsupported cases execute via the normal path. Fallback never trims memory, data, or test coverage. If net savings fail to exceed input-hashing overhead, the optimization is not enabled.

Because this narrow scope leaves the strategy API unchanged, neither developer skills nor a new `PREPARE_FEATURES_API` flag are required. Should a hook API ever be chosen in the future, the complete touchpoint set is: `lab/harness/api.py`, `runner.py`, `leak.py::static_check/truncation_check`, `lab/native/worker.py::preload/check_hyblock_dependency`, `lab/native/tasks.py::INSTRUCTIONS['developer']`, `.agents/skills/ag-native-develop/SKILL.md`, `ag-native-protocol/SKILL.md` (if contract-impacting), `templates/strategy.example.py`, `.README.md`, and lossless forwarding in `context.py`. Updating only a subset of these does not constitute a working hook.

## 9. P4 — Separating Proposals That Reduce Check Count

### P4A — Scoped Check Consolidation; Conditional Development

P4A is not permanently discarded. The goal is to eliminate the duplicated check phase in the initial leakcheck stage for eligible strategies while still running the **exact same complete scientific check once** prior to backtesting. It does not depend on a P3 feature API or P4B weight caching. The fixed-random-sign example from initial review passes both existing checks as well and does not by itself justify a blanket P4A ban. Likewise, the causal/lookahead branch counterexample shows only the absence of universal pass/fail equivalence across processes; passing and simulating a causal branch is not itself a quality loss. No claim is made that past research is invalid.

**Deficiency of the three-line proposal:** `SAFE_IMPORTS` restricts imported module names. Deleting the `numpy.random` entry does not block `import numpy as np; np.random...` or `from numpy import random`. Blocking explicit random imports/names/attribute accesses in `static_check` is useful, yet unseeded `pandas.Series/DataFrame.sample()` can still produce stochastic behavior. The new probe demonstrated this using the real validators and `StrategyGuard`. Neither of the two existing checks is a general determinism certificate.

#### Concrete Implementation Scope

1. **Low-cost source eligibility:** The initial fast path applies strictly to deterministic sources whose supported numerical operations and helpers are explicitly defined. Import aliases, direct and indirect RNG paths, wall-clock or process-environment-dependent branching, nondeterministic ordering over unordered collections, and external/mutable state dependencies are governed by this scope. Simply failing to match a handful of blocklisted keywords is not sufficient approval. Sources containing unrecognized dynamic behavior are **never eliminated from research**; they route to the existing two-fresh-check path. Neither a general Python purity prover, a new DSL, nor an extra LLM audit layer is introduced; the initial supported scope may remain narrow.
2. **Identity:** Eligibility is bound to source hash along with the helper/import/engine/policy/spec/data versions used. Any change to source or support contract invalidates prior approval. New RNG rules are never retroactively applied to erase historical candidate results. An RNG rule alone does not constitute P4A approval.
3. **Remaining scientific path:** A single `_checks(..., freeze_candidate=True)` preserves static/runtime checks, all variants, all five cuts, Hyblock dependency interventions, input read stamps, and pre-simulation identity checks. The existing `check → research → validation/stress` invocation order is unchanged. Weights produced during this check are never cached for simulation; P4B stays disabled. P4A requires equivalence with the eliminated separate check process, not the stronger purity contract needed to delete arbitrary invocations.
4. **Lifecycle and interruption:** Initial check failure reasons, bounded repair/lesson behavior, `implemented` transitions, frozen candidates, result/trial records, and exactly-once restart handling are preserved. If a single new action is introduced, `spec_ready` input, the `implemented` checkpoint, and successful `freeze_candidate` transitions are explicitly designed. Consolidation never silently relaxes `allowed` or freeze gates. Under source/data/policy changes, failure and re-evaluation behavior remains at least as strict as the legacy path.
5. **Implementation acceptance:** Compare legacy vs. fast outcomes, checks, and lifecycles across real supported deterministic sources plus leaky, ineligible, and side-effecting fixture sources. Verify every variant/cut/dependency check, candidate identity, trades/weights/metrics, crash/recovery, and the 12 GiB peak memory ceiling. Separately verify that unsupported sources route to the legacy path. This is versioned implementation acceptance; no recurring full legacy+fast replay tax is imposed on every new strategy.
6. **Measured gain:** Measure eligible source rate, per-candidate eliminated duplication, and critical-path impact first. If net savings including eligibility scanning and identity overhead are not positive, the fast path is not enabled. P1/P5 delivery does not block on this investigation. Initial rollout opens strictly for the scope passing acceptance; arbitrary future Python sources are not automatically treated as eligible.

**File map:** `lab/native/worker.py::preload/execute`, `lab/harness/leak.py::static_check`, optionally a small eligibility helper inside engine hash scope; `runner.py::_checks/run_backtest/recover_backtest`, `candidate.py` freeze/read-stamp integration; `planner.py::plan_candidate`, `processes.py` action/reconcile, and associated tests. Developer instructions/examples are updated solely to document the supported contract without trimming model/context or scientific coverage. Any config flag is added only once the eligibility contract and implementation acceptance are complete, under §13 identity rules.

### P4B — Reusing Check Weights During Measurement

This requires a strictly stronger purity condition than P4A. Even under an apparently identical full context, invocation count of `target_weights` or global module state can alter outputs. Dropping calls from the `runtime` → dependency → truncation full/cuts → research → validation chain can change results. Accordingly, P4B remains **disabled and out of scope** for the initial release and must never be bundled as an assumed sub-item of P4A.

### P4C — Stage Handoff Preserving Check Count

If P0 reveals material inter-stage idle delay, latency between a passing leakcheck result, the `implemented` transition, and normal backtest dispatch can be reduced. This proposal preserves both full checks, both fresh worker launches, existing source/data freeze boundaries, all variants, and all cuts. The single heavy worker limit remains unchanged.

Minimal concrete code surface: `lab/native/planner.py::plan_candidate` and, if needed, `broker.py`/`processes.py` selecting the next ready stage within the same eligible planning cycle after the current job finishes. Neither a second worker management system nor an in-process executor sharing state across two strategies is built.

Currently, the planner processes a leakcheck result in the `spec_ready` branch and returns, deferring backtest selection to the next planning cycle. If normal polling is on the order of seconds, this opportunity is small; no complex separate action/journal is proposed without P0 measurement. This path's gain cannot be cited as `45%`.

**P4C acceptance:** Reduced inter-stage wait; backtest never opens when the first check fails; `implemented` transition and handled receipt written once; intermediate `STOP`/maintenance/source-change gates preserved; fresh workers, `_checks` count, and scientific outputs unchanged; zero duplicate measurement recordings across restarts. Grounded in existing `test_native_pipeline.py`, `test_native_processes.py`, `test_harness_runner.py`, and recovery tests, plus narrow regressions for the modified transition.

## 10. P5 — Simple Mechanical Repair via the Existing Task Chain

### Boundary

Inline workflow subprocesses, `repair_journal`, and persistent developer loops are excluded from initial scope. Strictly **unambiguous mechanical source errors caught prior to measurement** route back directly to a successor developer task through the existing queue. `clarification_required`, data semantics, economic intent, selection policy, and post-measurement scientific issues remain on the existing review track. This package alters only apply-stage mechanical source rejections. Worker error classification is out of scope: existing code includes a dedicated maintenance path for OOM, but does not automatically classify arbitrary import or environment errors as maintenance. That behavior is not portrayed as fixed, and a broad `failure_class`/`failure_stage` refactor is not a hidden prerequisite of this deliverable.

### State Flow

1. `apply_result` writes the existing immutable source artifact. A new `preflight_source(spec, source)` performs parse and declaration checks only: existing static rules, native exact import allowlist, and spec/`DATASETS`/Hyblock call contract. One shared function is called by both worker and apply—never two duplicated policies.
2. Worker `preload()` import execution is never moved into the broker. Allowed module names are verified from the AST; the real trusted worker continues executing full `preload`, `StrategyGuard`, runtime, dependency, and truncation checks. AST inspection is not claimed to prove economic effect of an input.
3. On mechanical failure, `_implementation_problem()` and `remember(implementation:<task>)` consume the existing idempotent budget. Completed failing sources and messages are preserved. When budget is exhausted, existing lifecycle reject/retire behavior applies.
4. The apply receipt records explicit `implementation_rejected`, `repair_exhausted`, source/spec hashes, the trusted error list, and the **predecessor task ID**. Additions are versioned and idempotent; prior receipts remain untouched as written.
5. Starting from the active spec version's root developer task, the planner traverses parent/receipt links to resolve the **current successor tip**. Example key format: `developer:<hid>:<version>:repair:<failed_task_id>:<receipt_digest>`. Generating a new key alone is insufficient: returning to the root `DONE` task on every tick would prevent the winning successor from being measured. The bounded resolver waits while the current tip is `READY`/`RUNNING`; on `DONE+implementation_rejected`, advances to a single successor if budget allows; on `DONE+implemented_source`, launches leakcheck bound to **that winning tip's `task_id` and `source_sha256`**. Transport `FAILED` retries remain in the existing node mechanism. If the spec/questions root changes, the old chain is preserved and the new root is evaluated. Identical receipts and restarts resolve the exact same tip; cycles or identity mismatches never convert to success.
6. The successor task receives the full current developer context, the same frozen spec, the entire prior source, the full trusted error list, and the parent ID. Prompts are never shrunk. Where needed, `context.py` ordering/recent-turn fields forward the new repair inputs losslessly. Prior frozen task payloads are never mutated.
7. The same receipt yields at most one successor across multiple broker ticks and restarts. Mid-apply crashes avoid double-counting via the existing journal and `remember` key. Both `max_task_attempts` and `max_implementation_repairs` remain enforced together; new task names can never open unbounded repairs.
8. Canonical strategy artifacts are written via the existing apply path only after full static acceptance. Frozen candidate sources are never edited in place. Repaired sources undergo all standard trusted checks and both independent audits.

Files: `apply.py::_developer/_implementation_problem/apply_result`, `planner.py::plan_candidate`, `tasks.py::node/hypothesis_context/INSTRUCTIONS`, `context.py::focus/render_task_turns`, `context.py` (lossless forwarding only), `worker.py::preload/hyblock_requirements`, `leak.py::static_check`, and a small shared preflight helper. Developer/protocol skills document the shared contract. No separate subprocess repair layer is added to `native_task.py` for this work.

### Queue Ordering

Direct retry delivery may ship first; aged priority is a small separate sub-item. Priority never overrides dependencies, keeps audit pairs bound to the same candidate, and can finish applying results for in-flight work ahead of new ideation. Lower-priority data/idea work progresses via aging. FIFO fallback mode is preserved. Metadata-only queries are implemented only if actual `READY` backlog parsing overhead is demonstrated; migrating all context into a new content-addressed store is not mandatory in this revision.

**Identity of the shared helper:** If a new source preflight helper is introduced, keep it in a small module within the harness engine hash scope—for example `lab/harness/source_contract.py`. Future edits to static/import/declaration rules must never be hidden from engine or source identities. The first phase handles strictly clear mechanical AST/declaration errors; economic meaning, data-source selection, or ambiguous fixes stay on the existing clarification/review track. Generated Python is never imported or executed in the broker.

**Mandatory chain acceptance:** `A-reject → B-success → single leakcheck(B)`; `A-reject → B-reject → C-success`; identical receipt/restart → identical child; zero new children once budget is exhausted; old tip ignored upon spec change; winning source hash bound to worker identity. Legacy `max_task_attempts` and total `max_implementation_repairs` caps remain independently enforced.

## 11. P6 — Additional Full Groups: Design and Closed Opening Gates

**Status:** Conditional design; this revision does not enable P6 production expansion. It has no architectural dependency on P2/P3; it requires P1, resource/feedback capacity, and the scientific quality gate below together.

Each additional group runs the complete existing flow: **two full ideas → two full blind critiques → one full synthesis**. Audit count, context coverage, and model policy remain unchanged. No auxiliary LLM quality gate is introduced.

### Group Identity and Capacity

- Single controller, single broker, single SQLite DB, and six logical lanes are preserved. Groups reside inside a single versioned campaign container; prior single-campaign state maps backward-compatibly to group 0.
- Round IDs are allocated durably and atomically from completed+reserved sequence counters rather than `len(rows)+1`. Root proposal creation must align with the batch DB transaction so JSON and DB never diverge into two competing authorities. `_close_round` appends at most once per group/round; post-crash reconciliation aligns campaign and round journals.
- Initial target is two groups while preserving existing `max_pending_hypotheses=2`. Active candidates plus groups holding reserved candidate capacity never exceed the cap. In the first version, reservation is taken at group admission before dispatching the first idea so active candidates + admitted/reserved groups never exceed the limit. During registration, the same reservation is never double-counted alongside its active `H` record. New reservation and job transactions stay under a single owner.
- When two active candidates already exist, never build an unbounded speculative backlog for additional groups. Should separate bounded proposal capacity be desired later, it is a separately measured item; the initial version never exceeds two groups / two candidates combined. Token budget is not the limiting rationale; resources, feedback integrity, and downstream capacity are.
- Running two concurrent children on the same lane requires explicit slot migration. While the current `active_lane` unique index stands, four concurrent jobs must not be assumed. P1's two-child waves suffice for initial adoption; four-child width requires separate acceptance.

### Finite Freshness Model

1. Group start freezes full context using all collected and applied evidence available at that point. Idea children remain blind to each other.
2. Immediately prior to claiming the first critique, a **single evidence barrier** is taken. All newly applied lessons and history up to that point are incorporated in full existing scope while preserving proposals. `evidence_revision` + digest enter both critique nodes and the synthesis node; payloads are never swapped under the same key.
3. Once the first critique starts, that critique+synthesis revision stays fixed. Routine new research lessons persist in existing append-only memory and `pending_feedback` provenance rather than restarting in-flight tasks on every arrival. The next group's first barrier ingests that feedback in full. Pending feedback is embedded as full objects directly inside immutable payloads at the barrier—storing only a file path is not delivery to a tool-less worker. Tracking of which group/context digest received which complete inputs is maintained per group; enqueueing one group never consumes delivery for other groups. Unconsumed feedback remains pending on cancellation or delivery failure, and full unconsumed objects persist even if they age out of the history window. If lossless delivery cannot fit within existing multi-turn transfer and total native context capacity, extra admission waits; zero truncation, summarization, or compaction is allowed.
4. If source/spec/data/policy identity is genuinely invalidated, the normal stale/invalid path executes and results are never applied as valid current evidence. This is never conflated with routine new lessons. Old payloads are never patched in place for new native sources.
5. Synthesis never begins until both critiques complete under the same revision. The completed revision and subsequent feedback boundary are recorded in the result. No claim is made that "every response incorporated information arriving after it finished."
6. If a major schema/evidence shift requires a successor, use a single coalesced successor with an explicit parent chain. Under continuous churn, pause only new group admission without deleting completed records. Zero unbounded revision loops.

This barrier does not narrow information scope relative to today's `plan_round` (which holds campaign context frozen for an entire round); existing coverage is preserved and refreshed at the critical stage boundary. Context refreshes never justify skipping any required research stage.

### Diversity and Holdout

Full memory is supplied to all groups. A second group may receive a distinct existing research lens or mechanism focus, though outcome diversity is never considered proven solely by a different family tag. Ideas are never discarded based on name similarity. Existing fingerprint/duplicate policy is preserved, and non-duplicate completed candidate yield is measured.

`AGENTS.md` mandates `retrospective_archive` / `practical_historical_v1`: p-values, multiple-testing counts, and sample sizes are warning/ranking metadata under active policy. This acceleration effort cannot silently convert them into hard rejection gates. Reusing the same 138-day test split is not a fresh independent exam; `qualified_historical` and `historical_only` qualifications remain strictly enforced. Exposure counters increment completely without double-counting retries/attempts. The holdout split is never opened for benchmarking, and locked archives are never exposed to LLMs, analysts, or developers. Source, splits, and thresholds are never tuned after viewing test results.

**Quality opening gate:** The user's quality mandate encompasses scientific confidence in outcomes; preserving operational checks does not substitute for it. It has not yet been demonstrated that P6 generating more adaptive hypotheses and test trials preserves that mandate. Existing warning-only policy will not be altered, nor will unbounded trials be assumed quality-equivalent. Until this uncertainty is resolved via a pre-specified evaluation methodology consistent with the user's requirement, **extra P6 research/test admission remains disabled in production**. Adding a new LLM audit layer or tuning thresholds post hoc does not resolve this gate. Independent work items that shorten existing fixed jobs proceed normally; testing more adaptive candidates with zero quality risk is not treated as an already-won outcome.

P6 files: `planner.py`, `tasks.py`, `context.py`, `contracts.py`, `queue.py`, `broker.py`, `status.py`, `settings.py`, and `apply.py` group provenance; existing analysis/synthesis/protocol instructions update only as needed for the new identity and freshness contract.

### Reservation Closure and Crash Recovery

SQLite reservation authority tracks `reserved → registering(hid, candidate_intent) → consumed` or `reserved → released(reason)`. Candidate file writes and SQLite updates do not form a distributed transaction. Existing `candidate_intent` and the apply journal bind the same `H` identity; an active card and its linked `registering` reservation count as **a single capacity unit**. Round appends and campaign cleanup reconcile exactly once via the journal.

| Outcome | Reservation Action |
|---|---|
| Valid new candidate | Bind intent/`H` identity; mark `consumed` after canonical write; same `H` never counts as two capacity slots |
| `NO_CANDIDATE` / `NEEDS_EVIDENCE` | Mark `released` once full result/lesson is stored and group closure is finalized |
| Exact duplicate / `application_failed` | Preserve original result and rationale; uphold existing duplicate policy; mark `released` on final closure |
| Bounded terminal failure / genuine cancellation | Mark `released` after all associated tasks reach real terminal states and group outcome is recorded |
| Ambiguous native terminal state or file write | Never release early; recover from existing intent and real terminal evidence |
| Crash after candidate write, before `consumed` | Locate intent/`H`; never duplicate the candidate or double-count capacity |

Duplicate dual synthesis, all no-candidate endings, pre-/post-registration crashes, and double-release attempts are explicit acceptance tests. No unbounded speculative idea queue or extra independent proposal capacity exists in the first version; that would require a second capacity mechanism outside this narrow scope.

### Future Four-Child Slot Expansion

Distinct-lane P1 does not automatically support two children on the same lane. Should such expansion be explicitly chosen later, `slot_id` is added to attempts, manifests, hashes, claims, recovery, and status; `active_task` remains preserved while `active_lane` transitions via safe migration to `(lane, slot)` uniqueness. Legacy payloads/receipts are never re-serialized; a versioned decoder interprets legacy records as slot 0 while preserving original hashes. The six physical lanes, single outer controller reservation, and single heavy worker remain unchanged. Increasing slot count cannot bypass a closed P6 quality gate.

## 12. P7 — Strictly for Measured Publish Latency

**Priority:** Excluded from the initial production package. Unless P0 empirically shows publish execution or publish locking causes material critical-path latency, this section is not implemented. A 4.1% combined idle figure does not prove a 4.1% publish cost.

If P0 demonstrates network publishing is a meaningful bottleneck, split `publish(root)` into two responsibilities:

- `checkpoint_evidence(root)`: local durable commit/checkpoint restricted to the existing file allowlist, preserving current lock and partial-staging rules.
- `sync_commit(root, captured_commit_sha)`: single background job inside the same sidecar synchronizing only the captured immutable Git commit to remote; zero new services.

Persist the pending commit SHA to a journal prior to any network call. Remote sync pushes the captured SHA rather than a moving `HEAD` and never stages or commits research files. Newer local commits coalesce only with verified ancestry. On crash after push and before acknowledgement, reconcile success by inspecting the remote commit without deleting evidence. On network failure, durable local commits remain intact and existing controlled retries continue.

Remote divergence, unrelated commit, symlink, wrong-branch, and force-push prohibitions stay fully intact. A synchronous `publish()` CLI/compatibility wrapper may remain. `broker._tick` reconciles finished publish outcomes without blocking result collection.

Locks held across slow remote network calls must never stall local checkpoints or broker ticks. Decouple the short local checkpoint lock from single-owner remote sync. Before maintenance reconciles Git history, drain background sync to a safe state.

**Files:** `lab/native/publish.py`, `broker.py`, plus a small publish journal under existing runtime storage. **Tests:** `test_native_publish.py`, `test_native_broker.py` covering new research outputs arriving during slow remote sync, crash-after-push-before-ack, and captured-SHA isolation. Publish cadence is not reduced, and no archive or receipt is dropped.

## 13. Configuration and Real Rollback Boundary

1. Root `config/*.toml` files lie inside `settings.source_identity`. Modifying a flag in `native.toml` changes `source_hash` and invalidates current controller acceptance. Toggling a flag at runtime is not an instant, zero-cost rollback.
2. Actual runtime sequence: once broker readiness turns false, new dispatch halts. After re-acceptance, dispatching a `READY` payload stamped with an old hash fails with `Framework source changed before dispatch`; queued items do not all flip to `FAILED` instantaneously the moment the config file is written. Although `tasks.node` supports framework-refresh successors, transitions are never run unplanned on the assumption that refresh will self-heal everything.
3. Source changes can also cause `validate_result` to treat completed-but-unapplied results as stale. First apply and persist all pending results under the old source, and inventory old-source queued tasks. Complete candidates frozen under the legacy engine that await audit or holdout before switching engines. Never delete locks, wipe queues, or copy legacy audits onto new candidates during transition.
4. In an emergency, the existing maintenance/admission pause path blocks new task launches, which does not prove running jobs are terminal. Source or flag rollback applies only at a safe point after all active and ambiguous jobs have reconciled. A user's `STOP` file is never removed automatically.
5. Disabling a runtime flag selects the serial/legacy code path inside the compatible new binary. Opening a slot-migrated DB with an older binary is not a valid rollback. Restoring a stale backup that erases newer records is forbidden; if downgrade is required, use a record-preserving transformation path.
6. Every change to source, workflow, profile, hook, or config identity requires running `finalize` and fresh real native acceptance. Updating documentation files that do not alter `source_hash` or engine hash must not trigger unnecessary re-acceptance.
7. A `native.toml` flag alters **`source_hash`**; do not generalize that every operational flag automatically alters **`candidate_id`**. `Candidate.freeze`'s input set is distinct. Any flag or implementation version affecting compute safety or qualification identity must be explicitly bound; whenever that binding yields a new candidate identity, full frozen-transition rules apply.

The only new settings proposed initially are `llm_parallelism` (default `1`, set to `2` post-acceptance) and `developer_static_retry` (default `false`, set to `true` post-acceptance). These names are design proposals and must not be assumed supported by today's config; type and bounds checks are added alongside them. No `P4B`, `inline_static_repair`, or `prepare_features` flags are added. A P4A flag may be added only after the §9 eligibility scope and implementation acceptance pass, defaulting to off with unsupported sources falling back to the legacy path. Keys for P2/P3/P6/P7 are added only if and when those items are selected and accepted; concurrency width and cache safety are never moved into unhashed side-channel stores.

Existing `runtime.max_active=1`, `max_pending_hypotheses=2`, `worker_memory_max_gb=12`, and `worker_memory_swap_max_gb=0` limits remain intact in the initial release. Modifying `native.toml` definitively changes `source_hash` and requires fresh controller acceptance. Legacy `READY` tasks do not fail en masse when the flag is written; readiness halts dispatch, and stale-source rejection triggers only if an old payload is dispatched after re-acceptance. Emergency pause and identity-changing rollback are distinct procedures.

## 14. Equivalence, Testing, and Safe Rollout

### 14.1 Minimum Verification Matrix

| Area | Mandatory Evidence |
|---|---|
| Prompt / memory | Canonical packet fields and full content scope preserved for every child; Unicode chunking/ACK tests pass. Hash equality alone is not presented as proof that the model utilized every field. |
| Independence | Paired idea/critique/audit children never see peer responses prior to initial submission; shared audit `candidate_id` preserved. |
| Data | Identical rows, ordering, dtypes, categories, and null masks across miss/hit/fallback; source modifications invalidate cache. |
| Compute | Equivalent outputs across all variants, all cuts, research boundaries, and dependency interventions; tolerances never relaxed. |
| Outcomes | Identical trades/weights, costs/funding, returns/risk, research screen, and candidate selection; expected metadata version deltas isolated. |
| Records | Retries and crashes never drop partial results; task, attempt, round, `H`/`RC`, and ledger/trial apply exactly once. |
| Holdout | Zero new holdout openings for benchmarking; existing access and exposure counters untouched. Boundary/caching tests use synthetic fixtures or already-authorized records. |
| Resources | Same 2 vCPU / 16 GB host; worker memory cap and disk budget respected. Mean RSS never masks peak spikes. |
| Timing | `READY` queue wait, true agent await, CPU/I/O service time, and end-to-end duration separated; concurrent intervals never double-counted. |

### 14.2 Test and Measurement Execution

1. Run existing relevant test suites plus concrete new fault scenarios for each work package. Adding this document does not imply application tests were executed.
2. Run the change-impact regression suite prior to merge and the project's mandatory test gate prior to deployment, without stalling delivery on optional repetitions.
3. Select representative light and heavy open-region replays: small flows like `H-0027` and heavy 30-variant flows like `H-0037`/`H-0038`. Freeze source/spec/data/engine/cost identities. When comparing new results against older versions, confirm deltas do not originate from strategy changes.
4. Differential replays write to an isolated temporary scientific output area; canonical ledger, results, trials, and holdout exposure counters remain untouched. If duplicating raw data exceeds available disk budget, read verified read-only source data with an isolated output directory.
5. Run legacy and new paths sequentially within identical worker limits. Report cold and warm cache states separately without flushing global OS page caches or disrupting other VM services. Include helper/engine verification replay cost in total transition cost; do not impose a permanent two-full-replay tax on every unique new strategy in production.
6. Verify native batching first with terminal/restart fixtures, then with a bounded live acceptance run on the existing registered controller. Because model prose is stochastic, byte-identical prose is not expected; inputs, model policy, independence, and all quality gates are preserved. Quality equivalence is not asserted as a mathematical guarantee over unbounded future tasks.
7. Enable a feature only with measured gain and complete acceptance evidence. Without demonstrated gain, keep it disabled rather than requesting lower quality or a larger VM.

### 14.3 Deployment and Rollback

1. Record current controller/worker/queue status and verified source identity first. Run `scripts/native_doctor.py` with System B's verified Python using `-E -S -B`, followed by existing status/preflight checks. These commands were not executed on the live VM while authoring this document.
2. Preserve any active `STOP` record. Never perform schema/workflow upgrades, lock deletions, manual registry edits, or forced refreshes while active or terminal-ambiguous attempts exist. Transition to a safe point through existing maintenance flow. A safe point requires more than zero running processes: frozen candidates measured under the legacy engine, partial measurements, active recoveries, and pending audits/holdouts must reach definite dispositions under the legacy engine prior to cutover. In the initial release, pause new-round admission cleanly and finish in-flight work under the legacy version; engine migration waits while unresolved work remains. The current product bundle is not an execution archive capable of re-running legacy engine code/environments, and no workaround assumes such capability. Ambiguous candidates are never forced through by re-measuring or copying past approvals.
   Ready tasks bearing legacy source/workflow hashes and unapplied results are also inventoried before transition. Apply and persist pending results under the current version; if repacking is required, preserve original tasks/outputs and create explicit successors with full context. Never wipe queues or campaigns.
3. Capture consistent SQLite backups via the SQLite backup API / checkpoint; never copy `.sqlite3` files raw while WAL is active. Snapshot campaign state, inbox/outbox, receipts, and publish journal consistently together. Never delete archives to free space for backups.
4. Migrations must be additive, idempotent, and transactional. Slot-index migrations execute only when zero active jobs exist. Never renumber old tasks or mutate immutable payloads.
5. Refresh source/workflow/profile/hook hashes via existing `finalize` and real native acceptance. Never fabricate an acceptance receipt without observing execution of the new workflow.
6. Enable one capability at a time; observe correctness, memory, restart behavior, and timing before enabling the next. Never run heavy differential replays concurrently with a live heavy worker. Apply identical safe-transition rules before changing any config or feature flag included in source or candidate identity (`settings.source_identity` hashes root config TOMLs).
7. On incident, halt admission of new accelerated work; once active jobs reconcile and an identity-safe point is reached, disable the fast-path flag, preserve all evidence, and continue legacy behavior from the compatible new code. Rolling the database back to an older backup and discarding newer records is forbidden. If reverting to an older binary is required, a record-preserving reverse migration is mandatory; stay in compatible serial mode until verified.
8. Engine changes may alter `candidate_id`. Legacy audit/holdout passes are never copied onto a new identity. Prior sealed products retain their historical evidence under their original engine ID while new candidates traverse the full standard acceptance path.

### 14.4 Mandatory Concrete Scenarios to Close in This Revision

- P1: Reversed child completion order, lease expiry prior to DB acceptance, non-re-execution of an accepted sibling, crashes between child receipt / join / final batch receipt, ambiguous pending dispatch, and `STOP` races.
- P1: Open batch with zero active children blocking `finalize`, maintenance, controller bind, supervisor refresh, and startup restart; unified lock acquisition order.
- P5: Progression to winning successor tip after one and two rejections; single leakcheck using tip task/source identity; repair budget never resetting via new task names.
- P6: Group-scoped full feedback delivery; prevention of infinite revision churn; reservation release across `NO_CANDIDATE`/duplicate/failure; `registering` `H` counted as a single capacity unit.
- P2/P3: Exact dtype/null/category/order/duplicate parity; strategy in-place mutation isolated from other calls; open/locked and cut/intervention isolation.
- P4A: Eligible vs. ineligible source separation; identical remaining full checks and freeze order; failure lifecycle and source/data invalidation; crash/recovery; confirmation that P4B weight sharing is absent.
- P4C: Same two fresh workers and two full checks; backtest blocked if initial check fails; intermediate `STOP`/source/identity gates never skipped.

These scenarios constitute development acceptance for future implementation; passing existing tests does not mark them implemented. Each new feature maintains separate evidence records for narrow unit/fault tests, existing regressions, and real native acceptance where applicable. Neither native capability gates nor scientific quality gates are bypassed via a checklist tick.

## 15. Delivery and Definition of Done

Every implementation PR must document the targeted bottleneck, modified files and functions, preserved invariants, identity/schema transitions, real test results, before/after latency and peak memory under the same resource budget, recovery behavior, and rollback procedure. Unmeasured fields stay explicitly unmeasured. Design proposals, synthetic counterexamples, existing regression results, and live acceptance results are labeled distinctly.

| Package | Definition of Done |
|---|---|
| P0A | Reproducible report for the target window; reconciled 41/42 scope explanation or explicit `unknown`; occupancy vs. CPU separation |
| P1 | Normal closure via final batch receipt plus interruption recovery; verified real pair overlap; deterministic apply order; all busy readers updated; zero record loss; no extra idle API |
| P5 | Measurement triggered from the winning bounded-chain tip; full source/error context; existing budgets and scientific review boundary preserved |
| P4A | Explicit supported scope and low-cost eligibility check; identical full checks/freeze/lifecycle; legacy two-check fallback for unsupported sources; measured net savings |
| P4C | Measured inter-stage wait reduction while preserving check count and worker isolation |
| P2 / narrow P3 | Full data and outcome equivalence on supported transforms with net savings inside existing resource limits |
| P6 | Scientific opening evidence satisfying the user's quality mandate in addition to technical reservation/feedback acceptance; closed until then |
| P7 | Empirically measured publish bottleneck plus verified crash/push/ack recovery; skipped otherwise |

Unconditional P4A, P4B, and arbitrary `prepare` sharing are not on the completion checklist for this release. Conditional P4A additionally requires §9 acceptance; its outcome does not delay P1 or P5. More agents or more drafts alone do not count as throughput gains. A verified speedup percentage may be added to this document only after real before/after measurement.

## 16. Delivering the Plan to the Repository and Operational References

Two distinct safeguards apply: `publish.py` requires remote `HEAD` to be an ancestor of local `HEAD`, and `_pending_scope(remote, HEAD)` requires every pending commit to touch only the evidence allowlist—which excludes `docs/`. Accordingly:

### Preferred Remote Merge + Fast-Forward

1. Open a safe window through the VM's authorized maintenance / Git-writer coordination. Merging documentation with zero code changes does not require re-measuring frozen candidates, but prevents concurrent Git commits from racing.
2. Prior to merge, push all pending VM evidence commits to remote via the normal publisher. Verify local/remote `HEAD` alignment and clean commit scope without deleting or force-stashing unrelated user files.
3. Pause publisher Git operations in a controlled manner while preserving any active `STOP` state. Merge the PR normally on the remote.
4. Fetch the new remote commit on the VM and advance via **fast-forward only**. Verify local/remote equality and a clean working tree, then resume the publisher.
5. If a local commit occurred in the interim, never reset or force-push; perform explicit history-preserving reconciliation. Never leave unknown history for the publisher before resolving the conflict.

### Local Merge Alternative

If the PR is merged or cherry-picked locally on the VM, the commit containing `docs/` must be pushed to remote via a reviewed manual push under maintenance scope. `_pending_scope` cannot auto-publish docs commits on its own. Once the manual push completes, verify local/remote equality and then resume the evidence publisher.

Expanding `_allowed` to include `docs/` is not the right solution here. Having a PR branch descend from an older common ancestor is not itself an error. To avoid pushing unreconciled external commits onto the live branch, the revised plan stays on the same separate docs PR, and native acceptance is never recorded as having run.

### Reference Map

- [Active operating contract](../AGENTS.md), [operations specification](14-antigravity-otonom-isletim.md), [remote VM connection and monitoring](15-uzaktan-vm-baglanti-ve-takip.md).
- [Queue](../lab/native/queue.py), [broker](../lab/native/broker.py), [controller](../lab/native/controller.py), [bootstrap](../lab/native/bootstrap.py), [startup](../lab/native/startup.py), [maintenance](../lab/native/maintenance.py), [hook](../scripts/native_hook.py), [native workflow](../workflows/native_task.py).
- [Planner](../lab/native/planner.py), [apply](../lab/native/apply.py), [tasks](../lab/native/tasks.py), [context](../lab/native/context.py), [worker/process management](../lab/native/processes.py), [source identity](../lab/native/settings.py).
- [Runner](../lab/harness/runner.py), [leak checks](../lab/harness/leak.py), [candidate identity](../lab/harness/candidate.py), [trusted worker/Guard](../lab/native/worker.py), [holdout](../lab/harness/holdout.py), [gate](../lab/gate.py), [policy](../lab/policy.py).
- [Data loader](../lab/data/load.py), [spool](../lab/data/spool.py), [bar cache](../lab/harness/bar_cache.py), [publisher](../lab/native/publish.py).
- [Evidence, test commands, and independent critique closures](17-analiz-hizlandirma-kanit-ve-elestiri.md).
- [Google Antigravity Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows): parallel error/cancellation semantics, isolated agent contexts, and live native execution. The installed VM's builtin skill and schema remain authoritative.
- [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html): `memory.max`, `memory.stat`, `file`/`file_mapped`, and OOM boundaries.
- [Generalization in Adaptive Data Analysis and Holdout Reuse](https://arxiv.org/abs/1506.02629): statistical limits of adaptive test reuse. Citing this source does not mean we alter the active system's methodology.

Relative links point to repository files; the pinned review SHA is given at the top. Proposed new helper, API, table, and config names represent development proposals and must not be invoked as if already present in the codebase. Runtime code, research records, and live branches are unchanged by this documentation deliverable.
