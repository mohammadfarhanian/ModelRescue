"""Verify the self-contained ZIP handoff file inventory (stdlib only)."""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "reports/package_manifest.json"


def main():
    inventory = json.loads(MANIFEST.read_text())
    for name, expected in inventory["files_sha256"].items():
        path = ROOT / name
        if not path.is_file():
            raise SystemExit(f"MISSING: {name}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"MISMATCH: {name}")
    print(
        f"PASS: {len(inventory['files_sha256'])} packaged files match SHA-256 inventory"
    )


if __name__ == "__main__":
    main()
