# Analysis Acceleration Plan — Evidence and Independent Critique Record

**Date:** December 3, 2026 (Europe/Istanbul)  
**Related plan:** [Development Plan v3](16-analiz-hizlandirma-gelistirme-plani.md)  
**Source revision:** [f7157b7f42cd3993ba3ecf67f291fd1e94653300](https://github.com/ozncv2/algoritmic_hyblock/tree/f7157b7f42cd3993ba3ecf67f291fd1e94653300)  
**V3 re-verification:** [03bbe077928292a195b669bb5a84f874ff32739d](https://github.com/ozncv2/algoritmic_hyblock/tree/03bbe077928292a195b669bb5a84f874ff32739d); all 185 files in the manifest remain unchanged.  
**Scope:** Source inspection, existing contract regressions, synthetic counterexamples, and adversarial peer review of the engineering design. V3 corrections and two new probes are documented in §10. This record is not a new optimization implementation, live native App acceptance, or VM speed benchmark.

## 1. Conclusions and Evidence Classes

In V2, collapsing the general two `_checks` invocations into one and sharing arbitrary strategy computations were excluded from initial production scope. Three design areas were reviewed by three independent critics. Following a V3 review triggered by user critique, we confirmed that an additional external final/idle requirement is unnecessary for normal P1 execution and removed it. P4A was reinstated as a conditional development item with an explicitly bounded eligibility scope that routes unsupported sources to the legacy path. Prior counterexamples neither impose a blanket ban on all P4A options nor assert historical quality degradation. V2 findings and test results are preserved as historical evidence; current decisions reside in §10 and Plan v3.

| Evidence Class | What Was Actually Executed |
|---|---|
| Source verification | Local byte contents of all 185 source/config/workflow/skill/test files were compared against pinned Git tree blob IDs; zero missing or mismatched files |
| Existing regressions | Across 12 test modules: **397 passed**, 0 failed, 0 error, 0 skipped; 57.61 seconds |
| Compute counterexample | 8 separate processes using real validators; all four top-level proof assertions passed; independent reruns reproduced identical results |
| Lease counterexample | Reproduced post-lease rejection of a durable-but-unaccepted result using real `NativeQueue` functions |
| User/VM report | The 32.65-hour durations, 42 workers, and 12 GiB/OOM data were supplied by the user; no independent VM observation was conducted here |
| Pending live acceptance | Real join/error isolation/interruption recovery under P1's existing receipt model; VM resource and speed measurements |
| Conditional development | P4A supported scope/eligibility and preservation of remaining checks/freeze/lifecycle acceptance; not yet implemented |
| Out of production scope | Unconditional P4A, P4B weight sharing, arbitrary `prepare` API; additional P6 admission until its scientific opening gate is resolved |

**Passing 397 tests does not mean that unwritten batch/cache/repair implementations have passed.** These tests exercise the existing behaviors on which the plan relies. Counterexamples refute invalid technical justifications; they are not universal correctness proofs for all future strategies or new implementations.

## 2. Environment and Source Integrity

Tests were executed in an isolated Linux review environment using Python 3.13.5. Dependencies matched the pins in the repository's `requirements-native-dev.txt` and `requirements-native.txt`: NumPy 2.5.5, pandas 3.1.1, pyarrow 26.0.1, pydantic 2.14.4, and pytest 9.2.0. Third-party pytest plugin autoloading was disabled in the test runner. This environment is not the user's VM itself; the VM's Python patch version, App version, cgroup configuration, or two-vCPU performance cannot be treated as observed.

Hash verification was performed after filling in missing files in the source snapshot. On the initial attempt, a launcher test failed to locate a dependency because child processes invoked with `-E` ignore `PYTHONPATH`; this was resolved by building an isolated venv without modifying source code. The final JUnit report below represents the complete, passing final run; the failed preliminary run is neither interpreted as a performance gain nor as a runtime bug.

- [Pinned source manifest](validation/analysis_speed_plan/source_manifest.json): Git blob SHA, SHA-256, and byte count.
- [Test summary](validation/analysis_speed_plan/baseline_test_summary.json): per-module counts and coverage.
- [Raw JUnit output](validation/analysis_speed_plan/baseline_tests.xml): individual record of all 397 tests.

This deliverable modifies only the plan, validation scripts, and evidence files under `docs/`. Research/ledger/holdout data and application/config/workflow source files remain untouched. Documentation files are outside the current `source_identity`/engine hash scope; this boundary does not imply that the publisher can automatically push docs commits.

## 3. Existing Regressions Executed

| Test Module | Protected Contract Area |
|---|---|
| `test_harness_leak.py` | Static rules and prefix/truncation checks |
| `test_native_queue.py` | Attempt, lease, terminal state, result acceptance, and queue identity |
| `test_native_broker.py` | Dispatch, collection, recovery, and native transport boundaries |
| `test_native_pipeline.py` | Stage progression and exactly-once application |
| `test_native_worker.py` | Trusted execution and Hyblock checks |
| `test_native_publish.py` | Git ancestry, allowed scope, and publish recovery |
| `test_native_workflow.py` | Workflow identity, full context, and result/receipt handling |
| `test_native_hook.py` | Controller and worker tool/access boundaries |
| `test_native_maintenance.py` | Maintenance ownership and busy boundary |
| `test_native_controller.py` | Real acceptance/source identity and controller registration |
| `test_native_startup.py` | Startup/supervisor flow |
| `test_candidate.py` | Frozen candidate bound to data/code/runtime identity |

Once new P1/P5/P2 code is implemented, the fault scenarios specified in the plan must also be implemented and the relevant regressions must pass again. Today's results do not substitute for those future tests.

## 4. Compute Counterexample: Prefix Consistency Is Not Determinism

Tool: [compute_proof.py](validation/analysis_speed_plan/compute_proof.py).  
Raw output: [compute_proof_result.json](validation/analysis_speed_plan/compute_proof_result.json).

Real repository functions were used throughout: `static_check`, `preload`, `StrategyGuard`, `_import_strategy`, `_runtime_check`, `hyblock_requirements`, `check_hyblock_dependency`, and `truncation_check`. No validators were stubbed out. That `StrategyGuard` blocks file opens was independently verified via a separate negative control.

The fixture used 100 synthetic hourly bars and columns matching the real `hb_liquidation` schema: `long_liquidation`/`short_liquidation`/`count`/`exchange`/`variant`. Dtypes and the identity `available_ts = ts + availability_ms` were validated against the real schema object. Two variants and all five configured cuts (`0.2`, `0.35`, `0.5`, `0.65`, `0.8`) were preserved. The external test harness selected two valid initial RNG states via seeds `0` and `1`; strategy source code was identical across both processes.

| Experiment | Observed Result | What It Proves |
|---|---|---|
| Deterministic causal control | All tested checks pass in both processes; weights hash is identical | Baseline reference behavior of the experiment |
| Random sign chosen once at import time | All tested checks pass in both processes; weights hashes differ | Prefix checks and `StrategyGuard` do not prove cross-process determinism |
| Random causal vs. lookahead branch at import time | Identical source passes in one process; in the other, `weights differ` on all five cuts across both variants | Passing the first independent check does not guarantee the second check will pass |
| Positive control calling RNG on every invocation | Rejected on all five cuts across both variants in both processes | Existing checks genuinely catch some forms of stochastic behavior |

Assertions explicitly verify identical source hashes per test pair, fixture schema conformance, and all five claimed cut failures. The final script was independently re-executed by a separate critic; results across all eight processes matched the published JSON bit-for-bit except for `created_utc`.

**Scope boundary:** The data loader, candidate freeze, and full simulate/ledger/holdout lifecycle were not executed. This is a narrow counterexample refuting an unsound premise. It does not imply that real strategies rely on randomness or that historical results are invalid. Likewise, universal equivalence across arbitrary sources cannot be claimed from this result. At the same time, neither of the two existing checks catches a fixed random sign; differing pass/fail outcomes across processes do not by themselves prove quality loss in real simulations. V3 clarifies this boundary and keeps P4A development open for eligible sources (§10).

The initial fixture included a `value` column not present in the real data schema. Independent review caught this; the final fixture was replaced with real columns and availability semantics and re-executed. This correction does not turn the proof into a full real-loader test; the scope limitation remains.

## 5. Lease Counterexample: File Durability Is Not Result Acceptance

Tool: [lease_race_probe.py](validation/analysis_speed_plan/lease_race_probe.py).  
Raw output: [lease_race_result.json](validation/analysis_speed_plan/lease_race_result.json).

A temporary synthetic queue was constructed using the real `NativeQueue`:

1. Claimed at timestamp `1000` with lease expiry at `1010`.
2. At timestamp `1002`, result and receipt files are durable on disk, but not yet submitted to the DB.
3. At timestamp `1011`, `reap_expired` marks the attempt `invalidated`.
4. Even though `completed` terminal status is confirmed, `submit_result` raises `StaleAttemptError`.
5. Raw result/receipt files remain preserved on disk.

The receipt metadata here is explicitly a unit fixture, not evidence of live native execution. The probe tests the queue contract used by the broker rather than the broker's full runtime lifecycle.

**Plan correction:** The non-recomputation guarantee applies only to a sibling whose identity has been verified and accepted in the DB. Output that exists only on disk and has been invalidated by lease expiry is preserved in history and may require existing bounded retry. P1 does not silently expand late-result acceptance authority. Performance accounting includes these retries.

## 6. Design and Independent Review Structure

| Design Area | Design Authoring Track | Independent Critic | Outcome |
|---|---|---|---|
| P1 batch/native lifecycle | `batch_design_v2` | `batch_redteam_v2` | Lease, canonical ordering, locking, and child-context findings addressed; closed at plan level |
| P2/P3/P4 compute safety | `compute_proof_v2` | `harness_review` | Counterexample independently reproduced; fixture/assertion/memory details closed |
| P0/P5/P6/rollout/publish | `operations_design_v2` | `orchestration_review` | Retry chain, capacity/feedback, and non-existent legacy engine archive assumptions corrected; closed at plan level |

Primary integration also audited cross-work-package consistency across ordering, identity, acceptance, and scope. Critics re-read their respective sections of the main plan after revisions. These track names represent an audit trail of review passes, not human sign-off or production authorization.

### Findings and How They Were Closed

| Finding | Final Decision / Location in Main Plan |
|---|---|
| Full legacy+new replay per unique strategy can erase speed gains | Removed general `prepare` API and mandatory per-candidate double replay; §8 |
| `StrategyGuard` + five prefix cuts do not prove general purity | Counterexample stands; in V3 P4A returned to conditional supported scope while P4B stays closed; Plan §9 and this record §10 |
| 45.4% could be misread as a guaranteed speedup | Re-labeled as worker service share; unmatched 18/16 cohort made explicit; §2–3 |
| 41 phase runs vs. 42 worker launches diverge | Marked `unknown` until resolved from raw logs; no fabricated retry explanation; §2, §5 |
| Existing timestamps are not true CPU/model durations | Separated occupancy/proxy/unknown; split P0A/P0B; §5 |
| V2 added an extra external final/idle requirement onto normal receipts | V3 fix: existing normal trust model does not require it; final batch receipt suffices, while missing/unknown failures stay in recovery; Plan §6 |
| Cancellation could be swallowed as a routine error | Cancellation is re-raised across inner/outer layers; an exception is not terminal proof; §6 |
| Startup/supervisor busy readers could be missed | Enumerated full reader set including bootstrap `runtime_status`, startup restart, and refresh; §6 |
| Lease expiry with on-disk output can trigger retries | Verified via real queue probe; distinguished accepted vs. durable, preserved raw records; §6 |
| A single writer does not guarantee canonical order | Apply bound to manifest ordinal and predecessor member disposition; §6 |
| File gates could be mistaken for SQL transactions | Separated file gates under binding/dispatch ownership from SQLite reservation; §6 |
| Shared global args/CWD across children | Explicit immutable child parameters and isolated paths; §6 |
| Even when P5 creates a new key, planner may stall on root `DONE` | Bounded successor tip resolver; leakcheck launched with winning tip's task/source; §10 |
| Broad environment maintenance classification assumed to exist | Initial P5 scoped strictly to apply-stage mechanical rejections; OOM special path separated from general errors; §10 |
| Cache mmap mistakenly treated as outside `memory.max` | Full cgroup budget including file cache; pre-allocation gate; OOM is never fallback control flow; §7–8 |
| Continuous feedback could endlessly restart all critiques | Single revision barrier, complete feedback to subsequent group, no unbounded invalidation; §11 |
| Passing a feedback file reference is not delivery to a tool-less worker | Full object embedded in actual payload, group-scoped delivery, admission waits on overflow; §11 |
| Reservations could leak on no-candidate/duplicate/crash paths | `reserved`/`registering`/`consumed`/`released`; single H/single capacity via `candidate_intent`; §11 |
| Quality requirement risked narrowing to operational checks | Narrowing removed; extra P6 admission remains disabled until its scientific opening condition is met; §1, §4, §11, §15 |
| Feature flag treated as instant, zero-cost rollback | Explicit `source_hash`/readiness/`READY` successor and safe-point transition rules; §13–14 |
| Current product bundle assumed able to execute legacy engines | Removed claim; frozen/partial/recovery/audit/holdout work completes on the legacy engine; §14 |
| Docs PR assumed to auto-push via publisher | Evidence flush → Git writer coordination → remote merge/FF-only or reviewed manual push; §16 |
| DB growth described as re-parsing full history every tick | Removed false claim; preserved active-state filtering; no DB redesign added |
| Wrong function name `context.py::hypothesis` in file map | Corrected to `tasks.py::hypothesis_context` and `context.py::focus/render_task_turns`; §10 |

## 7. Open Production Gates

These are neither hidden plan defects nor tests falsely claimed to have passed during prior review. They specify the evidence required before each implementation stage may be enabled:

- **P1:** Must pass integration testing on the real App covering live join/final batch receipt, sibling fault isolation, and interruption/recovery; normal batches do not require an operator or an extra external idle API. Missing/unknown terminal states remain handled by existing recovery.
- **P4A:** Must verify the supported deterministic source scope and low-cost eligibility check, preservation of all remaining checks/freeze/lifecycle behavior, and fallback to the legacy path for unsupported sources. Neither a blanket purity claim nor deleting a single RNG line satisfies this gate.
- **P2 / narrow P3:** Requires verified net wall-time reduction on real data paths and proactive memory acceptance within the existing 12 GiB limit. No speedup multiplier has been measured yet.
- **P6:** The scientific quality condition for additional adaptive research/test admission has not been met. Existing warning-only policy will not be silently altered; extra admission remains closed.
- **P7:** Network publishing must be empirically shown to be a material critical-path bottleneck; shared idle percentage alone is insufficient proof.

The initial plan's implication that "executing all work packages guarantees speedup" does not apply to this revision. Scope is restricted to work items shown to be safe by evidence, governed by explicit opening gates.

## 8. Reproduction

These commands are not instructions to launch heavy workloads alongside active research on the production VM. Execute them in a review checkout using the appropriate Python version and pinned repository dependencies. Evidence outputs write to a separate `review-results` directory and never touch canonical research, ledger, or test exposure storage.

~~~bash
python -m pip install -r requirements-native-dev.txt
python -m pytest \
  tests/test_harness_leak.py tests/test_native_queue.py \
  tests/test_native_broker.py tests/test_native_pipeline.py \
  tests/test_native_worker.py tests/test_native_publish.py \
  tests/test_native_workflow.py tests/test_native_hook.py \
  tests/test_native_maintenance.py tests/test_native_controller.py \
  tests/test_native_startup.py tests/test_candidate.py \
  --junitxml=review-results/baseline_tests.xml

python docs/validation/analysis_speed_plan/compute_proof.py \
  --repo . \
  --reviewed-sha f7157b7f42cd3993ba3ecf67f291fd1e94653300 \
  --output review-results/compute_proof_result.json

python docs/validation/analysis_speed_plan/lease_race_probe.py \
  > review-results/lease_race_result.json
~~~

In these scripts, `--reviewed-sha` is a metadata label and does not validate the checkout on its own. Source integrity is verified separately via `source_manifest.json`. Results must be re-recorded whenever commits or dependency versions change. Seeds are never injected into production strategies; they serve solely to reproduce the counterexample.

## 9. Relationship to the Initial Plan

The [initial plan commit](https://github.com/ozncv2/algoritmic_hyblock/commit/6189bfb7e6665bf468dd356b6775104609a8411b) is preserved in Git history. This revision corrects the initial plan's scope and rationale without deleting prior research or user preferences. Neither completed implementation, live native acceptance, nor any achieved speedup is claimed as an outcome of this documentation PR.


## 10. V3 — Re-testing Pragmatic Critique and Corrections

Three independent tracks re-examined P1 receipt authority, the P4A/RNG claim, and the speedup arithmetic. The primary track re-verified source readings and re-executed two new probes. New results are recorded below; the prior 397 tests are not represented as having been re-run in this pass. No runtime application code was modified.

### 10.1 P1: External Final/Idle Requirement Removed from the Normal Path

Code references: `native_task.py:361–390`, `broker.py:112–139`, `queue.py:345–368`. Today's workflow writes result and receipt before running log/lock cleanup. The broker can verify receipt/result identities and hashes to mark the attempt inactive without separately querying an external workflow return or idle API. Consequently, the stronger external closure requirement added to P1 in V2 was unnecessary to uphold the existing quality and safety model.

- [receipt_authority_probe.py](validation/analysis_speed_plan/receipt_authority_probe.py)
- [receipt_authority_result.json](validation/analysis_speed_plan/receipt_authority_result.json)

The probe runs the real, unmodified workflow and real `NativeQueue`. Model responses and native log callbacks are synthetic fixtures; this is neither the full broker loop nor live App execution. While inside the workflow's completion log hook, the receipt already exists and `running.lock` is still present, yet `confirm_terminal` transitions the attempt to inactive and `submit_result` moves the task to `RESULT_READY`. The lock is cleaned up after outer return. All assertions passed; the primary track independently re-ran and confirmed the same probe.

**Corrected contract:** Each child persists its result immediately and completes its cleanup prior to the join. After real terminal states and all identities/hashes are verified, the final atomic batch receipt is written; no subsequent native await or state mutation occurs. The broker closes normal batches using this receipt. Returning an exception envelope does not prove a native child has terminated. Existing recovery and slot reservation remain intact for missing receipts, unknown children, timeouts/cancellations, or pending deliveries. This distinction does not rely on any claimed 154/155 success ratio or polling interval; those figures were not independently measured here.

### 10.2 P4A: No Permanent Ban; No Three-Line Universal Determinism Guarantee Either

The user's objection to the fixed-random-sign example is well-founded: both existing checks also pass that example. That single example does not foreclose all P4A designs. Likewise, the causal/lookahead branch counterexample demonstrates only the absence of universal acceptance equivalence across arbitrary sources; verifying and simulating a causal branch properly is not a quality regression.

- [rng_policy_probe.py](validation/analysis_speed_plan/rng_policy_probe.py)
- [rng_policy_result.json](validation/analysis_speed_plan/rng_policy_result.json)

The new probe uses the same real-schema synthetic fixture and the real validator/`StrategyGuard` chain. `SAFE_IMPORTS` is narrowed exclusively within the probe process by removing the `numpy.random` entry. An additional AST scan separately reports explicit random names/imports/attribute accesses; this is not presented as a complete future `static_check` implementation. Validators are neither modified nor mocked.

| Case | Observation |
|---|---|
| Deterministic control | Both fresh processes pass; weights are identical |
| RNG via NumPy root import | Access persists even after deleting the `SAFE_IMPORTS` entry; both processes pass with differing weights |
| Constant draw via `pd.Series(...).sample(n=1)` | Explicit RNG scan passes cleanly; both processes pass with differing weights |
| Causal/lookahead branch via pandas `sample` | Identical source hash; one process passes, the other fails on all five cuts across both variants |

**4 assertions across 8 fresh processes passed; the primary track independently re-ran the script.** This demonstrates that the proposed narrow ban does not eliminate all stochastic behavior. It is not a full backtest/freeze/holdout test, nor evidence of production defects in existing strategies, nor proof that all P4A options are unsafe.

All 45 published strategy source files in the current tree (including product copies) were also inventoried via AST. Zero matches were found for known RNG, `sample`, wall-clock, or process-ID-dependent call patterns. While this supports defining a narrow practical eligibility scope, it does not prove the absence of indirect side effects or guarantee eligibility for future LLM-generated sources. File/blob IDs and scan boundaries are documented in [v3_review_summary.json](validation/analysis_speed_plan/v3_review_summary.json).

**Revised plan:** For P4A, the supported deterministic source/helper scope, low-cost eligibility check, source/spec/data/engine/policy identity binding, remaining `_checks(freeze_candidate=True)`, and check→simulation order are all preserved. All five cuts, all variants, dependency interventions, audits, and holdout remain intact. Lifecycle/freeze/failure/recovery equivalence is verified during implementation acceptance. Unsupported sources remain on the two-check path; ideas are never discarded. Mandatory legacy+new full replay per new strategy is excluded; P4B weight sharing remains closed. The new eligibility routine has not yet been written or verified.

### 10.3 Speed Table: Targets Separated from Measurements

The figures `1%–2%`, `1.3x`, and `1.5–1.7x` cannot be derived from the aggregate VM figures on hand. Achieving `1.5x` on 32.65 hours requires 10.88 hours of net wall-time savings; `1.7x` requires 13.44 hours. Total leakcheck time is 4.35 hours; the 18 initial checks and 16 backtests do not form the same cohort, and work performed by failed initial checks remains necessary. A substantial share of worker execution already overlaps with LLM time. Consequently, the 45.37% worker-phase share does not translate into an equivalent end-to-end wall-time reduction. Bottlenecks may also shift after P1; these figures are neither declared impossible nor treated as expected outcomes prior to measurement.

P1 savings per pair equal `min(t1,t2) − batch overhead − pair wait cost`; P5 savings derive from actually eliminated rework; P4A savings derive from skipped redundant checks on eligible candidates along the critical path. Implementing P1/P5 does not block on pre-computing total aggregate speedup or completing P4A research.

### 10.4 Reproduction and Acceptance Boundary

~~~bash
python docs/validation/analysis_speed_plan/receipt_authority_probe.py \
  --repo . > review-results/receipt_authority_result.json

python docs/validation/analysis_speed_plan/rng_policy_probe.py \
  --repo . --output review-results/rng_policy_result.json
~~~

Create the `review-results` directory beforehand; Python and dependency pins match §2. Both probes operate in temporary fixture spaces and never write to canonical research, ledger, or holdout storage. No runtime optimization was implemented with V3 sources and no live speedup was measured. V2's unnecessary normal-closure hurdle has been removed, while unexecuted P4A acceptance is not represented as complete.

### 10.5 Cross-Review of the Final Text

| Track | Area Reviewed and Cross-Check | Closure |
|---|---|---|
| `receipt_reassessment` | All P1 sections/tables and probe scope; cross-read of P4A for unnecessary extra gates | Normal external idle requirement fully removed; unknown/recovery boundary consistent; no concrete plan-level blockers remain |
| `rng_reassessment` | P4A supported scope/flag/acceptance and counterexample claim boundaries; cross-read of P1 closure | Neither permanent ban nor three-line guarantee; unsupported sources fall back to legacy path; no concrete plan-level blockers remain |
| `speed_reassessment` | Speedup arithmetic, independent delivery ordering, P1/P4A and probe claims | Unmeasured speedup estimates are not presented as achieved results; no concrete plan-level blockers remain |

These closures represent neither human approval nor production acceptance. They record that the concrete issues identified by each reviewer in the final text have been resolved; they do not substitute for future implementation testing.
