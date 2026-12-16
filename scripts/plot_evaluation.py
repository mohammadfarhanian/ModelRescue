"""Visualize frozen v1 predictions and synthetic drift without retraining."""

import argparse
import hashlib
import json
import math
import platform
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from modelrescue.data import generate_delivery_data
from modelrescue.modeling import split_by_parcel_time
from modelrescue.monitoring import (
    CATEGORICAL,
    NUMERICAL,
    calculate_drift_details,
    run_monitor_scenario,
)
from modelrescue.predictor import ModelPredictor
from scripts.verify_v1_history import verify_v1_history

ROOT = Path(__file__).resolve().parents[1]

BLUE = "#2563eb"
ORANGE = "#c2410c"
GRAY = "#64748b"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_historical_evaluation():
    """Reconstruct and verify the already evaluated historical holdout."""
    verify_v1_history()

    registry = json.loads((ROOT / "configs/approved_models.json").read_text())
    approved = registry["models"]["v1"]

    directory = ROOT / "artifacts/versions/v1"

    predictor = ModelPredictor(
        directory,
        model_sha256=approved["model_sha256"],
        metadata_sha256=approved["metadata_sha256"],
    )

    metadata = json.loads((directory / "metadata.json").read_text())

    assert predictor.version == "v1"

    data = generate_delivery_data(
        n_parcels=metadata["n_parcels"],
        seed=metadata["seed"],
    )

    train, development, holdout = split_by_parcel_time(data)

    train = train.drop_duplicates(subset="parcel_id")
    development = development.drop_duplicates(subset="parcel_id")
    holdout = holdout.drop_duplicates(subset="parcel_id")

    assert (len(train), len(development), len(holdout)) == (600, 200, 200)

    labels = holdout["is_late"].to_numpy()
    scores = predictor.model.predict_proba(holdout[predictor.features])[
        :, predictor.positive_class_index
    ]

    assert np.isfinite(scores).all()
    assert ((scores >= 0) & (scores <= 1)).all()

    threshold = metadata["threshold"]
    assert threshold == 0.5

    predicted = (scores >= threshold).astype(int)

    matrix = confusion_matrix(labels, predicted, labels=[0, 1])

    tn, fp, fn, tp = map(int, matrix.ravel())

    metrics = {
        "holdout_parcels": int(len(labels)),
        "late_parcels": int(labels.sum()),
        "accuracy": float(accuracy_score(labels, predicted)),
        "average_precision": float(average_precision_score(labels, scores)),
        "roc_auc": float(roc_auc_score(labels, scores)),
        "brier": float(brier_score_loss(labels, scores)),
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }

    historical = json.loads((ROOT / "reports/final_holdout.json").read_text())

    for key, observed in metrics.items():
        expected = historical[key]

        if isinstance(observed, float):
            assert math.isclose(
                observed,
                expected,
                rel_tol=0,
                abs_tol=1e-9,
            ), (key, observed, expected)
        else:
            assert observed == expected

    metrics.update(
        {
            "precision": float(precision_score(labels, predicted)),
            "recall": float(recall_score(labels, predicted)),
            "f1": float(f1_score(labels, predicted)),
            "specificity": tn / (tn + fp),
            "positive_prevalence": float(labels.mean()),
            "threshold": threshold,
        }
    )

    return train, labels, scores, matrix, metrics, metadata


