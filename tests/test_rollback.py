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
            return hashlib.sha256((target / filename).read_bytes()).hexdigest()

        approved[version] = {
            "model_sha256": digest("model.joblib"),
            "metadata_sha256": digest("metadata.json"),
        }

    registry = tmp_path / "approved_models.json"
    registry.write_text(
        json.dumps(
            {
                "default_version": "v1",
                "models": approved,
            }
        )
    )

    pointer = tmp_path / "active.json"

    monkeypatch.setenv("MODELRESCUE_APPROVED_MODELS", str(registry))
    monkeypatch.setenv("MODELRESCUE_VERSIONS_DIR", str(root))
    monkeypatch.setenv("MODELRESCUE_ACTIVE_POINTER", str(pointer))
    monkeypatch.setenv("MODELRESCUE_OPERATOR_TOKEN", TOKEN)

    return root, pointer


def switch(client, version, authorized=True):
    headers = {"Authorization": f"Bearer {TOKEN}"} if authorized else {}
    return client.post(
        "/v1/models/rollback",
        json={"target_version": version},
        headers=headers,
    )


def test_rollback_requires_authorization(rollback_env):
    with TestClient(app) as client:
        assert switch(client, "demo-dummy-v0", authorized=False).status_code == 401

        assert switch(client, "../../etc/passwd").status_code == 422

        assert client.get("/v1/models/current").json()["active_version"] == "v1"


def test_rollback_and_restart(rollback_env):
    with TestClient(app) as client:
        assert switch(client, "demo-dummy-v0").status_code == 200

        prediction = client.post("/predict", json=VALID)

        assert prediction.status_code == 200
        assert prediction.json()["model_version"] == "demo-dummy-v0"

    # A new startup reads the saved active version.
    with TestClient(app) as client:
        assert (
            client.get("/v1/models/current").json()["active_version"] == "demo-dummy-v0"
        )

        assert switch(client, "v1").status_code == 200

        prediction = client.post("/predict", json=VALID)

        assert prediction.json()["model_version"] == "v1"


def test_corrupted_active_model_can_be_recovered(rollback_env):
    root, pointer = rollback_env

    pointer.write_text(json.dumps({"version": "demo-dummy-v0"}))
    (root / "demo-dummy-v0" / "model.joblib").write_bytes(b"tampered")

    with TestClient(app) as client:
        assert client.get("/ready").status_code == 503

        assert switch(client, "v1").status_code == 200

        assert client.get("/health").status_code == 200
        assert client.get("/v1/models/current").json()["active_version"] == "v1"


