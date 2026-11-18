Task: audit `research/{{hid}}/strategy_v{{version}}.py`, which passed the gate, against its spec.

1. Read the spec, the numbered strategy source, the implementation note and the data catalogue in the briefing below. The briefing does not include developer questions or earlier audits: read `research/{{hid}}/questions.jsonl` and any `research/{{hid}}/audit_v*.json` yourself when they exist.
2. Check for look-ahead, fidelity to the spec, and contract and numeric safety, as described in your role.
3. Write the findings file `scratch/audit_{{hid}}_v{{version}}.json` and submit it with `.venv/Scripts/python -m lab audit {{hid}} --verdict pass|fail --findings-file scratch/audit_{{hid}}_v{{version}}.json`.

{{context}}
