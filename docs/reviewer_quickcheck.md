# Reviewer quickcheck

ModelRescue is a synthetic ML auditing and recovery case study.

## Local verification

From the repository root, with uv installed:

    uv sync --locked
    bash scripts/review_package.sh

The reviewer script checks the pinned runtime, Ruff, automated
tests, historical artifact integrity, historical metric replay
and the real local HTTP demonstration.

Each execution stores its own evidence under the ignored
evidence/owner_review/ directory.

## Docker verification

    bash scripts/collect_mmd_evidence.sh

The collector creates an isolated Compose project and
disposable state volume, verifies the container runtime,
checks readiness, runs HTTP and rollback tests, and measures
120 requests at concurrency four.

The demonstration gate requires zero request errors and an
observed p95 below 1,000 milliseconds. This is not a
production SLA.

## Evidence and interpretation

- [Current verification](../reports/release_acceptance.md)
- [Local engineering evidence](../evidence/release/)
- [Historical v1 manifest](../evaluations/v1/manifest.json)
- [Model card](model_card_v1.md)
- [Known limitations](../KNOWN_LIMITATIONS.md)

The historical holdout has already been evaluated. Metric replay
does not constitute a new independent model evaluation.

Final CI evidence must correspond to the revision being reviewed.
Technical verification does not imply owner-approved licensing,
commercial acceptance or publication authorization.
