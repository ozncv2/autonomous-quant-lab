# Final Steps on an Installed System B

> **Current path:** For the default `execution_mode=controller`, follow [autonomous operation with a single controller](14-antigravity-otonom-isletim.md) and the root `ANTIGRAVITY_START.md`. The six separate App projects/conversations, fixed model-effort receipts, and per-project isolation steps in this document describe the legacy `lanes` architecture and do not apply to controller setup. The research, data, STOP, and System A/B independence requirements remain unchanged.

This page applies to an installation whose `.venv`, physical System B data copies, and offline preflight are already complete. `native_setup_required` is not a Python or data installation error; live App conversations and permission acceptance are pending. Do not delete existing data, checkpoints, or the queue. Do not touch System A or the `G:` drive, and never write `LAB_*` to Windows User/Machine environment scopes.

## 1. Prepare the Existing Installation for Completion

Update the `antigravity-native` branch while preserving local changes. Run the following from the actual System B working directory using its own venv:

```powershell
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" finalize
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" doctor
```

`finalize` does not recopy the archive. It refreshes required lane files, runs offline preflight, and prepares **the same System B sidecar identity** with `supervise`. `.native-runtime/startup/acceptance-plan.json` lists lane paths, actual remaining items, and uncompleted receipt templates; null/false fields are not evidence. If the App configuration directory differs from default, pass `finalize --config-home <actual-dir>`. To refresh only lane files, use `refresh-workspaces`. Never force an update by deleting an active or unresolved attempt.

If `run_command` fails to spawn with the malformed `\\H:\...` CWD, do not repeat the same failing call; use the explicit-`Cwd` workflow tool actually exposed by the session with the real path `H:\algoritmic_hyblock_antigravity`. To repair the App project, inspect `Settings > Projects > Folders` in the live UI, attach the correct local folder, and open a new standard **Local** conversation. If the UI does not show a Local selector, use a standard conversation operating directly against the project folders. Never fabricate CLI flags, deep links, or internal JSON schemas. [Projects](https://antigravity.google/docs/projects/)

If needed, inspect the active surface using `scripts/native_context.py --root "H:\algoritmic_hyblock_antigravity" --surface workflow`, choosing `terminal|workflow|sidecar` to match the surface actually used. Its output reports CWD and presence/absence of native env vars; it neither tests API connectivity nor repairs a project. Never collect or print token values.

## 2. Verify One Lane Works End-to-End First

Open one suitable lane — for example, the `analysis-carbon` folder — in a separate App project. Use a standard Carbon High conversation; never attach the canonical System B clone or another lane as an extra workspace. Configure project permissions specifically for that lane without altering System A's global settings.

Using benign canary files, confirm that reading an authorized test file succeeds while canonical, locked, peer, and other-system access are blocked via both file tools **and the terminal**. Never probe access on `G:`. Because the Windows sandbox may leave `H:` folders outside the user profile readable, enabling the sandbox toggle alone is not acceptance. Approve the fixed workflow files as exact scripts, and test locally that arbitrary terminal/tool access is denied by project deny rules. [Permissions](https://antigravity.google/docs/permissions/) · [Windows Sandbox limits](https://antigravity.google/docs/sandbox/)

If the first lane passes acceptance, verify the remaining five individually in the same manner. If it fails, do not repeat the same broken setup six times; report the exact access vector that could not be blocked. The model/effort, `register-lane`, `native_smoke.py`, and `verify-isolation` procedures for all six lanes are detailed in [sections 2–3 of the full startup guide](11-antigravity-baslatma.md). `operator_verified` is strictly for real human or native UI observation; model self-report is not proof. [Model selection](https://antigravity.google/docs/models/) · [Fixed workflow approval](https://antigravity.google/docs/dynamic-workflows/)

## 3. Observe the Single Sidecar Transition from Acceptance to Research

Confirm that the System B sidecar activates inside the App. While waiting on native acceptance, the supervisor tracks setup state only and **dispatches no model tasks before strict preflight passes**. Once all six lanes pass acceptance, the same supervisor automatically transitions to the research broker. Never launch a second broker, and never clear a STOP record automatically.

```powershell
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" preflight --strict
& "H:\algoritmic_hyblock_antigravity\.venv\Scripts\python.exe" -E -s -B -m lab native --root "H:\algoritmic_hyblock_antigravity" status
```

The setup heartbeat lives in `.native-runtime/startup/status.json`, while the research heartbeat lives in `.native-runtime/service.json`. Neither `sidecar_configured=true` nor `supervisor_running_observed=true` implies `running_observed=true`. The research heartbeat, broker lock, and live process PID/start identity must all match. The final report must state `local_ready`, `native_ready`, `sidecar_configured`, `supervisor_running_observed`, and `running_observed` separately. An exit code of 2 from doctor/preflight indicates incomplete readiness and does not by itself mean the Python installation is broken. A successful `finalize` while real acceptance is pending returns exit code 0 with `state=finalization_prepared` and never misrepresents missing acceptance as ready.

Transport uses only `agentapi send-message` to a registered conversation. The documented `projectId` requirement applies to creating a new conversation; this system never calls `new-conversation` and never auto-creates projects. Forwarding of native LS/CSRF variables to sidecars is not guaranteed by official documentation. Completion of the send command does not imply task completion; the broker waits for a real task receipt. [Sidecars contract](https://antigravity.google/docs/sidecars)

These steps depend on the App's live project, model, and permission capabilities. Never paper over a missing platform capability with fabricated receipts, custom agents, or external model CLIs/APIs. Preserve the local installation and report only the verified blocker.
