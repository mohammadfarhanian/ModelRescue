# ModelRescue — Demonstration Guide

ModelRescue investigates and repairs an intentionally flawed
synthetic delivery-delay prediction pipeline.

## 1. Reproduce the invalid pipeline audit

PYTHONPATH=src python scripts/run_audit.py \
  --mode legacy --out reports/legacy_audit.json

The audit demonstrates:
- Target leakage
- Duplicate parcel records
- Train/test contamination
- Preprocessing fitted outside training

The legacy 100% accuracy is invalid.

## 2. Verify the repaired pipeline

PYTHONPATH=src python scripts/run_audit.py \
  --mode repaired --out reports/repaired_audit.json

The repaired pipeline uses:
- Parcel-disjoint chronological splitting
- Pre-dispatch features only
- Training-only preprocessing
- Duplicate removal

## 3. Review model performance

See:
- docs/model_card_v1.md
- reports/final_holdout.json
- evaluations/v1/manifest.json

The v1 model achieves ROC-AUC 0.8935 on the frozen
synthetic final holdout.

## 4. Start the API

docker compose up -d

Open:
http://127.0.0.1:8002/docs

## 5. Demonstrate monitoring

PYTHONPATH=src python scripts/run_monitor.py \
  --scenario baseline --out reports/monitor_baseline.json

PYTHONPATH=src python scripts/run_monitor.py \
  --scenario shifted --out reports/monitor_shift.json

The shifted scenario detects distance drift and an
unknown depot category.

## 6. Demonstrate rollback

Two distinct models are available:
- v1: Logistic Regression
- demo-dummy-v0: DummyClassifier

The rollback endpoint requires an operator token.
Rollback is disabled by default.

## Limitations

- Synthetic data only
- No real-world performance claims
- Dummy model is for recovery demonstrations, not production
- Monitoring measures input drift, not prediction accuracy
- Local demonstration, not a production-ready service
