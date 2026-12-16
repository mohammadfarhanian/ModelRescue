"""Isolated real-HTTP end-to-end synthetic ModelRescue demonstration.

Does not retrain, update the trusted registry or write a historical artifact.
Requires a configured Python environment with the saved v1's dependencies.
"""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from modelrescue.data import generate_delivery_data
from modelrescue.legacy import run_invalid_reference
from scripts.local_http import open_local
from scripts.run_audit import run_audit
from scripts.verify_holdout import verify_holdout
from scripts.verify_v1_history import verify_v1_history

ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}


def request(base, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(
        base + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method="POST" if data is not None else "GET",
    )
    try:
        with open_local(req, timeout=4) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def server_log_tail(log_path):
    """Preserve startup diagnostics when the disposable workspace is removed."""
    try:
        return log_path.read_text(errors="replace")[-6000:]
    except OSError as exc:
        return f"Log unavailable: {exc}"


def start_server(env, log_path, startup_timeout=30.0):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    log = log_path.open("a")
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "modelrescue.api:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        cwd=ROOT,
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    log.close()
    base = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + startup_timeout
    last_error = "no response yet"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(
                f"API exited on startup (exit code {process.returncode}). "
                f"Server log:\n{server_log_tail(log_path)}"
            )
        try:
            status, _ = request(base, "/health")
            if status == 200:
                return process, base
        except (OSError, ValueError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(0.1)
    stop_server(process)
    raise RuntimeError(
        f"API did not start within {startup_timeout:g} seconds ({last_error}). "
        f"Server log:\n{server_log_tail(log_path)}"
    )


def stop_server(process):
    process.terminate()
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def snapshot():
    history = json.loads((ROOT / "evaluations/v1/manifest.json").read_text())["sha256"]
    # The historic version of scripts/train.py is deliberately archived separately.
    return {
        relative: hashlib.sha256(
            (
                ROOT
                / (
                    "evaluations/v1/historical_sources/train.py"
                    if relative == "scripts/train.py"
                    else relative
                )
            ).read_bytes()
        ).hexdigest()
        for relative in history
    }


def run(out: Path):
    verify_v1_history(ROOT)
    before = snapshot()
    steps = []

    def check(name, condition, observed):
        if not condition:
            raise AssertionError(f"E2E {name} failed: {observed}")
        steps.append({"step": name, "status": "PASS", "observed": observed})

    with tempfile.TemporaryDirectory(prefix="modelrescue-e2e-") as tmp:
        workspace = Path(tmp)
        fixture = generate_delivery_data(n_parcels=50, seed=2026)
        fixture_path = workspace / "synthetic_legacy.csv"
        fixture.to_csv(fixture_path, index=False)
        check(
            "synthetic_generation",
            len(fixture) == 55 and fixture["parcel_id"].nunique() == 50,
            {
                "rows": len(fixture),
                "unique_parcels": 50,
                "seed": 2026,
                "sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
            },
        )

        invalid = run_invalid_reference(fixture, seed=2026)
        check(
            "intentionally_invalid_legacy",
            invalid["status"] == "INVALID" and invalid["accuracy"] == 1.0,
            {
                "status": invalid["status"],
                "apparent_accuracy": invalid["accuracy"],
                "valid_generalization": False,
            },
        )
        legacy = run_audit("legacy")
        repaired = run_audit("repaired")
        check(
            "audit",
            legacy["status"] == "EXPECTED_INVALID"
            and len(legacy["findings"]) == 4
            and repaired["status"] == "PASS"
            and all(repaired["checks"].values()),
            {
                "legacy_codes": sorted(legacy["findings"]),
                "repaired_checks": repaired["checks"],
            },
        )
        replay = verify_holdout(ROOT)
        check(
            "archived_holdout_replay",
            replay["status"] == "PASS",
            {
                "status": "PASS",
                "historical_accuracy": replay["metrics"]["accuracy"],
                "not_new_holdout": True,
            },
        )

        versions = workspace / "versions"
        shutil.copytree(ROOT / "artifacts/versions", versions)
        pointer = workspace / "runtime/active.json"
        # Avoid exposing the token in any printed output or evidence file.
        token = secrets.token_urlsafe(32)
        env = os.environ.copy()
        env.update(
            {
                "PYTHONPATH": str(ROOT / "src"),
                "MODELRESCUE_APPROVED_MODELS": str(
                    ROOT / "configs/approved_models.json"
                ),
                "MODELRESCUE_VERSIONS_DIR": str(versions),
                "MODELRESCUE_ACTIVE_POINTER": str(pointer),
                "MODELRESCUE_OPERATOR_TOKEN": token,
            }
        )
        process = None
        log_path = workspace / "server.log"
        try:
            process, base = start_server(env, log_path)
            status, ready = request(base, "/ready")
            check("readiness", status == 200 and ready["model_version"] == "v1", ready)
            status, result = request(base, "/v1/predict-delay", PAYLOAD)
            check(
                "real_prediction",
                status == 200
                and result["model_version"] == "v1"
                and 0 <= result["delay_probability"] <= 1,
                {
                    "http_status": status,
                    "model_version": result.get("model_version"),
                    "feature_contract": result.get("feature_contract"),
                },
            )
            status, _ = request(
                base, "/v1/predict-delay", {**PAYLOAD, "final_status": "late"}
            )
            check("forbidden_post_outcome", status == 422, {"http_status": status})
            for scenario, target, feature in (
                ("baseline", "OK", None),
                ("shifted", "ALERT", "planned_distance_km"),
                ("frequency_shift", "ALERT", "service_level"),
                ("numeric_missing", "ALERT", "planned_distance_km"),
            ):
                status, report = request(
                    base, "/v1/monitor/run", {"scenario": scenario}
                )
                check(
                    "monitor_" + scenario,
                    status == 200
                    and report["status"] == target
                    and report["labels_available"] is False
                    and (feature is None or feature in report["alerts"]),
                    {
                        "http_status": status,
                        "status": report["status"],
                        "alerts": report["alerts"],
                    },
                )
            status, _ = request(
                base, "/v1/models/rollback", {"target_version": "demo-dummy-v0"}
            )
            check("unauthorized_rollback", status == 401, {"http_status": status})
            status, _ = request(
                base, "/v1/models/rollback", {"target_version": "not-approved"}, token
            )
            check("unapproved_rollback", status == 422, {"http_status": status})

            # Inject corruption only into the isolated copy, never real artifacts.
            dummy_file = versions / "demo-dummy-v0/model.joblib"
            original = dummy_file.read_bytes()
            dummy_file.write_bytes(b"corrupt-copy")
            status, _ = request(
                base, "/v1/models/rollback", {"target_version": "demo-dummy-v0"}, token
            )
            now_status, current = request(base, "/v1/models/current")
            check(
                "tampered_artifact_fail_closed",
                status == 503
                and now_status == 200
                and current["active_version"] == "v1",
                {
                    "activation_http_status": status,
                    "active_version": current["active_version"],
                },
            )
            dummy_file.write_bytes(original)
            status, _ = request(
                base, "/v1/models/rollback", {"target_version": "demo-dummy-v0"}, token
            )
            check("authorized_fallback", status == 200, {"http_status": status})
            status, fallback = request(base, "/v1/predict-delay", PAYLOAD)
            check(
                "fallback_version_visible",
                status == 200 and fallback["model_version"] == "demo-dummy-v0",
                {"http_status": status, "version": fallback["model_version"]},
            )
            stop_server(process)
            process = None
            process, base = start_server(env, log_path)
            status, current = request(base, "/v1/models/current")
            check(
                "restart_persists_fallback",
                status == 200 and current["active_version"] == "demo-dummy-v0",
                {"active_version": current.get("active_version")},
            )
            status, _ = request(
                base, "/v1/models/rollback", {"target_version": "v1"}, token
            )
            status2, model = request(base, "/v1/predict-delay", PAYLOAD)
            check(
                "authorized_restore_v1",
                status == 200 and status2 == 200 and model["model_version"] == "v1",
                {"http_status": status, "active_version": model["model_version"]},
            )
            stop_server(process)
            process = None
            process, base = start_server(env, log_path)
            status, current = request(base, "/v1/models/current")
            check(
                "restart_persists_v1",
                status == 200 and current["active_version"] == "v1",
                {"active_version": current.get("active_version")},
            )
        finally:
            if process is not None:
                stop_server(process)

    after = snapshot()
    check(
        "historical_integrity_unchanged",
        before == after,
        {"historic_checksums": len(before), "unchanged": True},
    )
    verify_v1_history(ROOT)
    summary = {
        "status": "PASS",
        "synthetic_only": True,
        "runtime": {"python": sys.version.split()[0]},
        "note": "Local live HTTP demo; no Docker or GitHub CI claim; v1 is archival",
        "steps": steps,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as f:
        json.dump(summary, f, indent=2, allow_nan=False)
        f.write("\n")
    print(f"PASS: {len(steps)} E2E checks; evidence: {out}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("evidence/MR-03/e2e.json"))
    args = parser.parse_args()
    run(args.out)


if __name__ == "__main__":
    main()
