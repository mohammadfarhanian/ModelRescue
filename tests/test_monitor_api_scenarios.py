import json

import pytest
from fastapi.testclient import TestClient

from modelrescue.api import app


@pytest.mark.parametrize(
    "scenario,status",
    [
        ("baseline", "OK"),
        ("shifted", "ALERT"),
        ("frequency_shift", "ALERT"),
        ("numeric_missing", "ALERT"),
    ],
)
def test_monitor_scenario_over_api(scenario, status):
    client = TestClient(app)
    response = client.post(
        "/v1/monitor/run",
        json={"scenario": scenario},
    )

    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == status
    assert result["labels_available"] is False
    json.dumps(result, allow_nan=False)
