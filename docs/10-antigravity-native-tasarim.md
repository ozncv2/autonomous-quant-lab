# Antigravity native alternatif sistem: final mimari

Tarih: 2026-11-29. Durum: uygulamaya esas tasarım; çalışan native runtime teslimi değildir.

Hedef branch: `antigravity-native`. Başlangıç commit'i: `7fd7b1c728f358168453d492b5fc5058bdfacde8`.

Bu belge, mevcut Fable/Astra + Opus araştırma sistemini değiştirmeden, analist, geliştirici ve denetçi işlerinin tamamını Antigravity içinde Gemini modelleriyle yürüten ikinci sistemi tanımlar. Belgedeki yeni modüller, komutlar ve skill adları uygulama sözleşmesidir; bu tasarım commit'inde henüz oluşturulmuş veya çalıştırılmış değildir. Mevcut `lab run/cycle` komutları bu belge eklenince native hale gelmez.

## 1. Ana karar

İkinci sistem, **Antigravity App + varsayılan konuşmalar + yerleşik `self` workflow işçileri + role özgü skills + deterministik araştırma çekirdeği** kullanır. Analiz, kodlama, eleştiri, denetim ve sentez için başka bir model sağlayıcısına çıkılmaz. Claude/Codex CLI, route script'i, harici model API'si, custom agent ve custom agent tanımlayan plugin çalışma zincirinde bulunmaz.

Otonom çalışma Antigravity'nin kendi Dynamic Workflows ve Sidecars yeteneklerine dayanır. Sidecar görev kuyruğunu ve süreç sağlığını yönetir; model çağrısını `agentapi send-message` ile Antigravity'nin önceden hazırlanmış varsayılan konuşmalarına iletir. Python; dosya doğrulama, sıra yönetimi, backtest, kanıt kapısı ve kayıt yazma için kullanılır. Bu Python süreçlerinin varlığı native modeli bozmaz: düşünme ve model çalıştırma Antigravity'dedir, sayısal hesap mevcut projededir.

İş akışı aşamaları arasında insanın rapor taşıması, modeli değiştirmesi veya onay vermesi gerekmez. İlk kurulumda model seçimleri, izinler, sabit workflow script'leri, bağımsız veri kökleri ve deney protokolü hazırlanır. Kota bittiğinde sistem bekler; model değiştirerek veya başka sağlayıcı çağırarak devam etmez. Uygulamanın kapalı olması, hesabın oturumunun düşmesi veya kayıtlı native konuşmanın silinmesi normal araştırma döngüsünden farklı hizmet kesintileridir; tasarım bunları başarı gibi göstermeden durumu korur.

## 2. Custom agent yerine skill kullanmanın somut anlamı

