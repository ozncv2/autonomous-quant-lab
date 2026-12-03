# Proje belgeleri

Bu klasör projeyi ilk kez okuyan birine (insan ya da ajan) sistemi baştan sona anlatır. Kod ayrıntısı için
`README.md` (kök) ve kaynak dosyalar kullanılır. B'nin canlı işletim durumu `lab native doctor/status`,
araştırma kayıtları `STATUS.md` ile okunur; tarihsel A kayıtları B'nin çalıştığı kanıtı değildir.

Son güncelleme: 2026-12-03

`antigravity-native` branch'ini çalıştırmak için [güncel tek controller işletim sözleşmesini](14-antigravity-otonom-isletim.md) ve [tek devam prompt'unu](../ANTIGRAVITY_START.md) okuyun. Varsayılan `execution_mode=controller`, tek normal Gemini konuşması ve sınırlı custom worker kullanır; altı ayrı App projesi kurmaz. Belgeler 1–9 ortak çekirdek/A geçmişidir. Belgeler 10, 11 ve 13 eski lane mimarisini korur; bunlardaki model/izin/konuşma kurulum adımları controller moduna uygulanmaz. Sabit Hyblock arşivi ve üç dönemde net karlılık hedefleri belge 14'te korunur.

| Sıra | Belge | Ne anlatır |
|---|---|---|
| 1 | [01-amac-ve-kapsam.md](01-amac-ve-kapsam.md) | Projenin amacı, başarı ölçütü, kapsam dışı olanlar, sahibinin kararları |
| 2 | [02-mimari.md](02-mimari.md) | Bileşenler, roller, bir turun akışı, hipotez yaşam döngüsü, dosya tabanlı durum |
| 3 | [03-veri.md](03-veri.md) | Veri setleri, dönemler, Hyblock arşivi, veri kuralları |
| 4 | [04-backtest-ve-kapi.md](04-backtest-ve-kapi.md) | Simülasyon, maliyet modeli, kapı ölçütleri, ikinci sınav |
| 5 | [05-gecmis-ve-sonuclar.md](05-gecmis-ve-sonuclar.md) | Kronoloji ve şu ana kadar denenen 26 fikrin sonucu |
| 6 | [06-sorunlar-ve-riskler.md](06-sorunlar-ve-riskler.md) | Neden henüz strateji bulunamadı, bilinen sınırlar ve riskler |
| 7 | [07-iyilestirmeler-ve-yol-haritasi.md](07-iyilestirmeler-ve-yol-haritasi.md) | Yapılan iyileştirmeler, öneriler ve sıradaki adımlar |
| 8 | [08-isletim.md](08-isletim.md) | Turları başlatma, durdurma, durum okuma, kota ölçümü |
| 9 | [09-sozluk.md](09-sozluk.md) | Belgelerde ve kayıtlarda geçen kavramların tek adları |
| 10 | [10-antigravity-native-tasarim.md](10-antigravity-native-tasarim.md) | Araştırma hedeflerinin önceki tasarımı; altı lane işletimi controller için güncel değildir |
| 11 | [11-antigravity-baslatma.md](11-antigravity-baslatma.md) | Eski lanes modu kurulum referansı; güncel başlangıç belge 14'tedir |
| 12 | [12-antigravity-dogrulama.md](12-antigravity-dogrulama.md) | Önceki teslimin tarihli test kaydı; yeni kodun veya canlı App'in doğrulaması değildir |
| 13 | [13-antigravity-son-adimlar.md](13-antigravity-son-adimlar.md) | Önceki altı proje native kabulünün tarihsel devam kılavuzu |
| 14 | [14-antigravity-otonom-isletim.md](14-antigravity-otonom-isletim.md) | Güncel tek controller, gerçek native başlangıç, sınırlı worker, bakım/commit/push ve sürekli araştırma |
| 15 | [15-uzaktan-vm-baglanti-ve-takip.md](15-uzaktan-vm-baglanti-ve-takip.md) | Başka bilgisayardan GCP VM'e (IAP SSH / Antigravity SSH / tarayıcı / GitHub) bağlanma ve ilerleme takibi |

## Bu belgeleri güncel tutmak

- Araştırma worker'ları belgeleri düzenlemez; yetkili B bakım akışı kod değişikliğiyle ilgili işletim belgesini güncelleyebilir.
  Sayılar yazıldıkları tarihin kayıtlarıdır; canlı servis ve native kabul için `lab native status` kullanılır.
- İnsana ait dosyalar (`config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md`,
  `NOTLAR.md`) burada yalnızca anlatılır; kural değişikliği o dosyalarda yapılır, burada değil.
- `EKSIKLER.md` tarihsel/ürün sınırlamalarını taşır; içindeki eski A maddeleri B için yeni kurulum engeli sayılmaz.
  Canlı bakım olayları `lab native maintenance status` ile, kurulum eksikleri doctor ile okunur.
