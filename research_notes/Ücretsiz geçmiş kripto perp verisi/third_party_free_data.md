# Free third-party historical data for Binance USDT-M perp backtesting (aggregators, data platforms, on-chain, sentiment, macro, public datasets) — as of 2026-11-16

Conventions used in these notes:
- **[V]** = verified from the provider's own primary page (pricing page, API doc, official blog/doc) on 2026-11-16.
- **[U]** = unverified: from a secondary/third-party source (comparison blog, directory, competitor page) or only from search-result summaries; treat as a lead, not a fact.
- **REG** = free but requires registration / API key. **NOREG** = no registration.
- All URLs were accessed 2026-11-16 unless stated otherwise.

---

## 1. Derivatives aggregators: what the free tiers actually allow (especially historical liquidations and long open-interest history)

### Takeaway
Only two third-party sources give genuinely free, multi-year derivatives history useful for Binance USDT-M perps: **Coinalyze** (free API, REG; full history kept only at *daily* granularity, intraday kept only for the last 1500–2000 bars; covers OI, funding, predicted funding, liquidations, long/short ratio, OHLCV per symbol) and **Tardis.dev** (raw tick-level data including Binance liquidations `forceOrder` since 2020-01-07 and OI since 2020-05-12, but free **only for the first day of each month**, NOREG). CoinGlass, CoinDesk Data (CryptoCompare), Kaiko, Amberdata, Laevitas and Velo have **no usable free API history**; CryptoQuant's free Basic plan gives derivatives market data via API but only at daily resolution and (per its docs) only 30 days of lookback; CoinAPI gives a one-off $25 credit.

### Cited Findings

#### Coinalyze — the best free derivatives-history API (all facts [V] from the raw OpenAPI-embedded doc page)
- The doc states: "The API is free, if you use the API/data in public places: news articles, blog posts, charts etc. please be kind and cite the data source, add a do-follow link to Coinalyze website if possible." — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]
- Registration: API key obtained by "Sign In or Sign Up" on coinalyze.net; key passed in header or as URL query parameter `api_key`. — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V] (REG)
- Rate limit: "Rate limit, 40 API calls per minute per API Key. If you reach the rate limit you get a 429 HTTP response" (response includes a Retry-After header). — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]; the unofficial Python client also enforces 40 calls/min — [PyPI coinalyze](https://pypi.org/project/coinalyze/) [V]
- **History retention (key limit):** "We keep only between 1500 and 2000 datapoints for intraday timeframe/granularity(1 minute till 12 hours), the old data is deleted each day. For daily timeframe/granularity we do not delete the old data." — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]
- Endpoints present in the OpenAPI spec: `/exchanges`, `/future-markets`, `/spot-markets`, `/assets`, `/open-interest`, `/funding-rate`, `/predicted-funding-rate`, `/open-interest-history`, `/funding-rate-history`, `/predicted-funding-rate-history`, `/liquidation-history`, `/long-short-ratio-history`, `/ohlcv-history`. — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]
- Allowed `interval` enum on history endpoints: `1min, 5min, 15min, 30min, 1hour, 2hour, 4hour, 6hour, 12hour, daily`; `from`/`to` are UNIX seconds (inclusive); "All historical data are returned in ascending order." — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]
- `symbols` parameter: "comma separated, maximum 20 symbols, each symbol consume one API call"; optional `convert_to_usd` (true/false, default false) on OI/liquidation endpoints. — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]
- Fields: liquidation history returns "Longs liquidation volume" and "Shorts liquidation volume"; long/short ratio history returns "Longs %" and "Shorts %"; predicted funding history returns open/high/low/close of predicted funding within the interval; `/future-markets` exposes flags `is_perpetual`, `has_long_short_ratio_data`, `has_ohlcv_data`, `has_buy_sell_data`, and `oi_lq_vol_denominated_in` ("The asset the open interest, liquidation and volume is denominated in"). — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]
- Coinalyze's public site shows per-exchange Binance perp liquidation and long/short-ratio chart pages (e.g. `.../usdt/binance/long-short-ratio-chart/..._perp_glsra/`), indicating Binance USDT perps are covered per symbol. — [Coinalyze chart page example](https://coinalyze.net/api3/usdt/binance/long-short-ratio-chart/api3usdt_perp_glsra/) [U: inferred from URL structure in search results]

