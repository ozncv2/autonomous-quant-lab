# algoritmic_hyblock

Otonom çalışan, çok ajanlı bir algoritmik trade araştırma sistemi (Binance USDT-M perp). Orkestratör (`python -m lab cycle`) her adımda sıradaki tek işi çalıştırır; analist, geliştirici ve denetçi ajanlarının rolleri `.claude/agents/` altında, görev komutları `prompts/` altındadır. Projenin amacı, mimarisi, geçmişi, riskleri ve yol haritası `docs/` altında anlatılır (başlangıç: `docs/README.md`).

## "Son durum ne?" sorulduğunda

Hiçbir dosyayı değiştirmeden şunları okuyup Türkçe, kısa bir özet çıkar:

1. `STATUS.md` içinden durum satırını, sayaçları, sıradaki işi, kapıyı geçen ve demoya hazır adayları (`accepted`) ve uyarıları oku. Durum satırı `ÇALIŞIYOR`, `DURAKLADI` (kota ya da hata beklemesi), `BOŞTA` (çalışan tur yok; son çalışmanın nasıl bittiği yazar) ya da `DURDURULDU` (STOP dosyası var) olur. `ÇALIŞIYOR` yazarken başındaki "Son güncelleme" saati bir saatten eskiyse sistemin takılmış olabileceğini söyle.
2. `state/events.jsonl` dosyasının son 50 satırı: son döngülerde ne oldu, hata ve fren (`error`, `brake`) olayları.
3. `state/decisions.jsonl` son 10 satırı ve `state/summary.md`: analistin son kararları ve araştırma yönü.
4. `git log --oneline -20`: her döngü bir commit.
5. Gerekirse ilk sınav için `research/<H-id>/results/`, demoya hazır adaylar için `research/<H-id>/demoya_hazir.md` ve veri sorunları için `state/data_quality.md` dosyalarına bak.
6. `EKSIKLER.md` dosyasını oku ve açık madde sayısını özete yaz. «Eksiksiz» ifadesini yalnızca açık madde kalmadığında kullan.

Sistemin durumunu, son 24 saatteki hipotez ve deneme sayısını, kapıyı geçen en iyi adayın doğrulama Sharpe'ını, getirisini ve en büyük düşüşünü, demoya hazır adayları, öldürülen fikirleri ve nedenlerini, hataları veya duraklamaları ve analistin şu anki yönünü özetle.

## Turları başlatmak

`python -m lab run --tours N` ile N tur çalıştır. Windows'ta arka planda başlatmak için `scripts\run_tours.cmd N` kullan: çalışma görünmez bir pencerede koşar, terminal ya da uygulama kapansa da sürer; günlüğü `H:\algoritmic_hyblock_data\logs\run.log`.
Kökte `STOP` dosyası oluşturmak çalışmayı bir sonraki döngüden önce bitirir. Yeniden başlatmadan önce dosyayı sil.

## Kurallar

- `config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md` ve `NOTLAR.md` insana aittir.
- Kilitli test verisi (`H:/algoritmic_hyblock_locked`) yalnızca kapı tarafından okunur; ajanlar ve keşif betikleri asla okumaz.
- Proje tamamen `H:` SSD'de çalışır; `G:` HDD'ye hiçbir dosya, veri, önbellek ya da geçici çıktı yazılmaz ve oradan okunmaz.

## Yeni veri geldiğinde (satın alınan her veri)

Alınan her verinin tamamı analiste eksiksiz ulaşır. Hiçbir tablo, borsa, varyant, sütun, satır ya da tarih aralığı sormadan atılmaz, birleştirilmez veya özetlenmez; hangi verinin kullanılacağına analist karar verir. Özet özellikler istenirse ham verinin yanına eklenir, onun yerine geçmez.

1. Önce kaynağın tam envanterini çıkar: her uç nokta, coin, borsa, varyant, sütun ve tarih aralığı. Kaynağın kendi kataloğu ya da manifesti varsa onu kullan.
2. Hepsini ham hâliyle içe aktar. İçe aktarıcı tanımadığı bir tabloyu ya da coini atlamaz, hata verir.
3. Kaynağın kataloğuyla karşılaştırarak doğrula: satır sayıları her anahtar için birebir eşleşmeli. Hyblock için `python -m lab data hyblock-verify`.
4. `config/data_catalog.md` dosyasına her veri setini ve her sütunu ekle.
5. Doğrulama eşleşmeden kullanıcıya "veri hazır" ya da "%100" deme. Bir şeyin dışarıda kalması gerekiyorsa önce kullanıcıya sor.

Hyblock'un yeni dosyaları için: `python -m lab data hyblock-fetch` (Drive'dan indirir ve SHA256 ile doğrular), `python -m lab data hyblock-import`, `python -m lab data hyblock-verify`, `python -m lab data check`.
