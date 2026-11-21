# Defect and remaining-work ledger — P8 v3

All statuses are implementation-level preliminary conclusions, not a final owner's sign-off. Historical v1 was not retrained. See `reports/release_acceptance.md` and raw local evidence.

| Ticket | Status | Current evidence and remaining blocker |
|---|---|---|
| MR-00 | IN PROGRESS | New-only candidate training; historical archive/10 hashes, candidate manifest and rejection tests; actual reviewed promotion of v2 still missing |
| MR-01 | QUALIFIED | Fixed README and startup guide; local uv startup passed in owner's previous transcript; clean pinned checkout needs recorded rerun |
| MR-02 | QUALIFIED | TVD/KS/missingness, malformed input tests; four scenarios verified by owner on live Docker; further edge-case evidence and CI rerun remain |
| MR-03 | QUALIFIED | `scripts/run_e2e_demo.py` achieves 20 real local HTTP checks and isolated state; pinned clean and CI rerun outstanding |
| MR-04 | QUALIFIED | Existing version manager and new real HTTP rollback/restart/tamper E2E; Compose restart test written, unexecuted here |
| MR-05 | BLOCKED | Pinned lockfile/updated CI/benchmark scripts; no actual remote CI URL or pinned clean CI proof |
| MR-06 | BLOCKED | Synthetic data dictionary, privacy and rights ledger delivered; **no owner-approved LICENSE** |
| MR-07 | BLOCKED | Buyer case study, Mermaid figures and recording guide exist; **genuine video is absent** |
| MR-08 | OPEN | General feature availability and outcome label consistency not implemented |
| MR-09 | OPEN | New protected week-disjoint v2 split and stress manifests missing; v1 must remain frozen |
| MR-10 | OPEN | No v2 Logistic/CatBoost same-split model comparison or approved waiver |
| MR-11 | OPEN | No fresh v2 uncertainty/calibration/slice analysis |
| MR-12 | PARTIAL | v1 archived evidence/candidate manifests; complete verified new v2 lineage missing |
| MR-13 | PARTIAL | Live HTTP benchmark tool and CI gate added; no actual pinned Docker measurements/cold-load or crash outputs here |
| MR-14 | PARTIAL | Extensive preexisting API tests and new live E2E faults, more negative-case/threat tests outstanding |
| MR-15 | PARTIAL | Invalid decision tree and global-fit defect demonstrable separately; frozen legacy predictive artifact missing |
| MR-16 | OPEN | Historical 1k example preserved; 20k–80k separate generator config/deviation not agreed |
| MR-17 | PARTIAL | Case study, diagrams and concise recording plan; screenshots/actual video missing |
| MR-18 | OUT OF SCOPE | Advanced optional features deliberately excluded |

## Revision notes — 2026-11-21

| Review ID | Implementation state | Still required before MMD acceptance |
|---|---|---|
| REV-01 (port conflict) | FIXED IN CODE; dynamic isolated port and regression tests | Run concurrent real Docker services on owner host |
| REV-02 (readiness race) | FIXED IN CODE; bounded retry helper, tests and README | Cold Docker boot demonstration |
| REV-03 (pinned Docker evidence) | PREPARED; script checks container versions, restarts and p95 | Real pinned 3.14.8 Docker execution and logs |
| REV-04 (remote CI) | CONFIGURED; evidence URL recorded from actual GitHub env | Genuine pushed commit and passing job artifacts |
| REV-05 (license/scope) | BLOCKED — requires owner action | Approved LICENSE and explicit reduced-scope decision |
| REV-06 (real recording) | BLOCKED — requires owner recording | Watchable, checked ~2-minute video |
| REV-07 (floating image tag) | FIXED IN CODE; `python:3.14.8-slim` | Actual pull/build and container runtime test |
| REV-08 (in-container tamper) | OUTSTANDING; local E2E tests tampering but no container fault injection | Owner/reviewer scope decision or isolated fault-injection test |
| REV-09 (full scientific v2) | NOT DONE; remains out of reduced proposal only if approved | Scope approval or full-spec v2 work |

Statuses describe observed implementation work and remaining proof; they are not independent MMD acceptance.
