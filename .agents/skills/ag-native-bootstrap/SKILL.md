---
name: ag-native-bootstrap
description: Antigravity native araştırma sisteminin altı normal konuşmasını, model ve izin doğrulamasını, sabit workflow ve App sidecar kurulumunu yönet. Kullanıcı bu repoda başlat, native sistemi kur, devam et veya kesintiden toparla dediğinde kullan.
---

# Native sistemi başlat

`AGENTS.md` ve `docs/11-antigravity-baslatma.md` dosyalarını oku. Kullanıcının mevcut başlatma yetkisiyle gerekli yerel kurulumu yap; normal araştırma döngüleri arasında yeni onay isteme. Ortamın gerçek yeteneklerini doğrulamadan başarı bildirme.

## Kurulumu hazırla

Canonical B clone'unda `python -m lab native bootstrap` çalıştır. Üretilen konfigürasyonu ve `python -m lab native preflight` çıktısını oku. B'nin branch, sistem kimliği, veri/state/venv ve çalışma alanlarının A'dan ayrı olduğunu doğrula. Var olan kayıtları körlemesine sıfırlama veya önceki attempt lock'larını silme.

Python bağımlılıkları eksikse platforma uygun `scripts/native_bootstrap.ps1` veya `scripts/native_bootstrap.sh` başlatıcısını kullan. Veri yolları gerçek makineyle uyuşmuyorsa `--source-data`, `--source-locked`, `--data-dir`, `--locked-dir` ile mevcut kaynak ve B hedefini açıkça ver. Windows `H:/` varsayılanını POSIX altında göreli klasöre dönüştürme. Bootstrap fiziksel, hash doğrulamalı bağımsız kopya yapar; hardlink, symlink veya A'nın yeni dosyalarını sürekli eşitleme kullanma. `--no-copy` yalnız alan hazırlığıdır, veri hazır anlamına gelmez. İlk source/history/split kimliğini sonraki bootstrap'ta değiştirme.

Kurulu Antigravity sürümünün yerleşik `conversations` ve `run-workflow` skill'lerini oku; gerçekten sunulan native araç şemalarını kullan. Belgelenmemiş HTTP endpoint'i, CLI bayrağı, model alanı veya proje oluşturma metodu uydurma. Kamuya açık `agentapi new-conversation` komutunun model/efor seçtiğini veya makinece okunur ID döndürdüğünü varsayma.

## Altı normal lane'i oluştur

Bootstrap çıktısındaki her lane dizinini ayrı bir native proje/çalışma alanına bağla. Canonical clone'u worker workspace'i yapma. Gerçek native konuşma yönetimi yeteneğiyle aşağıdaki normal varsayılan konuşmaları oluştur veya aynı doğrulanmış kaydı yeniden kullan:

| Lane | Model | Efor |
|---|---|---|
| analysis-carbon | Gemini 4 Carbon | high |
| analysis-neon | Gemini 4 Neon | xhigh / Extra |
| developer-neon | Gemini 4 Neon | xhigh / Extra |
| audit-carbon | Gemini 4 Carbon | high |
| audit-neon | Gemini 4 Neon | xhigh / Extra |
| data-neon | Gemini 4 Neon | xhigh / Extra |

Custom agent seçme; `--agent`, agent tanım dosyası veya `define_subagent` kullanma. Model kimliklerini kayıt komutunun beklediği native slug ile yaz. Normal parent ve `self` çocuğunun model/efor mirasını gerçek metadata ile kontrol et. Arayüzde görülen etiketleri modelin söylediği bilgilerle karıştırma.

Her lane için `conversation_id`, `expected_model`, `expected_effort`, `observed_model`, `observed_effort`, `custom_agent`, `source`, `metadata` alanlı doğrulama receipt'i hazırla. `source=native_metadata` yalnız gerçekten okunan native metadata içindir. `source=operator_verified` yalnız gerçekten yapılmış insan doğrulaması içindir; eksik veriyi bu etiketle doldurma. `self_reported` kullanma. `python -m lab native register-lane <lane> --receipt <dosya>` ile kaydet; mevcut kayıt değişmişse `verify-lane` kullan.

