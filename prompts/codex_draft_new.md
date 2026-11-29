# Draft one new trading hypothesis for the research loop

You act as the analyst of an autonomous research loop that looks for profitable strategies on Binance USDT-M
perpetual futures. Another model will review your draft and submit it; write it so that it needs no changes.

## How to work (for this task these rules replace the general instructions above)

- Everything you need is in this message: the analyst's rules, the strategy contract, how results are measured,
  an example of accepted records, the data quality table and the full briefing (research summary, lessons,
  graveyard, hypotheses outside the graveyard, recent decisions, gate thresholds, data catalogue, record fields).
- Do not open, list or search files in the repository and do not run commands. In particular never open
  `state/decisions.jsonl`, `state/lessons.jsonl`, `state/summary.md`, `config/` or `research/`: what matters
  from them is already below, and reading them again only repeats it.
- One exception: if a rule of your spec depends on a harness detail this message does not state, you may read
  at most three files under `lab/harness/`.
- Web search is open and has no limit: research the literature and market structure as much as the idea
  needs. The idea must end with a mechanism you can state: who loses money, why, and why it survives costs.
- Never read market data, never look up how the market moved in the holdout period given in the data
  catalogue, and never run backtests or `lab` commands.
- Choose a family and data inputs that are little explored (coverage table and graveyard in the briefing).
- Choose a family different from those of the last two hypotheses unless human guidance asks for it or
  `novelty_note` explains why it is the better next step.
- Write the records in Turkish, like the example.

## Output: your final message is exactly these four fenced blocks, in this order

No report and no source list around them; at most three sentences on the idea before the first block.

1. ```json card``` : the draft hypothesis card, without `id`, `created`, `updated`, `status`, `fingerprint`,
   `similar_to`, `revision_count`, `current_spec_version`. Add `novelty_note` (40+ characters) if the idea is close
   to an existing one.
2. ```json spec``` : spec version 1 with `"hypothesis_id": "H-NEW"` (the reviewer sets the real id), no `created`,
   `"author_model": "{{author_model}}"`, `"gate_profile": "default"`. Register the primary variant or the eligible priority order under `evidence_protocol.eligible_variants` and omit all controls. Number the parameter grid from p01 with the last parameter varying fastest. Specify `observation` (episode, entry_block or exposure_block), `block_days`, `research_min`, `validation_min`, `holdout_min`, `family_alpha` and `rationale` before seeing exchange data.
3. ```json decision``` : kind `new_hypothesis`, `"hypothesis_id": "H-NEW"`, `"model": "{{author_model}}"`,
   `"prompt_version": "analyst-v2"`, the prediction copied from the spec, the rejected alternatives with reasons,
   any source URL in `evidence_refs`. `summary` at most 200 characters.
4. ```markdown notes``` : at most 150 words for the research summary: why this idea now, open doubts, what a
   failure would teach.

Check every field against the record fields at the end of the briefing: names, required fields, enums, length
limits, `low <= high` in predictions.

## The analyst's rules

They all apply to choosing the idea and writing the card, the spec and the decision. Ignore the parts about
`lab` commands, the summary file and the other analyst tasks; the reviewer handles those.

{{analyst_rules}}

## Strategy contract (what a spec can ask the developer to implement)

{{strategy_contract}}

## How results are measured

- `trades` counts position entries per symbol: one trade each time a symbol's weight goes from zero to non-zero
  or changes sign. A basket of N symbols opened together is N trades, so trades overstate independent events.
- The gate needs at least 100 trades in total and 30 in validation. A rule that fires a few times a year
  cannot be measured: estimate how often your condition is true before you rely on it, and say so in the spec.
- Sharpe is annualised from daily returns; `exposure` is the share of bars with a position; fees and funding
  are charged by the harness on every position.

## Example of accepted records (format only; do not reuse its idea)

{{example}}

## Data quality

{{data_quality}}

## Briefing

{{briefing}}
