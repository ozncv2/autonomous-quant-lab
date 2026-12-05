# scratch/

Temporary workspace directory for legacy agents. The analyst and auditor may write JSON files only here (`config/system.toml`: `analyst_tools`, `auditor_tools`). The orchestrator and gate never treat files in this folder as canonical outputs; canonical records reside under `research/` and `state/`.

| File | Description | Author |
|---|---|---|
| `codex_draft_card.json`, `codex_spec.json`, `codex_decision.json`, `codex_notes.md` | Codex draft for a new hypothesis, reviewed and registered by the analyst; present only while the step is active | `lab/codex_draft.py` |
| `used_<timestamp>_codex_*` | Archive of consumed Codex drafts (22 drafts × 4 files, 2026-11-20 – 2026-11-23) | Orchestrator, renamed once consumed |
| `draft_card.json`, `spec.json`, `decision.json` | Latest inputs passed by the analyst to registration commands (`lab register`, `lab add-spec`, `lab decide`) | Analyst |
| `audit_H-0003_v1.json`, `audit_H-0013_v1.json` | Auditor finding drafts; canonical copies live at `research/<H-id>/audit_v1.json` | Auditor |
| `explore_*.py`, `build_*.py`, `check_records.py` | Legacy exploratory scripts (2026-11-19 – 2026-11-20) | Analyst, prior to the rule change |

## About Legacy Exploratory Scripts

`explore_*.py`, `build_*.py`, and `check_records.py` date from the initial days when the analyst was permitted to run data analysis scripts. Since 2026-11-19, `NOTLAR.md` prohibits the analyst from writing or executing scripts. These files are preserved solely as historical artifacts and are never executed by the system. They read data either directly from the research window (`zone_range(ROOT, "research")`) or from temporary cache files generated over the research split by `build_hourly.py` and `build_minute_basis.py`. None of them pass `allow_holdout`; the data loader (`lab/data/load.py`) denies access to the locked holdout window without explicit authorization.