def test_activation_state_is_consistent(rollback_env, monkeypatch):
    """Serving and reporting must share one authoritative model state."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    activated = Event()
    release = Event()

    with TestClient(app) as client:
        manager = app.state.manager
        original_activate = manager.activate

        def paused_activate(version):
            result = original_activate(version)

            # The manager has completed activation and released its lock.
            # Pause before the API handler continues.
            activated.set()

            if not release.wait(timeout=15):
                raise RuntimeError("Activation test synchronization timed out")

            return result

        monkeypatch.setattr(manager, "activate", paused_activate)

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(switch, client, "demo-dummy-v0")

            try:
                assert activated.wait(timeout=15), "Manager did not complete activation"

                current = client.get("/v1/models/current")
                ready = client.get("/ready")
                prediction = client.post("/v1/predict-delay", json=VALID)

                assert current.status_code == 200
                assert ready.status_code == 200
                assert prediction.status_code == 200

                observed = {
                    "current": current.json()["active_version"],
                    "ready": ready.json()["model_version"],
                    "prediction": prediction.json()["model_version"],
                }

            finally:
                release.set()

            response = future.result(timeout=15)
            assert response.status_code == 200

        assert observed == {
            "current": "demo-dummy-v0",
            "ready": "demo-dummy-v0",
            "prediction": "demo-dummy-v0",
        }, observed

        assert switch(client, "v1").status_code == 200


@pytest.mark.parametrize(
    "failure",
    ["corrupted_candidate", "pointer_replace"],
)
def test_failed_activation_preserves_state(rollback_env, monkeypatch, failure):
    """Failed activation must preserve memory and persisted state."""
    root, pointer = rollback_env

    with TestClient(app) as client:
        assert switch(client, "v1").status_code == 200

        manager = app.state.manager
        original = manager.snapshot()
        original_pointer = pointer.read_bytes()
        original_current = client.get("/v1/models/current").json()

        with monkeypatch.context() as patch:
            if failure == "corrupted_candidate":
                (root / "demo-dummy-v0" / "model.joblib").write_bytes(
                    b"corrupted candidate"
                )
            else:

                def fail_replace(source, destination):
                    raise OSError("Simulated pointer replacement failure")

                patch.setattr(
                    "modelrescue.versioning.os.replace",
                    fail_replace,
                )

            response = switch(client, "demo-dummy-v0")
            assert response.status_code == 503

        assert manager.snapshot() is original
        assert pointer.read_bytes() == original_pointer

        assert client.get("/v1/models/current").json() == original_current

        assert client.get("/ready").json() == {
            "ready": True,
            "model_version": "v1",
        }

        prediction = client.post("/v1/predict-delay", json=VALID)
        assert prediction.status_code == 200
        assert prediction.json()["model_version"] == "v1"

        assert not list(pointer.parent.glob("*.tmp"))

    # Persistence must still select the previous model on restart.
    with TestClient(app) as client:
        assert client.get("/ready").json() == {
            "ready": True,
            "model_version": "v1",
        }


def test_inflight_prediction_retains_model_snapshot(rollback_env, monkeypatch):
    """An ongoing prediction must report the model it actually used."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    started = Event()
    release = Event()

    with TestClient(app) as client:
        predictor = app.state.manager.snapshot()
        original_predict = predictor.predict
        expected = original_predict(VALID)

        def paused_predict(values):
            started.set()

            if not release.wait(timeout=15):
                raise RuntimeError("Prediction synchronization timed out")

            return original_predict(values)

        monkeypatch.setattr(predictor, "predict", paused_predict)

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(
                client.post,
                "/v1/predict-delay",
                json=VALID,
            )

            try:
                assert started.wait(timeout=15)

                response = switch(client, "demo-dummy-v0")
                assert response.status_code == 200

                assert client.get("/ready").json() == {
                    "ready": True,
                    "model_version": "demo-dummy-v0",
                }

                new_prediction = client.post("/v1/predict-delay", json=VALID)
                assert new_prediction.status_code == 200
                assert new_prediction.json()["model_version"] == "demo-dummy-v0"
            finally:
                release.set()

            old_prediction = future.result(timeout=15)

        assert old_prediction.status_code == 200
        body = old_prediction.json()

        assert body["model_version"] == "v1"
        assert body["late_probability"] == pytest.approx(expected["late_probability"])


def test_overlapping_activations_preserve_latest_state(rollback_env, monkeypatch):
    """An earlier rollback response cannot overwrite a later activation."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    first_activated = Event()
    release = Event()

    with TestClient(app) as client:
        manager = app.state.manager
        original_activate = manager.activate

        def paused_activate(version):
            result = original_activate(version)

            if version == "demo-dummy-v0":
                first_activated.set()

                if not release.wait(timeout=15):
                    raise RuntimeError("Activation synchronization timed out")

            return result

        monkeypatch.setattr(manager, "activate", paused_activate)

        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(switch, client, "demo-dummy-v0")

            try:
                assert first_activated.wait(timeout=15)

                second = switch(client, "v1")
                assert second.status_code == 200
                assert second.json()["active_version"] == "v1"
            finally:
                release.set()

            first = future.result(timeout=15)

        assert first.status_code == 200
        assert first.json()["active_version"] == "demo-dummy-v0"

        current = client.get("/v1/models/current").json()
        ready = client.get("/ready").json()
        prediction = client.post("/v1/predict-delay", json=VALID).json()

        assert current["active_version"] == "v1"
        assert ready["model_version"] == "v1"
        assert prediction["model_version"] == "v1"

        _, pointer = rollback_env
        assert json.loads(pointer.read_text()) == {"version": "v1"}


def test_monitoring_reference_is_not_active_serving_model(
    rollback_env,
):
    with TestClient(app) as client:
        assert switch(client, "demo-dummy-v0").status_code == 200

        current = client.get("/v1/models/current").json()

        assert current["active_version"] == "demo-dummy-v0"

        response = client.post(
            "/v1/monitor/run",
            json={"scenario": "baseline"},
        )

        assert response.status_code == 200

        report = response.json()

        assert report["reference_model_version"] == "v1"
        assert report["serving_model_evaluated"] is False
        assert report["monitoring_scope"] == "synthetic_scenario"
        assert report["status"] == "OK"
