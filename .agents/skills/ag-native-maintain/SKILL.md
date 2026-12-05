---
name: ag-native-maintain
description: Claim a maintenance incident from the Antigravity System B supervisor, fix only the System B setup/runtime/code fault, run required tests, commit/push, and return to research with the same sidecar. Use for failures, hash mismatches, safe updates, or native acceptance refreshes.
---

# Resolve a System B Maintenance Incident

Follow `AGENTS.md` and `docs/14-antigravity-otonom-isletim.md`. The user has granted ongoing authority to fix faults, run required tests, commit, and push to `antigravity-native` within System B. Do not request general permission for routine decisions, and do not defer resolution to another chat or new user prompt.

## Claim the Incident

Use System B's own `.venv` interpreter and the real incident ID:

~~~text
python -E -s -B -m lab native --root <B-root> maintenance status
python -E -s -B -m lab native --root <B-root> maintenance claim <incident_id>
~~~

Make changes only when `claim_acquired=true`; never file a resolution report or launch new workers for an unclaimed incident. Drain research dispatch safely through the maintenance mechanism. Never delete or restart an active attempt or a worker with indeterminate terminal state. Missing lease heartbeats are not proof of termination; wait for genuine terminal proof or a valid receipt. Never repurpose user `STOP` as a maintenance lock or remove `STOP` automatically.

A continuation reminder sent to the same controller for an existing claim is not a new claim. Verify that the incident ID, recorded owner, and prior active claim belong to you; reconcile the prior maintenance run's native state and complete the remaining work under that same claim. Never spawn a second worker alongside an active or indeterminate maintenance worker. The supervisor sends at most three controlled reminders; elapsed time does not revoke ownership. An actively held `.native-start.lock` prevents startup/maintenance collisions; never delete the lock file.

Inspect the error, System B `status`/`doctor`, and relevant source files. Never load raw locked test data into a model; let the deterministic harness run measurements. Never leak independent worker responses to peers, and never harvest or print tokens/credentials.

## Fix and Verify Within System B

System A clone/data/state, `G:`, `NOTLAR.md`, User/Machine `PATH`, and `LAB_*` are out of scope. Never clean or prune System A's worktree. Preserve System B's archive, `.venv`, records, and splits. Never enable paid services, external model APIs, Claude/Codex CLIs, or headless model services.

Deliver a complete root-cause fix. Never relax gates, disable test/evidence checks, or fabricate passing receipts to force success. Run meaningful required tests; never blindly repeat the same failing action. Handle quota or infrastructure interruptions with controlled backoff rather than counting them as strategy failures.

If pinned workflows, profiles, or hooks changed, run `native finalize` during safe maintenance and re-run `workflows/native_start.py` as a real native Dynamic Workflow to renew acceptance. Editing hash files by hand is not valid acceptance. Never launch a second sidecar or broker.

Preserve any user changes and stage only your System B fixes. Commit clearly and push to the authorized branch with real test evidence. If the remote has advanced, reconcile while preserving work; never use force-push, hard reset, or file deletion. Resolve conflicts within System B and re-run required tests.

## Report With Evidence and Resume

Write real evidence to a JSON file inside System B, then run:

~~~text
python -E -s -B -m lab native --root <B-root> maintenance report <incident_id> --outcome resolved --evidence <evidence.json>
~~~

Use `resolved` only once the fix and all required acceptance/verification steps are complete. Include the fault, changes/commit, real test results, native acceptance, and task/attempt IDs in the evidence; never mark an unexecuted push or unobserved live run as succeeded. Verify required CLI schema fields from `--help` and real error output rather than inventing fields.

For transient quota, transport, or infrastructure faults, pass `--outcome retryable` to the same command so logging and controlled retries continue. Reserve `blocked` strictly for genuine sign-in requirements, explicit platform denials, or authority outside System B—never to offload ordinary code bugs to the user. Never override an explicit deny decision, hunt for credentials, or fabricate operator proof.

Verify via `status` that the same supervisor consumed the report and returned to research when appropriate. If `STOP` is set, preserve the pause; otherwise observe a fresh heartbeat and live research progression. Keep the final report concise—fault, fix, verification, and real status—without leaving routine operation as a user to-do list.
