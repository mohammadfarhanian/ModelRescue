
import hashlib
import json
import shutil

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

TOKEN = "test-operator-token"


@pytest.fixture
def rollback_env(tmp_path, monkeypatch):
    root = tmp_path / "versions"
    approved = {}

    for version in ("v1", "demo-dummy-v0"):
        source = f"artifacts/versions/{version}"
        target = root / version
        shutil.copytree(source, target)

        def digest(filename):
            return hashlib.sha256(
                (target / filename).read_bytes()
            ).hexdigest()

        approved[version] = {
            "model_sha256": digest("model.joblib"),
            "metadata_sha256": digest("metadata.json"),
        }

    registry = tmp_path / "approved_models.json"
    registry.write_text(json.dumps({
        "default_version": "v1",
        "models": approved,
    }))

    pointer = tmp_path / "active.json"

    monkeypatch.setenv(
        "MODELRESCUE_APPROVED_MODELS", str(registry)
    )
    monkeypatch.setenv(
        "MODELRESCUE_VERSIONS_DIR", str(root)
    )
    monkeypatch.setenv(
        "MODELRESCUE_ACTIVE_POINTER", str(pointer)
    )
    monkeypatch.setenv(
        "MODELRESCUE_OPERATOR_TOKEN", TOKEN
    )

    return root, pointer


def switch(client, version, authorized=True):
    headers = (
        {"Authorization": f"Bearer {TOKEN}"}
        if authorized else {}
    )
    return client.post(
        "/v1/models/rollback",
        json={"target_version": version},
        headers=headers,
    )


def test_rollback_requires_authorization(rollback_env):
    with TestClient(app) as client:
        assert switch(
            client, "demo-dummy-v0", authorized=False
        ).status_code == 401

        assert switch(
            client, "../../etc/passwd"
        ).status_code == 422

        assert client.get(
            "/v1/models/current"
        ).json()["active_version"] == "v1"


def test_rollback_and_restart(rollback_env):
    with TestClient(app) as client:
        assert switch(
            client, "demo-dummy-v0"
        ).status_code == 200

        prediction = client.post(
            "/predict", json=VALID
        )

        assert prediction.status_code == 200
        assert prediction.json()["model_version"] == "demo-dummy-v0"

    # A new startup reads the saved active version.
    with TestClient(app) as client:
        assert client.get(
            "/v1/models/current"
        ).json()["active_version"] == "demo-dummy-v0"

        assert switch(client, "v1").status_code == 200

        prediction = client.post(
            "/predict", json=VALID
        )

        assert prediction.json()["model_version"] == "v1"


def test_corrupted_active_model_can_be_recovered(rollback_env):
    root, pointer = rollback_env

    pointer.write_text(
        json.dumps({"version": "demo-dummy-v0"})
    )
    (root / "demo-dummy-v0" / "model.joblib").write_bytes(
        b"tampered"
    )

    with TestClient(app) as client:
        assert client.get("/health").status_code == 503

        assert switch(client, "v1").status_code == 200

        assert client.get("/health").status_code == 200
        assert client.get(
            "/v1/models/current"
        ).json()["active_version"] == "v1"

