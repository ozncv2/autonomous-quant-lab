# 2. Architecture

## Overview

The system consists of three layers:

1. **Deterministic core (`lab/`):** Python codebase that selects the next work item, invokes agents, runs backtests, enforces gate criteria, executes the second exam, and generates status reports. Identical inputs always yield identical decisions.
2. **Agents:** Language models responsible for hypothesis generation, implementation, and auditing. Role definitions reside under `.claude/agents/`, and per-step prompts live under `prompts/`. Every agent starts from a clean slate on each task; everything it knows is supplied in its briefing.
3. **File-based state:** All records live as plain files inside the repository (`research/`, `state/`, `STATUS.md`). There is no database; every cycle produces a Git commit, so the entire research history is also auditable via Git log.

```mermaid
flowchart LR
    S[Owner] -->|scripts/run_tours.cmd N| R[lab run --tours N]
    R -->|new Python process per cycle| C[lab cycle]
    C --> P{pick_next}
    P -->|no draft| AN["Analyst: new hypothesis"]
    P -->|spec_ready| DEV[Developer]
    P -->|implemented| H[Harness + gate]
    P -->|gate_failed| AR["Analyst: review"]
    P -->|gate_passed| AU[Auditor]
    P -->|audit_passed| AP["Analyst: promote"]
    P -->|holdout_test| HO[Second exam]
    AN -.draft.- CX[Codex]
    C --> G[git commit + push]
    C --> ST[STATUS.md]
```

## How a Tour Progresses

A **tour** encompasses every step from drafting a new hypothesis through its terminal state (killed, rejected, or accepted). A **cycle** is a single atomic step executed by the orchestrator (`python -m lab cycle`). A typical tour consists of four cycles:

| Step | Actor | Action | Average Duration* |
|---|---|---|---|
| `analyst_new` | Codex draft + Analyst | Codex drafts the hypothesis; the Analyst refines it, registers it after similarity checks, and attaches the spec | ~23 min |
| `developer_implement` | Developer | Translates the spec into `strategy_v<N>.py` and clears the leakage checks | ~5 min |
| `harness` | Deterministic code | Backtests all variants, writes result cards, and evaluates the gate | ~2.5 min (max ~9 min) |
| `analyst_review` | Analyst | Reads results, records lessons and decisions, and kills or revises the hypothesis | ~3 min |

\* Mean across the last 10 tours recorded in `H:\algoritmic_hyblock_data\logs\run.log` (2026-11-23).

A full tour takes roughly 35–40 minutes. The bottleneck is the new-hypothesis step (Codex drafting and Analyst review); backtesting accounts for only a small fraction of wall-clock time.

When a candidate passes the gate, the tour extends: `auditor_review` (Auditor) → `analyst_promote` (Analyst sends the candidate to the second exam or kills it) → `holdout` (second exam, deterministic code). Every 10 tours, an `analyst_curate` step runs in place of a new hypothesis: the Analyst consolidates and merges the lesson memory and refreshes `state/summary.md`.

## Roles

| Role | Model (`config/system.toml`) | Responsibility | Restrictions |
|---|---|---|---|
| Analyst | Claude Fable 5.2, effort high | Writes hypotheses, specs, forecasts, decisions, lessons, and research summaries | Cannot write code, execute scripts, analyze raw data, or run backtests (`NOTLAR.md`) |
| Drafter | Codex gpt-6.2-astra, effort max | Drafts the initial card, spec, and decision for a new hypothesis | Cannot commit records directly; the Analyst reviews all drafts |
| Developer | Claude Opus 5.5, effort high | Translates the spec literally into strategy code without editorializing | Cannot run exploratory data validation or write standalone inspection scripts |
| Harness | Deterministic code (`lab/harness/`) | Runs backtests, fees, slippage, funding, liquidations, stress tests, and gate checks | — |
| Auditor | Claude Opus 5.5, effort high | Inspects gate-passing code for look-ahead bias and strict spec compliance | Does not judge the economic merit of the idea |
| Second exam | Deterministic code (`lab/harness/holdout.py`) | Tests an audited candidate once on locked holdout data and publishes the verdict | — |

