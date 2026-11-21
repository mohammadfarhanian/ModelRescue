# Finish checklist — Upwork reduced-scope MMD

The next steps are intentionally **short and verifiable**, not an expansion into enterprise MLOps. This is a synthetic forensic case study, not production client work. See `docs/scope_decision_mmd.md` for explicit full-spec deviations awaiting owner approval.

## 1. Pinned owner-machine evidence — REQUIRED, NOT YET VERIFIED

In a **fresh extraction** of this release ZIP on the Ubuntu machine that has Docker, Python 3.14.8 and uv:

    bash scripts/collect_mmd_evidence.sh

The collector selects a free local host port, generates a unique Compose project and persistent-state volume, verifies Python/scikit-learn/SciPy both on the host and inside the actual image, waits for `/ready`, performs real HTTP monitoring/rollback/restart, measures 120 requests with concurrency four, and checks historical v1 hashes afterward. It saves real results under `evidence/mmd_runs/<run-id>/` and removes only its temporary Compose project. Your existing ModelRescue service on port 8002 is left alone.

**Pass criterion:** 96+ tests, 10 historic hashes, 20 local HTTP E2E checks, 120 Docker requests, zero request errors, measured p95 below 1,000 ms on named hardware; verify the saved logs rather than treating the script itself as proof. Report failures if they occur. The collector cannot be executed without Docker and the pinned runtime.

## 2. GitHub CI — REQUIRED, NOT YET VERIFIED

Push a reviewed source commit (no `.env`, tokens or hidden personal files). Open **GitHub > Actions > ModelRescue CI** for that commit; ensure the job is green and keep the genuine job URL, logs and `modelrescue-ci-evidence` artifact in the handoff. A workflow file without a real run is not sufficient.

## 3. Owner approvals — REQUIRED, NOT YET APPROVED

Choose and explicitly approve a source license after confirming rights in `docs/data_rights_and_provenance.md`. Add the matching `LICENSE` to the release. Explicitly mark the chosen reduction in `docs/scope_decision_mmd.md` as approved by the actual owner (or request the full S00–S06 additions). Never represent unapproved reductions as accepted.

## 4. Genuine public demonstration — REQUIRED, NOT YET RECORDED

Record a watchable ~2-minute screen walkthrough using the real local backend, following `docs/recording_checklist.md`. Include the invalid baseline, four audit findings, archived corrected protocol, real prediction + 422, synthetic drift + missingness, hard failure, and authorized recovery. Remove secrets and personally identifying local paths from the recording; place a verified video in `docs/media/` or link to the actual published clip.

## 5. Final acceptance

Once proof and approvals exist, have an independent reviewer check `reports/release_acceptance.md` and `reports/defect_resolution_ledger.md` against actual artifacts. Claim **reduced synthetic portfolio MMD** only if its agreed gates pass. Do not claim full original S00–S06 without implementing the new v2 science requirements.

## After any approved license, media, or documentation edits

If you change files **after** applying this release, regenerate the *release* inventory before pushing to GitHub:

    python scripts/build_package_manifest.py
    python scripts/verify_package.py
    PYTHONPATH=src:. uv run --frozen python -m pytest -q

Do **not** modify `evaluations/v1/manifest.json`; that historical checksum inventory is immutable. Do not alter trained model or holdout bytes.
