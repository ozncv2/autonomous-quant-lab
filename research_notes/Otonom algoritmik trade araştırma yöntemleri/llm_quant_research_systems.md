# LLM-agent systems for automated quantitative research and alpha mining (state as of November 2026)

Reading conventions for the report writer:

- **[SELF]** = number reported by the system's own authors, not independently verified. **[INDEP]** = produced by a third party (re-implementation, replication, audit, or GitHub user report).
- Dates are arXiv submission/revision dates or GitHub issue dates. Research was done on 2026-11-14.
- Numbers were extracted from arXiv HTML pages and GitHub pages with an automated reader. Where a source was internally inconsistent, that is flagged in-line. Re-check against the PDF before quoting a number in a publication.
- Name collisions to avoid: (a) *AlphaEvolve* is both a 2021 alpha-mining framework (Cui et al.) and DeepMind's 2025 evolutionary coding agent; (b) *QuantAgent* is both the 2024 self-improving alpha agent (Wang et al.) and a 2025 high-frequency multi-agent trading system (Xiong et al.); The Alpha Illusion audits the latter, and which of the two Profit Mirage tested was not verified; (c) *FinRobot* has two papers with different scope.

---

## 1. Which systems exist, and how are they built (agents/roles, loop, hypothesis generation, backtest feedback, memory)?

### Takeaway

Almost every alpha-mining system shares one skeleton: an LLM proposes a hypothesis, turns it into a constrained expression or code, a deterministic engine backtests it, metrics return as text feedback, and survivors enter a correlation-gated pool. The systems differ mainly in the search controller (bandit, MCTS, evolutionary trajectories, DAG retrieval) and in the memory design. By 2026 the frontier moved from adding agents toward constrained action spaces, rule-based admission gates, explicit search accounting, and backtesting the discovery process itself.

### Cited Findings

#### 1.1 Microsoft RD-Agent and R&D-Agent(Q)

