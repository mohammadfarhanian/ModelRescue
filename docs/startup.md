# Startup guide

ModelRescue is a synthetic local demonstration. The environment is locked to Python 3.14.8 and scikit-learn 1.9.1.

## Docker Compose

From the repository root with Docker, Compose and Python 3 installed:

```bash
docker compose up --build -d
python3 -m scripts.wait_for_ready
curl --fail-with-body http://127.0.0.1:8002/ready
```

Open http://127.0.0.1:8002/docs for interactive Swagger documentation. Port 8002 is bound to localhost; it maps to internal port 8000. `/health` confirms process liveness, while `/ready` confirms a verified model. If the port is occupied, set `MODELRESCUE_HOST_PORT` and pass the corresponding `--base-url` to the readiness helper.

Stop with `docker compose down` (without `-v` to retain the active pointer volume). Rollback is disabled unless an operator token is configured. See the [operator runbook](operator_runbook.md).

## Local uv alternative

```bash
uv sync --locked
export MODELRESCUE_APPROVED_MODELS=configs/approved_models.json
export MODELRESCUE_VERSIONS_DIR=artifacts/versions
export MODELRESCUE_ACTIVE_POINTER=.runtime/local_active_model.json
PYTHONPATH=src:. uv run --frozen uvicorn modelrescue.api:app --host 127.0.0.1 --port 8000
```

In another terminal, open http://127.0.0.1:8000/docs and check `/ready`. Stop the local server with Ctrl+C. Do not expose this service directly to the internet.

## Prediction and monitoring

Docker examples:

```bash
curl --fail-with-body -X POST http://127.0.0.1:8002/v1/predict-delay \
  -H 'Content-Type: application/json' \
  -d '{"depot_id":"D01","service_level":"standard","planned_distance_km":12.5,"parcel_weight_kg":2.0,"promised_duration_min":180,"dispatch_hour":10,"dispatch_weekday":2}'

curl --fail-with-body -X POST http://127.0.0.1:8002/v1/monitor/run \
  -H 'Content-Type: application/json' -d '{"scenario":"shifted"}'
```

Adding `final_status` to the prediction request produces HTTP 422. The four monitoring scenarios are `baseline`, `shifted`, `frequency_shift` and `numeric_missing`. The monitor observes predefined synthetic input changes, not actual degradation in prediction accuracy.

## Verification

```bash
bash scripts/review_package.sh
bash scripts/collect_mmd_evidence.sh
```

The second command requires Docker and uses an isolated Compose project and disposable state volume. See [reviewer quickcheck](reviewer_quickcheck.md). Neither workflow retrains v1. New training requires explicit candidate version and output directory; see the training script help. Never overwrite archived v1 or publish operator tokens.
