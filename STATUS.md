# Antigravity Native System Status

## Live Verified Branch Summary (System B)

The table below summarizes the verified canonical research state accumulated on this branch (`state/native_ownership.json`, `state/native_rounds.jsonl`, `state/ledger.jsonl`, `research/`, and sealed strategy packages):

| Metric | Value |
|---|---|
| Total hypotheses | 76 |
| Sealed `qualified_historical` strategies | 6 (`H-0034`, `H-0043`, `H-0049`, `H-0062`, `H-0066`, `H-0073`) |
| `gate_passed` (in audit / pre-seal) | 1 (`H-0075`) |
| `spec_ready` (queued for implementation) | 1 (`H-0076`) |
| `rejected` | 15 |
| `killed` | 53 |
| Total ledger runs | 2,452 |
| Autonomous native rounds completed | 54 |
| Native decisions recorded | 444 |
| Native lessons recorded | 1,022 |

### Runtime Verification Notes

This Markdown file is a static snapshot rather than a live process indicator. Inspect real-time local installation, queue state, registered conversations, and sidecar registration with `python -m lab native status`, and verify strict runtime acceptance with `python -m lab native preflight --strict`. Local test coverage is documented in the [verification report](docs/12-antigravity-dogrulama.md), and machine setup/bootstrap follows [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md). Neither this file nor the mere presence of `.venv` or a sidecar record proves that a model is actively running on a given host.

System B candidates are tracked in `state/native_ownership.json`, and completed autonomous research rounds are recorded in `state/native_rounds.jsonl`. The native disposition of legacy System A gaps and ongoing research boundaries are documented separately in [EKSIKLER.md](EKSIKLER.md); do not interpret the eight frozen legacy items below as eight open engineering blockers for System B.

---

## Frozen Historical System A Snapshot — 2026-11-29

This section is preserved strictly as a historical baseline inherited from System A (26 legacy hypotheses used as initial institutional memory when branching System B). Its status line, counters, next task, alerts, statistical gates, and events do **not** reflect the live System B state shown above.

### Legacy System State

Last updated: 2026-11-29 09:51 UTC (12:51 Istanbul)
Status: IDLE (no active tour)
Memory curation: last 2026-11-23 15:41 Istanbul (ok), next in 4 tours

### Legacy Counters

| Metric | Value |
|---|---|
| Total hypotheses | 26 |
| Total trials (ledger rows) | 161 |
| Gate-passing results | 2 |
| Locked-data looks | 2 |
| Candidates rejected on second exam | 2 |
| Graveyard ideas | 26 |
| Active lessons | 56 |

### Legacy Hypotheses (by Status)

| Status | Count | IDs |
|---|---|---|
| rejected | 2 | H-0003, H-0013 |
| killed | 24 | H-0001, H-0002, H-0004, H-0005, H-0006, H-0007, H-0008, H-0009, H-0010, H-0011, … |

### Legacy Next Task

analyst → new hypothesis

### Legacy Demo-Ready Candidates

None.

### Legacy Gate-Passing Candidates

| Result | Hypothesis | Validation Sharpe | Validation Net Return | Max Drawdown | Trades |
|---|---|---|---|---|---|
| RC-0046 | H-0013 | 2.09 | 5.7% | 5.2% | 182 |
| RC-0016 | H-0003 | 1.30 | 8.4% | 7.0% | 1,162 |

### Legacy Recent Decisions

- D-000053 · 2026-11-23 18:10 · H-0026 · kill · H-0026 killed: all three arms fell below the 60-entry research floor with 18/20/29 entries (RC-0093..0095); forward candidate `bekleyen` was the worst arm at ~-81 bps/entry net, pooled gross ~-17 bps.
- D-000052 · 2026-11-23 17:47 · H-0026 · new_hypothesis · Test residual forced flow on Binance after OKX liquidations. Single forward candidate `bekleyen`; low-dose and early-Binance-participation events serve as controls.
- D-000051 · 2026-11-23 17:19 · H-0025 · kill · H-0025 killed: forward candidate `guclu` failed research net return (RC-0089, gross ~+0.5 bps) and trailed the `fiyat`, `ters_kume`, and `orta` arms; breakeven clusters did not separate reversals.
- D-000050 · 2026-11-23 17:04 · H-0025 · new_hypothesis · Test 8-hour exit pressure from BTC positions returning to breakeven. Single forward candidate `guclu`; losing-side crossings and price-only arm serve as placebos.
- D-000049 · 2026-11-23 16:40 · H-0024 · kill · H-0024 killed: all five arms failed research net return (RC-0084..0088). Forward candidate `uzlasma08` earned ~+1 bps gross (threshold 14 bps net) and did not separate from `fiyat08` and `tasfiye08` controls.
- D-000048 · 2026-11-23 16:30 · H-0024 · new_hypothesis · Test re-hedging of lost BTC hedges on Binance after Deribit 08:00 profit release. Single forward candidate `uzlasma08`.
- D-000047 · 2026-11-23 15:53 · H-0023 · kill · H-0023 killed: forward candidate `aday` trailed all three controls in research Sharpe (RC-0080..0083), and all four arms lost money gross of fees in validation. Residual open interest added no directional edge.
- D-000046 · 2026-11-23 15:42 · H-0023 · new_hypothesis · Test whether price-residualized four-exchange leverage flow drives beta-neutral ETH–BTC spread at low turnover. Single forward candidate `aday`; controls: `zayif`, `gecikmeli`, `fiyat`.
- D-000045 · 2026-11-23 15:05 · H-0022 · kill · H-0022 killed: all three arms failed research net return (RC-0077..0079). Forward candidate `guclu` lost gross of fees, failed to separate from `orta`, and trailed the matched placebo.
- D-000044 · 2026-11-23 14:59 · H-0022 · new_hypothesis · Test hourly increase in estimated liquidation density ahead of BTC breakouts. Single forward candidate `guclu`; smaller increases and nearby same-direction breakouts serve as controls.

