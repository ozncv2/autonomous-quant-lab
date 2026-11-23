# algoritmic_hyblock

Otonom çalışan, çok ajanlı bir algoritmik trade araştırma sistemi (Binance USDT-M perp). Orkestratör (`python -m lab cycle`) her adımda sıradaki tek işi çalıştırır; analist, geliştirici ve denetçi ajanlarının rolleri `.claude/agents/` altında, görev komutları `prompts/` altındadır.

## "Son durum ne?" sorulduğunda

Hiçbir dosyayı değiştirmeden şunları okuyup Türkçe, kısa bir özet çıkar:

1. `STATUS.md` içinden sayaçları, sıradaki işi, kapıyı geçen ve demoya hazır adayları (`accepted`) ve uyarıları oku. Başındaki "Son güncelleme" saati bir saatten eskiyse sistemin durmuş olabileceğini söyle.
2. `state/events.jsonl` dosyasının son 50 satırı: son döngülerde ne oldu, hata ve fren (`error`, `brake`) olayları.
3. `state/decisions.jsonl` son 10 satırı ve `state/summary.md`: analistin son kararları ve araştırma yönü.
4. `git log --oneline -20`: her döngü bir commit.
5. Gerekirse ilk sınav için `research/<H-id>/results/`, demoya hazır adaylar için `research/<H-id>/demoya_hazir.md` ve veri sorunları için `state/data_quality.md` dosyalarına bak.
6. `EKSIKLER.md` dosyasını oku ve açık madde sayısını özete yaz. «Eksiksiz» ifadesini yalnızca açık madde kalmadığında kullan.

Sistemin durumunu, son 24 saatteki hipotez ve deneme sayısını, kapıyı geçen en iyi adayın doğrulama Sharpe'ını, getirisini ve en büyük düşüşünü, demoya hazır adayları, öldürülen fikirleri ve nedenlerini, hataları veya duraklamaları ve analistin şu anki yönünü özetle.

## Turları başlatmak

`python -m lab run --tours N` ile N tur çalıştır. Windows'ta arka planda başlatmak için `scripts\run_tours.cmd N` kullan: çalışma görünmez bir pencerede koşar, terminal ya da uygulama kapansa da sürer; günlüğü `G:\algoritmic_hyblock_data\logs\run.log`.
Kökte `STOP` dosyası oluşturmak çalışmayı bir sonraki döngüden önce bitirir. Yeniden başlatmadan önce dosyayı sil.

## Kurallar

- `config/gate.toml`, `config/universe.toml`, `config/data.toml` ve `config/data_catalog.md` insana aittir.
- Kilitli test verisi (`G:/algoritmic_hyblock_locked`) yalnızca kapı tarafından okunur; ajanlar ve keşif betikleri asla okumaz.
