# Antigravity Native Research System — Revised Plan

> **Current path:** For the default `execution_mode=controller`, follow [autonomous operation with a single controller](14-antigravity-otonom-isletim.md) and the root `ANTIGRAVITY_START.md`. The six separate App projects/conversations, fixed model-effort receipts, and per-project isolation steps in this document describe the legacy `lanes` architecture and do not apply to controller setup. The research, data, STOP, and System A/B independence requirements remain unchanged.

Date: 2026-11-30. Version: 2. Branch: `antigravity-native`.

This document supersedes the previous design based on the priorities set by the user on November 30, 2026. The deliverable scope is a plan; neither the native runtime nor the experiment configuration is implemented by this documentation change alone. The shared source inspection is based on commit `7fd7b1c728f358168453d492b5fc5058bdfacde8`, and the previous design commit is `c5a298a49186f9baa3332c7c875f62bc54ac68fe`.

## 1. Binding Objective

The system will continuously research, develop, and test trading strategies centered on the existing ~3-year Hyblock archive. The user's $5,000 USD investment in this dataset does not authorize additional expenditure: no new paid Hyblock data, subscriptions, or other paid datasets will be purchased. When needed, accessible free supplementary data may be researched and integrated.

The research campaign will have no total round or hypothesis cap. A strategy's failure means only that the specific candidate is closed. The system will move on to a new candidate, a different mechanism, feature family, or meaningful data combination. Whenever a profitable candidate is found, the system will produce a reproducible deliverable package, while the research queue remains open until stopped by the user.

The initial definition of success is that the same candidate delivers strictly positive net returns after realistic trading costs in each of the chronological train, validation, and test periods. Strong theoretical justification in the literature, a high Sharpe ratio, or strict statistical significance will not by themselves act as mandatory acceptance gates. Defects that invalidate a result — such as data leakage, miscalculation, incorrect order timing, and missing costs — remain hard blockers.

Prior architectural requirements are preserved: System B is independent of the legacy Fable/Astra + Opus system; all model work executes with Gemini models inside Antigravity; no Claude/Codex CLI, external model API, or custom agent is used. After initial setup, routine research stages require neither human approval nor manual message relaying.

## 2. Immutable Archive and Free Data Policy

The raw files of the Hyblock archive are kept immutable. Table, exchange, variant, column, and date coverage are fully recorded in the manifest; it is never assumed that all tables span the full three years. Derived features are versioned alongside the raw data. In every production strategy, at least one Hyblock input must play a genuine role in trading decisions; merely loading a file does not qualify as Hyblock usage. Non-Hyblock comparison strategies may be run for diagnostic purposes, but are never presented as target deliverables.

Free data source research arises from a concrete data need of a hypothesis or from an underexplored research direction within the archive. Free access status, terms of use, historical coverage, timestamp semantics, and revision behavior are verified. Any source requiring payment or failing access checks is skipped without halting overall research. Paid Hyblock access or future arrival of new Hyblock data is not a dependency of any standard stage.

A data task produces a source and schema manifest, a staging adapter, and a quality report. The adapter enters the deterministic data layer only after verification and native audit. Neither the original archive nor any prior data version is overwritten. Each new source receives a distinct `data_release_id`; prior results are never presented as having been produced on newer data. New catalog versions are created within the control layer; user-owned base configuration files are not freely modified at runtime.

External data is aligned strictly to the timestamp at which it was genuinely knowable at trade time. Final values of retroactively revised series are never treated as known in the past. Inputs with ambiguous availability timestamps are never granted assumed early access. Free data never silently replaces a missing Hyblock field; input provenance and transformations remain explicit.

Redundant computation is minimized: immutable data, bars, features, and identical candidate evaluations are cached by content hash. Inexpensive correctness and train checks run early; unjustified massive parameter sweeps are avoided. Data availability is verified from the actual manifest; a single missing column does not stall other viable research families.

## 3. Evaluation Mode: Historical Research on Existing Data

An explicit, versioned policy is defined for System B:

- `evaluation_mode = retrospective_archive`
- `gate_policy = practical_historical_v1`

These are proposed new implementation fields and are not claimed to be active in the existing codebase. Legacy prospective forward-exam rules are not silently turned off across the entire system; System A's operation remains unchanged.

The initial split schedule preserves the chronological ordering of the existing configuration:

| Split | Period in Current Configuration | Purpose |
|---|---|---|
| Train / research | 2023-11-01 – 2025-08-31 | Idea development, parameter selection, and retrospective internal walk-forward checks |
| Validation | 2025-09-01 – 2026-06-30 | Candidate selection and generalization diagnostics |
| Historical test | 2026-07-01 – 2026-11-15 | Third-period evaluation of the frozen candidate |

