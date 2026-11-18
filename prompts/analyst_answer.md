Task: the developer asked a question about spec version {{version}} of hypothesis {{hid}}. Answer it so implementation can continue.

Question:
{{question}}

1. Read the focus hypothesis, its spec and the earlier questions in the briefing below.
2. Answer precisely, as an instruction the developer can follow, with `.venv/Scripts/python -m lab answer <Q-id> --text "<answer>"`. The developer sees all answers together with the spec, so a clarification does not change the spec version. If the answer changes a trading rule, follow your role instead: submit the next spec version with `add-spec` and link it with `--new-spec-version`; that submission already moves the hypothesis to `spec_ready`, so skip step 3.
3. Send the hypothesis back to implementation: `.venv/Scripts/python -m lab transition {{hid}} spec_ready --reason "answered <Q-id>" --actor analyst`.
4. If the question reveals that the idea itself is flawed, kill or park it instead of answering: `.venv/Scripts/python -m lab transition {{hid}} killed --reason "<cause>" --actor analyst` (or `parked`).
5. Record the decision (kind `answer_question`, `kill` or `park`) with `.venv/Scripts/python -m lab decide scratch/decision.json`, and update `state/summary.md`.

{{context}}
