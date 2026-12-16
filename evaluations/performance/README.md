# Local demo performance criteria (set before measurement)

For the **bounded local/CI synthetic service**, measure 120 sequential task submissions at concurrency 4 after five warm-up requests. Acceptance gate for the demonstration runner: **zero HTTP errors** and **observed p95 under 1000 milliseconds** on the named test machine. This is a practical test threshold, **not** a promise of production service latency. Record p50/p95/p99, concurrency, OS, Python, HTTP success rate and duration using:

    PYTHONPATH=src:. uv run --frozen python scripts/benchmark_api.py --requests 120 --concurrency 4 --out evaluations/performance/local_http.json

Run against the **actual Docker service** on `127.0.0.1:8002`. The GitHub Actions definition includes a real Docker benchmark, but the previous release passed [GitHub Actions](https://github.com/mohammadfarhanian/ModelRescue/actions/runs/44922757668); the cleanup revision requires fresh verification. Cold-start/crash-timeout stress tests are still additional full-spec work. Do not insert guessed numbers in reports.