- R&D-Agent-Quant (arXiv 2505.15155, first posted May 2025, accepted at NeurIPS 2025) describes itself as a data-centric multi-agent framework that automates full-stack quant R&D through joint factor and model optimization, split into a Research stage, a Development stage and a feedback step — [arXiv abstract](https://www.arxiv.org/abs/2505.15155), [RD-Agent README paper list](https://github.com/microsoft/RD-Agent)
- Five units: Specification (task context as background, data interface, output format and a Qlib execution environment; the LLM sees schema-level information only), Synthesis (next hypothesis from action-conditioned history), Implementation (the Co-STEER coding agent), Validation (factor dedup then Qlib backtest; models are paired with the current best factor set), Analysis (judges the hypothesis and result, promotes winners to the SOTA set, diagnoses failures, picks the next action) — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- Hypothesis prompt contents: prior trials (action, hypothesis, reason, factors, observation, evaluation, decision), the current SOTA trial with its feedback, and the last hypothesis with feedback. Prompt guidelines: 1–5 factors per generation, start simple and raise complexity gradually, restart after repeated failures to beat SOTA — [arXiv HTML v2, appendix E](https://arxiv.org/html/2505.15155v2)
- Memory is a hypothesis set, a feedback set and a per-action SOTA set (called a knowledge forest). In one clustering analysis 8 of 36 trials entered SOTA, spread over 5 of 6 clusters [SELF] — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- Co-STEER keeps a knowledge base of (task, code, feedback) triples for both successes and failures, retrieves the code of the most similar past task by embedding similarity, and orders tasks in a DAG where failed tasks get a higher complexity score so simpler tasks run first. Caps: 10 inner iterations per task, 600 s for implementation, 3,600 s for validation — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- Scheduler: contextual linear Thompson sampling over two arms (factor refinement vs model optimization) with an 8-dimensional metric state (IC, ICIR, Rank IC, Rank ICIR, ARR, IR, negative MDD, Sharpe) — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- Open-source entry points: `rdagent fin_quant`, `fin_factor`, `fin_model`, `fin_factor_report`. The README states Linux-only support, Docker as a requirement, LiteLLM as default backend, 15.4k stars, and a disclaimer that outputs are not ready-to-use for investment — [RD-Agent README](https://github.com/microsoft/RD-Agent)
- Documented defaults: `evolving_n` 10, `action_selection` one of bandit / llm / random (default bandit), Co-STEER `max_loop` 10, `fail_task_trial_limit` 20, factor execution timeout 3,600 s, default splits train 2008–2014, validation 2015–2016, test 2017 to 2020-08, TopkDropout top 50 with 5 dropped — [RD-Agent quant docs](https://rdagent.readthedocs.io/en/latest/scens/quant_agent_fin.html)

#### 1.2 AlphaAgent

- AlphaAgent (arXiv 2502.16789, 24 Feb 2025, revised 9 Jun 2025; cited as KDD 2025 in the QuantaAlpha README) is a three-agent closed loop: an Idea agent writes hypotheses (observations, knowledge, justification, specification) anchored on a user seed hypothesis; a Factor agent converts each hypothesis into several operator-based expressions and keeps a knowledge base of successful and failed factors categorized by failure mode; an Eval agent backtests and keeps an evaluation history that is fed back to the Idea agent — [arXiv HTML v2](https://arxiv.org/html/2502.16789v2), [QuantaAlpha README](https://github.com/QuantaAlpha/QuantaAlpha)
- Three regularizers: originality (AST similarity = node count of the largest common isomorphic subtree against an alpha zoo such as Alpha101), hypothesis alignment (two LLM-scored consistency terms, hypothesis-to-description and description-to-expression, weighted 0.5 each), and complexity (symbolic length, free-parameter count, log feature-count penalty). The paper does not report the filter thresholds or the weights — [arXiv HTML v2](https://arxiv.org/html/2502.16789v2)
- The public repository (435 stars at fetch time) now documents a uv / Tushare / AgentScope pipeline with a factor DSL; its README does not mention RD-Agent or Qlib — [AlphaAgent GitHub](https://github.com/RndmVariableQ/AlphaAgent)

#### 1.3 Alpha-GPT and Alpha-GPT 2.0

- Alpha-GPT (arXiv 2308.00016, v1 31 Jul 2023, v2 20 Sep 2025, EMNLP 2025 System Demonstration Track) is a human-AI interactive miner: a UI layer, an LLM agent layer, and an algorithmic backend (genetic-programming search enhancement, backtesting, selection, deployment) — [arXiv abstract](https://arxiv.org/abs/2308.00016), [arXiv HTML v2](https://arxiv.org/html/2308.00016v2)
- Workflow: Ideation (an idea polisher formalizes the researcher's idea using a database of literature and data-field specs), Implementation (an LLM writes seed expressions that genetic programming then evolves), Review (an analyst agent runs the backtest and explains the top alphas in natural language; the human steers the next round) — [arXiv HTML v2](https://arxiv.org/html/2308.00016v2)
- Knowledge library: Kakushadze's 101 alphas plus a proprietary alpha base, each decomposed into explained sub-expressions, embedded with BGE-M3 and indexed with Faiss; a hierarchical RAG walks from categories to data-field descriptions to control context size — [arXiv HTML v2](https://arxiv.org/html/2308.00016v2)
- Alpha-GPT 2.0 (arXiv 2402.09746, Feb 2024, self-described draft) extends the idea to three SOP-driven agents: alpha mining, alpha modeling, alpha analysis. Each has its own memory (annotated alpha base and experiment logs; a model zoo; a financial knowledge graph). It reports no experiments — [ar5iv HTML](https://ar5iv.labs.arxiv.org/html/2402.09746), [arXiv abstract](https://arxiv.org/abs/2402.09746v1)

#### 1.4 QuantAgent (Wang, Yuan, Ni, Guo; self-improving LLM)

- QuantAgent (arXiv 2402.03755, Feb 2024) uses two loops. Inner loop: a writer LLM and a judge LLM iterate on a draft, both retrieving from a knowledge base, until a score threshold or an iteration cap. Outer loop: the answer is tested in the real environment (backtest) and the result, including unsuccessful experiences, is written back to the knowledge base — [ar5iv HTML](https://ar5iv.labs.arxiv.org/html/2402.03755), [arXiv abstract](https://www.arxiv.org/abs/2402.03755)
- Each knowledge-base record holds the trading idea, implementation code, performance metrics and reviews; retrieval is embedding-based but the embedding model and top-k are not specified — [ar5iv HTML](https://ar5iv.labs.arxiv.org/html/2402.03755)
- The paper frames self-improvement as an MDP and claims sublinear Bayesian regret under assumptions (implicit Bayesian inference by the LLM, pessimistic value iteration, linear MDP) — [ar5iv HTML](https://ar5iv.labs.arxiv.org/html/2402.03755)

#### 1.5 LLM + MCTS formulaic alpha mining

- "Navigating the Alpha Jungle" (arXiv 2505.11122, May 2025, v3 Nov 2025; Shi, Duan, Li) treats mining as tree search. A node is one formula plus its multi-dimensional score vector and refinement history; the LLM receives the node's lineage (parent, children, siblings) as context — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- Feedback is a five-dimension score: effectiveness (RankIC), stability (RankIR), turnover, diversity (max correlation with the pool) and an LLM-judged overfitting risk. The dimension to refine is sampled so that weaker dimensions are more likely; the LLM first writes a refinement suggestion, then a new formula; three parameter sets are proposed per formula and the best is kept — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- Memory is the Alpha Zoo: admitted formulas serve as few-shot exemplars, with the most correlated half filtered out first — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)

#### 1.6 Chain-of-Alpha

- Chain-of-Alpha (arXiv 2508.06312, v1 8 Aug 2025, v2 28 Aug 2025) proposed a dual-chain design: a Factor Generation Chain that produces seed factors and a Factor Optimization Chain that refines them with backtest feedback and prior optimization knowledge. The arXiv record shows the paper as withdrawn by the author and removed by arXiv administrators, so the full text is not available — [arXiv abstract](https://arxiv.org/abs/2508.06312), [alphaXiv overview](https://www.alphaxiv.org/overview/2508.06312)
- A later paper (Alpha-R1) still cites it as a dual-chain architecture that generates seed factors and refines them iteratively with backtesting feedback — [Alpha-R1 arXiv HTML](https://arxiv.org/html/2512.23515v1)

#### 1.7 AlphaForge (non-LLM reference point)

- AlphaForge (arXiv 2406.18394, June 2024; AAAI 2025, vol. 39(12), pp. 12524–12532) is not LLM-based. A generator network maps noise to formulas in reverse Polish notation and is trained by gradient descent against a frozen surrogate predictor of factor fitness; fitness is zero when a formula is invalid or too correlated with the factor zoo — [arXiv HTML v5](https://arxiv.org/html/2406.18394v5), [AAAI proceedings](https://ojs.aaai.org/index.php/AAAI/article/view/33365)
- Its second stage is a dynamic combination model: each day it recomputes recent IC and ICIR per factor, keeps factors above thresholds, takes the top N, and refits a linear regression to produce a combined signal — [arXiv HTML v5](https://arxiv.org/html/2406.18394v5)
- Code: [github.com/DulyHao/AlphaForge](https://github.com/DulyHao/AlphaForge)

#### 1.8 QuantaAlpha

- QuantaAlpha (arXiv 2602.07085, v1 6 Feb 2026, v2 22 Apr 2026, v3 18 May 2026) treats each end-to-end mining run as a trajectory and evolves trajectories. Agents: an initialization agent that plans 10 diverse directions, an idea agent, a factor agent (hypothesis to description to symbolic expression to AST to code, 3 expressions per hypothesis, with an LLM repair step), an LLM consistency verifier, and an evaluation agent — [arXiv HTML v1](https://arxiv.org/html/2602.07085v1), [arXiv abstract with version history](https://arxiv.org/abs/2602.07085)
- Mutation localizes the decision step that most hurt the terminal reward through self-reflection, freezes the prefix, rewrites that step and regenerates the rest. Crossover merges segments that repeatedly contributed to high reward from several parent trajectories — [arXiv HTML v1](https://arxiv.org/html/2602.07085v1)
- Memory: trajectory lineage plus per-trajectory summaries (observations, hypothesis evaluation, decision, recommendations); successful trajectories act as demonstrations — [arXiv HTML v1](https://arxiv.org/html/2602.07085v1)
- Repository: 1.7k stars, a web UI, factors saved to JSON library files, Qlib data; acknowledges RD-Agent, AlphaAgent and Qlib — [QuantaAlpha GitHub](https://github.com/QuantaAlpha/QuantaAlpha)

#### 1.9 FinRobot and TradingAgents (analysis and decision pipelines, not discovery loops)

- FinRobot (arXiv 2405.14767, May 2024) is a four-layer agent platform: financial AI agents with chain-of-thought decomposition, financial LLM algorithms, an LLMOps layer with a scheduler that picks the LLM per task, and a multi-source foundation-model layer. Demonstrated applications are a market forecaster and a document analysis and report generator. A second paper (arXiv 2411.08804) targets equity research and valuation — [FinRobot arXiv HTML](https://arxiv.org/html/2405.14767v1), [FinRobot equity research paper](https://arxiv.org/html/2411.08804v1)
- TradingAgents (arXiv 2412.20138, v1 28 Dec 2024, v7 3 Jun 2025) simulates a trading firm: fundamental, sentiment, news and technical analysts; bull and bear researchers who debate; a trader; a risk team; a portfolio manager who approves or rejects. It produces per-ticker trading decisions, not new strategies — [arXiv abstract](https://arxiv.org/abs/2412.20138), [TradingAgents README](https://github.com/TauricResearch/TradingAgents)
- TradingAgents memory: every run appends its decision to a persistent markdown log; on later runs, decisions past their holding period are settled against realized return and benchmark alpha and each gets a short reflection that the portfolio manager reads. The repository had about 122.6k stars and version 0.7.1 at fetch time — [TradingAgents README](https://github.com/TauricResearch/TradingAgents)

#### 1.10 AlphaEvolve / OpenEvolve-style evolutionary program search applied to trading

- DeepMind's AlphaEvolve (arXiv 2506.13131, 16 Jun 2025) is a general evolutionary coding agent that edits code and is steered by one or more automated evaluators; it is not finance-specific — [arXiv abstract](https://arxiv.org/abs/2506.13131)
- The 2021 AlphaEvolve (Cui et al., SIGMOD 2021) is an unrelated AutoML-style framework for discovering a new class of alphas — [arXiv HTML](https://arxiv.org/html/2103.16196v2)
- OpenEvolve is an open-source implementation that combines LLM ensembles, MAP-Elites and island populations with ring migration; a sample configuration uses population 500, 5 islands and migration every 20 iterations (taken from search snippets of the repository and docs, not opened directly) — [OpenEvolve repository](https://github.com/algorithmicsuperintelligence/openevolve/releases)
- pwb-alphaevolve (132 stars) ports the pattern to trading: seed strategies with EVOLVE-BLOCK markers, an LLM that emits JSON diffs, a Backtrader evaluator reporting Sharpe, CAGR, Calmar and drawdown, SQLite persistence with a hall of fame, optional MAP-Elites niches. The README describes no train/test split and no overfitting safeguard beyond a walk-forward evaluator — [pwb-alphaevolve GitHub](https://github.com/paperswithbacktest/pwb-alphaevolve)
- MadEvolve (arXiv 2605.23007, 21 May 2026) applies a cosmology-born evolution framework to BTCUSD 1-minute trading: sample a parent from a program database, retrieve inspiration programs, prompt an LLM (about 70% targeted diff patches, 30% full rewrites), backtest, insert back. Population: MAP-Elites grid indexed by code length, embedding diversity and score; 5 islands in a ring, migration every 5 generations at 10%; a global elite archive; a five-model LLM ensemble — [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)
- AlgoEvolve (arXiv 2606.26173, 24 Jun 2026) is bi-level: an inner loop evolves Python strategies with the LLM as mutation operator, and an outer loop evolves a four-gene prompt genome (mutation, focus, constraints, reasoning); the outer LLM reads failure rates and stagnation signals and injects diversity to escape zero-trade stagnation — [AlgoEvolve arXiv HTML](https://arxiv.org/html/2606.26173)
- QuantEvolve (arXiv 2510.18569, 21 Oct 2025, Qraft Technologies) combines quality-diversity search with hypothesis-driven generation. Roles: a data agent (schema and strategy-category list), a research agent (hypothesis with rationale, objectives, expected insights, risks, experiment ideas), a coding team (Zipline backtests), an evaluation team that extracts insights. Insights accumulate each generation and are curated every 50 generations — [QuantEvolve arXiv HTML](https://arxiv.org/html/2510.18569v1)
- Autoresearch-style forks apply Karpathy's keep-or-revert loop to trading. `ilasek/trading-autoresearch` uses plain files as state: a human-edited `program.md`, an agent manual, a frozen CI-enforced `engine/`, agent-writable `strategies/candidates/`, a promotion-gated champion file, `experiments/trials.jsonl`, `journal.md` and a distilled `learnings.md` that agents read before each hypothesis — [trading-autoresearch GitHub](https://github.com/ilasek/trading-autoresearch)
- `Nunchi-trade/auto-researchtrading` (731 stars) lets a Claude Code skill edit a single `strategy.py` against Hyperliquid perpetual data (BTC, ETH, SOL hourly bars with funding rate), commits when the score improves and hard-resets otherwise, with the git history as the experiment log — [auto-researchtrading GitHub](https://github.com/Nunchi-trade/auto-researchtrading)

#### 1.11 Newer systems from 2026

- SEADS (inside "Agentic Empirical Asset Pricing: Methodological Foundations", arXiv 2609.00731, Pan, Ding, Giesecke, 1 Sep 2026): a Planner emits one structured seed per slot (explore or exploit type, theme, variables, mechanism, complexity tier); one Proposer instance per seed writes the spec and formula and sees only prior attempts that share a variable with its seed; an implementation agent runs it in a sandbox behind a look-ahead firewall with up to two LLM repairs; an LLM alignment checker traces formula against rationale; a rule-based nine-check gate decides admission; a Reflector distills capped natural-language lessons. Memory has three tiers: building-block statistics, every past attempt with the stage it reached, and lessons — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- "Beyond Prompting" (arXiv 2603.14288, Huang and Fan, 15 Mar 2026): five modules — a constrained hypothesis generator over interpretable primitives with bounded expression depth, a deterministic execution layer, a unified evaluator, a gatekeeper (promote, hold or retire), and a memory and policy update; each round's experiment record is the agent's state — [Beyond Prompting arXiv HTML](https://arxiv.org/html/2603.14288v1)
- "From Hypotheses to Factors: Constrained LLM Agents in Cryptocurrency Markets" (arXiv 2604.26747, 29 Apr 2026): the agent (GPT-5.4, fixed system prompt) reads an append-only trace (per candidate: hypothesis, rationale, recipe, metrics, interpretation, next-round decision; plus hold and good pools), proposes falsifiable hypotheses typed as exploratory or exploitative, and maps them to recipes in a point-in-time factor DSL; a deterministic engine enforces fixed splits, gates, costs and portfolio tests; five search rounds — [arXiv abstract](https://arxiv.org/abs/2604.26747), [arXiv HTML](https://arxiv.org/html/2604.26747)
- Gençay's discovery platform ("What survives honest evaluation?", arXiv 2608.27734, 27 Aug 2026): the LLM never writes code; it composes a strategy through a validated tool loop (add feature, add node, add signal term, select strategy, set combination, finalize) with each call checked against schemas and allow-lists; every candidate passes through a single evaluation function that writes a trial ledger — [arXiv HTML](https://arxiv.org/html/2608.27734)
- Hubble (arXiv 2604.09601, April 2026): DSL-constrained LLM generator, three-layer AST validation sandbox (node-type whitelist, depth and node limits, registered operators and variables), deterministic evaluation, dual-channel RAG (positive templates for under-covered mechanisms, negative templates for crowded ones), family-aware scoring, archival feedback. The next round receives top formulas with scores, error summaries, and lists of over- and under-explored families — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601)
- FactorMiner (arXiv 2602.14670, KDD 2026): mining packaged as an agent skill with 60+ GPU operators and a validation pipeline; an experience memory with three parts — mining state (library size, recent admissions, saturation signals), structural experience (recommended directions and forbidden directions), and strategic insights; a five-step loop (retrieve memory, guided generation, multi-stage evaluation, library update, memory evolution) that the paper calls the Ralph Loop — [FactorMiner arXiv HTML](https://arxiv.org/html/2602.14670)
- AlphaMemo (arXiv 2606.20625, v2 22 Oct 2026): memory is a statistical table keyed by (parent factor category, edit motif), where motifs are derived from AST differences between parent and child. Each cell stores valid transition count, mean and variance of a residual credit (child quality minus the mean for children of parents in the same quality bucket), and admitted/rejected counts. It stores numbers, not natural-language lessons — [AlphaMemo arXiv HTML](https://arxiv.org/html/2606.20625)
- AlphaPROBE (arXiv 2602.11917, Feb 2026): the factor pool is a DAG (nodes are factors, edges record derivation; dropped factors stay to preserve topology). A Bayesian retriever picks parents; an analyst agent proposes modifications from the parent's full ancestral trace, an execution agent writes the expression, a validator checks syntax — [AlphaPROBE arXiv HTML](https://arxiv.org/html/2602.11917v1)
- AgonAlpha (arXiv 2608.11250, 4 Aug 2026): three components — proposer, fresh-context reviewer, pending-aware scheduler. The proposer writes a hypothesis, generates 16 candidate formulas and runs a halving tournament; the reviewer receives only the work directory and platform docs, may re-run simulations, and verified fabrication sets the score to zero. Its prompt-economy principle is to maximize artifact value per prompt line and handoff: two role prompts of 57 and 44 lines — [AgonAlpha arXiv HTML](https://arxiv.org/html/2608.11250)
- AlphaSchema (arXiv 2607.26642, 29 Jul 2026): searches a structured space of trading semantics (schema plans with Event, Context, Qualities, Direction, Output); the LLM only translates plans into factors, and a surrogate model over the semantic space balances global exploration, surrogate-guided exploitation and local mutation — [AlphaSchema arXiv abstract](https://arxiv.org/abs/2607.26642)
- AlphaDiverse (arXiv 2609.29014, 24 Sep 2026): names research path collapse (long loops returning to a few mechanisms that already worked) and post-trains local Planner and Realizer agents with a reward for both predictive quality and diversity — [AlphaDiverse arXiv abstract](https://arxiv.org/abs/2609.29014)
- AlphaAgentEvo (ICLR 2026 poster): an agentic reinforcement-learning framework with a hierarchical reward (valid tool calls first, then steady performance gains); the authors claim a 4B-parameter model beats LLM-driven evolution with closed-source reasoning models [SELF] — [ICLR 2026 poster page](https://iclr.cc/virtual/2026/poster/10007685)
- XALPHA (arXiv 2607.08332, v3 15 Oct 2026): a memory-driven loop that derives hypotheses from financial reports, implements and validates factors, refines them by code evolution, and consolidates results into persistent memory that routes the next cycle (abstract only) — [alphaXiv overview](https://www.alphaxiv.org/overview/2607.08332)
- AlphaCrafter (arXiv 2605.05580): a Miner that expands the factor pool, a Screener that builds regime-conditioned ensembles, and a Trader (search snippet only) — [arXiv abstract](https://arxiv.org/abs/2605.05580)
- Kou et al., "Automate Strategy Finding with LLM in Quant Investment" (arXiv 2409.06289, v1 Sep 2024, v4 Nov 2025): LLM-generated factors, multi-agent multimodal evaluation with category balance, and dynamic weight optimization — [arXiv abstract](https://arxiv.org/abs/2409.06289)
- A September 2026 survey groups factor-mining systems as generative (FAMA, Alpha-GPT), collaborative (FactorMAD, AlphaLogics), self-evolving (FactorMiner, XALPHA, AlphaAgentEvo, QuantaAlpha) and tool-augmented (LLM-MCTS, AlphaPROBE, Hubble), and lists RD-Agent(Q), QuantEvolve and AlphaCrafter under strategy research — [Agentic Quantitative Trading survey](https://arxiv.org/html/2608.31041)

### Inferences

- The stateless-agent plus file-state design is not unusual in 2026. SEADS (attempt log, lessons, library), the crypto constrained-agent paper (append-only trace as the agent's state), Beyond Prompting (round record as state), AgonAlpha (frozen artifacts in a work directory) and trading-autoresearch (jsonl, journal, learnings files) all make a log the agent's only state.
- The planned analyst / developer / deterministic gate / auditor split maps closely onto SEADS (Planner and Proposer / implementation agent / validation gate / firewall and alignment checker) and onto Gençay's platform. None of the surveyed systems has a role dedicated to code-level leakage audit by an LLM; where look-ahead is controlled, it is controlled by a deterministic AST firewall or by a restricted DSL.
- Systems that let the LLM write free Python (RD-Agent(Q), QuantEvolve, MadEvolve, autoresearch forks) are the ones with documented leakage or simulator-exploit problems (see section 4). Systems that restrict the LLM to a DSL or tool calls trade expressiveness for auditability.
- TradingAgents and FinRobot are relevant only as sources for memory mechanics (deferred outcome settlement, reflection log) and as cautionary evaluation cases, not as research-loop designs.

### Gaps

- Chain-of-Alpha's full text is unavailable (withdrawn), so chain steps, thresholds and results could not be verified.
- XALPHA, AlphaCrafter, AlphaSchema, AlphaDiverse and AlphaAgentEvo were read at abstract level only; memory formats and thresholds are unknown.
- No code repository was found for Hubble, FactorMiner, AgonAlpha, SEADS, AlgoEvolve or the crypto constrained-agent paper. Gençay released evaluation code and run manifests on Zenodo but not the discovery platform — [arXiv HTML](https://arxiv.org/html/2608.27734)
- The AlphaAgent repository appears to have been restructured; whether the published paper's code path still exists there was not verified.

---

## 2. How do they prevent repeated ideas, enforce originality, control complexity, and counter alpha decay or crowding?

### Takeaway

Duplicate control is layered in the better systems: exact-duplicate fingerprints, structural similarity on expression trees, and a hard correlation cap against the existing pool, most often 0.7. Alpha decay is addressed mostly by re-selection or re-discovery over time rather than by anything inside the generation step, and independent tests show that high admission counts without novelty are worth little.

### Cited Findings

#### Correlation and structural gates (numeric thresholds)

- RD-Agent(Q): a new factor is redundant only if its maximum time-averaged cross-sectional correlation with any SOTA factor is at least 0.99, so only near-identical factors are removed — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- AlphaAgent and QuantaAlpha: AST similarity as the size of the largest common isomorphic subtree against an alpha zoo; over-similar candidates are rejected and rewritten. Neither paper reports the numeric threshold — [AlphaAgent arXiv HTML](https://arxiv.org/html/2502.16789v2), [QuantaAlpha arXiv HTML v1](https://arxiv.org/html/2602.07085v1)
- QuantaAlpha pool: candidates sorted by Rank IC on the 2021 validation year and admitted greedily only if absolute correlation with every pool member is below 0.7; the pool is capped at 50% of all factors mined so far — [QuantaAlpha arXiv HTML v3](https://arxiv.org/html/2602.07085v3)
- LLM+MCTS Alpha Zoo: RankIC at least 0.015, RankIR at least 0.3, daily turnover at most 1.6, maximum correlation with the zoo below 0.8, checked after each tree finishes — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- LLM+MCTS frequent subtree avoidance: formulas are abstracted by stripping parameter values; the 3 most frequent closed root-level subtrees in the zoo form a forbidden set that new formulas must avoid, recomputed whenever the zoo changes — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- FactorMiner: IC threshold 0.04 and correlation threshold 0.5 for A-shares, plus within-batch dedup. Replacement rule: a candidate replaces a library factor when its IC is at least 0.10, at least 1.3 times the incumbent's IC, and it collides with exactly one library factor — [FactorMiner arXiv HTML](https://arxiv.org/html/2602.14670)
- AlphaMemo: syntactic duplicates are logged but update neither credit nor failure counts; admission needs absolute ICIR of at least 0.10 and maximum absolute pool correlation of at most 0.70 — [AlphaMemo arXiv HTML](https://arxiv.org/html/2606.20625)
- AlphaPROBE: admit if absolute ICIR exceeds 0.10 and either the child improves on its parent or its maximum absolute correlation with the pool is below 0.70; pool capacity 50, factor length limit 40 — [AlphaPROBE arXiv HTML](https://arxiv.org/html/2602.11917v1)
- AgonAlpha: in-pipeline self-correlation gate at 0.85 before ranking, against the WorldQuant BRAIN platform's 0.70 passing boundary; redundancy against submitted ancestors is advisory only — [AgonAlpha arXiv HTML](https://arxiv.org/html/2608.11250)
- SEADS gate, in order: duplicate fingerprint (exact match on count, mean, standard deviation, percentiles and a value hash); self-collapse (final formula correlates at least 0.95 with a plain rank of one of its own inputs); coverage at least 0.5; Rank-IC t-statistic; regime consistency; novelty (mean monthly Spearman correlation below 0.7 against a reference panel and the admitted library); partial-IC t at least 1.0 against the 5 most correlated controls; Fama–MacBeth t at least 1.0; sign agreement of the three estimates — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- SEADS checks novelty against a disclosed reference set rather than only a run's own candidates, to avoid circularity; a Planner backstop substitutes fresh variables when the same variable pair is retried repeatedly — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- Hubble: duplicate detection (16 duplicate errors in a 104-evaluation run), a cap of 2 selected formulas per family, penalties for crowding, near-duplication and family concentration, and a novelty bonus; the prompt requires coverage of six families. Numeric weights are not disclosed — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601)
- AlphaForge: fitness is forced to zero if the maximum absolute correlation with the zoo exceeds a manually set threshold, plus diversity penalties in one-hot and hidden space — [AlphaForge arXiv HTML v5](https://arxiv.org/html/2406.18394v5)

#### Complexity control

- AlphaAgent and QuantaAlpha penalize symbolic length, free-parameter count and the number of base features; QuantaAlpha reports limits of 200–250 characters and 4–6 base features (two appendices disagree) — [AlphaAgent arXiv HTML](https://arxiv.org/html/2502.16789v2), [QuantaAlpha arXiv HTML v3](https://arxiv.org/html/2602.07085v3)
- MadEvolve caps tunable constants at 15–20 per candidate, declared as upper-case constants; the cap was adopted after pilot runs overfit — [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)
- LLM+MCTS has the LLM score overfitting risk from formula complexity, parameter count and refinement history at temperature 0.1; the mapping to a numeric scale is not specified — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- The crypto constrained-agent DSL requires at least one time-series or nonlinear transform and keeps recipes shallow; Beyond Prompting bounds expression depth under a fixed grammar — [crypto agents arXiv HTML](https://arxiv.org/html/2604.26747), [Beyond Prompting arXiv HTML](https://arxiv.org/html/2603.14288v1)
- Hubble limits expression depth and node count in its AST sandbox — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601)

#### Alpha decay and crowding

- AlphaAgent's thesis is that unregularized LLM mining homogenizes factors, producing crowded signals and faster decay. Its decay figure shows Alpha158, genetic-programming and RSI factors falling from IC of roughly 0.022–0.036 to near zero over five years on CSI 500, while its own 15 alphas hold near 0.02 [SELF] — [AlphaAgent arXiv HTML](https://arxiv.org/html/2502.16789v2)
- AlphaForge argues factor effectiveness is cyclical and re-selects and re-weights factors daily; the argument is qualitative, with no direct decay experiment — [AlphaForge arXiv HTML v5](https://arxiv.org/html/2406.18394v5)
- The AEAP paper tests re-discovery directly: the whole discovery loop is re-run at historical decision dates (annual re-discovery, 4-month refit). All five discovery systems beat a no-discovery floor (Sharpe 0.62) with rolling Sharpe of 0.82–0.96; SEADS reached 0.96 rolling versus 0.71 for its static arm. Figures are gross of costs [INDEP for the four re-implemented baselines, SELF for SEADS] — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- The same paper warns that crowding could follow if many actors deploy similar discovery systems — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- An RD-Agent maintainer, answering a user whose factor ICs fell below 0.01 after moving the windows to 2017–2025, replied that this is expected and that sub-0.01 single-factor ICs are common after 2020 — [RD-Agent issue #1315, Dec 2025](https://github.com/microsoft/RD-Agent/issues/1315)
- Independent re-implementation shows admission volume is a poor proxy for value: Beyond Prompting admitted about 94 factors but their mean pairwise absolute correlation of 0.281 implies an effective independent count of about 3.46; the authors conclude performance is cheap without novelty [INDEP] — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- AlphaDiverse names research path collapse as a failure mode of long loops; a 2026 survey warns that repeated selection may favor the same agents and reduce strategy diversity — [AlphaDiverse arXiv abstract](https://arxiv.org/abs/2609.29014), [Agentic Quantitative Trading survey](https://arxiv.org/html/2608.31041)

### Inferences

- A correlation cap near 0.7 against the existing library is the de facto standard (SEADS, AlphaMemo, AlphaPROBE, QuantaAlpha); RD-Agent(Q)'s 0.99 only removes clones. For a strategy-level system the analogous measure is correlation of return or position streams against the registry, and it should also be computed against the graveyard so that a killed idea cannot re-enter under a new name.
- An output fingerprint (hash of the signal or position series) catches duplicates that differ only in code, which matters when stateless agents re-derive the same idea each cycle. SEADS's self-collapse check has a strategy analogue: test whether a new strategy is just a re-expression of a single known driver.
- Negative memory is as important as positive memory for originality: forbidden directions (FactorMiner), negative RAG (Hubble), frequent-subtree bans (MCTS) and variable-pair backstops (SEADS) are all ways of feeding the graveyard into generation. A graveyard that is only written and never injected into the analyst's context will not prevent repeats.
- None of the surveyed systems measures crowding against the market (for example, overlap with public factor libraries beyond Alpha101 or with widely used crypto signals). The only decay defense with independent evidence is periodic re-discovery plus refit.

### Gaps

- No source quantifies how well AST similarity predicts return correlation, so its value as a pre-backtest filter is unproven.
- Thresholds for AlphaAgent's and QuantaAlpha's AST gates are not published.
- No evidence was found on decay rates of LLM-mined signals in live trading; all decay evidence is backtest-based.

---

## 3. How do they schedule exploration versus exploitation, and when do they abandon a research direction?

### Takeaway

Scheduling ranges from a two-arm bandit (RD-Agent(Q)) through MCTS with small per-tree budgets, DAG retrieval with depth and reuse penalties, and quality-diversity islands, to explicit explore/exploit slot typing by a planner. Abandonment is usually implicit (budget exhaustion or penalties); the most principled explicit rules are budget-extension-on-improvement, support-gated vetoes, bounded rescue of near-misses only, and stopping when the multiple-testing threshold overtakes the running best.

### Cited Findings

#### Scheduling mechanisms

- RD-Agent(Q): contextual linear Thompson sampling chooses between factor and model work each round. In a 12-hour run with o3-mini the bandit produced 44 loops, 24 valid, 8 SOTA selections, versus 33 / 20 / 5 for LLM-chosen and 33 / 19 / 7 for random scheduling [SELF] — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- LLM+MCTS: UCT with exploration weight 1, where a node's value is the maximum score in its subtree rather than the mean; any internal node can be expanded through a virtual expansion action — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- AgonAlpha: pending-aware progressive-widening MCTS across lineages (widening constant 1.0, exponent 0.5, UCB constant 10.0); rewards are population percentiles on a 0–10 scale, frozen at completion; a root fallback prevents starvation — [AgonAlpha arXiv HTML](https://arxiv.org/html/2608.11250)
- AlphaPROBE: parent selection multiplies a quality prior by a depth penalty (0.95 per level) and a retrieval penalty (0.90 per prior retrieval), then by a likelihood based on value, semantic and syntactic diversity for leaves, or on average child gain and sparsity for non-leaves — [AlphaPROBE arXiv HTML](https://arxiv.org/html/2602.11917v1)
- AlphaMemo: 180 warmup attempts with uniform motif sampling; afterwards random exploration with probability 0.35, otherwise four motifs are sampled and scored by a ledger term, a confidence-weighted residual term and a failure penalty; a confidence gate discounts low-support or high-variance cells — [AlphaMemo arXiv HTML](https://arxiv.org/html/2606.20625)
- SEADS: the Planner types each slot as explore or exploit, with about 70% defaulting to explore — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- QuantEvolve: one island per strategy category plus a buy-and-hold island; a parent is drawn either from the feature map (best) or from the whole island (diverse) with mixing weight 0.5; each parent comes with two best, three diverse and two random cousins; the top 10% of each island migrate to neighbors periodically. Feature map dimensions: strategy category, trading frequency, maximum drawdown, Sharpe, Sortino, total return; a cell is replaced only by a better strategy — [QuantEvolve arXiv HTML](https://arxiv.org/html/2510.18569v1)
- MadEvolve: 5 islands in a ring, migration every 5 generations at 10%, MAP-Elites over code length, embedding diversity and score — [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)
- AlphaSchema: a surrogate model over the semantic plan space balances global exploration, surrogate-guided exploitation and local mutation (abstract only) — [AlphaSchema arXiv abstract](https://arxiv.org/abs/2607.26642)
- Hubble feeds lists of over-explored and under-explored families into the next round's prompt — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601)
- MadEvolve reports per-model improvement rates over 4,559 evolved programs: 40.2% (Gemini 3 Pro), 33.0% (Claude Opus 4.6), 30.9% (Gemini 3 Flash), 12.6% (o4-mini), 8.2% (GPT-5.2); the authors recommend diverse ensembles because no single model dominated lineages [SELF] — [MadEvolve arXiv HTML, later sections](https://arxiv.org/html/2605.23007v1)

#### Abandonment and stopping rules

- LLM+MCTS: each tree starts with a budget of 3 expansions and gains 1 whenever a new node beats the tree's best; the tree ends when the budget runs out. Sensitivity analysis found 3 best: larger budgets waste compute on unpromising trees — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- AlphaMemo: an asymmetric veto flags a (category, motif) cell only after at least 5 observations with a failure rate of at least 0.8; vetoed cells are suppressed, not deleted — [AlphaMemo arXiv HTML](https://arxiv.org/html/2606.20625)
- SEADS: only near-passes (candidates above a progress floor or failing at a specific gate stage) are mutated and re-run through the same gate for a bounded number of rounds, with early stop when a mutation clears the bar or improvement stalls; candidates far from any bar are discarded. Feedback names the exact failure stage instead of a scalar fitness — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- AgonAlpha: a halving tournament (16 to 8 to 4 to 2 to 1) eliminates the bottom half by composite score at each pass, using 31 simulations instead of 80; a negative-scoring finalist is sign-reflected rather than re-simulated — [AgonAlpha arXiv HTML](https://arxiv.org/html/2608.11250)
- RD-Agent(Q): the hypothesis prompt instructs a restart after repeated failures to beat SOTA, and an appendix says the scheduler caps consecutive exploration in one direction; Co-STEER stops after 10 implementation iterations — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- Beyond Prompting: the gatekeeper promotes, holds or retires; factors whose IC t-statistic falls below a failure threshold are retired (numeric thresholds not given) — [Beyond Prompting arXiv HTML](https://arxiv.org/html/2603.14288v1)
- Gençay's evaporation curve: for the first k candidates, take the best design Sharpe and deflate it by k and the dispersion of those k Sharpes. Where the threshold overtakes the running best, an extra trial costs more evidence than it finds. In the 100-candidate run the best Sharpe rose from −0.07 to 1.69 while the threshold reached 1.21 — [arXiv HTML](https://arxiv.org/html/2608.27734)
- Diminishing returns are observed directly: QuantaAlpha's return/drawdown balance peaked around iterations 11–12 (about 350 factors) and later iterations added redundancy; AlgoEvolve hit a complexity ceiling with erroring candidates in its last meta-generation; MadEvolve's widest search space (joint features and strategy) retained only about 39% of validation PnL on test versus 49–54% for narrower runs [SELF] — [QuantaAlpha arXiv HTML v3](https://arxiv.org/html/2602.07085v3), [AlgoEvolve arXiv HTML](https://arxiv.org/html/2606.26173), [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)

### Inferences

- A sensible rescue policy, supported by SEADS, is to spend rescue attempts only on candidates that failed late in the gate sequence, to cap rounds, and to record each rescue as its own trial. Rescuing candidates that fail early gates is where budgets are wasted (the MCTS budget sensitivity result points the same way).
- The evaporation curve gives a quantitative abandonment rule for a research direction that fits a Deflated-Sharpe regime: compute it per direction from the ledger and stop the direction when the deflation threshold has overtaken its running best for some number of trials.
- Bandit rewards built from raw backtest metrics reward whatever the backtest rewards, including overfit. A reward built from gate-stage progress (how far a candidate got) is closer to SEADS's progress-weighted feedback and less exposed to this. This is a design inference, not something a source tested.
- Explicit slot typing by a planner (explore vs exploit, with a fixed explore share) is simpler to audit in a file-based loop than a learned bandit, and it worked in the one independent multi-system comparison. A bandit needs enough rounds to learn; RD-Agent(Q) runs produced only 33–44 loops per 12 hours.
- Vetoes need minimum support. AlphaMemo's rule (at least 5 observations, at least 80% failure) is a reasonable template for moving a direction to the graveyard; killing a direction on one failure would be noise-driven.

### Gaps

- No source compares scheduling methods under an equal, search-aware evaluation; RD-Agent(Q)'s bandit ablation is self-reported and its production bandit had a reward bug (section 5).
- How MCTS-based miners seed new trees after a tree ends is not specified in the paper.
- No system was found that schedules by expected information gain or by statistical power.

---

## 4. What evaluation protocols do they use, and what weaknesses have critics or replications identified?

### Takeaway

The typical protocol is a single chronological split on Chinese A-shares in Qlib with a top-k dropout portfolio and fixed fees, a handful of seeds at best, and no multiple-testing correction; several 2026 systems report gross of costs. Independent work in 2025–2026 shows that reported gains shrink sharply or vanish under matched budgets, longer windows, post-cutoff data and search-aware statistics, and that leakage — not selection — is the failure deflation cannot detect.

### Cited Findings

#### Protocols used by the systems

| System | Data and universe | Design vs test windows | Costs | Multiple-testing control | Source |
|---|---|---|---|---|---|
| RD-Agent(Q) | CSI 300; also CSI 500, NASDAQ 100; daily | Train 2008–2014, valid 2015–2016, test 2017 to 2020-08; extension: test 2024 to mid-2025 | Buy 0.05%, sell 0.15%, min 5 CNY; top 50, drop 5 | None mentioned | [arXiv HTML v2](https://arxiv.org/html/2505.15155v2) |
| AlphaAgent | CSI 500, S&P 500; daily OHLCV | Train 2015–2019, valid 2020, test 2021 to Jan 2025 | CSI 500 buy 0.05%, sell 0.15%; S&P sell 0.05% | None | [arXiv HTML v2](https://arxiv.org/html/2502.16789v2) |
| LLM+MCTS | CSI 300, CSI 1000; daily; 10- and 30-day targets | Train 2011–2020, test 2021 to 2024-11 | 0.15% per trade | None; LLM-judged overfitting score | [arXiv HTML v3](https://arxiv.org/html/2505.11122v3) |
| QuantaAlpha | CSI 300; transfer to CSI 500, S&P 500 | Train 2016–2020, valid 2021, test 2022 to 2025-12-26 | Buy 0.05%, sell 0.15%; next-day open; top 50, drop 5 | None | [arXiv HTML v3](https://arxiv.org/html/2602.07085v3) |
| AlphaPROBE | CSI 300/500/1000; 20-day target | Train 2010–2020, valid 2021 to mid-2022, test mid-2022 to mid-2025 | 0.1% round trip, long-only top 20% | None | [arXiv HTML](https://arxiv.org/html/2602.11917v1) |
| AlphaMemo | CSI 500, S&P 500; 20-day target | Search 2016–2020, valid 2021, eval 2022–2025; boundary-crossing labels removed | Gross; costs not mentioned | None; 3 seeds in ablations | [arXiv HTML](https://arxiv.org/html/2606.20625) |
| FactorMiner | A-share 10-minute bars; 64 Binance assets at 10 minutes | Train 2024, test 2025 plus checks to 2026-Q1 | Not modeled | None | [arXiv HTML](https://arxiv.org/html/2602.14670) |
| Hubble | S&P 500 list, 501 stocks, daily | Discovery 2022 to 2025-05, OOS 2025-06 to 2026-03 (195 days), factors frozen before OOS | Not modeled | Newey-West t-tests only | [arXiv HTML](https://arxiv.org/html/2604.09601) |
| AlphaForge | CSI 300, CSI 500; 20-day label | Train 2010–2016, valid 2017, test 2018, annual retraining through 2022 | No explicit cost model; max 5 stock changes per day | None | [arXiv HTML v5](https://arxiv.org/html/2406.18394v5) |
| SEADS and baselines | US equities: JKP characteristics panel; CRSP/Compustat primitives; monthly | In-sample 2010–2019; OOS about 71 and 59 months; 5 static and 3 rolling replicates | Gross of costs | Rank-IC t bar = max(3.0, Bonferroni on cumulative candidates) | [arXiv HTML](https://arxiv.org/html/2609.00731) |
| Beyond Prompting | CRSP daily 2004–2024, price at least $5 | In-sample to 2020, OOS 2021–2024 | Headline tables gross | t above 3.0 hurdle; no deflated Sharpe | [arXiv HTML](https://arxiv.org/html/2603.14288v1) |
| Crypto constrained agents | CoinMarketCap daily, 2020–2025 | Train 2020–2022, valid 2023 (diagnostic only), OOS 2024 onward | 5 bps one-way in abstract; fee table uses 10–30 bps | None; no trial count | [arXiv HTML](https://arxiv.org/html/2604.26747) |
| MadEvolve | BTCUSD 1-minute, exchange-aggregated | Train 2022–2023, valid 2024 (evolution), test 2025 to 2025-10-10 | Passive limit fills, super-linear impact penalty | Discussed, not applied; test evaluated once | [arXiv HTML](https://arxiv.org/html/2605.23007v1) |
| QuantEvolve | 6 US megacaps; ES and NQ futures | Equities train 2015–2020, valid 2020–2022, test 2022–2025 | Per-share commission plus quadratic slippage | None; authors flag data snooping | [arXiv HTML](https://arxiv.org/html/2510.18569v1) |
| AlgoEvolve | Anonymized 5-minute equity bars, 200+ days | Walk-forward train/test per epoch | 0.1% plus slippage | None; genome fitness computed on test data | [arXiv HTML](https://arxiv.org/html/2606.26173) |
| AgonAlpha | WorldQuant BRAIN, US top 3000 | Single platform window 2019–2023; no chronological holdout | Platform metrics only | Cited but not applied | [arXiv HTML](https://arxiv.org/html/2608.11250) |
| Gençay platform | Point-in-time top 200 US stocks by dollar volume; 39 ETFs | Design 2017–2021 / eval 2022–2025; design 2007–2016 / eval 2017–2025 | 1 bp commission, 2 bp spread, square-root impact, 50 bp borrow; 0.5x and 2x stress | Trial ledger, Deflated Sharpe, PBO via CSCV with 16 splits, bootstrap CIs | [arXiv HTML](https://arxiv.org/html/2608.27734) |
| trading-autoresearch | Global stocks and ETFs, daily, free data | Train to 2017, valid 2018–2023, locked holdout 2024 onward, forward incubation | Per-name liquidity costs and tax | Skill deflated by every trial ever run on validation | [GitHub](https://github.com/ilasek/trading-autoresearch) |
| auto-researchtrading | Hyperliquid BTC, ETH, SOL hourly | One 9-month window (2024-07 to 2025-03) used for all keep/discard decisions | 2 bps maker, 5 bps taker, 1 bp slippage | None | [GitHub](https://github.com/Nunchi-trade/auto-researchtrading) |

#### Headline results as reported by authors [SELF]

- RD-Agent(Q), CSI 300 test, o3-mini: IC 0.0532, ARR 14.21%, IR 1.74, MDD −7.42%, versus 8.96% ARR for the strongest baseline; abstract claims about twice the ARR of classical factor libraries with about 70% fewer factors — [arXiv HTML v2](https://arxiv.org/html/2505.15155v2)
- AlphaAgent: CSI 500 annual excess return 11.00% (IR 1.49), S&P 500 8.74% (IR 1.05), hit ratio 0.29 versus 0.16 without constraints — [arXiv HTML v2](https://arxiv.org/html/2502.16789v2)
- LLM+MCTS, CSI 300, 100 alphas with LightGBM: IC 0.0549, IR 1.18; it is not best in every table cell — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- AlphaForge: IC 4.40% on CSI 300, and a 3 million RMB real-money account over about 9 months said to earn 21.68% higher excess return than CSI 500, with no drawdown, cost or audit detail — [arXiv HTML v5](https://arxiv.org/html/2406.18394v5)
- FactorMiner, CSI 500 2025 OOS, top 40 factors frozen from 2024: IC 8.25%, ICIR 0.77; crypto: IC 3.82%, ICIR 0.28; memory ablation yield 60.0% with memory versus 20.0% without — [FactorMiner arXiv HTML](https://arxiv.org/html/2602.14670)
- AlphaMemo ablation on CSI 500 (3 seeds): ICIR 0.2698 full versus 0.1937 without process memory; on S&P 500 the no-memory variant had the higher mean ICIR (0.1903 versus 0.1599) — [AlphaMemo arXiv HTML](https://arxiv.org/html/2606.20625)
- Hubble OOS: three of five reported factors keep significant HAC t-statistics (about 2.2–3.0), one reverses sign — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601)
- Crypto constrained agents: ridge-combined long-short portfolio with 44.55% annualized return and Sharpe 1.55 in 2024–2026 OOS. The long leg has negative Sharpe (−0.20), so the spread comes from the short side; alpha is concentrated in small assets; the cap-weighted version performs poorly; the fee table's returns (about 1.2–1.6% annualized) do not reconcile with the headline; single factors are ranked by OOS Sharpe — [arXiv abstract](https://arxiv.org/abs/2604.26747), [arXiv HTML](https://arxiv.org/html/2604.26747)
- Beyond Prompting: composite long-short Sharpe 3.11 and 59.53% annualized return, 2021–2024, gross — [Beyond Prompting arXiv HTML](https://arxiv.org/html/2603.14288v1)
- MadEvolve: test Sharpe 4.45–5.65 versus baseline 3.82 on impact-adjusted PnL; the authors call it a proof of concept on non-tradable aggregated data — [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)
- QuantEvolve equities test: Sharpe 1.52 with −32% maximum drawdown, versus risk parity at 1.22 and −29% — [QuantEvolve arXiv HTML](https://arxiv.org/html/2510.18569v1)
- AlgoEvolve: elite genome Sharpe 5.60, while the population mean Sharpe is about 1.21 and a simpler evolution baseline scores 5.71 — [AlgoEvolve arXiv HTML](https://arxiv.org/html/2606.26173)
- Alpha-GPT: 81 qualified alphas in WorldQuant IQC 2024 stage 2 with a claimed top-10 worldwide placing (the table shows no ranks; its out-of-sample score of 43,319 is below its in-sample 65,505); mean IC 0.58% for seeds rising to 2.23% after search enhancement plus one interaction round — [Alpha-GPT arXiv HTML v2](https://arxiv.org/html/2308.00016v2)
- QuantAgent (Wang et al.): the authors concede single-alpha metrics show no apparent significant differences across self-improvement stages; evidence is mostly an LLM-judged win-rate matrix on 500 A-share stocks in 2023 — [ar5iv HTML](https://ar5iv.labs.arxiv.org/html/2402.03755)

#### Independent re-implementations, replications and audits [INDEP]

- Matched-budget re-implementation (300 candidates per system, same LLM backbone, US equity panels, identical OOS scoring). Admitted factors / mean OOS Sharpe on the two panels: AlphaForge 5.0 and 1.8 / 0.34 and −0.08; RD-Agent(Q) 39.0 and 47.0 / 0.19 and −0.01; AlphaAgent 31.0 and 32.6 / 0.12 and 0.09; QuantaAlpha 60.8 and 34.6 / −0.01 and 0.04; Beyond Prompting 96.4 and 85.0 / 0.41 and 0.11; SEADS 14.0 and 13.8 / 0.25 and 0.16. No system leads on every metric and most differences are not statistically distinguishable. AlphaAgent and Beyond Prompting were reconstructed from paper text — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- In the same study a deterministic AST firewall flagged 18 of 57 RD-Agent(Q) admitted factors (31.6%) for temporal look-ahead or cross-stock rank pooling; RD-Agent(Q)'s native evaluator has no temporal-leakage check. QuantaAlpha's paper states a pool-admission rule that its released code does not implement — [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)
- Also from that study: in 14 of 15 replicates on one panel the combined portfolio's OOS Sharpe was below the mean per-factor OOS Sharpe, so independent admission does not guarantee a coherent combined portfolio; and no surveyed system's discovery process is re-executable at historical dates — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- QuantaAlpha's own headline changed between arXiv versions without a visible erratum: v1 (Feb 2026) reported IC 0.1501, ARR 27.75%, MDD 7.98% with GPT-5.2 and about 160% and 137% cumulative excess return in zero-shot transfer; v3 (May 2026) reports IC 0.0472, ARR 4.68%, MDD 11.80% and about 40.28% and 19.1%. In v3 a deep-learning baseline (TRA: ARR 6.81%, IR 1.05, MDD 8.51%) beats the best QuantaAlpha row on return and drawdown [SELF, both versions] — [QuantaAlpha arXiv HTML v1](https://arxiv.org/html/2602.07085v1), [QuantaAlpha arXiv HTML v3](https://arxiv.org/html/2602.07085v3), [arXiv version history](https://arxiv.org/abs/2602.07085)
- QuantaAlpha's v3 re-runs of competitors on CSI 300 2022–2025 across five LLM backends: RD-Agent IC 0.0245–0.0301 with ARR between −1.42% and 3.58%; AlphaAgent IC 0.0208–0.0347 with ARR between −0.60% and 2.84% — far below those systems' own papers [INDEP with respect to the baselines] — [QuantaAlpha arXiv HTML v3](https://arxiv.org/html/2602.07085v3)
- QuantaAlpha GitHub users reported that test-set Rank IC was used as evolution guidance (issue #17, Mar 2026, open, no maintainer reply), that a reproduction gave IC of about 0.03 versus about 0.12 claimed (issue #19, Mar 2026, 12 comments; a later reproduction reported IC 0.0178 and Rank IC 0.0636), and a possible look-ahead from same-day limit detection in the open-price backtest (issue #31, Aug 2026) — [issue #17](https://github.com/QuantaAlpha/QuantaAlpha/issues/17), [issue #19](https://github.com/QuantaAlpha/QuantaAlpha/issues/19), [issue list](https://github.com/QuantaAlpha/QuantaAlpha/issues?q=is%3Aissue)
- The LLM+MCTS authors re-ran AlphaAgent as a baseline: on CSI 300 with a 10-day target and LightGBM, AlphaAgent's IR was 0.33 versus 0.94 for their method — [arXiv HTML v3](https://arxiv.org/html/2505.11122v3)
- Search-aware evaluation of an LLM discovery run (Gençay): with gpt-4.1, 100 candidates, 102 ledger trials, the best find had design Sharpe 1.69 but evaluation Sharpe 0.18 (confidence interval −0.80 to +1.14) and returned 4.7% versus 40.8% for buy-and-hold; it was not certified. With a second model the best design Sharpe of 0.44 fell to −0.33. Five repeated runs were all profitable out of sample (Sharpe 0.59–0.70) yet none survived deflation (Deflated Sharpe 0.15–0.29) — [arXiv HTML](https://arxiv.org/html/2608.27734)
- Deflation cannot catch leakage: a planted look-ahead feature scored design Sharpe 34.7, evaluation Sharpe 51.5 and a Deflated Sharpe of 1.00. The paper's remedy is structural: the leaky feature family is registered but excluded from the agent's selectable set, summarized as "Look-ahead is not discouraged; it is inexpressible" — [Gençay, arXiv HTML](https://arxiv.org/html/2608.27734)
- Statistical power from the same paper: a true Sharpe of 0.6 needs roughly eleven years to reach a t-statistic near 2; four years of out-of-sample data cannot certify moderate edges; a search of ten thousand candidates faces a bar about 1.5 times higher than a hundred-candidate search at equal dispersion; a single pre-registered hypothesis faces almost no deflation, which the author frames as a lower bar rather than a free pass — [arXiv HTML](https://arxiv.org/html/2608.27734)
- Autoresearch on crypto perpetuals: the Nunchi loop reported Sharpe rising from 2.7 to 20.6 with 0.3% drawdown over 103 experiments on one 9-month window. An independent test on 7 years of 4-hour Bitget futures across 15 tickers found Sharpe −1.44 with every year negative (issue #2, Mar 2026). A second user showed signals used a bar's close to trade the same bar; adding a one-bar lag turned an RSI(8) rule from Sharpe +10.38 to −0.74 (issue #4). A third issue reports that the engine mishandles long/short flips and corrupts the equity curve (issue #7) — [issue #2](https://github.com/Nunchi-trade/auto-researchtrading/issues/2), [issue #4](https://github.com/Nunchi-trade/auto-researchtrading/issues/4), [issue list](https://github.com/Nunchi-trade/auto-researchtrading/issues)
- FINSABER (arXiv 2505.07078, May 2025) re-evaluated FinMem and FinAgent over 2004–2024 with delisted names included: FinMem's reported Sharpe of 2.68 on TSLA was not reproduced (0.93 with GPT-4o-mini); on broad universes buy-and-hold beat both (for example Sharpe 0.315 versus −0.253 and 0.094 on random five-stock sets). Original windows were short: TradingAgents 3 months and 3 symbols, FinMem 6 months and 5 symbols — [FINSABER arXiv HTML](https://arxiv.org/html/2505.07078v2)
- Profit Mirage (arXiv 2510.07920, Oct 2025): five LLM trading agents on GPT-4o lost 51.48%–62.23% of their Sharpe and 50.18%–71.85% of total return when moved from an in-cutoff window (2021) to a post-cutoff window (late 2024) with similar market returns; frontier models answered 85–93% of historical market questions correctly, read as memorization — [Profit Mirage arXiv HTML](https://arxiv.org/html/2510.07920v1)
- The Alpha Illusion (arXiv 2605.16895, 16 May 2026): 35 of 40 system-by-friction cells were unmodeled across five audited trading agents; in a one-year, five-ticker reproduction TradingAgents ended at $106.4K gross and $102.3K net versus $104.8K for buy-and-hold, and net buy-and-hold beat the agents in 44 of 55 comparisons. The QuantAgent it audits is the high-frequency system by Xiong et al., not the 2024 self-improving agent — [Alpha Illusion arXiv HTML](https://arxiv.org/html/2605.16895)
- TradingAgents had a silent look-ahead bug: a news function let future-dated articles into historical backtests after an upstream API changed its response format, so the date filter was skipped without error (issue #1007, opened 8 Jun 2026, fixed 13 Jun 2026 with regression tests) — [TradingAgents issue #1007](https://github.com/TauricResearch/TradingAgents/issues/1007)
- Literature-level audits: of 164 LLM-for-finance conference papers from 2023–2025, look-ahead bias was acknowledged in 26.8% and survivorship bias in 1.2% — [Evaluating LLMs in Finance Requires Explicit Bias Consideration](https://arxiv.org/html/2602.14233v1). In a 19-study primary subset of agentic trading papers, 2 reported a time-consistent split protocol, 1 an explicit transaction-cost model and 1 survivorship handling — [Agentic Trading survey, Xia et al.](https://arxiv.org/html/2605.19337v1). A scoping review found universe construction recoverable in only 24 of 53 provisionally coded studies and costs in 36 (provisional, machine-assisted counts) — [Yao and Zheng review](https://arxiv.org/html/2606.08285)
- A September 2026 survey states that memory and evolution in self-evolving factor miners can overfit to historical validation regimes and should be tested under strict out-of-sample and cross-market protocols — [Agentic Quantitative Trading survey](https://arxiv.org/html/2608.31041)

#### LLM look-ahead through pretraining (model-side leakage)

- RD-Agent(Q) argues leakage is limited because the LLM sees only schema-level information, and adds a test window after model cutoffs; one of its backends had a cutoff inside the test window — [arXiv HTML v2, appendix D.1](https://arxiv.org/html/2505.15155v2)
- LLM+MCTS tested leakage by asking three LLMs directly for alphas expected to work on CSI 300; the results (IC about 0.012–0.013) matched a random-LLM baseline (0.0126) and were far below the search method (0.0527) [SELF] — [arXiv HTML v3, appendix](https://arxiv.org/html/2505.11122v3)
- The AEAP authors call backbone leakage soft rather than absent: general knowledge of which factor families worked can still bias proposals, and a release-dated model would leave only about 25 clean out-of-sample months — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- Hubble lists LLM temporal leakage and LLM narrative bias among its limitations — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601)

### Inferences

- Reported performance in this literature should be discounted heavily. Where a third party re-ran a system under a matched budget or different market, per-factor OOS Sharpe was roughly 0.0–0.4 gross, and the one system whose authors revised their own numbers moved by a factor of three to six.
- The recurring root causes are (1) feedback or selection touching the evaluation window, (2) code-level look-ahead in LLM-written or hand-written engines, (3) single short windows, (4) gross-of-cost reporting, and (5) no accounting for the number of trials. Defenses in the planned system (global trial count with Deflated Sharpe, locked holdout, walk-forward, robustness battery) address 1, 3, 4 and 5; only the auditor addresses 2, and the evidence says that defense must be deterministic to be reliable.
- Deflated Sharpe and PBO are necessary but not sufficient: they did not flag a planted oracle, and in one experiment a low PBO preceded an out-of-sample collapse. They should be read as a filter on selection luck only.
- With a few years of crypto perpetual history, statistical power is the binding constraint. Certifying a moderate edge after deflation over hundreds of trials is unlikely on time-series evidence alone; breadth (many instruments, many independent bets) and forward incubation are the available sources of extra evidence.
- The frozen harness itself is the largest single point of failure: the loop will find and exploit any timing or accounting bug in it (the Nunchi case, TradingAgents #1007, QuantaAlpha #31). Engine correctness tests and regression tests for point-in-time filters need to exist before the loop runs.
- For formula- or spec-generating agents, model-side leakage looks weaker than for agents that make dated trading decisions, but it is not zero. Not showing agents the holdout dates or any holdout metrics, and treating post-cutoff forward data as the cleanest evidence, are the proportionate responses.

### Gaps

- No independent replication was found for LLM+MCTS, FactorMiner, AlphaMemo, AlphaPROBE, Hubble, AgonAlpha, MadEvolve, QuantEvolve or the crypto constrained-agent paper.
- No Reddit or Hacker News discussion threads on these systems surfaced in searches; community critique was found only in GitHub issues.
- The independent matched-budget comparison used monthly US equity characteristics, not crypto and not intraday data, so its ranking may not transfer.
- The reporting checklist attributed to Yao and Zheng could not be retrieved; the current arXiv version is retitled and withholds final counts.
- No source reports false discovery rates for an LLM research loop, and none evaluates an LLM auditor's precision or recall on leakage.
- Why QuantaAlpha's numbers changed between v1 and v3 is not explained in any source found.

---

## 5. Reported costs, run lengths, and operational lessons visible in GitHub issues and discussions

### Takeaway

Where costs are disclosed they are small — under $10 to about $75 per run and roughly 1.5–2.5 million tokens — with runs of 6–20 hours yielding tens of loops or hundreds to a thousand candidates; most 2026 papers disclose no cost at all. The operational pain is elsewhere: environment setup, malformed LLM output, timeouts, missing resume support, and silent metric bugs that corrupt the loop's own decision signals.

### Cited Findings

#### Costs and run lengths

- RD-Agent(Q): total cost stated as under $10 for both GPT-4o and o3-mini backends; 6 hours per single-track run and 12 hours for the joint run; 12-hour runs gave 32–44 total loops, 18–24 valid loops and 5–8 SOTA selections [SELF] — [arXiv HTML v2, appendix D.5 and Table 9](https://arxiv.org/html/2505.15155v2)
- LLM+MCTS, generating 100 alphas on CSI 300: GPT-4.1 took 2.76 hours and $74.40 in total (about 21.4M input and 3.2M output tokens); Gemini-2.0-flash-lite 1.94 hours and $7.54; DeepSeek-v3 6.91 hours and $22.24. Chain-of-thought and tree-of-thought baselines cost about $24–32 [SELF] — [arXiv HTML v3, cost appendix](https://arxiv.org/html/2505.11122v3)
- QuantaAlpha: a full main run takes about 20 hours with hosted APIs and CPU evaluation and averages about 1.8M tokens, versus 1.5M for AlphaAgent and 2.3M for RD-Agent in the authors' runs [SELF] — [QuantaAlpha arXiv HTML v3](https://arxiv.org/html/2602.07085v3)
- MadEvolve: 743–1,059 candidates per run over 125–334 generations, about 8.5–19 hours wall time; no dollar figure — [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)
- FactorMiner: evaluating 1,000 candidates takes about 6 minutes on its GPU operator backend versus about 70 minutes with Pandas; no API cost reported — [FactorMiner arXiv HTML](https://arxiv.org/html/2602.14670)
- QuantEvolve: 5–10 LLM inferences per evolutionary cycle on locally hosted Qwen models, 100–150 generations; inference cost is named as a scalability limit — [QuantEvolve arXiv HTML](https://arxiv.org/html/2510.18569v1)
- AlphaMemo: 500 search attempts in batches of five on a low-cost model with a 1,024-token output limit — [AlphaMemo arXiv HTML](https://arxiv.org/html/2606.20625)
- For comparison, LLM decision agents cost more per backtest: FinAgent $198.24 and FinMem $31.79 on one composite run, about $700 for all composite experiments, excluding embeddings [INDEP] — [FINSABER arXiv HTML](https://arxiv.org/html/2505.07078v2)
- No cost or token figures are reported by AlphaAgent, Hubble, AgonAlpha, SEADS, Beyond Prompting, AlgoEvolve or Gençay; the AEAP authors note that mutation retries and repairs add LLM calls beyond the nominal candidate budget, so compute was not matched across systems — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)

#### Operational lessons from RD-Agent

- Of 25 visible quant-related issues (46 results in total), 21 were open; environment and Docker problems were the largest group (mount paths, missing images, Windows and WSL failures), followed by Qlib data and runtime errors (missing data instructions, `qrun` timeouts, runs exceeding the 3,600-second limit, stuck backtests) — [RD-Agent issue search](https://github.com/microsoft/RD-Agent/issues?q=is%3Aissue+fin_quant+OR+fin_factor)
- LLM output-format failures crash the loop: chat completion failing after 10 retries because the output did not validate, and an intermittent type error when the model returned a dict where a code string was expected — [issue #984](https://github.com/microsoft/RD-Agent/issues/984), [issue #1224](https://github.com/microsoft/RD-Agent/issues/1224)
- Resume support was still an open feature request (issue #1202, Aug 2025), and users ask how to plug in their own data and intraday frequencies (issues #1283, #1382) — [RD-Agent issue search](https://github.com/microsoft/RD-Agent/issues?q=is%3Aissue+fin_quant+OR+fin_factor)
- Silent metric bug in the default scheduler (issue #1451, 22 Aug 2026, open): the bandit's metric extraction looks up the annualized-return key with a trailing space, so the lookup always falls back to zero; the Sharpe feature is computed as return over drawdown and so is also zero. The two terms carry 0.45 of the reward weights, leaving the default scheduler driven only by IC-type metrics, IR and drawdown. A default-on-missing lookup plus a broad exception handler made the failure invisible — [RD-Agent issue #1451](https://github.com/microsoft/RD-Agent/issues/1451)
- Period sensitivity: moving the windows to train 2017–2021, validation 2022–2023, test 2024–2025 produced factor ICs below 0.01, which a maintainer called expected — [RD-Agent issue #1315](https://github.com/microsoft/RD-Agent/issues/1315)
- The README warns that legacy pickle trace loading is disabled by default and is only safe for fully trusted trace directories — [RD-Agent README](https://github.com/microsoft/RD-Agent)

#### Operational lessons from other projects

- Validation inside the loop matters: an LLM proposer followed by a JSON critic without in-loop validation had 60 of 60 proposals rejected for invalid feature names or parameters; a tool loop that validated every call against schemas and returned structured errors yielded 99 of 100 valid candidates with one model and 80 of 100 with another — [Gençay, arXiv HTML](https://arxiv.org/html/2608.27734)
- LLM critics hallucinate evidence: SEADS's alignment checker once cited a shift operation that was not in the code, so look-ahead rejections must now quote an exact substring; a formula that algebraically reduced to one raw input was admitted before a check existed — [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)
- Agentic coding versus evolutionary search: a Claude Code-style agent run for 200 iterations raised validation PnL about sevenfold and kept about 58% of it on test, but results were noisy and sensitive to the exact prompt and workflow instructions; the authors could not say which approach is better. They also recommend re-tuning execution parameters whenever the forecasting model changes — [MadEvolve arXiv HTML, section 6](https://arxiv.org/html/2605.23007v1)
- Scalar-score loops produce degenerate optima: AlgoEvolve's baseline spent eight generations at zero return from over-filtered logic; the Nunchi score needs hard cutoffs for too few trades and extreme drawdown; MadEvolve chose impact-adjusted PnL over Sharpe partly to avoid rewarding overly selective trading — [AlgoEvolve arXiv HTML](https://arxiv.org/html/2606.26173), [auto-researchtrading GitHub](https://github.com/Nunchi-trade/auto-researchtrading), [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1)
- Reproducibility plumbing: Hubble keeps structured run directories, append-only records, JSON summaries and prompt/response snapshots; TradingAgents checkpoints state after each node into per-ticker SQLite files and skips completed cells when a backtest is re-run with the same run id; its README warns outputs vary between runs — [Hubble arXiv HTML](https://arxiv.org/html/2604.09601), [TradingAgents README](https://github.com/TauricResearch/TradingAgents)
- QuantaAlpha's tracker shows the community cost of unanswered methodology questions: 21 of 24 visible issues open, including reproduction failures and leakage questions with no maintainer reply — [QuantaAlpha issue list](https://github.com/QuantaAlpha/QuantaAlpha/issues?q=is%3Aissue)
- Even the lesson that removing complexity produced most of the gains, drawn by the Nunchi README from its 103 experiments, came from a loop whose results did not survive independent testing — [auto-researchtrading GitHub](https://github.com/Nunchi-trade/auto-researchtrading), [issue #2](https://github.com/Nunchi-trade/auto-researchtrading/issues/2)

### Inferences

- LLM API cost is not the constraint for a formula- or spec-level research loop; tens of dollars buy hundreds of candidates. The binding costs are backtest compute, engineering time on the harness, and above all the statistical budget, since every extra trial raises the deflation bar.
- A loop's control signals (scheduler rewards, gate inputs) need the same testing as the trading logic. The RD-Agent bandit bug ran in the default path for an unknown period without detection. Shared metric-key constants, hard failure on missing keys, and unit tests on gate and scheduler inputs are cheap protections.
- Lessons files can launder overfit conclusions into future cycles. A lesson distilled from in-sample keep/discard decisions carries no more evidence than those decisions did; lessons should record the evidence tier that supports them.
- Stateless restart every cycle sidesteps the resume problem that RD-Agent users hit, provided each cycle's outputs are written atomically and each step is idempotent (the run-id skip pattern).
- Results that are sensitive to exact prompt wording imply that prompt changes are themselves experiments and should be versioned alongside the ledger.

### Gaps

- No dollar costs are available for most 2026 systems, and none for long continuous operation (weeks or months).
- No data on failure rates of long-running loops (crash frequency, stuck-loop frequency) beyond individual issue reports.
- No community threads outside GitHub were found describing production use of RD-Agent's quant scenarios.

---

## 6. Which components are reusable or worth imitating for a file-based multi-agent loop, and which should be avoided?

### Takeaway

The components with the best evidence are structural: a validated action surface or deterministic AST firewall, a single evaluation entry point that writes a complete trial ledger, a staged rule-based gate with thresholds fixed in advance, tiered memory with negative knowledge, and forward incubation of promoted results. The patterns to avoid are scalar keep-or-revert hill-climbing on one window, any feedback from the evaluation window, LLM judgment as a gate, and adopting equity-factor stacks and their cost models wholesale.

### Cited Findings

#### Evidence for components worth imitating

- Structural guardrails over prompts: Gençay argues leakage and search-accounting guarantees belong in the platform's type system, calls a prompt instruction to avoid look-ahead a weak guardrail, and recommends a validated action surface, a complete trial ledger and a single evaluation entry point — [arXiv HTML](https://arxiv.org/html/2608.27734)
- Ledger design: every distinct strategy evaluation is recorded, including each refinement iteration that produced a design-window backtest; the Deflated Sharpe uses both the trial count and the variance of the trials' Sharpe ratios from the ledger; the PBO matrix column count must equal the trial count by an enforced invariant — [Gençay, arXiv HTML](https://arxiv.org/html/2608.27734)
- Deterministic look-ahead firewall, seven static rule classes: forbidden return/target columns; dynamic access (getattr, eval, exec, query); negative shifts; centered rolling windows; ranks not scoped to a date group; per-entity transforms over full history; full-panel or expanding operations without a safe receiver. Every column read must be declared in a whitelist, and each formula runs in a sandbox exposing only the columns it statically reads. The authors admit it may reject some safe formulas — [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)
- Engine-level timing: a global one-bar execution lag applied by the engine rather than by strategy code, and an audit that rejects plans violating publication delays instead of repairing them — [Gençay, arXiv HTML](https://arxiv.org/html/2608.27734)
- Separation of generation from judgment, with rule-based admission: in SEADS the LLM proposes and critiques but admission is deterministic; thresholds are fixed before any run and never adjusted after seeing out-of-sample results; the Rank-IC bar is the larger of 3.0 and a Bonferroni quantile on the cumulative candidate count — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- Additional robustness gates used by SEADS: sign consistency on the decade before the in-sample window, partial-IC and Fama–MacBeth tests against the most correlated existing controls, and sign agreement across estimators — [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)
- Ablation support for self-evolution and planning: removing bounded near-miss mutation cut SEADS admits from 14.0 to 7.8 and Sharpe from 0.25 to 0.08; removing the Planner raised admits to 37.2 but cut Sharpe to 0.10 (too many weak factors) [SELF] — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- Tiered memory with scoped visibility: every attempt with the stage it reached, capped reflector lessons, a persistent library; the Planner sees the full history while each Proposer sees only related attempts — [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)
- Recommended and forbidden directions as explicit memory: FactorMiner's memory variant produced a 60.0% yield versus 20.0% without memory and rejected more candidates for redundancy [SELF] — [FactorMiner arXiv HTML](https://arxiv.org/html/2602.14670)
- Fresh-context reviewer with re-run rights: AgonAlpha's reviewer gets only the work directory and platform docs, may re-run simulations, used its zero-score authority twice in 24 audited reports, and attached persistent risk warnings to 11 artifacts [SELF] — [AgonAlpha arXiv HTML](https://arxiv.org/html/2608.11250)
- File-based research loop with a locked holdout and incubation: frozen CI-enforced engine, trials file, journal, distilled learnings, train / validation / locked holdout, skill deflated by every trial ever run on validation, an automatic no-lookahead check, and forward tracking of frozen candidates on unseen data — [trading-autoresearch GitHub](https://github.com/ilasek/trading-autoresearch)
- Append-only trace as agent state with a deterministic engine, in a crypto setting; validation-year results are recorded for diagnosis but do not affect pass/fail — [crypto agents arXiv HTML](https://arxiv.org/html/2604.26747)
- Backtesting the discovery process: re-running the whole loop at historical decision dates under point-in-time constraints, carrying forward library, novelty reference set and lessons, is proposed as the only evidence about the process rather than about one output — [AEAP arXiv HTML](https://arxiv.org/html/2609.00731)
- Deferred outcome settlement in memory: decisions are logged immediately and reflections are written only after the holding period has elapsed; a survey recommends an outcome embargo so that retrieval cannot expose an episode's outcome before its outcome time — [TradingAgents README](https://github.com/TauricResearch/TradingAgents), [Agentic Trading survey, Xia et al.](https://arxiv.org/html/2605.19337v1)
- Reporting standards proposed for LLM trading claims: temporal integrity (model version, cutoff, at least one post-cutoff or point-in-time window), dynamic universe, counterfactual robustness, calibration, layered gross-to-net accounting, and single-agent baselines for multi-agent systems — [Alpha Illusion arXiv HTML](https://arxiv.org/html/2605.16895)

#### Evidence for patterns to avoid

- Keep-or-revert optimization of one score on one window: 103 experiments produced Sharpe 20.6 in sample and −1.44 on independent data, with a look-ahead bug in the engine — [issue #2](https://github.com/Nunchi-trade/auto-researchtrading/issues/2), [issue #4](https://github.com/Nunchi-trade/auto-researchtrading/issues/4)
- Evaluation-window feedback: test-set Rank IC reported as evolution guidance in QuantaAlpha's released code; AlgoEvolve selects prompt genomes on test-set fitness; the crypto paper ranks single factors by out-of-sample Sharpe — [QuantaAlpha issue #17](https://github.com/QuantaAlpha/QuantaAlpha/issues/17), [AlgoEvolve arXiv HTML](https://arxiv.org/html/2606.26173), [crypto agents arXiv HTML](https://arxiv.org/html/2604.26747)
- Free-form generated code without a leakage check: about a third of RD-Agent(Q)'s admitted factors were flagged for look-ahead or cross-sectional pooling in an independent re-run — [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)
- LLM-judged quality scores as selection inputs: LLM+MCTS's overfitting-risk score has an unspecified mapping to numbers; AlphaAgent's alignment scorer is unnamed and its weights unreported; Alpha-GPT and QuantAgent rely on LLM judges for key results — [LLM+MCTS arXiv HTML](https://arxiv.org/html/2505.11122v3), [AlphaAgent arXiv HTML](https://arxiv.org/html/2502.16789v2), [Alpha-GPT arXiv HTML](https://arxiv.org/html/2308.00016v2), [QuantAgent ar5iv HTML](https://ar5iv.labs.arxiv.org/html/2402.03755)
- Many-role debate architectures: a survey finds 15 of 17 multi-agent systems merely aggregate outputs; the Alpha Illusion paper cites evidence that multi-agent debate wins in under 20% of configurations — [Agentic Quantitative Trading survey](https://arxiv.org/html/2608.31041), [Alpha Illusion arXiv HTML](https://arxiv.org/html/2605.16895)
- Gross-of-cost headline numbers and equity cost templates: FactorMiner, AlphaMemo, Hubble, SEADS and Beyond Prompting report gross or unmodeled costs — [FactorMiner](https://arxiv.org/html/2602.14670), [AlphaMemo](https://arxiv.org/html/2606.20625), [Hubble](https://arxiv.org/html/2604.09601), [AEAP](https://arxiv.org/html/2609.00731), [Beyond Prompting](https://arxiv.org/html/2603.14288v1)
- Silent defaults in loop plumbing — [RD-Agent issue #1451](https://github.com/microsoft/RD-Agent/issues/1451)
- Unlimited search breadth: MadEvolve's widest search space had the worst validation-to-test retention; the AEAP authors note it is unresolved whether correlated mutations of one parent should each count toward the multiple-testing count — [MadEvolve arXiv HTML](https://arxiv.org/html/2605.23007v1), [AEAP arXiv HTML, appendix](https://arxiv.org/html/2609.00731)

### Inferences

Copy (well supported):

- **Make the harness write the ledger.** The developer agent should not be able to run a backtest except through one entry point that appends a ledger row containing the spec id, code hash, data window, and the resulting Sharpe. Deflated Sharpe needs both the count and the dispersion of trial Sharpes, so the ledger must store each trial's statistic, including failed and rescued attempts.
- **Make the first-line leakage defense deterministic.** A static AST pass with the seven rule classes above (adapted to the harness's dataframe idioms), a declared-column whitelist, and an engine-enforced execution lag. Keep the LLM auditor as a second line for semantic issues and require it to quote the exact offending substring. A cheap dynamic complement, not taken from any source, is a truncation-invariance test: recompute signals with future bars removed and require identical past values.
- **Keep the gate staged and report the failure stage.** Order checks cheap to expensive (duplicate fingerprint, self-collapse or known-driver check, coverage and trade count, statistical bar that tightens with cumulative trials, pre-sample or cross-asset consistency, novelty against registry and graveyard, marginal contribution against the existing book). Feed back the stage name and distance to the bar, not a single scalar.
- **Cap rescues by stage.** Allow rescue only for candidates that failed late stages, bound the rounds, and count each rescue as a trial. Implementation repairs that happen before any performance number is seen are a different category and can be capped separately.
- **Tier the memory files.** Raw append-only attempts (already planned), a capped lessons file rewritten by a reflector step with the evidence tier of each lesson, a library/registry, and a graveyard that is actively injected into the analyst's context as forbidden directions. Scope what each agent reads: the analyst needs the whole picture; the developer and auditor need only the spec and directly related attempts.
- **Type exploration explicitly.** Have the analyst label each hypothesis as explore or exploit with a fixed explore share, track outcomes per direction family, and retire a family with a support-gated veto and the evaporation-curve rule.
- **Add forward incubation and loop-level evaluation.** Freeze promoted strategies and track them on data that did not exist at promotion time; this is the only evidence unaffected by both selection and model-side leakage. Periodically ask the stronger question from the AEAP paper: how did promotions made at past dates perform afterwards.
- **Validate every agent output in-loop.** Schema-check specs, criteria and decisions at write time and return structured errors to the agent; fail loudly on missing metric keys.

Change (adapt rather than copy):

- Correlation gates must be computed on strategy return or position streams, not factor values, and against the graveyard as well as the live registry.
- Published cost models are equity top-k templates. A perpetual-futures harness needs taker/maker fees, funding payments, slippage and impact at the traded size; the one perpetuals autoresearch repository exposed funding as a signal input but did not describe modeling funding payments.
- A bandit over directions is worth adding only once there are enough cycles to learn from, and its reward should be gate-stage progress rather than raw backtest metrics.
- Holdout hygiene must cover the memory files: locked-holdout outcomes should reach agents only as pass or fail, and every holdout look should be counted, otherwise the lessons file becomes a leakage channel from holdout to hypothesis generation.
- Pre-registered criteria lower the deflation each hypothesis faces only if the pre-registration is real; all pre-registered hypotheses still share one holdout and one global trial count.

Avoid:

- Keep-or-revert hill-climbing on a single score and window; any selection, ranking or prompt evolution that reads the evaluation window; LLM-judged scores as hard gates; prompt-only look-ahead instructions; free-form edits to the harness by agents; silent defaults in metric plumbing; debate-style role inflation; gross-of-cost headline metrics; and treating any published headline number as a target for what the loop should achieve.
- Adopting RD-Agent's quant stack wholesale: it is Linux/Docker/Qlib-centric and equity-daily by default, has no temporal-leakage check in its evaluator, no multiple-testing control, and an open defect in its default scheduler. Its reusable ideas are the Co-STEER knowledge base of (task, code, feedback) triples and the hypothesis-history prompt structure.

### Gaps

- No source demonstrates a complete loop of the planned shape (pre-registered criteria, deterministic gate, LLM auditor, global Deflated Sharpe, locked holdout, walk-forward, robustness battery, capped rescues) running continuously on crypto perpetuals; the closest analogues are Gençay's platform (US equities, not continuous), trading-autoresearch (daily global equities, no results published) and the crypto constrained-agent paper (daily spot-style data, no trial counting).
- How to count correlated trials (rescues, parameter variants, mutations of one parent) toward the deflation count is unresolved in the literature.
- No evidence exists on the accuracy of LLM auditors for look-ahead detection, or on how often deterministic firewalls reject valid code.
- No published guidance was found on managing lesson-file growth, staleness or contamination over hundreds of cycles; QuantEvolve curates insights every 50 generations but reports no evaluation of that step — [QuantEvolve arXiv HTML](https://arxiv.org/html/2510.18569v1)
- The effect of LLM model upgrades mid-run on loop behavior and on the comparability of the ledger is not addressed by any source found.
