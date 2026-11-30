# Antigravity native araştırma sistemi — revize plan

> **Güncel yol:** Varsayılan `execution_mode=controller` için [tek controller ile otonom işletim](14-antigravity-otonom-isletim.md) ve kökteki `ANTIGRAVITY_START.md` uygulanır. Bu belgedeki altı ayrı App projesi/konuşma, sabit model-efor receipt'i ve proje izolasyonu adımları eski `lanes` mimarisini anlatır; controller kurulumunda uygulanmaz. Araştırma, veri, STOP ve A/B bağımsızlığı şartları korunur.

Tarih: 2026-11-30. Sürüm: 2. Branch: `antigravity-native`.

Bu belge, kullanıcının 30 Kasım 2026'da belirlediği önceliklerle önceki tasarımın yerine geçer. Teslim kapsamı plandır; native runtime veya deney konfigürasyonu bu doküman değişikliğiyle uygulanmış olmaz. Ortak kaynak incelemesi `7fd7b1c728f358168453d492b5fc5058bdfacde8`, önceki tasarım commit'i `c5a298a49186f9baa3332c7c875f62bc54ac68fe` üzerindendir.

## 1. Bağlayıcı hedef

Sistem, elde bulunan yaklaşık üç yıllık Hyblock arşivini merkeze alarak sürekli strateji araştıracak, geliştirecek ve deneyecek. Kullanıcının bu veri için yaptığı 5.000 USD yatırım yeni bir harcama yetkisi değildir: yeni ücretli Hyblock verisi, aboneliği veya başka ücretli veri alınmayacak. Gerektiğinde erişilebilir ücretsiz yardımcı veri araştırılıp eklenebilecek.

Araştırma kampanyasının toplam tur veya hipotez sınırı olmayacak. Bir stratejinin başarısız olması yalnız o adayın kapanması anlamına gelecek. Sistem yeni bir aday, farklı bir mekanizma, özellik ailesi veya anlamlı veri kombinasyonuna geçecek. Karlı aday bulduğunda tekrar üretilebilir bir teslim paketi oluşturacak; araştırma kuyruğu kullanıcı durdurana kadar açık kalacak.

Başlangıç başarı tanımı, aynı adayın kronolojik train, validation ve test dönemlerinin her birinde gerçekçi maliyetlerden sonra net pozitif sonuç vermesidir. Literatürde güçlü teorik açıklama, yüksek Sharpe veya katı istatistiksel anlamlılık tek başına zorunlu kabul şartı olmayacak. Veri sızıntısı, yanlış hesap, hatalı emir zamanı ve eksik maliyet gibi sonucu geçersiz yapan kusurlar ise engel olmaya devam edecek.

Önceki gereksinimler korunur: B, mevcut Fable/Astra + Opus sisteminden bağımsızdır; bütün model işleri Antigravity içindeki Gemini modelleriyle yapılır; Claude/Codex CLI, harici model API'si veya custom agent kullanılmaz. İlk kurulumdan sonra olağan araştırma aşamaları insan onayı veya mesaj taşıması gerektirmez.

## 2. Sabit arşiv ve ücretsiz veri politikası

Hyblock arşivinin ham dosyaları değişmez tutulur. Tablo, borsa, varyant, sütun ve tarih kapsamı manifestte eksiksiz kayıtlı olur; bütün tabloların tam üç yıllık kapsama sahip olduğu varsayılmaz. Türetilmiş özellikler ham verinin yanında sürümlenir. Her üretim stratejisinde en az bir Hyblock girdisi işlem kararında gerçek rol oynar; yalnız dosyayı yüklemek Hyblock kullanımı sayılmaz. Hyblock'suz karşılaştırma stratejileri teşhis amacıyla çalıştırılabilir, hedef ürün olarak sunulmaz.

Ücretsiz kaynak araştırması, bir hipotezin somut veri ihtiyacından veya arşivde az değerlendirilmiş bir araştırma yönünden doğar. Kaynak erişiminin ücretsiz olması, kullanım koşulları, geçmiş kapsama, zaman damgası ve revizyon davranışı doğrulanır. Ödeme gerektiren ya da erişimi sağlanamayan kaynak atlanır; bütün araştırma durmaz. Ücretli Hyblock erişimi veya ileride yeni Hyblock verisi gelmesi hiçbir normal aşamanın bağımlılığı değildir.

