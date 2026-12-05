# Connecting to the Remote VM and Monitoring Progress from Another Computer

Last updated: 2026-12-03 · Branch: `main` (historical runtime branches: `antigravity-native` / `antigravity-native-fast-opus`)

This guide provides step-by-step instructions for connecting to the **Antigravity native System B** research server (`<vm-instance>`) running on Google Cloud from another computer (macOS, Windows, Linux, or browser-only) and monitoring research progress without disrupting the active system.

---

## 1. VM and Environment Summary

| Property | Value |
|---|---|
| VM name | `<vm-instance>` |
| GCP project | `YOUR_GCP_PROJECT_ID` |
| Zone | `us-central1-b` |
| Machine type / OS | `n2d-highmem-2` (2 vCPU, 16 GB RAM, 4 GB swap), Debian 13 (Trixie) |
| Linux user | `<vm-user>` |
| Persistent data disk | `hyblock-data` (170 GB, `autoDelete: false`) → `/mnt/hyblock-data` |
| Repository root on VM | `/mnt/hyblock-data/algoritmic_hyblock` |
| Python virtual environment | `/mnt/hyblock-data/algoritmic_hyblock/.venv/bin/python` |
| Data directories | `/mnt/hyblock-data/hyblock_data` (open), `/mnt/hyblock-data/hyblock_locked` (locked test) |
| Runtime / queue directory | `/mnt/hyblock-data/algoritmic_hyblock/.native-runtime/` |
| SSH access policy | External port 22 (`default-allow-ssh`) is **closed**; only **IAP TCP tunneling** (`allow-iap-ssh-hyblock`, `35.235.240.0/20`) is open |
| SSH authentication | GCP project metadata `ssh-keys` (OS Login disabled) |
| GitHub repository | `https://github.com/ozncv2/autonomous-quant-lab` (default public branch: `main`; historical runtime branches: `antigravity-native` / `antigravity-native-fast-opus`) |

### Which Method Should You Use?

| Goal | Recommended Method | Local Setup Required? |
|---|---|---|
| Read-only check of progress and discovered strategies (PC / phone) | **Method 1: GitHub** | No |
| Run commands on the VM without installing software locally | **Method 2: Google Cloud Console Browser SSH** | No |
| Live terminal inspection of status, queue, logs, and stop/resume control | **Method 3: Terminal SSH via `gcloud` (IAP)** | `gcloud` CLI |
| View live controller conversation, subagents, and sidecar in the desktop UI | **Method 4: Antigravity App (`Connect over SSH`)** | `gcloud` CLI + Antigravity App |

---

## 2. Method 1: Zero-Install Progress Tracking (GitHub)

As new research evidence is produced, the broker on the VM (`lab/native/publish.py`) automatically commits and pushes approximately **every 60 seconds** (`native: publish research evidence`) to the configured runtime branch (`antigravity-native` / `antigravity-native-fast-opus`; mirrored on `main` in the public repository). You can therefore monitor progress directly on GitHub without connecting to the VM:

1. Open the repository in a browser (or on mobile) and select the default **`main`** branch (or the active runtime branch **`antigravity-native`** / **`antigravity-native-fast-opus`**):
   `https://github.com/ozncv2/autonomous-quant-lab`
2. Inspect these files first:
   - **`STATUS.md`**: Last observation timestamp (UTC and Istanbul time), control service status, System B hypothesis and round counts, candidate status table (`qualified_historical`, `killed`, `rejected`, `audit_failed`, `gate_failed`), task queue summary, and recent decisions.
   - **`products/`**: `qualified_historical` strategy deliverable packages that passed train, validation, locked test, and independent audits (e.g., `products/H-0034/...`).
   - **`state/native_decisions.jsonl` and `state/native_rounds.jsonl`**: Recent agent decisions and round records.
   - **`state/events.jsonl`**: Harness runs, state transitions, and gate outcomes.
   - **Commits list**: The latest `native: publish research evidence` commit timestamp shows when the system last published fresh evidence.

To monitor read-only from a local clone on another machine:

```bash
git clone https://github.com/ozncv2/autonomous-quant-lab.git
cd autonomous-quant-lab
# To refresh progress (fast-forward only; do not push):
git pull --ff-only origin main
```

*(When tracking a live historical runtime branch such as `antigravity-native` or `antigravity-native-fast-opus`, clone with `--branch antigravity-native --single-branch` and refresh with `git pull --ff-only origin antigravity-native`.)*

> **Note:** `STATUS.md` on GitHub reflects the last published snapshot; to inspect the real-time heartbeat and logs of an actively running task, use one of the SSH methods below.

