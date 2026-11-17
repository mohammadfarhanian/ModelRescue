import pandas as pd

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


def count_duplicate_parcels(df: pd.DataFrame) -> int:
    """Count records with previously seen parcel IDs."""
    return int(df["parcel_id"].duplicated().sum())


def build_audit_summary(
    df: pd.DataFrame,
    features: list[str],
    train_ids: list[str],
    test_ids: list[str],
) -> dict:
    """Summarize known data and evaluation defects."""
    return {
        "forbidden_features": find_forbidden_features(features),
        "duplicate_parcel_rows": count_duplicate_parcels(df),
        "shared_parcel_ids": find_shared_parcel_ids(
            train_ids, test_ids
        ),
        "train_rows": len(train_ids),
        "test_rows": len(test_ids),
    }


def find_out_of_train_fit_ids(fit_ids, train_ids):
    """Find parcels used to fit preprocessing outside training."""
    return sorted(set(fit_ids) - set(train_ids))
