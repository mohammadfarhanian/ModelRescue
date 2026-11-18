
import pytest
from fastapi.testclient import TestClient

from scripts.train import train_and_save
from modelrescue.api import app
import hashlib

VALID_REQUEST = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    train_and_save(tmp_path)

    monkeypatch.setenv(
        "MODELRESCUE_MODEL_SHA256",
        hashlib.sha256(
            (tmp_path / "model.joblib").read_bytes()
        ).hexdigest(),
    )
    monkeypatch.setenv(
        "MODELRESCUE_METADATA_SHA256",
        hashlib.sha256(
            (tmp_path / "metadata.json").read_bytes()
        ).hexdigest(),
    )

    monkeypatch.setenv(
        "MODELRESCUE_ARTIFACT_DIR", str(tmp_path)
    )

    with TestClient(app) as test_client:
        yield test_client


def test_valid_prediction(client):
    assert client.get("/ready").json()["ready"] is True

    response = client.post(
        "/predict", json=VALID_REQUEST
    )

    assert response.status_code == 200
    result = response.json()

    assert 0 <= result["late_probability"] <= 1
    assert result["model_version"] == client.app.state.predictor.version
    assert isinstance(result["warnings"], list)


def test_rejects_invalid_fields(client):
    invalid = {
        **VALID_REQUEST,
        "final_status": "late",
    }

    assert client.post(
        "/predict", json=invalid
    ).status_code == 422

    invalid = {
        **VALID_REQUEST,
        "planned_distance_km": -5,
    }

    assert client.post(
        "/predict", json=invalid
    ).status_code == 422


def test_corrupted_artifact_is_not_served(
    tmp_path, monkeypatch
):
    (tmp_path / "model.joblib").write_bytes(
        b"corrupted model"
    )

    monkeypatch.setenv(
        "MODELRESCUE_ARTIFACT_DIR", str(tmp_path)
    )

    with TestClient(app) as test_client:
        assert test_client.get(
            "/ready"
        ).status_code == 503

        assert test_client.post(
            "/predict", json=VALID_REQUEST
        ).status_code == 503


@pytest.mark.parametrize(
    "field",
    ["planned_distance_km", "parcel_weight_kg"],
)
@pytest.mark.parametrize(
    "value",
    ["1e309", "NaN", "Infinity", "-Infinity"],
)
def test_rejects_invalid_numeric_values(client, field, value):
    payload = {**VALID_REQUEST, field: value}

    response = client.post("/predict", json=payload)

    assert response.status_code == 422


