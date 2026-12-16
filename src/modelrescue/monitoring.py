"""Explainable input drift checks for synthetic monitoring scenarios."""

import math
from numbers import Real

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

NUMERICAL = [
    "planned_distance_km",
    "parcel_weight_kg",
    "promised_duration_min",
    "dispatch_hour",
    "dispatch_weekday",
]

CATEGORICAL = ["depot_id", "service_level"]

MISSINGNESS_THRESHOLD = 0.10
CATEGORICAL_THRESHOLD = 0.25
KS_THRESHOLD = 0.30
MEAN_SHIFT_THRESHOLD = 1.0


def _finite_or_none(value):
    value = float(value)
    return value if math.isfinite(value) else None


def _validate_windows(reference, recent, threshold):
    if (
        isinstance(threshold, bool)
        or not isinstance(threshold, Real)
        or not math.isfinite(threshold)
        or threshold < 0
    ):
        raise ValueError("Monitoring threshold must be finite and nonnegative")

    required = NUMERICAL + CATEGORICAL

    for name, frame in (
        ("reference", reference),
        ("recent", recent),
    ):
        if not isinstance(frame, pd.DataFrame):
            raise ValueError(f"{name} must be a DataFrame")

        if len(frame) < 2:
            raise ValueError("Monitoring requires at least 2 rows per window")

        if frame.columns.has_duplicates:
            raise ValueError(f"{name} contains duplicate columns")

        missing = set(required) - set(frame.columns)

        if missing:
            raise ValueError(f"{name} missing required columns: {sorted(missing)}")


def _missingness_details(baseline, current):
    reference_rate = float(baseline.isna().mean())
    recent_rate = float(current.isna().mean())
    change = abs(recent_rate - reference_rate)

    reasons = []

    if change > MISSINGNESS_THRESHOLD:
        reasons.append("missingness_shift")

    if current.notna().sum() == 0:
        reasons.append("all_recent_values_missing")

    return {
        "reference_count": int(baseline.notna().sum()),
        "recent_count": int(current.notna().sum()),
        "reference_missing": int(baseline.isna().sum()),
        "recent_missing": int(current.isna().sum()),
        "reference_missing_rate": reference_rate,
        "recent_missing_rate": recent_rate,
        "missingness_change": change,
        "missingness_threshold": MISSINGNESS_THRESHOLD,
        "alert_reasons": reasons,
    }


def _numeric_details(reference, recent, column, threshold):
    baseline = pd.to_numeric(reference[column], errors="raise")
    current = pd.to_numeric(recent[column], errors="raise")

    for name, series in (
        ("reference", baseline),
        ("recent", current),
    ):
        values = series.dropna().to_numpy()

        if not np.isfinite(values).all():
            raise ValueError(f"Nonfinite {name} values: {column}")

    if baseline.notna().sum() == 0:
        raise ValueError(f"All reference values missing: {column}")

    details = _missingness_details(baseline, current)
    reasons = details["alert_reasons"]

    baseline_mean = _finite_or_none(baseline.mean())
    current_mean = _finite_or_none(current.mean())
    std = _finite_or_none(baseline.std(ddof=0))

    standardized_shift = None
    ks_distance = None

    if current.notna().any():
        shift = abs(float(current.mean()) - float(baseline.mean()))

        if std == 0 and shift > 0:
            reasons.append("constant_reference_shift")
        elif std is not None and std > 0:
            standardized_shift = _finite_or_none(shift / std)

            if shift / std > threshold:
                reasons.append("mean_shift")

        ks_distance = float(
            ks_2samp(
                baseline.dropna().to_numpy(),
                current.dropna().to_numpy(),
            ).statistic
        )

        if ks_distance > KS_THRESHOLD:
            reasons.append("numeric_distribution_shift")

    details.update(
        {
            "reference_mean": baseline_mean,
            "recent_mean": current_mean,
            "reference_std": std,
            "standardized_mean_shift": standardized_shift,
            "mean_shift_threshold_std": float(threshold),
            "ks_distance": ks_distance,
            "ks_threshold": KS_THRESHOLD,
            "status": "ALERT" if reasons else "OK",
        }
    )

    return details


