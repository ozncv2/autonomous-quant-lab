---
name: ag-native-maintain
description: Antigravity B supervisor'ın bakım olayını sahiplen, yalnız B kapsamındaki kurulum/runtime/kod hatasını düzelt, gerekli test ve commit/push sonrasında aynı sidecar ile araştırmaya dön. Arıza, hash uyuşmazlığı, güvenli güncelleme veya native kabul yenilemesinde kullan.
---

# B bakım olayını çöz

`AGENTS.md` ve `docs/14-antigravity-otonom-isletim.md` sözleşmesini uygula. Kullanıcı B'de devam eden hata düzeltme, gerekli test, commit ve `antigravity-native` branch'ine push yetkisi verdi. Rutin karar için yeniden genel izin isteme; çözümü başka sohbet veya yeni kullanıcı prompt'una bağlama.

## Olayı sahiplen

B'nin kendi venv interpreter'ını ve gerçek olay kimliğini kullan:

~~~text
python -E -s -B -m lab native --root <B-kökü> maintenance status
python -E -s -B -m lab native --root <B-kökü> maintenance claim <incident_id>
~~~

Yalnız `claim_acquired=true` sonucuyla değişiklik yap; sahiplenemediğin olaya çözüm raporu yazma veya yeni worker başlatma. Araştırma dispatch'ini bakım mekanizmasıyla güvenli boşalt. Etkin attempt'i veya terminali belirsiz worker'ı silme/yeniden başlatma. Lease/heartbeat eksikliği durma kanıtı değildir; gerçek terminal kanıtını veya geçerli receipt'i bekle. Kullanıcı STOP'unu bakım kilidi gibi kullanma veya otomatik kaldırma.

Aynı controller'a gelen mevcut claim devam hatırlatması yeni sahiplenme değildir. Olay kimliği, kayıtlı owner ve önceki gerçek claim'in sana ait olduğunu doğrula; önceki bakımın native durumunu uzlaştırıp aynı claim altında kalan işi tamamla. Etkin veya durumu belirsiz bakımın yanına ikinci worker açma. Supervisor en fazla üç kontrollü hatırlatma gönderir; süre dolması sahipliği kaldırmaz. Gerçekten tutulan `.native-start.lock` başlangıç ile bakımın çakışmasını önler; lock dosyasını silme.

İlgili hata, B status/doctor ve gerekli kaynak dosyalarını incele. Ham locked test verisini modele yükleme; gerekli ölçümü deterministik harness'e yaptır. Bağımsız worker cevaplarını birbirine taşıma; token/credential toplama veya yazdırma.

## B içinde düzelt ve doğrula

A clone/veri/state'i, `G:`, `NOTLAR.md`, User/Machine PATH ve `LAB_*` kapsam dışıdır. A worktree'sini temizleme/prune etme. B arşivi, venv, kayıt ve split'leri koru. Ücretli servis, dış model API'si, Claude/Codex CLI veya headless model servisi açma.

Kök nedeni gideren tamamlanmış değişikliği yap. Başarı için gate'i gevşetme, test/kanıt kontrolünü kapatma veya receipt'i olumlu doldurma. Gerekli anlamlı testleri çalıştır; aynı başarısız işlemi körlemesine yineleme. Kota/altyapı kesintisini strateji başarısızlığı saymadan kontrollü backoff kullan.

Sabit workflow/profil/hook değiştiyse güvenli bakım sırasında `native finalize` çalıştır; `workflows/native_start.py` dosyasını gerçek native Dynamic Workflow olarak koşturup kabulü yenile. Hash dosyası düzenlemek kabul değildir. İkinci sidecar/broker açma.

Kullanıcının değişikliklerini koru; yalnız kendi B düzeltmelerini stage et. Anlaşılır commit ve gerekli test kanıtıyla yetkili branch'e push yap. Remote ilerlemişse çalışmayı koruyarak uzlaştır; force-push/hard reset/dosya silme kullanma. Çatışmayı B kapsamında çöz ve gereken testi tekrarla.

## Kanıtla raporla ve devam et

Gerçek kanıtları B içinde JSON dosyasına yaz; ardından:

~~~text
python -E -s -B -m lab native --root <B-kökü> maintenance report <incident_id> --outcome resolved --evidence <kanıt.json>
~~~

`resolved` yalnız düzeltme ve gerekli kabul/doğrulama tamamlandığında kullanılır. Kanıta ilgili hata, değişiklik/commit, gerçek test sonucu, native kabul ve task/attempt kimliklerini koy; gerçekleşmemiş push/canlı çalışma için başarılı yazma. Kurulu CLI şemasında zorunlu alanları `--help` ve gerçek hata çıktısından doğrula; alan uydurma.

Geçici kota/taşıma/altyapı sorunu için aynı komutta `--outcome retryable` kullan; kayıt ve kontrollü yeniden deneme sürsün. `blocked` yalnız gerçek login, açık platform reddi veya B dışı yetki gereksinimidir; sıradan kod hatasını kullanıcıya devretme bahanesi değildir. Açık deny kararını değiştirme, credential arama veya sahte operatör kanıtıyla aşma.

Aynı supervisor'ın raporu gördüğünü ve uygun olduğunda araştırmaya döndüğünü status ile doğrula. STOP varsa duraklatmayı koru. Yoksa güncel heartbeat ve gerçek araştırma işiyle devamı gözle. Kısa raporda arıza, düzeltme, doğrulama ve gerçek durumu belirt; olağan işletimi kullanıcıya yapılacaklar listesi olarak bırakma.