[Issue #1890](https://github.com/google-antigravity/antigravity-cli/issues/1890) içindeki [repo yetkilisi yanıtı](https://github.com/google-antigravity/antigravity-cli/issues/1890#issuecomment-7228660501), custom agent konuşmalarının daha yüksek kota oranıyla işlendiğini; standart oran için varsayılan ajan, rules ve skills kullanılmasını söylüyor. Issue sahibinin 4 kat ölçümü belirli sürüm ve koşullara aittir; her model ve paket için sabit çarpan kabul edilmez.

Bu sistemde `analyst`, `developer` ve `auditor`, ayrı bir agent türünün adı değildir. Bir görevin hangi skill'i ve teslim sözleşmesini kullanacağını anlatır. Konuşma başlığı veya workflow kartının `role` alanı yeni bir custom agent tanımlamaz. Çağrı türü yerleşik `self`, model seçimi `inherit` olur; parent konuşma da varsayılan ajanla açılmış olmalıdır. Custom parent'tan `self` üretmek bu şartı karşılamaz.

Aktif tanımlar `.agents/skills/<skill-adı>/SKILL.md` altında tutulur. `.agents/agents/`, global custom agent dizinleri, agent sağlayan plugin'ler, `--agent`, `define_subagent` ve özel SDK ajanları kullanılmaz. Başlangıç kontrolü yalnız repo klasörüne bakmaz; yüklenen global rules, skills, agent tanımları ve plugin envanterini de kaydeder. Eski `.claude/agents/` dosyalarının Antigravity tarafından otomatik keşfedildiği varsayılmaz; buna rağmen B'nin çalışan görev paketlerinde ve talimat zincirinde bulunmalarına izin verilmez.

Varsayılan workflow işçilerinin bu kurulumdaki gerçek kota davranışı kabul testinde ölçülür. Skill kullanmak sıfır maliyet sağlamaz: daha fazla işçi, daha uzun bağlam ve daha çok muhakeme yine kota tüketir. Tasarımın amacı custom agent ek ücret sınıfına girmeden faydalı hesap harcamaktır.

## 3. Güncel repodan korunacak ve değişecek parçalar

Başlangıç commit'i, bağımsız denetim sonrasındaki düzeltmeleri içerir. `lab/harness/candidate.py` adayı spec, strateji, ölçüm motoru, çalışma ortamı, konfigürasyon ve veri kimliklerine bağlar. `lab/evidence.py` deneme sayısını ve ileri sınav takvimini kontrol eder. `lab/store.py` ve `lab/registry.py` kesilmiş JSONL ve yarım spec yazımlarına yönelik toparlanma içerir. Bu belge kaynak incelemesine dayanır; bu oturumda mevcut test takımının yeniden çalıştırıldığı iddia edilmez.

Bu çekirdek korunur. `lab/state.py`, registry, şemalar, harness, gate, candidate doğrulaması ve holdout kararları Gemini'nin serbest yorumuyla yeniden yazılmaz. Native adaptör bu kurallara geçerli görev sonuçları sağlar.

Buna karşılık mevcut orkestrasyon doğrudan yeniden kullanılamaz. `lab/orchestrator.py`, yeni fikirde `codex_draft.make_draft` yoluna ve varsayılan runner olarak `run_claude` fonksiyonuna gider. `config/system.toml` Codex taslağını etkinleştirir. Antigravity içinden eski `python -m lab run` komutunu çalıştırmak bu yüzden native çözüm değildir. Sadece Codex ayarını kapatmak da Claude yolunu ve eski taslak slotlarını kapatmaz.

Uygulamada model çalıştıran eski yolun yerine ayrı native adaptör gelir. Ortak domain modülleri körlemesine silinmez; eski sağlayıcı girişlerine çalışma başlamadan ret kontrolü eklenir. B'de yanlışlıkla eski tur komutu çalıştırılırsa herhangi bir Claude/Codex süreci başlamadan hata alınmalıdır.

## 4. İki sistemin bağımsızlığı

Bir çalışma dizininde branch değiştirerek iki sistemi çalıştırmak kabul edilmez. B, kendi tam clone'u ve kendi Antigravity çalışma alanlarıyla kurulur. Git worktree, B içindeki geçici geliştirici işleri için yararlı olabilir; A ile B'nin ana izolasyon sınırı değildir.

| Alan | Mevcut sistem A | Native sistem B |
|---|---|---|
| Kod ve araştırma branch'i | Mevcut `main` akışı | `antigravity-native` |
| Kanonik clone | Mevcut repo kökü | Ayrı tam clone, örneğin `H:/github/algoritmic_hyblock_antigravity` |
| Veri, manifest, önbellek, çalışma çıktıları | Mevcut kökler | Örneğin `H:/algoritmic_hyblock_agy_data` |
| Kilitli veri | Mevcut locked kökü | Örneğin `H:/algoritmic_hyblock_agy_locked` |
| Geçici işler, logs, PID, lock, STOP | A'ya ait | Yalnız B'ye ait |
| Bellek ve bilimsel kayıtlar | A'nın kendi kopyası | Başlangıç geçmişinin ayrı kopyası ve sonrasında yalnız B'nin kayıtları |
| Model oturumları | Fable/Astra/Opus akışı | Yalnız varsayılan Antigravity Gemini oturumları |
| Zamanlayıcı ve süreçler | Mevcut başlatıcılar | Antigravity App sidecar ve B görev kuyruğu |

Örnek yollar kurulumda gerçek makineye göre doğrulanır; reponun tüm çalışma, veri ve geçici çıktıların `H:` SSD'de tutulması kuralı sürer. B'nin sanal ortamı ve bağımlılık kilidi ayrıdır. Mevcut PowerShell başlatıcısının A'nın `.venv` dizinine düşen fallback'i B'ye taşınmaz. `lab-cycle` gibi ortak Windows görev adları da kullanılmaz.

Sadece `data_dir` altındaki Parquet'leri ayırmak yetmez. Mevcut yapı aynı kökte manifest, cache, `runs`, log ve agent çıktılarını da tutar. B'nin tamamı ayrı olmalıdır. İlk sürümde ayrı fiziksel kopya veya doğrulanmış copy-on-write snapshot seçilir; değişebilen dosyalara hardlink verilmez. Her iki sistemin aynı ham veri sürümünden başlaması için içerik hash'leri karşılaştırılır.

Kanonik B clone'u bütün geçmişi içerdiği için doğrudan analist workspace'i yapılmaz. Kontrol katmanı, rolün ihtiyacı olan dosyaları ayrı görev çalışma alanına çıkarır. Ham holdout, holdout sonuçları içeren raporlar, ledger kopyaları, geçici dosyalar, yedekler ve Git geçmişinden bunlara erişim LLM çalışma alanına aktarılmaz. Tam veri kataloğu, tüm tablo ve sütun tanımları korunur; katalogdan veri saklamak ile kilitli sınav değerlerini saklamak birbirinden ayrılır.

Gerçek erişim sınırı proje adı veya skill cümlesi değildir. Native dosya izinleri ve terminal sandbox'ı birlikte uygulanır; B işçilerinin A köklerine, kanonik korunan kayıtlara ve locked köküne terminal üzerinden de ulaşamadığı test edilir. Aynı işletim sistemi kullanıcısı gerekli sınırı sağlayamıyorsa B ayrı kullanıcı veya izole çalışma ortamına alınır. Yalnız prompt ile sağlanan ayrılık, tam izolasyon diye raporlanmaz. LLM işçilerinde özel repo kimlik bilgileri ve A'nın yeni branch içeriğini okuyabilecek GitHub bağlantıları bulunmaz; Git işlemleri deterministik yayınlayıcıya aittir.

Fork sonrası A ve B arasında ders, sonuç, taslak, aday veya günlük senkronizasyonu yapılmaz. B çalışırken otomatik `main` merge/pull yapılmaz. Sonradan ortak bir altyapı düzeltmesi taşınacaksa çalışma kontrollü durur, yeni kaynak kimliği kaydedilir ve etkilenmiş adayların geçerliliği tekrar değerlendirilir.

## 5. Native yürütme topolojisi

İki model grubu kullanılır: Carbon High ve Neon Extra. Yetki ve görev bağlamlarını ayırmak için başlangıçta beş normal konuşma hazırlanır. Bunlar beş custom agent veya aynı anda çalışan beş model anlamına gelmez; varsayılan ajanla açılmış, adı ve modeli sabit konuşma uçlarıdır. Başlangıç eşzamanlılık sınırı tüm B için iki model işi ve bir ağır harness işidir.

| Normal konuşma | Model hedefi | Görev kapsamı | Çalışma alanı |
|---|---|---|---|
| Analiz Carbon | Gemini 4 Carbon / High | Birinci kör taslak, mekanizma incelemesi, sentez ve analist kararları | Katalog, filtrelenmiş geçmiş, göreve ait paket |
| Analiz Neon | Gemini 4 Neon / Extra | Bağımsız taslak, çürütme ve deney protokolü eleştirisi | Ayrı analiz alanı; ilk taslağın çıktısı başlangıçta yok |
| Geliştirme Neon | Gemini 4 Neon / Extra | Onaylı spec'in uygulanması ve izinli kod düzeltmeleri | Adaya ait staging kodu ve izinli test girdileri |
| Denetim Carbon | Gemini 4 Carbon / High | Mekanizma, kanıt protokolü, veri zamanı ve değerlendirme denetimi | Salt okunur aday paketi |
| Denetim Neon | Gemini 4 Neon / Extra | Kod-spec uyumu, sızıntı, sınır durumları ve sayısal davranış | Ayrı salt okunur aday paketi |

Bu görev dağılımı repo için başlangıç tercihidir; Carbon'un her analizde veya Neon'un her kod işinde daha iyi olduğu iddiası değildir. Roller karşılaştırmalı görev ölçümleriyle değerlendirilebilir. Sistem çalışırken başarıya göre sessiz model değiştirilmez; model veya effort değişikliği yeni bir yürütme kimliğidir.

Normal konuşmalar görev iletimi ve sabit workflow çalıştırma için kullanılır. Asıl iş, her görevde yeni bağlamla başlayan yerleşik `self` işçisindedir. Üst konuşmanın geçmişi, `trajectory()` çıktısı veya serbest özeti işçiye eklenmez. İşçi istemi yalnız kontrol katmanının hash'lediği görev paketinden kurulur. Ortak rules değişmez sınırları, görev skill'i ise o işin rolünü tanımlar. Genel kurala bütün rollere uygulanacak “yalnız analistsin” gibi bir talimat yazılmaz.

```mermaid
flowchart TD
    Q[Kalıcı görev kuyruğu] --> S[Native App sidecar]
    S --> C[Carbon varsayılan konuşmaları]
    S --> N[Neon varsayılan konuşmaları]
    C --> W[Kaydedilmiş native workflow]
    N --> W
    W --> T[Taze self işçileri]
    T --> O[Göreve ait sonuç paketi]
    O --> V[Şema ve kanıt doğrulaması]
    V --> K[Tek kanonik yazıcı]
    K --> H[Deterministik harness ve gate]
    H --> Q
    K --> Q
```

Workflow kodu her tur modele yeniden yazdırılmaz. İncelenmiş, sürümlenmiş, hash'i sabit bir script çalışır; değişen girdi ayrı task JSON dosyasıdır. Script native `agent(..., type_name="self", model="inherit")` mekanizmasını kullanır. `role` yalnız görev kartını adlandırır. Workflow JSON Schema ile sonuç biçimini kontrol eder; içerik doğruluğu ayrıca proje doğrulayıcısından geçer.

Resmi workflow arayüzünde belgelenen model değerleri `inherit`, `flash_lite`, `flash` ve `pro` seviyeleridir. Belgesiz bir Carbon/Neon slug'ı bu arayüze sabitlenmez. Model normal konuşmada seçilir, işçi `inherit` kullanır. Gerçek model kimliği ve effort mirası çalışma metadata'sıyla doğrulanır; modelin kendi adını söylemesi kanıt sayılmaz. Effort bilgisi görülemiyorsa bu eksiklik açık kaydedilir, “doğrulandı” denmez.

## 6. Otonom görev iletimi ve izinler

Antigravity App tarafından yönetilen sidecar, B kuyruğunu kontrol eden deterministik broker'ı çalıştırır. Kayıtlı konuşma ID'sine `agentapi send-message` ile yalnız görev kimliği, paket yolu ve sabit workflow çağrısı gönderilir. Bu komutun başarılı dönmesi işin tamamlandığı anlamına gelmez. Tamamlanma, doğru task ID ve paket hash'ine bağlı sonuç artifact'i üzerinden anlaşılır.

Sidecar model muhakemesi yapmaz, yeni prompt stratejileri üretmez, model API'si veya `agy -p` alt süreci açmaz. Native konuşmanın modelini tahmin etmez. Yeniden başlatmada aynı kayıtlı konuşma ve kalan görev kullanılır. Konuşma silinmiş veya modeli değişmişse `WAITING_NATIVE_SESSION` durumuna geçilir; belgelenmemiş bir API ile doğru modelde konuşma yaratıldığı varsayılmaz.

`/goal`, bütün sistemi tek sonsuz konuşmada döndürmek için kullanılmaz. Gerektiğinde, “bu görev paketini teslim sözleşmesine göre tamamla” gibi sınırları belli bir hedefi sonuçlandırır. Kuyruğun sürekliliği sidecar'a, alan durumları mevcut state machine'e aittir. “Karlı strateji bulana kadar dene” bir bitiş ölçütü değildir.

İlk kurulumda sabit workflow script'inin tam içeriği ve gereken görev araçları kalıcı olarak izinlendirilir. Native belgelerde script onayı ile child araç izinleri ayrıdır; yalnız parent'ı onaylamak yeterli sayılmaz. Genel Turbo veya sınırsız shell izniyle otonomi kurulmaz. Bilinen görev işlemleri izinli, protokol değiştirme ve yasak dosya erişimleri engelli olur. Beklenmeyen izin gereksinimi `BLOCKED_PERMISSION` olarak görünür; ajan sessizce kullanıcı cevabı beklerken görev çalışıyor diye raporlanmaz.

Native workflow worker başına ayrı permission parametresi belgelenmediği için, yetki ayrılığı `role` alanına yüklenmez. Farklı rol kapsamları ayrı workspace/proje izinleriyle hazırlanır. `workspace="branch"` yalnız çalışma kopyasını ayırır; erişim güvenliği değildir. Native transcript okuma ve peer mesajlaşması da bağımsız taslakların körlüğünü bozabilir: görevler kardeş konuşma ID'lerini almaz, birbirinin çıktılarını ilk teslimden önce görmez ve bu sınır canary testiyle doğrulanır. Kullanılan sürümde teknik olarak engellenemeyen bir erişim, yalnız davranışsal sınır olarak açıkça raporlanır.

## 7. Bir araştırma turu

### Başlangıç paketi ve bağımsız analiz

Kontrol katmanı aynı kaynak commit'inden görev paketini üretir. Paket; kullanıcının yönergelerini, tam veri kataloğunu, ilgili başarısızlıkları, onaylı araştırma/validation bulgularını, kapsam dışını ve mevcut deney sınırlarını içerir. `NOTLAR.md` içindeki analistin kod, betik, veri analizi ve backtest yapmaması kuralı korunur. Hyblock veri kullanma şartı ve BTC/ETH kapsamı, veri kataloğundaki mevcut tanımlarıyla aktarılır.

Carbon ve Neon aynı soruya birbirinin cevabını görmeden taslak verir. Her taslak bir mekanizma, mekanizmayı bozacak karşı örnekler, gerekli veri alanları, zamanlama, maliyet etkileri, test edilebilir beklentiler ve belirsizlikler içerir. Bir iddianın repo kanıtı mı, dış kaynak mı, çıkarım mı veya varsayım mı olduğu kaydedilir. Kaynak kaydı dosya ve commit ya da URL ve erişim tarihi taşır. Uzun açıklama, kanıt yerine geçmez.

İlk teslimler dondurulduktan sonra ayrı taze görevler mekanizma ve deney protokolünü eleştirir. Eleştiri “daha iyi düşün” talimatı değildir; örneğin likidasyon sinyalinin kullanılabilirlik zamanı, aynı olaydan gelen bağımlı gözlemler, pozisyon taşıma maliyeti, negatif kontrolün anlamı veya seçim yanlılığı için somut itiraz ister. Ek kanıt, mevcut kayıtlı sonuçlardan veya önceden kayıt altına alınmış yeni spec'in mevcut harness ölçümünden gelebilir. Analist geliştiriciden olay sayısı veya sinyal istatistiği çıkaran ad hoc bir betik istemez; geliştiriciye yardımcı veri analizi görevi açılmaz. Gerekli ölçüm mevcut harness sözleşmesinde yoksa `NEEDS_EVIDENCE` açık kalır. Yeni bir deterministik ölçüm yeteneği ancak ayrı bir altyapı değişikliği olarak incelenip sürümlendirildikten sonra kullanılabilir; çalışma sırasında rol sınırı genişletilmez.

Sentez görevi çatışmaları kanıtla çözer. İki modelin aynı cümlede anlaşması onay nedeni değildir. Çözülemeyen kritik varsayım açık kalırsa `NEEDS_EVIDENCE`, desteklenen aday yoksa `NO_CANDIDATE` çıkar. Sırf tur bitsin diye hipotez üretilmez. `NO_CANDIDATE` tamamlanmış ve kaydedilmiş bir iş sonucudur; aynı soruyu sınırsız yeniden çağıran döngüye dönüşmez.

### Spec ve geliştirici

Seçilen fikir, kodlama başlamadan önce geçerli kart ve spec'e dönüştürülür. Değişkenler, sinyalin kesin kullanılabilirlik zamanı, emir davranışı, parametre ailesi, gözlem birimi, veri gereksinimleri ve başarı/başarısızlık şartları belirsiz bırakılamaz. Eksik kritik alan varsa kayıt onaylanmaz.

Geliştirici yalnız onaylanmış spec'i uygular. Kendi staging alanında yalnız atanmış `strategy_vN.py` ve `impl_vN.json` dosyalarını üretir; görev sonucu ve süreç loglarını kontrol katmanı kaydeder. Kendi çıktısını iyi göstermek için eşik, parametre aralığı, maliyet, veri dönemi veya hipotez değiştiremez. Sonucu etkileyen belirsizlikte `CLARIFICATION_REQUIRED` üretir; kontrol katmanı soruyu analist görevine yönlendirir. İnsan aşamalar arasında taşıyıcı değildir.

Kontrol katmanı kodu allowlist'e göre alır, şema ve sözleşme kontrollerini, mevcut leakcheck'i ve bu değişiklik için anlamlı testleri çalıştırır. Strateji kodu ayrıca sınırlandırılmış subprocess içinde çalıştırılır; yalnız dosya yazıcısını ayırmak, test sırasında çalışan Python kodunu güvenli hale getirmez. Ağ, komşu sistem, korunan kayıtlar ve locked veri bu sürecin erişiminde değildir. Test başarısı modelin söylediği metinden değil gerçek süreç sonucu ve log kimliğinden anlaşılır.

### Harness ve iki bağımsız audit

Araştırma ve validation ölçümü mevcut deterministik harness'tedir. LLM geçme/kalma eşiğini değiştirmez. Aday kimliği ölçümden önce güncel çekirdek tarafından dondurulur. Kapı geçildikten sonra iki audit, sonuçları üretmiş aynı aday kimliğine bağlı kod, spec, veri ve ölçüm motorunu denetler; yeni bir kimlik oluşturarak önceki ölçümle eşleşme şartı aşılamaz. Neon daha önce kodu yazmış olsa da audit yeni bir `self` bağlamında, geliştirici konuşma geçmişi ve savunması olmadan yapılır. Carbon farklı bir modelden ikinci denetimi sağlar; bu, hataların istatistiksel olarak bağımsız olduğu garantisi değildir.

İki denetçi de asgari ortak kontrol listesini uygular. Carbon ayrıca nedensellik, gözlem birimi, maliyetler ve deney tasarımını; Neon kod-spec uyumu, zaman kayması, sızıntı, eksik veri ve sınır durumlarını derinleştirir. Bulgular dosya/sembol, senaryo, beklenen ve gözlenen davranış, önem seviyesi ve yeniden üretilebilir kanıt taşır. Aynı adayın diğer denetçi raporu ilk teslimden önce pakette bulunmaz. Önceki sürümlerin ilgili düzeltme geçmişi iki tarafa eşit verilebilir.

Olumlu karar için iki denetimin de tamamlanması ve açık `critical` veya `major` bulgu bulunmaması gerekir. Biri bu seviyelerde hata bildirirken diğerinin onayı sonucu geçiremez. Çatışmalı bulgu önce deterministik yeniden üretimle çözülür; gerekirse sınırlı bir yeniden inceleme yapılır. Kanıtla kapanmayan çatışma engel olarak kalır. Denetçiler kod düzeltmez. Düzeltme analist kararına, yeni spec sürümüne ve geliştiriciye döner; değişen aday için ölçüm ve gerekli audit tekrarlanır.

İki rapor, aynı aday kimliğine bağlı ayrı ve değişmez alt artifact'ler olarak saklanır. Kontrol katmanı ikisi tamamlanmadan domain audit geçişi yapmaz. Çatışmalar değerlendirildikten sonra iki raporun kimlik ve hash'lerini taşıyan tek birleşik sonuç üretir; mevcut `lab audit`/`audit()` yolu yalnız bir kez uygulanır. Bu gereklidir: mevcut fonksiyon ilk çağrıda `gate_passed` durumunu değiştirir, ikinci bağımsız çağrı için aynı önkoşul artık sağlanmaz. Bulgu sessizce atılmaz; hangi bulgunun hangi kanıtla kapandığı birleşik kayıtta izlenir. Kanıtı eksik ciddi bir iddia doğrudan domain `fail` kaydı yapılabilecek geçerli bulguya dönüşene kadar incelemeyi bloke eder; şema şartları gevşetilmez.

### Promosyon ve son sınav

Audit sonrasında analist, mevcut protokol ve kayıtlı kanıta göre promote/kill/park kararını verir. Holdout metriklerini görerek bu kararı ayarlamaz. Son sınavı yalnız deterministik gate çalıştırır. Accepted/rejected sonucu ve hangi bilginin çalışma belleğine döneceği kontrollüdür; sonraki araştırmaya ham holdout eğrileri, parametre bazlı metrikler veya alternatif aday karşılaştırmaları sızdırılmaz. Kullanılmış sınav dönemi sonraki aday için yeniden dokunulmamış sayılmaz.

## 8. Denetimle güçlenen araştırma sözleşmesi

Mevcut evidence protocol B'de zorunlu kalır. `eligible_variants` önceden sıralanmış `pNN` listesidir. `observation`, `episode`, `entry_block` veya `exposure_block` değerlerinden birini alır. `block_days`, research/validation/holdout minimumları, `family_alpha` ve gerekçe koddan önce belirlenir. Binlerce korelasyonlu bar, binlerce bağımsız ekonomik olay diye sunulamaz.

Yeni protokolde kapıdan geçen aday, önceden kaydedilmiş eligible sırasındaki ilk geçen varyanttır; validation Sharpe'ını sonradan en yükseğe çıkarmak değildir. Negatif ve diagnostik kontrol varyantları `eligible_variants` dışında tutulur; yalnız önceden sıralanmış gerçek aday varyantlar promosyon alabilir. Bir kontrolün iyi görünmesi onu sonradan seçilebilir aday yapmaz. Geçmiş kayıtlarda legacy davranış olması, yeni B adaylarının protokolsüz açılmasına gerekçe olmaz. Eski role metinlerindeki en yüksek validation Sharpe'ına göre promosyon gibi yeni protokolle çelişen cümleler native skill'lere aktarılmaz.

LLM hesap bütçesi ile piyasa deney bütçesi ayrı tutulur. Aynı kanıtı daha iyi anlamak için iki bağımsız inceleme yapmak ile aynı veri üzerinde yeni eşikler taramak aynı işlem değildir. Ek tarama, yeni spec ve ölçülen alternatifler deneme/keşif kayıtlarına girer. Araştırma verisini ölçen başarısız bir deneme veya iptal edilmiş bir alternatif, işe yaramadığı için kayıttan silinmez.

İlk uygulama ayarı, kör analizden sonra en fazla iki kanıta dayalı düzeltme turu ve bir audit anlaşmazlığı turudur. Teknik tekrar, spec revizyonu ve araştırma denemesi ayrı sayaçlardır. Mevcut en fazla 10 hipotez revizyonu ve spec başına 30 parametre kombinasyonu üst sınırları aşılmaz. Bu ayarlar kalite ölçümüyle değişebilir; daha fazla token harcama isteği sınırsız hipotez taramasına izin olarak yorumlanmaz.

## 9. Görev sözleşmesi ve tek kanonik yazıcı

Her model görevi aşağıdaki kavramları taşıyan bir envelope kullanır. Bu alanlar yeni native task şemasının tasarımıdır; mevcut repo şemasında zaten var oldukları iddia edilmez.

| Alan | Amaç |
|---|---|
| `system_id`, `protocol_epoch` | Sonucun B'ye ve doğru deney protokolüne ait olması |
| `task_id`, `attempt_id`, `lease_token` | Mantıksal işi, teknik denemeyi ve geçerli çalışanı ayırmak |
| `role`, `skill_version` | Görev davranışı ve kullanılan talimat sürümü |
| `source_commit`, `context_hash` | Tam kod/bağlam kaynağı |
| `hypothesis_id`, `spec_version`, `candidate_id` | İşin bağlı olduğu bilimsel nesne; uygulanmayan alanlar boş |
| `expected_state`, `output_schema` | Eski duruma yazmayı ve biçim dışı teslimi önlemek |
| `allowed_output_paths`, `deadline`, `budget` | İşin izinli çıktısı ve kaynak sınırı |
| `model_requirement`, `runtime_identity` | Beklenen ve gözlenen native model/efor bilgileri |

İşçi kanonik registry, state, config, onaylanmış spec veya kabul edilmiş kodu doğrudan değiştirmez. Kendi staging alanında teslim üretir. Kontrol katmanı task ID, lease, şema, içerik hash'i, izinli dosyalar ve durum önkoşulunu denetleyerek uygular. Dosya yolu kontrolleri normalize edilmiş gerçek hedef üzerinde yapılır; path traversal, symlink veya Windows junction ile izinli alanın dışına çıkılamaz. JSON Schema doğruluğu tek başına yeterli değildir; kaynak gerçekten var mı, bulgu doğru adayda mı, test gerçekten çalışmış mı ayrıca kontrol edilir.

Tek yazıcılık bütün uygulamada yalnız bir dosyanın yazılması anlamına gelmez. İşçi kodunu ve raporunu, harness kendi geçici çıktısını üretebilir. Tekilleşen kısım resmi araştırma durumunun ve kabul edilmiş artifact'lerin yayınlanmasıdır. Holdout çalışanı bu kontrol sınırının ayrı ve kısıtlı bir parçasıdır; kilitli veriyi açma yetkisi başka bir role geçmez.

Domain state machine korunur: draft, spec_ready, implemented, gate_passed/gate_failed, audit_passed/audit_failed, holdout_test ve son durumlar mevcut yasal geçişleri izler. Yeni operasyonel bekleme durumları bu durumlara karıştırılmaz. Örneğin kota bekleyen `spec_ready` hipotez, sırf model cevap veremedi diye `gate_failed` yapılmaz. `audit_failed` durumundan mevcut makinenin izin vermediği bir geçiş icat edilmez.

Bekleme, ilgili görev ve hipotez bazında tutulur. Native broker önce `retry_after`, veri/pencere koşulu, lease ve kullanılabilir model kaynağına göre çalıştırılabilir işleri ayırır; ardından mevcut domain önceliklerini uygular. Mevcut `pick_next` bütün kartlarla doğrudan çağrılmaz: `holdout_test` en yüksek öncelikte olduğundan bekleyen bir aday aksi halde bütün kuyruğu kilitleyebilir. İleri sınav bekleyen adayın domain durumu korunurken diğer adayların analizi ve geliştirilmesi ilerler. Ortak kota havuzu tükenmişse bu kaynağı kullanan bütün model işleri bekler; bağımsız deterministik işler çalışabilir.

## 10. Kesinti, tekrar ve sınırlı kaynaklar

Görev kuyruğu ve lease bilgileri B'ye ait kalıcı bir SQLite dosyasında tutulabilir; mevcut bilimsel kayıt biçimleri JSON/JSONL olarak korunur. SQLite kullanmak tek başına iki depoyu atomik hale getirmez. Apply işlemi için yazma niyetini, önceden ayrılmış kayıt kimliklerini, beklenen hash'leri ve biten alt işlemleri tutan bir journal gerekir. Recovery gerçek domain sonkoşullarını kontrol ederek yarım işlemi tamamlar. Aynı task iki kez teslim edilse tek registry etkisi oluşmalıdır.

İşçi sonucu atomik olarak yazılıp doğrulanmadan görev tamamlandı işaretlenmez. Sonuç teslim edilmiş ama henüz uygulanmamışsa restart sonrası model tekrar çağrılmaz; hazır sonuç doğrulanıp uygulanır. Sonuç yoksa, eski çalışmanın sonlandığı doğrulandıktan sonra aynı mantıksal task yeni attempt ile devam eder. Süresi dolan lease yalnız yayınlama yetkisini kaldırır; native worker'ın durduğunu kanıtlamaz. Aynı konuşma slotu terminal durum veya desteklenen iptal sonucu doğrulanmadan yeniden kullanılmaz; böyle bir doğrulama yapılamıyorsa `WAITING_NATIVE_TERMINATION` durumunda kalır. Çalışıyor olabilecek eski worker eşzamanlılık hesabından düşülmez. Her attempt ayrı çıktı dizini ve değişmez girdi paketi kullanır; eski attempt'in yeni dosyalara yazamaması erişim testinde doğrulanır. Geç sonuç yeni işin üzerine uygulanamaz. Mevcut JSONL ve pending-spec recovery kodları bu katmanla birlikte kullanılır; bütün iş boyunca mevcut registry lock'unu tutup iç fonksiyonlarda yeniden aynı lock'u almaya çalışılmaz.

| Operasyonel durum | Otomatik davranış |
|---|---|
| `WAITING_QUOTA` | Belgeli retry zamanına veya sınırlı backoff'a kadar çağrı yapma; aynı göreve dön |
| `WAITING_DATA` | Gereken bağımsız veri sürümü tamamlanınca kaldığı aşamadan devam et |
| `WAITING_FORWARD_WINDOW` | Sınav dönemi bitmeden veya önkoşulları tamamlanmadan final ölçüm yapma |
| `WAITING_NATIVE_SESSION` | Yanlış konuşma/modelle devam etme; geçerli oturum geri geldiğinde yeniden doğrula |
| `WAITING_NATIVE_TERMINATION` | Eski native işin bittiği doğrulanmadan konuşma slotunu yeniden kullanma |
| `BLOCKED_PERMISSION` | Hangi yetkinin eksik olduğunu kaydet; başarı veya model hatası diye sınıflama |
| `BLOCKED_INTEGRITY` | Hash, branch, görev veya protokol uyuşmazlığında yazmayı durdur |
| `STOPPED` | Yalnız B STOP işaretini izle; aktif aşamayı kayıtlı durma politikasına göre sonlandır |

Native `parallel()` bir iş hata verince diğerlerini iptal edebildiğinden, tamamlanan her iş ayrı checkpoint üretir. Bütün grubu yeniden çağırarak kota harcanmaz. Başlangıçta aynı konuşmaya aynı anda iki görev gönderilmez. Görev tüketimini azaltmak için her kuyruk yoklamasında LLM uyandırılmaz; yalnız çalıştırılabilir iş olduğunda mesaj gönderilir.

CPU, RAM ve disk I/O bütçeleri kurulumda B'ye ayrılır. A ve B mantıksal olarak bağımsız olsa da aynı makinede sınırsız backtest başlatmak fiziksel kaynak bağımsızlığı sağlamaz. B için kaynak kotası ve bir ağır harness sınırı kullanılır. Google 20x paketini 20 eşzamanlı ağır ajan garantisi olarak yorumlayan bir ayar yapılmaz.

## 11. Fork geçmişi ve ileri sınav

Yeni branch geçmişin sıfırlanması anlamına gelmez. Başlangıç kartları, spec'ler, dersler, graveyard, kararlar, deneme ve keşif kayıtları, tüketilmiş holdout bilgisi kontrol katmanına ayrı kopya olarak taşınır. `fork_commit`, geçmiş kesim anı, kaynak sistem ve dosya hash'leri başlangıç manifestine yazılır. Yalnız geçici PID, lease, STOP ve yarım aktif CLI taslakları temizlenir; bilimsel geçmiş korunur. LLM'lere bu arşivin tamamı değil, mevcut bilgi sınırlarına uygun görünümü verilir.

Kimlikler dış raporda `system_id + local_id` ile ayrılır. Başlangıçta iki kopyada bulunan aynı hipotez, iki yeni araştırma başarısı sayılmaz. Eski sistemin audit/promote kayıtları yeni runtime'da otomatik yeni onay oluşturmaz. Kaynak, motor, protokol veya veri kimliği etkilenmiş bir aday yeniden doğrulanır; eski çalışma yalnız tarihsel delildir.

Başlangıç konfigürasyonunda holdout başlangıcı `2026-07-01`, veri penceresi sonu `2026-11-15` ve `evaluation_start` tanımsızdır. `lab/evidence.py` adayın sınav başlamadan önce onaylanmış olmasını, geçmiş ölçüm/keşifle çakışmamasını ve sınavın bitmiş olmasını ister. Dolayısıyla 29 Kasım 2026'da üretilecek yeni bir aday için bu eski dönem yeni ileri sınav olamaz.

B kurulumunda sahibi tarafından önceden belirlenmiş yeni sınav penceresi, universe seçimi ve veri planı gerekir. Bu tasarım commit'i insanın yönettiği `config/data.toml` veya diğer deney eşiklerini değiştirmez. Bu değerler hazır değilse araştırma, geliştirme ve audit uygun veri üzerinde devam edebilir; final sınav bekler. Ajan tarihleri geriye çekmez, eşiği düşürmez veya insanın config dosyasını kendiliğinden değiştirmez. Pencere değişikliği yeni protokol kimliğidir; mevcut adayların geçerliliği sessizce taşınmaz.

A ve B'nin aynı tarihsel piyasa verisini kullanması iki bağımsız bilimsel tekrar oluşturmaz. İkisini karşılaştırıp daha iyi sonucu seçmek ek bir seçim işlemidir. Canlı kullanım için sonradan tek kazanan seçilecekse ilgili aday aileleri ve A+B denemeleri birlikte değerlendirilir veya önceden ayrılmış dokunulmamış yeni bir sınav gerekir. Ayrı ledger dosyaları aynı dönemi iki kez dokunulmamış hale getirmez. Karşılaştırma raporu çalışma döngülerine geri bilgi taşımayan harici, salt okunur değerlendirmedir.

## 12. Uygulama dosyaları ve eski girişlerin kapatılması

Aşağıdaki yollar önerilen uygulama yerleşimidir. Skills ve workflow script'leri sürümlenir; kuyruk, conversation ID'leri, geçici task alanları ve hesap bilgileri runtime dizinlerinde tutulur.

| Dosya veya alan | Uygulamadaki sorumluluk |
|---|---|
| `AGENTS.md` | B'nin ortak değişmezleri; native sağlayıcı sınırı, korunan protokol, tek yazıcı |
| `.agents/skills/ag-native-task/SKILL.md` | Görev paketi okuma ve sabit workflow çalıştırma sözleşmesi |
| `.agents/skills/ag-native-analysis/SKILL.md` | Kanıtlı mekanizma ve bağımsız taslak |
| `.agents/skills/ag-native-protocol/SKILL.md` | Gözlem birimi, seçim bütçesi, negatif kontroller, çürütme |
| `.agents/skills/ag-native-synthesis/SKILL.md` | Çatışma çözümü, spec ve analist kararları |
| `.agents/skills/ag-native-develop/SKILL.md` | Spec'e sadık uygulama, teknik sorular ve staging teslimi |
| `.agents/skills/ag-native-audit/SKILL.md` | Adaya bağlı, kanıtlı denetim ve yeniden inceleme |
| `workflows/native_task.py` | Native self işçisini açan sabit Dynamic Workflow script'i |
| `lab/native/contracts.py`, `context.py` | Task/result şemaları ve bilgi sınırlarına uygun paket |
| `lab/native/broker.py`, `queue.py` | Sidecar görev iletimi, lease, bekleme, checkpoint |
| `lab/native/apply.py`, `recovery.py` | Sonuç uygulama journal'ı ve tekilleştirilmiş domain etkileri |
| `lab/native/preflight.py`, `publish.py` | Ortam/sağlayıcı kontrolleri ve yalnız B branch'ine kayıt |
| `config/native.toml` | Sistem kimliği, rol-model gereksinimleri ve yürütme sınırları |

Native karar ve audit kayıtlarında gerçek Gemini model kimliği, skill sürümü ve ilgili görev provenance'ı tutulur. Eski role dosyalarındaki sabit Claude model etiketleri yeni sonuçlara yazılmaz.

Yeni CLI köprüsü, örneğin `python -m lab native preflight`, `prepare-task`, `apply-result`, `run-harness` ve `status` işlemlerini sunar. Bunlar **önerilen yeni komutlardır**, mevcut komut olarak çalıştırılmamalıdır. Hiçbiri model API'si veya sağlayıcı CLI başlatmaz.

`lab run/cycle`, eski `scripts/run_*`, `lab/schedule.py` ve Claude/Codex router girişleri B'de native mod kontrolü olmadan çalışamaz. Aktif `scratch/codex_draft_card.json` gibi geçmiş sağlayıcıya ait taslak slotları yeni kuyruğa girdi sayılmaz. `.claude/agents` ve `CLAUDE.md` aktif görev çalışma alanlarından çıkarılır; tarihsel sürümleri Git geçmişinde kalabilir.

Mevcut `lab/gitops.py` içindeki `git add -A` ve genel `push origin HEAD` davranışı B yayınlayıcısına aynen taşınmaz. Yayınlayıcı beklenen clone kökünü, branch'i, upstream'i ve dosya allowlist'ini kontrol eder; sadece B'ye ait araştırma kayıtlarını gönderir. Yanlış branch'te işlem, değişiklik veya push olmadan reddedilir. Agent'ın Git yetkisi yoktur. Native görevin çalışma sırasında çekirdek `lab`, testler, skill'ler veya insan config'leri üzerinde yaptığı değişiklik geçerli strateji teslimi sayılmaz.

## 13. Kalite ve kabul ölçümü

Kalite hedefi daha uzun rapor değil; daha az ciddi hata, daha az dayanaksız varsayım, doğru uygulanabilir spec, bağımsız denetimde yakalanan gerçek kusurlar ve yeniden üretilebilir araştırma kararıdır. Fable 5.2 Max düzeyi bu repoda ölçüm olmadan garanti edilemez. Çoklu Gemini çalışmasının kazanımı, dar görevler, farklı hata perspektifleri ve bağımsız doğrulamayla aranır.

Kabul seti; geçmişteki zor spec'lerden seçilen sabit vakaları ve önceden hazırlanmış zaman sızıntısı, örneklem şişmesi, maliyet ihmali, parametre seçimi ve kod-spec uyuşmazlığı kusurlarını içerir. Altın cevaplar worker paketine konmaz; rubrik aday cevaplara bakılmadan dondurulur. Ölçüm; ağır kusur kaçırma oranı, yanlış alarm, uygulama düzeltme ihtiyacı, kaynak doğruluğu, süre ve gerçek kota tüketimini birlikte raporlar. Stratejinin geçmiş Sharpe'ı tek başına analist kalite puanı değildir.

| Kabul kapısı | Geçmesi gereken somut davranış |
|---|---|
| Sağlayıcı sınırı | Baştan sona görevde Claude/Codex/route/API model çağrısı yok; eski başlatıcı çağrısı süreç açmadan reddediliyor |
| Custom agent sınırı | Parent varsayılan, child yerleşik self; yüklenen global/plugin envanterinde yasak custom kullanım yok |
| Native model | Konuşma/model kimliği doğru; effort mirası doğrulanmış veya gözlem sınırı açık; sessiz model fallback'i yok |
| Otomatik devir | Analist, geliştirici ve iki audit aşaması insan mesaj taşıması ve ara onay olmadan tamamlanıyor |
| Sistem izolasyonu | B çalışması A dosyalarını, süreçlerini, STOP ve loglarını değiştirmiyor; yanlış branch yazımı reddediliyor |
| Bilgi sınırı | A'ya sonradan eklenen canary B paketine geçmiyor; holdout dosyaları shell ve dosya aracıyla okunamıyor |
| Kör görevler | İlk taslak veya audit canary'si diğer ilk teslime geçmiyor; parent geçmişinde olup görev paketinde olmayan canary taze self işçisine aktarılmıyor; transcript ve çalışma alanı sınırı gözleniyor |
| Tek uygulama | Aynı task sonucunu iki kez vermek tek bilimsel kayıt etkisi üretiyor |
| Birleşik audit | İlk rapor pass, ikinci rapor major bulgulu olduğunda hiçbir ara anda audit_passed oluşmuyor; tek birleşik domain kaydı var |
| Crash recovery | Teslim ile apply arasındaki kesinti hazır sonucu tekrar model çağırmadan işliyor; yarım apply toparlanıyor |
| Geç kalan worker | Eski iş sürerken lease dolması aynı konuşmaya ikinci iş başlatmıyor; eski attempt yeni attempt dosyalarına yazamıyor |
| Aday bütünlüğü | Audit sonrası kod/spec/veri/motor değişimi geçerli final sınavı engelliyor; güncel çekirdek regresyonları korunuyor |
| Kota ve oturum | Kota kesintisi beklemeye geçiyor; yanlış native ID/model ilerlemeyi durduruyor; aynı iş doğru yerden sürüyor |
| Takvim ve kanıt | Geçmişte başlamış veya bitmemiş final dönem ve kayıtlı tarama çakışması reddediliyor |
| Kuyruk ilerlemesi | Bir holdout adayı pencereyi beklerken başka adayın geliştirilmesi ve izinli yeni araştırma sürüyor |
| Hesapların ayrılması | Token, model tekrarları, piyasa denemeleri ve fork geçmişi doğru ayrı sayaçlarla raporlanıyor |

Kritik kontroller rapor biçimindeki testlerle değil, gerçek süreç ve dosya davranışıyla doğrulanır. Bir negatif testin yalnız “talimata uydu” diye geçmesi, erişim sınırı kanıtı sayılmaz. Bunlar bu tasarımda tanımlanan kabul kapılarıdır; mevcut doküman commit'inin çalıştırdığı testler değildir.

## 14. Uygulama sırası ve teslim sınırı

İlk uygulama parçası bağımsız clone/runtime/veri yerleşimini, başlangıç manifestini, aktif eski sağlayıcı yollarının kapatılmasını ve preflight'ı getirir. Ardından model çağrısı yapmayan native task adaptörü ve tek yazıcı journal'ı eklenir. Üçüncü parça normal konuşmaları, rol çalışma alanlarını, sabit native workflow'u ve App sidecar'ını bağlar. Dördüncü parça analiz/sentez/geliştirme/iki audit skill'lerini ve bilimsel teslim şemalarını yerleştirir. Son parça kesinti, kota, sınır ihlali ve uçtan uca kabul senaryolarını çalıştırır.

Kabul edilene kadar B üretim araştırması başlatılmaz. Main'e merge yapılmaz; A kendi akışında sürer. Bu belgeye ait commit yalnız final mimariyi ve belge indeksini ekler. Çalışan Antigravity kurulumunun, model kotasının veya kullanıcı makinesindeki dosya izinlerinin bu sohbetten kurulup doğrulandığı anlamına gelmez.

## Kaynaklar

Repo incelemesi aşağıdaki sabit kaynak sürümüne dayanır:

- [Başlangıç commit'i](https://github.com/ozncv2/algoritmic_hyblock/commit/7fd7b1c728f358168453d492b5fc5058bdfacde8)
- [Orkestratör](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/orchestrator.py), [ajan başlatıcıları](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/agents.py), [sistem ayarları](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/config/system.toml)
- [Aday kimliği](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/harness/candidate.py), [kanıt ve takvim](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/evidence.py), [durum makinesi](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/lab/state.py)
- [İnsan yönergeleri](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/NOTLAR.md), [veri takvimi](https://github.com/ozncv2/algoritmic_hyblock/blob/7fd7b1c728f358168453d492b5fc5058bdfacde8/config/data.toml)

Native ürün davranışları 29 Kasım 2026'da resmi kaynaklardan kontrol edilmiştir; bunlardan türetilen broker, task sözleşmesi ve izolasyon yerleşimi bu belgenin mimari önerisidir:

- [Issue #1890 ve repo yetkilisi yanıtı](https://github.com/google-antigravity/antigravity-cli/issues/1890#issuecomment-7228660501)
- [Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows/)
- [Yerleşik ve custom subagent davranışı](https://antigravity.google/docs/subagents/)
- [Sidecars ve native agentapi](https://antigravity.google/docs/sidecars)
- [Goal](https://antigravity.google/docs/commands/goal/)
- [Model ve düşünme seviyesi seçimi](https://antigravity.google/docs/models/)
- [Skills](https://antigravity.google/docs/skills/)
- [İzinler ve terminal sandbox sınırları](https://antigravity.google/docs/permissions/)
