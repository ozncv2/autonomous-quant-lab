# Analiz hızlandırma planı — kanıt ve bağımsız eleştiri kaydı

**Tarih:** 3 Aralık 2026 (Europe/Istanbul)  
**İlgili plan:** [Geliştirme planı v3](16-analiz-hizlandirma-gelistirme-plani.md)  
**Kaynak sürümü:** [f7157b7f42cd3993ba3ecf67f291fd1e94653300](https://github.com/ozncv2/algoritmic_hyblock/tree/f7157b7f42cd3993ba3ecf67f291fd1e94653300)  
**V3 yeniden kontrolü:** [03bbe077928292a195b669bb5a84f874ff32739d](https://github.com/ozncv2/algoritmic_hyblock/tree/03bbe077928292a195b669bb5a84f874ff32739d), manifestteki 185 dosya değişmemiş.
**Kapsam:** Kaynak incelemesi, mevcut sözleşme regresyonları, sentetik karşıörnekler ve geliştirme tasarımının karşılıklı eleştirisi. V3 düzeltmeleri ve iki yeni probe §10'da. Yeni optimizasyon implementasyonu, canlı native App kabulü veya VM hız benchmark'ı değildir.

## 1. Sonuç ve kanıt sınıfları

V2'de genel iki _checks çağrısını bire indirmek ve keyfi strateji hesaplarını paylaşmak ilk üretim kapsamından çıkarılmıştı. Üç tasarım alanı farklı üç eleştirmen tarafından incelendi. Son kullanıcı eleştirisi üzerine yapılan V3 incelemesi, normal P1 için ek harici final/idle şartının gereksiz olduğunu doğruladı; bu şart kaldırıldı. P4A kapsamı belirli, desteklenmeyen kaynağı eski yola gönderen koşullu geliştirme olarak geri alındı. Önceki karşıörnekler bütün P4A seçeneklerinin yasaklanması veya geçmiş kalite kaybı iddiası değildir. V2 bulguları ve test sonuçları tarihsel kanıt olarak korunur; güncel kararlar §10 ve plan v3'tedir.

| Kanıt sınıfı | Gerçekte yapılan |
|---|---|
| Kaynak doğrulaması | 185 kaynak/config/workflow/skill/test dosyasının yerel byte içeriği pinli Git tree blob kimlikleriyle karşılaştırıldı; eksik/farklı dosya yok |
| Mevcut regresyon | 12 test modülünde **397 passed**, 0 failed, 0 error, 0 skipped; 57,61 saniye |
| Hesap karşıörneği | Gerçek validator'larla 8 ayrı süreç; dört üst seviye kanıt koşulu doğru; bağımsız tekrar aynı sonuçları verdi |
| Lease karşıörneği | Gerçek NativeQueue fonksiyonlarıyla durable-but-unaccepted sonucun lease sonrası reddi yeniden üretildi |
| Kullanıcı/VM raporu | 32,65 saatlik süreler, 42 worker, 12 GiB/OOM bilgisi kullanıcı tarafından sağlandı; burada bağımsız VM gözlemi yapılmadı |
| Canlı kabul bekleyen | P1 mevcut receipt modeliyle gerçek join/hata izolasyonu/kesinti recovery; VM kaynak/hız ölçümü |
| Koşullu geliştirme | P4A destek kapsamı/uygunluk ve aynı kalan kontroller/freeze/lifecycle kabulü; henüz uygulanmadı |
| Üretim kapsamı dışında | Koşulsuz P4A, P4B ağırlık paylaşımı, keyfi prepare API; P6 bilimsel açılış koşulu çözülene kadar ek admission |

**397 test, henüz yazılmamış batch/cache/repair implementasyonunun geçtiği anlamına gelmez.** Bu testler planın dayandığı mevcut davranışları sınar. Karşıörnekler yanlış teknik gerekçeleri çürütür; gelecekteki bütün stratejiler veya yeni implementasyon için evrensel doğruluk kanıtı değildir.

## 2. Ortam ve kaynak bütünlüğü

Testler izole Linux inceleme ortamında Python 3.13.5 ile çalıştırıldı. Bağımlılıklar depodaki requirements-native-dev.txt ve requirements-native.txt pinleriyle eşleşti: NumPy 2.5.5, pandas 3.1.1, pyarrow 26.0.1, pydantic 2.14.4, pytest 9.2.0. Test koşucusunda üçüncü taraf pytest plugin autoload kapalıydı. Bu ortam kullanıcı VM'sinin kendisi değildir; VM'nin Python patch sürümü, App sürümü, cgroup veya iki vCPU performansı gözlenmiş sayılmaz.

Kaynak snapshot eksikleri tamamlandıktan sonra hash kontrolü yapıldı. İlk denemede alt süreçlerin -E seçeneği PYTHONPATH'i yok saydığı için bir launcher testi dependency bulamadı; kaynak kod değiştirilmeden izole venv kurularak giderildi. Aşağıdaki nihai JUnit raporu tam ve başarılı son koşumdur; başarısız ön koşum performans kazanımı veya runtime hatası olarak yorumlanmaz.

- [Pinli kaynak manifesti](validation/analysis_speed_plan/source_manifest.json): Git blob SHA, SHA-256 ve byte sayısı.
- [Test özeti](validation/analysis_speed_plan/baseline_test_summary.json): modül bazında sayılar ve kapsam.
- [Ham JUnit sonucu](validation/analysis_speed_plan/baseline_tests.xml): 397 testin tek tek kaydı.

Bu teslim yalnız docs altındaki plan, doğrulama araçları ve kanıt dosyalarını değiştirir. Araştırma/ledger/holdout verileri ile uygulama/config/workflow kaynakları değiştirilmez. Docs dosyaları mevcut source_identity/engine hash kapsamına girmez; bu sınır publisher'ın docs commit'ini otomatik gönderebildiği anlamına gelmez.

## 3. Çalıştırılan mevcut regresyonlar

| Test modülü | Korunan sözleşme alanı |
|---|---|
| test_harness_leak.py | Statik kurallar ve prefix/truncation kontrolü |
| test_native_queue.py | Attempt, lease, terminal, sonuç kabulü ve kuyruk kimliği |
| test_native_broker.py | Sevk, toplama, recovery, native taşıma sınırları |
| test_native_pipeline.py | Aşama ilerlemesi ve tam bir kez uygulama |
| test_native_worker.py | Trusted çalıştırma ve Hyblock kontrolleri |
| test_native_publish.py | Git ancestry, izinli kapsam ve yayın toparlanması |
| test_native_workflow.py | Workflow kimliği, tam bağlam ve sonuç/receipt |
| test_native_hook.py | Controller ve worker araç/erişim sınırı |
| test_native_maintenance.py | Bakım sahipliği ve busy sınırı |
| test_native_controller.py | Gerçek kabul/source kimliği ve controller kaydı |
| test_native_startup.py | Başlatma/supervisor akışı |
| test_candidate.py | Veri/kod/runtime kimliğine bağlı frozen aday |

Yeni P1/P5/P2 kodu yazıldığında plandaki fault senaryoları ayrıca uygulanmalı ve ilgili regresyonlar tekrar geçmelidir. Bugünkü sonuç bu gelecekteki testi ikame etmez.

## 4. Hesap karşıörneği: prefix tutarlılığı determinizm değildir

Araç: [compute_proof.py](validation/analysis_speed_plan/compute_proof.py).  
Ham sonuç: [compute_proof_result.json](validation/analysis_speed_plan/compute_proof_result.json).

Gerçek repo fonksiyonları kullanıldı: static_check, preload, StrategyGuard, _import_strategy, _runtime_check, hyblock_requirements, check_hyblock_dependency ve truncation_check. Validator yerine stub konulmadı. Guard'ın dosya açmayı engellediği ayrıca bağımsız negatif kontrolle doğrulandı.

100 sentetik saatlik bar ve gerçek hb_liquidation şemasına uygun long_liquidation/short_liquidation/count/exchange/variant sütunları kullanıldı. Dtype'lar ve available_ts = ts + availability_ms eşitliği gerçek şema nesnesine karşı doğrulandı. İki varyant ve config'teki beş kesim (0.2, 0.35, 0.5, 0.65, 0.8) korundu. Dış test koşucusu seed 0/1 ile iki geçerli başlangıç RNG durumunu seçti; strateji kaynak kodu iki süreçte aynıdır.

| Deney | Gerçek sonuç | Kanıtladığı |
|---|---|---|
| Deterministik nedensel kontrol | İki süreçte bütün denenmiş kontroller geçer, weights hash aynı | Deneyin referans davranışı |
| Import sırasında bir kez seçilen rastgele işaret | İki süreçte bütün kontroller geçer; weights hash farklı | Prefix kontrolü ve Guard süreçler arası determinizm ispatlamaz |
| Import sırasında rastgele nedensel/geleceğe bakan dal | Aynı kaynak bir süreçte geçer; diğerinde iki varyantın beşer kesiminde weights differ | İlk bağımsız kontrolün geçmesi ikincisinin geçeceği anlamına gelmez |
| Her çağrıda RNG kullanan pozitif kontrol | Her iki süreçte iki varyantın beşer kesiminde ret | Mevcut kontrol bazı rastgele davranışları gerçekten yakalar |

Assertions, aynı vaka çiftinin aynı kaynak hash'ini, fixture şemasını ve iddia edilen bütün beş kesim hatasını açıkça denetler. Nihai betik farklı eleştirmen tarafından yeniden çalıştırıldı; sekiz süreç sonucu created_utc dışında yayımlanan JSON ile birebir eşleşti.

**Kapsam sınırı:** Loader, candidate freeze, tam simulate/ledger/holdout yaşam döngüsü çalıştırılmadı. Bu, mevcut dayanağın yanlışlığını gösteren dar karşıörnektir. Gerçek stratejilerin rastgele davranış kullandığı veya geçmiş sonuçların yanlış olduğu sonucu çıkarılmaz. Bu sonuçla bütün kaynaklar için eşdeğerlik kurulmuş sayılamaz. Bununla birlikte iki kontrol de sabit rastgele işareti yakalamaz; süreçlerin farklı pass/fail vermesi tek başına gerçek simülasyonda kalite kaybı kanıtı değildir. V3 bu sınırı açıklaştırır ve uygun kaynaklar için P4A geliştirmesini açık tutar (§10).

İlk fixture'ın value adı gerçek veri şemasında yoktu. Bağımsız eleştiri bunu yakaladı; nihai fixture gerçek kolonlar/availability ile değiştirildi ve yeniden çalıştırıldı. Bu düzeltme kanıtı gerçek loader testine dönüştürmez; kapsam sınırlaması korunur.

## 5. Lease karşıörneği: dosya kalıcılığı sonuç kabulü değildir

Araç: [lease_race_probe.py](validation/analysis_speed_plan/lease_race_probe.py).  
Ham sonuç: [lease_race_result.json](validation/analysis_speed_plan/lease_race_result.json).

Gerçek NativeQueue kullanılarak yalnız geçici sentetik kuyruk oluşturuldu:

1. Saat 1000'de lease 1010'da dolacak şekilde claim.
2. Saat 1002'de result ve receipt dosyaları kalıcı, fakat DB'ye henüz submit edilmemiş.
3. Saat 1011'de reap_expired attempt'i invalidated yapar.
4. Completed terminal doğrulansa da submit_result StaleAttemptError verir.
5. Raw result/receipt dosyaları korunur.

Buradaki receipt metadata'sı açıkça unit fixture'dır; gerçek native yürütme kanıtı değildir. Probe, broker'ın bütün çalışma yaşam döngüsünü değil kullandığı queue sözleşmesini sınar.

**Plan düzeltmesi:** Yeniden üretmeme güvencesi DB'de kimliği doğrulanıp kabul edilmiş kardeş içindir. Yalnız diskteki, lease ile geçersizleşmiş çıktı geçmişte korunur; mevcut bounded retry gerekebilir. P1, geç sonuç kabul yetkisini sessizce genişletmez. Performans hesabı bu yeniden işleri sayar.

## 6. Tasarım ve bağımsız inceleme düzeni

| Tasarım alanı | Tasarımı hazırlayan çalışma | Farklı eleştirmen | Sonuç |
|---|---|---|---|
| P1 batch/native yaşam döngüsü | batch_design_v2 | batch_redteam_v2 | Lease, canonical sıra, lock ve child bağlamı bulguları işlendi; plan düzeyinde kapandı |
| P2/P3/P4 hesap güvenliği | compute_proof_v2 | harness_review | Karşıörnek bağımsız tekrarlandı; fixture/assertion/bellek ayrıntıları kapandı |
| P0/P5/P6/rollout/yayın | operations_design_v2 | orchestration_review | Retry zinciri, kapasite/feedback ve mevcut olmayan engine arşivi varsayımı düzeltildi; plan düzeyinde kapandı |

Ana birleştirme ayrıca iş paketleri arasındaki sıra, kimlik, kabul ve kapsam çelişkilerini kontrol etti. Eleştirmenler düzeltmelerden sonra ana planın kendi alanlarını yeniden okudu. Bu çalışma adları insan imzası veya üretim yetkilendirmesi değildir; inceleme izidir.

### Bulgular ve nasıl kapatıldıkları

| Bulgu | Nihai karar / ana plan yeri |
|---|---|
| Her benzersiz stratejide tam eski+yeni replay hız kazancını tüketebilir | Genel prepare API ve aday başına zorunlu çift replay çıkarıldı; §8 |
| Guard + beş prefix kesimi genel saflık kanıtı değil | Karşıörnek geçerli; V3'te P4A koşullu destek kapsamına döndü, P4B kapalı; plan §9 ve bu kayıt §10 |
| %45,4 yanlış hız garantisine dönüşebilir | Worker servis payı olarak adlandırıldı; eşleşmeyen 18/16 kohortu açık; §2–3 |
| 41 işlem ile 42 worker sayımı farklı | Ham kayıtla çözülene kadar unknown; retry açıklaması uydurulmadı; §2,5 |
| Mevcut timestamp'ler gerçek CPU/model süreleri değil | Occupancy/proxy/unknown ayrımı; P0A/P0B ayrıldı; §5 |
| V2, normal receipt'e ayrıca dış final/idle eklemişti | V3 düzeltmesi: mevcut normal güven modeli bunu istemiyor; final batch receipt yeterli, eksik/unknown arızada recovery; plan §6 |
| İptal sıradan hata gibi yutulabilir | İç/dış katmanda cancellation yeniden fırlatılır; exception terminal sayılmaz; §6 |
| Startup/supervisor busy okurları eksik kalabilir | Bootstrap runtime_status, startup restart ve refresh dahil tam okuyucu listesi; §6 |
| Diskte sonuç varken lease expiry retry doğurabilir | Gerçek queue probe; accepted/durable ayrımı, ham kayıt korunması; §6 |
| Tek writer canonical sıra garantisi değil | Manifest ordinal ve önceki üye disposition'ına bağlı apply; §6 |
| Dosya kapıları SQL transaction sanılabilir | Binding/dispatch sahipliği ile dosya kapıları, SQL ile reservation ayrıldı; §6 |
| Child global args/CWD paylaşımı | Açık immutable child parametreleri ve ayrı yollar; §6 |
| P5 yeni key üretse de planner kök DONE'a takılabilir | Bounded successor tip resolver, başarılı tip task/source ile leakcheck; §10 |
| Genel environment bakım sınıflandırması mevcut sanılıyor | İlk P5 yalnız apply mekanik redleri; OOM özel yoluyla genel hata ayrıldı; §10 |
| Cache mmap ile memory.max dışında sanılabilir | File cache dahil cgroup bütçesi; ağır tahsis öncesi kapı; OOM fallback değil; §7–8 |
| Sürekli feedback bütün critique'leri yeniden başlatabilir | Tek revision bariyeri, sonraki tam feedback, sınırsız invalidation yok; §11 |
| Feedback referansı araçsız worker'a teslim değildir | Tam nesne actual payload, grup bazlı teslim, taşmada admission bekler; §11 |
| Reservation no-candidate/duplicate/crash sonunda sızabilir | Reserved/registering/consumed/released; candidate_intent ile tek H/tek kapasite; §11 |
| Kalite şartı operasyonel şartlara daraltılabilir | Daraltma kaldırıldı; P6 bilimsel açılış koşulu çözülene kadar ek admission kapalı; §1,4,11,15 |
| Feature flag anında ücretsiz rollback sanılıyor | Source hash/readiness/READY successor ve güvenli geçiş açık; §13–14 |
| Mevcut ürün paketi eski engine'i çalıştırabilir sanılıyor | Böyle yetenek iddiası kaldırıldı; frozen/partial/recovery/audit/holdout işleri eski engine'de tamamlanır; §14 |
| Docs PR publisher tarafından kendiliğinden pushlanır sanılıyor | Evidence flush → Git writer koordinasyonu → remote merge/FF-only veya reviewed normal push; §16 |
| DB büyüklüğü her tick bütün geçmiş parse ediliyor diye sunulmuş | Yanlış iddia çıkarıldı; aktif durum filtrelemesi korundu; DB yeniden tasarımı eklenmedi |
| İşlev haritasında context.py::hypothesis adı yanlış | tasks.py::hypothesis_context ve context.py::focus/render_task_turns olarak düzeltildi; §10 |

## 7. Açık kalan üretim kapıları

Bunlar gizlenmiş plan hataları veya geçmiş incelemenin geçti saydığı testler değildir. Uygulama aşamasının hangi kanıt olmadan açılmayacağını belirler:

- **P1:** Mevcut App'te gerçek join/final batch receipt, kardeş hata izolasyonu ve kesinti/recovery entegrasyonu sınanmalı; normal batch operatör veya ek dış idle API'si gerektirmez. Eksik/unknown terminal durumları mevcut recovery'de kalır.
- **P4A:** Desteklenen deterministik kaynak kapsamı/ucuz uygunluk, aynı kalan tam kontroller/freeze/lifecycle ve desteklenmeyende eski yol doğrulanmalı. Genel saflık iddiası ya da yalnız RNG satırı silmek bu kabulü karşılamaz.
- **P2/dar P3:** Gerçek veri yolunda net süre kazancı ve mevcut 12 GiB limitinde önleyici bellek kabulü gerekir. Şu an hız çarpanı ölçülmedi.
- **P6:** Ek uyarlamalı araştırma/test admission'ının bilimsel kalite koşulu karşılanmış değil. Mevcut warning-only politika sessizce değiştirilmez; ek admission kapalıdır.
- **P7:** Ağ yayınının gerçekten kritik bekleme kaynağı olması gerekir; ortak boş zaman yüzdesi yeterli kanıt değildir.

İlk planın “bütün işler yapılırsa kesin hızlanır” yorumu bu sürüm için geçerli değildir. Kapsam, kanıtla güvenli görülen geliştirme işleri ve açık açılış koşullarıyla sınırlandırılmıştır.

## 8. Yeniden üretim

Komutlar üretim VM'sinde aktif araştırmanın yanında ağır iş başlatma talimatı değildir. İnceleme checkout'unda uygun Python ve depodaki pinli bağımlılıklar kullanılmalıdır. Kanıt çıktıları ayrı review-results dizinine gider; canonical araştırma/ledger/test exposure alanına yazılmaz.

~~~bash
python -m pip install -r requirements-native-dev.txt
python -m pytest \
  tests/test_harness_leak.py tests/test_native_queue.py \
  tests/test_native_broker.py tests/test_native_pipeline.py \
  tests/test_native_worker.py tests/test_native_publish.py \
  tests/test_native_workflow.py tests/test_native_hook.py \
  tests/test_native_maintenance.py tests/test_native_controller.py \
  tests/test_native_startup.py tests/test_candidate.py \
  --junitxml=review-results/baseline_tests.xml

python docs/validation/analysis_speed_plan/compute_proof.py \
  --repo . \
  --reviewed-sha f7157b7f42cd3993ba3ecf67f291fd1e94653300 \
  --output review-results/compute_proof_result.json

python docs/validation/analysis_speed_plan/lease_race_probe.py \
  > review-results/lease_race_result.json
~~~

Betiklerde reviewed-sha bir etikettir; kendi başına checkout doğrulamaz. Kaynak bütünlüğü source_manifest.json ile ayrıca denetlenir. Yeni commit veya dependency sürümünde sonuçlar yeniden kaydedilmelidir. Seed'ler üretim stratejisine eklenmez; yalnız karşıörneği yeniden üretir.

## 9. İlk planla ilişki

[İlk plan commit'i](https://github.com/ozncv2/algoritmic_hyblock/commit/6189bfb7e6665bf468dd356b6775104609a8411b) Git geçmişinde korunur. Revizyon, bu ilk planın kapsamını ve gerekçelerini düzeltir; geçmiş araştırma veya kullanıcı tercihlerini silmez. Uygulama tamamlandı, native kabul edildi veya belirli bir hız kazanıldı iddiası bu dokümantasyon PR'ının sonucu değildir.


## 10. V3 — Pragmatik eleştirinin yeniden sınanması ve düzeltmeler

Üç ayrı çalışma P1 receipt yetkisini, P4A/RNG iddiasını ve hız aritmetiğini bağımsız inceledi. Ana çalışma kaynak okumalarını ve iki yeni probe'u yeniden çalıştırdı. Yeni sonuçlar aşağıda; geçmiş 397 test bu turda yeniden koşulmuş gibi sunulmaz. Runtime uygulama kodu değişmedi.

### 10.1 P1: Normal yolda ek dış final/idle şartı kaldırıldı

Kod: `native_task.py:361–390`, `broker.py:112–139`, `queue.py:345–368`. Bugünkü workflow result ve receipt'i yazdıktan sonra log/lock cleanup yapar. Broker receipt/result kimlik ve hash'lerini doğrulayarak attempt'i inactive yapabilir; dış workflow return/idle API'sini ayrıca sorgulamaz. Dolayısıyla V2'de P1'e eklenen daha güçlü dış kapanış şartı, mevcut kalite/güvenlik modelini korumak için gerekli değildi.

- [receipt_authority_probe.py](validation/analysis_speed_plan/receipt_authority_probe.py)
- [receipt_authority_result.json](validation/analysis_speed_plan/receipt_authority_result.json)

Probe gerçek değiştirilmemiş workflow ve gerçek NativeQueue kullanır. Model cevabı/native log callback'i sentetik fixture'dır; broker'ın bütün akışı veya gerçek App çalışması değildir. Workflow'un tamamlanma log'u içindeyken receipt mevcut, running.lock hâlâ mevcut, fakat `confirm_terminal` attempt'i inactive ve `submit_result` görevi RESULT_READY yapar. Dış return sonrası lock temizlenir. Bütün gözlemler doğru; ana çalışma aynı probe'u tekrar geçirdi.

**Düzeltilen sözleşme:** Her child sonucu hemen kalıcılaştırır ve cleanup'ını join öncesi bitirir. Gerçek terminal durumları ve bütün kimlik/hash'ler doğrulandıktan sonra son atomik batch receipt yazılır; ardından native await veya state mutasyonu yapılmaz. Broker normal batch'i bu receipt ile kapatır. Exception zarfı döndü diye native child terminal sayılmaz. Eksik receipt, unknown child, timeout/cancel veya pending teslim için mevcut recovery ve slot rezervasyonu korunur. Bu ayrım 154/155 başarı beyanına veya poll süresine dayanmaz; bu sayılar burada bağımsız ölçülmedi.

### 10.2 P4A: Kalıcı yasak yok; üç satırla genel determinizm de yok

Kullanıcının sabit rastgele işaret örneğine itirazı haklıdır: iki mevcut kontrol de o örneği geçirir. Bu tek örnek bütün P4A tasarımlarını kapatmaz. Önceki causal/future dalı örneği de yalnız evrensel kabul eşitliğinin olmadığını gösterir; causal dalın doğru kontrol edilip simüle edilmesi bir kalite kaybı değildir.

- [rng_policy_probe.py](validation/analysis_speed_plan/rng_policy_probe.py)
- [rng_policy_result.json](validation/analysis_speed_plan/rng_policy_result.json)

Yeni probe önceki gerçek şemalı sentetik fixture'ı ve gerçek validator/Guard zincirini kullanır. `SAFE_IMPORTS` yalnız probe sürecinde `numpy.random` girdisi çıkarılarak daraltılır. Ek bir AST taraması açık random isim/import/attribute erişimlerini ayrı raporlar; bunun gelecekteki tam static_check implementasyonu olduğu iddia edilmez. Validator'lar değiştirilmez/mock'lanmaz.

| Vaka | Gözlem |
|---|---|
| Deterministik kontrol | İki fresh süreç geçer, ağırlıklar aynı |
| NumPy root import ile RNG | SAFE_IMPORTS girdisi silinmişken erişim sürer; iki süreç geçer, ağırlıklar farklı |
| `pd.Series(...).sample(n=1)` ile sabit seçim | Açık RNG taraması temiz; iki süreç geçer, ağırlıklar farklı |
| Pandas sample ile causal/future seçim | Aynı source hash; bir süreç geçer, diğeri iki varyantın beşer kesiminde reddedilir |

**4 assertion / 8 fresh süreç geçti; ana çalışma betiği bağımsız tekrar çalıştırdı.** Bu, önerilen dar yasağın bütün rastgele davranışı kapatmadığını gösterir. Tam backtest/freeze/holdout, mevcut stratejilerde üretim hatası veya bütün P4A seçeneklerinin güvensizliği kanıtı değildir.

Güncel ağaçta yayımlanmış 45 strateji kaynak dosyası da AST ile envanterlendi (ürün kopyası dahil). Tanınan RNG/sample/saat/süreç kimliğine bağlı çağrı desenlerinde eşleşme bulunmadı. Bu, pratik kapsamın daraltılabileceğini destekler; dolaylı davranışın yokluğunu veya gelecek LLM kaynaklarının uygunluğunu kanıtlamaz. Dosya/blob kimlikleri ve taramanın sınırı [v3_review_summary.json](validation/analysis_speed_plan/v3_review_summary.json) içindedir.

**Düzeltilen plan:** P4A için desteklenen deterministik kaynak/helper kapsamı, ucuz uygunluk kararı, source/spec/data/engine/policy kimliği, kalan `_checks(freeze_candidate=True)` ve check→simulation sırası korunur. Beş kesim, bütün varyantlar, dependency, audits ve holdout eksilmez. Lifecycle/freeze/failure/recovery eşdeğerliği uygulama kabulünde sınanır. Desteklenmeyen kaynak iki kontrol yolunda kalır; fikir elenmez. Her yeni stratejide zorunlu tam eski+yeni replay yoktur; P4B ağırlık paylaşımı açılmaz. Yeni uygunluk yordamı henüz yazılmadı/doğrulanmadı.

### 10.3 Hız tablosu: hedef ile ölçüm ayrıldı

%1–2, 1,3x ve 1,5–1,7x değerleri eldeki toplu VM rakamlarından türemiyor. 1,5x için 32,65 saatten 10,88 saat; 1,7x için 13,44 saat tasarruf gerekir. Leakcheck toplamı 4,35 saattir; 18 ilk kontrol ile 16 backtest aynı kohort değildir ve başarısız ilk kontrolün işi yine gereklidir. Worker'ın önemli kısmı zaten LLM ile örtüşür. Bu nedenle %45,37 worker faz payı, aynı oranda duvar süresi kazancı değildir. P1 sonrası darboğaz değişebilir; rakamlar olanaksız ilan edilmez, ölçülmeden beklenen sonuç sayılmaz.

P1 kazancı çift bazında `min(t1,t2) − batch ek yükü − çift bekleme maliyeti`; P5 kazancı gerçekten kaldırılan tekrar işten, P4A kazancı uygun adaylarda atlanan tekrar ve kritik yoldan hesaplanır. P1/P5 geliştirmesi, bütün toplam kazancın önceden hesaplanmasını veya P4A araştırmasının bitmesini beklemez.

### 10.4 Yeniden üretim ve kabul sınırı

~~~bash
python docs/validation/analysis_speed_plan/receipt_authority_probe.py \
  --repo . > review-results/receipt_authority_result.json

python docs/validation/analysis_speed_plan/rng_policy_probe.py \
  --repo . --output review-results/rng_policy_result.json
~~~

Önce review-results dizini oluşturulur; Python/dependency pinleri §2 ile aynıdır. İki probe da geçici fixture alanında çalışır, canonical araştırma/ledger/holdout'a yazmaz. V3 kaynaklarıyla runtime optimizasyonu uygulanmadı ve canlı hızlanma ölçülmedi. V2'nin gereksiz normal kapanış engeli kaldırıldı; henüz yapılmamış P4A kabulü yapılmış gibi gösterilmedi.

### 10.5 Son metnin çapraz incelemesi

| Çalışma | İncelediği alan ve çapraz kontrol | Kapanış |
|---|---|---|
| receipt_reassessment | P1'in bütün bölüm/tabloları, probe kapsamı; P4A'nın gereksiz ek engeller bakımından çapraz okuması | Normal harici idle şartı kalmamış; unknown/recovery ayrımı tutarlı; plan düzeyinde kalan somut engel bulunmadı |
| rng_reassessment | P4A destek kapsamı/bayrak/kabul, karşıörneklerin iddia sınırı; P1 kapanışının çapraz okuması | Kalıcı yasak veya üç satırlık garanti yok; uygun olmayanda eski yol; plan düzeyinde kalan somut engel bulunmadı |
| speed_reassessment | Hız aritmetiği, bağımsız teslim sırası, P1/P4A ve probe iddiaları | Ölçülmemiş hız tahmini başarı gibi sunulmuyor; plan düzeyinde kalan somut engel bulunmadı |

Bu kapanışlar insan onayı veya üretim kabulü değildir. İlgili inceleyicilerin son metinde buldukları somut sorunların giderildiğini kaydeder; gelecekteki implementasyon testlerini ikame etmez.
