# Synthetic delivery records: source and fields

**Synthetic-only:** `src/modelrescue/data.py::generate_delivery_data(n_parcels, seed)` creates all example records locally with Python's deterministic `random.Random(seed)`. No real carrier, customer, route, geographic coordinate or contact record is ingested. `data/synthetic_deliveries.csv` is an included small synthetic fixture, not a customer export.

The historical v1 example uses **seed 2026**, 1,000 unique parcel IDs with additional duplicated rows; 600/200/200 unique parcels in chronological train/development/archived holdout. The 50-parcel legacy example includes 5 intentionally duplicated records. The archived v1 holdout has already been evaluated and **cannot** be reused as a new blind test set.

| Field | When available | Meaning / type |
|---|---|---|
| `parcel_id` | At dispatch | Synthetic ID, used for grouping, never a model feature |
| `depot_id` | At dispatch | Fictional categorical hub code |
| `service_level` | At dispatch | `standard` or `express` |
| `planned_distance_km` | At dispatch | Fictional planned distance in kilometers |
| `parcel_weight_kg` | At dispatch | Package weight in kilograms |
| `promised_duration_min` | At dispatch | Planned duration in minutes |
| `dispatch_hour`, `dispatch_weekday` | At dispatch | Planned time-derived integers |
| `planned_dispatch_at`, `promised_at` | At dispatch | Synthetic schedule; not selected as model inputs |
| `delivered_at`, `actual_duration_min` | **After delivery** | Outcome timestamps/durations; forbidden predictors |
| `final_status`, `is_late` | **After delivery** | Leaky status and binary target; forbidden predictors |

**Label truth:** `is_late = int(delivered_at > promised_at)`; `final_status` is `late` iff `is_late=1`. Duplicate rows are deliberately included to demonstrate invalid row-level splitting and global preprocessing. The invalid legacy 100% accuracy is **not a valid generalization estimate**. Historical corrected v1 results are synthetic and not generalizable to real operations.

**Rights and retention:** The dataset was generated for this project; the legal right to distribute the project and choose its license requires owner confirmation (`docs/data_rights_and_provenance.md`). No personal information is intended; avoid replacing fixtures with any real IDs or records. A local reviewer may delete generated temporary data after testing.
