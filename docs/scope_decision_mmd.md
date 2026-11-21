# Proposed reduced-scope MMD decision — OWNER APPROVAL REQUIRED

**Status: PROPOSED / NOT APPROVED.** This is a decision record for review, not an executed waiver or evidence of completion.

## Proposed scope

Deliver a **synthetic local forensic demonstration** showing post-outcome target leakage, defective split/duplicate handling, training-only preprocessing in the corrected pipeline, an archival v1 evaluation, a versioned API, synthetic input drift checks, guarded educational rollback, and reproducible local checks. The 100% invalid legacy result is **not directly comparable** to the 83% historical v1 holdout result. Neither estimates actual carrier performance.

## Proposed deferrals from full S00–S06

| Full-spec requirement | Reduced MMD treatment | Why limitation matters |
|---|---|---|
| 20k–80k dispatch rows plus route/weather fields | Use frozen 1,000-parcel v1 and seeded small legacy fixture | Smaller simulation cannot validate scale or domain coverage |
| General feature-as-of catalog and timestamp/label consistency audit | Detect the explicitly planted post-outcome field; document limits | Unknown proxy leakage could be missed |
| Week-disjoint v2 split and frozen unseen-depot/shifted-time stress sets | Retain parcel-disjoint chronological v1 archive; do not label as week-disjoint | v1 crosses two dispatch-week boundaries; monitoring shifts aren't independent stress tests |
| Logistic Regression vs CatBoost, new blind holdout, uncertainty and full calibration/slice analysis | Demonstrate Dummy vs Logistic Regression on historical synthetic v1 only | No claims about model-family superiority or fresh out-of-distribution accuracy |
| Fully integrated broken legacy global-fit preprocessing and frozen predictive legacy artifact | Show independent broken-scaler diagnostic alongside leaky DecisionTree | Cannot claim global fitting caused the observed 100% legacy accuracy |
| Production-grade monitoring ingestion, calibrated thresholds, and real staging | Bounded synthetic scenarios, transparent fixed thresholds, local-only API | Alerts do not establish real data drift or accuracy degradation |

**Optional §11 features** (registry UI, canary, staging expansion) remain out of scope for the proposed MMD.

## Non-waivable for even this reduced MMD

- No change to archived v1 bytes, hashes, or holdout; 10 historical hash checks pass on a supported runtime.
- Genuine pinned Python 3.14.8/scikit-learn 1.9.1 clean run and live Docker HTTP/rollback/120-request benchmark evidence.
- Genuine green remote CI run or an explicitly agreed alternative if remote publication is out of scope.
- Approved code/model/data redistribution rights and a real `LICENSE` before public release.
- Actual ~2-minute functioning demo recording, reviewed for secrets, and an honest buyer-readable case study.
- External acceptance decision with exact evidence paths. No prior owner approval is implied.

## Decision (to be completed by project owner)

- [ ] APPROVE this limited MMD with all limitations above
- [ ] REJECT reduction; require full S00–S06 implementation before release
- [ ] REQUEST CHANGES (specify): _______________________________

Owner/authorized approver: **PENDING**
Approval date/revision: **PENDING**
Independent reviewer acceptance: **PENDING**

**Until approval and execution proof, release status remains NOT ACCEPTED.**
