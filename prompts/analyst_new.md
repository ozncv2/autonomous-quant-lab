Task: propose one new hypothesis and register it together with its first spec.

1. Read the briefing below in full. Choose one idea that is not already in the hypothesis list, the graveyard or the lessons, and that has a clear mechanism. Use the coverage table to prefer families and data that are little explored, unless the human guidance or the lessons point elsewhere.
2. Optional: check a premise with a short script in `scratch/` on research-zone data only (see the data catalogue). Keep it under a few minutes of runtime.
3. Write the draft card to `scratch/draft_card.json` (shape: `templates/hypothesis_card.example.json`, no `id`), validate it with `.venv/Scripts/python -m lab validate scratch/draft_card.json --type hypothesis_card`, then register it with `.venv/Scripts/python -m lab register scratch/draft_card.json`. If it is rejected as too similar, either add a concrete `novelty_note` or pick a different idea.
4. Write spec version 1 for the new id to `scratch/spec.json` (shape: `templates/spec.example.json`), validate it, and submit it with `.venv/Scripts/python -m lab add-spec scratch/spec.json`.
5. Record the decision in `scratch/decision.json` with kind `new_hypothesis` (shape: `templates/decision.example.json`) and submit it with `.venv/Scripts/python -m lab decide scratch/decision.json`.
6. Update `state/summary.md`.

{{context}}
