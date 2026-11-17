Task: the developer asked a question about spec version {{version}} of hypothesis {{hid}}. Answer it so implementation can continue.

Question:
{{question}}

1. Read the focus hypothesis, its spec and the earlier questions in the briefing below.
2. Answer precisely, as an instruction the developer can follow, with `.venv/Scripts/python -m lab answer <Q-id> --text "<answer>"`. The developer sees all answers together with the spec, so the spec version does not change.
3. Send the hypothesis back to implementation: `.venv/Scripts/python -m lab transition {{hid}} spec_ready --reason "answered <Q-id>" --actor analyst`.
4. If the question reveals that the idea itself is flawed, kill or park it instead of answering: `.venv/Scripts/python -m lab transition {{hid}} killed --reason "<cause>" --actor analyst` (or `parked`).
5. Record the decision (kind `answer_question`, `kill` or `park`) with `.venv/Scripts/python -m lab decide scratch/decision.json`, and update `state/summary.md`.

{{context}}
