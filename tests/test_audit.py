
def test_audit_detects_forbidden_features():
    from modelrescue.audit import find_forbidden_features

    features = [
        "depot_id",
        "planned_distance_km",
        "final_status",
        "actual_duration_min",
        "delivered_at",
        "is_late",
    ]

    detected = find_forbidden_features(features)

    assert detected == [
        "final_status",
        "actual_duration_min",
        "delivered_at",
        "is_late",
    ]


def test_audit_detects_shared_parcel_ids():
    from modelrescue.audit import find_shared_parcel_ids

    train_ids = ["P00001", "P00002", "P00003"]
    test_ids = ["P00003", "P00004", "P00005"]

    shared = find_shared_parcel_ids(train_ids, test_ids)

    assert shared == ["P00003"]


def test_audit_counts_duplicate_parcels():
    from modelrescue.audit import count_duplicate_parcels
    from modelrescue.data import generate_delivery_data

    df = generate_delivery_data(n_parcels=50, seed=2026)

    assert count_duplicate_parcels(df) == 5

    # Removing duplicate IDs should leave zero duplicates.
    unique_df = df.drop_duplicates(subset="parcel_id")
    assert count_duplicate_parcels(unique_df) == 0


def test_audit_summary_reports_known_defects():
    from sklearn.model_selection import train_test_split
    from modelrescue.data import generate_delivery_data
    from modelrescue.audit import build_audit_summary

    df = generate_delivery_data(n_parcels=50, seed=2026)

    train_idx, test_idx = train_test_split(
        df.index, test_size=0.25, random_state=2026
    )

    summary = build_audit_summary(
        df=df,
        features=["final_status"],
        train_ids=df.loc[train_idx, "parcel_id"].tolist(),
        test_ids=df.loc[test_idx, "parcel_id"].tolist(),
    )

    assert summary["forbidden_features"] == ["final_status"]
    assert summary["duplicate_parcel_rows"] == 5
    assert summary["shared_parcel_ids"] == ["P00016"]
    assert summary["train_rows"] == 41
    assert summary["test_rows"] == 14
