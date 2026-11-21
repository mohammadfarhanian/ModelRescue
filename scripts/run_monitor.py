"""Generate reproducible synthetic input drift reports."""

import argparse
import json
from pathlib import Path

from modelrescue.monitoring import run_monitor_scenario


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scenario",
        required=True,
        choices=["baseline", "shifted", "frequency_shift", "numeric_missing"],
    )
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    report = run_monitor_scenario(args.scenario)

    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2) + "\n"
    )

    print(
        f"Scenario: {report['scenario']} | "
        f"Status: {report['status']} | "
        f"Alerts: {report['alerts']}"
    )


if __name__ == "__main__":
    main()
