# ModelRescue — Model Card v1

## Purpose
Predict the probability that a synthetic parcel delivery will be late,
using information available before dispatch.

## Model
Logistic Regression with OneHotEncoder and StandardScaler,
trained using a scikit-learn Pipeline.

## Dataset
- 1,000 unique synthetic parcels
- Seed: 2026
- 600 training / 200 development / 200 final holdout
- Chronological parcel-disjoint split

## Final holdout performance

| Metric | Value |
|---|---:|
| Accuracy | 0.8300 |
| Average Precision | 0.6671 |
| ROC-AUC | 0.8935 |
| Brier score | 0.1094 |

Confusion matrix: TN=140, FP=12, FN=22, TP=26.
Classification threshold: 0.5.

## Important decisions
- Logistic Regression selected using development results
- No additional calibration applied
- CatBoost deferred to avoid unnecessary model complexity
- Historical final holdout results frozen
- No tuning based on final holdout labels

## Limitations
- Synthetic data only; no real-world validation
- Late-delivery recall: 26/48 = 54.2%
- Not suitable for production delivery decisions
- Drift detection does not establish accuracy degradation

## Evidence
- reports/final_holdout.json
- artifacts/metadata.json
- evaluations/v1/manifest.json
- evaluations/splits/v1.json