These are boundaries from the current configuration, not verified file coverage. Setup checks coverage against the archive manifest and locks a single `split_id`. Boundaries are never shifted after a failed run to make results appear profitable. Random train/test shuffling is prohibited. Model, transformation, and parameter fitting never uses future information; internal walk-forward checks remain strictly within the train split. Cross-boundary leakage from labels or carried positions is prevented; any required lookback warm-up comes solely from preceding data.

In this historical mode, a candidate is not required to have been authored prior to July 2026. The binding requirement is that the candidate's code, spec, and parameters — along with the data and policy identifiers — are frozen before the corresponding test is executed. The system does not wait for a new forward window or newly purchased Hyblock data. Only the deterministic test runner reads the historical test files; the strategy developer has no direct access to them.

The same historical test period may be reused across distinct new candidates. The independence limitation of doing so is never concealed: even pass/fail feedback from earlier tests can influence subsequent research. The report designation is therefore **"net-positive candidate across three historical periods"**; no claim is made of a fresh, untouched independent exam on each round or of proven live profitability. At the same time, this risk is not turned into a new academic veto blocking acceptance.

Every scientific evaluation is logged under `candidate_id + protocol_id + split_id + data_release_id`. Failed, canceled, and test-eliminated candidates remain in the ledger. A technical retry of an identical identity reuses the recorded result; any new rule or parameter change constitutes a new candidate and a new evaluation. Prior test exposure is not reset during a fork. Analysts receive controlled test-failure summaries and the total exposure count; iterative tuning of the same candidate against test curves is never dispatched as a task.

## 4. Practical Acceptance Profile

Success does not mean summing returns across the three periods into a single positive aggregate. Net returns calculated separately for train, validation, and test must each be individually positive. Not every month or every trade needs to be profitable.

| Metric | `practical_historical_v1` Behavior |
|---|---|
| Train net return | Strictly `> 0` mandatory after fees, funding, and slippage |
| Validation net return | Strictly `> 0` mandatory under the same cost model |
| Test net return | Strictly `> 0` mandatory on the same frozen candidate |
| Maximum drawdown | At most 25% in each split and across the combined monitoring series; initial risk preference for System B derived from the existing risk cap |
| Gross position size | At most 1x equity in initial evaluation; the engine's 100x upper limit is not adopted as a research default |
| Calculation and implementation correctness | Leakage, wrong cost/timing, invalid values, identity mismatch, and spec violation are hard blockers |
| Sharpe and cross-period ratios | Reported and used for ranking; never a standalone rejection reason |
| Trade/observation count, p-value, and multiple-testing adjustments | Uncertainty and robustness metadata; not hard pass thresholds |
| 1.5x cost, latency, and drop-best-month checks | Robustness warnings and ranking metadata; not standalone auto-rejection in the initial profile |
| Theoretical rationale and literature support | A concise, testable rationale is expected; rigorous theoretical proof is not mandatory |

The 25% drawdown limit and 1x gross exposure cap are initial design risk settings; they are not claimed to be optimal. Agents cannot alter them after observing results. A candidate that satisfies three positive splits along with these correctness and risk constraints will not be silently eliminated at a hidden second gate due to statistical power or stress warnings. All warnings remain visible in the deliverable report.

Low-sample runs where a p-value cannot be computed are never silently presented as passing statistics; they are explicitly labeled "uncomputable/insufficient sample." However, if core net return or risk metrics cannot be computed, the candidate cannot be considered profitable. Core metrics underlying an acceptance decision must be complete and reproducible.

The new `qualified_historical` outcome type explicitly designates System B's historical qualification and is never conflated with legacy forward-exam acceptance. A deliverable package contains the strategy code, spec, parameters, data dependencies, three-period metrics, equity/drawdown series, trade ledger, warnings, audit records, and reproduction command. For any candidate requiring a live Hyblock feed where no live stream is available, `historical_only` is recorded; no paid data is purchased. This plan does not initiate automated real-money trading.

## 5. Continuous Research and Learning from Failures

The global research service does not terminate after a finite `--tours N` or maximum cycle count. The ready task queue is fed continuously. Per-candidate revision and technical retry limits prevent resource waste; once exhausted, the system transitions to another candidate. Initially, the existing per-candidate caps of at most 10 spec revisions and 30 parameter combinations are retained, while the total hypothesis count remains uncapped.

`NO_CANDIDATE`, `NEEDS_EVIDENCE`, `killed`, `rejected`, or park states never halt the campaign. The reason for the outcome is recorded, and only that work item closes or waits. The scheduler opens the next mechanism, an underexplored Hyblock family, a new feature combination, or a free data task. "This strategy is not profitable" is never a terminal system response. When a strong candidate is discovered, its deliverable package is published and research continues for additional candidates.

