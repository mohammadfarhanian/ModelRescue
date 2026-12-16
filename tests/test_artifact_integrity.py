import hashlib

import pytest
from fastapi.testclient import TestClient

from modelrescue.api import app
from scripts.train import train_and_save


@pytest.mark.parametrize(
    "filename",
    [
        "model.joblib",
        "metadata.json",
    ],
)
def test_modified_artifact_rejected_before_loading(tmp_path, monkeypatch, filename):
    train_and_save(tmp_path)

    for name, env_var in [
        ("model.joblib", "MODELRESCUE_MODEL_SHA256"),
        ("metadata.json", "MODELRESCUE_METADATA_SHA256"),
    ]:
        digest = hashlib.sha256((tmp_path / name).read_bytes()).hexdigest()
        monkeypatch.setenv(env_var, digest)

    monkeypatch.setenv("MODELRESCUE_ARTIFACT_DIR", str(tmp_path))

    # Modify the artifact AFTER recording its approved checksum.
    (tmp_path / filename).write_bytes(b"tampered")

    load_calls = []

    def unexpected_load(*args, **kwargs):
        load_calls.append(True)
        raise AssertionError("Unverified model was loaded")

    monkeypatch.setattr(
        "modelrescue.predictor.joblib.load",
        unexpected_load,
    )

    with TestClient(app) as client:
        assert client.get("/ready").status_code == 503
        assert (
            client.post(
                "/predict",
                json={
                    "depot_id": "D01",
                    "service_level": "standard",
                    "planned_distance_km": 12.5,
                    "parcel_weight_kg": 2.0,
                    "promised_duration_min": 180,
                    "dispatch_hour": 10,
                    "dispatch_weekday": 2,
                },
            ).status_code
            == 503
        )

    assert load_calls == []