Veri görevi kaynak ve şema manifesti, staging adaptörü ve kalite raporu üretir. Adaptör, doğrulama ve native audit sonrasında deterministik veri katmanına alınır. Orijinal arşiv veya eski veri sürümü üzerine yazılmaz. Yeni kaynak ayrı `data_release_id` alır; eski sonuçlar yeni veriyle üretilmiş gibi gösterilmez. Yeni katalog sürümleri kontrol katmanında oluşturulur; kullanıcıya ait temel konfigürasyon dosyaları çalışma sırasında serbestçe düzenlenmez.

Dış veriler, işlem anında gerçekten bilinebilen zamanlarıyla birleştirilir. Sonradan revize edilmiş bir serinin nihai değerleri geçmişte biliniyormuş gibi kullanılmaz. Kullanılabilirlik zamanı belirsiz girdiye varsayımsal erken erişim verilmez. Ücretsiz veri, eksik Hyblock alanının yerine sessizce geçirilmez; girdinin kaynağı ve dönüşümü açık kalır.

Tekrarlı hesap azaltılır: değişmez veri, bar, özellik ve aynı aday ölçümleri içerik hash'leriyle önbelleğe alınır. Ucuz doğruluk ve train kontrolleri erken yapılır; gerekçesiz büyük parametre taramaları açılmaz. Veri kullanılabilirliği gerçek manifestten doğrulanır; bir sütun eksik diye kullanılabilen başka araştırma aileleri bekletilmez.

## 3. Değerlendirme modu: mevcut veride tarihsel araştırma

B için açık, sürümlü bir politika tanımlanır:

- `evaluation_mode = retrospective_archive`
- `gate_policy = practical_historical_v1`

Bunlar önerilen yeni uygulama alanlarıdır. Mevcut kodda zaten çalıştıkları iddia edilmez. Eski ileri sınav kuralları bütün sistem için sessizce kapatılmaz; A'nın çalışma şekli değişmez.

Başlangıç split planı, mevcut yapıdaki tarih sırasını korur:

| Bölüm | Mevcut konfigürasyondaki dönem | Kullanımı |
|---|---|---|
| Train / research | 2023-11-01 – 2025-08-31 | Fikir geliştirme, parametre seçimi ve geçmişe dönük iç walk-forward kontrolleri |
| Validation | 2025-09-01 – 2026-06-30 | Aday seçimi ve genellenebilirlik teşhisi |
| Tarihsel test | 2026-07-01 – 2026-11-15 | Dondurulmuş adayın üçüncü dönem sonucu |

Bunlar doğrulanmış dosya kapsamı değil, mevcut konfigürasyondaki sınırlardır. Kurulum arşiv manifestiyle kapsama kontrolü yapar ve tek `split_id` sabitler. Başarısız sonuçtan sonra sınırlar karlı görünecek şekilde taşınmaz. Random train/test karıştırması yapılmaz. Model, dönüşüm ve parametre öğrenimi geleceği kullanmaz; iç walk-forward kontrolleri train bölgesinde kalır. Bölüm sınırlarında etiket veya taşınan pozisyon kaynaklı bilgi karışması engellenir; gerekli geçmiş warm-up yalnız önceki veriden gelir.

Bu tarihsel modda adayın 2026 Temmuz'dan önce oluşturulmuş olması aranmaz. Aranan şart, adayın kod/spec/parametreleri ile veri ve politika kimliğinin ilgili test çalıştırılmadan önce dondurulmasıdır. Yeni ileri pencere veya satın alınacak yeni Hyblock verisi beklenmez. Tarihsel test dosyalarını yalnız deterministik test çalışanı okur; strateji geliştiricisinin bu dosyalara doğrudan erişimi olmaz.

Aynı tarihsel test dönemi farklı yeni adaylar için tekrar kullanılabilir. Bunun bağımsızlık sınırı saklanmaz: önceki testlerden alınan pass/fail bilgisi bile sonraki araştırmayı etkileyebilir. Rapor adı bu nedenle **“üç tarihsel dönemde net pozitif aday”** olur; her turda yeni, dokunulmamış bağımsız sınav veya kanıtlanmış canlı başarı iddiası kurulmaz. Bu risk, kabulü engelleyen yeni bir akademik veto haline getirilmez.

