# 7. Improvements and Roadmap

## Completed Improvements

| Date | Issue | Resolution |
|---|---|---|
| 2026-11-16 | Leakage check ran in the wrong order; crashing strategies aborted the tour | Fixed check ordering; strategy exceptions are caught and logged |
| 2026-11-18 | Some backtests omitted funding payments | Funding is now applied across all backtests |
| 2026-11-18 | Two independent reviews identified gaps in agent role definitions | Tightened Analyst, Developer, and Auditor contracts |
| 2026-11-19 | Every run rebuilt bars from scratch | Added bar caching: built once per data version and shared across processes |
| 2026-11-19 | A crashed step left the system locked | Added instant recovery from dead cycles with full trace logging |
| 2026-11-19 | Analyst exploratory scripts burned tokens and caused data snooping | Restricted Analyst strictly to hypotheses and structured records (`NOTLAR.md`) |
| 2026-11-20 – 21 | New-hypothesis creation consumed most of Claude's quota | Offloaded initial drafts to Codex for Analyst review; reduced per-task token overhead |
| 2026-11-22 | Past 60 tours, lessons and summary silently dropped out of briefings | Added briefing character budgeting, orphan-lesson checks, and 60/100/200-tour scale tests |
| 2026-11-22 | Locked holdout data was guarded only by prompt instructions | Enforced hard exclusions in agent tool permissions and strategy checks |
| 2026-11-22 | No second exam or demo-ready deliverable existed | Implemented `holdout_test` step, `demoya_hazir.md` output, and end-to-end rehearsal tests |
| 2026-11-22 | Unprofitable research candidates still consumed validation looks | Added research screening and shortened reviews for screen-failed ideas |
| 2026-11-22 | Hypotheses clustered around whichever family had last succeeded | Added family rotation and a coverage matrix |
| 2026-11-23 | Tours died if the launching terminal closed | Tours now run in a hidden console and record exit reasons (`scripts\run_tours.cmd`) |
| 2026-11-23 | Data resided on a slow HDD | Migrated repo, data, and locked data onto the `H:` SSD |
| 2026-11-23 | Portions of the Hyblock archive were excluded | Imported full archive raw from ZIPs and verified completely against vendor catalog |
| 2026-11-23 | Growing lesson memory became fragmented | Added lesson curation every 10 tours with merge lineage tracking |
| 2026-11-23 | Live code edits mid-tour crashed running processes | Each cycle now executes in an isolated fresh Python subprocess |
| 2026-11-26 | Bar-open funding was billed to the newly opened position instead of the carried position | Charged boundary funding to the pre-rebalance carried position (`lab/harness/simulate.py`) |
| 2026-11-26 | Independent episodes and profit concentration had to be computed manually | Added entry bars, episode counts, gross price PnL, best-month share, and symbol share to result cards |
| 2026-11-26 | Hyblock volume, order book, funding, and positioning families were missing | Imported and verified 13 additional Hyblock datasets |
| 2026-11-29 | `STATUS.md` still displayed active status after runs finished | `lab run` now writes `state/run.json`; status line distinguishes active (`ÇALIŞIYOR`), paused (`DURAKLADI`), idle (`BOŞTA`), and stopped (`DURDURULDU`), refreshing and committing on exit |
| 2026-11-29 | Coverage matrix counted only the first dataset listed on a hypothesis card | Updated to count every data input (`lab/context.py`) |
| 2026-11-29 | Exported JSON schemas lacked newly added result-card fields | Regenerated via `lab export-schemas` |
| 2026-11-29 | Expanding data catalog pushed the 200-tour Analyst briefing past budget, breaking two scale tests since 2026-11-26 | Raised briefing budget from 90,000 to 100,000 characters; catalog is never truncated and budget scales with it |
| 2026-11-29 | Core docs were absent and README/prompts/summary had drifted | Created `docs/`; updated `README.md`, `CLAUDE.md`, `prompts/analyst_review.md`, `state/summary.md`, `EKSIKLER.md`, and `scratch/README.md` |

## Recommendations and Status

Recommendations originated from the two 2026-11-24 research reviews and were ranked by Fable. "Impact" represents expected contribution toward finding a demo-ready strategy (5 = highest).

