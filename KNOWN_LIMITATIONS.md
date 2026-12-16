# Known limitations

## Scientific limitations

- All data and business scenarios are synthetic.
- The deliberately invalid legacy 100% accuracy is not a
  valid estimate of predictive performance.
- The legacy result and the corrected historical 83% holdout
  accuracy are not directly comparable.
- The v1 dataset contains 1,000 unique parcels, of which
  600 were used for training.
- The 200-parcel holdout has already been evaluated.
  Historical replay is not a new independent evaluation.
- Chronological parcel-disjoint splitting does not guarantee
  dispatch-week-disjoint partitions.
- No new blind evaluation, protected stress test, CatBoost
  comparison or externally validated calibration is claimed.

## Engineering limitations

- The application is intended for local demonstration.
- Model activation is designed for a single serving process,
  not distributed model management.
- The approved dummy fallback is an intentionally weak
  teaching example, not a production recovery recommendation.
- SHA-256 integrity verification requires a trusted registry.
  Joblib artifacts must never be accepted from untrusted sources.
- Monitoring uses predefined synthetic windows and fixed
  thresholds rather than live production traffic.
- Input drift does not prove a reduction in predictive accuracy.
- There is no automatic retraining, automatic rollback,
  public multi-tenant authentication or production SLA.
- The pinned test environment currently emits one existing
  Starlette/httpx deprecation warning.

## Release boundaries

The historical November 21, 2026 GitHub Actions execution
successfully verified the previous release, including Docker.

The cleanup implementation passed local, Docker and GitHub
Actions verification. See the release report for exact
tested revisions and evidence.

Technical portfolio readiness does not establish commercial
acceptance, redistribution rights or public publication approval.

An owner-approved license and publication decision have not
been supplied. A genuine screen recording is not yet included.

See reports/release_acceptance.md for current verification
status and docs/scope_decision_mmd.md for historical proposed
commercial scope reductions.