Her bilimsel değerlendirme `candidate_id + protocol_id + split_id + data_release_id` ile kaydedilir. Başarısız, iptal edilmiş ve testte elenen adaylar da muhasebede kalır. Aynı kimliğin teknik retry'ı kayıtlı sonucu kullanır; yeni kural veya parametre yeni aday ve yeni değerlendirme sayılır. Eski test maruziyeti fork sırasında sıfırlanmaz. Analiste kontrollü test başarısızlık özetleri ve toplam maruziyet sayısı verilir; test eğrileri üzerinden aynı adayın tekrar tekrar ayarlanması görev olarak açılmaz.

## 4. Pratik kabul profili

Başarı, üç dönemin getirileri toplanarak tek bir pozitif rakam elde edilmesi değildir. Train, validation ve test için ayrı hesaplanan net getiri ayrı ayrı pozitif olmalıdır. Her ayın veya her işlemin karlı olması gerekmez.

| Ölçüt | `practical_historical_v1` davranışı |
|---|---|
| Train net getiri | Ücret, funding ve slippage sonrası `> 0` zorunlu |
| Validation net getiri | Aynı maliyet modeliyle `> 0` zorunlu |
| Test net getiri | Aynı dondurulmuş adayda `> 0` zorunlu |
| Azami düşüş | Her bölümde ve birleşik izleme serisinde en fazla %25; mevcut risk sınırının B için başlangıç tercihi |
| Brüt pozisyon büyüklüğü | Başlangıç değerlendirmesinde özsermayenin en fazla 1 katı; motorun 100x üst sınırı araştırma varsayılanı yapılmaz |
| Hesap ve uygulama doğruluğu | Sızıntı, yanlış maliyet/zamanlama, geçersiz değer, kimlik uyuşmazlığı ve spec ihlali kesin engel |
| Sharpe ve dönemler arası oran | Raporlanır ve sıralamada kullanılır; tek başına ret nedeni olmaz |
| İşlem/gözlem sayısı, p değeri ve çoklu deneme düzeltmeleri | Belirsizlik ve dayanıklılık bilgisi; katı geçiş eşiği değildir |
| 1,5x maliyet, gecikme ve en iyi ay çıkarma kontrolleri | Dayanıklılık uyarısı ve sıralama bilgisi; başlangıç profilinde tek başına otomatik ret değildir |
| Teorik gerekçe ve literatür desteği | Kısa, sınanabilir fikir gerekçesi beklenir; güçlü teori ispatı zorunlu değildir |

%25 düşüş ve 1x brüt maruziyet, tasarımda seçilmiş başlangıç risk ayarlarıdır; optimum oldukları iddia edilmez. Ajanlar sonuçları gördükten sonra bunları değiştiremez. Üç pozitif dönem ile bu doğruluk/risk koşullarını sağlayan aday, istatistiksel güç veya stres uyarısı nedeniyle gizli bir ikinci kapıda elenmez. Uyarılar ürün raporunda görünür kalır.

P değeri hesaplanamayan düşük örneklem de sessizce başarılı istatistik gibi sunulmaz; “hesaplanamadı/yetersiz örneklem” yazılır. Bununla birlikte temel net getiri veya risk ölçümü hesaplanamıyorsa adayın karlı olduğu söylenemez. Kabul kararına temel ölçümler eksiksiz ve yeniden üretilebilir olmalıdır.

Yeni `qualified_historical` sonuç türü B'nin tarihsel yeterliliğini açıkça belirtir. Bu, eski ileri sınav kabulüyle karıştırılmaz. Ürün paketi strateji kodu, spec, parametreler, veri bağımlılıkları, üç dönem sonuçları, equity/drawdown serileri, işlem dökümü, uyarılar, audit kayıtları ve tekrar çalıştırma komutunu taşır. Güncel Hyblock akışı gerektiren aday için canlı veri beslemesi yoksa `historical_only` kaydı düşülür; yeni ücretli veri satın alınmaz. Plan otomatik gerçek para işlemi başlatmaz.

## 5. Kesintisiz araştırma ve hatalardan öğrenme

Global araştırma servisi sonlu `--tours N` veya azami döngü sayısıyla tamamlanmaz. Hazır görev kuyruğu sürekli beslenir. Aday başına revizyon ve teknik tekrar sınırları kaynak israfını önler; bu sınırlar dolunca başka adaya geçilir. Başlangıçta mevcut en fazla 10 spec revizyonu ve 30 parametre kombinasyonu üst sınırları korunur; toplam hipotez sayısı sınırlandırılmaz.

