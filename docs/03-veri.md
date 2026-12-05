# 3. Data

Detailed, binding schema definitions live in `config/data_catalog.md` (human-owned). This document provides a high-level overview of the data architecture and governance rules.

## Window and Periods

The dataset window spans **2023-11-01 – 2026-11-15 (UTC)** and is partitioned into three disjoint periods (`config/data.toml`):

| Period | Date Range | Duration | Visibility |
|---|---|---|---|
| Research period | 2023-11-01 – 2025-08-31 | 22 months | Everyone; strategies are designed here |
| Validation period | 2025-09-01 – 2026-06-30 | 10 months | Harness only; Analyst sees summary metrics on result cards |
| Locked (holdout) period | 2026-07-01 – 2026-11-15 | 4.5 months | Second-exam code only |

Locked-period data is stored outside the repository in a separate directory (`H:/algoritmic_hyblock_locked`), and the data loader refuses access to this window unless `allow_holdout=True` is explicitly provided. Agents and exploratory scripts never read locked data.

All timestamps are in UTC milliseconds. User-facing timestamps are displayed in Istanbul time (UTC+3).

## Universe

20 Binance USDT-M perpetual contracts (`config/universe.toml`): BTC, ETH, ZEC, SOL, XRP, NEAR, 1000PEPE, BNB, DOGE, ENA, UNI, WLD, SUI, ADA, LINK, AVAX, AAVE, INJ, TAO, FIL (all quoted against USDT). Selection rule: coin-margined/native crypto underlyings (excluding stablecoins and "Alpha" listings), listed at least 2 years prior to selection, ranked in the top 20 by trailing 30-day volume. The selection snapshot was taken on 2026-11-16 (see [06-sorunlar-ve-riskler.md](06-sorunlar-ve-riskler.md) for the resulting survivorship/look-ahead risk).

## Binance Data (20 Symbols)

| Dataset | Resolution | Contents |
|---|---|---|
| `klines_1m` | 1 minute | Trade candles: OHLC, volume, trade count, taker buy volume |
| `mark_1m` | 1 minute | Mark-price candles (OHLC); drives liquidation simulation |
| `funding` | Per settlement (mostly 8 hours) | Funding rate and settlement interval |
| `metrics_5m` | 5 minutes | Open interest, top-trader and global account long/short ratios, taker ratio |

Binance archives are downloaded with SHA-256 verification and stored as per-symbol, per-month Parquet files under `H:/algoritmic_hyblock_data/parquet/`. Known data gaps are documented in `state/data_quality.md`.

Binance feeds contain **no spot price and no index price**; `mark_1m` captures mark price only.

## Hyblock Data (BTCUSDT and ETHUSDT Only)

The entire Hyblock archive purchased by the owner was imported **unmodified**: every table, exchange, variant, column, and row, including null cells. According to the catalog record, the archive contains **1,876,974,057 rows**; in `state/hyblock_verify.md` (produced by `python -m lab data hyblock-verify`), all **1,508 keys** report `match` against the vendor's own catalog.

Coverage begins on 2023-11-22 (some exchanges join later). The 20 Hyblock datasets fall into five families:

| Family | Datasets | Notes |
|---|---|---|
| Liquidations | `hb_liquidation` | Realized forced closures, per minute and size bucket |
| Liquidation levels (model) | `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_levels`, `hb_liquidation_heatmap` | Retroactively modeled estimates computed by Hyblock for historical dates |
| Open interest | `hb_open_interest`, `hb_open_interest_delta` | 1-minute OI candles and changes, per exchange |
| Volume and order book | `hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta`, `hb_best_bid_ask`, `hb_bid_ask`, `hb_bid_ask_delta`, `hb_bid_ask_ratio`, `hb_bid_ask_spread` | Added 2026-11-26; includes spot venues (e.g., `binance_spot`) |
| Funding and positioning | `hb_funding_rate`, `hb_global_accounts`, `hb_top_trader_accounts`, `hb_top_trader_positions`, `hb_whale_retail_delta` | Added 2026-11-26; cross-exchange funding and whale-vs-retail positioning spreads |

Covered exchanges include Binance, Bybit, OKX, and Deribit perpetuals (USDT/USDC-margined `_stable`, coin-margined `_coin`), OKX quarterly futures (`okx_qtrly`), Hyperliquid, and spot markets (`_spot`) in the newer families. Order execution always takes place on the Binance USDT-M contract; non-Binance exchange data serves strictly as signal input.

### Key Considerations When Using Hyblock

- **Availability timestamp (`available_ts`):** Every row includes an `available_ts` column indicating the earliest instant that row becomes observable. Minute-level series become available after one minute; hourly snapshots become available after one hour.
- **Model estimates:** Liquidation levels and heatmaps are retroactive model estimates computed by Hyblock for historical dates and may embed information not observable in real time. Any strategy relying on them must disclose this in its mechanism and undergo live forward validation.
- **Changing exchange composition:** Several exchanges enter mid-sample (e.g., `binance_perp_coin` in 2023-12; `okx_qtrly` and Hyperliquid in 2025-05). Fixed thresholds such as "sum across all exchanges > 100,000" will therefore drift and trigger more frequently over time.
- **Exchange-specific units:** Native units vary across venues (USD, coins, or contracts) and are not normalized across exchanges.
- **Flows vs. levels:** Volume and deltas are flows (summable across minutes). Open interest, book depth, spreads, funding, and positioning ratios are levels (summing them destroys economic meaning).

### Directive

Since 2026-11-23, every new hypothesis must incorporate at least one Hyblock dataset (`NOTLAR.md`). Other datasets may be used alongside Hyblock; using all Hyblock tables or Hyblock exclusively is not required. Because Hyblock coverage is limited to BTC and ETH, any strategy that uses Hyblock currently trades only BTCUSDT and ETHUSDT (`config/data_catalog.md`).

## Onboarding New Data

Every purchased dataset must reach the Analyst intact and complete. The required sequence is:

1. Inventory the source completely (endpoint, coin, exchange, variant, columns, date coverage).
2. Import all records raw without modification. The importer fails hard on unrecognized tables rather than skipping them.
3. Verify row-by-row against the vendor's catalog (`python -m lab data hyblock-verify`).
4. Document every dataset and column in `config/data_catalog.md`.
5. Data is never declared "ready" until verification matches completely. Excluding any subset requires explicit owner approval first.

Commands: `python -m lab data hyblock-fetch`, `hyblock-import`, `hyblock-verify`, `data check`.

## Bar and Feature Access

At each bar close, a strategy can observe only information available up to that timestamp (`lab/harness/bars.py`, `lab/harness/api.py`). Funding rates appear only on bars closing after the settlement timestamp; `metrics_5m` and Hyblock rows become visible starting at `available_ts`. Supported bar timeframes span 1 minute through 1 day (`config/system.toml` `[harness]`).
