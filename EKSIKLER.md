# Native System Status and Research Boundaries

Last updated: 2026-11-30

This branch is the independent Antigravity System B. The presence of source code does not imply that local installation is complete or that live model invocations have been verified on a given machine. Initial setup and live acceptance follow [ANTIGRAVITY_START.md](ANTIGRAVITY_START.md); local test coverage is documented in the [verification report](docs/12-antigravity-dogrulama.md). Missing `.venv`, data copy, conversation registrations, and sidecar registration are standard initial setup steps on a fresh clone. If real model/effort metadata or access boundaries cannot be verified, that is a separate runtime environment blocker to resolve.

The legacy record below was inherited from System A as of 29 November. Do not count its eight open checkboxes as eight missing engineering features in System B; the native disposition of each item is detailed in the table below. Legacy acceptance gates, live-data waiting conditions, and manual per-tour starts are not active policies of the native system.

## Native Disposition of the Eight Legacy Items

| Legacy item | Disposition in System B |
|---|---|
| Mandatory new hypothesis card every round | Resolved in the native flow. `AnalysisResult` explicitly models no-candidate and data-needed outcomes; `plan_round` closes the round cleanly and advances to new research. Legacy `orchestrator._postcondition` is not the native launcher. |
| Mandatory component estimates and standard errors in specs | Not added as a mandatory spec field. Transaction costs and funding are accounted for during backtesting; standard-error forecasts are not an acceptance condition under the practical policy and are not a setup blocker. |
| Control-arm matching and trade-divergence enforcement | A general deterministic matching/divergence validator still does not exist. Hyblock input signal impact is checked, which does not prove validity of all control arms. Retained transparently as a candidate-specific methodological limitation. |
| Trading all 20 universe symbols using Hyblock signals | Direct Hyblock archive coverage is BTCUSDT/ETHUSDT only. This catalog scope is preserved; cross-symbol transfer is never presented as a ready feature or completed experiment. Research within the current scope does not wait on user input. |
| Pre-hypothesis signal-frequency discovery | No separate discovery phase was introduced. Analysts never execute code on raw data; empirical measurements come through the developer/harness pipeline. Low sample count is not a standalone rejection under the native policy, so omitting a separate discovery stage does not block the campaign. |
| Point-in-time historical universe | A point-in-time universe is still not implemented. Selection bias from a fixed universe remains a documented research risk and is disclosed alongside results, especially for cross-sectional strategies. |
| Spot/index price archive | Discovery and declarative import of free CSV/JSON sources is implemented, though this does not mean spot/index feeds are already sourced or loaded. Any candidate requiring spot/index prices cannot be measured until a real source and its availability semantics are verified; other candidates proceed uninterrupted. |
| Time-varying exchange coverage | Catalog coverage and data availability timestamps are audited, though no mandatory schema/validator automatically freezes the exchange set across all specs. Effects of expanding exchange coverage on aggregate signals are addressed explicitly during candidate specification and audit. |

## Active Boundaries

Native acceptance requires the same frozen candidate to earn strictly positive net return after costs independently across train, validation, and historical test splits, subject to a maximum 25% drawdown and 1x gross exposure limit. Sharpe ratio, p-values, sample counts, and stress tests serve as advisory warnings. Leakage, accounting errors, omitted costs, and spec violations block acceptance.

Repeated evaluation on the fixed archive is not an independent forward test. Qualifying deliverables are labeled `qualified_historical` and `historical_only`; future profitability or live trading performance is never guaranteed. Failure of an individual candidate does not halt the campaign. Continuous operation depends on completed local setup, an open Antigravity App, and available model quota.

## Frozen System A Record — 2026-11-29

The content below preserves the historical audit trail of prior decisions. Its date, checkboxes, and statements such as "no automatic startup" do not describe System B's live status or active operating instructions.

### Legacy Known Gaps

Single canonical list of known system gaps. Every legacy status report relied on this list: newly discovered gaps were added here and resolved items checked off. Goal: identify strategies ready for paper/demo trading. Background and risk analysis are in `docs/06-sorunlar-ve-riskler.md`; proposals are in `docs/07-iyilestirmeler-ve-yol-haritasi.md`.

Last updated: 2026-11-29

### Legacy Infrastructure Log

