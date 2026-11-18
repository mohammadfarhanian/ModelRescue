
"""Train and save the corrected synthetic delivery model."""

import argparse
import hashlib
import sys
import json
import re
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


def train_and_save(output_dir: Path, model_version: str | None = None):
    output_dir = Path(output_dir)
    version = model_version if model_version is not None else output_dir.name

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,63}", version):
        raise ValueError("Invalid candidate version")

    if version in {"v1", "demo-dummy-v0"}:
        raise ValueError("Cannot retrain a historical approved version")

    repo = Path(__file__).resolve().parents[1]
    artifacts = repo / "artifacts"
    candidates = artifacts / "candidates"
    destination = output_dir.resolve()

    if destination == candidates or (
        destination.is_relative_to(artifacts)
        and not destination.is_relative_to(candidates)
    ):
        raise ValueError("Training cannot write to released artifacts")

    if output_dir.is_symlink():
        raise ValueError("Candidate output cannot be a symlink")

    if output_dir.exists():
        if not output_dir.is_dir() or any(output_dir.iterdir()):
            raise FileExistsError(f"Output already exists: {output_dir}")

    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, dev, _ = split_by_parcel_time(df)

    # Never inspect or evaluate final holdout outcomes here.
    dev = dev.drop_duplicates(subset="parcel_id")

    model = train_logistic_baseline(train)
    features = list(model.feature_names_in_)

    probabilities = model.predict_proba(dev[features])[:, 1]
    labels = dev["is_late"]

    metadata = {
        "model_version": version,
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

    # Exclusive file creation: never overwrite existing model bytes.
    with (output_dir / "model.joblib").open("xb") as handle:
        joblib.dump(model, handle)

    with (output_dir / "metadata.json").open(
        "x", encoding="utf-8"
    ) as handle:
        json.dump(metadata, handle, indent=2)

    # Record provenance without changing any approved model.
    root = Path(__file__).resolve().parents[1]

    def digest(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def file_hash(path: Path) -> str:
        return digest(path.read_bytes())

    manifest = {
        "schema_version": "candidate-manifest-v1",
        "candidate_version": version,
        "approval_status": "UNAPPROVED",
        "evaluation_protocol": "v1-development-only",
        "synthetic_data": True,
        "seed": 2026,
        "python_version": sys.version.split()[0],
        "sklearn_version": sklearn.__version__,
        "train_data_sha256": digest(
            train.to_csv(index=False).encode()
        ),
        "development_data_sha256": digest(
            dev.to_csv(index=False).encode()
        ),
        "model_sha256": file_hash(output_dir / "model.joblib"),
        "metadata_sha256": file_hash(output_dir / "metadata.json"),
        "uv_lock_sha256": file_hash(root / "uv.lock"),
        "source_sha256": {
            name: file_hash(root / name)
            for name in (
                "scripts/train.py",
                "src/modelrescue/data.py",
                "src/modelrescue/modeling.py",
            )
        },
    }

    with (output_dir / "manifest.json").open(
        "x", encoding="utf-8"
    ) as handle:
        json.dump(manifest, handle, indent=2)

    return model, metadata, dev


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Train a new, unapproved model candidate"
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--model-version", required=True)
    args = parser.parse_args()

    model, metadata, dev = train_and_save(
        args.output_dir, args.model_version
    )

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
