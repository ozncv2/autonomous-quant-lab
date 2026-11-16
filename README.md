# Algoritmic Hyblock

Binance USDT-M vadeli işlemleri için sürekli strateji araştırmasının temel sözleşme katmanı. Phase 0; hipotez ve spesifikasyon kayıtlarını, dosya güvenliğini, benzerlik denetimini, yaşam döngüsünü ve deterministik kabul kapısını sağlar. Backtest motoru, veri indirme ve LLM çağrıları sonraki aşamalardadır.

| Yol | Amaç |
|---|---|
| `config/` | Sistem ayarları ve insanın belirlediği kabul eşikleri |
| `lab/` | Veri sözleşmeleri, kayıt işlemleri ve komut satırı |
| `schemas/` | Üretilen JSON Schema dosyaları |
| `templates/` | Doğrulanabilir örnek kayıtlar |
| `research/` | Hipotezler, sürümlü spesifikasyonlar ve sonuçlar |
| `state/` | Eklemeli günlükler, dersler ve kilit |
| `STATUS.md` | Dosyalardan yeniden üretilen sistem özeti |
| `NOTLAR.md` | İnsanın yönergeleri ve onayları |
| `STOP` | Varlığı durma isteğini gösterir; bu aşamada yalnızca görüntülenir |

`config/gate.toml` insana aittir; ajanlar değiştirmez. Piyasa verileri depo dışında `G:/algoritmic_hyblock_data` dizininde tutulur. Kilitli veri yolu `G:/algoritmic_hyblock_locked` olarak ayarlıdır.

Komutları depo kökünde mevcut sanal ortamın Python'u ile çalıştırın; paket kurulumu gerekmez:

```powershell
# JSON Schema dosyalarını üretir.
.\.venv\Scripts\python -m lab export-schemas
# JSON dosyasını veya JSONL satırlarını doğrular; --type NAME isteğe bağlıdır.
.\.venv\Scripts\python -m lab validate templates\hypothesis_card.example.json
# Hipotezi kaydeder ve kimliğini yazdırır.
.\.venv\Scripts\python -m lab register templates\hypothesis_card.example.json
# Sıradaki spesifikasyon sürümünü ekler.
.\.venv\Scripts\python -m lab add-spec templates\spec.example.json
# Gerekçeli durum geçişini uygular; --actor varsayılanı cli'dır.
.\.venv\Scripts\python -m lab transition H-0001 parked --reason "İnsan değerlendirmesi bekleniyor"
# Benzer kayıtları ve mezarlık girdilerini gösterir.
.\.venv\Scripts\python -m lab similar templates\hypothesis_card.example.json
# Sıradaki aktörü ve hipotezi gösterir.
.\.venv\Scripts\python -m lab next
# STATUS.md dosyasını yeniler.
.\.venv\Scripts\python -m lab status
# Kimliği ayırmadan sıradaki değeri gösterir (H, D, R, Q, L, RC).
.\.venv\Scripts\python -m lab new-id H
# Testleri çalıştırır.
.\.venv\Scripts\python -m pytest
```

Zamanlar UTC ve `Z` son ekiyle saklanır. Durum raporu İstanbul saatini de gösterir. Çıkış kodları: `0` başarı, `1` doğrulama/kullanım hatası, `2` kural nedeniyle ret.
