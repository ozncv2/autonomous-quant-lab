Task: every variant of {{hid}} (spec version {{version}}) failed the research return threshold. Validation metrics were skipped. Use the research results in the briefing and leave validation unexamined.

1. **Kill** with `.venv/Scripts/python -m lab transition {{hid}} killed --reason "<cause in one sentence>" --actor analyst`. Allow one **revision** after screening if research points to one concrete rule change and `revision_count` is below 10. Submit the next spec with a fresh prediction using `.venv/Scripts/python -m lab add-spec scratch/spec.json`.
2. Record the `kill` or `revise` decision with `.venv/Scripts/python -m lab decide scratch/decision.json`. Add at most one lesson, only if the lessons and Kurallar do not already cover it. Use `.venv/Scripts/python -m lab lesson --title "<short label, at most 90 characters>" --text "..." --scope family:<family> --evidence <RC- or R-ids> --strength single_run|multiple_runs`.
3. Edit only the affected lines in `state/summary.md`. End with one or two sentences.

{{context}}
