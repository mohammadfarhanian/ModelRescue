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
