"""True local Docker HTTP smoke including authorized rollback and restart.

Run only with Compose already started with MODELRESCUE_OPERATOR_TOKEN set.
Never print, store or commit the token.
"""

import argparse
import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from scripts.local_http import open_local


def default_base_url():
    """Respect an isolated Compose project's port, or the normal local demo."""
    return os.environ.get(
        "MODELRESCUE_BASE_URL",
        f"http://127.0.0.1:{os.environ.get('MODELRESCUE_HOST_PORT', '8002')}",
    ).rstrip("/")


BASE = default_base_url()
PAYLOAD = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}


def req(path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method="POST" if data is not None else "GET",
    )
    try:
        with open_local(request, timeout=5) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as error:
        return error.code, json.load(error)


def ready():
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        try:
            status, body = req("/ready")
            if status == 200:
                return body
        except OSError, ValueError:
            pass
        time.sleep(0.25)
    raise RuntimeError(f"Container never became ready at {BASE}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out", type=Path, default=Path("evidence/MR-05/docker-smoke.json")
    )
    parser.add_argument("--base-url", default=default_base_url())
    args = parser.parse_args()
    global BASE
    BASE = args.base_url.rstrip("/")
    token = os.getenv("MODELRESCUE_OPERATOR_TOKEN")
    if not token or len(token) < 16:
        raise RuntimeError(
            "Set an unpredictable MODELRESCUE_OPERATOR_TOKEN (>=16 characters) before Compose start"
        )
    checks = []

    def verify(name, condition, details):
        if not condition:
            raise AssertionError(f"Docker smoke failed: {name}: {details}")
        checks.append({"check": name, "status": "PASS", "observed": details})

    initial = ready()
    verify(
        "ready",
        initial["model_version"] == "v1",
        {"model_version": initial["model_version"]},
    )
    status, response = req("/v1/predict-delay", PAYLOAD)
    verify(
        "predict",
        status == 200
        and response["model_version"] == "v1"
        and 0 <= response["delay_probability"] <= 1,
        {"http_status": status, "model_version": response.get("model_version")},
    )
    status, _ = req("/v1/predict-delay", {**PAYLOAD, "final_status": "late"})
    verify("forbidden_field", status == 422, {"http_status": status})
    status, audit = req("/v1/audit-findings")
    verify(
        "audit",
        status == 200 and len(audit["legacy_findings"]) == 4,
        {
            "http_status": status,
            "finding_codes": [x["code"] for x in audit["legacy_findings"]],
        },
    )
    for scenario, expected, feature in (
        ("baseline", "OK", None),
        ("shifted", "ALERT", "planned_distance_km"),
        ("frequency_shift", "ALERT", "service_level"),
        ("numeric_missing", "ALERT", "planned_distance_km"),
    ):
        status, report = req("/v1/monitor/run", {"scenario": scenario})
        verify(
            "monitor_" + scenario,
            status == 200
            and report["status"] == expected
            and report["labels_available"] is False
            and (feature is None or feature in report["alerts"]),
            {
                "http_status": status,
                "status": report.get("status"),
                "alerts": report.get("alerts"),
            },
        )
    status, _ = req("/v1/models/rollback", {"target_version": "demo-dummy-v0"})
    verify(
        "rollback_denied_without_authorization", status == 401, {"http_status": status}
    )
    status, _ = req(
        "/v1/models/rollback", {"target_version": "demo-dummy-v0"}, "bad-token"
    )
    verify("rollback_denied_bad_token", status == 401, {"http_status": status})
    status, _ = req("/v1/models/rollback", {"target_version": "not-approved"}, token)
    verify("rollback_unapproved_target", status == 422, {"http_status": status})

    status, _ = req("/v1/models/rollback", {"target_version": "demo-dummy-v0"}, token)
    status2, fallback = req("/v1/predict-delay", PAYLOAD)
    verify(
        "authorized_fallback",
        status == 200
        and status2 == 200
        and fallback["model_version"] == "demo-dummy-v0",
        {"activation_http_status": status, "model_version": fallback["model_version"]},
    )

    subprocess.run(
        ["docker", "compose", "restart", "api"], check=True, stdout=subprocess.DEVNULL
    )
    verify(
        "fallback_after_container_restart",
        ready()["model_version"] == "demo-dummy-v0",
        {"model_version": "demo-dummy-v0"},
    )
    status, _ = req("/v1/models/rollback", {"target_version": "v1"}, token)
    verify(
        "restore_v1",
        status == 200 and ready()["model_version"] == "v1",
        {"model_version": "v1"},
    )
    subprocess.run(
        ["docker", "compose", "restart", "api"], check=True, stdout=subprocess.DEVNULL
    )
    verify(
        "v1_after_container_restart",
        ready()["model_version"] == "v1",
        {"model_version": "v1"},
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(
            {"status": "PASS", "synthetic_only": True, "tests": checks}, indent=2
        )
        + "\n"
    )
    print(
        f"PASS: {len(checks)} Docker HTTP checks, with rollback and restart; evidence {args.out}"
    )


if __name__ == "__main__":
    main()
