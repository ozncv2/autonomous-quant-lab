# Hyblock analiz hızlandırma — eleştiri ve kanıt sonrası geliştirme planı

**Sürüm:** 3 · **Tarih:** 3 Aralık 2026 (Europe/Istanbul)  
**Durum:** İncelenmiş geliştirme tasarımı. Optimizasyonlar henüz uygulanmadı; canlı kabul yapılmadı.  
**Hedef:** antigravity-native · **Teslim:** mevcut ayrı dokümantasyon PR'ı.  
**İnceleme kaynağı:** İlk test kanıtı [f7157b7f42cd3993ba3ecf67f291fd1e94653300](https://github.com/ozncv2/algoritmic_hyblock/tree/f7157b7f42cd3993ba3ecf67f291fd1e94653300). V3 yeniden kontrolü [03bbe077928292a195b669bb5a84f874ff32739d](https://github.com/ozncv2/algoritmic_hyblock/tree/03bbe077928292a195b669bb5a84f874ff32739d): manifestteki 185 kaynak/config/workflow/skill/test dosyası aynı; araştırma kanıtları ilerlemiş.  
**Kanıt ve eleştiri kaydı:** [17-analiz-hizlandirma-kanit-ve-elestiri.md](17-analiz-hizlandirma-kanit-ve-elestiri.md). Bu kayıt, çalıştırılan testlerle henüz geliştirilmemiş özelliklerin kabul testlerini ayırır.

## 1. Nihai kapsam kararı

Hedef aynı 2 vCPU / 16 GB VM üzerinde, mevcut araştırmanın kalite, veri ve hafıza kapsamını koruyarak beklemeyi ve gereksiz tekrarı azaltmaktır. V3, normal P1 kapanışını bugünkü receipt güven modeliyle hizalar; kapsamı belirli P4A geliştirmesini yeniden açar. Kanıtlanmış dar bir karşıörnek bütün optimizasyon seçeneklerinin kalıcı yasağı olarak yorumlanmaz.

**İlk geliştirme:** mevcut kayıtları doğru ölçmek (P0A); mevcut bağımsız ajan çiftlerini bugünkü receipt güven modeliyle paralelleştirmek (P1); yalnız mekanik kaynak hatalarını mevcut görev mekanizmasıyla doğrudan geliştiriciye döndürmek (P5). Normal batch için ek harici controller-idle API/acknowledgement aranmaz. Gerçek App'te join/receipt, kardeş hata izolasyonu ve kesinti/recovery entegrasyonu yine sınanır; bu, var olmayan bir dış API keşif kapısı değildir.

**Koşullu geliştirme — P4A:** Kapsamı belirli deterministik strateji kaynaklarında, aynı bilimsel kontrolleri backtest öncesinde bir kez tam uygulayan birleştirme yeniden plandadır (§9). Desteklenmeyen kaynak mevcut iki kontrol yolunda kalır; yeni fikir elenmez. Yalnız numpy.random adını yasaklamak bu uygunluk sözleşmesini tamamlamaz. Kapsam/kimlik, kalan kontrol→simülasyon sırası, freeze ve failure/recovery eşdeğerliği uygulama kabulünde gösterilir; her yeni stratejiye zorunlu iki tam replay yüklenmez.

**Bu sürümde üretime alınmayacaklar:** bütün serbest Python kaynaklarına koşulsuz P4A açılması; strateji ağırlıklarını çağrılar arasında paylaşma (P4B); keyfi prepare_features önbelleği. Karşıörnekler genel determinizm iddiasını çürütür, geçmiş stratejilerde kalite kaybı veya bütün P4A tasarımlarının hatalı olduğu kanıtı değildir.

**Ek araştırma grupları (P6):** teknik tasarımı aşağıda tamamlanmıştır, fakat bilimsel kalite ve tam bağlam koşulları çözülmeden ek admission üretimde kapalıdır. Kullanıcının kalite şartı yalnız kayıtların veya test isimlerinin korunmasına indirgenmez. Mevcut uyarı politikası sessizce yeni ret eşiklerine çevrilmez. Çözülmemiş bilimsel güvence, bir açıklama paragrafıyla sağlanmış kabul edilmez.

### Korunacak koşullar

- Mevcut controller, sidecar, SQLite kuyruk, altı lane ve tek ağır ölçüm worker'ı korunur. VM, disk, swap veya harici hesaplama kapasitesi artırılmaz.
- Model/efor politikası, tam prompt alanları, mevcut bağlam kapsamı, hipotez kartları, dersler, başarısız çıktılar ve düzeltme geçmişi korunur. Gözlenmeyen model metadata'sı üretilmez.
- Varyantlar, ablation/plasebo kolları, Hyblock bağımlılık kontrolü, beş kesim ve iki bağımsız audit korunur. P1/P5 bunların koşum sayısını değiştirmez. P4A ancak §9 kabulü geçen kapsamda tekrarlanan kontrol fazını kaldırabilir; kalan bilimsel testler eksilmez. Yeni bir LLM audit katmanı eklenmez.
- Veri/split/maliyet/holdout sınırı ve aday kimlikleri değişiklik sırasında korunur. Ölçülmemiş sonuç, tahmini zaman veya mock native receipt gerçek başarı sayılmaz.
- Ham veri, ledger/trial/exposure, receipt, kaynak, ders veya checkpoint silinmez. Cache temizliği yalnız yeniden üretilebilir cache nesnelerine uygulanabilir.
- A sistemi, G sürücüsü ve NOTLAR.md değişiklik alanı değildir.
- Token kotası paralellik sınırı değildir. Gerçek platform kabiliyeti, tam bağlam teslimi, kaynak sınırı ve kalite koşulu belirleyicidir.

## 2. Başlangıç verisi ve kanıt sınırı

Aşağıdaki değerler kullanıcının VM'den ilettiği baz rapordur. Ham queue.sqlite3, operations dosyaları ve cgroup dökümleri bu inceleme ortamında bulunmadığından bağımsız VM ölçümü etiketi verilmez. Rapor saklanır; P0A tarafından aynı pencere ve kimliklerle yeniden üretilebilir hale getirilecektir.

| VM raporundaki ölçü | Değer | Yorum |
|---|---:|---|
| Gözlem penceresi | 32,65 saat | Kesin UTC başlangıç/bitiş rapora bağlanacak |
| LLM aktif olarak raporlanan süre | 28,49 saat / yaklaşık %87,3 | Gerçek model üretimi ile iş işgali henüz ayrılmadı |
| Yerel worker | 9,58 saat / yaklaşık %29,3 | CPU tüketimiyle aynı ölçü değil |
| LLM + worker örtüşmesi | 6,77 saat / yaklaşık %20,7 | Birleşim hesabında iki kez sayılmaz |
| Yalnız worker | 2,81 saat / yaklaşık %8,6 | 9,58 − 6,77 ile uyumlu |
| İkisinin de boş olduğu | 1,34 saat / yaklaşık %4,1 | Tamamı publish gecikmesi sayılamaz |
| leakcheck | 18 koşum; 260,8 dakika | Ortalama 14,49 dakika |
| backtest | 16 koşum; 296,2 dakika | Ortalama 18,51 dakika |
| holdout | 7 koşum; 17,8 dakika | Ortalama 2,54 dakika |
| cgroup / OOM | 42/42 worker 12 GiB, swap 0; H-0037 OOM | Kullanıcı/VM raporu; burada canlı limit ölçülmedi |

Faz toplamı 574,8 dakika = 9,58 saattir. Leakcheck'in bu toplam içindeki payı %45,37'dir; kaldırılabilir iş veya uçtan uca hızlanma değildir. 18 + 16 + 7 = 41 faz koşumu ile 42 worker sayımı farklıdır. Retry/OOM/pencere farkı olası açıklamadır; ham kayıtla eşleştirilene kadar seçilmiş açıklama yoktur. Süre birleşimi 32,64 saat çıkar; 32,65 ile 36 saniyelik fark yuvarlamayla uyumludur ve uydurma aralığa dağıtılmaz.

Koddan doğrulanan temel sınırlar: kuyrukta aktif lane/task benzersizliği, tek controller admission'ı, tek ağır worker, sabit tam görev paketleri ve iki ayrı _checks koşumu vardır. Broker bütün DONE geçmişini her tick'te çözümlemez; aktif durumları filtreler. Bu nedenle DB içerik tekilleştirmesi acil hız işi olarak eklenmez. Güncel hook'ta _has_active_attempt adlı fonksiyon yoktur.

## 3. Hız hesabı ve başarı ölçütü

Mevcut bir turdaki iki fikir süresi I1/I2, iki eleştiri C1/C2, sentez S ise seri bölüm I1+I2+C1+C2+S; güvenli paralel çiftler max(I1,I2)+max(C1,C2)+S+batch ek yüküdür. Kazanç min(I1,I2)+min(C1,C2) eksi ek yüktür. Audit çiftinde de aynı mantık geçerlidir. Hazır olmayan işi sırf çift oluşturmak için gereksiz bekletmek kazancı azaltır; pair bekleme maliyeti ayrıca raporlanır.

Bu formül gerçek kayıtlarla doldurulmadan toplam hız çarpanı verilmez. Toplam LLM işgali %87 diye bütün analiz otomatik iki kat hızlanmaz; sentez, bağımlılıklar, veri hazırlama, recovery ve yayın seri bölümleri kalır. P1 sonrası worker darboğazı değişebileceğinden P0 tekrar değerlendirilir.

Son karşı değerlendirmedeki %1–2, 1,3x ve 1,5–1,7x değerleri ölçülmüş sonuç değildir. 32,65 saatte 1,5x için 10,88 saat, 1,7x için 13,44 saat net duvar süresi tasarrufu gerekir. Leakcheck toplamı 4,35 saattir; bunun tamamı kaldırılabilir değildir ve LLM ile örtüşen kısmı bilinmiyor. Bu rakamlar hedef olarak denenebilir; beklenen veya garanti kazanç diye kullanılmaz. Geliştirmeye başlamak için bütün kazancın önceden ölçülmüş olması gerekmez; üretim açılışı ve sonuç beyanı gerçek kabul/ölçüme bağlıdır.

V varyant, K kesim ve araştırma filtresini geçen P varyant için mevcut kontrol+ölçüm çağrısı 2×V×(K+2)+V+P'dir; bağımlılık müdahaleleri ayrıca çalışır. V=30, K=5, P=0..30 için 450–480 target_weights çağrısı vardır. Koşullu P4A için 240–270 çağrı hesabı aritmetik olarak mümkündür; kabulü geçen kapsamda yalnız yinelenen faz kalkar. Bu sayılar dependency müdahaleleri ve I/O dahil ölçülmüş süre değildir; P1/P5 veya desteklenmeyen kaynakların iki-kontrol yolunda mevcut çağrılar korunur.

Tek ağır worker'ın aday başına gerçek servis süresi W dakika ise ideal üst sınır 1440/W aday/gündür; kesinti, teknik hata, audit/holdout ve kuyruk bunu düşürür. Kabul ölçütleri: ölçümü tamamlanan aday/gün, uçtan uca p50/p95, aynı veri/sonuç kapsamı, tepe kaynak, yeniden iş, mükerrer olmayan fikir ve kapanmış terminal aday sayısıdır. Yeni H kaydı veya daha çok model çağrısı tek başına hız başarısı değildir.

## 4. İş paketleri ve gerçek uygulama sırası

Paket numaraları ilk planla karşılaştırmayı korur; aşağıdaki sıra yürütme sırasıdır.

| Sıra | Paket | Kesin kapsam / giriş kapısı |
|---|---|---|
| 1 | P0A | Mevcut kayıtların salt okunur baz ölçümü; eksik veri unknown |
| 2 | P1 tasarım/entegrasyon | Mevcut native await + receipt sözleşmesini batch'e genişlet; ek idle API şartı yok |
| 2 | P5 | Apply tarafındaki mekanik red için bounded successor developer zinciri |
| 3 | P1 | Join/receipt, hata izolasyonu ve recovery kabulüyle farklı iki lane'li mevcut çiftler; tek batch/controller |
| Gerektikçe | P0B | Eksik iç faz ölçümleri; kimlik güvenli tek rollout |
| Koşullu geliştirme | P4A | Desteklenen deterministik kapsam, kalan tam kontroller/freeze ve lifecycle eşdeğerliği; uygun olmayan kaynak eski yolda |
| Ölçülürse | P4C | P4A dışındaki iki-kontrol yolunda küçük aşama teslimi |
| Ölçülürse | P2 / dar P3 | Tam eşdeğer veri/engine dönüşümü; net süre ve bellek kabulü |
| Koşullu tasarım | P6 | P1 + kapasite + tam feedback + bilimsel kalite şartı; varsayılan kapalı |
| En son, gerekirse | P7 | Publish gerçekten kritik gecikmeyse aynı sidecar'da ayrıştırma |
| Üretim dışı | Koşulsuz P4A / P4B / keyfi prepare API | Bütün kaynaklara otomatik onay ve ağırlık paylaşımı yok |

İşler ayrı geliştirilebilir; aynı kaynak/kimliği etkileyen rollout güvenli tek pencerede koordine edilir. Canlı kabulü olmayan bir paket diğer bağımsız işleri durdurmaz. Bu sıralama için yeni servis, kaynak artışı veya ücretli veri/model gerekmez.

## 5. P0 — Önce doğru baz ölçümü

### Mevcut kayıtların gerçek sınırı

- `queue.py` attempts tablosunda `created_at` ve son `updated_at` bulunur; tam durum geçiş geçmişi yoktur. `updated_at` heartbeat/terminal/result işlemlerinde değişir; doğrudan model bitişi veya başlangıcı sayılamaz.
- `TerminalEvidence` zorunlu bitiş zaman damgası taşımaz. Result dosyasının zamanı modelin üretim süresi ile eş anlamlı değildir.
- `processes._launch` aynı operation kaydında `launched_at` ve `attempts` değerini yeniler; `worker_started.json` yeni attempt'te tekrar yazılır. İlk başarısız attempt süreleri bu dosyalardan tek başına geri kazanılamayabilir.
- `worker.main` result'a zorunlu `finished_at` yazmaz. `processes.reconcile` durumunu sonradan `finished` yapabilir; gözlem zamanı gerçek process çıkış zamanından farklıdır.
- `broker.collect` yalnız DISPATCHED/RUNNING/WAITING_NATIVE_TERMINATION/RESULT_READY işleri okur; bütün DONE geçmişini her 10 saniyede parse etmez. Şu anda DB tekilleştirmesi acil hız işi sayılmaz.

### Uygulama

1. Mevcut B kayıtlarından, belirtilen `[t0,t1)` penceresine ilişkin salt okunur snapshot/rapor çıkar. SQLite için `mode=ro` bağlantı veya SQLite backup API ile tutarlı görüntü kullan; çalışan WAL dosyasını tek başına kopyalama. Runtime DB'yi NativeQueue constructor'ı ile açma; constructor şema/WAL ayarı yapar.
2. Başlangıç ve bitişin kaynağını her aralıkta taşı: operation/attempt kimliği, action, hipotez, attempt numarası, UTC sınırları, kaynak dosya alanı, güven seviyesi. Native log/runtime gerçek turn zamanı varsa kullan; yoksa `dispatch-to-terminal occupancy` olarak adlandır. Dosya mtime yalnız açıkça etiketlenmiş tahmindir; Git checkout mtime'ı kullanılmaz.
3. Aynı job'ın birden çok denemesini ayrı tut; task sayısı, process-launch sayısı, logical operation sayısı, successful completion sayısı ayrı raporlanır. Yinelenen receipt aynı attempt'i çoğaltmaz. Retry'da üzerine yazılmış geçmiş `unknown` kalır.
4. Aralıkları pencereye kırp; negatif/ters saatleri hata olarak göster; açık aralığı gözlem anına kadar `right_censored` say. Unknown aralıkları sıfır veya boş zaman diye işleme.
5. LLM ve worker aralıklarının ayrı birleşimlerini, kesişimini, yalnız-L, yalnız-W ve gözlenmiş boşluklarını hesapla. Paralel iş sürelerini toplamak duvar süresi değildir. Bilinmeyen kapsam varsa boş zaman sonucu üst/alt sınır veya unknown olarak çıkar.
6. Worker memory sonuçlarında RSS yanında gerçek cgroup `memory.current/peak`, `memory.stat` anon/file/file_mapped ve `memory.events` oom/oom_kill kaynağını belirt. `MemoryMax` config tek başına uygulanmış limit kanıtı değildir. Kalıcı mmap page cache'i cgroup sınırından muaf sayılmaz.
7. Günlük hedef ölçütü yalnız yeni H kayıtları değil, ölçümü/audit'i tamamlanan adaylar, terminal sonuçlar, mükerrer olmayan fikir üretimi, teknik yeniden iş ve aday yaşam döngüsü gecikmesidir. Kârlılık ve geçmiş test başarısı hız metriği yerine geçmez.

P0A bir raporlama/inceleme aracıdır; canonical registry, lessons, ledger, exposure, candidate veya source kimliği değiştirmez. Git kimliği dışında ayrı çıktı alanı kullanır. Kaynak çalıştırılmadan sadece okuma/JSON/SQLite çözümlemesi yapar.

### P0B: gerçekten eksik olan ölçümler

İç veri okuma/prepare/check/simülasyon süreleri mevcut kayıttan çıkarılamıyorsa P0B olarak tek bir planlı kod tesliminde eklenir. `runner.py` veya `worker.py` değişikliği `_engine_id()`'yi değiştirir. `broker.py`/`queue.py` değişikliği motoru değiştirmese de `source_hash`'i değiştirir. Telemetriyi kimlik hash'inden sessizce çıkarma.

Yeni olay kaydı attempt/phase/sequence ile idempotent ve eklemeli olmalı; her poll'da satır eklememeli. Process-local süre için monoton saat, süreçler arası birleştirme için UTC ve süreç başlangıç kimliği tutulur. Yanlış saat/eksik olay bir araştırma kararını değiştirmez; ölçüm hatası olarak görünür. Engine değişimleri güvenli tek rollout penceresinde gruplanabilir; farklı özelliklerin kabulü yine ayrı gösterilir.

P0 dosyaları: yeni salt okunur rapor script'i; ihtiyaç halinde `queue.py`, `broker.py`, `processes.py`, `worker.py`, `runner.py`, `status.py`, workflow olayları. Kabul: overlapping interval union, retry overwrite, missing finish, crash, clocks ve OOM attempt dahil fixture; aynı input/output araştırma metrikleri değişmez.

**Ek ölçüm kuralı:** Worker wall time, CPU time değildir. CPU darboğazı iddiası için process/cgroup CPU ölçüsü ayrıca gerekir. P0A kaynak deposunu veya controller kimliğini değiştirmeyen, salt okunur raporlama olarak yürür; paketlenmiş yeni bir script source_identity kapsamındaki scripts/native_* altında dağıtılırsa artık P0B'nin güvenli kimlik geçişi gerekir.

## 6. P1 — Mevcut bağımsız çiftlerin güvenli native paralelliği

### 6.1 Kapsam ve korunan sınır

İlk sürüm yalnız mevcut bağımsız `idea-carbon + idea-neon`, aynı önerinin iki kör `critique` işi ve aynı frozen adayın `audit-carbon + audit-neon` çiftini bir canonical `workflows/native_task.py` çağrısı içinde çalıştırır. Yeni araştırma grubu, aynı lane'de çok slot, iki developer veya çoklu yerel worker bu teslimin dışında kalır. Altı lane, bir controller, bir sidecar, bir ağır worker, aynı profil/model politikası ve bütün prompt/çok turlu aktarım kapsamı korunur.

`runtime.max_active=1` controller'ın dış araştırma çağrısı rezervasyonudur. Yeni `llm_parallelism=2`, bu tek rezervasyonun içindeki farklı lane'li çocuk sayısıdır. Mevcut `UNIQUE active_lane` ve `UNIQUE active_task` indeksleri korunur. Bu ayrım, eski `claim()` sayacını sessizce aşarak uygulanmaz.

### 6.2 Kodda doğrulanan boşluklar

- `queue.py:237–269` ve `broker.py:189–199` bugün aktif attempt sayısını küresel sınır olarak kullanır; tek batch içindeki iki claim için ayrı transaction gerekir.
- `native_task.py:367–384` her `BaseException`'ı `RuntimeError` yapar. Bu haliyle doğrudan `parallel()` içine koymak iptali ve kardeş izolasyonunu bozabilir.
- `broker.collect` (`112–139`) normal workflow_return receipt'ini doğrulayıp `confirm_terminal` çağırır; `queue.confirm_terminal` attempt'i inactive yapar. Native workflow receipt yazdıktan sonra henüz log/lock cleanup yapıyor olabilir (`361–390`). Mevcut normal yol ayrıca App final/idle sorgulamaz; P1 de daha güçlü bir harici kapanış şartı eklemez.
- `broker._recovery` (`62–91`) receipt olmayan kesinti/belirsizlikte mevcut controller'a gerçek native task durumunu uzlaştırma istemi gönderir. Bu arıza yolu normal başarı koşuluyla karıştırılmaz; API icat edilmez.
- `scripts/native_hook.py` içinde `_has_active_attempt` yoktur. `handle_event` (`378–421`) worker araç sınırını controller kimliğine göre sürekli uygular; bunu aktif attempt sayısına bağlayıp gevşetmek yanlıştır.
- Hook olayları yalnız `SessionStart`, `PreInvocation`, `PreToolUse` (`34`) içerir. Mevcut bir completion/PostToolUse callback'i varmış gibi tasarım yapılamaz.
- `maintenance._research_busy`, `bootstrap._assert_idle` dışında **`bootstrap.runtime_status`, `controller.refresh_supervisor` ve `startup.run` içindeki restart kararı** da yalnız `active_lanes`/active attempts üzerinden boşluk çıkarır. Bu okurlar atlanırsa bütün çocuklar terminal olduktan sonra henüz kapanmamış batch sırasında bakım/restart olabilir.

### 6.3 Kimlik ve rezervasyon

Eklemeli iki tablo yeterlidir: `dispatch_batches` ve `batch_members`. Batch kimliği; controller/acceptance kimliği, source/workflow hash'leri, tek kullanımlık invocation nonce, sıralı üyelerin task/attempt/payload hash'leri ve manifest sürümüne bağlıdır. Kimlik alanları immutable; durum/timing/gözlem alanları ayrı tutulur. Bir controller için `active=1` olan tek batch'i partial unique index korur.

Ortak binding/dispatch sahipliği altında controller kabulü, STOP/bakım ve kaynak kapıları doğrulanır. Ardından `claim_batch()`, `BEGIN IMMEDIATE` içinde yalnız kuyruk üyeliği, aktif/belirsiz rezervasyon veya legacy attempt bulunmaması, READY durumu, farklı lane'ler, eşleşen round/öneri veya candidate kimliği, bağımsızlık ve en fazla iki üye şartını atomik denetleyerek bütün claim'leri alır. Bir üye alınamazsa hiçbiri alınmaz. Dosya tabanlı kontrol kapıları SQL transaction'ın parçası sayılmaz. Eski `claim()` aktif batch'i atlayamaz; legacy attempt de batch claim'i engeller. Non-controller eski yolun davranışı değişmez.

Her üyeye mevcut açık `inbox/<task>/<attempt>/task.json` yolu verilir; `current.json` batch üye seçiminin otoritesi olmaz. Canonical workflow önce bütün manifest/payload/profile/path kimliklerini kontrol eder, sonra çocuk başlatır. Task/attempt veya başka batch'e ait result/receipt yeniden kullanılamaz.

Transport öncesi `SEND_INTENT` kalıcılaşır. Intent sonrası timeout/crash **belirsiz teslimdir**; yeniden gönderilmez. Intent hiç yazılmamış reservation ancak bütün transport yollarının intent sonrası çalıştığı doğrulanmışken, aynı dispatcher kilidi ve transaction altında `ABORTED_UNSENT` olarak kapanabilir; bu yerel rezervasyon iptali native terminal receipt diye kaydedilmez. Intent varsa “dispatch.json yok” veya “task bulunamadı” gönderilmemişlik kanıtı değildir.

### 6.4 Çocuk yürütmesi ve hatalar

Mevcut tek iş gövdesi aynı dosyada `_run_child` benzeri iç fonksiyona ayrılır. Her çocuk ayrı `agent(...)`, ayrı şema ve tam frozen prompt/çok turlu ACK akışını kullanır. Peer cevapları veya parent geçmişi aktarılmaz. Tam sonuç döndüğünde `result.json`, ardından kimliğe ve tam result hash'ine bağlı mevcut çocuk `receipt.json` hemen atomik yazılır. Başarılı kardeş diğerinin bitmesini bekleyerek yalnız bellekte tutulmaz.

Normal çocuk istisnası, dış `parallel()`'a taşınmayan sonuç zarfına çevrilebilir; ancak **exception yakalamak native çocuğun bittiğini kanıtlamaz**. `await agent` gerçekten dönmüşse mevcut `workflow_return` semantiğiyle terminal kanıt yazılabilir. Çağrı başlamadan deterministik preflight hatası olmuşsa hiç başlatılmadığı ayrıca kaydedilir. Await sırasında hata/timeout olup gerçek terminal gözlenmemişse hata kaydı tutulur, attempt ve lane belirsiz kalır.

`asyncio.CancelledError` ayrı yakalanır, best-effort hata/iptal gözlemi yazılır ve **yeniden fırlatılır**. `KeyboardInterrupt`/`SystemExit` de normal çocuk hatası gibi yutulmaz. İçteki eski `except BaseException: raise RuntimeError` dahil bütün katmanlar bu davranışa uymalıdır; yalnız en dış wrapper'ı değiştirmek yetmez. İptal istendi kaydı, `cancelled` terminal kanıtı değildir. `running.lock` sadece mevcut kesin terminal/pre-start şartıyla temizlenir; belirsizliğin süresine göre silinmez.

Sonuçlar derhal dayanıklı toplanır/doğrulanır; canonical apply ise manifestteki sabit ordinal sırasına bağlıdır. Mevcut next_result yalnız hazır sonuçları sıraladığı için tek yazıcı tek başına bu garantiyi vermez. Önceki üye unknown iken sonraki kabul edilmiş çıktı silinmeden bekler. Önceki üye applied veya gerçek terminal sonrası açık failed/retired disposition aldığında sıra ilerler. Mevcut apply journal tam bir kez uygulamayı korur. Pair'ın sonraki bağımlı aşaması iki gerekli sonuç da uygulanmadan açılmaz. İlk sürümde aynı kart/spec'e yarışan canonical geliştirici yazıcısı yoktur. Sonuçların bitiş sırası, round/candidate kimliğini veya hangi girdinin hangi eleştiriye bağlandığını değiştiremez.

### 6.5 Normal kapanış: mevcut receipt güven modelinin batch'e genişletilmesi

**Bütün çocukların gerçek terminal durumlarını birleştiren son `batch_receipt.json`, normal batch kapanışı için yeterlidir.** Bugünkü tek-iş sistemi de receipt'i dış workflow süreci kesin çıktıktan sonra yazmaz. V2'de buna eklenen harici final/idle şartı mevcut güven modelini gereksiz güçlendiriyordu; kaldırılmıştır. 154/155 başarı beyanı veya 10 saniyelik poll aralığı doğruluk kanıtı yapılmaz. Dayanak doğrudan mevcut kodun receipt'e verdiği yetkidir.

Normal sıra:

1. Her çocuk gerçek native dönüşten sonra kendi result/receipt'ini hemen atomik kalıcılaştırır; kendi lock/finally temizliğini tamamlayıp join'e döner. Başarılı kardeşin çıktısı diğerinin durumundan bağımsız korunur.
2. `parallel()` tamamlanınca wrapper bütün üyelerin gerçek terminal durumlarını, manifest/nonce/controller/source/task/attempt kimliklerini ve tam receipt/result hash'lerini doğrular. Bir Exception zarfının dönmesi native await'in dönmüş olduğu anlamına gelmez; unknown üye varsa başarılı kapanış mührü yazılmaz.
3. Bütün üyeler kesin terminal ise `batch_receipt.json` **workflow'un son kalıcı işi** olarak atomik yazılır. Bundan sonra native await, yeni dispatch, araştırma state mutasyonu veya henüz tamamlanmamış state taşıyan cleanup yoktur. Python/OS çıkışıyla atomik dosya yazma garantisi aranmaz; mevcut trust modeli korunur.
4. Broker bu receipt'i ve üyelerini doğrulayarak batch'i transaction içinde kapatabilir. Ayrı App API'si, PostToolUse hook'u, parent model acknowledgement'ı veya controller-idle belgesi normal yolun şartı değildir. Çocuk receipt'leri tek başına batch rezervasyonunu kapatmaz.

`conversation_api_connection_verified=false` normal P1 kapanışını engellemez. Canlı kabul, mevcut App'te gerçek paralel çağrı, normal join/receipt, kardeş hata izolasyonu ve kontrollü kesinti/recovery entegrasyonunu sınar. Bilinmeyen bir API'yi bulmaya bağımlı değildir. Eksik receipt, pending teslim veya unknown çocuk ise §6.6'daki mevcut gerçek recovery sınırında kalır; timeout veya lease terminal sayılmaz.

#### Batch durumları

| Durum | Anlamı | Yeni dış çağrı/bakım/restart |
|---|---|---|
| `RESERVED` | Transaction tamam, henüz send intent yok | Engelli; yalnız kanıtlı unsent reservation iptali mümkün |
| `SEND_INTENT` | Transport yapılmış olabilir | Engelli; otomatik resend yok |
| `INFLIGHT` | Çocuk/normal wrapper çalışıyor veya final receipt henüz toplanmadı | Engelli; çocuk sonuçları kalıcı toplanabilir |
| `RECONCILING` | Eksik/bozuk final receipt, unknown çocuk veya pending invocation belirsizliği | Engelli; mevcut native durum uzlaştırması |
| `CLOSED` | Doğru final batch receipt veya açıkça kaynaklandırılmış gerçek recovery kanıtı ve bütün üyeler doğrulandı | Diğer mevcut kapılar da uygunsa serbest |
| `ABORTED_UNSENT` | Send intent öncesi reservation deterministik iptal edildi | İzler korunarak yeni attempt mümkün |

Durum adları öneridir; yeni Job states üretmek gerekmez. Çocuk task/attempt sözleşmeleri mevcut state machine üzerinden sürer. Kapanış transaction'ı üye terminal ve manifest/kanıt eşleşmesini denetler, sonra batch active bitini bırakır; `CLOSED` tekrar işlenirse no-op, çelişen kanıt ret olur. Normal başarıda ayrıca `AWAITING_NATIVE_CLOSE` durumu eklenmez.

### 6.6 Eksik mührün ve belirsiz gönderimin recovery yolu

`broker.collect` batch üyelerini mevcut child doğrulamasıyla toplar; legacy `confirm_terminal` bir çocuğu inactive yaptığında **batch active kalır**. Batch'e bağlı her çocuk için ayrı recovery istemi göndermek yerine mevcut `_recovery` mekanizmasının batch sürümü kullanılır: aynı kayıtlı controller, tek backoff marker, tam batch/üye/nonce/hash kimlikleri, transcript/peer cevabı okumadan gerçek native durum sorgusu. Yeni araştırma worker'ı veya ikinci controller açılmaz.

- Bütün çocuklar terminal, batch mührü yok: mevcut hash'li çocuk kanıtlarından deterministik bir **recovered manifest** üretilebilir; bunun kaynağı broker reconstruction olarak işaretlenir, özgün workflow receipt'iymiş gibi yazılmaz. Final receipt eksik olduğu için kesilmiş wrapper/pending teslim mevcut gerçek native recovery ile uzlaştırılır. Reconstructed manifest tek başına özgün workflow receipt'i olarak kabul edilmez; bu ek uzlaştırma normal geçerli final receipt yoluna taşınmaz.
- Bir çocuk sonucu DB'de kimliği doğrulanıp kabul edilmiş (RESULT_READY/APPLYING/DONE), kardeşi belirsiz: kabul edilmiş sonuç korunur ve yeniden modele sorulmaz. Yalnız diskteki sonuç kabul edilmiş sonuç değildir. Broker toplamadan lease dolup mevcut reap politikası attempt'i invalidated yapmışsa raw result/receipt korunur, retired/stale gerekçe kaydedilir ve yalnız ilgili üyeye mevcut sınırlı retry uygulanabilir. Geç sonucun kabul yetkisi bu refactor'da genişletilmez. Gerçek terminal olmadan retry/slot reuse yoktur.
- Terminal `completed`, result yok: sonuç teslimi eksiktir; başarı oluşturulmaz. Eksik sonuç mevcut arıza/repair politikasıyla ele alınır, kardeşin sonucu kaybolmaz.
- Gerçek native `failed/cancelled`: mevcut retry bütçesi/backoff uygulanır; yalnız gerekli başarısız çocuk yeni attempt alır. Başarılı kardeş aynı group lineage içinde korunur. Yeni attempt, kapanmış eski batch'le karışmaz.
- `not_started` ancak **özgün dispatch mesajının/pending invocation'ın sonradan başlayamayacağı da gerçek olarak uzlaştırılmışsa** kullanılabilir. Task listesinde görünmemek yeterli değildir; geç gelen eski teslimat yarışı bu kabulde test edilir.
- Native durum active/unknown veya bu kabiliyet kullanılamıyor: batch açık, controller busy, kaynak/config/binary değişimi ve yeni dispatch engelli kalır; mevcut olay kaydı üzerinden denetimli native uzlaştırma gerekir. Kullanıcıdan rastgele kilit silmesi istenmez, otomatik “başarısız strateji” kararı verilmez.

STOP yeni araştırma, recovery transport ve bakım sevkini durdurur; salt okunur/yerel kalıcı receipt toplama mevcut sözleşmedeki gibi sürdürülebilir. STOP aktif işleri terminal yapmaz. STOP kalkınca kabul edilmiş source/kimlikler tekrar denetlenir.

### 6.7 Değişecek yerler ve tek busy sözleşmesi

| Yer | Gereken değişiklik |
|---|---|
| `queue.py` | Yeni batch/member tabloları ve transaction; claim/ready/reap/confirm/status/register_controller/register_lane kontrolleri; `active_task/active_lane` korunur |
| `contracts.py` | Sürümlü batch manifest/final receipt ve arıza recovery kanıt sözleşmesi; eski payload/receipt hash'leri korunur |
| `broker.py` | Pair seçimi, send intent, tek teslim, batch collect/recovery/close; child terminal ile controller rezervasyonunu ayrı sayma |
| `lab/native/cli.py` | Yalnız mevcut recovery entegrasyonu gerektirirse batch reconcile doğrulaması; normal başarıya ek acknowledgement komutu ekleme |
| `workflows/native_task.py` | `_run_child`, normal-hata zarfı, gerçek cancellation yayılımı, per-child durable output, tamamlanmış child cleanup ve son final batch receipt; ayrı task yolları |
| `tasks.py`, `settings.py`, `config/native.toml` | Yeni batch seçeneği, tür/sınır kontrolü, tam paket/prompt korunması; kaynak kimliği geçişi |
| `bootstrap.runtime_status/_assert_idle` | Batch active/belirsiz durumunu read-only busy görünümüne ve finalize engeline dahil et |
| `maintenance._research_busy` ve claim/tick/continuation | Active child olmasa da açık batch'i busy say; gerçek recovery'yi mutasyonlu bakım claim'inden ayır |
| `controller.readiness/prepare/bind/accept/refresh_supervisor` | Kabul, controller değiştirme ve supervisor yenileme sırasında batch rezervasyonunu koru |
| `startup.run` restart kararı | Yalnız `active_lanes` boş diye stale supervisor çıkışı verme |
| `status.py`, mevcut service/status JSON'u | Aktif çocuk ve açık batch/kapanış beklemesini ayrı göster; busy için eksik/bozuk DB'yi idle sayma |
| `scripts/native_hook.py` | Mevcut sürekli worker deny sınırını koru; batch yetkisini gevşetme. Yeni completion olayı varsayma; gerekirse gerçek desteklenen canonical batch-call şemasının mevcut doğrulamasını ekle |
| `.agents/skills/ag-native-task/SKILL.md`, `docs/14...` | Kanıtlanmış gerçek native çağrı/recovery sözleşmesini anlat; source/skill değişikliklerini aynı finalize/kabulde kapsa |

`active_lanes` geriye uyumlu kalır; yeni `active_batch` ve `controller_busy` görünümü eklenir. **Busy = aktif legacy/child attempt VEYA açık/belirsiz batch VEYA mevcut startup/maintenance reservation.** Ortak helper veya aynı read-only sorgu sözleşmesi tüm yukarıdaki okurlarda kullanılır; eski alanı sahte lane ile doldurma yok.

### 6.8 Kabul ve hata enjeksiyon matrisi

| Senaryo | Beklenen kanıt/invariant |
|---|---|
| Eşzamanlı iki broker aynı çift claim eder | Tek batch ve iki unique attempt; kısmi claim yok |
| İki üyeden biri seçilirken READY değildir/lane doludur | Bütün transaction geri döner |
| Claim sonrası, intent öncesi crash | Yeniden gönderildi sayılmaz; deterministic unsent kapanışı iz bırakır |
| Intent sonrası call öncesi veya transport sırasında crash | Belirsiz; tekrar native launch yok |
| Eski dispatch geç gelir | Retired/pending invocation gerçekten kapatılmadan yeni attempt açılmaz |
| Normal çift; biri önce biter | İlk tam output hemen kalıcı; peer/parent sızıntısı yok; ikinci cevap korunur |
| Bir normal Exception, kardeş başarılı | Kardeş iptal edilmez; hata terminal kanıtıyla karıştırılmaz |
| Parent cancel/timeout, `KeyboardInterrupt` veya `SystemExit` | İptal yutulmaz, belirsiz çocuğun slotu açılmaz |
| Başarılı return sonrası result yazımı, receipt yazımı veya join mührü crash'i | Ayrı kırılma noktaları; kalıcı kanıttan idempotent recovery, sahte başarı yok |
| Çocuk active bitleri 0, geçerli final batch receipt henüz yok | Dispatch, maintenance claim, finalize, bind ve supervisor restart engelli |
| Geçerli final batch receipt toplandı; dış idle API yok | Bütün üye/kimlik/hash şartları sağlanınca normal batch kapanır |
| Final receipt sonrası workflow sonu | Native await, dispatch veya state taşıyan cleanup bulunmaz |
| Eski receipt/yanlış result hash/controller/source/nonce | Ret; başka batch/attempt'e taşınmaz |
| Recovery isteği birden çok tick/restart'ta | Tek batch marker/backoff, DB'de kabul edilmiş çocuk yeniden çalıştırılmaz |
| STOP sırasında ve sonra | STOP korunur; yeni sevk yok; geçmiş output/attempt silinmez |
| Payload çok turlu ve Unicode sınırında | Aynı tam içerik, ACK ve şema; her çocuk için ayrı context |
| Genişlik 1/legacy işler ve yeni tablolara sahip seri mod | Mevcut davranış ve eski hash'ler korunur |

Mevcut `test_native_queue/broker/controller/workflow/hook/pipeline/integration/maintenance/startup/status` kapsamı ve yeni batch fault testleri gerekir. Canlı kabulte gerçek iki işin zaman örtüşmesi, iki farklı child context, aynı model/profile sınırı, normal kapanış ve en az kontrollü bir kesinti/recovery gösterilir. Offline fixture mevcut receipt yetkisini gösterebilir; gerçek App batch entegrasyonunun geçtiği yerine sunulmaz.

#### 6.8.1 Bağımsız eleştiride eklenen zorunlu ayrıntılar

- Kilit sırası bütün yazıcılarda aynı olmalıdır: mevcut binding/dispatch sahipliği → dosya tabanlı STOP/kabul/bakım/kaynak kontrolü → SQLite reservation → manifest → gerekli admission tekrar kontrolü → kalıcı send intent → transport. SQLite transaction dosya sistemini atomik yapmaz. STOP intent öncesi görülürse unsent abort; intent sonrasındaki belirsizlik yeniden gönderim izni değildir.
- Her child root/lane/task/ordinal verisini açık immutable argümanlarla alır. Global args değişimi veya chdir ile çocuk bağlamı seçilmez; dosya ve çok turlu ACK akışları karışmaz.
- Diskte tamamlanmış çıktı ile DB'de kabul edilmiş çıktı ayrımı test edilir: result/receipt yazımı → collect kesintisi → lease expiry → restart. Mevcut invalidation korunur; ham çıktı silinmez, kabul edilmiş kardeş yeniden çalışmaz. Sadece collect/reap sırasını değiştirmek çözüm sayılmaz; confirm_terminal/submit_result da kendi içinde reap yapar.
- Ters tamamlanma sırası aynı canonical apply sırası ve lineage üretmelidir. Apply ortasında crash ikinci uygulama üretmez; unknown ilk üyeyi atlayarak sonraki aşama açılamaz.
- Normal her batch için operatör müdahalesi gerekiyorsa P1 hız kabulünü geçmez. Doğrulanmış final batch receipt normal kapanışı sağlar; harici idle API'sinin yokluğu engel değildir. Recovery eksik receipt/unknown/pending teslim arızalarının yoludur; bu belirsizlikte slot kendiliğinden açılmaz.

## 7. P2 — Ölçülürse tam eşdeğer ham Hyblock önbelleği

**Öncelik:** P0 okuma/decode/sort maliyetini ve net kritik yol katkısını göstermezse uygulanmaz. Kullanıcıdan gelen OOM raporu doğrultusunda bellek kabulü açılış şartıdır; disk cache'in RAM'i bedelsiz yaptığı varsayılmaz.

**Dosyalar:** `lab/harness/runner.py::_attach_hyblock/_context`, `lab/data/load.py`, `lab/data/spool.py`; yeni `lab/harness/hyblock_cache.py` veya aynı işi yapan küçük veri modülü. Mevcut `bar_cache.py` kalıcılık/manifest yaklaşımı örnek alınır.

### Depolama sözleşmesi

1. İlk sürüm yalnız açık research+validation bölgesini kapsasın. `allow_holdout=True` yolu bu cache'i kullanmasın; locked veriyi ortak önbelleğe veya model paketine çıkarma.
2. Cache'e yükleyicinin ürettiği tam ham tablo yazılsın. Satır eksiltme, örnekleme, tarih kısaltma, yuvarlama, float downcast veya önceden ekonomik agregasyon yapılmasın.
3. Anahtar: format/loader sürümü, kaynak Parquet içerik hash'leri, dataset, açık bölge kimliği, sembol sırası, exchange seçicileri, zaman aralığı, kolon listesi, şema/dtype ve ilgili runtime sürümleri. Kaynak dosya değişince eski cache hit sayılmasın.
4. `Int64`/NA maskeleri, kategori sözlükleri, float64, kolon ve satır sırası, duplicate satırlar ile eşit `available_ts` sırası tam korunmalı. Format seçimi round-trip eşitliğiyle yapılır; Arrow adı tek başına eşdeğerlik kanıtı değildir.
5. Tek yazıcı kilidi, geçici dosya, manifest/checksum, flush ve atomik rename kullan. Tamamlanma mührü olmayan dizin okunmasın. Bozuk cache karantinaya alınsın, mevcut loader'a dönülsün; kaynak veri asla değiştirilmesin.
6. Cache yolu yalnız B'nin izinli veri alanında olsun. Disk tavanı gerçek mevcut boş alan ve ayrılmış boş alan payıyla belirlenir; yeni disk talebi yok. Boş alan yetersizse cache kapalı/atlamalı çalışır.
7. Eviction yalnız yeniden üretilebilir, kullanımda olmayan cache nesnelerinde yapılır. Aktif okuyucu pin'i, manifest bütünlüğü ve platform dosya silme semantiği korunur. Parquet, evidence, lessons, returns veya checkpoint cache temizliğine dahil edilmez.
8. `candidate.verify_files/confirm_reads` ve kaynak manifest denetimleri korunur. Mmap açılışının hızlı olmasını, tüm veri okuma/hash maliyetinin sıfırlanması olarak raporlama.

### Filtreleme alt işi

H-0037'deki gibi kullanılan borsa kümesi tüm aday ve kontrol kollarında kanıtlanabiliyorsa, aynı satır kümesini Parquet okuma aşamasında seç. Birden fazla `exchange == ...` taraması yerine tek `exchange in (...)` taraması değerlendir. Kaynak satır sırası/tekilleştirme davranışı birebir korunmadıkça açma. Hangi girdilerin kullanılacağı LLM tahminiyle değil frozen spec ve strateji bütününün doğrulanmasıyla belirlenir; bütün stratejilere kör zorunluluk getirilmez. Eski frozen adayın DATASETS listesi yerinde değiştirilmez.

**Kabul:** Cache miss, warm hit ve cache devre dışı aynı dataframe içeriğini/dtype/sırasını üretir. Kaynak değişimi, truncated cache, eksik mask dosyası, disk dolması ve restart güvenli fallback üretir. Soğuk/warm süre, bytes read ve tepe bellek ayrı ölçülür; aynı worker/cgroup sınırı kullanılır.

**Testler:** `test_data_load.py`, `test_data_spool.py`, `test_harness_bar_cache.py`, `test_candidate.py`; yeni `test_hyblock_cache.py`. Özellikle eşit zaman damgalı farklı borsalar, nullable integer, kategori sırası, üst üste gelen aylar ve açık/locked sınırı test edilir.

**Cgroup sınırı:** mmap ile eşlenmiş resident dosya sayfaları ve page cache de memory.max hesabına girer. Dosyanın tamamının bir anda resident olduğu da varsayılmaz. RSS yanında memory.current/peak, anon/file/file_mapped, page fault, I/O ve OOM sayaçları değerlendirilir. Kaynak dosya hash kontrolü ve cache inşa/kontrol maliyeti kazanç hesabına dahildir. Cache okuyucuya yazılabilir ortak pandas blokları veremez; bağımsız strateji çağrıları veya dependency müdahaleleri arasında mutable buffer paylaşımı açılmaz. Mevcut H-0037 v3 sıralama iyileştirmesi yeniden geliştirilmiş kazanç diye sayılmaz.

## 8. P3 — Yalnız motorun yönettiği dar deterministik hazırlık

**Önleyici kaynak kapısı (P2 ve P3):** Cache inşa ve hit yolunun tepe belleği mevcut 12 GiB worker sınırında, diğer canlı buffer'lar ve ayrılmış payla birlikte ölçülür. Desteklenmeyen veya bütçesi gösterilemeyen giriş, ağır cache tahsisinden önce normal yola döner; cache kapasitesi sınırsız büyümez. OOM, fallback akış kontrolü olarak kullanılmaz. Geçici kesimler ve müdahaleler sırayla hazırlanır; biten cache/buffer kapsamı serbest bırakılır. Varyant veya kesim atlamak bellek çözümü değildir. Bu kabul henüz ölçülmemişse hızlı yol açılmaz.

Serbest `prepare_features(ctx)` API'sini bütün yeni stratejilere eklemek ve her farklı kaynağa tam replay onayı üretmek ilk paketten çıkarılmalıdır. Yeni hook, yeni erişim gözlemcisi, immutable sonuç sözleşmesi, varyant/cut/perturbation anahtarları, fallback ve developer sözleşmesi büyük bir değişiklik alanıdır.

P0 aynı motor işleminin tekrarlanan hazırlığını doğrularsa ilk P3 şu şekilde sınırlandırılabilir:

1. Strateji kodunun dışındaki, **motorun sahibi olduğu** deterministik veri dönüşümünü seç: örneğin kaynak sıra/dtype semantiğini koruyan belirli bir loader düzenleme adımı. Keyfi target veya user-provided prepare fonksiyonunun çıktısını önbelleğe alma.
2. Anahtarı operasyon sürümü, gerçek içerik kimliği, dtype/null/kategori/sıra, açık veri sınırı, sembol ve seçicilerle tam bağla. Nesne adresini veya yalnız config adını yeterli sayma.
3. Python stratejisine paylaşılan mutable nesne verme. Bugünkü frozen `StrategyContext`, içindeki pandas veri bloklarını otomatik immutable yapmaz; `_hyblock` copy'si shallow olabilir. Yeni cache private motor nesnesinde kalmalı; stratejinin yazabilmesi/etkileyebilmesi durumunda hit paylaşımı açılmamalı.
4. Her cut ve research bağlamı, kendi izinli ham satırlarından hazırlanır. Full hazırlığı keserek truncation kontrolünü geçirme yok. Dependency baseline/zero/reverse'in her biri orijinalden ayrı veri ve hazırlık kapsamına sahiptir.
5. Helper/engine sürümü başına regresyon ve adversarial fixture doğrulaması yapılır; her yeni stratejiye iki tam bilimsel ölçüm maliyeti eklenmez.
6. Bilinmeyen veya desteklenmeyen durum normal yoldan hesaplanır. Fallback hafıza/veri/test eksiltmez. Girdi içerik hash maliyeti dahil net kazanç yoksa optimizasyon yapılmaz.

Bu dar kapsam API'yi değiştirmiyorsa developer skill veya yeni `PREPARE_FEATURES_API` bayrağı eklemek gerekmez. İleride hook API'si gerçekten seçilirse eksiksiz alanlar: `lab/harness/api.py`, `runner.py`, `leak.py::static_check/truncation_check`, `lab/native/worker.py::preload/check_hyblock_dependency`, `lab/native/tasks.py::INSTRUCTIONS['developer']`, `.agents/skills/ag-native-develop/SKILL.md`, sözleşme etkilenirse `ag-native-protocol/SKILL.md`, `templates/strategy.example.py` ve `.README.md`, `context.py` ilgili tam içerik aktarımı. Bunların yalnız bir kısmını değiştirip hook'u çalışır sayma.

## 9. P4 — Kontrol sayısını azaltan önerilerin ayrılması

### P4A — Kapsamı belirli kontrol birleştirmesi; koşullu geliştirme

P4A kalıcı olarak çöpe atılmaz. Hedef, uygun stratejide ilk leakcheck fazındaki tekrarın kaldırılması ve backtest öncesinde **aynı tam bilimsel kontrolün bir kez** yapılmasıdır. P3 feature API'sine veya P4B ağırlık cache'ine bağımlı değildir. İlk incelemedeki rastgele sabit işaret örneği iki mevcut kontrolden de geçer; tek başına genel P4A yasağını gerekçelendirmez. Nedensel/gelecek dalı karşıörneği de farklı süreçlerde pass/fail eşitliğinin olmadığını gösterir; nedensel dalın geçip nedensel simüle edilmesi kendi başına kalite kaybı değildir. Geçmiş araştırmanın yanlış olduğu iddiası yoktur.

**Üç satırlık önerinin eksiği:** `SAFE_IMPORTS` import modül adlarını sınırlar. `numpy.random` girdisini silmek `import numpy as np; np.random...` veya `from numpy import random` erişimini kendi başına kapatmaz. Açık random import/isim/attribute erişimlerini static_check ile kapatmak yararlıdır; fakat unseeded `pandas.Series/DataFrame.sample()` hâlâ rastgele davranış üretebilir. Yeni probe bunu gerçek validator/Guard ile gösterdi. İki mevcut kontrol de genel determinizm sertifikası değildir.

#### Somut uygulama kapsamı

1. **Ucuz kaynak uygunluğu:** İlk hızlı yol, desteklenen sayısal işlem/helper kapsamı açıkça tanımlanmış deterministik kaynaklar için çalışır. Import alias'ları ve doğrudan/dolaylı RNG yolları, saat/süreç ortamına bağlı kararlar, sırasız koleksiyonlardan değişken karar üretimi ve dış/mutable state bağımlılıkları bu kapsama göre ele alınır. Birkaç yasak kelimeyi eşlememek yeterli onay değildir. Tanınmayan dinamik davranışa sahip kaynak **araştırmadan elenmez**, mevcut iki fresh kontrol yoluna gider. Genel Python saflık kanıtlayıcısı, yeni DSL veya yeni LLM denetim katmanı kurulmaz; desteklenebilen ilk kapsam dar kalabilir.
2. **Kimlik:** Uygunluk source hash ve kullanılan helper/import/engine/policy/spec/data sürümleriyle bağlıdır. Kaynak veya destek sözleşmesi değişince eski onay taşınmaz. Geçmiş adaylara yeni RNG politikasını geriye dönük uygulayıp sonuçlar silinmez. RNG politikası tek başına P4A onayı sayılmaz.
3. **Kalan bilimsel yol:** Tek `_checks(..., freeze_candidate=True)`; static/runtime, bütün varyantlar, beş kesim, Hyblock bağımlılık müdahaleleri, input read stamps ve simülasyon öncesi identity denetimini korur. Mevcut check→research→validation/stress çağrı sırası değiştirilmez. Aynı kontrolün ürettiği weights simülasyon için cache'lenmez; P4B açılmaz. P4A için kaldırılan ayrı sürecin denkliği gerekir; keyfi çağrıları silmeye izin veren daha güçlü saflık sözleşmesi gerekmez.
4. **Lifecycle ve kesinti:** İlk kontrol başarısızlığının gerekçesi, bounded repair/lesson davranışı, implemented geçişi, frozen candidate, result/trial kayıtları ve restart'ta tam bir kez işleme korunur. Tek yeni action seçilirse `spec_ready` girdisi, `implemented` checkpoint'i ve başarılı `freeze_candidate` geçişi açıkça tasarlanır. `allowed` veya freeze kapısını sessizce gevşeterek birleştirme yapılmaz. Source/data/policy değişiminde başarısız/yeniden değerlendirme davranışı eski yol kadar sıkı kalır.
5. **Uygulama kabulü:** Desteklenen deterministik gerçek kaynaklar ve sızıntılı/uygunsuz/yan etkili kaynak fixture'larıyla eski/yeni sonuç, kontrol ve lifecycle karşılaştırılır. Her varyant/kesim/dependency kontrolü, aday kimliği, işlem/ağırlık/metrik, crash/recovery ve 12 GiB tepe bellek kapsamı doğrulanır. Desteklenmeyen kaynakta eski yolun seçildiği ayrıca test edilir. Bu sürümlü uygulama kabulüdür; her yeni stratejiye sürekli tam legacy+fast replay vergisi konmaz.
6. **Kazanç:** Önce uygun kaynak oranı, aday bazında kaldırılan tekrar ve kritik yol ölçülür. Uygunluk taraması/kimlik maliyeti dahil net kazanç yoksa hızlı yol açılmaz. P1/P5 teslimi bu araştırmaya bağımlı değildir. İlk uygulama kontrolü geçen kapsam için açılır; bütün gelecekteki Python kaynakları otomatik uygun sayılmaz.

**Dosya haritası:** `lab/native/worker.py::preload/execute`, `lab/harness/leak.py::static_check`, gerekirse engine hash kapsamında küçük bir uygunluk helper'ı; `runner.py::_checks/run_backtest/recover_backtest`, `candidate.py` freeze/read-stamp entegrasyonu; `planner.py::plan_candidate`, `processes.py` action/reconcile ve ilgili testler. Developer talimatı/örneği yalnız desteklenen sözleşmeyi açıklamak için güncellenir; model/bağlam veya bilimsel kapsam azaltılmaz. Bayrak ancak uygunluk sözleşmesi ve uygulama kabulü tamamlanınca, §13 kimlik kurallarıyla eklenir.

### P4B — Kontrol ağırlıklarının ölçümde yeniden kullanılması

Bu, P4A'dan daha güçlü bir saflık koşulu gerektirir. Aynı full-context görünse bile `target_weights` çağrı sayısı veya global state sonucu değiştirebilir. `runtime` → dependency → truncation full/cuts → research → validation sırasından çağrı eksiltmek sonucu etkileyebilir. Dolayısıyla ilk sürümde **kapalı ve kapsam dışı** kalmalıdır; P4A'nın kabul edilmiş varsayımsal alt maddesi gibi paketlenmemelidir.

### P4C — Kontrol sayısını koruyan aşama teslimi

P0 anlamlı bir ara bekleme gösterirse, mevcut başarılı leakcheck sonucundan `implemented` geçişi ve normal backtest sevkine kadar geçen gecikme azaltılabilir. Bu teklif iki tam kontrolü, iki fresh worker başlangıcını, mevcut kaynak/veri dondurma sınırlarını, bütün varyantları ve kesimleri korur. Tek ağır worker sınırı değişmez.

Somut en küçük kod alanı: `lab/native/planner.py::plan_candidate` ve gerekirse `broker.py`/`processes.py` seviyesinde mevcut işin tamamlanmasını izleyen sonraki hazır aşamanın aynı uygun planlama döngüsünde seçilmesi. Sıfırdan ikinci bir worker yönetim sistemi veya aynı süreçte iki strateji state'ini paylaşan executor kurulmaz.

Mevcut planner `spec_ready` dalında leakcheck sonucunu işleyip döner; backtest sonraki plan döngüsünde seçilir. Normal poll yaklaşık saniyeler düzeyindeyse bu fırsat küçüktür; P0 ölçmeden ayrı karmaşık action/journal önerilmez. Bu yolun kazancı `%45` olarak yazılamaz.

**P4C kabulü:** Ara bekleme azalmış; ilk kontrol başarısızsa backtest açılmamış; `implemented` geçişi ve handled receipt tek kez yazılmış; STOP/bakım/kaynak değişimi kontrolü arada korunmuş; fresh worker, `_checks` adedi ve bilimsel çıktı değişmemiş; restart'ta aynı ölçüm tekrar kaydedilmemiş. Mevcut `test_native_pipeline.py`, `test_native_processes.py`, `test_harness_runner.py` ve recovery testleri esas alınır; sadece gerçek değişen geçişe dar regresyon eklenir.

## 10. P5 — Mevcut görev zinciriyle sade mekanik onarım

### Sınır

Inline workflow subprocess/repair_journal/persistent developer döngüsü ilk kapsamdan çıkar. Yalnız **ölçüm başlamadan yakalanan, anlamı açık mekanik kaynak hatası** mevcut kuyrukla doğrudan successor developer işine döner. `clarification_required`, veri anlamı, ekonomik amaç, seçim politikası veya ölçüm sonrası bilimsel sorun mevcut review hattını kullanır. Bu paket yalnız apply aşamasındaki mekanik kaynak redlerini değiştirir. Worker hata sınıflandırması kapsam dışıdır: mevcut kod OOM için özel bakım yolu içerir, fakat bütün sıradan import/ortam hatalarını otomatik bakım diye ayırmaz. Bu davranış düzeltilmiş gibi yazılmaz; genel failure_class/failure_stage refactor'u bu teslimin gizli önkoşulu değildir.

### Durum akışı

1. `apply_result` mevcut immutable kaynak artefaktını yazar. Yeni `preflight_source(spec, source)` yalnız parse/deklarasyon kontrolü yapar: mevcut static kurallar, native kesin import listesi ve spec/DATASETS/Hyblock çağrı sözleşmesi. Tek ortak işlev worker ve apply tarafından kullanılır; iki kopya politika yok.
2. Worker `preload()`'unun import yürütmesi broker'a taşınmaz. İzinli modül adları AST'den doğrulanır; gerçek trusted worker preload, Guard, runtime, dependency ve truncation kontrollerini aynen çalıştırır. AST kontrolü, erişimin ekonomik etkisini kanıtladığı iddia edilmez.
3. Mekanik hata halinde `_implementation_problem()` ve `remember(implementation:<task>)` mevcut idempotent bütçeyi tüketir. Tamamlanmış hatalı kaynak/mesajlar korunur. Budget dolmuşsa mevcut lifecycle ret/retire davranışı sürer.
4. Apply receipt açık `implementation_rejected`, `repair_exhausted`, source/spec hash'i, trusted hata listesi ve **önceki görev kimliğini** taşır. Ekleme sürümlü/idempotent yapılır; eski receipt'ler yazıldığı biçimde korunur.
5. Planner, geçerli spec sürümünün kök developer görevinden başlayıp parent/receipt bağlantılarıyla **güncel successor ucunu** çözümler. Yeni anahtar örneği developer:<hid>:<version>:repair:<failed_task_id>:<receipt_digest> biçimindedir. Yalnız yeni key üretmek yeterli değildir: her tick kök DONE işe dönmek başarılı successor'ın ölçülmesini engeller. Bounded resolver, current tip READY/RUNNING iken bekler; DONE+implementation_rejected ise bütçe izin veriyorsa tek successor'a ilerler; DONE+implemented_source ise leakcheck'i **o başarılı tip'in task_id ve source_sha256 değeriyle** açar. FAILED transport retry'ları mevcut node mekanizmasında kalır. Spec/questions kökü değişirse eski zincir korunarak yeni kök değerlendirilir. Aynı receipt ve restart aynı ucu bulur; döngü/kimlik çelişkisi başarıya çevrilmez.
6. Successor iş tam güncel mevcut developer bağlamını, aynı frozen spec'i, önceki kaynağın tamamını, tam trusted hata listesini ve parent kimliğini alır. Prompt küçültülmez. Gerekirse `context.py` sıralama/son-turn alanları yeni onarım girdilerini kayıpsız taşır. Eski frozen task'ın payload'ı değiştirilmez.
7. Aynı receipt birden çok broker tick/restart'ta tek successor üretir. Ara apply crash'inde mevcut journal ve remember anahtarı tekrar saymayı önler. `max_task_attempts` ve `max_implementation_repairs` birlikte korunur; yeni task adıyla limitsiz onarım açılamaz.
8. Canonical strateji yalnız tam statik kabulden sonra mevcut apply yolu ile yazılır. Frozen candidate source yerinde değiştirilmez. Düzelen kaynak normal bütün trusted kontrolleri ve aynı iki audit'i tamamlar.

Dosyalar: `apply.py::_developer/_implementation_problem/apply_result`, `planner.py::plan_candidate`, `tasks.py::node/hypothesis_context/INSTRUCTIONS` ve `context.py::focus/render_task_turns`, `context.py` (yalnız tam aktarım), `worker.py::preload/hyblock_requirements`, `leak.py::static_check` ve küçük ortak preflight helper. Developer/protocol skill'leri ortak sözleşmeyi anlatsın. `native_task.py`'ye bu iş için ayrı subprocess onarım katmanı eklenmesin.

### Kuyruk sıralaması

Doğrudan retry teslimi önce yapılabilir; aged priority ayrı küçük alt iştir. Öncelik bağımlılığı aşmaz, audit çiftini aynı candidate'a bağlar, mevcut işe sonuç uygulamasını yeni fikirden önce tamamlayabilir. Düşük öncelikli data/idea işi yaşlandırmayla ilerler. FIFO geri dönüş modu korunur. Metadata-only sorgu, gerçek READY backlog okuma maliyeti gösterirse uygulanır; bütün context'i content-addressed yeni depoya taşımak bu revizyonun zorunlu işi değildir.

**Ortak helper'ın kimliği:** Yeni source preflight helper gerekiyorsa harness'in engine hash kapsamındaki küçük bir modülde tutulur; örneğin lab/harness/source_contract.py. Static/import/declaration kuralının daha sonra değişmesi engine/source kimliğinden gizlenmez. İlk aşama yalnız açık mekanik AST/deklarasyon hatalarıdır; ekonomik anlam, kaynak seçimi veya belirsiz düzeltme mevcut clarification/review yoluna gider. Üretilmiş Python broker'da import/exec edilmez.

**Zorunlu zincir kabulü:** A-red → B-başarı → bir leakcheck(B); A-red → B-red → C-başarı; aynı receipt/restart → aynı child; bütçe dolunca child açılmaması; spec değişince eski ucun kullanılmaması; başarılı source hash'inin worker kimliğine bağlanması. Eski max_task_attempts ve toplam max_implementation_repairs sınırları ayrı ayrı korunur.

## 11. P6 — Ek tam gruplar: tasarım ve kapalı açılış kapıları

**Durum:** Koşullu tasarım; bu revizyon P6 üretim genişlemesini açmaz. P2/P3'e mimari bağımlılığı yoktur; P1, kaynak/feedback kapasitesi ve aşağıdaki bilimsel kalite kapısı birlikte gerekir.

Her ek grup mevcut **iki tam fikir → iki tam kör eleştiri → bir tam sentez** akışıdır. Denetim sayısı, bağlam kapsamı ve model politikası değişmez. İlave LLM kalite kapısı yoktur.

### Grup kimliği ve kapasite

- Tek controller, tek broker, tek SQLite ve altı mantıksal lane korunur. Tek versioned campaign container içinde groups bulunur; daha önceki tek campaign geriye uyumlu group 0 sayılır.
- Round kimliği `len(rows)+1` ile değil tamamlanmış+rezerve sıra üstünden kalıcı, atomik ayırılır. Root önerisi batch DB transaction'ıyla hizalanmalı; JSON ve DB ayrı iki authority yaratılmamalı. `_close_round` bir group/round için bir defa append eder; crash'ten sonra campaign/round journal uzlaştırılır.
- Başlangıç iki grup hedeflenir, mevcut `max_pending_hypotheses=2` kalır. Aktif aday + aday kapasitesi rezerve edilmiş grup sayısı limiti aşmaz. İlk sürümde rezervasyon group admission anında, ilk fikir sevkinden önce alınır; böylece aktif aday + admitted/reserved grup toplamı limiti aşmaz. Aynı rezervasyon registration sırasında aktif H kaydıyla iki kez sayılmaz. Yeni reservation/iş transaction'ı tek sahipte tutulur.
- Hâlihazırda iki aktif aday varsa ek grup için sınırsız spekülatif backlog üretme. İleride ayrı bounded proposal kapasitesi gerekirse o ayrı ölçülen iş olur; ilk sürümde iki grup/iki aday toplamını aşma. Token bütçesi sınır gerekçesi değildir; kaynak, feedback ve downstream kapasitesidir.
- Aynı lane'de iki eşzamanlı child isteniyorsa slot migration'ı zorunludur. Mevcut active_lane unique indeksi varken dört iş aynı anda çalışıyor varsayılmaz. P1'in iki çocuklu dalgaları ilk kullanım için yeterlidir; dört child genişliği ayrıca kabul edilir.

### Sonlu tazelik modeli

1. Grup başlangıcı collect/apply tamamlanmış bütün mevcut kanıtlarla tam context'i dondurur. Fikir çocukları kördür.
2. İlk eleştiri claim'inden hemen önce bir **tek evidence barrier** alınır. O ana kadar uygulanmış yeni lessons/history bütün mevcut kapsamıyla eklenir. Proposals korunur. `evidence_revision`+digest iki critique node'una ve synthesis node'una girer; aynı anahtarla yeni payload takası yapılmaz.
3. İlk critique başladıktan sonra bu critique+synthesis revision'ı sabit kalır. Olağan yeni araştırma dersleri mevcut append-only hafızada ve `pending_feedback` provenance'ında kalıcıdır; görevleri her gelişte başa sarmaz. Sonraki grubun ilk bariyeri bu feedback'i tam içerikle alır. Pending feedback bariyerde tam nesne olarak gerçek immutable payload'a konur; dosya yolu saklamak araçsız worker'a teslim değildir. Hangi grubun/context digest'inin hangi tam girdileri aldığı ayrı izlenir; bir grubun enqueue edilmesi diğer grupların teslimini tüketmez. İptal/teslim başarısızlığında pending kalır. History penceresinden düşse de tüketilmemiş tam nesne korunur. Mevcut lossless multi-turn ve toplam native bağlam kapasitesine kayıpsız aktarım gösterilemiyorsa ek admission bekler; kırpma/özetleme/kompaksiyon yoktur.
4. Source/spec/data/policy kimliği gerçekten bozulursa normal stale/invalid yol çalışır; sonuç mevcut geçerli kanıt diye uygulanmaz. Bu durum sıradan yeni dersle karıştırılmaz. Yeni native kaynak için eski payload'ı yerinde yamama yok.
5. Aynı revision'da iki eleştiri tamamlanmadan sentez başlamaz. Tamamlanan revision ve sonra gelen feedback sınırı sonuç kaydında görünür. ‘Her yanıt, bittikten sonra gelen bilgiyi de kullanmıştır’ vaadi verilmez.
6. Ciddi schema/kanıt değişimi için successor gerekecekse tek coalesced successor ve açık parent zinciri kullanılır. Sürekli değişim sürerse yalnız ek grup admission'ı durur, mevcut tamamlanan kayıtlar silinmez. Sınırsız yeni revision döngüsü yoktur.

Bu bariyer mevcut `plan_round`un tüm round boyunca frozen campaign context kullanmasına göre bir bilgi kapsamı azaltımı değildir; mevcut kapsam korunur ve kritik aşama başında güncellenir. Bağlam güncellemesini gerekli bir araştırma aşamasını atlama gerekçesi yapmaz.

### Çeşitlilik ve holdout

Tam hafıza bütün gruplara verilir. İkinci gruba farklı mevcut araştırma lensi/mechanism odağı verilebilir; sonuç çeşitliliği sırf farklı family etiketiyle kanıtlanmış sayılmaz. Fikirler isim benzerliğiyle silinmez. Existing fingerprint/duplicate politikası korunur, mükerrer olmayan tamamlanmış aday üretimi ölçülür.

AGENTS, `retrospective_archive` / `practical_historical_v1` kullanıyor: p-değeri, çoklu deneme ve örneklem bilgisi mevcut politikada warning/sıralama alanlarıdır. Bu hız projesi bunları sessizce yeni katı ret kapısına çeviremez. Aynı 138 günlük testin tekrar kullanılması yeni bağımsız sınav değildir; `qualified_historical` ve `historical_only` iddiaları korunur. Exposure sayacı eksiksiz artar; deneme/retry kimliği iki kez sayılmaz. Benchmark amacıyla test açılmaz; kapalı arşiv LLM/analist/developer'a verilmez. Aynı adayın test sonucuna bakarak kaynak/split/eşik optimize edilmez.

**Kalite açılış kapısı:** Kullanıcının kalite şartı bilimsel sonuç güvenini de kapsar; operasyonel kontrollerin korunması bunun yerine geçmez. P6'nın daha çok uyarlamalı hipotez/test denemesi üretmesinin bu şartı koruduğu henüz gösterilmemiştir. Mevcut warning-only politika değiştirilmez ve sınırsız denemenin kalite açısından eşdeğer olduğu varsayılmaz. Bu belirsizlik sonuç görülmeden tanımlanan, kullanıcı şartıyla uyumlu bir değerlendirme yaklaşımıyla çözülene kadar **P6'nın ek araştırma/test admission'ı üretimde kapalıdır**. Yeni LLM audit katmanı veya sonuç sonrası eşik ayarı bu kapının çözümü değildir. Mevcut sabit işlerin zamanını kısaltan bağımsız işler ilerler; bu aşamada daha çok uyarlamalı adayın hiç kalite riski olmadan test edildiği sonucu kazanılmış sayılmaz.

P6 dosyaları: `planner.py`, `tasks.py`, `context.py`, `contracts.py`, `queue.py`, `broker.py`, `status.py`, `settings.py`, `apply.py` group provenance; mevcut analysis/synthesis/protocol talimatları yalnız yeni kimlik/tazelik sözleşmesi kadar güncellenir.

### Rezervasyon kapanışı ve crash toparlanması

SQLite reservation otoritesi reserved → registering(hid, candidate_intent) → consumed veya reserved → released(reason) durumlarını taşır. Aday dosya yazımı ile SQLite tek dağıtık transaction değildir. Mevcut candidate_intent/apply journal aynı H kimliğini bağlar; active kart ve ona bağlı registering reservation **tek kapasite** sayılır. Round append/campaign temizliği de journal ile tam bir kez uzlaştırılır.

| Son | Rezervasyon işlemi |
|---|---|
| Geçerli yeni aday | Intent/H kimliği bağlanır, canonical kayıt sonrası consumed; aynı H iki kapasite sayılmaz |
| NO_CANDIDATE / NEEDS_EVIDENCE | Sonuç/ders tam saklanıp group kapanışı kesinleşince released |
| Exact duplicate / application_failed | Özgün sonuç ve neden saklanır; mevcut duplicate politikası korunur; kesin kapanışta released |
| Bounded terminal failure / gerçek iptal | İlgili bütün işler gerçek terminal olduktan ve group sonucu kaydedildikten sonra released |
| Native terminal veya dosya yazımı belirsiz | Erken release yok; mevcut intent ve gerçek terminal kanıtından recovery |
| Aday yazıldı, consumed öncesi crash | Intent/H bulunur; aynı aday tekrar yaratılmaz ve kapasite iki sayılmaz |

İki duplicate sentez, bütün no-candidate sonları, kayıt öncesi/sonrası crash ve çift release ayrı kabul testidir. İlk sürümde sınırsız speculative fikir kuyruğu veya ek bağımsız proposal kapasitesi yoktur; bu ikinci bir kapasite mekanizması gerektirir ve bu küçük kapsamın dışındadır.

### İleride dört child slotu

İki farklı lane'li P1, aynı lane'de iki child'ı otomatik desteklemez. Böyle bir genişleme ayrıca seçilirse Attempt/manifest/hash/claim/recovery/status'a slot_id eklenir; active_task korunur, active_lane ancak güvenli migration ile lane+slot benzersizliğine dönüşür. Eski payload/receipt yeniden serileştirilmez; sürümlü decoder eski kaydı slot 0 yorumlar ve özgün hash'i korur. Mevcut altı fiziksel lane, tek dış controller rezervasyonu ve tek ağır worker değişmez. P6 kalite kapısı kapalıyken slot sayısını artırmak bu kapıyı dolaşamaz.

## 12. P7 — Yalnız ölçülen yayın gecikmesi için

**Öncelik:** İlk üretim paketinde yoktur. P0, yayın veya yayın kilidinin gerçek kritik gecikmesini göstermezse bu bölüm uygulanmaz. Toplam ortak boş zamanın %4,1 olması yayın payının %4,1 olduğunu kanıtlamaz.

P0 ağ yayınını anlamlı bekleme kaynağı olarak gösterirse `publish(root)` içini iki sorumluluğa ayır:

- `checkpoint_evidence(root)`: mevcut izinli dosya kapsamıyla yerel kalıcı commit/checkpoint; mevcut kilit ve partial-staging kuralları korunur.
- `sync_commit(root, captured_commit_sha)`: yalnız yakalanmış immutable Git commit'ini uzakla eşitleyen tek arka plan işi; aynı sidecar içinde, yeni servis yok.

Pending commit SHA ağ çağrısından önce journal'a yazılır. Uzak iş hareket eden `HEAD` yerine yakalanan SHA'yı gönderir, araştırma dosyalarını stage/commit etmez. Yeni yerel commit gelirse ancak ancestry kanıtıyla birleştirilir. Push sonrası ack öncesi crash'te uzak commit kontrol edilerek aynı başarı toparlanır; kanıt silinmez. Ağ hatasında yerel kalıcı kayıt kalır ve mevcut kontrollü retry sürer.

Remote divergence, ilgisiz commit, symlink, yanlış branch ve force-push yasakları aynen korunur. Eski senkron `publish()` CLI/uyumluluk wrapper'ı kalabilir. `broker._tick` sonuç toplamayı bloklamadan hazır yayın sonucunu uzlaştırır.

Yavaş uzak ağ işlemi boyunca tutulan kilit ana checkpoint veya broker tick yolunu bekletemez. Kısa yerel checkpoint kilidi ile tek uzak senkronizasyon sahipliği ayrılır. Bakımda Git geçmişi uzlaştırılmadan önce arka plan senkronizasyonu güvenli duruma alınır.

**Dosyalar:** `lab/native/publish.py`, `broker.py`; mevcut runtime altında küçük yayın journal'ı. **Testler:** `test_native_publish.py`, `test_native_broker.py`; uzak ağ beklerken yeni araştırma sonucu, crash-after-push-before-ack ve yakalanmış SHA izolasyonu. Yayın sıklığı azaltılmaz; hiçbir arşiv veya receipt kaldırılmaz.

## 13. Yapılandırma ve gerçek rollback sınırı

1. Kök `config/*.toml`, `settings.source_identity` kapsamındadır. `native.toml` flag değişikliği `source_hash` değiştirir ve mevcut controller kabulünü geçersiz kılar. Bir bayrağı değiştirmek çalışma sırasında anında ücretsiz rollback değildir.
2. Fiilî sıra doğrudur: broker readiness false olduğunda yeni dispatch'i durdurur. Yeniden kabulden sonra eski hash'li READY payload dispatch edilirse `Framework source changed before dispatch` ile FAILED olur; hepsi config dosyası yazıldığı anda topluca FAILED'a dönmez. `tasks.node` framework-refresh successor desteği vardır fakat geçiş bunun kendiliğinden toparlayacağı varsayımıyla plansız yapılmaz.
3. Kaynak değişimi tamamlanmış fakat henüz uygulanmamış result'ı da `validate_result` içinde stale yapabilir. Önce mevcut sonuçları eski kaynakta uygula ve kalıcılaştır; old-source queued işleri envantere al. Eski engine ile frozen olan ve audit/holdout bekleyen adayları eski sürümde tamamla. Geçiş için lock silme, kuyruk sıfırlama, eski audit'i yeni candidate'a taşıma yok.
4. Acil durumda mevcut bakım/admission durdurma yolu yeni iş açılmasını engeller. Bu, çalışan işin terminal olduğunun kanıtı değildir. Kaynak/flag rollback yalnız bütün etkin ve belirsiz işlerin uzlaştırıldığı güvenli noktada uygulanır. Kullanıcının STOP dosyası kendiliğinden kaldırılmaz.
5. Runtime flag'i kapatmak mevcut yeni uyumlu binary içinde seri/eski algoritma yolunu seçer. Slot migration uygulanmış DB'yi eski binary'ye açmak rollback değildir. Yeni kayıtları silen yedek geri yüklemesi yok; gerekiyorsa bütün kayıtları koruyan dönüştürme yolu gerekir.
6. Her kaynak/workflow/profile/hook/config kimliği değişiminde finalize ve gerçek native kabul yeniden gerekir. Yalnız doküman dosyasını güncellemek `source_hash`/engine hash değiştirmiyorsa bu kabulü gereksiz yere tekrar isteme.
7. Native.toml bayrağı **source hash'i** değiştirir; her operasyon flag'i otomatik **candidate_id** değiştirir diye genelleme yapma. Candidate.freeze'ın input seti ayrıdır. Hesap hız yolunun güvenlik/qualification kimliğine etki eden flag/implementation sürümleri açıkça bağlanmalı; bu bağ yüzünden yeni candidate kimliği gerekirse bütün frozen geçiş kuralları uygulanmalı.

İlk önerilen yeni ayarlar yalnız llm_parallelism (varsayılan 1, kabul sonrası 2) ve developer_static_retry (varsayılan false, kabul sonrası true) olabilir. İsimler yeni tasarımdır; bugünkü config bunları destekliyormuş gibi kullanılmaz. Tür/sınır denetimi eklenir. P4B/inline_static_repair/prepare_features bayrağı eklenmez. P4A bayrağı yalnız §9'daki destek kapsamı ve uygulama kabulü tamamlanınca eklenebilir; ilk varsayılan kapalıdır ve desteklenmeyen kaynak eski yola gider. P2/P3/P6/P7 için anahtar ancak o iş gerçekten seçilip kabul edildiğinde eklenir; genişlik veya cache güvenliği hash dışı kontrol deposuna taşınmaz.

Mevcut runtime.max_active=1, max_pending_hypotheses=2, worker_memory_max_gb=12 ve worker_memory_swap_max_gb=0 sınırları ilk teslimde korunur. Native.toml değişimi source_hash'i kesin etkiler; yeni controller kabulü gerektirir. Eski READY işler flag yazıldığı anda topluca FAILED olmaz; readiness dispatch'i durdurur, yeni kabulden sonra eski payload sevk edilirse stale-source reddi oluşur. Acil durdurma ile kimlik değiştiren rollback ayrı işlemlerdir.

## 14. Eşdeğerlik, test ve güvenli devreye alma

### 14.1 Asgari doğrulama matrisi

| Alan | Zorunlu kanıt |
|---|---|
| Prompt/hafıza | Her çocuğun canonical packet alanları ve tam içerik kapsamı korunmuş; Unicode bölme/ACK testleri geçer. Sadece hash sayısı, modelin bütün alanları kullandığını kanıtlıyor diye sunulmaz. |
| Bağımsızlık | Eşleşmiş fikir/eleştiri/audit çocukları peer yanıtını ilk teslimden önce görmez; aynı audit candidate_id'si korunur. |
| Veri | Miss/hit/fallback eşit satır, sıra, dtype, kategori ve null maskesi; kaynak değişimi cache'i geçersiz kılar. |
| Hesap | Bütün varyant, bütün kesim, research sınırı ve dependency müdahalelerinde eşdeğer çıktı; toleranslar gevşetilmez. |
| Sonuç | İşlem/ağırlık, maliyet/funding, getiri/risk, research screen ve aday seçimi aynı; metadata sürüm farkları beklenen olarak ayrı. |
| Kayıt | Retry/crash kısmi sonucu kaybetmez; task, attempt, round, H/RC, ledger/trial bir kez uygulanır. |
| Holdout | Benchmark için yeni holdout açılmaz; mevcut erişim ve exposure sayacı değişmez. Boundary/caching testleri sentetik fixture veya zaten izinli kayıtlarla yapılır. |
| Kaynak | Aynı 2 vCPU/16 GB; worker sınırı ve disk bütçesi aşılmaz. Ortalama RSS ile peak gizlenmez. |
| Süre | READY bekleme, gerçek agent await, CPU/I/O servis ve end-to-end süre ayrı; eşzamanlı işler iki kez sayılmaz. |

### 14.2 Test ve ölçüm yürütmesi

1. Her iş paketinin ilgili mevcut testleri ve eklenen somut hata senaryoları çalıştırılır. Bu belgeyi eklemek için uygulama testlerinin koştuğu iddia edilmez.
2. Birleştirmeden önce değişiklik etkisini kapsayan regresyon kümesi; deployment öncesi projenin zorunlu mevcut test kapısı uygulanır. Yalnız opsiyonel tekrarlar uğruna teslim bekletilmez.
3. Temsilî hafif ve ağır açık-bölge replay'leri seçilir: H-0027 benzeri küçük, H-0037/H-0038 benzeri 30 varyantlı büyük akış. Kaynak/spec/data/engine/cost kimlikleri dondurulur. Güncel sonuçları eski sürüme kıyaslarken farkın stratejiden gelmediği doğrulanır.
4. Differential replay ayrı geçici bilimsel çıktı alanı kullanır; canonical ledger, sonuç, trial veya holdout exposure sayacı değiştirilmez. Ham veri kopyalamak mevcut disk bütçesine sığmıyorsa salt okunur doğrulanmış kaynak ve ayrı çıktı alanı kullanılır.
5. Eski/yeni yollar aynı worker sınırında sırayla çalıştırılır. Cache soğuk ve sıcak koşullar ayrı raporlanır; OS global page cache temizlenmez veya VM'nin diğer servisleri etkilenmez. Helper/engine sürümü doğrulaması için yapılan replay maliyeti toplam geçiş maliyetine dahil edilir; her yeni benzersiz stratejiye iki tam bilimsel replay zorunlu üretim vergisi getirilmez.
6. Native batch önce terminal/restart fixture'larıyla, ardından gerçek mevcut controller'da sınırlı kabul koşumuyla doğrulanır. Model cevapları stokastik olduğu için byte-identical prose beklenmez; girdi, model politikası, bağımsızlık ve mevcut tüm kalite kapıları korunur. Kalite eşdeğerliği sınırsız gelecek görevler için matematiksel garanti diye sunulmaz.
7. Özellik yalnız ölçülen kazanç ve tam kabul kanıtı varsa açılır. Kazanç yoksa kapalı kalır; kullanıcıdan daha düşük kalite veya daha büyük VM istenmez.

### 14.3 Dağıtım ve geri dönüş

1. Önce mevcut controller/worker/queue durumu ve gerçek kaynak kimliği kaydedilir. B'nin doğrulanmış Python'u ile `scripts/native_doctor.py` mevcut `-E -S -B` yolundan, ardından mevcut status/preflight sürecinden yararlanılır. Bu komutlar bu belge hazırlanırken canlı VM'de çalıştırılmadı.
2. STOP kaydı varsa korunur. Aktif veya terminali belirsiz attempt sırasında şema/workflow güncelleme, lock silme, registry elle değiştirme veya zorla refresh yapılmaz. Mevcut bakım akışında güvenli noktaya geçilir. Güvenli nokta yalnız çalışan process bulunmaması değildir: eski engine ile ölçülmüş frozen adaylar, yarım ölçümler, recovery ve audit/holdout bekleyen işler geçiş öncesinde mevcut engine altında kesin durumlarına ulaştırılmalıdır. İlk teslimde yeni tur admission'ı kontrollü durdurulur ve bu işler eski sürümde tamamlanır; çözülemeyen iş varken motor geçişi bekler. Mevcut ürün paketi eski engine kodunu/ortamını yeniden çalıştırabilen bir yürütme arşivi değildir; böyle bir yetenek varmış gibi alternatif yol kullanılmaz. Belirsiz aday yeniden ölçülerek veya geçmiş onayı taşınarak zorla geçirilmez.
   Eski source/workflow hash'li hazır görevler ve henüz uygulanmamış sonuçlar da geçiş envanterine alınır. Sonuçlar mevcut sürümde uygulanıp kalıcılaştırılır; yeniden paketleme gerekiyorsa eski görev/çıktı korunarak açık successor kimliği ve tam bağlamla yapılır. Kuyruk veya campaign sıfırlanmaz.
3. SQLite yedeği SQLite backup API/checkpoint ile tutarlı alınır; yalnız `.sqlite3` dosyasını WAL çalışırken kopyalama yok. Campaign, inbox/outbox, receipt ve yayın journal'ı birlikte tutarlı checkpoint'te korunur. Disk bütçesine sığmayan yedekleme için arşiv silinmez.
4. Migration eklemeli/idempotent ve transaction'lıdır. Slot index dönüşümü etkin işler yokken yapılır. Eski görevleri yeniden numaralandırma veya immutable payload değiştirme yok.
5. Kaynak/workflow/profile/hook hash'leri mevcut finalize ve gerçek native kabul süreciyle yenilenir. Yeni workflow gözlenmeden kabul receipt'i oluşturulmaz.
6. Önce bir özellik açılır; doğru sonuç, bellek, restart ve süre gözlenir. Sonraki özellik ondan sonra açılır. Ağır replay ve canlı ağır worker aynı anda koşturulmaz. Motorun yanında source/candidate kimliğine giren config veya özellik bayrağı değişmeden önce de aynı güvenli geçiş koşulları uygulanır; `settings.source_identity` kök config TOML'lerini hash'ler.
7. Sorunda yeni hızlı iş admission'ı durdurulur; etkin işler uzlaştırılıp kimlik güvenli noktası sağlanınca hızlı yol bayrağı kapatılır, kanıtlar korunur ve eski davranış yeni uyumlu koddan sürdürülür. Veritabanını geçmiş yedeğe geri alıp yeni sonuçları silmek yasaktır. Daha eski binary gerekiyorsa bütün yeni kayıtları koruyan dönüş migration'ı gerekir; doğrulanana kadar uyumlu seri mod kullanılır.
8. Motor değişimi candidate kimliğini değiştirebilir. Eski audit/holdout geçişi yeni kimliğe kopyalanmaz. Daha önce mühürlü ürünün geçmiş kanıtı kendi engine kimliğiyle saklanır; yeni adayın normal kabul yolu tamamlanır.

### 14.4 Bu revizyonda kapatılması zorunlu somut senaryolar

- P1: Ters child bitişi, DB kabulünden önce lease expiry, kabul edilmiş kardeşin retry edilmemesi, çocuk receipt/join/final batch receipt arası crash, belirsiz pending dispatch ve STOP yarışı.
- P1: Çocuk active sayısı sıfırken açık batch'in finalize, maintenance, controller bind, supervisor refresh ve startup restart'ını engellemesi; ortak lock sırası.
- P5: Bir ve iki red sonrası başarılı successor ucuna ilerleme; tip task/source kimliğiyle tek leakcheck; bütçenin yeni task adıyla sıfırlanmaması.
- P6: Grup bazlı tam feedback teslimi; sonsuz revision yenilemesi olmaması; NO_CANDIDATE/duplicate/failure için reservation release; registering H'nin tek kapasite sayılması.
- P2/P3: Dtype/null/kategori/sıra/duplicate eşitliği, stratejinin in-place yazısının diğer çağrılara sızmaması, open/locked ve cut/müdahale izolasyonu.
- P4A: Uygun/uygun olmayan kaynak ayrımı; aynı kalan tam kontrol/freeze sırası; failure lifecycle ve source/data değişimi; crash/recovery; P4B ağırlık paylaşımının eklenmemesi.
- P4C: Aynı iki fresh worker ve iki tam kontrol; ilk kontrol başarısızken backtest açılmaması; ara STOP/kaynak/kimlik kapısının atlanmaması.

Bu senaryolar yeni implementasyonun geliştirme kabulüdür; mevcut testlerin geçmesiyle uygulanmış sayılmaz. Yeni özellik için dar unit/fault testleri, ilgili mevcut regresyonlar ve gerekiyorsa gerçek native kabul ayrı sonuç kayıtları taşır. Native kabiliyet veya bilimsel kalite kapısı kapalıyken bir checkbox ile açılmaz.

## 15. Teslim ve tamamlanma koşulları

Her uygulama PR'ı somut darboğazı, değişen dosya/fonksiyonları, korunan sözleşmeleri, kimlik/schema geçişini, gerçek test sonuçlarını, aynı kaynak bütçesindeki önce/sonra süre ve peak belleği, recovery ve geri dönüşü göstermelidir. Ölçülmeyen alan ölçülmedi olarak kalır. Tasarım önerisi, sentetik karşıörnek, mevcut regresyon sonucu ve canlı kabul ayrı etiketlenir.

| Paket | Tamamlanma koşulu |
|---|---|
| P0A | Aynı pencere için yeniden üretilebilir rapor; 41/42 scope açıklaması veya açık unknown; occupancy/CPU ayrımı |
| P1 | Normal son batch receipt ile kapanış ve kesinti recovery; gerçek çift örtüşmesi; sabit apply sırası; bütün busy okurları; kayıpsız kayıt; ek idle API yok |
| P5 | Bounded zincirin doğru ucundan ölçüm; tam source/error bağlamı; mevcut bütçe ve bilimsel review sınırı |
| P4A | Açık destek kapsamı ve ucuz uygunluk; aynı tam kontroller/freeze/lifecycle; desteklenmeyende iki-kontrol yolu; ölçülmüş net kazanç |
| P4C | Kontrol sayısı/worker izolasyonu korunurken ölçülmüş ara bekleme kazancı |
| P2/dar P3 | Desteklenen dönüşümde tam sonuç/veri eşdeğerliği, mevcut kaynak bütçesinde net kazanç |
| P6 | Teknik reservation/feedback kabulüne ek olarak kullanıcı kalite şartını karşılayan bilimsel açılış kanıtı; o zamana kadar kapalı |
| P7 | Ölçülmüş yayın darboğazı ve crash/push/ack toparlanması; yoksa yapılmaz |

Koşulsuz P4A, P4B ve keyfi prepare paylaşımı bu sürümün tamamlanma listesinde değildir. Koşullu P4A'nın tamamlanması ayrıca §9 kabulünü gerektirir; bunun sonuçlanması P1/P5'i geciktirmez. Daha çok ajan veya daha çok taslak tek başına kapasite kazanımı sayılmaz. Kanıtlanmış bir hız yüzdesi bu dokümana ancak gerçek önce/sonra ölçümle eklenebilir.

## 16. Planın depoya teslimi ve işletim kaynakları
İki ayrı koruma var: `publish.py` remote HEAD'in local HEAD atası olmasını ister; ayrıca `_pending_scope(remote, HEAD)` her bekleyen commit'in yalnız kanıt allowlist'ine dokunmasını ister. `docs/` bu listede değildir. Bu nedenle:

### Tercih edilen uzak merge + fast-forward

1. VM'nin mevcut izinli bakım/Git yazıcı koordinasyonunda güvenli pencere açılır. Kaynak kodu değişmeyen doküman merge'i için frozen adayları yeniden ölçme gerekmez; ama Git yazıcısının aynı anda yeni commit üretmesi önlenir.
2. Merge öncesi VM'nin bütün bekleyen evidence commit'leri normal publisher ile remote'a gönderilir. Yerel/uzak HEAD ve temiz commit kapsamı doğrulanır; ilgisiz kullanıcı dosyaları silinmez/stash'e zorlanmaz.
3. Publisher'ın Git işlemleri kontrollü bekletilir; mevcut STOP ayrıca korunur. PR uzak tarafta normal merge edilir.
4. VM fetch ile yeni remote commit'i alır, **fast-forward only** ile ilerler. Local/remote eşitliği ve çalışma ağacı doğrulanır. Sonra publisher devam eder.
5. Bu arada local commit oluşmuşsa reset/force-push yok; açık tarih koruyan uzlaştırma gerekir. Hata çözülmeden publisher'a bilinmeyen geçmiş bırakılmaz.

### Yerel merge alternatifi

PR VM'de merge/cherry-pick edilirse docs içeren commit bakım kapsamında incelenmiş normal push ile remote'a mutlaka gönderilir. `_pending_scope` docs commit'ini kendi başına otomatik yayınlayamaz. Manuel push bittiğinde local/remote eşitliği doğrulanır; sonra evidence publisher devam eder.

`_allowed` listesini docs'a genişletmek bu işin çözümü değildir. PR'ın eski ortak atadan gelmesi tek başına hata değildir. Çalışan branch'e uzlaştırılmamış dış commit göndermemek için revize plan aynı ayrı docs PR'ında kalır; native kabul çalışmış gibi kaydedilmez.

### Kaynak haritası

- [Güncel çalışma sözleşmesi](../AGENTS.md), [işletim belgesi](14-antigravity-otonom-isletim.md), [VM ve yayın takibi](15-uzaktan-vm-baglanti-ve-takip.md).
- [Queue](../lab/native/queue.py), [broker](../lab/native/broker.py), [controller](../lab/native/controller.py), [bootstrap](../lab/native/bootstrap.py), [startup](../lab/native/startup.py), [maintenance](../lab/native/maintenance.py), [hook](../scripts/native_hook.py), [native workflow](../workflows/native_task.py).
- [Planner](../lab/native/planner.py), [apply](../lab/native/apply.py), [tasks](../lab/native/tasks.py), [context](../lab/native/context.py), [worker/process yönetimi](../lab/native/processes.py), [kaynak kimliği](../lab/native/settings.py).
- [Runner](../lab/harness/runner.py), [leak kontrolleri](../lab/harness/leak.py), [candidate kimliği](../lab/harness/candidate.py), [trusted worker/Guard](../lab/native/worker.py), [holdout](../lab/harness/holdout.py), [gate](../lab/gate.py), [policy](../lab/policy.py).
- [Veri yükleyici](../lab/data/load.py), [spool](../lab/data/spool.py), [bar cache](../lab/harness/bar_cache.py), [publisher](../lab/native/publish.py).
- [Kanıt, test komutları ve bağımsız eleştiri kapanışları](17-analiz-hizlandirma-kanit-ve-elestiri.md).
- [Google Antigravity Dynamic Workflows](https://antigravity.google/docs/dynamic-workflows): parallel hata/iptal semantiği, ayrı agent bağlamları ve gerçek native çalışma. Kurulu VM'nin sunduğu builtin skill/şema esas alınır.
- [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html): memory.max, memory.stat, file/file_mapped ve OOM sınırları.
- [Generalization in Adaptive Data Analysis and Holdout Reuse](https://arxiv.org/abs/1506.02629): uyarlamalı test tekrarının istatistiksel sınırı. Bu kaynak mevcut uygulamanın yöntemini değiştirdiğimiz anlamına gelmez.

Göreli kaynak bağlantıları repo dosyalarıdır; sabit inceleme SHA'sı başta verilmiştir. Yeni helper/API/table/config isimleri geliştirme önerisidir. Mevcut uygulamada varmış gibi çağrılmaz. Runtime, araştırma kayıtları ve canlı branch bu dokümantasyon teslimiyle değiştirilmez.
