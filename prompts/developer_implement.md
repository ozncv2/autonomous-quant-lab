Task: implement spec version {{version}} of hypothesis {{hid}}.

1. Read the spec, every question and answer, and any leak or audit notes in the briefing below. Answers to questions are part of the spec.
2. Write `research/{{hid}}/strategy_v{{version}}.py` following the strategy contract in the briefing.
3. Write the implementation note `research/{{hid}}/impl_v{{version}}.json` and validate it with `.venv/Scripts/python -m lab validate research/{{hid}}/impl_v{{version}}.json --type implementation_note`.
4. Run `.venv/Scripts/python -m lab leakcheck {{hid}}` and fix the code until it reports no violations. Record the final result in the note and validate the note again.
5. Finish with `.venv/Scripts/python -m lab transition {{hid}} implemented --reason "strategy_v{{version}} ready" --actor developer`.

If the spec is ambiguous in a way that would change results, ask instead of guessing (`.venv/Scripts/python -m lab ask {{hid}} --text "..." --option "..."`) and stop.

{{context}}
