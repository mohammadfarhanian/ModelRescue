from pathlib import Path

import pytest

from modelrescue.versioning import ModelManager


ROOT = Path(__file__).resolve().parents[1]


def test_unapproved_candidate_cannot_be_activated(tmp_path):
    pointer = tmp_path / "active_model.json"

    manager = ModelManager(
        ROOT / "configs/approved_models.json",
        ROOT / "artifacts/versions",
        pointer,
    )

    assert manager.version == "v1"
    assert manager.predictor is not None

    original_predictor = manager.predictor

    with pytest.raises(ValueError, match="Unapproved"):
        manager.activate("candidate-v2")

    assert manager.version == "v1"
    assert manager.predictor is original_predictor
    assert not pointer.exists()
