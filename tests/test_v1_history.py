import hashlib
import json
from pathlib import Path

import pytest

from scripts.verify_v1_history import verify_v1_history


def test_historical_v1_integrity():
    root = Path(__file__).resolve().parents[1]
    assert verify_v1_history(root) == 10


def test_verifier_detects_corruption(tmp_path):
    artifact = tmp_path / "artifacts/model.joblib"
    artifact.parent.mkdir(parents=True)
    artifact.write_bytes(b"original")

    manifest = tmp_path / "evaluations/v1/manifest.json"
    manifest.parent.mkdir(parents=True)

    manifest.write_text(
        json.dumps(
            {
                "sha256": {
                    "artifacts/model.joblib": hashlib.sha256(b"original").hexdigest()
                }
            }
        )
    )

    assert verify_v1_history(tmp_path) == 1

    artifact.write_bytes(b"corrupted")

    with pytest.raises(RuntimeError, match="HASH MISMATCH"):
        verify_v1_history(tmp_path)
