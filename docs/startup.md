# ModelRescue — Startup Guide

This is a synthetic ML demonstration, not a production service.

## Docker (recommended)

From the project root:

    docker compose up --build -d
    docker compose ps

Wait for the container to become healthy.

    curl -fsS http://127.0.0.1:8002/health
    curl -fsS http://127.0.0.1:8002/ready

Stop with:

    docker compose down

Host port: 8002. Container port: 8000.

## Local Python / uv

Requirements: Python 3.14 and uv.

    uv sync --frozen
    export MODELRESCUE_APPROVED_MODELS=configs/approved_models.json
    export MODELRESCUE_VERSIONS_DIR=artifacts/versions
    export MODELRESCUE_ACTIVE_POINTER=.runtime/local_active_model.json
    PYTHONPATH=src uv run --frozen uvicorn modelrescue.api:app --host 127.0.0.1 --port 8000

Check readiness in a second terminal:

    curl -fsS http://127.0.0.1:8000/ready

Stop the Python server with Ctrl+C.

## API

- GET /health — process liveness
- GET /ready — approved model readiness
- POST /v1/predict-delay — prediction
- GET /v1/audit-findings — synthetic forensic findings
- POST /v1/monitor/run — synthetic monitoring scenarios
- GET /v1/models/current — active model
- POST /v1/models/rollback — protected operator action
- POST /predict — deprecated compatibility endpoint

## Monitoring

Supported scenarios: baseline, shifted, frequency_shift, numeric_missing.

Drift alerts do not prove a loss of predictive accuracy.

## Security and historical integrity

The demonstration binds to localhost.
Untrusted model artifacts must not be loaded.
Rollback requires MODELRESCUE_OPERATOR_TOKEN.
Never publish operator tokens.
The demo-dummy-v0 fallback is not a validated replacement.

Verify frozen v1:

    PYTHONPATH=src uv run --frozen python scripts/verify_v1_history.py

Never overwrite archived model files or historical holdout results.
