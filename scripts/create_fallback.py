
"""Create a distinct model for the rollback demonstration."""

import hashlib
import json
from pathlib import Path

import joblib
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    roc_auc_score,
    brier_score_loss,
)

from modelrescue.data import generate_delivery_data
from modelrescue.modeling import (
    split_by_parcel_time,
    train_dummy_baseline,
)


def create_fallback(output_dir):
    output_dir = Path(output_dir)

    if output_dir.exists():
        raise FileExistsError(
            f"Model version already exists: {output_dir}"
        )

    metadata = json.loads(
        Path("artifacts/metadata.json").read_text()
    )

    df = generate_delivery_data(
        n_parcels=1000, seed=2026
    )

    # Do not inspect final holdout labels.
    train, dev, _ = split_by_parcel_time(df)

    dev = dev.drop_duplicates(subset="parcel_id")
    model = train_dummy_baseline(train)

    features = metadata["features"]
    y = dev["is_late"]
    probabilities = model.predict_proba(
        dev[features]
    )[:, 1]

    result = {
        "model_version": "demo-dummy-v0",
        "model_type": "DummyClassifier",
        "features": features,
        "threshold": 0.5,
        "final_holdout_evaluated": False,
        "purpose": "Local rollback demonstration only",
        "development_metrics": {
            "accuracy": float(accuracy_score(
                y, probabilities >= 0.5
            )),
            "average_precision": float(
                average_precision_score(y, probabilities)
            ),
            "roc_auc": float(
                roc_auc_score(y, probabilities)
            ),
            "brier": float(
                brier_score_loss(y, probabilities)
            ),
        },
    }

    output_dir.mkdir(parents=True)

    model_path = output_dir / "model.joblib"
    joblib.dump(model, model_path)

    (output_dir / "metadata.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )

    fallback_hash = hashlib.sha256(
        model_path.read_bytes()
    ).hexdigest()

    v1_hash = hashlib.sha256(
        Path("artifacts/versions/v1/model.joblib").read_bytes()
    ).hexdigest()

    assert fallback_hash != v1_hash

    print("Fallback model created:", output_dir)
    print("Model version:", result["model_version"])
    print("Distinct from v1:", fallback_hash != v1_hash)
    print("SHA-256:", fallback_hash)

    return result


if __name__ == "__main__":
    create_fallback(
        "artifacts/versions/demo-dummy-v0"
    )
