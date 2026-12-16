# Release verification

Review date: 2026-12-16

## Status

The synthetic portfolio implementation has passed local engineering and isolated Docker verification. Final documentation, package inventory and clean-checkout verification passed at commit 8335f23. Both push and pull-request CI workflows passed at commit cedb21c978408255339c04a1536261fd98636045. This is not production readiness, full commercial specification acceptance or public publication authorization.

## Historical release

Original main: `215f438bfa6d8e496535f4b711d7312be084ac68`. The original baseline had 99 passing tests and 10 historical checksums. [Successful historical GitHub Actions run (November 21, 2026)](https://github.com/mohammadfarhanian/ModelRescue/actions/runs/44922757668). It does not establish CI success for the cleanup revision.

## Local cleanup evidence

- Engineering evidence in `evidence/release/` identifies tested source commit `ffca172e9bbdda2748c22bf37534c81282477e93`.
- Visualizations and live API screenshots were produced at the subsequent cleanup stage (`f8ed35c` for the committed plots and serving revision).
- The December 16 isolated Docker collector run `20261216T092922Z-320834` verified the same engineering implementation after plotting dependencies were added. It preceded final documentation/package inventory verification.

| Check | Observed result |
|---|---|
| Regression tests | 191 passed; one existing Starlette/httpx warning |
| Ruff lint and formatting | PASS |
| Existing locked dependency versions | Preserved |
| Immutable historical hashes | 10/10 |
| Historical metric replay | PASS |
| Local live HTTP | 20/20 |
| Docker runtime | Python 3.14.8 / sklearn 1.9.1 / SciPy 1.18.1 |
| Docker HTTP with rollback and restart | 15/15 |
| Docker benchmark | 120/120 successes; zero errors |
| Local p50 / p95 / p99 | 11.63 / 16.58 / 18.23 ms |
| Figure regeneration | Byte-identical across two local runs |
| Live API screenshots | Four observed responses; not a video |

The benchmark used concurrency four and five warmups. The predeclared local-demo gate was zero errors and p95 below 1,000 ms. It passed; this is not a production SLA. Raw benchmark and smoke reports are retained under `evidence/release/docker/` with their actual revision provenance.

## Frozen science

1,000 unique synthetic parcels, split 600/200/200. The historical holdout contains 48 late deliveries. Accuracy 0.83, AP 0.6671295673, ROC-AUC 0.8935032895, Brier 0.1093642673; TN 140, FP 12, FN 22, TP 26. The holdout is already viewed, not an independent new evaluation. The invalid legacy 100% result is not directly comparable. No historical model, report or evaluation method was changed.

## Remaining gates

- [x] Final documentation links and visual provenance checks
- [x] Final package inventory and clean-checkout verification
- [x] Successful GitHub Actions runs for the cleanup revision
  - [Push CI](https://github.com/mohammadfarhanian/ModelRescue/actions/runs/49770481324)
  - [Pull request CI](https://github.com/mohammadfarhanian/ModelRescue/actions/runs/49770515649)

Separate owner decisions: publication visibility, license and redistribution rights, genuine video recording, commercial scope approval. These remain outstanding and are not implied by passing technical checks. Original intermediate reviews are available in Git history.
