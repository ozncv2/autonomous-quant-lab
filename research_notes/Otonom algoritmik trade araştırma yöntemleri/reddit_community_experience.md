# Reddit community experience: independent algo-trading strategy research and LLM/agent-driven research loops (as of November 2026)

**Access status — read this first. NO REDDIT CONTENT WAS RETRIEVED. This file contains no findings, only a documented gap.**

On 2026-11-14 the built-in browser (the `mcp__Claude_Browser__*` tools) refused both Reddit hosts before any page loaded:

| Attempt | URL | Result (tool message) |
|---|---|---|
| 1 | `https://old.reddit.com/r/algotrading/search?q=backtest+live+overfitting&restrict_sr=on&sort=top&t=all` | "https://old.reddit.com is not allowed due to safety restrictions." |
| 2 | `https://www.reddit.com/r/algotrading/search/?q=backtest+live+overfitting&restrict_sr=1&sort=top&t=all` | "https://reddit.com is not allowed due to safety restrictions and cannot be opened in the Browser pane." |

This is a refusal at the tool level (a site block), not a login wall, CAPTCHA or bot check on Reddit's side: no Reddit page was ever rendered. As the assignment instructed for a refused site, the pass was stopped at that point. No workaround was attempted: no other browser, no mirrors or alternative front-ends, no search-engine caches, no web archives, no third-party Reddit APIs or dumps. Zero threads were read, so the target of 12 to 18 threads was not met (0 of 12).

Consequences for the report writer:

- Nothing in this file may be cited as Reddit evidence. Every "Cited Findings" block below is empty on purpose; nothing was filled in from memory, because thread URLs, dates and upvote counts could not be verified and would have been fabricated.
- Reddit is now blocked on all three routes tried in this project: WebSearch, WebFetch (earlier researchers, see `community_practice_and_tooling.md` lines 5, 45, 223 and `crypto_perp_research_and_data.md` line 357) and the built-in browser (this pass). The final report should state that Reddit was not covered, rather than imply community consensus from it.
- The only Reddit-derived item anywhere in the project notes is second-hand: `autonomous_agent_loop_engineering.md` line 277 (a practitioner blog citing a Reddit thread about an overnight agent loop that ran 91 review rounds and cost $200, figures labelled illustrative there). The underlying thread was not opened or verified in this pass.
- The one clean way to close this gap is for the owner to read the threads in their own browser and save the text (or a PDF/print of each thread) into this folder; a follow-up pass can then summarize from local files. The unexecuted search plan is recorded under each "Gaps" block below so that pass can start immediately.

## What do highly upvoted threads in r/algotrading and r/quant say about a sound research process and the most common reasons backtests fail live? Which validation steps do experienced members insist on (out-of-sample handling, walk-forward, Monte Carlo, paper-trading or incubation length, cost assumptions)?

### Takeaway
No Reddit evidence was collected: reddit.com and old.reddit.com were refused by the browser tool, so this question is unanswered from Reddit sources.

### Cited Findings
- None. No thread was read.

### Inferences
- None. There are no cited findings to infer from.

### Gaps
- Unanswered: what top-voted r/algotrading and r/quant threads name as the main reasons backtests fail live (overfitting, look-ahead, survivorship, cost and fill assumptions, regime change) and how they rank them.
- Unanswered: which validation steps experienced members treat as mandatory, and the concrete numbers they quote (out-of-sample share, number of walk-forward windows, Monte Carlo method, paper-trading or incubation length, fee and slippage assumptions).
- Unanswered: whether members disagree on walk-forward and Monte Carlo (useful versus ritual), and on how long incubation should be.
- Search plan not executed (subreddit-restricted, sorted by top for all time and for the past year, then by new): `backtest live`, `overfitting`, `walk forward`, `out of sample`, `monte carlo`, `paper trading how long`, `incubation`, `slippage commission`, `lessons learned` in r/algotrading, r/quant, r/quantfinance.
- Non-Reddit coverage of the same question exists in `quant_research_process_and_overfitting.md` and `community_practice_and_tooling.md`; those notes do not contain Reddit thread evidence.

## What do members report about generating many strategies automatically (genetic tools, large parameter sweeps, "strategy factories"): survival rates, pitfalls, and which filters helped?

### Takeaway
No Reddit evidence was collected: the site was refused, so survival rates, pitfalls and filters reported by Reddit members remain unknown from this pass.

### Cited Findings
- None. No thread was read.

### Inferences
- None. There are no cited findings to infer from.

### Gaps
- Unanswered: first-hand survival rates for mass-generated strategies (how many generated, how many passed robustness tests, how many survived incubation and live trading).
- Unanswered: member experience with strategy-generation tools (genetic builders, large parameter sweeps, "strategy factory" workflows) and the pitfalls they report (data-mining bias, multiple-testing, correlated survivors, fragile parameter peaks).
- Unanswered: which filters members say actually helped (out-of-sample ratio thresholds, parameter-plateau checks, cross-market or cross-timeframe tests, Monte Carlo drawdown limits, minimum trade counts).
- Search plan not executed: `genetic`, `strategy factory`, `StrategyQuant`, `Build Alpha`, `parameter sweep`, `data mining bias`, `thousands of strategies`, `multiple testing` in r/algotrading, r/quant, r/quantfinance, sorted by top and by new.

