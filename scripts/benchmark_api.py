"""Live HTTP latency smoke; report measured values, never an invented SLA."""

import argparse
import json
import os
import platform
import statistics
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from scripts.local_http import open_local

PAYLOAD = {
    "depot_id": "D01",
    "service_level": "standard",
    "planned_distance_km": 12.5,
    "parcel_weight_kg": 2.0,
    "promised_duration_min": 180,
    "dispatch_hour": 10,
    "dispatch_weekday": 2,
}


def percentile(values, fraction):
    values = sorted(values)
    return values[min(len(values) - 1, int((len(values) - 1) * fraction + 0.999999))]


def default_base_url():
    return os.environ.get(
        "MODELRESCUE_BASE_URL",
        f"http://127.0.0.1:{os.environ.get('MODELRESCUE_HOST_PORT', '8002')}",
    ).rstrip("/")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default=default_base_url())
    parser.add_argument("--requests", type=int, default=100)
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument(
        "--out", type=Path, default=Path("evaluations/performance/local_http.json")
    )
    args = parser.parse_args()
    if not 1 <= args.requests <= 10000 or not 1 <= args.concurrency <= 32:
        parser.error("requests must be 1-10000; concurrency 1-32")

    url = args.base_url.rstrip("/") + "/v1/predict-delay"
    body = json.dumps(PAYLOAD).encode()

    def probe(_):
        request = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}, method="POST"
        )
        start = time.perf_counter_ns()
        try:
            with open_local(request, timeout=5) as response:
                result = json.load(response)
                good = (
                    response.status == 200
                    and 0 <= result.get("delay_probability", -1) <= 1
                )
        except urllib.error.URLError, OSError, ValueError:
            good = False
        return (time.perf_counter_ns() - start) / 1e6, good

    # Separate warm-up requests from measured calls.
    for i in range(min(5, args.requests)):
        probe(i)
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        samples = list(pool.map(probe, range(args.requests)))
    duration = time.perf_counter() - start
    latencies = [latency for latency, _ in samples]
    successful = sum(int(ok) for _, ok in samples)
    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "os": platform.platform(),
            "machine": platform.machine(),
        },
        "synthetic_only": True,
        "workload": "single v1 seven-field HTTP inference",
        "url": url,
        "requests": args.requests,
        "concurrency": args.concurrency,
        "warmup_requests": min(5, args.requests),
        "duration_seconds": duration,
        "success_count": successful,
        "error_count": args.requests - successful,
        "success_rate": successful / args.requests,
        "latency_ms": {
            "p50": percentile(latencies, 0.50),
            "p95": percentile(latencies, 0.95),
            "p99": percentile(latencies, 0.99),
            "mean": statistics.fmean(latencies),
        },
        "note": "Observed local demo values, NOT a production performance SLA; predeclare acceptance thresholds separately",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    if successful != args.requests:
        raise SystemExit("Some live requests failed")


if __name__ == "__main__":
    main()
