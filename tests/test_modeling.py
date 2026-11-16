
from modelrescue.data import generate_delivery_data


def test_split_prevents_parcel_overlap():
    from modelrescue.modeling import split_by_parcel_time

    df = generate_delivery_data(n_parcels=50, seed=2026)

    train, dev, holdout = split_by_parcel_time(df)

    train_ids = set(train["parcel_id"])
    dev_ids = set(dev["parcel_id"])
    holdout_ids = set(holdout["parcel_id"])

    # All partitions must contain records.
    assert all(len(part) > 0 for part in (train, dev, holdout))

    # No parcel can appear in multiple partitions.
    assert train_ids.isdisjoint(dev_ids)
    assert train_ids.isdisjoint(holdout_ids)
    assert dev_ids.isdisjoint(holdout_ids)

    # Every original record must be accounted for.
    assert len(train) + len(dev) + len(holdout) == len(df)


def test_split_respects_chronological_order():
    from modelrescue.modeling import split_by_parcel_time

    df = generate_delivery_data(n_parcels=50, seed=2026)

    # Shuffle rows to ensure splitting does not depend on row order.
    df = df.sample(frac=1, random_state=42)

    train, dev, holdout = split_by_parcel_time(df)

    assert (
        train["planned_dispatch_at"].max()
        < dev["planned_dispatch_at"].min()
    )

    assert (
        dev["planned_dispatch_at"].max()
        < holdout["planned_dispatch_at"].min()
    )


import pytest

def test_dummy_baseline_uses_unique_training_parcels():
    from modelrescue.modeling import (
        train_dummy_baseline,
        split_by_parcel_time,
    )

    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, dev, _ = split_by_parcel_time(df)

    model = train_dummy_baseline(train)

    features = [
        "depot_id",
        "service_level",
        "planned_distance_km",
        "parcel_weight_kg",
        "promised_duration_min",
        "dispatch_hour",
        "dispatch_weekday",
    ]

    dev_unique = dev.drop_duplicates(subset="parcel_id")
    probabilities = model.predict_proba(dev_unique[features])[:, 1]

    assert len(probabilities) == 200

    # 140 late parcels among 600 unique training parcels.
    assert all(
        p == pytest.approx(140 / 600)
        for p in probabilities
    )


def test_logistic_baseline_ignores_outcome_features():
    import numpy as np
    from sklearn.pipeline import Pipeline
    from modelrescue.modeling import (
        split_by_parcel_time,
        train_logistic_baseline,
    )

    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, dev, _ = split_by_parcel_time(df)

    model = train_logistic_baseline(train)

    assert isinstance(model, Pipeline)
    assert "preprocess" in model.named_steps

    dev = dev.drop_duplicates(subset="parcel_id")
    probabilities = model.predict_proba(dev)[:, 1]

    assert len(probabilities) == 200
    assert np.isfinite(probabilities).all()
    assert ((probabilities >= 0) & (probabilities <= 1)).all()

    # Changing post-outcome information must not affect predictions.
    modified = dev.copy()
    modified["final_status"] = "late"
    modified["actual_duration_min"] = -999
    modified["is_late"] = 1

    changed_probabilities = model.predict_proba(modified)[:, 1]

    np.testing.assert_allclose(
        probabilities,
        changed_probabilities,
    )


def test_scaler_uses_training_data_only():
    import numpy as np
    from modelrescue.modeling import (
        split_by_parcel_time,
        train_logistic_baseline,
    )

    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, _, _ = split_by_parcel_time(df)

    model = train_logistic_baseline(train)

    numerical_features = [
        "planned_distance_km",
        "parcel_weight_kg",
        "promised_duration_min",
        "dispatch_hour",
        "dispatch_weekday",
    ]

    train_unique = train.drop_duplicates(subset="parcel_id")

    expected_means = train_unique[numerical_features].mean().to_numpy()

    scaler = model.named_steps["preprocess"].named_transformers_["numerical"]

    np.testing.assert_allclose(
        scaler.mean_,
        expected_means,
    )
