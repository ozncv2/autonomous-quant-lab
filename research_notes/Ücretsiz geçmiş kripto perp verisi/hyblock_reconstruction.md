# Rebuilding Hyblock Capital datasets from free historical data (as of 2026-11-16)

Legend used throughout: **[V]** = read on a primary page (Hyblock docs or Academy, the exchange's own docs or S3 listing, the repo's own README or docs) during this session (accessed 2026-11-16). **[U]** = unverified: secondary or vendor-blog source, search-snippet only, or my own background knowledge. **[I]** = my inference. All pages were accessed 2026-11-16 unless another date is given.

---

## 1. Hyblock's catalogue: datasets, endpoints, and what raw data each is computed from

### Takeaway
Hyblock's API v2 has about 140 endpoints in 13 categories. Most are simple transforms of public exchange data: trades or klines with an aggressor flag, OI, funding, Binance long/short ratios, and order-book depth snapshots. The proprietary items are the liquidation-level estimates (levels, heatmap, cumulative/anchored counts and sizes), the net-long/short (NLS/CLS) model, and the "top trader leverage/margin used" series. Hyblock documents what these mean but not the formulas.

### Cited Findings
**API surface**
- [V] Base URL `https://api.hyblockcapital.com/v2`. Auth is an `x-api-key` header. Keys go to "Professional API users with an active subscription or trial". OAuth2 is deprecated. — [Hyblock docs (auth)](https://docs.hyblockcapital.com)
- [V] Full endpoint index, by category — [docs llms.txt](https://docs.hyblockcapital.com/llms.txt):
  - **Orderflow:** anchored-cvd, bot-tracker, buy-sell-trade-count-ratio, buy-volume, exchange-premium, kline, limit-order-average-size, limit-order-count, limit-order-count-ratio, market-order-average-size, market-order-count, market-order-count-ratio, participation-ratio, previous-day/week/month-level, sell-volume, slippage, transfer-of-contracts, volume-delta, volume-ratio.
  - **Funding Rate:** funding-rate.
  - **Longs & Shorts:** anchored-cls, anchored-clsd, anchored-global-accounts, anchored-top-trader-accounts, anchored-top-trader-positions, anchored-whale-retail-delta, global-accounts, net-long-short, net-long-short-delta, top-trader-accounts, top-trader-positions, trader-sentiment-gap, true-retail-long-short, whale-position-dominance, whale-retail-delta.
  - **Orderbook:** asks-increase-decrease, best-bid-ask, bid-ask, bid-ask-delta, bid-ask-ratio, bid-ask-ratio-diff, bids-ask-spread, bids-increase-decrease, combined-book, market-imbalance-index.
  - **Global Metrics:** "global-" multi-exchange versions of most orderflow, orderbook, longs/shorts and OI-delta series, plus global-liquidation-count and global-liquidation-size.
  - **Open Interest:** anchored-oi-delta, open-interest, open-interest-delta.
  - **Options:** bvol, dvol.
  - **Sentiment:** fear-and-greed-index, margin-lending-ratio, premium-p2p, wbtc-mint-burn, twitter. Decommissioned: leaderboard notional/ROE profit, user-bot-ratio.
  - **Liquidity:** anchored-liquidation-levels-count/size, cumulative-liq-level, liquidation-levels-count/size, liquidation (realized), liquidation-heatmap, liquidation-levels, liquidation-levels-trading-view, top-trader-average-leverage-used/-delta, top-trader-margin-used/-delta, squeeze-intensity.
  - **Profile Tool:** profiles-tool-data.
  - **Position Heatmap:** net-positions-heatmap-data.
  - **Catalog / System:** catalog, data-availability, health-check.
- [V] `GET /dataAvailability?endpointName=...&exchange=...&coin=...` returns `availabilityFrom` per exchange and symbol. The only example is klines for `binance_perp_coin` btcusd from "2023-12-22 08:42:00". Use it on day 1 of the trial to learn the real history depth of each endpoint. — [docs: data-availability](https://docs.hyblockcapital.com/data-availability.md)
- [V] `GET /liquidationLevels`
  - Parameters: coin, exchange (e.g. `binance_perp_stable`), leverage (`low|medium|high`, default all), position (`long|short`), timestamp (point-in-time query, default now).
  - Response fields: `creationDate, leverage, openDuration, price, side, size, timestamp`.
  - No methodology or history depth is stated.
  — [docs: liquidation-levels](https://docs.hyblockcapital.com/liquidation-levels.md)
- [V] `GET /cumulativeLiqLevel` = "general statistics of predicted liquidation levels". Fields: totalLong/ShortLiquidationCount and Size, totalCountLiquidationDelta, totalSizeLiquidationDelta. Parameters: coin, exchange, leverage, timestamp. — [docs: cumulative-liq-level](https://docs.hyblockcapital.com/cumulative-liq-level.md)
- [V] `GET /bidAskRatio`
  - Formula (Bids − Asks)/(Bids + Asks), range −1..1.
  - timeframe 1m/5m/15m/1h/4h/1d.
  - depth options quote, 1, 2, 5, 10, 20, full. Default `0,5`. Bands are allowed, e.g. `2,5`.
  - The default exchange list is about two dozen venues across spot, perp and quarterly. `marketTypes` = all/spot/perpetuals.
  - No retention or lookback is stated.
  — [docs: bid-ask-ratio](https://docs.hyblockcapital.com/bid-ask-ratio.md)

**Raw-data basis per Academy** (from [academy llms-full.txt](https://academy.hyblockcapital.com/llms-full.txt) unless noted)
- [V] Global Accounts = share of Binance accounts long vs short, one account = one vote. Top Trader Accounts and Top Trader Positions come from Binance, where top traders are "accounts with the top20% in margin (or balance)". All three are Binance only.
- [V] Whale/retail: "We use top trader positions as a proxy to whale positions and global accounts as a proxy to retail."
  - Whale vs Retail Delta ranges −100..100, with 0 = same positioning.
  - Whale Position Dominance = how much the largest traders inside the top-trader group drive long% positioning.
  - Trader Sentiment Gap = top-trader vs retail sentiment difference (no formula).
  - True Retail L/S = % of Binance retail accounts long vs short, equal weight per account (no formula for removing top traders).
- [V] Participation Ratio = OI Delta / Volume. Transfer of Contracts = |volume − ΔOI|.
- [V] Volume Delta = Buy Volume − Sell Volume, single-exchange or aggregated. CVD is its cumulative sum. Anchored CVD resets at daily, 4h or 1h anchors.
- [V] Market Order Count = number of market trades per candle (buy/sell/total/delta). Market Order Avg Size = market volume / market order count. Limit Order Count = executed limit orders. Limit Order Avg Size = average size of resting orders executed.
- [V] Slippage = expected vs actual fill price of market orders (max/total/avg, buy/sell/delta).
- [V] Bot Tracker flags "repeated same-size orders in a short window".
- [V] Orderbook series:
  - Bids & Asks Delta = total bids − total asks at Quote/1/2/5/10/20%/full-book depth.
  - Bid-Ask Cumulative Delta = running sum of that delta.
  - Bid Ask Spread = best ask − best bid (avg and max).
  - Combined Books = liquidity "across multiple exchanges" at the same depth bands.
  - The Academy recommends spot data for the bid-ask ratio.
- [V] Funding = standard perp funding. Margin Lending Ratio [OKX] = USDT borrowed / BTC borrowed. USDT/USDC P2P Premium [OKX] = P2P price vs $1.
- [V] Cumulative Net Longs & Shorts (CLS/CLSD) = net longs/shorts after subtracting closed positions, with CLSD = Net Longs − Net Shorts. Anchored CLS/CLSD resets daily, 4h or 1h.
  - The Bitmex Net Longs/Shorts tool "estimates net longs and shorts from price, open interest, and buy/sell volume". It was discontinued (Academy notice dated Aug 27, 2026).
  - The Net Positions Heatmap's Net Longs are "estimated from open interest and market (taker) orders".
- [V] The Net Positions Heatmap uses OI Delta to estimate where positions open. A Mar 4, 2026 "Position Decay" update down-weights older positions with a Decay Factor slider.
- [V] Profiles (Terminal v2.0) = volume profile plus volume delta, OI and liquidations by price.
- [V] Realized Liquidations = "the actual amount of long and short liquidations that occurred". Long/short/delta/total with size buckets from 0–100 up to 10m+. Exchanges are not stated.
- [V] Top Trader Average Leverage Used = average leverage of "top traders", long vs short. Delta = long − short. "Each exchange has their own definition of 'top traders'". Raw source and exchanges are not stated. — [Academy page](https://academy.hyblockcapital.com/indicators/liquidity-indicators/top-trader-average-leverage-used)
- [V] Market Imbalance Index is mentioned only as "not available in formulas". Squeeze Intensity, Exchange Premium, Top Trader Margin Used, Volume Ratio and Buy/Sell Trade Count Ratio are not defined anywhere in the Academy full text. — [academy llms-full.txt](https://academy.hyblockcapital.com/llms-full.txt)

### Inferences
- [I] Hyblock's OI, funding, L/S ratio and orderflow series are almost certainly built from the same public exchange feeds we can reach: REST/WS polling plus trade streams. Their edge is multi-venue aggregation, minute-level collection kept since roughly 2021–2023, and the proprietary liquidation-level and NLS models.
- [I] Binance publishes only ratios, not account counts. So "True Retail L/S" (top traders removed) cannot be computed exactly from public data unless Hyblock applies an assumption such as the top-20% account share. Treat its formula as unknown.

### Gaps
- No formulas found for Squeeze Intensity, Exchange Premium, Market Imbalance Index, Volume Ratio, Buy/Sell Trade Count Ratio, Top Trader Margin Used, Whale Position Dominance or Trader Sentiment Gap. Hyblock documents meaning, not math.
- The source of "Top Trader Average Leverage Used" is not documented. It could be an exchange-provided figure or a Hyblock model.
- History depth per endpoint is not documented. It is only discoverable via `/dataAvailability` with a key.

---

## 2. How liquidation levels and heatmaps are estimated, plus open-source rebuilds

### Takeaway
Hyblock, CoinGlass and Kingfisher all publish only qualitative descriptions: leverage tiers (Hyblock's "high" tier = 100x/50x/25x), entries at prices where positions open, and removal when price "hits" a level. The standard open-source rebuild is:
1. Treat each positive OI change (ΔOI > 0) as new positions at that bar's price.
2. Split the new positions long/short.
3. Spread them over an assumed leverage mix and compute isolated-margin liquidation prices with an MMR of about 0.5%.
4. Shrink inventory proportionally when OI falls, optionally decay it with age, and delete a level once price trades through it.

No public implementation shows validated predictive accuracy against real liquidations or against vendor maps.

### Cited Findings
**What vendors say**
- [V] Hyblock Liquidation Levels:
  - Levels are "based on clusters of price points where highly leveraged traders open long or short positions". High leverage = "100x, 50x, and 25x".
  - They are grouped into position-size tiers that "vary by coin and exchange". Tier 3 (large) "generally have higher accuracy and less 'noise'".
  - The profile shows levels "that have not been 'hit', or intersected with price".
  - Coverage: Binance Futures, all USDT perps (70+ alts); BitMEX XBTUSD/ETHUSD; Bybit BTCUSD/ETHUSD.
  — [Academy: Liquidation Levels](https://academy.hyblockcapital.com/tools/liquidation-levels)
- [V] Hyblock LiqLevels indicators come in Long/Short × High/Medium/Low leverage. Inputs are described only as "leverage, position size, entry price, and margin requirements". — [Academy: LiqLevels](https://academy.hyblockcapital.com/indicators/liquidity-indicators/liqlevels)
- [V] Hyblock Liquidation Heatmap:
  - "calculates the liquidation levels based on market data and different leverage amounts", then adds them to price buckets.
  - It "predicts where liquidation levels are opening but not closing… Thus, the actual number of liquidations will be lower". Size should be read "as a relative number".
  - Coverage: Binance BTCUSDT/ETHUSDT, BitMEX, Bybit, plus an aggregate. Lookback 12h–2y.
  — [Academy: Liquidation Heatmap](https://academy.hyblockcapital.com/tools/liquidation-levels-1)
- [V] Hyblock Cumulative Liquidation Levels Delta (CLLD) = "the cumulative sum of the difference between all long liquidation levels and all short liquidation levels". — [academy llms-full.txt](https://academy.hyblockcapital.com/llms-full.txt)
- [U] CoinGlass's heatmap is "calculated from market data and various leverage amounts". Kingfisher applies Z-score normalization to its heatmap. Several guides note that CoinGlass and Hyblock maps for the same hour "rarely look identical". No independent accuracy benchmark exists. — [Kingfisher docs](https://docs.thekingfisher.io/products/kf-liquidations-heatmap); [CoinGlass API ref](https://docs.coinglass.com/v3.0/reference/liquidation-aggregate-heatmap); [Bytwork guide](https://bytwork.com/en/trade/liquidationheatmap)

**Open-source implementations**
- [V] **Robertzu43/open-liquidation-heatmap** ("Open Liq", MIT; model 2.0.0, 111 commits, 1 star, screenshot dated 2026-10-29). It is the most detailed spec — [README](https://github.com/Robertzu43/open-liquidation-heatmap), [HOW_IT_WORKS.md](https://github.com/Robertzu43/open-liquidation-heatmap/blob/main/docs/HOW_IT_WORKS.md).
  - **Inputs:** candles, OI, funding and taker flow from OKX (default), Binance (with a public-archive fallback) and Bybit. Venues are summed for the aggregate.
  - **Entries:** new exposure = positive change in *native base-asset* OI, valued at bar close. Constant quantity with a rising price creates nothing. A cohort cannot be swept by a wick from before it was created.
  - **OI decreases:** "documented proportional reduction" of existing inventory.
  - **Leverage scenarios** (weights are assumptions):
    - M1 "Wide clusters": 5x 12% / 20x 10% / 50x 25% / 60x 53%.
    - M2 "Tight magnets": 20x 30% / 60x 70%, plus volume-turnover exposure and elapsed-time decay.
    - M3 "Flow skew": 10x 15 / 20x 20 / 25x 20 / 50x 25 / 100x 20%, long/short split by Binance taker-buy quote share.
    - M1 and M2 weights were "chosen by visual comparison with CoinGlass charts".
  - **Maintenance margin** 0.5%. Binance-style isolated: long = E·(1−1/L)/(1−MMR), short = E·(1+1/L)/(1+MMR). Bybit-style: E·(1∓1/L±MMR).
  - **Sweep:** a trade-price high/low crossing liquidates pre-existing cohorts. This is flagged as an approximation of mark-price triggers.
  - **Validation:** "No provider dataset or prospective trading evidence was available". Tests check causality and accounting only. Observed OKX liquidations print at bankruptcy price, so dots and bands are not expected to align. OKX keeps only about the last day of liquidation orders.
- [V] **gudtek69/liqmap** (MIT, 0 stars) — [README](https://github.com/gudtek69/liqmap)
  - Hourly OKX OI increases are scaled up to Hyperliquid OI and placed at the typical price.
  - Long/short split comes from the OKX account L/S ratio plus a candle-colour tilt.
  - Tiers are 5/10/25/50/100x with weights in params.json, and liquidation ≈ E·(1∓1/L±MMR). Positions decay and are removed when traded through. Levels are binned and smoothed, and peaks become clusters.
  - **It grades itself:** a "hit" is the target touched before a 1.5× adverse move within 24h. About 1,500 live calls gave a ~59% hit rate vs a ~60% random-walk baseline. The author says "this is not a proven edge", and the strong/weak confidence split is "small and unstable".
- [U] **TIM platform PR #24** (search summary): OI growth per 30-minute period placed at liquidation prices for a fixed 10/25/50/100x mix, half long, half short. Falling OI shrinks all estimates, and a band is swept once a later candle trades through it. — [GitHub PR](https://github.com/TIM-Intelegence-market/tim-ai-platform/pull/24)
- [U] **hawk-terminal PR #10** (search summary): an option to count only OI-rising candles and scale levels by the increase relative to the recent average. — [GitHub PR](https://github.com/Breeze141all/hawk-terminal/pull/10)
- [V] **aoki-h-jp/py-liquidation-map** (MIT, 134 stars, 27 forks) takes a different, *trade-based* approach. It builds the map from historical Binance/Bybit executions filtered by size (`gross_value` threshold e.g. 100k USDT, `top_n`, or top `portion` e.g. 1%). The README does not mention OI and describes no validation. — [repo](https://github.com/aoki-h-jp/py-liquidation-map)
- [U] HKUDS Vibe-Trading has a "liquidation-heatmap" skill that sketches OI by price × leverage distribution (pseudocode, not a library). An open-source Pine script (Rumiancev) estimates zones from activity spikes. — [tessl registry](https://tessl.io/registry/skills/github/HKUDS/Vibe-Trading/liquidation-heatmap); [TradingView](https://in.tradingview.com/script/DGJ1oqjE-Liquidation-Heatmap-by-Rumiancev/)

### Inferences
- [I] Hyblock's wording ("clusters of price points where highly leveraged traders open", size tiers with Tier 3 = large = less noise) suggests entries may be keyed on *large taker trades* coinciding with OI increases, not on OI alone. That is a hybrid of the py-liquidation-map (trade-size filter) and Open Liq (ΔOI) approaches.
  - Free approximation: for each 1m bar with ΔOI > 0, allocate ΔOI to the side indicated by aggTrades or kline taker imbalance. Bucket by trade-size tier from aggTrades. Spread over a 25/50/100x "high" tier, plus assumed medium and low tiers (e.g. 10x/5x).
  - This is a hypothesis to check against `/liquidationLevels` snapshots during the trial.
- [I] The `creationDate` and `openDuration` fields in `/liquidationLevels` let us replay Hyblock's live levels at historical timestamps during the trial. That gives a direct per-level comparison (price within ±x%, size rank correlation) against our rebuild.
- [I] Resolution matters. Binance's free OI archive is about 5-minute at best (see §5), while Hyblock likely polls OI at 1m. That should mostly cost timing precision, not cluster location.
- [I] Recommended parameter grid for the research loop: leverage mix (Open Liq M1/M3, Hyblock 25/50/100), MMR 0.4–0.5%, decay half-life (none / 1d / 3d / 7d), long/short split rule (neutral / taker share / L/S account ratio), sweep on high/low vs close.

### Gaps
- No vendor publishes its leverage weights, decay, size thresholds or exact entry rule.
- No public study validates any OI-based map against realized liquidations or against Hyblock/CoinGlass output. The nearest is gudtek69's self-graded hit rate, which shows no edge over random walk.
- Open Liq's `docs/VALIDATION.md` was not read.

---

## 3. Realized liquidations: free historical sources and proxies

### Takeaway
Free long-history *tick-level* liquidation data for Binance USDT-M no longer exists. data.binance.vision removed liquidationSnapshot (confirmed Oct 2026), and Binance's live stream is a 1-per-second-per-symbol snapshot anyway. Free options are coarse or partial:
- Coinalyze's free API: daily data kept indefinitely, intraday capped at about 1,500–2,000 points.
- Tardis.dev free first-day-of-month files.
- Hyperliquid node fills with a `liquidation` field (requester-pays S3, from mid-2025).
- Kline/OI-based proxies for everything else.

### Cited Findings
- [V] Binance's USDT-M liquidationSnapshot had "no new data after 2024-03-31" (issue opened 2024-06-14). On 2026-10-06 a repository collaborator wrote that liquidationSnapshot is "no longer provided on data.binance.vision": USD-M was removed, and the last COIN-M file is dated 2024-10-14. Issue closed. — [binance-public-data #337](https://github.com/binance/binance-public-data/issues/337)
- [V] The current `data/futures/um/daily/` folders are aggTrades, bookDepth, bookTicker, indexPriceKlines, klines, markPriceKlines, metrics, premiumIndexKlines and trades. There is no liquidationSnapshot. — [S3 listing](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/)
- [V/U] Binance's forceOrder stream pushes "only the latest one liquidation order within 1000ms" per symbol as a snapshot. This is stated on the COIN-M docs page. The USDⓈ-M page describes the same snapshot stream, but the 1000ms wording was not confirmed there in this session. — [Binance COIN-M docs](https://developers.binance.com/docs/derivatives/coin-margined-futures/websocket-market-streams/Liquidation-Order-Streams); [USDⓈ-M docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/websocket-market-streams/Liquidation-Order-Streams)
- [U] Coinalyze API — [Coinalyze API doc](https://api.coinalyze.net/v1/doc)
  - Free with an API key; attribution requested.
  - Keeps "only between 1500 and 2000 datapoints for intraday" granularities (1 min to 12 h), with old data deleted daily. Daily data is not deleted.
  - Has a liquidation-history endpoint (symbols like `BTCUSDT_PERP.A`).
  - This comes from a search snippet of the doc page; my direct fetch returned no body.
- [V] Tardis.dev: "Historical datasets for the first day of each month are available to download without a Data API key". Data types include trades, incremental_book_L2, book_snapshot_25/5, quotes, book_ticker, derivative_ticker and liquidations. — [Tardis CSV overview](https://docs.tardis.dev/downloadable-csv-files/overview.md)
- [V] Hyperliquid S3 — [Hyperliquid docs: historical data](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)
  - `hyperliquid-archive` holds L2 book snapshots (`market_data`) and `asset_ctxs`, uploaded about monthly, "no guarantee of timely updates".
  - `hl-mainnet-node-data` holds `node_fills_by_block` and the older `node_fills` and `node_trades`.
  - The requester pays transfer costs.
- [U] Per Dwellir docs, node fills carry optional `liquidation` metadata (liquidated user, mark price, method). `node_fills` covers 2025-05-25..2025-07-27 and `node_fills_by_block` 2025-07-27..today, as hourly .lz4 files. Hydromancer publishes daily liquidation-only Parquet files (licence and cost not stated). Dune has decoded fills from Jan 2025, access gated. — [Dwellir fills](https://www.dwellir.com/docs/hyperliquid/data-catalog/node-feeds/fills.md); [Dwellir blog](https://www.dwellir.com/blog/how-to-get-historical-hyperliquid-data); [Hydromancer](https://docs.hydromancer.xyz/reservoir/hyperliquid); [Dune](https://docs.dune.com/data-catalog/community/hyperliquid/overview)
- [V] OKX's public API keeps about the last day of filled liquidation orders. — [Open Liq README](https://github.com/Robertzu43/open-liquidation-heatmap)
- [U] Paid sources (out of scope, for reference): Amberdata (historical liquidations, 731-day max per request), CoinAPI, Coin Metrics, CoinGlass. — [Amberdata](https://docs.amberdata.io/reference/futures-liquidations-historical); [Coin Metrics](https://docs.coinmetrics.io/market-data/market-data-overview/liquidations/futures-liquidations)

### Inferences
- [I] What Coinalyze's free cap means in practice:
  - 12h bars: about 1,500–2,000 × 12h ≈ 2–2.7 years of history.
  - 4h bars: about 250–330 days.
  - 1h bars: about 62–83 days.
  - 1m bars: about 1–1.4 days.
  - Daily bars: full history.
  So aggregated liquidation volume is usable as a daily or 12h regime feature, but not as a 1m event trigger.
- [I] Binance's snapshot design means even Hyblock's and CoinGlass's Binance "realized liquidations" probably undercount during cascades. When comparing, measure correlation of *intensity*, not exact sums.
- [I] A free 1m proxy for long-liquidation cascades, to be calibrated on the Tardis first-day-of-month samples and on Coinalyze's recent intraday window:
  - Price falls beyond k·ATR within 1–5 min.
  - OI falls at the same time (5m metrics ΔOI < 0).
  - Taker sell share spikes (1 − takerBuy/volume high).
  - Optional: the wick crosses a dense modeled liquidation band.
  - The mirror pattern detects short squeezes.
  - Fidelity is unknown, so it must be measured.
- [I] Hyperliquid liquidations are a *different venue*. They are useful to validate the sweep logic of a liquidation-level model with true per-account liquidation prices, but not a substitute for Binance flow.

### Gaps
- Coinalyze's liquidation-specific retention and exchange coverage were not confirmed from the full doc.
- Tardis' coverage start date for binance-futures liquidations was not checked.
- Hyperliquid S3 egress cost is unknown, and the Hydromancer licence is unknown.
- I found no study quantifying how well kline/OI proxies detect real liquidation cascades.

---

## 4. CVD and order flow from 1m klines; history of bid-ask and orderbook depth

### Takeaway
For a single venue, Binance's 1m kline "taker buy base asset volume" is the exchange's own aggressor split. So 1m volume delta (2·takerBuy − volume) and CVD/anchored CVD are effectively exact at ≥1m resolution for Binance. What klines cannot give is the buy/sell split of trade counts, order sizes, slippage, bot detection, or multi-venue aggregation; those need aggTrades or trades, which are free but heavy. Order-book depth history is partly free: Binance UM `bookDepth` daily files exist from 2023-01-01, with near-touch percentage bands. Deeper or multi-exchange books are not available free beyond the Tardis monthly samples.

### Cited Findings
- [V] The USD-M kline schema includes Volume, Quote asset volume, Number of trades, **Taker buy base asset volume** and Taker buy quote asset volume. The aggTrades schema is (aggId, price, qty, firstTradeId, lastTradeId, timestamp, isBuyerMaker). The trades schema is (id, price, qty, quoteQty, time, isBuyerMaker). — [binance-public-data README](https://github.com/binance/binance-public-data)
- [V] Hyblock defines Volume Delta = Buy Volume − Sell Volume, per exchange or aggregated. — [academy llms-full.txt](https://academy.hyblockcapital.com/llms-full.txt)
- [U] bgeometrics builds Bitcoin CVD directly from the Binance kline `taker_buy_volume` field, avoiding the 30-day limit of Binance's aggregate taker ratio endpoint. — [bgeometrics orderflow](https://charts.bgeometrics.com/orderflow.html)
- [U] LuxAlgo: delta from tick data with a bid/ask aggressor flag is "close to exact", while platforms without it estimate from lower-timeframe bars and "diverge when bars close against their internal order flow". Other secondary or forum sources say the same about proxy deltas. These refer to *tick-rule or bar proxies*, not to exchange taker fields. — [LuxAlgo CVD](https://www.luxalgo.com/library/concept/cumulative-volume-delta/); [MQL5 blog](https://www.mql5.com/en/blogs/post/774007)
- [V] The Binance UM `bookDepth` daily archive for BTCUSDT starts with `BTCUSDT-bookDepth-2023-01-01.zip`. A `bookTicker` folder also exists. — [S3 listing bookDepth](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/bookDepth/BTCUSDT/&max-keys=5); [S3 listing root](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/)
- [U] bookDepth columns are believed to be `timestamp, percentage, depth, notional`, with percentage bands around ±1..±5%. This is from background knowledge plus a search-assistant note and was not verified. The sampling interval is not verified either. Check the header on first download.
- [V] Hyblock's order-book endpoints support depth bands up to 10%, 20% and full book, and aggregate about two dozen venues including spot. — [docs: bid-ask-ratio](https://docs.hyblockcapital.com/bid-ask-ratio.md)
- [V] Free full-depth order-book samples: Tardis first-day-of-month (incremental_book_L2, book_snapshot_25) and Hyperliquid L2 snapshots (requester-pays, monthly, gaps possible). — [Tardis](https://docs.tardis.dev/downloadable-csv-files/overview.md); [Hyperliquid](https://hyperliquid.gitbook.io/hyperliquid-docs/historical-data)

### Inferences
- [I] Kline CVD vs trade-level CVD on Binance, single venue:
  - Both come from the same `isBuyerMaker` flag, so sums over 1m should match up to minute-boundary assignment.
  - What is lost: sub-minute ordering, delta-at-price (footprint), and size-bucketed delta (e.g. whale-only CVD).
  - A one-day aggTrades check (sum per minute vs the kline taker field) will confirm agreement cheaply.
- [I] Divergence from Hyblock's *aggregated* CVD comes from venue mix. Binance is the largest perp venue, so Binance-only CVD should be strongly but not perfectly correlated with Hyblock's global CVD. Measure it during the trial.
- [I] Order-count and size metrics (market-order count and avg size, buy/sell trade-count ratio, bot tracker, slippage) can be built from aggTrades. Caveat: one aggTrade groups fills of one taker order *at one price*, so a sweep across levels gives several aggTrades and inflates "market order count".
  - Better: group trades with the same timestamp and side into one taker order.
  - Limit-order counts and sizes ≈ maker-side fills, i.e. individual trades.
  - Number of trades per kline is total only, with no buy/sell split.
- [I] Bid-ask ratio and delta at 1/2/5% for Binance perp from 2023 onward should be reproducible from bookDepth (single venue, perp only). The 10/20%/full-book bands, spot books, the "combined book" across exchanges, bid/ask increase/decrease at fine time steps, and the Market Imbalance Index are not reproducible historically from free data.

### Gaps
- No head-to-head published study compares kline-taker CVD with tick CVD (none found).
- The bookDepth schema, sampling frequency, coverage for alts, and whether it is perp-only were not verified.
- The bookTicker archive date range is unknown.

---

## 5. Classification of each Hyblock dataset (free / approximable / not reproducible) and what to re-validate

### Takeaway
About half of Hyblock's catalogue is available free for Binance USDT-M, or can be computed exactly from free Binance data: klines, CVD and volume, funding, OI, the three Binance L/S ratios, participation ratio and transfer of contracts. About a third is approximable with unknown-to-moderate fidelity: liquidation levels and heatmap, NLS/CLS, whale/retail composites, order-count metrics, 1–5% book ratios, realized liquidations as a daily or 12h series. The rest cannot be reproduced historically for free: top-trader leverage and margin used, deep or multi-venue books, OKX P2P and lending history, Twitter, undocumented composites.

### Cited Findings
- [V] The Binance UM `metrics` archive for BTCUSDT starts 2020-09-01. — [S3 listing metrics](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/metrics/BTCUSDT/&max-keys=5)
- [V/U] A sample metrics row in a Binance-repo issue shows the header `create_time, symbol, sum_open_interest, sum_open_interest_value, count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio, count_long_short_ratio, sum_taker_long_short_vol_ratio`.
  - Collaborator replies in Feb 2023 promised finer-granularity OI and ratios for Q2 2023.
  - A 2026-05-25 comment claims only daily snapshots exist, but it promotes a paid service.
  - Row granularity (believed 5-minute) is **unverified**. Check on first download.
  — [binance-public-data #211](https://github.com/binance/binance-public-data/issues/211)
- [V] Binance REST top-trader L/S (accounts and positions) and OI statistics return only the latest 30 days / 1 month. Top traders = top 20% by margin balance. — [Binance: Top Trader L/S (Positions)](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Top-Trader-Long-Short-Ratio); [Binance: Top L/S Account Ratio](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Top-Long-Short-Account-Ratio); [Binance: OI Statistics](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)
- [U] Tardis notes Binance OI data available since 2020-05-13 (paid, except first-day samples). — [Tardis binance-futures details](https://docs.tardis.dev/downloadable-csv-files/historical-data-details/binance-futures)

### Inferences — classification table
Free sources referenced:
- **K** = Binance 1m klines (data.binance.vision / REST).
- **AT** = aggTrades/trades archive.
- **M** = UM `metrics` archive (OI and L/S ratios, since 2020-09-01).
- **BD** = UM `bookDepth` (since 2023-01-01).
- **F** = funding history (REST fundingRate / premiumIndexKlines archive).
- **CZ** = Coinalyze free API.
- **TD** = Tardis free first-day-of-month.
- **HL** = Hyperliquid S3.

| Hyblock dataset (endpoint) | Raw basis (per Hyblock) | Class | Free method / source | Expected fidelity [I] |
|---|---|---|---|---|
| kline, previous day/week/month level | prices | **Free** | K | Exact |
| buy-volume, sell-volume, volume-delta, anchored-cvd, volume-ratio | taker buy/sell volume [V] | **Free (Binance)** / approx (global) | K: buy = takerBuyBase, sell = vol − buy; CVD = cumsum; anchored = reset at 00:00 / 4h / 1h | Exact for Binance single venue at ≥1m. Global = Binance-dominant approximation. Volume-ratio formula assumed (buy/sell) |
| funding-rate, global-funding-rate | exchange funding | **Free** | F (Binance); Bybit/OKX REST [U] | Exact (Binance) |
| open-interest, open-interest-delta, anchored-oi-delta | exchange OI | **Free** (5m?) | M `sum_open_interest(_value)`; REST last 30 days only | Exact values, coarser timing than Hyblock (granularity unverified) |
| participation-ratio, transfer-of-contracts | ΔOI/volume; abs(volume − ΔOI) [V] | **Free (computed)** | M + K, aligned to the OI interval | High; units must match (contracts vs quote) |
| global-accounts, top-trader-accounts, top-trader-positions (+anchored) | Binance ratios [V] | **Free** | M `count_long_short_ratio`, `count_toptrader_…`, `sum_toptrader_…` | Exact if Binance-only, as Hyblock says |
| whale-retail-delta, trader-sentiment-gap, whale-position-dominance, true-retail-long-short | composites of the above [V: whale = top positions, retail = global accounts] | **Approximable** | WRD ≈ scaled (topPos long% − globalAcc long%); dominance ≈ topPos long% − topAcc long%; true-retail ≈ globalAcc (or a deflated version with an assumed 20% top share) | High for direction and trend; exact scaling unknown → regress against Hyblock |
| net-long-short, NLS delta, CLS, CLSD (+anchored) | price + OI + buy/sell volume (taker) [V] | **Approximable** | When ΔOI > 0, assign to longs if taker-buy dominates, else shorts; when ΔOI < 0, reduce the side indicated by flow; cumulate; reset for anchored | Moderate; model choice matters. Hyblock's own is also a model |
| liquidation-levels, -count, -size, cumulative-liq-level, CLLD, anchored liq-level count/size, liquidation-heatmap, liquidation-levels-trading-view | proprietary estimate; 25/50/100x high tier; size tiers [V] | **Approximable (low–moderate, unknown)** | Open Liq / gudtek-style ΔOI × leverage mix × MMR 0.5% + sweep + decay (K, M, AT for size tiers) | Cluster *locations* plausibly similar; sizes relative only; tiering uncertain |
| net-positions-heatmap-data, profiles-tool-data | OI delta by price, with decay (Mar 2026) [V]; volume profile + delta + OI + liqs | **Approximable** | Bin ΔOI and taker delta by price from K (or AT for exactness); exponential decay | Moderate–high (profile); moderate (positions) |
| market-order count/avg size/count ratio, buy-sell-trade-count-ratio, limit-order count/avg size/ratio | trade counts per side [V] | **Approximable** | AT: group fills into taker orders (same timestamp and side); maker fills = trades | Moderate (definitional mismatch risk) |
| bot-tracker | repeated same-size orders in a short window [V] | **Approximable** | AT: count repeated identical qty within N seconds | Low–moderate (thresholds unknown) |
| slippage | expected vs actual fill price [V] | **Approximable** | AT: per grouped taker order, VWAP − first price | Moderate |
| liquidation (realized), global-liquidation-count/size | exchange liquidation feeds | **Partial free** | CZ (daily full history; intraday capped at about 1,500–2,000 points); TD monthly samples; HL fills (other venue); 1m proxy from K + M | Daily/12h: good for regime. 1m: proxy only |
| bid-ask, bid-ask-ratio, -delta, -ratio-diff, bids/asks increase-decrease (perp, ≤5%) | order-book depth snapshots | **Approximable (Binance perp, 2023+)** | BD percentage bands | Good for ≤5% bands if sampling is adequate; single venue |
| combined-book, global book metrics, 10/20%/full depth, spot books, best-bid-ask, bids-ask-spread history, market-imbalance-index | multi-venue books | **Not reproducible** historically (except TD samples; bookTicker archive range unverified) | — | — |
| top-trader-average-leverage-used/-delta, top-trader-margin-used/-delta | undocumented source [V] | **Not reproducible** | — | — |
| squeeze-intensity, exchange-premium | undocumented | **Unknown → treat as not reproducible**; exchange-premium likely approximable as a cross-venue price spread from free klines [I] | — | — |
| bvol, dvol | Binance BVOL, Deribit DVOL index | **Likely free** [U] | Deribit public volatility-index history; Binance BVOL klines [U] | Exact if sources are confirmed |
| fear-and-greed-index | alternative.me index [U] | **Free** [U] | alternative.me API [U] | Exact |
| wbtc-mint-burn | on-chain events | **Free (with effort)** | Ethereum logs via a public explorer or Dune [U] | Exact |
| margin-lending-ratio, premium-p2p (OKX) | OKX statistics | **Not reproducible** historically (OKX stats endpoints keep short windows [U]) | — | — |
| twitter | social | **Not reproducible** | — | — |

### Inferences — what to re-validate once real Hyblock data arrives (two-week trial plan)
1. **Day 1:** call `/catalog` and `/dataAvailability` for every endpoint in use. Record history start per exchange and coin. This decides which backtests can be re-run on true data.
2. **CVD / volume delta:** correlate Binance-only kline CVD with Hyblock `volumeDelta` (single-exchange `binance_perp_stable`, then global). Expect about 1.0 for single venue; any lower figure shows the venue-mix effect.
3. **L/S ratios:** check that Hyblock's Binance global/top series equal the `metrics` columns. Then fit our WRD, dominance and true-retail formulas to Hyblock's values (linear regression, R²).
4. **NLS/CLS:** compare our ΔOI + taker-flow decomposition with Hyblock `netLongShort`/`anchoredCls`. Tune the allocation rule.
5. **Liquidation levels:** for sampled timestamps, pull `/liquidationLevels` (with `creationDate`/`openDuration`) and `/cumulativeLiqLevel`. Compute:
   - level-price match within ±0.25–1%;
   - rank correlation of sizes by bucket;
   - long/short total-delta correlation.
   Grid-search leverage mix, MMR, decay and size-tier thresholds to maximise agreement. **Re-run every liquidation-based strategy on the real series**, since this is the least faithful approximation.
6. **Realized liquidations:** compare Hyblock `liquidation` 1m with the 1m proxy and with Coinalyze recent-window data. Quantify the proxy's precision and recall for cascade events.
7. **Order book:** compare bookDepth-derived 1/2/5% ratios with Hyblock `bidAskRatio` (perp only, Binance only, then the default multi-venue). Strategies depending on spot or aggregated books cannot be pre-tested; flag them as "Hyblock-only".
8. **Order-count metrics, bot tracker, slippage:** check definitional agreement on 1–2 days of aggTrades.

### Gaps
- Metrics-file row granularity and bookDepth schema/frequency are unverified (no sample file downloaded).
- BVOL/DVOL, fear and greed, OKX statistics retention, and Bybit/OKX free trade archives were not checked in this session.
- The definitions of exchange-premium, squeeze intensity and market imbalance index are unknown, so they cannot be classified with confidence.
