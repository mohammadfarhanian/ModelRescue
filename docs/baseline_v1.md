# ModelRescue — Frozen v1 baseline

The model and final holdout report are historical records.
They must not be overwritten or used for additional model selection.

Data: 1,000 unique synthetic parcels, seed 2026.
Split: 600 train / 200 development / 200 final holdout.

- Holdout accuracy: 0.8300
- Holdout average precision: 0.6671
- Holdout ROC-AUC: 0.8935
- Holdout Brier: 0.1094

The training metadata's `final_holdout_evaluated: false` describes its state when training finished. The separate final holdout report records the subsequent evaluation.

See `evaluations/v1/manifest.json` for recorded checksums.
