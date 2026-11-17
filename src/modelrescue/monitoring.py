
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
    if reference.empty or recent.empty:
        raise ValueError("Both datasets must contain rows")

    drifted_features = []

    for column in NUMERICAL:
        baseline_mean = reference[column].mean()
        baseline_std = reference[column].std(ddof=0)
        shift = abs(recent[column].mean() - baseline_mean)

        if (
            (baseline_std == 0 and shift > 0)
            or (baseline_std > 0 and shift / baseline_std > threshold)
        ):
            drifted_features.append(column)

    for column in CATEGORICAL:
        unknown = set(recent[column].dropna()) - set(
            reference[column].dropna()
        )
        if unknown:
            drifted_features.append(column)

    return drifted_features


def run_monitor_scenario(scenario: str) -> dict:
    """Run a reproducible, unlabeled synthetic input-drift check."""
    from modelrescue.data import generate_delivery_data
    from modelrescue.modeling import split_by_parcel_time

    if scenario not in ("baseline", "shifted"):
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

    alerts = detect_input_drift(
        reference, recent, threshold=1.0
    )

    details = {}

    for column in NUMERICAL:
        baseline = reference[column]
        current = recent[column]
        std = baseline.std(ddof=0)

        details[column] = {
            "reference_mean": float(baseline.mean()),
            "recent_mean": float(current.mean()),
            "standardized_mean_shift": (
                float(abs(current.mean() - baseline.mean()) / std)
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
