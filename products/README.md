# Sealed Strategy Showcase (`products/`)

This directory contains all **6 cryptographically sealed historical strategies** discovered, implemented, stress-tested, and independently dual-audited by the **Autonomous Quant Lab** research engine across 76 evaluated hypotheses and 2,452 deterministic backtest executions.

> **Cryptographic Integrity Notice:** Every subdirectory `products/H-XXXX/<candidate_sha256>/` is sealed by its own `package.json` SHA-256 manifest covering `strategy.py`, `spec.json`, `card.json`, `metrics.json`, `selected_result.json`, `holdout_result.json`, `audit.json`, `reproduction.json`, and `historical_only.md`. Those sealed artifact files are intentionally preserved byte-for-byte without modification so deterministic verification (`python -m lab.native.publish reproduce <H-ID>`) remains 100% intact.

---

## Executive Benchmark Summary

All figures below are **net of 5 bps taker fees, 2 bps slippage, and 8-hour funding payments** on Binance USDT-M perpetuals (`BTCUSDT` and `ETHUSDT`), evaluated over three strictly separated chronological regimes under conservative volatility targeting (**max gross exposure ≤ 0.35×**, **zero liquidations** across all 6 strategies):

- **Research Split (22 months):** `2023-11-01` → `2025-08-31`
- **Validation Split (10 months):** `2025-09-01` → `2026-06-30`
- **Locked Holdout Test (4.5 months):** `2026-07-01` → `2026-11-15` *(air-gapped from all LLM agents)*

