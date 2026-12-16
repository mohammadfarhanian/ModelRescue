"""Shared inference validation for both approved model artifacts."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from modelrescue.api import app
from modelrescue.predictor import ModelPredictor


ROOT = Path(__file__).resolve().parents[1]

VALID = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}


@pytest.fixture(
    scope="module",
    params=["v1", "demo-dummy-v0"],
)
def approved_predictor(request):
    version = request.param

    registry = json.loads(
        (ROOT / "configs/approved_models.json").read_text()
    )

    approved = registry["models"][version]

    return ModelPredictor(
        ROOT / "artifacts/versions" / version,
        model_sha256=approved["model_sha256"],
        metadata_sha256=approved["metadata_sha256"],
    )


@pytest.fixture
def client(approved_predictor, monkeypatch):
    # Exercise HTTP validation using the actual verified predictor.
    monkeypatch.setitem(
        app.state._state, "manager", None
    )
    monkeypatch.setitem(
        app.state._state, "predictor", approved_predictor
    )

    return TestClient(app)


def test_direct_predictor_rejects_post_outcome_feature(
    approved_predictor,
):
    payload = {
        **VALID,
        "final_status": "late",
    }

    with pytest.raises(ValueError):
        approved_predictor.predict(payload)


@pytest.mark.parametrize(
    "change",
    [
        {"final_status": "late"},
        {"actual_duration_min": 200},
        {"is_late": 1},
        {"unexpected_feature": 1},
        {"planned_distance_km": -1},
        {"planned_distance_km": "12.5"},
        {"parcel_weight_kg": None},
        {"dispatch_hour": True},
        {"dispatch_hour": 24},
        {"dispatch_weekday": 7},
        {"depot_id": "invalid depot!"},
        {"service_level": "unknown"},
    ],
)
def test_direct_and_http_reject_invalid_input(
    approved_predictor, client, change
):
    payload = {**VALID, **change}

    with pytest.raises(ValueError):
        approved_predictor.predict(payload)

    response = client.post(
        "/v1/predict-delay", json=payload
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field",
    list(VALID),
)
def test_missing_feature_rejected(
    approved_predictor, client, field
):
    payload = VALID.copy()
    del payload[field]

    with pytest.raises(ValueError):
        approved_predictor.predict(payload)

    response = client.post(
        "/v1/predict-delay", json=payload
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_direct_nonfinite_values_rejected(
    approved_predictor, value
):
    payload = {
        **VALID,
        "planned_distance_km": value,
    }

    with pytest.raises(ValueError):
        approved_predictor.predict(payload)


@pytest.mark.parametrize("depot_id", ["D01", "D99"])
def test_direct_and_http_predictions_agree(
    approved_predictor, client, depot_id
):
    payload = {
        **VALID,
        "depot_id": depot_id,
    }

    direct = approved_predictor.predict(payload)

    response = client.post(
        "/v1/predict-delay", json=payload
    )

    assert response.status_code == 200

    http = response.json()

    assert direct["late_probability"] == pytest.approx(
        http["late_probability"]
    )

    assert direct["model_version"] == http["model_version"]
    assert direct["warnings"] == http["quality_flags"]

    if approved_predictor.version == "demo-dummy-v0":
        assert direct["warnings"] == [
            "depot_vocabulary_unavailable"
        ]
    elif depot_id == "D99":
        assert direct["warnings"] == ["unseen_depot"]
    else:
        assert direct["warnings"] == []


def test_feature_order_does_not_change_prediction(
    approved_predictor,
):
    original = approved_predictor.predict(VALID)

    reversed_input = dict(
        reversed(list(VALID.items()))
    )

    reordered = approved_predictor.predict(reversed_input)

    assert original == reordered