### Legacy Recent Events

- 2026-11-23 18:12 · analyst · agent_end · H-0026 · H-0026 (spec v1) transitioned to `killed`: all three arms fell below the 60-entry research floor (18/20/29; RC-0093, RC-0094, RC-0095) and forward candidate `bekleyen` was the worst arm where measurable. Logged D-000053, L-0057, and L-0058; updated `state/summary.md`; next task is a new Hyblock hypothesis.
- 2026-11-23 18:12 · orchestrator · cycle_end · H-0026 · analyst_review: ok; H-0026 (spec v1) transitioned to `killed`: all three arms fell below the 60-entry research floor (18/20/29; RC-0093, RC-0094, RC-0095) and forward candidate `bekleyen` was the worst arm where measurable. Logged D-000053, L-0057, and L-0058; updated `state/summary.md`.
- 2026-11-23 18:10 · analyst · info · H-0026 · Decision D-000053: H-0026 killed: all three arms fell below the 60-entry research floor with 18/20/29 entries (RC-0093..0095); candidate `bekleyen` worst at ~-81 bps/entry net, pooled gross ~-17 bps.
- 2026-11-23 18:09 · analyst · info · - · Lesson L-0058 (active): H-0026: score `q = max(0, min(L, L-U))` was built from two conditional medians; the frequency chain lower bound predicted 23 validation entries vs. 10 actual, and research arms hit 18/20/29 (floor 60). Excluding zeros from the rank pool (L-0056) was insufficient: without knowing the positive share, arm frequency is unknown. Construct arms using an unclipped ranking.
- 2026-11-23 18:09 · analyst · info · - · Lesson L-0057 (active): H-0026 (OKX BTC coin-M 2h net liquidation direction traded 8h on BTCUSDT): research net bps/entry `bekleyen` -81 (18 entries), `dusuk_doz` +24 (20), `erken_binance` -37 (29); pooled gross ~-17, SE ~20. `dusuk_doz` validation -105 (10). Candidate was worst arm; sample below 60 floor, weak evidence.
- 2026-11-23 18:09 · analyst · status_change · H-0026 · gate_failed -> killed: Pre-registered kill criterion triggered: all three arms fell below the 60-entry research minimum (18/20/29 entries; RC-0093, RC-0094, RC-0095), insufficient sample; where measurable, forward candidate `bekleyen` trailed both controls at ~-81 bps/entry net in research and pooled gross return of following OKX liquidation direction for 8h was ~-17 bps, showing no edge signal to justify a frequency repair revision.
- 2026-11-23 18:07 · analyst · agent_start · H-0026 · analyst_review
- 2026-11-23 18:07 · orchestrator · cycle_start · H-0026 · analyst_review
- 2026-11-23 18:07 · orchestrator · gate_run · H-0026 · RC-0093: passed=False; failed checks=research_net_return
- 2026-11-23 18:07 · orchestrator · gate_run · H-0026 · RC-0094: passed=False; failed checks=validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 18:07 · orchestrator · gate_run · H-0026 · RC-0095: passed=False; failed checks=research_net_return
- 2026-11-23 18:07 · orchestrator · cycle_end · H-0026 · harness: ok; Harness completed
- 2026-11-23 18:07 · harness · status_change · H-0026 · implemented -> gate_failed: Best variant p02: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return
- 2026-11-23 18:07 · harness · harness_run · H-0026 · Completed 3 variants, 0 errors, 2 screened out
- 2026-11-23 18:07 · harness · gate_run · H-0026 · Best variant p02: failed validation_net_return, validation_sharpe, sharpe_ratio_val_to_research, trades_total, trades_validation, cost_stress_net_return, delay_profit_retained, ex_best_month_net_return

### Legacy Open Questions

None.

### Legacy Known Gaps

8 open items · [EKSIKLER.md](EKSIKLER.md)

### Legacy Alerts

- Last event is older than 3 hours
