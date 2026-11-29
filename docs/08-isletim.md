# 8. İşletim

Bütün komutlar depo kökünde (`H:\github\algoritmic_hyblock`), sanal ortamın Python'uyla çalışır.

## Turları başlatmak

Arka planda, görünmez bir pencerede N tur başlatmak için:

```powershell
scripts\run_tours.cmd 5
```

Süreç WMI ile başlatıldığı için terminal ya da uygulama kapansa da çalışmaya devam eder. Günlük
`H:\algoritmic_hyblock_data\logs\run.log` dosyasına eklenir: başta `RUN START: pid …, N tur`, sonda `RUN DONE: N tur`
satırı yazılır. Her adım bir satır bırakır (adım, hipotez, sonuç, süre).

Ön planda çalıştırmak ya da tek adım atmak için:

```powershell
.\.venv\Scripts\python -m lab run --tours 5
```

```powershell
.\.venv\Scripts\python -m lab cycle
```

`lab run`, istenen sayıda hipotez dinlenmeye (öldürülme, ret ya da kabul) ulaşana kadar adımları çalıştırır. Her
adım ayrı bir Python sürecidir. Kota sıfırlanması beklenmez: tur istenince hemen başlatılır.

## Durdurmak

Kökte `STOP` adlı bir dosya oluşturmak, çalışmayı bir sonraki adımdan önce bitirir (`RUN STOPPED: STOP dosyası var`).
Yeniden başlatmadan önce dosya silinir. Yarıda kesilen bir adım bir sonraki çalıştırmada otomatik kapatılır.

## Duraklamalar

- **Kota dolduğunda:** Ajan kota sınırına takılırsa sistem sınırın açılacağı saate (bilinmiyorsa 30 dakika) kadar
  duraklar ve sonra kendiliğinden devam eder (`state/pause.json`).
- **Ardışık hata:** Aynı adım art arda 3 kez başarısız olursa (`state/failures.json`): yeni hipotez adımıysa sistem
  60 dakika duraklar; belirli bir hipotezin adımıysa o hipotez kenara alınır (`parked`) ya da spec'e geri döner,
  döngü diğer işlerle sürer.
- Döngü yeniden başlarken **yarım yazımları** durum kilidi altında kontrol eder.
  Eksik satırın özgün baytları aynı dizindeki `*.interrupted-*.tail` dosyasına alınır. Yarım kalan spec kaydı
  spec, kart ve tek `spec_added` olayını tamamlayarak devam eder.
- **Kilit:** Başka bir çalıştırma kilidi tutuyorsa yeni çalıştırma bekler. Kilidi tutan süreç ölmüşse kilit hemen
  bayat sayılır.

## Durumu okumak

- `STATUS.md`: durum satırı, sayaçlar, sıradaki iş, kapıyı geçen ve demoya hazır adaylar, son kararlar, uyarılar.
  Her adımda, çalışma bitince ve `python -m lab status` ile yenilenir. Durum satırı şunlardan biridir:

  | Durum | Anlamı |
  |---|---|
  | `ÇALIŞIYOR (N tur, başlangıç …)` | `lab run` süreci yaşıyor |
  | `DURAKLADI (çalışma sürüyor, devam …)` | Süreç yaşıyor ama kota ya da hata beklemesinde |
  | `BOŞTA (son çalışma … bitti: …)` | Çalışan tur yok; son çalışmanın nasıl bittiği yazar |
  | `BOŞTA (son çalışma yarıda kesildi, …)` | Süreç bitiş kaydı yazamadan sona erdi (kapanma, çökme) |
  | `DURDURULDU (STOP dosyası var)` | Kökte `STOP` dosyası var |

  Karar `state/run.json` dosyasına dayanır: `lab run` başlarken buraya süreç kimliğini, bitince sonucu yazar (git'e
  girmez). `ÇALIŞIYOR` yazarken "Son güncelleme" bir saatten eskiyse süreç takılmış olabilir.
- `state/events.jsonl`: bütün olaylar; `error` ve `brake` olayları sorun gösterir.
- `state/decisions.jsonl` ve `state/summary.md`: analistin son kararları ve araştırma yönü.
- `git log --oneline -20`: her adım bir commit'tir (`cycle <adım> <H-id>: ok`).
- `EKSIKLER.md`: açık eksik sayısı.

"Son durum ne?" sorusunun cevap sırası `CLAUDE.md` içinde tanımlıdır.

## Kota ölçümü

Sahibi yalnızca 5 saatlik ve haftalık kota yüzdeleriyle ilgilenir; fiyat ve token sayısı raporlanmaz.

- **Claude:** Masaüstü uygulamasının kullanım bilgisi (5 saatlik, haftalık, model başına haftalık).
- **Codex:**

```powershell
& "$HOME\.claude\skills\delegate\scripts\route.ps1" status
```

Tur öncesi ve sonrası ölçülür; tur içine bir sıfırlanma düşerse fark yanıltıcıdır ve raporda bu not düşülür.
`hesap1` sahibinin kişisel Codex hesabıdır ve 5 saatlik kullanımı %80'e ulaşınca seçilmez. Bu sınır değiştirilmez.

## Veri komutları

```powershell
.\.venv\Scripts\python -m lab data download
```

```powershell
.\.venv\Scripts\python -m lab data check
```

```powershell
.\.venv\Scripts\python -m lab data hyblock-fetch
```

```powershell
.\.venv\Scripts\python -m lab data hyblock-import
```

```powershell
.\.venv\Scripts\python -m lab data hyblock-verify
```

Ayrıntılar kök `README.md` ve [03-veri.md](03-veri.md) içindedir.

## Hipotez ve backtest komutları

```powershell
.\.venv\Scripts\python -m lab next
```

```powershell
.\.venv\Scripts\python -m lab leakcheck H-0001
```

```powershell
.\.venv\Scripts\python -m lab backtest H-0001
```

`backtest` kilitli veriyi hiçbir zaman okumaz. Diğer komutlar için `python -m lab --help`.

## Testler

```powershell
.\.venv\Scripts\python -m pytest
```

Tam paket birkaç dakika sürer (2026-11-29'da 555 test). Tur sürerken `lab/` kodunu değiştirmeyin; değişiklik
yapılacaksa önce `STOP` ile çalışmayı durdurun.

## Değişmez kurallar

- `config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md` ve `NOTLAR.md` insana aittir.
- Kilitli veri (`H:/algoritmic_hyblock_locked`) yalnızca ikinci sınav tarafından okunur; ajanlar ve keşif betikleri
  asla okumaz.
- Proje tamamen H: SSD'de çalışır; G: HDD'ye hiçbir dosya, veri, önbellek ya da geçici çıktı yazılmaz ve oradan
  okunmaz.
- Satın alınan veri sormadan kısılmaz, birleştirilmez ya da özetlenmez.
- Bu projede her adımdan sonra commit ve push yapılabilir.
