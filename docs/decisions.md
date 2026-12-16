# Engineering decisions

## Evaluation integrity

ModelRescue uses synthetic parcel delivery data to demonstrate
the consequences of invalid machine learning evaluation.

- The deliberately invalid reference uses post-delivery
  information and a row-level random split.
- Duplicate parcel overlap and global-fit preprocessing are
  separately demonstrated audit findings.
- The independent contribution of each defect to the invalid
  legacy score has not been measured.
- The corrected v1 model uses seven pre-dispatch features,
  chronological parcel-disjoint partitions and training-only
  preprocessing.
- The 1,000 unique parcels were split into 600 training,
  200 development and 200 final holdout parcels.
- Logistic Regression was selected using development metrics.
- The historical holdout has already been evaluated and is
  not an untouched dataset for future model selection.

## Historical model preservation

The v1 model, dataset generation, evaluation procedure and
historical metrics remain frozen.

The historical SHA-256 manifest is separate from the current
release inventory. The original training source is retained
under evaluations/v1/historical_sources/.

New training runs create unapproved candidates and cannot
overwrite or automatically promote the historical artifacts.

## Serving and recovery

- One shared pre-dispatch contract validates both HTTP and
  direct Python inference.
- Trusted model and metadata hashes are verified before
  deserializing the exact verified model bytes.
- Model metadata, feature ordering, class labels and
  probability outputs are checked.
- The late-delivery probability is selected by class label.
- Managed inference obtains a thread-safe model snapshot.
- In-flight predictions retain their selected predictor
  during concurrent model activation.
- Active-version pointer replacement is atomic within the
  supported local, single-process deployment.
- Failed activation preserves the previous serving model.
- Only an authorized operator can activate approved versions.

## Monitoring

Synthetic monitoring compares predefined input windows against
training-partition reference data associated with v1.

Mean shift, KS distance, categorical total variation distance
and missingness use transparent demonstration thresholds.

Alert decisions and diagnostic reports share one implementation.
Alerts do not establish reduced predictive accuracy or trigger
automatic retraining or rollback.

## Dependency and quality controls

Python and ML runtime dependencies remain pinned through uv.
Pydantic is declared directly. Ruff checks maintained Python
source, with narrow exclusions for checksum-protected history.

The existing Starlette/httpx deprecation warning is retained
rather than changing the validated environment unnecessarily.

## Scope

This repository is a synthetic educational and portfolio
case study, not a production or commercial delivery system.

Full historical development decisions and intermediate review
records remain available through Git history.
