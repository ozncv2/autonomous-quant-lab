# Free historical derivatives data from non-Binance venues (as of 2026-11-16)

Legend for every fact:
- **[V-probe]**: I verified it myself on 2026-11-16 with an unauthenticated request to the exchange's own endpoint or archive. The URL cited is the exact request, or its pattern.
- **[V-doc]**: Verified from the venue's own documentation page.
- **[U]**: Unverified. It comes from a third-party page, a search snippet or memory, and needs checking before use.

All timestamps are converted to UTC. "Earliest" means the earliest date I could reach for BTC on that endpoint, not a documented guarantee. None of the probes used API keys.

Network note from the probing machine: `www.bitmex.com` and `www.deribit.com` timed out (HTTP 000), while `history.deribit.com` and every other host answered. If the backtest loop runs from the same network, it may hit the same blocks.

## Q1. Per venue: which free historical perp datasets exist, and how far back

### Takeaway
The deepest free perp histories outside Binance come from three places:
- **Bybit v5 REST**: open interest at 5 minutes to 1 day, and the account long/short ratio, both back to 2020-08 for BTCUSDT. Funding goes back to 2020-05.
- **Gate's public S3 bucket**: monthly 1-minute candles, trades, mark prices and funding for more than 1,000 USDT perps since 2019-11 / 2020-01.
- **OKX's bulk download API**: trades, 1-minute candles, funding and L2 books since about 2021-09.

Kraken Futures has a free "analytics" API with minute-level liquidation volume since 2022-03, which is unique. Two large venues stopped being sources in 2026: BitMEX closed on 2026-09-23 and its public archive no longer answers, and Coinbase International was folded into Deribit on 2026-10-01.

### Cited Findings

