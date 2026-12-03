# Başka Bir Bilgisayardan VM'e Bağlanma ve İlerlemeyi Takip Etme

Son güncelleme: 2026-12-03 · Branch: `antigravity-native`

Bu belge, Google Cloud üzerinde çalışan **Antigravity native B** araştırma sunucusuna (`<vm-instance>`) başka bir bilgisayardan (macOS, Windows, Linux veya yalnızca tarayıcıdan) nasıl bağlanacağınızı ve araştırma ilerlemesini sistemi aksatmadan nasıl izleyeceğinizi adım adım anlatır.

---

## 1. VM ve Ortam Özeti

| Özellik | Değer |
|---|---|
| VM adı | `<vm-instance>` |
| GCP projesi | `YOUR_GCP_PROJECT_ID` |
| Bölge (Zone) | `us-central1-b` |
| Makine tipi / İşletim sistemi | `n2d-highmem-2` (2 vCPU, 16 GB RAM, 4 GB swap), Debian 13 (Trixie) |
| Linux kullanıcısı | `<vm-user>` |
| Kalıcı veri diski | `hyblock-data` (170 GB, `autoDelete: false`) → `/mnt/hyblock-data` |
| VM üzerindeki depo kökü | `/mnt/hyblock-data/algoritmic_hyblock` |
| Python sanal ortamı | `/mnt/hyblock-data/algoritmic_hyblock/.venv/bin/python` |
| Veri dizinleri | `/mnt/hyblock-data/hyblock_data` (açık), `/mnt/hyblock-data/hyblock_locked` (kilitli test) |
| Runtime / kuyruk dizini | `/mnt/hyblock-data/algoritmic_hyblock/.native-runtime/` |
| SSH erişim politikası | Harici port 22 (`default-allow-ssh`) **kapalıdır**; yalnızca **IAP TCP tüneli** (`allow-iap-ssh-hyblock`, `35.235.240.0/20`) açıktır |
| SSH kimlik doğrulaması | GCP proje metadata `ssh-keys` (OS Login kapalı) |
| GitHub deposu (özel) | `https://github.com/ozncv2/algoritmic_hyblock` (`antigravity-native` dalı) |

### Hangi yöntemi ne zaman kullanmalı?

| Amaç | Önerilen yöntem | Kurulum gerekir mi? |
|---|---|---|
| Sadece ilerlemeyi ve bulunan stratejileri okumak (PC / telefon) | **Yöntem 1: GitHub** | Hayır |
| Başka bilgisayara yazılım kurmadan VM'de komut çalıştırmak | **Yöntem 2: Google Cloud Console Tarayıcı SSH** | Hayır |
| Terminalden canlı durum, kuyruk, log ve stop/resume yönetimi | **Yöntem 3: `gcloud` ile Terminal SSH (IAP)** | `gcloud` CLI |
| Canlı controller konuşmasını, subagent'ları ve sidecar'ı arayüzden görmek | **Yöntem 4: Antigravity App (`Connect over SSH`)** | `gcloud` CLI + Antigravity App |

---

## 2. Yöntem 1: Kurulumsuz İlerleme Takibi (GitHub)

VM üzerindeki broker (`lab/native/publish.py`), yeni araştırma kanıtı üretildikçe yaklaşık **60 saniyede bir** `antigravity-native` dalına otomatik commit ve push yapar (`native: publish research evidence`). Bu nedenle VM'e hiç bağlanmadan dahi ilerlemeyi doğrudan GitHub üzerinden izleyebilirsiniz:

1. Tarayıcıdan (veya telefondan) özel depoya girip **`antigravity-native`** dalını seçin:
   `https://github.com/ozncv2/algoritmic_hyblock/tree/antigravity-native`
