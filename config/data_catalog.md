# Data catalogue (build-and-test phase, free Binance data)

This file is written by the human and shown to every agent. It describes what data exists, when each value becomes known, and how trades are simulated. The full Hyblock liquidation and open-interest archive for BTC and ETH is available below, raw and complete; more vendor data will follow, and ideas built on approximations will be re-tested then.

## Universe

20 Binance USDT-M perpetuals, fixed for this phase (`config/universe.toml`):
BTCUSDT, ETHUSDT, ZECUSDT, SOLUSDT, XRPUSDT, NEARUSDT, 1000PEPEUSDT, BNBUSDT, DOGEUSDT, ENAUSDT, UNIUSDT, WLDUSDT, SUIUSDT, ADAUSDT, LINKUSDT, AVAXUSDT, AAVEUSDT, INJUSDT, TAOUSDT, FILUSDT.
ENAUSDT and TAOUSDT start in April 2024; all others have data from the window start. A spec may use any subset (`symbols`) or a rule over this list.

## Zones (UTC, inclusive)

| zone | from | to | who may use it |
|---|---|---|---|
| research | 2023-11-01 | 2025-08-31 | everyone; the only zone for exploratory analysis |
| validation | 2025-09-01 | 2026-06-30 | only the backtest harness; agents see its results, never its raw data |
| holdout (locked) | 2026-07-01 | 2026-11-15 | only the gate, later; no agent ever reads it |

Every backtest runs over research + validation in one continuous simulation; metrics are reported per zone.

## Datasets

All timestamps are int64 milliseconds UTC. In strategies the data arrives through `ctx` (see `templates/strategy.example.README.md`); in exploratory scripts use `lab.data.load.load(root, dataset, symbols, start_ms, end_ms)` with a range inside `lab.data.load.zone_range(root, "research")`.

| dataset | rows | fields | when a value is known |
|---|---|---|---|
| `klines_1m` | 1-minute trade candles | open, high, low, close, volume (base), quote_volume (USDT), trades, taker_buy_volume, taker_buy_quote_volume | at the candle's close |
| `mark_1m` | 1-minute mark-price candles | open, high, low, close | at the candle's close; drives liquidation |
| `funding` | one row per settlement, usually every 8 h (some symbols switch to 4 h or 1 h) | funding_rate, funding_interval_hours | at the settlement time; in `ctx` only for bars that close strictly after it |
| `metrics_5m` | every 5 minutes (some rows missing) | oi (contracts), oi_value (USDT), top_account_ls_ratio, top_position_ls_ratio, global_account_ls_ratio, taker_buy_sell_ratio | from `available_ts` = ts + 5 min; in `ctx` via `ctx.metric(name)` |

Derived quantities you can build from these: returns, volatility, volume and taker-flow imbalance, cumulative volume delta (`2 * taker_buy_volume - volume`, exact at 1-minute resolution), open-interest change and OI/volume ratios, funding level, change and cross-symbol dispersion, long/short positioning of all accounts versus top traders, basis between trade and mark price, cross-sectional ranks across the 20 symbols.

### Hyblock data (BTCUSDT and ETHUSDT only, every exchange, raw)

The full Hyblock archive the owner bought is imported **unchanged**: every table, exchange, variant, column and row, nulls kept, nothing summarized. Row counts match the archive's own catalogue exactly (448,739,409 rows; `state/hyblock_verify.md`). **Only BTCUSDT and ETHUSDT have rows**, so a spec that uses Hyblock data sets `symbols` to BTCUSDT and/or ETHUSDT. Coverage starts 2023-11-22 or 2023-11-23 (later for some exchanges, see below) and runs past the window end; rows after 2026-11-15 sit in the locked zone like all holdout data.

Every Hyblock dataset has the columns `ts` (source time, ms), `available_ts` (ms, when the row may be used), `exchange`, `variant` and the value columns below. One file holds all exchanges and variants of a symbol and month. Values are exactly as Hyblock delivered them; sizes are in Hyblock's unit (USD notional), counts are numbers of orders or levels.

| dataset | Hyblock endpoint | rows | value columns (Hyblock name) | `variant` | `available_ts` |
|---|---|---|---|---|---|
| `hb_liquidation` | liquidation | realized forced liquidations, one row per minute, exchange and size bucket | long_liquidation (longLiquidation), short_liquidation (shortLiquidation), long_count (longCount), short_count (shortCount) | size bucket of a single liquidation in USD: `1` 0–100, `2` 100–1k, `3` 1k–10k, `4` 10k–100k, `5` 100k–1M, `6` 1M–10M, `7` above 10M | ts + 1 min |
| `hb_liq_levels_count` | liqLevelsCount | estimated liquidation levels per minute (Hyblock model) | long_liq_level_count, short_liq_level_count, liq_level_count_delta (longLiqLevelCount, shortLiqLevelCount, liqLevelCountDelta) | `none` | ts + 1 min |
| `hb_liq_levels_size` | liqLevelsSize | as above, sizes | long_liq_level_size, short_liq_level_size, liq_level_size_delta (longLiqLevelSize, shortLiqLevelSize, liqLevelSizeDelta) | `none` | ts + 1 min |
| `hb_liquidation_levels` | liquidationLevels | hourly snapshot of every estimated liquidation level, about 500 rows per snapshot | creation_ts (creationDate, ms), price, size, side (long/short), leverage (low/medium/high), open_duration (openDuration, raw value) | `all_leverage_all_positions` | snapshot time + 1 h |
| `hb_liquidation_heatmap` | liquidationHeatmap | hourly snapshot of the liquidation heatmap, about 1,100 price bands per snapshot | starting_price, ending_price (startingPrice, endingPrice), side, size | `12h_all_relative` | snapshot time + 1 h |
| `hb_open_interest` | openInterest | open interest candle per minute | open, high, low, close | `none` | ts + 1 min |
| `hb_open_interest_delta` | openInterestDelta | open-interest change per minute | open_interest_delta (openInterestDelta) | `none` change in the minute; `anchor_1h`, `anchor_4h`, `anchor_1d` change accumulated since the last UTC 1 h / 4 h / 1 d boundary | ts + 1 min |

