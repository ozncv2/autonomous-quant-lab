Task: hypothesis {{hid}} passed the gate and the audit. Decide whether it goes to the forward test.

The briefing's results section already holds, for every variant, the metrics of both zones, costs, stress runs, the failed checks with their values, crashed variants and the prediction comparison. Work from it; open an RC or ledger record only if a field you need is missing or two numbers disagree.

1. Read the results, the audit and your earlier prediction in the briefing below. Look for reasons for doubt: results that depend on one month or one symbol, a large gap between research and validation, very few trades, or behaviour your mechanism does not explain.
2. Choose one:
   - **Promote**: `.venv/Scripts/python -m lab transition {{hid}} forward_test --reason "<why it deserves a forward test>" --actor analyst`.
   - **Park**: `.venv/Scripts/python -m lab transition {{hid}} parked --reason "<what doubt remains>" --actor analyst`.
3. Record the decision (kind `promote_forward` or `park`) with `.venv/Scripts/python -m lab decide scratch/decision.json`, write a lesson about what made this idea work, and update `state/summary.md`.

{{context}}
