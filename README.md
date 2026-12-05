<p align="center">
  <img src="docs/assets/hero-banner.svg" alt="Autonomous Quant Lab — Zero-Trust Multi-Agent Quantitative Research Engine" width="100%" />
</p>

<p align="center">
  <a href="#verified-benchmark-results"><img src="https://img.shields.io/badge/Sealed_Strategies-6_Qualified_(5_Families)-10B981?style=for-the-badge" alt="6 Qualified Strategies" /></a>
  <a href="#billion-row-microstructure-archive"><img src="https://img.shields.io/badge/Verified_Data-1.88B_Rows_·_13_Venues-38BDF8?style=for-the-badge" alt="1.88B Verified Rows" /></a>
  <a href="#engineering-verification--test-suite"><img src="https://img.shields.io/badge/Automated_Tests-1%2C326_Cases_(73_Modules)-F59E0B?style=for-the-badge" alt="1,326 Automated Test Cases" /></a>
  <a href="#zero-trust-multi-agent-architecture"><img src="https://img.shields.io/badge/Architecture-Zero--Trust_Multi--Agent-818CF8?style=for-the-badge" alt="Zero-Trust Architecture" /></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.13%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13+" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-64748B?style=for-the-badge" alt="MIT License" /></a>
</p>

<p align="center">
  <strong>An end-to-end autonomous multi-agent quantitative research laboratory built on a zero-trust deterministic Python control plane.</strong><br/>
  LLM agents formulate microstructure hypotheses, write strategy code, and conduct blind adversarial audits — while an isolated deterministic engine enforces zero lookahead leakage, realistic perpetual-futures execution friction, air-gapped holdout testing, and SHA-256 cryptographic artifact sealing.
</p>

<p align="center">
  <a href="#why-this-system-exists">Why This Exists</a> •
  <a href="#verified-benchmark-results">Benchmark Results</a> •
  <a href="#disciplined-research-funnel">Research Funnel</a> •
  <a href="#zero-trust-multi-agent-architecture">Architecture</a> •
  <a href="#key-engineering-innovations">Engineering Highlights</a> •
  <a href="#quickstart--reproducibility">Quickstart</a> •
  <a href="#documentation-map">Documentation</a>
</p>

---

## Why This System Exists

Most LLM-driven algorithmic trading prototypes fail for structural—not modeling—reasons:
1. **Self-Grading Hallucinations:** Agents run ad-hoc notebooks on unfiltered data, cherry-pick backtests, and summarize away drawdowns or costs.
2. **Lookahead & Causality Leakage:** Subtle pandas `.shift()`, centered rolling windows, or exchange data publication lags silently inflate backtests.
3. **Holdout Contamination:** Agents inspect test-period PnL and iteratively "tune" rules until historical noise passes.
4. **Unrealistic Simulation:** Ignored 8-hour perpetual funding transfers, zero slippage, absent margin tiers, and unchecked leverage.

**Autonomous Quant Lab** eliminates these failure modes by architectural construction:
- **Zero-Trust Separation of Concerns:** Research and audit workers run with **zero filesystem, terminal, or network write access**. They reason strictly over frozen task packets and emit schema-validated JSON; a **deterministic Python control plane** is the sole writer to state, ledger, backtests, and sealed strategy artifacts.
- **Formal Causality Enforcement:** Every candidate strategy must pass both an **AST static sandbox validator** and a **5-cut prefix-truncation lookahead invariance test** (`20%`, `35%`, `50%`, `65%`, `80%`) plus strict `available_ts` bar-close alignment before a single performance metric is accepted.
- **Air-Gapped Holdout Vault:** Locked test data (`2026-07-01` → `2026-11-15`) lives in a physically isolated directory unreachable by any LLM agent; every exposure is permanently logged in `state/test_exposures.jsonl`.
- **Dual Blind Adversarial Auditing:** Candidates passing quantitative gates undergo two independent code-and-methodology audits verifying spec fidelity, causality, and accounting integrity prior to sealing.

---

## Verified Benchmark Results

Across **76 autonomously researched hypotheses**, **2,452 deterministic backtest executions**, and **13 alpha families**, **6 independent strategies** passed every quantitative gate, leakage test, stress test, dual adversarial audit, and air-gapped locked holdout evaluation—achieving **positive net returns after fees, slippage, and funding in all three chronological splits** (`Research`, `Validation`, and `Locked Test`) with **zero liquidations** and conservative **≤ 0.35× max gross exposure**.

