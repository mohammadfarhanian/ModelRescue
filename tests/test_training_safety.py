import hashlib

import pytest

from scripts.train import train_and_save


def test_training_cannot_overwrite_existing_model(tmp_path):
    # Temporary directory only: never touch frozen artifacts.
    train_and_save(tmp_path)

    model_path = tmp_path / "model.joblib"
    original_hash = hashlib.sha256(
        model_path.read_bytes()
    ).hexdigest()

    with pytest.raises(FileExistsError):
        train_and_save(tmp_path)

    assert hashlib.sha256(
        model_path.read_bytes()
    ).hexdigest() == original_hash