---

## 3. Method 2: Browser Access (Google Cloud Console SSH)

If you prefer not to install `gcloud` or Antigravity on another machine, connect directly via the browser:

1. Sign in to the [Google Cloud Console](https://console.cloud.google.com/) with an authorized Google account.
2. Select project **`YOUR_GCP_PROJECT_ID`** from the top project picker.
3. Open **Compute Engine → VM instances**.
4. Confirm that `<vm-instance>` shows a green **RUNNING** status and click **SSH** (Cloud Console establishes the connection over IAP automatically).
5. Once connected, navigate to the repository root:

```bash
cd /mnt/hyblock-data/algoritmic_hyblock
```

> **Important user note:** The Antigravity server, sidecar, and working directory on the VM are owned by Linux user **`<vm-user>`**. If Browser SSH opens under a different username, you will not directly see `~/.gemini/antigravity` logs; for full, consistent access, use `<vm-user>@<vm-instance>` via Method 3.

---

## 4. Method 3: Terminal SSH Connection (`gcloud` + IAP)

Direct internet access to port 22 (`default-allow-ssh`) is disabled on the VM. Direct `ssh` to an external IP will fail; always connect through an **IAP tunnel (`--tunnel-through-iap`)**.

### Step 1: Install the Google Cloud CLI (`gcloud`)

- **macOS (Homebrew):**
  ```bash
  brew install --cask gcloud-cli
  ```
- **Windows:** Install via the [Google Cloud CLI Windows installer](https://cloud.google.com/sdk/docs/install) and open a new PowerShell window.
- **Linux (Debian/Ubuntu):** Install `gcloud` via the official Google Cloud apt repository or tarball installer.

### Step 2: Sign In and Configure Defaults

```bash
gcloud auth login
gcloud config set project YOUR_GCP_PROJECT_ID
gcloud config set compute/zone us-central1-b
```

Verify the active account:

```bash
gcloud auth list --filter="status:ACTIVE" --format="value(account)"
```

### Step 3: Verify the VM Is Running

```bash
gcloud compute instances describe <vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --format="table(name,status,zone.basename())"
```

If the status is `TERMINATED` (e.g., stopped after maintenance), start the VM:

```bash
gcloud compute instances start <vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID
```

### Step 4: Connect via SSH Over IAP

**Always specify the username explicitly as `<vm-user>@`:**

```bash
gcloud compute ssh <vm-user>@<vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --tunnel-through-iap
```

- **First-connection key management:** If `~/.ssh/google_compute_engine` does not exist on the new machine, `gcloud` generates it automatically and registers the public key (`.pub`) in GCP project `ssh-keys` metadata. There is no need to copy private keys from an older computer.
- **Why `<vm-user>@` is mandatory:** If your local OS username on the new machine differs and you omit `<vm-user>@`, GCP provisions a brand-new Linux user on the VM that cannot access the live Antigravity Hub Server or sidecar records under `/home/<vm-user>/.gemini/antigravity`.

### Quick Single-Command Remote Status Check

Fetch a live summary without opening an interactive shell:

```bash
gcloud compute ssh <vm-user>@<vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --tunnel-through-iap \
  --command="head -n 45 /mnt/hyblock-data/algoritmic_hyblock/STATUS.md"
```

---

## 5. Method 4: Live Desktop Connection via Antigravity App (`Connect over SSH`)

On the VM, the Antigravity Hub Server (`~/.antigravity-hub-server/`, `--subclient_type hub --enable_sidecars --persistent_mode`) runs continuously in the background. Connecting from **Antigravity App (v2.33.0+)** on another computer lets you inspect:

- The active `/mnt/hyblock-data/algoritmic_hyblock` project,
- The single registered Gemini controller conversation and live subagent/workflow execution,
- Sidecar health and the VM terminal

directly from the desktop UI.

### Step 1: Initialize the SSH Key and `known_hosts`

First run `gcloud auth login` and the initial `gcloud compute ssh <vm-user>@<vm-instance> ... --tunnel-through-iap` command from **Method 3** at least once, log in, and exit with `exit`. This prepares `~/.ssh/google_compute_engine` and `~/.ssh/google_compute_known_hosts`.

### Step 2: Obtain the Exact `ProxyCommand` for Your Machine

Because `gcloud` and Python paths vary across operating systems, the most reliable method is to inspect `--dry-run`:

```bash
gcloud compute ssh <vm-user>@<vm-instance> \
  --zone=us-central1-b \
  --project=YOUR_GCP_PROJECT_ID \
  --tunnel-through-iap \
  --dry-run
```

This prints your machine's exact `-i`, `HostKeyAlias`, `UserKnownHostsFile`, and `ProxyCommand` values in a single line.

### Step 3: Add `<vm-instance>` to `~/.ssh/config`

- **macOS / Linux:** `~/.ssh/config` (permissions must be `chmod 600 ~/.ssh/config`)
- **Windows:** `C:\Users\<Username>\.ssh\config`

Example entry (copy `ProxyCommand` verbatim from the Step 2 `--dry-run` output):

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
    ProxyCommand <ProxyCommand value from Step 2 --dry-run output>
    ProxyUseFdpass no
```

For example, on macOS/Linux when `gcloud` is installed via Homebrew or standard paths, `ProxyCommand` looks like the following (using the **full absolute path** from `--dry-run` is strongly recommended, since GUI apps may not load custom shell `PATH` entries):

```sshconfig
    ProxyCommand /opt/homebrew/bin/python3 -S /path/to/google-cloud-sdk/lib/gcloud.py compute start-iap-tunnel <vm-instance> %p --listen-on-stdin --project=YOUR_GCP_PROJECT_ID --zone=us-central1-b --verbosity=warning
```

Verify the OpenSSH configuration from your terminal:

```bash
ssh <vm-instance> hostname
```

If it returns `<vm-instance>`, your OpenSSH configuration is ready.

> **Windows note:** OpenSSH `ssh.exe` must be on `PATH` for Antigravity App. If an interactive host-key fingerprint or passphrase prompt fails to surface inside the App, run `ssh <vm-instance> hostname` once in PowerShell first.

### Step 4: Connect from Antigravity App

1. Open **Antigravity App** on the remote computer.
2. Open the command palette (`Cmd + Shift + P` on macOS, `Ctrl + Shift + P` on Windows/Linux) and run **Connect to SSH Host…** (or select **Create New Project → SSH Host…** from the left sidebar).
3. Select **`<vm-instance>`** from the **SSH Config** list and click **Connect**.
4. In the new **`(SSH: <vm-instance>)`** window (after approving Google OAuth sign-in if prompted), you can directly view the project folder (`/mnt/hyblock-data/algoritmic_hyblock`) and the live controller conversation.

### Critical Warnings (Antigravity SSH Window)

- **Simply close the window when finished:** Closing the window or putting your laptop to sleep does **not** stop the Antigravity server, sidecar, or research broker on the VM; research continues running in the background.
- **Do NOT click `Stop SSH Server…`:** That command terminates the Antigravity Hub Server, sidecar, and active agents on the VM.
- **Do NOT launch `native_start.py` in a new chat:** The controller is already registered and active on the VM. For monitoring, view the existing conversation or run read-only terminal commands.

> **Antigravity Remote Control (web interface) note:** The Remote Control feature providing web/mobile access via `antigravity.google.com` is not enabled by default on this VM. The supported access methods for this deployment are GitHub, Cloud Console SSH, `gcloud` Terminal SSH, and Antigravity App (`Connect over SSH`).

---

## 6. Monitoring Commands Inside the VM

After connecting to the VM over SSH, change to the repository root:

```bash
cd /mnt/hyblock-data/algoritmic_hyblock
```

All commands below are **strictly read-only** and do not interfere with active research.

### 6.1. Concise Status Summary (`STATUS.md`)

```bash
cat STATUS.md
```

The header shows the control service state (e.g., `Durum: KONTROL SERVİSİ ÇALIŞIYOR` — "Status: CONTROL SERVICE RUNNING"), last observation timestamp, System B hypothesis/round counts, candidate status table (`qualified_historical`, `killed`, `rejected`, etc.), and recent decisions.

### 6.2. Live Service, Heartbeat, Queue, and Maintenance Summary (`lab native status`)

For full JSON output:

```bash
./.venv/bin/python -E -s -B -m lab native status
```

For a compact one-glance summary of key fields:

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

On a healthy running system, expect:
- `running: True` and `stopped: False`
- `heartbeat_age_s`: a few seconds (typically `< 30`)
- `active_lanes`: the currently running task (e.g., `developer-neon`, `analysis-carbon`, `audit-neon`)
- `maintenance: idle None` (any state other than `idle` indicates an active maintenance incident)

### 6.3. Recent Queued Tasks (SQLite — Read-Only)

Inspect recent job timestamps and states without acquiring a write lock on the active broker's SQLite database (`mode=ro`):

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

### 6.4. Recent Decisions, Events, Deliverables, and Git History

```bash
# Last 10 native decisions
tail -n 10 state/native_decisions.jsonl | ./.venv/bin/python -E -s -B -c '
import sys, json
for line in sys.stdin:
    r = json.loads(line)
    print(r.get("ts"), r.get("hypothesis_id") or "-",
          r.get("decision") or r.get("action") or r.get("status") or "-")
'

# Last 10 system events (backtests, gates, state transitions)
tail -n 10 state/events.jsonl

# Packaged strategies passing all gates (qualified_historical)
ls -la products/

# Recently published commits
git log --oneline -15
```

### 6.5. Diagnostics, Maintenance, Processes, Resource Usage, and Logs

```bash
# Setup and maintenance health
./.venv/bin/python -E -s -B -m lab native doctor
./.venv/bin/python -E -s -B -m lab native maintenance status
./.venv/bin/python -E -s -B -m lab native preflight --strict

# Broker and Antigravity Hub processes
ps -ef | grep -E "native_broker|language_server" | grep -v grep

# RAM, swap, and disk usage (especially / and /mnt/hyblock-data)
free -h && df -h / /mnt/hyblock-data

# Live sidecar log (press Ctrl+C to exit)
tail -f ~/.gemini/antigravity/sidecar_data/hyblock-native-*/logs/sidecar.log

# Antigravity Hub Server log
tail -n 50 ~/.antigravity-hub-server/data/ls-*.log
```

---

## 7. Safe Intervention and Git Synchronization Rules

### Stopping and Resuming Research

```bash
cd /mnt/hyblock-data/algoritmic_hyblock
# Halts new task dispatch (does not forcibly kill an in-flight job):
./.venv/bin/python -E -s -B -m lab native stop

# Resumes from the saved state:
./.venv/bin/python -E -s -B -m lab native resume
```

### Rule for Pushing to the Repository from Another Computer (Very Important)

For safety, the automatic publishing layer on the VM (`lab/native/publish.py`) **never auto-merges or force-pushes** when the remote runtime branch (e.g., `origin/antigravity-native` or `origin/antigravity-native-fast-opus`) moves ahead of its local `HEAD`; instead, it defers publishing (`Remote branch needs explicit reconciliation`).

Accordingly:
1. If you are only monitoring from another machine, never push to the repository; use only `git pull --ff-only origin main` (or `git pull --ff-only origin <runtime-branch>` on the live runtime branch).
2. If you push a new commit (such as a documentation update) to the active runtime branch (`antigravity-native` / `antigravity-native-fast-opus`) from another machine, immediately SSH into the VM repository root and perform a fast-forward sync:
   ```bash
   cd /mnt/hyblock-data/algoritmic_hyblock
   git fetch origin antigravity-native
   git merge --ff-only origin/antigravity-native
   ```
3. Changes strictly under `docs/` do **not** alter `source_hash`, so the broker continues uninterrupted. However, modifying `lab/`, `config/*.toml`, `workflows/`, `scripts/native_*`, `.agents/`, or `AGENTS.md` changes `source_hash`, requiring the maintenance and `finalize` flow documented in [14-antigravity-otonom-isletim.md](14-antigravity-otonom-isletim.md).

---

## 8. Common Issues

| Symptom | Cause | Resolution |
|---|---|---|
| `Connection timed out` / port 22 unreachable | Attempting direct `ssh` to an external IP; `default-allow-ssh` is closed | Use `--tunnel-through-iap` or the IAP `ProxyCommand`. |
| Connected, but `~/.gemini/antigravity` is empty or permission denied | Connected under a different local OS username from the new computer | Connect explicitly as `<vm-user>@<vm-instance>` (`User <vm-user>`). |
| `consider installing NumPy` warning during `gcloud` IAP tunnel | Local Python environment lacks `numpy` | Harmless performance warning; does not block the connection. |
| IAP tunnel fails to establish altogether | Account/IAM permissions or VM powered off | Run `gcloud compute ssh <vm-user>@<vm-instance> --zone=us-central1-b --project=YOUR_GCP_PROJECT_ID --troubleshoot --tunnel-through-iap`. |
| Antigravity App reports `AUTH_FAILED` or `HOSTKEY_REJECTED` | `known_hosts` or SSH key has not been verified yet | Run `ssh <vm-instance> hostname` in the terminal first to verify, then reconnect in the App. |
| `service_verified_running: False` or very high `heartbeat_age_s` | Sidecar or broker stopped or awaiting maintenance | Inspect `lab native maintenance status` and `sidecar.log`; follow Section 6 of [14-antigravity-otonom-isletim.md](14-antigravity-otonom-isletim.md) if needed. |
| `WAITING_QUOTA > 0` | Model quota temporarily reached | Not an error; the broker resumes automatically once backoff expires. |
