#!/usr/bin/env bash
# Collect actual pinned-environment and isolated Docker proof. Never trains v1.
# Requires uv, Python 3.14.8 availability, and Docker Compose.
set -euo pipefail
cd "$(dirname "$0")/.."

RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)-$$"
OUT="evidence/mmd_runs/$RUN_ID"
mkdir -p "$OUT"

# An isolated project avoids touching the user's existing modelrescue_state volume.
export COMPOSE_PROJECT_NAME="modelrescue_review_$$"
# Assign a free localhost host port; do not collide with an existing demo on 8002.
export MODELRESCUE_HOST_PORT="$(python3 scripts/allocate_demo_port.py)"
export MODELRESCUE_BASE_URL="http://127.0.0.1:$MODELRESCUE_HOST_PORT"
printf 'Isolated Compose project: %s; localhost port: %s\n' \
    "$COMPOSE_PROJECT_NAME" "$MODELRESCUE_HOST_PORT" > "$OUT/compose-target.txt"
export MODELRESCUE_OPERATOR_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
COMPOSE_STARTED=0
cleanup() {
    result=$?
    if [ "$COMPOSE_STARTED" = 1 ]; then
        docker compose logs --no-color --tail=120 api > "$OUT/docker-last-logs.txt" 2>&1 || true
        # Only remove volumes created under our unique, disposable Compose project.
        docker compose down -v > "$OUT/docker-cleanup.txt" 2>&1 || true
    fi
    unset MODELRESCUE_OPERATOR_TOKEN
    if [ "$result" -ne 0 ]; then
        printf 'FAILED: consult %s (pinned/Docker proof incomplete)\n' "$OUT" >&2
    fi
}
trap cleanup EXIT

# Actual environment facts, never invented benchmark/CI metadata.
{
    date -u +%Y-%m-%dT%H:%M:%SZ
    uname -a
    uv --version
    if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        git rev-parse HEAD
    else
        printf 'Git commit: not available in extracted ZIP\n'
    fi
    python3 - <<'PYINNER'
import os, platform
print('Host Python:', platform.python_version())
print('OS:', platform.platform())
print('Architecture:', platform.machine())
print('Logical CPUs:', os.cpu_count())
try:
    with open('/proc/meminfo') as f:
        print(next(f).strip())
except OSError:
    print('RAM: not available')
PYINNER
} > "$OUT/environment.txt"

# Reconcile pyproject with the lockfile, rather than silently accepting a stale lock.
uv sync --locked 2>&1 | tee "$OUT/uv-sync.txt"
PYTHONPATH=src:. uv run --locked python - <<'PYINNER' | tee "$OUT/pinned-versions.txt"
import platform, sklearn, scipy
assert platform.python_version() == '3.14.8', platform.python_version()
assert sklearn.__version__ == '1.9.1', sklearn.__version__
assert scipy.__version__ == '1.18.1', scipy.__version__
print('PINNED OK', platform.python_version(), sklearn.__version__, scipy.__version__)
PYINNER

PYTHONPATH=src:. uv run --locked python -m pytest -q 2>&1 | tee "$OUT/pytest.txt"
PYTHONPATH=src:. uv run --locked python scripts/verify_v1_history.py | tee "$OUT/v1-history.txt"
PYTHONPATH=src:. uv run --locked python scripts/verify_holdout.py --out "$OUT/holdout-replay.json" | tee "$OUT/holdout-replay.txt"
PYTHONPATH=src:. uv run --locked python scripts/run_e2e_demo.py --out "$OUT/local-e2e.json" | tee "$OUT/local-e2e.txt"

# Predeclared demo benchmark acceptance: 120 requests, concurrency 4,
# zero HTTP errors, measured p95 < 1000 ms. NOT a production SLA.
command -v docker >/dev/null || { echo 'BLOCKED: Docker not installed' >&2; exit 1; }
docker compose version > "$OUT/docker-version.txt"
COMPOSE_STARTED=1
docker compose up --build -d 2>&1 | tee "$OUT/docker-build.txt"
docker compose ps | tee "$OUT/docker-status.txt"
docker compose images > "$OUT/docker-images.txt"
# Record versions actually running INSIDE the built image, not just on the host.
docker compose exec -T api python - <<'PYINNER' | tee "$OUT/docker-runtime.txt"
import platform, sklearn, scipy
assert platform.python_version() == '3.14.8', platform.python_version()
assert sklearn.__version__ == '1.9.1', sklearn.__version__
assert scipy.__version__ == '1.18.1', scipy.__version__
print('DOCKER PINNED OK', platform.python_version(), sklearn.__version__, scipy.__version__)
PYINNER
PYTHONPATH=src:. uv run --locked python scripts/wait_for_ready.py \
    --base-url "$MODELRESCUE_BASE_URL" --out "$OUT/docker-readiness.json" \
    | tee "$OUT/docker-readiness.txt"
PYTHONPATH=src:. uv run --locked python scripts/smoke_docker.py \
    --base-url "$MODELRESCUE_BASE_URL" --out "$OUT/docker-smoke.json" | tee "$OUT/docker-smoke.txt"
PYTHONPATH=src:. uv run --locked python scripts/benchmark_api.py \
    --base-url "$MODELRESCUE_BASE_URL" --requests 120 --concurrency 4 \
    --out "$OUT/docker-benchmark.json" | tee "$OUT/docker-benchmark.txt"
PYTHONPATH=src:. uv run --locked python - "$OUT/docker-benchmark.json" <<'PYINNER' | tee "$OUT/benchmark-gate.txt"
import json, sys
r = json.load(open(sys.argv[1]))
assert r['requests'] == 120 and r['concurrency'] == 4
assert r['error_count'] == 0, r['error_count']
assert r['latency_ms']['p95'] < 1000, r['latency_ms']['p95']
print('PASS: 120 requests, concurrency 4, zero errors, measured p95 < 1000 ms')
PYINNER
PYTHONPATH=src:. uv run --locked python scripts/verify_v1_history.py > "$OUT/v1-history-after-docker.txt"

printf '\nPASS: pinned local and isolated Docker checks. Evidence: %s\n' "$OUT"
printf 'REMOTE CI, OWNER LICENSE/SCOPE APPROVAL, AND REAL VIDEO: NOT VERIFIED BY THIS SCRIPT\n'
