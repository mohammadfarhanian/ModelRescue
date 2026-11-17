# ModelRescue — Forensic ML Audit

## Problem
An intentionally flawed delivery-delay model reported 100% accuracy.
Its evaluation was invalid because post-delivery information and
contaminated train/test partitions were used.

## Detected defects

| ID | Finding | Evidence |
|---|---|---|
| AUD-TARGET-001 | Target leakage | final_status used as a feature |
| AUD-DUP-001 | Duplicate records | 5 duplicate parcel rows |
| AUD-SPLIT-001 | Split contamination | P00016 appears in train and test |
| AUD-PREPROC-001 | Global preprocessing fit | Scaler fitted before splitting; evaluation parcels included |

The legacy model's 100% accuracy is INVALID and must not be
compared directly with the corrected evaluation.

## Repair

- Chronological, parcel-disjoint splitting
- Removal of duplicate parcel rows before model fitting/evaluation
- Only pre-dispatch features used
- Preprocessing fitted within the training pipeline
- Separate development and final holdout evaluation

The automated repaired audit passed all five existing checks.

## Evidence

- reports/legacy_audit.json
- reports/repaired_audit.json
- evaluations/splits/v1.json
- tests/test_audit_workflow.py
- tests/test_split_evidence.py

## Limitations

The experiment uses synthetic data.
The audit checks demonstrate the planted failures but do not
constitute a general-purpose automated ML security auditor.