Memory is not merely a long conversation summary. Tested hypotheses, specs, candidate code, data releases, failure causes, and fix evidence are stored together. An identical spec/candidate is never executed twice. Economic idea fingerprints are also compared; reopening the same idea under a new name or trivial numeric tweak does not count as sufficient novelty. Conversely, a single failed instance does not permanently ban an entire idea family; retrying requires a recorded substantive modification or new data/evidence rationale.

Whenever feasible, a regression check is added for technical bugs. Strategy workers do not freely modify the protected core or global test suite: a regression proposal is reviewed as a separate staging artifact and promoted into the deterministic test catalog. The same defective code cannot be accepted again without passing the known-bug check. Economic failures, by contrast, are recorded as scoped lessons rather than unit tests.

Legacy `kill_criteria` statements appearing in older skills, summaries, lessons, and specs — such as "kill if not statistically significant," "reject below N trades," or "wait for a new forward window" — cannot act as automatic vetoes under the new policy. Historical rationale is preserved, but active decisions are governed by `practical_historical_v1`. The synthesis agent cannot invent new strict statistical gates to roll back the user's practical profile.

Quota exhaustion or infrastructure outages are not treated as unprofitability. When shared quota is depleted, automatic backoff is applied instead of repeatedly waking models, while ready deterministic jobs continue where possible. If a data source is degraded, only tasks dependent on that source wait. While the application and account access are healthy, research operates as a 24/7 service. Model execution is not guaranteed when the host or Antigravity is powered off; startup and restart policies provide System B-specific automatic recovery. The user's STOP command always takes precedence.

## 6. Native Roles and Task Flow

Two model groups are preserved: Carbon High and Neon Extra. There are two standard conversations for analysis, one for development, and two for independent audit. When needed for free data research/adapter work, a separate standard Neon conversation is used, keeping its network and staging scope isolated from the strategy developer. None of these are custom agent definitions. Initial total concurrency is two model jobs and one heavy harness job; idle conversations make no LLM calls.

Each task executes in a fresh built-in `self` context via a fixed native Dynamic Workflow script. The parent runs with the default agent; the model is inherited via `inherit`. Neither parent conversation history nor `trajectory()` output is passed into the task. Two analyses on the same initial package do not see each other prior to initial submission. Once initial drafts are frozen, a brief critique and synthesis stage runs. The goal is not a lengthy theoretical treatise, but a clear experimental contract ready for development.

The analyst specifies the hypothesis, signal, availability timestamp, parameter family, cost assumptions, and risk conditions. The developer implements it in staging. Core tests and measurements execute in the deterministic kernel. Once the practical train/validation gate is passed, two audits run against the same candidate identity. Both reports are retained as separate artifacts, and a single combined domain audit decision is applied. Any clear, serious calculation, leakage, implementation, or data-integrity defect blocks promotion. Low sample size, weak theory, or low Sharpe cannot be inflated into a `major` finding to indirectly block the practical profile.

Following audit clearance, the same frozen candidate runs through the historical test. Code, spec, data, and policy identities are frozen prior to evaluation; any subsequent change invalidates prior metrics and approvals for the new candidate. Negative and diagnostic controls remain outside the promotion list. The control layer selects according to pre-registered candidate order and never opens a new optimization round seeking the highest test score.

The native App sidecar manages the task queue and dispatches tasks to registered default conversations via first-party `agentapi send-message`. The broker performs no model reasoning and never launches Claude/Codex, a router, an `agy -p` wrapper, or an external model API. Custom agent directories, plugin agents, and `define_subagent` are not used. Role instructions are versioned under `.agents/skills/`. Native product behavior was verified against official documentation dated November 29, 2026 in the initial design; model/effort inheritance, permissions, and real quota behavior pass acceptance testing on the target installation.

## 7. Separate Systems and Reliable Execution

System A and System B maintain completely separate clones, data copies, virtual environments, state, cache, logs, STOP flags, PIDs, and lock directories. System B publishes in a controlled manner exclusively to the `antigravity-native` branch. System A's new research and lessons are not imported into B, and no automatic `main` merge/pull is performed. Initial scientific history is preserved in two independent copies; new outputs are distinguished via `system_id + local_id`. Shared prior history is never double-counted as two new successes or two new trials.

Because the canonical clone contains the complete history, it never serves directly as a worker workspace. Each role receives a filtered task area. Actual file and terminal access boundaries are explicitly tested; a separate conversation or worktree alone is not treated as a security boundary. Protected test data and the other system's files remain unreadable to LLM workers. Model workers never modify official records directly; a single canonical writer applies results only after schema, path, task, lease, candidate, and hash verification.