| Strategy | Alpha Family | Cadence | Research Net | Validation Net | Locked Test Net | Combined Net | Combined Sharpe | Combined Sortino | Test Sharpe | Combined MaxDD | Profit Factor | Closed Trades | Val 1.5× Cost Stress | Val +1-Bar Delay |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **[H-0073](#h-0073--perpetual-liquidity-to-churn-volatility)** | `volatility` | 1h / 1d | **+11.67%** | **+6.51%** | **+4.47%** | **+24.25%** | **1.22** | **2.02** | **2.00** | **4.13%** | **1.88** | 116 | +6.14% | +6.09% |
| **[H-0034](#h-0034--pure-coin-m-whale-retail-divergence)** | `positioning` | 1h / 8h | +1.68% | **+12.84%** | **+6.44%** | **+22.13%** | 0.93 | 1.49 | **2.16** | 9.71% | **1.78** | 54 | +12.67% | +12.44% |
| **[H-0066](#h-0066--near-touch-order-book-replenishment)** | `mean_reversion` | 1h / 8h | +5.06% | **+13.75%** | +1.68% | **+21.52%** | **1.19** | **1.87** | 0.74 | **5.59%** | 1.59 | 143 | +13.32% | +13.64% |
| **[H-0062](#h-0062--coin-m-account-velocity--global-oi-commitment)** | `open_interest` | 1h / 12h | +0.66% | **+13.13%** | +1.71% | **+15.82%** | 0.65 | 1.17 | 0.70 | 11.59% | 1.55 | 51 | +12.86% | +12.13% |
| **[H-0049](#h-0049--dual-venue-coin-m-account-count-positioning)** | `positioning` | 1h / 8h | +4.08% | **+8.42%** | +1.17% | **+14.17%** | 0.72 | 1.15 | 0.61 | 7.67% | 1.57 | 87 | +8.20% | +8.64% |
| **[H-0043](#h-0043--early-spot-aggressive-flow--trailing-channel)** | `trend` | 1h / 4h | +2.16% | **+9.18%** | +2.22% | **+14.02%** | 0.58 | 0.91 | 0.72 | 6.72% | 1.18 | 183 | +8.68% | +7.94% |

<p align="center">
  <img src="../docs/assets/strategy-performance.png" alt="Sealed Strategy Performance and Stress Resilience Benchmark" width="100%" />
</p>

---

## Strategy Profiles

### H-0073 — Perpetual Liquidity-to-Churn Volatility
- **Package:** [`products/H-0073/f409b8b68aa465d78dd6e18d98e02a8a3ab05d81ccc830728604d34880574b06/`](H-0073/f409b8b68aa465d78dd6e18d98e02a8a3ab05d81ccc830728604d34880574b06/)
- **Alpha Family:** `volatility` | **Execution / Decision Grid:** `1h` / `04:00 UTC daily` | **Universe:** `BTCUSDT`, `ETHUSDT`
- **Microstructure Feeds:** `hb_bid_ask_delta@binance_perp_stable`, `hb_bid_ask_delta@binance_perp_coin`, `hb_bid_ask_delta@bybit_perp_coin`
- **Economic Mechanism:** Measures the real-time balance between sustained institutional passive limit-order commitment and high-frequency quote flickering / panic depth pulling via a causal, baseline-centered Liquidity Signal-to-Churn Ratio (`SCR_cent = (L_net - med_90(L_net)) / Churn_1m`), orthogonalized against contemporaneous returns (`I(0)`-on-`I(0)`). Operates strictly on 100% live-recorded order-book delta feeds.
- **Key Highlights:** Highest combined return (**+24.25%**), highest combined Sharpe (**1.22**) & Sortino (**2.02**), lowest maximum drawdown (**4.13%**), strong ex-best-month return (**+17.46%**), and **75.0% win rate / 2.00 Sharpe** in the locked holdout test.
- **Audit & Diagnostics:** Passed dual independent adversarial audit (`verdict: pass`). Logged informational warnings: `trades_total`, `validation_block_p_value`, `test_block_p_value`; Deflated Sharpe Ratio: `0.0058`.
- **Reproduce:** `python -m lab.native.publish reproduce H-0073`

---

### H-0034 — Pure COIN-M Whale–Retail Divergence
- **Package:** [`products/H-0034/0ee64be094d3c0227c3c947a02dad4c2d4119794cca478d57d945a536131ed53/`](H-0034/0ee64be094d3c0227c3c947a02dad4c2d4119794cca478d57d945a536131ed53/)
- **Alpha Family:** `positioning` | **Execution / Decision Grid:** `1h` / `8h UTC` | **Universe:** `BTCUSDT`, `ETHUSDT`
- **Microstructure Feeds:** `hb_whale_retail_delta`, `hb_top_trader_positions@binance_perp_coin`, `hb_global_accounts@binance_perp_coin`
- **Economic Mechanism:** Isolates the dimensionless spread between position-weighted top-20% whale long exposure and equal-weighted global retail account long share on crypto-native coin-margined (`binance_perp_coin`) perpetual contracts—a dataset completely absent from native Binance USDT-M `metrics_5m`. Applies scale-invariant `W_180`/`W_60` standardization, hysteresis exits, and correlation-discounted `<=0.35x` inverse-volatility sizing with hourly `>=1.50x` volatility-spike risk trims.
- **Key Highlights:** **+22.13%** combined net return, **+12.84%** validation net return (Sharpe **1.83**), **+6.44%** locked test net return (Sharpe **2.16**, Sortino **4.36**, Profit Factor **6.45**, **85.7% win rate**), and **96.9%** profit retention under +1-bar execution delay.
- **Audit & Diagnostics:** Passed dual independent adversarial audit (`verdict: pass`). Logged informational warnings: `trades_total`, `trades_validation`, `validation_block_p_value`, `test_block_p_value`; Deflated Sharpe Ratio: `0.0222`.
- **Reproduce:** `python -m lab.native.publish reproduce H-0034`

---

### H-0066 — Near-Touch Order-Book Replenishment
- **Package:** [`products/H-0066/8df2c4273e77999f17cc1922f2523a41aa376f63067df369f0b4f032ff48ebf0/`](H-0066/8df2c4273e77999f17cc1922f2523a41aa376f63067df369f0b4f032ff48ebf0/)
- **Alpha Family:** `mean_reversion` | **Execution / Decision Grid:** `1h` / `04/12/20 UTC (8h)` | **Universe:** `BTCUSDT`, `ETHUSDT`
- **Microstructure Feeds:** `hb_bid_ask@binance_spot`, `hb_bid_ask@binance_perp_stable`, `hb_bid_ask@bybit_perp_coin`
- **Economic Mechanism:** Decomposes near-touch (`0–1%` of mid-price) resting order-book imbalance into (1) mechanical negative price-rolling drift and (2) genuine active passive liquidity replenishment by market makers via causal Gram–Schmidt return orthogonalization (`I(0)`-on-`I(0)`). Notably demonstrates the value of adversarial code auditing: v1 caught and repaired a subtle `np.convolve` kernel-reversal bug across all 30 diagnostic profiles before re-verification.
- **Key Highlights:** **+21.52%** combined net return, **1.19** combined Sharpe, **5.59%** combined MaxDD, **62.2%** combined win rate across **143 closed trades**, **2.58** validation Sharpe (73.3% win rate), and **99.2%** retention under +1-bar delay.
- **Audit & Diagnostics:** Passed dual independent adversarial audit (`verdict: pass`). Highest Deflated Sharpe Ratio among sealed candidates (`0.0948`); logged warnings: `validation_block_p_value`, `test_block_p_value`.
- **Reproduce:** `python -m lab.native.publish reproduce H-0066`

---

### H-0062 — COIN-M Account Velocity × Global OI Commitment
- **Package:** [`products/H-0062/6e98e61336044b68e1f8b29b5574f58fa466d063ccf5183357c8161b4d3dc0a7/`](H-0062/6e98e61336044b68e1f8b29b5574f58fa466d063ccf5183357c8161b4d3dc0a7/)
- **Alpha Family:** `open_interest` | **Execution / Decision Grid:** `1h` / `06/18 UTC (12h)` | **Universe:** `BTCUSDT`, `ETHUSDT`
- **Microstructure Feeds:** `hb_top_trader_accounts`, `hb_global_accounts`, `hb_open_interest` (multi-venue CORE4)
- **Economic Mechanism:** Combines return-MACD-orthogonalized dual-venue COIN-M (`binance_perp_coin`, `okx_perp_coin`) account-tier rotation velocity with a physically expanding, unit-snapped global multi-venue open-interest commitment gate (`Z_oi_orth >= +0.25` and `m_oi > 0`). Enters strictly at fresh wave onset (`wave_age == 0`) and exits at zero-equilibrium, avoiding stale crowding.
- **Key Highlights:** **+15.82%** combined net return, **+13.13%** validation return (Sharpe **1.53**, Profit Factor **3.15**), **+1.71%** locked test return (Sharpe **0.70**), and **+12.86%** validation return under 1.5× cost stress.
- **Audit & Diagnostics:** Passed dual independent adversarial audit (`verdict: pass`). Logged informational warnings on small trade sample (`51` total / `4` in 4.5-month holdout) and block p-values; Deflated Sharpe Ratio: `0.0066`.
- **Reproduce:** `python -m lab.native.publish reproduce H-0062`

---

### H-0049 — Dual-Venue COIN-M Account-Count Positioning
- **Package:** [`products/H-0049/24e0e278ac1704bd79539f66156519b437cd6bef0ba7c0c836fbf5bd79c469c4/`](H-0049/24e0e278ac1704bd79539f66156519b437cd6bef0ba7c0c836fbf5bd79c469c4/)
- **Alpha Family:** `positioning` | **Execution / Decision Grid:** `1h` / `8h UTC` | **Universe:** `BTCUSDT`, `ETHUSDT`
- **Microstructure Feeds:** `hb_top_trader_accounts`, `hb_global_accounts` (`binance_perp_coin` + `okx_perp_coin`)
- **Economic Mechanism:** Replaces size-weighted top-trader position ratios (which suffer from mega-notional 1× synthetic-USD cash-and-carry hedging distortion) with 1-vote-per-account linear cohort separation (`D_pct = p_top - p_glob`) across two independent COIN-M exchanges (`Binance` + `OKX`). Uses MAD-safe pre-EMA `tanh` stabilization and freeze-quarantined `W_90` hysteresis.
- **Key Highlights:** **+14.17%** combined net return, remarkably balanced **50.2% BTC / 49.8% ETH** profit contribution, **+8.42%** validation net return (Sharpe **1.35**, Profit Factor **2.24**), and **+8.64%** return under +1-bar execution delay (102.6% retention).
- **Audit & Diagnostics:** Passed dual independent adversarial audit (`verdict: pass`). Logged informational warnings on trade count and block p-values; Deflated Sharpe Ratio: `0.0064`.
- **Reproduce:** `python -m lab.native.publish reproduce H-0049`

---

### H-0043 — Early Spot Aggressive Flow + Trailing Price Channel
- **Package:** [`products/H-0043/06c4e4496847c247beb7f1ac05c32208d56d8889f94bebd3ea1b51012ce9778b/`](H-0043/06c4e4496847c247beb7f1ac05c32208d56d8889f94bebd3ea1b51012ce9778b/)
- **Alpha Family:** `trend` | **Execution / Decision Grid:** `1h` / `4h UTC` | **Universe:** `BTCUSDT`, `ETHUSDT`
- **Microstructure Feeds:** `hb_buy_volume@binance_spot`, `hb_sell_volume@binance_spot`, `hb_volume_delta@bybit_perp_coin`
- **Economic Mechanism:** Exploits timescale separation between unleveraged cash-spot capital initiation and multi-week perpetual repricing. Initiates positions exclusively on nominal-price-invariant, all-7-bucket `binance_spot` aggressive taker imbalance impulses (`|Z_flow| >= 1.00`, zero forced liquidation noise) and delegates exits entirely to a slow close-only trailing price channel (`3.5d–7.0d`), keeping exits 100% active even during temporary data outages.
- **Key Highlights:** Highest closed trade count (**183 trades**), **+14.02%** combined net return, **+9.18%** validation return (Sharpe **1.25**, Profit Factor **1.78**), **+2.22%** locked test return, and **6.72%** combined MaxDD.
- **Audit & Diagnostics:** Passed dual independent adversarial audit (`verdict: pass`). Logged informational warnings: `validation_block_p_value`, `test_block_p_value`; Deflated Sharpe Ratio: `0.0066`.
- **Reproduce:** `python -m lab.native.publish reproduce H-0043`

---

## Scientific Integrity & Interpretation Notice

Every package in `products/` is explicitly classified as **`qualified_historical`** and **`historical_only`**:
1. **Repeated Archive Usage:** Evaluating 76 hypotheses over a fixed historical archive introduces multiple-testing risk; every candidate's cumulative test exposures (`state/test_exposures.jsonl`) and Deflated Sharpe Ratio (`deflated_sharpe`) are permanently recorded rather than hidden.
2. **No Live-Trading Claim:** Historical profitability over `2023-11-01` – `2026-11-15` does **not** guarantee future live performance, and this repository does not connect to live brokerage/exchange execution or live paid Hyblock feeds.
3. **Deterministic Reproducibility:** Each sealed directory stores the exact Python source, parameter manifest, dataset list, code commit hash, data snapshot hash, and dual audit proofs required for bit-for-bit verification against the sealed data snapshot.
