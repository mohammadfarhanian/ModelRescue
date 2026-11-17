
"""Load and serve a trusted, previously trained model."""

import json
from pathlib import Path

import joblib
import pandas as pd


class ModelPredictor:
    def __init__(self, artifact_dir: Path):
        metadata = json.loads(
            (artifact_dir / "metadata.json").read_text()
        )
        model = joblib.load(
            artifact_dir / "model.joblib"
        )

        features = metadata["features"]

        if list(model.feature_names_in_) != features:
            raise ValueError("Model feature schema mismatch")

        self.model = model
        self.features = features
        self.version = metadata["model_version"]

    def predict(self, values: dict) -> dict:
        row = pd.DataFrame([values])[self.features]

        probability = float(
            self.model.predict_proba(row)[0, 1]
        )

        return {
            "late_probability": probability,
            "model_version": self.version,
            "warnings": [],
        }

