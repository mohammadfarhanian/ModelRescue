
"""Inference with verified model artifacts."""

import hashlib
import hmac
import io
import json
import math
import os
from pathlib import Path

import joblib
import pandas as pd

from modelrescue.contracts import (
    PredictionRequest,
    prediction_quality_flags,
)


def load_verified_bytes(path, expected_hash):
    if not expected_hash or len(expected_hash) != 64:
        raise ValueError("Missing or invalid trusted SHA-256")

    data = path.read_bytes()
    actual_hash = hashlib.sha256(data).hexdigest()

    if not hmac.compare_digest(actual_hash, expected_hash):
        raise ValueError(f"Artifact integrity failure: {path.name}")

    return data


class ModelPredictor:
    def __init__(self, artifact_dir: Path, *, model_sha256=None, metadata_sha256=None):
        model_bytes = load_verified_bytes(
            artifact_dir / "model.joblib",
            model_sha256 or os.environ.get("MODELRESCUE_MODEL_SHA256"),
        )

        metadata_bytes = load_verified_bytes(
            artifact_dir / "metadata.json",
            metadata_sha256 or os.environ.get("MODELRESCUE_METADATA_SHA256"),
        )

        metadata = json.loads(metadata_bytes)

        # Deserialize only the exact bytes that passed verification.
        model = joblib.load(io.BytesIO(model_bytes))

        features = metadata["features"]

        if list(model.feature_names_in_) != features:
            raise ValueError("Model feature schema mismatch")

        self.model = model
        self.features = features
        self.version = metadata["model_version"]

    def predict(self, values: dict) -> dict:
        values = PredictionRequest.model_validate(
            values
        ).model_dump()

        quality_flags = prediction_quality_flags(
            self, values
        )

        row = pd.DataFrame([values])[self.features]

        probability = float(
            self.model.predict_proba(row)[0, 1]
        )

        if not math.isfinite(probability) or not 0 <= probability <= 1:
            raise ValueError("Model produced an invalid probability")

        return {
            "late_probability": probability,
            "model_version": self.version,
            "warnings": quality_flags,
        }
