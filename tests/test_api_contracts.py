"""Regression tests for R03/R04 public API behavior."""

import json
import math
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from modelrescue.api import app

VALID = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}


class FakeEncoder:
    categories_ = [["D01", "D02"], ["standard", "express"]]


class FakePredictor:
    version = "v1"

    def __init__(self):
        preprocess = SimpleNamespace(
            transformers_=[
                ("categorical", FakeEncoder(), ["depot_id", "service_level"])
            ]
        )
        self.model = SimpleNamespace(named_steps={"preprocess": preprocess})

    def predict(self, values):
        return {"late_probability": 0.25, "model_version": self.version, "warnings": []}


@pytest.fixture
def client(monkeypatch):
    # No lifespan is entered: inject a small deterministic predictor.
    monkeypatch.setitem(app.state._state, "predictor", FakePredictor())
    monkeypatch.setitem(app.state._state, "manager", None)
    return TestClient(app)


def test_versioned_prediction_and_compatibility_alias(client):
    response = client.post("/v1/predict-delay", json=VALID)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["delay_probability"] == body["late_probability"] == 0.25
    assert body["model_version"] == "v1"
    assert body["feature_contract"] == "pre_dispatch_v1"
    assert body["quality_flags"] == []
    assert len(body["request_id"]) == 32
    assert math.isfinite(body["delay_probability"])

    legacy = client.post("/predict", json=VALID)
    assert legacy.status_code == 200
    assert legacy.json() == {
        "late_probability": 0.25,
        "model_version": "v1",
        "warnings": [],
    }


def test_health_is_independent_of_readiness(client, monkeypatch):
    monkeypatch.setitem(app.state._state, "predictor", None)
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").status_code == 503
    assert client.post("/v1/predict-delay", json=VALID).status_code == 503


def test_ready_with_verified_model(client):
    result = client.get("/ready")
    assert result.status_code == 200
    assert result.json()["model_version"] == "v1"


@pytest.mark.parametrize(
    "change",
    [
        {"planned_distance_km": 0.0},
        {"planned_distance_km": 1e308},
        {"planned_distance_km": "1e309"},
        {"parcel_weight_kg": -1.0},
        {"parcel_weight_kg": 1e308},
        {"promised_duration_min": 999999},
        {"promised_duration_min": "180"},
        {"dispatch_hour": 24},
        {"dispatch_weekday": 7},
        {"depot_id": "bad depot!"},
        {"depot_id": "D" * 50},
        {"service_level": "unknown"},
        {"final_status": "late"},
        {"actual_duration_min": 150},
        {"delivered_at": "2026-01-02"},
        {"is_late": 1},
    ],
)
def test_bad_input_is_422(client, change):
    request = {**VALID, **change}
    response = client.post("/v1/predict-delay", json=request)
    assert response.status_code == 422, response.text


def test_unseen_depot_is_flagged(client):
    response = client.post("/v1/predict-delay", json={**VALID, "depot_id": "D99"})
    assert response.status_code == 200
    assert "unseen_depot" in response.json()["quality_flags"]


def test_invalid_model_probability_fails_closed(client, monkeypatch):
    predictor = FakePredictor()
    predictor.predict = lambda values: {"late_probability": float("nan")}
    monkeypatch.setitem(app.state._state, "predictor", predictor)
    response = client.post("/v1/predict-delay", json=VALID)
    assert response.status_code == 503
    assert "Traceback" not in response.text


def test_precomputed_audits_are_redacted(client, tmp_path, monkeypatch):
    (tmp_path / "legacy_audit.json").write_text(
        json.dumps(
            {
                "status": "EXPECTED_INVALID",
                "findings": {"AUD-SPLIT-001": ["P00016"]},
            }
        )
    )
    (tmp_path / "repaired_audit.json").write_text(
        json.dumps(
            {
                "status": "PASS",
                "checks": {"no_cross_split_overlap": True},
            }
        )
    )
    monkeypatch.setenv("MODELRESCUE_AUDIT_DIR", str(tmp_path))
    response = client.get("/v1/audit-findings")
    assert response.status_code == 200
    assert response.json()["legacy_findings"][0]["affected_count"] == 1
    assert "P00016" not in response.text


def test_missing_audit_evidence_is_503(client, tmp_path, monkeypatch):
    monkeypatch.setenv("MODELRESCUE_AUDIT_DIR", str(tmp_path))
    assert client.get("/v1/audit-findings").status_code == 503
