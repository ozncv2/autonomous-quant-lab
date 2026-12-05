# 1. Purpose and Scope

## Project Objective

Discover **a robust trading strategy that remains profitable net of all trading costs** on Binance USDT-M perpetual futures markets, achieved through an autonomous multi-agent research loop operating without manual intervention.

The loop functions like a quantitative research desk:

1. The Analyst formulates an idea (hypothesis) and writes its testable specification (`spec`).
2. The Developer translates the specification into strategy source code.
3. The Harness backtests the strategy on historical data and evaluates the results against the gate.
4. The Analyst reviews the results and either kills the hypothesis or revises it.
5. Any candidate that passes the gate proceeds to the Auditor and then faces the second exam on untouched, locked holdout data.

**Example:** The Analyst hypothesizes that "price reverts after a large liquidation wave concludes on BTC." The Developer translates this into a rule: "hold a 24-hour long position when cumulative liquidations exceed a threshold and then subside." The Harness tests this rule over 2023–2026 data including fees, slippage, and funding. If the outcome fails the gate criteria, the idea moves to the graveyard and the Analyst moves on to the next hypothesis.

## Success Criterion: "Demo-Ready" Strategy

A candidate is classified as **demo-ready** once it passes the following four stages in sequence, producing `research/<H-id>/demoya_hazir.md`:

| Stage | Question | Implementation |
|---|---|---|
| Research screen | Is it profitable net of costs during the research period? | `lab/harness/runner.py` |
| Gate (first exam) | Is it also profitable, stable, and cost-resilient during the validation period? | `config/gate.toml`, `lab/gate.py` |
| Audit | Is the code free of look-ahead bias and faithful to the spec? | `.claude/agents/auditor.md` |
| Second exam (holdout) | On completely unseen locked data, is net return positive with max drawdown ≤ 25%? | `lab/harness/holdout.py` |

The target is modest but durable profitability. Per the owner's guidance, gates should be "reasonable," not overly restrictive. Any result that looks extraordinarily good is investigated first under suspicion of a bug.

## Out of Scope

- **Paper trading (forward demo) and live execution.** To be discussed separately once a demo-ready candidate is found.
- **Extending data back to 2020.** The window is fixed at 3 years (2023-11-01 – 2026-11-15); Hyblock also does not provide history older than 3 years.
- **Automated scheduling (cron/timers).** The owner initiates tours manually.
- **Container or OS-level isolation infrastructure (Docker, etc.).** Enforcement is performed at the file layer (see [Architecture](02-mimari.md)).
- **Databases.** All state is stored in plain files (JSON, JSONL, Markdown).
- Historical hypotheses are not re-run retroactively under newly adopted rules.

## Owner's Key Decisions

| Date | Decision |
|---|---|
| 2026-11-15 | Target a profitable strategy with reasonable gates. Update status hourly; maintain file-based tracking. |
| 2026-11-15 | Venue is Binance USDT-M. The repository may commit and push to `origin` after every cycle. |
| 2026-11-16 | Base resolution is 1-minute bars; leverage up to 100x; 10,000 USDT paper capital; Binance VIP 0 fees. |
| 2026-11-16 | Universe: top 20 Binance USDT-M perpetual contracts by volume (`config/universe.toml`). |
| 2026-11-16 | Practical setup: no Docker. Claude writes plans; Codex writes code. |
| 2026-11-19 | The Analyst does not write code, execute scripts, or perform direct data analysis (`NOTLAR.md`). |
| 2026-11-22 | Scope is a "demo-ready strategy"; second exam approved: locked-period net profit > 0 and max drawdown ≤ 25%, no Sharpe requirement. |
| 2026-11-23 | All new hypotheses must use at least one Hyblock dataset (`NOTLAR.md`). |
| 2026-11-26 | Hyblock directive clarified: supplementary datasets may be combined; strategies do not need to use all Hyblock tables or Hyblock exclusively. |
| Ongoing | All purchased data enters the system raw and complete; no subset is dropped or summarized without owner approval. |
| Ongoing | Do not wait for quota resets; start tours immediately when requested. |

## Roles and Responsibilities

- **Owner (human):** Starts tours, defines rules and thresholds (`config/*.toml`, `config/data_catalog.md`, `NOTLAR.md`), and procures data. The system never delegates operational chores to the owner—only decisions.
- **Agents:** Generate hypotheses, implement code, and audit candidates. They cannot write to human-owned files or read locked holdout data.
- **Deterministic code (`lab/`):** Selects the next task, runs backtests, applies gate rules, executes the second exam, and renders status reports. Only the human or a human-directed engineering session modifies this codebase.
