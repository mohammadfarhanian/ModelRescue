"""Read-only inspection of a new, NOT APPROVED training candidate.

Do not use this script to activate/publish a model or to treat the archived
v1 development data as an untouched independent evaluation.
"""

import argparse
import hashlib
import json
from pathlib import Path


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_candidate(directory: Path) -> dict:
    directory = directory.resolve(strict=True)
    manifest = json.loads((directory / "manifest.json").read_text())
    metadata = json.loads((directory / "metadata.json").read_text())
    version = manifest["candidate_version"]
    if (
        not version
        or version in ("v1", "demo-dummy-v0")
        or metadata["model_version"] != version
        or manifest["approval_status"] != "UNAPPROVED"
    ):
        raise ValueError("Invalid or incorrectly designated candidate")
    for name, key in (
        ("model.joblib", "model_sha256"),
        ("metadata.json", "metadata_sha256"),
    ):
        if sha256(directory / name) != manifest[key]:
            raise ValueError(f"Candidate artifact digest mismatch: {name}")
    # Deliberately do not deserialize or automatically add the candidate
    # to the signed/reviewed allowlist.
    return {
        "status": "VERIFIED_UNAPPROVED",
        "candidate_version": version,
        "evaluation_protocol": manifest["evaluation_protocol"],
        "approved_for_serving": False,
        "model_sha256": manifest["model_sha256"],
        "metadata_sha256": manifest["metadata_sha256"],
        "note": "Approval requires a new protected evaluation and owner-reviewed registry change",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect_candidate(args.directory), indent=2))
