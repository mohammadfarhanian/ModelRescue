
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
