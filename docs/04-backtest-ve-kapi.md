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
2. **Araştırma ön elemesi:** Kol araştırma döneminde maliyet sonrası kâr etmiyorsa doğrulama dönemi hiç
   hesaplanmaz ("screened out"). Böylece doğrulama dönemi gereksiz yere tüketilmez.
3. **Doğrulama ve stres:** Ön elemeyi geçen kol doğrulama döneminde koşulur, ayrıca maliyet ×1,5 ve 1 bar ek
   gecikmeyle yeniden koşulur.
4. **Kapı:** Her kol kapıdan geçirilir; sonuç kartı `research/<H-id>/results/RC-*.json` dosyasına yazılır.

Sonuç kartında getiri, Sharpe, düşüş ve işlem sayısının yanında şunlar da bulunur (2026-11-26'dan itibaren):
fiyat kazancı (maliyet ve fonlama öncesi), giriş barı sayısı, bağımsız dönem sayısı, kârın en iyi aydan ve en iyi
sembolden gelen payı. Kapı bu ek alanları kullanmaz; analistin kararı içindir.

## Kapı ölçütleri (`config/gate.toml`, insana ait)

Bütün ölçütler ücret, kayma ve fonlama düşüldükten sonraki net sonuçlara uygulanır.

| Ölçüt | Eşik |
|---|---|
| Araştırma net getirisi | > 0 |
| Doğrulama net getirisi | > 0 |
| Doğrulama Sharpe | ≥ 1,0 |
| Doğrulama Sharpe / araştırma Sharpe | ≥ 0,5 |
| En büyük düşüş (iki dönemin büyüğü) | ≤ %25 |
| Toplam işlem | ≥ 100 |
| Doğrulama işlemi | ≥ 30 |
| Maliyet ×1,5 ile doğrulama net getirisi | > 0 |
| 1 bar gecikmeyle korunan kâr oranı | ≥ 0,5 |
| En iyi ay çıkarılınca doğrulama net getirisi | > 0 |

Bir hipotezin herhangi bir kolu bütün ölçütleri geçerse hipotez `gate_passed` olur. Karnede ve sonraki adımlarda
doğrulama Sharpe'ı en yüksek kol esas alınır (`lab/gate.py` `best_result`). Deflated Sharpe hesaplanır ama yalnızca
bilgi içindir (`lab/harness/dsr.py`).

**İşlem sayısı uyarısı:** Kapı, sepetin her sembol bacağını ayrı işlem sayar. Örneğin H-0003'ün 427 doğrulama işlemi
aslında yaklaşık 21 bağımsız olay dönemiydi (L-0017). Bu yüzden sonuç kartına bağımsız dönem sayısı eklendi.

## İkinci sınav (`lab/harness/holdout.py`)

Kapıyı geçen ve denetimden çıkan aday, analistin terfi kararıyla kilitli dönemde **bir kez** sınanır:

| Ölçüt | Eşik (`config/gate.toml` `[holdout]`) |
|---|---|
| Kilitli dönem net getirisi | > 0 |
| Kilitli dönem en büyük düşüşü | ≤ %25 |

Geçerse hipotez `accepted` olur ve `research/<H-id>/demoya_hazir.md` teslim dosyası yazılır. Geçemezse `rejected`
olur; bu karar kesindir ve hipotez yeniden açılmaz. Sonuç `holdout_v<N>.json` dosyasına yazılır, ajanlar okuyamaz.

## Bilinen sadeleştirmeler

- Fiyat hareketiyle kayan ağırlıkların yeniden dengeleme maliyeti hesaplanmaz; yalnızca hedef ağırlık değişimi
  ücretlendirilir (hafif iyimser).
- Kaldıraç dilimleri anlık sermaye yerine başlangıç sermayesiyle hesaplanır.
- Kayma sabittir (2 bps); piyasa etkisi ve kısmi dolum yoktur.
- Doğrulama dönemi 10 aydır: hiç kenarı olmayan bir kol da kapıyı küçük bir olasılıkla geçebilir (`EKSIKLER.md`
  bunu %8'e kadar kabul eder). İkinci sınav yalnızca net kâr > 0 istediği için kenarı olmayan bir aday onu da
  kabaca üçte bir olasılıkla geçebilir. Bu iki olasılık çarpılınca hata payı düşer ama sıfır olmaz.
