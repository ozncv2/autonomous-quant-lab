# Algoritmic Hyblock — Bağımsız denetim raporu

**29 Kasım 2026 · Bağımsız teknik ve araştırma denetimi**

İncelenen sürümde dört yüksek önem bulgusu doğrulandı. Bunlar başarı ölçümünün dönemler arasında bilgi sızdırması, onaylanan kodun sonraki sınava bağlanmaması, kabul kapısının ekonomik örneklemi ve seçim etkisini değerlendirmemesi ve kesintiden sonra otomatik toparlamanın çalışmamasıdır. Mevcut sonuçlar başarılı bir stratejiyi kanıtlamıyor: 26 hipotezden ilk kapıyı geçen iki adayın ikisi de son sınavda reddedilmiş.

## Sonuç ve kapsam

İnceleme [11da9fc85fbb sürümüne](https://github.com/ozncv2/algoritmic_hyblock/tree/11da9fc85fbbd4a4e22a8d33b0e280a8535122db) sabitlendi. Üç alt ajan; altyapı ve orkestrasyonu, backtest motoru ve kabul zincirini, stratejiler ve araştırma geçmişini ayrı inceledi. Ana denetçi veri katmanını, bütünlük kontrollerini ve bulguların yeniden üretimini tamamladı. Depodaki 491 dosyanın tamamı kapsama alındı; indirilen her dosyanın Git blob hash değeri kaynak sürümle karşılaştırıldı. Testlerden sonra da 491 dosyanın tamamı değişmeden kaldı.

Kod ve anlatı belgeleri içerik düzeyinde okundu. Sonuç kartları, kayıt dosyaları ve şemalar bütün kayıtlar üzerinde yapısal ve anlamsal tutarlılık kontrollerinden geçirildi; tekrar eden taslakların kabul edilmiş içerikle eşdeğerliği doğrulandı. Kapsam 131 Python dosyasını, 26 strateji uygulamasını, 95 sonuç kartını, 161 dönem koşusunu, bütün yapılandırmaları, testleri, görev metinlerini ve araştırma belgelerini içeriyor.

Kayıtlarda 24 hipotez `killed`, iki hipotez `rejected` durumunda. 95 araştırma, 64 validation ve iki holdout koşusu bulunuyor. 95 kartın saklanan metrikleri mevcut kapı fonksiyonuyla yeniden değerlendirildiğinde kayıtlı kapı kararlarıyla fark çıkmadı. Başarısızlığın tamamını basit bir kapı hesaplama hatasına bağlayacak kanıt yok. [Koşu kayıtları](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/state/ledger.jsonl) · [Araştırma durumu](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/docs/05-gecmis-ve-sonuclar.md)

Python 3.13 ve pandas 3 ile 555 test çalıştırıldı: 554 test geçti. Tek hata, Linux üzerinde Windows zamanlayıcı dosyasının yol ayırıcı beklentisinden kaynaklanıyor; yüksek önem bulgularına dahil edilmedi. Yeni bulguların kontrollü örnekleri gerçek repo fonksiyonlarıyla geçici dizinlerde çalıştırıldı ve ana denetçi tarafından tekrarlandı.

Ham piyasa Parquet dosyaları ve koşuların tam getiri serileri repoda bulunmuyor. Tarihsel getiriler yeniden hesaplanmadı; tarihsel sayılar kayıtlı çıktılardır. Kontrollü testlerde kullanılan fiyatlar ve pozisyonlar sentetiktir. Gerçek model, borsa veya canlı işlem çağrısı yapılmadı; kaynak kod ve uzak repo değiştirilmedi.

## Altyapı ve backtest doğruluğu

### Y1 Onaylanan kod ile son sınavda çalışan kodun aynı olması zorunlu tutulmuyor

**Önem: Yüksek.** Araştırma, validation ve denetimden geçmiş bir adayın son sınava aynı programla girdiği garanti edilmiyor. `runner._inputs` sürüm numaralarını kontrol ettikten sonra o anda diskte bulunan `strategy_vN.py` dosyasını okuyor. `holdout._measure`, eski validation kaydından parametreleri alıp bu güncel dosyayı çalıştırıyor. Önceki sonucu üreten strateji ve spec içeriğiyle eşitlik kontrolü yok. `code_commit`, `harness_hash` ve veri kimliği kaydediliyor; bu kimliklerin önceki onayla eşleşmesi zorunlu tutulmuyor. [Girdi yükleme](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/runner.py#L51-L65) · [Son sınav](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/holdout.py#L96-L124) · [Koşu şeması](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/schemas.py#L229-L249)

**Çalıştırılarak doğrulanan davranış:** Reponun uçtan uca testindeki normal kapı → denetim → son sınava terfi akışı tamamlandı. Sonra yalnız geçici strateji kopyasında hedef ağırlık 0,27’den 0,135’e indirildi. Spec sürümü, varyant ve saklanan parametre aynı kaldı. Gerçek `run_holdout` fonksiyonu farklı kodu reddetmedi ve `accepted` döndü. Bu, eski validation sonucu ile farklı bir programın holdout sonucunun aynı adayın kanıtı olarak birleştirilebildiğini gösteriyor.

Bu kusurun geçmiş adaylarda gerçekleştiği iddia edilmiyor. Yüksek önem gerekçesi, nihai kabul zincirinin program kimliğini korumaması: onaylanan programın değişmesi halinde önceki denetim kararı artık yeni programın kanıtı olamaz.

**Gerekli düzeltme:** Strateji kaynağı, spec, parametreler, ölçümü etkileyen motor ve konfigürasyonlar ile kullanılan veri sürümü değişmez bir içerik kimliğine bağlanmalı. Validation, denetim ve holdout bu kimliği zorunlu olarak karşılaştırmalı. İçerik değişirse önceki onay geçersiz sayılmalı; yeni sürüm yeniden değerlendirilmelidir. İçeriğin kimliğini yalnız metadata olarak yazmak yeterli değildir. Veri kontrolü, her aşamanın aynı dondurulmuş veri sürümündeki kendisine ayrılmış dönem kesitini kullandığını doğrulamalıdır.

**Kabul ölçütü:** Onaydan sonra stratejide tek bir davranış değişikliği yapılması, holdout verisi okunmadan önce işlemi durdurmalıdır. Aynı değişmez paketle yeniden çalıştırma ise aynı aday kimliği üzerinden ilerlemelidir.

### Y2 Araştırma istatistiklerine validation döneminden bilgi sızıyor

**Önem: Yüksek.** `runner.run_backtest` önce araştırma ve validation penceresinin tamamını simüle ediyor, ardından araştırma metriklerini hesaplıyor. `_trade_pnls_and_entry_bars` bir işlemin kârını bütün zaman dizisi üzerinden topluyor; dönem maskesini yalnız işlemin giriş tarihine uyguluyor. Araştırmada açılıp validation’da kapanan işlemin ilerideki sonucu, araştırma döneminin `win_rate` ve `profit_factor` alanlarına giriyor. [Simülasyon sırası](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/runner.py#L363-L379) · [İşlem kârının döneme atanması](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/metrics.py#L19-L41) · [Sonuç alanları](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/metrics.py#L58-L84)

**Çalıştırılarak doğrulanan davranış:** Araştırma penceresi ve onu izleyen ilk açılışa kadar aynı olan iki sentetik fiyat dizisi kullanıldı. Yalnız ilerideki validation fiyatı birinde 110, diğerinde 90 oldu. Araştırma net getirisi ikisinde de −%0,07 ve Sharpe aynı kalırken araştırma kazanma oranı %100’den %0’a döndü. Profit factor da değişti. Her iki araştırma sonucu aynı ön eleme koşulunda kalıyor.

Bu nedenle araştırmada elenen bir kolun analiste gösterilen çıktısı bile validation bilgisini taşıyabiliyor. Deney, araştırma net getirisi veya Sharpe hesabının aynı kusurdan etkilendiğini göstermiyor; bulgu bu işlem istatistikleriyle sınırlıdır.

**Gerekli düzeltme:** Araştırma çıktıları yalnız araştırma sonuna kadar bilinen veriden hesaplanmalı. Dönem sonunda açık kalan işlemler, gelecekteki kapanışlarıyla kazanmış veya kaybetmiş sayılmamalı. Dönem içindeki kapanmış işlemlerin istatistikleri ile açık pozisyonların dönem sonu piyasa değeri ayrı ve açık bir kuralla ele alınmalı.

**Kabul ölçütü:** Araştırma dönemi ve yürütmenin gerektirdiği sınır fiyatı sabitken, daha sonraki validation fiyatlarının değiştirilmesi araştırma çıktısının hiçbir alanını değiştirmemelidir. Bu koşul yalnız Sharpe’a değil bütün sonuç alanlarına uygulanmalıdır.

### Y3 Kesintiden sonra toparlanma araştırma döngüsünü kilitleyebiliyor

**Önem: Yüksek, operasyonel.** Dosyaların tek tek atomik yazılması, bir iş adımındaki spec, kart ve olay kayıtlarının birlikte tamamlanmasını sağlamıyor. Ayrıca JSONL okuyucusunun yarım son satırı atlaması, sonraki yazımdan önce dosyayı onarmıyor. [JSONL okuma ve ekleme](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/store.py#L55-L84) · [Kesinti toparlama](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/orchestrator.py#L142-L157) · [Spec ve kart güncellemesi](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/registry.py#L74-L105)

**Çalıştırılarak doğrulanan iki durum:** İlk deneyde geçerli bir `cycle_start` kaydından sonra yarım bir JSONL satırı bırakıldı. Okuyucu bu son satırı uyarıyla atladı; gerçek `run_cycle` toparlanma kayıtlarını aynı satırın sonuna ekledi. Böylece yarım son satır bozuk bir iç satıra dönüştü. İlk ve ikinci yeniden başlatma `invalid JSONL at line 2` hatası verdi; hiçbir ajan başlayamadı.

İkinci deneyde `spec_v1.json` yazıldıktan sonra kart güncellemesinde kontrollü kesinti üretildi. Kart `draft/current_spec_version=null` kaldı, fakat spec dosyası vardı. Aynı işlemin tekrarı `Spec is immutable and already exists` hatasıyla reddedildi. Sistem yarım kalan kendi işlemini tamamlayamadı.

Bu davranış uzun süre kendi kendine çalışması beklenen araştırma döngüsünün sürekliliğini bozuyor. Geçmişte bu iki özel bozulmanın yaşandığı veya stratejilerin kârsızlığına yol açtığı söylenmiyor; kanıt normal iş akışındaki kontrollü hata enjeksiyonudur.

**Gerekli düzeltme:** Ortak durum kilidi altında JSONL kuyruğu ekleme öncesinde doğrulanmalı; tamamlanmamış bölüm korunarak ayrı yere alınmalı ve son geçerli kayıttan devam edilmeli. Spec, kart ve olay güncellemesi kalıcı bir işlem kimliğiyle tamamlanabilir olmalı. Yeniden deneme, aynı içeriğe ait yazılmış spec’i tanıyıp eksik adımları yalnız bir kez tamamlamalı.

**Kabul ölçütü:** Her kalıcı yazımın ardından kesinti verildiğinde yeniden başlatma, tutarlı kart ve tek tamamlanmış işlem üretmelidir. Manuel dosya düzenlemesi gerektirmemelidir.

## Araştırma ve algoritma kabulü

### Y4 Kabul kapısı ekonomik örneklemi ve seçim belirsizliğini değerlendirmiyor

**Önem: Yüksek.** Örneklem koşulu toplam 100 ve validation’da 30 sembol işlemi üzerinden kurulmuş. Aynı ekonomik olayın eşzamanlı bacakları ayrı işlem sayılıyor. `entry_bars` ve `episodes` güncel kodda mevcut, ancak kapı bunları kullanmıyor. `episodes` de her strateji için bağımsız gözlem anlamına gelmiyor; yalnız portföyün sıfır maruziyetten pozisyona geçişini sayıyor. [Kapı koşulları](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/gate.py#L17-L39) · [Örneklem eşikleri](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/config/gate.toml#L4-L16) · [İşlem ve dönem hesabı](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/metrics.py#L19-L41)

**Kontrollü sentetik deney:** Aynı günlük portföy getirisi, aynı toplam maruziyet ve aynı 12 olay bir kez tek bacakla, bir kez tamamen korelasyonlu 20 bacağa bölünerek temsil edildi. Her iki temsilde net getiri %12,7429 ve Sharpe aynıydı. Stres girdileri de iki durumda aynı tutuldu; bu deney stres modelinin doğruluğunu sınamıyor.

| Temsil | Olay başlangıcı | Kapının saydığı işlem | Kapı kararı |
|---|---:|---:|---|
| Tek bacak | 12 | 12 | Örneklemden kaldı |
| Aynı pozisyonun 20 korelasyonlu bacağı | 12 | 240 | Geçti |

Yeni ekonomik bilgi eklenmeden kabul kararının değişmesi, örneklem koşulunun bağımsız kanıt miktarını ölçmediğini doğrudan gösteriyor.

Seçim tarafında `best_result` en yüksek validation Sharpe’ını seçiyor. Aynı validation döneminden 64 ölçüm alınmış; sonuçlar kararlar ve dersler yoluyla sonraki fikirleri de etkiliyor. DSR sonuç kartına yazılıyor, fakat kapı DSR veya başka bir seçim düzeltmesi içeren belirsizlik ölçüsünü karar girdisi olarak almıyor. D-000019’un H-0010’u önceki H-0003 başarısını tekrar sınamak amacıyla kurması, araştırmanın geçmiş validation geri bildirimlerini kullandığına somut örnek. [Varyant seçimi](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/gate.py#L59-L62) · [Karar D-000019](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/state/decisions.jsonl#L19) · [DSR kaydı](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/lab/harness/runner.py#L313-L319)

| Kayıtlı aday | Validation net getirisi | Validation Sharpe | Sembol işlemi | Kaydedilen DSR | Holdout net getirisi |
|---|---:|---:|---:|---:|---:|
| H-0003 / RC-0016 | %8,37 | 1,30 | 427 | 0,2885 | −%3,12 |
| H-0013 / RC-0046 | %5,66 | 2,09 | 58 | 0,3001 | −%1,49 |

Tablodaki tarihsel değerler [H-0003 sonuç kartı](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0003/results/RC-0016.json), [H-0013 sonuç kartı](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0013/results/RC-0046.json) ve iki adayın [H-0003 holdout](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0003/holdout_v1.json), [H-0013 holdout](https://github.com/ozncv2/algoritmic_hyblock/blob/11da9fc85fbbd4a4e22a8d33b0e280a8535122db/research/H-0013/holdout_v1.json) kayıtlarından alınmıştır. İkisi de holdout’ta reddedilmiştir; canlı kabul edilmiş adaylar değildir. H-0003’ün kendi kayıtları yaklaşık 21 olay dönemi, H-0013’ünki 29 çift dönemi tarif ediyor. İlk sayı kayıtların yaklaşımıdır, ham veriden yeniden ölçülmüş bağımsız gözlem sayısı değildir.

DSR değerleri stratejinin kârlı olma olasılığı olarak okunmamalıdır. Çok sayıda aday arasından aynı veriyle seçim yapmak değerlendirmede seçim etkisini hesaba katmayı gerektirir; DSR çalışmasının ele aldığı problem budur. Buradan gerekçesiz `DSR ≥ 0,95` veya `episodes ≥ 30` kuralı çıkmaz. [Bailey ve López de Prado, The Deflated Sharpe Ratio](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf)

**Gerekli düzeltme:** Yeni sonuçlara bakılmadan araştırma ve kabul protokolü sabitlenmeli. Aynı ekonomik olaya ait bacaklar birlikte değerlendirilmeli; zaman bağımlılığını koruyan belirsizlik ölçümü ve yapılan seçimlerin etkisi kabul kararına bağlanmalı. Deneme kaydı formal varyantların yanında aday seçimini etkileyen keşif taramalarını da içermeli. Adayın parametre seçimi geliştirme verisi içinde tamamlanmalı; dondurulmuş aday dokunulmamış dönem veya yeni ileri veri üzerinde değerlendirilmelidir. Aynı validation dönemi araştırmayı yönlendirmek için tüketildikten sonra yeni bağımsız kanıt diye sunulmamalıdır.

**Kabul ölçütü:** Olaylar, toplam maruziyet ve getiri yolu aynı kalırken pozisyonu daha çok sentetik bacağa bölmek kanıt yeterliliğini değiştirmemeli. Son değerlendirmede hangi kararların hangi veriyi gördüğü açık olmalı. Kanıtın yetersiz olduğu durum, başarı olarak sınıflandırılmamalıdır.

## Öncelik ve beklenen fark

Önce Y1 ve Y2 giderilmeli: değerlendirilen programın kimliği sabitlenmeli ve araştırma çıktısının dönem sınırı korunmalı. Bunlar düzelmeden üretilecek yeni sonuçların aynı kabul zincirine güvenle bağlanması mümkün değil. Ardından Y4 ile örneklem ve seçim protokolü tanımlanmalı. Y3, uzun otonom çalıştırmalar yeniden başlatılmadan önce tamamlanmalı.

Algoritma tarafında kanıtlanan yüksek etkili ihtiyaç, başarı diye değerlendirilen kanıtın güvenilirliğini düzeltmektir. Bu denetimden belirli bir indikatörün, piyasanın, modelin veya yeni strateji ailesinin kârlılık getireceği sonucu çıkmıyor. Dört düzeltme kâr garantisi vermez; yanlış başarı değerlendirmesini ve kesintiden sonra durmayı önleyen somut kontroller sağlar.

## Kanıtlar

Bu rapordaki dört bulgu kaynak kod, kayıtlı çıktılar ve kontrollü yeniden üretimle sınırlıdır. Ayrıntılı kapsam kaydı, test çıktıları ve yeniden üretim betikleri [denetim kanıtları sayfasında](https://chatgpt.com/space/page_2090a3abe8988191875dd643e49218a2) bulunur (erişim yetkisi gerekebilir).
