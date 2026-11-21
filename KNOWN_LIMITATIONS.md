# Known limitations and release status

**Status: NOT ACCEPTED.** ModelRescue is a synthetic local learning/portfolio demonstration; it has not demonstrated real-world delivery forecasting quality or client outcomes.

- The legacy 100% score is invalid because of post-outcome leakage. It **cannot** be used as a numerical comparator to the v1 83% archived holdout result.
- v1 holdout is historical and already viewed, not a newly protected blind test. v1 chronological parcel-safe splits cross dispatch-week boundaries; no independent week-disjoint v2 evaluation exists.
- v1 trained on 1,000 synthetic parcels, not the originally proposed 20k–80k, and no route/weather model features or full feature-availability/label-integrity audit are established.
- No fair CatBoost comparison, new holdout, stress-evaluation manifest, or statistically justified accuracy uncertainty interval exists.
- Monitoring is a bounded unlabeled synthetic scenario detector; fixed KS/TVD/missingness thresholds have not been production calibrated. Input drift is **not proof** of reduced predictive accuracy.
- `demo-dummy-v0` is an intentionally weak teaching fallback, not a comparable approved production predecessor.
- The API binds to localhost and is not a secure public multi-tenant serving system. An operator token only protects the demo rollback action.
- Owner-approved licensing/rights, genuine recording, live remote CI and pinned Docker evidence must be supplied externally before a marketable MMD is accepted.
- Optional advanced registry UI/canary/staging extensions are excluded from MMD scope.

See `docs/scope_decision_mmd.md` for proposed reductions **awaiting owner approval** and `reports/release_acceptance.md` for current gate status.
