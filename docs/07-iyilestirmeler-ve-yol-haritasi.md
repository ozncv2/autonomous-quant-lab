# 7. İyileştirmeler ve yol haritası

## Yapılan iyileştirmeler

| Tarih | Sorun | Çözüm |
|---|---|---|
| 2026-11-16 | Sızıntı denetimi yanlış sırada çalışıyordu; çöken strateji turu düşürüyordu | Denetim sırası düzeltildi, strateji hataları yakalanıp kayda geçiyor |
| 2026-11-18 | Bazı backtest'ler fonlamayı hesaba katmıyordu | Fonlama her backtest'te ücretlendiriliyor |
| 2026-11-18 | İki bağımsız inceleme rol tanımlarında boşluk buldu | Analist, geliştirici ve denetçi rolleri sıkılaştırıldı |
| 2026-11-19 | Her koşu barları yeniden kuruyordu | Bar önbelleği: veri sürümü başına bir kez kurulur, süreçler arasında paylaşılır |
| 2026-11-19 | Ölen bir adım sistemi kilitli bırakıyordu | Ölü adımlardan anında kurtarma ve iz bırakma |
| 2026-11-19 | Analist keşif betikleriyle hem token harcıyor hem veriye uyduruyordu | Analist yalnızca fikir ve kayıt yazar (`NOTLAR.md`) |
| 2026-11-20 – 21 | Yeni hipotez Claude kotasının büyük kısmını yiyordu | Taslağı Codex yazar, analist inceler; ajan görevlerinin token maliyeti düşürüldü |
| 2026-11-22 | 60 turdan sonra dersler ve özet brifingden sessizce düşüyordu | Brifing bütçesi ve sahipsiz ders denetimi; 60/100/200 tur ölçek testi |
| 2026-11-22 | Kilitli veri yalnızca talimatla korunuyordu | Ajan izinlerinde ve strateji denetiminde açık yasaklar |
| 2026-11-22 | İkinci sınav ve "demoya hazır" çıktısı yoktu | `holdout_test` adımı ve `demoya_hazir.md` teslim dosyası; uçtan uca prova testi |
| 2026-11-22 | Araştırmada kârsız aday da doğrulama dönemini tüketiyordu | Araştırma ön elemesi ve ön elemede kalanlar için kısa inceleme |
| 2026-11-22 | Fikirler son başarının ailesine yığılıyordu | Aile rotasyonu ve kapsama tablosu |
| 2026-11-23 | Turlar terminale bağlıydı | Turlar gizli konsolda çalışır ve bitiş nedenini günlüğe yazar (`scripts\run_tours.cmd`) |
| 2026-11-23 | Veri yavaş HDD'deydi | Proje, veri ve kilitli veri H: SSD'ye taşındı |
| 2026-11-23 | Hyblock verisinin bir kısmı dışarıda kalıyordu | Arşivin tamamı ZIP'lerden ham olarak içe aktarılıyor ve katalogla doğrulanıyor |
| 2026-11-23 | Ders hafızası büyüdükçe dağınıklaşıyordu | Her 10 turda ders derlemesi; birleştirme izi tutulur |
| 2026-11-23 | Tur sırasında kod değişince tur çöktü | Her adım yeni bir Python sürecinde çalışır |
| 2026-11-26 | Bar açılışındaki fonlama yeni açılan pozisyona yazılıyordu | Ödemeyi o ana kadar tutulan pozisyon öder (`lab/harness/simulate.py`) |
| 2026-11-26 | Bağımsız dönem ve kâr yoğunlaşması elle hesaplanıyordu | Sonuç kartına giriş barı, dönem, fiyat kazancı, en iyi ay ve sembol payı eklendi |
| 2026-11-26 | Hyblock'un hacim, emir defteri, fonlama ve konumlanma aileleri yoktu | 13 yeni veri seti içe aktarıldı ve doğrulandı |
| 2026-11-29 | `STATUS.md` tur çalışmıyorken de "ÇALIŞIYOR" yazıyordu | `lab run` çalışma izi (`state/run.json`) bırakır; durum satırı ÇALIŞIYOR, DURAKLADI, BOŞTA ya da DURDURULDU yazar; çalışma bitince rapor yenilenip commit'lenir |
| 2026-11-29 | Kapsama tablosu kartın yalnızca ilk veri girdisini sayıyordu | Her veri girdisi sayılır (`lab/context.py`) |
| 2026-11-29 | JSON şemaları yeni sonuç kartı alanlarını içermiyordu | `lab export-schemas` ile yeniden üretildi |
| 2026-11-29 | Büyüyen veri kataloğu analist brifingini 200 tur ölçeğinde bütçenin üstüne çıkarıyordu; iki ölçek testi 2026-11-26'dan beri kalıyordu | Brifing bütçesi 90.000'den 100.000 karaktere çıkarıldı; katalog hiç kesilmez, bütçe onun boyutunu izler |
| 2026-11-29 | Projeyi anlatan belge yoktu; README, görev metni ve analist özeti eskimişti | `docs/` belgeleri; README, `CLAUDE.md`, `prompts/analyst_review.md`, `state/summary.md`, `EKSIKLER.md` ve `scratch/README.md` güncellendi |

## Öneriler ve durumları

Öneriler 2026-11-24'teki iki araştırma raporundan geldi ve Fable ile önem sırasına kondu. "Etki" sütunu demoya
hazır bir stratejiye ulaşma ihtimaline beklenen katkıdır (5 en yüksek).

