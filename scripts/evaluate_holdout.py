
"""One-time final evaluation of the saved model."""

import json
from pathlib import Path

import joblib
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    roc_auc_score,
    brier_score_loss,
    confusion_matrix,
)

from modelrescue.data import generate_delivery_data
from modelrescue.modeling import split_by_parcel_time


def main():
    artifact_dir = Path("artifacts")
    output = Path("reports/final_holdout.json")

    # Do not overwrite an existing final evaluation.
    if output.exists():
        raise FileExistsError(
            f"Final evaluation already exists: {output}"
        )

    metadata = json.loads(
        (artifact_dir / "metadata.json").read_text()
    )

    model = joblib.load(artifact_dir / "model.joblib")

    features = metadata["features"]
    assert list(model.feature_names_in_) == features

    df = generate_delivery_data(
        n_parcels=metadata["n_parcels"],
        seed=metadata["seed"],
    )

    _, _, holdout = split_by_parcel_time(df)

    holdout = holdout.drop_duplicates(
        subset="parcel_id"
    )

    y_true = holdout["is_late"]
    probabilities = model.predict_proba(
        holdout[features]
    )[:, 1]

    predictions = (
        probabilities >= metadata["threshold"]
    ).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    results = {
        "model_version": metadata["model_version"],
        "dataset": "synthetic",
        "split": "final_chronological_holdout",
        "holdout_parcels": len(holdout),
        "late_parcels": int(y_true.sum()),
        "accuracy": float(
            accuracy_score(y_true, predictions)
        ),
        "average_precision": float(
            average_precision_score(
                y_true, probabilities
            )
        ),
        "roc_auc": float(
            roc_auc_score(y_true, probabilities)
        ),
        "brier": float(
            brier_score_loss(y_true, probabilities)
        ),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }

    output.parent.mkdir(
        parents=True, exist_ok=True
    )

    with output.open("x") as f:
        json.dump(results, f, indent=2)

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
