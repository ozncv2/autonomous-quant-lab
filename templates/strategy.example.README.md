# Strateji sözleşmesi

Her sürüm `research/<H-id>/strategy_v<N>.py` dosyasında bulunur.
`TIMEFRAME`, `config/system.toml` içindeki harness listesinden seçilir.
`DATASETS` isteğe bağlı `funding` ve `metrics_5m` girdilerini içerir.
`SYMBOLS = None`, önce spec sembollerini, sonra sabit evreni kullanır.
Kline ve mark verileri her zaman yüklenir.
Fonlama her pozisyona harness tarafından her zaman uygulanır; `funding` yalnızca sinyalde kullanılacaksa `DATASETS` içine yazılır.

`target_weights(ctx, params)` bir pandas DataFrame döndürür.
İndeks int64 UTC milisaniye bar açılışlarıdır; `ctx.index` alt kümesidir.
Sütunlar `ctx.symbols` alt kümesidir. Eksik ağırlıklar sıfır sayılır.
Toplam mutlak ağırlık `spec.leverage` değerini aşamaz.
`2.0` ağırlık, özkaynağın iki katı büyüklükte uzun pozisyon demektir.
Örnek parametreler: `threshold=0.0001`, `leverage_per_symbol=0.1`.

Bar k ağırlığı, yalnızca o bar kapanışına kadar bilinen verilerle belirlenir.
Bu ağırlık k+1 barının açılışında uygulanır; aynı barda işlem yapılmaz.
Funding, ödeme zamanı bar kapanışından kesin olarak önceyse görünür.
Metrikler `available_ts <= bar_close_ts` olduğunda görünür.
Fiyatlar ve özellikler `ctx` içindedir; çerçeveleri salt okunur kabul edin.
Funding için `ctx.funding_rate` ve `ctx.funding_interval_hours` kullanılır.
Metrikler `ctx.metric("oi")` gibi çağrılır; ilgili DATASETS girdisi gerekir.
Gelecek kaydırma, geriye doldurma ve tüm seriyle normalizasyon kullanmayın.
Harness statik kontrol ve kesilmiş veriyle sonuç eşitliği kontrolü uygular.
Holdout bu aşamada okunmaz.
