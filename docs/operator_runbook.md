# Local operator runbook — approved model switching

This runbook is for a **synthetic, localhost-only** demonstration; `demo-dummy-v0` is a deliberately weak teaching fallback, **not** a scientifically validated replacement.

## Start and inspect

From the project root (with Docker installed):

    docker compose up --build -d
    docker compose ps
    curl -fsS http://127.0.0.1:8002/health
    curl -fsS http://127.0.0.1:8002/ready
    curl -fsS http://127.0.0.1:8002/v1/models/current

`/health=200` means the process is alive; only `/ready=200` confirms a trusted model is loaded. On corrupted/unknown pointer, readiness must return 503 rather than silently choosing another model. Investigate with `docker compose logs --tail=60 api` (remove secrets before sharing).

## Enable rollback only when demonstrating

On your own machine, choose a secret interactively **before** `docker compose up` (do not paste a fixed token into the repository):

    read -rs -p 'Demo operator token: ' MODELRESCUE_OPERATOR_TOKEN; echo
    export MODELRESCUE_OPERATOR_TOKEN
    docker compose up -d --force-recreate

In the **same shell**:

    curl --fail-with-body -X POST http://127.0.0.1:8002/v1/models/rollback \
      -H "Authorization: Bearer $MODELRESCUE_OPERATOR_TOKEN" \
      -H 'Content-Type: application/json' \
      -d '{"target_version":"demo-dummy-v0"}'

Verify the version in `GET /v1/models/current` and `POST /v1/predict-delay`. Repeat with `"target_version":"v1"` to restore. Restart the container with `docker compose restart api` and check that the pointer persisted. Do **not** run `docker compose down -v` during this test; it deletes the demo pointer volume.

## Failure and recovery decisions

- No token: rollback intentionally returns HTTP 503 (disabled); wrong/missing bearer token: HTTP 401.
- Target absent from the trusted registry: HTTP 422. Target hash/schema mismatch: HTTP 503; current model should remain active.
- If active artifact fails on restart, `/ready` returns HTTP 503. Do not silently fall back. With a configured token, deliberately activate another **verified** allowed version; otherwise stop the service and inspect trusted files/configuration.
- Never patch a `.joblib` file or edit the approved hash registry as an emergency workaround. Treat unexpected hashes as an incident; restore reviewed bytes.
- Stop with `docker compose down`. Leave volume intact for restart tests. Disable token in subsequent clean deployments by unsetting the environment variable and recreating the service.

For automated safe fault injection, run `PYTHONPATH=src:. uv run --frozen python scripts/run_e2e_demo.py`. It tests tampering on a **temporary copy** and verifies that historical v1 files were not changed.
