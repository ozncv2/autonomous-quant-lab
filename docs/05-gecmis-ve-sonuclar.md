# 5. History and Results

## Chronology

| Date | Milestone |
|---|---|
| 2026-11-15 | Deep research report on autonomous algorithmic trading research methodologies (`reports/`). Core architectural decisions. |
| 2026-11-16 | **Phase 0:** contracts, file store, gate, and status skeleton. **Phase 1a:** 20-symbol data layer. **Phase 1b:** backtest harness and leakage checks. **Phase 2:** orchestrator, agent roles, prompts, and briefings. Data quality report. First hypothesis (`H-0001`). |
| 2026-11-18 | Tightened agent roles following two independent reviews. Enabled funding charges across all backtests. Granted web search to the Analyst. |
| 2026-11-19 | Added bar caching (bars built once and shared across processes). Instant recovery from dead cycles. Instituted the rule restricting the Analyst strictly to ideas and records. |
| 2026-11-20 – 21 | Offloaded new-hypothesis drafting to Codex (conserving Claude quota). Reduced agent token overhead. Expanded Analyst summary budget to 2,000 words. Tested `H-0006` – `H-0016`. |
| 2026-11-22 | **Infrastructure Stage 1:** briefing budget, orphan-lesson checks, 60/100/200-tour scale tests, manual tour launch. **Stage 2:** second exam, demo-ready deliverable, lock hardening, end-to-end rehearsal. **Stage 3:** research screen, short review for screen-failed ideas, family rotation. |
| 2026-11-23 | Built Hyblock data layer and raw-imported the first 7 archive tables. Owner issued the Hyblock directive. Moved tour execution to a hidden console. Relocated repo, data, and locked data onto the `H:` SSD. Added lesson curation every 10 tours. Tested `H-0018` – `H-0026`. |
| 2026-11-24 | Two independent research critiques (Codex astra, Gemini carbon) diagnosing why hypotheses failed and what to try next. Prioritized recommendations with Fable. |
| 2026-11-26 | Fixed bar-open funding boundary bug and added independent episode and concentration metrics to result cards. Clarified the Hyblock directive. Imported and verified 13 additional Hyblock datasets (volume/CVD, order book, funding/positioning). Tested exploratory counting with Gemini. |
| 2026-11-27 | Directive updated to list all 20 Hyblock datasets. |
| 2026-11-29 | Authored `docs/`. Synchronized all files ahead of an independent audit: regenerated JSON schemas, wired the `STATUS.md` status line to live run state, updated the coverage table to count every data input, and updated `EKSIKLER.md` with open items. |

## Status by the Numbers (2026-11-29)

| Metric | Value |
|---|---|
| Hypotheses | 26 (24 killed, 2 rejected in the second exam) |
| Trials (backtest runs) | 161 |
| Result cards (variants) | 95 |
| Variants reaching validation | 64 |
| Variants failing validation Sharpe | 62 |
| Variants passing the gate | 2 (`H-0003` `RC-0016`, `H-0013` `RC-0046`) |
| Variants passing the second exam (demo-ready) | 0 |
| Hypotheses revised | 0 (every hypothesis died on v1) |
| Active lessons | 56 |

Of the 64 variants that entered validation, 62 failed the validation Sharpe threshold; only a single variant failed on exactly one criterion, and that criterion was also validation Sharpe. Neither execution delay, best-month concentration, nor trade count killed any idea on its own. Loosening the gate would not have rescued dead hypotheses.

## The Two Gate-Passing Candidates

| Metric | `H-0003` (`RC-0016`) | `H-0013` (`RC-0046`) |
|---|---|---|
| Idea | Go long a symbol and short the universe basket when perp closes below mark price (forced-selling footprint) | Short ADA against ETH when selling pressure intensifies after Cardano staking reward epochs |
| Validation Sharpe | 1.30 | 2.09 |
| Validation net return | 8.4% | 5.7% |
| Max drawdown | 7.0% | 5.2% |
| Independent episodes (approx.) | 21 | 29 |
| Share of profit from best month* | ~62% | ~56% |
| Outcome | Rejected in second exam | Rejected in second exam |

\* Compounded from validation net return and validation net return excluding the best month on the result card.

Both candidates shared two structural weaknesses: too few independent episodes and heavy reliance on a single calendar month. `H-0003` was also the best of four parameter combinations (`p04`), giving selection luck a material role.

