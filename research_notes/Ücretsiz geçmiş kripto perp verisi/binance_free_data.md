# Binance free historical data for USDT-M perpetual futures (catalogue as of 2026-11-16)

Method note: "verified" means checked by me on 2026-11-16 against a primary source: the live public S3 listing of data.binance.vision, live unauthenticated calls to `https://fapi.binance.com`, Binance developer docs, Binance support pages, or comments by Binance staff accounts (`btechops`, `2pd`, `darienhuang`, `alplabin`) in the official `binance/binance-public-data` GitHub repo. "Reported" means a user report in that repo that Binance has not confirmed. "Unverified" means a secondary source or my own inference. I downloaded no data files; I read only S3 listing metadata (key, size, LastModified) and REST responses. So I did not check CSV contents (headers, row counts) myself. Those come from the docs and from GitHub issues.

## data.binance.vision (Binance public data): every USDT-M futures dataset, earliest date, granularity, file layout and format changes

### Takeaway
data.binance.vision is free, needs no registration and can be enumerated completely through its public S3 XML listing. For USD-M it holds:
- trade klines, mark, index and premium-index klines, each in 15 intervals;
- monthly fundingRate files;
- daily 5-minute `metrics` (OI, long/short ratios, taker ratio);
- daily ~30-second `bookDepth`;
- aggTrades and trades.
`bookTicker` is frozen (2023-05-16 to 2024-03-30). USD-M `liquidationSnapshot` is removed. `BVOLIndex` and `EOHSummary` sit under `data/option/`, not under USD-M futures.

Most price series start in the archive on 2019-12-31 (daily) or 2020-01 (monthly), even though BTCUSDT started trading on 2019-09-08. The first ~4 months of BTC/ETH/BCH exist only through REST.

### Cited Findings
- **Directory structure (verified 2026-11-16 by S3 listing).**
  - `data/futures/um/daily/` contains: aggTrades, bookDepth, bookTicker, indexPriceKlines, klines, markPriceKlines, metrics, premiumIndexKlines, trades.
  - `data/futures/um/monthly/` contains: aggTrades, bookTicker, fundingRate, indexPriceKlines, klines, markPriceKlines, premiumIndexKlines, trades.
  - So `metrics` and `bookDepth` are daily-only, and `fundingRate` is monthly-only.
  - There is no `liquidationSnapshot`, `BVOLIndex` or `EOHSummary` under `um`. `data/option/daily/` holds only `BVOLIndex` and `EOHSummary`. — [S3 listing um/daily](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/); [S3 listing um/monthly](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/); [S3 listing option/daily](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/option/daily/)
- **Symbol directories per dataset (verified by S3 listing).** These include USDT, USDC and BUSD perps, quarterlies, TradFi perps and "SETTLED" variants:
  - monthly klines: 1080
  - daily klines: 1081
  - monthly markPriceKlines: 1068
  - monthly indexPriceKlines: 1006 (keyed by pair)
  - monthly premiumIndexKlines: 1010
  - monthly fundingRate: 1011
  - daily metrics: 1053
  - daily bookDepth: 1022
  - bookTicker: 315 — [S3 listing um/monthly/klines](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/)