#### Bybit
- **public.bybit.com archive.** The root holds 5 folders: `kline_for_metatrader4/`, `premium_index/`, `spot_index/`, `trading/` and `spot/` [V-probe] — [public.bybit.com](https://public.bybit.com/)
- **Trades (`trading/`)**: 2,147 symbol folders, including inverse, USDC (`...PERP`) and delisted contracts [V-probe] — [public.bybit.com/trading/](https://public.bybit.com/trading/)
  - BTCUSDT has one gzip CSV per day from `BTCUSDT2020-03-25.csv.gz` to `BTCUSDT2026-11-15.csv.gz` (the archive lags by about 1 day) [V-probe] — [public.bybit.com/trading/BTCUSDT/](https://public.bybit.com/trading/BTCUSDT/)
  - Columns: `timestamp,symbol,side,size,price,tickDirection,trdMatchID,grossValue,homeNotional,foreignNotional,RPI`. The timestamp is epoch seconds with a fractional part. There is no liquidation flag [V-probe] — [BTCUSDT2026-11-15.csv.gz](https://public.bybit.com/trading/BTCUSDT/BTCUSDT2026-11-15.csv.gz)
  - Size: BTCUSDT 2025-06-01 is 32.0 MB gzipped [V-probe] — [BTCUSDT2025-06-01.csv.gz](https://public.bybit.com/trading/BTCUSDT/BTCUSDT2025-06-01.csv.gz)
- **`premium_index/` and `spot_index/`**: only 11 inverse USD symbols (ADA, BIT, BTC, DOT, EOS, ETH, LTC, LUNA, MANA, SOL, XRP). BTCUSD premium-index files run from 2019-10-01 to **2020-03-10** only. Columns: `start_at,symbol,period,open,high,low,close`, at 1-minute resolution. The data is stale and useless for USDT perps [V-probe] — [public.bybit.com/premium_index/BTCUSD/](https://public.bybit.com/premium_index/BTCUSD/)
- **`kline_for_metatrader4/`**: a small symbol set. The BTCUSDT folder holds only the years 2020, 2021, 2022 and 2024, so **2023 is missing** [V-probe] — [public.bybit.com/kline_for_metatrader4/BTCUSDT/](https://public.bybit.com/kline_for_metatrader4/BTCUSDT/)
- **v5 open interest.** `GET /v5/market/open-interest` returns history with a `nextPageCursor`:
  - `intervalTime=1d`: the earliest BTCUSDT point is **2020-08-05** [V-probe] — [api.bybit.com open-interest 1d](https://api.bybit.com/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=1d&startTime=1500000000000&endTime=1600000000000&limit=200)
  - `intervalTime=5min`: data exists on 2022-01-01 [V-probe] — [api.bybit.com open-interest 5min](https://api.bybit.com/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=5min&startTime=1640995200000&endTime=1641000000000&limit=2)
  - The response now carries both `openInterest` and a `singleOpenInterest` field. In the samples, `openInterest` is exactly 2 × `singleOpenInterest` [V-probe] (same URL)
- **v5 account long/short ratio.** `GET /v5/market/account-ratio` (fields `buyRatio`, `sellRatio`): `period=1d` reaches back to **2020-08-05** for BTCUSDT [V-probe] — [api.bybit.com account-ratio](https://api.bybit.com/v5/market/account-ratio?category=linear&symbol=BTCUSDT&period=1d&startTime=1500000000000&endTime=1600000000000&limit=500)
- **v5 funding history.** `GET /v5/market/funding/history`: BTCUSDT rows exist on 2020-05-20 [V-probe] — [api.bybit.com funding/history](https://api.bybit.com/v5/market/funding/history?category=linear&symbol=BTCUSDT&startTime=1577836800000&endTime=1590000000000&limit=2)
- **Universe**: 889 linear perpetuals, of which 821 are USDT-quoted [V-probe] — [instruments-info](https://api.bybit.com/v5/market/instruments-info?category=linear&limit=1000)
- **Bybit has no public liquidation history by REST.** Liquidations are only pushed live over WebSocket (`allLiquidation`) [U] (from memory, not re-checked).

#### OKX
- **Bulk files.** `GET /api/v5/public/market-data-history` returns download URLs (no auth needed). The `module` values I observed for SWAP:
  - `1`: trades, daily or monthly zip. BTC-USDT-SWAP 2024-01-01 is 2.47 MB and 2024-01-02 is 7.45 MB.
  - `2`: 1-minute candlesticks, daily (about 0.04 MB) or monthly (about 0.7 MB) zip.
  - `3`: funding rates, monthly zip only (daily returns nothing).
  - `4`: 400-level L2 order book, daily `.tar.gz`, 358.89 MB for BTC on one day.
  - `6`: a tick-by-tick file of 472.87 MB per day, served as a signed Aliyun OSS URL.
  - `5`: returned nothing for SWAP.

  [V-probe] — [market-data-history module=1](https://www.okx.com/api/v5/public/market-data-history?module=1&instType=SWAP&instFamilyList=BTC-USDT&dateAggrType=daily&begin=1704067200000&end=1704153600000)
- **Range limits** on that endpoint: "The time interval between the start date and end date cannot exceed 10 days" for daily, and "...cannot exceed 10 months" for monthly [V-probe] (error messages from the same endpoint).
- **Earliest BTC-USDT-SWAP files**: candlesticks 2021-09 (monthly), funding rates 2021-09, trades 2021-10. Nothing exists for 2019 to mid-2021 [V-probe] — [module=2 monthly](https://www.okx.com/api/v5/public/market-data-history?module=2&instType=SWAP&instFamilyList=BTC-USDT&dateAggrType=monthly&begin=1617235200000&end=1640995200000)
- **File URL patterns**:
  - Candles: `https://static.okx.com/cdn/okex/traderecords/candlesticks/daily/YYYYMMDD/{INST}-candlesticks-YYYY-MM-DD.zip`
  - Funding: `.../traderecords/swaprates/monthly/YYYYMM/{INST}-fundingrates-YYYY-MM.zip`
  - Trades: `.../traderecords/trades/daily/...`

  [V-probe] — [sample candle file](https://static.okx.com/cdn/okex/traderecords/candlesticks/daily/20240101/BTC-USDT-SWAP-candlesticks-2024-01-01.zip?v=1001)
- **File contents**:
  - Candle CSV: `instrument_name,open,high,low,close,vol,vol_ccy,vol_quote,open_time,confirm`, 1,440 rows per day.
  - Funding CSV: `instrument_name,funding_rate,funding_time`, 94 rows for January 2024.

  [V-probe] — [sample funding file](https://static.okx.com/cdn/okex/traderecords/swaprates/monthly/202401/BTC-USDT-SWAP-fundingrates-2024-01.zip?v=1001)
- **REST funding history** (`/api/v5/public/funding-rate-history`): the oldest row returned was 2026-08-11, about 3 months back [V-probe] — [funding-rate-history](https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&before=1&limit=2)
- **REST open-interest history** (`/api/v5/rubik/stat/contracts/open-interest-history`): the depth depends on the period. Rows are `[ts, oi(contracts), oiCcy, oiUsd]` [V-probe] — [OI history 1D](https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=BTC-USDT-SWAP&period=1D&limit=100)
  - `5m`: nothing at or before 2026-10-26 (under about 3 weeks).
  - `1H`: data at 2026-09-21, none at 2026-05-28.
  - `4H`: data at 2026-05-28, none at 2026-02-02.
  - `1D`: data at 2026-02-02, none at 2023-03-28.
- **REST contract long/short ratio** (`long-short-account-ratio-contract`): empty for 2023 at `1D` [V-probe] — [LS ratio](https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio-contract?instId=BTC-USDT-SWAP&period=1D&limit=2&end=1680000000000)
- **REST liquidation orders** (`/api/v5/public/liquidation-orders`): still works. It returns `bkPx`, `sz`, `side`, `posSide` and `bkLoss`, but asking for data older than 8 days returns empty [V-probe] — [liquidation-orders](https://www.okx.com/api/v5/public/liquidation-orders?instType=SWAP&uly=BTC-USDT&state=filled&limit=2)
- **Universe**: 529 live USDT SWAP instruments. By `instCategory`: 290 in category 1 (crypto), 230 in category 3 and 9 in category 4 (non-crypto, for example `ANTHROPIC-USDT-SWAP`) [V-probe] — [instruments SWAP](https://www.okx.com/api/v5/public/instruments?instType=SWAP)

#### Gate
- **Public S3 bucket.** Its name is `gateio-public-data`. It is listable with S3 `list-type=2` at `https://gateio-public-data.s3.amazonaws.com/` and served through `https://download.gatedata.org/`. The top-level prefixes are `delivery_usdt/ future_usdt/ futures_btc/ futures_usd/ futures_usdt/ gatepay/ hk/ malta/ options_ticker/ spot/ spot_index/ tradfi/ v2/` [V-probe] — [bucket listing](https://gateio-public-data.s3.amazonaws.com/?list-type=2&delimiter=/&prefix=futures_usdt/)
- **`futures_usdt/` datasets**: `candlesticks_10s`, `candlesticks_1m`, `candlesticks_5m`, `candlesticks_1h`, `candlesticks_4h`, `candlesticks_1d`, `candlesticks_7d`, `trades`, `mark_prices`, `funding_applies`, `funding_updates`, `orderbooks`, `orderbooks_slice` [V-probe] (same listing).
- **Month folders**: from **2019-11 to 2026-10** for candles, trades, mark_prices and both funding sets. `orderbooks` runs from 2021-07 to 2026-11 [V-probe] (same listing).
  - BTC_USDT files exist from 2020-01; 2019-12 returns 404 [V-probe] — [BTC_USDT-202001 candles](https://download.gatedata.org/futures_usdt/candlesticks_1m/202001/BTC_USDT-202001.csv.gz)
- **URL pattern** (official): `https://download.gatedata.org/(biz)/(type)/(year)(month)/(market)-(year)(month).csv.gz`. Order books are hourly `{market}-{YYYYMMDDHH}`. The page says the "path uses UTC time" [V-doc] — [Gate historical quotes](https://www.gate.com/developer/historical_quotes)
- **Sizes**: BTC_USDT 1-minute candles for one month (2026-10) are 706,196 bytes. The `candlesticks_1m/202610/` folder holds more than 1,000 files (the listing is truncated at 1,000) [V-probe] — [BTC_USDT-202610](https://download.gatedata.org/futures_usdt/candlesticks_1m/202610/BTC_USDT-202610.csv.gz)
- **Sample rows** (no header row) [V-probe] — [funding_applies 202401](https://download.gatedata.org/futures_usdt/funding_applies/202401/BTC_USDT-202401.csv.gz)
  - `candlesticks_1m`: `1790812800,638485,83535.9,83618.3,83535.9,83578.7`
  - `funding_applies`: `1704067200,0.000325`, which is timestamp and rate every 8 hours.
  - `funding_updates`: `1704067200,0.000325,0.0003,34.76,0,42316.77,42282.64,480`
  - `mark_prices`: about 1-second rows such as `1704067206.846233,42279.3,42311,42311`
- **Column definitions are not documented** on the official page ("Not stated: Column definitions") [V-doc] — [Gate historical quotes](https://www.gate.com/developer/historical_quotes)
- **REST `contract_stats`** (`/api/v4/futures/usdt/contract_stats`): 5-minute rows with these fields [V-probe] — [contract_stats](https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=BTC_USDT&interval=5m&limit=1)
  - Liquidations: `long_liq_size`, `short_liq_size`, `long_liq_usd`, `short_liq_usd`, `long_liq_amount`, `short_liq_amount`.
  - Open interest: `open_interest`, `open_interest_usd`.
  - Ratios: `lsr_taker`, `lsr_account`, `top_lsr_size`, `top_lsr_account`, `long_users`, `short_users`.
  - Other: `long_taker_size`, `short_taker_size`, `mark_price`, `last_funding_rate`.
- **Hard limit on `contract_stats`**: `"from time exceeds 180-day limit"` [V-probe] (error from that endpoint with `from=2020-01-01`).
- **REST `funding_rate`** has the same 180-day limit [V-probe] — [funding_rate](https://api.gateio.ws/api/v4/futures/usdt/funding_rate?contract=BTC_USDT&from=1546300800&to=1580000000&limit=2)
- **REST `liq_orders`** (public liquidation orders): returns `size`, `order_size`, `fill_price`, `order_price` and `time`. A query 30 days back (2026-10-17) still returned rows [V-probe] — [liq_orders](https://api.gateio.ws/api/v4/futures/usdt/liq_orders?contract=BTC_USDT&limit=2)

#### Kraken Futures
- **Analytics endpoint**: `GET https://futures.kraken.com/api/charts/v1/analytics/{symbol}/{analytics_type}` [V-doc] — [Kraken Market Analytics](https://docs.kraken.com/api-reference/analytics/market-analytics.md)
  - The 16 types: open-interest, aggressor-differential, trade-volume, trade-count, liquidation-volume, rolling-volatility, long-short-ratio, long-short-info, cvd, top-traders, orderbook, spreads, liquidity, slippage, future-basis, funding.
  - `interval` is one of 60, 300, 900, 1800, 3600, 14400, 43200, 86400, 604800 seconds. `since` is required; `to` defaults to now.
  - The response is `{timestamp[], data, more}`.
- **Earliest dates observed (daily)** [V-probe] — [liquidation-volume PF_XBTUSD](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/liquidation-volume?since=1546300800&interval=86400); [open-interest PF_XBTUSD](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/open-interest?since=1546300800&interval=86400)
  - liquidation-volume: **2022-03-23** for PF_XBTUSD, PF_ETHUSD and PF_SOLUSD; 2022-06-20 for PF_DOGEUSD.
  - open-interest: **2023-03-07**.
  - long-short-ratio: **2023-05-31**.
- **Minute-level liquidation volume exists in 2022.** `interval=60` over about 28 hours of April 2022 returned 1,667 buckets [V-probe] — [liq 60s 2022](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/liquidation-volume?since=1650000000&to=1650100000&interval=60)
- **Open-interest format**: OHLC arrays per bucket. A request is capped at **2,000 buckets** and returns `more: true` when truncated [V-probe] — [OI 60s](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/open-interest?since=1700000000&to=1710000000&interval=60)
- **Funding analytics type**: daily OHLC of `rate` and `relativeRate`, starting only on 2026-02-12 [V-probe] — [funding analytics](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/funding?since=1546300800&interval=86400)
- **Historical funding** (`/derivatives/api/v4/historicalfundingrates`): returns about 1 year of hourly rows. PF_XBTUSD has 8,869 rows from 2025-11-11T23:00Z to 2026-11-16T17:00Z [V-probe] — [historicalfundingrates v4](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD)
  - PI_XBTUSD (inverse) has rows only up to 2026-10-30 [V-probe] — [v4 PI_XBTUSD](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PI_XBTUSD)
  - The `v3` path cited in Kraken's own guide now returns 404 [V-probe] — [v3](https://futures.kraken.com/derivatives/api/v3/historicalfundingrates?symbol=PF_XBTUSD)
- **Kraken's guide**: "Kraken does not provide a bulk historical data dump or websocket replay service". Public endpoints are "rate-limited per IP" [V-doc] — [Kraken historical data guide](https://docs.kraken.com/exchange/guides/general/historical-data.md)
- **Universe**: 209 `PF_` perpetuals [V-probe] — [instruments](https://futures.kraken.com/derivatives/api/v3/instruments)

#### Hyperliquid
- **Official S3 buckets**: `s3://hyperliquid-archive/market_data/[date]/[hour]/[datatype]/[coin].lz4` (L2 book) and `s3://hyperliquid-archive/asset_ctxs/[date].csv.lz4` [V-doc] — [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
  - Fills are in `s3://hl-mainnet-node-data/node_fills_by_block`, with older data in `node_fills` and `node_trades`.
  - `misc_events_by_block` holds non-trade events "such as transfers, staking, and funding".
  - Uploaded "approximately once a month". "the requester of the data must pay for transfer costs". "There is no guarantee of timely updates and data may be missing". No candles are provided.
- **Asset contexts** cover funding, open interest, oracle/mark/mid price and premium. Coverage start conflicts between sources: one gives 2023 (earliest path Sep 2023), Dune gives 2023-05-20 [U] — [Allium/Flipside/Dune summary via search](https://docs.dune.com/data-catalog/curated/perpetuals/hyperliquid/overview)
- **Liquidations in fill data**: an optional `liquidation` object with `liquidatedUser`, `markPx` and `method` (`market` or `backstop`) [U] (third-party schemas) — [Dwellir fills schema](https://www.dwellir.com/docs/hyperliquid/data-catalog/node-feeds/fills)
- **Info API `fundingHistory`**: BTC starts **2023-05-12**, hourly, and returns exactly 500 rows per call [V-probe] — [api.hyperliquid.xyz/info](https://api.hyperliquid.xyz/info) (POST `{"type":"fundingHistory","coin":"BTC","startTime":0}`)
- **Info API `candleSnapshot`**: at 1 minute only the latest 5,134 candles come back (from 2026-11-13, about 3.5 days) [V-probe] (same endpoint).
  - Daily candles oddly return 2,281 bars starting 2020-08-19, which predates Hyperliquid's launch [V-probe] (same endpoint).
- **`metaAndAssetCtxs`** gives current funding, openInterest, premium, oracle and mark prices only, with no history. 235 perps appear in the universe, including delisted ones [V-probe] (same endpoint).
- **Further API limits**: `userFillsByTime` returns at most 2,000 per response and only the 10,000 most recent fills per account. `candleSnapshot` serves the most recent 5,000 candles [U] — [Dwellir blog](https://www.dwellir.com/blog/best-hyperliquid-historical-data-providers)

#### dYdX v4
- **Historical funding**: `GET https://indexer.dydx.trade/v4/historicalFunding/BTC-USD`, hourly, back to **2023-10-31** [V-probe] — [historicalFunding](https://indexer.dydx.trade/v4/historicalFunding/BTC-USD?effectiveBeforeOrAt=2023-11-01T00:00:00.000Z&limit=2)
- **Candles**: `GET /v4/candles/perpetualMarkets/BTC-USD?resolution=1MIN` returns candles back to at least 2023-11-30, and 1DAY to at least 2023-11-22 [V-probe] — [candles 1MIN](https://indexer.dydx.trade/v4/candles/perpetualMarkets/BTC-USD?resolution=1MIN&toISO=2023-12-01T00:00:00.000Z&limit=1)
  - Each candle includes **`startingOpenInterest`** and orderbook mid-price open and close, so **1-minute open-interest history comes for free** [V-probe] — [candles 2025](https://indexer.dydx.trade/v4/candles/perpetualMarkets/BTC-USD?resolution=1MIN&toISO=2025-01-01T00:00:00.000Z&limit=1)
- **Trades**: `GET /v4/trades/perpetualMarket/{market}` has a `type` field and can be paginated by `createdBeforeOrAtHeight` [V-probe] — [trades](https://indexer.dydx.trade/v4/trades/perpetualMarket/BTC-USD?limit=3)
  - A 100-trade sample from 2025-03 contained only `LIMIT`. The `LIQUIDATED` and `DELEVERAGED` type values come from memory [U].
- **Universe**: 57 ACTIVE markets [V-probe] — [perpetualMarkets](https://indexer.dydx.trade/v4/perpetualMarkets)

#### Deribit
- **Trades with a liquidation flag**: `https://history.deribit.com/api/v2/public/get_last_trades_by_instrument_and_time` serves the full trade history of BTC-PERPETUAL. A trade gets a `liquidation` field (`"T"`, `"M"` or `"MT"`) when one side was liquidated. In 1,000 trades on 2020-03-12, 286 were flagged [V-probe] — [history.deribit.com trades](https://history.deribit.com/api/v2/public/get_last_trades_by_instrument_and_time?instrument_name=BTC-PERPETUAL&start_timestamp=1584000000000&end_timestamp=1584010000000&count=1000)
- **Funding history**: `public/get_funding_rate_history` could not be tested. `www.deribit.com` timed out from the probing machine, and history.deribit.com answered "Bad request" [V-probe] — [history host funding](https://history.deribit.com/api/v2/public/get_funding_rate_history?instrument_name=BTC-PERPETUAL&start_timestamp=1569888000000&end_timestamp=1569974400000)

#### Coinbase International (INTX)
- **Migrated to Deribit**: completed on **2026-10-01**. Coinbase's status page "marked maintenance complete at 10:02 UTC on Oct. 1, 2026", and INTX is read-only. Coinbase says "historical trade and order APIs will remain accessible for approximately 12 months after migration" [U] (news report quoting Coinbase) — [CryptoSlate](https://cryptoslate.com/coinbase-completes-deribit-switch-ending-international-exchange-trading/)
  - Earlier Coinbase FAQs gave 2026-09-09 as Migration Day [U] — [search summary of Coinbase help pages](https://help.coinbase.com/en/international-exchange/deribit/institutional-faqs). That help page returned 403 to my fetch.
- **The public API host now redirects to Deribit.** `https://api.international.coinbase.com/api/v1/instruments/BTC-PERP/funding` returned **301 → https://www.deribit.com/** on 2026-11-16 [V-probe] — [INTX funding endpoint](https://api.international.coinbase.com/api/v1/instruments/BTC-PERP/funding?result_limit=2)

#### BitMEX
- **Closed in 2026.** It announced closure on 2026-07-23, allowed reduce-only trading from 2026-08-26 04:00 UTC, and closed on **2026-09-23 04:00 UTC** [U] (data vendor changelog, not a BitMEX page) — [Amberdata changelog](https://docs.amberdata.io/changelog/bitmex-discontinued)
  - Tardis lists BitMEX coverage from 2019-03-30 to 2026-09-22 [U] — [Tardis BitMEX](https://docs.tardis.dev/historical-data-details/bitmex)
- **The archive is gone.** `https://public.bitmex.com/` now 302-redirects to `https://www.bitmex.com/`. The underlying bucket returns `AccessDenied` (403) for listing and for direct file keys such as `data/trade/20240101.csv.gz`, `data/quote/...` and `data/funding/...` [V-probe] — [S3 public.bitmex.com](https://s3-eu-west-1.amazonaws.com/public.bitmex.com/data/trade/20240101.csv.gz)
  - `www.bitmex.com/api/v1/funding` timed out [V-probe] — [funding API](https://www.bitmex.com/api/v1/funding?symbol=XBTUSD&count=1)

#### Bitget
- **REST funding history** (`/api/v2/mix/market/history-fund-rate`): `pageNo` is capped ("0 < pageNo <=100"). Only about 270 rows came back for BTCUSDT, back to 2026-08-19, which is about 3 months [V-probe] — [history-fund-rate](https://api.bitget.com/api/v2/mix/market/history-fund-rate?symbol=BTCUSDT&productType=usdt-futures&pageSize=100&pageNo=3)
- **REST open interest** gives the current value only [V-probe] — [open-interest](https://api.bitget.com/api/v2/mix/market/open-interest?symbol=BTCUSDT&productType=usdt-futures)
- **Account long/short ratio** returns 30 rows, so `period=1h` covers about 29 hours [V-probe] — [account-long-short](https://api.bitget.com/api/v2/mix/market/account-long-short?symbol=BTCUSDT&period=1h)
- **No official bulk-download page was found.** `history-candles` is paginated at 200 rows. Liquidations are reportedly limited to the last 3 days [U] — [Bitget API docs via search](https://www.bitget.com/api-doc/contract/market/Get-Candle-Data)
  - Tardis offers free first-day-of-month samples, with Bitget Futures coverage since 2024-11-08 [U] — [Tardis Bitget Futures](https://docs.tardis.dev/historical-data-details/bitget-futures)

#### KuCoin Futures
- **Funding history**: `GET https://api-futures.kucoin.com/api/v1/contract/funding-rates?symbol=XBTUSDTM&from&to` returns 8-hourly rows back to at least **2021-01-01**. A 2020 query returned `data:null` [V-probe] — [funding-rates 2021](https://api-futures.kucoin.com/api/v1/contract/funding-rates?symbol=XBTUSDTM&from=1609459200000&to=1609559200000)
- **No public OI history or liquidation history endpoint was found** [U] (not searched in depth).

#### MEXC
- **Funding history**: `GET https://contract.mexc.com/api/v1/contract/funding_rate/history?symbol=BTC_USDT` reports `totalCount:1618` with `collectCycle:8`, which is about 539 days (from about 2025-05) [V-probe] — [MEXC funding history](https://contract.mexc.com/api/v1/contract/funding_rate/history?symbol=BTC_USDT&page_num=1&page_size=2)
- **1-minute klines** for 2020-09 returned empty arrays [V-probe] — [MEXC kline](https://contract.mexc.com/api/v1/contract/kline/BTC_USDT?interval=Min1&start=1600000000&end=1600006000)

#### Drift (Solana, on-chain)
- **Public bucket**: `drift-historical-data-v2` (eu-west-1) is anonymously listable and contains a `program/market/SOL-PERP/liquidationRecords/` prefix. I did not resolve the full key layout [V-probe] — [Drift bucket](https://drift-historical-data-v2.s3.eu-west-1.amazonaws.com/?list-type=2&delimiter=/&prefix=program/)

### Inferences
- For a Binance USDT-M feature set, these are the high-value free sources, in priority order:
  1. Bybit v5 OI (5 minutes since about 2022, 1 day since 2020-08) and account long/short ratio, covering about 89% of Binance bases.
  2. Gate bulk funding_applies, mark_prices and 1-minute candles since 2020, covering about 95% of Binance bases. This gives a second-venue funding and basis history of more than 6 years.
  3. OKX bulk funding and 1-minute candles since 2021-09.
  4. Kraken liquidation-volume and OI for about 160 overlapping bases (BTC, ETH and SOL since 2022-03).
  5. dYdX 1-minute OI and funding since 2023-11, for 57 large caps.
  6. Hyperliquid funding since 2023-05, about 174 overlapping bases.
- **BitMEX and Coinbase INTX should be dropped** as free sources: both are now shut down or redirected.

### Gaps
- **Exact earliest dates for non-BTC symbols** were not enumerated. Listing dates vary by symbol on every venue.
- **Deribit funding-history depth and limits** could not be tested because of network timeouts.
- **Hyperliquid `asset_ctxs` exact columns and start date** need an AWS requester-pays download, which I did not make.
- **The meaning of Bybit's new `singleOpenInterest` field** versus `openInterest` (2×) is undocumented in what I read.
- **Other on-chain perps** were not checked: Aster, Lighter, Paradex, GMX, Aevo, edgeX, ApeX.

## Q2. Who offers free historical liquidations, long OI history and long funding history?

### Takeaway
**Historical liquidations** are free only in a few forms:
- Kraken Futures liquidation-volume (aggregated, down to 1 minute, since 2022-03-23, about 209 symbols).
- Gate `contract_stats` (5-minute long and short liquidation sums, rolling 180 days only) and `liq_orders` (individual orders, at least 30 days back).
- Deribit trade-level `liquidation` flags (BTC and ETH perps since 2018–2020; very large).
- Hyperliquid fills on S3, which require requester-pays AWS.
- OKX keeps only about 7–8 days. Bybit and Bitget have no usable liquidation history.

**Long OI history**: Bybit (1 day since 2020-08, 5 minutes since at least 2022-01), Kraken (since 2023-03) and dYdX (1-minute `startingOpenInterest` since 2023-11).

**Long funding**: Gate bulk (2020-01+), OKX bulk (2021-09+), Bybit REST (2020-05+), KuCoin REST (2021-01+) and Hyperliquid (2023-05+). OKX REST, Bitget REST and Kraken v4 cap at about 3 to 12 months.

### Cited Findings
- **Kraken liquidation-volume**: daily buckets since 2022-03-23 and 60-second buckets present in 2022, up to 2,000 buckets per call [V-probe] — [Kraken liquidation-volume](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/liquidation-volume?since=1546300800&interval=86400)
- **Gate `contract_stats`**: `long_liq_*` and `short_liq_*` plus OI at 5 minutes, with the "from time exceeds 180-day limit" error [V-probe] — [Gate contract_stats](https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=BTC_USDT&interval=5m&limit=1)
- **Gate `liq_orders`**: rows returned for 2026-10-17, 30 days before the probe [V-probe] — [Gate liq_orders](https://api.gateio.ws/api/v4/futures/usdt/liq_orders?contract=BTC_USDT&limit=2)
- **OKX `liquidation-orders`**: empty when asking for more than 8 days back [V-probe] — [OKX liquidation-orders](https://www.okx.com/api/v5/public/liquidation-orders?instType=SWAP&uly=BTC-USDT&state=filled&limit=2)
- **Deribit liquidation flags on historical trades**: 286 of 1,000 trades flagged on 2020-03-12 [V-probe] — [Deribit history](https://history.deribit.com/api/v2/public/get_last_trades_by_instrument_and_time?instrument_name=BTC-PERPETUAL&start_timestamp=1584000000000&end_timestamp=1584010000000&count=1000)
- **Hyperliquid liquidation object in fills**, shipped in requester-pays S3 [U] — [Dwellir fills](https://www.dwellir.com/docs/hyperliquid/data-catalog/node-feeds/fills); requester-pays [V-doc] — [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- **Drift**: a `liquidationRecords` prefix exists in its public bucket [V-probe] — [Drift bucket](https://drift-historical-data-v2.s3.eu-west-1.amazonaws.com/?list-type=2&delimiter=/&prefix=program/)
- **Bybit OI** at 1 day since 2020-08-05 and at 5 minutes present on 2022-01-01 [V-probe] — [Bybit OI](https://api.bybit.com/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=5min&startTime=1640995200000&endTime=1641000000000&limit=2)
- **dYdX `startingOpenInterest`** on 1-minute candles since 2023-11 [V-probe] — [dYdX candles](https://indexer.dydx.trade/v4/candles/perpetualMarkets/BTC-USD?resolution=1MIN&toISO=2023-12-01T00:00:00.000Z&limit=1)
- **OKX OI**: `1D` reaches only about 2026-02. Bitget OI is current only. Gate OI is limited to 180 days [V-probe] — [OKX OI](https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=BTC-USDT-SWAP&period=1D&limit=100); [Bitget OI](https://api.bitget.com/api/v2/mix/market/open-interest?symbol=BTCUSDT&productType=usdt-futures)
- **Funding depth by venue** [V-probe]:
  - Gate `funding_applies`: 2020-01+ — [Gate funding file](https://download.gatedata.org/futures_usdt/funding_applies/202401/BTC_USDT-202401.csv.gz)
  - OKX bulk funding: 2021-09+ — [OKX module 3](https://www.okx.com/api/v5/public/market-data-history?module=3&instType=SWAP&instFamilyList=BTC-USDT&dateAggrType=monthly&begin=1704067200000&end=1706745600000)
  - Bybit: 2020-05+ — [Bybit funding](https://api.bybit.com/v5/market/funding/history?category=linear&symbol=BTCUSDT&startTime=1577836800000&endTime=1590000000000&limit=2)
  - KuCoin: 2021-01+ — [KuCoin funding](https://api-futures.kucoin.com/api/v1/contract/funding-rates?symbol=XBTUSDTM&from=1609459200000&to=1609559200000)
  - Hyperliquid: 2023-05-12+ — [Hyperliquid info](https://api.hyperliquid.xyz/info)
  - dYdX: 2023-10-31+ — [dYdX historicalFunding](https://indexer.dydx.trade/v4/historicalFunding/BTC-USD?effectiveBeforeOrAt=2023-11-01T00:00:00.000Z&limit=2)
  - MEXC: about 539 days — [MEXC](https://contract.mexc.com/api/v1/contract/funding_rate/history?symbol=BTC_USDT&page_num=1&page_size=2)
  - OKX REST: about 3 months — [OKX REST](https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&before=1&limit=2)
  - Bitget: about 3 months — [Bitget](https://api.bitget.com/api/v2/mix/market/history-fund-rate?symbol=BTCUSDT&productType=usdt-futures&pageSize=100&pageNo=3)
  - Kraken v4: about 1 year — [Kraken v4](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PF_XBTUSD)
- **Long/short ratios**:
  - Bybit account ratio since 2020-08-05 [V-probe] — [Bybit account-ratio](https://api.bybit.com/v5/market/account-ratio?category=linear&symbol=BTCUSDT&period=1d&startTime=1500000000000&endTime=1600000000000&limit=500)
  - Kraken long-short-ratio since 2023-05-31 [V-probe] — [Kraken LS](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/long-short-ratio?since=1546300800&interval=86400)
  - Gate `lsr_account` and `lsr_taker`, 180 days [V-probe]; Bitget 30 rows [V-probe] — URLs as above.

### Inferences
- **What Binance lacks, for context only** [U]: per my background knowledge, which other researchers should verify, Binance's free REST OI and long/short endpoints cover only about 30 days, and Binance has no free public liquidation history. If that holds, these sources fill the gap:
  - **Liquidations**: Kraken liquidation-volume, a proxy for market-wide liquidation pressure from 2022-03, including 1-minute data. Deribit is BTC/ETH only.
  - **Long OI**: Bybit, the closest analogue to Binance OI, since 2020-08.
- **Gate's 180-day `contract_stats` window and OKX's 7–8-day liquidation window** cannot be backfilled, because we are not collecting live data. They are useful only for a short recent validation window, not for multi-year backtests.
- **Kraken volume is small next to Binance.** Its liquidation series is a noisy, scaled-down proxy and should be used as a regime or shock indicator, not as a level.

### Gaps
- **Whether Kraken liquidation-volume counts all liquidations or a subset**, and its units (contracts or USD), is not documented in the page I read.
- **Gate `liq_orders` maximum lookback** (beyond 30 days) was not bisected.
- **No free source of multi-year Binance-scale cross-venue aggregated liquidations** was found among exchange-native sources. Aggregators such as Coinalyze or Coinglass were outside this scope.

## Q3. Access mechanics: URLs, formats, limits, registration, terms

### Takeaway
Everything above is reachable **without registration or API keys**, except Hyperliquid's S3, which needs an AWS account and requester-pays transfer charges. The formats are:
- Bybit and Gate: plain HTTPS gzip CSVs.
- OKX: zip and tar.gz files reached through a URL-returning API.
- Kraken, dYdX, Hyperliquid, Deribit, KuCoin, MEXC, Bitget: JSON REST.

Explicit research-use licence terms were not found on the data pages themselves.

### Cited Findings
- **Bybit**: plain directory listing at `https://public.bybit.com/trading/{SYMBOL}/{SYMBOL}{YYYY-MM-DD}.csv.gz` [V-probe] — [public.bybit.com](https://public.bybit.com/)
- **Gate**: anonymous S3 listing (`list-type=2`, `delimiter`, `prefix`) at `gateio-public-data.s3.amazonaws.com`. Files at `download.gatedata.org/{biz}/{type}/{YYYYMM}/{MARKET}-{YYYYMM}.csv.gz`. The `download.gatedata.org` host ignores prefix and delimiter when listing [V-probe] — [Gate bucket](https://gateio-public-data.s3.amazonaws.com/?list-type=2&delimiter=/&prefix=futures_usdt/); [V-doc] — [Gate historical quotes](https://www.gate.com/developer/historical_quotes)
- **OKX**: `GET /api/v5/public/market-data-history?module=&instType=SWAP&instFamilyList=&dateAggrType=daily|monthly&begin=&end=` returns the file URL, `sizeMB` and `totalSizeMB`. It allows at most 10 days per daily request and 10 months per monthly request. Module 6 returns expiring signed Aliyun URLs [V-probe] — [OKX market-data-history](https://www.okx.com/api/v5/public/market-data-history?module=2&instType=SWAP&instFamilyList=ETH-USDT&dateAggrType=daily&begin=1794268800000&end=1794268800000)
- **Kraken analytics**: `since` (required), `to` and `interval` in seconds. At most 2,000 buckets per response, with a `more` flag. "rate-limited per IP", with a suggested 1-second delay for OHLC [V-doc]/[V-probe] — [Kraken analytics](https://docs.kraken.com/api-reference/analytics/market-analytics.md); [Kraken guide](https://docs.kraken.com/exchange/guides/general/historical-data.md)
- **Hyperliquid**:
  - S3 via `aws s3 cp ... --request-payer requester`, then decompress with `unlz4` [V-doc] — [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
  - The info API is a POST to `https://api.hyperliquid.xyz/info`, 500 funding rows per call [V-probe]
- **Bybit v5**: OI and account-ratio paginate with `nextPageCursor` [V-probe] — [Bybit OI](https://api.bybit.com/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=1d&startTime=1577836800000&endTime=1610000000000&limit=3)
- **Bitget**: funding pages are capped at `pageNo<=100` [V-probe] — [Bitget](https://api.bitget.com/api/v2/mix/market/history-fund-rate?symbol=BTCUSDT&productType=usdt-futures&pageSize=2&pageNo=200)
  - `history-candles` gives at most 200 rows per request at 20 requests per second per IP [U] — [Bitget docs via search](https://www.bitget.cloud/api-doc/contract/market/Get-History-Candle-Data)
- **Kraken publishes no licence** on its historical-data guide ("check Kraken's terms of service") [V-doc] — [Kraken guide](https://docs.kraken.com/exchange/guides/general/historical-data.md)

### Inferences
- **Approximate disk budget** for the feature data (far below 55 GB):
  - Kraken liquidation-volume plus OI at 1 minute: about 2.45 million minutes since 2022-03, about 1,225 requests per symbol per series, a few MB per symbol. At 1 hour it is about 21 requests per symbol.
  - Gate funding plus 1-minute candles for about 500 overlap symbols: about 8.5 MB per year per symbol for BTC-sized candles, so roughly 15–25 GB for 6 years of all symbols. Funding alone is negligible.
  - OKX 1-minute candles: about 15 MB per year per symbol zipped, so about 4 GB per year for 268 overlapping bases.
  - Bybit OI at 5 minutes: about 105,000 rows per year per symbol, tens of MB in total.
- **Avoid these bulk tiers**: Bybit trades (32 MB per day for BTC alone), OKX module 4 and 6 (more than 350 MB per day) and Gate `mark_prices` (about 1-second rows). All conflict with the "no tick data" rule and the disk budget.

### Gaps
- **Terms of use** for Bybit, OKX, Gate, Hyperliquid and dYdX data pages were not fetched. Rate limits for Bybit, OKX, Gate, KuCoin and MEXC public endpoints were not re-verified from docs during this session.

## Q4. Symbol mapping and overlap with Binance USDT-M

### Takeaway
Naming conventions:
- Bybit and Bitget use Binance-style names (`BTCUSDT`).
- OKX uses `BTC-USDT-SWAP`; Gate and MEXC use `BTC_USDT`.
- KuCoin uses `XBTUSDTM`, with XBT for BTC.
- Kraken uses `PF_XBTUSD` (USD-margined) and `PI_XBTUSD` (inverse).
- Hyperliquid uses bare coins such as `BTC`, with a `k` prefix meaning ×1000 (for example `kPEPE`).
- dYdX uses `BTC-USD`; Deribit uses `BTC-PERPETUAL`.

After normalising multiplier prefixes, overlap with Binance's 522 active USDT-M bases is Gate 95%, MEXC 95%, KuCoin 91%, Bybit 89%, Bitget 86%, OKX 51%, Hyperliquid 33%, Kraken 31% and dYdX 11%.

### Cited Findings
- **Overlap computed on 2026-11-16** from each venue's live instrument endpoint, normalising XBT→BTC and the 1000/10000/1000000/k prefixes [V-probe]:

  | Venue | Bases | Overlap with Binance | Share of Binance's 522 |
  |---|---|---|---|
  | Bybit linear USDT | 821 | 463 | 89% |
  | OKX USDT SWAP | 529 | 268 | 51% |
  | Gate USDT | 1,052 | 497 | 95% |
  | Bitget USDT | 885 | 449 | 86% |
  | KuCoin USDT-M | 717 | 477 | 91% |
  | MEXC USDT | 1,070 | 495 | 95% |
  | Kraken PF | 209 | 161 | 31% |
  | Hyperliquid (non-delisted) | 179 | 174 | 33% |
  | dYdX (active) | 57 | 57 | 11% |

  Sources: [Binance exchangeInfo](https://fapi.binance.com/fapi/v1/exchangeInfo); [Bybit](https://api.bybit.com/v5/market/instruments-info?category=linear&limit=1000); [OKX](https://www.okx.com/api/v5/public/instruments?instType=SWAP); [Gate](https://api.gateio.ws/api/v4/futures/usdt/contracts); [Bitget](https://api.bitget.com/api/v2/mix/market/contracts?productType=usdt-futures); [KuCoin](https://api-futures.kucoin.com/api/v1/contracts/active); [MEXC](https://contract.mexc.com/api/v1/contract/detail); [Kraken](https://futures.kraken.com/derivatives/api/v3/instruments); [Hyperliquid](https://api.hyperliquid.xyz/info); [dYdX](https://indexer.dydx.trade/v4/perpetualMarkets)
- **OKX's low share has a reason**: 230 of its 529 USDT swaps are `instCategory` 3 and 9 are category 4 (non-crypto, for example `ANTHROPIC-USDT-SWAP`). Of its 290 crypto swaps, 268 (about 92%) are also on Binance [V-probe] — [OKX instruments](https://www.okx.com/api/v5/public/instruments?instType=SWAP)
- **Bybit uses multiplier prefixes** such as `1000PEPEUSDT`, `10000SATSUSDT`, `1000000MOGUSDT` and `10000000AIDOGEUSDT`. USDC perps carry a `PERP` suffix (for example `1000BONKPERP`) [V-probe] — [public.bybit.com/trading/](https://public.bybit.com/trading/)
- **Units differ across venues** [V-probe] — [OKX OI](https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=BTC-USDT-SWAP&period=1D&limit=100); [Gate contract_stats](https://api.gateio.ws/api/v4/futures/usdt/contract_stats?contract=BTC_USDT&interval=5m&limit=1)
  - OKX OI is in contracts, coin and USD (`[ts, oi, oiCcy, oiUsd]`).
  - Gate `open_interest` is in contracts, with `open_interest_usd` alongside.
  - Gate `liq_orders` sizes are signed contract counts.

### Inferences
- **Mapping needs a per-venue multiplier table**, not just string rules. Binance's `1000PEPEUSDT` corresponds to Bybit `1000PEPEUSDT`, Hyperliquid `kPEPE`, OKX `PEPE-USDT-SWAP` (with a contract value `ctVal`) and Gate `PEPE_USDT` (with `quanto_multiplier`). Prices and sizes must be rescaled. Funding rates are dimensionless but intervals differ: 8 hours on most CEXs, 1 hour on Hyperliquid, dYdX and Kraken PF. Some MEXC and Gate symbols use 4 or 1 hours, per `collectCycle`.
- **The overlap counts are approximate**: base-asset matching can mis-map ticker collisions, where the same ticker names different tokens on different venues.

### Gaps
- **Historical (delisted) symbol mapping** was not compiled; the overlap covers currently active instruments only. Deribit's linear USDC perp naming (for example `SOL_USDC-PERPETUAL`) was not verified.

## Q5. Quality caveats

### Takeaway
The main traps are these:
- OKX bulk files are cut on **UTC+8 day and month boundaries**.
- Gate files have **no header and undocumented columns**.
- Bybit's auxiliary archives are stale or have gaps.
- Hyperliquid S3 is irregular ("data may be missing"), and its daily candles strangely predate launch.
- Kraken v3 funding is gone and its inverse funding stops on 2026-10-30.
- BitMEX and INTX histories vanished in late 2026.
- Every rolling-window endpoint (Gate 180 days, OKX 3 months or 8 days, Bitget 3 months or 30 rows) shrinks daily and cannot be backfilled later.

### Cited Findings
- **OKX day files use UTC+8 boundaries.** The "2024-01-01" BTC candle file starts at `open_time=1704038400000` (2023-12-31 16:00 UTC). The January 2024 funding file starts at the same instant [V-probe] — [OKX candle file](https://static.okx.com/cdn/okex/traderecords/candlesticks/daily/20240101/BTC-USDT-SWAP-candlesticks-2024-01-01.zip?v=1001)
- **OKX candle files carry a `confirm` column**, which was 0 in the sampled rows [V-probe] (same file).
- **Gate documentation omits column definitions** ("Not stated: Column definitions"). Its sample code has a bug: "gzip is used ... but never imported" [V-doc] — [Gate historical quotes](https://www.gate.com/developer/historical_quotes)
- **Bybit's `kline_for_metatrader4/BTCUSDT` is missing 2023.** `premium_index` ends 2020-03-10 [V-probe] — [Bybit MT4](https://public.bybit.com/kline_for_metatrader4/BTCUSDT/); [Bybit premium](https://public.bybit.com/premium_index/BTCUSD/)
- **Bybit trade files carry an `RPI` column**, so the schema has changed over time [V-probe] — [Bybit trades](https://public.bybit.com/trading/BTCUSDT/BTCUSDT2026-11-15.csv.gz)
- **Hyperliquid S3**: "There is no guarantee of timely updates and data may be missing". Monthly uploads. Older fills come in different formats (`node_fills`, `node_trades`) [V-doc] — [Hyperliquid historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
- **Hyperliquid daily candles start 2020-08-19**, before the venue existed [V-probe] — [Hyperliquid info](https://api.hyperliquid.xyz/info)
- **Kraken**: v3 historical funding is 404 even though Kraken's guide still cites it, and PI_XBTUSD funding rows stop on 2026-10-30 [V-probe] — [Kraken v4](https://futures.kraken.com/derivatives/api/v4/historicalfundingrates?symbol=PI_XBTUSD)
- **Kraken analytics series start on different dates** (liquidations 2022-03, OI 2023-03, long/short 2023-05). Panels will be unbalanced [V-probe] — [Kraken analytics](https://futures.kraken.com/api/charts/v1/analytics/PF_XBTUSD/open-interest?since=1546300800&interval=86400)
- **INTX migration dates conflict across Coinbase notices**: 2026-09-09 announced, 2026-10-01 completed [U] — [CryptoSlate](https://cryptoslate.com/coinbase-completes-deribit-switch-ending-international-exchange-trading/)
- **Bybit `openInterest` = 2 × `singleOpenInterest`** in 2026 responses. A definition change may affect continuity [V-probe] — [Bybit OI](https://api.bybit.com/v5/market/open-interest?category=linear&symbol=BTCUSDT&intervalTime=1d&startTime=1577836800000&endTime=1610000000000&limit=3)
- **The Gate `candlesticks_1m` listing is truncated at 1,000 keys** per S3 page, so pagination (continuation token) is needed [V-probe] — [Gate bucket](https://gateio-public-data.s3.amazonaws.com/?list-type=2&prefix=futures_usdt/candlesticks_1m/202610/)

### Inferences
- **Normalise every venue to UTC epoch milliseconds at ingest.** OKX day and month files must be re-cut, and Bybit seconds-with-fractions must be converted.
- **Validate Gate column order empirically** by checking low ≤ open/close ≤ high and comparing with REST candles. From the sample, the 1-minute order looks like `t, volume, close, high, low, open`, but that is inferred, not documented.
- **Snapshot rolling-window endpoints once now** (Gate `contract_stats` 180 days, Gate `liq_orders`, OKX OI and funding REST, Bitget). They are "existing history" today but will roll off, and this is a one-off pull, not live collection.
- **The task's example of a 1-event-per-second liquidation throttle** applies to WebSocket feeds (Binance and Bybit live streams). None of the historical sources here are WebSocket-throttled. Their completeness is still undocumented, except Deribit, which flags every trade.

### Gaps
- **Revision policies** were not documented for any venue: whether Bybit, Gate or OKX files are ever re-published, or whether Kraken analytics are recomputed.
- **Exact rate limits** for Bybit, OKX, Gate, KuCoin and MEXC public market endpoints were not re-verified from official docs.