| Recommendation | Impact | Status |
|---|---|---|
| Relax the Hyblock mandate | 5 | Partial: directive clarified (supplementary datasets permitted). Trading all 20 symbols using Hyblock signals awaits owner approval and updating the BTC/ETH-only clause in `config/data_catalog.md`. |
| Fix funding settlement timing | 3 | Done (2026-11-26) |
| Add independent episodes and concentration to result cards | 3 | Done (2026-11-26) |
| Add spot market price data | 4 | Pending. Note: newer Hyblock families include BTC/ETH spot volume and book depth, but not spot price. |
| Bounded exploratory data counting for Analyst | 4 | Piloted with Gemini and found viable (without spending Claude quota). Production rollout awaits owner decision. |
| Analyst veto (remove mandatory card registration) | 3 | Pending |
| Four-part forecasts (price, funding, cost, episodes) and standard error in spec | 3 | Pending |
| Gate on independent episodes instead of leg trade count | 3 | Pending (human decision). Tightening side can be enforced at the promotion step. |
| Matched control variant design | 2 | Pending |
| Point-in-time universe construction | 2 | Pending (human decision); should be prioritized if momentum strategies are tested |
| Derive holding horizon from economic mechanism | 2 | Already codified in `state/summary.md` prerequisites |
| Count all data inputs in coverage matrix | 1 | Done (2026-11-29) |
| Disqualify control variants from candidate selection | — | **Won't do.** Evaluated twice; no control variant has ever passed the gate, and the promotion step already catches it. |
| Revise `H-0021` | 1 | Not recommended: gross return sits inside noise; revising would chase noise |
| Remove extra 1-bar confirmation delay in strategy code | 1 | Not recommended: extra bar is an evidence-backed safeguard (`L-0020`, `L-0032`) |
| Combine weak signals into a composite portfolio | 1 | Premature: no positive base signals exist yet to combine |
| Relax best-month concentration criterion | Harmful | Do not do: single-month concentration was the exact shared failure signature of both holdout-rejected candidates |
| Assume maker-only fees | Harmful | Do not do: manufactures phantom profitability without a realistic fill simulator |

## Candidate Ideas to Test (In Priority Order)

None of these have been measured yet; priors are rough. Multiple ideas must never be raced across the same validation window to pick a winner—each idea is tested with a single pre-designated lead candidate.

**If 20-symbol trading opens under Hyblock signals:**

1. 21-day volatility-scaled time-series momentum paired with a funding filter. The only idea where trading cost is non-binding, though three prior related failures weigh against it and survivorship in the static universe could inflate results.
2. Beta-neutral cross-sectional basket based on positioning divergence between large and small accounts.
3. Crowding unwind: enter in the direction of deleveraging when extreme funding and open interest crowding breaks on initial liquidation triggers.
4. Convergence of paired perpetuals dislocated by a transient liquidity shock.
5. Long upside breakouts in negatively funded contracts, collecting funding carry alongside trend capture.
6. Carry the shifted settlement regime when a contract's funding interval shortens (requires prior event-frequency counting).

**If trading remains restricted to BTC/ETH:** rank-based (threshold-free) crowding unwind, liquidation cascade exhaustion, US close vs. open interest dynamics, and residual taker flow unexplained by liquidations. All carry low prior probability of clearing costs.

**Areas unlocked by the 2026-11-26 data expansion** (arrived after the ranking above, not yet evaluated): whale-vs-retail positioning spread (`hb_whale_retail_delta`), cross-exchange funding dispersion (`hb_funding_rate`), spot-vs-perp volume divergence (`hb_buy_volume`/`hb_sell_volume` on spot venues), and order-book depth imbalance (`hb_bid_ask_ratio`).

## Next Steps

1. **Two owner decisions:** permitting 20-symbol execution driven by Hyblock signals, and integrating a bounded Gemini exploration step into the loop.
2. **Orchestrator and prompt upgrades (no policy approval required):** Analyst veto, four-part spec forecasts, and matched control variants—shipped together in a single change. The canonical backlog of open items is `EKSIKLER.md`.
3. **Continue running tours:** research does not pause while awaiting approvals; new hypotheses test the expanded data families.
4. **Spot data decision:** true spot–perp basis/carry strategies require spot price feeds and a spot execution leg in the simulator.
5. **If large-scale parameter sweeps arise later:** parallel backtesting on Colab (deferred for now, as backtesting is currently a minor share of tour runtime).