- **Intervals (verified, BTCUSDT).** Trade, mark and premium klines exist in 15 intervals in both monthly and daily files: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1mo. The README says "`1mo` is used instead of `1M` to supprt non-case sensitive file systems." — [S3 listing BTCUSDT klines](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/BTCUSDT/); [README](https://github.com/binance/binance-public-data/blob/master/README.md)
- **Earliest dates and coverage (verified from S3 key names, 2026-11-16).** Paths, start dates and sizes per dataset:
  - **klines (trade OHLCV)**
    - Path: `um/monthly/klines/<SYM>/<iv>/<SYM>-<iv>-YYYY-MM.zip`, daily `…-YYYY-MM-DD.zip`.
    - Starts: monthly 2020-01; daily 2019-12-31 (BTCUSDT, ETHUSDT, BCHUSDT). Latest: monthly 2026-10, daily 2026-11-15.
    - BTCUSDT 1m: 82 monthly files, 153.7 MB; 2512 daily files.
  - **markPriceKlines**
    - Starts: monthly 2020-01; BTCUSDT daily 1m 2019-12-23.
    - BTCUSDT 1m: 82 monthly files, 90.5 MB.
  - **indexPriceKlines**
    - Starts: monthly 2020-01; BTCUSDT daily 1m 2019-12-23.
    - BTCUSDT 1m: 97.0 MB.
  - **premiumIndexKlines**
    - Starts: monthly 2020-01; BTCUSDT daily 1m 2019-12-24.
    - BTCUSDT 1m: 66.7 MB.
  - **fundingRate**
    - Monthly only, from 2020-01 (ADA, BCH, BTC, EOS, ETC…) to 2026-10.
    - All symbols together: 0.023 GiB.
  - **metrics**
    - Daily only. BTCUSDT starts 2020-09-01; 143 symbols start on 2021-12-01 (the general start); newer symbols start at listing.
    - 288 five-minute rows per day ([Issue #503](https://github.com/binance/binance-public-data/issues/503)).
    - BTCUSDT: 2267 files, 26.2 MB.
  - **bookDepth**
    - Daily only, from 2023-01-01 to 2026-11-15.
    - BTCUSDT: 1411 files, 666 MB. All symbols: 234.8 GiB.
  - **bookTicker**
    - Daily 2023-05-16 to 2024-03-30 for 283 of the symbol directories. Monthly 2023-05 to 2024-04 (the 2024-04 BTCUSDT file is 37.8 MB).
    - BTCUSDT daily: 52.6 GB. All symbols: about 1.03 TiB.
  - **aggTrades**
    - BTCUSDT: daily 2019-12-31 onward (42.4 GiB); monthly 2020-01 onward (41.8 GiB).
  - **trades**
    - BTCUSDT monthly 2019-09 to 2026-10: 66.0 GiB.
  - **liquidationSnapshot**
    - USD-M: none (prefix empty).
    - COIN-M BTCUSD_PERP: 2023-06-25 to 2024-10-14, 472 files.
  - **BVOLIndex (options)**
    - BTCBVOLUSDT and ETHBVOLUSDT, daily 2023-06-20 to 2026-11-15, about 0.5 GiB each.
  - **EOHSummary (options)**
    - 5 underlyings (BNBUSDT, BTCUSDT, DOGEUSDT, ETHUSDT, XRPUSDT).
    - BNBUSDT: 121 files, 2023-05-18 to 2023-10-23. I checked only BNBUSDT, and it looks discontinued.
  - Sources: [S3 listing BTCUSDT 1m monthly](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/klines/BTCUSDT/1m/); [S3 listing metrics BTCUSDT](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/metrics/BTCUSDT/); [S3 listing bookTicker BTCUSDT](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/bookTicker/BTCUSDT/)
- **Pre-2020 history is REST-only (verified).** REST klines for BTCUSDT start 2019-09-08 17:57 UTC, but the archive's first BTCUSDT 1m file is 2019-12-31 (daily) or 2020-01 (monthly). exchangeInfo onboardDate: ETHUSDT 2019-11-27 07:45, BCHUSDT 2019-12-19 08:55. REST funding starts 2019-09-10; archive funding starts 2020-01. — [klines (live)](https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1m&startTime=0&limit=2); [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **Kline columns (verified).** From `/fapi/v1/klines`: Open time, Open, High, Low, Close, Volume, Close time, Quote asset volume, Number of trades, Taker buy base asset volume, Taker buy quote asset volume, Ignore. aggTrades and trades columns are documented too. The README does not document markPrice, indexPrice, premiumIndex, fundingRate, metrics, bookTicker or bookDepth; issue #248, "README missing defintions of index, mark & premium klines", was closed. — [README](https://github.com/binance/binance-public-data/blob/master/README.md); [Issue #248](https://github.com/binance/binance-public-data/issues/248)
- **Header names in newer files (verified from a file sample in an issue).** Futures kline CSVs carry the header `open_time,open,high,low,close,volume,close_time,quote_volume,count,taker_buy_volume,taker_buy_quote_volume,ignore`. Spot kline CSVs carry none. Staff: "There is difference between spot and futures data, please handle them accordingly." — [Issue #283](https://github.com/binance/binance-public-data/issues/283)
- **Mark/index/premium columns (verified live through REST, same 12-column layout).** The volume fields are 0. Field 9 ("count") holds the number of underlying samples; for example, the BTCUSDT 1d index kline for 2019-12-23 has count 43316. — [indexPriceKlines (live)](https://fapi.binance.com/fapi/v1/indexPriceKlines?pair=BTCUSDT&interval=1d&startTime=0&limit=1)
- **metrics columns (verified).** create_time, symbol, sum_open_interest, sum_open_interest_value, count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio, count_long_short_ratio, sum_taker_long_short_vol_ratio. The first two ratios are named "count" and "sum", but they map to the account and position top-trader ratios; the exact mapping is undocumented ([Issue #513](https://github.com/binance/binance-public-data/issues/513)). In 2023-01, staff promised finer-granularity OI "likely in Q2 this year", and the 5-minute rows are what exists now. — [Issue #211](https://github.com/binance/binance-public-data/issues/211)
  - A ratio is left blank when its denominator is 0 in that 5-minute window. — [Issue #498 (staff btechops)](https://github.com/binance/binance-public-data/issues/498)
- **fundingRate archive columns (reported).** `calc_time`, `funding_interval_hours`, `last_funding_rate`. — [Issue #519](https://github.com/binance/binance-public-data/issues/519)
- **bookDepth columns and cadence (verified by staff).** Columns: `timestamp`, `percentage`, `depth`, `notional`.
  - The timestamp "is a UTC date-time string with second precision (YYYY-MM-DD HH:MM:SS), and snapshots are taken roughly every 30 seconds."
  - Levels are percentage distances from mid price, from -5% to +5%. "depth" is in coin terms and "notional" in notional terms.
  - Tick-level historical order book support ended in Nov 2024. — [Issue #381](https://github.com/binance/binance-public-data/issues/381); [Issue #447](https://github.com/binance/binance-public-data/issues/447); [Issue #437](https://github.com/binance/binance-public-data/issues/437)
  - A user reports the bands ±0.2, ±1, +2, +3 and ±5 and 2,880 snapshots per day. — [Issue #496](https://github.com/binance/binance-public-data/issues/496)
- **bookTicker and L2 discontinued (verified by staff, 2026-10-06).** "the order book (L2) historical data and its download script are no longer provided, and bookTicker history ends 2024-03-30 (USD-M) / 2024-10-14 (COIN-M). There is no public order book data before 2023-05." — [Issue #371](https://github.com/binance/binance-public-data/issues/371)
- **Publication timing and checksums (verified).**
  - README: "new `daily` data becoming available the next day and new `monthly` data at the first monday of the month."
  - "Each zip file has a `.CHECKSUM` file", which you check with `sha256sum -c <file>.zip.CHECKSUM`.
  - "Archived files may be updated at a later date as a result of recently discovered issues." — [README](https://github.com/binance/binance-public-data/blob/master/README.md)
  - S3 LastModified shows actual practice. BTCUSDT daily 1m files land the next day between about 08:00 and 13:30 UTC. Recent monthly files land on about the 2nd of the following month (2026-07 on 2026-08-02, 2026-08 on 2026-09-02, 2026-09 on 2026-10-02), not on the first Monday. — [S3 listing BTCUSDT 1m daily](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/klines/BTCUSDT/1m/BTCUSDT-1m-2026-10)
  - Checksum counts equal zip counts in every dataset except two: MATICUSDT metrics (1039 checksums, 1038 zips) and BTCUSDT monthly aggTrades (83 checksums, 82 zips), each with one orphan checksum. — [S3 listing metrics MATICUSDT](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/metrics/MATICUSDT/)
- **Bulk enumeration method (verified).**
  - The bucket `data.binance.vision` answers anonymous S3 ListObjects (v1) at `https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=<path>/`.
  - Each page holds up to 1000 entries. Paginate with `marker=<NextMarker or last Key>`. Each `<Contents>` entry gives Key, LastModified, ETag and Size, so dataset sizes can be computed without downloading.
  - Files download from `https://data.binance.vision/<Key>`. No key or registration is needed.
  - Parser gotcha I hit: objects written since about 2025-02-19 include `<ChecksumAlgorithm>CRC64NVME</ChecksumAlgorithm><ChecksumType>FULL_OBJECT</ChecksumType>` between ETag and Size. A strict regex silently skips those objects. — [S3 listing BVOL example](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/option/daily/BVOLIndex/BTCBVOLUSDT/&marker=data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-2025-02-18.zip.CHECKSUM&max-keys=3)
  - Users have asked for an official per-symbol date-range API (open since 2023-11); a staff member asked a clarifying question but offered none. — [Issue #289](https://github.com/binance/binance-public-data/issues/289)
  - The repo has helper scripts in `python/` and `shell/`, and `shell/fetch-all-trading-pairs.sh` lists currently trading symbols only. — [README](https://github.com/binance/binance-public-data/blob/master/README.md)
- **Format changes over time.**
  - **Header rows (verified, staff).** Old futures files have no header; newer ones do. Because of backfills, older files can have a header while later ones do not: BTCUSDT 1m 2022-04 has one, 2022-05 does not. Staff: "For adding header to all files may not be possible." — [Issue #246](https://github.com/binance/binance-public-data/issues/246)
  - **aggTrades header (reported; staff acknowledged).** UM aggTrades gained a header from 2022-08-11. Staff said they would add titles to existing files, then in 2023-02: "For new generated data, header is already added." — [Issue #177](https://github.com/binance/binance-public-data/issues/177)
  - **Microseconds are Spot-only (verified).** README: "The timestamp for SPOT Data from January 1st 2025 onwards will be in microseconds." There is no such note for futures, whose files and REST stay in ms. — [README](https://github.com/binance/binance-public-data/blob/master/README.md)
  - freqtrade's loader detects a header by testing whether the first byte is a digit, and divides any timestamp above 1e13 by 1000 to handle microseconds. — [freqtrade binance_public_data.py](https://github.com/freqtrade/freqtrade/blob/develop/freqtrade/exchange/binance_public_data.py)
  - **metrics timestamp convention (reported, partly confirmed).** A user reports that on 2026-06-25 UM metrics switched from end-of-period labels (00:05…00:00) to start-of-period labels (00:00…23:55). As a result, both the 2026-06-24 and 2026-06-25 files contain a row labeled 2026-06-25 00:00:00. — [Issue #491](https://github.com/binance/binance-public-data/issues/491)
    - Staff, about regenerated 2026-07-09 files: "each timestamp is the start of its 5-minute window." — [Issue #498](https://github.com/binance/binance-public-data/issues/498)
  - **README change log (verified).** It lists `updates/2022-08-08_kline_updates.zip` ("Fixed inconsistent data") and `2022-04-21_aggregate_trade_updates.zip`. — [README](https://github.com/binance/binance-public-data/blob/master/README.md)

### Inferences
- **Parsing.** A robust loader must detect header presence per file, coerce timestamps to ms UTC (guard against values above 1e13), and for metrics, record which labeling convention applies before and after 2026-06-25.
- **2019 start.** For BTC/ETH/BCH, fill 2019-09-08 to 2019-12-30 from REST, or start the research window at 2020-01-01.
- **Universe.** The 1080+ symbol directories already include delisted contracts. That makes data.binance.vision the practical survivorship-free universe source (see the metadata section).

### Gaps
- I did not open any ZIP. So I could not verify, file by file, which date header rows begin in each dataset, the exact column names of fundingRate and bookTicker files, or whether mark/index/premium files carry headers.
- The exact first date of the USD-M liquidationSnapshot archive could not be recovered, because it is deleted.

## REST API (fapi.binance.com): history depth, weights and rate limits of the free public endpoints

### Takeaway
Every market-data endpoint below needs no API key. Price-type klines (trade, continuous, mark, index, premium) and funding history reach back to listing. The five `futures/data` statistics endpoints (open interest, the three long/short ratios, taker buy/sell) return only the last 30 days. So the only free history for those statistics is the daily `metrics` files on data.binance.vision. One surprise: `futures/data/basis` is documented as "latest 30 days", but in practice it serves 5m data back to 2019-12/2020-01.

### Cited Findings
- **Global limits (verified live).** `GET /fapi/v1/exchangeInfo` returns `rateLimits` of REQUEST_WEIGHT 2400 per minute, ORDERS 1200 per minute and ORDERS 300 per 10 seconds. Its `timezone` is `"UTC"`. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **Limit behaviour (verified).** Limits are counted per IP, not per API key. Each response carries an `X-MBX-USED-WEIGHT-1m` header. HTTP 429 means you must back off. HTTP 418 is an automatic IP ban that "scales in duration" from 2 minutes to 3 days. Security type NONE needs no key; MARKET_DATA needs a key only; USER_DATA and TRADE need a key plus a signature. "All time and timestamp related fields are in milliseconds." — [General info](https://developers.binance.com/docs/derivatives/usds-margined-futures/general-info)
- **Kline family (verified).** This covers `GET /fapi/v1/klines` (symbol), `/fapi/v1/continuousKlines` (pair + contractType), `/fapi/v1/markPriceKlines` (symbol), `/fapi/v1/indexPriceKlines` (pair) and `/fapi/v1/premiumIndexKlines` (symbol).
  - `limit` defaults to 500, maximum 1500.
  - Weight by limit: 1 for [1,100), 2 for [100,500), 5 for [500,1000], 10 above 1000. — [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)
  - I confirmed this live: the `x-mbx-used-weight-1m` header rose by about 2, 5 and 10 for limits 499, 1000 and 1500.
  - Since 2021-01-04, kline weights depend on LIMIT. `continuousKlines` was added on 2020-12-08. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **Kline history reaches back to listing (verified live).**
  - `klines?symbol=BTCUSDT&interval=1m&startTime=0` returns its first candle at open time 1567965420000 (2019-09-08 17:57 UTC), price 10000 and volume 0.001.
  - Mark and index price klines for BTCUSDT start at 1577059200000 (2019-12-23 00:00 UTC). Premium index klines start at 1577145600000 (2019-12-24).
  - `continuousKlines` (PERPETUAL) starts on 2019-09-08. — [klines (live)](https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1m&startTime=0&limit=2)
- **REST serves delisted symbols too (verified live).**
  - SRMUSDT is no longer in exchangeInfo, but its daily klines start 2020-09-05. Its last candle (2024-05-28) is a flat zero-volume bar.
  - FTMUSDT has status SETTLING (deliveryDate 2025-01-06 09:00 UTC). It still returns history from 2020-09-24 and keeps printing flat zero-volume candles up to the present (2026-11-15, price 0.7702, volume 0).
  - So REST can backfill delisted contracts. But its output includes post-delisting filler bars that must be cut at the delisting time. — [klines FTMUSDT (live)](https://fapi.binance.com/fapi/v1/klines?symbol=FTMUSDT&interval=1d&limit=2)
- **Staff explanation of filler bars (verified).** On delisted contracts, "The price is inherited from last valid trade", with a trade count of 0. — [Issue #201 (Binance staff 2pd)](https://github.com/binance/binance-public-data/issues/201)
- **`GET /fapi/v1/fundingRate` (verified).**
  - `limit` defaults to 100, maximum 1000. It shares a 500 requests per 5 minutes per IP budget with `/fapi/v1/fundingInfo`. Results are ascending.
  - Without startTime/endTime it returns the most recent 200 records. In my test, `startTime=0` was treated as "not sent".
  - `rateType` (Regular or Special) was added on 2026-07-23. `markPrice` was added on 2023-11-01. — [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics); [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **Funding history depth (verified live).** BTCUSDT funding history starts at fundingTime 1568102400000 (2019-09-10 08:00 UTC, rate 0.0001). Old records have `markPrice: ""`. Recent `fundingTime` values carry millisecond offsets, such as 1794816000001 and 1794844800004. Round them to the funding slot before joining with klines. — [fundingRate (live)](https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&startTime=1567296000000&limit=3)
- **The five statistics endpoints: 30 days only (verified).**
  - Endpoints: `/futures/data/openInterestHist`, `/topLongShortAccountRatio`, `/topLongShortPositionRatio`, `/globalLongShortAccountRatio` and `/takerlongshortRatio`.
  - Periods: 5m, 15m, 30m, 1h, 2h, 4h, 6h, 12h, 1d. `limit` 30 by default, maximum 500. Documented IP weight is 0, but there is a separate 1000 requests per 5 minutes per IP limit.
  - The docs say "latest 1 month" (OI) or "latest 30 days". — [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)
  - The 1000 per 5 minutes limit was set on 2023-10-19. The endpoints were added 2020-03-30, and takerlongshortRatio on 2020-04-09. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
  - Live check: a `startTime` 40 or 60 days back returns `{"code":-1130,"msg":"parameter 'startTime' is invalid."}` on all five endpoints. `period=1d&limit=500` returns only 31 rows (2026-10-16/17 to 2026-11-15/16). — [openInterestHist (live)](https://fapi.binance.com/futures/data/openInterestHist?symbol=BTCUSDT&period=1d&limit=500)
  - `openInterestHist` gained a `CMCCirculatingSupply` field on 2025-07-02. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **`/futures/data/basis` (verified live; contradicts the docs).** The docs say weight 0, limit 30 by default and 500 maximum, and "Only the data of the latest 30 days is available". — [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)
  - Live, with both startTime and endTime set (startTime alone returns -1102 "Mandatory parameter 'endtime'"), it returned 5m BTCUSDT PERPETUAL rows for 2020-01-01, 2021-01-01 and 2023-01-01, 289 rows per day.
  - ETHUSDT daily rows start on 2019-12-23.
  - Fields: `indexPrice`, `futuresPrice`, `basis`, `basisRate`, `annualizedBasisRate` (empty for perps). The endpoint was added on 2023-11-01. — [basis (live)](https://fapi.binance.com/futures/data/basis?pair=BTCUSDT&contractType=PERPETUAL&period=5m&startTime=1577836800000&endTime=1577923200000&limit=500); [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **`GET /fapi/v1/premiumIndex` (verified).** Snapshot only: markPrice, indexPrice, estimatedSettlePrice, lastFundingRate, interestRate, nextFundingTime. Weight 1 with a symbol, 10 without. It has no history; for history use premiumIndexKlines or markPriceKlines. — [premiumIndex (live)](https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT); [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)
- **`GET /fapi/v1/fundingInfo` (verified).** Weight 0. It holds current settings only: adjustedFundingRateCap, adjustedFundingRateFloor, fundingIntervalHours, disclaimer, updateTime. On 2026-11-16 it returned 824 rows: fundingIntervalHours 4 for 466 symbols, 8 for 355, 1 for 3. Added 2023-09-25. — [fundingInfo (live)](https://fapi.binance.com/fapi/v1/fundingInfo); [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **Trade-level endpoints (verified; for completeness, not needed).**
  - `aggTrades`: weight 20. Since 2024-10-17 its history is limited to one year. The current docs say only "the past 48 hours" can be queried, a lookback extended from 24 to 48 hours effective 2026-08-13.
  - `historicalTrades`: needs an API key (MARKET_DATA). Weight is 200 since 2026-07-29. Only the last month is available since 2026-03-19. — [Change log](https://developers.binance.com/docs/derivatives/change-log); [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)

### Inferences
- **REST download speed.** At 2400 weight per minute and weight 10 per 1500-candle request, one IP can pull about 240 requests, or 360,000 1m candles, per minute. One symbol-year of 1m bars is 525,600 candles, about 1.5 minutes. REST is a workable fallback for repairing gaps in the archive files, but bulk history should come from data.binance.vision.
- **Statistics endpoints.** For OI, long/short ratios and taker volume, the only free history at 5m is the `metrics` daily archive. REST can only top up the last 30 days.
- **Basis endpoint.** It is an extra free check on mark/index alignment at 5m, but its depth beyond 30 days is undocumented. Treat it as "works now, may break".

### Gaps
- I did not test whether `continuousKlines` with intervals other than 1d, or `indexPriceKlines` for delisted pairs, go back as far as the trade klines.
- I could not confirm whether the 1000 per 5 minutes statistics limit and the 500 per 5 minutes funding limit also count toward the 2400 weight budget. The docs list weight 0 for most of them.

## Symbol metadata for a survivorship-free universe and realistic simulation (exchangeInfo, delisted symbols, brackets, funding intervals, fees)

### Takeaway
`exchangeInfo` gives filters, onboardDate and status, but only for live and recently settled contracts. Fully delisted older contracts disappear from it, so the full universe must come from the data.binance.vision directory listing. Leverage brackets are free in two ways: a signed endpoint that needs a free API key, and an unofficial unsigned public endpoint. Both give only the current snapshot; there is no bracket-change history. Per-settlement funding intervals can be reconstructed from the fundingRate archives (`funding_interval_hours` column) or from REST timestamp spacing. VIP 0 fees are 0.02% maker and 0.05% taker, with a 10% BNB discount.

### Cited Findings
- **Universe on 2026-11-16 (verified live).** exchangeInfo returned 946 symbols. By contract type, status and quote asset:
  - PERPETUAL/TRADING/USDT: 522
  - TRADIFI_PERPETUAL/TRADING/USDT: 236
  - PERPETUAL/SETTLING/USDT: 136
  - PERPETUAL/TRADING/USDC: 40
  - Smaller groups: USD1 perps 2, perps quoted in `U` 2, BTC-quoted 1, quarterlies 4, PENDING_TRADING 1, TRADIFI_PERPETUAL/USD1 1.
  - `underlyingType`: COIN 705, EQUITY 199, HK_EQUITY 15, COMMODITY 8, KR_EQUITY 8, PREMARKET 5, INDEX 3, CN_EQUITY 2, FX 1. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **Fields per symbol (verified live).**
  - Identity and status: `symbol`, `pair`, `contractType`, `deliveryDate`, `onboardDate`, `status`.
  - Margin: `maintMarginPercent`, `requiredMarginPercent`.
  - Assets and precision: `baseAsset`, `quoteAsset`, `marginAsset`, `pricePrecision`, `quantityPrecision`.
  - Classification: `underlyingType`, `underlyingSubType`.
  - Order protection: `triggerProtect`, `liquidationFee`, `marketTakeBound`, `maxMoveOrderLimit`.
  - Also `permissionSets`.
  - Filter types on every symbol: PRICE_FILTER (tickSize), LOT_SIZE (stepSize, minQty, maxQty), MARKET_LOT_SIZE, MAX_NUM_ORDERS, MIN_NOTIONAL (notional), PERCENT_PRICE (multiplierUp/Down) and POSITION_RISK_CONTROL. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **BTCUSDT example (verified live).** onboardDate 1567965300000 (2019-09-08 17:55 UTC). deliveryDate 4133404800000 (the perpetual placeholder in 2100). tickSize 0.10, stepSize 0.001, minQty 0.001, LOT maxQty 1000, MARKET maxQty 120, MIN_NOTIONAL 50, PERCENT_PRICE 0.97–1.03, liquidationFee 0.012500, marketTakeBound 0.03. Docs warn not to use pricePrecision or quantityPrecision as tickSize or stepSize. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo); [Market data REST docs](https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics)
- **Field history (verified).** `onboardDate`, `deliveryDate`, `pair` and `contractType` were added 2020-12-08. `liquidationFee` and `marketTakeBound` were added 2021-07-06. The MAX_NUM_ALGO_ORDERS filter was removed 2025-12-29. Chinese-character symbols are supported since 2025-10-09 and symbol parameters must be URL-encoded. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **Live examples of Chinese symbols (verified).** `币安人生USDT`, `龙虾USDT`, `哈基米USDT`. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **Delisted and settled symbols (verified live).**
  - Recently delisted perps stay in exchangeInfo with status SETTLING. Their `deliveryDate` equals the settlement time. Examples: FTMUSDT 2025-01-06 09:00, WAVESUSDT 2024-06-11 09:00, MKRUSDT 2025-09-08 09:00, ICXUSDT and STORJUSDT 2026-08-26 09:00, LRCUSDT 2026-03-24 09:00.
  - Older delisted contracts, such as SRMUSDT, are absent from exchangeInfo but still answer kline and funding REST queries. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **onboardDate can be wrong (verified).** A user reported it wrong for "many perpetual futures", including ETHUSDT and DOGEUSDT. Binance staff replied on 2026-05-28: "we've made some updates for a number of symbols' onboardDate." — [Issue #427](https://github.com/binance/binance-public-data/issues/427)
- **No official per-symbol availability API (verified).** In issue #289 (open since 2023-11), users ask for an API that lists available date ranges per symbol. Binance offered none; scraping the bucket listing is the workaround. — [Issue #289](https://github.com/binance/binance-public-data/issues/289)
- **Signed leverage brackets (verified).** `GET /fapi/v1/leverageBracket` is USER_DATA: signed, with an API key in `X-MBX-APIKEY`, IP weight 1. Fields: bracket, initialLeverage, notionalCap, notionalFloor, maintMarginRatio, cum, and the user-specific `notionalCoef`. — [Notional and Leverage Brackets](https://developers.binance.com/docs/derivatives/usds-margined-futures/account/rest-api/Notional-and-Leverage-Brackets)
  - An unsigned call returns `{"code":-2014,"msg":"API-key format invalid."}` (verified live). It became signed on 2020-05-06. `notionalCoef` was added 2023-07-18. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **Unsigned public bracket endpoint (verified live, but undocumented).** `POST https://www.binance.com/bapi/futures/v1/friendly/future/common/brackets` with body `{}` returns brackets for 1083 symbols without authentication.
  - Fields: bracketSeq, bracketNotionalFloor, bracketNotionalCap, bracketMaintenanceMarginRate, cumFastMaintenanceAmount, minOpenPosLeverage, maxOpenPosLeverage, plus a per-symbol `updateTime` and `notionalLimit`.
  - BTCUSDT has 12 brackets. Bracket 1 covers 0–300,000 USDT notional at MMR 0.004 and 101–150x. Bracket 12 covers 1.2B–1.8B at MMR 0.5 and 1x. updateTime is 2025-08-19 06:36 UTC.
  - This is a website backend endpoint, not part of the documented API, so it can change without notice. — [bapi brackets (live)](https://www.binance.com/bapi/futures/v1/friendly/future/common/brackets)
- **Max leverage rule (verified).** On 2026-10-09 the fixed 125x cap on `POST /fapi/v1/leverage` was removed. Max leverage now equals bracket 1's `initialLeverage`. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **Funding interval switching (verified).** Announced 2025-04-25, effective 2025-05-02 08:00 UTC: when a USDⓈ-M perp's previous settlement hits the funding cap or floor, settlement switches from every 8h or 4h to every 1h, within about 15 minutes.
  - It "will not be reverted" automatically; any reversion gets a separate announcement.
  - "No announcement will be made" for each automatic switch. Current settings are on the website and in `GET /fapi/v1/fundingInfo`. — [Binance announcement 2025-04-25](https://www.binance.com/en/support/announcement/3243c81a35bd4f0c86a37315c3dc96cc)
- **Per-settlement interval in the archives (reported).** The monthly fundingRate archives carry `calc_time`, `funding_interval_hours` and `last_funding_rate` columns. These are the column names quoted by a user. Whether `funding_interval_hours` refers to the interval ending or starting at that settlement is undocumented, and that question is still open with Binance. — [Issue #519](https://github.com/binance/binance-public-data/issues/519)
- **Fees (verified).** USDⓈ-M regular user (VIP 0): maker 0.02%, taker 0.05%. Paying fees in BNB gives a 10% discount, but only if enough BNB sits in the USDⓈ-M Futures wallet; otherwise USDT is charged with no discount. The page was updated 2026-05-01 11:51. — [Binance FAQ 360033544231](https://www.binance.com/en/support/faq/360033544231)

### Inferences
- **Universe build.** Survivorship-free universe = union of (a) every symbol directory under `data/futures/um/monthly/klines/` and `daily/klines/`, and (b) exchangeInfo, including SETTLING. Delisting time = exchangeInfo `deliveryDate` for SETTLING symbols. For older ones, use the last bar with non-zero volume or trades, because flat filler bars continue after delisting.
- **Bracket and MMR history.** There is no free historical source. A backtest must apply today's brackets to the past (an approximation), or archive the bapi snapshot periodically from now on. That would be file-based and cheap, but the user said no live collection.
- **Funding interval history.** Use `funding_interval_hours` from the archive, or the spacing of consecutive fundingTime values. Do not use current fundingInfo, which only reflects today.
- **TradFi perps.** 236 TRADIFI_PERPETUAL contracts (equities, commodities, FX, indices) now trade in the same USDT-M venue. An "all tradable symbols" universe needs an explicit include/exclude rule on `underlyingType`.

### Gaps
- No primary source found for historical VIP 0 fee changes. A backtest over 2019–2026 using a constant 0.02%/0.05% is an assumption.
- No historical archive of exchangeInfo filters (tickSize, minQty, MIN_NOTIONAL changes over time) from Binance.
- The bapi bracket endpoint's request limits are unknown.

## Liquidations: is any free historical liquidation data available from Binance today?

### Takeaway
No. For USDT-M there is no free historical liquidation data from Binance today:
- The `liquidationSnapshot` archive for USD-M was removed. It had stopped after 2024-03-31.
- The public `allForceOrders` endpoint was retired in 2021.
- `forceOrders` returns only your own account's liquidations, for 90 days.
- The `forceOrder` WebSocket stream is live-only and throttled to one (the largest) liquidation per symbol per second.
Liquidation history will have to come from Hyblock.

### Cited Findings
- **Archive prefix is empty (verified live).** On 2026-11-16, an S3 listing of `data/futures/um/daily/liquidationSnapshot/` returned zero keys. `um/daily/` lists only aggTrades, bookDepth, bookTicker, indexPriceKlines, klines, markPriceKlines, metrics, premiumIndexKlines and trades. The COIN-M prefix `data/futures/cm/daily/liquidationSnapshot/` still exists; its first AAVEUSD_PERP file is dated 2023-06-25. — [S3 listing um/daily](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/); [S3 listing cm liquidationSnapshot](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/cm/daily/liquidationSnapshot/&max-keys=5)
- **History of the removal (verified, staff comments).**
  - Issue #337, opened 2024-06-14: USDT-M liquidationSnapshot had "no new data after 2024-03-31".
  - Binance staff (btechops) on 2026-10-06: "liquidationSnapshot is no longer provided on data.binance.vision. USD-M data has been removed, and the last COIN-M file is 2024-10-14." — [Issue #337](https://github.com/binance/binance-public-data/issues/337)
  - Staff earlier, 2024-10-15: "this data is no longer provided". — [Issue #361](https://github.com/binance/binance-public-data/issues/361)
  - A user reported in May 2025 that the USD-M files had been "entirely removed from both the data listing, server and binance api docs". — [Issue #420](https://github.com/binance/binance-public-data/issues/420)
  - A user also asked "why is each row double?" in the old files. — [Issue #337](https://github.com/binance/binance-public-data/issues/337)
- **REST timeline (verified).**
  - 2019-11-29: `GET /fapi/v1/allForceOrders` and the `<symbol>@forceOrder` / `!forceOrder@arr` streams were added.
  - 2021-02-22: allForceOrders was limited to the last 7 days.
  - 2021-04-27: allForceOrders was retired, and the streams became snapshots pushed at most once per second.
  - 2020-08-12: `GET /fapi/v1/forceOrders` (the user's own liquidations) was added.
  - 2026-04-06: forceOrders data was limited to the past 90 days.
  - 2026-04-10: forceOrder streams now push the "largest" liquidation order within 1000ms. — [Change log](https://developers.binance.com/docs/derivatives/change-log)
- **forceOrders needs a key (verified live).** An unsigned `GET /fapi/v1/forceOrders` returns `-2014 API-key format invalid`. `/fapi/v1/allForceOrders` returns an HTML 404 page. — [forceOrders (live)](https://fapi.binance.com/fapi/v1/forceOrders?symbol=BTCUSDT&limit=1)
- **Geo-blocking (reported).** A user reported HTTP 451 geo-blocking on `/fapi/v1/forceOrders` from some regions in 2025. — [Issue #420](https://github.com/binance/binance-public-data/issues/420)
- **Undercounting (unverified).** Secondary reporting says Binance's one-per-second liquidation feed underreports liquidation volume. — [Binance Square post (secondary)](https://www.binance.com/en/square/post/13012321807425)

### Inferences
- **Proxies.** Without a liquidation feed, possible proxies from free Binance data are: OI drops in the 5m `metrics` (a sudden fall in sum_open_interest alongside a price move); taker buy/sell imbalance in kline columns 10–11 and in `metrics`; and wick or volume spikes in 1m klines. All are indirect. Liquidation-specific research should wait for Hyblock.

### Gaps
- I could not find out whether the old USD-M liquidationSnapshot files (roughly 2023-06 to 2024-03-31) survive anywhere official. They do not, according to staff.
- I could not establish the exact start date of USD-M liquidationSnapshot coverage. The COIN-M files start 2023-06-25, which suggests a similar start, but that is unverified for USD-M.

## Disk size: 1m klines for all USDT-M perps (current and delisted), plus metrics, funding and mark/index/premium; ZIP vs Parquet; does it fit in ~55 GB?

### Takeaway
As published ZIPs, the full core set for USDT perps (excluding TradFi) is about 77.3 GiB (83 GB):
- 1m trade, mark, index and premium klines;
- 5m metrics;
- funding.
That does not fit in 55 GB. The 1m trade klines alone are 27.5 GiB (29.6 GB). They fit, together with metrics and funding (33.3 GiB in total).
Measured on real October 2026 data, plain float64 Parquet is no smaller than the ZIPs (1.0–1.6×). Storing prices and quantities as integer ticks with delta encoding shrinks klines to about 0.31× of the ZIP. With that, the whole core set should fit in roughly 25–35 GiB (an estimate), if you download, convert and delete month by month.

### Cited Findings
- **Exact published ZIP sizes, monthly 1m files 2020-01 to 2026-10 (verified 2026-11-16 by summing S3 `<Size>`; GiB = 2^30 bytes).**

  | Dataset | USDT perps (688–689 symbol directories, incl. delisted) | TradFi perps (232–237) | USDC perps (40) | BUSD perps (41, all delisted) | All USD-M symbols |
  |---|---|---|---|---|---|
  | Trade klines 1m | 22,088 files, 27.54 GiB | 0.90 GiB | 1.42 GiB | 0.77 GiB | 30.98 GiB |
  | Mark price klines 1m | 15.15 GiB | 0.75 GiB | 0.82 GiB | 0.58 GiB | 17.66 GiB |
  | Index price klines 1m | 16.08 GiB | 0.85 GiB | 0.98 GiB | 0.72 GiB | 18.68 GiB |
  | Premium index klines 1m | 12.78 GiB | 0.48 GiB | 0.73 GiB | 0.42 GiB | 14.45 GiB |
  | metrics (daily, 5m) | 574,979 files, 5.75 GiB | 0.27 GiB | 0.31 GiB | 0.16 GiB | 6.56 GiB |
  | fundingRate (monthly) | 0.020 GiB | 0.001 GiB | 0.001 GiB | 0.001 GiB | 0.023 GiB |

  "All USD-M symbols" also includes quarterlies and other small groups. The daily 1m kline files are a full duplicate of the monthly ones and total another 31.89 GiB, so use daily files only for the current month and for repairs. — [S3 listing um/monthly](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/)
- **Row counts (verified from file coverage; upper bound counting full months).**
  - USDT-perp 1m trade klines: about 968M rows, about 30.5 bytes per row zipped.
  - Mark: about 980M rows at 16.6 B/row. Index: about 945M rows at 18.3 B/row. Premium: about 912M rows at 15.0 B/row.
  - metrics: about 575k files × 288 rows ≈ 166M rows. — [S3 listing um/monthly/klines](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/)
- **Datasets that clearly do not fit (verified sizes).** bookDepth (all symbols): 234.8 GiB. bookTicker: about 1.03 TiB. BTCUSDT aggTrades alone: 41.8 GiB. BTCUSDT trades alone: 66.0 GiB. — [S3 listing bookDepth](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/bookDepth/)
- **Parquet measurement (measured by me on 2026-11-16).** Method: rebuild October 2026 1m data (44,640 rows) from the public REST API and write it in several ways. My REST-built CSV, zipped, came to 1,843,061 bytes against the official file's 1,842,526 bytes. That suggests REST and the archive hold identical content for that month. Sizes relative to the official ZIP, with quote-volume columns kept as float:

  | Series | float64 zstd-9 | float32 zstd-9 | Integer ticks + DELTA_BINARY_PACKED + zstd-9 (quote-volume columns dropped) |
  |---|---|---|---|
  | BTCUSDT trade | 1.14× | 1.02× | 0.31× (12.9 B/row) |
  | 1000PEPEUSDT trade | 1.17× | 0.88× | 0.31× (13.6 B/row) |
  | TSLAUSDT trade | 1.00× | 0.94× | not tested |
  | FTMUSDT trade (delisted filler bars) | 0.88× (4.8 B/row) | 0.88× | not tested |
  | BTCUSDT mark (OHLC only) | 1.29× | 1.00× | not tested |
  | BTCUSDT premium | 1.57× | 1.09× | not tested |

  - Snappy was worse in every case (1.3–1.9×).
  - BYTE_STREAM_SPLIT float64 was 1.02–1.15×.
  - Script: `scripts/parquet_ratio.py` in the session scratchpad.

### Inferences
- **Feasibility within 55 GB (about 51.2 GiB), USDT perps only:**
  - (a) Keep raw ZIPs of 1m trade klines + metrics + funding = 33.3 GiB. This fits, leaving about 18 GiB.
  - (b) Add 1m mark, index and premium as raw ZIPs: 77.3 GiB. This does not fit.
  - (c) Convert everything to compact Parquet (integer ticks for prices and quantities; float32 or scaled integers for quote volume and ratios) and delete the ZIPs as you go. Rough estimate: trade klines about 9–12 GiB, mark/index/premium about 0.3–0.5× of 44 GiB ≈ 13–22 GiB, metrics about 3–6 GiB. Total roughly 25–40 GiB. This fits. The integer-tick ratio was measured on trade klines only; for mark, index and premium it is extrapolated.
  - (d) A cheaper alternative: keep 1m trade klines plus 5m or 1h mark/index/premium. I estimate 5m adds only about a fifth of the 1m size, but I did not measure it.
- **REST fallback is much slower.** Rebuilding the same ~968M trade candles over REST would take about 650k requests, or roughly 45 hours on one IP at the 2400 weight/min cap. The archive is the right bulk source.
- **Filler bars inflate row counts but barely inflate bytes.** Post-delisting filler rows (flat, zero volume) take about 4.8 B/row. Trimming them at delisting saves rows more than bytes.

### Gaps
- Integer-tick Parquet was not measured for mark, index or premium klines, or for metrics. Those parts of the total are extrapolations.
- 5m and 1h mark/index/premium sizes were not listed. The "about one fifth" figure is an inference.
- The quoted numbers are a 2026-11-16 snapshot, and the archive keeps growing. Measured for the single month 2026-10, across all USD-M symbols including TradFi and filler: 1m trade klines 1.016 GiB (942 files), mark 0.606 GiB, index 0.629 GiB, premium 0.469 GiB, metrics 0.239 GiB. That is about 3 GiB per month for the full core set as ZIPs (verified from the S3 listing), so headroom shrinks every month.

## Known data-quality problems: gaps, outages, filler or duplicate candles, revised files, renames and relistings, timezone

### Takeaway
The archive is mostly complete, but it is not clean. Known problems:
- some days are missing, including some currently still missing on 2026-11-16;
- post-delisting filler rows continue for months or years;
- tickers are reused for unrelated assets, and old contracts sit in `…SETTLED` directories;
- files are rewritten long after publication without versioning;
- metrics timestamps changed meaning in 2026-06;
- some gaps cannot be recovered.
All timestamps are UTC. Treat every series as needing a per-symbol validity window (listing to delisting) and a gap report before research.

### Cited Findings
- **Timezone (verified).** exchangeInfo `timezone` is `"UTC"`, and API time fields are in ms. Daily files cover 00:00–23:59 UTC. bookDepth timestamps are UTC strings with second precision (staff). The old website funding download (not the archive) used the browser's local time. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo); [General info](https://developers.binance.com/docs/derivatives/usds-margined-futures/general-info); [Issue #381](https://github.com/binance/binance-public-data/issues/381); [Issue #54](https://github.com/binance/binance-public-data/issues/54)
- **Missing day files inside a symbol's range (verified 2026-11-16 by S3 listing).**
  - Daily 1m klines: 54 symbols have at least one missing day, 2,893 symbol-days in total. Some of these are legitimate gaps between delisting and relisting.
  - Dates missing for many symbols:
    - 2025-10-05: 22 symbols, e.g. MAGICUSDT, QTUMUSDT, STRKUSDT, VIRTUALUSDT, ZILUSDT.
    - 2026-10-28: 14 symbols still missing: 0GUSDT, 1000000BOBUSDT, 1000000MOGUSDT, 1000FLOKIUSDT, 1000LUNCUSDT, 1000PEPEUSDC, 1000SHIBUSDC, 1000SHIBUSDT, 1000XECUSDT, 1INCHUSDT, AAVEUSDC, ABBVUSDT, ADBEUSDT, NUUSDT.
    - 2020-11-30 to 2020-12-04: 8–9 symbols.
    - 2022-04-05 to 2022-04-12: 4 symbols. — [S3 listing 1000SHIBUSDT 1m daily](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/daily/klines/1000SHIBUSDT/1m/1000SHIBUSDT-1m-2026-10-2)
  - The 2026-10-28 outage: on 2026-10-31, users reported all USD-M and COIN-M daily aggTrades, klines, mark, index and premium files for that day returning 404. Staff said on 2026-11-11: "The missing files have now been added." The BTCUSDT 2026-10-28 file shows LastModified 2026-11-11T05:41:27Z, but the 14 symbols above are still absent. — [Issue #525](https://github.com/binance/binance-public-data/issues/525); [Issue #535](https://github.com/binance/binance-public-data/issues/535)
  - REST is complete for that day: 1440 trade rows and 1440 mark rows for BTCUSDT. — [klines (live)](https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1m&startTime=1793145600000&limit=720)
  - Daily metrics: 184 symbols with missing days, 24,680 symbol-days in total. The largest cluster is 2026-09-30 to 2026-10-14, with 60–74 symbols missing per day. — [S3 listing metrics](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/metrics/)
  - Daily bookDepth: 2026-10-08 missing for 790 symbols; 2026-01-14 for 239; 2023-02-08/09 for 193; 2024-04-18 for 118. Separately, users reported partial-day BTCUSDT files for 2026-10-07 and 2026-10-09. — [Issue #512](https://github.com/binance/binance-public-data/issues/512)
- **Monthly files missing whole days that daily files have.**
  - Reported in 2023 for many symbols' 1m/5m monthly klines: 2022-04-17, 2022-06-09 and 2022-08-10 to 2022-08-12. The issue was closed 2023-05-09. — [Issue #220](https://github.com/binance/binance-public-data/issues/220)
  - Reported 2026-11-13 and still open: monthly 1h markPriceKlines for BTC/ETH omit 2023-02-24 and 2026-06-29, which the daily files contain. — [Issue #537](https://github.com/binance/binance-public-data/issues/537)
  - Some months have only daily files (verified): AERGOUSDT 2026-07, BDXNUSDT 2026-04, BTCSTUSDT 2026-07, SXPUSDT 2026-06, and 2019-12 (one day) for BTC/ETH/BCH. FRHCUSDT has daily files only. — [S3 listing um/daily/klines](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/klines/)
- **Gaps at the source that cannot be repaired.**
  - BTCUSDT metrics 2023-09-12 has 285 of 288 rows (08:40, 08:45 and 08:50 missing). Staff: they "cannot be restored due to an internal issue." — [Issue #503](https://github.com/binance/binance-public-data/issues/503)
  - BTCUSDT/ETHUSDT 5m markPriceKlines on 2023-11-10 jump from 03:35 to 04:05. — [Issue #484](https://github.com/binance/binance-public-data/issues/484)
    - I checked REST: it shows the same gap (only 03:30 and 03:35 come back for the 03:30–04:00 window), so REST cannot repair it. — [markPriceKlines (live)](https://fapi.binance.com/fapi/v1/markPriceKlines?symbol=BTCUSDT&interval=5m&startTime=1699587000000&endTime=1699588800000&limit=20)
  - Seven metrics rows on 2026-09-08 (ZSUSDT and ZMUSDT) hold zero top-trader values that "cannot be restored". — [Issue #498](https://github.com/binance/binance-public-data/issues/498)
- **Post-delisting filler rows (verified).**
  - Klines keep flat, zero-volume candles after delisting. Staff: the price is "inherited from last valid trade". — [Issue #201](https://github.com/binance/binance-public-data/issues/201)
  - In the archive (verified by S3 listing):
    - SRMUSDT: trade klines to 2024-05, mark to 2025-07, index to 2026-02, funding to 2024-07.
    - LUNAUSDT: trade klines end 2022-05, but index klines run to 2026-10 and metrics to 2024-06-20.
    - FTMUSDT: settled 2025-01-06, but trade and mark klines run to 2026-10.
    - MATICUSDT: settled 2024-09-04, but funding and mark run to 2026-10.
    - 73 SETTLING symbols have daily metrics files up to 2026-10-15, and daily klines up to 2026-11-15.
    - Sources: [S3 listing FTMUSDT 1m monthly](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/klines/FTMUSDT/1m/); [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
  - Users report timestamps after settlement in FTMUSDT, MATICUSDT and RNDRUSDT klines and funding archives. — [Issue #500](https://github.com/binance/binance-public-data/issues/500)
  - Users report 417 post-delisting LITUSDT funding rows, all 0.0001. — [Issue #495](https://github.com/binance/binance-public-data/issues/495)
- **Ticker reuse and SETTLED directories.**
  - LITUSDT: Litentry was removed 2025-01-31, and Lighter launched as a pre-market perp 2025-12-23 under the same ticker. — [Issue #495](https://github.com/binance/binance-public-data/issues/495)
  - MDTUSDT: Measurable Data Token was delisted 2024-05-16, and a Medtronic TradFi perp launched 2026-10-21 under the same ticker. — [Issue #522](https://github.com/binance/binance-public-data/issues/522)
  - The archive has 18 `…SETTLED` symbol directories (verified), for example:
    - ICPUSDT_SETTLED, klines 2021-07-09 to 2022-09-26
    - TLMUSDTSETTLED, 2022-04 to 2023-03
    - BNXUSDTSETTLED, 2022-04 to 2023-02
    - LITUSDTSETTLED, MDTUSDTSETTLED, AERGOUSDTSETTLED, AERGOUSDTSETTLEDSETTLED, SXPUSDTSETTLED and others, which mostly hold a single day.
  - These directories carry no metrics or funding, and Binance has not documented what they mean. — [S3 listing um/monthly/klines](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/monthly/klines/)
- **Renames and relistings visible in the listing (verified).**
  - MATICUSDT ends 2024-09 and POLUSDT starts 2024-09-13.
  - RNDRUSDT ends 2024-07 and RENDERUSDT starts 2024-07-26.
  - FTMUSDT settled 2025-01-06 and SUSDT starts 2025-01-16.
  - LUNAUSDT ends 2022-05-13; LUNA2USDT and 1000LUNCUSDT start 2022-09-09/10.
  - 1000-prefixed contracts quote 1000 (or 1,000,000) units of the token, which changes price and quantity scaling. Examples: 1000SHIBUSDT from 2021-05-10, 1000PEPEUSDT from 2023-05-05, 1000000MOGUSDT, 1MBABYDOGEUSDT. There is no plain SHIBUSDT USD-M directory. — [S3 listing um/daily/klines](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/klines/); [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
  - The listing has 138 symbol directories with monthly klines that no longer appear in exchangeInfo: 30 USDT-perp-like, plus BUSD perps, expired quarterlies and SETTLED variants. Four current perps have no monthly files yet: GAIBUSDT, HYPEUSDC, TRXUSDC, FRHCUSDT. — [exchangeInfo (live)](https://fapi.binance.com/fapi/v1/exchangeInfo)
- **Files rewritten after publication (verified from LastModified; README admits it).**
  - Monthly 1m klines, by LastModified time after month end (25,385 files):
    - 12,885 within 7 days;
    - 9,091 within 8–31 days;
    - 2,227 within 32–365 days;
    - 1,182 more than a year later, with batches in 2021-06, 2023-09, 2023-12, 2024-01 and 2024-08.
  - Daily 1m klines (768,942 files): 601,502 within 24 hours; 31,507 rewritten more than a year later, in bulk batches in 2022-03, 2022-06, 2022-08 and 2026-04.
  - Example: BTCUSDT-1m-2020-01.zip has LastModified 2021-06-14.
  - There is no version history, so you cannot see what changed. — [S3 listing BTCUSDT 1m monthly](https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/klines/BTCUSDT/1m/); [README](https://github.com/binance/binance-public-data/blob/master/README.md)
  - Users report that REST mark and index 1m candles for an already-closed interval sometimes changed between requests, with later versions matching the archive. No finality rule is documented. — [Issue #519](https://github.com/binance/binance-public-data/issues/519)
- **Checksum mismatches (verified by staff).** Users found STXXUSDT and HBARUSDC metrics for 2026-07-09 not matching their .CHECKSUM. Staff: "Fixed 2026-10-07 … regenerated and now match". — [Issue #498](https://github.com/binance/binance-public-data/issues/498)
- **Other reported defects.**
  - bookDepth: since 2026-09-03 the ask-side bands near the mid (+0.2%, +1%, +2%) are frozen on all symbols checked (open). — [Issue #496](https://github.com/binance/binance-public-data/issues/496)
  - trades: duplicate trade IDs on 2025-08-29 in ETH, AVAX, ADA, PYTH and XRP (open). — [Issue #529](https://github.com/binance/binance-public-data/issues/529)
  - Old liquidationSnapshot rows were reportedly duplicated. — [Issue #337](https://github.com/binance/binance-public-data/issues/337)
  - CM vs UM volume column semantics differ (CM is base-asset volume). — [Issue #267](https://github.com/binance/binance-public-data/issues/267)
- **Zero-volume candles (verified).** Zero-volume 1m bars occur legitimately in illiquid symbols and in post-delisting filler. The very first BTCUSDT minute (2019-09-08 17:58) has volume 0 and count 0. — [klines (live)](https://fapi.binance.com/fapi/v1/klines?symbol=BTCUSDT&interval=1m&startTime=0&limit=2)

### Inferences
- **Ingest checks to run on every series.** Before research:
  - complete-minute grid per day;
  - duplicate timestamps;
  - zero-volume runs;
  - checksum match;
  - LastModified recorded, so later rewrites can be detected;
  - an explicit validity window from first real trade to delisting, from exchangeInfo `deliveryDate`, the last bar with count > 0, or announcements.
- **Key by contract, not ticker.** Use (symbol, validity window) rather than symbol alone, because of LITUSDT/MDTUSDT reuse and the `…SETTLED` directories.
- **Repairs.** REST can fill archive gaps for trade klines (e.g., 2026-10-28). It cannot fill source-level gaps such as metrics 2023-09-12 or mark 2023-11-10.

### Gaps
- I found no official list of exchange-wide USD-M trading outages or halts. The 2023-03-24 matching-engine halt was Spot; USD-M BTCUSDT 1m has all 61 rows for 13:00–14:00 that day (verified live), per [Issue #501](https://github.com/binance/binance-public-data/issues/501) context.
- I did not download files, so I could not measure duplicate or zero-volume candle counts inside the 1m archive.
- The meaning of the `…SETTLED` directories, and whether they hold the pre-relisting contract's history, is undocumented.
