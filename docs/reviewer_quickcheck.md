# Reviewer instructions — exact commands and interpretation

The project is a **synthetic demonstration**. It is **not MMD-accepted or full-spec accepted** yet; see `reports/release_acceptance.md` and `reports/defect_resolution_ledger.md`.

## One-command pinned local check

From the root of a clean extracted package or checkout with Python/uv available:

    bash scripts/review_package.sh

This installs the locked environment, validates **Python 3.14.8 / sklearn 1.9.1**, runs the full suite, checks all ten historical v1 checksum entries, replays the already evaluated v1 metrics without overwriting them, and exercises the live temporary HTTP demo including fault injection and rollback. Raw text and JSON are stored under `evidence/owner_review/` (local records; not automatically published).

## Collect pinned runtime + disposable Docker evidence in one command

On the owner's **Ubuntu host** (not in this reviewer container), run:

    bash scripts/collect_mmd_evidence.sh

This first checks `uv.lock` in **locked** mode and verifies the pinned runtime, then performs the read-only tests, v1 replay, 20-step HTTP E2E, and an **isolated temporary Compose project** (with a unique disposable volume and automatically selected localhost host port). It checks real HTTP inference, monitoring, unauthorized/authorized rollback and restart, and a predeclared **120-request / concurrency 4 / zero errors / p95 < 1000 ms** local demo gate. Evidence goes under `evidence/mmd_runs/<run-id>/` and the script removes **only its own ephemeral Compose resources**. Never record an operator token. The project license, recording and genuine GitHub CI evidence remain separate owner tasks.

## Docker container and performance proof

For a manual smoke, ensure port 8002 is available (the evidence collector above doesn't need this):

    export MODELRESCUE_OPERATOR_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
    docker compose up --build -d
    PYTHONPATH=src:. uv run --frozen python scripts/wait_for_ready.py
    PYTHONPATH=src:. uv run --frozen python scripts/smoke_docker.py --out evidence/owner_review/docker-smoke.json
    PYTHONPATH=src:. uv run --frozen python scripts/benchmark_api.py --requests 120 --concurrency 4 --out evidence/owner_review/docker-benchmark.json
    docker compose ps

The smoke script switches only among the *existing approved* v1 and dummy fallback, checks disabled/wrong authorization, tests restart persistence, and restores v1. **Do not run it against a production service.** A previously persistent local Docker pointer can affect initial state; use a separately isolated Compose project if you need strict cold checkout proof. Never delete a volume containing user work; a clean disposable CI machine can use `docker compose down -v` after testing.

**Predeclared local-demo performance gate:** 120 requests, concurrency 4, 5 warmups, zero request errors, measured p95 under 1000 ms. Record OS, runtime, machine and observations; this is NOT a production SLA. The updated CI workflow performs these checks automatically when actually run on GitHub.

## Manual review obligations

- Obtain and review the **genuine GitHub Actions job URL**, log and artifact; the YAML file by itself is not proof.
- Select/approve a legal `LICENSE` and confirm dataset, code and artifact rights before public distribution.
- Make and review the real two-minute screen recording (see `docs/recording_checklist.md`) and check no secrets or real IDs are shown.
- Decide explicitly whether v2 scientific and data-scale full-spec deliverables are in scope. No silent CatBoost/20k–80k waiver.

Do not call the demo MMD/full-spec accepted until the corresponding review gates are actually verified.