`NO_CANDIDATE`, `NEEDS_EVIDENCE`, `killed`, `rejected` veya park kampanyayı durdurmaz. İlgili işin nedeni kaydedilir, yalnız o iş kapanır veya bekler. Scheduler sıradaki mekanizmayı, az araştırılmış Hyblock ailesini, yeni özellik kombinasyonunu ya da ücretsiz veri görevini açar. “Bu strateji karlı değil” son sistem cevabı olmaz. İyi aday bulunduğunda paket yayınlanır; başka adaylar için araştırma devam eder.

Bellek yalnız uzun bir sohbet özeti değildir. Denenmiş hipotez, spec, aday kodu, veri sürümü, başarısızlık nedeni ve düzeltme kanıtı birlikte saklanır. Aynı spec/aday tekrar çalıştırılmaz. Ekonomik fikir parmak izi de karşılaştırılır; aynı fikri yeni isim veya küçük sayı değişikliğiyle yeniden açmak yeterli yenilik sayılmaz. Bununla birlikte tek bir başarısız örnek bütün fikir ailesini sonsuza kadar yasaklamaz. Yeniden deneme için anlamlı değişiklik veya yeni veri/kanıt gerekçesi kayıtlı olmalıdır.

Teknik hata için mümkün olduğunda bir regresyon kontrolü eklenir. Strateji çalışanı korunan çekirdeği veya genel testleri serbestçe değiştirmez: regresyon önerisi ayrı staging artifact'i olarak incelenir ve deterministik test kataloğuna alınır. Mevcut bilinen hata kontrolü geçmeden aynı kusurlu kod tekrar kabul edilemez. Ekonomik başarısızlık ise test değil, kapsamı belirli bir ders olarak kaydedilir.

Eski skill, summary, ders ve spec `kill_criteria` alanlarında geçen “anlamlılık yoksa öldür”, “şu kadar işlem yoksa geçirme”, “yeni ileri pencere bekle” gibi hükümler yeni politika altında otomatik veto olamaz. Tarihsel gerekçe korunur fakat aktif karar `practical_historical_v1` üzerinden verilir. Sentez ajanı yeni katı istatistik eşikleri üreterek kullanıcının profilini geri alamaz.

Kota veya altyapı kesintisi karsızlık sayılmaz. Ortak kota bittiğinde modeli tekrar tekrar uyandırmak yerine otomatik backoff uygulanır; hazır deterministik işler mümkünse sürer. Veri kaynağı bozuksa yalnız ona bağımlı işler bekler. Uygulama ve hesap erişimi sağlıklıyken araştırma 7/24 hizmet olarak devam eder. Host veya Antigravity kapalıyken model çalışacağı garantisi verilmez; başlangıç ve restart politikası B'ye özgü otomatik toparlanma sağlar. Kullanıcının STOP komutu her zaman geçerlidir.

## 6. Native roller ve görev akışı

İki model grubu korunur: Carbon High ve Neon Extra. Analiz için iki, geliştirme için bir ve bağımsız audit için iki standart konuşma bulunur. Ücretsiz veri araştırması/adaptör işi için gerektiğinde ayrı bir standart Neon konuşması kullanılır; bu rolün ağ ve staging kapsamı strateji geliştiricisinden ayrılır. Bunların hiçbiri custom agent tanımı değildir. Toplam başlangıç eşzamanlılığı iki model işi ve bir ağır harness işidir; boşta konuşmalar LLM çağrısı yapmaz.

Her görev taze yerleşik `self` bağlamında, sabit native Dynamic Workflow script'iyle çalışır. Parent varsayılan ajanla açılır; model `inherit` üzerinden gelir. Üst konuşma geçmişi veya `trajectory()` çıktısı göreve taşınmaz. Aynı başlangıç paketindeki iki analiz ilk teslimden önce birbirini görmez. İlk taslaklar dondurulduktan sonra kısa bir çürütme ve sentez aşaması uygulanır. Amaç uzun teori raporu değil, geliştirmeye verilebilen açık bir deney sözleşmesidir.

Analist hipotez, sinyal, kullanılabilirlik zamanı, parametre ailesi, maliyet varsayımı ve risk koşullarını tarif eder. Geliştirici bunu staging alanında uygular. Temel test ve ölçümler deterministik çekirdekte yürür. Pratik train/validation kapısı geçilince iki audit aynı aday kimliğiyle çalışır. İki rapor ayrı artifact olarak tutulur; tek birleşik domain audit kararı uygulanır. Açık ciddi hesap, sızıntı, uygulama veya veri bütünlüğü kusuru varsa geçiş olmaz. Düşük örneklem, zayıf teori veya düşük Sharpe tek başına `major` bulguya dönüştürülerek yeni profil dolaylı biçimde bloke edilemez.

