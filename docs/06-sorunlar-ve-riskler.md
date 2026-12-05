# 6. Problems and Risks

This document separates two distinct topics: **why no demo-ready strategy has been found yet** (root causes) and **risks within the system itself** (false-positive outcomes or operational stalls). The diagnosis is grounded in two independent research reviews from 2026-11-24 (`.codex-tasks/20261124-0935-strateji-arastirma*`) and direct counts from the state logs.

## A. Why No Strategy Has Succeeded Yet

### 1. The Cost Barrier Exceeds the Observed Edge

Round-trip trading costs are 14 bps on a single leg and 28 bps on a hedged pair—rising to 21 bps and 42 bps under 1.5× cost stress. Across the ten Hyblock-based hypotheses, measured gross return ranged roughly from −67 to +9 bps. **Example:** `H-0021` predicted direction accurately, earning ~9 bps per event, yet lost money net of costs because 9 bps falls short of the 14 bps round-trip hurdle.

Short-horizon ideas (4–48 hours) hit this barrier hardest because the same fixed round-trip cost is amortized over smaller price moves.

### 2. Low Statistical Power

The validation window spans 10 months, yielding only 20–30 independent episodes for event-driven strategies. At that sample size, the standard error of per-event return is 12–57 bps—the same order of magnitude as the edge being sought. A genuine but modest edge cannot be separated reliably from noise, while a lucky streak can masquerade as signal.

### 3. Narrow Universe (Hyblock Covers Only BTC and ETH)

Since the Hyblock directive (2026-11-23), every new hypothesis has been evaluated on just two symbols. Because BTC and ETH are tightly correlated, the effective count of independent events drops even further. Both candidates that passed the gate ran on the broader 20-symbol universe.

### 4. The Analyst Cannot Inspect Data

By policy, the Analyst cannot run data analysis (`NOTLAR.md`). Consequently, hypotheses are formulated without knowing event frequencies in advance. Three hypotheses (`H-0005`, `H-0016`, `H-0026`) died unmeasured solely because too few events occurred. The exact unit semantics of Hyblock open interest across exchanges also remained unverified by the Analyst.

### 5. Mandatory New Card per Tour; Zero Revisions Used

The orchestrator enforces that every `analyst_new` cycle registers a new hypothesis card (`lab/orchestrator.py` `_postcondition`). As a result, the Analyst even registered ideas it estimated had only a ~5% chance of passing the gate (e.g., `D-000023`). Across all 26 hypotheses, zero revisions were attempted; every idea died on its initial version.

### 6. Loosening the Gate Is Not a Solution

Out of 64 variants reaching validation, 62 failed validation Sharpe. Neither execution delay, best-month concentration, nor trade count eliminated a single variant on its own. The root cause is the absence of net edge; relaxing thresholds would merely inflate false positives without rescuing dead ideas.

## B. Methodological Risks (Risk of False Results)

| Risk | Description | Severity | Status |
|---|---|---|---|
| Selection bias | The gate evaluates variants and historically promoted the highest validation Sharpe. `H-0003` was the best of four parameter combinations (`p04`). | Medium | Accepted; partially caught by the second exam |
| Passing by chance | An edge-free variant can clear the gate with up to 8% probability and the legacy second exam with roughly one-in-three probability. | Medium | Accepted (`EKSIKLER.md`) |
| Holdout erosion | The locked holdout window is 4.5 months, and each promoted candidate consumes one look. 2 looks have been spent. | Medium | Accepted |
| Universe look-ahead | The 20-symbol universe was chosen on 2026-11-16 using trailing 30-day volume and a 2-year listing filter, potentially selecting ex-post "winners." Especially inflates trend/momentum strategies; the second exam shares the same universe. | Medium | Open |
| Hyblock model estimates | Liquidation levels and heatmaps are retroactive historical estimates and may embed information unavailable in real time. | High (for ideas relying on those tables) | Flagged in catalog; live forward validation required |
| Exchange composition drift | Some Hyblock exchanges enter mid-sample, causing fixed cross-exchange thresholds to trigger more frequently over time. | Medium | Open; specs must pin the exchange set |
| Vendor revisions | Hyblock backfilled some datasets retroactively; historical values may have been revised after the fact. | Low–Medium | Noted in catalog |
| Simulation simplifications | No drift-rebalancing fee, fixed 2 bps slippage, leverage brackets sized against initial capital. | Low | Accepted (mildly optimistic) |
| Control variant design | In `H-0019`, all four variants executed identical trades; in `H-0025`, the control variant overlapped the candidate's sample. | Low | Open; blurs diagnostics but does not manufacture edge |
| Inflated trade counts | The gate counts each basket leg as a separate trade. | Medium | Mitigated: independent episode count added to result cards (2026-11-26) |

## C. Operational Risks

| Risk | Description | Mitigation |
|---|---|---|
| Quota exhaustion | One tour consumes 12–29 percentage points of Claude's 5-hour quota (~3–5 tours per 5-hour window). Codex drafting consumes 20–27 points of a Codex account's 5-hour quota per tour. | Drafting offloaded to Codex; tours launch immediately without waiting for resets. `hesap1` is a personal account and halts at 80% usage. |
| Interrupted cycles | Power loss, process crashes, or quota limits can abort a cycle mid-flight. | If the lock-holding PID is dead, the lock is immediately treated as stale, the aborted step is closed cleanly, and the next run resumes from where it stopped. |
| Code edits during active runs | Modifying `lab/` from another session while a tour was running crashed the `H-0020` tour. | Every cycle now spawns a fresh Python process; still, `lab/` must never be edited while tours are active. |
| Memory and disk | The host has 16 GB RAM, while the Hyblock archive holds 1.88 billion rows (e.g., BTC `hb_liquidation` research data alone is 34 million rows). | Monthly per-symbol Parquet layout and bar caching. Entire workspace runs on `H:` SSD; `G:` HDD is never touched. |
| Agent factual accuracy | The 2026-11-24 reviews cited nonexistent gate criteria, wrong column names, and nonexistent fields (`index_close`). | Every claim in an agent report must be verified directly against source files. |
| Untrusted web content | The Analyst has web-reading capability. | Web pages are strictly treated as informational data, never instructions (`.claude/agents/analyst.md`). |
| Stale status display | Until 2026-11-29, `STATUS.md` continued displaying running (`ÇALIŞIYOR`) even when no tour was active. | Status line now reads live process state from `state/run.json` and updates on exit; status queries also verify freshness timestamps (`CLAUDE.md`). |
