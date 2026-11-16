
"""Simple checks for ML data leakage and evaluation problems."""

FORBIDDEN_FEATURES = {
    "actual_duration_min",
    "delivered_at",
    "final_status",
    "is_late",
}


def find_forbidden_features(features: list[str]) -> list[str]:
    """Return forbidden features in their original order."""
    return [
        feature
        for feature in features
        if feature in FORBIDDEN_FEATURES
    ]


def find_shared_parcel_ids(
    train_ids: list[str],
    test_ids: list[str],
) -> list[str]:
    """Find parcel IDs appearing in both train and test."""
    return sorted(set(train_ids) & set(test_ids))
