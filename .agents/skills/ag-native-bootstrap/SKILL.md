---
name: ag-native-bootstrap
description: Antigravity B sistemini mevcut kurulumdan tek Gemini controller, sabit native başlangıç workflow'u, custom worker ve tek App sidecar ile başlat veya kesintiden toparla. Kullanıcı başlat, kurulumu tamamla, devam et dediğinde ya da native kabul eksik olduğunda kullan.
---

# Native B sistemini başlat

`AGENTS.md` ve `docs/14-antigravity-otonom-isletim.md` dosyalarını oku. Kullanıcının başlatma/B bakım yetkisini uygula; rutin işlem için yeniden genel izin isteme. Varsayılan controller modunda altı App projesi, altı model/efor receipt'i veya Conversations API kurulumu yapma; eski `docs/10`, `docs/11`, `docs/13` adımlarını taşıma.

## Gerçek durumu belirle

Bağımlılıksız `scripts/native_doctor.py` dosyasını doğrulanmış Python ile `-E -S -B` çalıştır. Ortam hazırsa kendi `.venv` Python'uyla `lab native doctor` ve `status` al. `STATUS.md` içindeki A geçmişini B'nin canlı üretimi, eski `EKSIKLER.md` maddelerini yeni kurulum engeli sayma.

Terminal `\\H:\...` CWD'si yüzünden başlamıyorsa tekrarlama. Gerçek şeması açık CWD sunan `run_workflow` ile `H:\algoritmic_hyblock_antigravity` kullan; başlamayan sürecin içindeki `cd` çözmez. Geçerli UNC/uzun yol öneklerini körlemesine dönüştürme. Yerleşik `run-workflow` skill'ini ve gözlenen araç şemasını izle; parametre/API uydurma.

`G:` üzerinde interpreter veya dosya arama. İzinli mutlak Python/Git yolunu veya B başlatıcısının süreç PATH ayıklamasını kullan. User/Machine PATH ve `LAB_*` ayarlarını değiştirme. Kalıcı veri değişkeni/registry engelini temiz sayma veya global ayarı silme. Kaynak/alias/temp/cache sınırını koru, A'nın G worktree'sini inceleme/prune etme.

## Kurulumu koru ve hazırla

`local_ready=true` ise setup, venv veya arşiv kopyasını tekrarlama. Gerçek eksiklikte `scripts/native_setup.py` veya platform başlatıcısıyla gerçek kaynak/B hedeflerini ver. Windows `H:` varsayılanını POSIX'te göreli klasöre dönüştürme. Fiziksel kopya/checkpoint'leri koru; hardlink/symlink veya A ile sürekli eşitleme yapma.

Hazır B kökünde kendi venv interpreter'ıyla çalıştır:

~~~text
python -E -s -B -m lab native --root <gerçek-B-kökü> finalize
~~~

`finalize` arşivi kopyalamadan B dosyalarını, workspace hook'larını ve aynı tek App sidecar'ını hazırlar. Altı spool mantıksal rol girdilerini taşır; App projesi değildir. Aktif/belirsiz attempt yenilemeyi engellerse lock/receipt silme; `ag-native-maintain` ile güvenli bakıma geç. Kabul planının null/false alanlarını elle olumlu doldurma.

## Controller'ı gerçek native workflow ile bağla

Mevcut normal Gemini konuşmasında `workflows/native_start.py` dosyasını native Dynamic Workflow olarak değiştirmeden çalıştır. Kayıtlı controller varsa aynı konuşmayı kullan. Açık CWD gerçek B kökü; args `{"root":"<gerçek-B-kökü>"}` olsun. Script'i normal Python, dinamik `exec` wrapper veya SDK ile çalıştırma.

Başka konuşmada hook'un sınırlı başlangıç erişimini genel bakım yetkisi sayma. Yalnız izin verilen yönerge/başlangıç dosyalarını oku; kayıtlı gerçek araç gözlemi varsa güncel `native_start.py` içeriğini aynı gözlenmiş argüman yapısıyla geçir. Şema veya `bootstrap-tool.json` gözlemi üretme, hook'u devre dışı bırakma, controller kaydını elle değiştirme. Bu geçişin her App sürümünde veya gözlem olmadan çalışacağını vaat etme; olağan yol kayıtlı konuşmadan sürmektir.

Sabit script gerçek `CONVERSATION_ID` ile controller kaydını oluşturur; kayıtlı iki custom profili gerçek native çağrıyla sınar ve `finish` sonuçlarını kabul akışına verir. Hook/model gözlemi ve kaynak hash'lerini gerçek kaynaktan kaydetsin. Script'in yerine receipt yazma, hash/efor doğrulaması uydurma. Workflow'daki eksik API bağlantı değişkenleri bu globali ortadan kaldırmaz; token arama/kopyalama yapma.

Araştırma `hyblock-research-worker`, web keşfi `hyblock-data-worker` profilini kullanır. Keyfi profil veya `define_subagent` üretme. Araştırma profiline dosya/terminal/MCP/başka ajan aracı açma; data profilinde yalnız desteklenen web araçları bulunur. Eksik native yeteneği bakım olayı olarak çöz; sahte kabul verme.

Çocuklar `model="inherit"` kullanır. Tercih en güçlü erişilebilir Gemini/Neon Extra'dır; yalnız gerçek native yetenekle seç. Gözlenen modeli kaydet, görülmeyen eforu unreported bırak. Lane adını model kanıtı sayma, altı UI doğrulaması isteme. Açık platform deny kararını aşma.

## Canlı araştırmayı doğrula

`preflight --strict`, `doctor` ve `status` ile kabulü kontrol et. Tek supervisor kabulden sonra aynı broker akışına geçer; ikinci broker başlatma. Sidecar'ın config dizininden başlaması normaldir; interpreter/repo yolu mutlak olmalıdır. App'in verdiği `agentapi` kayıtlı controller'a mesaj taşır; iletim başarısı işin bittiği anlamına gelmez.

Güncel araştırma heartbeat'i, broker kimliği ve ilk gerçek task/attempt sonucunu gözle. Setup heartbeat'i/config/offline testler canlı araştırma kanıtı değildir. İlk işten sonra kampanyayı kapatma; başarısız hipotezde yeni aday, başarılı paketten sonra yeni araştırma gelir.

Hata varsa `ag-native-maintain` ile sahiplen, B içinde düzelt, gerekli testi çalıştır, commit/push et ve aynı kurulumdan devam et. Teknik hata listesini kullanıcıya devrederek bitirme. Gerçek login, açık erişim reddi veya B dışı yetki gerekiyorsa yalnız somut engeli bildir. App/host kapalı veya kota doluysa kesintisiz model çalışması iddia etme.

STOP'u otomatik kaldırma. Kullanıcı devam dediyse gerçek durumu kontrol ederek `resume` kullan. Lease/timeout terminal kanıtı değildir; geçerli receipt'i olan işi modele tekrar yaptırma.
