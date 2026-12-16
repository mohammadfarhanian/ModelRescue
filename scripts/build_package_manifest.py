"""Regenerate the release ZIP's file inventory without touching archived v1.

Run after an intentional, reviewed source/docs/media change, before zipping.
Unlike the historical evaluations/v1/manifest.json, this inventory describes
only the *current* release contents and is expected to change per release.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = {
    ".git",
    ".venv",
    ".runtime",
    ".pytest_cache",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
}
EXCLUDED_PREFIXES = (
    "evidence/mmd_runs/",
    "evidence/owner_review/",
    "evidence/ci-run/",
    "artifacts/candidates/",
)
EXCLUDED_FILES = {
    "reports/package_manifest.json",
    "evaluations/performance/local_http.json",
}
EXCLUDED_SUFFIXES = {".zip", ".pyc", ".pem", ".key"}


def release_files(root: Path = ROOT):
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root).as_posix()
        if any(part in EXCLUDED_DIRS for part in path.relative_to(root).parts):
            continue
        if any(relative.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
            continue
        if relative in EXCLUDED_FILES or path.suffix in EXCLUDED_SUFFIXES:
            continue
        if path.name.startswith(".env") and path.name != ".env.example":
            continue
        yield relative, path


def main():
    inventory = {
        "format": "modelrescue-package-sha256-v1",
        "note": "SHA-256 for shipped files; self manifest excluded to avoid recursion.",
        "files_sha256": {
            relative: hashlib.sha256(path.read_bytes()).hexdigest()
            for relative, path in release_files()
        },
    }
    out = ROOT / "reports/package_manifest.json"
    out.write_text(json.dumps(inventory, indent=2) + "\n")
    print(f"Updated release inventory: {len(inventory['files_sha256'])} files")


if __name__ == "__main__":
    main()
