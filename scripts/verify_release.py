"""Check historical integrity and report outstanding release obligations."""

import argparse
import json
import platform
from pathlib import Path

import sklearn

from scripts.verify_holdout import verify_holdout
from scripts.verify_v1_history import verify_v1_history

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = (
    "README.md",
    "KNOWN_LIMITATIONS.md",
    "data/README.md",
    "docs/startup.md",
    "docs/operator_runbook.md",
    "docs/case_study.md",
    "docs/privacy_security.md",
    "docs/data_rights_and_provenance.md",
    "reports/release_acceptance.md",
    "scripts/run_e2e_demo.py",
    "uv.lock",
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    inventory = verify_v1_history()
    replay = verify_holdout()

    missing = [
        filename for filename in REQUIRED_FILES if not (ROOT / filename).is_file()
    ]

    report = {
        "status": "NOT_ACCEPTED",
        "scope": "historical_checks_and_manual_release_review",
        "synthetic_only": True,
        "technical_history_hashes": inventory,
        "historical_holdout_replay": replay["status"],
        "required_files_present": not missing,
        "missing_files": missing,
        "runtime": {
            "python": platform.python_version(),
            "scikit_learn": sklearn.__version__,
        },
        "historical_ci": (
            "https://github.com/mohammadfarhanian/ModelRescue/actions/runs/44922757668"
        ),
        "manual_review_required": [
            "Review final revision tests, Ruff and package inventory",
            "Review final revision Docker and remote CI evidence",
            "Review genuine demonstration media",
            "Confirm owner-approved licensing and redistribution rights",
            "Confirm commercial scope separately if required",
        ],
        "note": (
            "This command verifies historical integrity and metric replay. "
            "It does not independently verify every release gate or "
            "automatically authorize publication."
        ),
    }

    print(json.dumps(report, indent=2))

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n")

    if missing:
        raise SystemExit("Required release files missing")

    if args.strict:
        raise SystemExit("Final acceptance requires separate manual review")


if __name__ == "__main__":
    main()
