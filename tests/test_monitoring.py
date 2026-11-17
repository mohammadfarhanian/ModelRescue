
from modelrescue.data import generate_delivery_data
from modelrescue.monitoring import detect_input_drift


def test_identical_data_has_no_drift():
    reference = generate_delivery_data(100, seed=2026)

    assert detect_input_drift(reference, reference.copy()) == []


def test_detects_distance_and_category_drift():
    reference = generate_delivery_data(100, seed=2026)
    recent = reference.copy()

    recent["planned_distance_km"] += 200
    recent["service_level"] = "priority"

    drift = detect_input_drift(reference, recent)

    assert "planned_distance_km" in drift
    assert "service_level" in drift


def test_outcome_changes_do_not_affect_drift():
    reference = generate_delivery_data(100, seed=2026)
    recent = reference.copy()

    recent["is_late"] = 1
    recent["final_status"] = "late"

    assert detect_input_drift(reference, recent) == []