Each task uses a persistent identity, and each attempt uses an isolated staging directory. If an interruption occurs after delivery but before apply, recovery proceeds without re-invoking the model. Duplicate delivery produces at most one scientific state effect. Lease expiration does not prove that a native job has finished; a conversation slot is never reused until terminal state is confirmed. When selecting ready jobs, the broker never allows a waiting candidate to stall the entire queue.

Applying state transitions between the SQLite task queue and the JSON/JSONL scientific records uses a journal and idempotent substeps. Existing JSONL and pending-spec recovery mechanisms are preserved. If a script, registered conversation, or model identity mismatches, the system never falls back to an unauthorized provider. Other valid jobs continue, and the concrete infrastructure blocker is reported transparently. Under no circumstances does the runtime mark an indeterminate or failed job as completed.

## 8. Required Implementation Changes

Achieving the new objective cannot be accomplished merely by lowering numeric thresholds in `gate.toml`. Legacy statistical and calendar rules live across multiple code paths.

| Area | Change Required in System B |
|---|---|
| `config/data.toml`, `lab/config.py`, data manifests | Explicit historical mode, fixed split, and data release version; versioned catalog for free supplementary data |
| `config/gate.toml`, `lab/gate.py` | Separation of mandatory practical constraints from diagnostic warnings and ranking metrics |
| `lab/harness/holdout.py` | Audit/test gates including `_check_selection()` and `_passes()` unified under the same practical policy |
| `lab/evidence.py`, `lab/cli.py`, holdout call sites | Separate System B's historical boundary validation from prospective forward-exam calendar checks; stop waiting on new Hyblock data or future windows |
| `lab/schemas.py`, candidate and result records | Policy/split/data identity, test exposure tracking, historical qualification, and authentic Gemini provenance |
| `lab/context.py`, memory and skill packages | Controlled learning summaries of prior rejected candidates; alignment of active statistical vetoes with the new policy |
| Native broker and state adapter | Open-ended campaign, per-candidate closure/waiting, ready-job scheduling, and continuation after deliverable publication |
| Native data skill and adapter area | Free source discovery, audited adapter intake, new data release versioning, and dependency-scoped waiting |
| Legacy `lab run/cycle`, provider runners, and launchers | Reject or redirect to explicit native entry points in System B without launching Claude/Codex; no provider fallback |

Rather than bypassing legacy rules with `evidence_protocol=None`, the protocol is explicitly versioned. Observation definitions, candidate priority, parameter families, and trial accounting are retained, while the role of statistical metrics in acceptance decisions is changed. Schema, state, and reporting changes for `qualified_historical` are implemented cohesively while leaving prior forward-exam records untouched.

## 9. Acceptance Criteria and Implementation Sequence

Native isolation, the task adapter, and disabling of legacy provider paths are implemented first. Next come archive mode, the practical gate, and full alignment of all audit/test paths with the new policy. Thereafter, the continuous scheduler, learning records, free data pipeline, and deliverable packaging are wired in. Finally, end-to-end acceptance runs against live native sessions.

Acceptance testing must specifically demonstrate the following behaviors: a candidate that is net positive across all three splits and satisfies risk/correctness constraints must not be rejected solely for a p-value or Sharpe warning; train profitability must not mask a negative test result. Buggy or look-ahead code must be rejected regardless of apparent profitability. After a candidate fails in test, another hypothesis must launch; `NO_CANDIDATE` or a single task waiting on data must not stop the service. Retrying the same candidate must not needlessly repeat model/harness execution. Adding free data must not alter prior data releases or System A. No step may use paid data, custom agents, Claude/Codex, or external model APIs.

Quota exhaustion, interruptions, duplicate deliveries, late workers, wrong branches, test-file access attempts, and post-audit candidate mutations are verified via negative tests. Native model/effort metadata and scope permissions are checked separately. These are the acceptance criteria for the design; they are not claimed to have been implemented or executed in this documentation commit.

## Sources and Decision Trail

The user's November 30, 2026 directive serves as the binding product requirement for this version. The practical profile, risk settings, and continuous campaign architecture are engineering decisions derived from that directive.

- [Current gate](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/gate.py), [holdout](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/harness/holdout.py), [evidence and calendar](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/evidence.py), [data configuration](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/config/data.toml).
- [scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit): technical reference for chronological evaluation and strict past/future separation; this plan does not mandate a specific library.
- [Bailey et al., The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf): interpretive boundaries of multiple trials and reused historical tests. The statistics discussed there are not introduced as new mandatory gates.
- [Custom agent quota explanation](https://github.com/google-antigravity/antigravity-cli/issues/1890#issuecomment-7228660501), [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows/), [Sidecars](https://antigravity.google/docs/sidecars), [Models](https://antigravity.google/docs/models/), [Permissions](https://antigravity.google/docs/permissions/).
