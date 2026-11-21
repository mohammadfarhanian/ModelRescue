# ModelRescue — rescuing a misleading delivery-delay model

**Scenario:** A fictional dispatch team inherits a seemingly perfect late-delivery predictor. The entire dataset, faults, scores, API and recovery path are **synthetic**; no client engagement or real delivery performance is claimed.

## The critical finding

The legacy DecisionTree reads `final_status`, a post-delivery field. On a row-random split with duplicated parcels it displays an **invalid 100% accuracy**. The separate invalid global-fit preprocessing example also fits beyond training records. The audit detects all four planted defect types (`AUD-TARGET-001`, `AUD-DUP-001`, `AUD-SPLIT-001`, `AUD-PREPROC-001`). The 100% result's decisive cause is direct post-outcome target leakage; the independent contributions of random splitting/duplicates and global-fit preprocessing have **not** been measured.

## The defensible repair

The archived v1 Logistic Regression uses seven pre-dispatch inputs, distinct parcel identities across chronological partitions, and training-only encoding/scaling. On an **already evaluated** 200-parcel synthetic holdout (48 positives): accuracy **0.83**, AP **0.6671**, ROC-AUC **0.8935**, Brier **0.1094**, TN=140, FP=12, FN=22, TP=26. These results are **not directly comparable** to the invalid 100% and are not evidence of real-world suitability. Historical v1 split cutoffs can still cross dispatch weeks.

## Demonstrated controls

- Verified API refuses post-outcome fields (422), reports explicit model version and bounded probability, and refuses unapproved/corrupted artifacts.
- Reproducible synthetic input monitoring alerts on distance, unknown depot, service-level frequency shift, and completely missing distance inputs. With no outcome labels, **input drift does not establish decreased model accuracy**.
- Only an operator with a locally configured token can switch between approved artifacts. The deliberately weak dummy fallback is a **recovery illustration only**, never an acceptable replacement for real operational decisions.
- `scripts/run_e2e_demo.py` exercises actual local HTTP, deliberate failures, rollback/restart, hash preservation and historical metric replay from a fresh temporary state. See the generated evidence manifest for what was truly executed.

## Business decision

**Do not deploy a model whose assessment leaks future information.** Require time/group-safe evaluation, documented feature availability, consistent training-only preprocessing, artifact integrity, and realistic failure handling before trusting risk scores.

## What this does NOT prove

No actual client impact, delivery performance, production SLA, blind new holdout, numerical gain versus 100%, CatBoost comparison, official external CI run or owner-approved license has been established by the case study. See [architecture](architecture.md), [startup](startup.md), [model card](model_card_v1.md) and [acceptance ledger](../reports/release_acceptance.md).
