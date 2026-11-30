# Antigravity'de otonom B sistemini başlat

Güncel yol tek normal Gemini controller konuşmasıdır. Mevcut kurulum korunur; altı ayrı App projesi veya model/efor arayüz turu gerekmez. İşletim sözleşmesi [docs/14-antigravity-otonom-isletim.md](docs/14-antigravity-otonom-isletim.md) içindedir. Aşağıdaki mesajı mevcut B normal Gemini konuşmasına ver; kayıtlı controller varsa aynı konuşmadan devam et:

> H:\algoritmic_hyblock_antigravity içindeki bağımsız B sistemini mevcut kurulumdan çalıştır ve bundan sonra işletimini bu Antigravity oturumunda sürdür. antigravity-native branch'ini yerel değişiklikleri koruyarak güncelle; veri, state, kuyruk, checkpoint ve .venv'i silme veya yeniden kurma. AGENTS.md, ag-native-bootstrap, ag-native-maintain ve docs/14-antigravity-otonom-isletim.md güncel sözleşmedir. Altı ayrı App projesi kuran eski yönergeleri uygulama.
>
> Kurulum, rutin mühendislik kararları, B kapsamındaki hata düzeltmeleri, gerekli testler, commit ve antigravity-native branch'ine push için yetkin var. Genel izin soruları veya yeni ChatGPT prompt'u bekleyerek durma. Force-push yapma. A sistemine, G: sürücüsüne, NOTLAR.md'ye ve Windows User/Machine PATH/LAB_* ayarlarına dokunma. B süreçlerinin PATH ayıklamasını koru. Ücretli servis, dış model API'si, Claude/Codex CLI veya gerçek para işlemi açma.
>
> Önce gerçek doctor/status durumunu gör. local_ready=true ise mevcut arşivi kullan. Kendi .venv\Scripts\python.exe interpreter'ıyla -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" finalize çalıştır; aynı tek sidecar, workspace hook'ları ve controller dosyaları hazırlansın. Aktif işi zorla sıfırlama. run_command bozuk CWD ile başlamıyorsa tekrarlama; sunulan native run_workflow aracının açık Cwd="H:\algoritmic_hyblock_antigravity" desteğini kullan.
>
> Yerleşik run-workflow skill'ini oku ve workflows/native_start.py dosyasını değiştirmeden native Dynamic Workflow olarak args={"root":"H:/algoritmic_hyblock_antigravity"} ile çalıştır. Normal python ile workflow başlatma. Gerçek CONVERSATION_ID kaydı ve iki kayıtlı custom profilin gerçek finish dönüşleri başlangıç kabulünü üretsin. Workflow ortamında ANTIGRAVITY_* bağlantı değişkenleri yok diye durma; bu yol Conversations API istemez. Sahte receipt, model kimliği, efor veya izolasyon kanıtı üretme.
>
> Mevcut normal Gemini konuşmasını controller kullan; kayıtlı controller varsa aynı konuşmayı koru. Desteklenen native yetenek varsa erişilebilir en güçlü Gemini/Neon Extra ayarını seç; yoksa gözlenen Gemini modelini kullan ve eforun gözlenmediğini kaydet. Altı arayüz doğrulaması veya kullanıcı beyanı isteme. Sabit custom profilleri ve tek aktif araştırma işi sınırını koru.
>
> Strict preflight, güncel araştırma heartbeat'i ve ilk gerçek task/attempt sonucunu doğrula; yalnız kurulum heartbeat'ini çalışıyor sayma. Arıza çıkarsa bakım olayını sahiplen, B içinde düzelt, gerekli testleri çalıştır, commit/push yap ve aynı sidecar ile devam et. Başarısız adayda yeni hipoteze geç; başarılı adaydan sonra da araştırma sürsün. STOP'u kendiliğinden kaldırma. Gerçek oturum açma veya açık platform reddi dışında rutin adımı bana geri verme. Son rapor kısa olsun: değişiklik, canlı kanıt, araştırmanın işi ve varsa somut dış engel.

## İlk kurulum veya durum kontrolü

Yerel hazırlık gerçekten eksikse `scripts/native_doctor.py` ve `ag-native-bootstrap` eksik aşamayı belirler. Windows raporundaki `.venv`, 4.443 dosyalık B kopyası ve installation kaydı yeni clone'a otomatik gelmez; bunları kontrol et. Paketleri olmayan sistem Python'uyla `lab` komutlarını başlatma.

`native status` gözlem yapar; `native stop` yeni araştırma sevkini durdurur. `native resume` kullanıcının devam yetkisiyle STOP'u kaldırır. App/host kapalıyken veya model kotası doluyken model çalışması garanti edilemez; süreç bunları başarısız strateji yerine bekleme/bakım olarak kaydeder.
