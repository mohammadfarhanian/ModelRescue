#!/usr/bin/env bash
# Read-only local review: does not train or overwrite the archived v1 model.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p evidence/owner_review

uv sync --frozen
PYTHONPATH=src:. uv run --frozen python - <<'PY'
import platform, sklearn
assert platform.python_version() == '3.14.8', platform.python_version()
assert sklearn.__version__ == '1.9.1', sklearn.__version__
print('PASS: pinned Python 3.14.8 and sklearn 1.9.1')
PY

PYTHONPATH=src:. uv run --frozen python -m pytest -q 2>&1 | tee evidence/owner_review/pytest.txt
PYTHONPATH=src:. uv run --frozen python scripts/verify_v1_history.py | tee evidence/owner_review/v1_history.txt
PYTHONPATH=src:. uv run --frozen python scripts/verify_holdout.py --out evidence/owner_review/holdout_replay.json
PYTHONPATH=src:. uv run --frozen python scripts/run_e2e_demo.py --out evidence/owner_review/e2e.json

printf '\nPASS: pinned local technical tests; Docker, remote CI, owner license and recording still require separate evidence.\n'
