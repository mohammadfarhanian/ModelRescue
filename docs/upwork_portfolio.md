# ModelRescue — Upwork portfolio text and proof links

**Suggested project title**

Diagnosing Data Leakage and Building a Verified ML Prediction API (Synthetic Case Study)

**Short description (client-facing)**

A deliberately flawed delivery-delay model appeared to achieve perfect accuracy because it was allowed to see information that would only exist after delivery. I built a synthetic forensic demonstration that identifies target leakage, duplicate parcels, an invalid split, and a separate preprocessing-fit defect. The repaired workflow uses pre-dispatch features, parcel-disjoint chronological evaluation, and an approved, integrity-checked model served through a FastAPI endpoint. It includes negative-input tests, input-drift checks, controlled rollback, Docker, and an end-to-end demo.

**What a potential client can verify**

- The invalid legacy 100% score is reproduced and labeled **INVALID**, never advertised as real-world performance.
- The historical corrected Logistic Regression evaluation used 200 synthetic parcels with accuracy **0.83**, AP **0.6671**, AUROC **0.8935**, and Brier **0.1094**. This result is archival, not an untouched new holdout, and is **not numerically comparable** with the legacy score.
- The API rejects outcome-only fields and unapproved model artifacts, reports the active model version, detects synthetic input drift and missingness, and supports operator-controlled fallback/restore.
- Test, model-identity, metric-replay and real-HTTP demonstrations can be rerun with the documented locked environment; genuine Docker and CI evidence is linked below.

**The business lesson**

A model's reported score can be useless if features were unavailable at prediction time or validation used contaminated records. Reliable ML delivery requires evidence for both the evaluation protocol and the serving/recovery workflow, not just a trained estimator.

**Links to use in a repository or portfolio**

- [Case study](case_study.md)
- [Before/after architecture](architecture.md)
- [Quick start](../README.md)
- [Reproducible reviewer instructions](reviewer_quickcheck.md)
- [Historical v1 evidence](../evaluations/v1/manifest.json)
- [Release limitations](../KNOWN_LIMITATIONS.md)
- Recording: **NOT YET AVAILABLE** — replace this line with an actual recording URL after making and checking it.
- [Successful cleanup CI](https://github.com/mohammadfarhanian/ModelRescue/actions/runs/49770481324)
- [Local Docker evidence](../evidence/release/docker/)
- [Release verification](../reports/release_acceptance.md)

**Claims to avoid**

Do not present this as work for an actual carrier or customer, a production system, a statistically proven improvement from 100% to 83%, a general-purpose leakage detector, a deployed monitoring platform, or a full CatBoost/v2 modeling comparison.
