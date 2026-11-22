# algoritmic_hyblock

Otonom çalışan, çok ajanlı bir algoritmik trade araştırma sistemi (Binance USDT-M perp). Orkestratör (`python -m lab cycle`) her adımda sıradaki tek işi çalıştırır; analist, geliştirici ve denetçi ajanlarının rolleri `.claude/agents/` altında, görev komutları `prompts/` altındadır.

## "Son durum ne?" sorulduğunda

Hiçbir dosyayı değiştirmeden şunları okuyup Türkçe, kısa bir özet çıkar:

1. `STATUS.md`: sayaçlar, sıradaki iş, kapıyı geçen adaylar, uyarılar. Başındaki "Son güncelleme" saati bir saatten eskiyse sistemin durmuş olabileceğini söyle.
2. `state/events.jsonl` dosyasının son 50 satırı: son döngülerde ne oldu, hata ve fren (`error`, `brake`) olayları.
3. `state/decisions.jsonl` son 10 satırı ve `state/summary.md`: analistin son kararları ve araştırma yönü.
4. `git log --oneline -20`: her döngü bir commit.
5. Gerekirse kapıyı geçen ya da kalan sonuçlar için `research/<H-id>/results/` ve veri sorunları için `state/data_quality.md`.
6. `EKSIKLER.md` dosyasını oku ve açık madde sayısını özete yaz. «Eksiksiz» ifadesini yalnızca açık madde kalmadığında kullan.

Özette şunlar olsun: sistem çalışıyor mu, son 24 saatte kaç hipotez ve deneme, kapıyı geçen var mı (en iyi adayın doğrulama Sharpe'ı, getirisi, en büyük düşüşü), öldürülen fikirler ve nedenleri, hatalar veya duraklamalar, analistin şu anki yönü.

## Turları başlatmak

`python -m lab run --tours N` ile N tur çalıştır. Windows'ta arka planda başlatmak için `scripts\run_tours.cmd N` kullan.
Kökte `STOP` dosyası oluşturmak çalışmayı bir sonraki döngüden önce bitirir. Yeniden başlatmadan önce dosyayı sil.

## Kurallar

- `config/gate.toml`, `config/universe.toml`, `config/data.toml` ve `config/data_catalog.md` insana aittir.
- Kilitli test verisi (`G:/algoritmic_hyblock_locked`) yalnızca kapı tarafından okunur; ajanlar ve keşif betikleri asla okumaz.
