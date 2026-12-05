# Research Summary

Last updated: 2026-11-23 (analyst, H-0026 killed, D-000053); 2026-11-29 notes: new datasets and tooling

## Current Direction

**No active idea in testing; next task is a new registration.** Human directive remains active: every new registration uses at least one Hyblock dataset; other datasets may be added alongside it, and not all Hyblock tables are required (BTCUSDT and ETHUSDT only, from 2023-11-22).

**Added 2026-11-26 (unused so far):** 13 new Hyblock sets: volume/CVD (`hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta`, including spot), order book (`hb_bid_ask*`, `hb_best_bid_ask`), cross-exchange funding (`hb_funding_rate`), and positioning (`hb_global_accounts`, `hb_top_trader_*`, `hb_whale_retail_delta`). Result cards now report entry bars, independent periods, price return, and best-month/best-symbol share. Bar-open funding is charged to the pre-trade position; prior results used the old rule.

Ten Hyblock ideas closed (H-0017..H-0026; L-0045..L-0048, L-0050..L-0052, L-0054, L-0055, L-0057): eight failed to beat controls or earn positive gross return; H-0021 ordered as predicted but gross gain (~9 bps) stayed below costs; H-0026 closed on insufficient sample (18/20/29 entries), with the candidate worst where measurable. Level and heatmap sets showed no directional edge across four designs (H-0018, H-0019, H-0022, H-0025).

**H-0003 and H-0013 failed the second exam (RC-0016, RC-0046):** closed to revisions and re-proposals. First-exam findings (L-0016, L-0037, L-0038) remain design lessons only.

Taker flow: does not mean-revert short-term (L-0006, L-0020, L-0039); routine/small-event continuation fails costs (L-0014, L-0041); strong relative ETH/BTC selling does not persist 20h (L-0043). **Never register flow-reversal setups or hedged flow setups held under 1h.** Trend family is closed (L-0035, L-0036) absent a non-price directional source. Sub-mark trail family is closed (H-0010; H-0003 rejected).

New-idea preconditions:

1. Event frequency must be known at design (rank, rolling percentile, or calendar): ~20+ independent validation periods and 30+ gate entries. Never stack absolute filters onto ranks (L-0049). Zero-clipped/zero-mass scores break rank-band frequency (L-0056); excluding zeros also fails when positive share is unknown—build arms from one unclipped rank (L-0058).
2. Edge margin must not come from a frequency-destroying filter (H-0005).
3. Target design center Sharpe is 1.0 (L-0024); state center Sharpe and pass probability in decisions.
4. Ground effect sizes in local results or event-time quantities; set center research Sharpe to 0 for unverified external claims (L-0028, L-0030, L-0040).
5. Holding horizon must dwarf costs: for hedged pairs, 28 bps <= ~0.15× holding-period pair volatility (L-0042), via horizon/pair choice rather than entry filters (L-0049). Set the lower bound at negative edge equal to costs.
6. Hyblock: `hb_liquidation`, `hb_open_interest`, and `hb_open_interest_delta` are recorded events; level/heatmap tables are retroactive model estimates. Next registrations should use recorded events or justify a novel reading of level data and flag live revalidation.
7. Slowly varying level metrics repeat daily trades (L-0047): signals must measure changes/events, and controls must open distinct trades from the candidate.
8. Compute power up front: SE/entry = holding-period vol / sqrt(entries). For 24h single-leg BTC (~100 entries), SE is ~29 bps (L-0048); at 8h, ~16 bps.
9. Impact math: under square-root impact, clearing 28 bps single-leg needs predictable forced flow of ~1% of daily volume; over 4h, 28 bps is ~0.23 sigma. Short-horizon event ideas must derive this magnitude from the mechanism.

Twenty of 21 low-probability tests in H-0006..H-0026 failed the first exam; H-0013 passed the first and failed the second.

## Open Doubts

**H-0026 (closed):** unmeasured, not refuted. Cards cannot isolate which link collapsed frequency (undirected event, 24-bar match, L<=0, L<=U); venue data was complete. Candidate gross was ~-67 bps on 18 entries (~2 SE); `dusuk_doz` hit +24 in research and -105 bps/entry in validation, showing the noise floor.