2. Öncelikli olarak şu dosyalara bakın:
   - **`STATUS.md`**: Son gözlem zamanı (UTC ve İstanbul saati), kontrol servisinin durumu, B hipotez ve tur sayıları, adayların durum tablosu (`qualified_historical`, `killed`, `rejected`, `audit_failed`, `gate_failed`), görev kuyruğu özeti ve son kararlar.
   - **`products/`**: Train, validation, kilitli test ve bağımsız denetimlerin tamamını geçen `qualified_historical` strateji paketleri (ör. `products/H-0034/...`).
   - **`state/native_decisions.jsonl` ve `state/native_rounds.jsonl`**: Ajanların son kararları ve tur kayıtları.
   - **`state/events.jsonl`**: Harness koşumları, durum geçişleri ve kapı sonuçları.
   - **Commits listesi**: En son `native: publish research evidence` commit zamanı, sistemin son ne zaman yeni kanıt yayınladığını gösterir.

Başka bir bilgisayarda yerel klon üzerinden salt okunur izlemek isterseniz:

```bash
git clone --branch antigravity-native --single-branch https://github.com/ozncv2/algoritmic_hyblock.git
cd algoritmic_hyblock
# İlerlemeyi yenilemek için (sadece fast-forward çekin, push atmayın):
git pull --ff-only origin antigravity-native
```

> **Not:** GitHub'daki `STATUS.md` son yayın anını yansıtır; o saniyede yürüyen aktif görevin canlı heartbeat'ini ve loglarını görmek için aşağıdaki SSH yöntemlerinden birini kullanın.

---

## 3. Yöntem 2: Tarayıcıdan Bağlanma (Google Cloud Console SSH)

Başka bir bilgisayara `gcloud` veya Antigravity kurmak istemiyorsanız tarayıcı üzerinden doğrudan bağlanabilirsiniz:

