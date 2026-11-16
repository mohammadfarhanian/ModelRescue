
from modelrescue.data import generate_delivery_data


def test_legacy_model_exposes_invalid_evaluation():
    from modelrescue.legacy import run_invalid_reference

    df = generate_delivery_data(n_parcels=50, seed=2026)

    result = run_invalid_reference(df, seed=2026)

    assert result["status"] == "INVALID"
    assert "final_status" in result["features_used"]
    assert result["accuracy"] == 1.0
