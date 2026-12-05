---
name: ag-native-task
description: Execute a broker-dispatched task_file job inside the single registered Antigravity Gemini controller conversation using the pinned Dynamic Workflow and restricted custom workers. Use for native dispatch, inbox, receipt, or terminal recovery without replanning from parent history.
---

# Execute a Pinned Native Task

Operate inside the registered standard Gemini controller. Use the broker's real `task_file` path and the registered `workflows/native_task.py`. In controller mode, the six lanes are not separate App conversations, and at most one active research job runs at a time. Never use external model APIs/SDKs, Claude/Codex CLIs, headless wrappers, or `define_subagent`.

Read the built-in `run-workflow` skill and run the script unchanged as a native Dynamic Workflow. Pass the broker's `args` object **verbatim and intact**: for a single task preserve `lane`, `task_file`, and `control_file`; for a parallel pair batch preserve `batch_file` and `control_file`—never drop, rename, or replace fields with defaults. Set explicit CWD to the canonical System B root; never switch into a lane spool directory. `task_file` is relative to the lane spool and `control_file` is the controller record path relative to the canonical System B root; the pinned script performs real path resolution. Sending only `task_file` or empty `args` in controller mode is invalid. Use pointer fallback only when the script/broker explicitly supplies it for legacy lanes mode. Never pick the newest inbox file, guess the job, or run the script via plain Python or a dynamic `exec` wrapper.

If the script hash or task identities mismatch, never regenerate the script or disable protections; apply `ag-native-maintain`. The script validates the task packet and passes the role-skill-embedded prompt to the registered custom profile. Research uses `hyblock-research-worker` and web discovery uses `hyblock-data-worker` with `model="inherit"`. Role names are not model or effort proof.

When acting as a worker, operate strictly from the supplied evidence and instructions and return the required schema via native `finish`. Never request file, terminal, or inter-agent access. Data workers verify sources solely with permitted web tools and return declarative source definitions without running Python adapters. Developers return source text inside the output field. Never write task, hash, queue, result, receipt, lock, staging, or canonical files.

When acting as parent, never separately summarize the response, carry it into conversation memory, or manually apply it to canonical records. Report only task/attempt ID, hash, and terminal status; the pinned workflow and broker process actual content. Never pass `trajectory()`, parent history, transcripts, or peer worker responses to a child.

If an attempt with a valid receipt is re-delivered, never trigger a second model call. On receipt-less output, `running.lock`, or indeterminate terminal state, never delete files and restart. Quota exhaustion, timeouts, await interruptions, and `error.json` are not terminal proof. `agentapi send-message` is delivery only; never release a slot manually.

If the broker sends an explicit recovery task, use real native task-metadata capabilities. Record genuine terminal proof with its matching task/attempt/payload ID via the supported command. Never fabricate `source=workflow_return` or `operator_verified`. When metadata is absent, preserve uncertainty and reconcile under maintenance without overlapping workers on the same attempt.

Apply `ag-native-maintain` on maintenance dispatches. `STOP` halts new dispatch without marking active work complete. Neither success nor failure of an individual task terminates the campaign.
