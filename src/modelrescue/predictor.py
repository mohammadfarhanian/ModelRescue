"""Inference using trusted, integrity-verified model artifacts."""

import hashlib
import hmac
import io
import json
import os
import re
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from modelrescue.contracts import (
    PredictionRequest,
    prediction_quality_flags,
)


def load_verified_bytes(
    path: Path,
    expected_hash: str | None,
) -> bytes:
    """Read bytes and verify them against a trusted SHA-256."""

    if (
        not isinstance(expected_hash, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected_hash) is None
    ):
        raise ValueError(
            "Missing or invalid trusted SHA-256"
        )

    data = path.read_bytes()
    actual_hash = hashlib.sha256(data).hexdigest()

    if not hmac.compare_digest(
        actual_hash, expected_hash
    ):
        raise ValueError(
            f"Artifact integrity failure: {path.name}"
        )

    return data


def _validate_metadata(
    metadata_bytes: bytes,
) -> tuple[str, list[str]]:
    """Validate metadata against the serving feature contract."""

    metadata = json.loads(metadata_bytes)

    if not isinstance(metadata, dict):
        raise ValueError("Invalid model metadata")

    version = metadata.get("model_version")

    if (
        not isinstance(version, str)
        or not version
        or version.strip() != version
    ):
        raise ValueError("Invalid model version")

    features = metadata.get("features")
    expected_features = list(
        PredictionRequest.model_fields
    )

    if (
        not isinstance(features, list)
        or features != expected_features
    ):
        raise ValueError(
            "Metadata feature contract mismatch"
        )

    return version, features


def _positive_class_index(model) -> int:
    """Identify late-delivery probability by class label."""

    classes = np.asarray(
        getattr(model, "classes_", [])
    )

    if (
        classes.shape != (2,)
        or classes.dtype.kind not in "biuf"
        or not np.isin(classes, [0, 1]).all()
        or np.count_nonzero(classes == 1) != 1
        or np.count_nonzero(classes == 0) != 1
    ):
        raise ValueError(
            "Model must expose binary classes 0 and 1"
        )

    return int(
        np.flatnonzero(classes == 1)[0]
    )


class ModelPredictor:
    """Serve predictions from a trusted binary classifier."""

    def __init__(
        self,
        artifact_dir: Path,
        *,
        model_sha256: str | None = None,
        metadata_sha256: str | None = None,
    ):
        artifact_dir = Path(artifact_dir)

        if model_sha256 is None:
            model_sha256 = os.environ.get(
                "MODELRESCUE_MODEL_SHA256"
            )

        if metadata_sha256 is None:
            metadata_sha256 = os.environ.get(
                "MODELRESCUE_METADATA_SHA256"
            )

        model_bytes = load_verified_bytes(
            artifact_dir / "model.joblib",
            model_sha256,
        )

        metadata_bytes = load_verified_bytes(
            artifact_dir / "metadata.json",
            metadata_sha256,
        )

        version, features = _validate_metadata(
            metadata_bytes
        )

        # Only deserialize trusted artifacts, using the exact
        # bytes that passed integrity verification.
        model = joblib.load(
            io.BytesIO(model_bytes)
        )

        if not callable(
            getattr(model, "predict_proba", None)
        ):
            raise ValueError(
                "Model does not support predict_proba"
            )

        fitted_features = getattr(
            model, "feature_names_in_", None
        )

        if (
            fitted_features is None
            or list(fitted_features) != features
        ):
            raise ValueError(
                "Model feature schema mismatch"
            )

        positive_index = _positive_class_index(model)

        self.model = model
        self.features = features
        self.version = version
        self.positive_class_index = positive_index

    def predict(self, values: dict) -> dict:
        """Validate inputs and return late-delivery probability."""

        values = PredictionRequest.model_validate(
            values
        ).model_dump()

        quality_flags = prediction_quality_flags(
            self, values
        )

        row = pd.DataFrame([values])[self.features]

        probabilities = np.asarray(
            self.model.predict_proba(row)
        )

        if (
            probabilities.shape != (1, 2)
            or probabilities.dtype.kind not in "iuf"
        ):
            raise ValueError(
                "Invalid model probability output"
            )

        if (
            not np.isfinite(probabilities).all()
            or np.any(probabilities < 0)
            or np.any(probabilities > 1)
            or not np.isclose(
                probabilities.sum(),
                1.0,
                rtol=0,
                atol=1e-6,
            )
        ):
            raise ValueError(
                "Model produced invalid probabilities"
            )

        probability = float(
            probabilities[0, self.positive_class_index]
        )

        return {
            "late_probability": probability,
            "model_version": self.version,
            "warnings": quality_flags,
        }