| Öneri | Etki | Durum |
|---|---|---|
| Hyblock zorunluluğunu gevşet | 5 | Kısmen: yönerge netleşti (başka veri eklenebilir). Hyblock sinyaliyle 20 sembolde işlem açmak sahibin kararını bekliyor; bunun için `config/data_catalog.md` içindeki "Hyblock kullanan spec BTC/ETH'ye sınırlı" cümlesi değişmeli. |
| Fonlama zamanlamasını düzelt | 3 | Yapıldı (2026-11-26) |
| Sonuç kartına bağımsız dönem ve yoğunlaşma | 3 | Yapıldı (2026-11-26) |
| Spot verisi ekle | 4 | Bekliyor. Not: yeni Hyblock aileleri BTC/ETH için spot hacim ve derinlik içeriyor, ama spot fiyat yok. |
| Analiste sınırlı keşif | 4 | Gemini ile denendi ve uygulanabilir çıktı (Claude kotası harcamadan). Kurulum sahibinin kararını bekliyor. |
| Analist vetosu (zorunlu kayıt kalksın) | 3 | Bekliyor |
| Spec'te dört tahmin (fiyat, fonlama, maliyet, dönem) ve standart hata | 3 | Bekliyor |
| Kapıda işlem yerine bağımsız dönem | 3 | Bekliyor (insan kararı). Sıkılaştıran yarısı terfi adımında uygulanabilir. |
| Eşleşmiş kontrol kolu | 2 | Bekliyor |
| Geçmişe uygun (point-in-time) evren | 2 | Bekliyor (insan kararı); momentum fikri sınanırsa öne alınmalı |
| Tutma süresini mekanizmadan belirle | 2 | Zaten `state/summary.md` ön koşullarında |
| Kapsama tablosu tüm veri girdilerini saysın | 1 | Yapıldı (2026-11-29) |
| Kontrol kollarını aday sayma | — | **Yapılmayacak.** İki kez değerlendirildi; kontrol kolu kapıyı hiç geçmedi, analistin terfi adımı bunu zaten yakalıyor. |
| H-0021 için revizyon | 1 | Önerilmiyor: kazanç gürültü içinde, revizyon gürültü kovalamak olur |
| Strateji kodundaki ek 1 bar beklemeyi kaldır | 1 | Önerilmiyor: ek bar kanıta dayalı bir koruma (L-0020, L-0032) |
| Zayıf sinyalleri portföyde birleştir | 1 | Erken: birleştirilecek pozitif sinyal yok |
| En iyi ay ölçütünü gevşet | Zararlı | Yapılmamalı: kilitli sınavda kalan iki adayın ortak imzası tek aya yoğunlaşmaydı |
| Yalnızca maker ücreti varsay | Zararlı | Yapılmamalı: dolum modeli olmadan sahte kâr üretir |

## Denenecek fikirler (öncelik sırasıyla)

Hiçbiri henüz ölçülmedi; önseller kabadır. Aynı doğrulama döneminde fikir yarıştırıp kazanan seçilmemeli: her fikir
tek bir ileri adayla sınanır.

**Hyblock sinyaliyle 20 sembol açılırsa:**

1. 21 günlük, oynaklığa göre ölçeklenmiş zaman serisi momentumu ve fonlama filtresi. Maliyetin bağlayıcı olmadığı
   tek fikir; ama sistemdeki üç benzer sonuç aleyhte ve evren seçimi sonucu şişirebilir.
2. Büyük ve küçük hesapların konumlanma farkına göre beta-nötr sepet.
3. Kalabalığın çözülmesi: aşırı fonlama ve OI kalabalığı ilk tasfiye kırılmasıyla dağılırken çözülme yönünde gir.
4. Likidite şokuyla ayrışan eşleşmiş iki perpin yakınsaması.
5. Negatif fonlamalı sözleşmede yukarı kırılmada long; fonlama da tahsil edilir.
6. Fonlama aralığı kısalan sözleşmede yeni ödeme rejimini taşı (önce olay sayımı gerekir).

**Yalnızca BTC/ETH kalırsa:** kalabalığın çözülmesi (eşiksiz, sıralama tabanlı), tasfiye kaskadının tükenmesi,
ABD kapanışı ve OI, tasfiyenin açıklamadığı taker akışı. Hepsinin şansı düşüktür.

**2026-11-26'da gelen veriyle açılan alanlar** (sıralamadan sonra geldi, henüz değerlendirilmedi): balina ve perakende
farkı (`hb_whale_retail_delta`), borsalar arası fonlama farkı (`hb_funding_rate`), spot ve perp hacim farkı
(`hb_buy_volume`/`hb_sell_volume` spot borsaları), emir defteri derinliği dengesizliği (`hb_bid_ask_ratio`).

## Sıradaki adımlar

1. **Sahibin iki kararı:** Hyblock sinyaliyle 20 sembolde işlem açmak ve Gemini keşif adımını döngüye kurmak.
2. **Orkestratör ve görev değişiklikleri (onaysız yapılabilir):** analist vetosu, spec'te dört tahmin, eşleşmiş
   kontrol kolu. Hepsi tek değişiklikte. Açık maddelerin tek listesi `EKSIKLER.md` dosyasıdır.
3. **Turlara devam:** onay beklenirken bile turlar durmaz; yeni veri aileleriyle fikirler sınanır.
4. **Spot verisi kararı:** gerçek spot–perp taşıması için spot fiyatı ve simülatöre spot bacağı gerekir.
5. **Büyük taramalar gelirse:** Colab ortamında paralel backtest (ertelendi; backtest şu an turun küçük bir kısmı).