- [x] Briefing budget: after 60 tours, lessons, graveyard entries, and the analyst summary were silently truncated.
- [x] Rules from older lessons evicted from the briefing were lost if not captured in the summary (orphaned lessons).
- [x] No scale tests covering 60, 100, and 200 tours.
- [x] No user-facing command to start tours.
- [x] Locked holdout data was protected only by instructions, with no enforcement in agent tool permissions or strategy static checks.
- [x] No downstream step existed after an audit pass. The second exam now processes the `holdout_test` status.
- [x] No end-to-end rehearsal test (mock candidate from hypothesis card to demo-ready deliverable).
- [x] Funding payments coinciding with a bar open were erroneously charged to the newly opened position (fixed 2026-11-26).
- [x] Result cards lacked independent-period counts, entry-bar counts, price-only return, and best-month/best-symbol profit concentration (added 2026-11-26).
- [x] JSON schemas lacked the new result-card fields (updated 2026-11-29 via `lab export-schemas`).
- [x] `STATUS.md` still displayed "RUNNING" when no tour was active; reports were not refreshed upon exit (fixed 2026-11-29).
- [x] The coverage table in the analyst briefing counted only each card's first data input (fixed 2026-11-29).
- [x] The expanded 20-dataset Hyblock data catalog (10,376 → 16,028 characters) pushed the analyst briefing over budget at 200-tour scale, breaking two scale tests since 2026-11-26. Budget raised from 90,000 to 100,000 characters (2026-11-29, `lab/context.py`).
- [x] No documentation covering project purpose, architecture, history, and risks (`docs/`, 2026-11-29).
- [ ] The new-hypothesis step forces a new card registration every round (`lab/orchestrator.py` `_postcondition`); the analyst cannot reject a weak draft and request a replacement.
- [ ] Specs are not required to state pre-trade estimates for price return, funding, costs, and independent-period counts alongside standard errors.
- [ ] Control arms are not verified to match the candidate's time-of-day, volatility, and turnover while opening distinct trades (in H-0019 all four arms placed identical trades).

### Legacy Strategy-Discovery Log

- [x] Second exam (locked data, single look per candidate) missing from codebase; pass criteria undefined.
- [x] "Demo-ready" deliverable file not defined.
- [x] No cheap pre-screening: candidates unprofitable in the research split still inspected validation.
- [x] New ideas clustered around the most recently successful family; no diversity rule.
- [x] Hyblock data missing from the catalog. All 20 archive datasets (liquidations, levels and heatmaps, open interest, volume and order book, funding, and positioning) imported raw and verified against the vendor catalog (2026-11-23, 2026-11-26).
- [ ] Strategies using Hyblock data can only trade BTCUSDT and ETHUSDT (`config/data_catalog.md`). Trading the full 20-symbol universe on Hyblock signals awaits owner decision.
- [ ] The analyst cannot measure trigger frequency when drafting an idea (H-0005, H-0016, H-0026 could not be evaluated due to insufficient samples). A research-only counting step via Gemini was trialed on 2026-11-26 without consuming Claude quota; integration into the loop awaits owner decision.
- [ ] The universe was selected by volume and listing history as of 2026-11-16 rather than point-in-time historical availability, which can inflate trend and momentum results.
- [ ] Spot and index prices are unavailable; true spot–perp basis/carry cannot be tested. Hyblock includes spot volume and depth for BTC/ETH, but not spot prices.
- [ ] Several Hyblock exchanges join mid-archive; specs lack a rule freezing the exchange set, causing fixed thresholds on "all-exchange totals" to trigger more frequently over time.

### Legacy Accepted Limitations

- The validation split spans 10 months: even an edge-free variant can pass the gate with up to ~8% probability (simple upper-bound model).
- The best of several variants can pass the gate; reports note whether the passing variant was pre-selected or ex-post best. Proposals to exclude control arms from candidate counts were evaluated twice and rejected: no control arm ever passed the gate, and the analyst's promotion step catches it.
- Locked holdout spans 4.5 months; each candidate look slightly degrades its freshness. Only the binary outcome (pass or reject) is reported to the analyst, without detailed metrics.
- Gate trade counts count each basket leg separately. Independent-period count is reported on result cards for information, not as a hard gate criterion.
- Hyblock liquidation levels and heatmaps are vendor-estimated models computed retroactively; any strategy relying on them must disclose this in its mechanism and undergo live-data revalidation.
- Simulation simplifications: no rebalancing cost for continuous weight changes, fixed slippage (2 bps), leverage brackets evaluated against initial equity, and taker-only fees (no maker fill model).
- Results prior to the 2026-11-26 funding fix were computed under the legacy rule and not rerun (historical hypotheses are not re-evaluated under revised rules).
- Legacy exploratory scripts in `scratch/` are kept for historical reference only; the system never executes them (`scratch/README.md`).
- Forward testing and live trading are outside the scope of this system.
- No automatic startup; the human operator initiates tours.
