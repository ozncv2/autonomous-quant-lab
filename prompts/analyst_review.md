Task: hypothesis {{hid}} (spec version {{version}}) failed the gate. Decide what happens next.

The briefing's results section holds the available metrics, costs, stress runs, failed checks, crashed variants and prediction comparison. Use the research results for screened-out variants. Open an RC only if an available field is missing or two numbers disagree.

1. Read the results table, the failed checks, the spec and your earlier prediction in the briefing below.
2. Diagnose the failure: which checks failed, by how much, and what that says about the mechanism. Compare with your prediction.
3. Choose one:
   - **Revise** only if the results point to a specific, fixable cause and the revision budget allows it (revision_count below 10). Write the next spec version to `scratch/spec.json` with a changed rule that addresses that cause and a fresh prediction, and submit it with `.venv/Scripts/python -m lab add-spec scratch/spec.json`. Changing only parameter values to fit the validation numbers is not a valid revision. The one case for an unchanged spec is a version without any result card (see your role).
   - **Kill** if the idea has no edge after costs, or the budget is used up: `.venv/Scripts/python -m lab transition {{hid}} killed --reason "<cause of death in one sentence>" --actor analyst`.
   - **Park** if it depends on data that is not available yet (for example a Hyblock data group the owner has not downloaded yet, such as order-book depth): `.venv/Scripts/python -m lab transition {{hid}} parked --reason "<what it is waiting for>" --actor analyst`.
4. Check `Ders dizini` before adding a lesson. If an existing lesson covers the point, skip the duplicate or consolidate the evidence in one new lesson with `--supersedes <ids>`. The command rejects a merge unless the new text keeps every number and the new scope includes every tag from the merged lessons. If the combined claim does not fit in 300 characters, leave the lessons separate. Write up to two lessons with `.venv/Scripts/python -m lab lesson --title "<short label, at most 90 characters>" --text "..." --scope family:<family> ... --evidence <RC- or R-ids> --strength single_run|multiple_runs`. Record the decision (kind `revise`, `kill` or `park`) with `.venv/Scripts/python -m lab decide scratch/decision.json`.
5. Update `state/summary.md`.

{{context}}
