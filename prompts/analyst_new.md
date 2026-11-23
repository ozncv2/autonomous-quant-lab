Task: propose one new hypothesis and register it together with its first spec.

`Ders dizini` lists active lessons by title. Read the full text of any lessons that may affect the idea in one call with `.venv/Scripts/python -m lab lesson-show <ids>` or `.venv/Scripts/python -m lab lesson-show --scope family:<family>`.

1. Read the briefing below in full. Choose one idea with a clear mechanism after checking the hypotheses outside the graveyard, the graveyard and the lessons for duplicates. Do not run code or look at market data; the harness tests the idea. Use the coverage table to prefer families and data that are little explored, unless the human guidance or the lessons point elsewhere. Choose a family different from those of the last two hypotheses unless human guidance asks for it or `novelty_note` explains why it is the better next step.
2. Write the draft card to `scratch/draft_card.json` (fields: see the end of the briefing) and register it with `.venv/Scripts/python -m lab register scratch/draft_card.json`. If it is rejected as too similar, either add a concrete `novelty_note` or pick a different idea.
3. Write spec version 1 for the new id to `scratch/spec.json` and submit it with `.venv/Scripts/python -m lab add-spec scratch/spec.json`.
4. Record the decision in `scratch/decision.json` with kind `new_hypothesis` and submit it with `.venv/Scripts/python -m lab decide scratch/decision.json`.
5. Update `state/summary.md`.

{{context}}
