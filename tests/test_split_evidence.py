
from sklearn.model_selection import train_test_split

from modelrescue.data import generate_delivery_data
from modelrescue.legacy import demonstrate_global_preprocessing_fit
from scripts.build_splits import build_manifest
from scripts.run_audit import run_audit


def test_frozen_split_manifest():
    manifest = build_manifest()

    assert manifest == build_manifest()
    assert manifest["zero_parcel_overlap"]
    assert manifest["strict_chronology"]


def test_legacy_preprocessing_uses_legacy_train_split():
    df = generate_delivery_data(50, seed=2026)

    random_train, _ = train_test_split(
        df, test_size=0.25, random_state=2026
    )

    fit_ids = set(
        demonstrate_global_preprocessing_fit(df)["fit_parcel_ids"]
    )

    expected = sorted(
        fit_ids - set(random_train["parcel_id"])
    )

    actual = run_audit("legacy")["findings"]["AUD-PREPROC-001"]

    assert actual == expected
    assert actual
