Task: hypothesis {{hid}} is registered but has no spec yet. Write its first spec.

1. Read the focus hypothesis and the rest of the briefing below.
2. Write spec version 1 to `scratch/spec.json` (fields: see the end of the briefing) and submit it with `.venv/Scripts/python -m lab add-spec scratch/spec.json`.
3. If the idea turns out not to be worth a spec, kill it instead: `.venv/Scripts/python -m lab transition {{hid}} killed --reason "<cause>" --actor analyst`.
4. Record the decision (kind `write_spec` or `kill`) with `.venv/Scripts/python -m lab decide scratch/decision.json`, and update `state/summary.md`.

{{context}}