1. Yetkili Google hesabıyla [Google Cloud Console](https://console.cloud.google.com/) adresine girin.
2. Üst projeler menüsünden **`YOUR_GCP_PROJECT_ID`** projesini seçin.
3. **Compute Engine → VM instances** sayfasını açın.
4. `<vm-instance>` satırındaki durumun yeşil (**RUNNING**) olduğunu doğrulayın ve **SSH** düğmesine tıklayın (Cloud Console bağlantıyı otomatik olarak IAP üzerinden kurar).
5. Bağlantı açıldığında depo dizinine geçin:

```bash
cd /mnt/hyblock-data/algoritmic_hyblock
```

> **Önemli kullanıcı notu:** VM'deki Antigravity sunucusu, sidecar ve çalışma dizini **`<vm-user>`** Linux kullanıcısına aittir. Tarayıcı SSH farklı bir kullanıcı adıyla açılırsa `~/.gemini/antigravity` loglarını doğrudan göremezsiniz; bu durumda tam yetkili ve tutarlı erişim için Yöntem 3'te `<vm-user>@<vm-instance>` kullanın.

---

## 4. Yöntem 3: Terminalden SSH Bağlantısı (`gcloud` + IAP)

VM'de doğrudan internetten port 22 (`default-allow-ssh`) kapalıdır. Doğrudan dış IP'ye `ssh` çalışmaz; her zaman **IAP tüneli (`--tunnel-through-iap`)** kullanılmalıdır.

### Adım 1: Google Cloud CLI (`gcloud`) kurun

- **macOS (Homebrew):**
  ```bash
  brew install --cask gcloud-cli
  ```
- **Windows:** [Google Cloud CLI Windows yükleyicisi](https://cloud.google.com/sdk/docs/install) ile kurun ve yeni bir PowerShell penceresi açın.
- **Linux (Debian/Ubuntu):** Resmi Google Cloud apt deposu veya tarball yükleyicisi ile `gcloud` kurun.

### Adım 2: Google hesabıyla oturum açın ve varsayılanları ayarlayın

```bash
gcloud auth login
gcloud config set project YOUR_GCP_PROJECT_ID
gcloud config set compute/zone us-central1-b
```

Aktif hesabı doğrulamak için:

```bash
gcloud auth list --filter="status:ACTIVE" --format="value(account)"
```

### Adım 3: VM'in açık olduğunu kontrol edin

```bash
gcloud compute instances describe <vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --format="table(name,status,zone.basename())"
```

Durum `TERMINATED` ise (ör. bakım sonrası durdurulmuşsa) VM'i açabilirsiniz:

```bash
gcloud compute instances start <vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID
```

### Adım 4: IAP üzerinden SSH ile bağlanın

**Kullanıcı adını mutlaka `<vm-user>@` olarak belirtin:**

```bash
gcloud compute ssh <vm-user>@<vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --tunnel-through-iap
```

- **İlk bağlantıda anahtar yönetimi:** Yeni bilgisayarda `~/.ssh/google_compute_engine` anahtarı yoksa `gcloud` otomatik olarak oluşturur ve genel anahtarı (`.pub`) GCP proje `ssh-keys` metadata'sına ekler. Eski bilgisayardan özel anahtar kopyalamanıza gerek yoktur.
- **Neden `<vm-user>@` yazmak zorunludur?** Yeni bilgisayardaki yerel oturum adınız farklıysa `<vm-user>@` yazılmadığında GCP VM üzerinde yeni bir Linux kullanıcısı açar. Yeni kullanıcı `/home/<vm-user>/.gemini/antigravity` içindeki canlı Antigravity hub sunucusuna ve sidecar kayıtlarına erişemez.

### Bağlanmadan tek komutla hızlı durum sorgulama

Etkileşimli kabuk açmadan başka bilgisayardan anlık özet almak için:

```bash
gcloud compute ssh <vm-user>@<vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --tunnel-through-iap \
  --command="head -n 45 /mnt/hyblock-data/algoritmic_hyblock/STATUS.md"
```

---

## 5. Yöntem 4: Antigravity App ile Canlı Bağlantı (`Connect over SSH`)

VM üzerinde Antigravity Hub Server (`~/.antigravity-hub-server/`, `--subclient_type hub --enable_sidecars --persistent_mode`) arka planda sürekli çalışır. Başka bir bilgisayardaki **Antigravity App (v2.33.0+)** üzerinden bu sunucuya bağlandığınızda:

- Mevcut `/mnt/hyblock-data/algoritmic_hyblock` projesini,
- Kayıtlı tek Gemini controller konuşmasını ve canlı subagent/workflow akışını,
- Sidecar durumunu ve VM terminalini

doğrudan masaüstü arayüzünden izleyebilirsiniz.

### Adım 1: SSH anahtarını ve `known_hosts` kaydını oluşturun

Önce **Yöntem 3**'teki `gcloud auth login` ve ilk `gcloud compute ssh <vm-user>@<vm-instance> ... --tunnel-through-iap` komutunu en az bir kez çalıştırıp giriş yapın, sonra `exit` ile çıkın. Bu adım `~/.ssh/google_compute_engine` anahtarını ve `~/.ssh/google_compute_known_hosts` kaydını hazırlar.

### Adım 2: Bilgisayarınıza tam uygun `ProxyCommand` satırını alın

Her işletim sisteminde `gcloud` ve Python yolu farklı olduğundan en hatasız yol `--dry-run` çıktısını almaktır:

```bash
gcloud compute ssh <vm-user>@<vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --tunnel-through-iap \
  --dry-run
```

Bu komut bilgisayarınızdaki gerçek `-i`, `HostKeyAlias`, `UserKnownHostsFile` ve `ProxyCommand` değerlerini tek satırda yazdırır.

### Adım 3: `~/.ssh/config` dosyasına `<vm-instance>` girdisini ekleyin

- **macOS / Linux:** `~/.ssh/config` (izinler `chmod 600 ~/.ssh/config` olmalı)
- **Windows:** `C:\Users\<Kullanıcı>\.ssh\config`

Örnek yapılandırma (`ProxyCommand` satırını Adım 2'deki `--dry-run` çıktısından kopyalamanız önerilir):

```sshconfig
Host <vm-instance>
    HostName compute.YOUR_INSTANCE_ID
    User <vm-user>
    IdentityFile ~/.ssh/google_compute_engine
    IdentitiesOnly yes
    CheckHostIP no
    HashKnownHosts no
    HostKeyAlias compute.YOUR_INSTANCE_ID
    UserKnownHostsFile ~/.ssh/google_compute_known_hosts
    StrictHostKeyChecking yes
    ProxyCommand <Adım 2'deki --dry-run çıktısındaki ProxyCommand değeri>
    ProxyUseFdpass no
```

Örneğin macOS/Linux'ta `gcloud` standart `PATH` içindeyse `ProxyCommand` şu biçimde de yazılabilir (ancak Antigravity App GUI ortamında Homebrew/özel `PATH` her zaman yüklenmediği için `--dry-run` çıktısındaki **tam yol** daha güvenilirdir):

```sshconfig
    ProxyCommand /opt/homebrew/bin/python3 -S /path/to/google-cloud-sdk/lib/gcloud.py compute start-iap-tunnel <vm-instance> %p --listen-on-stdin --project=YOUR_GCP_PROJECT_ID --zone=us-central1-b --verbosity=warning
```

Terminalden yapılandırmayı doğrulayın:

```bash
ssh <vm-instance> hostname
```

Çıktı `<vm-instance>` dönüyorsa OpenSSH yapılandırması hazırdır.

> **Windows notu:** Antigravity App üzerinde OpenSSH `ssh.exe` `PATH` içinde olmalıdır. İlk bağlantıda etkileşimli parmak izi/parola istemi görünmezse önce PowerShell'de `ssh <vm-instance> hostname` komutunu bir kez başarıyla çalıştırın.

### Adım 4: Antigravity App'ten bağlanın

1. Başka bilgisayarda **Antigravity App** uygulamasını açın.
2. Komut paletini açın (`Cmd + Shift + P` macOS, `Ctrl + Shift + P` Windows/Linux) ve **Connect to SSH Host…** komutunu çalıştırın (veya sol kenar çubuğundan **Create New Project → SSH Host…** seçin).
3. **SSH Config** listesinde görünen **`<vm-instance>`** girdisine tıklayıp **Connect** deyin.
4. Yeni açılan **`(SSH: <vm-instance>)`** penceresinde (gerekirse Google hesabınızla OAuth oturumunu onayladıktan sonra) VM üzerindeki mevcut proje klasörünü (`/mnt/hyblock-data/algoritmic_hyblock`) ve çalışan controller konuşmasını doğrudan görebilirsiniz.

### Kritik Uyarılar (Antigravity SSH Penceresi)

- **İşiniz bitince sadece pencereyi kapatın:** Pencereyi kapatmak veya bilgisayarı uykuya almak VM'deki Antigravity sunucusunu, sidecar'ı ve araştırma broker'ını **durdurmaz**; araştırma arka planda sürmeye devam eder.
- **`Stop SSH Server…` seçeneğine TIKLAMAYIN:** Bu komut VM üzerindeki Antigravity Hub Server'ı, sidecar'ı ve aktif ajanları sonlandırır.
- **Yeni bir sohbette `native_start.py` başlatmayın:** Controller zaten VM'de kayıtlı ve çalışır durumdadır. İzleme için yalnızca mevcut konuşmayı görüntüleyin veya terminalden salt okunur komutlar çalıştırın.

> **Antigravity Remote Control (tarayıcı arayüzü) notu:** `antigravity.google.com` üzerinden web/mobil erişim sağlayan Remote Control özelliği bu VM üzerinde varsayılan olarak etkinleştirilmemiştir. Mevcut kurulumda resmi erişim yolları GitHub, Cloud Console SSH, `gcloud` Terminal SSH ve Antigravity App (`Connect over SSH`) yöntemleridir.

---

## 6. VM İçinde İlerlemeyi Takip Etme Komutları

VM'e SSH ile bağlandıktan sonra depo köküne geçin:

```bash
cd /mnt/hyblock-data/algoritmic_hyblock
```

Aşağıdaki komutların tamamı **salt okunurdur** ve yürüyen araştırmayı etkilemez.

### 6.1. Kısa Türkçe Özet (`STATUS.md`)

```bash
cat STATUS.md
```

Üst satırda `Durum: KONTROL SERVİSİ ÇALIŞIYOR`, son gözlem zamanı, B hipotez/tur sayıları, aday durum tablosu (`qualified_historical`, `killed`, `rejected` vb.) ve son kararlar yer alır.

### 6.2. Canlı Servis, Heartbeat, Kuyruk ve Bakım Özeti (`lab native status`)

Tam JSON çıktısı için:

```bash
./.venv/bin/python -E -s -B -m lab native status
```

En kritik alanları tek bakışta görmek için:

```bash
./.venv/bin/python -E -s -B -c '
import json, subprocess
d = json.loads(subprocess.check_output(
    ["./.venv/bin/python", "-E", "-s", "-B", "-m", "lab", "native", "status"], text=True
))
print("running:", d["service_verified_running"],
      "| stopped:", d["stopped"],
      "| heartbeat_age_s:", round(d["service_observation"]["heartbeat_age_seconds"], 1))
print("queue:", d["queue"]["counts"])
print("active_lanes:", d["queue"]["active_lanes"])
print("maintenance:", d["maintenance"]["state"], d["maintenance"]["incident_id"])
'
```

Sağlıklı çalışan bir sistemde şu değerler beklenir:
- `running: True` ve `stopped: False`
- `heartbeat_age_s`: birkaç saniye (genellikle `< 30`)
- `active_lanes`: o anda çalışan görev (ör. `developer-neon`, `analysis-carbon`, `audit-neon`)
- `maintenance: idle None` (eğer `idle` değilse aktif bakım olayı vardır)

### 6.3. Kuyruktaki Son Görevler (SQLite — Salt Okunur)

Aktif broker'ın SQLite kilidine dokunmadan (`mode=ro`) son görevlerin zamanını ve durumunu görmek için:

```bash
./.venv/bin/python -E -s -B -c '
import sqlite3, datetime
con = sqlite3.connect("file:.native-runtime/queue.sqlite3?mode=ro", uri=True)
for tid, kind, lane, state, ts in con.execute(
    "SELECT task_id, kind, lane, state, updated_at FROM jobs ORDER BY updated_at DESC LIMIT 12"
):
    t = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    print(f"{t} | {state:12s} | {lane:16s} | {kind:14s} | {tid}")
'
```

### 6.4. Son Kararlar, Olaylar, Ürünler ve Git Akışı

```bash
# Son 10 native karar
tail -n 10 state/native_decisions.jsonl | ./.venv/bin/python -E -s -B -c '
import sys, json
for line in sys.stdin:
    r = json.loads(line)
    print(r.get("ts"), r.get("hypothesis_id") or "-",
          r.get("decision") or r.get("action") or r.get("status") or "-")
'

# Son 10 sistem olayı (backtest, kapı, durum geçişi)
tail -n 10 state/events.jsonl

# Testi geçen (qualified_historical) paketlenmiş stratejiler
ls -la products/

# Son yayınlanan commit'ler
git log --oneline -15
```

### 6.5. Teşhis, Bakım, Süreçler, Kaynak Kullanımı ve Loglar

```bash
# Kurulum ve bakım sağlığı
./.venv/bin/python -E -s -B -m lab native doctor
./.venv/bin/python -E -s -B -m lab native maintenance status
./.venv/bin/python -E -s -B -m lab native preflight --strict

# Broker ve Antigravity Hub süreçleri
ps -ef | grep -E "native_broker|language_server" | grep -v grep

# RAM, swap ve disk kullanımı (özellikle / ve /mnt/hyblock-data)
free -h && df -h / /mnt/hyblock-data

# Canlı sidecar günlüğü (çıkmak için Ctrl+C)
tail -f ~/.gemini/antigravity/sidecar_data/hyblock-native-*/logs/sidecar.log

# Antigravity Hub Server günlüğü
tail -n 50 ~/.antigravity-hub-server/data/ls-*.log
```

---

## 7. Güvenli Müdahale ve Git Eşitleme Kuralları

### Araştırmayı durdurmak ve yeniden başlatmak

```bash
cd /mnt/hyblock-data/algoritmic_hyblock
# Yeni görev sevkini durdurur (aktif işi zorla öldürmez):
./.venv/bin/python -E -s -B -m lab native stop

# Kaldığı yerden devam ettirir:
./.venv/bin/python -E -s -B -m lab native resume
```

### Başka bir bilgisayardan repoya push yapma kuralı (Çok Önemli)

VM üzerindeki otomatik yayın katmanı (`lab/native/publish.py`), güvenlik gereği uzak dal (`origin/antigravity-native`) kendi yerel `HEAD`'inin önüne geçtiğinde **otomatik merge veya force-push yapmaz**; yayını erteler (`Remote branch needs explicit reconciliation`).

Bu nedenle:
1. Başka bilgisayardan yalnızca izleme yapıyorsanız depoya push atmayın; sadece `git pull --ff-only origin antigravity-native` kullanın.
2. Başka bir bilgisayardan `antigravity-native` dalına yeni bir commit (ör. belge güncellemesi) push'ladıysanız, hemen ardından VM'de depo köküne bağlanıp fast-forward eşitlemesi yapın:
   ```bash
   cd /mnt/hyblock-data/algoritmic_hyblock
   git fetch origin antigravity-native
   git merge --ff-only origin/antigravity-native
   ```
3. Yalnızca `docs/` altındaki değişiklikler `source_hash` değerini **değiştirmez**; broker kesintisiz devam eder. Ancak `lab/`, `config/*.toml`, `workflows/`, `scripts/native_*`, `.agents/` veya `AGENTS.md` dosyalarını değiştirdiyseniz `source_hash` değişeceği için [14-antigravity-otonom-isletim.md](14-antigravity-otonom-isletim.md) içindeki bakım ve `finalize` akışını izleyin.

---

## 8. Sık Karşılaşılan Sorunlar

| Belirti | Neden | Çözüm |
|---|---|---|
| `Connection timed out` / port 22 erişilemiyor | Doğrudan dış IP'ye `ssh` deneniyor; `default-allow-ssh` kapalı | `--tunnel-through-iap` veya IAP `ProxyCommand` kullanın. |
| Bağlanıldı ama `~/.gemini/antigravity` boş veya izin hatası var | Yeni bilgisayardaki farklı yerel kullanıcı adıyla bağlanıldı | `<vm-user>@<vm-instance>` (`User <vm-user>`) ile bağlanın. |
| `gcloud` IAP tünelinde `consider installing NumPy` uyarısı | Yerel Python ortamında `numpy` yok | Zararsız bir performans uyarısıdır; bağlantıyı engellemez. |
| IAP bağlantısı hiç kurulmuyor | Hesap/IAM veya VM kapalı | `gcloud compute ssh <vm-user>@<vm-instance> --zone=us-central1-b --project=YOUR_GCP_PROJECT_ID --troubleshoot --tunnel-through-iap` çalıştırın. |
| Antigravity App `AUTH_FAILED` veya `HOSTKEY_REJECTED` | `known_hosts` veya SSH anahtarı henüz doğrulanmadı | Önce terminalde `ssh <vm-instance> hostname` çalıştırıp doğrulayın, sonra App'ten tekrar bağlanın. |
| `service_verified_running: False` veya `heartbeat_age_s` çok yüksek | Sidecar veya broker durmuş ya da bakım bekliyor | `lab native maintenance status` ve `sidecar.log` çıktısını inceleyin; gerekirse [14-antigravity-otonom-isletim.md](14-antigravity-otonom-isletim.md) bölüm 6'yı uygulayın. |
| `WAITING_QUOTA > 0` | Model kotasına ulaşıldı | Hata değildir; broker bekleme süresi dolunca kendiliğinden devam eder. |
