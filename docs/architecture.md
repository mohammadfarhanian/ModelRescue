# Architecture

## 1. Forensic investigation

```mermaid
flowchart TD
    A[Synthetic delivery records] --> B[Legacy random row split]
    B --> C[Post-outcome final_status feature]
    C --> D[Leaky DecisionTree]
    D --> E[INVALID apparent accuracy: 100%]
    A --> F[Separate global-fit preprocessing example]
    F --> G[Preprocessing audit finding]
    A --> H[Duplicate parcel audit]
    B --> I[Cross-partition identity audit]
```

Direct target leakage explains the invalid legacy score. The independent contributions of duplicate overlap, random splitting and global-fit preprocessing were not isolated.

## 2. Corrected historical evaluation

```mermaid
flowchart TD
    A[Seeded synthetic data] --> B[Chronological parcel-disjoint split]
    B --> C[600 training parcels]
    B --> D[200 development parcels]
    B --> E[200 historical holdout parcels]
    C --> F[Training-only sklearn pipeline]
    F --> G[Dummy and Logistic Regression]
    D --> H[Development evaluation]
    G --> H
    H --> I[Selected Logistic Regression v1]
    I --> J[Historical holdout evaluation]
    E --> J
    J --> K[Frozen report and provenance]
```

The holdout has already been evaluated. Historical replay and visualization do not constitute new model selection.

## 3. Model serving and recovery

```mermaid
flowchart TD
    A[HTTP request] --> C[Shared pre-dispatch contract]
    B[Direct Python request] --> C
    C --> D[Validated inference]
    E[Trusted registry and artifacts] --> F[Hash and schema verification]
    F --> G[Model manager]
    G --> H[Thread-safe predictor snapshot]
    H --> D
    D --> I[Validated class-1 probability]
    I --> J[Versioned response]
    K[Authorized rollback request] --> G
    G --> L[Atomic active-version pointer]
```

Managed requests retain their selected predictor while activation is serialized. A failed activation preserves the previous serving model. The supported deployment is a local single serving process.

## 4. Independent synthetic monitoring

```mermaid
flowchart TD
    A[v1 training-partition reference] --> C[Drift diagnostics]
    B[Predefined synthetic recent window] --> C
    C --> D[Mean shift and KS]
    C --> E[Categorical TVD and unseen categories]
    C --> F[Missingness]
    D --> G[Alert reasons and measured details]
    E --> G
    F --> G
```

Monitoring is independent of active model prediction traffic. No outcome labels, automatic retraining or automatic rollback are used by these scenarios.
