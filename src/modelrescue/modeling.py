
import pandas as pd

from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression

def split_by_parcel_time(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split records chronologically without sharing parcel IDs."""

    # Order unique parcels by their first dispatch time.
    parcels = (
        df.groupby("parcel_id")["planned_dispatch_at"]
        .min()
        .sort_values()
        .index.tolist()
    )

    n = len(parcels)
    train_end = int(n * 0.6)
    dev_end = int(n * 0.8)

    train_ids = set(parcels[:train_end])
    dev_ids = set(parcels[train_end:dev_end])
    holdout_ids = set(parcels[dev_end:])

    train = df[df["parcel_id"].isin(train_ids)].copy()
    dev = df[df["parcel_id"].isin(dev_ids)].copy()
    holdout = df[df["parcel_id"].isin(holdout_ids)].copy()

    return train, dev, holdout


def train_dummy_baseline(train: pd.DataFrame) -> Pipeline:
    """Train a baseline using unique parcels only."""

    features = [
        "depot_id",
        "service_level",
        "planned_distance_km",
        "parcel_weight_kg",
        "promised_duration_min",
        "dispatch_hour",
        "dispatch_weekday",
    ]

    train_unique = train.drop_duplicates(subset="parcel_id")

    model = Pipeline([
        ("classifier", DummyClassifier(strategy="prior")),
    ])

    model.fit(
        train_unique[features],
        train_unique["is_late"],
    )

    return model


def train_logistic_baseline(train: pd.DataFrame) -> Pipeline:
    """Train a leakage-safe logistic regression pipeline."""

    categorical_features = [
        "depot_id",
        "service_level",
    ]

    numerical_features = [
        "planned_distance_km",
        "parcel_weight_kg",
        "promised_duration_min",
        "dispatch_hour",
        "dispatch_weekday",
    ]

    features = categorical_features + numerical_features

    # Each parcel contributes only once.
    train_unique = train.drop_duplicates(subset="parcel_id")

    preprocess = ColumnTransformer([
        (
            "categorical",
            OneHotEncoder(handle_unknown="ignore"),
            categorical_features,
        ),
        (
            "numerical",
            StandardScaler(),
            numerical_features,
        ),
    ])

    model = Pipeline([
        ("preprocess", preprocess),
        ("classifier", LogisticRegression(max_iter=1000)),
    ])

    model.fit(
        train_unique[features],
        train_unique["is_late"],
    )

    return model