## First-hand reports from 2024-2026 of using LLMs or coding agents (ChatGPT, Claude Code, Codex, Cursor, autoresearch-style loops, multi-agent setups) to generate and backtest strategies, especially autonomously or continuously: setups, failures, successes, recommended guardrails, and overall community sentiment

### Takeaway
No Reddit evidence was collected: the site was refused, so there are no first-hand Reddit reports, guardrail recommendations or sentiment readings in these notes.

### Cited Findings
- None. No thread was read.

### Inferences
- None. There are no cited findings to infer from.

### Gaps
- Unanswered: concrete setups members describe (single agent versus multi-agent, loop cadence, how the backtest harness is protected from the agent, how results are logged).
- Unanswered: reported failures, in particular look-ahead bugs written by the agent, fabricated or over-optimistic result summaries, overfitting through repeated iteration against the same data, and token cost of long-running loops.
- Unanswered: reported successes, and whether any are backed by live or paper results rather than backtests only.
- Unanswered: guardrails members recommend (frozen harness, hold-out data the agent never sees, trial budgets, independent review of generated code) and whether they match this project's analyst / developer / deterministic gate / auditor design.
- Unanswered: overall sentiment in r/algotrading and r/quant toward LLM-generated strategies, and whether it differs from sentiment in r/ClaudeAI, r/ClaudeCode and r/LocalLLaMA.
- Search plan not executed: `ChatGPT strategy backtest`, `Claude Code backtest`, `LLM look-ahead`, `AI agent trading loop`, `autoresearch trading`, `Cursor backtest bug`, `multi-agent trading`, `LLM overfitting` in r/algotrading, r/quant, r/quantfinance, r/algotradingcrypto, r/ClaudeAI, r/ClaudeCode, r/LocalLLaMA, restricted to 2024-2026 where the search allows, sorted by top and by new.
- Only second-hand trace in the project: `autonomous_agent_loop_engineering.md` line 277 (blog citing a Reddit thread on runaway loop cost). Not verified against the thread here.

## What do crypto algo traders on Reddit say about liquidation heatmaps and liquidation levels (Hyblock, Coinglass), open interest and funding signals: any backtest evidence or critiques? What practical advice do they give for backtesting perpetuals (fees, funding, slippage)?

### Takeaway
No Reddit evidence was collected: the site was refused, so there is still no independent user evidence from Reddit on liquidation-heatmap, open-interest or funding signals, nor on perpetual-futures backtesting practice.

### Cited Findings
- None. No thread was read.

### Inferences
- None. There are no cited findings to infer from.

### Gaps
- Unanswered: whether any Reddit user has posted a backtest (positive or negative) of liquidation-level or liquidation-heatmap signals from Hyblock or Coinglass, and what critiques are raised (levels being estimated rather than observed, hindsight in heatmap rendering, data revisions, vendor marketing).
- Unanswered: member experience with open-interest and funding-rate signals, including which horizons and regimes they claim work or fail.
- Unanswered: practical perpetual-futures backtesting advice from members (taker and maker fee levels to assume, funding accrual at the correct timestamps, slippage and partial-fill modelling, mark price versus last price for stops and liquidations).
- This gap was already recorded by an earlier researcher and is unchanged: `crypto_perp_research_and_data.md` line 291 ("No independent user reports (Reddit/X) on backtesting Hyblock data were found") and line 357.
- Search plan not executed: `liquidation heatmap`, `Hyblock`, `Coinglass`, `liquidation levels backtest`, `open interest signal`, `funding rate strategy`, `perpetual backtest fees funding slippage` in r/algotrading, r/algotradingcrypto, r/quant, sorted by top and by new.

## How do members track experiments and monitor automated research or trading pipelines with lightweight means (logs, spreadsheets, Telegram or Discord notifications), and which numbers do they watch?

### Takeaway
No Reddit evidence was collected: the site was refused, so member practice on lightweight experiment tracking and monitoring is undocumented in these notes.

### Cited Findings
- None. No thread was read.

### Inferences
- None. There are no cited findings to infer from.

### Gaps
- Unanswered: how solo traders on Reddit record experiments (plain logs, CSV or spreadsheets, notebooks, git history) versus heavier experiment trackers, and what they say about the trade-off.
- Unanswered: how they monitor unattended pipelines (Telegram or Discord bots, email, heartbeat files) and which alerts they consider essential.
- Unanswered: which numbers they watch in practice (live versus backtest divergence, slippage versus assumption, drawdown versus Monte Carlo bounds, trade count, error and reconnect counts, data staleness).
- Relevance note for the writer: the owner wants lean, file-based monitoring with no database, so Reddit evidence for or against plain-file tracking would have been directly usable; none is available.
- Search plan not executed: `experiment tracking`, `monitoring bot telegram`, `discord alerts`, `logging live trading`, `spreadsheet journal`, `dashboard monitoring` in r/algotrading, r/quant, r/algotradingcrypto, sorted by top and by new.