The Drafter exists to conserve Claude quota: Codex authors the most expensive part of a new hypothesis (the initial draft) using its own accounts. If all Codex accounts are exhausted, the Analyst writes the draft directly (`lab/codex_draft.py`). Gemini was not invoked as a subordinate agent here because Google's terms of service prohibit invoking Gemini models as a sub-agent of another model (2026-11-29).

## Hypothesis Lifecycle

Each hypothesis stores its current state in `research/<H-id>/card.json`. Allowed transitions are enforced by `lab/state.py`; any invalid transition raises an error.

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> spec_ready
    spec_ready --> implemented
    spec_ready --> needs_clarification
    needs_clarification --> spec_ready
    implemented --> gate_passed
    implemented --> gate_failed
    gate_failed --> spec_ready: revision
    gate_failed --> killed
    gate_passed --> audit_passed
    gate_passed --> audit_failed
    audit_failed --> spec_ready
    audit_failed --> killed
    audit_passed --> holdout_test
    audit_passed --> killed
    holdout_test --> accepted
    holdout_test --> rejected
    accepted --> [*]
    rejected --> [*]
    killed --> [*]
```

The `parked` state (not shown) provides an orchestrator escape hatch if an audit repeatedly fails to execute. Task selection follows strict priority (`lab/state.py` `PRIORITY`): second exam first, then clarification answers, audit, backtest, and implementation; if none are pending, a new hypothesis is created.

Each hypothesis may receive at most 10 revisions (new spec versions; `max_revisions_per_hypothesis`). A single spec may define at most 30 parameter combinations (`max_param_combos_per_spec`).

## Briefing: Everything an Agent Knows

Because every agent starts stateless on each invocation, the orchestrator assembles a role-specific briefing (`lab/context.py`, `lab/briefing_parts.py`). The briefing contains:

- Human directives (`NOTLAR.md`) placed first.
- The Analyst's current summary (`state/summary.md`), active lessons (`state/lessons.jsonl`), graveyard (`state/graveyard.jsonl`), and recent decisions.
- The focus hypothesis's card, spec, and result table (variants, gate criteria, plus independent episode and concentration columns).
- The coverage matrix (how many hypotheses were tested per family and dataset) and the data catalog.

The briefing operates under a 100,000-character budget (`lab/context.py` `MAX_CONTEXT`). The lesson index displays up to 150 lessons, and the summary is truncated if it exceeds 20,000 characters. If the budget is still exceeded, sections are trimmed in order: coverage matrix, graveyard titles, and recent decisions. The data catalog and focus hypothesis are never truncated. Any truncation is surfaced under warnings in `STATUS.md`. To prevent older lessons from silently dropping out over long campaigns, lesson memory is curated every 10 tours. A 200-tour scale test (`tests/test_scale.py`) verifies that the budget remains sufficient.

## File-Based State

| Path | Contents |
|---|---|
| `research/<H-id>/card.json` | Hypothesis card: title, family, mechanism, data inputs, status |
| `research/<H-id>/spec_v<N>.json` | Immutable spec version: rules, variants, forecasts, kill criteria |
| `research/<H-id>/strategy_v<N>.py`, `impl_v<N>.json` | Strategy source code and implementation notes |
| `research/<H-id>/results/RC-*.json` | Per-variant result card: research, validation, stress tests, gate checks |
| `research/<H-id>/audit_v<N>.json` | Audit findings |
| `research/<H-id>/holdout_v<N>.json`, `demoya_hazir.md` | Second-exam verdict and demo-ready deliverable (unreadable by agents) |
| `state/events.jsonl` | Complete event log (cycle start/end, state transitions, errors) |
| `state/decisions.jsonl` | Analyst decision records (`D-…`) |
| `state/lessons.jsonl` | Lessons (`L-…`) with revision history |
| `state/graveyard.jsonl` | Killed ideas, death reasons, and reopening conditions |
| `state/outcomes.jsonl` | Scorecard of Analyst forecasts (forecast calibration) |
| `state/ledger.jsonl` | One row per backtest run; includes holdout metrics, unreadable by agents |
| `state/summary.md` | Analyst's synthesis and pre-flight research checklist |
| `state/run.json` | Trace of the latest `lab run` invocation (PID, start, end, outcome); untracked by Git |
| `STATUS.md` | Status report regenerated from state logs; its status line reflects `state/run.json` |
| `NOTLAR.md` | Human directives and approvals |
| `EKSIKLER.md` | Single canonical list of known gaps and limitations |
| `STOP` | Sentinel file; when present, execution stops before the next cycle |
| `scratch/` | Temporary agent JSON drafts (Codex drafts, decision files) and legacy exploratory scripts; see `scratch/README.md` |

Logs are append-only and written atomically (`lab/store.py`). Shared state is guarded by a single lockfile; if the lock-holding PID has died, the lock is immediately treated as stale and the interrupted step is cleanly closed out.

## Protection Layers

Locked holdout data and human-owned rules are enforced through multiple file-level layers without containers:

1. **Physical separation:** Locked holdout data resides outside the repository under `H:/algoritmic_hyblock_locked`.
2. **Loader guard:** `lab/data/load.py` rejects any read intersecting the locked period unless `allow_holdout=True` is explicitly passed—a flag supplied solely by the second-exam module.
3. **Tool permissions:** Each role is restricted to an explicit tool allowlist (`config/system.toml` `[agents]`). Writing to `config/`, `lab/`, or `tests/`, running `git`, and reading `state/ledger.jsonl`, `STATUS.md`, `holdout_v*.json`, or `demoya_hazir.md` are forbidden for all agents.
4. **Leakage checks:** `lab/harness/leak.py` scans strategy code via AST analysis and truncates the input series at multiple cutoffs to verify that past outputs never change retroactively (prefix invariance).
5. **Auditor:** Manually reviews gate-passing source code for subtle look-ahead leakage and spec adherence.

## Code Map

| Module | Responsibility |
|---|---|
| `lab/orchestrator.py` | Executes one cycle: selects state, builds task, invokes agent, validates postconditions |
| `lab/run.py` | Runs steps across N tours in fresh Python subprocesses |
| `lab/state.py` | Lifecycle state machine, transition rules, next-task priority |
| `lab/agents.py` | Headless Claude agent runner |
| `lab/codex_draft.py` | Delegates new-hypothesis drafting to Codex |
| `lab/context.py`, `lab/briefing_parts.py` | Role-specific briefing assembly |
| `lab/registry.py`, `lab/records.py`, `lab/schemas.py` | Record registration, contracts, and schema validation |
| `lab/fingerprint.py` | Hypothesis similarity check (threshold 0.6) |
| `lab/memory.py` | Lesson memory and periodic curation |
| `lab/status.py` | `STATUS.md` generation |
| `lab/store.py`, `lab/gitops.py` | Atomic file I/O, locking, and Git operations |
| `lab/gate.py` | Gate criteria evaluation |
| `lab/harness/runner.py` | Variant execution, research screening, stress testing, and gating |
| `lab/harness/simulate.py` | Cross-margin vectorized portfolio simulator |
| `lab/harness/metrics.py` | Period metrics and trade attribution |
| `lab/harness/holdout.py` | Second exam (locked holdout evaluation) |
| `lab/harness/leak.py`, `lab/harness/bars.py`, `lab/harness/bar_cache.py`, `lab/harness/api.py` | Leakage checks, bar construction, bar caching, and strategy API |
| `lab/data/*` | Download, conversion, quality checks, Hyblock import/verification, and guarded loading |

The test suite lives under `tests/` (555 tests as of 2026-11-29, all passing): `.venv/Scripts/python -m pytest`.
