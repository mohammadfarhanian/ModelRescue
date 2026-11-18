
"""Basic input drift checks for delivery predictions."""

NUMERICAL = [
    "planned_distance_km",
    "parcel_weight_kg",
    "promised_duration_min",
    "dispatch_hour",
    "dispatch_weekday",
]

CATEGORICAL = ["depot_id", "service_level"]


def detect_input_drift(reference, recent, threshold=1.0):
    """Detect mean, categorical-distribution and missingness shifts."""
    import numpy as np
    import pandas as pd
    from scipy.stats import ks_2samp

    if reference.empty or recent.empty:
        raise ValueError("Both datasets must contain rows")

    required = NUMERICAL + CATEGORICAL
    for name, frame in (("reference", reference), ("recent", recent)):
        missing = set(required) - set(frame.columns)
        if missing:
            raise ValueError(
                f"{name} missing required columns: {sorted(missing)}"
            )

    # Reject monitoring windows too small for comparison.
    if len(reference) < 2 or len(recent) < 2:
        raise ValueError("Monitoring requires at least 2 rows per window")

    for column in CATEGORICAL:
        if reference[column].notna().sum() == 0:
            raise ValueError(
                f"All reference categories missing: {column}"
            )

        for name, frame in (
            ("reference", reference),
            ("recent", recent),
        ):
            values = frame[column].dropna()
            if not all(isinstance(value, str) for value in values):
                raise ValueError(
                    f"Invalid categorical value in {name}: {column}"
                )

    drifted_features = []

    # Demo thresholds, not calibrated against the final holdout.
    missingness_threshold = 0.10
    categorical_threshold = 0.25

    for column in NUMERICAL:
        baseline = pd.to_numeric(reference[column], errors="raise")
        current = pd.to_numeric(recent[column], errors="raise")

        if not np.isfinite(baseline.dropna().to_numpy()).all():
            raise ValueError(f"Nonfinite reference values: {column}")
        if not np.isfinite(current.dropna().to_numpy()).all():
            raise ValueError(f"Nonfinite recent values: {column}")

        if baseline.notna().sum() == 0:
            raise ValueError(f"All reference values missing: {column}")

        baseline_missing = float(baseline.isna().mean())
        current_missing = float(current.isna().mean())

        if abs(current_missing - baseline_missing) > missingness_threshold:
            drifted_features.append(column)
            continue

        if current.notna().sum() == 0:
            drifted_features.append(column)
            continue

        baseline_mean = baseline.mean()
        baseline_std = baseline.std(ddof=0)
        shift = abs(current.mean() - baseline_mean)

        if (
            (baseline_std == 0 and shift > 0)
            or (baseline_std > 0 and shift / baseline_std > threshold)
        ):
            drifted_features.append(column)

        # Detect distribution changes that a mean check misses.
        ks_distance = float(
            ks_2samp(
                baseline.dropna().to_numpy(),
                current.dropna().to_numpy(),
            ).statistic
        )

        if ks_distance > 0.30 and column not in drifted_features:
            drifted_features.append(column)

    for column in CATEGORICAL:
        baseline_missing = float(reference[column].isna().mean())
        current_missing = float(recent[column].isna().mean())

        baseline_counts = (
            reference[column]
            .astype("string")
            .fillna("__MISSING__")
            .value_counts(normalize=True)
        )
        current_counts = (
            recent[column]
            .astype("string")
            .fillna("__MISSING__")
            .value_counts(normalize=True)
        )

        categories = baseline_counts.index.union(current_counts.index)

        tvd = 0.5 * sum(
            abs(
                baseline_counts.get(category, 0.0)
                - current_counts.get(category, 0.0)
            )
            for category in categories
        )

        unknown = (
            set(recent[column].dropna())
            - set(reference[column].dropna())
        )

        if (
            unknown
            or tvd > categorical_threshold
            or abs(current_missing - baseline_missing)
            > missingness_threshold
        ):
            drifted_features.append(column)

    return drifted_features