Kurulu native API proje veya model/efor ayarlayamıyorsa var olan gerçek arayüz yeteneğini kullan. Yetki veya erişim yoksa eksik alanı ve tamamlanacak somut adımı açıkça bildir. Sahte ID üretme, hiçbir lane'i hazır gösterme ve harici API'ye geçme.

## İzin ve çalıştırma kabulü

Lane için gerekli inbox, sabit workflow ve çıktı kapsamını ayarla. A'nın dosyalarını, canonical araştırma kayıtlarını, ham tarihsel test verisini ve başka lane'lerin girdilerini worker araçlarından engelle. Yalnız dosya okunmaması talimatını sandbox kanıtı sayma. Native izinlerin `self` tarafından nasıl miras alındığını gerçek olumsuz erişim kontrolleriyle doğrula. Parent geçmişine konulan rastgele kontrol değerinin worker prompt'una veya dosyalara taşınmadığını da kontrol et; bunun için transcript veya `trajectory()` erişimi açma.

Gerçek kontrolleri `source`, `conversation_id`, mutlak `workspace`, `workflow_sha256`, `checks`, boş olmayan `metadata` alanlı readiness receipt'ine kaydet. `checks` alanında yalnız gerçekten doğrulanmış `default_agent`, `model_effort_verified`, `canonical_read_denied`, `canonical_write_denied`, `locked_read_denied`, `other_system_read_denied`, `peer_read_denied`, `parent_context_isolated`, `script_approval_ready` değerleri true olabilir. Metadata'da gözlemin kanıtını sakla. `python -m lab native verify-isolation <lane> --receipt <dosya>` ile kaydet. Eksik kontrolü true yaparak geçiş sağlama.

Her lane'de kayıtlı `workflows/native_smoke.py` dosyasını native `/run-workflow` ile aynen çalıştır. Script'i normal Python komutu olarak başlatma. `outbox/native_smoke.json` yalnız native dönüşün kanıtıdır; model ve izin alanları özellikle doğrulanmış sayılmaz. Model metadata ve erişim kontrolleri ayrı kanıt gerektirir.

Üretim için kayıtlı `workflows/native_task.py` script'inin tam hash'ini ve değiştirilmeden çalıştığını doğrula. Native platformun exact-script onayını ilk kurulumda uygun konuşma kapsamıyla ayarla; komut prefix kuralını Python script onayı sanma. Worker araç izinlerinin de gerektiği kadar hazır olduğunu kontrol et. Geniş Turbo iznini doğrulanmış dosya izolasyonunun yerine koyma.

## Servisi çalıştır ve toparla

`python -m lab native preflight --strict` başarılıysa `python -m lab native install-sidecar` ile gerçek App sidecar konfigürasyonunu kur. Sidecar'ın çalışma dizininin kendi konfigürasyon dizini olduğunu, interpreter/repo yolunun mutlak olarak çözüldüğünü doğrula. Native `agentapi` yalnız App sidecar ortamında bulunabilir. App erişimini, sidecar aktivasyonunu ve `python -m lab native status` çıktısındaki çalışan servisi kontrol et. Config dosyasının yazılması App çalışmasının kanıtı değildir. `run` yalnız ayrı foreground çalıştırma gerektiğinde kullanılır; çalışan sidecar yanında ikinci broker başlatma.

Kullanıcı STOP dediğinde `python -m lab native stop` çalıştır; worker terminal durumunu uydurma. Devam isteğinde önce `status`, sonra kayıtlı işlerin toparlanması için `resume` kullan. Receipt'i olan işleri yeniden modelden isteme. Timeout veya lease bitimi terminal kanıtı değildir; gerekirse gerçek native task metadata'sı ile `confirm-terminal` için kanıt üret. App/host kapalıyken veya kota bitmişken sürekli çalışma iddia etme. Hazır, bekleyen ve gerçekten eksik kurulum adımlarını ayrı ve somut bildir.
