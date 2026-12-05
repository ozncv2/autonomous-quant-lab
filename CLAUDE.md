# algoritmic_hyblock

An autonomous, multi-agent algorithmic trading research system (Binance USDT-M perpetual futures). The orchestrator (`python -m lab cycle`) executes the next single queued step on each pass; analyst, developer, and auditor agent roles reside under `.claude/agents/`, and task prompts reside under `prompts/`. The project's purpose, architecture, history, risks, and roadmap are documented under `docs/` (start with `docs/README.md`).

## When asked "What is the latest status?"

Without modifying any files, read the following and produce a concise summary:

1. From `STATUS.md`, read the status line, counters, next task, gate-passing and demo-ready (`accepted`) candidates, and alerts. The status line is `RUNNING`, `PAUSED` (quota or error backoff), `IDLE` (no active tour; states how the last run finished), or `STOPPED` (`STOP` file present). If the status shows running while the "Last updated" timestamp is more than one hour old, flag that the system may be stalled.
2. The last 50 lines of `state/events.jsonl`: recent cycle activity, `error` events, and `brake` events.
3. The last 10 lines of `state/decisions.jsonl` and `state/summary.md`: recent analyst decisions and current research direction.
4. `git log --oneline -20`: each cycle produces a commit.
5. As needed, inspect `research/<H-id>/results/` for first-exam results, `research/<H-id>/demoya_hazir.md` for demo-ready candidates, and `state/data_quality.md` for data issues.
6. Read `EKSIKLER.md` and report the open-item count in the summary. Only describe the system as "complete" when zero open items remain.

Summarize the system state, hypotheses and trials over the past 24 hours, the best gate-passing candidate's validation Sharpe, net return, and max drawdown, demo-ready candidates, killed ideas and their causes, errors or pauses, and the analyst's current direction.

## Starting Tours

Run `python -m lab run --tours N` to execute N tours. To launch in the background on Windows, use `scripts\run_tours.cmd N`: it runs in a hidden window and continues even if the terminal or app closes; logs go to `H:\algoritmic_hyblock_data\logs\run.log`.
Creating a `STOP` file in the repository root halts execution before the next cycle. Delete `STOP` before restarting.

## Rules

- `config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md`, and `NOTLAR.md` are human-owned.
- Locked holdout test data (`H:/algoritmic_hyblock_locked`) is read exclusively by the gate; agents and exploratory scripts never access it.
- The project runs entirely on the `H:` SSD; no files, data, caches, or temporary outputs may be read from or written to the `G:` HDD.

## When New Data Arrives (Every Purchased Dataset)

Every acquired dataset must reach the analyst intact and complete. No table, exchange, variant, column, row, or date range may be dropped, merged, or summarized without approval; the analyst decides what to use. Any derived summary features are added alongside raw data, never in place of it.

1. First produce a complete inventory of the source: every endpoint, coin, exchange, variant, column, and date range. Use the vendor's own catalog or manifest when available.
2. Import everything in raw form. The importer must raise an error rather than silently skipping an unrecognized table or coin.
3. Verify against the vendor's catalog: row counts must match exactly for every key. For Hyblock, run `python -m lab data hyblock-verify`.
4. Document every dataset and column in `config/data_catalog.md`.
5. Never tell the user the data is "ready" or "100%" before verification matches. If anything must be excluded, ask the user first.

For new Hyblock files: `python -m lab data hyblock-fetch` (downloads from remote archive and verifies SHA-256), `python -m lab data hyblock-import`, `python -m lab data hyblock-verify`, `python -m lab data check`.
