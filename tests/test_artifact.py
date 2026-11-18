
import json

import joblib
import numpy as np


def test_saved_model_predicts_identically(tmp_path):
    from scripts.train import train_and_save

    model, metadata, dev = train_and_save(tmp_path)

    loaded = joblib.load(tmp_path / "model.joblib")
    saved_metadata = json.loads(
        (tmp_path / "metadata.json").read_text()
    )

    sample = dev[metadata["features"]].head(5)

    np.testing.assert_array_equal(
        model.predict_proba(sample),
        loaded.predict_proba(sample),
    )

    assert saved_metadata == metadata
    assert metadata["model_version"] == tmp_path.name
