# 1. Amaç ve kapsam

## Projenin amacı

Binance USDT-M sürekli vadeli (perpetual) piyasalarında **maliyetler düşüldükten sonra kâr eden, sağlam bir
işlem stratejisi bulmak**. Bunu insan müdahalesi olmadan, kendi kendine çalışan çok ajanlı bir araştırma
döngüsüyle yapmak.

Döngü bir araştırma ekibi gibi çalışır:

1. Analist bir fikir (hipotez) ve onun sınanabilir tarifini (spec) yazar.
2. Geliştirici tarifi strateji koduna çevirir.
3. Harness stratejiyi geçmiş veride sınar ve sonucu kapıya sokar.
4. Analist sonucu okur, fikri öldürür ya da düzeltir.
5. Kapıyı geçen fikir denetçiye, sonra hiç dokunulmamış kilitli veriyle ikinci sınava gider.

**Örnek:** Analist "BTC'de büyük tasfiye dalgası bittikten sonra fiyat geri döner" diye bir fikir yazar.
Geliştirici bunu "tasfiye toplamı şu eşiği aşıp düştüğünde 24 saat long tut" kuralına çevirir. Harness bu kuralı
2023–2026 verisinde ücret, kayma ve fonlama dahil sınar. Sonuç kapı ölçütlerini karşılamazsa fikir mezarlığa
gider ve analist bir sonraki fikre geçer.

## Başarı ölçütü: "demoya hazır" strateji

Bir aday şu dört adımı sırayla geçince **demoya hazır** sayılır ve `research/<H-id>/demoya_hazir.md` dosyası
üretilir:

| Adım | Soru | Nerede |
|---|---|---|
| Araştırma ön elemesi | Araştırma döneminde maliyet sonrası kârlı mı? | `lab/harness/runner.py` |
| Kapı (ilk sınav) | Doğrulama döneminde de kârlı, istikrarlı ve maliyete dayanıklı mı? | `config/gate.toml`, `lab/gate.py` |
| Denetim | Kodda geleceğe bakış ya da tarife aykırılık var mı? | `.claude/agents/auditor.md` |
| İkinci sınav | Hiç görülmemiş kilitli dönemde maliyet sonrası kârlı ve düşüş %25'in altında mı? | `lab/harness/holdout.py` |

Hedef mütevazı ama sağlam bir kârdır. Sahibinin sözüyle kapılar "makul" olmalı, aşırı katı değil. Olağanüstü
iyi görünen bir sonuç önce hata şüphesiyle incelenir.

## Kapsam dışı

- **Demo (kâğıt üzerinde ileri test) ve canlı işlem.** Demoya hazır bir aday bulununca ayrıca konuşulacak.
- **Veriyi 2020'ye uzatmak.** Pencere 3 yıl (2023-11-01 – 2026-11-15) olarak sabit; Hyblock da 3 yıldan eski
  veri vermiyor.
- **Otomatik başlatma (zamanlayıcı).** Turları sahibi kendisi başlatır.
- **Konteyner ya da izolasyon altyapısı (Docker vb.).** Koruma dosya düzeyinde yapılır (bkz. mimari).
- **Veritabanı.** Bütün durum düz dosyalarda (JSON, JSONL, Markdown) tutulur.
- Eski hipotezler yeni kurallarla yeniden koşulmaz.

## Sahibinin temel kararları

| Tarih | Karar |
|---|---|
| 2026-11-15 | Hedef kazanan bir strateji; kapılar makul olsun. Durum saatlik güncellensin, takip dosya tabanlı olsun. |
| 2026-11-15 | İşlem yeri Binance USDT-M. Depo `origin` uzaktan deposuna her döngüde commit ve push yapılabilir. |
| 2026-11-16 | 1 dakikalık mum temel çözünürlük; kaldıraç 100x'e kadar; 10.000 USDT kâğıt sermaye; Binance VIP 0 ücretleri. |
| 2026-11-16 | Evren: hacme göre ilk 20 Binance USDT-M sözleşmesi (`config/universe.toml`). |
| 2026-11-16 | Pratik kurulum: Docker yok. Planı Claude yazar, kodu Codex yazar. |
| 2026-11-19 | Analist kod yazmaz, betik çalıştırmaz, veri analizi yapmaz (`NOTLAR.md`). |
| 2026-11-22 | Kapsam "demoya hazır strateji"; ikinci sınav onaylandı: kilitli dönemde net kâr > 0 ve düşüş ≤ %25, Sharpe şartı yok. |
| 2026-11-23 | Yeni hipotezler en az bir Hyblock veri seti kullanır (`NOTLAR.md`). |
| 2026-11-26 | Hyblock yönergesi netleştirildi: yanına başka veri eklenebilir, Hyblock tablolarının hepsini ya da yalnızca Hyblock'u kullanmak zorunlu değil. |
| Sürekli | Satın alınan verinin tamamı ham hâliyle sisteme girer; hiçbir parça sormadan atılmaz ya da özetlenmez. |
| Sürekli | Kota sıfırlanması beklenmez; tur istenince hemen başlatılır. |

## Kim ne yapar

- **Sahip (insan):** Turları başlatır, kuralları ve eşikleri belirler (`config/*.toml`, `config/data_catalog.md`,
  `NOTLAR.md`), veri satın alır. Ondan iş istenmez, yalnızca karar sorulur.
- **Ajanlar:** Fikir üretir, kod yazar, denetler. İnsana ait dosyalara yazamaz, kilitli veriyi okuyamaz.
- **Deterministik kod (`lab/`):** Sıradaki işi seçer, backtest yapar, kapıyı uygular, ikinci sınavı yürütür,
  durum raporunu yazar. Bu kodu yalnızca insan ya da onun yönlendirdiği geliştirme oturumu değiştirir.
