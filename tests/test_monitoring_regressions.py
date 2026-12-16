import pandas as pd

from modelrescue.monitoring import detect_input_drift


def make_reference():
    return pd.DataFrame(
        {
            "planned_distance_km": list(range(10, 34)),
            "parcel_weight_kg": [2.0] * 24,
            "promised_duration_min": [180] * 24,
            "dispatch_hour": [10] * 24,
            "dispatch_weekday": [2] * 24,
            "depot_id": ["D01"] * 24,
            "service_level": ["standard"] * 12 + ["express"] * 12,
        }
    )


def test_existing_category_frequency_shift_detected():
    reference = make_reference()
    recent = reference.copy()

    # No new categories; only their proportions change.
    recent["service_level"] = "express"

    alerts = detect_input_drift(reference, recent)

    assert "service_level" in alerts


def test_completely_missing_numeric_feature_detected():
    reference = make_reference()
    recent = reference.copy()

    recent["planned_distance_km"] = float("nan")

    alerts = detect_input_drift(reference, recent)

    assert "planned_distance_km" in alerts


def test_numeric_distribution_shift_with_unchanged_mean():
    reference = make_reference()
    recent = reference.copy()

    # Both distributions have mean 21.5 km.
    # Reference: distances 10, 11, ..., 33.
    # Recent: half 10 km, half 33 km.
    recent["planned_distance_km"] = [10.0] * 12 + [33.0] * 12

    assert (
        reference["planned_distance_km"].mean() == recent["planned_distance_km"].mean()
    )

    alerts = detect_input_drift(reference, recent)

    assert "planned_distance_km" in alerts


def test_frequency_shift_scenario_reports_tvd():
    import json

    from modelrescue.monitoring import run_monitor_scenario

    report = run_monitor_scenario("frequency_shift")

    assert report["status"] == "ALERT"
    assert "service_level" in report["alerts"]

    detail = report["details"]["service_level"]
    assert detail["total_variation_distance"] > 0.25
    assert detail["status"] == "ALERT"
    assert report["labels_available"] is False

    json.dumps(report, allow_nan=False)


def test_numeric_missing_scenario_reports_missingness():
    import json

    from modelrescue.monitoring import run_monitor_scenario

    report = run_monitor_scenario("numeric_missing")

    assert report["status"] == "ALERT"
    assert "planned_distance_km" in report["alerts"]

    detail = report["details"]["planned_distance_km"]
    assert detail["recent_missing_rate"] == 1.0
    assert detail["status"] == "ALERT"
    assert report["labels_available"] is False

    # API responses must not contain NaN or Infinity.
    json.dumps(report, allow_nan=False)


def test_empty_batch_rejected():
    import pytest

    reference = make_reference()

    with pytest.raises(ValueError):
        detect_input_drift(reference, reference.iloc[:0])


def test_missing_required_column_rejected():
    import pytest

    reference = make_reference()
    recent = reference.drop(columns=["service_level"])

    with pytest.raises(ValueError, match="missing required columns"):
        detect_input_drift(reference, recent)


def test_infinite_numeric_value_rejected():
    import pytest

    reference = make_reference()
    recent = reference.copy()
    recent["planned_distance_km"] = recent["planned_distance_km"].astype(float)
    recent.loc[0, "planned_distance_km"] = float("inf")

    with pytest.raises(ValueError, match="Nonfinite"):
        detect_input_drift(reference, recent)


def test_single_row_window_rejected():
    import pytest

    reference = make_reference().iloc[:1].copy()

    with pytest.raises(ValueError):
        detect_input_drift(reference, reference.copy())


def test_invalid_categorical_type_rejected():
    import pytest

    reference = make_reference()
    recent = reference.copy()
    recent["service_level"] = recent["service_level"].astype(object)
    recent.loc[0, "service_level"] = 123

    with pytest.raises(ValueError):
        detect_input_drift(reference, recent)


def test_all_missing_categorical_reference_rejected():
    import pytest

    reference = make_reference()
    recent = reference.copy()

    reference["service_level"] = None
    recent["service_level"] = None

    with pytest.raises(ValueError):
        detect_input_drift(reference, recent)


def test_invalid_monitoring_thresholds_rejected():
    import pytest

    reference = make_reference()

    for threshold in (
        -1.0,
        float("nan"),
        float("inf"),
        float("-inf"),
        "1.0",
        None,
        True,
    ):
        with pytest.raises(ValueError):
            detect_input_drift(
                reference,
                reference.copy(),
                threshold=threshold,
            )


def test_constant_reference_feature():
    reference = make_reference()
    recent = reference.copy()

    assert detect_input_drift(reference, recent) == []

    recent["parcel_weight_kg"] = 2.1

    assert detect_input_drift(reference, recent) == ["parcel_weight_kg"]


def test_duplicate_feature_columns_rejected():
    import pytest

    reference = make_reference()

    recent = pd.concat(
        [reference, reference[["depot_id"]]],
        axis=1,
    )

    with pytest.raises(ValueError, match="duplicate"):
        detect_input_drift(reference, recent)


def test_monitoring_reports_explicit_alert_reasons():
    from modelrescue.monitoring import run_monitor_scenario

    shifted = run_monitor_scenario("shifted")

    assert "mean_shift" in shifted["details"]["planned_distance_km"]["alert_reasons"]

    assert "unknown_categories" in shifted["details"]["depot_id"]["alert_reasons"]

    frequency = run_monitor_scenario("frequency_shift")

    assert (
        "categorical_distribution_shift"
        in frequency["details"]["service_level"]["alert_reasons"]
    )

    missing = run_monitor_scenario("numeric_missing")

    assert (
        "missingness_shift"
        in missing["details"]["planned_distance_km"]["alert_reasons"]
    )

    assert (
        "all_recent_values_missing"
        in missing["details"]["planned_distance_km"]["alert_reasons"]
    )


def test_monitoring_report_status_matches_reasons():
    import json

    from modelrescue.monitoring import run_monitor_scenario

    for scenario in (
        "baseline",
        "shifted",
        "frequency_shift",
        "numeric_missing",
    ):
        report = run_monitor_scenario(scenario)

        flagged = [
            feature
            for feature, detail in report["details"].items()
            if detail["alert_reasons"]
        ]

        assert flagged == report["alerts"]

        for detail in report["details"].values():
            assert detail["status"] == ("ALERT" if detail["alert_reasons"] else "OK")

        assert report["status"] == ("ALERT" if flagged else "OK")

        json.dumps(report, allow_nan=False)


def test_monitoring_scope_is_explicit():
    from modelrescue.monitoring import run_monitor_scenario

    report = run_monitor_scenario("baseline")

    assert report["model_version"] == "v1"
    assert report["reference_model_version"] == "v1"
    assert report["monitoring_scope"] == "synthetic_scenario"
    assert report["serving_model_evaluated"] is False
    assert report["labels_available"] is False
    assert report["automatic_actions"] is False
