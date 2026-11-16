
"""Train and save the corrected synthetic delivery model."""

import json
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    roc_auc_score,
)

from modelrescue.data import generate_delivery_data
from modelrescue.modeling import (
    split_by_parcel_time,
    train_logistic_baseline,
)


def train_and_save(output_dir: Path):
    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, dev, _ = split_by_parcel_time(df)

    # Never inspect or evaluate final holdout outcomes here.
    dev = dev.drop_duplicates(subset="parcel_id")

    model = train_logistic_baseline(train)
    features = list(model.feature_names_in_)

    probabilities = model.predict_proba(dev[features])[:, 1]
    labels = dev["is_late"]

    metadata = {
        "model_version": "v1",
        "model_type": "LogisticRegression",
        "synthetic_data": True,
        "seed": 2026,
        "n_parcels": 1000,
        "train_parcels": train["parcel_id"].nunique(),
        "development_parcels": len(dev),
        "features": features,
        "threshold": 0.5,
        "sklearn_version": sklearn.__version__,
        "development_metrics": {
            "accuracy": float(accuracy_score(
                labels, probabilities >= 0.5
            )),
            "average_precision": float(
                average_precision_score(labels, probabilities)
            ),
            "roc_auc": float(
                roc_auc_score(labels, probabilities)
            ),
            "brier": float(
                brier_score_loss(labels, probabilities)
            ),
        },
        "final_holdout_evaluated": False,
    }

    output_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(model, output_dir / "model.joblib")

    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )

    return model, metadata, dev


if __name__ == "__main__":
    model, metadata, dev = train_and_save(Path("artifacts"))

    print(json.dumps(metadata, indent=2))

    # Diagnostic only: inspect calibration on development data.
    probabilities = model.predict_proba(
        dev[metadata["features"]]
    )[:, 1]

    calibration = pd.DataFrame({
        "predicted": probabilities,
        "actual": dev["is_late"].to_numpy(),
    })

    calibration["bin"] = pd.qcut(
        calibration["predicted"], q=5, duplicates="drop"
    )

    summary = calibration.groupby(
        "bin", observed=True
    ).agg(
        count=("actual", "size"),
        mean_prediction=("predicted", "mean"),
        actual_late_rate=("actual", "mean"),
    )

    print("\nDevelopment calibration:")
    print(summary.round(3).to_string())
