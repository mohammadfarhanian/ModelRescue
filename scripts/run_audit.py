
"""Audit intentionally invalid and corrected ML workflows."""

import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.model_selection import train_test_split

from modelrescue.data import generate_delivery_data
from modelrescue.legacy import demonstrate_global_preprocessing_fit
from modelrescue.audit import (
    count_duplicate_parcels,
    find_forbidden_features,
    find_shared_parcel_ids,
    find_out_of_train_fit_ids,
)
from modelrescue.modeling import (
    split_by_parcel_time,
    train_logistic_baseline,
)


def run_audit(mode):
    # Separate audit fixture; does not access the frozen v1 holdout.
    df = generate_delivery_data(n_parcels=50, seed=2026)
    train, dev, holdout = split_by_parcel_time(df)

    if mode == "legacy":
        random_train, random_test = train_test_split(
            df, test_size=0.25, random_state=2026
        )

        fit_record = demonstrate_global_preprocessing_fit(df)

        findings = {
            "AUD-TARGET-001": find_forbidden_features(
                ["final_status"]
            ),
            "AUD-DUP-001": count_duplicate_parcels(df),
            "AUD-SPLIT-001": find_shared_parcel_ids(
                random_train["parcel_id"],
                random_test["parcel_id"],
            ),
            "AUD-PREPROC-001": find_out_of_train_fit_ids(
                fit_record["fit_parcel_ids"],
                random_train["parcel_id"],
            ),
        }

        return {
            "mode": "legacy",
            "status": "EXPECTED_INVALID",
            "findings": findings,
            "preprocessing_fit_means": fit_record["feature_means"],
        }

    if mode == "repaired":
        train = train.drop_duplicates(subset="parcel_id")
        dev = dev.drop_duplicates(subset="parcel_id")
        holdout = holdout.drop_duplicates(subset="parcel_id")

        model = train_logistic_baseline(train)

        numerical = [
            "planned_distance_km",
            "parcel_weight_kg",
            "promised_duration_min",
            "dispatch_hour",
            "dispatch_weekday",
        ]

        scaler = model.named_steps[
            "preprocess"
        ].named_transformers_["numerical"]

        checks = {
            "no_forbidden_features": not find_forbidden_features(
                list(model.feature_names_in_)
            ),
            "no_cross_split_overlap": not any([
                find_shared_parcel_ids(
                    train["parcel_id"], dev["parcel_id"]
                ),
                find_shared_parcel_ids(
                    train["parcel_id"], holdout["parcel_id"]
                ),
                find_shared_parcel_ids(
                    dev["parcel_id"], holdout["parcel_id"]
                ),
            ]),
            "no_duplicates": all(
                count_duplicate_parcels(part) == 0
                for part in (train, dev, holdout)
            ),
            "train_only_preprocessing": bool(
                np.allclose(
                    scaler.mean_,
                    train[numerical].mean().to_numpy(),
                )
            ),
            "chronological_order": bool(
                train["planned_dispatch_at"].max()
                < dev["planned_dispatch_at"].min()
                < holdout["planned_dispatch_at"].min()
            ),
        }

        return {
            "mode": "repaired",
            "status": "PASS" if all(checks.values()) else "FAIL",
            "checks": checks,
        }

    raise ValueError(f"Unknown audit mode: {mode}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--mode", required=True, choices=["legacy", "repaired"]
    )
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    report = run_audit(args.mode)

    path = Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n")

    print(json.dumps(report, indent=2))

    if report["status"] not in ("PASS", "EXPECTED_INVALID"):
        raise SystemExit(1)
