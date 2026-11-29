Task: hypothesis {{hid}} passed the gate and the audit. Decide whether it takes the second exam once on locked data. A `rejected` idea is closed to revisions and new proposals.

The briefing holds the available metrics, costs, stress runs, failed checks, crashed variants and prediction comparison. Use the research results for screened-out variants. Open an RC only if an available field is missing or two numbers disagree.

1. Read the results, the audit and your earlier prediction in the briefing below. Look for reasons for doubt: results that depend on one month or one symbol, a large gap between research and validation, very few trades, or behaviour your mechanism does not explain.
2. The harness binds the first passing variant in the registered eligibility order to the audit. Choose one:
   - **Promote**: `.venv/Scripts/python -m lab transition {{hid}} holdout_test --reason "<why it deserves the second exam>" --actor analyst`.
   - **Park**: `.venv/Scripts/python -m lab transition {{hid}} parked --reason "<what doubt remains>" --actor analyst`.
3. Record the decision (kind `promote_forward` or `park`) with `.venv/Scripts/python -m lab decide scratch/decision.json`, write a lesson about what made this idea work, and update `state/summary.md`.

{{context}}
