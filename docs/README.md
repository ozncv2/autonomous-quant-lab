# Proje belgeleri

Bu klasör projeyi ilk kez okuyan birine (insan ya da ajan) sistemi baştan sona anlatır. Kod ayrıntısı için
`README.md` (kök) ve kaynak dosyalar, günlük durum için `STATUS.md` esastır; buradaki belgeler "neden" ve
"nasıl" sorularını cevaplar.

Son güncelleme: 2026-11-30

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
| 10 | [10-antigravity-native-tasarim.md](10-antigravity-native-tasarim.md) | Sabit Hyblock arşivi, ücretsiz ek veri, sürekli native araştırma ve üç dönemde net karlılık esaslı revize plan; henüz runtime uygulaması değildir |

## Bu belgeleri güncel tutmak

- Belgeler elle güncellenir; orkestratör bunlara dokunmaz. Sayılar (hipotez, deneme, kapı geçişi) yazıldığı
  tarihteki durumu gösterir. Güncel sayılar her zaman `STATUS.md` içindedir.
- İnsana ait dosyalar (`config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md`,
  `NOTLAR.md`) burada yalnızca anlatılır; kural değişikliği o dosyalarda yapılır, burada değil.
- Bilinen eksiklerin tek listesi `EKSIKLER.md` dosyasıdır. Buradaki risk ve öneri belgeleri o listenin yerine geçmez.