Audit sonrasında aynı dondurulmuş aday tarihsel testten geçer. Kod/spec/veri/politika kimliği ölçümden önce dondurulur; sonradan değişirse eski ölçüm ve onay yeni aday için kullanılamaz. Negatif ve diagnostik kontroller promosyon listesinin dışında kalır. Kontrol katmanı, önceden kayıtlı aday sırasından seçer; testin en yüksek sonucunu arayan yeni optimizasyon turu açmaz.

Native App sidecar görev kuyruğunu yönetir ve kayıtlı varsayılan konuşmalara birinci taraf `agentapi send-message` ile görev iletir. Broker model muhakemesi yapmaz; Claude/Codex, router, `agy -p` wrapper'ı veya harici model API'si başlatmaz. Custom agent dizinleri, plugin agent'ları ve `define_subagent` kullanılmaz. Rol talimatları `.agents/skills/` altında sürümlenir. Native ürün davranışı ilk tasarımda 29 Kasım 2026 resmi belgeleriyle kontrol edilmiştir; hedef kurulumda model/efor mirası, izinler ve gerçek kota davranışı kabul testinden geçer.

## 7. Ayrı sistemler ve güvenilir yürütme

A ve B ayrı tam clone, veri kopyası, sanal ortam, state, cache, log, STOP, PID ve lock alanlarına sahip olur. B yalnız `antigravity-native` branch'ine kontrollü yayın yapar. A'nın yeni araştırmaları ve dersleri B'ye aktarılmaz; otomatik main merge/pull yapılmaz. Başlangıç bilimsel geçmişi iki ayrı kopyada korunur, yeni sonuçlar `system_id + local_id` ile ayrılır. Ortak geçmiş iki yeni başarı veya iki yeni deneme diye sayılmaz.

Kanonik clone bütün geçmişi içerdiğinden doğrudan işçi workspace'i olmaz. Her rol filtrelenmiş görev alanı alır. Gerçek dosya ve terminal erişim sınırları test edilir; ayrı konuşma veya worktree güvenlik sınırı sayılmaz. Korunan test verisi ve diğer sistemin dosyaları LLM işçilerince okunamaz. Model işçileri resmi kayıtları doğrudan değiştirmez; tek kanonik yazıcı şema, path, task, lease, aday ve hash kontrollerinden sonra sonucu uygular.

Her task kalıcı kimlik ve her attempt ayrı staging alanı kullanır. Teslim edilmiş sonuç apply öncesinde kesinti yaşarsa model tekrar çağrılmadan toparlanır. Aynı teslim iki kez gelse tek bilimsel kayıt etkisi oluşur. Lease dolması native işin bittiği anlamına gelmez; aynı konuşma slotu terminal durum doğrulanmadan yeniden kullanılmaz. Hazır işleri seçen broker, bekleyen bir adayı bütün kuyruğun önünde tutmaz.

SQLite görev kuyruğu ile JSON/JSONL bilimsel kayıtlarının arasındaki apply işlemi journal ve idempotent alt adımlarla yürütülür. Mevcut JSONL/pending-spec recovery korunur. Script, kayıtlı konuşma veya model kimliği uyuşmazsa yanlış sağlayıcıya geçilmez. Geçerli diğer işler sürer; altyapıdaki gerçek engel açıkça raporlanır. Runtime hiçbir koşulda belirsiz veya başarısız bir işi tamamlandı diye işaretlemez.

## 8. Uygulamada değişmesi gereken yerler

Yeni hedef, yalnız `gate.toml` sayılarının küçültülmesiyle gerçekleşmez. Eski istatistik ve takvim hükümleri birden fazla kod yolundadır.