def _categorical_details(reference, recent, column):
    baseline = reference[column]
    current = recent[column]

    if baseline.notna().sum() == 0:
        raise ValueError(f"All reference categories missing: {column}")

    for name, series in (
        ("reference", baseline),
        ("recent", current),
    ):
        if not all(isinstance(value, str) for value in series.dropna()):
            raise ValueError(f"Invalid categorical value in {name}: {column}")

    details = _missingness_details(baseline, current)
    reasons = details["alert_reasons"]

    # Keep missingness separate from literal category values.
    baseline_counts = baseline.dropna().value_counts() / len(baseline)

    current_counts = current.dropna().value_counts() / len(current)

    categories = baseline_counts.index.union(current_counts.index)

    tvd = 0.5 * (
        sum(
            abs(baseline_counts.get(category, 0.0) - current_counts.get(category, 0.0))
            for category in categories
        )
        + details["missingness_change"]
    )

    unknown = sorted(set(current.dropna()) - set(baseline.dropna()))

    if unknown:
        reasons.append("unknown_categories")

    if tvd > CATEGORICAL_THRESHOLD:
        reasons.append("categorical_distribution_shift")

    details.update(
        {
            "unknown_categories": unknown,
            "total_variation_distance": float(tvd),
            "tvd_threshold": CATEGORICAL_THRESHOLD,
            "status": "ALERT" if reasons else "OK",
        }
    )

    return details


def calculate_drift_details(
    reference,
    recent,
    threshold=MEAN_SHIFT_THRESHOLD,
):
    """Calculate statistics and alert reasons in one pass."""
    _validate_windows(reference, recent, threshold)

    details = {}

    for column in NUMERICAL:
        details[column] = _numeric_details(reference, recent, column, threshold)

    for column in CATEGORICAL:
        details[column] = _categorical_details(reference, recent, column)

    return details


def _alerted_features(details):
    return [column for column, detail in details.items() if detail["alert_reasons"]]


def detect_input_drift(
    reference,
    recent,
    threshold=MEAN_SHIFT_THRESHOLD,
):
    """Return features with one or more drift alert reasons."""
    return _alerted_features(calculate_drift_details(reference, recent, threshold))


def run_monitor_scenario(scenario: str) -> dict:
    """Compare predefined synthetic windows, not live traffic."""
    from modelrescue.contracts import FEATURE_CONTRACT
    from modelrescue.data import generate_delivery_data
    from modelrescue.modeling import split_by_parcel_time

    if scenario not in (
        "baseline",
        "shifted",
        "frequency_shift",
        "numeric_missing",
    ):
        raise ValueError("Unknown monitoring scenario")

    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, _, _ = split_by_parcel_time(df)

    columns = CATEGORICAL + NUMERICAL

    reference = train.drop_duplicates(subset="parcel_id")[columns].copy()

    recent = reference.copy()

    if scenario == "shifted":
        recent["planned_distance_km"] += 200
        recent["depot_id"] = "D99"
    elif scenario == "frequency_shift":
        recent["service_level"] = "express"
    elif scenario == "numeric_missing":
        recent["planned_distance_km"] = float("nan")

    details = calculate_drift_details(reference, recent)

    alerts = _alerted_features(details)

    return {
        "scenario": scenario,
        "status": "ALERT" if alerts else "OK",
        # Retained for compatibility with the earlier API.
        "model_version": "v1",
        "reference_model_version": "v1",
        "monitoring_scope": "synthetic_scenario",
        "serving_model_evaluated": False,
        "feature_contract": FEATURE_CONTRACT,
        "dataset_seed": 2026,
        "reference_rows": len(reference),
        "recent_rows": len(recent),
        "threshold_std": MEAN_SHIFT_THRESHOLD,
        "labels_available": False,
        "automatic_actions": False,
        "alerts": alerts,
        "details": details,
        "note": (
            "Predefined synthetic input drift demonstration "
            "using training-partition reference data associated "
            "with v1, not the currently active serving model. "
            "Thresholds are not production-calibrated. "
            "Input drift is not proof of reduced model accuracy. "
            "No holdout labels were accessed. "
            "No automatic retraining or rollback is triggered."
        ),
    }
