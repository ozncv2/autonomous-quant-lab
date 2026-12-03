---
name: ag-native-task
description: Tek kayıtlı Antigravity Gemini controller konuşmasına broker tarafından gönderilen task_file görevini sabit Dynamic Workflow ve sınırlı custom worker ile yürüt. Native dispatch, inbox, receipt veya terminal recovery işinde kullan; görevi parent geçmişinden yeniden planlama.
---

# Sabit native görevi yürüt

Kayıtlı normal Gemini controller'da çalış. Broker'ın gerçek `task_file` yolunu ve kayıtlı `workflows/native_task.py` dosyasını kullan. Controller modunda altı lane ayrı App konuşmaları değildir; bir aktif araştırma işi vardır. Dış model API/SDK, Claude/Codex CLI, headless wrapper veya `define_subagent` kullanma.

Yerleşik `run-workflow` skill'ini oku ve script'i değiştirmeden native Dynamic Workflow olarak çalıştır. Broker'ın verdiği `args` nesnesini **tamamını aynen koruyarak** geçir: tek görevde `lane`, `task_file`, `control_file`; paralel çift batch görevinde `batch_file`, `control_file` alanlarını düşürme, yeniden adlandırma veya kendi varsayılanınla doldurma. Açık CWD canonical B kökü olsun; lane spool dizinine geçme. `task_file` lane spool'una göreli, `control_file` canonical B köküne göreli controller kayıt yoludur; gerçek çözümlemeyi sabit script yapar. Controller görevinde yalnız `task_file` göndermek veya args'ı boş bırakmak geçerli alternatif değildir. Pointer fallback'ini yalnız script/broker açıkça eski lanes modu için sağlamışsa kullan. Son inbox dosyasını seçme, görevi tahmin etme, script'i normal Python veya dinamik `exec` wrapper ile çalıştırma.

Script hash'i ve görev kimlikleri uyuşmuyorsa script'i yeniden üretme veya korumayı kaldırma; `ag-native-maintain` uygula. Script task paketini doğrular, rol skill içeriğini taşıyan prompt'u kayıtlı custom profile verir. Araştırma `hyblock-research-worker`, web keşfi `hyblock-data-worker` ile `model="inherit"` kullanır. Rol adı model/efor kanıtı değildir.

Worker rolündeysen yalnız verilen kanıt ve talimattan çalış; istenen şemayla native `finish` yap. Dosya/terminal/başka ajan erişimi isteme. Data worker yalnız izinli web araçlarıyla kaynak doğrular ve bildirimli kaynak tanımı döndürür; Python adaptörü çalıştırmaz. Developer kaynak metnini çıktı alanında verir. Task, hash, queue, result, receipt, lock, staging veya canonical dosya yazma.

Parent rolündeysen cevabı ayrıca özetleme, konuşma belleğine taşıma veya canonical kayda elle uygulama. Yalnız task/attempt kimliği, hash ve terminal durumunu bildir; gerçek içeriği sabit workflow/broker işler. `trajectory()`, parent geçmişi, transcript veya bağımsız worker cevaplarını çocuğa ekleme.

Geçerli receipt'i olan attempt tekrar iletilirse ikinci model çağrısı yapma. Receipt'siz çıktı, `running.lock` veya belirsiz terminalde dosya silip yeniden başlatma. Kota/timeout/await kesintisi ve `error.json` terminal kanıtı değildir. `agentapi send-message` yalnız iletimdir; slotu kendin serbest bırakma.

Broker açık recovery işi gönderirse gerçek native task metadata yeteneğini kullan. Gerçek terminal kanıtını ilgili task/attempt/payload kimliğiyle desteklenen komut üzerinden kaydet. `source=workflow_return` veya `operator_verified` uydurma. Metadata yoksa belirsizliği koru; aynı attempt'te worker'ları çakıştırmadan bakımda toparla.

Bakım mesajında `ag-native-maintain` uygula. STOP yeni dispatch'i durdurur; etkin işi bitti saydırmaz. Bir görevin başarısı veya başarısızlığı kampanyayı bitirmez.
