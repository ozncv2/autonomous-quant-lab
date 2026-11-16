# Data catalogue (build-and-test phase, free Binance data)

This file is written by the human and shown to every agent. It describes what data exists, when each value becomes known, and how trades are simulated. Clean vendor data (Hyblock) will replace the free data later; ideas built on approximations below will be re-tested then.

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

Not available in this phase: liquidation events, liquidation levels or heatmaps, order-book depth, other exchanges, on-chain or sentiment data. A liquidation idea must use a proxy (for example a sharp price move with falling open interest and a taker-volume spike) and say so in its mechanism.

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
