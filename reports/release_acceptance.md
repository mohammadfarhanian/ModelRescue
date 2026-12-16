# Release verification

Review date: 2026-12-16

## Current status

Engineering improvements have passed local regression checks.
Final verification of the complete portfolio cleanup revision
is still pending.

This is a bounded synthetic portfolio case study. It does not
claim production readiness, full commercial specification
acceptance or public publication authorization.

## Historical verified release

Original main-branch baseline:

- Commit: 215f438bfa6d8e496535f4b711d7312be084ac68
- Automated tests: 99 passed
- Historical checksums: 10 verified
- Historical package checksums: 138 verified
- Local HTTP demonstration: 20 checks passed
- GitHub Actions: successful on November 21, 2026

Historical CI:
https://github.com/mohammadfarhanian/ModelRescue/actions/runs/44922757668

The previous CI verified the pinned environment, historical
metric replay, local HTTP, Docker, rollback, restart and
HTTP performance checks. This historical evidence does not
verify the new cleanup revision.

## Current engineering verification

| Check | Result |
|---|---|
| Automated regression tests | 191 passed |
| Existing dependency warning | 1 |
| Ruff lint | PASS |
| Ruff formatting | PASS |
| Dependency lockfile | PASS |
| Historical checksums | 10/10 |
| Historical holdout replay | PASS |
| Approved model artifacts | Unchanged |
| Concurrent model activation | PASS |
| Failed activation recovery | PASS |
| Shared inference validation | PASS |
| Artifact and probability validation | PASS |
| Synthetic monitoring semantics | PASS |

Current local evidence is maintained under evidence/release/.
The environment record identifies the engineering source
commit tested.

These results precede final documentation, visual evidence,
package inventory and remote CI acceptance.

## Historical evaluation

The archived v1 results remain unchanged:

- Dataset: 1,000 unique synthetic parcels
- Training: 600 parcels
- Development: 200 parcels
- Historical holdout: 200 parcels, including 48 late deliveries
- Accuracy: 0.83
- Average precision: 0.6671295673
- ROC-AUC: 0.8935032895
- Brier score: 0.1093642673
- Confusion matrix: TN=140, FP=12, FN=22, TP=26

The holdout is already viewed and must not be used for new
model selection.

The invalid legacy 100% accuracy is not a comparable result.

## Final cleanup verification

- [ ] Evaluation visualizations generated from frozen v1
- [ ] Genuine API screenshots captured
- [ ] Current documentation reviewed
- [ ] Current package inventory regenerated and verified
- [ ] Final clean-checkout tests and Ruff checks
- [ ] Final local live HTTP demonstration
- [ ] Final pinned Docker verification
- [ ] Final Docker HTTP benchmark
- [ ] Successful GitHub Actions run for the cleanup revision

The existing benchmark gate is a local demonstration check,
not a production service-level agreement.

## Separate owner decisions

- Public repository visibility
- Owner-approved licensing and redistribution rights
- Genuine demonstration recording
- Commercial specification or reduced-scope approval

These decisions remain outstanding and are not implied by
passing engineering checks.

The original review reports and their original conclusions
remain available in Git history. Historical evidence has not
been rewritten to imply that earlier requirements were met.
