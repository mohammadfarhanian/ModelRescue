# Two-minute ModelRescue synthetic forensic walkthrough

Follow [startup](startup.md) for Docker or local uv. The whole live-HTTP demonstration is executable with one command from the repository root:

    DEMO_OUT="$(mktemp -d)"
    PYTHONPATH=src:. uv run --frozen python scripts/run_e2e_demo.py --out "$DEMO_OUT/e2e.json"

This runs with a temporary verified model-copy directory and fresh active-state pointer, tests both intentionally invalid and repaired paths, replays **already evaluated** historical v1 metrics, sends genuine API requests, checks monitoring alerts, tests unauthorized/unapproved/tampered activation, switches to an educational dummy fallback, restores v1 and verifies restart persistence. It never retrains or overwrites frozen v1.

To inspect local Docker:

    docker compose up --build -d
    curl --fail-with-body http://127.0.0.1:8002/ready

Read [case study](case_study.md) and [architecture diagrams](architecture.md). For a genuine video follow [recording checklist](recording_checklist.md); **no recording is supplied** until captured by the owner. All data are synthetic; 100% legacy is INVALID and 83% v1 comes from a different, already-viewed evaluation protocol.