#### Tardis.dev — free first day of every month (raw tick data)
- "Data for the first day of each month is free for every exchange and data type", available "as CSV files and through the raw data replay API, without a Data API key"; "We don't provide samples for other dates." — [Tardis billing FAQ](https://docs.tardis.dev/faq/billing-and-subscriptions) [V] (NOREG)
- Free trial (REG): "A trial lasts one month and covers all exchanges for days 1–10 of the previous calendar month (UTC)"; includes CSV + replay API with "20 GB of data transfer for the whole trial"; "A trial needs no payment details and doesn't turn into a paid subscription"; one trial per account/user; "one Data API key, used from one IP address at a time." — [Tardis billing FAQ](https://docs.tardis.dev/faq/billing-and-subscriptions) [V]
- Academic subscriptions are paid (university email, CSV only, not available in China, Hong Kong or India); "No, we don't offer discounts." — [Tardis billing FAQ](https://docs.tardis.dev/faq/billing-and-subscriptions) [V]
- Binance USDS-M futures coverage: all instruments since 2019-11-17; `forceOrder` (liquidations) since 2020-01-07; `openInterest` since 2020-05-12 (REST snapshots "about every 6 seconds per instrument"); `derivative_ticker` open interest since 2020-05-13; `markPrice@1s` since 2020-02-13; `topLongShortAccountRatio` and other long/short ratio channels since 2020-10-28; `takerlongshortRatio` since 2021-12-01; `fundingInfo`/`insuranceBalance` since 2026-03-17; `premiumIndex` since 2026-04-11; `fundingRate` channel since 2026-10-16. — [Tardis Binance USDS-M futures details](https://docs.tardis.dev/historical-data-details/binance-futures) [V]
- Liquidation caveat: Binance's liquidation stream publishes "only the latest liquidation per symbol in each 1000ms window" — so Tardis liquidations are not every liquidation event. — [Tardis Binance futures details](https://docs.tardis.dev/historical-data-details/binance-futures) [V]
- Known quality issue: "Data collection before 2020-05-14 suffered some issues (missing data, latency spikes) during market volatility periods." — [Tardis Binance futures details](https://docs.tardis.dev/historical-data-details/binance-futures) [V]
- Normalized CSV types include trades, incremental_book_L2, book snapshots, quotes, book_ticker, derivative_ticker, liquidations, options_chain. — [Tardis data FAQ](https://docs.tardis.dev/faq/data) [V]

#### CoinGlass — no free API
- Pricing page lists no free API tier. Hobbyist $273/yr (~$22.75/mo, 80+ endpoints, 30 req/min, personal use); Startup $741/yr (130+ endpoints, 80 req/min, personal); Standard $2,956/yr (150+ endpoints, 300 req/min, commercial); Professional $6,856/yr (160+, 1200 req/min, commercial); Enterprise on request. Page mentions history ranges like "180 day", "360 day" and "All-time historical data" for daily intervals, but the per-tier mapping was not extractable. — [CoinGlass pricing](https://www.coinglass.com/pricing) [V]
- Interval restrictions on lower plans: many futures endpoints show "Hobbyist >=4h; Startup >=30m"; Standard and above have no interval limit. — [CoinGlass endpoint overview](https://docs.coinglass.com/reference/endpoint-overview) [V]

#### CryptoQuant — free Basic plan includes derivatives market data via API, daily only
- Basic plan is free; "API access: market data" with "10K API credits/mo"; "Low metric resolution (Daily)"; pricing page also says "3 years historic data". — [CryptoQuant pricing](https://cryptoquant.com/pricing) [V]
- **Conflict:** the official plans-and-limits doc says Basic = 10 requests/min, **30 days lookback**, Day resolution for market data, no on-chain data, Personal license; Advanced = Hour / 1 year; Professional = Minute market data + Day on-chain / 1 year; Premium = all windows / full history. — [CryptoQuant plans and limits](https://docs.cryptoquant.com/guides/plans-and-limits) [V]; contradicted on lookback by [CryptoQuant pricing](https://cryptoquant.com/pricing) [V] ("3 years historic data").
- Market-data endpoints available on all plans include `market-data/funding-rates`, `market-data/open-interest`, `market-data/liquidations`, `market-data/taker-buy-sell-stats`, OHLCV, Coinbase premium index, ETF data. — [CryptoQuant plans and limits](https://docs.cryptoquant.com/guides/plans-and-limits) [V]
- Example liquidation call in docs: `.../v1/eth/market-data/liquidations?window=day&from=20191001&exchange=deribit` (shows data exists back to at least 2019 for paid tiers). — [CryptoQuant ETH liquidations doc](https://docs.cryptoquant.com/api-reference/eth-market-data/liquidations) [U: from search snippet]

#### CoinDesk Data (formerly CryptoCompare) — free tier retired
- Official notice (2026-04-17): "we will be retiring our free API tier"; "As of May 21, 2026" accounts without an API subscription "will no longer have API access." — [CoinDesk Data blog](https://data.coindesk.com/blogs/changes-to-coindesk-data-indices-api-free-tier-access) [V]
- Paid plans are now reported as sales-only. — [CoinStats comparison](https://coinstats.app/blog/top-coindesk-api-alternatives-for-crypto-data/) [U]

#### CoinAPI — one-off free credit
- Pay As You Go plan lists "$25.00 Free Credits"; REST: if `limit` is used, "each 100 data points returned is counted as one request"; pricing starts at $5.26 per 1k credits for the first daily tier; "Try for free" leads to API-key creation (REG). Pricing page does not say which data types (funding, OI, liquidations) are reachable with free credits; FAQ mentions a "Free" plan not shown in the table (internal inconsistency). — [CoinAPI pricing](https://www.coinapi.io/products/market-data-api/pricing) [V]
- CoinAPI markets normalized historical funding and OI data and says one can start with a free developer key. — [CoinAPI blog: funding rates](https://www.coinapi.io/blog/historical-crypto-funding-rates-api-coinapi) [U]

#### Velo Data, Laevitas, Amberdata, Kaiko — no free API history found
- Velo docs describe liquidation totals "across all supported exchanges" and OI/funding charts (funding standardizable to 1h/8h/24h/1y), but no official pricing/free-tier page was found; a competitor claims Velo has a limited free tier with paid historical depth/API. — [Velo docs: market page](https://velodata.gitbook.io/velo-data/market-page) [V for coverage]; [Sharpe vs Velo](https://www.sharpe.ai/compare/sharpe-vs-velo) [U]
- Laevitas: free web tier "1 week historical, basic charting"; API in Enterprise at $500/month. — [NexusFi listing](https://nexusfi.com/d/data-providers/laevitas/) [U]; API requires enterprise subscription — [QuickNode guide](https://www.quicknode.com/pt/builders-guide/tools/laevitas-by-laevitas) [U]; contradicted by a claim of x402 pay-per-call (~$0.001) — [CoinStats](https://coinstats.app/blog/?p=21682) [U]
- Amberdata: "no API free tier, only a trial key on request"; Kaiko: "no public free tier; limited research accounts available on request"; one source reports Kaiko acquired Amberdata on 2026-06-02. — [CoinStats Amberdata alternatives](https://coinstats.app/blog/top-amberdata-api-alternatives-for-crypto-data/) [U]; [Spark comparison](https://www.spark.money/tools/crypto-data-api-comparison) [U]
- Coin Metrics and Amberdata document futures liquidation endpoints (paid). — [Coin Metrics liquidations](https://docs.coinmetrics.io/market-data/market-data-overview/liquidations/futures-liquidations) [U: snippet]; [Amberdata liquidations historical](https://docs.amberdata.io/reference/futures-liquidations-historical) [U: snippet]

#### BGeometrics (bitcoin-data.com) — tiny free API with BTC derivatives series
- Free API, "No registration needed — just call the API directly", base `https://bitcoin-data.com/v1/`; **10 requests/hour and 15/day**; "last 4 years of data"; includes funding rate, futures open interest, daily liquidations, Fear & Greed (BTC-level, mostly daily); `/csv` export per endpoint. — [BGeometrics free features](https://portal.bgeometrics.com/bguser/free-features.html) [V] (NOREG)

### Inferences
- **Coinalyze free history depth by interval** (derived from "1500–2000 datapoints"): 1min ≈ 1.0–1.4 days; 5min ≈ 5–7 days; 15min ≈ 16–21 days; 30min ≈ 31–42 days; 1hour ≈ 62–83 days; 2hour ≈ 125–167 days; 4hour ≈ 250–333 days; 6hour ≈ 375–500 days; 12hour ≈ 750–1000 days (~2.1–2.7 years); daily = all history Coinalyze holds. So for multi-year backtests the only free continuous liquidation / OI / long-short / funding history per Binance USDT-M symbol is **Coinalyze daily** (plus **12-hour bars for ~2–2.7 years**). Because old intraday data is deleted daily, the 12h/6h/4h windows are rolling — a one-time pull today is the only way to get them (this is a one-off download of existing history, not live collection).
- **Coinalyze call budget:** 40 calls/min ≈ 57,600 calls/day. With ~6 history endpoints × several hundred Binance perps (each symbol = 1 call), a full daily-history + 12h pull for all Binance USDT-M symbols is feasible in hours, provided a single call returns the full date range (max rows per response is not documented — see Gaps).
- **Coinalyze liquidations for Binance are probably undercounted**, because Binance's own stream only publishes the latest liquidation per symbol per 1000 ms (Tardis doc); any aggregator that builds liquidation totals from that stream inherits the same sampling. Treat liquidation volume as a relative/regime feature, not an exact USD amount.
- **Tardis first-day-of-month samples:** Jan 2020 – Nov 2026 gives ~83 free days of tick-level Binance USDT-M liquidations/trades/OI per month-start. Useful for calibrating slippage, liquidation-cascade microstructure and validating Coinalyze aggregates, but not for continuous backtests (and day-1 of a month is not a random sample of market states). The free trial adds days 1–10 of the previous calendar month (i.e. currently October 2026) with a 20 GB cap.
- **CryptoQuant Basic** is only useful as a cross-check (daily BTC/ETH-level funding/OI/liquidations, 30-day lookback per docs); it cannot provide long history for free.
- **No source found offers free, multi-year, intraday (≤1h) liquidation history for all Binance USDT-M symbols.** This gap is exactly what the planned Hyblock purchase (or a CoinGlass Standard plan) would fill.

### Gaps
- Coinalyze: start date of daily history per metric (OI/liquidation/long-short) and maximum rows returned per call are not stated in the doc; whether Coinalyze ever backfills/recomputes history is not documented; exact symbol list for Binance (requires calling `/future-markets` with a key). Long/short ratio definition (accounts vs positions, global vs top traders) is not stated in the doc.
- CoinGlass tier-to-history mapping ("180 day"/"360 day"/"All-time" for daily) could not be extracted reliably.
- CryptoQuant Basic lookback conflict (30 days in docs vs "3 years" on pricing page) unresolved; requires a test call.
- Velo free-tier history and API terms: no primary page found.
- CoinAPI: which derivatives datasets (funding/OI/liquidations) are accessible with the $25 credit was not confirmed.
- Tardis per-day CSV file sizes for Binance futures (relevant for 55 GB disk) not found; liquidation and derivative_ticker files should be small, trades/book files large — unverified.

---

## 2. On-chain and flow data with free history (CryptoQuant, Glassnode, Santiment, IntoTheBlock, DefiLlama, Dune, Artemis, BigQuery)

### Takeaway
Free on-chain history is mostly **daily, BTC/ETH-centric and partly delayed**: Glassnode free = web-only daily charts (no API); CryptoQuant free = no on-chain data at all (on-chain needs Professional; hourly exchange flows need Premium); Santiment free API = full history for "free" metrics but restricted metrics limited to 1–2 years and cut off for the last 30 days; BGeometrics = free BTC on-chain/exchange-flow/stablecoin series at 15 calls/day for the last 4 years. **DefiLlama** (no key) is the best free source for stablecoin supply, TVL, DEX/perp-DEX volume and OI history (daily). **BigQuery** public crypto datasets (1 TB queries/month free) and **Dune** (2,500 credits/month) allow raw on-chain computation but are heavy to use.

### Cited Findings
- **Glassnode:** free "Standard" tier is web Studio only — Basic metrics at 24-hour resolution, no downloads; the API is for Professional subscribers; Advanced (paid) gets a "Light API" limited to 14 days of history, `1d` resolution, "capped at 50 calls per day", no bulk endpoints. — [Glassnode API doc](https://docs.glassnode.com/basic-api/api) [V]; [Glassnode Studio pricing](https://studio.glassnode.com/pricing?billingCycle=yearly) [U: via search summary]
- **CryptoQuant:** on-chain data "requires Professional or above"; Professional gets on-chain at Day resolution with 1-year lookback; only Premium has "day, hour, block" windows and full history for BTC `exchange-flows`. — [CryptoQuant plans and limits](https://docs.cryptoquant.com/guides/plans-and-limits) [V]. Non-signed-up web users see overview charts "with seven days lag in day resolution"; signing up for the free plan removes the lag for daily overview charts; Basic cannot download chart CSVs. — [CryptoQuant pricing](https://cryptoquant.com/pricing) [V]
- **Santiment (SanAPI) Free plan:** 100 calls/min, 500/hour, **1,000/month**; free metrics have "Full access"; restricted metrics: 1 year of history with 30-day lag (Free and Pro), 2 years and no realtime restriction on Max. — [SanAPI plans](https://academy.santiment.net/products-and-plans/sanapi-plans/) [V]. The restrictions page says restricted metrics give "1 year old historical data without the last 30 days" but its overview says "the last 2 years of data with the last 30 days excluded" (internal conflict); free metrics have "entire historical data and realtime data available without any restrictions"; per-metric access is discoverable via GraphQL `getAccessRestrictions` (`restrictedFrom`/`restrictedTo` null = full access). — [Santiment data restrictions](https://academy.santiment.net/sanapi/historical-and-realtime-data-restrictions/) [V] (REG for key; keyless requests fall back to free tier — [Santiment fetching metrics](https://academy.santiment.net/sanapi/fetching-metrics) [U: snippet])
- Santiment has Binance-perp specific metrics `usdt_binance_open_interest` and `usdt_binance_open_value` — **Restricted Access**, minimum interval 5 minutes. — [Santiment Binance perpetual OI metric](https://academy.santiment.net/metrics/binance-derivatives/usdt-binance-perpetual-open-interest-value) [V]
- **BGeometrics:** free (NOREG) metrics include MVRV/Z-score, SOPR variants, NUPL, realized cap/price, HODL waves, miner metrics, exchange inflow/outflow/reserve/netflow, stablecoin supply, ETF holdings/flows, M2; 10 req/hour, 15/day, last 4 years. — [BGeometrics free features](https://portal.bgeometrics.com/bguser/free-features.html) [V]
- **DefiLlama free API ("Free API — no authentication required")**, base `https://api.llama.fi`: `/stablecoincharts/all` and `/stablecoincharts/{chain}` (historical total circulating), `/stablecoin/{asset}`, `/stablecoinprices`; `/v2/historicalChainTvl[/{chain}]`; `/protocol/{slug}`; `/overview/dexs[/{chain}]`, `/summary/dexs/{protocol}`; `/overview/fees[/{chain}]` (`dailyFees`, `dailyRevenue`, `dailyHoldersRevenue`); `/overview/open-interest` (perp/derivatives exchanges OI, with `totalDataChart`); options volume endpoints; token prices `/prices/historical/{ts}/{coins}`, `/chart/{coins}` (default 24h period), `/batchHistorical`. No rate-limit statement on the page. — [DefiLlama free endpoints list](https://api-docs.defillama.com/llms-free.txt) [V]
- **Dune:** Free plan 2,500 credits/month; billing page prices API export for Free at 20 credits/MB, but another official doc says API exports need a trial or paid plan and CSV export is Plus/Enterprise (conflict inside Dune's own docs). — [Dune API billing](https://docs.dune.com/api-reference/overview/billing) [U: via search summary]; [Dune pricing FAQs](https://docs.dune.com/learning/how-tos/pricing-faqs) [U: via search summary]; [Dune export data](https://docs.dune.com/learning/how-tos/export-data-out) [U: via search summary]
- **Google BigQuery public datasets:** "first 1 TB per month is free"; querying public datasets possible without enabling billing; datasets include `bigquery-public-data.crypto_bitcoin` and `bigquery-public-data.crypto_ethereum` (plus other chains added later). — [BigQuery public datasets](https://docs.cloud.google.com/bigquery/public-data) [U: via search summary, official domain]; [Google Cloud blog: 11 more blockchains](https://cloud.google.com/blog/products/data-analytics/data-for-11-more-blockchains-in-bigquery-public-datasets) [U]. Sandbox "10 GB storage, 1 TB query processing per month, 90-day table retention, no credit card" — [C# Corner tutorial](https://www.c-sharpcorner.com/article/google-cloud-web3-without-a-credit-card-query-ethereum-in-bigquery-sandbox) [U]
- **IntoTheBlock:** company post describes a single paid tier at $25/month with unlimited downloads; no free API found (post undated). — [IntoTheBlock pricing update](https://medium.com/intotheblock/updates-to-intotheblocks-pricing-structure-644cd19dfb5d) [U]
- **Artemis:** no information on a free API/historical tier was found.

### Inferences
- For Binance perp strategies, the realistic free on-chain/flow feature set is **daily, BTC/ETH-level (market-wide) regime features**: stablecoin total supply and per-chain supply (DefiLlama, full history, daily), BTC exchange netflow/reserve and MVRV/SOPR/NUPL (BGeometrics, 4 years, daily, 15 calls/day — enough for a one-time pull of ~15 series per day), DeFi TVL and perp-DEX OI (DefiLlama). None is available hourly for free.
- Santiment's 1,000 calls/month budget is enough for a one-time pull of a few dozen daily series; the 30-day cut-off is irrelevant for historical backtests but makes the free tier unusable for live signals.
- BigQuery/Dune can reconstruct exchange flows only with own address labels — high effort, and label quality determines results; not recommended as a first step.

### Gaps
- Exact list of Santiment FREE vs restricted metrics (needs a `getAccessRestrictions(plan: FREE)` call).
- DefiLlama free API rate limit and exact resolution of each series not stated on the page.
- Dune free-tier API export rules (official docs conflict); BigQuery sandbox exact limits not verified on Google's own sandbox page; data freshness of BigQuery crypto datasets not verified.
- Artemis and IntoTheBlock current (2026) free offers not found.
- CryptoQuant/Glassnode exchange-flow methodology (address clustering) and how far free daily web charts reach back were not verified.

---

## 3. Sentiment and macro series with free history (Fear & Greed, Google Trends, social volume, FRED, S&P 500 futures)

### Takeaway
**alternative.me Fear & Greed** (daily, full history via `limit=0`, NOREG, attribution required) and **FRED** (daily macro: VIX, dollar index, rates; free API key) are the reliable free sources. Google Trends has no generally available official API (closed alpha since July 2025) and the unofficial route is fragile. Free intraday S&P 500 futures data exists only through unofficial Yahoo Finance access (hourly ~730 days back, 1-minute only last ~30 days). Free social-volume history is limited to Santiment's free metrics (list unverified) and BGeometrics' BTC Fear & Greed.

### Cited Findings
- **Fear & Greed (alternative.me):** endpoint `https://api.alternative.me/fng/`; `limit` default 1, "use '0' for all available data"; `format` json or csv; `date_format` us/cn/kr/world; updated daily; components: Volatility 25%, Market Momentum/Volume 25%, Social Media 15%, Surveys 15% ("currently paused"), Dominance 10%, Trends 10%; Bitcoin only; Reddit sentiment "still not in the live index". Terms: "You must properly acknowledge the source of the data and prominently reference it accordingly"; "Commercial use is allowed as long as the attribution is given right next to the display of the data"; no impersonation/confusable services. — [alternative.me F&G](https://alternative.me/crypto/fear-and-greed-index/) [V] (NOREG)
- **Google Trends API:** official alpha announced 2025-07-24, access only for approved testers; rolling window of last 5 years (Google page) / "up to 1,800 days" (other coverage); day/week/month/year aggregation reported by third parties. — [Google Search Central blog: Trends API alpha](https://developers.google.cn/search/blog/2025/07/trends-api) [U: via search summary]; [Google Trends API early access](https://developers.google.cn/search/apis/trends?hl=en) [U]; "pytrends is dead" (unofficial library broken) — [DEV Community](https://dev.to/esteban_ortega/pytrends-is-dead-heres-how-to-get-google-trends-data-in-2026-1a18) [U]
- **FRED VIXCLS:** "CBOE Volatility Index: VIX", Daily, Close, source Cboe; copyrighted — "Copyrighted: Citation Required"; last updated 2026-11-16 08:37 CST, next release 2026-11-17. — [FRED VIXCLS](https://fred.stlouisfed.org/series/VIXCLS) [V]
- **FRED API limits:** 120 requests/minute per API key (multiple secondary sources; daily caps conflict: 6,000/day vs 1,000/day vs none); real-time/vintage (ALFRED) queries count against the same cap. — [apis.io FRED rate limits](https://apis.io/rate-limits/fred/fred-rate-limits/) [U]; [DEV FRED guide](https://dev.to/pickuma/fred-api-guide-using-federal-reserve-economic-data-in-your-python-projects-4e2m) [U] (REG: free API key)
- **Yahoo Finance via yfinance (unofficial):** "1m = max 7 days within last 30 days"; "60m, 1h = max 730 days"; "else up to 90m = max 60 days"; Yahoo does not publish rate limits; ES=F (S&P 500 e-mini continuous) not explicitly confirmed to follow the same limits. — [yfinance wiki (Ticker)](https://github-redirect.dependabot.com/ranaroussi/yfinance/wiki/Ticker) [U]; [yfinance issue on 730-day limit](https://github.com/ranaroussi/yfinance/issues/2451) [U]
- **Santiment social metrics:** "the default version can still receive late data for up to 12 hours after a bar closes" (relevant for point-in-time use). — [Santiment data restrictions](https://academy.santiment.net/sanapi/historical-and-realtime-data-restrictions/) [V]
- **BGeometrics** includes Fear & Greed among free series (daily, last 4 years). — [BGeometrics free features](https://portal.bgeometrics.com/bguser/free-features.html) [V]

### Inferences
- F&G is a computed composite with a changed methodology (surveys paused, Reddit excluded), so its statistical properties are not constant over time; use it as a coarse daily regime filter, lagged by one day to avoid look-ahead (the daily value is published once per day; exact publication time vs. the date stamp is not documented).
- FRED gives daily (end-of-day) macro only; for intraday macro alignment with 24/7 crypto, daily series must be forward-filled and lagged to the next crypto bar after US close. Suggested FRED series (IDs not verified in this session): DTWEXBGS (broad USD index), DGS2/DGS10 (Treasury yields), DFF (fed funds), SP500, NASDAQCOM, T10Y2Y; only VIXCLS was verified.
- Free intraday equity-futures history long enough for multi-year backtests was not found; hourly ES=F for ~2 years via Yahoo is the best free option and its terms of use are restrictive/unofficial.

### Gaps
- F&G history start date is not stated on the page (commonly cited as 2018-02-01 — unverified) and publication time-of-day not documented.
- FRED's own official API limit page was not fetched; per-series start dates for DTWEXBGS/DGS10 etc. not verified; FRED's SP500 series history length (licensing-limited) not verified.
- No free, verified social-volume history (e.g. LunarCrush, Santiment social_volume free status) was confirmed.
- Yahoo Finance terms of use for automated/backtest use not reviewed; ES=F behavior not tested.

---

## 4. Ready-made public datasets (Kaggle, Hugging Face, GitHub, academic archives) — coverage, provenance, trustworthiness

### Takeaway
Ready-made free datasets are thin and mostly **BTC-only or OHLCV-only**. The most relevant is a Kaggle set (author jesusgraterol) with Binance BTC funding rate, open interest, long/short ratio and taker buy/sell volume, built from the Binance API and updated quarterly (no license stated). Hugging Face offers Binance USDT perp OHLCV (rogerdehe/klines-binance) with some funding data but no OI/liquidations. **No free, multi-symbol historical liquidation archive was found**; liquidation archives that exist are paid (CryptoHFTData from 2025-06-28; Tardis outside free days) or forward-only recorders.

### Cited Findings
- **jesusgraterol/binance-futures-dataset-builder (GitHub → Kaggle):** builds `funding_rate.csv`, `open_interest.csv` (BTC and USDT OI), `long_short_ratio.csv`, `taker_buy_sell_volume.csv` "straight from Binance's API"; Kaggle files "updated quarterly"; intervals, start dates, endpoints and license are not stated. — [GitHub repo](https://github.com/jesusgraterol/binance-futures-dataset-builder) [V]
- The Kaggle open-interest file has 21,229 rows (mirrored listing). — [Baselight mirror of Kaggle OI dataset](https://baselight.app/u/kaggle/dataset/jesusgraterol_bitcoin_open_interest_binance_futures) [U]; funding-rate dataset mirror — [Baselight](https://baselight.app/u/kaggle/dataset/jesusgraterol_bitcoin_funding_rate_binance_futures) [U]
- **Hugging Face `rogerdehe/klines-binance`:** Parquet OHLCV for Binance USDT spot and perpetual futures, including e.g. `futures/8h/BTC_USDT_USDT-funding_rate.parquet` (funding where available); no OI or liquidations listed. Sibling sets exist for Bybit and OKX. — [HF klines-binance](https://huggingface.co/datasets/rogerdehe/klines-binance) [U: via search summary]; [HF klines-bybit](https://huggingface.co/datasets/rogerdehe/klines-bybit) [U]
- **Hugging Face `ResearchRL/diffquant-data`** explicitly lists "funding rates, open interest, liquidation data" as not included. — [HF diffquant-data README](https://huggingface.co/datasets/ResearchRL/diffquant-data/blob/main/README.md) [U: via search summary]
- **Liquidation archives:** CryptoHFTData sells Binance Futures liquidation data from 2025-06-28 as hourly Parquet (paid). — [CryptoHFTData liquidation dataset](https://www.cryptohftdata.com/datasets/crypto-liquidation-data) [U]. `hgnx/binance-liquidation-tracker` only records liquidations going forward via WebSocket (no history). — [GitHub hgnx tracker](https://www.github.com/hgnx/binance-liquidation-tracker) [U: via search summary]
- **defistream** (commercial API): Binance perp 5-minute OI snapshots and long/short ratios (`top_trader_count_ratio`, `top_trader_vol_ratio`, `long_short_count_ratio`, `taker_long_short_vol_ratio`), API key required, "Maximum 31 days per request". — [defistream Binance docs](https://defistream-app.pages.dev/docs/api-reference/binance) [U]
- Apify "actors" offering liquidation/OI scrapes exist (paid/usage-based, provenance unclear). — [Apify liquidation history actor](https://apify.com/grasstech/data-a1e6a81e.md) [U]

### Inferences
- Kaggle/HF third-party datasets are best treated as **convenience copies of exchange data**, not independent sources; provenance is a single individual's script, no license, quarterly updates, BTC-only — usable only after reconciling against exchange-published files (covered by other researchers). Because Binance's OI/long-short REST history endpoints are known to keep only a short recent window (unverified here), an accumulated third-party archive like jesusgraterol's could contain BTC OI history older than what the exchange API now returns — this is its main value.
- For liquidations, the only free multi-year options remain **aggregated** (Coinalyze daily per symbol; BGeometrics BTC daily) or **sampled tick days** (Tardis day-1). No free per-event, all-symbol history exists.

### Gaps
- Kaggle pages themselves were not opened (license, exact start dates, intervals unverified).
- No academic archive (e.g. university-hosted Binance futures OI/liquidation dataset) was found in searches.
- A Hub-wide search on Hugging Face for "open interest"/"liquidation" datasets was not exhaustively performed; additional small datasets may exist.

---

## 5. Point-in-time vs. revised/backfilled history; raw vs. calculated estimates

### Takeaway
**Raw, uncorrected:** Tardis (stores payloads "exactly as received", never corrected — but Binance's liquidation feed itself is sampled). **Mutable / backfilled:** Glassnode (explicit finalization windows, nightly backfills, retroactive corrections and new address labels; it now offers separate PIT metric variants), Santiment social data (late data up to 12h). **Calculated estimates:** Fear & Greed (composite with changing methodology), Coinalyze aggregates (liquidation volume, long/short %, predicted funding), all on-chain exchange-flow metrics (depend on address labeling), CoinGlass-style liquidation heatmaps. Revision policies for Coinalyze, CryptoQuant, Santiment (non-social), DefiLlama and BGeometrics are **undocumented**.

### Cited Findings
- Tardis: "Tardis stores and serves exchange payloads exactly as received, without modification or filtering"; "raw data is not corrected after the fact". — [Tardis data FAQ](https://docs.tardis.dev/faq/data) [V]
- Tardis `fundingRate` channel: "Each snapshot holds the latest 1000 settlements across all symbols"; "settlements that leave this window during a recording interruption are not recorded" (gaps possible). — [Tardis Binance futures details](https://docs.tardis.dev/historical-data-details/binance-futures) [V]
- Binance liquidation stream sampling (latest liquidation per symbol per 1000 ms) → every downstream liquidation series is a sample, not a census. — [Tardis Binance futures details](https://docs.tardis.dev/historical-data-details/binance-futures) [V]
- Glassnode: "The latest released datapoint can be subject to change"; Bitcoin: wait "2 hours after the initial release of a datapoint to ensure full convergence"; Ethereum final ~10 minutes after release; market data (futures, price) gaps "filled in a nightly backfill"; options: last 12 hours retroactively patched; order book: daily reconciliation at 06:30 UTC replaces the previous day; values can change later due to "retrospective corrections", refined methodologies or "additional address labels" (especially exchange-related metrics); "Point-in-Time order book metrics are available from 2026-06-15 for spot and 2026-07-16 for perpetuals". — [Glassnode data finalization](https://docs.glassnode.com/data/data-finalization) [V]
- Glassnode Studio has a PIT open-interest chart id `derivatives.FuturesOpenInterestPerpetualSumAllPit`. — [Glassnode Studio chart](https://studio.glassnode.com/charts/derivatives.FuturesOpenInterestPerpetualSumAllPit?a=BTC) [U: URL from search results]
- Santiment social metrics: "the default version can still receive late data for up to 12 hours after a bar closes"; the bar nearest a plan's cut-off may be provisional. — [Santiment data restrictions](https://academy.santiment.net/sanapi/historical-and-realtime-data-restrictions/) [V]
- Fear & Greed: composite of weighted components; surveys "currently paused"; Reddit sentiment "still not in the live index". — [alternative.me F&G](https://alternative.me/crypto/fear-and-greed-index/) [V]
- FRED supports real-time/vintage (ALFRED) queries, i.e. point-in-time vintages for revised macro series. — [apis.io FRED rate limits](https://apis.io/rate-limits/fred/fred-rate-limits/) [U]
- Coinalyze deletes intraday history older than 1500–2000 bars daily and keeps daily bars; it documents nothing about recomputation. — [Coinalyze API doc](https://api.coinalyze.net/v1/doc/) [V]

### Inferences
- For leak-free backtests: prefer raw exchange data (other researchers) and Tardis samples as ground truth; treat aggregator series (Coinalyze, CryptoQuant, Santiment, BGeometrics) as **as-of-download snapshots that may have been revised** — store the download date and, where possible, compare two pulls taken weeks apart to detect revisions.
- On-chain exchange-flow metrics from any provider should be assumed **non-point-in-time** (address labels added retroactively change history, as Glassnode states); use them only with generous lags and expect live performance to be worse than backtest.
- Apply a 1-bar (or 1-day) publication lag to all daily third-party series (F&G, FRED, BGeometrics, DefiLlama, Coinalyze daily) unless the publish timestamp is known.
- Macro series that get revised (rates rarely; VIX and market prices effectively never) are low-risk; if using revised macro data (e.g. M2), use FRED/ALFRED vintages.

### Gaps
- No published revision/backfill policy was found for Coinalyze, CryptoQuant, DefiLlama, BGeometrics, alternative.me or Santiment (non-social).
- Whether Coinalyze computes liquidations from exchange WebSocket streams or REST (and hence its sampling bias) is undocumented.
- Whether alternative.me ever restated historical F&G values is unknown.
