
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
