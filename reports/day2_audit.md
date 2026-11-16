# ModelRescue — Day 2 Forensic Audit

## Dataset
- Synthetic data, seed: 2026
- Total rows: 55
- Unique parcels: 50

## Findings

### 1. Target leakage — CRITICAL
Forbidden features: ['final_status']

The legacy model uses post-delivery information.
Reported accuracy: 100.0% — INVALID.

### 2. Duplicate parcel records — HIGH
Repeated parcel IDs: 5

### 3. Train/test contamination — HIGH
Training rows: 41
Testing rows: 14
Shared parcel IDs: ['P00016']

## Root causes
1. A post-outcome field was selected as a model input.
2. Synthetic data contains duplicated parcels.
3. Random row-level splitting ignores parcel identity.

## Required corrections
- Exclude all post-outcome prediction features.
- Ensure train/test parcel IDs are disjoint.
- Evaluate using only permitted prediction-time features.

## Limitations
The invalid 100% score is explained by direct target leakage.
The separate contribution of duplicate overlap was not measured.
No corrected-model performance is claimed.

## Reproduction
Run from the project root:

    PYTHONPATH=src python -m pytest -q tests/test_audit.py
    PYTHONPATH=src python -m pytest -q tests/test_legacy.py
