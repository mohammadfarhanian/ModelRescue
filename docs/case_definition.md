> **Historical document:** This describes the initial project definition before implementation, not the current project state. See `README.md` and `docs/baseline_v1.md`.

# ModelRescue — Case definition (Day 1, Task 1)

**Status:** Working contract accepted to begin Day 1, Task 2; not an implemented or validated ML system.  
**Data:** Synthetic parcel-delivery records only; no real customer data or measured results.

## Buyer and failure story

A parcel delivery operations team uses a classifier to estimate the risk that a parcel will arrive after its promised deadline. Its existing offline score looks convincing, but the evaluation is unreliable: some parcel IDs occur in both training and test data, and the model was allowed to see fields recorded only after delivery. A high score under those conditions does not establish useful performance on unseen parcels. The team also needs malformed or post-outcome inference requests rejected rather than silently accepted.

ModelRescue will intentionally reproduce these problems in a **clearly labeled synthetic legacy reference**, expose the flaws, then train and evaluate a replacement without those shortcuts. The legacy and corrected scores come from different evaluation protocols and **must not be presented as a measured model improvement**.

## Prediction contract (proposed)

**Prediction point:** Immediately before a parcel leaves its dispatch depot.  
**Unit:** One planned parcel delivery, identified by `parcel_id`. Repeated `parcel_id` rows in the intentionally broken dataset are planted data defects, not distinct delivery attempts.  
**Target:** `is_late = 1` if `delivered_at > promised_delivery_at`; otherwise `0`. Both timestamps determine the *label after delivery*, not features available to the model. The deadline is committed before prediction.

**Allowed model inputs (known by dispatch):**

| Field | Why it is available |
| --- | --- |
| `depot_id` | Depot assigned before departure |
| `service_level` | Shipping service booked in advance |
| `planned_distance_km` | Pre-dispatch distance estimate, not actual driven distance |
| `parcel_weight_kg` | Recorded at parcel intake |
| `promised_duration_min` | Time from scheduled dispatch to committed deadline |
| `dispatch_hour` | Derived from planned dispatch time |
| `dispatch_weekday` | Derived from planned dispatch time |

**Metadata, not model inputs:** `parcel_id` (grouping and overlap detection), `planned_dispatch_at` (time-ordered splitting and deriving time features).  
**Forbidden model inputs:** `actual_duration_min`, `delivered_at`, `final_status`, `is_late` and any other value observed or derived from delivery outcome. `promised_delivery_at` may help construct the label but is not included directly in the initial model feature set.

## Acceptance criteria for the case study

1. The generator documents a fixed seed, label mechanism, source schema and the exact planted faults; all observed numbers must be measured, not invented.
2. The audit demonstrates duplicate parcel-ID contamination and post-outcome leakage in the invalid legacy evaluation. Corrected train/evaluation partitions share **zero parcel IDs**, and preprocessing fits only on permitted training data.
3. The replacement reports honest held-out classification/probability metrics with counts and limits. Its inference interface accepts only dispatch-time fields and rejects post-outcome fields. Drift is reported as input change, not proof of accuracy loss.

## Boundaries and unresolved decisions

This is a reproducible **synthetic forensic case study**, not a production deployment or real-world performance claim. No model registry, microservices, authentication platform or MLOps stack. The proposed feature names and precise definition of lateness above are **design choices to approve**, not definitions supplied verbatim by the project plan. No dataset, test, model, API or benchmark has been built as part of this task.

**Next step only after review:** implement the fixed-seed generator and planted-issue manifest (Day 1, Task 2), with a deterministic-output test written first.
