# ModelRescue — evidence and architecture diagrams

## Why the original model was invalid

```mermaid
flowchart LR
  A["Synthetic deliveries, including duplicates"] --> B["Row-level random split"]
  B --> C["Final status: known only AFTER delivery"]
  C --> D["Leaky DecisionTree"]
  D --> E["100% apparent accuracy — INVALID"]
  A --> F["Separate planted global-fit scaler"]
  F --> G["Invalid preprocessing audit finding"]
```

**The global-fit scaler is a separate deliberately broken path**, not a transform used to make the 100% DecisionTree score. Likewise the contribution of duplicate overlap to that score has not been isolated. We do not misattribute the score to those defects.

## Honest v1 evaluation and service

```mermaid
flowchart LR
  A["Synthetic seed 2026"] --> B["Parcel-disjoint chronological split"]
  B --> C["600 unique train"]
  B --> D["200 development"]
  B --> E["200 evaluated historical holdout"]
  C --> F["Training-only scaler/encoder"]
  F --> G["Logistic Regression v1"]
  G --> H["SHA-256-approved artifact registry"]
  H --> I["FastAPI /ready + prediction"]
  I --> J["Input drift alerts, no outcome labels"]
  I --> K["Token-protected rollback"]
```

**Do not compare 100% and 83% as a numerical improvement.** They arise from different, incompatible protocols. v1's holdout has been seen; new tuning requires a versioned independent v2 evaluation. Historical split boundaries may bisect dispatch weeks.
