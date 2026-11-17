
"""Intentionally invalid ML reference for audit demonstration only."""

import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score


def run_invalid_reference(df: pd.DataFrame, seed: int) -> dict:
    """Demonstrate invalid evaluation caused by target leakage."""

    # INVALID: final_status is only known after delivery.
    X = pd.DataFrame({
        "final_status": (df["final_status"] == "late").astype(int)
    })
    y = df["is_late"]

    # INVALID: random row split ignores duplicated parcel IDs.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=seed
    )

    model = DecisionTreeClassifier(
        max_depth=1,
        random_state=seed,
    )
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    return {
        "status": "INVALID",
        "features_used": ["final_status"],
        "accuracy": float(accuracy_score(y_test, predictions)),
        "reason": (
            "Post-outcome target leakage and "
            "non-grouped random train/test split."
        ),
    }


def demonstrate_global_preprocessing_fit(df):
    """Intentionally INVALID: fit preprocessing before splitting."""
    from sklearn.preprocessing import StandardScaler

    rows = df.drop_duplicates(subset="parcel_id")
    features = ["planned_distance_km", "parcel_weight_kg"]

    scaler = StandardScaler()
    scaler.fit(rows[features])

    return {
        "fit_parcel_ids": sorted(rows["parcel_id"].tolist()),
        "feature_means": scaler.mean_.tolist(),
    }
