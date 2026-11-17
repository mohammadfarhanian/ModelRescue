
import numpy as np

from modelrescue.data import generate_delivery_data
from modelrescue.legacy import demonstrate_global_preprocessing_fit
from scripts.run_audit import run_audit


def test_global_fit_really_uses_all_parcels():
    df = generate_delivery_data(50, seed=2026)
    record = demonstrate_global_preprocessing_fit(df)

    unique = df.drop_duplicates(subset="parcel_id")

    assert len(record["fit_parcel_ids"]) == 50

    np.testing.assert_allclose(
        record["feature_means"],
        unique[
            ["planned_distance_km", "parcel_weight_kg"]
        ].mean().to_numpy(),
    )


def test_legacy_and_repaired_audits():
    legacy = run_audit("legacy")
    repaired = run_audit("repaired")

    findings = legacy["findings"]

    assert findings["AUD-TARGET-001"]
    assert findings["AUD-DUP-001"] > 0
    assert findings["AUD-SPLIT-001"]
    assert findings["AUD-PREPROC-001"]

    assert repaired["status"] == "PASS"
    assert all(repaired["checks"].values())
        