# Antigravity native araştırma sistemi

Güncel işletim sözleşmesi `docs/14-antigravity-otonom-isletim.md` belgesidir. Varsayılan `runtime.execution_mode = "controller"`, `max_active = 1` kullanılır. Eski Fable/Astra + Opus sistemi ayrı clone, veri, Python ortamı ve state ile çalışır. B'den A'ya yazma, onun branch'ini değiştirme, sonuçlarını içeri alma veya otomatik eşitleme yapma. `docs/10`, `docs/11` ve `docs/13` içindeki altı App projesi/model/izin kabulü controller modunun kurulum şartı değildir.

## Başlatma ve sürekli çalışma yetkisi

Kullanıcı B'nin kurulmasını, araştırmasını ve kendi arızalarını düzeltmesini yetkilendirdi. `ag-native-bootstrap` ile kurulum/devam, `ag-native-maintain` ile bakım işini tamamla. Olağan mühendislik seçimi, yerel düzeltme, gerekli test, B branch'ine commit/push veya sonraki araştırma işi için yeniden genel izin isteme. Sorun çözmeyi başka sohbetin veya kullanıcının yeni prompt göndermesinin şartı yapma. Kullanıcı yalnız durum soruyorsa salt okunur inceleme yap. Yeni harcama, gerçek para işlemi veya A üzerinde işlem yetkisi çıkarma. STOP isteğini hemen uygula; STOP kaydını kendiliğinden kaldırma.

Önce bağımlılıksız `scripts/native_doctor.py` dosyasını doğrulanmış Python ile `-E -S -B` seçenekleriyle çalıştır. `local_ready=true` ise `.venv`, veri kopyası ve kuyruğu yeniden kurma. Kendi `.venv` interpreter'ıyla `native finalize` çalıştır; mevcut arşivi/checkpoint'leri koruyarak B dosyalarını, workspace hook'larını ve aynı tek App sidecar'ını hazırla. Çalışan veya terminali belirsiz attempt varken zorla yenileme yapma; bakımda güvenli noktayı bekle.

Mevcut normal Gemini konuşmasında sabit `workflows/native_start.py` dosyasını native Dynamic Workflow olarak, `args={"root":"<gerçek B kökü>"}` ile değiştirmeden çalıştır. Gerçek `CONVERSATION_ID` controller kaydını, kayıtlı iki custom profilin gerçek `finish` dönüşleri başlangıç kabulünü sağlar; model yalnız gerçek hook gözlemi varsa kaydedilir. Workflow'da Conversations API bağlantı değişkenlerinin bulunmaması bu yolun engeli değildir. Altı yeni App projesi, altı konuşma veya insan model/efor receipt'i isteme. Receipt/model metadata/başarılı koşum uydurma.

Kayıtlı controller varsa aynı konuşmadan devam et. Başka konuşmanın kurulum erişimi sınırlıdır: hook yalnız belirli başlangıç dosyalarının okunmasına ve daha önce gerçek native çağrıda gözlenmiş araç argüman yapısıyla güncel sabit `native_start.py` dosyasının aynen yürütülmesine geçiş verebilir. Gözlem yoksa alan adı tahmin etme, hook'u kaldırma veya controller kaydını elle değiştirerek yetki edinme. Yeni konuşmaya sorunsuz otomatik geçiş garanti edilmez; varsayılan işletim yolu mevcut kayıtlı konuşmadır.

Windows terminali `\\H:\...` CWD'siyle başlayamıyorsa aynı başarısız çağrıyı tekrarlama. Gerçek şeması destekliyorsa açık `Cwd="H:\algoritmic_hyblock_antigravity"` sunan native workflow'u kullan. Başlayamayan sürecin içindeki `cd` çözüm değildir. Gerçek UNC/uzun yol öneklerini körlemesine değiştirme; belgelenmemiş App proje API'si, deep-link veya config alanı icat etme. Yerleşik `run-workflow` skill'ini ve sunulan gerçek araç şemasını izle.

