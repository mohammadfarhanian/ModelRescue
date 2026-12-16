"""E2E is a real child Uvicorn process using temp artifacts/pointer."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_isolated_live_http_e2e_without_touching_v1(tmp_path):
    output = tmp_path / "e2e.json"
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join((str(ROOT / "src"), str(ROOT)))
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_e2e_demo.py"), "--out", str(output)],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        timeout=180,
    )
    assert result.returncode == 0, result.stdout + "\n" + result.stderr
    report = json.loads(output.read_text())
    assert report["status"] == "PASS"
    assert len(report["steps"]) >= 20
    assert all(check["status"] == "PASS" for check in report["steps"])
    assert report["synthetic_only"] is True
