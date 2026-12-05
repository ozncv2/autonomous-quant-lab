# Üç tarihsel dönemde net pozitif aday · BTC and ETH 06/18 UTC Return-Orthogonalized COIN-M Account Velocity x Unit-Snapped Global OI Commitment (1h/12h)

- Hipotez `H-0062` · 2026-12-05
- Sabitlenen varyant `spec v1` · `p01` · {"profile": "p01"} · `RC-1063`
- Kod [strategy_v1.py](strategy_v1.py) · commit `b8a97de5c1bfcf11c69d56a713a6cccfc24d3503`
- Veri girdileri klines_1m, mark_1m, funding, hb_global_accounts, hb_open_interest, hb_top_trader_accounts, metrics_5m
- Semboller BTCUSDT, ETHUSDT · 1h · kaldıraç 1×
- Başlangıç sermayesi 10000 USDT. Taker ücreti %0.05, kayma 2 baz puan, likidasyon ücreti %0.5. Fonlama gerçekleşen oranlarla hesaplandı.

## Mekanizma

In BTCUSDT and ETHUSDT perpetual futures, multi-day directional follow-through depends on the interaction between (1) who is actively rotating inventory across account tiers on coin-margined perpetuals and (2) whether global perpetual open interest is physically expanding with committed real contracts rather than mechanically unwinding (Kyle 1985; Shefrin & Statman 1985; Odean 1998; Bessembinder & Seguin 1993; Hong & Yogo 2012; Brunnermeier & Pedersen 2009). Retail accounts on coin-margined venues exhibit strong disposition-effect contrarianism (buying dips and fading breakouts), whereas top-trader accounts capture larger institutional and informed participants. Raw account-spread velocity A_v = ln(L_top/S_top) - ln(L_glob/S_glob), however, suffers from two structural confounders documented in repository history: (a) heavy contemporaneous collinearity with recent price moves that caused raw CORE3_A positioning velocity in H-0060 to remain razor-thin (+0.622% research / +0.219% validation before holdout rejection, whereas return-MACD orthogonalization in H-0060 p20 jumped ~10x in research to +6.094% and ~5x in validation to +1.059%), and (b) inability to distinguish committed new leverage initiation from empty short-covering or long-liquidation position-closing waves (which H-0057 cleanly separated using unit-snapped CORE4 real-contract OI, with confirmed expanding-OI waves at +4.83% res / +8.67% val vs 0%-overlap vetoed closing waves at +1.27% / -1.19%).

This candidate opens the 0/61 untested POS x OI cross-table cell in the underexplored open_interest family (only 2/35 native rounds, 0/61 qualified) with 0% Hyblock table overlap against in-flight H-0061 (hb_liquidation x hb_funding_rate). Axis 1 measures return-MACD-orthogonalized 2d-vs-8d account-tier rotation velocity across COIN2 (binance_perp_coin, okx_perp_coin; 100% live-recorded, 0 missing locked holdout days, 100% absent from native metrics_5m), stripping mechanical price-chasing via causal uncentered W_90 OLS on log-price MACD (with a 0.15 residual RMS floor). Axis 2 acts honestly as a global multi-venue perpetual leverage commitment filter--explicitly disclosing that 66.7% of CORE4 50/50 OI weight sits outside COIN2 (binance_perp_stable 50% + bybit_perp_coin 16.7%), rather than claiming a same-exchange double-entry identity, while testing true same-exchange COIN2 OI head-to-head in p15 and solo USDT-M OI in p26. By snapping each exchange's unnormalized OI unit via 120d calmest-75% 1h discrete OLS (gamma_v in {-1, 0, +1}), orthogonalizing 2d smoothed real-contract OI against [m_r, m_abs_r], AND explicitly requiring physical real-contract expansion (m_oi > 0.0) alongside Z_oi_orth >= +0.25, the gate blocks both closing-wave traps and bear-market slower-contraction misclassifications.

Cost-survival economics (unmeasured prior assumptions): wave-onset 12h entries held to Z_pos_orth = 0.00 equilibrium target ~10-28 round-trip trades/year/symbol at ~14 bps directional taker+slippage round-trip (~0.3%-0.8%/yr gross drag on <=0.35x gross exposure), leaving multi-day 3%-10% repricing swings large enough to clear costs and Binance funding if the positioning-OI interaction persists.