<p align="center">
  <img src="docs/assets/strategy-performance.png" alt="Sealed Strategy Performance and Stress Benchmark" width="100%" />
</p>

| Sealed Strategy | Alpha Family | Decision Cadence | Research Net (22m) | Validation Net (10m) | Locked Test Net (4.5m) | Combined Net | Combined Sharpe | Combined Sortino | Locked Test Sharpe | Combined MaxDD | Profit Factor | Trades | Val 1.5× Cost Stress | Val +1-Bar Delay |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **[H-0073](products/README.md#h-0073--perpetual-liquidity-to-churn-volatility)** | `volatility` | 1h / 1d | **+11.67%** | **+6.51%** | **+4.47%** | **+24.25%** | **1.22** | **2.02** | **2.00** | **4.13%** | **1.88** | 116 | +6.14% | +6.09% |
| **[H-0034](products/README.md#h-0034--pure-coin-m-whale-retail-divergence)** | `positioning` | 1h / 8h | +1.68% | **+12.84%** | **+6.44%** | **+22.13%** | 0.93 | 1.49 | **2.16** | 9.71% | **1.78** | 54 | +12.67% | +12.44% |
| **[H-0066](products/README.md#h-0066--near-touch-order-book-replenishment)** | `mean_reversion` | 1h / 8h | +5.06% | **+13.75%** | +1.68% | **+21.52%** | **1.19** | **1.87** | 0.74 | **5.59%** | 1.59 | 143 | +13.32% | +13.64% |
| **[H-0062](products/README.md#h-0062--coin-m-account-velocity--global-oi-commitment)** | `open_interest` | 1h / 12h | +0.66% | **+13.13%** | +1.71% | **+15.82%** | 0.65 | 1.17 | 0.70 | 11.59% | 1.55 | 51 | +12.86% | +12.13% |
| **[H-0049](products/README.md#h-0049--dual-venue-coin-m-account-count-positioning)** | `positioning` | 1h / 8h | +4.08% | **+8.42%** | +1.17% | **+14.17%** | 0.72 | 1.15 | 0.61 | 7.67% | 1.57 | 87 | +8.20% | +8.64% |
| **[H-0043](products/README.md#h-0043--early-spot-aggressive-flow--trailing-channel)** | `trend` | 1h / 4h | +2.16% | **+9.18%** | +2.22% | **+14.02%** | 0.58 | 0.91 | 0.72 | 6.72% | 1.18 | 183 | +8.68% | +7.94% |

> **Full Strategy Mechanisms, Cryptographic Package IDs & Statistical Disclosures:** See the dedicated **[Sealed Strategy Showcase (`products/README.md`)](products/README.md)**. All 6 strategies retain **86%–103%** of validation return under a **+1-bar execution delay** and remain solidly profitable under **1.5× fee & slippage stress**.

---

## Disciplined Research Funnel

A rigorous quantitative lab rejects far more ideas than it promotes. Out of **76 hypotheses** systematically tested across **13 distinct microstructure alpha families**, **53** were killed early at pre-holdout gates, **15** were rejected on holdout or audit, **2** remain active in the pipeline (`H-0075` gate-passed, `H-0076` spec-ready), and **6** (`7.9%`) earned cryptographically sealed `qualified_historical` status. Every failure is distilled into append-only institutional memory (**1,022 native lessons**, **68 graveyard entries**, **444 logged research decisions**) to prevent duplicated dead-ends.

<p align="center">
  <img src="docs/assets/research-funnel.png" alt="Autonomous Research Funnel and Cumulative Ledger Runs" width="100%" />
</p>

| Campaign Metric | Verified Value | Canonical Artifact |
|---|---:|---|
| Total Hypotheses Researched | **76** (`H-0001` – `H-0076`) | [`research/`](research/) |
| Alpha Families Explored | **13** (Positioning, Volatility, Mean Reversion, Open Interest, Trend, Order Flow, Liquidation, Pairs, Basis, Carry/Funding, Breakout, Event, Seasonality) | [`research/`](research/) |
| Deterministic Backtest Ledger Runs | **2,452** | [`state/ledger.jsonl`](state/ledger.jsonl) |
| Autonomous Native Research Rounds | **54** | [`state/native_rounds.jsonl`](state/native_rounds.jsonl) |
| Recorded Autonomous Decisions | **444** native + **53** legacy | [`state/native_decisions.jsonl`](state/native_decisions.jsonl) |
| Distilled Empirical Lessons | **1,022** native + **105** legacy | [`state/native_lessons.jsonl`](state/native_lessons.jsonl) |
| Graveyarded Ideas (Anti-Duplication) | **68** | [`state/graveyard.jsonl`](state/graveyard.jsonl) |
| Sealed Historical Products | **6** (`H-0034`, `H-0043`, `H-0049`, `H-0062`, `H-0066`, `H-0073`) | [`products/`](products/README.md) |
| Continuous Git History | **941+ commits** (architecture, audits, acceleration, evidence) | `git log` |

---

## Zero-Trust Multi-Agent Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="Zero-Trust Multi-Agent Quantitative Research Architecture" width="100%" />
</p>

### Autonomous Hypothesis-to-Product Lifecycle

```mermaid
flowchart LR
    A["Dual Blind Analysts\n(analysis-carbon & analysis-neon)"] -->|"Frozen Hypothesis & Spec\n(Schema-Validated JSON)"| B["Deterministic Broker\n(SQLite Durable Queue)"]
    B -->|"Spec Packet Only\n(Zero Raw Data)"| C["Bounded Developer\n(Opus CLI + Gemini Fallback)"]
    C -->|"Strategy Python Source\n(No Direct File Writes)"| D{"Zero-Leakage Engine\nAST Sandbox +\n5-Cut Prefix Check"}
    D -->|"Mechanical Defect"| C
    D -->|"Verified Causal"| E["Deterministic Backtester\nResearch + Validation +\n1.5× Cost & +1-Bar Stress"]
    E -->|"Gate Failed"| F["Graveyard & Lessons\n(Institutional Memory)"]
    E -->|"Gate Passed"| G["Dual Blind Auditors\n(audit-carbon & audit-neon)"]
    G -->|"Audit Defect"| C
    G -->|"Dual Pass"| H["Air-Gapped Holdout Vault\n(allow_holdout=True)\nLogged in test_exposures"]
    H -->|"Net Positive & MaxDD ≤ 25%"| I["SHA-256 Sealed Product\nproducts/H-XXXX/<sha256>/"]
    H -->|"Holdout Failed"| F
```

---

## Key Engineering Innovations

### 1. Zero-Trust Sandboxed Multi-Agent Control Plane
- **Strict Capability Separation:** `hyblock-research-worker` profiles execute with **zero filesystem, terminal, MCP, or network tools**; `hyblock-data-worker` is restricted exclusively to read-only web discovery emitting declarative source manifests.
- **Sole Canonical Writer:** All canonical mutations—hypothesis cards, specs, strategy files, ledger records, receipts, and sealed products—are written atomically by the deterministic Python broker (`lab/native/`) after cryptographic hash and schema verification.
- **Hybrid Multi-Model Execution & Resilience:** A single Gemini controller orchestrates six logical lanes (`analysis-carbon`, `analysis-neon`, `developer-neon`, `audit-carbon`, `audit-neon`, `data-neon`) alongside bounded official CLI Opus runners for developer/audit acceleration with proactive quota inspection, automatic controller fallback, lease/crash recovery, and **Linux `cgroup v2` OOM isolation**.

### 2. Formal Leakage Prevention & Scientific Counterexample Proofs
- **Static AST Contract Validator (`lab/harness/leak.py`):** Blocks non-deterministic calls, forbidden I/O/network imports, hidden state leaks, and invalid dataset declarations before execution.
- **5-Cut Prefix-Truncation Invariance:** Re-runs every candidate strategy across five truncated data prefixes (`20%`, `35%`, `50%`, `65%`, `80%`) and requires bit-exact weight agreement on all overlapping bars—catching subtle lookahead bugs automatically.
- **Formal Optimization Critique (`docs/16` & `docs/17`):** Before accelerating backtest verification, the system formally constructed multi-process counterexamples proving that prefix-invariance alone does not imply full determinism, motivating strict deterministic scope gating (`P4A`) and lease-safety proofs (`docs/validation/analysis_speed_plan/`).

### 3. Billion-Row Microstructure Archive & Streaming Mmap Engine
- **1,876,974,057 Verified Microstructure Rows:** Covers **1,508 verified Parquet tables**, **20 Hyblock Capital microstructure endpoints**, and **13 spot/perpetual/quarterly exchanges** (`Binance`, `Bybit`, `OKX`, `Deribit`, `Hyperliquid`) plus Binance USDT-M 1-minute klines, mark prices, 8-hour funding rates, and 5-minute native metrics (`2023-11-01` – `2026-11-15`).
- **Row-for-Row Verification:** `lab data hyblock-verify` verifies every single row count and null cell count across all 1,508 tables directly against source archive catalogs ([`state/hyblock_verify.md`](state/hyblock_verify.md)).
- **Memory-Mapped Streaming Execution:** Large multi-exchange Hyblock feeds stream through read-only memory-mapped Parquet buffers without deep-copy memory spikes, enabling 2,452+ full historical runs on a modest `2 vCPU / 16 GB RAM` VM.

### 4. High-Fidelity Perpetual Futures Execution Simulator
- **Exact Point-in-Time Availability (`available_ts`):** Every external feed row is aligned strictly to the first bar close at or after its true publication timestamp (`on_bars`).
- **Realistic Friction & Derivatives Mechanics:** Models `5 bps` taker fee (`2 bps` maker reference), `2 bps` slippage, **pre-trade 8-hour funding attribution** (so opening a position at a funding timestamp never pays/receives unearned prior-bar funding), tiered Binance maintenance margin brackets, forced liquidation mechanics, `1.5×` transaction-cost stress, and `+1-bar` execution delay stress.

### 5. Engineering Verification & Test Suite
- **39,398 lines of Python** across `lab/` (`76` modules, `19,251` LOC), `tests/` (`73` test modules, `17,696` LOC), and `scripts/` + `workflows/` (`9` files, `2,451` LOC).
- **1,326 automated test cases** (`760` test functions across `73` test modules, `pytest`) covering every deterministic invariant—including 200-round memory/briefing scale stress tests, end-to-end synthetic hypothesis-to-product integration tests, and adversarial hook/path traversal security tests. *(Note: the 12 `/proc` / Win32 process-start identity checks target Linux/Windows production hosts.)*

---

## Billion-Row Microstructure Archive

<details>
<summary><strong>Click to expand the 20 verified Hyblock microstructure feeds & 13 covered venues (1.88B rows)</strong></summary>

| Feed Family | Datasets | Venues Covered |
|---|---|---|
| **Order Book Depth & Microstructure** | `hb_best_bid_ask`, `hb_bid_ask`, `hb_bid_ask_delta`, `hb_bid_ask_ratio`, `hb_bid_ask_spread` | Binance (Spot, USDT-M, COIN-M), Bybit (Spot, USDT-M, COIN-M), OKX (Spot, USDT-M, COIN-M, Quarterly), Deribit, Hyperliquid (Spot, USDT-M) |
| **Order Flow & Volume CVD** | `hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta` | Cross-venue spot & perpetual aggressive buy/sell bucketed flows (all 7 notional size buckets) |
| **Positioning & Cohort Structure** | `hb_whale_retail_delta`, `hb_top_trader_positions`, `hb_top_trader_accounts`, `hb_global_accounts` | Crypto-native COIN-M & USDT-M whale vs. retail account/position positioning |
| **Open Interest & Leverage** | `hb_open_interest`, `hb_open_interest_delta`, `hb_funding_rate` | Multi-venue open interest expansion/contraction and cross-exchange funding |
| **Liquidations & Estimated Maps** | `hb_liquidation`, `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_levels`, `hb_liquidation_heatmap` | Realized forced liquidations + estimated liquidation level clusters |
| **Core Exchange Feeds** | `klines_1m`, `mark_1m`, `funding`, `metrics_5m` | 20 liquid Binance USDT-M perpetual contracts (SHA-256 verified Binance Vision archives) |

Full schema, coverage dates, and availability semantics: **[`config/data_catalog.md`](config/data_catalog.md)** · **[`state/hyblock_verify.md`](state/hyblock_verify.md)** · **[`state/data_quality.md`](state/data_quality.md)**.

</details>

---

## Quickstart & Reproducibility

### 1. Environment Setup (Python 3.13+)

```bash
git clone https://github.com/ozncv2/autonomous-quant-lab.git
cd autonomous-quant-lab

python3.13 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-native-dev.txt
pip install -e . --no-deps
```

### 2. Run the Full 1,326-Case Verification Suite

```bash
python -m pytest
```

### 3. Core CLI & Deterministic Research Commands

```bash
# Export JSON Schemas for all canonical artifacts (cards, specs, audits, results)
python -m lab export-schemas

# Validate records against strict Pydantic/JSON Schema contracts
python -m lab validate templates/hypothesis_card.example.json

# Inspect native controller health, queue, and maintenance state
python -m lab native doctor
python -m lab native status
python -m lab native maintenance status

# Static AST + 5-cut prefix-truncation leakage check on a strategy
python -m lab leakcheck H-0073

# Run deterministic Research + Validation backtest harness (never reads locked holdout)
python -m lab backtest H-0073

# Cryptographically verify & deterministically reproduce any sealed product (requires sealed data snapshot)
python -m lab.native.publish reproduce H-0073
```

> **Market Data Note:** Raw multi-gigabyte Parquet archives are stored outside Git (`config/data.toml` & `config/native.toml`). Public Binance USDT-M datasets (`klines_1m`, `mark_1m`, `funding`, `metrics_5m`) can be downloaded directly from Binance Vision via `python -m lab data download`. Hyblock microstructure datasets require a private Hyblock data archive configured locally. The **1,326-case test suite**, schema validators, and all **6 sealed strategy packages/source files/metrics** are fully inspectable and runnable out of the box without external data!

---

## Repository Structure & Documentation Map

| Path | Description |
|---|---|
| **[`products/README.md`](products/README.md)** | **Sealed Strategy Showcase** — deep dive into all 6 qualified strategies (`H-0073`, `H-0034`, `H-0066`, `H-0062`, `H-0049`, `H-0043`) |
| **[`docs/README.md`](docs/README.md)** | **Complete Documentation Index** (all 17 architecture, data, simulation, operations, and performance engineering specs) |
| [`lab/`](lab/) | Core Python engine (`76` modules): deterministic broker, backtest harness, leak checker, data layer, CLI, native controller runtime |
| [`tests/`](tests/) | Automated verification suite (`73` modules, `760` test functions, `1,326` parametrized test cases) |
| [`research/`](research/) | Complete chronological audit trail of all `76` hypotheses (`H-0001` – `H-0076`): cards, specs, Python strategies, results, audits |
| [`state/`](state/) | Append-only institutional memory (`ledger.jsonl`, `native_decisions.jsonl`, `native_lessons.jsonl`, `graveyard.jsonl`, `test_exposures.jsonl`) |
| [`reports/`](reports/) | Independent system audit (`2026-11-29`) and deep literature reviews on autonomous LLM quant research & free crypto perp data |
| [`config/`](config/) | Human-owned acceptance gates (`gate.toml`), trading parameters (`system.toml`), native runtime (`native.toml`), and [`data_catalog.md`](config/data_catalog.md) |
| [`workflows/`](workflows/) & [`.agents/`](.agents/) | Sandboxed agent worker profiles, dynamic native workflows, and workspace hook enforcement |
| [`STATUS.md`](STATUS.md) & [`EKSIKLER.md`](EKSIKLER.md) | Live campaign summary and transparent engineering limitations register |

<details>
<summary><strong>Complete Index of Technical Documents (docs/01 – docs/17 & reports/)</strong></summary>

- **Core System & Methodology:**
  - [`docs/01-amac-ve-kapsam.md`](docs/01-amac-ve-kapsam.md) — Project Purpose, Scope & Acceptance Criteria
  - [`docs/02-mimari.md`](docs/02-mimari.md) — Multi-Agent System Architecture & Lifecycle
  - [`docs/03-veri.md`](docs/03-veri.md) — Market Data Architecture, Splits & Hyblock Archive
  - [`docs/04-backtest-ve-kapi.md`](docs/04-backtest-ve-kapi.md) — Perpetual Backtest Simulator, Friction Model & Acceptance Gates
  - [`docs/05-gecmis-ve-sonuclar.md`](docs/05-gecmis-ve-sonuclar.md) — Campaign History & Early Empirical Findings
  - [`docs/06-sorunlar-ve-riskler.md`](docs/06-sorunlar-ve-riskler.md) — Failure Modes, Known Boundaries & Structural Risks
  - [`docs/07-iyilestirmeler-ve-yol-haritasi.md`](docs/07-iyilestirmeler-ve-yol-haritasi.md) — Engineering Improvements & Research Roadmap
  - [`docs/08-isletim.md`](docs/08-isletim.md) — Operations Runbook
  - [`docs/09-sozluk.md`](docs/09-sozluk.md) — Quantitative & Systems Glossary
- **Autonomous Native Runtime & Acceleration Engineering:**
  - [`docs/10-antigravity-native-tasarim.md`](docs/10-antigravity-native-tasarim.md) — Autonomous Native Research Design Specification
  - [`docs/11-antigravity-baslatma.md`](docs/11-antigravity-baslatma.md) — Isolated Bootstrap & Lane Architecture Reference
  - [`docs/12-antigravity-dogrulama.md`](docs/12-antigravity-dogrulama.md) — Native Verification & Test Coverage Report
  - [`docs/13-antigravity-son-adimlar.md`](docs/13-antigravity-son-adimlar.md) — Historical Multi-Lane Acceptance Reference
  - [`docs/14-antigravity-otonom-isletim.md`](docs/14-antigravity-otonom-isletim.md) — Single-Controller Autonomous Operating Contract (Active)
  - [`docs/15-uzaktan-vm-baglanti-ve-takip.md`](docs/15-uzaktan-vm-baglanti-ve-takip.md) — Remote Cloud VM Operations & Monitoring Guide (IAP SSH)
  - [`docs/16-analiz-hizlandirma-gelistirme-plani.md`](docs/16-analiz-hizlandirma-gelistirme-plani.md) — Lossless Analysis Acceleration Engineering Plan (v3)
  - [`docs/17-analiz-hizlandirma-kanit-ve-elestiri.md`](docs/17-analiz-hizlandirma-kanit-ve-elestiri.md) — Formal Counterexamples, Determinism Proofs & Evidence Ledger
- **Independent Audit & Literature Reviews:**
  - [`reports/2026-11-29-bagimsiz-denetim.md`](reports/2026-11-29-bagimsiz-denetim.md) — Independent High-Severity Trading System Security & Correctness Audit
  - [`reports/Otonom algoritmik trade araştırma yöntemleri.md`](reports/Otonom%20algoritmik%20trade%20ara%C5%9Ft%C4%B1rma%20y%C3%B6ntemleri.md) — Survey of Autonomous Algorithmic Trading & Anti-Overfitting Methods
  - [`reports/Ücretsiz geçmiş kripto perp verisi.md`](reports/%C3%9Ccretsiz%20ge%C3%A7mi%C5%9F%20kripto%20perp%20verisi.md) — Survey of Free Historical Crypto Perpetual Futures Data Sources

</details>

---

## Scientific Integrity & Risk Disclosure

This project is built as an **open quantitative systems & autonomous AI research platform**, not a commercial trading product:

- **Explicit `historical_only` Labeling:** Every sealed strategy in `products/` passed retrospective archive splits (`2023-11-01` – `2026-11-15`). Reusing a finite historical archive across 76 hypotheses introduces multiple-testing selection bias; therefore, cumulative test exposures (`state/test_exposures.jsonl`), Deflated Sharpe Ratios, and block-bootstrap p-value warnings are transparently logged alongside every metric.
- **No Live Execution / No Financial Advice:** This repository does not execute live orders, connect to live brokerage accounts, or constitute investment advice. Past simulated performance—even under strict causality and friction modeling—does not guarantee future real-market returns.

---

## Citation & License

If you reference this architecture, zero-trust evaluation methodology, or benchmark artifacts in academic or technical work:

```bibtex
@software{ozenc2026autonomous_quant_lab,
  author       = {Samet {\"O}zen{\c{c}}},
  title        = {Autonomous Quant Lab: Zero-Trust Multi-Agent Quantitative Research Engine for Crypto Perpetual Microstructure},
  year         = {2026},
  url          = {https://github.com/ozncv2/autonomous-quant-lab},
  license      = {MIT}
}
```

Released under the **[MIT License](LICENSE)** · Copyright © 2026 Samet Özenç.