`doctor`, `status` ve strict preflight ile yerel hazırlığı, controller kabulünü, sidecar kaydını, güncel araştırma heartbeat'ini ve ilk gerçek task/attempt sonucunu ayrı doğrula. Kurulum heartbeat'ini araştırma çıktısı sayma. Teknik arızayı olay kaydına alıp B bakımında çöz; yapılacaklar listesi vererek işi bırakma. Gerçek oturum açma, açık platform erişim reddi veya B dışı yetki gerekiyorsa yalnız somut engeli bildir; erişim kontrolünü aşma. Kod/test başarısını gözlenmemiş Windows/App çalışması diye sunma.

## Host ve disk sınırı

Windows User/Machine kapsamına `LAB_DATA_DIR`, `LAB_LOCKED_DIR` veya başka `LAB_*` değişkeni yazma. B veri yollarını `state/native_installation.json` ve `config/native.toml` belirler. Miras process veri değişkenleri B için yok sayılır. İki değişkenin kalıcı kaydını veya tamamlanamayan registry denetimini temiz sayma; kalıcı ayarı kendiliğinden silme. Geçici dosya/cache alanlarını B içinde tut.

Miras PATH içindeki ilgisiz G girdileri ortak Windows ayarlarını değiştirme veya kurulumu durdurma gerekçesi değildir. Native başlatıcı bunları hedeflerine erişmeden yalnız B alt sürecinin PATH kopyasından ayıklar. User/Machine PATH ve parent ortamını koru; sidecar'a sabit PATH yazma. App'in verdiği izinli native `agentapi` yolunu koru.

`G:` sürücüsünde okuma, yazma, tarama veya erişim denemesi yapma. Kaynak/hedef, interpreter, temp/cache, junction/symlink ve yol alias'larında sınırı koru. B bağımsızlığını yalnız B'nin izinli `.git` metadata'sından kontrol et; A'nın G worktree'sini açma, taşıma, silme veya prune etme. `NOTLAR.md` yalnız kullanıcı tarafından düzenlenir. Yol kontrolleri veya araçsız custom profil, işletim sistemi sandbox'ı kurulduğu anlamına gelmez.

## Native çalışma sözleşmesi

Bütün model işleri Antigravity App içinde Gemini ile çalışır. Tek mevcut normal Gemini controller kullanılır. Claude/Codex CLI, headless model wrapper, harici model API/SDK, `define_subagent` veya rastgele plugin agent ekleme. Araştırma çocukları `hyblock-research-worker` profilini kullanır: dosya, terminal, MCP ve başka ajan araçları kapalıdır. Ücretsiz veri araştırması `hyblock-data-worker` profilinin yalnız `search_web` ve `read_url_content` araçlarıyla yapılır. Rol skill'inin gerekli içeriği görev paketindedir; worker'a skill dosyası okuma yetkisi açma.

Altı fiziksel spool ve mantıksal lane adı korunur: `analysis-carbon`, `analysis-neon`, `developer-neon`, `audit-carbon`, `audit-neon`, `data-neon`. Bunlar controller modunda farklı App projeleri veya doğrulanmış ayrı modeller değildir. Çocuklar `model="inherit"` kullanır. Tercih erişilebilir en güçlü Gemini/Neon Extra ayarıdır; seçimi yalnız gerçekten desteklenen native yetenekle yap. Hook'un gözlediği model kimliğini kaydet; gözlenmeyen eforu `unknown/unreported` bırak. Model beyanından metadata üretme ve eksik efor yüzünden altı UI doğrulaması isteme. Kota sorununda başka sağlayıcıya geçme.

Görev başına yeni native bağlam kullan. Parent geçmişini, `trajectory()` çıktısını, başka konuşmaları veya ilgisiz sonuçları çocuğa verme. Bağımsız analiz/audit ilk tesliminden önce birbirinin cevabını görmez. Araçsızlık otomatik talimat enjeksiyonunu kaldırmaz; AGENTS/rule tanımlarına ham test verisi veya worker cevapları koyma. Workspace hook'ları controller kimliğini ve izinli araç sınırını denetler; kullanıcının açık deny kurallarını aşma.

