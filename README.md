# ModelRescue

**Detecting and fixing data leakage in a machine learning pipeline.**

ModelRescue is a reproducible ML case study using synthetic parcel
delivery data. It demonstrates how a model can achieve misleading
results through target leakage, duplicated records, and invalid
train/test splitting — and how to repair the evaluation process.

## The problem

The intentionally flawed legacy model:
- Uses `final_status`, which is unavailable before delivery.
- Allows duplicate parcel records across train and test.
- Uses a row-level random split.
- Reports misleading 100% accuracy.

That legacy score is invalid and is **not directly comparable**
to the corrected model's results.

## The solution

- Audit forbidden features and duplicate parcels.
- Split data chronologically by unique parcel ID.
- Use only pre-dispatch information.
- Fit preprocessing inside an sklearn Pipeline.
- Compare DummyClassifier with Logistic Regression.
- Reserve a final holdout for one-time evaluation.
- Save the trained model and expose it through FastAPI.
- Demonstrate simple input drift detection and manual rollback.

## Results

Dataset: 1,000 unique synthetic parcels, seed 2026.

| Metric | Dummy (Dev) | Logistic (Dev) | Logistic (Final Holdout) |
|---|---:|---:|---:|
| Accuracy | 0.7750 | 0.8150 | 0.8300 |
| Average Precision | 0.2250 | 0.6147 | 0.6671 |
| ROC-AUC | 0.5000 | 0.8589 | 0.8935 |
| Brier (lower is better) | 0.1744 | 0.1255 | 0.1094 |

Final holdout: 200 parcels,
including 48 late deliveries.

Confusion matrix: TP=26, FP=12,
TN=140, FN=22.

Full result: `reports/final_holdout.json`

**Limitations:** Data is synthetic. These metrics do not
establish performance on real-world delivery operations.

## Run locally

Requires Python 3.14 and uv.

```bash
uv venv
uv pip install -r requirements.txt
PYTHONPATH=src python -m pytest -q
```

Train a model:

```bash
PYTHONPATH=src python scripts/train.py
```

Start the prediction API:

```bash
PYTHONPATH=src uvicorn modelrescue.api:app --port 8000
```

Open `http://127.0.0.1:8000/docs` to try predictions.

The API exposes:
- `GET /health`
- `POST /predict`

## Model inputs

The model accepts only these pre-dispatch features:

- depot_id
- service_level
- planned_distance_km
- parcel_weight_kg
- promised_duration_min
- dispatch_hour
- dispatch_weekday

## Project structure

- `src/modelrescue/data.py` — synthetic data generation
- `src/modelrescue/legacy.py` — intentionally invalid model
- `src/modelrescue/audit.py` — leakage and duplicate audit
- `src/modelrescue/modeling.py` — corrected splitting and models
- `src/modelrescue/predictor.py` — saved-model inference
- `src/modelrescue/api.py` — FastAPI service
- `src/modelrescue/monitoring.py` — basic input drift checks
- `scripts/` — training and final evaluation
- `tests/` — automated tests
- `docs/decisions.md` — engineering decisions

## Scope

This is an educational ML auditing project, not a
production delivery prediction service.

Model rollback is manual. Drift monitoring is basic,
and there is no automated retraining system.
