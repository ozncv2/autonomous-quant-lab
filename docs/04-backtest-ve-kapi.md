# 4. Backtest ve kapı

## Strateji sözleşmesi

Strateji bir Python modülüdür (`research/<H-id>/strategy_v<N>.py`). Her bar kapanışında, o ana kadar bilinen
veriyle her sembol için bir **hedef ağırlık** üretir (`lab/harness/api.py`, örnek `templates/strategy.example.py`).
Ağırlık 0,5 demek "sermayenin yarısı kadar long", −0,5 "yarısı kadar short" demektir.

Harness ağırlığı **bir sonraki barın açılışında** uygular. Gün içi stop, limit emir ya da seçilmiş dolum fiyatı
yoktur. Spec bu yüzden her kuralı bar kapanışında karar ve sonraki açılışta işlem olarak yazmak zorundadır.

Bir spec'in birden çok **kolu** olur: önceden seçilmiş bir **ileri aday**, ona yakın parametreli kollar ve fikrin
gerçekten işe yarayıp yaramadığını ayırmak için **kontrol kolları** (plasebo). Örneğin H-0025'te ileri aday
`guclu`, kontrol kolu Hyblock kullanmayan ve yalnızca fiyata bakan `fiyat` koluydu.

## Simülasyon (`lab/harness/simulate.py`)

- **Çapraz teminat:** Tek hesap, 10.000 USDT başlangıç sermayesi. Ağırlıkların mutlak toplamı spec'teki kaldıracı
  aşamaz (en çok 100x). Sembol başına Binance kaldıraç dilimleri uygulanır.
- **Getiri:** Pozisyon, bir barın açılışından sonrakinin açılışına kadar tutulur.
- **Eksik bar:** Verisi olmayan barda işlem yapılamaz. Mevcut pozisyon korunur, fiyat hareketi boşluktan sonraki
  ilk aralığa yazılır.
- **Ücret ve kayma:** Her birim ciro için taker ücreti %0,05 ve 2 bps kayma (`config/system.toml` `[trading]`).
  Maker ücreti kullanılmaz, çünkü dolum modeli yoktur.
