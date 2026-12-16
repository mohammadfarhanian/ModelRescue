# ModelRescue

[![ModelRescue CI](https://github.com/mohammadfarhanian/ModelRescue/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mohammadfarhanian/ModelRescue/actions/workflows/ci.yml)

**Machine learning auditing, leakage prevention and reliable model serving.**

ModelRescue is a reproducible synthetic case study: diagnose an apparently perfect but invalid delivery-delay model, repair the evaluation protocol, and deliver a validated prediction API with input-drift diagnostics and controlled model recovery.

Python · scikit-learn · FastAPI · Pydantic · Docker · pytest · Ruff · uv

## The problem and repair

| Planted defect | Repair or control |
|---|---|
| Post-outcome target leakage (`final_status`) | Seven pre-dispatch features, enforced at inference |
| Duplicate parcels across partitions | Parcel-disjoint evaluation |
| Random row-level split | Chronological partitioning |
| Global-fit preprocessing | Training-only preprocessing in an sklearn pipeline |

The legacy DecisionTree's apparent 100% accuracy is **invalid**, primarily because it sees post-delivery information. The global-fit preprocessing defect is demonstrated separately; the individual effects of the other defects on that score were not isolated.

## Historical evaluation

1,000 unique synthetic parcels, seed 2026: **600 training / 200 development / 200 historical holdout**. Logistic Regression was selected using development metrics.

| Metric | Dummy (development) | Logistic Regression (development) | Logistic Regression (holdout) |
|---|---:|---:|---:|
| Accuracy | 0.7750 | 0.8150 | 0.8300 |
| Average precision | 0.2250 | 0.6147 | 0.6671 |
| ROC-AUC | 0.5000 | 0.8589 | 0.8935 |
| Brier score (lower is better) | 0.1744 | 0.1255 | 0.1094 |

![Historical v1 ROC and precision–recall curves](docs/figures/02_roc_precision_recall.png)

At the historical threshold of 0.5, late-delivery precision is **68.42%**, recall **54.17%**, F1 **60.47%**, and specificity **92.11%**. The model missed 22 of 48 late deliveries. Strong ranking and accuracy alone do not establish operational suitability.

[Confusion matrix](docs/figures/01_confusion_matrix.png) · [Reliability diagram](docs/figures/03_reliability.png) · [Model card](docs/model_card_v1.md) · [Figure provenance](docs/figures/manifest.json)

These are already-viewed synthetic holdout results, not a new blind evaluation. They are not directly comparable with the invalid legacy score. The frozen model has not been retrained during portfolio cleanup.

## Architecture

```mermaid
flowchart TD
    A[Synthetic delivery data] --> B[Forensic audit]
    B --> C[Chronological parcel-disjoint evaluation]
    C --> D[Frozen Logistic Regression v1]
    D --> E[Trusted artifact registry]
    E --> F[Verified active model snapshot]
    G[Shared input contract] --> H[Validated FastAPI prediction]
    F --> H
    I[Authorized operator] --> F
    J[Synthetic training-reference windows] --> K[Independent drift diagnostics]
```

[Detailed architecture](docs/architecture.md) · [Engineering decisions](docs/decisions.md)

## Live API demonstration

Shared validation protects HTTP and direct Python inference. Trusted model and metadata hashes, feature ordering, binary classes and probability outputs are checked. Concurrent activation preserves in-flight predictor snapshots; failed activation preserves the previous serving model.

![Successful live FastAPI prediction](docs/media/02_api_prediction.png)

| Endpoint | Purpose |
|---|---|
| `GET /health` | Process liveness |
| `GET /ready` | Verified model readiness |
| `GET /v1/models/current` | Active approved model |
| `POST /v1/predict-delay` | Validated delay probability |
| `GET /v1/audit-findings` | Aggregate forensic findings |
| `POST /v1/monitor/run` | Synthetic drift scenarios |
| `POST /v1/models/rollback` | Authorized model switching |

[Readiness](docs/media/01_api_readiness.png) · [Forbidden feature rejection (422)](docs/media/03_api_leakage_rejection.png) · [Live monitoring response](docs/media/04_api_monitoring.png)

## Input drift

![Measured synthetic input drift](docs/figures/04_input_drift.png)

The monitor reports mean shift, KS distance, categorical total variation distance, unseen categories and missingness, with explicit alert reasons. It uses predefined training-reference windows associated with v1, not live prediction traffic. No outcome labels, automatic retraining or rollback are used. Input drift is not proof of reduced accuracy.

## Quick start

Requires Docker with Compose and Python 3 for the readiness helper. From the repository root:

```bash
docker compose up --build -d
python3 -m scripts.wait_for_ready
```

Open Swagger at http://127.0.0.1:8002/docs or send a prediction:

```bash
curl --fail-with-body -X POST http://127.0.0.1:8002/v1/predict-delay \
  -H 'Content-Type: application/json' \
  -d '{"depot_id":"D01","service_level":"standard","planned_distance_km":12.5,"parcel_weight_kg":2.0,"promised_duration_min":180,"dispatch_hour":10,"dispatch_weekday":2}'
```

Stop with `docker compose down`. Rollback is disabled without an operator token. See the [startup guide](docs/startup.md) and [operator runbook](docs/operator_runbook.md) for local uv and recovery workflows.

## Verification and reproducibility

Local engineering verification on December 16, 2026:

| Check | Result |
|---|---:|
| Automated regression tests | 191 passed |
| Live HTTP end-to-end checks | 20 passed |
| Docker HTTP checks, rollback and restart | 15 passed |
| Historical SHA-256 checks | 10 verified |
| Ruff lint and formatting | Passed |
| Local Docker benchmark (120 requests, concurrency 4) | 0 errors; p95 16.58 ms |

The benchmark is an observed local synthetic workload, not a production SLA. See [release verification](reports/release_acceptance.md) for revision-specific evidence and remaining gates.

Python 3.14.8 and scikit-learn 1.9.1 are pinned through uv. With uv installed:

```bash
bash scripts/review_package.sh
bash scripts/collect_mmd_evidence.sh  # isolated Docker verification
```

Regenerate historical figures without retraining:

```bash
uv sync --locked --group visuals
FIGURES_OUT="$(mktemp -d)"
PYTHONPATH=src:. uv run --frozen --group visuals python scripts/plot_evaluation.py --out "$FIGURES_OUT/figures"
```

[Engineering evidence](evidence/release/) · [Historical manifest](evaluations/v1/manifest.json) · [Reviewer quickcheck](docs/reviewer_quickcheck.md)

## Repository structure

```text
src/modelrescue/  ML auditing, inference, monitoring and API
scripts/          Training, evaluation and verification utilities
tests/            Unit, contract and integration tests
artifacts/        Frozen approved model artifacts
configs/          Trusted model registry
evaluations/      Historical evaluation provenance
evidence/         Recorded engineering verification
reports/          Scientific findings and release verification
docs/             Architecture, figures and operating guides
```

## Scope and limitations

This is a synthetic educational and portfolio project, not a real client engagement or production delivery service. Historical results are frozen; drift thresholds are demonstration-only, and the dummy fallback is an educational example. Trusted Joblib artifacts must not be replaced with untrusted files.

[Forensic case study](docs/case_study.md) · [Known limitations](KNOWN_LIMITATIONS.md) · [Data rights and provenance](docs/data_rights_and_provenance.md)
