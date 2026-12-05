---
name: ag-native-protocol
description: Convert a Hyblock strategy idea into a freezable experimental and implementation contract. Use for native protocol, spec drafting, or measurement-request tasks without creating new statistical acceptance gates.
---

# Specify the Experimental Contract

Read the packet's hypothesis, data catalog, schema, and `practical_historical_v1` policy together. Populate only fields permitted by the schema without extending the existing JSON schema. Translate vague phrases such as "appropriate threshold," "strong signal," or "exit when needed" into unambiguous rules a developer can implement deterministically.

Define signal inputs and transformations, true availability timing, order execution timing, direction and position sizing, exits, warm-up history, fee/funding/slippage accounting, and missing-data handling. Never use labels or parameters learned from future data. Preserve train selection, validation, and frozen historical test boundaries under the packet's fixed `split_id`; never require the candidate date to precede the test window or stall for a new forward window.

Specify the observation unit, dependence/clustering assumption, bounded parameter family, candidate testing priority order, distinction between technical retries and new scientific candidates, and measurement identities. Do not expand existing per-candidate ceilings of at most 10 spec revisions and at most 30 parameter combinations. Do not impose a campaign-wide hypothesis or round cap.

Define acceptance as independent positive net return in each historical split, fixed risk limits, and valid implementation/accounting. Keep p-values, sample counts, Sharpe ratios, and stress-test outcomes as reported warnings—never convert them into indirect hard gates via `kill_criteria` or other fields. Explicitly document any required measurement that cannot be produced.

Specify how the Hyblock input materially affects the target strategy and, where feasible, include a diagnostic control omitting that input. In contracts/pseudocode consuming 50M–122M-row raw Hyblock tables such as `hb_liquidation`, require chunked/streaming reductions respecting the 12 GiB swapless worker memory cap; never mandate simultaneous full-table 64-bit copies or monolithic `lexsort`. Never present diagnostic or negative controls as production candidates or promotion targets. Return output via native `finish` in the provided schema without writing directly to spec or state files.
