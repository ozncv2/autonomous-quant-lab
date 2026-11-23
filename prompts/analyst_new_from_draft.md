Task: another model (its id is the spec's `author_model`) drafted one new hypothesis for you. You are responsible for what gets registered: review the draft, fix it where needed, and submit it.

The drafts are `scratch/codex_draft_card.json`, `scratch/codex_spec.json` and `scratch/codex_decision.json`; `scratch/codex_notes.md` (if present) holds the drafter's notes for the summary. Read them together with the briefing below.

`Ders dizini` lists active lessons by title. Read the full text of any lessons that may affect the idea in one call with `.venv/Scripts/python -m lab lesson-show <ids>` or `.venv/Scripts/python -m lab lesson-show --scope family:<family>`.

1. Check for duplicates in the hypotheses outside the graveyard, the graveyard and the lessons. Check the mechanism (who loses money, why, why it survives costs) and fit with the human guidance. Check that the family differs from the last two unless requested by human guidance or justified in `novelty_note`.
2. Check the spec: every rule can be executed by the harness at a bar close; formulas, windows, data timing and missing-data handling are exact; at most 30 parameter combinations; predictions are wide and the validation Sharpe interval includes negative values; no data check is handed to the developer; field names and limits match the field list at the end of the briefing.
Judge the idea on its mechanism and on the records on file. Do not research the draft's sources again on the web; open at most one source, and only when a single claim decides whether the idea is accepted.

3. Fix what fails with small Edits to the draft files. If the idea itself fails step 1, replace it with your own idea and write the records yourself, as in a normal new-hypothesis task. Do not rewrite parts that are fine.
4. Submit: `.venv/Scripts/python -m lab register scratch/codex_draft_card.json`, set the returned id as `hypothesis_id` in the spec and the decision, then `.venv/Scripts/python -m lab add-spec scratch/codex_spec.json` and `.venv/Scripts/python -m lab decide scratch/codex_decision.json`. In the decision's rationale, say in one sentence which model drafted it (the spec's `author_model`) and what you changed.
5. Update `state/summary.md`.

{{context}}
