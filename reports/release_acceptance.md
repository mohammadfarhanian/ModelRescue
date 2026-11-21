# ModelRescue release acceptance — current working package (2026-11-18)

**Decision: NOT ACCEPTED for MMD or full S00–S06.** This is a stronger **technical review candidate**, not a completed marketable demonstration. No critical defect is silently waived. No CI URL, owner-approved license, video or Docker benchmark is invented.

## Historical baseline

The original historical v1 manifest lists **10** paths, not nine. All ten were read-only verified in the local review; the original bytes of `scripts/train.py` were moved to `evaluations/v1/historical_sources/train.py` *before* updating its unsafe current training implementation. Do not change the original manifest to hide this distinction. Current `scripts/train.py` is new unapproved candidate logic and is **not** the historical original script. The model and archived report bytes have not been modified.

Original synthetic v1 holdout (already viewed): 200 parcels, 48 late; accuracy .83, AP .6671295673, AUROC .8935032895, Brier .1093642673, TN140/FP12/FN22/TP26. Original legacy 100% result is **INVALID**, and metrics come from non-comparable experiments.

## Independent local review evidence (restricted runtime)

- Uploaded working ZIP: `modelrescue_current.zip`; historical v1 files retained.
- Existing uploaded report claimed **85 tests passing under owner's pinned runtime** before these changes; that previous owner output is not a new runner result.
- This package was tested in the assistant's available **Python 3.13.5 / scikit-learn 1.8.0** environment, which differs from required **Python 3.14.8 / scikit-learn 1.9.1**. **90 tests passed (32 cross-version warnings)**, archived metric replay and **20 real local HTTP E2E checks passed**; cross-version joblib warnings are expected and disqualify this runtime from final acceptance. The actual output is under `evidence/local_review/`; an additional **80-request, 4-concurrent local HTTP measurement** there had **zero errors and measured p95 ~15.57 ms** (Python 3.13 environment, **not** pinned Docker proof).
- No Docker executable is available in the assistant's container, so the new live Compose smoke/benchmark and remote CI workflow are **NOT VERIFIED here**, even though the previous owner showed a healthy Compose service and four live monitoring alerts.

## Stage evidence map

| Stage | Status | Evidence / gap |
|---|---|---|
| S00 — Intentionally invalid system | QUALIFIED | `src/modelrescue/legacy.py`, `scripts/run_audit.py`, E2E; still lacks frozen predictive legacy notebook/model and expanded data plan |
| S01 — Diagnosis | QUALIFIED | Four findings reproduced; full generic feature-as-of catalog and label-integrity audit not delivered |
| S02 — Corrected validation | QUALIFIED | Original v1 parcel/time separation verified, but v1 boundaries bisect ISO dispatch weeks; no protected v2 week split/stress manifests |
| S03 — Model selection | QUALIFIED | Archived honest LR v1; full CatBoost same-protocol comparison/calibration interval/new blind holdout not delivered |
| S04 — Versioned API | QUALIFIED | Live local E2E prediction/auth/tamper/rollback/restart; pinned Docker and operator documentation require external rerun |
| S05 — Drift and recovery | QUALIFIED | TVD, KS and missingness fixes plus API regression tests; validated live local scenarios; Docker fault/load evidence pending |
| S06 — Buyer story | BLOCKED | `docs/case_study.md`, Mermaid graphics, walkthrough commands available; **no genuine recording** |

## Gates G0–G7

| Gate | Status | Rationale |
|---|---|---|
| G0 v1 safety | QUALIFIED | All ten history hashes and non-overwrite training checked; complete v2 candidate approval/promotion not implemented |
| G1 legacy | QUALIFIED | Leakage/split/duplicates/global fit found, but full feature as-of/label audits and frozen legacy artifact incomplete |
| G2 scientific evaluation | BLOCKED | No independent v2 holdout, protected stress tests, CatBoost comparison or approved scope exception |
| G3 service | QUALIFIED | Local E2E passes; clean pinned Docker smoke needs external execution |
| G4 monitoring and resilience | QUALIFIED | Drift fixes and local faults pass; Docker p95/timeout/crash not independently measured |
| G5 reproducibility and rights | BLOCKED | Lockfile/CI definitions exist; GitHub CI run absent, **owner-approved license absent** |
| G6 demo and publication | BLOCKED | Case study and editable diagrams exist; genuine recording/publication proof absent |
| G7 final reviewer handoff | BLOCKED | This package is reviewable but not accepted; MMD blockers remain |

**Optional advanced §11 registry UI/canary/staging is explicitly out of scope.**

## Independent review follow-up (2026-11-18)

The independent completion review confirmed 90 local tests, 20 HTTP E2E checks and 10 historical hashes under **Python 3.13.5 / scikit-learn 1.8.0**, but did not run the pinned 3.14.8/1.9.1 environment or Docker/remote CI. This follow-up package declares SciPy as an explicit pinned runtime dependency, adds the owner-side evidence collector and a **PROPOSED, unsigned** reduced-scope decision record. These are preparation, **not verified owner proof**. See `KNOWN_LIMITATIONS.md`.

## Clear next actions for owner / independent reviewer

1. On a **fresh supported machine** with Python 3.14.8 and scikit-learn 1.9.1, run the exact commands in `docs/startup.md`, including pytest, `verify_v1_history.py`, `verify_holdout.py`, and `run_e2e_demo.py`; record raw logs. These have not been rerun by this assistant in the pinned environment.
2. With Docker installed, set a strong temporary operator token and execute `docker compose up --build -d`, `scripts/smoke_docker.py` and `scripts/benchmark_api.py`; record actual p95/error measurements and hardware. CI includes these gates but its execution is unverified.
3. Approve a legal license (do not assume one), review third-party rights, capture an actual two-minute recording and inspect it for secrets.
4. Decide whether the remaining scientific full-spec items (v2 split/holdout, CatBoost, 20k–80k data) are in scope. An MMD reduction requires explicit named owner acceptance; no silent waiver.
5. Re-review MMD G0–G7 and original spec §12 before calling the project finished.

## Engineering hardening follow-up — 2026-11-21 (not release signoff)

Source fixes in this revision: Compose localhost host-port selection is configurable, the owner evidence collector automatically assigns a free port to its **own** disposable Compose project, smoke and benchmark scripts consume the same base URL, and readiness is polled rather than probed immediately after `up -d`. The Docker base image uses the verified-published `python:3.14.8-slim` tag; both the evidence collector and CI now check **actual container** Python 3.14.8, scikit-learn 1.9.1, and SciPy 1.18.1 at runtime. Release hashes are regenerated separately from the immutable v1 historical manifest. Test coverage includes dynamic-port behavior, empty/unavailable readiness and successful readiness retries.

Local engineering review results and measured outputs are under `evidence/final_patch_preflight/` (Python 3.13.5/scikit-learn 1.8.0, version mismatch warnings, *not* eligible pinned acceptance). Docker, remote CI, approved license and owner-approved reduced scope, and genuine recording remain **NOT VERIFIED / BLOCKED**. No full-spec scientific v2 work is claimed. See `docs/finish_checklist.md` for the minimal remaining owner actions.
