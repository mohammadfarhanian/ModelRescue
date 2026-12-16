"""Replay the archived v1 holdout metrics without writing historical files.

This is a *replay*, not a new untouched test evaluation: the v1 holdout
was already evaluated. Validate checksums before loading joblib bytes.
"""

import argparse
import json
import math
from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    roc_auc_score,
)

from modelrescue.data import generate_delivery_data
from modelrescue.modeling import split_by_parcel_time
from modelrescue.predictor import ModelPredictor
from scripts.verify_v1_history import verify_v1_history

ROOT = Path(__file__).resolve().parents[1]


def verify_holdout(root: Path = ROOT) -> dict:
    # On ordinary checkout verify the entire immutable provenance inventory.
    if root == ROOT:
        verify_v1_history(root)
    registry = json.loads((root / "configs/approved_models.json").read_text())
    approved = registry["models"]["v1"]
    predictor = ModelPredictor(
        root / "artifacts/versions/v1",
        model_sha256=approved["model_sha256"],
        metadata_sha256=approved["metadata_sha256"],
    )
    metadata = json.loads((root / "artifacts/versions/v1/metadata.json").read_text())
    assert metadata["model_version"] == "v1"

    df = generate_delivery_data(n_parcels=metadata["n_parcels"], seed=metadata["seed"])
    _, _, holdout = split_by_parcel_time(df)
    holdout = holdout.drop_duplicates(subset="parcel_id")
    labels = holdout["is_late"].to_numpy()
    scores = predictor.model.predict_proba(holdout[predictor.features])[:, 1]
    predicted = (scores >= metadata["threshold"]).astype(int)
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
    observed = {
        "holdout_parcels": int(len(holdout)),
        "late_parcels": int(labels.sum()),
        "accuracy": float(accuracy_score(labels, predicted)),
        "average_precision": float(average_precision_score(labels, scores)),
        "roc_auc": float(roc_auc_score(labels, scores)),
        "brier": float(brier_score_loss(labels, scores)),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }
    historical = json.loads((root / "reports/final_holdout.json").read_text())
    for key, value in observed.items():
        expected = historical[key]
        if isinstance(value, float):
            assert math.isclose(value, expected, rel_tol=0, abs_tol=1e-9), (
                key,
                value,
                expected,
            )
        else:
            assert value == expected, (key, value, expected)
    return {
        "status": "PASS",
        "kind": "ARCHIVED_V1_REPLAY_NOT_NEW_HOLDOUT",
        "model_version": "v1",
        "synthetic": True,
        "metrics": observed,
        "note": "Already-viewed v1 holdout; never use for new model selection",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out", type=Path, help="Optional nonhistorical JSON output path"
    )
    args = parser.parse_args()
    result = verify_holdout()
    print(json.dumps(result, indent=2))
    if args.out:
        assert args.out.resolve() != (ROOT / "reports/final_holdout.json").resolve()
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x") as output:
            json.dump(result, output, indent=2)


if __name__ == "__main__":
    main()
