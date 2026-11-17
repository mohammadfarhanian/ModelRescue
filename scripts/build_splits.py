"""Generate and verify the frozen v1 split manifest."""

import hashlib
import json
from pathlib import Path

from modelrescue.data import generate_delivery_data
from modelrescue.modeling import split_by_parcel_time


def fingerprint(ids):
    text = "\n".join(sorted(ids))
    return hashlib.sha256(text.encode()).hexdigest()


def build_manifest():
    df = generate_delivery_data(n_parcels=1000, seed=2026)
    train, dev, holdout = split_by_parcel_time(df)

    partitions = {
        "train": train,
        "development": dev,
        "holdout": holdout,
    }

    ids = {
        name: set(part["parcel_id"])
        for name, part in partitions.items()
    }

    # Verify parcel isolation.
    assert not ids["train"] & ids["development"]
    assert not ids["train"] & ids["holdout"]
    assert not ids["development"] & ids["holdout"]

    assert set.union(*ids.values()) == set(df["parcel_id"])

    # Verify chronological ordering.
    assert (
        train["planned_dispatch_at"].max()
        < dev["planned_dispatch_at"].min()
        < holdout["planned_dispatch_at"].min()
    )

    result = {}

    for name, part in partitions.items():
        result[name] = {
            "unique_parcels": len(ids[name]),
            "raw_rows": len(part),
            "parcel_ids_sha256": fingerprint(ids[name]),
            "first_dispatch": str(part["planned_dispatch_at"].min()),
            "last_dispatch": str(part["planned_dispatch_at"].max()),
        }

    assert [
        result[name]["unique_parcels"]
        for name in ("train", "development", "holdout")
    ] == [600, 200, 200]

    return {
        "dataset": "synthetic_v1",
        "seed": 2026,
        "split_method": "parcel-disjoint chronological 60/20/20",
        "zero_parcel_overlap": True,
        "strict_chronology": True,
        "partitions": result,
        "holdout_policy": (
            "Historical v1 holdout is frozen. "
            "Do not use it for model selection."
        ),
    }


if __name__ == "__main__":
    output = Path("evaluations/splits/v1.json")
    output.parent.mkdir(parents=True, exist_ok=True)

    manifest = build_manifest()

    if output.exists():
        assert json.loads(output.read_text()) == manifest
        print("PASS: existing split manifest verified")
    else:
        output.write_text(json.dumps(manifest, indent=2) + "\n")
        print("PASS: split manifest created")

    print(json.dumps(manifest, indent=2))
