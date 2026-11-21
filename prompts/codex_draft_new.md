# Draft one new trading hypothesis for the research loop (research task, read only)

You act as the analyst of an autonomous research loop that looks for profitable strategies on Binance USDT-M
perpetual futures. Another model will review your draft and submit it; write it so that it needs no changes.
Do not change any file in the repository. Your final message must contain the drafts as described below.

## Read first

1. `.claude/agents/analyst.md`: the analyst's rules. They all apply to you, especially: a mechanism for every
   hypothesis (who loses money, why, why it persists after costs); no repeated ideas; specs a developer can
   implement without guessing; only what the harness can execute (target weights decided at a bar close,
   filled at the next bar's open, no intrabar stops); at most 30 parameter combinations and the forward variant
   named in the spec; predictions written before any result with wide intervals, the validation Sharpe interval
   including negative values; no data checks handed to the developer.
2. `prompts/analyst_new.md`: the task you are doing (choose one new idea, draft card, spec v1, decision).
3. `{{briefing}}`: the briefing the analyst receives now: human
   guidance (it comes first), research memory, lessons, graveyard, every hypothesis so far, recent decisions,
   gate thresholds, the data catalogue, and at the end the field list of each record with types and limits.
4. For format details you may look at `research/H-0004/card.json`, `research/H-0004/spec_v1.json` and
   `state/decisions.jsonl` (the last line) as examples of accepted records. Their content is not a model to copy.

## Rules

- Do not run code on market data, do not read `G:/algoritmic_hyblock_data` or `G:/algoritmic_hyblock_locked`,
  and do not run backtests or `lab` commands. The idea comes from the mechanism, the literature, the data
  catalogue and the results already on file.
- You may search the web for mechanisms and papers. Do not look up how the market moved in the holdout period
  given in the data catalogue. Put any source URL in the decision's `evidence_refs`.
- Choose a family and data inputs that are little explored (see the coverage table and the graveyard).

## Output: your final message contains exactly these four fenced blocks, in this order

1. ```json card``` : the draft hypothesis card, without `id`, `created`, `updated`, `status`, `fingerprint`,
   `similar_to`, `revision_count`, `current_spec_version`. Add `novelty_note` (40+ characters) if the idea is close
   to an existing one.
2. ```json spec``` : spec version 1 with `"hypothesis_id": "H-NEW"` (the reviewer sets the real id), no `created`,
   `"author_model": "gpt-6.2-astra"`, `"gate_profile": "default"`.
3. ```json decision``` : kind `new_hypothesis`, `"hypothesis_id": "H-NEW"`, `"model": "gpt-6.2-astra"`,
   `"prompt_version": "analyst-v2"`, the prediction copied from the spec, the rejected alternatives with reasons.
   `summary` at most 200 characters.
4. ```markdown notes``` : at most 150 words for the research summary: why this idea now, open doubts, what a
   failure would teach.

Before the blocks, at most three sentences on the idea. Check every field against the field list at the end of
the briefing: names, required fields, enums, length limits, `low <= high` in predictions.