## Tested Hypotheses

| ID | Family | Idea (Summary) | Outcome |
|---|---|---|---|
| `H-0001` | `positioning` | Cross-sectional long/short fading crowded retail accounts | Research Sharpe 1.0–1.8, validation −1.0 / −1.9: flipped sign |
| `H-0002` | `liquidation` | Rebound following market-wide selloffs | Unprofitable even gross of costs in validation |
| `H-0003` | `basis` | Long symbol / short basket on close below mark price | Passed gate; rejected in second exam |
| `H-0004` | `positioning` | Post-capitulation closures by losing account cohorts | Max validation Sharpe 0.10 |
| `H-0005` | `order_flow` | Contracts holding price despite heavy selling pressure | Events too rare to evaluate |
| `H-0006` | `volatility` | Liquidity risk premium | Adequate sample; research net return −1.4% |
| `H-0007` | `pairs` | Lead-lag price transmission from most liquid contract to followers | Validation Sharpe −1.03 / −0.46 |
| `H-0008` | `seasonality` | Buy prior losers following previous-day moves | Negative in both periods |
| `H-0009` | `open_interest` | BTC continuation in direction of funding change during rising OI | Failed gate |
| `H-0010` | `basis` | 5-minute repetition of close-below-mark signal | Failed gate |
| `H-0011` | `event` | Mean reversion after Friday BTC options expiry | Failed gate |
| `H-0012` | `trend` | Overweight BTC and XRP trends when opposing side is underwater | Failed gate |
| `H-0013` | `event` | Short ADA/ETH following Cardano reward distribution | Passed gate; rejected in second exam |
| `H-0014` | `mean_reversion` | Fade DOGE taker flow after leverage adjustments | Failed gate |
| `H-0015` | `order_flow` | Post-funding-settlement continuation of ENA/TAO selling | Failed gate |
| `H-0016` | `event` | ETH/BTC around Lido withdrawal windows | Insufficient sample |
| `H-0017` | `liquidation` | Rebound on the BTC–ETH leg experiencing concentrated long liquidations | Failed research screen |
| `H-0018` | `pairs` | Lower liquidation-band share following joint forced selling | Failed research screen |
| `H-0019` | `positioning` | Buy/sell imbalance across nearby liquidation levels | Failed research screen; all four variants executed identical trades |
| `H-0020` | `open_interest` | OI migration between Binance coin-margined and USDT-margined contracts | Failed research screen |
| `H-0021` | `liquidation` | Forced Binance flow when OI holds steady during Bybit liquidations | Failed research screen; right direction, ~9 bps gross edge |
| `H-0022` | `breakout` | Continuation when liquidation band strengthens in breakout direction | Failed research screen |
| `H-0023` | `pairs` | Short ETH vs. BTC during deleveraging | Lead candidate underperformed control variants |
| `H-0024` | `seasonality` | Hedge re-establishment after Deribit settlement | Failed research screen; ~+1 bps gross edge |
| `H-0025` | `mean_reversion` | Exit pressure when price returns to average entry cost | Failed research screen; placebo `fiyat` variant beat the candidate |
| `H-0026` | `liquidation` | Lagged Binance leg of liquidations originating on OKX | Insufficient sample (18/20/29 entries) |

Detailed failure causes reside in `state/graveyard.jsonl`, and extracted lessons live in `state/lessons.jsonl`.

The ten ideas from `H-0017` through `H-0026` were designed under the Hyblock directive strictly on BTC and ETH, and all ten failed. Measured gross edge ranged roughly from −67 to +9 bps—well below the 14 bps single-leg and 28 bps pair round-trip cost barriers.

## Quota Consumption (5-Tour Measurement, 2026-11-23)

The owner tracks only 5-hour and weekly quota percentages. Per-tour impact measured across `H-0022` – `H-0026`:

| Resource | 5-Hour Quota | Weekly Quota |
|---|---|---|
| Claude (all models) | +12 to +29 percentage points | +0 to +2 percentage points |
| Claude Fable (weekly) | — | +1 to +3 percentage points |
| Codex drafting account | +20 to +27 percentage points | +3 to +4 percentage points |

A single exploratory event-count run on Gemini (2026-11-26) consumed 9% of Gemini's 5-hour quota and 4% of its weekly quota.