Exchanges and first day (BTC and ETH alike; all run to the archive end):

| dataset | exchanges |
|---|---|
| `hb_liquidation` | binance_perp_stable 2023-11-22, binance_perp_coin 2023-12-22, bybit_perp_coin 2023-11-22, bybit_perp_stable 2025-10-10, okx_perp_coin 2023-11-22, okx_perp_stable 2025-09-24, okx_qtrly 2025-05-19, deribit_perp_stable 2023-11-22, hyperliquid_perp_stable 2025-05-25 |
| `hb_liq_levels_count`, `hb_liq_levels_size` | binance_perp_stable 2023-11-22, binance_perp_coin 2024-01-05, bybit_perp_coin 2023-11-22 |
| `hb_liquidation_levels`, `hb_liquidation_heatmap` | binance_perp_stable 2023-11-22, bybit_perp_coin 2023-11-22 |
| `hb_open_interest`, `hb_open_interest_delta` | binance_perp_stable 2023-11-23, binance_perp_coin 2023-12-13, bybit_perp_coin 2023-11-23, bybit_perp_stable 2025-10-09, okx_perp_coin 2023-11-23, okx_perp_stable 2025-09-22, okx_qtrly 2023-11-23, deribit_perp_stable 2023-11-23, hyperliquid_perp_stable 2026-03-02 |

`_stable` is the USDT/USDC-margined contract, `_coin` the coin-margined one, `okx_qtrly` OKX's quarterly future. Binance USDT (`binance_perp_stable`) is the contract this system trades; the others show what happens on the rest of the market.

How to use it:
- In a strategy, list the dataset in `DATASETS` (for example `DATASETS = ["hb_liquidation"]`), which loads every exchange and variant. Loading everything is allowed and tested: all of `hb_liquidation` over the open zones is 122.5 million rows, loads in about 95 s and takes about 5.8 GB of memory. `"<dataset>@<exchange>"` optionally loads one exchange (several entries load several); it only makes a run faster and lighter and never changes the rows of the exchanges it loads. `ctx.hyblock(dataset)` returns the raw rows (`symbol, ts, available_ts, exchange, variant, ...`) that are known by the last bar's close. `on_bars(ctx, rows, column, how)` from `lab.harness.api` puts each row on the first bar that closes at or after its `available_ts` and reduces it with `sum`, `last`, `first`, `max`, `min`, `mean` or `count`; filter the rows (exchange, variant, side, price band, …) first. See `templates/strategy.example.README.md`.
- In exploratory scripts, `lab.data.load.load(root, dataset, symbols, start_ms, end_ms)` returns the same rows (research zone only, as for all data).

Meaning: a long liquidation is a forced sell (longs wiped out on a drop); a short liquidation is a forced buy. In the minute series a blank value means Hyblock recorded nothing in that minute; `on_bars(..., "sum")` counts it as zero where the bar has rows and gives NaN where it has none.

Caution on `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_levels` and `hb_liquidation_heatmap`: these are Hyblock model estimates that Hyblock computed for past dates, not values recorded live at the time, so they may contain information that was not available then; the snapshots are therefore used only one hour after their time. Realized liquidations and open interest are recorded events and carry no such risk. A strategy that depends on the estimates must say so in its mechanism and will be re-checked on live data.

Not available in this phase: Hyblock data for the other 18 symbols, and the Hyblock groups the owner has not downloaded yet (order-book depth, funding and positioning, volume delta/CVD, position maps), on-chain or sentiment data. A liquidation idea on other symbols must use a proxy (for example a sharp price move with falling open interest and a taker-volume spike) and say so in its mechanism.

Known data gaps are listed in `state/data_quality.md`.

## Bars

Allowed timeframes: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d. Bars are built from 1-minute candles, labelled by their UTC open time; 1d bars start at 00:00 UTC. Prefer 15m or slower: 1m and 5m runs are slow and costs dominate at that speed.

## How trades are simulated

- The weight a strategy returns for bar k is executed at the open of bar k+1, always. A weight is a signed fraction of equity used as notional (2.0 = long twice the equity).
- Costs per side: taker fee 0.05% plus 2 bps slippage, on the traded notional. A full round trip costs about 0.14% of notional, so a strategy needs an average edge clearly above that per trade.
- Funding is charged or paid on every settlement while a position is open (positive rate: longs pay).
- Account: 10,000 USDT, cross margin. The account is liquidated when equity falls below the Binance maintenance requirement of all open positions at the worst mark price inside a bar; liquidation ends the run.
- Per-symbol leverage limits follow Binance brackets at that notional: up to 150x on BTC and ETH, 100x on SOL and XRP, 75x on the others, lower for larger notionals. Total leverage is capped by the spec's `leverage` (at most 100).
- Stress runs check the validation result with costs × 1.5 and with execution one bar later.
