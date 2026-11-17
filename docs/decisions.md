> **Current status (2026-11-17):** The v1 final holdout has been evaluated and frozen. Earlier statements that the holdout was untouched describe the previous development stage. See `docs/baseline_v1.md`.

# ModelRescue — engineering decisions

- 2026-11-16: Use the approved Day 1 case definition: predict late delivery using only pre-dispatch features; all data is synthetic.
- Day 1, Task 2 (RED stage): begin with a deterministic-output test for `generate_delivery_data(n_parcels, seed)`; do not implement generator until the test fails for the expected reason.
- Keep generation a plain function; no stateful class, model, API, or UI at this stage.

## Day 1 — Broken reference model

- Dataset: synthetic parcel deliveries
- Seed: 2026
- Unique parcels: 50
- Total rows: 55 (5 intentional duplicates)
- Model: DecisionTreeClassifier(max_depth=1)
- Invalid feature: final_status
- Split: random row-level train/test split
- Observed accuracy: 1.0 (100%)
- Evaluation status: INVALID

Reason: final_status reveals the target after delivery.
The random split also ignores parcel identity, creating a
risk of duplicate leakage; actual split overlap has not
yet been measured.

This score is not a valid estimate of pre-dispatch
prediction performance and must not be compared directly
with the repaired model's future holdout score.

## Day 1 — Dataset summary

- Seed: 2026
- Original parcels: 50
- Total rows: 55
- Exact duplicate rows: 5
- Late parcels: 10 (20%)
- On-time parcels: 40 (80%)
- First dispatch: 2026-01-01 08:00
- Last dispatch: 2026-01-13 14:00

Class proportions are calculated on unique parcels.
This is a small synthetic demonstration dataset.
The legacy model's 100% accuracy is INVALID due to leakage.

## Day 2 — Initial audit findings

- Forbidden legacy feature: final_status
- Legacy split: random row-level split
- Split seed: 2026
- Training rows: 41
- Testing rows: 14
- Shared parcel IDs: 1 (P00016)
- Severity: CRITICAL for target leakage and split contamination

The shared parcel was confirmed by reproducing the legacy split.
The invalid 100% accuracy is explained by direct target leakage.
The contribution of duplicate overlap to that score was not measured.

The corrected evaluation must exclude post-outcome features
and ensure zero parcel ID overlap between partitions.

## Day 3 — Leakage-safe model evaluation

Dataset:
- 1,000 unique synthetic parcels
- Seed: 2026
- Chronological split: 60% train, 20% development, 20% holdout
- Train: 600 unique parcels
- Development: 200 unique parcels (45 late)
- Holdout: 200 unique parcels (labels not inspected)
- Duplicated parcel records excluded from model fitting and metrics

Evaluation rules:
- No parcel ID overlap between partitions
- Only pre-dispatch prediction features
- Preprocessing fitted on training data only
- Classification threshold: 0.5
- Metrics: Accuracy, Average Precision, ROC-AUC, Brier score
- Final holdout evaluation reserved for Day 7

Development results:

Dummy:
- Accuracy: 0.7750
- Average Precision: 0.2250
- ROC-AUC: 0.5000
- Brier: 0.1744

Logistic Regression:
- Accuracy: 0.8150
- Average Precision: 0.6147
- ROC-AUC: 0.8589
- Brier: 0.1255

Decision:
Logistic Regression is the leading candidate based on
development performance. No final holdout claim is made.
The invalid legacy accuracy is not directly comparable.

## Day 4 — Model selection
- Selected: Logistic Regression v1
- Development Brier: 0.1255
- Development Average Precision: 0.6147
- Calibration: not added; evidence insufficient
- Save/load prediction parity: passed
- Final holdout: not evaluated

## Day 4 — Model selection
- Selected: Logistic Regression v1
- Development Brier: 0.1255
- Development Average Precision: 0.6147
- Calibration: not added; evidence insufficient
- Save/load prediction parity: passed
- Final holdout: not evaluated
