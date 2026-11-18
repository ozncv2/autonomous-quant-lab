Task: hypothesis {{hid}} passed the gate, but the auditor found implementation problems in spec version {{version}}. Decide what happens next.

1. Read the audit report and the results in the briefing below. A result produced by faulty code is not evidence for the idea.
2. Choose one:
   - **Re-implement**, only while the revision budget allows it (revision_count below 10) and this is not the same defect returning after a repair: write the next spec version to `scratch/spec.json` that repeats the previous rules unchanged and adds the audit findings to `notes_for_developer`, quoting them, then submit it with `.venv/Scripts/python -m lab add-spec scratch/spec.json`.
   - **Kill** if the finding shows the result was an artefact of the error and the idea has no independent support, or if the budget is used up or the defect keeps returning: `.venv/Scripts/python -m lab transition {{hid}} killed --reason "<cause>" --actor analyst`.
3. Write a lesson if the finding is a mistake future specs should prevent, and record the decision (kind `revise` or `kill`) with `.venv/Scripts/python -m lab decide scratch/decision.json`.
4. Update `state/summary.md`.

{{context}}
