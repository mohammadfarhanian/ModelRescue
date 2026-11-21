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

## Quick start — Docker (recommended)

```bash
docker compose up --build -d
python scripts/wait_for_ready.py
curl --fail-with-body http://127.0.0.1:8002/ready
```

The readiness helper retries while the container boots and fails with a clear timeout. See the [full startup guide](docs/startup.md)
for Docker, direct Python 3.14/uv, API examples, trusted registry and shutdown.

Run the pinned local reviewer check with one command:

```bash
bash scripts/review_package.sh
```

For exact external Docker/CI checks, see [reviewer quickcheck](docs/reviewer_quickcheck.md).

For one-command **pinned and isolated Docker evidence**, run `bash scripts/collect_mmd_evidence.sh` on an Ubuntu machine with Docker. See [limitations](KNOWN_LIMITATIONS.md) and the [proposed MMD scope decision](docs/scope_decision_mmd.md) (approval pending).

**Never** run `python scripts/train.py` without explicitly named *new* candidate
arguments. Frozen v1 and its historical holdout must remain unchanged.
Use [candidate inspection](scripts/check_candidate.py) for development-only
artifacts; this does **not** approve them for serving.

See the [forensic case study](docs/case_study.md), [architecture](docs/architecture.md),
[operator runbook](docs/operator_runbook.md), and [release acceptance](reports/release_acceptance.md).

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

## For clients and independent reviewers

- [Client-facing project summary](docs/upwork_portfolio.md)
- [Final acceptance checklist](docs/finish_checklist.md)
- [Recording guide](docs/recording_checklist.md)

**Publication status:** not yet accepted for public client-facing release; genuine CI,
Docker/host evidence, the owner-selected license and a real recording remain required.