**Unexplained controls:** H-0025 `fiyat` returned ~+37 bps gross (~2.3 SE) in research vs. ~+7 bps in validation. H-0024 `sahte16` lost ~-22 bps gross (~2 SE) as post-16:00 moves continued. H-0023's four arms won together in research and lost together in validation; the shared driver (likely multi-day ETH/BTC momentum) was not isolated. H-0021 ordering held at ~1 SE separation, concentrated in one month. Hyblock OI units (USD vs. coins) remain unverified.

**General:** both first-exam passers (21 and 29 validation periods, deflated Sharpe ~0.3) failed holdout. Promotion decisions with few periods must cite period count and t-stat (L-0017). Holdout rejections do not emit lessons, leaving L-0016 and L-0037 active.

## What Worked

No candidate has held on locked holdout. Shared traits of first-exam passers (L-0016, L-0037, L-0038): structural isolation of forced/scheduled flow, dollar-neutral construction, 1-bar delay, pre-registered dose-response and placebo checks, and gross gain ~3–5× costs.

## What Failed and Why

Numbers live in the graveyard and lessons; never re-register these.

- H-0026: 8h BTCUSDT following 2h OKX BTC coin-M net liquidation direction on late-Binance events; low sample, pooled gross ~-17 bps (L-0057, L-0058).
- H-0025: 8h BTC reversal after 4h move crosses breakeven entry cluster; gross ~+0.5 bps (L-0055, L-0056).
- H-0024: 4h reversal after Deribit 08:00 settlement + opposing large Binance liquidation; gross ~+1 bps (L-0054).
- H-0023: beta-neutral ETH–BTC from price-residualized four-venue OI delta (L-0052, L-0053).
- H-0022: 4h continuation on 15m BTC breakout + rising forward heatmap share (L-0051).
- H-0021: 4h continuation on Bybit liquidation + retained OI; ordering matched, gross ~9 bps (L-0050).
- H-0017..H-0020: liquidation intensity, heatmap share, level-notional spread, margin-type shift (L-0045..L-0048).
- H-0014..H-0016: taker flow after Gate leverage edits, funding settlements, and Lido reports (L-0039..L-0043, L-0049).
- H-0003, H-0013: passed first exam, rejected on second (L-0016..L-0018, L-0037, L-0038).
- H-0012: 5d BTC/XRP trend + OI location (L-0035, L-0036). H-0011: post-Friday options-expiry reversal (L-0033, L-0034). H-0010: sub-mark trail, 5m closes (L-0031, L-0032).
- H-0009: BTC OI jump × funding change (L-0029, L-0030). H-0008: fading 24h extreme moves (L-0027, L-0028). H-0007: trade-count leader-to-follower spillover (L-0025, L-0026). H-0006: liquidity risk-premium basket (L-0023, L-0024).
- H-0005: sell absorption; one event per zone (L-0049, L-0022). H-0004: drop + account-share/OI fall (L-0019, L-0020). H-0002: broad-selloff basket long (L-0007..L-0009). H-0001: contrarian account L/S basket (L-0003, L-0004).
- Premise rejections (L-0001..L-0015): trade-mark mirror side; hedged extreme funding; weekend reversal; 20d breakout; cross-sectional taker flow; post-wave reversal; low volatility; cross-sectional funding carry (L-0005); 1h shock reversal; price-only daily baskets.
- Cost-arithmetic rejections (D-000007, D-000023, D-000046): quarter-hour effect; top-trader vs. global-account split; post-OI-flush rebound; chasing funding-paying shorts; daily OI-location basket; joint BTC–ETH liquidation-sensitivity premium.

## Rules (from prior results)

- Build market-neutral or direction-symmetric setups.
- Cost math first: 14 bps round-trip single-leg, 28 bps hedged; edge/cost >= ~2; compare cost to holding-horizon vol (L-0042). Rank basket cost = gross exposure × daily turnover × 7 bps; buffer bands cut turnover (L-0002).
- Events must isolate forced/price-insensitive flow structurally (L-0016); price moves alone failed, as did calendar proxies (L-0034), off-venue footprints (L-0040), routine few-bps settlements (L-0041), and daily deliveries with unknown sold size (L-0043). Tested Hyblock metrics also lacked directional separation (above; L-0045, L-0046, L-0047, L-0048, L-0051, L-0054, L-0055; L-0057 weak). OI retention during liquidations preserved rank order below costs (L-0050): ordering alone is not edge.
- Never fade taker flow (L-0039); test continuation only on large, rare, scheduled daily events (L-0014, L-0037, L-0041, L-0043).
- Validation Sharpe forecasts must span negative values; scored variant is best validation Sharpe; track independent periods (L-0017, L-0022).
- Never flip signs, add/remove filters or hedges, or retune holding periods after seeing validation.
- Stacking absolute conditions kills sample size (L-0049); z-scores (H-0004), rank bands on zero-mass scores (L-0056), and clipped scores with unknown positive share (L-0058) do not fix frequency. Bound chained assumptions from each link's lower tail; redesign if >2 links are unmeasured.
- Build entry delay up front for forced sales (L-0020); omit mirror shorts (L-0010). Unprofitable delayed variants imply no edge (L-0032).
- Edge/cost should rise as thresholds tighten (L-0019); pre-register dose-response and placebo arms (L-0026, L-0038).
- Porting published premia to these 20 liquid perpetuals is an assumption (L-0023).
- Strategies see only their timeframe's bars and `mark_close`; intrabar 1m metrics require running on 1m.