Honest disclosures and failure conditions: (1) Shared-anchoring & retrospective-feedback disclosure: both round-000039 proposals independently converged on the single-leg directional BTC+ETH 1h shell (<=0.175/sym), wave_age==0 / |Z|>=0.75 / 0.00-exit state machine, and H-0057's 120d 1h discrete gamma_hat OI gate immediately after H-0057 and H-0060 holdout rejections (test_exposure_count = 17); this is shared archive anchoring, not independent corroboration, and any passing outcome is strictly qualified_historical and historical_only. (2) Price-MACD disclosure: because Axis 1 subtracts b_v * u_px on both entries and exits, p01 is NOT a 100% pure-Hyblock exit; p07 (-kl_macd x CORE4_hb_oi), p14 (+kl_macd x CORE4_hb_oi), and p11 (100% pure-Hyblock ret_orth=False) explicitly audit contrarian price-MACD leakage. (3) Concrete failure conditions: regime shift where COIN2 positioning reverses polarity between Binance and OKX (as seen between H-0056 and H-0060), persistent OKX-only dominance under single-venue fallback (audited via p23/p24/p25), global OI failing to validate COIN2 inventory initiation (audited via p10/p15), ETH/BTC or long/short concentration collapse, or funding drag overwhelming modest multi-day moves. (4) Campaign diversity directive for round-000040: pivot away from single-leg directional BTC+ETH wave-onset OI/positioning shells toward structurally disjoint families (ETH-vs-BTC relative value / leader-laggard spreads, COIN-M account-vs-position leverage intensity, scaled order-book spread microstructure, or 20-symbol cross-sectional spillovers once multi-symbol ctx.hyblock() semantics are confirmed).

## Giriş kuralları

- Decision timestamps: 1h UTC execution grid (bar_close_ms = bar_start_ms + 3_600_000) with 12h decision blocks closing at 06:00 and 18:00 UTC (shift_h=6 on p01; shift_h=0 on p28). All calculations at block b strictly use data with available_ts <= blk_close_ms[b], and target weights execute at the next 1h bar open.
- Long entry (+1): when currently flat (pos_side == 0), fresh positioning wave starts at wave_age == 0 with Z_pos_orth >= +0.75, AND Axis 2 global OI commitment passes both (Z_oi_orth >= +0.25) AND (m_oi > 0.0) (physical real-contract expansion).
- Short entry (-1): symmetrically when currently flat (pos_side == 0), fresh positioning wave starts at wave_age == 0 with Z_pos_orth <= -0.75, AND Axis 2 global OI commitment passes both (Z_oi_orth >= +0.25) AND (m_oi > 0.0).
- Diagnostic exceptions: p09/p08 ungated (gate_mode='none'); p10 exact 0%-overlap complement (not ((Z_oi_orth >= +0.25) and (m_oi > 0.0)) when OI finite); p16 continuous wave entry (|Z_pos_orth| >= 0.75 without wave_age==0); p20 pure uncentered physical-zero OI (Z_oi_uncentered >= +0.25, phys_exp=False); p27 exact sign negation; p29/p30 exact additive long/short legs.

## Çıkış kuralları

- Long exit (to flat 0): on any 12h decision block where pos_side == +1 and Z_pos_orth <= 0.00 (return-MACD-orthogonalized positioning equilibrium; klines_1m log-price MACD enters causally via Axis 1 OLS residual).
- Short exit (to flat 0): on any 12h decision block where pos_side == -1 and Z_pos_orth >= 0.00.
- Sustained missing-data safety exit: if Z_pos_orth is NaN for 3 consecutive 12h decision blocks (36h), flatten pos_side to 0 and reset wave state. No price stop-loss, take-profit, or fixed time exit.

## Sonuçlar

| Bölge | Net getiri | Sharpe | En büyük düşüş | İşlem |
|---|---|---|---|---|
| Araştırma | %0,66 | 0,09 | %11,59 | 28 |
| Doğrulama | %13,13 | 1,53 | %4,84 | 21 |
| Kilitli veri | %1,71 | 0,70 | %4,60 | 2 |

30 sürümden 19 tanesi geçti. Sınava önceden kaydedilen sıradaki ilk geçen aday girdi.

## Bilinen sınırlar

Araştırma 670, doğrulama 303, kilitli veri 138 gün. İleri test yapılmadı.

Politika: practical_historical_v1; split: fe668e75968c098c560ea384ee61cd1bc8e372428d8bfe11d53dac05037bddbb; veri: 66f1704968dfec9379d28753ea882d35cfb931185c55341499365b47113952ad.
Birleşik net getiri: 0.158193; birleşik azami düşüş: 0.115882.
Kaydedilmiş farklı test adayları: 18; maruziyet: 49f99ca7517d83ae3aa3bed857d86811568cee833eca9c5a1701a3878be228fe.
Tarihsel test tekrar kullanılır; bağımsız ileri sınav veya canlı başarı kanıtı değildir.
Canlı veri beslemesi doğrulanmadı: historical_only.
Uyarılar: trades_total, trades_validation, research_observations, validation_observations, validation_block_p_value, test_observations, test_block_p_value