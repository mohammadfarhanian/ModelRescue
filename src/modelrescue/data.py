
import random
from datetime import datetime, timedelta

import pandas as pd


def generate_delivery_data(n_parcels: int, seed: int) -> pd.DataFrame:
    """Generate reproducible synthetic parcel-delivery records."""
    rng = random.Random(seed)
    records = []

    start_date = datetime(2026, 1, 1, 8)

    for i in range(n_parcels):
        dispatch_at = start_date + timedelta(hours=i * 6)

        depot_id = rng.choice(["D01", "D02", "D03"])
        service_level = rng.choice(["standard", "express"])
        distance = round(rng.uniform(1, 100), 2)
        weight = round(rng.uniform(0.1, 20), 2)

        # Deadline: known before dispatch
        duration_factor = 2.5 if service_level == "express" else 3.0
        promised_minutes = round(distance * duration_factor + 45)

        # Actual delivery: only known after completion
        actual_minutes = max(
            1,
            round(distance * rng.uniform(2.4, 3.5) + weight * 0.6 + 15),
        )

        promised_at = dispatch_at + timedelta(minutes=promised_minutes)
        delivered_at = dispatch_at + timedelta(minutes=actual_minutes)
        is_late = int(delivered_at > promised_at)

        records.append({
            "parcel_id": f"P{i:05d}",
            "depot_id": depot_id,
            "service_level": service_level,
            "planned_distance_km": distance,
            "parcel_weight_kg": weight,
            "promised_duration_min": promised_minutes,
            "dispatch_hour": dispatch_at.hour,
            "dispatch_weekday": dispatch_at.weekday(),
            "planned_dispatch_at": dispatch_at,
            "promised_at": promised_at,
            "delivered_at": delivered_at,
            "actual_duration_min": actual_minutes,
            "final_status": "late" if is_late else "on_time",
            "is_late": is_late,
        })

    df = pd.DataFrame.from_records(records)

    # Intentionally duplicate 10% of parcels
    n_duplicates = n_parcels // 10
    duplicate_indices = rng.sample(range(n_parcels), n_duplicates)

    duplicates = df.iloc[duplicate_indices].copy()

    return pd.concat([df, duplicates], ignore_index=True)


def build_issues_manifest(df: pd.DataFrame, seed: int) -> dict:
    """Describe intentional defects in the synthetic dataset."""
    post_outcome_columns = [
        "actual_duration_min",
        "delivered_at",
        "final_status",
    ]

    return {
        "seed": seed,
        "n_unique_parcels": int(df["parcel_id"].nunique()),
        "total_rows": len(df),
        "planted_issues": {
            "exact_duplicate_rows": int(df.duplicated().sum()),
            "post_outcome_columns": [
                col for col in post_outcome_columns
                if col in df.columns
            ],
        },
    }