def run_monitor_scenario(scenario: str) -> dict:
    """Run a reproducible, unlabeled synthetic input-drift check."""
    from modelrescue.data import generate_delivery_data
    from modelrescue.modeling import split_by_parcel_time

    if scenario not in (
        "baseline", "shifted",
        "frequency_shift", "numeric_missing"
    ):
        raise ValueError("Unknown monitoring scenario")

    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, _, _ = split_by_parcel_time(df)

    # Only training-partition, pre-dispatch fields.
    columns = CATEGORICAL + NUMERICAL
    reference = (
        train.drop_duplicates(subset="parcel_id")[columns].copy()
    )
    recent = reference.copy()

    if scenario == "shifted":
        recent["planned_distance_km"] += 200
        recent["depot_id"] = "D99"
    elif scenario == "frequency_shift":
        recent["service_level"] = "express"
    elif scenario == "numeric_missing":
        recent["planned_distance_km"] = float("nan")

    alerts = detect_input_drift(
        reference, recent, threshold=1.0
    )

    import math

    def finite_or_none(value):
        value = float(value)
        return value if math.isfinite(value) else None

    details = {}

    for column in NUMERICAL:
        baseline = reference[column]
        current = recent[column]
        std = baseline.std(ddof=0)

        details[column] = {
            "reference_mean": finite_or_none(baseline.mean()),
            "recent_mean": finite_or_none(current.mean()),
            "standardized_mean_shift": (
                finite_or_none(abs(current.mean() - baseline.mean()) / std)
                if std > 0 else None
            ),
            "reference_missing": int(baseline.isna().sum()),
            "recent_missing": int(current.isna().sum()),
        }

    for column in CATEGORICAL:
        unknown = sorted(
            set(recent[column].dropna())
            - set(reference[column].dropna())
        )

        details[column] = {
            "unknown_categories": unknown,
            "reference_missing": int(
                reference[column].isna().sum()
            ),
            "recent_missing": int(
                recent[column].isna().sum()
            ),
        }

    # Include measured drift values in the API report.
    from scipy.stats import ks_2samp

    for column in NUMERICAL:
        baseline = reference[column].dropna()
        current = recent[column].dropna()

        details[column].update({
            "status": "ALERT" if column in alerts else "OK",
            "reference_count": int(len(baseline)),
            "recent_count": int(len(current)),
            "reference_missing_rate": float(
                reference[column].isna().mean()
            ),
            "recent_missing_rate": float(
                recent[column].isna().mean()
            ),
            "missingness_threshold": 0.10,
            "mean_shift_threshold_std": 1.0,
            "ks_distance": (
                float(ks_2samp(baseline, current).statistic)
                if len(baseline) and len(current)
                else None
            ),
            "ks_threshold": 0.30,
        })

    for column in CATEGORICAL:
        baseline_counts = (
            reference[column].astype("string")
            .fillna("__MISSING__")
            .value_counts(normalize=True)
        )
        current_counts = (
            recent[column].astype("string")
            .fillna("__MISSING__")
            .value_counts(normalize=True)
        )

        categories = baseline_counts.index.union(
            current_counts.index
        )

        tvd = 0.5 * sum(
            abs(
                baseline_counts.get(category, 0.0)
                - current_counts.get(category, 0.0)
            )
            for category in categories
        )

        details[column].update({
            "status": "ALERT" if column in alerts else "OK",
            "reference_count": int(reference[column].notna().sum()),
            "recent_count": int(recent[column].notna().sum()),
            "reference_missing_rate": float(
                reference[column].isna().mean()
            ),
            "recent_missing_rate": float(
                recent[column].isna().mean()
            ),
            "missingness_threshold": 0.10,
            "total_variation_distance": float(tvd),
            "tvd_threshold": 0.25,
        })

    return {
        "scenario": scenario,
        "status": "ALERT" if alerts else "OK",
        "model_version": "v1",
        "feature_contract": "pre_dispatch_v1",
        "dataset_seed": 2026,
        "reference_rows": len(reference),
        "recent_rows": len(recent),
        "threshold_std": 1.0,
        "labels_available": False,
        "alerts": alerts,
        "details": details,
        "note": (
            "Input drift is not proof of reduced model accuracy. "
            "No holdout labels were accessed."
        ),
    }
