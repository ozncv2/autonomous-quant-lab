# Notlar

Sistemin her döngüde okuduğu insan yönergeleri ve onaylar. Bu dosyayı yalnızca insan düzenler.

## Yönergeler

- 2026-11-19: Analist kod yazmaz, betik çalıştırmaz, veri analizi ve backtest yapmaz. Fikirler mekanizmaya, literatüre, veri kataloğuna ve kayıtlı sonuçlara dayanır; veriyle sınama geliştirici ve harness'in işidir. `state/summary.md` ve eski derslerdeki keşif betiği kuralları geçersizdir.
- 2026-11-23 (2026-11-26'da netleştirildi): Stratejiler Hyblock verileri üzerine kurulur: yeni hipotezler, bu satır kaldırılana kadar, Hyblock verilerinden (`hb_liquidation`, `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_levels`, `hb_liquidation_heatmap`, `hb_open_interest`, `hb_open_interest_delta`, `hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta`, `hb_best_bid_ask`, `hb_bid_ask`, `hb_bid_ask_delta`, `hb_bid_ask_ratio`, `hb_bid_ask_spread`, `hb_funding_rate`, `hb_global_accounts`, `hb_top_trader_accounts`, `hb_top_trader_positions`, `hb_whale_retail_delta`) en az birini kullansın. Yanına başka veri setleri (ör. `klines_1m`, `mark_1m`, `funding`, `metrics_5m`) eklenebilir; Hyblock tabloları kendi aralarında ya da başka verilerle farklı kombinasyonlarda denenebilir. Hyblock tablolarının hepsini birlikte kullanmak ya da yalnızca Hyblock verisi kullanmak zorunlu değildir. Bu veri yalnızca BTCUSDT ve ETHUSDT için var; ayrıntılar veri kataloğunda.

## Onaylar

- (boş)
