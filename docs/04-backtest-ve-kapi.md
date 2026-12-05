# 4. Backtesting and Gate Criteria

## Strategy Contract

A strategy is a Python module (`research/<H-id>/strategy_v<N>.py`). At every bar close, using only data observable up to that instant, it outputs a **target portfolio weight** per symbol (`lab/harness/api.py`; see `templates/strategy.example.py`). A weight of `0.5` means "long 50% of equity"; `-0.5` means "short 50% of equity."

The Harness executes target weights at the **next bar open**. Intrabar stop-losses, limit orders, and custom fill prices are not supported. Specifications must therefore express every trading rule strictly as a bar-close decision executed at the subsequent bar open.

A single spec contains multiple **variants**: a pre-designated **lead candidate**, neighboring parameter variants, and **control variants** (placebos) designed to isolate whether the hypothesized mechanism actually drives returns. For example, in H-0025 the lead candidate was `guclu`, while the control variant `fiyat` used price action alone without Hyblock inputs.

## Simulation (`lab/harness/simulate.py`)

- **Cross-margin:** Single account with 10,000 USDT starting capital. The sum of absolute weights cannot exceed the spec's leverage cap (at most 100x). Per-symbol Binance leverage brackets are enforced.
- **Returns:** Positions are held from one bar open to the next bar open.
- **Missing bars:** Trading is disallowed on missing bars. Existing positions are carried forward, and the price change is booked onto the first valid interval after the gap.
- **Fees and slippage:** Every unit of turnover incurs a 0.05% taker fee plus 2 bps of slippage (`config/system.toml` `[trading]`). Maker fees are never assumed because there is no queue/fill simulator.
- **Funding:** Each funding settlement is applied to the position held at the exact settlement instant. Any payment coinciding with a bar open is charged to the pre-rebalance position carried into that open (fixed 2026-11-26).
- **Liquidation:** Maintenance margin is evaluated against the worst intrabar mark price. If equity breaches maintenance margin, the account is liquidated with a 0.5% liquidation fee and all subsequent bars are zeroed out.

### Cost Arithmetic

| Trade Structure | Round-Trip Cost | Under 1.5× Cost Stress |
|---|---|---|
| Single leg (open + close) | 2 × (5 + 2) = **14 bps** | 21 bps |
| Hedged pair (e.g., long ETH, short BTC) | 4 × 7 = **28 bps** | 42 bps |

Gross expected edge must clear these thresholds comfortably. The rule of thumb recorded in the Analyst's summary is that expected gross edge should be at least ~2× round-trip cost (`state/summary.md`).

## Evaluation Sequence (`lab/harness/runner.py`)

1. **Leakage check:** Strategy source is inspected via AST rules, and input data is truncated at multiple cutoffs to detect any retroactive change in historical outputs.
2. **Research screen:** The strategy runs on research-period bars, using the first validation bar open strictly for boundary valuation and funding settlement. If research net return fails the threshold, validation and stress metrics are not generated.
3. **Validation and stress tests:** Variants clearing the research screen are evaluated on the validation period and re-run under 1.5× trading costs and an additional 1-bar execution delay.
4. **Gate:** Each variant is evaluated against the gate rules, and its result card is saved to `research/<H-id>/results/RC-*.json`.

On each result card, `trades` counts per-symbol entries, while `closed_trades` counts trades closed within the period. Win rate and profit factor are attributed to the closing period. Mark-to-market PnL of open positions is reflected in period portfolio returns. Entry bars, transitions out of zero portfolio exposure, and profit concentration are recorded as diagnostic fields.

## Gate Criteria (`config/gate.toml`, human-owned)

All criteria apply to net returns after fees, slippage, and funding.

| Criterion | Threshold |
|---|---|
| Research net return | > 0 |
| Validation net return | > 0 |
| Validation Sharpe | ≥ 1.0 |
| Validation Sharpe / Research Sharpe | ≥ 0.5 |
| Max drawdown (worse of the two periods) | ≤ 25% |
| Economic observation sufficiency | Pre-specified per period in the spec |
| Validation statistical uncertainty | Evaluated over time blocks and trial count |
| Validation net return under 1.5× cost | > 0 |
| Profit retained under 1-bar execution delay | ≥ 0.5 |
| Validation net return excluding best month | > 0 |

Each new spec pre-registers its promotable variants and their promotion priority order, economic observation unit, time-block length, per-period sample floors, and family-wise error budget prior to validation. The first passing variant in promotion order proceeds to audit. Control variants are evaluated for comparison only; promotion eligibility is strictly governed by the spec's registered list. Historical result cards remain readable under prior gate semantics.

Statistical significance uses a one-sided sign test over UTC return blocks grouped to span the dependence horizon. Splitting one economic event into multiple legs does not inflate sample size. The rationale for the block length is documented in the spec, with inter-block sign independence taken as an explicit assumption. The decision incorporates a multiple-testing adjustment covering all trials recorded within the same development window. Deflated Sharpe is stored as a diagnostic field.

For any out-of-repo exploration that influences candidate selection, the operator records `scan_id`, `start`, `end`, `trials`, and `description` via `python -m lab record-exploration <file.json>`. Dates are UTC days. Each independent scan is registered once under its unique ID, and the selection penalty reflects all logged trials.

## Second Exam / Holdout Test (`lab/harness/holdout.py`)

Validation and audit bind to a deterministic candidate identity hashed from strategy source, spec, parameters, engine version, evaluation settings, and SHA-256-sealed market data. Historical data bundles are sealed locally via `python -m lab data seal`. Any candidate modified after approval cannot enter the exam. Newly arriving locked files complete the bundle while preserving the checksums of previously sealed files.

The independent exam runs on a fresh UTC window. `zones.evaluation_start` and `window.end` in `config/data.toml` are frozen prior to candidate validation. Universe selection, audit, and promotion must all finish before the exam window opens. Windows overlapping previous exams or logged exploratory scans are rejected, and locked boundaries for earlier months remain intact. The system waits until the evaluation period closes; once the operator imports the required local Parquet files, the exam evaluates net return, drawdown, sample sufficiency, and uncertainty criteria.

A passing candidate becomes `accepted` and generates `research/<H-id>/demoya_hazir.md`. A failing candidate becomes `rejected`. `holdout_v<N>.json` records the completed exam so the pipeline can advance without re-measuring prices.

## Known Simplifications

- Rebalancing costs caused by weight drift from price moves are not charged; only changes in target weights incur turnover fees (mildly optimistic).
- Leverage brackets are evaluated against initial capital rather than live equity.
- Slippage is fixed at 2 bps; market impact and partial fills are not modeled.
- The validation period spans 10 months: a zero-edge variant can still pass the gate with a small probability (`EKSIKLER.md` tolerates up to 8%). Because the legacy second exam required only net return > 0, an edge-free candidate could also clear it roughly one-third of the time. Multiplying the two probabilities reduces the false-positive rate substantially, though not to zero.
