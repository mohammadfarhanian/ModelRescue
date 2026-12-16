"""Release-focused tests independent of Docker and network services."""

import json
import socket
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from scripts.allocate_demo_port import allocate_free_port
from scripts.benchmark_api import default_base_url as benchmark_base_url
from scripts.smoke_docker import default_base_url as smoke_base_url
from scripts.wait_for_ready import wait_until_ready

ROOT = Path(__file__).resolve().parents[1]


def test_collector_can_choose_port_without_displacing_running_server():
    # A real listener occupies an arbitrary loopback port, just as a user's
    # main Compose service occupies port 8002.
    with socket.socket() as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen(1)
        busy_port = occupied.getsockname()[1]
        free_port = allocate_free_port()
        assert 1 <= free_port <= 65535
        assert free_port != busy_port
        # The existing listener is still present.
        with socket.create_connection(("127.0.0.1", busy_port), timeout=1):
            pass


def test_smoke_and_benchmark_use_same_isolated_base_url(monkeypatch):
    monkeypatch.setenv("MODELRESCUE_HOST_PORT", "18002")
    monkeypatch.delenv("MODELRESCUE_BASE_URL", raising=False)
    assert smoke_base_url() == benchmark_base_url() == "http://127.0.0.1:18002"
    monkeypatch.setenv("MODELRESCUE_BASE_URL", "http://127.0.0.1:19331/")
    assert smoke_base_url() == benchmark_base_url() == "http://127.0.0.1:19331"


def test_compose_uses_configurable_localhost_port():
    text = (ROOT / "docker-compose.yml").read_text()
    assert "127.0.0.1:${MODELRESCUE_HOST_PORT:-8002}:8000" in text
    assert "modelrescue_state:/app/.runtime" in text


def test_collector_script_parses_and_isolates_project():
    subprocess.run(
        ["bash", "-n", "scripts/collect_mmd_evidence.sh"], cwd=ROOT, check=True
    )
    script = (ROOT / "scripts/collect_mmd_evidence.sh").read_text()
    assert 'COMPOSE_PROJECT_NAME="modelrescue_review_$$"' in script
    assert "python3 scripts/allocate_demo_port.py" in script
    assert "docker compose down -v" in script


def test_ready_wait_retries_until_approved_model_loads():
    class Handler(BaseHTTPRequestHandler):
        calls = 0

        def do_GET(self):
            assert self.path == "/ready"
            type(self).calls += 1
            if type(self).calls < 3:
                self.send_response(503)
                body = b'{"ready":false}'
            else:
                self.send_response(200)
                body = json.dumps({"ready": True, "model_version": "v1"}).encode()
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
        server = threading.Thread(target=httpd.serve_forever, daemon=True)
        server.start()
        try:
            url = f"http://127.0.0.1:{httpd.server_address[1]}"
            outcome = wait_until_ready(url, timeout=10, interval=0.02)
            assert outcome["status"] == "PASS"
            assert outcome["model_version"] == "v1"
            assert Handler.calls >= 3
        finally:
            httpd.shutdown()
            server.join(timeout=3)


def test_ready_wait_fails_on_unreachable_service():
    port = allocate_free_port()
    with pytest.raises(RuntimeError, match="Approved model not ready"):
        wait_until_ready(f"http://127.0.0.1:{port}", timeout=0.08, interval=0.01)


def test_release_inventory_excludes_runtime_and_historical_manifest():
    from scripts.build_package_manifest import release_files

    paths = {name for name, _ in release_files(ROOT)}
    assert "artifacts/model.joblib" in paths
    assert "evaluations/v1/manifest.json" in paths
    assert "reports/package_manifest.json" not in paths
    assert "scripts/build_package_manifest.py" in paths
    assert not any(name.startswith("evidence/mmd_runs/") for name in paths)


def test_docker_runtime_pin_and_actual_verification():
    dockerfile = (ROOT / "Dockerfile").read_text()
    assert "FROM python:3.14.8-slim" in dockerfile
    collector = (ROOT / "scripts/collect_mmd_evidence.sh").read_text()
    workflow = (ROOT / ".github/workflows/ci.yml").read_text()
    for script in (collector, workflow):
        assert "docker compose exec -T api python" in script
        assert "platform.python_version() == '3.14.8'" in script
        assert "sklearn.__version__ == '1.9.1'" in script
        assert "scripts/wait_for_ready.py" in script


def test_loopback_requests_ignore_environment_proxies(monkeypatch):
    """A configured global proxy must not intercept disposable local HTTP."""
    import urllib.request

    from scripts.local_http import open_local

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b'{"ready":true,"model_version":"v1"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    for key in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY"):
        monkeypatch.setenv(key, "http://127.0.0.1:9")
    for key in ("no_proxy", "NO_PROXY"):
        monkeypatch.setenv(key, "")

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as httpd:
        worker = threading.Thread(target=httpd.serve_forever, daemon=True)
        worker.start()
        try:
            base = f"http://127.0.0.1:{httpd.server_address[1]}"
            with open_local(
                urllib.request.Request(base + "/ready"), timeout=2
            ) as response:
                assert json.load(response)["model_version"] == "v1"
            result = wait_until_ready(base, timeout=2, interval=0.01)
            assert result["status"] == "PASS"
        finally:
            httpd.shutdown()
            worker.join(timeout=3)