- **Fonlama:** Her ödeme, ödeme anında elde tutulan pozisyona yazılır. Bar açılışıyla aynı ana düşen ödemeyi,
  o açılışta yapılan işlemden önceki pozisyon öder (2026-11-26'da düzeltildi).
- **Tasfiye:** Bar içindeki en kötü mark fiyatıyla bakım teminatı hesaplanır. Teminat yetmezse hesap tasfiye edilir,
  %0,5 tasfiye ücreti alınır ve sonraki barlar sıfırlanır.

### Maliyet aritmetiği

| İşlem | Gidiş-dönüş maliyet | ×1,5 stres altında |
|---|---|---|
| Tek bacak (al-sat) | 2 × (5 + 2) = **14 bps** | 21 bps |
| Korunmalı çift (ör. ETH long, BTC short) | 4 × 7 = **28 bps** | 42 bps |

Bir fikrin maliyet öncesi kazancı bu eşiklerin rahatça üstünde olmalıdır. Analistin özetindeki kural
"beklenen kenar maliyetin en az ~2 katı" şeklindedir (`state/summary.md`).

## Ölçüm sırası (`lab/harness/runner.py`)

1. **Sızıntı denetimi:** Kod AST ile taranır, veri farklı noktalardan kesilerek geçmişe dönük sonuç değişimi aranır.
2. **Araştırma ön elemesinde** stratejiye araştırma barları verilir. İlk doğrulama açılışı yalnız sınırdaki değerleme ve
   fonlama için kullanılır. Araştırma net getirisi eşiği karşılamazsa doğrulama ve stres metrikleri üretilmez.
3. **Doğrulama ve stres:** Ön elemeyi geçen kol doğrulama döneminde koşulur, ayrıca maliyet ×1,5 ve 1 bar ek
   gecikmeyle yeniden koşulur.
4. **Kapı:** Her kol kapıdan geçirilir; sonuç kartı `research/<H-id>/results/RC-*.json` dosyasına yazılır.

Sonuç kartında `trades` sembol bazında girişleri, `closed_trades` ise ilgili dönemde kapanan işlemleri sayar.
Kazanma oranı ve profit factor kapanış dönemine yazılır. Açık pozisyonların dönem sonu piyasa değeri portföy
getirisine yansır. Giriş barları, portföyün sıfır maruziyetten çıkışları ve kâr yoğunlaşması teşhis alanlarıdır.

## Kapı ölçütleri (`config/gate.toml`, insana ait)

Bütün ölçütler ücret, kayma ve fonlama düşüldükten sonraki net sonuçlara uygulanır.

| Ölçüt | Eşik |
|---|---|
| Araştırma net getirisi | > 0 |
| Doğrulama net getirisi | > 0 |
| Doğrulama Sharpe | ≥ 1,0 |
| Doğrulama Sharpe / araştırma Sharpe | ≥ 0,5 |
| En büyük düşüş (iki dönemin büyüğü) | ≤ %25 |
| Ekonomik gözlem yeterliliği | Spec’te dönem bazında önceden belirlenir |
| Doğrulama belirsizliği | Zaman bloklarına ve seçim sayısına göre değerlendirilir |
| Maliyet ×1,5 ile doğrulama net getirisi | > 0 |
| 1 bar gecikmeyle korunan kâr oranı | ≥ 0,5 |
| En iyi ay çıkarılınca doğrulama net getirisi | > 0 |

Yeni spec, aday olabilecek varyantları ve bunların sırasını, ekonomik gözlem birimini, zaman bloğu uzunluğunu,
dönemsel örneklem alt sınırlarını ve aile düzeyindeki hata bütçesini doğrulamadan önce kaydeder. Terfi sırasındaki
ilk geçen aday denetimden geçer. Kontrol kolları ölçülür ve karşılaştırmaya girer. Terfi yetkisi spec’teki listeye
bağlıdır. Tarihsel kartlar önceki kapı semantiğiyle okunabilir.

Bağımlılık süresi kadar gruplanan UTC getiri bloklarının işaretiyle tek taraflı sınama yapılır. Aynı ekonomik
olayın bacaklara ayrılması örneklemi büyütmez. Blok uzunluğunun gerekçesi spec’e yazılır, bloklar arası işaret
bağımsızlığı varsayımdır. Karar, aynı geliştirme penceresinde kayıtlı denemeleri içeren bir çoklu sınama
düzeltmesi kullanır. Deflated Sharpe tanı alanı olarak saklanır.

Aday seçimini etkileyen depo dışı bir tarama için operatör `python -m lab record-exploration <dosya.json>` komutuyla
`scan_id`, `start`, `end`, `trials` ve `description` alanlarını kaydeder. Tarihler UTC günleridir. Her bağımsız tarama
aynı kimlikle bir kez kaydedilir. Seçim cezası kayıtlı denemelere dayanır.

## İkinci sınav (`lab/harness/holdout.py`)

Doğrulama ve denetim strateji kaynağı, spec, parametreler, motor, ölçüm ayarları ve SHA-256 ile mühürlenmiş
piyasa verisine bağlı bir aday kimliği kullanır. Önceki veri paketleri yerel `python -m lab data seal` komutuyla
mühürlenir. Onaydan sonra değişen aday sınava giremez. Daha sonra gelen kilitli dosyalar, önceden kaydedilmiş
dosyaların kimliğini koruyarak paketi tamamlar.

Bağımsız sınav yeni bir UTC döneminde yapılır. `config/data.toml` içinde `zones.evaluation_start` ve `window.end`
aday doğrulamasından önce sabitlenir. Evren seçimi, denetim ve terfi sınavın başlangıcından önce tamamlanır.
Önceki sınavlarla ve kayıtlı keşifle çakışan pencereler reddedilir. Eski aylara uygulanan kilit sınırı korunur.
Sistem dönem tamamlanana kadar bekler. Operatör gerekli yerel Parquet dosyalarını içe aktardığında sınav
maliyet sonrası getiri, düşüş, örneklem ve belirsizlik ölçütlerini uygular.

Geçerse hipotez `accepted` olur ve `research/<H-id>/demoya_hazir.md` yazılır. Geçemezse `rejected` olur.
`holdout_v<N>.json` dosyası tamamlanmış sınavı kaydeder ve sürecin tekrar fiyat ölçmeden devam etmesini sağlar.

## Bilinen sadeleştirmeler

- Fiyat hareketiyle kayan ağırlıkların yeniden dengeleme maliyeti hesaplanmaz; yalnızca hedef ağırlık değişimi
  ücretlendirilir (hafif iyimser).
- Kaldıraç dilimleri anlık sermaye yerine başlangıç sermayesiyle hesaplanır.
- Kayma sabittir (2 bps); piyasa etkisi ve kısmi dolum yoktur.
- Doğrulama dönemi 10 aydır: hiç kenarı olmayan bir kol da kapıyı küçük bir olasılıkla geçebilir (`EKSIKLER.md`
  bunu %8'e kadar kabul eder). İkinci sınav yalnızca net kâr > 0 istediği için kenarı olmayan bir aday onu da
  kabaca üçte bir olasılıkla geçebilir. Bu iki olasılık çarpılınca hata payı düşer ama sıfır olmaz.
