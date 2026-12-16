from fastapi.testclient import TestClient

from modelrescue.api import app
from modelrescue.monitoring import run_monitor_scenario


def test_baseline_has_no_drift():
    report = run_monitor_scenario("baseline")

    assert report["status"] == "OK"
    assert report["alerts"] == []
    assert report["labels_available"] is False
    assert report["reference_rows"] == 600


def test_shifted_batch_triggers_alerts():
    report = run_monitor_scenario("shifted")

    assert report["status"] == "ALERT"
    assert "planned_distance_km" in report["alerts"]
    assert "depot_id" in report["alerts"]
    assert report["labels_available"] is False


def test_monitor_api():
    client = TestClient(app)

    response = client.post(
        "/v1/monitor/run",
        json={"scenario": "shifted"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "ALERT"

    assert (
        client.post(
            "/v1/monitor/run",
            json={"scenario": "unknown"},
        ).status_code
        == 422
    )

    assert (
        client.post(
            "/v1/monitor/run",
            json={
                "scenario": "baseline",
                "file_path": "/etc/passwd",
            },
        ).status_code
        == 422
    )
