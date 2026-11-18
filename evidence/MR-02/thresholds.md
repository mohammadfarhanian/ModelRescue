# MR-02 — Synthetic input monitoring

The monitor compares pre-dispatch input features only.
Outcome labels are not available.

Detection rules:
- Numerical standardized mean shift: > 1.0
- Numerical KS distance: > 0.30
- Categorical total variation distance: > 0.25
- Missingness-rate difference: > 0.10
- Previously unseen category: alert

Validation:
- Empty or single-row windows: rejected
- Missing required columns: rejected
- Nonfinite numerical values: rejected
- Invalid categorical types: rejected
- Entirely missing reference features: rejected

These are demonstration thresholds, not statistically calibrated
production limits. Small windows can yield unreliable drift estimates.

Detected input drift does not establish degraded model accuracy.
All scenarios and data are synthetic.
