"""Read-only verification of frozen v1 historical evidence."""

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# The original training script was archived before its safety fix.
ARCHIVED_SOURCES = {
    "scripts/train.py": "evaluations/v1/historical_sources/train.py",
}


def verify_v1_history(root: Path = ROOT) -> int:
    manifest_path = root / "evaluations/v1/manifest.json"
    manifest = json.loads(manifest_path.read_text())
    checksums = manifest["sha256"]

    failures = []

    for original_path, expected_hash in checksums.items():
        verification_path = ARCHIVED_SOURCES.get(
            original_path, original_path
        )
        path = root / verification_path

        if not path.is_file():
            failures.append(f"MISSING: {verification_path}")
            continue

        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()

        if actual_hash != expected_hash:
            failures.append(f"HASH MISMATCH: {verification_path}")
            continue

        label = "ARCHIVED" if verification_path != original_path else "PASS"
        print(f"{label}: {original_path}")

    if failures:
        raise RuntimeError("\n".join(failures))

    print(f"\nPASS: {len(checksums)} historical checksums verified")
    return len(checksums)


if __name__ == "__main__":
    verify_v1_history()
