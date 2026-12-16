"""Day 1, Task 2: first behavior test (written before implementation)."""

import pandas as pd

from modelrescue.data import generate_delivery_data


def test_fixed_seed_reproduces_same_dataset():
    first = generate_delivery_data(n_parcels=50, seed=2026)
    same_seed = generate_delivery_data(n_parcels=50, seed=2026)
    different_seed = generate_delivery_data(n_parcels=50, seed=2027)

    pd.testing.assert_frame_equal(first, same_seed)
    assert not first.equals(different_seed), "Changing the seed must change the data"


def test_generated_data_has_required_columns():
    df = generate_delivery_data(n_parcels=50, seed=2026)

    required_columns = {
        "parcel_id",
        "depot_id",
        "service_level",
        "planned_distance_km",
        "parcel_weight_kg",
        "promised_duration_min",
        "dispatch_hour",
        "dispatch_weekday",
        "planned_dispatch_at",
        "promised_at",
        "delivered_at",
        "actual_duration_min",
        "final_status",
        "is_late",
    }

    missing = required_columns - set(df.columns)
    assert not missing, f"Missing columns: {missing}"


def test_generator_plants_duplicate_parcel_rows():
    df = generate_delivery_data(n_parcels=50, seed=2026)

    assert df["parcel_id"].nunique() == 50
    assert len(df) == 55
    assert df.duplicated().sum() == 5


def test_manifest_documents_planted_issues():
    from modelrescue import data

    df = data.generate_delivery_data(n_parcels=50, seed=2026)
    manifest = data.build_issues_manifest(df, seed=2026)

    assert manifest["seed"] == 2026
    assert manifest["n_unique_parcels"] == 50
    assert manifest["total_rows"] == 55

    issues = manifest["planted_issues"]
    assert issues["exact_duplicate_rows"] == 5
    assert set(issues["post_outcome_columns"]) == {
        "actual_duration_min",
        "delivered_at",
        "final_status",
    }
