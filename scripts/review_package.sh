#!/usr/bin/env bash
# Local verification without modifying historical model artifacts.
set -euo pipefail

cd "$(dirname "$0")/.."

mkdir -p evidence/owner_review
OUT="$(mktemp -d evidence/owner_review/run.XXXXXX)"

export PYTHONPATH=src:.

echo "Evidence directory: $OUT"

uv sync --locked
uv lock --check

uv run --frozen python - <<'PYTHON'
import platform
import sklearn
import scipy

assert platform.python_version() == "3.14.8"
assert sklearn.__version__ == "1.9.1"
assert scipy.__version__ == "1.18.1"

print("PASS: Pinned runtime")
PYTHON

uv run --frozen ruff check src scripts tests
uv run --frozen ruff format --check src scripts tests

uv run --frozen python -m pytest -q \
    2>&1 | tee "$OUT/pytest.txt"

uv run --frozen python scripts/verify_v1_history.py \
    | tee "$OUT/v1_history.txt"

uv run --frozen python scripts/verify_holdout.py \
    --out "$OUT/holdout_replay.json"

uv run --frozen python scripts/run_e2e_demo.py \
    --out "$OUT/e2e.json"

echo "PASS: Local engineering verification"
echo "Evidence: $OUT"
echo "Docker, remote CI and publication require separate review."
