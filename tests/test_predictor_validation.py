"""Regression tests for verified model loading and inference."""

import hashlib
import io
import json
from types import SimpleNamespace

import numpy as np
import pytest

from modelrescue.contracts import PredictionRequest
from modelrescue.predictor import (
    ModelPredictor,
    load_verified_bytes,
)


VALID = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}

FEATURES = list(PredictionRequest.model_fields)
MODEL_BYTES = b"controlled-test-model-bytes"


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def artifact_factory(tmp_path, monkeypatch):
    def create(
        classes=(0, 1),
        probabilities=((0.2, 0.8),),
        metadata_changes=None,
        model_features=None,
    ):
        metadata = {
            "model_version": "test-version",
            "features": FEATURES.copy(),
        }

        if metadata_changes is not None:
            metadata.update(metadata_changes)

        model = SimpleNamespace(
            classes_=np.asarray(classes),
            feature_names_in_=np.asarray(
                FEATURES if model_features is None
                else model_features
            ),
            predict_proba=lambda row: np.asarray(
                probabilities
            ),
        )

        metadata_bytes = json.dumps(metadata).encode()

        (tmp_path / "model.joblib").write_bytes(
            MODEL_BYTES
        )
        (tmp_path / "metadata.json").write_bytes(
            metadata_bytes
        )

        monkeypatch.setattr(
            "modelrescue.predictor.joblib.load",
            lambda stream: model,
        )

        return {
            "artifact_dir": tmp_path,
            "model_sha256": digest(MODEL_BYTES),
            "metadata_sha256": digest(metadata_bytes),
        }, model

    return create


def test_positive_class_is_selected_by_label(
    artifact_factory,
):
    kwargs, _ = artifact_factory(
        classes=(1, 0),
        probabilities=((0.8, 0.2),),
    )

    predictor = ModelPredictor(**kwargs)

    assert predictor.predict(VALID)[
        "late_probability"
    ] == pytest.approx(0.8)


@pytest.mark.parametrize(
    "classes",
    [
        (0,),
        (0, 2),
        (0, 0),
        (0, 1, 2),
        ("0", "1"),
    ],
)
def test_invalid_class_contract_rejected(
    artifact_factory, classes
):
    kwargs, _ = artifact_factory(classes=classes)

    with pytest.raises(ValueError):
        ModelPredictor(**kwargs)


@pytest.mark.parametrize(
    "changes",
    [
        {"model_version": ""},
        {"model_version": None},
        {"features": None},
        {"features": FEATURES[::-1]},
        {"features": FEATURES + ["final_status"]},
    ],
)
def test_invalid_metadata_rejected(
    artifact_factory, changes
):
    kwargs, _ = artifact_factory(
        metadata_changes=changes
    )

    with pytest.raises(ValueError):
        ModelPredictor(**kwargs)


def test_model_feature_order_mismatch_rejected(
    artifact_factory,
):
    kwargs, _ = artifact_factory(
        model_features=FEATURES[::-1]
    )

    with pytest.raises(ValueError):
        ModelPredictor(**kwargs)


def test_missing_prediction_interface_rejected(
    artifact_factory,
):
    kwargs, model = artifact_factory()
    del model.predict_proba

    with pytest.raises(ValueError):
        ModelPredictor(**kwargs)


@pytest.mark.parametrize(
    "probabilities",
    [
        ((float("nan"), 0.8),),
        ((0.2, float("inf")),),
        ((-0.1, 1.1),),
        ((0.7, 0.7),),
        ((0.2,),),
        ((0.2, 0.8), (0.3, 0.7)),
        (0.2, 0.8),
        (("0.2", "0.8"),),
    ],
)
def test_invalid_probability_output_rejected(
    artifact_factory, probabilities
):
    kwargs, _ = artifact_factory(
        probabilities=probabilities
    )

    predictor = ModelPredictor(**kwargs)

    with pytest.raises(ValueError):
        predictor.predict(VALID)


@pytest.mark.parametrize(
    "expected_hash",
    [
        None,
        "",
        "a" * 63,
        "z" * 64,
        123,
    ],
)
def test_invalid_trusted_hash_rejected(
    tmp_path, expected_hash
):
    path = tmp_path / "model.joblib"
    path.write_bytes(MODEL_BYTES)

    with pytest.raises(ValueError):
        load_verified_bytes(path, expected_hash)


def test_explicit_empty_hash_does_not_use_environment(
    artifact_factory, monkeypatch
):
    kwargs, _ = artifact_factory()

    monkeypatch.setenv(
        "MODELRESCUE_MODEL_SHA256",
        kwargs["model_sha256"],
    )

    kwargs["model_sha256"] = ""

    with pytest.raises(ValueError):
        ModelPredictor(**kwargs)


def test_deserialization_uses_exact_verified_bytes(
    artifact_factory, monkeypatch
):
    kwargs, model = artifact_factory()

    path = kwargs["artifact_dir"] / "model.joblib"
    observed = []

    def simulated_load(stream):
        # Simulate the original path changing after verification.
        path.write_bytes(b"modified-after-verification")

        assert isinstance(stream, io.BytesIO)
        observed.append(stream.read())

        return model

    monkeypatch.setattr(
        "modelrescue.predictor.joblib.load",
        simulated_load,
    )

    predictor = ModelPredictor(**kwargs)

    assert observed == [MODEL_BYTES]

    assert predictor.predict(VALID)[
        "late_probability"
    ] == pytest.approx(0.8)
