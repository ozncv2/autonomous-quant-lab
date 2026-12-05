# 9. Glossary

Every concept has a single canonical name used consistently across documentation and reports. Code and record identifiers appear in parentheses where relevant.

## Process

| Term | Definition | Example |
|---|---|---|
| **Tour** | The complete sequence of steps from drafting a hypothesis to reaching a terminal state (killed, rejected, or accepted) | Drafting through killing `H-0026` is one tour |
| **Cycle** (`cycle`) | A single atomic step executed by the orchestrator | `python -m lab cycle` executes one cycle |
| **Hypothesis** (`hypothesis`) | A testable trading idea identified by `H-0001` format | `H-0021` |
| **Card** (`card`) | Identity and metadata record for a hypothesis: title, family, mechanism, status | `research/H-0021/card.json` |
| **Spec** | Versioned, immutable specification detailed enough for the Developer to implement without guesswork | `spec_v1.json` |
| **Variant** (`variant`) | One specific parameter combination defined inside a spec | The four variants of `H-0025` |
| **Lead candidate** | The primary variant pre-designated prior to evaluation as representative of the hypothesis | `guclu` in `H-0025` |
| **Control variant** (placebo) | A benchmark variant designed to isolate whether the hypothesized signal genuinely adds value | Price-only `fiyat` variant (no Hyblock) in `H-0025` |
| **Revision** | A new spec version for an existing hypothesis; capped at 10 per hypothesis | None used in the initial 26 hypotheses |
| **Graveyard** (`graveyard`) | Registry of killed ideas, failure causes, and conditions for reopening | `state/graveyard.jsonl` |
| **Lesson** (`lesson`) | Empirical takeaway distilled from prior results and fed forward to future ideas; ID format `L-0001` | `L-0017` |
| **Decision** (`decision`) | Recorded Analyst decision; ID format `D-000001` | `D-000053` |
| **Result card** (`result card`) | Structured evaluation output for one variant; ID format `RC-0001` | `RC-0016` |
| **Briefing** | Role-specific context bundle injected at the start of an agent invocation | `lab/context.py` |
| **Draft** | Preliminary hypothesis proposal authored by Codex and reviewed by the Analyst | `scratch/codex_*` |
| **Curation** (`curation`) | Periodic consolidation and summarization of lesson memory performed by the Analyst every 10 tours | `analyst_curate` cycle |

## Evaluations and Periods

| Term | Definition |
|---|---|
| **Research period** | 2023-11-01 – 2025-08-31; period used for strategy design and initial screening |
| **Validation period** | 2025-09-01 – 2026-06-30; period evaluated by the gate |
| **Locked period** (`holdout`) | 2026-07-01 – 2026-11-15; unseen data accessible exclusively to the second-exam code |
| **Research screen** | Early filter preventing research-unprofitable variants from consuming validation looks |
| **Gate** (`gate`) | Acceptance criteria evaluated on the validation period; first exam (`config/gate.toml`) |
| **Audit** (`audit`) | Code review of a gate-passing candidate verifying zero look-ahead leakage and strict spec fidelity |
| **Promotion** (`promote`) | Analyst decision advancing an audited candidate to the second exam |
| **Second exam** | Single-shot evaluation of a sealed, audited candidate on the locked holdout period |
| **Demo-ready** (`accepted`) | Candidate that has cleared the gate, audit, and second exam; produces `demoya_hazir.md` |

## Metrics

| Term | Definition |
|---|---|
| **bps** | Basis point: 0.01%. `14 bps = 0.14%` |
| **Net return** | Total portfolio return after deducting trading fees, slippage, and funding |
| **Gross price PnL** | Cumulative price return before fees and funding |
| **Sharpe** | Mean daily return divided by daily return volatility, annualized by √365 |
| **Max drawdown** | Peak-to-trough percentage decline in portfolio equity |
| **Trade** (`trade`) | Opening and closing a position in a single symbol; each basket leg is counted separately |
| **Entry bar** | Count of distinct bars on which at least one position opens; a simultaneous multi-leg basket counts as one |
| **Independent episode** (`episode`) | Count of distinct contiguous intervals during which the portfolio holds non-zero exposure |
| **Best-month share** | Fraction of total net profit attributable to the single strongest calendar month |
| **Cost stress** | Re-evaluation with trading fees and slippage multiplied by 1.5× |
| **Delay test** | Re-evaluation with signal execution delayed by 1 additional bar |
| **Deflated Sharpe** | Multiple-testing-adjusted Sharpe ratio; recorded strictly as a diagnostic metric |

## Market

| Term | Definition |
|---|---|
| **Perpetual (perp)** | Non-expiring futures contract anchored to spot prices via periodic funding payments |
| **Funding** | Periodic cash transfer between long and short holders (typically every 8 hours) |
| **Mark price** | Exchange fair-value reference price used for unrealized PnL and liquidation calculations |
| **Liquidation** | Forced position closure by the exchange when margin falls below maintenance requirements; a long liquidation produces forced selling |
| **Open interest (OI)** | Total outstanding open contract notional or quantity across the market |
| **Taker** | Order flow that removes resting liquidity immediately; incurs higher trading fees than maker orders |
| **Hedged pair** | Simultaneous long position in one symbol and short position in another; neutralizes broad directional beta at double the leg cost |
| **Cross-sectional** | Strategy ranking assets relative to one another at each point in time (e.g., long top performers, short laggards) |
