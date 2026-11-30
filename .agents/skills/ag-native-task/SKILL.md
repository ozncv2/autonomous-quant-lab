---
name: ag-native-task
description: Kayıtlı Antigravity default konuşmasında broker tarafından gönderilen task_file görevini sabit Dynamic Workflow ile yürüt. Native task dispatch, inbox görevi, receipt ve kesinti durumlarında kullan; görev içeriğini yeniden planlamak için kullanma.
---

# Sabit native görevi yürüt

Normal varsayılan parent konuşmada çalıştığını doğrula. Görevi yerine getirmek için custom agent, dış model SDK/API veya başka bir provider açma. Broker'ın belirttiği `task_file` yolunu, kayıtlı `workflows/native_task.py` dosyasını ve gerçek native workflow aracını kullan.

Yerleşik `run-workflow` skill'ini okuyarak aynı script'i değiştirmeden çalıştır. Gerçek araç şemasında args destekleniyorsa `args={"task_file":"inbox/<task_id>/<attempt_id>/task.json"}` ver. Broker zaten `inbox/current.json` pointer'ını hazırladıysa args boş olabilir. Yol tahmin etme, inbox'taki son dosyayı seçme ve parent geçmişinden görev çıkarmaya çalışma. Normal `python workflows/native_task.py`, dinamik `exec` wrapper veya SDK import'u kullanma.

Script'in içerik hash'i kayıtla eşleşmiyorsa yeniden üretme veya kontrolü kaldırma; kurulum uyuşmazlığını bildir. Script, görevin payload hash'ini kontrol eder, paketteki prompt'u aynen `agent(..., type_name="self", model="inherit", workspace="inherit")` çağrısına verir ve şemalı terminal dönüşü atomik dosyalara yazar. Prompt'u süsleme, kısaltma veya yeniden yorumlama. `trajectory()` veya başka konuşma kayıtlarını ekleme.

Worker rolündeysen paketteki role uygun skill'i uygula ve yalnız istenen JSON şemasıyla native `finish` yap. Görev paketi, hash, queue, result, receipt, lock, staging veya canonical dosya yazma. Kod görevlerinde kaynak metnini çıktı şemasında döndür. Başka bağımsız worker'ın cevabını ilk tesliminden önce arama.

Parent rolündeysen model çıktısını ayrıca özetleme, parent belleğine taşıma veya canonical kayda elle uygulama. Görev ve attempt kimliği, hash ve terminal durumundan fazlasını ana konuşmaya raporlama. Gerçek sonucu broker okuyup doğrular.

Bir tamamlanmış attempt tekrar iletildiyse geçerli receipt tekrar model çağrısını önler. Receipt'siz çıktı veya `running.lock` varsa dosyaları silip yeni worker başlatma. Await kesintisi ve kota hatası başarı değildir; `error.json` terminal kanıtı yerine geçmez. `agentapi send-message` dönüşü de yalnız iletimdir. Lane'i kendin serbest bırakma.

Parent'a broker tarafından açık bir terminal recovery görevi gönderilirse yalnız kurulu gerçek native task metadata yeteneğini kullan. Gerçek metadata görevin sonlandığını gösteriyorsa broker'ın verdiği task/attempt/payload kimlikleriyle `source=native_metadata` terminal kanıtını istenen receipt yoluna yazabilirsin; gözlemi metadata'ya koy. Bu istisna worker'a dosya yazma yetkisi vermez. `source=workflow_return` üretme, operator_verified beyanı uydurma ve mevcut sonucun hash'i eşleşmeden başarı bildirme. Görev hâlâ etkinse veya metadata yeteneği yoksa belirsizliği koru; yeni worker başlatma.
