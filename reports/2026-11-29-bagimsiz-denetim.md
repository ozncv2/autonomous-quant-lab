# Algoritmic Hyblock — Independent Audit Report

**November 29, 2026 · Independent technical and research audit**

Four high-severity findings were confirmed in the audited revision. They cover information leakage across periods in performance measurement, failure to bind audited code to the final holdout test, an acceptance gate that evaluates neither effective economic sample size nor selection effects, and broken automatic crash recovery after an interruption. The existing results do not establish a successful strategy: out of 26 hypotheses, both candidates that cleared the initial gate were rejected on the final holdout test.

## Conclusions and Scope

The audit was pinned to [commit 11da9fc85fbb](https://github.com/ozncv2/algoritmic_hyblock/tree/11da9fc85fbbd4a4e22a8d33b0e280a8535122db). Three subagents independently examined infrastructure and orchestration, the backtest engine and acceptance chain, and strategies and research history. The lead auditor completed the data layer review, integrity checks, and reproduction of findings. All 491 files in the repository were in scope; the Git blob hash of every fetched file was verified against the source revision. All 491 files remained unchanged after testing.

Code and narrative documents were read at the content level. Result cards, log files, and schemas were checked across all records for structural and semantic consistency; duplicate drafts were verified to match the accepted content. Scope covers 131 Python files, 26 strategy implementations, 95 result cards, 161 period runs, all configurations, tests, prompts, and research documents.

In the records, 24 hypotheses are in `killed` status and two are `rejected`. There are 95 research runs, 64 validation runs, and two holdout runs. Re-evaluating the stored metrics of all 95 result cards with the current gate function produced zero discrepancies against recorded gate decisions. There is no evidence attributing the overall lack of success to a simple gate calculation bug. [Run ledger](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/state/ledger.jsonl) · [Research status](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/docs/05-gecmis-ve-sonuclar.md)

Under Python 3.13 and pandas 3, 555 tests were executed and 554 passed. The single failure stems from a Windows scheduler path-separator expectation running on Linux and was excluded from high-severity findings. Controlled reproductions of the new findings were executed in temporary directories using the repository's actual functions and independently repeated by the lead auditor.

Raw market Parquet files and full return series for the runs are not stored in the repository. Historical returns were not recomputed; historical figures are taken from recorded outputs. Prices and positions used in controlled tests are synthetic. No live model, exchange, or trading API calls were made, and neither the source code nor the remote repository was modified.

## Infrastructure and Backtest Integrity

### H1 Audited Code Is Not Enforced to Match the Code Executed on Holdout

**Severity: High.** There is no guarantee that a candidate passing research, validation, and audit enters the final holdout test with the exact same program. After checking version numbers, `runner._inputs` reads whatever `strategy_vN.py` file currently sits on disk. `holdout._measure` pulls parameters from the prior validation record and runs this live file. There is no equality check against the strategy and spec content that produced the prior result. While `code_commit`, `harness_hash`, and data identity are recorded, matching these identities against the prior approval is not enforced. [Input loading](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/runner.py#L51-L65) · [Holdout test](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/holdout.py#L96-L124) · [Run schema](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/schemas.py#L229-L249)

**Behavior verified by execution:** The standard gate → audit → holdout promotion flow from the repository's end-to-end test was completed. Then, in the temporary strategy copy alone, the target weight was halved from 0.27 to 0.135 while keeping the spec version, variant, and stored parameters unchanged. The actual `run_holdout` function did not reject the altered code and returned `accepted`. This demonstrates that an older validation result and a different program's holdout result can be combined as evidence for the same candidate.

This report does not claim that this defect occurred in past candidates. The high-severity rating reflects the failure of the final acceptance chain to preserve program identity: once an approved program changes, prior audit sign-off can no longer serve as evidence for the modified program.

**Required fix:** Strategy source code, spec, parameters, all engine and configuration inputs affecting measurement, and the dataset version must be bound into an immutable content digest. Validation, audit, and holdout must strictly verify this digest. Any content change must invalidate prior approvals and require full re-evaluation of the new version. Recording content identity solely as metadata is insufficient. Data verification must also confirm that each stage consumes its designated period slice from the exact same frozen dataset version.

**Acceptance criterion:** Making a single behavioral change to a strategy after approval must halt execution before holdout data is read. Re-running with the unchanged immutable bundle must proceed under the same candidate identity.

### H2 Validation Period Information Leaks into Research Statistics

**Severity: High.** `runner.run_backtest` first simulates across the entire combined research and validation window, and only then computes research metrics. `_trade_pnls_and_entry_bars` aggregates a trade's profit across the full time series while applying the period mask solely to the trade's entry date. Consequently, the future outcome of any trade opened during the research period and closed during validation enters the research period's `win_rate` and `profit_factor` fields. [Simulation order](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/runner.py#L363-L379) · [Period trade PnL attribution](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/metrics.py#L19-L41) · [Result fields](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/metrics.py#L58-L84)

**Behavior verified by execution:** Two synthetic price series were constructed that remained identical throughout the research window and through the first subsequent bar open. Only the later validation price differed: 110 in one series and 90 in the other. While research net return (−0.07%) and Sharpe stayed identical in both runs, research win rate flipped from 100% to 0%, and profit factor changed as well. Both research runs remained in the same pre-screening state.

As a result, even the research output surfaced to the analyst for a branch eliminated during research can carry validation-period information. The experiment does not show research net return or Sharpe being affected by this specific defect; the finding is scoped to these trade-level statistics.

**Required fix:** Research outputs must be computed exclusively from information known up to the end of the research period. Positions still open at period end must not be credited as winners or losers using future exits. Statistics for trades closed within the period and end-of-period mark-to-market valuation of open positions must be handled separately under an explicit rule.

**Acceptance criterion:** Holding the research period and the boundary execution price constant, altering any subsequent validation prices must not change any field in the research output. This requirement applies to every output field, not just Sharpe.

### H3 Post-Crash Recovery Can Permanently Lock the Research Loop

**Severity: High, operational.** Writing individual files atomically does not guarantee that the spec, card, and event records of a single workflow step commit together. Furthermore, having the JSONL reader skip a truncated trailing line does not repair the file prior to the next append. [JSONL reading and appending](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/store.py#L55-L84) · [Crash recovery](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/orchestrator.py#L142-L157) · [Spec and card update](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/registry.py#L74-L105)

**Two failure modes verified by execution:** In the first experiment, a truncated trailing JSONL line was left after a valid `cycle_start` record. The reader skipped the partial trailing line with a warning, and `run_cycle` then appended recovery records directly onto the end of that same partial line, turning it into a corrupted interior line. Both the first and second restarts failed with `invalid JSONL at line 2`, preventing any agent from starting.

In the second experiment, a controlled interruption was injected during card update immediately after `spec_v1.json` was written. The card remained at `draft/current_spec_version=null` even though the spec file existed on disk. Retrying the same step failed with `Spec is immutable and already exists`. The system could not finish its own half-committed operation.

This behavior breaks the continuity of a research loop expected to run unattended for long stretches. There is no claim that either specific corruption occurred historically or caused strategy unprofitability; the evidence comes from controlled fault injection into the normal workflow.

**Required fix:** Under a shared state lock, the JSONL tail must be validated prior to appending; any incomplete fragment must be quarantined safely elsewhere so execution resumes cleanly from the last valid record. Spec, card, and event updates must be resumable via a persistent operation ID. A retry must recognize an already-written spec matching the same content and finish only the remaining steps idempotently.

**Acceptance criterion:** Injecting a crash after every persistent write must allow restart to produce a consistent card and exactly one completed operation without requiring manual file edits.

## Research and Algorithm Acceptance

### H4 The Acceptance Gate Evaluates Neither Effective Economic Sample Size Nor Selection Uncertainty

**Severity: High.** The sample-size requirement is defined as 100 symbol-level trades overall and 30 in validation. Simultaneous legs of the same economic event are counted as separate trades. Although `entry_bars` and `episodes` exist in the current codebase, the gate does not use them. Nor does `episodes` represent independent observations for every strategy; it merely counts transitions from zero portfolio exposure into an active position. [Gate conditions](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/gate.py#L17-L39) · [Sample thresholds](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/config/gate.toml#L4-L16) · [Trade and episode calculation](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/metrics.py#L19-L41)

**Controlled synthetic experiment:** The exact same daily portfolio return series, total exposure, and 12 events were represented once as a single leg and once split across 20 perfectly correlated legs. In both representations, net return (12.7429%) and Sharpe were identical. Stress inputs were also held identical across both runs; this experiment does not test the accuracy of the stress model.

| Representation | Event starts | Trades counted by gate | Gate decision |
|---|---:|---:|---|
| Single leg | 12 | 12 | Failed sample threshold |
| 20 correlated legs of the same position | 12 | 240 | Passed |

Flipping the acceptance decision without adding any new economic information directly demonstrates that the sample-size condition does not measure independent evidence.

On the selection side, `best_result` picks the highest validation Sharpe. Across the research history, 64 measurements were drawn from the same validation period, and those results also fed back into subsequent ideas through decisions and lessons. DSR is written to the result card, but the gate does not use DSR or any other selection-adjusted uncertainty metric as a decision input. Decision D-000019 creating H-0010 specifically to re-test the prior success of H-0003 provides concrete evidence that the research loop acts on past validation feedback. [Variant selection](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/gate.py#L59-L62) · [Decision D-000019](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/state/decisions.jsonl#L19) · [DSR logging](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/runner.py#L313-L319)

| Recorded candidate | Validation net return | Validation Sharpe | Symbol trades | Recorded DSR | Holdout net return |
|---|---:|---:|---:|---:|---:|
| H-0003 / RC-0016 | 8.37% | 1.30 | 427 | 0.2885 | −3.12% |
| H-0013 / RC-0046 | 5.66% | 2.09 | 58 | 0.3001 | −1.49% |

Historical figures in the table are taken from [H-0003 result card](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0003/results/RC-0016.json), [H-0013 result card](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0013/results/RC-0046.json), and both candidates' holdout logs ([H-0003 holdout](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0003/holdout_v1.json), [H-0013 holdout](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0013/holdout_v1.json)). Both were rejected on holdout and are not live-accepted candidates. H-0003's own records describe roughly 21 event episodes, and H-0013's describe 29 pair episodes. The first figure is an approximation from the records, not an independent observation count re-measured from raw data.

DSR values must not be interpreted as the probability that a strategy is profitable. Selecting among many candidates on the same data requires accounting for selection bias in evaluation—the exact problem addressed by the DSR paper. This does not imply an unjustified blanket rule such as `DSR ≥ 0.95` or `episodes ≥ 30`. [Bailey and López de Prado, The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)

**Required fix:** Lock the research and acceptance protocol before inspecting new results. Legs belonging to the same economic event must be evaluated jointly; time-dependence-aware uncertainty estimation and the effect of prior selection must feed into the acceptance decision. The trial registry must track exploratory scans that influence candidate selection alongside formal variants. Candidate parameter selection must be finalized within development data, and the frozen candidate must be evaluated on an untouched period or fresh forward data. Once a validation period has been consumed to steer research, it must not be presented as fresh independent evidence.

**Acceptance criterion:** Splitting a position into more synthetic legs while holding events, total exposure, and the return path fixed must not alter evidence sufficiency. Final evaluation must clearly record which decisions observed which data. Insufficient evidence must never be classified as success.

## Priority Order and Expected Impact

H1 and H2 must be resolved first: the identity of the evaluated program must be locked, and the period boundary of research outputs must be enforced. Until these are fixed, new results cannot be reliably tied to the same acceptance chain. Next, H4 should establish the sample-size and selection protocol. H3 must be completed before restarting long unattended runs.

On the algorithmic side, the proven high-impact need is fixing the reliability of the evidence treated as success. Nothing in this audit implies that any specific indicator, market, model, or new strategy family will yield profitability. These four fixes do not guarantee profit; they provide concrete safeguards against false-positive acceptance and post-crash stalls.

## Evidence

The four findings in this report are scoped strictly to source code, recorded outputs, and controlled reproductions. The detailed scope log, test outputs, and reproduction scripts are available on the [audit evidence page](https://chatgpt.com/space/page_2090a3abe8988191875dd643e49218a2) (access permissions may be required).
