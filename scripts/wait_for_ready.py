"""Wait for real approved-model readiness rather than process liveness."""

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from scripts.local_http import open_local


def wait_until_ready(base_url: str, timeout: float = 60.0, interval: float = 0.25):
    """Return an observed, versioned readiness response or fail within a bound."""
    deadline = time.monotonic() + timeout
    started = time.monotonic()
    last_error = "not yet reachable"
    url = base_url.rstrip("/") + "/ready"
    while time.monotonic() < deadline:
        try:
            with open_local(
                url, timeout=min(1.0, max(0.1, deadline - time.monotonic()))
            ) as response:
                result = json.load(response)
                if (
                    response.status == 200
                    and result.get("ready") is True
                    and result.get("model_version")
                ):
                    return {
                        "status": "PASS",
                        "base_url": base_url.rstrip("/"),
                        "model_version": result["model_version"],
                        "ready": True,
                        "wait_seconds": round(time.monotonic() - started, 3),
                        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
                    }
                last_error = f"invalid readiness response: {result!r}"
        except urllib.error.HTTPError as exc:
            # A 503 is expected while the application loads its approved model.
            last_error = f"HTTP {exc.code}: not ready yet"
            exc.close()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            last_error = f"{type(exc).__name__}: {exc}"
        time.sleep(min(interval, max(0.0, deadline - time.monotonic())))
    raise RuntimeError(
        f"Approved model not ready after {timeout:.1f}s at {url}: {last_error}"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--base-url",
        default=os.environ.get("MODELRESCUE_BASE_URL", "http://127.0.0.1:8002"),
    )
    parser.add_argument("--timeout", type=float, default=60.0)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if not 1 <= args.timeout <= 300:
        parser.error("--timeout must be between 1 and 300 seconds")
    result = wait_until_ready(args.base_url, timeout=args.timeout)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
