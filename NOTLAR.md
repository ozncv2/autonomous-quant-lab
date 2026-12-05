# Notes

Human directives and approvals read by the system on every cycle. This file is edited exclusively by the human operator.

## Directives

- 2026-11-19: The analyst never writes code, runs scripts, performs ad-hoc data analysis, or executes backtests. Ideas must be grounded in market mechanisms, literature, the data catalog, and recorded results; empirical testing belongs to the developer and backtest harness. Any exploratory-script guidelines in `state/summary.md` and older lessons are superseded.
- 2026-11-23 (clarified 2026-11-26): Strategies must be built on Hyblock data: until this directive is removed, every new hypothesis must use at least one Hyblock dataset (`hb_liquidation`, `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_levels`, `hb_liquidation_heatmap`, `hb_open_interest`, `hb_open_interest_delta`, `hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta`, `hb_best_bid_ask`, `hb_bid_ask`, `hb_bid_ask_delta`, `hb_bid_ask_ratio`, `hb_bid_ask_spread`, `hb_funding_rate`, `hb_global_accounts`, `hb_top_trader_accounts`, `hb_top_trader_positions`, `hb_whale_retail_delta`). Additional datasets (e.g., `klines_1m`, `mark_1m`, `funding`, `metrics_5m`) may be combined alongside them, and Hyblock tables may be tested in any combination with each other or external datasets. Using all Hyblock tables together or using Hyblock data exclusively is not required. Hyblock data covers BTCUSDT and ETHUSDT only; see the data catalog for details.

## Approvals

- (empty)
