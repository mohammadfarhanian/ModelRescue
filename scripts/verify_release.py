"""Read-only technical gates and honest manual release blockers.

Use --strict to fail nonzero while owner/CI/recording obligations remain.
Does not present a green test suite as final product acceptance.
"""

import argparse
import json
import platform
from pathlib import Path

import sklearn

from scripts.verify_holdout import verify_holdout
from scripts.verify_v1_history import verify_v1_history

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    inventory = verify_v1_history()
    replay = verify_holdout()
    missing = []
    for filename in (
        "data/README.md",
        "docs/startup.md",
        "docs/operator_runbook.md",
        "docs/case_study.md",
        "docs/privacy_security.md",
        "docs/data_rights_and_provenance.md",
        "reports/release_acceptance.md",
        "scripts/run_e2e_demo.py",
        "uv.lock",
    ):
        if not (ROOT / filename).is_file():
            missing.append(filename)
    blockers = [
        "No independently verified pinned clean-checkout and live Docker/CI evidence in this package",
        "No actual genuine two-minute recording included",
        "No explicit owner-approved LICENSE",
        "Full-spec v2 protected stress/model-comparison requirements are not implemented",
    ]
    if missing:
        blockers.insert(0, f"Required files absent: {missing}")
    report = {
        "status": "NOT_ACCEPTED",
        "technical_history_hashes": inventory,
        "historical_holdout_replay": replay["status"],
        "runtime": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
        },
        "synthetic_only": True,
        "blockers": blockers,
    }
    print(json.dumps(report, indent=2))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n")
    if args.strict:
        raise SystemExit("Release blocked by unverified/manual acceptance requirements")


if __name__ == "__main__":
    main()
