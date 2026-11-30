# Kurulu B sisteminde son adımlar

> **Güncel yol:** Varsayılan `execution_mode=controller` için [tek controller ile otonom işletim](14-antigravity-otonom-isletim.md) ve kökteki `ANTIGRAVITY_START.md` uygulanır. Bu belgedeki altı ayrı App projesi/konuşma, sabit model-efor receipt'i ve proje izolasyonu adımları eski `lanes` mimarisini anlatır; controller kurulumunda uygulanmaz. Araştırma, veri, STOP ve A/B bağımsızlığı şartları korunur.

Bu sayfa `.venv`, fiziksel B veri kopyaları ve offline preflight'ı tamamlanmış kurulum içindir. `native_setup_required` bir Python/veri kurulum hatası değildir; App konuşmaları ve gerçek izin kabulü beklenir. Mevcut veriyi, checkpoint'leri veya kuyruğu silme. A sistemine ve `G:` sürücüsüne dokunma; Windows User/Machine ortamına `LAB_*` yazma.

## 1. Mevcut kurulumu tamamlamaya hazırla

`antigravity-native` branch'ini yerel değişiklikleri koruyarak güncelle. Doğru B çalışma dizininde kendi venv'iyle çalıştır:

```powershell
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" finalize
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" doctor
```

`finalize` arşivi yeniden kopyalamaz. Gerekli lane dosyalarını yeniler, offline preflight yapar ve **aynı B sidecar kimliğini** `supervise` ile hazırlar. `.native-runtime/startup/acceptance-plan.json` lane yollarını, gerçek eksikleri ve tamamlanmamış receipt şablonlarını içerir; null/false alanlar kanıt değildir. App konfigürasyon dizini farklıysa `finalize --config-home <gerçek-dizin>` kullan. Yalnız lane dosyalarını yenilemek için `refresh-workspaces` vardır. Etkin veya unresolved attempt'i silerek güncellemeyi zorlamazsın.

`run_command` bozuk `\\H:\...` CWD'siyle başlamıyorsa aynı hatayı tekrarlama; oturumun gerçekten sunduğu açık `Cwd` destekli workflow aracını doğru `H:\algoritmic_hyblock_antigravity` yoluyla kullan. App projesini düzeltmek için gerçek arayüzde `Settings > Projects > Folders` kaydını kontrol edip doğru yerel klasörü bağla ve yeni normal **Local** konuşma aç. Arayüz Local seçicisi göstermiyorsa proje klasörlerinde doğrudan çalışan normal konuşmayı kullan. CLI bayrağı, deep-link veya iç JSON şeması uydurma. [Projeler](https://antigravity.google/docs/projects/)

Gerekirse `scripts/native_context.py --root "H:\algoritmic_hyblock_antigravity" --surface workflow` ile kullanılan yüzeyi teşhis et. `terminal|workflow|sidecar` değerini gerçeğe göre seç. Çıktı CWD ve native env değişkenlerinin var/yok gözlemidir; API bağlantısı veya proje onarımı değildir. Token değerlerini toplama veya yazdırma.

## 2. Önce tek lane'in gerçekten çalışabildiğini doğrula

Uygun bir lane'i, örneğin `analysis-carbon` klasörünü, ayrı App projesinde aç. Normal Carbon High konuşması kullan; canonical B clone'unu veya başka lane'i ek workspace yapma. Proje izinlerini bu lane'e göre ayarla; A'nın global ayarlarını değiştirme.

İzinli kontrol dosyasının okunabildiğini, canonical/locked/peer/diğer sistem erişiminin dosya aracı **ve terminal** üzerinden engellendiğini zararsız kontrol dosyalarıyla doğrula. `G:` üzerinde erişim denemesi yapma. Windows sandbox'ı kullanıcı profili dışındaki `H:` klasörlerini okunabilir bırakabilir; yalnız sandbox seçeneğini açmak kabul değildir. Sabit workflow dosyalarını tam script olarak onayla; arbitrary terminal/araç erişiminin proje deny kurallarıyla engellendiğini yerelde test et. [İzinler](https://antigravity.google/docs/permissions/) · [Windows sandbox sınırı](https://antigravity.google/docs/sandbox/)

İlk lane kabulü geçerse diğer beşini aynı şekilde ayrı ayrı doğrula. Geçmezse aynı kurulumu altı kez tekrarlama; başarısız erişim türünü raporla. Altı lane'in model/efor, `register-lane`, `native_smoke.py` ve `verify-isolation` adımları [ayrıntılı kılavuzun 2–3. bölümlerindedir](11-antigravity-baslatma.md). `operator_verified` yalnız gerçek insan veya native UI gözlemi içindir; model beyanı kanıt değildir. [Model seçimi](https://antigravity.google/docs/models/) · [Sabit workflow onayı](https://antigravity.google/docs/dynamic-workflows/)

## 3. Tek sidecar'ın kabulden araştırmaya geçişini gözle

App'te B sidecar'ının etkinleştiğini doğrula. Supervisor native kabul beklerken yalnız kurulum durumunu izler; **strict preflight geçmeden model görevi göndermez**. Altı lane kabulü tamamlanınca aynı supervisor otomatik olarak araştırma broker'ına geçer. İkinci broker başlatma, STOP kaydını kendiliğinden kaldırma.

```powershell
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" preflight --strict
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" status
```

Kurulum heartbeat'i `.native-runtime/startup/status.json` içinde, araştırma heartbeat'i `.native-runtime/service.json` içindedir. `sidecar_configured=true` veya `supervisor_running_observed=true`, `running_observed=true` demek değildir. Araştırma heartbeat'i, broker lock'u ve canlı süreç PID/başlangıç kimliği aynı olmalıdır. Son rapor `local_ready`, `native_ready`, `sidecar_configured`, `supervisor_running_observed` ve `running_observed` değerlerini ayrı vermelidir. Doctor/preflight'ın exit 2 sonucu hazır olmadığını bildirir; tek başına Python kurulumunun bozuk olduğu anlamına gelmez. Başarılı `finalize`, gerçek kabul beklerken exit 0 ve `state=finalization_prepared` döndürür; eksik kabulü hazır göstermez.

Taşıma yalnız kayıtlı konuşmaya `agentapi send-message` kullanır. Belgede `projectId` şartı yeni konuşma açmak içindir; bu sistem `new-conversation` çağırmaz ve otomatik proje oluşturmaz. Native LS/CSRF değişkenlerinin sidecar'a aktarımı resmi belgede garanti edilmez. Gönderim komutunun dönmesi görevin bittiği anlamına gelmez; gerçek task receipt'i beklenir. [Sidecar sözleşmesi](https://antigravity.google/docs/sidecars)

Bu adımlar App'in gerçek proje, model ve izin yeteneklerine bağlıdır. Eksik platform yeteneğini sahte receipt, custom agent veya dış model CLI/API ile kapatma. Yerel kurulumu koruyup yalnız kanıtlanmış engeli bildir.