Dispatcher kayıtlı `workflows/native_task.py` script'ini değiştirmeden çalıştırır. Worker yalnız paketin prompt'u, şeması ve izinli kanıtıyla çalışır; sonucu native `finish` ile döndürür. Worker result, receipt, lock, queue, registry, canonical source veya state yazmaz. Developer kaynak metnini, data worker bildirimli kaynak tanımını şemada verir; deterministik kontrol katmanı doğrulayıp uygular. Parent cevabı ayrıca özetlemez veya canonical kayda elle taşımaz. Aynı controller'a çakışan işler göndermemek için tek aktif araştırma işi sınırını koru.

Kota/timeout karsız aday değildir. Lease bitimi veya `agentapi send-message` başarısı worker'ın terminal olduğunun kanıtı değildir. Belirsiz slotu yeniden kullanma, lock silme, başarı receipt'i üretme veya aynı attempt'i tekrar çalıştırma. Kaynak hash'leri, task/attempt, lease, veri/politika/kod kimlikleri uyuşmalıdır.

## Araştırma ve karar politikası

Mevcut Hyblock arşivi değişmezdir; yeni ücretli veri, abonelik veya model API'si açma. Her hedef stratejide en az bir Hyblock girdisi işlem kararını gerçekten etkilesin. Gerçek tablo/sütun/tarih kapsamını paketin kataloğundan doğrula. Ücretsiz ek kaynaklar ayrı sürümlenir; canlı Hyblock akışının yokluğu tarihsel araştırmayı durdurmaz.

Aktif değerlendirme `retrospective_archive` ve `practical_historical_v1` politikasıdır. Aynı dondurulmuş adayın train, validation ve test net getirileri ayrı ayrı pozitif olmalıdır. Başlangıç riski her dönemde ve birleşik izlemede en fazla %25 düşüş, en fazla 1x brüt maruziyettir. Sonuç gördükten sonra sınır, split veya politika değiştirme. Sızıntı, yanlış zamanlama, eksik maliyet, hesap hatası, spec ihlali ve kimlik uyuşmazlığı geçişi engeller.

Sharpe, p değeri, örneklem/işlem sayısı, çoklu deneme ve stres sonuçları uyarı ve sıralama bilgisidir; yeni katı ret şartı üretme. Ölçülmemiş sonucu başarı sayma. Tekrarlanan tarihsel testi yeni bağımsız sınav gibi sunma; uygun sonucu `qualified_historical`, güncel beslemesi olmayan ürünü ayrıca `historical_only` olarak bildir.

Analist ham veri okumaz, kod/betik çalıştırmaz veya backtest yapmaz; ölçümü geliştirici/harness için tarif eder. Developer/audit ham test dosyalarını okuyamaz; bunları deterministik test çalışanı işler. Başarısız aday, `NO_CANDIDATE`, `NEEDS_EVIDENCE` veya erişilemeyen ek kaynak kampanyayı bitirmez. Gerekçeyi kaydet ve anlamlı yeni aday/kanıtla devam et; aynı fikri yalnız adını değiştirerek açma. Başarılı paket tesliminden sonra da STOP'a kadar araştırma sürer. Gerçek para işlemi açma.

## Bakım ve skill seçimi

Supervisor aynı controller'a bakım olayını gönderir; ikinci broker/model servisi açma. `ag-native-maintain` ile olayı sahiplen, etkin işi güvenli tamamla veya terminal kanıtını bekle, B hatasını düzelt, gerekli testleri çalıştır ve yetkili branch'e commit/push yap. Kaynak değiştiğinde workflow/profil/hook hash'lerini `finalize` ve gerçek native kabul ile yenile. Çözüm kanıtını kaydet; geçici hatada kontrollü yeniden dene. STOP'u, platform deny kararını veya değerlendirme sınırlarını bakım bahanesiyle kaldırma.

Kurulum/devam için `ag-native-bootstrap`, dispatcher için `ag-native-task`, bakım için `ag-native-maintain`, hipotez/çürütme için `ag-native-analysis`, protokol için `ag-native-protocol`, sentez için `ag-native-synthesis`, kod için `ag-native-develop`, bağımsız inceleme için `ag-native-audit`, ücretsiz veri için `ag-native-data` kullan. Yalnız görevle ilgili izinli içeriği al; ölçülmemiş alan için gerçek dışı bilgi üretme.
