# Project Documentation

This directory provides an end-to-end guide to the system for first-time readers (human or agent). For code-level details, refer to the root [`README.md`](../README.md) and source files. Live System B operational status is checked with `lab native doctor/status`, and research records are read from `STATUS.md`; historical System A records are not proof that System B is running.

Last updated: 2026-12-03

> **Sealed Strategy Showcase:** For the full catalog of sealed, out-of-sample verified research products produced by the lab, see [`products/README.md`](../products/README.md).

To operate the `antigravity-native` branch, read the [current single-controller operating contract](14-antigravity-otonom-isletim.md) and the [single continuation prompt](../ANTIGRAVITY_START.md). The default `execution_mode=controller` runs with a single standard Gemini conversation and bounded custom workers; it does not provision six separate App projects. Documents 1–9 cover the shared core and System A history. Documents 10, 11, and 13 preserve the legacy lane architecture; their model, permission, and multi-conversation setup procedures do not apply to controller mode. The immutable Hyblock archive and the three-period net profitability targets are preserved in Document 14.

| # | Document | Summary |
|---|---|---|
| 1 | [01-amac-ve-kapsam.md](01-amac-ve-kapsam.md) | Project objective, success criteria, out-of-scope items, and owner decisions |
| 2 | [02-mimari.md](02-mimari.md) | System components, agent roles, tour flow, hypothesis lifecycle, and file-based state |
| 3 | [03-veri.md](03-veri.md) | Datasets, split periods, the Hyblock archive, and data governance rules |
| 4 | [04-backtest-ve-kapi.md](04-backtest-ve-kapi.md) | Simulation engine, cost model, gate criteria, and the holdout (second) exam |
| 5 | [05-gecmis-ve-sonuclar.md](05-gecmis-ve-sonuclar.md) | Chronology and outcomes of the initial 26 tested hypotheses |
| 6 | [06-sorunlar-ve-riskler.md](06-sorunlar-ve-riskler.md) | Root causes behind early research failures, known limitations, and operational risks |
| 7 | [07-iyilestirmeler-ve-yol-haritasi.md](07-iyilestirmeler-ve-yol-haritasi.md) | Completed improvements, prioritized recommendations, and next roadmap steps |
| 8 | [08-isletim.md](08-isletim.md) | Launching and stopping tours, reading status, and tracking quota consumption |
| 9 | [09-sozluk.md](09-sozluk.md) | Canonical glossary of process, evaluation, metric, and market terms |
| 10 | [10-antigravity-native-tasarim.md](10-antigravity-native-tasarim.md) | Earlier design of research objectives; six-lane operations are superseded by controller mode |
| 11 | [11-antigravity-baslatma.md](11-antigravity-baslatma.md) | Legacy lanes-mode bootstrap reference; current startup instructions live in Document 14 |
| 12 | [12-antigravity-dogrulama.md](12-antigravity-dogrulama.md) | Timestamped test record from a prior delivery; not validation of newer code or the live App |
| 13 | [13-antigravity-son-adimlar.md](13-antigravity-son-adimlar.md) | Historical continuation guide for the earlier six-project native acceptance flow |
| 14 | [14-antigravity-otonom-isletim.md](14-antigravity-otonom-isletim.md) | Current single-controller contract, real native bootstrap, bounded workers, maintenance/commit/push, and continuous research |
| 15 | [15-uzaktan-vm-baglanti-ve-takip.md](15-uzaktan-vm-baglanti-ve-takip.md) | Connecting to a remote GCP VM (IAP SSH / Antigravity SSH / browser / GitHub) and monitoring progress |
| 16 | [16-analiz-hizlandirma-gelistirme-plani.md](16-analiz-hizlandirma-gelistirme-plani.md) | Analysis acceleration development plan (v3): post-critique engineering design for P0A telemetry, P1 parallel agent pairs, P5 mechanical repair routing, conditional P4A check consolidation, and P6 admission gating |
| 17 | [17-analiz-hizlandirma-kanit-ve-elestiri.md](17-analiz-hizlandirma-kanit-ve-elestiri.md) | Evidence log and independent critique for the acceleration plan: 185-file pinned source manifest, 397 baseline regressions, synthetic counterexamples, and V3 revisions |
| — | [products/README.md](../products/README.md) | **Sealed Strategy Showcase** — index of accepted, sealed strategy packages and their evaluation summaries |

## Keeping These Documents Up to Date

- Research workers do not edit documentation; an authorized System B maintenance workflow may update operational documents alongside code changes. Numbers reflect point-in-time snapshots as of their writing date; use `lab native status` for live service health and native acceptance state.
- Human-owned files (`config/gate.toml`, `config/universe.toml`, `config/data.toml`, `config/data_catalog.md`, `NOTLAR.md`) are only described here; rule modifications must be made in those files directly, not in `docs/`.
- `EKSIKLER.md` records historical and product-level limitations; legacy System A entries inside it are not treated as new setup blockers for System B. Inspect live maintenance incidents via `lab native maintenance status` and installation gaps via `doctor`.
