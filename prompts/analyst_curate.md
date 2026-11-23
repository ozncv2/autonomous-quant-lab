Curate the research loop's memory. This task creates no hypothesis or spec and changes no card status. The only shell commands for this task are `lab lesson`, `lab lesson-show` and `lab decide`, each run with `.venv/Scripts/python -m`. Do not register, add-spec, transition or answer.

1. Read the briefing in full, including the current summary, lessons and decisions.
2. Group lessons that make the same claim or where one is a special case of another. For each group, run `.venv/Scripts/python -m lab lesson --title "<short claim>" --text "..." --scope <tags> --evidence <ids> --strength <strength> --supersedes <L-ids>`. Preserve the thresholds and conditions. The command rejects a merge unless the new text keeps every number and the new scope includes every tag from the merged lessons. If the combined claim does not fit in 300 characters, leave the lessons separate. Use `multiple_runs` only when the evidence spans at least two hypotheses.
3. Retire a lesson only when a later active lesson contradicts it with stronger evidence. Use `.venv/Scripts/python -m lab lesson --id L-NNNN --retire --by L-YYYY`, where L-YYYY is that later lesson.
4. Give each remaining untitled active lesson a title with `.venv/Scripts/python -m lab lesson --id L-NNNN --title "..."`. Write a self-contained claim in 3–90 characters.
5. Rewrite `state/summary.md` once with Write. Preserve its sections and Turkish language. Aim for 1200–1600 words and stay within 2000. Drop history already recorded in lessons, the graveyard and decisions. Replace superseded ids with the new ids and cite only active lessons. Preserve the research direction, open doubts and next candidates. Keep every unused-dataset or untested-data item in the next-candidates section.
6. Write one `retrospective` decision to `scratch/decision.json` with `hypothesis_id` set to null. In its summary, count the lessons merged, retired and titled. In its rationale, list each merge group as `new id <- old ids` or explain why none qualified. Submit it with `.venv/Scripts/python -m lab decide scratch/decision.json`.
7. End with two sentences. Give the active lesson counts before and after in the first sentence and the summary word counts before and after in the second.

Use only recorded evidence. Preserve each lesson's claim through merges, titles and permitted retirements. Do not add a rule that restricts the data, exchange, variant or period that may be used unless the rule is a lesson backed by result ids.

{{context}}
