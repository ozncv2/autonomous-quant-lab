# 3. Veri

Ayrıntılı ve bağlayıcı tanımlar `config/data_catalog.md` dosyasındadır (insana aittir). Bu belge resmi büyük
çerçevede anlatır.

## Pencere ve dönemler

Veri penceresi 2023-11-01 – 2026-11-15 (UTC) arasıdır ve üçe bölünür (`config/data.toml`):

| Dönem | Tarih | Süre | Kim görür |
|---|---|---|---|
| Araştırma dönemi | 2023-11-01 – 2025-08-31 | 22 ay | Herkes; strateji burada kurulur |
| Doğrulama dönemi | 2025-09-01 – 2026-06-30 | 10 ay | Harness; analist yalnızca sonuç kartından görür |
| Kilitli dönem | 2026-07-01 – 2026-11-15 | 4,5 ay | Yalnızca ikinci sınav kodu |

Kilitli dönem verisi depo dışında, ayrı bir klasörde (`H:/algoritmic_hyblock_locked`) durur ve yükleyici bu
aralığa `allow_holdout=True` olmadan izin vermez. Ajanlar ve keşif betikleri kilitli veriyi hiçbir zaman okumaz.

Bütün zaman damgaları UTC milisaniyedir. Kullanıcıya gösterilen saatler İstanbul saatidir (UTC+3).

## Evren

20 Binance USDT-M perpetual (`config/universe.toml`): BTC, ETH, ZEC, SOL, XRP, NEAR, 1000PEPE, BNB, DOGE, ENA, UNI,
WLD, SUI, ADA, LINK, AVAX, AAVE, INJ, TAO, FIL (hepsi USDT karşılığı). Kural: coin dayanaklı, stablecoin ve
"Alpha" olmayan, seçimden en az 2 yıl önce listelenmiş ve son 30 günün hacmine göre ilk 20. Seçim 2026-11-16'da
yapıldı (bunun yarattığı riske bkz. [06-sorunlar-ve-riskler.md](06-sorunlar-ve-riskler.md)).

## Binance verisi (20 sembol)

| Veri seti | Çözünürlük | İçerik |
|---|---|---|
| `klines_1m` | 1 dakika | İşlem mumları: OHLC, hacim, işlem sayısı, taker alış hacmi |
| `mark_1m` | 1 dakika | Mark fiyat mumları (OHLC); tasfiye simülasyonunu sürer |
| `funding` | ödeme başına (çoğu 8 saat) | Fonlama oranı ve aralığı |
| `metrics_5m` | 5 dakika | Açık pozisyon, üst hesap ve genel hesap long/short oranları, taker oranı |

Binance arşivleri SHA-256 ile doğrulanarak indirilir, sembol ve ay başına Parquet dosyası olarak
`H:/algoritmic_hyblock_data/parquet/` altında tutulur. Bilinen boşluklar `state/data_quality.md` içindedir.

Binance'te **spot fiyat ve endeks fiyatı yoktur**; `mark_1m` yalnızca mark fiyatıdır.

## Hyblock verisi (yalnızca BTCUSDT ve ETHUSDT)

Sahibin satın aldığı Hyblock arşivinin tamamı **değiştirilmeden** içe aktarıldı: her tablo, borsa, varyant,
sütun ve satır, boş hücreler dahil. Katalog kaydına göre 1.876.974.057 satır var; `python -m lab data hyblock-verify`
çıktısı olan `state/hyblock_verify.md` dosyasında 1.508 anahtarın hepsi kaynağın kendi kataloğuyla `match`.

Kapsam 2023-11-22'den başlar (bazı borsalar daha geç katılır). 20 Hyblock veri seti beş aileye ayrılır:

| Aile | Veri setleri | Not |
|---|---|---|
| Tasfiye | `hb_liquidation` | Gerçekleşmiş zorunlu kapanışlar, dakika ve büyüklük dilimi başına |
| Tasfiye seviyeleri (model) | `hb_liq_levels_count`, `hb_liq_levels_size`, `hb_liquidation_levels`, `hb_liquidation_heatmap` | Hyblock'un geçmiş için sonradan hesapladığı model tahmini |
| Açık pozisyon | `hb_open_interest`, `hb_open_interest_delta` | Dakikalık OI mumu ve değişimi, borsa başına |
| Hacim ve emir defteri | `hb_buy_volume`, `hb_sell_volume`, `hb_volume_delta`, `hb_best_bid_ask`, `hb_bid_ask`, `hb_bid_ask_delta`, `hb_bid_ask_ratio`, `hb_bid_ask_spread` | 2026-11-26'da eklendi; spot borsaları da içerir (ör. `binance_spot`) |
| Fonlama ve konumlanma | `hb_funding_rate`, `hb_global_accounts`, `hb_top_trader_accounts`, `hb_top_trader_positions`, `hb_whale_retail_delta` | 2026-11-26'da eklendi; borsalar arası fonlama ve balina/perakende farkı |

Borsalar şunlardır: Binance, Bybit, OKX ve Deribit perp'leri (USDT/USDC teminatlı `_stable`, coin teminatlı `_coin`),
OKX çeyreklik vadeli (`okx_qtrly`), Hyperliquid ve yeni ailelerde spot piyasalar (`_spot`). İşlem her zaman
Binance USDT-M sözleşmesinde yapılır; diğer borsaların verisi yalnızca sinyal olarak kullanılır.

### Hyblock'u kullanırken bilinmesi gerekenler

- **Kullanılabilirlik zamanı:** Her satırın `available_ts` sütunu, satırın en erken ne zaman kullanılabileceğini
  söyler. Dakikalık seriler bir dakika, saatlik görüntüler bir saat sonra kullanılabilir.
- **Model tahminleri:** Tasfiye seviyeleri ve ısı haritası, Hyblock'un geçmiş tarihler için sonradan hesapladığı
  tahminlerdir. O gün bilinmeyen bilgi içerebilirler. Bunlara dayanan bir strateji bunu mekanizmasında söylemeli
  ve canlı veride yeniden sınanmalıdır.
- **Borsa kompozisyonu değişir:** Bazı borsalar dönem ortasında katılır (ör. `binance_perp_coin` 2023-12,
  `okx_qtrly` ve Hyperliquid 2025-05). "Tüm borsalar toplamı > 100.000" gibi sabit bir eşik bu yüzden zamanla
  kendiliğinden daha sık tetiklenir.
- **Birimler borsaya özeldir:** USD, coin ya da sözleşme olabilir; borsalar arasında dönüştürülmez.
- **Akış ve seviye farkı:** Hacim ve delta akıştır (dakikalar toplanır). OI, derinlik, spread, fonlama ve
  konumlanma seviyedir (toplamak anlamı bozar).

### Yönerge

2026-11-23'ten beri her yeni hipotez en az bir Hyblock veri seti kullanır (`NOTLAR.md`). Yanına başka veri
eklenebilir; Hyblock tablolarının hepsini ya da yalnızca Hyblock'u kullanmak zorunlu değildir. Hyblock verisi yalnızca
BTC ve ETH için olduğundan, Hyblock kullanan bir strateji bugün yalnızca BTCUSDT ve ETHUSDT alıp satar
(`config/data_catalog.md`).

## Yeni veri geldiğinde

Satın alınan her verinin tamamı analiste ulaşır. Sıra şudur:

1. Kaynağın tam envanterini çıkar (uç nokta, coin, borsa, varyant, sütun, tarih).
2. Hepsini ham hâliyle içe aktar. İçe aktarıcı tanımadığı tabloyu atlamaz, hata verir.
3. Kaynağın kataloğuyla satır satır doğrula (`python -m lab data hyblock-verify`).
4. `config/data_catalog.md` dosyasına her veri setini ve sütunu ekle.
5. Doğrulama eşleşmeden "veri hazır" denmez. Bir şeyin dışarıda kalması gerekiyorsa önce sahibine sorulur.

Komutlar: `python -m lab data hyblock-fetch`, `hyblock-import`, `hyblock-verify`, `data check`.

## Bar ve özellik erişimi

Strateji, her bar kapanışında yalnızca o ana kadar bilinen veriyi görür (`lab/harness/bars.py`, `lab/harness/api.py`).
Fonlama yalnızca ödeme anından sonra kapanan barlarda, `metrics_5m` ve Hyblock satırları `available_ts` anından
itibaren görünür. Desteklenen zaman dilimleri 1 dakikadan 1 güne kadardır (`config/system.toml` `[harness]`).