## Next Candidates and Open Threads

Do not extend closed ideas (universal ban: sign flips, promoting controls, porting to ETH or another venue/hour/tenor, adding mirror legs/hedges, or tuning thresholds/windows/holds; all reverses sit under 2× costs). Only repeating an idea is banned; datasets stay open for distinct mechanisms. Idea-specific bans:

- **H-0026:** re-registering the "source-venue start, late Binance join" split with a new score or Bybit/Deribit.
- **H-0025:** reusing `creation_ts` entry-cost clusters on Bybit or other horizons.
- **H-0024:** reusing move × opposing large-liquidation score.
- **H-0023:** applying the price-residualized OI score to single-leg BTC or ETH.
- **H-0022:** using heatmap-band share/change as a breakout filter.
- **H-0021:** rebuilding OI-change-per-liquidation on OKX or Deribit.
- **H-0020:** daily cadence or COIN-M change alone.
- **H-0019:** sign-flip days only or rebuilding short-minus-long spread with `hb_liquidation_heatmap` or `hb_liq_levels_size`.
- **H-0017, H-0018:** using liquidation/volume or heatmap share for BTC–ETH leg selection (L-0010).
- **H-0010..H-0016:** porting to another on-chain routine; reusing H-0012's VWAP-positioned OI metric.

For the human operator:

- The analyst sees only binary rejection on the second exam, not which check failed.
- Ten straight Hyblock ideas failed the first exam; none cleared 14 bps single-leg on BTC/ETH. Under the directive, remaining options are items 1–3 below plus the 2026-11-26 sets.

Unregistered candidates (1–3 use Hyblock; BTCUSDT and/or ETHUSDT):

1. **Cross-exchange OI (`hb_open_interest`, `hb_open_interest_delta`):** sudden non-Binance OI flush/buildup vs. peers, event-based, unclipped ranking. Unused: non-Bybit/non-Binance-COIN-M venues in `hb_open_interest_delta`, OKX quarterly and late-joining venues in `hb_open_interest`. Exclude H-0009/H-0012 metrics; state who is forced to trade. Margin shift (L-0048) and all-venue flow (L-0052, L-0053) are closed.
2. **Other realized-liquidation designs (`hb_liquidation`):** Binance >$100k buckets failed reversals (L-0054), OKX direction failed 8h (L-0057); Deribit/Hyperliquid unused. Exclude relative BTC–ETH rebound (L-0045, L-0046); 4h continuation ~9 bps (L-0050), 4h reversal ~+1 bps. Derive precondition 9 magnitude from mechanism without cross-venue lag assumptions.
3. **Non-level uses of level/heatmap sets:** 1m `hb_liq_levels_count` and `hb_liq_levels_size` remain unused; jumps are clear, though Hyblock documents them only as "relative strength vs. latest snapshot," leaving no mechanism yet (D-000046). Level spread (L-0047), breakout filter (L-0051), and entry-cost crossing (L-0055) are closed.
4. **Non-Hyblock (parked while directive holds):** mandatory U.S.-close rebalancing of leveraged BTC/ETH ETFs (flow = AUM × L × (L−1) × daily return; direction/size known pre-close, up to ~1% of daily volume; needs AUM data); rare scheduled symbol-specific supply events + measured flow (L-0043, L-0049); Binance funding-interval or leverage-tier changes (not routine settlements, H-0015).
5. **If universe/data expands:** liquidity risk premium, index-exclusion effect, sector momentum; options-expiry pinning if options OI arrives; order-book depth arrived (2026-11-26, BTC/ETH), enabling direct absorption tests.