def save_figure(fig, output, filename):
    fig.savefig(
        output / filename,
        dpi=180,
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(fig)


def plot_confusion(matrix, metrics, output):
    fig, ax = plt.subplots(figsize=(6.8, 5.8))

    image = ax.imshow(matrix, cmap="Blues", vmin=0)

    maximum = matrix.max()

    for row in range(2):
        for column in range(2):
            value = matrix[row, column]

            ax.text(
                column,
                row,
                f"{value}",
                ha="center",
                va="center",
                fontsize=24,
                fontweight="bold",
                color=("white" if value > maximum * 0.55 else "#172033"),
            )

    ax.set_xticks([0, 1], labels=["On time", "Late"])
    ax.set_yticks([0, 1], labels=["On time", "Late"])
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("Actual class")

    ax.set_title(
        "Historical v1 confusion matrix",
        fontweight="bold",
        pad=15,
    )

    fig.colorbar(image, ax=ax, label="Parcel count")

    fig.text(
        0.5,
        0.015,
        "Synthetic, already-viewed holdout: n=200\n"
        f"Threshold 0.50 | Accuracy {metrics['accuracy']:.1%} | "
        f"Late recall {metrics['recall']:.1%}",
        ha="center",
        fontsize=10,
        color=GRAY,
    )

    fig.tight_layout(rect=(0, 0.10, 1, 1))

    save_figure(fig, output, "01_confusion_matrix.png")


def plot_ranking(labels, scores, metrics, output):
    fpr, tpr, _ = roc_curve(labels, scores)
    precision, recall, _ = precision_recall_curve(labels, scores)

    fig, axes = plt.subplots(1, 2, figsize=(11, 5))

    ax = axes[0]

    ax.plot(
        fpr,
        tpr,
        color=BLUE,
        linewidth=2.3,
        label=f"v1 AUC = {metrics['roc_auc']:.4f}",
    )

    ax.plot(
        [0, 1],
        [0, 1],
        "--",
        color=GRAY,
        label="Random ranking",
    )

    ax.set(
        title="Receiver operating characteristic",
        xlabel="False positive rate",
        ylabel="True positive rate",
        xlim=(0, 1),
        ylim=(0, 1.03),
    )

    ax.legend(loc="lower right")

    ax = axes[1]

    ax.step(
        recall,
        precision,
        where="post",
        color=BLUE,
        linewidth=2.3,
        label=(f"v1 AP = {metrics['average_precision']:.4f}"),
    )

    ax.axhline(
        metrics["positive_prevalence"],
        linestyle="--",
        color=GRAY,
        label=(f"Prevalence = {metrics['positive_prevalence']:.1%}"),
    )

    ax.set(
        title="Precision–recall curve",
        xlabel="Recall",
        ylabel="Precision",
        xlim=(0, 1),
        ylim=(0, 1.03),
    )

    ax.legend(loc="lower left")

    for ax in axes:
        ax.grid(alpha=0.2)

    fig.suptitle(
        "Historical v1 ranking performance",
        fontsize=16,
        fontweight="bold",
    )

    fig.text(
        0.5,
        0.015,
        "Synthetic archived holdout | 200 parcels | 48 late deliveries",
        ha="center",
        color=GRAY,
    )

    fig.tight_layout(rect=(0, 0.05, 1, 0.93))

    save_figure(fig, output, "02_roc_precision_recall.png")


def plot_reliability(labels, scores, metrics, output):
    edges = np.linspace(0, 1, 6)

    indices = np.searchsorted(edges[1:-1], scores, side="left")

    bins = []

    for index in range(5):
        mask = indices == index

        if not mask.any():
            continue

        bins.append(
            {
                "lower": float(edges[index]),
                "upper": float(edges[index + 1]),
                "count": int(mask.sum()),
                "mean_probability": float(scores[mask].mean()),
                "observed_late_rate": float(labels[mask].mean()),
            }
        )

    fig, ax = plt.subplots(figsize=(7, 6))

    ax.plot(
        [0, 1],
        [0, 1],
        "--",
        color=GRAY,
        label="Perfect calibration reference",
    )

    x = [b["mean_probability"] for b in bins]
    y = [b["observed_late_rate"] for b in bins]

    ax.plot(
        x,
        y,
        marker="o",
        markersize=7,
        color=BLUE,
        linewidth=2,
        label="v1, five equal-width bins",
    )

    for item in bins:
        ax.annotate(
            f"n={item['count']}",
            (
                item["mean_probability"],
                item["observed_late_rate"],
            ),
            xytext=(8, -16) if 0.2 < item["mean_probability"] <= 0.4 else (8, 12),
            textcoords="offset points",
            fontsize=9,
        )

    ax.set(
        xlabel="Mean predicted late-delivery probability",
        ylabel="Observed late-delivery rate",
        xlim=(0, 1.03),
        ylim=(0, 1.03),
    )

    ax.set_title(
        "Historical v1 reliability diagram",
        fontweight="bold",
        pad=15,
    )

    ax.grid(alpha=0.2)
    ax.legend(loc="upper left")

    fig.text(
        0.5,
        0.015,
        f"Brier score: {metrics['brier']:.4f}\n"
        "Only 200 synthetic parcels; calibration conclusions are limited.",
        ha="center",
        color=GRAY,
        fontsize=10,
    )

    fig.tight_layout(rect=(0, 0.09, 1, 1))

    save_figure(fig, output, "03_reliability.png")

    return bins


def plot_drift(train, output):
    reference = train[CATEGORICAL + NUMERICAL].copy()

    shifted = reference.copy()
    shifted["planned_distance_km"] += 200
    shifted["depot_id"] = "D99"

    frequency = reference.copy()
    frequency["service_level"] = "express"

    missing = reference.copy()
    missing["planned_distance_km"] = float("nan")

    scenarios = {
        "baseline": reference.copy(),
        "shifted": shifted,
        "frequency_shift": frequency,
        "numeric_missing": missing,
    }

    # Ensure plotted windows reproduce the actual monitoring reports.
    for scenario, recent in scenarios.items():
        actual = run_monitor_scenario(scenario)

        calculated = calculate_drift_details(reference, recent)

        assert calculated == actual["details"], scenario

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.8))

    ax = axes[0]

    distance_bins = np.histogram_bin_edges(
        np.concatenate(
            [
                reference["planned_distance_km"].to_numpy(),
                shifted["planned_distance_km"].to_numpy(),
            ]
        ),
        bins=54,
    )

    ax.hist(
        reference["planned_distance_km"],
        bins=distance_bins,
        color=BLUE,
        alpha=0.72,
        label="Reference",
    )

    ax.hist(
        shifted["planned_distance_km"],
        bins=distance_bins,
        color=ORANGE,
        alpha=0.72,
        label="Shifted",
    )

    ax.set(
        title="Distance distribution",
        xlabel="Planned distance (km)",
        ylabel="Parcel count",
    )
    ax.legend()

    ax = axes[1]

    categories = sorted(
        set(reference["service_level"]) | set(frequency["service_level"])
    )

    reference_counts = (
        reference["service_level"]
        .value_counts(normalize=True)
        .reindex(categories, fill_value=0)
    )

    recent_counts = (
        frequency["service_level"]
        .value_counts(normalize=True)
        .reindex(categories, fill_value=0)
    )

    positions = np.arange(len(categories))

    ax.bar(
        positions - 0.18,
        reference_counts * 100,
        width=0.36,
        color=BLUE,
        label="Reference",
    )

    ax.bar(
        positions + 0.18,
        recent_counts * 100,
        width=0.36,
        color=ORANGE,
        label="Shifted",
    )

    ax.set_xticks(positions, categories)
    ax.set(
        title="Service-level frequency",
        ylabel="Share (%)",
        ylim=(0, 110),
    )
    ax.legend()

    ax = axes[2]

    rates = [
        reference["planned_distance_km"].isna().mean() * 100,
        missing["planned_distance_km"].isna().mean() * 100,
    ]

    bars = ax.bar(
        ["Reference", "Recent"],
        rates,
        color=[BLUE, ORANGE],
        width=0.55,
    )

    ax.bar_label(
        bars,
        labels=[f"{rate:.0f}%" for rate in rates],
        padding=3,
    )

    ax.set(
        title="Missing distance",
        ylabel="Missing values (%)",
        ylim=(0, 115),
    )

    for ax in axes:
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)

    fig.suptitle(
        "Synthetic input-drift demonstrations",
        fontsize=16,
        fontweight="bold",
    )

    fig.text(
        0.5,
        0.015,
        "600 training-reference parcels per window | "
        "Input drift is not proof of accuracy degradation.",
        ha="center",
        fontsize=10,
        color=GRAY,
    )

    fig.tight_layout(rect=(0, 0.06, 1, 0.92))

    save_figure(fig, output, "04_input_drift.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--out",
        required=True,
        type=Path,
        help="New directory for generated figures",
    )

    args = parser.parse_args()
    output = args.out.resolve()

    assert not output.exists(), "Choose a new output directory"

    train, labels, scores, matrix, metrics, metadata = load_historical_evaluation()

    output.mkdir(parents=True, exist_ok=False)

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )

    plot_confusion(matrix, metrics, output)

    plot_ranking(labels, scores, metrics, output)

    reliability = plot_reliability(labels, scores, metrics, output)

    plot_drift(train, output)

    assert sum(item["count"] for item in reliability) == len(labels)

    source_paths = [
        "artifacts/versions/v1/model.joblib",
        "artifacts/versions/v1/metadata.json",
        "reports/final_holdout.json",
        "evaluations/v1/manifest.json",
        "src/modelrescue/data.py",
        "src/modelrescue/modeling.py",
        "src/modelrescue/monitoring.py",
        "src/modelrescue/predictor.py",
        "scripts/plot_evaluation.py",
        "uv.lock",
    ]

    manifest = {
        "kind": "ARCHIVED_V1_VISUALIZATION_NOT_NEW_EVALUATION",
        "synthetic_only": True,
        "model_version": "v1",
        "seed": metadata["seed"],
        "split": {
            "train": 600,
            "development": 200,
            "historical_holdout": 200,
        },
        "historical_metrics_verified": True,
        "absolute_metric_tolerance": 1e-9,
        "metrics": metrics,
        "reliability_bins": reliability,
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": scipy.__version__,
            "scikit_learn": sklearn.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "source_sha256": {name: sha256(ROOT / name) for name in source_paths},
        "figure_sha256": {
            path.name: sha256(path) for path in sorted(output.glob("*.png"))
        },
        "note": (
            "Read-only visualization of an already-viewed "
            "synthetic holdout and predefined drift scenarios. "
            "No retraining or threshold selection."
        ),
    }

    (output / "manifest.json").write_text(
        json.dumps(manifest, indent=2, allow_nan=False) + "\n"
    )

    verify_v1_history()

    print(json.dumps(metrics, indent=2))
    print("PASS: Historical metrics matched")
    print("PASS: Four measured figures generated")
    print("Output:", output)


if __name__ == "__main__":
    main()