| Alan | B'de yapılacak değişiklik |
|---|---|
| `config/data.toml`, `lab/config.py`, veri manifestleri | Açık tarihsel mod, sabit split ve veri sürümü; ücretsiz ek veri için sürümlü katalog |
| `config/gate.toml`, `lab/gate.py` | Zorunlu pratik koşullar ile uyarı/sıralama ölçülerinin ayrılması |
| `lab/harness/holdout.py` | `_check_selection()` ve `_passes()` dahil audit/test kapılarının aynı pratik politikayı kullanması |
| `lab/evidence.py`, `lab/cli.py`, holdout çağrıları | B'nin tarihsel sınır doğrulamasını ileri sınav takvim kontrolünden ayırma; yeni Hyblock veya gelecek dönem bekletmeme |
| `lab/schemas.py`, candidate ve sonuç kayıtları | Politika/split/data kimliği, test maruziyeti, tarihsel yeterlilik ve gerçek Gemini provenance'ı |
| `lab/context.py`, memory ve skill paketleri | Eski rejected adayların kontrollü öğrenme özeti; aktif istatistik vetolarının yeni politikayla uyumu |
| Native broker ve state adaptörü | Süresiz kampanya, aday bazlı bitiş/bekleme, hazır iş seçimi ve başarı paketi sonrası devam |
| Native veri skill'i ve adaptör alanı | Ücretsiz kaynak keşfi, incelenmiş adaptör, yeni veri sürümü ve bağımlılık bazlı bekleme |
| Eski `lab run/cycle`, provider runner ve başlatıcılar | B'de Claude/Codex açılmadan ret veya açık native girişe yönlendirme; sağlayıcı fallback'i olmaması |

`evidence_protocol=None` ile eski kuralları dolaşmak yerine protokol açıkça sürümlenir. Gözlem tanımı, aday önceliği, parametre ailesi ve deneme muhasebesi korunur; istatistiklerin kabul kararındaki rolü değiştirilir. `qualified_historical` durumunun şema, state ve rapor etkileri birlikte uygulanır; eski ileri sınav sonuçları yerinde kalır.

## 9. Kabul ve uygulama sırası

Önce native izolasyon, task adaptörü ve eski sağlayıcı yollarının kapatılması uygulanır. Ardından arşiv modu, pratik gate ve bütün audit/test yollarının bu politikayla uyumu tamamlanır. Sonra sürekli scheduler, öğrenme kayıtları, ücretsiz veri akışı ve ürün paketi bağlanır. En son gerçek native oturumlarla uçtan uca kabul yapılır.

Kabulde özellikle şu davranışlar gösterilmelidir: Üç dönem net pozitif ve risk/doğruluk koşulları uygun bir aday yalnız p değeri veya Sharpe uyarısıyla elenmemeli; train karı negatif testi gizlememeli. Bug veya geleceği gören kod, çok karlı görünse bile reddedilmeli. Testte başarısız adaydan sonra başka hipotez başlamalı; `NO_CANDIDATE` veya veri bekleyen tek görev servisi durdurmamalı. Aynı aday retry'ında yeni model/harness işi gereksiz tekrarlanmamalı. Ücretsiz veri eklemek eski veri sürümünü ve A'yı değiştirmemeli. Hiçbir adım ücretli veri, custom agent, Claude/Codex veya dış model API'si kullanmamalı.

Kota, kesinti, çift teslim, geç kalan worker, yanlış branch, test dosyası erişimi ve audit sonrası aday değişimi negatif testlerle sınanır. Native model/efor metadata'sı ve kapsam izinleri ayrıca kontrol edilir. Bunlar tasarımın kabul koşullarıdır; bu doküman commit'inde uygulandıkları veya çalıştırıldıkları iddia edilmez.

## Kaynak ve karar izi

Kullanıcının 30 Kasım 2026 mesajı bu sürümün bağlayıcı ürün gereksinimidir. Pratik profil, risk ayarları ve sürekli kampanya tasarımı bu gereksinime göre alınan mimari kararlardır.

- [Mevcut gate](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/gate.py), [holdout](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/harness/holdout.py), [kanıt ve takvim](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/evidence.py), [veri konfigürasyonu](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/config/data.toml).
- [scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit): tarih sırasına uygun değerlendirme ve geçmiş/gelecek ayrımı için teknik kaynak; bu plan belirli bir kütüphaneyi zorunlu kılmaz.
- [Bailey ve diğerleri, The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf): çok sayıda deneme ve tekrar kullanılan tarihsel testin yorum sınırı. Burada önerilen istatistikler yeni bir zorunlu kapı değildir.
- [Custom agent kota açıklaması](https://github.com/google-antigravity/antigravity-cli/issues/1890#issuecomment-7228660501), [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows/), [Sidecars](https://antigravity.google/docs/sidecars), [modeller](https://antigravity.google/docs/models/), [izinler](https://antigravity.google/docs/permissions/).
