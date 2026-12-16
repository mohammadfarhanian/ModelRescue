# ModelRescue startup — synthetic local demonstration

**Primary supported path: Docker Compose.** The runtime is bound to localhost. Python 3.14 and scikit-learn 1.9.1 are pinned in `.python-version` and `uv.lock`.

## Docker

From the repository root:

    docker compose up --build -d
    python scripts/wait_for_ready.py
    docker compose ps

The readiness helper waits for the approved v1 model (not just process startup). Check:

    curl --fail-with-body http://127.0.0.1:8002/health
    curl --fail-with-body http://127.0.0.1:8002/ready
    curl --fail-with-body http://127.0.0.1:8002/v1/models/current

Host port 8002 maps to internal port 8000. `/health` checks process liveness; `/ready` requires a verified approved model. Stop with `docker compose down` (without `-v` if preserving rollback pointer state).

## Direct Python/uv alternative

Install uv and Python 3.14. From the repository root:

    uv sync --locked
    export MODELRESCUE_APPROVED_MODELS=configs/approved_models.json
    export MODELRESCUE_VERSIONS_DIR=artifacts/versions
    export MODELRESCUE_ACTIVE_POINTER=.runtime/local_active_model.json
    PYTHONPATH=src uv run --frozen uvicorn modelrescue.api:app --host 127.0.0.1 --port 8000

Use a second terminal to check `http://127.0.0.1:8000/ready`. Stop with Ctrl+C. Avoid starting without a trusted registry; process liveness is not readiness. The service is **not** designed for public internet hosting.

## Predict (Docker example)

    curl --fail-with-body -X POST http://127.0.0.1:8002/v1/predict-delay \
      -H 'Content-Type: application/json' \
      -d '{"depot_id":"D01","service_level":"standard","planned_distance_km":12.5,"parcel_weight_kg":2.0,"promised_duration_min":180,"dispatch_hour":10,"dispatch_weekday":2}'

For negative input coverage add `"final_status":"late"` to the JSON and expect **422**.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Process alive |
| GET | `/ready` | Approved model ready |
| GET | `/v1/models/current` | Active approved model and checksum |
| POST | `/v1/predict-delay` | Canonical seven-input prediction |
| POST | `/predict` | Deprecated legacy response shape |
| GET | `/v1/audit-findings` | Aggregate synthetic audit findings |
| POST | `/v1/monitor/run` | Bounded synthetic input drift scenarios |
| POST | `/v1/models/rollback` | Operator-only approved version switch |

Drift scenarios: `baseline`, `shifted`, `frequency_shift`, `numeric_missing`. Example:

    curl --fail-with-body -X POST http://127.0.0.1:8002/v1/monitor/run \
      -H 'Content-Type: application/json' -d '{"scenario":"frequency_shift"}'

The monitor observes unlabeled input distribution shifts, **not** observed predictive accuracy degradation.

## Independent verification (read-only)

    PYTHONPATH=src:. uv run --frozen python scripts/verify_v1_history.py
    PYTHONPATH=src:. uv run --frozen python scripts/verify_holdout.py
    DEMO_OUT="$(mktemp -d)"
    PYTHONPATH=src:. uv run --frozen python scripts/run_e2e_demo.py --out "$DEMO_OUT/e2e.json"
    PYTHONPATH=src:. uv run --frozen python -m pytest -q

Do **not** run `scripts/train.py` without explicit new `--output-dir` and `--model-version`; only new unapproved candidates may be created. The archived v1 final holdout is already evaluated. See [operator runbook](operator_runbook.md), [privacy](privacy_security.md), and [rights ledger](data_rights_and_provenance.md). Rollback remains disabled without the optional `MODELRESCUE_OPERATOR_TOKEN` in the operator's own environment; never publish real tokens.
